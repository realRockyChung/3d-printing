"""Repair the right-back of the Chinese-marine head from its mirror image.
A: notch in the riveted band  -> add (mirror ∩ boxA)
B: ragged plate at lower back -> remove (boxB − mirror)
neck: fill the air gap between Head_2's ring and the sloped underside
then voxel rebuild 18 um, decimate 600k, capped smoothing of the patched zones.
usage: -- <in.stl> <out.stl>"""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST=a[0],a[1]
AX=(-7.10,-0.06); RING_TOP=6.15
BOXA=((-10.7,-8.0),(0.2,4.0),(8.40,9.70)); BOXB=((-10.9,-6.6),(0.2,4.0),(6.45,8.40))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); H=bpy.context.selected_objects[0]; H.name="H"
P=np.array([v.co[:] for v in H.data.vertices])
# mirror plane: yaw about the neck axis + offset, fitted on the helmet minus damage zones (both sides) and plume
def inb(Q,b,mir=False):
    yy=-Q[:,1] if mir else Q[:,1]
    return (Q[:,0]>b[0][0])&(Q[:,0]<b[0][1])&(yy>b[1][0])&(yy<b[1][1])&(Q[:,2]>b[2][0])&(Q[:,2]<b[2][1])
ok=(P[:,2]>6.6)&(P[:,2]<12.3)
for bb in (BOXA,BOXB): ok&=~inb(P,bb)&~inb(P,bb,True)
sel=P[ok][::6]; kd=KDTree(len(sel)); [kd.insert(Vector(p),i) for i,p in enumerate(sel)]; kd.balance()
def mirror_pts(Q,yaw,y0):
    c,s_=math.cos(yaw),math.sin(yaw); n=np.array([-s_,c])   # plane normal (lateral), through (AX[0],y0)
    d=(Q[:,:2]-np.array([AX[0],y0]))@n; R_=Q.copy(); R_[:,:2]-=2*d[:,None]*n; return R_
def err(yaw,y0): q=mirror_pts(sel[::4],yaw,y0); return float(np.median([kd.find(Vector(p))[2] for p in q]))
best=min(((err(math.radians(t),y0),t,y0) for t in np.arange(-3,3.01,0.5) for y0 in np.arange(-0.3,0.31,0.05)))
best=min(((err(math.radians(t),y0),t,y0) for t in np.arange(best[1]-0.5,best[1]+0.51,0.1) for y0 in np.arange(best[2]-0.05,best[2]+0.051,0.01)))
e,YAW,y0=best; print(f"mirror plane: yaw {YAW:.1f} deg, y {y0:.2f}, median mirror error {e*1000:.0f} um")
def dup(o,name):
    c=o.copy(); c.data=o.data.copy(); c.name=name; bpy.context.scene.collection.objects.link(c); return c
M=dup(H,"M"); T0=Matrix.Translation((AX[0],y0,0)); Rz=Matrix.Rotation(math.radians(YAW),4,'Z')
M.data.transform(T0@Rz@Matrix.Scale(-1,4,(0,1,0))@Rz.inverted()@T0.inverted())
mb=bmesh.new(); mb.from_mesh(M.data); bmesh.ops.reverse_faces(mb,faces=mb.faces[:]); mb.to_mesh(M.data); mb.free()
def box(name,b):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1.0)
    bm.transform(Matrix.Translation([(lo+hi)/2 for lo,hi in b])@Matrix.Diagonal([hi-lo for lo,hi in b]+[1]))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def boolean(target,cutter,op):
    m=target.modifiers.new("b",'BOOLEAN'); m.operation=op; m.object=cutter; m.solver='EXACT'
    bpy.context.view_layer.objects.active=target; bpy.ops.object.modifier_apply(modifier="b")
def vol(o):
    b=bmesh.new(); b.from_mesh(o.data); v=b.calc_volume(signed=True); b.free(); return v
