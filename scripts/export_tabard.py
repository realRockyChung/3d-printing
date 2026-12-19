import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, bmesh
ROOT=_ROOT; OUT=f"{ROOT}/exports/print-set/11_Tabard_Lamellar.stl"
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.blend")
for o in bpy.data.objects: o.select_set(o.name=="Tabard")
bpy.context.view_layer.objects.active=bpy.data.objects["Tabard"]
bpy.ops.wm.stl_export(filepath=OUT, export_selected_objects=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=OUT); o=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(o.data)
nm=sum(1 for e in bm.edges if not e.is_manifold); bd=sum(1 for e in bm.edges if e.is_boundary)
vol=bm.calc_volume(signed=True); V=[v.co for v in bm.verts]
s=[max(v[i] for v in V)-min(v[i] for v in V) for i in range(3)]
print(f"EXPORT 11_Tabard_Lamellar.stl  {len(bm.faces):,} tris  NM {nm}  boundary {bd}  vol {vol:.2f} mm3  size {s[0]:.2f} x {s[1]:.2f} x {s[2]:.2f}")
