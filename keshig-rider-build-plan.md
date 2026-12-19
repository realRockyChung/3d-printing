# Golden Keshig Rider — Build Plan

Target: a White Scars / Golden Keshig rider matching the concept art, scaled to the
existing Golden Keshig rider bodies, seated on a **Scimitar** jetbike.

---

## 0. Blockers to clear before anything else

### 0.1 Most of your STL library is not actually on disk

Files in `~/Dropbox/STL/White Scars/WHGKJTCV/` are **0-byte Dropbox placeholders**
(`com.dropbox.placeholder` xattr). Reading them does not hydrate them.

Only **4 of 74** STLs are real:

| File | Size |
|---|---|
| `Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 1.stl` | 12.8 MB |
| `Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 3.stl` | 14.4 MB |
| `Shamshir Jetbike/Shamshir Jetbike Front fixed.stl` | 28.2 MB |
| `Shamshir Jetbike/Shamshir Jetbike Back fixed.stl` | 13.0 MB |

**Everything else is empty** — including `Golden Keshig Mk3 Torso 1.stl` and
`Torso 2.stl`, all heads, all shoulder pads, all arms, every weapon, and 3 of the
5 jetbike parts.

**Fix:** Finder → right-click the `WHGKJTCV` folder → *Make Available Offline*.

Until that happens the torso cannot be measured, so every torso number below is
inferred rather than measured.

### 0.2 You have no 3D software installed

`/Applications` has no Blender, no sculpting app, no slicer. Homebrew *is*
installed at `/opt/homebrew/bin/brew`, so setup is quick.

### 0.3 You have the Shamshir, not the Scimitar

The library ships the **Shamshir** jetbike (the Legion-specific White Scars bike).
You said Scimitar. If your Scimitar is the physical GW/Forge World kit, there is
no digital copy here — you will have to measure the saddle with calipers and fit
to those numbers.

---

## 1. Measurements taken

### Legs Pose 1 — the seated/riding pose

```
Bounding box   24.74 (fore-aft, X) x 23.41 (knee-to-knee, Y) x 14.68 (tall, Z) mm
Triangles      255,922
Hip mating plane (top)   ~15.8 mm wide x ~12.8 mm deep
Feet (bottom)            ~18 mm apart, nearly flat
Symmetry plane           Y = -1.06
```

Low and splayed — legs forward, hips and feet at nearly the same height. This is
the reclined riding pose.

### Legs Pose 3 — more upright

```
Bounding box   16.44 (X) x 24.47 (Y) x 23.03 (Z) mm
Triangles      288,654
```

Taller, tucked, feet lower. A different riding attitude, same hip interface.

### Shamshir jetbike

```
Front   57.70 x 39.21 x 25.55 mm
Back    24.65 x 17.60 x 32.37 mm
```

### The useful discovery: everything shares a centerline

Legs Pose 1, Legs Pose 3, and both jetbike parts are all symmetric about
**Y ≈ -1.05**. The whole set was exported pre-aligned in one scene.

**Keep every new part on Y = -1.05 and the assembly drops together with no
guesswork.** Do not re-center anything on import.

### The Meshy AI model

```
Bounding box   36.28 (X) x 52.76 (Y) x 50.00 (Z) mm, Z up
Triangles      1,317,394  (3.95 M vertices)
Waist pinch    Z ~19.4, minimum lateral ~14.8 mm
Head + plume   above Z ~38, tapering to a point at Z = 50
```

Two things to know about it:

- **The body is not centered.** The core sits around Y ≈ +7 to +9. The 52.76 mm
  Y span is almost entirely one outstretched arm reaching to Y = -26 (a ~5 mm
  diameter limb) plus a thin wisp at Y = +26. The torso itself is much narrower
  than the bounding box suggests.
- **1.32 M triangles is unworkable.** Decimate before you do anything else.

---

## 2. The core problem: the Meshy model will not uniform-scale

There are two ways to scale it onto your legs, and they disagree badly.

**Option A — match the waist to the leg socket**
`15.76 / 14.79 = 1.066x` → figure becomes ~53 mm tall, with ~32.6 mm of torso
and head above the waist. A seated Heresy marine needs roughly **21 mm** above
the hip. That is about **1.5x too tall.**

**Option B — match the seated height**
`21 / 30.6 = 0.686x` → the waist shrinks to ~10.1 mm against a 15.8 mm socket.
**Far too narrow.**

**Root cause:** Meshy gave it roughly human proportions. A Heresy marine is
short-waisted, barrel-chested, wide-shouldered, small-headed. No single scale
factor reconciles the two.

This is a **re-proportioning job, not a scaling job.** Concretely: compress the
torso between waist and shoulders by about a third, widen the chest, shrink the
head.

---

## 3. Software to install

### Essential — free

```bash
brew install --cask blender
```

Blender is the one piece you cannot skip: cutting, booleans, decimation,
re-proportioning, hollowing, pinning. Enable the bundled **3D-Print Toolbox**
add-on (Preferences → Add-ons) for manifold checking.

**Slicer — pick by printer:**
- **Resin (strongly recommended for this model):** Lychee Slicer (free tier) or
  Chitubox. At this scale, 1 mm gold trim and a topknot need resin; FDM cannot
  resolve them.
- **FDM:** `brew install --cask orcaslicer`

### Strongly recommended — paid, optional

- **Nomad Sculpt** (iPad, ~$20). Best money-per-result on this list for the
  organic parts — plume, tabard folds, purity seals. Blender's sculpt mode can
  do it, but Nomad is far more pleasant at this scale. Worth it if you have an iPad.
- **ZBrush / ZBrushCoreMini** — if you already know it, use it instead.
- **Plasticity** or **Fusion 360** (free for hobby) — only if you want crisp
  hard-surface gold trim. Usually easier sculpted as bevels.

**Skip:** Meshmixer (abandoned), Maya, Houdini. Overkill or dead.

### Hardware

- **Resin printer**, 2K mono LCD or better (~35 µm XY or finer). Elegoo Mars 5,
  Anycubic Photon Mono, etc. The trim lives or dies on pixel size.
- **Wash & cure station**, IPA, nitrile gloves, respirator. Resin is a
  sensitizer — do not skip PPE.
- **Digital calipers (~$20).** A hard requirement, not a nice-to-have, especially
  for fitting the physical Scimitar saddle.
- **0.9 mm brass rod** for pinning.
- **2 x 1 mm magnets** if you want the rider removable from the bike.

---

## 4. Workflow

### Phase 0 — References straight
1. Hydrate the Dropbox folder.
2. Decide the bike. The two hard constraints are **saddle width** and
   **hip-to-footpeg distance**. Caliper them if the Scimitar is physical.
3. Confirm scale against the real torso once hydrated. As a rough check, a
   Heresy Mk3 marine is roughly 34–36 mm foot to top of helmet standing, with a
   15–16 mm waist — but verify against `Torso 1.stl` rather than trusting that.

