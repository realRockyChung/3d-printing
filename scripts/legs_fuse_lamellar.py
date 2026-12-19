import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Fuse the lamellar (tabard + both thigh skirts) into the legs: exact-boolean UNION of
the embedded solids (exports/work/legs/{tabard_fuse,tasset_fuse_LEFT,tasset_fuse_RIGHT}.stl)
onto the grafted legs. usage: -- legs_world.stl out_world.stl out_lib.stl"""
import bpy, bmesh, sys, numpy as np
from mathutils import Matrix
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"
src,out_w,out_l=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
MW=bpy.data.objects["Legs_Pose1"].matrix_world.copy()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); L=bpy.context.selected_objects[0]; L.name="Legs"
HB.tidy(L); print("legs in:",HB.stats(L))
for nm in ("tabard_fuse","tasset_fuse_LEFT","tasset_fuse_RIGHT"):
    bpy.ops.wm.stl_import(filepath=f"{W}/{nm}.stl"); t=bpy.context.selected_objects[0]; t.name=nm
    v_t=HB.stats(t)[3]; v0=HB.stats(L)[3]
    HB.boolean(L,t,'UNION'); st=HB.stats(L)
    print(f"+{nm}: tool {v_t:.2f} mm3 -> legs {st} (added {st[3]-v0:.2f})")
for x in bpy.data.objects: x.select_set(x is L)
bpy.ops.wm.stl_export(filepath=out_w,export_selected_objects=True)
L.data.transform(MW.inverted()); bpy.ops.wm.stl_export(filepath=out_l,export_selected_objects=True)
co=np.array([v.co[:] for v in L.data.vertices]); print("done; library-frame size",np.ptp(co,0).round(2))
