import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Build the Keshig rider base scene from the hydrated library STLs.

Run:  blender --background --factory-startup --python scripts/build_scene.py
"""
import bpy, os, sys

LIB = _ROOT+"/stl-library-final"
OUT = _ROOT+"/scenes/keshig-base.blend"

PARTS = [
    ("Legs_Pose1",      "Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 1.stl"),
    ("Legs_Pose3",      "Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 3.stl"),
    ("Torso_1",         "Golden Keshig Rider Bodies/Golden Keshig Mk3 Torso 1.stl"),
    ("Torso_2",         "Golden Keshig Rider Bodies/Golden Keshig Mk3 Torso 2.stl"),
    ("Head_2_crested",  "Golden Keshig Heads/Golden Keshig Mk3 Head 2.stl"),
    ("Head_1_bare",     "Golden Keshig Heads/Golden Keshig Mk3 Head 1.stl"),
    ("Pad_WS_Mk3",      "Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl"),
    ("Pad_GK_Special",  "Golden Keshig Shoulderpads/Golden Keshig Special Shoulderpad.stl"),
    ("BoltPistol_Hand", "Golden Keshig Bits And Weapons/Bolt Pistol With Hand.stl"),
    ("PowerSword",      "Golden Keshig Bits And Weapons/WS Power Sword.stl"),
    ("SwordHolster",    "Golden Keshig Bits And Weapons/WS Power Sword Holster.stl"),
    ("Shamshir_Front",  "Shamshir Jetbike/Shamshir Jetbike Front fixed.stl"),
    ("Shamshir_Mid",    "Shamshir Jetbike/Shamshir Jetbike Mid fixed(with hole).stl"),
    ("Shamshir_Back",   "Shamshir Jetbike/Shamshir Jetbike Back fixed.stl"),
    ("Shamshir_Control","Shamshir Jetbike/Shamshir Jetbike Control fixed.stl"),
]

# wipe default scene
bpy.ops.wm.read_factory_settings(use_empty=True)

# millimetre working units
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 0.001
sc.unit_settings.length_unit = 'MILLIMETERS'

def bbox(ob):
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    xs=[p.x for p in pts]; ys=[p.y for p in pts]; zs=[p.z for p in pts]
    return (min(xs),max(xs)),(min(ys),max(ys)),(min(zs),max(zs))

print("\n" + "="*68)
print("KESHIG BASE SCENE")
print("="*68)

made = []
for name, rel in PARTS:
    path = os.path.join(LIB, rel)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        print(f"  SKIP (not hydrated): {rel}")
        continue
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=path, global_scale=1.0)
    new = list(set(bpy.data.objects) - before)
    if not new:
        print(f"  FAILED import: {rel}"); continue
    ob = new[0]; ob.name = name
    made.append(ob)
    (x0,x1),(y0,y1),(z0,z1) = bbox(ob)
    print(f"\n  {name}   tris={len(ob.data.polygons):,}  verts={len(ob.data.vertices):,}")
    print(f"    X {x0:9.3f}..{x1:9.3f}  span {x1-x0:8.3f}")
    print(f"    Y {y0:9.3f}..{y1:9.3f}  span {y1-y0:8.3f}   centre {(y0+y1)/2:7.3f}")
    print(f"    Z {z0:9.3f}..{z1:9.3f}  span {z1-z0:8.3f}")

# collections for organisation
col_ref = bpy.data.collections.new("REFERENCE_do_not_move")
sc.collection.children.link(col_ref)
for ob in made:
    for c in ob.users_collection: c.objects.unlink(ob)
    col_ref.objects.link(ob)
    ob.hide_select = True          # lock the references

for nm in ("WIP_torso", "WIP_sculpt", "EXPORT"):
    c = bpy.data.collections.new(nm)
    sc.collection.children.link(c)

# empty marking the shared centreline + the hip mating plane of Pose 1
e = bpy.data.objects.new("CENTRELINE_Y_-1.05", None)
e.empty_display_type = 'PLAIN_AXES'; e.empty_display_size = 20
e.location = (-72.587, -1.05, 143.41)
sc.collection.objects.link(e)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("\n" + "="*68)
print(f"  saved: {OUT}")
print(f"  imported {len(made)} reference parts (locked, in REFERENCE_do_not_move)")
print("="*68 + "\n")