### Phase 1 — Build from the legs up
- Import `Golden Keshig Mk3 Legs Pose 1.stl`. **Do not move it.** It is your origin.
- Import `Torso 1.stl` and note exactly where it mates.
- The Keshig torso is your proportion template. Check every sculpted part against
  its silhouette.

### Phase 2 — Harvest parts instead of sculpting

Reading the concept art against your library, most of the figure already exists:

| Concept art element | Library part |
|---|---|
| Mk3 "Iron Armour" torso | `Golden Keshig Mk3 Torso 1/2.stl` |
| **Shoulder pads** | `White Scars Mk3 Shoulderpad.stl`, `Golden Keshig Special Shoulderpad.stl` |
| Helmet | `Golden Keshig Mk3 Head 1/2.stl` |
| Power sword at hip | `WS Power Sword Holster.stl` + `WS Power Sword.stl` |
| Bolt pistol, right hand | `Bolt Pistol With Hand.stl` |
| Arms | `Golden Keshig Empty Arms 1–6`, or pose-matched Control Arms |
| Tabard plates, pouches | `Golden Keshig Bike Plate.stl`, `Biker Bag 1–5.stl` |

**That is roughly 80% of the figure.**

Genuinely needs sculpting from scratch:
- **The red plume / topknot** — the signature element, and the main sculpt job
- The chest aquila, if the Keshig torso lacks one
- Gold filigree on the pauldrons
- Muzzle flash — *recommend skipping*; it rarely prints cleanly and reads oddly
  in hand

### Phase 3 — If you keep the Meshy model as a base

1. **Decimate** 1.32 M → ~150–200 k tris (Decimate modifier, Collapse, ratio ≈ 0.12).
2. **Recenter** the body core from Y ≈ +8 onto Y = -1.05.
3. **Cut at the waist** with a boolean plane. Discard its legs entirely — you are
   using the Keshig legs.
4. **Re-proportion** (the real work): scale the torso to ~0.7 in Z only, then
   widen X/Y to ~1.05. Compare against the Keshig torso silhouette constantly.
5. **Replace the shoulder pads outright.** Do not try to repair AI-generated
   pauldrons — boolean them off and drop in `White Scars Mk3 Shoulderpad.stl`.
   AI meshes give lumpy, asymmetric, undercut pads with no crisp rim; the library
   pads are clean, symmetric, correctly scaled, and already match the armour mark.
   Fastest fix *and* the best-looking one.
6. **Scale uniformly** so the cut waist matches **15.8 x 12.8 mm**.

### Phase 4 — Assembly and print prep
- **Pin everything.** 1.0 mm holes for 0.9 mm brass rod at neck, shoulders, waist.
  Friction fits fail at this scale.
- Print rider and bike separately. A 2 x 1 mm magnet in the saddle is worth it.
- Run **3D-Print Toolbox → Check All**. Non-manifold edges and zero-area faces are
  routine in AI meshes and will corrupt the slice.
- Orient ~30–45° leaning back. Supports on the back and under the tabard —
  **never on the face or the aquila.**
- 0.03 mm layers, medium-light supports, 0.3–0.4 mm tips.

### Phase 5 — Iterate physically
Print the **torso alone** at final scale and offer it up to the legs and the bike
before committing to a full print. Budget 2–3 test prints. That is normal, and far
cheaper than finding a 1 mm error after a 6-hour run.

---

## 5. Recommendation

**Kitbash from the library. Use the Meshy model as silhouette reference only,
and possibly for the plume.**

The library parts are already the right scale, already share a centerline, already
match the armour mark, and already include the exact shoulder pads you are
unhappy with. Re-proportioning an AI base into a convincing Mk3 marine torso will
take longer than assembling one from parts purpose-built for this bike.

---

## 6. Open questions

1. **Hydrate the Dropbox folder** so the torso, heads, pads and arms can be measured.
2. **Scimitar saddle dimensions** — digital file, or caliper measurements?
3. **Resin or FDM?** And do you have an iPad (for Nomad)?
4. **Pose 1 or Pose 3 legs?** Pose 1 is reclined, Pose 3 upright.

---

## 7. Which machine

**Do the work on the MacBook Pro.** Measured specs:

```
MacBook Pro 18,3 — Apple M1 Pro
CPU   10-core (8P + 2E)
GPU   14-core, Metal 4
RAM   16 GB unified
Disk  776 GB free
```

That is comfortably enough. Blender's Metal backend is well optimised on M1 Pro,
and a 32 mm miniature is a small scene. Sculpting, retopo and boolean work are
interactive and GPU-bound, so the headless mini is the wrong place for them.

**The one pressure point is RAM.** 16 GB unified is fine *after* you decimate the
Meshy mesh. At the full 1.32 M triangles, plus a multires sculpt layer on top,
16 GB gets tight. So decimate first (Phase 3.1), then sculpt — do not sculpt on
the raw import.

**Use the Mac mini as a batch worker**, if at all, for non-interactive steps:

```bash
blender --background scene.blend --python decimate.py
```

Decimation, booleans/cuts, and slicer CLI runs all work headless. But splitting
the workflow adds file-shuffling overhead for maybe a few minutes saved — only
worth it if the mini is substantially faster than the M1 Pro. If it is, screen-share
into it and work there instead of splitting.

---

## 8. Setup status — 2026-12-18

### Installed
- **Blender 5.3.1** via Homebrew → `/Applications/Blender.app`, CLI at
  `/opt/homebrew/bin/blender`. Verified working headless.

### Still to do
- **3D-Print Toolbox.** No longer a bundled add-on — since Blender 4.2 it lives on
  the Extensions platform, and Blender ships with **Online Access disabled**.
  To install: *Blender → Settings → System → ✅ Allow Online Access*, then
  *Get Extensions* → search "3D-Print Toolbox" → Install.

### Base scene built
`scenes/keshig-base.blend`, generated by `scripts/build_scene.py`. Contains the
4 hydrated reference parts, **locked** (`hide_select`) in a
`REFERENCE_do_not_move` collection, plus empty `WIP_torso`, `WIP_sculpt` and
`EXPORT` collections. Scene units are millimetres.

Rebuild any time with:

```bash
blender --background --factory-startup --python scripts/build_scene.py
```

### Centreline confirmed by Blender

Independent re-measure inside Blender matched the raw STL parse to 3 decimals:

| Part | Y centre |
|---|---|
| Legs Pose 1 | -1.056 |
| Legs Pose 3 | -1.035 |
| Shamshir Front | -1.052 |
| Shamshir Back | -1.052 |

All four agree within **0.02 mm**. `Y = -1.05` is the assembly centreline — build
everything on it.

### Hydration — still blocked

