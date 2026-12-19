"""Turn an open/leaky mesh into a watertight solid that keeps its surface detail.
1. inside/outside per voxel by ray parity along X, Y and Z (majority vote, so
   a few holes only flip a few voxels)
2. voxel cube shell -> voxel remesh (closed, smooth)
3. shrinkwrap back onto the original surface where it is within SNAP voxels
usage: -- <in.stl> <out.stl> <voxel units> [snap voxels]"""
import bpy, bmesh, sys, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST,VOX=a[0],a[1],float(a[2]); SNAP=float(a[3]) if len(a)>3 else 3
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); src=bpy.context.selected_objects[0]; src.name="src"
bm=bmesh.new(); bm.from_mesh(src.data); bvh=BVHTree.FromBMesh(bm)
P=np.array([v.co[:] for v in bm.verts]); lo=P.min(0)-2*VOX; hi=P.max(0)+2*VOX; n=np.ceil((hi-lo)/VOX).astype(int)
print(f"grid {n[0]}x{n[1]}x{n[2]} = {np.prod(n)/1e6:.0f}M at {VOX} units")
votes=np.zeros(tuple(n),np.uint8)
for ax in range(3):
    u,v=[k for k in range(3) if k!=ax]; d=Vector([1.0 if k==ax else 0.0 for k in range(3)])
    cent=lo[ax]+(np.arange(n[ax])+0.5)*VOX; odd=0
    for i in range(n[u]):
        for j in range(n[v]):
            p=[0,0,0]; p[u]=lo[u]+(i+0.5)*VOX; p[v]=lo[v]+(j+0.5)*VOX; p[ax]=lo[ax]
            o=Vector(p); hits=[]
            while True:
                loc,nor,fi,dist=bvh.ray_cast(o,d)
                if loc is None: break
                if not hits or loc[ax]-hits[-1]>1e-4: hits.append(loc[ax])
                o=loc+d*1e-4
            if len(hits)%2: odd+=1; hits=hits[:-1]
            for k in range(0,len(hits),2):
                j0=np.searchsorted(cent,hits[k]); j1=np.searchsorted(cent,hits[k+1])
                idx=[i,j]; sl=[None]*3; sl[u]=i; sl[v]=j; sl[ax]=slice(j0,j1)
                votes[tuple(sl)]+=1
    print(f"  axis {'XYZ'[ax]} done ({time.time()-t0:.0f}s), odd-parity rays {odd}")
inside=votes>=2; del votes
# optional: open (erode K, grow back K) only behind the head and below ZTOP, removing thin flaps left by a cut
if len(a)>4:
    K=int(a[4]); cx,cy,fx,fy,ZTOP=[float(t) for t in a[5].split(",")]
    gx=lo[0]+(np.arange(n[0])+0.5)*VOX; gy=lo[1]+(np.arange(n[1])+0.5)*VOX; gz=lo[2]+(np.arange(n[2])+0.5)*VOX
    region=(((gx[:,None]-cx)*fx+(gy[None,:]-cy)*fy)<-50)[:,:,None]&(gz<ZTOP)[None,None,:]
    def dil(m):
        o_=m.copy(); o_[1:]|=m[:-1]; o_[:-1]|=m[1:]; o_[:,1:]|=m[:,:-1]; o_[:,:-1]|=m[:,1:]; o_[:,:,1:]|=m[:,:,:-1]; o_[:,:,:-1]|=m[:,:,1:]; return o_
    e=inside.copy()
    for _ in range(K): e=~dil(~e)
    for _ in range(K): e=dil(e)&inside
    removed=inside&~e&region; inside=inside&~removed
    print(f"opened K={K} behind the head: removed {removed.sum():,} voxels of thin flaps")
print(f"inside voxels {inside.sum()/1e6:.2f}M -> volume {inside.sum()*VOX**3:.0f} (mesh signed vol {bm.calc_volume(signed=True):.0f})")
# cube shell with numpy, shared lattice vertices
F=np.pad(inside,1); verts={}; quads=[]
N1=np.array(F.shape)+1
def vid(ii,jj,kk): return (ii*N1[1]+jj)*N1[2]+kk
corner={0:[(0,0,0),(0,1,0),(0,1,1),(0,0,1)],1:[(0,0,0),(0,0,1),(1,0,1),(1,0,0)],2:[(0,0,0),(1,0,0),(1,1,0),(0,1,0)]}
allq=[]
for ax in range(3):
    sh=[0,0,0]; sh[ax]=1
    A=F[:F.shape[0]-sh[0],:F.shape[1]-sh[1],:F.shape[2]-sh[2]]; B=F[sh[0]:,sh[1]:,sh[2]:]
    for sign,cells in ((1,np.argwhere(A&~B)),(-1,np.argwhere(~A&B))):
        base=cells+np.array(sh)
        q=np.stack([vid(base[:,0]+dx,base[:,1]+dy,base[:,2]+dz) for dx,dy,dz in corner[ax]],1)
        if sign<0: q=q[:,::-1]
        allq.append(q)
Q=np.concatenate(allq); uniq,inv=np.unique(Q,return_inverse=True); Q=inv.reshape(-1,4)
kk=uniq%N1[2]; jj=(uniq//N1[2])%N1[1]; ii=uniq//(N1[1]*N1[2])
V=np.stack([ii,jj,kk],1)*VOX+(lo-VOX)
me=bpy.data.meshes.new("shell"); me.from_pydata(V.tolist(),[],Q.tolist()); me.update()
sh_o=bpy.data.objects.new("shell",me); bpy.context.scene.collection.objects.link(sh_o)
print(f"cube shell {len(Q):,} quads ({time.time()-t0:.0f}s)")
bpy.context.view_layer.objects.active=sh_o
for o in bpy.data.objects: o.select_set(o is sh_o)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
r=sh_o.modifiers.new("v",'REMESH'); r.mode='VOXEL'; r.voxel_size=VOX*0.5; r.use_smooth_shade=False
bpy.ops.object.modifier_apply(modifier="v")
sm=sh_o.modifiers.new("s",'CORRECTIVE_SMOOTH'); sm.iterations=6; sm.use_only_smooth=True; bpy.ops.object.modifier_apply(modifier="s")
sw=sh_o.modifiers.new("w",'SHRINKWRAP'); sw.target=src; sw.wrap_method='NEAREST_SURFACEPOINT'
vg=sh_o.vertex_groups.new(name="near"); 
# only snap vertices within SNAP voxels of the original surface
W=[]
for v in sh_o.data.vertices:
    loc,nor,fi,dist=bvh.find_nearest(v.co)
    if dist is not None and dist<SNAP*VOX: W.append(v.index)
vg.add(W,1.0,'REPLACE'); sw.vertex_group="near"; bpy.ops.object.modifier_apply(modifier="w")
print(f"snapped {len(W):,} of {len(sh_o.data.vertices):,} verts to the original surface")
b=bmesh.new(); b.from_mesh(sh_o.data); bmesh.ops.triangulate(b,faces=b.faces[:])
nm=sum(1 for e in b.edges if not e.is_manifold); bd=sum(1 for e in b.edges if e.is_boundary)
print(f"result {len(b.faces):,} tris NM {nm} boundary {bd} vol {b.calc_volume(signed=True):.0f} ({time.time()-t0:.0f}s)")
b.to_mesh(sh_o.data); b.free()
for o in bpy.data.objects: o.select_set(o is sh_o)
bpy.ops.wm.stl_export(filepath=DST,export_selected_objects=True)
