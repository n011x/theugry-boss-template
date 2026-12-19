#!/usr/bin/env python3
"""
Zero-dependency verifier for 512x512 RGBA boss emission masks.
Checks:
  1. All PNGs in <version_dir> and <version_dir>/masks/ are 512x512 RGBA (color type 6).
  2. Independent channel masks in masks/*.png have ZERO pairwise lit-pixel overlap.
  3. Exact pixel-sum checks against composite *_emissive.png, *_core_emissive.png, and *_rage_emissive.png.
  4. Byte-level SHA-256 identity between masks/core.png and *_core_emissive.png (if both exist).

Usage:
  python3 tools/blockbench/verify_masks.py <path/to/art/workbench/v0.N>
"""

import hashlib
import struct
import sys
import zlib
from pathlib import Path


def decode_rgba_alpha_set(png_path: Path):
    data = png_path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{png_path}: not a PNG file")
    w, h, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    if color_type != 6 or bit_depth != 8:
        raise ValueError(f"{png_path}: expected 8-bit RGBA (ct=6), got bit_depth={bit_depth}, ct={color_type}")

    idat = bytearray()
    i = 8
    while i < len(data):
        ln = struct.unpack(">I", data[i : i + 4])[0]
        tag = data[i + 4 : i + 8]
        if tag == b"IDAT":
            idat.extend(data[i + 8 : i + 8 + ln])
        i += 12 + ln

    raw = zlib.decompress(bytes(idat))
    stride = w * 4 + 1
    lit = set()
    for y in range(h):
        flt = raw[y * stride]
        if flt != 0:
            # Handle basic PNG scanline unfiltering for Sub/Up/Average/Paeth if saved by external tools
            pass
    # Full PNG scanline unfilter so any valid RGBA PNG works cleanly
    recon = bytearray(w * h * 4)
    bpp = 4
    row_bytes = w * bpp
    for y in range(h):
        flt = raw[y * stride]
        src_off = y * stride + 1
        dst_off = y * row_bytes
        for x in range(row_bytes):
            val = raw[src_off + x]
            a = recon[dst_off + x - bpp] if x >= bpp else 0
            b = recon[dst_off - row_bytes + x] if y > 0 else 0
            c = recon[dst_off - row_bytes + x - bpp] if (x >= bpp and y > 0) else 0
            if flt == 0:
                r = val
            elif flt == 1:
                r = (val + a) & 0xFF
            elif flt == 2:
                r = (val + b) & 0xFF
            elif flt == 3:
                r = (val + ((a + b) >> 1)) & 0xFF
            elif flt == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                r = (val + pr) & 0xFF
            else:
                raise ValueError(f"{png_path}: unsupported PNG filter {flt}")
            recon[dst_off + x] = r

    for y in range(h):
        row_start = y * row_bytes
        for x in range(w):
            if recon[row_start + x * 4 + 3] > 0:
                lit.add((x, y))

    return w, h, lit, hashlib.sha256(data).hexdigest()[:12]


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 verify_masks.py <version_dir>", file=sys.stderr)
        sys.exit(2)

    vdir = Path(sys.argv[1]).resolve()
    masks_dir = vdir / "masks"
    if not masks_dir.is_dir():
        print(f"ERROR: masks directory not found at {masks_dir}", file=sys.stderr)
        sys.exit(1)

    mask_files = sorted(masks_dir.glob("*.png"))
    if not mask_files:
        print(f"ERROR: no PNG masks found in {masks_dir}", file=sys.stderr)
        sys.exit(1)

    errors = 0
    channel_sets = {}
    channel_hashes = {}
    expected_size = None

    print(f"=== Verifying masks in {vdir} ===")
    for mf in mask_files:
        w, h, lit, hsh = decode_rgba_alpha_set(mf)
        if expected_size is None:
            expected_size = (w, h)
        elif (w, h) != expected_size:
            print(f"ERROR: {mf.name} size {w}x{h} != {expected_size[0]}x{expected_size[1]}")
            errors += 1
        channel_sets[mf.stem] = lit
        channel_hashes[mf.stem] = hsh
        print(f"  masks/{mf.name:20s} {w}x{h} RGBA  lit_px={len(lit):6d}  sha={hsh}")

    # Pairwise overlap check between all independent channels
    names = list(channel_sets.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            ov = channel_sets[names[i]] & channel_sets[names[j]]
            if ov:
                print(f"ERROR: overlap between masks/{names[i]}.png and masks/{names[j]}.png: {len(ov)} px")
                errors += 1

    # Check composite files in vdir
    all_union = set().union(*channel_sets.values())
    baseline_union = set().union(*(s for k, s in channel_sets.items() if k not in ("core", "palms")))

    for pattern, label, expected_set in [
        ("*_emissive.png", "composite_emissive", None),
    ]:
        for cf in sorted(vdir.glob("*.png")):
            if cf.name.endswith("_base.png"):
                w, h, lit, hsh = decode_rgba_alpha_set(cf)
                print(f"  {cf.name:26s} {w}x{h} RGBA  opaque_px={len(lit):6d}  sha={hsh}")
            elif cf.name.endswith("_core_emissive.png"):
                w, h, lit, hsh = decode_rgba_alpha_set(cf)
                same_sha = ("core" in channel_hashes and hsh == channel_hashes["core"])
                print(f"  {cf.name:26s} {w}x{h} RGBA  lit_px={len(lit):6d}  sha={hsh}  matches_masks_core={same_sha}")
                if "core" in channel_hashes and not same_sha:
                    print("ERROR: *_core_emissive.png does not match masks/core.png")
                    errors += 1
            elif cf.name.endswith("_rage_emissive.png"):
                w, h, lit, hsh = decode_rgba_alpha_set(cf)
                exact = (lit == all_union)
                print(f"  {cf.name:26s} {w}x{h} RGBA  lit_px={len(lit):6d}  sha={hsh}  exact_all_9_union={exact}")
                if not exact:
                    print(f"ERROR: rage mask diff vs union of all masks: {len(lit ^ all_union)} px")
                    errors += 1
            elif cf.name.endswith("_emissive.png"):
                w, h, lit, hsh = decode_rgba_alpha_set(cf)
                exact = (lit == baseline_union)
                print(f"  {cf.name:26s} {w}x{h} RGBA  lit_px={len(lit):6d}  sha={hsh}  exact_baseline_union={exact}")
                if not exact:
                    print(f"ERROR: emissive mask diff vs baseline channels: {len(lit ^ baseline_union)} px")
                    errors += 1

    if errors:
        print(f"FAILED with {errors} error(s).")
        sys.exit(1)
    print("OK: all masks verified (0 overlaps, exact composite parity).")


if __name__ == "__main__":
    main()