Re-checked after the "Make Available Offline" attempt: **still 4 of 72 files.**
`Golden Keshig Mk3 Torso 1.stl` remains a 0-byte placeholder. Nothing in
`Bits And Weapons`, `Heads`, `Shoulderpads`, `Empty Arms` or `Control Arms` has
come down.

Note `~/Dropbox` is a plain folder on the data volume, i.e. the **legacy** Dropbox
sync engine, not the macOS File Provider under `~/Library/CloudStorage`. Reading a
placeholder does **not** hydrate it on that engine — it just returns 0 bytes, which
is why `cat` silently succeeded and changed nothing.

---

## 9. CORRECTION — the real mating plane (supersedes §2)

The torso hydrated, and measuring it **invalidates the scale analysis in §2.**
That section assumed the hip interface was 15.8 mm wide. It is not.

### Torso 1, measured

```
Bounding box   13.315 (X, fore-aft) x 12.089 (Y, wide) x 11.287 (Z, tall) mm
Triangles      130,200      Volume 871.3 mm3
Y centre       -1.053       (matches the library centreline again)
```

### The actual mating surfaces

Found by clustering coplanar faces — these are real flat cuts, not inferred:

| Part | Flat face | Z | Footprint (X x Y) | Area |
|---|---|---|---|---|
| **Torso 1** | normal (0,0,**-1**) — faces down | 134.78 | 8.77 x **8.52** mm | 40.7 mm² |
| **Legs Pose 1** | normal (0,0,**+1**) — faces up | ~149.95 | 7.18 x **8.45** mm | 35.8 mm² |

The Y extents are near-identical — torso `-5.54..2.98`, legs `-5.36..3.09`, both
~8.5 mm wide and both centred on Y ≈ -1.2.

**These two parts are cut to mate directly at 1:1. No scaling between library parts.**

### Where §2 went wrong

The legs' topmost slab *is* 15.76 mm wide — but that is the **hip armour / tasset
flare**, not the joint. The actual flat mating face inside it is only **8.45 mm**.
The torso's lower edge nests down between the hip plates; it does not sit on top
of them.

### Revised Meshy scale factor

Rebuilding the calculation on the true 8.5 mm interface:

| Landmark | Meshy (core, excl. arms) | Target | Implied scale |
|---|---|---|---|
| Waist width | ~15.5 mm | 8.5 mm | **0.55** |
| Waist depth | ~25.4 mm | 13.3 mm | **0.55** |
| Waist → top of head | 30.6 mm | ~19 mm (torso 11.3 + helmet ~8) | 0.62 |

Width and depth agree independently at **≈ 0.55**, which is a good sign.

**So the earlier "1.5x too tall, cannot be uniformly scaled" conclusion was wrong.**
At 0.55 the Meshy torso comes out roughly 11% *short*, not 50% too tall. That is a
minor stretch, not a rebuild. Uniform scaling is viable after all.

Caveat: the Meshy core widths are estimated from slice histograms, since the mesh
is one blob and bounding boxes at any height are contaminated by arms and tabard.
Treat 0.55 as a **starting value**, then cut the torso at the waist and scale until
the cut cross-section matches **8.5 mm (Y) x ~8.8 mm (X), centred Y = -1.2**.
That footprint is the thing that has to be right.

### Printability — all hydrated parts are clean

| Part | Tris | Non-manifold | Loose verts | Holes | Volume mm³ |
|---|---|---|---|---|---|
| Legs Pose 1 | 255,922 | 0 | 0 | 0 | 1604.5 |
| Legs Pose 3 | 288,654 | 0 | 0 | 0 | 1630.2 |
| Torso 1 | 130,200 | 0 | 0 | 0 | 871.3 |
| Shamshir Front | 563,164 | 0 | 0 | 0 | 12113.7 |
| Shamshir Back | 260,998 | 0 | 0 | 0 | 4641.0 |

All watertight. Re-run with `blender --background --python scripts/check_meshes.py`.

---

## 10. Dropbox hydration — why the shell can't do it

I triggered a read on all 67 placeholders and polled for 3 minutes. **Zero
movement** (still 5/72). Here is why, with evidence:

| Check | Result |
|---|---|
| Kernel extensions | none loaded |
| System extensions | none |
| File Provider `com.getdropbox.dropbox.fileprovider` | **present but NOT enabled** |
| `com.getdropbox.dropbox.garcon` (Finder integration) | enabled (`+`) |
| `com.getdropbox.dropbox.TransferExtension` | enabled (`+`) |
| `~/Library/CloudStorage/` | empty |
| `~/Dropbox` | plain folder on the data volume |
| Dropbox CLI | does not exist on macOS |

Dropbox 282.4.9012.

**Conclusion:** there is no filesystem-level hydration hook on this machine. The
File Provider extension — the component that would turn a `read()` into a
download — is installed but switched off, and the legacy kernel extension is gone
(deprecated on Apple Silicon). So reading a placeholder returns 0 bytes and
**never queues a download.**

That also explains Torso 1: it did not come down because I `cat`-ed it. It came
down because it was requested through the Dropbox app itself.

### The fix — must be done in the UI

1. Finder → `~/Dropbox/STL/White Scars/WHGKJTCV`
2. **Right-click the folder → "Make Available Offline"** (do the whole folder,
   not individual files)
3. Watch the Dropbox menu-bar icon for progress

If that menu item is missing, the Finder integration is off:
*System Settings → General → Login Items & Extensions → Finder Extensions →
enable Dropbox*. (`garcon` reports enabled, so it should be there.)

**Alternative, often faster for a bulk pull:** dropbox.com → navigate to the
folder → *Download as .zip*, then unzip over the local copy.

**Worth fixing properly:** enabling the File Provider extension would move the
folder to `~/Library/CloudStorage/Dropbox` and make on-demand hydration work
from any app — including the shell. Migration is a Dropbox-app-level change
though, so decide that separately rather than mid-project.

### Still needed for the kitbash

Priority order once hydration runs:

1. `Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl` ← the shoulder-pad fix
2. `Golden Keshig Shoulderpads/Golden Keshig Special Shoulderpad.stl`
3. `Golden Keshig Heads/Golden Keshig Mk3 Head 1.stl` / `Head 2.stl`
4. `Golden Keshig Empty Arms/` (6 files) and `Control Arms For Pose 1/`
5. `Bits And Weapons/Bolt Pistol With Hand.stl`, `WS Power Sword*.stl`
6. `Golden Keshig Mk3 Torso 2.stl` (the alternate torso)

---

## 11. Full library downloaded and audited

The shared link worked. **330 MB, 72 STLs, all present, none zero-byte.** The zip
contained only `.stl` files — nothing executable.

Extracted to **`stl-library/`** inside the project, deliberately **not** over the
Dropbox copy: writing real files onto 0-byte placeholders invites "conflicted
copy" duplicates, since the sync engine still thinks they're online-only. All
scripts now point at `stl-library/`. Your Dropbox folder is untouched.

### Head 2 has the crest — biggest sculpt job eliminated

