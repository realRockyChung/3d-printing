"""Restore the lower helmet (back + sides) that the Meshy bust hid inside its collar.
Outer radius round the neck axis is continued down from z 8.0 with a rounded lower
edge (Keshig-like profile, bottom at z 6.8); back angles are replaced (drops the
ragged strip), side angles only filled (cheek plates kept). usage: -- <in> <out>"""
import bpy, bmesh, sys, time, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST=a[0],a[1]; VOX=0.02; t0=time.time()
AX=(-7.10,-0.06); ZREF=8.0; ZBOT=6.8; NECK=2.25
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); src=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(src.data); bvh=BVHTree.FromBMesh(bm)
P=np.array([v.co[:] for v in bm.verts]); lo=P.min(0)-0.3; hi=P.max(0)+0.3; n=np.ceil((hi-lo)/VOX).astype(int)
g=[lo[k]+(np.arange(n[k])+0.5)*VOX for k in range(3)]
votes=np.zeros(tuple(n),np.uint8)
for ax in range(3):
    u,v=[k for k in range(3) if k!=ax]; d=Vector([1.0 if k==ax else 0.0 for k in range(3)])
    for i in range(n[u]):
        for j in range(n[v]):
            p=[0,0,0]; p[u]=g[u][i]; p[v]=g[v][j]; p[ax]=lo[ax]; q=Vector(p); hits=[]
            while True:
                loc,nor,fi,dist=bvh.ray_cast(q,d)
                if loc is None: break
                if not hits or loc[ax]-hits[-1]>1e-5: hits.append(loc[ax])
                q=loc+d*1e-5
            if len(hits)%2: hits=hits[:-1]
            for k in range(0,len(hits),2):
                sl=[None]*3; sl[u]=i; sl[v]=j; sl[ax]=slice(np.searchsorted(g[ax],hits[k]),np.searchsorted(g[ax],hits[k+1])); votes[tuple(sl)]+=1
S=votes>=2; del votes
print(f"voxelized {n} ({time.time()-t0:.0f}s): {S.sum()*VOX**3:.2f} mm3")
# reference outline at ZREF (median of a thin band, smoothed round the head)
th=np.radians(np.arange(0,360,0.5)); Rref=np.zeros(len(th))
for i,t in enumerate(th):
    dv=Vector((math.cos(t),math.sin(t),0)); vals=[]
    for z in (ZREF-0.04,ZREF,ZREF+0.04):
        loc,nor,fi,dist=bvh.ray_cast(Vector((AX[0],AX[1],z))+dv*9,-dv)
        if loc is not None: vals.append(9-dist)
    Rref[i]=np.median(vals) if vals else np.nan
Rref=np.where(np.isnan(Rref),np.nanmedian(Rref),Rref)
k=np.ones(9)/9; Rref=np.convolve(np.r_[Rref[-4:],Rref,Rref[:4]],k,'valid')
def gprof(z): return 1-0.32*np.clip((ZREF-z)/(ZREF-ZBOT),0,1)**2.5
deg=lambda t:(np.degrees(t)+360)%360
def wback(dg): return np.clip((np.minimum(dg,360-dg)-95)/15,0,1)     # 1 for |angle|>=110 (back), 0 below 95
def wside(dg): return np.clip((np.minimum(dg,360-dg)-55)/15,0,1)     # sides from ~55-70 deg
GX,GY=np.meshgrid(g[0],g[1],indexing="ij"); TT=np.arctan2(GY-AX[1],GX-AX[0]); RR=np.hypot(GX-AX[0],GY-AX[1]); DG=deg(TT)
ti=np.clip(np.round(DG/0.5).astype(int)%len(th),0,len(th)-1); RrefG=Rref[ti]; WB=wback(DG); WS=wside(DG)
zone=np.zeros(tuple(n),bool); added=removed=0
for kz,z in enumerate(g[2]):
    if z<6.3 or z>ZREF: continue
    Rn=RrefG*gprof(z)
    old=S[:,:,kz].copy()
    if z>=ZBOT:
        ext=(RR<Rn)&(WS>0.5)
        back=(WB>0.5)&(RR>NECK)
        new=np.where(back,RR<Rn,old|ext)
        zz=(WS>0.5)&(RR>NECK-0.05)
    else:
        back=(WB>0.5)&(RR>NECK)
        new=np.where(back,False,old)                        # under the rim: only the neck at the back
        zz=back
    S[:,:,kz]=new; zone[:,:,kz]=zz
    added+=(new&~old).sum(); removed+=(old&~new).sum()
# clean neck between Head_2's ring and the helmet's lower edge (Keshig neck radius), and the chin underside
NR=2.0
for kz,z in enumerate(g[2]):
    if 6.22<z<6.95:
        ring=(RR<NR+0.45)&(RR>NR-0.6)&((WS>0.5)|(z<6.75))
        S[:,:,kz]=np.where(ring&(RR>=NR)&~(WS<=0.5),False,S[:,:,kz])
        S[:,:,kz]|=RR<NR
        zone[:,:,kz]|=ring
    if 6.0<z<7.1:
        zone[:,:,kz]|=(WS<=0.5)&(RR>NR-0.05)&(RR<4.6)
