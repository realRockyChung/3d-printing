# Golden Keshig jetbike rider, Chinese-marine restyle (32 mm, for resin printing)

A White Scars "Golden Keshig" jetbike rider for Horus Heresy, restyled after the
owner's own concept art (`refs/chinese_marine_concept.jpg`). The rider is built
as **separate STL parts** that are glued after printing, sized to mate with the
owner's Golden Keshig STL library and to sit on the library's Shamshir jetbike.

This README is the hand-over for any Claude session picking the project up.
Read it before touching anything. `CLAUDE.md` holds the short list of standing
rules; `keshig-rider-build-plan.md` is the long history.

## Status on 2026-12-19

The rider is **finished and print-ready as nine parts**. Nothing is in progress.
Nothing has been test-printed yet.

![rider](exports/preview/FINAL_rider_sheet.png)
![on the bike](exports/preview/FINAL_bike_sheet.png)

**Next phase, requested 2026-12-19, not started:** more poses for the rider,
after four target images kept locally in `refs/pose_targets/` (glaive raised
overhead, glaive couched, curved blade swept back, banner bearer). It needs:
weapons and banners modelled as their own parts; legs reposed so the feet rest
on the Shamshir's pedals and the legs fit the bike in each pose; arms reposed
to match. The target images also show a cape and a dragon-head prow on the
bike; whether those are wanted is not settled. Mock-ups go to the owner before
anything is built.

Decided for the first (seated, hands-on-bars) pose:

- **No weapons on this pose.** A sheathed sword at the hip does not fit (the skirt, leg and
  bike block every seat that touches the body). The owner had the weapon files
  removed from the print set.
- **No hanging back cape.** The bike's rear cowl stands 2.6–4.5 mm behind the rider's back
  and is taller than his head, so a cape is hidden. The owner dropped it.
- **No front tabard.** Removed so the rider can sit; only the side skirts stay.

## The print set: `exports/print-set/`

All nine files are watertight (0 non-manifold edges, 0 open edges). Sizes in mm.

| File | What it is | Size (x × y × z) | Triangles | Volume mm³ |
|---|---|---|---|---|
| `01_Legs_GoldGreaves.stl` | Library legs (pose 1) with gold shin crests and toe caps; lightning removed | 24.74 × 23.68 × 14.50 | 806,842 | 1612.6 |
| `02_Torso_DragonChest.stl` | Library torso 1 with dragon-head chest emblem and dragon belt buckle | 13.64 × 12.09 × 11.29 | 469,416 | 876.6 |
| `03_Head_ChineseMarine.stl` | Helmet from the concept art, neck plug like the library heads, plume lifted 35°, tail tip thickened | 11.07 × 7.56 × 13.75 | 902,032 | 218.2 |
| `04_Arm_Left_DragonVambrace.stl` | Library control arm (pose 1, left), lightning bolt replaced by the buckle dragon | 16.48 × 6.34 × 7.89 | 204,138 | 200.7 |
| `05_Arm_Right_DragonVambrace.stl` | Same, right | 16.48 × 6.38 × 7.90 | 204,222 | 200.7 |
| `06_Shoulderpad_LEFT_DragonRiveted.stl` | Riveted pad with dragon facing outwards | 10.20 × 5.05 × 8.14 | 600,000 | 88.5 |
| `07_Shoulderpad_RIGHT_DragonRiveted.stl` | Mirror of 06 | 10.20 × 5.05 × 8.14 | 600,000 | 88.5 |
| `12_Tasset_LEFT_Lamellar.stl` | Side skirt (scale lamellar, gold frame, fringe); glues to the left leg | 7.1 × 5.3 × 8.3 | 678,004 | 28.8 |
| `13_Tasset_RIGHT_Lamellar.stl` | Mirror of 12 | 7.1 × 5.3 × 8.3 | 678,004 | 28.8 |