`Golden Keshig Mk3 Head 2.stl` profiles as helmet **plus a swept crest**:

```
Z 73.7–76.8   neck plug, widening into the jaw
Z 76.8–78.6   helmet proper — X 8.4, Y 6.79 (full width)
Z 78.6–80.4   X jumps to 12.4, Y drops to 5.8   <- crest begins
Z 80.4–82.2   X 10.7→7.7,  Y narrows to 2.14    <- thin blade-like fin
Z 82.2–87.1   tapers to a point
```

Above Z ≈ 78.6 it is long fore-aft (up to 12.4 mm) and thin laterally (down to
1.65 mm) — a crest sweeping back, ~8.5 mm tall. **That is the concept art's plume,
already modelled.** §4 listed it as the main from-scratch sculpt; it isn't.

`Head 1` is the same helmet bare (8.09 mm tall, no crest).

### Mating surfaces — measured, not inferred

| Joint | Face | Position | Size |
|---|---|---|---|
| Torso → legs | normal (0,0,−1) | Z 134.78 | 8.76 × **8.52** mm |
| Torso **right** shoulder | normal (0,+1,0) | Y 4.59..4.99 | 5.40 × 5.17 mm |
| Torso **left** shoulder | normal (0,−1,0) | Y −7.10..−6.70 | 6.00 × 2.67 mm |
| Head → torso neck | normal (0,0,−1) | Z ≈ 76.0–76.5 | ~6.6 × 4.3 mm |
| Shoulder pad inner face | normal (0,−1,0) | **Y = −6.79** | 11.70 × 7.05 mm |

The pad's mounting face (Y = −6.79) lands within **0.31 mm** of the torso's left
shoulder flat (Y −7.10..−6.70). **The pads are cut to sit flush on the torso.**

Both pads sit on the **−Y side** as shipped, so they are the same hand — **mirror
one** to make a pair.

```
White Scars Mk3 Shoulderpad   12.00 x 5.94 x  9.57 mm   63,830 tris
GK Special Shoulderpad        12.00 x 6.12 x 11.74 mm   85,374 tris
```

Both watertight. These are your drop-in replacement for the Meshy pauldrons.

### Torso 1 vs Torso 2 are interchangeable

Identical Z (134.78–146.07), identical Y (−7.10..4.99), identical waist cut and
shoulder flats. Only the X profile differs (13.32 vs 13.62). Swap freely.

### Correction to §1 — the centreline claim was too broad

Y ≈ −1.05 holds for **legs 1 & 3, torsos 1 & 2, all 5 jetbike parts, the base and
fly-pole**. It does **not** hold library-wide:

- Weapons sit at **Y ≈ −51** (laid out in a separate plate row)
- Heads at **Y = −9.80**, shoulder pads at **Y ≈ −3.8**
- Control arms are paired left/right at **Y ≈ ±7 to ±11**
- **Legs Pose 2 (−0.44) and Pose 4 (+0.83) are off-centre** — those poses are
  asymmetric, so the bbox centre isn't the symmetry plane

So: body and bike parts drop together on the centreline. Heads, pads, arms and
weapons are plate-laid-out and need manual placement.

### 15 parts are NOT watertight — all weapons

Every body and bike part is clean. The broken ones are all weapons/hands:

| Part | Non-manifold edges / holes |
|---|---|
| GK Thunder Hammer No Hand | **42** |
| WS Power Mace With Hand 1 | 12 |
| Thunder Hammer With Hand 1 | 9 |
| Lance With Hand 2, Saber Holster, Power Mace With Hand 3 | 6 |
| 8 others (Glaive, Saber, Sword, Mace, Hammer variants) | 3 |

Repair before slicing — Blender 3D-Print Toolbox → *Make Manifold*, or just avoid
the worst ones. The bolt pistol and power sword you need for the concept art are
**both clean**.

### Revised scale factor for the Meshy model

Two independent routes now converge:

| Method | Scale |
|---|---|
| Waist width 15.5 mm → 8.5 mm mating plane | 0.55 |
| Waist→head 30.6 mm → torso 11.29 + head ~6.5 | 0.58 |

Use **≈ 0.56** as the starting value, then verify against the cut footprint
(8.5 × 8.8 mm, centred Y = −1.2).

### What still needs sculpting — revised down

Was: plume, aquila, filigree, muzzle flash. **Now just:**

1. Gold filigree on the pauldrons (optional — paint can carry it)
2. Chest aquila, if neither torso has one

The plume, helmet, pads, sword, pistol, arms and tabard plates all exist.

---

## 12. Weapon repair — they were never holed

**Correction to §11.** I reported 15 parts as having "holes" because non-manifold
count equalled boundary-edge count. That reading was wrong, and the first two
repair attempts failed because of it:

- `bmesh.ops.holes_fill` — no effect
- Explicit face creation from the boundary loops — `ValueError: face already exists`

That error was the clue. The face *did* exist; its edges were boundary because
**nothing else connected to it.**

### Actual diagnosis

Every one of the 15 is a **watertight main shell plus floating debris**:

```
Thunder Hammer No Hand    main 62,916 faces  + 15 debris shells (1-12 faces each)
Control Arms Pose 4       main 98,874 faces  +  4 debris shells
Charnabal Saber           main 38,044 faces  +  1 debris shell (1 face)
```

Debris areas run **1e-8 to 2.4e-3 mm²**. A 35 µm print pixel covers 1.2e-3 mm²,
so even the largest speck is about **two pixels**, and most are millions of times
below resolution. Sculpting/export leftovers — invisible, unprintable, but enough
to make a slicer call the mesh non-manifold.

Blender's STL importer also logged `Removed 1 duplicate triangles` on some files,
so a few specks were duplicate triangles the importer de-duplicated into orphans.

### Fix applied

Keep the largest shell, delete the rest, drop orphaned verts, recalc normals.

| Result | |
|---|---|
| Repaired | **15 / 15** |
| Max bounding-box shift | **0.0000 mm** |
| Max volume change | **0.0018 %** |
| Verified by re-import from disk | all 0 non-manifold, 0 boundary, 0 loose, **1 shell** |

No geometry moved. Nothing was filled in or invented — only detached specks removed.

### Folder layout

```
stl-library/            pristine extract from the zip, never modified
stl-library-repaired/   the 15 rebuilt files only
stl-library-final/      <- USE THIS. 57 symlinks to originals + 15 repaired copies
```

`stl-library-final/` is 48 MB rather than 330 MB because unmodified parts are
symlinked, not duplicated. All scripts now point at it.

Re-run any time: `blender --background --python scripts/repair_weapons.py`

**Every part in the library is now watertight and single-shell.**

---

## 13. Assembly built — and the Meshy verdict

`scenes/keshig-assembly.blend`, from `scripts/assemble.py`.

### The torso mate is exact

Torso waist flat driven onto the legs' hip flat by a measured delta:

