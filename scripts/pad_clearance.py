import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Find the smallest shift of the posed pad (in its own up / outward axes) that
keeps the arm and torso within CLEAR mm of its inner surface, so the boolean
cut only shaves the hidden inside instead of notching the visible rim."""
import bpy, bmesh, sys, json, itertools, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; TAG=sys.argv[-1]; CLEAR=0.25
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-meshy-pads-{TAG}.blend")
pad=bpy.data.objects["Pad_R"]
bpy.ops.wm.stl_import(filepath=f"{ROOT}/exports/work/meshy_pad_A_libframe_{TAG}.stl"); lf=bpy.context.selected_objects[0]
L=np.array([v.co[:] for v in lf.data.vertices]); S=np.array([v.co[:] for v in pad.data.vertices])
idx=np.linspace(0,len(L)-1,6000).astype(int); P,Q=L[idx],S[idx]
pc,qc=P.mean(0),Q.mean(0); U,_,Vt=np.linalg.svd((P-pc).T@(Q-qc)); D=np.eye(3); D[2,2]=np.sign(np.linalg.det(Vt.T@U.T)); R=Vt.T@D@U.T
up=Vector(R[:,2]); out=Vector(R[:,1]); fwd=Vector(R[:,0])
def bvh(o):
    b=bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); b.normal_update(); return BVHTree.FromBMesh(b)
body=[bvh(bpy.data.objects[n]) for n in ("Arm_L","Torso_1")]
pts=[v.co.copy() for v in pad.data.vertices][::6]
def deepest(t):
    d=0.0
    for p in pts:
        q=p+t
        for b in body:
            loc,nor,_,dist=b.find_nearest(q)
            if loc is not None and (q-loc).dot(nor)<0 and dist<3: d=max(d,dist)
    return d
best=None
for du,do,df in itertools.product([0,0.2,0.4,0.6,0.8,1.0],[0,0.2,0.4,0.6],[-0.3,0,0.3]):
    t=up*du+out*do+fwd*df; d=deepest(t); mag=(du*du+do*do+df*df)**0.5
    if d<=CLEAR and (best is None or mag<best[0]): best=(mag,du,do,df,d)
    if (du,do,df)==(0,0,0): print(f"no shift: deepest {d:.2f} mm")
mag,du,do,df,d=best
print(f"SHIFT up {du:+.1f}  out {do:+.1f}  fwd {df:+.1f} mm (|{mag:.2f}|): deepest overlap {d:.2f} mm")
t=up*du+out*do+fwd*df
json.dump({"shift_world":list(t),"up":du,"out":do,"fwd":df,"deepest":d},open(f"{ROOT}/scripts/pad_shift_{TAG}.json","w"),indent=1)