Numbers 08–11 are unused on purpose (they were the weapons and the front tabard).

Photos of every part on its own: `exports/preview/PARTS_1_legs_torso_head.png`,
`PARTS_2_arms_pads.png`, `PARTS_3_skirts.png`.

### Dragon arms for the whole library: `exports/arms-dragon/`

The same dragon vambrace applied to all 13 library arms (6 empty arms, control
arms for poses 1–4). Same sizes and volumes as the originals, all watertight.
Empty Arms 1 and 2 are right arms, 3–6 are left arms.
Sheets: `exports/preview/ARMS_dragon_sheet_a.png`, `ARMS_dragon_sheet_b.png`.

## What is in this repo, and what stays on the owner's Mac

This repo is public, so it carries only the owner's own work.

| In the repo | Not in the repo (local project folder only) |
|---|---|
| `exports/print-set/` — the nine parts | `stl-library/`, `stl-library-final/`, `stl-library-repaired/` — the third-party Golden Keshig library and the Shamshir jetbike |
| `exports/arms-dragon/` — 13 dragon arms | `scenes/*.blend` — Blender scenes; they embed library meshes, and two are over GitHub's 100 MB limit |
| `exports/preview/` — a few final sheets | `exports/work/` (4 GB of intermediates), `exports/meshy/` (raw Meshy downloads), `exports/variants/` (earlier and alternative versions, 1.1 GB) |
| `scripts/` — every Blender/Python script used | `refs/pose_guides/jade_lancer_riding_ref.png` — a product photo used only as a pose reference |
| `refs/` — the concept art, crops, dragon designs, prompts | the Meshy API key (`~/.config/meshy/api_key`) |

Consequence: **the scripts only run in the local project folder**, where the
library, scenes and work files exist. A fresh clone can read, inspect and
re-export the finished STLs, but cannot rebuild parts from scratch.

`exports/variants/` (local) keeps every superseded version the owner asked to
save: earlier heads, the 12 mm library-size pads, older skirts, the plain
library legs, the original lightning arms, and so on. Look there before
regenerating anything.

## How the owner wants the work done

These came from direct corrections. Follow them.

1. **Ask before every Meshy credit spend**, each time. An earlier yes does not
   carry over. Image-to-3D costs 25 credits, image-to-image 6.
2. **Show an image or mock-up first**, and get a yes, before building or
   installing anything in 3D.
3. **Style source is the owner's own concept art.** Make the rider look like
   it. Do not invent ornament.
4. **Separate parts, library sizes.** Every part is its own STL and must mate
   with the library parts. Detail must be as crisp as the library STLs.
5. **Shoulder pads are the one size exception:** 10.20 × 5.05 × 8.14 mm (85% of
   the library pad), taken from the owner's photo of a painted rider. Do not
   go back to the 12 mm library size.
6. **Centre ornament on the part's own mirror plane** (shin crest on the shin,
   toe cap on the foot), and show square-on views to prove it.
7. **An add-on belongs to one part.** The skirts seat on the legs only and stay
   clear of the torso, because torso and legs are separate prints.
8. **Pads sit on top of the shoulders and tilt with the arms.** They are not
   sunk into the torso.
9. Reference photos of commercial models (the Jade Lancer photo, photos of
   painted jetbike riders) are pose and size references only. Do not copy them
   and do not upload them to Meshy.

## Conventions

- **Units:** millimetres, 1 Blender unit = 1 mm.
- **Scene frame:** the rider faces +X, Z is up, the rider's left is +Y.
- **Two file frames.** Head and skirts are saved in the scene frame. Legs,
  torso, arms and pads are saved in the library's own file frame, so they drop
  in wherever the library part does. `scripts/assemble_printset.py` poses them.