```
torso delta   X -50.790   Y +0.145   Z +15.170
```

Torso now starts at Z 149.95 — the hip plane, to the millimetre.

### Pad handedness — correcting §11

§11 said "both pads sit on the −Y side as shipped." More precisely: the pad's
flat is at its local **Ymin (−6.79)** with the body on the **+Y** side. So as
shipped it is the **RIGHT** pad — flat against the torso's +Y shoulder, body
outboard. The left pad is that mirrored in Y about the centreline.

Placing them unmirrored (my first attempt) drove both pads *inboard*, overlapping
each other across the torso.

```
Torso    Y  -6.95 ..  5.14
Pad_L    Y -12.89 .. -6.95     flat exactly on the torso's -Y face
Pad_R    Y   5.13 .. 11.07     flat on the +Y face
```

**Shoulder span 23.96 mm** — right for a Heresy marine (~22–25 mm).

### Assembled stack

```
Legs_Pose1       Z 136.07 .. 150.75
Torso_1          Z 149.95 .. 161.24      <- waist exactly on the hip plane
Pad_L / Pad_R    Z 150.95 .. 160.52
Head_2           Z 157.99 .. 171.37      (plugged ~3.2 mm into the neck)
```

**Total seated height 35.3 mm**, feet to crest tip. Correct for the scale.

Head and pad placement in X/Z is centred on the measured shoulder and neck flats
— exact in Y, eyeball in X/Z. Nudge in the viewport if the pauldrons sit high.

### The Meshy model does not fit — final answer

Measured in the actual assembly, not from slice histograms:

| | Above the hip plane |
|---|---|
| Keshig stack (torso + head) | **21.42 mm** |
| Meshy at 0.56 | **17.13 mm** |

**~20 % short.** Matching the height instead needs 0.70, which makes the waist
~25 % too wide for the 8.5 mm socket. The two constraints cannot both be met.

Estimate history, for honesty:

| Stage | Claim | Basis |
|---|---|---|
| §2 | 50 % too **tall** | wrong 15.8 mm mating width |
| §9 | 11 % too **short** | true 8.5 mm plane, slice histograms |
| §13 | **20 % too short** | measured in assembly |

The direction flipped once the real mating plane was known. The magnitude firmed
up once the parts were actually stacked.

Every landmark gives a different scale — waist 0.49–0.66, head 0.54–0.63, height
0.70 — because the Meshy mesh is one unsegmented blob whose arms and tabard
merge into every cross-section. There is no uniform scale that works.

**Recommendation: use the library kitbash.** It is in the scene now, it fits to
the millimetre, and it is watertight. Keep the Meshy model as a pose/silhouette
reference — it is parked beside the assembly at 0.56 for exactly that.

`exports/meshy_decimated.stl` — 1,317,215 → 179,999 tris, if you want to sculpt
from it anyway.

---

## 14. Print set exported — parts, not one model

No merging; parts are glued after printing. `exports/print-set/`, from
`scripts/export_print_set.py`.

```
01_Legs_Pose1.stl              24.74 x 23.41 x 14.68   1604.5 mm3
02_Torso_1.stl                 13.32 x 12.09 x 11.29    871.3
03_Head_2_crested.stl          12.94 x  6.79 x 13.38    227.7
04_Arm_Left.stl                16.48 x  6.34 x  7.89    200.7
05_Arm_Right.stl               16.48 x  6.38 x  7.90    200.7
06_Shoulderpad_A.stl           12.00 x  5.94 x  9.57    208.0
07_Shoulderpad_B_MIRRORED.stl  12.00 x  5.94 x  9.57    208.0   <- generated
08_BoltPistol_Hand.stl          8.64 x  3.83 x 13.47    147.7
09_PowerSword.stl              30.74 x  2.51 x  6.87     77.0
10_PowerSword_Holster.stl       6.18 x  2.61 x 27.80    100.0
```

All watertight, zero non-manifold edges, correct winding.

### The mirrored pad — and a bug worth recording

Both shipped pads are the same hand, so part 07 had to be generated. First
attempt used `recalc_face_normals` after mirroring and produced **−208.0 mm³**:
inside-out. Mirroring one axis inverts handedness, and `recalc_face_normals`
does not reliably fix that on a multi-shell part.

Correct fix is `bmesh.ops.reverse_faces`. Part 07 now reads **+208.0 mm³**,
exactly matching part 06.

An inside-out STL often slices without complaint and prints as a hollow
inversion, so **always check signed volume is positive after mirroring.**

### Shell counts > 1 are fine

Legs, both pads and the pistol report 2 closed shells — separate solids
(pad + emblem, pistol + hand), not defects. The test that matters is
non-manifold = 0, boundary = 0, signed volume > 0.

### Pad placement

`PAD_Z_LIFT = 4.0` in `assemble.py`. Aligning the pad top to the arm top left it
2.9 mm below the torso top, reading as a slab; +4.0 mm seats it as a dome, 1.1 mm
proud. Found by rendering a sweep (−3.5, −2, 0, +2.5, +4.0 in
`exports/preview/`). Since parts are glued, this is a size sanity-check rather
than a number to hit.

### Also confirmed from renders

- **The torso already carries the chest aquila** — visible in `FINAL_front.png`.
  That was the last item on the sculpt list in §11.
- The Control Arms are modelled with a **bare shoulder boss**, so pads are
  required, not optional (`NOPADS_three_q.png`).

---

## 15. Viewing it — why the scenes looked empty

Measured scene spans:

| File | Span | Why |
|---|---|---|
| `keshig-base.blend` | **288.8 mm** | plate layout, parts scattered X −141..112, Z −131..157 |
| `keshig-assembly.blend` | **69.3 mm** | rider is ±15 mm, but the Meshy model sits out at Y 57 |
| `rider-only.blend` | **35.3 mm** | rider only, centred on origin |

Pressing `Home` in the first two frames mostly empty space, so the rider renders
as a speck. That is the whole explanation — nothing was wrong with the geometry.

**Use `scenes/rider-only.blend`.** 7 parts, nothing else, centred on the origin.
It also carries a `View_Camera`, so `Numpad 0` always gives a framed view even if
Home misbehaves.

Note `blender --background` cannot bake viewport state — region data is not
instantiated without a GUI, so `set_view.py` reports "framed 0 viewports". The
fix had to be scene content, not saved view state.

### Viewing without Blender

`exports/preview/*.png` are orthographic renders — front, side, top,
three-quarter, plus the pad-placement sweep. Regenerate with:

```bash
blender --background --python scripts/render_preview.py
```

That is usually the faster way to check a change than opening the GUI.

---

## 16. Pauldron angle, lamellar tabard, and the Shamshir fit check

### Pauldrons: pitch 45° forward with the arm

Reference: the Warhammer Community photo of the painted Scimitar rider. The
pauldrons **pitch forward with the upper arm** as the rider reaches for the
controls: the rim swings toward the elbow and the emblem still faces outward.

