---
name: minecraft-boss-blockbench
description: >-
  High-accuracy production methodology for building Minecraft bosses in Blockbench
  Desktop via Blockbench MCP for GeckoLib 4 (Minecraft 1.21.1 / NeoForge). Focuses
  on first-pass sculptural accuracy, minimal iterations, exact tangential 3D geometry,
  non-destructive UUID preservation, multi-channel emission masks, and clean validation.
---

# Minecraft Boss Production in Blockbench (GeckoLib 4)

Goal: reach 1:1 visual fidelity to concept references in **3 structured passes** (not 10+ blind rewrites) inside Blockbench 5+ Desktop via Blockbench MCP (`geckolib_model` / `Entity`).

## 1. Golden Rules (Eliminate 80% of Wasted Iterations)

1. **Target the right cuboid budget from Pass 1:** `geckolib_model` is cuboid-only. Do NOT start with a boxy 120-cube blockout and "refine later" — start at **380–520 cuboids** so silhouette, hair/cloth curves, hands, and orbitals read cleanly immediately.
2. **Never place curved cloth/hair/armor with `rotY = 0`:** That causes "accordion / Venetian-blind" edges in 3/4 view. Always use the `THREE.Matrix4` -> `Euler(ZYX)` tangential helper (`tools/blockbench/tangential_ribbon.js`) so every panel's wide face wraps tangentially around the body.
3. **Never stair-step a face/chin:** Vertical stacks of shrinking flat cubes look like a staircase from 3/4 and below. Use a clean unified face block + smooth angled jaw bevel planes (`±14–18°`) framed by cheek hair/collar.
4. **Never wipe the scene after Pass 1:** Preserve all existing bone & cube UUIDs, parent links, pivots, rest rotations, and animation tracks. Add detail cubes and sub-bones (`wrist_roll_*`, `knuckle_*`, `joint_*`, `*_spin`, `orbit_*`) **under** existing bones.
5. **Single 512×512 UV atlas, uniform texel density, binary cutout base:**
   - Sample exact colors from references and **bake soft AO + cylindrical shading** into the base PNG (Minecraft lighting flattens unshaded models).
   - Keep base alpha **binary** (0 or 255) to avoid translucent sorting glitches.
   - Apply dissolving-hem textures **only to the bottom-most segment** (never repeat mid-skirt), and assign a **transparent UV patch** to bottom end-cap faces so no solid horizontal bar appears at the hem.
6. **20 TPS animation snapping:** Always set `snapping: 20` on every clip so keyframe timestamps hit exact Minecraft ticks (0.05s) with **0 `geckolib_animation_length_mismatch` warnings**.
7. **Always inspect 3/4 + close-ups, not just Front/Side/Back:** Front/Side/Back hides 3/4 accordion seams, protruding bangs, and chin defects.

## 2. Three-Pass Role Split (Fast, Non-Destructive Handoff)

Work in immutable versioned folders (`art/workbench/v0.N/`) with `README.md` + `review/` renders. Never modify `art/references/` or previous `v0.N` folders.

### Pass 1 — Sculpt, Tangential Rig & 1:1 Silhouette (`v0.1` -> `v0.2`)
- Read `art/ASSET_PLAN.md`, `docs/ABILITIES.md`, and visually inspect `turnaround.webp`, `portrait.webp`, `detail-callouts.webp`, `rig-angles.webp`, and orbital/weapon sheets.
- Build the complete **380–520 cuboid** tangential sculpt and lock the core bone hierarchy (`root`, `pelvis`, `torso`, `neck`, `head`, limbs, hair/cloth chains, orbitals, plus non-colliding attachment bones `gaze_origin`, `vfx_origin`, `palm_l/r`, `claw_l/r`).
- Run `tools/blockbench/capture_review_pack.js` inside Blockbench to generate orthographic Front/Side/Back, **3/4 Hero**, **3/4 Face Close-Up**, and **1:1 side-by-side comparison sheets** against `portrait.webp` & `turnaround.webp`.
- Fix silhouette/proportion/face mismatches before leaving Pass 1. Do NOT author full animations yet.

### Pass 2 — Look-Dev, Articulated Sub-Rig & Multi-Channel Masks (`v0.3`)
- **In-place edit only** (preserve all Pass 1 UUIDs, pivots, and hierarchy).
- Polish the 512×512 base atlas (reference palette, baked AO, crisp 1px filigree, separate front/back UV islands for ring inscriptions, transparent hem end-caps, zero particle-cloth intersections).
- Add fine-control sub-bones under existing bones (e.g., articulated fingers, wrist roll, independent inner-ring spin, separate crystal orbits) and document the full table in `RIG.md`.
- Build **independent non-overlapping emission masks** in `masks/*.png` (`eyes`, `core`, `body_runes`, `palms`, `outer_runes`, `outer_nodes`, `inner_runes`, `crystals`, `hem`) plus composite `emissive.png`, `core_emissive.png`, and `rage_emissive.png`.
- Run `python3 tools/blockbench/verify_masks.py` (must report 0 overlaps and exact pixel-sum equality) and `tools/blockbench/sweep_clearance.js` (72-step orbital sweep at 5° + hand open/grip poses).

### Pass 3 — Animations, Separate VFX, Validation & Export (`v0.4`)
- Author all core and combat clips with `snapping: 20`, cleanly separated into `windup` / `active` / (`collapse`) / `recovery` matching `docs/ABILITIES.md`, with secondary inertia on hair, cloth, and orbitals.
- Keep temporary magical geometry (claws, spheres, shields) and 2D RGBA effects in separate files under `art/workbench/vfx/` & `art/exports/vfx/` — NEVER merge temporary abilities into the boss's permanent geometry.
- Re-open the saved `.bbmodel` in Blockbench and run `geckolib_validate_model(include_animations: true)` -> require **`valid: true, errors: 0, warnings: 0`**.
- Export via Blockbench MCP (`geckolib_export_model`, `geckolib_export_animations`) to `art/exports/geo/` and `art/exports/animations/`, copy final textures & `masks/` to `art/exports/textures/`, and update `art/workbench/README.md`, `ROADMAP.md`, and `CHANGELOG.md`.

## 3. Quick Quality Gate Checklist

Before handing off or committing any version:
- [ ] Re-opened `.bbmodel` in Blockbench passes `geckolib_validate_model` with **0 errors, 0 warnings**.
- [ ] Checked `front`, `side`, `back`, `angle` (3/4), `face` (front + 3/4), `hands`, and isolated ornaments.
- [ ] `verify_masks.py` passes (512×512 RGBA, zero channel overlap, exact composite pixel sums).
- [ ] `sweep_clearance.js` confirms no clipping on 72-step orbital rotation and 5 key animation timestamps.
- [ ] Original `art/references/` and prior `v0.N` folders untouched; no push until explicitly requested.