- **Pads:** `07` is `06` mirrored in file y about y = −3.8233.
- **Scene objects** in `scenes/rider-printset.blend`: `Legs_Pose1`, `Torso_1`,
  `Arm_L`, `Arm_R`, `03_Head_ChineseMarine`, `06_Shoulderpad_LEFT`,
  `07_Shoulderpad_RIGHT`, `12_Tasset_LEFT`, `13_Tasset_RIGHT`.
- **The bike** lives in `scenes/rider-on-shamshir.blend` as objects named
  `Bike_*`. After linking them into another scene, add them to the scene
  collection and call `view_layer.update()` before reading `matrix_world`;
  otherwise the bike appears about 100 mm away.

## Tools

- **Blender 5.3.1**, run headless: `blender --background --python scripts/x.py -- args`.
- numpy exists only inside Blender's Python. The system `python3` has none.
- Scripts find the project root from their own location (`_ROOT`), so they work
  wherever the project folder is.
- Long jobs: start them detached with output to a log, then poll the log.
- **Meshy** (image-to-3D): `scripts/meshy_image_to_3d.py`,
  `scripts/meshy_image_to_image.py`. They read the key from
  `~/.config/meshy/api_key` themselves. Never print, log or copy that key.

## Scripts worth knowing (`scripts/`)

There are about 120 scripts; most are one-off steps kept as a record. Names
ending `_rejected` or carrying an old version number are superseded.

| Script | Use |
|---|---|
| `hf_boolean.py` | Shared helpers: `stats(obj)` → (triangles, non-manifold edges, open edges, volume), `boolean`, `graft`, `hf_solid` (solid from a height field) |
| `assemble_printset.py` | Rebuilds `scenes/rider-printset.blend` from `scenes/rider-only.blend` plus the print-set STLs; prints a clash count per part |
| `render_final_sheet.py` | Audits every print-set file and renders the `FINAL_*.png` sheets |
| `render_part_photos.py` | One part at a time, three angles each |
| `img_hstack.py`, `img_vstack.py` | Join images side by side or top to bottom |
| `bike_clearance.py` | Rider against the Shamshir |
| `fix_nm_edges.py`, `roundtrip_fix.py` | Repair stray non-manifold and open edges after a boolean |
| `arm_register.py`, `arm_chirality.py`, `vambrace_dragon_any.py` | Find the vambrace plate on any library arm and swap the bolt for the dragon |
| `pad_install_scaled.py` | Turn a posed left pad back into the pad file frame and write 06 and 07 |
| `plume_lift.py`, `plume_thicken.py`, `plume_voxel.py`, `head_decimate.py` | Plume pose, tip thickening, thin-feature measure, helmet decimation |
| `make_tassets_photo_v9.py` | The installed side skirts |
| `legs_*.py`, `torso_dragon_graft.py` | Leg ornament and torso emblem grafts |
| `cape_room_check.py` | Room behind the rider on the bike (the measurement that ruled the cape out) |

## Before calling a part done

1. Watertight: 0 non-manifold edges, 0 open edges (`HB.stats`).
2. Size and volume match what the part replaces (or the table above).
3. `assemble_printset.py` clash count is 0 for the part. The skirts report 15
   and 1 vertices; that is a known false alarm of that test.
4. `bike_clearance.py`: the legs touch the saddle by 0.14 mm, the same as the
   untouched library legs; hands rest on the bars (0.02 mm). Anything else
   should clear.
5. Render it and look at it. Then show the owner.

## Known rough edges

- Plume tail tip: thickened by about 0.1 mm, but 25% of the last tenth is
  still thinner than 0.3 mm, and the finger ends are slightly faceted. It is
  the part most likely to fail in print.
- Some dragon arms show a faint outline of the old lightning bolt (a step of a
  few microns).
- Pad size comes from reading a photo and could be off by about 0.7 mm.
- `scripts/pad_clearance.py` is stale. `keshig-rider-build-plan.md` stops at
  section 26 and is out of date after that (skirts v9, plume, pad resize, arms,
  weapons and cape are recorded only here).