Two failed attempts first, both on the wrong axis. I rolled the pads about
the fore-aft axis, once with the face tipping down and once up, and both left
them as slabs beside the head. Pose 1's arms reach forward only ~15° below
horizontal, so an upright pad can't look right.

`scripts/tilt_pads.py`: pivot at the shoulder joint (centroid of the arm's
shoulder-top region), rotate about **Y** (side-to-side axis), then a grid
search over translation scored by shoulder coverage, clash and gap.

| pitch | cover | clash | gap |
|---|---|---|---|
| 30° | 0.99 | 2.3% | 1.29 mm |
| **45°** | **0.99** | **1.9%** | **0.78 mm** |
| 60° | 0.98 | 0.3% | 0.66 mm |

60° scores best on numbers but reads as a forward-facing shield. **45° chosen
by eye** against the photo. Saved into `scenes/rider-only.blend`;
`PT_FINAL_front.png`, `PT_45_three_q.png`.

**Printing is unaffected.** A pad is rigid, so the angle is set when you glue
it. Parts 06/07 are unchanged. Use the renders as the gluing guide: pad
pitched ~45° forward, hollow cupping the shoulder ball.

### Lamellar tabard — part 11

`scripts/make_tabard.py` → `exports/print-set/11_Tabard_Lamellar.stl`.
Fish-scale lamellar in the Chinese style: rounded-bottom scales in
half-offset rows, each row overlapping the one below like roof tiles. Plain
belt band at the top, a sawtooth hem band and side borders.

- 6.0 × 6.0 mm panel, 5.6 mm deep including the conform
- Back face is **raycast from the actual groin plate** + 0.02 mm, so it keys
  onto the rivets when glued
- Scale relief 0.35 mm, backing min 0.54 mm
- Grid step 0.025 mm (0.05 showed stair-steps on the scale edges)
- 232k tris, 0 NM, 0 boundary, +41.3 mm³ (verified by re-import)
- Hem raised from Z −10.0 to −9.2: the longer version went 0.6 mm into the
  Shamshir saddle; now 0.05 mm

### Shamshir fit check

`scripts/fit_bike.py`, `scripts/render_bike.py` → `scenes/rider-on-shamshir.blend`.

Front, Mid, Back and Control share one assembled frame; the rider sits in a
different frame ~250 mm away. Placed the bike so the grips land in the hands,
then fine-searched for least interpenetration.

| check | result |
|---|---|
| grip span vs hand span | 20.9 vs 20.0 mm — **the rider is designed for this bike** |
| hands → grips | 1.6 mm mean |
| seat → saddle | 0.08 mm min |
| torso, arms | no clash |
| pads | ≤ 0.08 mm |
| tabard | 0.05 mm |
| **head (plume tail) → Back (backrest)** | **1.37 mm** — pitch the head ~8° forward when gluing, or trim the plume tail |
| legs → Mid | 3.1 mm deepest, 119 verts, inner thighs on the saddle sides — dry-fit and sand |

Still the **Shamshir, not the Scimitar**. For the Scimitar I need its STL or
three caliper numbers: saddle width, seat → footrest, seat → handlebar.

---

## 17. Dragon pauldrons

