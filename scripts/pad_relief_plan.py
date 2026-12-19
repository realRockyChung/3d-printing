import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Plan a relief on the inner face of the dragon shoulder pad where it digs into the upper arm.
Works in the assembled scene (scenes/rider-printset.blend). The pad's inner face is read as a height map looking out from
the shoulder; the arm surface facing it (left arm, and the right arm mirrored, so one relief suits both pads) is read on the
same grid; wherever the arm comes within CLR of the pad the pad face is lowered to arm - CLR.
Writes exports/work/pads/plan_relief.npz (scene frame) + preview_relief.png."""
import bpy, bmesh, os, sys, numpy as np
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; W=f"{ROOT}/exports/work/pads"; os.makedirs(W,exist_ok=True); G=0.02; CLR=0.12; YM=0.166
exec(open(f"{ROOT}/scripts/legs_crest_extract.py").read().split("d=np.load")[0].split("W=f\"{ROOT}/exports/work/legs\"")[1]); S=W
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
def wb(o,mirror=False):
    b=bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world)
    if mirror:
        for v in b.verts: v.co.y=2*YM-v.co.y
        bmesh.ops.reverse_faces(b,faces=b.faces[:])
    b.normal_update(); return b
pad=wb(bpy.data.objects["06_Shoulderpad_LEFT"]); tp=BVHTree.FromBMesh(pad)
arms=[BVHTree.FromBMesh(wb(bpy.data.objects["Arm_L"])),BVHTree.FromBMesh(wb(bpy.data.objects["Arm_R"],True))]
def inside(t,p):
    k=0; q=Vector(p); d=Vector((0.123,0.456,0.881)).normalized()
    for _ in range(60):
        loc,nor,fi,dist=t.ray_cast(q,d)
        if loc is None: break
        k+=1; q=loc+d*1e-5
    return k%2==1
P=[];N=[]
for v in list(pad.verts)[::5]:
    for t in arms:
        loc,nor,fi,d=t.find_nearest(v.co,1.2)
        if loc is not None and d>0.03 and inside(t,v.co): P.append(v.co[:]); N.append(v.normal[:]); break
P=np.array(P); N=np.array(N); c0=P.mean(0); n=N.mean(0); n/=np.linalg.norm(n)
print("RELIEF penetrating verts",len(P),"centre",c0.round(2),"pad-face normal there",n.round(3),"spread of normals (deg, p90)",np.degrees(np.arccos(np.clip(N@n,-1,1))).__class__ and np.percentile(np.degrees(np.arccos(np.clip(N@n,-1,1))),90).round(1))
u=np.cross(n,[0,0,1.0]); u/=np.linalg.norm(u); v=np.cross(n,u); ext=np.abs((P-c0)@u).max(),np.abs((P-c0)@v).max(); print("RELIEF patch half-extent across/along",np.round(ext,2))
E=max(ext)+1.6; au=np.arange(-E,E,G)+0.0037; av=np.arange(-E,E,G)+0.0037; AU,AV=np.meshgrid(au,av,indexing="ij"); H0=2.0
h=np.full(AU.shape,np.nan); a=np.full(AU.shape,np.nan); thick=np.full(AU.shape,np.nan)
for i in range(len(au)):
    for j in range(len(av)):
        o=c0+u*au[i]+v*av[j]; loc,nor,fi,d=tp.ray_cast(Vector(o+n*H0),Vector(-n))
        if loc is None: continue
        h[i,j]=H0-d
        l2=tp.ray_cast(loc-Vector(n)*1e-4,Vector(-n))
        if l2[0] is not None: thick[i,j]=l2[3]
        best=None; st=Vector(o+n*(h[i,j]-0.9))
        for t in arms:
            la=t.ray_cast(st,Vector(n),4.0)
            if la[0] is not None and (best is None or la[3]<best): best=la[3]
        if best is not None: a[i,j]=h[i,j]-0.9+best
gap=a-h; need=np.nan_to_num(gap,nan=9)<CLR
print(f"RELIEF grid {h.shape}; arm closer than {CLR} mm over {need.sum()*G*G:.2f} mm2; actually overlapping over {(np.nan_to_num(gap,nan=9)<0).sum()*G*G:.2f} mm2; deepest overlap {-np.nanmin(gap):.2f} mm")
print(f"RELIEF pad wall thickness under the patch: min {np.nanmin(thick[need]):.2f} p10 {np.nanpercentile(thick[need],10):.2f} median {np.nanmedian(thick[need]):.2f} mm; wall left after relief: min {np.nanmin((thick-(CLR-gap))[need]):.2f} mm")
# lowered face: arm - CLR, blended back to the pad face over a 0.3 mm margin so there is no step
cut=np.where(need,np.nan_to_num(a)-CLR,np.nan_to_num(h)); hN=np.minimum(np.nan_to_num(h),cut)
def dil(m,k):
    for _ in range(k):
        o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; m=o
    return m
Z=dil(need,6)&~np.isnan(h); touches_border=Z[0].any() or Z[-1].any() or Z[:,0].any() or Z[:,-1].any()
print("RELIEF Z",round(Z.sum()*G*G,2),"mm2, reaches window border:",bool(touches_border),"; Z nodes without pad height:",int((dil(need,6)&np.isnan(h)).sum()))
np.savez_compressed(f"{W}/plan_relief.npz",c0=c0,u=u,v=v,n=n,au=au,av=av,h=h,hNew=np.where(Z,hN,np.nan),Z=Z,gap=gap,thick=thick)
s1=np.dstack([shade(h,G)]*3); ov=np.nan_to_num(gap,nan=9)<0; s1[ov]=s1[ov]*0.5+np.array([0.5,0,0]); nr=need&~ov; s1[nr]=s1[nr]*0.6+np.array([0.4,0.3,0])
s2=np.dstack([shade(np.where(Z,hN,h),G)]*3)
bpy.ops.wm.read_factory_settings(use_empty=True); save(np.concatenate([s1,s2],0),"preview_relief")