print(f"lower helmet: +{added*VOX**3:.2f} mm3, -{removed*VOX**3:.2f} mm3; ref outline radius {Rref.min():.2f}-{Rref.max():.2f}")
def dil(m):
    o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; o[:,:,1:]|=m[:,:,:-1]; o[:,:,:-1]|=m[:,:,1:]; return o
seed=tuple(((np.array([AX[0],AX[1],9.0])-lo)/VOX).astype(int)); F=np.zeros_like(S); F[seed]=True
while True:
    prev=F.sum()
    for _ in range(25): F=dil(F)&S
    if F.sum()==prev: break
print(f"crumbs dropped: {(S&~F).sum()*VOX**3:.4f} mm3"); S=F
Fp=np.pad(S,1); N1=np.array(Fp.shape)+1
def vid(i,j,k): return (i*N1[1]+j)*N1[2]+k
corner={0:[(0,0,0),(0,1,0),(0,1,1),(0,0,1)],1:[(0,0,0),(0,0,1),(1,0,1),(1,0,0)],2:[(0,0,0),(1,0,0),(1,1,0),(0,1,0)]}; allq=[]
for ax in range(3):
    sh=[0,0,0]; sh[ax]=1; A_=Fp[:Fp.shape[0]-sh[0],:Fp.shape[1]-sh[1],:Fp.shape[2]-sh[2]]; B_=Fp[sh[0]:,sh[1]:,sh[2]:]
    for sign,cells in ((1,np.argwhere(A_&~B_)),(-1,np.argwhere(~A_&B_))):
        base=cells+np.array(sh); q=np.stack([vid(base[:,0]+dx,base[:,1]+dy,base[:,2]+dz) for dx,dy,dz in corner[ax]],1)
        allq.append(q[:,::-1] if sign<0 else q)
Q=np.concatenate(allq); uq,inv=np.unique(Q,return_inverse=True); Q=inv.reshape(-1,4)
V=np.stack([uq//(N1[1]*N1[2]),(uq//N1[2])%N1[1],uq%N1[2]],1)*VOX+(lo-VOX)
me=bpy.data.meshes.new("shell"); me.from_pydata(V.tolist(),[],Q.tolist()); me.update(); o=bpy.data.objects.new("shell",me); bpy.context.scene.collection.objects.link(o)
for x in bpy.data.objects: x.select_set(x is o)
bpy.context.view_layer.objects.active=o
r=o.modifiers.new("v",'REMESH'); r.mode='VOXEL'; r.voxel_size=0.010; bpy.ops.object.modifier_apply(modifier="v")
print(f"remeshed: {len(o.data.polygons):,} faces ({time.time()-t0:.0f}s)")
X=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",X); X=X.reshape(-1,3)
ijk=np.clip(((X-lo)/VOX).astype(int),0,n-1); Zd=zone.copy()
for _ in range(3): Zd=dil(Zd)
inzone=Zd[ijk[:,0],ijk[:,1],ijk[:,2]]
moved=0
for i in np.where(~inzone)[0]:
    loc,nor,fi,dist=bvh.find_nearest(Vector(X[i]))
    if dist is not None and dist<0.06: X[i]=loc; moved+=1
print(f"snapped {moved:,} verts to the original")
me=o.data; nv=len(me.vertices); E=np.zeros(len(me.edges)*2,np.int64); me.edges.foreach_get("vertices",E); E=E.reshape(-1,2)
dg_=np.bincount(E.ravel(),minlength=nv).astype(float); w=inzone.astype(float); cap=np.where(inzone,0.05,0.0); tot=np.zeros(nv)
for it in range(40):
    me.vertices.foreach_set("co",X.ravel()); me.update(); N=np.zeros(nv*3); me.vertices.foreach_get("normal",N); N=N.reshape(-1,3)
    Sm=np.zeros((nv,3)); np.add.at(Sm,E[:,0],X[E[:,1]]); np.add.at(Sm,E[:,1],X[E[:,0]]); avg=Sm/np.maximum(dg_,1)[:,None]
    dn=np.clip(np.einsum("ij,ij->i",avg-X,N)*w,-0.004,0.004); nt=np.clip(tot+dn,-cap,cap); X=X+N*(nt-tot)[:,None]; tot=nt
me.vertices.foreach_set("co",X.ravel()); me.update()
d=o.modifiers.new("d",'DECIMATE'); d.ratio=min(1,1500000/len(me.polygons)); bpy.ops.object.modifier_apply(modifier="d")
b=bmesh.new(); b.from_mesh(o.data)
for _ in range(3):
    bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4); bmesh.ops.dissolve_degenerate(b,dist=1e-4,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
print(f"head: {len(b.faces):,} tris NM {sum(1 for e in b.edges if not e.is_manifold)} boundary {sum(1 for e in b.edges if e.is_boundary)} vol {b.calc_volume(signed=True):.2f} mm3 ({time.time()-t0:.0f}s)")
b.to_mesh(o.data); b.free()
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=DST,export_selected_objects=True)