Design: `refs/dragon_pad_design.png` (the user's own design, confirmed).
Parts 06/07 replaced. The old bolt pads are in `exports/work/superseded/`.

```
06_Shoulderpad_A_Dragon.stl            287k tris  NM 0  boundary 0  +213.4 mm3
07_Shoulderpad_B_Dragon_MIRRORED.stl   287k tris  NM 0  boundary 0  +213.4 mm3
```

### Pipeline (`trace_dragon.py` → `strip_bolt.py` → `emboss_dragon.py` → `finish_dragon_pads.py`)

1. **Trace.** Brightness cuts failed: the design is lit from one side, so the
   shaded head and crest are as dark as the lit background. A top-hat filter
   failed too: the gaps between coils are as wide as the body. What worked was
   **region-growing the background** from its dark areas through smooth shading
   (≤7 luma per px). The dragon's sculpted outline is a sharp step that stops
   the growth, and whatever the background can't reach is dragon. Then
   close/open at ~0.1 mm removes features too small to print.
2. **Bolt removal.** The bolt is fused into the pad mesh; the second "shell"
   was a 12-face speck of debris (removed). Fitted a quadratic dome to the
   **bare field only** (inside the arch, bolt excluded): 25 µm rms. Raised
   verts in the bolt area were pressed onto it, so topology is unchanged and
   the pad stays manifold. 2.8 mm³ removed.
   - First tries: a fit over a box that included the border band (300 µm rms),
     then a one-sided fit that sank and cut 21 mm³. Both rejected.
3. **Relief.** One cell per traced pixel, 17.8 µm (finer than a 35 µm print
   pixel). Built on the *fitted dome* and its analytic normal. Hit normals
   from the sanded area point anywhere and sank the first relief into the pad.
   Profile: 0.09 mm crisp edge rising to a 0.30 mm crown over 0.12 mm; keyed
   0.12 mm into the pad. Fit to 94% of the field height, uniform scale.
4. **Handedness.** Head toward +X = **forward** on the rider. B is the
   Y-mirror, so both dragons face forward as mirror images. With the 45° pitch,
   the heads point up-and-forward toward the handlebars.
5. **Swap into the scene.** Pose recovered by a Kabsch fit between the library
   pad and the posed pad (same vertex order): 0.00 µm error.

### Printing notes

- Pad and relief are two overlapping closed shells, unioned by the slicer
  (Chitubox and Lychee both do this). Check the dragon is solid in the
  slicer's layer preview.
- The eye and the body's scale lines are below printable size at 6 mm and
  were dropped from the trace — **paint them**. The head is the roughest part
  of the trace; a pass with a fine sculpt brush would sharpen the jaw and
  horns if you want it crisper.

---

## 18. Meshy dragon pauldrons (replace the traced stamp)

The traced dragon (§17) was a flat-topped silhouette with jagged walls and an
unreadable head. **Rejected by the user.** It's kept in `exports/work/superseded/stamp_dragon/`.

### Meshy setup

- Key in `~/.config/meshy/api_key` (600, outside project/Dropbox), sent only
  in the Authorization header by `scripts/meshy_image_to_3d.py`.
- No Meshy MCP connector exists; the REST API is used directly (v1 — sunsets
  15 Mar 2027; move to v2 before then).
- Balance check is free (`GET /openapi/v1/balance`).

### Run 1 — `exports/meshy/dragon_pad_01a28a88/`

Input `refs/meshy_input_dragon_pad.png` (design cropped to 480², plain bg).
Meshy 7.5, mesh only, `geometry_resolution: 4k`, `image_enhancement: false`,
`should_remesh: false`, STL+GLB. **25 credits (735 → 710).**

Result: 2.89M tris, one shell, watertight. Sculpted coils, claw and tail fins,
rim and bottom band, hollow back. Flame missing; head softer than the design.

### Fit — `scripts/fit_meshy_pad.py`, `scripts/finish_meshy_pads.py`

1. Decimated to 600k (edges still finer than a 35 µm pixel at this size).
2. Back side found by raycasting: rays from −Y travel 638 units into the
   hollow vs 123 from +Y. Rotated 180° about Z (no mirror) → dragon +Y, head +X.
3. Uniform scale to the Keshig width: **12.00 × 5.81 × 10.63 mm** (Keshig
   9.57 tall: this pad is 1.06 mm taller). Flat back on the Keshig mating plane;
   top aligned to the Keshig top.
4. Posed with the 45° Keshig pose (Kabsch, 0.01 µm). Clash before cutting: arm
   0.38–0.76% of verts, 0.79 mm deep.
5. Exact boolean: pad − arm − torso, so it seats flush. 2.2 mm³ removed.

| part | tris | NM | boundary | vol |
|---|---|---|---|---|
| 06_Shoulderpad_A_MeshyDragon | 604,730 | 0 | 0 | +144.5 mm³ |
| 07_Shoulderpad_B_MeshyDragon_MIRRORED | 604,730 | 0 | 0 | +144.5 mm³ |

Scenes: `scenes/rider-meshy-pads.blend` (pads posed, before the cut).

### Library has no cape

Searched the whole library: no cape, cloak or mantle parts. Poses available:
Legs 1–4, Torso 1–2, arm sets for Poses 1–3 (both arms) and Pose 4 (right only),
six empty arms.

---

## 19. Riveted dragon pads (v2) — now in the print set

Design: `refs/dragon_pad_design_v2.png` (user's own; riveted rim, dragon faces
right). **Smooth-rim v1 kept** in `exports/variants/dragon_pad_v1_smooth_rim/`
(STLs, Meshy input, renders), byte-identical to what was exported.

- Input flipped left-right (`refs/meshy_input_dragon_pad_v2_flipped.png`) so
  the head lands forward with the existing pipeline; the mirrored pair still
  contains the design as drawn.
- Meshy run `exports/meshy/dragon_pad_v2_01a28a8e/`: same settings, **25
  credits (710 → 685)**. Kept part of the flame, which v1 lost.
- **Meshy's raw mesh was defective**: 15 non-manifold + 10 boundary edges and a
  1,960-tri fragment (v1's was clean). Fixed by `scripts/voxel_rebuild.py`:
  keep the largest shell, voxel-remesh at 18 µm (below a 35 µm pixel),
  decimate to 600k.
- **Rim notch**: at 45° the forward-bottom corner sat 1.1 mm inside the forearm,
  so the boolean cut notched the visible riveted band.
  `scripts/pad_clearance.py` found the smallest shift that brings the overlap
  under 0.25 mm: **up 0.8, out 0.6, forward 0.3 mm**. Recut; the band is intact.
- **STL round-trip**: files that were clean in memory reloaded with holes.
  Blender's STL reader drops triangles that are degenerate in float32 (corners
  in a line), leaving 3-edge slits no fill can close. `scripts/roundtrip_fix.py`
  welds each slit's middle corner and repeats save → reload until clean.

| part | tris | reloads clean | vol | size |
|---|---|---|---|---|
| 06_Shoulderpad_A_DragonRiveted | 599,960 | yes | +143.6 mm³ | 12.00 × 5.35 × 10.60 |
| 07_Shoulderpad_B_DragonRiveted_MIRRORED | 599,960 | yes | +143.6 mm³ | same |

**Gluing note:** v2 sits ~1 mm higher and further out than the Keshig pad did.
Glue it so the inner hollow rests on the shoulder ball, not pushed down onto
the forearm.

## 20. Chinese-marine parts — plan

See `refs/CHINESE_MARINE_PARTS.md`. Concept art is the user's own
(`refs/chinese_marine_concept.jpg`). Free inputs are ready:

- `refs/pose_guides/` — clay renders of the Keshig torso, head, seated legs
  and the full rider (front / three-quarter / side, white bg)
- `refs/concept_crops/` — helmet and torso crops of the concept art

## 21. Seam lines on the v2 pads (filled)

Meshy carved its CAD outline lines into the pad: hairline grooves 3–8 µm deep,
30–50 µm wide (rim and band centre lines, rim edges). `scripts/flatten_seams.py`
moves each surface point along its normal toward its neighbours, capped at
10 µm total, so grooves that shallow fill in while rivets, edges and the dragon
move ≤ 0.02 mm. Measured: band line 3.3 → 0.2 µm, rim line 6.3 → 1.6 µm. Then
18 µm voxel rebuild + mirror. 06/07 DragonRiveted: 600,000 tris, 0 open edges
after reload, +143.0 mm³. Pre-fill copies: `exports/work/preseam/`.

## 22. Helmet from the concept crop (Meshy run 3, 25 credits → 660 left)

`exports/meshy/helmet_concept_01a28a99/`. Meshy built a **bust** (helmet,
gorget, chest top, both pauldrons, backpack) because the crop showed them. The
dome, quilting, riveted band, flower emblem, topknot and plume are good. **The
face is missing**: in the art the gorget hides the lower helmet, so Meshy
filled eyes-down as solid collar.

Free extraction pipeline (works, reusable for torso/legs):
- `scripts/extract_meshy_head.py`: plane cut + cylinder/back-plane trim +
  keep the piece connected to a seed point
- `scripts/solidify_open.py`: majority-vote ray-parity voxels (X/Y/Z), closed
  shell, shrinkwrap back onto the original detail; robust to holes
- `scripts/fit_meshy_head.py`: yaw from mirror symmetry (28°, ±0.05 mm), scale
  to Keshig helmet width (12.44 µm/unit), crown to Keshig crown, graft Keshig
  neck ball so it seats in the existing torso socket

Result is a **preview only** (`exports/variants/chinese_head_preview_v0/`,
scene `scenes/rider-chinese-head.blend`): no eyes/mouth, flat-cut faceplate.
Fix: Meshy image-to-image of the helmet alone with the face visible, then
image-to-3D on that image.

## 23. Chinese-marine head (in the print set) + pads named by side

**Pads:** the "A" pad (scene object `Pad_R`) actually sits on the rider's
LEFT shoulder (rider faces +X, left = +Y). Renamed in the print set:
`06_Shoulderpad_LEFT_DragonRiveted.stl`, `07_Shoulderpad_RIGHT_DragonRiveted.stl`
(mirror images; dragon faces forward on both). Stored copy:
`exports/variants/dragon_pad_v2_riveted_final/`.

**Head:** §22's preview was wrong to blame Meshy: the face *is* in the mesh;
my cylinder trim and flat cut removed it. Redone (`scripts/extract_head_v2.py`):
- sloped cut under the chin (back z −175 → chin z −335, Meshy units)
- competitive flood: head grown from a core round the head axis, body grown
  from everything > 420 units from the axis; each voxel goes to whichever front
  reaches it first, so the split falls on the contact surfaces, not a plane
- `solidify_open.py` (+ back-only opening, K=2) → 2.2M tris watertight
- `fit_meshy_head_v2.py`: yaw 28° by symmetry; scale 11.06 µm/unit so
  crown-to-chin = Keshig's 6.11 mm; crown at the Keshig crown (12.10), chin at
  the Keshig chin (5.99); **neck connector = Head_2's own ball + ridged ring,
  copied unchanged**, so it seats in the Torso_1 socket like the library heads
  (helmet underside lands 0.04 mm above the ring). Torso clash: none.

`exports/print-set/03_Head_ChineseMarine.stl` (600k tris, reloads clean, rider
frame). Keshig head kept in `exports/variants/keshig_head_2_crested/`.
**Sand:** ~0.3 mm ragged edge at the back end of the riveted band (where Meshy
merged it into the collar).

## 24. Head back repaired; full print-set assembly

- `scripts/repair_head_back_v2.py` (from `exports/work/head_before_edgefix.stl`):
  20 µm voxels; band notch replaced by a smooth membrane patch in
  (angle, height) round the neck axis (98–172°, z 8.38–9.72); thin lower-back
  shelves removed by opening (0.28 mm) on both sides; a neck (r 1.95) fills the
  air gap between Head_2's ring and the sloped helmet underside (hidden by the
  collar); everything outside the zones snapped back to the original surface.
  03_Head_ChineseMarine: 1.2M tris, reloads clean, 163.9 mm³.
  (Mirror-patching was tried and dropped: the helmet's sides aren't symmetric
  enough; patch edges showed.)
