import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Sand the lightning bolt off the shoulder pad and emboss the user's dragon.

1. Bolt removal: the bolt is fused into the pad mesh. Fit a smooth quadratic
   dome y=f(X,Z) to the field by robust least squares (iteratively dropping the
   raised border band, rivets and bolt as outliers), then grow the connected set
   of raised vertices from the bolt centre and press them down onto f.
   Topology is unchanged, so the pad stays manifold; collapsed side walls are
   removed with dissolve_degenerate.
2. Dragon: refs/dragon_mask.npy (traced from refs/dragon_pad_design.png) mapped
   onto the field at one uniform scale, head toward +X (= forward on the rider).
   Each mask pixel becomes a cell of a closed relief solid that follows the dome
   along the surface normal: rounded top (higher in the middle of each stroke),
   0.12 mm keyed into the pad so it fuses when sliced.
Output: exports/work/pad_dragon_A.stl  (as-shipped hand; B = mirror in Y)
"""
import bpy, bmesh, math, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT
H_RELIEF=0.30      # mm, crown height of the dragon above the field
H_EDGE=0.09        # mm, height at the stroke edge (crisp vertical edge for paint)
KEY=0.12           # mm, how far the relief sinks into the pad
ROUND_R=0.12       # mm, distance from edge over which the crown rises
FIT=0.94           # dragon height as a fraction of the field height

# ---- pad render frame (from strip_bolt.py): 800 px = 14 mm, centre px (400,400)
PX=14.0/800; CX,CZ=-62.731,101.406
def px2mm(px,py): return CX-(px-400)*PX, CZ-(py-400)*PX     # image-right = -X

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=f"{ROOT}/exports/work/pad_plain.stl"); pad=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(pad.data); bm.normal_update()
bvh=BVHTree.FromBMesh(bm)
def cast(X,Z):
    loc,nor,i,d=bvh.ray_cast(Vector((X,30,Z)),Vector((0,-1,0)))
    return loc,nor

# ---- 1. robust dome fit over the field region
# The recessed field is the inside of the arch: from the face render, an
# ellipse centred (400,590) px, semi-axes 245 x 345, above the bottom band (y<585).
def mm2px(X,Z): return 400-(X-CX)/PX, 400-(Z-CZ)/PX
def in_field(pxx,py,m=0):
    return ((pxx-400)/(245-m))**2+((py-590)/(345-m))**2<1 and py<585-m
def in_bolt(pxx,py,m=0): return 222-m<=pxx<=583+m and 248-m<=py<=567+m
pts=[]
for py in range(230,586,4):
    for pxx in range(150,652,4):
        if in_field(pxx,py,12) and not in_bolt(pxx,py,10):
            X,Z=px2mm(pxx,py); loc,nor=cast(X,Z)
            if loc is not None: pts.append((X,Z,loc.y))
P=np.array(pts)
def design(X,Z): return np.stack([np.ones_like(X),X,Z,X*X,X*Z,Z*Z],-1)
keep=np.ones(len(P),bool)
for it in range(10):
    A=design(P[keep,0],P[keep,1]); coef,*_=np.linalg.lstsq(A,P[keep,2],rcond=None)
    res=P[:,2]-design(P[:,0],P[:,1])@coef
    keep=np.abs(res)<max(0.01,4*np.std(res[keep]))
print(f"DOME FIT: {keep.sum()}/{len(P)} bare-field samples, residual rms {np.sqrt(np.mean(res[keep]**2))*1000:.1f} um, max |res| {np.abs(res).max()*1000:.0f} um")
def f(X,Z): return float(design(np.array([X]),np.array([Z]))@coef)
region=set()
for v in bm.verts:
    pxx,py=mm2px(v.co.x,v.co.z)
    if in_field(pxx,py,4) and in_bolt(pxx,py,6) and v.co.y>f(v.co.x,v.co.z)+0.02 and v.normal.y>-0.2:
        region.add(v.index)
bm.verts.ensure_lookup_table()
for i in region:
    v=bm.verts[i]; v.co.y=f(v.co.x,v.co.z)
r=bmesh.ops.dissolve_degenerate(bm,dist=2e-4,edges=bm.edges[:])
bm.normal_update()
nm=sum(1 for e in bm.edges if not e.is_manifold)
print(f"BOLT SANDED: {len(region)} verts pressed onto the dome; NM edges after {nm}; vol {bm.calc_volume(signed=True):.2f} mm3 (was 208.0)")
bm.to_mesh(pad.data); pad.data.update()
bvh=BVHTree.FromBMesh(bm)

# ---- 2. dragon relief
mask=np.load(f"{ROOT}/refs/dragon_mask.npy")
# remove diagonal-only contacts (vertex pinches) by filling one side
for _ in range(3):
    a=mask[:-1,:-1]; b=mask[:-1,1:]; c=mask[1:,:-1]; d=mask[1:,1:]
    p1=a&d&~b&~c; p2=b&c&~a&~d
    mask[:-1,1:]|=p1; mask[:-1,:-1]|=p2
H,W=mask.shape
# field in the design image: top y 55, bottom-band top y 383, centre x 355
img_top,img_bot,img_cx=55,383,355
kes_top=CZ-(235-400)*PX; kes_bot=CZ-(590-400)*PX
K=(kes_top-kes_bot)/(img_bot-img_top)*FIT                        # mm per design px
Zc=(kes_top+kes_bot)/2; ic=(img_top+img_bot)/2
def node_xz(i,j): return CX-(j-img_cx)*K, Zc-(i-ic)*K             # head (small j) -> +X
print(f"DRAGON MAP: {K*1000:.1f} um per design px; dragon {int(mask.sum())} px")
# distance-to-edge per cell (in px) via iterative erosion
dist=np.zeros(mask.shape,np.float32); cur=mask.copy(); n=0; maxn=int(math.ceil(ROUND_R/K))+1
while cur.any() and n<maxn:
    n+=1; dist[cur]=n
    s=cur.copy(); s[1:,:]&=cur[:-1,:]; s[:-1,:]&=cur[1:,:]; s[:,1:]&=cur[:,:-1]; s[:,:-1]&=cur[:,1:]; cur=s
dist[cur]=maxn
out=bmesh.new(); top={}; bot={}
def node(i,j):
    if (i,j) in top: return top[(i,j)],bot[(i,j)]
    X,Z=node_xz(i,j)
    # base on the fitted dome (25 um rms to the real field) and its analytic
    # normal; hit normals on the sanded area come from collapsed walls and point anywhere
    e=1e-3; y=f(X,Z); dX=(f(X+e,Z)-f(X-e,Z))/(2*e); dZ=(f(X,Z+e)-f(X,Z-e))/(2*e)
    loc=Vector((X,y,Z)); nor=Vector((-dX,1.0,-dZ)).normalized()
    # crown height from the adjacent cells' distance to the stroke edge
    ds=[dist[ii,jj] if 0<=ii<H and 0<=jj<W and mask[ii,jj] else 0 for ii,jj in ((i-1,j-1),(i-1,j),(i,j-1),(i,j))]
    t=min(1.0,(min(ds))*K/ROUND_R) if min(ds)>0 else 0.0
    h=H_EDGE+(H_RELIEF-H_EDGE)*math.sin(t*math.pi/2)
    top[(i,j)]=out.verts.new(loc+nor*h); bot[(i,j)]=out.verts.new(loc-nor*KEY)
    return top[(i,j)],bot[(i,j)]
for i,j in zip(*np.where(mask)):
    c=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]          # TL,TR,BR,BL in image space
    T=[node(*q)[0] for q in c]; B=[node(*q)[1] for q in c]
    out.faces.new(T); out.faces.new(B[::-1])
    for (a,b),(di,dj) in zip(((0,1),(1,2),(2,3),(3,0)),((-1,0),(0,1),(1,0),(0,-1))):
        ni,nj=i+di,j+dj
        if not (0<=ni<H and 0<=nj<W and mask[ni,nj]):
            out.faces.new((T[b],T[a],B[a],B[b]))
vol=out.calc_volume(signed=True)
if vol<0: bmesh.ops.reverse_faces(out,faces=out.faces[:]); vol=-vol
nm2=sum(1 for e in out.edges if not e.is_manifold)
print(f"RELIEF: {len(out.faces):,} faces, NM {nm2}, vol {vol:.2f} mm3")
me=bpy.data.meshes.new("dragon"); out.to_mesh(me)
dr=bpy.data.objects.new("Dragon",me); bpy.context.scene.collection.objects.link(dr)
# join relief + sanded pad into one object (two closed shells, overlapping = union when sliced)
for o in bpy.data.objects: o.select_set(o in (pad,dr))
bpy.context.view_layer.objects.active=pad; bpy.ops.object.join()
bpy.ops.wm.stl_export(filepath=f"{ROOT}/exports/work/pad_dragon_A.stl",export_selected_objects=True)
print("saved exports/work/pad_dragon_A.stl")
