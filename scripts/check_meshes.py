import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Enable the 3D-Print Toolbox and run a manifold/printability audit
on every hydrated reference STL.

Run: blender --background --python scripts/check_meshes.py
"""
import bpy, bmesh, os, addon_utils

MOD = "bl_ext.blender_org.print3d_toolbox"
LIB = _ROOT+"/stl-library-final"
PARTS = [
    ("Legs_Pose1",     "Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 1.stl"),
    ("Legs_Pose3",     "Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 3.stl"),
    ("Shamshir_Front", "Shamshir Jetbike/Shamshir Jetbike Front fixed.stl"),
    ("Shamshir_Back",  "Shamshir Jetbike/Shamshir Jetbike Back fixed.stl"),
    ("Torso_1",        "Golden Keshig Rider Bodies/Golden Keshig Mk3 Torso 1.stl"),
]

try:
    bpy.ops.preferences.addon_enable(module=MOD)
    bpy.ops.wm.save_userpref()
    ok = True
except Exception as e:
    ok = False
    print("ADDON ENABLE FAILED:", e)

print("\nADDON print3d_toolbox enabled:", ok)
print("print3d operators present:",
      [o for o in dir(bpy.ops.mesh) if "print3d" in o][:8])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = 0.001
bpy.context.scene.unit_settings.length_unit = 'MILLIMETERS'

print("\n" + "="*72)
print(f"{'PART':<16}{'TRIS':>10}{'NON-MANIFOLD':>14}{'LOOSE V':>9}{'HOLES':>7}{'VOL mm3':>11}")
print("="*72)

for name, rel in PARTS:
    path = os.path.join(LIB, rel)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        print(f"{name:<16}{'-- not hydrated --':>50}")
        continue
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=path, global_scale=1.0)
    ob = list(set(bpy.data.objects) - before)[0]
    ob.name = name
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    nm_edges = sum(1 for e in bm.edges if not e.is_manifold)
    loose_v  = sum(1 for v in bm.verts if not v.link_edges)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    vol = bm.calc_volume(signed=False)
    bm.free()
    print(f"{name:<16}{len(me.polygons):>10,}{nm_edges:>14,}{loose_v:>9,}{boundary:>7,}{vol:>11.1f}")

print("="*72)
print("non-manifold edges / loose verts / holes must all be 0 before slicing.")
