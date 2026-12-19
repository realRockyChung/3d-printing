import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Find the smallest shift of the dragon shoulder pads (from the library pad pose) that seats them without digging into the
arms or torso. Left pad against Arm_L + Torso, right pad (mirror) against Arm_R + Torso; one shift (mirrored) for both.
Writes scripts/pad_seat.json."""
import bpy, bmesh, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; YM=0.166
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
def wb(o,mirror=False):
    b=bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world)
    if mirror:
        for v in b.verts: v.co.y=2*YM-v.co.y
        bmesh.ops.reverse_faces(b,faces=b.faces[:])
    b.normal_update(); return b
pad=wb(bpy.data.objects["06_Shoulderpad_LEFT"]); V=np.array([v.co[:] for v in pad.verts])
others={"Arm_L":BVHTree.FromBMesh(wb(bpy.data.objects["Arm_L"])),"Arm_R (mirrored)":BVHTree.FromBMesh(wb(bpy.data.objects["Arm_R"],True)),"Torso":BVHTree.FromBMesh(wb(bpy.data.objects["Torso_1"])),"Head":BVHTree.FromBMesh(wb(bpy.data.objects["03_Head_ChineseMarine"]))}
near={}
for k,t in others.items():
    idx=[i for i in range(0,len(V),3) if t.find_nearest(Vector(V[i]),2.2)[0] is not None]; near[k]=V[idx]; print("SEAT pad verts within 2.2 mm of",k,len(idx))
def sd(t,p):
    loc,nor,fi,d=t.find_nearest(Vector(p)); return -d if (Vector(p)-loc).dot(nor)<0 else d
def worst(shift):
    out={}
    for k,t in others.items():
        P=near[k]
        if len(P)==0: out[k]=9.0; continue
        out[k]=min(sd(t,p+shift) for p in P[::2])
    return out
w0=worst(np.zeros(3)); print("SEAT now: smallest signed gap (negative = digging in):",{k:round(x,2) for k,x in w0.items()})
best=None; rows=[]
for dy in np.arange(0,1.01,0.1):
    for dz in np.arange(-0.4,0.81,0.1):
        for dx in np.arange(-0.5,0.51,0.1):
            s=np.array([dx,dy,dz]); L=np.linalg.norm(s)
            if best is not None and L>=best[0]: continue
            w=worst(s)
            if min(w.values())>=0.05: best=(L,s,w)
print("SEAT smallest clearing shift (fwd, outward, up):",best[1].round(2),"length %.2f mm"%best[0],"gaps",{k:round(x,2) for k,x in best[2].items()})
for name,s in (("outward only 0.5",np.array([0,0.5,0])),("outward only 0.7",np.array([0,0.7,0])),("up only 0.6",np.array([0,0,0.6]))):
    print("SEAT",name,{k:round(x,2) for k,x in worst(s).items()})
json.dump({"shift_left_pad_world":best[1].tolist(),"length":float(best[0]),"gaps":{k:float(x) for k,x in best[2].items()}},open(f"{ROOT}/scripts/pad_seat.json","w"),indent=1)