# replace both damaged zones with the mirror: H = (H - box) U (M n box)
patches=[]
for i,b in enumerate((BOXA,BOXB)):
    bx=box(f"bx{i}",b); v0=vol(H); boolean(H,bx,'DIFFERENCE')
    pa=dup(M,f"P{i}"); bx2=box(f"by{i}",b); boolean(pa,bx2,'INTERSECT'); patches.append(pa.name)
    print(f"zone {'AB'[i]}: removed {v0-vol(H):.3f} mm3, mirror patch {vol(pa):.3f} mm3")
# neck: Head_2 ring-top radius, from just below the ring top up into the head
nb=bmesh.new(); bmesh.ops.create_cone(nb,cap_ends=True,segments=96,radius1=1.95,radius2=1.95,depth=1.9)
nb.transform(Matrix.Translation((AX[0],AX[1],RING_TOP-0.1+0.95))); me=bpy.data.meshes.new("neck"); nb.to_mesh(me); nb.free()
neck=bpy.data.objects.new("neck",me); bpy.context.scene.collection.objects.link(neck)
for o in bpy.data.objects: o.select_set(o.name in ["H","neck"]+patches)
bpy.context.view_layer.objects.active=H; bpy.ops.object.join()
r=H.modifiers.new("v",'REMESH'); r.mode='VOXEL'; r.voxel_size=0.018; bpy.ops.object.modifier_apply(modifier="v")
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
d=H.modifiers.new("d",'DECIMATE'); d.ratio=min(1,600000/len(H.data.polygons)); bpy.ops.object.modifier_apply(modifier="d")
# capped smoothing (<= 25 um per vertex) in the patched zones, feathered 0.25 mm past the boxes
me=H.data; nv=len(me.vertices); E=np.zeros(len(me.edges)*2,np.int64); me.edges.foreach_get("vertices",E); E=E.reshape(-1,2)
deg=np.bincount(E.ravel(),minlength=nv).astype(float); X=np.zeros(nv*3); me.vertices.foreach_get("co",X); X=X.reshape(-1,3)
def inbox(b,pad): return np.all([(X[:,k]>b[k][0]-pad)&(X[:,k]<b[k][1]+pad) for k in range(3)],axis=0)
w=np.zeros(nv); capv=np.zeros(nv)
for b in (BOXA,BOXB):
    inside_=inbox(b,0.0); near=inbox(b,0.18)&~inbox(b,-0.18)   # within 0.18 mm of a box face
    w=np.maximum(w,np.where(near,1.0,np.where(inside_,0.6,np.where(inbox(b,0.3),0.4,0.0))))
    capv=np.maximum(capv,np.where(near,0.09,np.where(inbox(b,0.3),0.03,0.0)))
neckzone=np.hypot(X[:,0]-AX[0],X[:,1]-AX[1])<2.4
w[neckzone&(X[:,2]<RING_TOP+0.3)]=0
tot=np.zeros(nv)
for it in range(40):
    me.vertices.foreach_set("co",X.ravel()); me.update(); N=np.zeros(nv*3); me.vertices.foreach_get("normal",N); N=N.reshape(-1,3)
    S=np.zeros((nv,3)); np.add.at(S,E[:,0],X[E[:,1]]); np.add.at(S,E[:,1],X[E[:,0]]); avg=S/np.maximum(deg,1)[:,None]
    dn=np.einsum("ij,ij->i",avg-X,N)*w; dn=np.clip(dn,-0.004,0.004); nt=np.clip(tot+dn,-capv,capv); dn=nt-tot; tot=nt
    X=X+N*dn[:,None]
me.vertices.foreach_set("co",X.ravel()); me.update()
print(f"smoothed {int((w>0).sum()):,} verts in the patched zones (max move {np.abs(tot).max()*1000:.0f} um)")
b=bmesh.new(); b.from_mesh(me)
for _ in range(3):
    bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4); bmesh.ops.dissolve_degenerate(b,dist=1e-4,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
nm=sum(1 for e in b.edges if not e.is_manifold); bd=sum(1 for e in b.edges if e.is_boundary)
print(f"head: {len(b.faces):,} tris NM {nm} boundary {bd} vol {b.calc_volume(signed=True):.2f} mm3")
b.to_mesh(me); b.free()
for o in bpy.data.objects: o.select_set(o is H)
bpy.ops.wm.stl_export(filepath=DST,export_selected_objects=True)
