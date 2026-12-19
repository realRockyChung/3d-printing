import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Remove the lightning bolts / crosses from the library legs. The left and right legs are
exact mirror images (1 um), each with its marks in a different place, so the clean surface
under every mark is read from the mirrored opposite leg and swapped in outright.
Writes exports/work/legs/legs_debolt_{world,lib}.stl"""
import bpy, bmesh, sys, json, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"; G=0.02
from collections import deque
REG=json.load(open(f"{W}/regions.json")); MW=Matrix(np.load(f"{W}/MT.npy").tolist())
def dil(m,k):
    for _ in range(k):
        o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; m=o
    return m
def hf(bv,c0,u,v,n,au,av):
    h=np.full((len(au),len(av)),np.nan)
    for i,a in enumerate(au):
        for j,b in enumerate(av):
            loc,nor,fi,d=bv.ray_cast(Vector(c0+u*a+v*b+n*2.5),Vector(-n))
            if loc is not None: h[i,j]=2.5-d
    return h
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=f"{W}/legs_world.stl"); L=bpy.context.selected_objects[0]
b=bmesh.new(); b.from_mesh(L.data); P=np.array([v.co[:] for v in b.verts]); F=[[v.index for v in f.verts] for f in b.faces]; b.free()
print("in:",HB.stats(L),flush=True)
PM=P*np.array([1,-1,1.0])
for name in ("knee_R","shin_L"):
    R=REG[name]; c0,n,u,v=[np.array(R[k]) for k in ("c","n","u","v")]; e=R["ext"]
    X=np.load(f"{W}/mirror_xf_{name}.npy"); PT=(X[:3]@PM.T).T+X[3]
    bm2=bmesh.new(); vs=[bm2.verts.new(p) for p in PT]
    for f in F:
        try: bm2.faces.new([vs[i] for i in f][::-1])
        except ValueError: pass
    bvM=BVHTree.FromBMesh(bm2)
    b=bmesh.new(); b.from_mesh(L.data); bvL=BVHTree.FromBMesh(b)
    au=np.arange(e[0]-1.2,e[1]+1.2,G); av=np.arange(e[2]-1.4,e[3]+1.2,G)
    h=hf(bvL,c0,u,v,n,au,av); hm=hf(bvM,c0,u,v,n,au,av); d=h-hm; d=np.where(np.isnan(d),0,d)
    core=(d>0.03)&~np.isnan(h)&~np.isnan(hm)
    # marks only: sizeable raised patches clear of the window edge
    lab=np.zeros(core.shape,int); Zm=np.zeros_like(core); k=0
    for s0 in zip(*np.where(core)):
        if lab[s0]: continue
        k+=1; q=deque([s0]); lab[s0]=k; pts=[s0]
        while q:
            i,j=q.popleft()
            for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
                a_,b_=i+di,j+dj
                if 0<=a_<core.shape[0] and 0<=b_<core.shape[1] and core[a_,b_] and not lab[a_,b_]: lab[a_,b_]=k; q.append((a_,b_)); pts.append((a_,b_))
        P_=np.array(pts); border=(P_.min(0)<=12).any() or P_[:,0].max()>=core.shape[0]-13 or P_[:,1].max()>=core.shape[1]-13
        if len(pts)*G*G>0.3 and not border: Zm|=lab==k
    core=Zm; Z=dil(Zm,5)&~np.isnan(h)&~np.isnan(hm)
    rim=dil(Z,1)&~Z; print(f"{name}: mark {core.sum()*G*G:.2f} mm2, zone {Z.sum()*G*G:.2f} mm2, rim mismatch p50 {np.median(np.abs(d[rim]))*1000 if rim.any() else 0:.1f} max {np.abs(d[rim]).max()*1000 if rim.any() else 0:.1f} um",flush=True)
    b.free(); bm2.free()
    if core.sum()*G*G<0.05: continue
    r=HB.replace2(L,c0,u,v,n,au,av,h,hm,Z); print(f"  {name} replace: {r} {HB.stats(L)}",flush=True)
    np.savez_compressed(f"{W}/debolt_{name}.npz",Z=Z,au=au,av=av)
for x in bpy.data.objects: x.select_set(x is L)
bpy.ops.wm.stl_export(filepath=f"{W}/legs_debolt_world.stl",export_selected_objects=True)
L.data.transform(MW.inverted()); bpy.ops.wm.stl_export(filepath=f"{W}/legs_debolt_lib.stl",export_selected_objects=True)
print("DEBOLT done",HB.stats(L))
