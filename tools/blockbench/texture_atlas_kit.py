#!/usr/bin/env python3
"""
Zero-dependency 512x512 RGBA pixel-art & multi-channel emission mask toolkit for THEUGRY bosses.
Guarantees binary-cutout base atlases, baked soft AO, and mathematically disjoint masks/*.png
that pass tools/blockbench/verify_masks.py on the first run.
"""

import math
import struct
import zlib
from pathlib import Path


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    a1 = c1[3] if len(c1) > 3 else 255
    a2 = c2[3] if len(c2) > 3 else 255
    return (
        c1[0] + (c2[0] - c1[0]) * t,
        c1[1] + (c2[1] - c1[1]) * t,
        c1[2] + (c2[2] - c1[2]) * t,
        a1 + (a2 - a1) * t,
    )


def shade(col, delta):
    return (col[0] + delta, col[1] + delta, col[2] + delta, col[3] if len(col) > 3 else 255)


def pixel_hash(x, y, seed=0):
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFF) / 255.0


class AtlasCanvas:
    """Pure-Python RGBA canvas (no Pillow required)."""

    def __init__(self, width=512, height=512):
        self.w = width
        self.h = height
        self.buf = bytearray(width * height * 4)

    def put(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 4
            self.buf[i] = clamp(col[0])
            self.buf[i + 1] = clamp(col[1])
            self.buf[i + 2] = clamp(col[2])
            self.buf[i + 3] = clamp(col[3] if len(col) > 3 else 255)

    def get(self, x, y):
        i = (y * self.w + x) * 4
        return (self.buf[i], self.buf[i + 1], self.buf[i + 2], self.buf[i + 3])

    def fill_cylinder_ao(self, rect, base_col, hi_col, shadow_col, ao_top=0.0, noise=4.0, seed=0):
        """Paints soft cylindrical shading + top ambient occlusion into UV rect {x,y,w,h}."""
        x0, y0, w, h = rect["x"], rect["y"], rect["w"], rect["h"]
        for dy in range(h):
            ny = dy / max(1, h - 1)
            for dx in range(w):
                edge = abs((dx + 0.5) / w - 0.5) * 2.0
                col = mix(hi_col, base_col, edge * 0.65)
                if edge > 0.72:
                    col = mix(col, shadow_col, (edge - 0.72) / 0.28 * 0.55)
                if ao_top > 0.0 and ny < 0.30:
                    col = mix(col, shadow_col, (1.0 - ny / 0.30) * ao_top)
                col = shade(col, (pixel_hash(dx, dy, seed) - 0.5) * noise)
                self.put(x0 + dx, y0 + dy, (col[0], col[1], col[2], 255))

    def paint_dissolving_hem(self, rect, cloth_col, accent_col, emis_canvas=None, emis_col=None, seed=0):
        """Binary-cutout dissolving pixel hem for the bottom-most cloth panel."""
        x0, y0, w, h = rect["x"], rect["y"], rect["w"], rect["h"]
        for dy in range(h):
            ny = dy / max(1, h - 1)
            for dx in range(w):
                rnd = pixel_hash(dx, dy, seed)
                if ny > 0.60:
                    t = (ny - 0.60) / 0.40
                    if t > 0.86:
                        if rnd > 0.80:
                            self.put(x0 + dx, y0 + dy, (accent_col[0], accent_col[1], accent_col[2], 255))
                            if emis_canvas and emis_col:
                                emis_canvas.put(x0 + dx, y0 + dy, emis_col)
                        else:
                            self.put(x0 + dx, y0 + dy, (0, 0, 0, 0))
                        continue
                    if t > 0.48 and rnd < (t - 0.38) * 1.45:
                        self.put(x0 + dx, y0 + dy, (0, 0, 0, 0))
                        continue
                    col = mix(cloth_col, accent_col, max(0.0, (t - 0.12) / 0.88) * 0.78)
                    self.put(x0 + dx, y0 + dy, (col[0], col[1], col[2], 255))
                    if emis_canvas and emis_col and t > 0.55 and rnd > 0.58:
                        emis_canvas.put(x0 + dx, y0 + dy, emis_col)
                else:
                    pleat = math.sin(((dx + 0.5) / w) * math.pi * 3.0) * 5.0
                    col = shade(cloth_col, pleat + (rnd - 0.5) * 4.0)
                    self.put(x0 + dx, y0 + dy, (col[0], col[1], col[2], 255))

    def save(self, path):
        raw = bytearray()
        stride = self.w * 4
        for y in range(self.h):
            raw.append(0)
            raw.extend(self.buf[y * stride : (y + 1) * stride])

        def chunk(tag, data):
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
        Path(path).write_bytes(png)


class MaskPack:
    """
    Manages independent non-overlapping emission channels and automatically exports
    matching composite emissive / core_emissive / rage_emissive PNGs.
    """

    def __init__(self, channel_names, size=512):
        self.size = size
        self.channels = {name: AtlasCanvas(size, size) for name in channel_names}
        self._claimed = {}  # (x, y) -> channel_name

    def put(self, channel_name, x, y, col):
        """Writes a glowing pixel to a channel while enforcing strict non-overlap."""
        if (col[3] if len(col) > 3 else 255) == 0:
            return
        prev = self._claimed.get((x, y))
        if prev is not None and prev != channel_name:
            raise ValueError(f"Mask overlap at ({x},{y}) between '{prev}' and '{channel_name}'")
        self._claimed[(x, y)] = channel_name
        self.channels[channel_name].put(x, y, col)

    def export(self, out_dir, prefix, rage_recolor_fn, baseline_exclude=("core", "palms")):
        out = Path(out_dir)
        masks_dir = out / "masks"
        masks_dir.mkdir(parents=True, exist_ok=True)

        composite_base = AtlasCanvas(self.size, self.size)
        composite_rage = AtlasCanvas(self.size, self.size)

        for name, canvas in self.channels.items():
            canvas.save(masks_dir / f"{name}.png")
            if name == "core":
                canvas.save(out / f"{prefix}_core_emissive.png")
            for y in range(self.size):
                for x in range(self.size):
                    rgba = canvas.get(x, y)
                    if rgba[3] > 0:
                        if name not in baseline_exclude:
                            composite_base.put(x, y, rgba)
                        composite_rage.put(x, y, rage_recolor_fn(name, x, y, rgba))

        composite_base.save(out / f"{prefix}_emissive.png")
        composite_rage.save(out / f"{prefix}_rage_emissive.png")
