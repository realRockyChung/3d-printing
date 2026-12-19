# Chinese-marine rider parts: images → Meshy → fitted to the Keshig rider

Design source: `refs/chinese_marine_concept.jpg` (user's own artwork).
Goal: torso, helmet and **seated** legs in that style, each as its own part,
each fitting the Keshig mating faces so the arms, pads, tabard and the bike
still fit.

## Why one part per image

Meshy makes **one solid per image**, in the pose the image shows. A whole
figure comes back fused (arms into torso, tabard into legs). Isolated parts on
a plain background come back clean, like the pads did.

The concept art is a striding pose, so:

| part | input to Meshy | why |
|---|---|---|
| **Helmet** | `refs/concept_crops/helmet.png`, or a cleaner restyle (prompt below) | pose doesn't matter for a head; the crop works, but the shoulder pads behind it may get merged in, so the restyle is safer |
| **Torso** | restyle of `refs/pose_guides/torso_three_q.png` | the concept torso is half hidden behind the arms and pistol |
| **Seated legs** | restyle of `refs/pose_guides/legs_seated_three_q.png` | the concept legs are mid-stride; the rider needs the seated Keshig pose that fits the saddle and footplates |

## Free step: make the images (your image tool)

Attach **two images** to each prompt: the clay guide (shape and pose) and
`refs/chinese_marine_concept.jpg` (style). Ask for a plain light-grey
background and no other objects in frame; Meshy reconstructs everything it sees.

**Helmet** — attach `pose_guides/head_three_q.png` + concept art
> Restyle the first image (keep its exact shape, proportions and three-quarter
> view) as the helmet from the second image: polished silver, gold crest piece
> with a flame-lotus emblem on the brow, gold trim, red eye lenses, ribbed
> breathing tubes at the mouth, a red horsehair plume rising from a gold holder
> on top. Helmet only, no body or shoulders. Plain light-grey background, soft
> even studio light, no background shadow, whole helmet in frame.

**Torso** — attach `pose_guides/torso_three_q.png` + concept art
> Restyle the first image (keep its exact shape, pose and three-quarter view)
> as the armoured torso from the second image: polished silver plate with gold
> trim on every edge, gold winged-dragon emblem across the chest, two red
> talisman paper strips with calligraphy hanging from the collar, round red
> seals at the shoulders, red-and-black lamellar scale panel at the belly, gold
> belt buckle. Torso only: no arms, no head, no shoulder pads, no backpack.
> Plain light-grey background, soft even light, whole torso in frame.

**Seated legs** — attach `pose_guides/legs_seated_three_q.png` + concept art
> Restyle the first image (keep its exact seated pose, proportions and
> three-quarter view; this is a jetbike rider's legs) as the legs from the
> second image: silver greaves, ornate gold knee guards with scroll motifs,
> gold-trimmed boots, red-and-black lamellar scale tassets hanging from the hips
> with red tassels. Legs and hips only, no torso. Plain light-grey background,
> soft even light, whole legs in frame.

Front and side guides are also in `refs/pose_guides/` if a tool does better
with a straight view.

## Paid step: Meshy (asks you first, each time)

Same settings as the pads: Meshy 7.5, mesh only, ultra 4k geometry, image
enhancement off, STL. **25 credits per part, 75 for all three**
(685 credits left after the v2 pad).

## Fitting (free, after each Meshy part)

Same method as the pads: uniform scale to the Keshig part it replaces, align
to that part's **mating faces**, then exact booleans so everything still
assembles:

- **Helmet:** match the Keshig Head 2 neck joint, then cut the collar clash.
- **Torso:** keep the Keshig waist face (the 8.45 mm mating plane), shoulder
  flats and neck socket. The Meshy torso is scaled to the Keshig envelope and
  those joints are cut/merged in, so the Keshig arms, the 45° pads and the
  tabard still fit.
- **Legs:** match the Keshig hip plane and seat; clash-check against the
  Shamshir saddle and footplates, as for the Keshig legs.

Then voxel-rebuild for watertightness (Meshy meshes can have small defects,
as the v2 pad did) and check each file still reloads clean.
