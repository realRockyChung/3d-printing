"""Fill hairline grooves (CAD outline lines Meshy carved into the pad).
1. Voxelize the solid at VOX mm by ray parity along +Y, one ray per (x,z) column.
2. Morphological closing: dilate R voxels then erode R voxels (6-connected).
   Fills any groove narrower than ~2*R*VOX; wider shapes (fin gaps, rivets,
   the hollow) are untouched.
3. The filled voxels (closed AND NOT original) become a closed cube mesh,
   joined with the pad, voxel-remeshed together (union), decimated.
usage: -- <in.stl> <out.stl> [vox_mm] [R]"""
import bpy, bmesh, sys, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST=a[0],a[1]
VOX=float(a[2]) if len(a)>2 else 0.015; R=int(a[3]) if len(a)>3 else 3
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=SRC); pad=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(pad.data); bvh=BVHTree.FromBMesh(bm)
V=np.array([v.co[:] for v in pad.data.vertices]); lo=V.min(0)-(R+2)*VOX; hi=V.max(0)+(R+2)*VOX
n=np.ceil((hi-lo)/VOX).astype(int); nx,ny,nz=n
print(f"grid {nx} x {ny} x {nz} = {nx*ny*nz/1e6:.0f}M voxels at {VOX*1000:.0f} um")
occ=np.zeros((nx,ny,nz),bool)
ycent=lo[1]+(np.arange(ny)+0.5)*VOX
d=Vector((0,1,0)); odd=0
for ix in range(nx):
    x=lo[0]+(ix+0.5)*VOX
    for iz in range(nz):
        z=lo[2]+(iz+0.5)*VOX
        o=Vector((x,lo[1],z)); hits=[]
        while True:
            loc,nor,i,dist=bvh.ray_cast(o,d)
            if loc is None: break
            if not hits or loc.y-hits[-1]>1e-6: hits.append(loc.y)
            o=Vector((x,loc.y+1e-6,z))
        if len(hits)%2: odd+=1; hits=hits[:-1]
        for k in range(0,len(hits),2):
            j0=np.searchsorted(ycent,hits[k]); j1=np.searchsorted(ycent,hits[k+1])
            occ[ix,j0:j1,iz]=True
print(f"voxelized in {time.time()-t0:.0f}s; {occ.sum()/1e6:.1f}M solid voxels; odd-parity columns {odd}")
def dilate(m):
    o=m.copy()
    o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; o[:,:,1:]|=m[:,:,:-1]; o[:,:,:-1]|=m[:,:,1:]
    return o
def erode(m):
    o=m.copy()
    o[1:]&=m[:-1]; o[:-1]&=m[1:]; o[:,1:]&=m[:,:-1]; o[:,:-1]&=m[:,1:]; o[:,:,1:]&=m[:,:,:-1]; o[:,:,:-1]&=m[:,:,1:]
    o[0]=o[-1]=False; o[:,0]=o[:,-1]=False; o[:,:,0]=o[:,:,-1]=False
    return o
c=occ
for _ in range(R): c=dilate(c)
for _ in range(R): c=erode(c)
fill=c&~occ
print(f"closing R={R} ({2*R*VOX*1000:.0f} um max groove width): {fill.sum():,} voxels to fill ({fill.sum()*VOX**3:.3f} mm3)")
del c
# closed cube mesh of the fill voxels (faces only where a fill voxel meets a non-fill voxel)
out=bmesh.new(); vmap={}
def vert(i,j,k):
    key=(i,j,k)
    if key not in vmap: vmap[key]=out.verts.new((lo[0]+i*VOX,lo[1]+j*VOX,lo[2]+k*VOX))
    return vmap[key]
F=np.pad(fill,1)
quads={0:[(0,0,0),(0,1,0),(0,1,1),(0,0,1)],1:[(0,0,0),(0,0,1),(1,0,1),(1,0,0)],2:[(0,0,0),(1,0,0),(1,1,0),(0,1,0)]}
nf=0
for ax in range(3):
    sh=[0,0,0]; sh[ax]=1
    a_=F[1:-1,1:-1,1:-1]
    b_=F[1+sh[0]:F.shape[0]-1+sh[0],1+sh[1]:F.shape[1]-1+sh[1],1+sh[2]:F.shape[2]-1+sh[2]]
    for sign,cells in ((1,np.argwhere(a_&~b_)),(-1,np.argwhere(~a_&b_))):
        for i,j,k in cells:
            base=[i+sh[0],j+sh[1],k+sh[2]]
            q=[vert(base[0]+dx,base[1]+dy,base[2]+dz) for dx,dy,dz in quads[ax]]
            if sign<0: q=q[::-1]
            try: out.faces.new(q); nf+=1
            except ValueError: pass
bmesh.ops.recalc_face_normals(out,faces=out.faces[:])
me=bpy.data.meshes.new("fill"); out.to_mesh(me); out.free()
fo=bpy.data.objects.new("fill",me); bpy.context.scene.collection.objects.link(fo)
print(f"fill mesh {nf:,} faces")
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active=pad; bpy.ops.object.join()
r=pad.modifiers.new("vox",'REMESH'); r.mode='VOXEL'; r.voxel_size=0.018
bpy.ops.object.modifier_apply(modifier="vox")
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
dm=pad.modifiers.new("dec",'DECIMATE'); dm.ratio=600000/len(pad.data.polygons); bpy.ops.object.modifier_apply(modifier="dec")
b=bmesh.new(); b.from_mesh(pad.data)
bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4); bmesh.ops.dissolve_degenerate(b,dist=1e-4,edges=b.edges[:])
bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
print(f"result {len(b.faces):,} tris vol {b.calc_volume(signed=True):+.2f} mm3"); b.to_mesh(pad.data); b.free()
bpy.ops.wm.stl_export(filepath=DST)
print(f"wrote {DST.split('/')[-1]} in {time.time()-t0:.0f}s")
