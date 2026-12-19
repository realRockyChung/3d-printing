"""Isolate a Meshy head from a bust without trimming the face.
1 sloped plane cut under the chin/neck (keep above), cap
2 majority-vote voxels (3 units); erode K, flood from the seed, grow back K
  inside the solid -> head mask (thin contacts with collar/back plate break)
3 keep original faces inside the head mask -> open head piece (detail intact)
usage: -- <bust.stl> <out_open.stl> px,py,pz nx,ny,nz sx,sy,sz [vox] [K]"""
import bpy, bmesh, sys, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST=a[0],a[1]
pco,pno,seed=[np.array([float(t) for t in s.split(",")]) for s in a[2:5]]
VOX=float(a[5]) if len(a)>5 else 3.0; KS=[int(a[6])] if len(a)>6 else [1,2,3,4]
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); o=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-4)
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=pco,plane_no=pno,clear_inner=True)
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0)
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
bvh=BVHTree.FromBMesh(bm)
P=np.array([v.co[:] for v in bm.verts]); lo=P.min(0)-3*VOX; hi=P.max(0)+3*VOX; n=np.ceil((hi-lo)/VOX).astype(int)
print(f"cut: {len(bm.faces):,} faces; grid {n} = {np.prod(n)/1e6:.0f}M")
votes=np.zeros(tuple(n),np.uint8)
for ax in range(3):
    u,v=[k for k in range(3) if k!=ax]; d=Vector([1.0 if k==ax else 0.0 for k in range(3)]); cent=lo[ax]+(np.arange(n[ax])+0.5)*VOX
    for i in range(n[u]):
        for j in range(n[v]):
            p=[0,0,0]; p[u]=lo[u]+(i+0.5)*VOX; p[v]=lo[v]+(j+0.5)*VOX; p[ax]=lo[ax]; q=Vector(p); hits=[]
            while True:
                loc,nor,fi,dist=bvh.ray_cast(q,d)
                if loc is None: break
                if not hits or loc[ax]-hits[-1]>1e-4: hits.append(loc[ax])
                q=loc+d*1e-4
            if len(hits)%2: hits=hits[:-1]
            for k in range(0,len(hits),2):
                sl=[None]*3; sl[u]=i; sl[v]=j; sl[ax]=slice(np.searchsorted(cent,hits[k]),np.searchsorted(cent,hits[k+1])); votes[tuple(sl)]+=1
inside=votes>=2; del votes
print(f"voxelized ({time.time()-t0:.0f}s): {inside.sum()/1e6:.2f}M solid voxels")
def dil(m):
    o_=m.copy(); o_[1:]|=m[:-1]; o_[:-1]|=m[1:]; o_[:,1:]|=m[:,:-1]; o_[:,:-1]|=m[:,1:]; o_[:,:,1:]|=m[:,:,:-1]; o_[:,:,:-1]|=m[:,:,1:]; return o_
def ero(m): return ~dil(~m)
def flood(mask,s):
    F=np.zeros_like(mask); F[s]=True
    if not mask[s]: return F
    while True:
        prev=F.sum()
        for _ in range(15): F=dil(F)&mask
        if F.sum()==prev: return F
# competitive flood: head seed = core capsule round the head axis, body seed = solid far from the axis (below plume)
cx,cy=seed[0],seed[1]
gx=lo[0]+(np.arange(n[0])+0.5)*VOX; gy=lo[1]+(np.arange(n[1])+0.5)*VOX; gz=lo[2]+(np.arange(n[2])+0.5)*VOX
rad=np.hypot(gx[:,None]-cx,gy[None,:]-cy)[:,:,None]
H=inside&(rad<150)&((gz>-250)&(gz<150))[None,None,:]
B=inside&(rad>420)&(gz<260)[None,None,:]
del rad
claimed=H|B; it=0
while True:
    nh=dil(H)&inside&~claimed; nb=dil(B)&inside&~claimed&~nh
    if not nh.any() and not nb.any(): break
    H|=nh; B|=nb; claimed|=nh|nb; it+=1
idx=np.argwhere(H); b0=idx.min(0)*VOX+lo; b1=idx.max(0)*VOX+lo
print(f"competitive flood {it} steps ({time.time()-t0:.0f}s): head {H.sum()/1e6:.2f}M voxels ({H.sum()/inside.sum()*100:.0f}%), bbox {b0.round(0)}..{b1.round(0)}; unclaimed {(inside&~claimed).sum()}")
F=dil(H)&~B
F=dil(F)
dead=[]
for f in bm.faces:
    c=(np.array(f.calc_center_median()[:])-lo)/VOX; c=tuple(np.clip(c.astype(int),0,n-1))
    if not F[c]: dead.append(f)
bmesh.ops.delete(bm,geom=dead,context='FACES'); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
P=np.array([v.co[:] for v in bm.verts])
print(f"head piece {len(bm.faces):,} faces, {sum(1 for e in bm.edges if e.is_boundary)} open edges, bbox {P.min(0).round(0)}..{P.max(0).round(0)}")
bm.to_mesh(o.data); bm.free(); bpy.ops.wm.stl_export(filepath=DST)
