import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Fit the Meshy dragon pad to the Keshig rider.
- decimate 2.9M -> ~600k tris (edge length still below a 35 um print pixel at 12 mm)
- find the hollow (back) side by raycasting into the centre from +Y and -Y
- turn it so the dragon faces +Y (outside) with the head toward +X (forward),
  matching the Keshig library pad's frame
- uniform scale to the Keshig pad's 12.00 mm width; seat the flat back on the
  Keshig mating plane (Y=-6.79) and the top at the Keshig top
- place on the rider with the 45 deg pose recovered from the posed Keshig pad
  (Kabsch on matching vertices), mirror for the other shoulder, measure clash
"""
import bpy, bmesh, math, sys, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=_ROOT
# usage: blender -b --python fit_meshy_pad.py -- <meshy model.stl> <tag>   (tag v1 keeps the original names)
ARGS=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
SRC=ARGS[0] if ARGS else f"{ROOT}/exports/meshy/dragon_pad_01a28a88/model.stl"
TAG=ARGS[1] if len(ARGS)>1 else ""
LIBPAD=f"{ROOT}/stl-library-final/Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl"
OUT=f"{ROOT}/exports/work/meshy_pad_A_libframe{TAG and '_'+TAG}.stl"
MIRROR_Y=0.166

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=SRC); m=bpy.context.selected_objects[0]; m.name="Meshy"
mod=m.modifiers.new("dec",'DECIMATE'); mod.ratio=600000/len(m.data.polygons)
bpy.context.view_layer.objects.active=m; bpy.ops.object.modifier_apply(modifier="dec")
V=np.array([v.co[:] for v in m.data.vertices]); lo,hi=V.min(0),V.max(0); c=(lo+hi)/2
bm=bmesh.new(); bm.from_mesh(m.data); bvh=BVHTree.FromBMesh(bm)
def depth(sign):
    ds=[]
    for dx in np.linspace(-0.15,0.15,5)*(hi[0]-lo[0]):
        for dz in np.linspace(-0.15,0.05,5)*(hi[2]-lo[2]):
            o=Vector((c[0]+dx, c[1]+sign*(hi[1]-lo[1]), c[2]+dz))
            loc,_,_,d=bvh.ray_cast(o,Vector((0,-sign,0)))
            if loc is not None: ds.append(abs(loc.y-(hi[1] if sign>0 else lo[1])))
    return np.median(ds)
dp,dn=depth(+1),depth(-1)
front=+1 if dp<dn else -1          # the hollow side lets rays travel much deeper
print(f"FRONT: rays from +Y stop after {dp:.0f}, from -Y after {dn:.0f} -> dragon faces {'+Y' if front>0 else '-Y'}")
R=Matrix.Identity(4) if front>0 else Matrix.Rotation(math.pi,4,'Z')   # 180 about Z keeps it unmirrored
s=12.0/(hi[0]-lo[0])
T=Matrix.Translation(Vector((-c[0],-c[1],-c[2])))
m.data.transform(Matrix.Diagonal((s,s,s,1))@R@T)
# seat onto the Keshig library frame
bpy.ops.wm.stl_import(filepath=LIBPAD); k=bpy.context.selected_objects[0]; k.name="Keshig"
K=np.array([v.co[:] for v in k.data.vertices]); klo,khi=K.min(0),K.max(0)
V=np.array([v.co[:] for v in m.data.vertices]); lo,hi=V.min(0),V.max(0)
m.data.transform(Matrix.Translation(Vector(((klo[0]+khi[0])/2-(lo[0]+hi[0])/2, klo[1]-lo[1], khi[2]-hi[2]))))
V=np.array([v.co[:] for v in m.data.vertices]); lo,hi=V.min(0),V.max(0)
print(f"SCALED: {s*1000:.3f} um per Meshy unit; size {hi[0]-lo[0]:.2f} x {hi[1]-lo[1]:.2f} x {hi[2]-lo[2]:.2f} mm "
      f"(Keshig {khi[0]-klo[0]:.2f} x {khi[1]-klo[1]:.2f} x {khi[2]-klo[2]:.2f})")
for x in bpy.data.objects: x.select_set(x is m)
bpy.ops.wm.stl_export(filepath=OUT,export_selected_objects=True)
bm=bmesh.new(); bm.from_mesh(m.data)
print(f"EXPORTED libframe: {len(bm.faces):,} tris NM {sum(1 for e in bm.edges if not e.is_manifold)} vol {bm.calc_volume(signed=True):+.1f} mm3")

# ---- pose on the rider
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.before-dragon.blend")
bpy.ops.wm.stl_import(filepath=LIBPAD); lib=bpy.context.selected_objects[0]
L=np.array([v.co[:] for v in lib.data.vertices])
P0=bpy.data.objects["Pad_R"]; S=np.array([(P0.matrix_world@v.co)[:] for v in P0.data.vertices])
idx=np.linspace(0,len(L)-1,4000).astype(int); P,Q=L[idx],S[idx]
pc,qc=P.mean(0),Q.mean(0); U,_,Vt=np.linalg.svd((P-pc).T@(Q-qc)); D=np.eye(3); D[2,2]=np.sign(np.linalg.det(Vt.T@U.T))
Rm=Vt.T@D@U.T; t=qc-Rm@pc
M=Matrix.Identity(4)
for i in range(3):
    for j in range(3): M[i][j]=Rm[i,j]
    M[i][3]=t[i]
bpy.data.objects.remove(lib,do_unlink=True)
bpy.ops.wm.stl_import(filepath=OUT); A=bpy.context.selected_objects[0]
A.data.transform(M); A.data.update()
oldR,oldL=bpy.data.objects["Pad_R"],bpy.data.objects["Pad_L"]
oldR.data=A.data; oldR.matrix_world=Matrix.Identity(4)
meL=A.data.copy(); b=bmesh.new(); b.from_mesh(meL)
for v in b.verts: v.co.y=2*MIRROR_Y-v.co.y
bmesh.ops.reverse_faces(b,faces=b.faces[:]); b.to_mesh(meL); b.free()
oldL.data=meL; oldL.matrix_world=Matrix.Identity(4)
bpy.data.objects.remove(A,do_unlink=True)
# ---- clash vs arm + torso
def bvh_of(o):
    b=bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); b.normal_update(); return BVHTree.FromBMesh(b)
body={n:bvh_of(bpy.data.objects[n]) for n in ("Arm_L","Arm_R","Torso_1","Head_2")}
for pn in ("Pad_R","Pad_L"):
    o=bpy.data.objects[pn]; pts=[v.co.copy() for v in o.data.vertices][::8]; worst={}
    for p in pts:
        for n,bv in body.items():
            loc,nor,_,d=bv.find_nearest(p)
            if loc is not None and (p-loc).dot(nor)<0 and d<3:
                w=worst.setdefault(n,[0,0.0]); w[0]+=1; w[1]=max(w[1],d)
    print(f"CLASH {pn}: "+(", ".join(f"{n} {c/len(pts)*100:.2f}% deepest {d:.2f} mm" for n,(c,d) in worst.items()) or "none"))
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/scenes/rider-meshy-pads{TAG and '-'+TAG}.blend"); print("saved scene", TAG)
