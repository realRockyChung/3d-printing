import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Solid thickness of the helmet plume by filling it with 0.04 mm cubes: what share of the plume's volume sits in features thinner than
0.2 / 0.3 mm (removed by a morphological opening with a ball of that diameter), and where. usage: -- head.stl [tag]"""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; src=a[0]; tag=a[1] if len(a)>1 else "plume"
PIV=np.array([-5.65,-0.10,14.35]); RR=1.35; H=0.04
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); o=bpy.context.selected_objects[0]; me=o.data
bm=bmesh.new(); bm.from_mesh(me); bv=BVHTree.FromBMesh(bm); P=np.array([v.co[:] for v in bm.verts]); r=np.linalg.norm(P-PIV,axis=1)
sel=(r>RR)&(P[:,2]>13.6)&(P[:,0]<-4.5); lo=P[sel].min(0)-0.2; lo[2]=max(lo[2],13.9); hi=P[sel].max(0)+0.2
xs=np.arange(lo[0],hi[0],H); ys=np.arange(lo[1],hi[1],H); zs=np.arange(lo[2],hi[2],H); V=np.zeros((len(xs),len(ys),len(zs)),bool); d=Vector((0,0,1))
for i,x in enumerate(xs):
    for j,y in enumerate(ys):
        p=Vector((x,y,lo[2]-0.5)); ts=[]; t=lo[2]-0.5
        for _ in range(200):
            h=bv.ray_cast(p,d)
            if h[0] is None: break
            ts.append(h[0].z); p=h[0]+d*1e-5
        # start below the grid: is the start inside the helmet? decide by parity of all hits
        inside=(len(ts)%2==1)
        edges=[lo[2]-0.5]+ts
        for k in range(len(ts)+1):
            z0=edges[k]; z1=edges[k+1] if k<len(ts) else 1e9
            if inside:
                k0=np.searchsorted(zs,z0); k1=np.searchsorted(zs,z1); V[i,j,k0:k1]=True
            inside=not inside
X,Y,Z=np.meshgrid(xs,ys,zs,indexing="ij"); V&=(np.sqrt((X-PIV[0])**2+(Y-PIV[1])**2+(Z-PIV[2])**2)>RR)
print(f"PV {tag}: grid {V.shape}, plume volume {V.sum()*H**3:.2f} mm3",flush=True)
def ball(rv):
    k=int(np.ceil(rv)); return [(a_,b_,c_) for a_ in range(-k,k+1) for b_ in range(-k,k+1) for c_ in range(-k,k+1) if a_*a_+b_*b_+c_*c_<=rv*rv+1e-9]
def shift(A,s,fill):
    B=np.full(A.shape,fill); sl=[slice(None)]*3; dl=[slice(None)]*3
    for ax,v in enumerate(s):
        if v>0: sl[ax]=slice(0,-v); dl[ax]=slice(v,None)
        elif v<0: sl[ax]=slice(-v,None); dl[ax]=slice(0,v)
    B[tuple(dl)]=A[tuple(sl)]; return B
def opening(A,rv):
    E=A.copy()
    for s in ball(rv): E&=shift(A,s,False)
    D=np.zeros_like(A)
    for s in ball(rv): D|=shift(E,s,False)
    return D
rad=np.sqrt((X-PIV[0])**2+(Y-PIV[1])**2+(Z-PIV[2])**2); Rm=rad[V].max(); keep={}
for dia in (0.2,0.3):
    O=opening(V,dia/2/H); thin=V&~O; keep[dia]=thin
    print(f"PV   features thinner than {dia:.1f} mm: {100*thin.sum()/V.sum():.1f}% of the plume volume",flush=True)
    for a0,a1 in ((0,0.5),(0.5,0.75),(0.75,0.9),(0.9,1.01)):
        m=V&(rad>=RR+a0*(Rm-RR))&(rad<RR+a1*(Rm-RR))
        if m.sum(): print(f"PV      {int(a0*100):3d}-{int(min(a1,1)*100):3d}% of the way from holder to tip: {100*(thin&m).sum()/m.sum():.1f}% of that part's volume",flush=True)
# picture (side view): green = solid, yellow = only thinner than 0.3, red = thinner than 0.2 anywhere along the view line
side=V.any(axis=1); t3=keep[0.3].sum(axis=1)*H; t2=keep[0.2].sum(axis=1)*H; tot=V.sum(axis=1)*H
im=np.ones((len(zs),len(xs),3))*0.12; frac2=np.where(tot>0,t2/np.maximum(tot,1e-9),0); frac3=np.where(tot>0,t3/np.maximum(tot,1e-9),0)
col=np.where((frac2>0.5)[...,None],(1,0.15,0.1),np.where((frac3>0.5)[...,None],(1,0.8,0.15),(0.25,0.7,0.35))); im[side.T[::-1]]=col.transpose(1,0,2)[::-1][side.T[::-1]]
out=bpy.data.images.new("pv",len(xs),len(zs)); px=np.ones((len(zs),len(xs),4)); px[...,:3]=im[::-1]; out.pixels=px.ravel(); out.filepath_raw=_ROOT+f"/exports/work/scratch/plume_voxel_{tag}.png"; out.file_format='PNG'; out.save()
print("PV   through-thickness along the side view where more than half is thin (<0.2): %.1f%% of the silhouette; (<0.3): %.1f%%"%(100*(frac2>0.5)[side].mean(),100*(frac3>0.5)[side].mean()))
