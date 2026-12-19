import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Assemble every print-set part in rider position (rider-only frame) and save
scenes/rider-printset.blend. New/added parts are tinted gold."""
import bpy, bmesh, json, os, numpy as np
from mathutils import Matrix, Vector
ROOT=_ROOT; PS=f"{ROOT}/exports/print-set"
# pad pose (libframe -> posed) from the v2 fit scene, plus clearance shift
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-meshy-pads-v2.blend")
bpy.context.view_layer.update()
S=np.array([v.co[:] for v in bpy.data.objects["Pad_R"].data.vertices])
bpy.ops.wm.stl_import(filepath=f"{ROOT}/exports/work/meshy_pad_A_libframe_v2.stl"); L=np.array([v.co[:] for v in bpy.context.selected_objects[0].data.vertices])
idx=np.linspace(0,len(L)-1,6000).astype(int); P,Q=L[idx],S[idx]; pc,qc=P.mean(0),Q.mean(0)
U,_,Vt=np.linalg.svd((P-pc).T@(Q-qc)); D=np.eye(3); D[2,2]=np.sign(np.linalg.det(Vt.T@U.T)); R=Vt.T@D@U.T; t=qc-R@pc
M=Matrix.Identity(4)
for i in range(3):
    for j in range(3): M[i][j]=R[i,j]
    M[i][3]=t[i]
# pads now have the library pad dimensions, so they use the library pad pose (no clearance shift)
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.blend")
bpy.context.view_layer.update()
for n in ("Pad_L","Pad_R","Head_2"): bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
# swap in the restyled library parts (library-frame STLs, same object transforms)
LEGS=[f for f in __import__("os").listdir(PS) if f.startswith("01_Legs") and f.endswith(".stl")][0][:-4]
for obn,fn in (("Legs_Pose1",LEGS),("Torso_1","02_Torso_DragonChest"),("Arm_L","04_Arm_Left_DragonVambrace"),("Arm_R","05_Arm_Right_DragonVambrace")):
    bpy.ops.wm.stl_import(filepath=f"{ROOT}/exports/print-set/{fn}.stl"); tmp=bpy.context.selected_objects[0]
    ob=bpy.data.objects[obn]; ob.data=tmp.data; bpy.data.objects.remove(tmp,do_unlink=True)
def imp(fn,name):
    bpy.ops.wm.stl_import(filepath=f"{PS}/{fn}"); o=bpy.context.selected_objects[0]; o.name=name; return o
head=imp("03_Head_ChineseMarine.stl","03_Head_ChineseMarine")
_tb=bpy.data.objects.get("Tabard")
if _tb and not os.path.exists(f"{ROOT}/exports/print-set/11_Tabard_Lamellar.stl"): bpy.data.objects.remove(_tb,do_unlink=True)   # front lamellar removed from the print set
for fn,nm in (("12_Tasset_LEFT_Lamellar.stl","12_Tasset_LEFT"),("13_Tasset_RIGHT_Lamellar.stl","13_Tasset_RIGHT")): imp(fn,nm)   # scene frame, like the tabard
pl=imp("06_Shoulderpad_LEFT_DragonRiveted.stl","06_Shoulderpad_LEFT"); pl.data.transform(M)
# the dragon pad's rim is shaped differently from the library pad's, so at the library pose it digs into the upper arm;
# scripts/pad_seat_search.py finds the smallest shift that seats it clear (the right pad is the mirror image, so it gets the mirrored shift)
_seat=json.load(open(f"{ROOT}/scripts/pad_seat.json"))["shift_left_pad_world"] if os.path.exists(f"{ROOT}/scripts/pad_seat.json") else [0,0,0]
pl.data.transform(Matrix.Translation(_seat)); print("pad seat shift (fwd, out, up):",[round(x,2) for x in _seat])
pr=bpy.data.objects.new("07_Shoulderpad_RIGHT",pl.data.copy()); bpy.context.scene.collection.objects.link(pr)
b=bmesh.new(); b.from_mesh(pr.data)
for v in b.verts: v.co.y=2*0.166-v.co.y
bmesh.ops.reverse_faces(b,faces=b.faces[:]); b.to_mesh(pr.data); b.free()
# weapons: are they in the arms' library frame? test both arm matrices by distance to the arm meshes
from mathutils.bvhtree import BVHTree
arms={n:bpy.data.objects[n] for n in ("Arm_L","Arm_R")}
for fn in [f for f in ("08_BoltPistol_Hand.stl","09_PowerSword.stl","10_PowerSword_Holster.stl") if os.path.exists(f"{ROOT}/exports/print-set/{f}")]:      # weapons were taken out of the print set on 2026-12-19; skipped unless put back
    w=imp(fn,fn[:-4]); Wv=np.array([v.co[:] for v in w.data.vertices])
    best=None
    for an,a in arms.items():
        ab=bmesh.new(); ab.from_mesh(a.data); tree=BVHTree.FromBMesh(ab)   # arm in its own (library) frame
        d=np.median([tree.find_nearest(Vector(p))[3] for p in Wv[::max(1,len(Wv)//400)]])
        if best is None or d<best[0]: best=(d,an)
    print(f"{fn}: nearest arm in library frame {best[1]}, median gap {best[0]:.2f} mm")
    w.matrix_world=arms[best[1]].matrix_world.copy()
names_new={"03_Head_ChineseMarine","06_Shoulderpad_LEFT","07_Shoulderpad_RIGHT","Tabard","12_Tasset_LEFT","13_Tasset_RIGHT"}
for o in bpy.data.objects:
    if o.type=='MESH': o.color=(0.85,0.68,0.32,1) if o.name in names_new else (0.66,0.66,0.68,1)
from mathutils.bvhtree import BVHTree as _B
def clash(o,others):
    worst=0; n=0; ob=bmesh.new(); ob.from_mesh(o.data); ob.transform(o.matrix_world)
    for nm_ in others:
        c=bpy.data.objects[nm_]; cb=bmesh.new(); cb.from_mesh(c.data); cb.transform(c.matrix_world); t=_B.FromBMesh(cb)
        for v in list(ob.verts)[::7]:
            loc,nor,fi,d=t.find_nearest(v.co)
            if loc is not None and (v.co-loc).dot(nor)<0: n+=1; worst=max(worst,d)
    return n,worst
bpy.context.view_layer.update()
for nm_,oth in (("06_Shoulderpad_LEFT",("Arm_L","Torso_1")),("07_Shoulderpad_RIGHT",("Arm_R","Torso_1")),("03_Head_ChineseMarine",("Torso_1",)),("12_Tasset_LEFT",("Legs_Pose1","Torso_1","Arm_L")),("13_Tasset_RIGHT",("Legs_Pose1","Torso_1","Arm_R"))):
    n,w=clash(bpy.data.objects[nm_],oth); print(f"clash {nm_}: {n} sampled verts inside {oth}, deepest {w:.2f} mm")
for n_ in ("08_BoltPistol_Hand","09_PowerSword","10_PowerSword_Holster"):
    if n_ in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n_],do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend")
print("saved; objects:",sorted(o.name for o in bpy.data.objects if o.type=='MESH'))