- `scripts/assemble_printset.py` → `scenes/rider-printset.blend`: every
  print-set part in rider position (pads posed from their library frame with
  the v2 pose + clearance shift; right pad = mirror about y 0.166). Weapons
  08–10 are **not** placed: they're not in the arms' library frame (150–210 mm
  off) and need a hand fit. Renders: `exports/preview/PRINTSET_*.png`.

## 25. Library sizes, mirrored helmet band, dragon torso + vambraces

- Pads resized per axis to the Keshig pad box (12.00 × 5.94 × 9.57 mm), now posed with the
  library pad pose (no clearance shift). Head resized to the Keshig helmet's widest band
  (depth 8.37, width 6.79 mm; height and Head_2 ball/ring unchanged) —
  `scripts/resize_to_library.py`, `scripts/resize_head_to_library.py`. Pre-resize copies in
  `exports/work/pre_resize/`.
- Helmet back: band, rivets and edge lines continued from the other side as a mirror image
  (`scripts/repair_head_back_v3.py`), blended into the local surface, then resized.
- Meshy (31 credits, 660 → 629): image-to-image `torso_i2i_01a28ad2` (Torso_1 clay render +
  concept → torso with winged dragon head + dragon belt buckle), then image-to-3D
  `torso_dragon_01a28ad2`. Aligned to Torso_1 by scaled ICP (`scripts/torso_align_meshy.py`).
- **Exact-boolean relief graft** (`scripts/hf_boolean.py`): the relief is a masked heightfield
  at 10 µm turned into closed CUT/ADD solids, so every library triangle outside the relief is
  kept as-is (no remesh/decimate of the library part).
  - `02_Torso_DragonChest.stl` (`scripts/torso_dragon_bool.py`): dragon head on the crescent
    between the wings (3 centre rivets removed), dragon buckle 2.68 × 1.79 mm in the waist
    notch above the tabard (0 clash, 19 µm gap). 324k tris, clean.
  - `04_Arm_Left_DragonVambrace.stl`, `05_Arm_Right_DragonVambrace.stl`
    (`scripts/vambrace_dragon.py`): lightning bolt found by a morphological top-hat, filled with
    the vambrace's fitted curved surface, buckle dragon (2.9 × 1.75 mm) embossed along the
    forearm. 204k tris each, clean.
  - Old library parts moved to `exports/variants/keshig_torso_1/`,
    `exports/variants/keshig_arms_lightning/`.

## 26. Crescent-free torso, restored lower helmet, cloud-scroll greaves, lamellar tassets

- **Torso** (`scripts/torso_dragon_bool.py`): crescent removed. Its area is refilled with the
  chest's own shape (quadratic fit + Laplace residual anchored on the plain chest around it);
  the Meshy dragon head is re-based so it stands alone on the plate (no Meshy plateau), scaled
  1.12 about its centre. The bar just above the horns is the collar's own lower lip
  (original library surface), not graft. Remaining contact edges are split by
  `scripts/fix_nm_edges.py`, then `roundtrip_fix.py` → CLEAN, 469k tris, 876.56 mm³. Installed
  as `02_Torso_DragonChest.stl` (the crescent version was not kept).
- **Head** (`scripts/repair_head_bottom.py`): the Meshy bust hid the lower helmet inside its
  collar, so the back only reached full radius from z 8.0. The outline at z 8.0 is carried down
  to z 6.8 with a gentle inward profile (back replaced, sides max-merged so the cheek plates stay),
  a clean Keshig-radius neck between the helmet rim and Head_2's ring. 3.0M tris, CLEAN,
  227.6 mm³. Installed as `03_Head_ChineseMarine.stl`; previous copy in
  `exports/work/head_mirrorfix_installed_prev.stl`.
- **Greaves** (Meshy 31 credits, 629 → 598: image-to-image `legs_i2i_01a28b02`, image-to-3D
  `legs_greaves_01a28b02`). The Meshy scroll relief was too noisy to transfer, so the cloud
  scrolls are drawn as vector paths (`scripts/cloud_motif.py`: a ruyi cloud head for the knees,
  a stem splitting into two cloud spirals with sweeping lower scrolls for the shins).
  `scripts/legs_greaves_graft.py`: per panel (knee/shin × L/R), lightning bolts and slash marks
  are found by top-hat and filled with the plate's fitted surface (coarse-to-fine membrane, so
  wide fills have no rim step); the motif is auto-placed as large as fits clear of rivets,
  rims and creases, and embossed as a 0.17 mm flat-topped band with a 0.04 mm bevel by exact
  boolean (library triangles kept).
- **Tassets** (`scripts/make_tassets.py` → `12_Tasset_LEFT_Lamellar.stl`,
  `13_Tasset_RIGHT_Lamellar.stl`, scene frame like the tabard): framed fish-scale lamellar
  (scales 0.9 × 0.75 mm, roof-tile overlap), gold top band with two rivets, gold hem band with
  a triangle row, a fringe below and a cord knot at the front corner. The front is a smooth
  fitted plate; the back follows the thigh where it is within 1.1 mm and hangs free elsewhere.
