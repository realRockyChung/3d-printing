import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Cut the planned ornament (crest, ankle scroll, toe cap) into the library legs. The right-leg plans are
applied as they are, then mirrored onto the left leg (the legs are mirror images), so both greaves match.
usage: -- in_world.stl out_world.stl out_lib.stl [STEP] [names...]"""
import bpy, bmesh, sys, time, numpy as np
from mathutils import Matrix
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"
a=sys.argv[sys.argv.index("--")+1:]; src,out_w,out_l=a[:3]; NAMES=a[3:] or ["volute:1","crest:1","toe:2"]      # name:grid step (1 = 0.01 mm, 2 = 0.02 mm)
MW=Matrix(np.load(f"{W}/MT.npy").tolist()); X=np.load(f"{W}/mirror_xf_shin_L.npy"); Rm,tm=X[:3],X[3]; F=np.array([1,-1,1.0])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); L=bpy.context.selected_objects[0]
print("GRAFT in:",HB.stats(L),flush=True)
for side in ("R","L"):
    for item in NAMES:
        name,STEP=item.split(":")[0],int(item.split(":")[1])
        p=np.load(f"{W}/plan_{name}_R.npz"); c0,u,v,n=[p[k] for k in ("c0","u","v","n")]
        if side=="L": c0=Rm@(c0*F)+tm; u=Rm@(u*F); v=Rm@(v*F); n=Rm@(n*F)
        s=slice(None,None,STEP); au=p["au"][s]; av=p["av"][s]; h=p["h"][s,s]; hN=p["hNew"][s,s]; Z=p["Z"][s,s]
        t=time.time(); r=HB.replace2(L,c0,u,v,n,au,av,h,hN,Z); st=HB.stats(L)
        print(f"GRAFT {name}_{side}: {r} -> tris {st[0]} NM {st[1]} open {st[2]} vol {st[3]:.2f}  ({time.time()-t:.0f} s)",flush=True)
for x in bpy.data.objects: x.select_set(x is L)
bpy.ops.wm.stl_export(filepath=out_w,export_selected_objects=True)
L.data.transform(MW.inverted()); bpy.ops.wm.stl_export(filepath=out_l,export_selected_objects=True)
print("GRAFT done",HB.stats(L),flush=True)
