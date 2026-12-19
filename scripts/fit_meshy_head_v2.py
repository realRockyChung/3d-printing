import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Fit a solid Meshy head on Head_2's own neck connector (ball + ridged ring),
in the rider-only world frame. Scale: crown-to-chin = Keshig's. Crown centred
over the ball axis; underside seated on the ring top.
usage: -- <head_solid.stl> <yaw_normal_deg> <out.stl>"""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Matrix
a=sys.argv[sys.argv.index("--")+1:]; SRC,NDEG,DST=a[0],float(a[1]),a[2]
ROOT=_ROOT
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.blend")
kh=bpy.data.objects["Head_2"]; K=np.array([(kh.matrix_world@v.co)[:] for v in kh.data.vertices])
ball=K[K[:,2]<K[:,2].min()+1.5]; axis=ball[:,:2].mean(0)
# ring top: highest z of the connector below the helmet = where width jumps
zs=np.arange(K[:,2].min()+0.5,8,0.02); wid=np.array([np.ptp(K[np.abs(K[:,2]-z)<0.02][:,1]) if (np.abs(K[:,2]-z)<0.02).any() else 0 for z in zs])
ring_top=zs[np.argmax(wid>3.0+wid[zs<zs[0]+1.5].max()*0+ (wid[(zs>5.3)&(zs<6.1)].max()) )] if False else None
cz=K[(K[:,2]>5.3)&(K[:,2]<6.1)]; cr_=np.hypot(cz[:,0]-axis[0],cz[:,1]-axis[1]); conn_r=cr_[cr_<3.0].max()
kz=np.linspace(6.3,12.6,64); kw=np.array([np.ptp(K[np.abs(K[:,2]-z)<0.08][:,1]) for z in kz]); K_DOME=kz[kw>0.35*kw.max()].max()
front=K[(K[:,0]>axis[0]+conn_r+0.3)]; K_CHIN=front[:,2].min()
RING_TOP=6.15
print(f"Keshig: axis {axis.round(2)}, connector radius {conn_r:.2f}, crown {K_DOME:.2f}, chin {K_CHIN:.2f} -> height {K_DOME-K_CHIN:.2f}")
bpy.ops.wm.stl_import(filepath=SRC); h=bpy.context.selected_objects[0]; h.name="Head_ChineseMarine"
d=h.modifiers.new("d",'DECIMATE'); d.ratio=900000/len(h.data.polygons); bpy.context.view_layer.objects.active=h; bpy.ops.object.modifier_apply(modifier="d")
P=np.array([v.co[:] for v in h.data.vertices])
R=Matrix.Rotation(-math.radians(NDEG-90),4,'Z'); Pr=(np.array(R)[:3,:3]@P.T).T
zz=np.linspace(Pr[:,2].min()+5,260,140); ww=np.array([np.ptp(Pr[np.abs(Pr[:,2]-z)<3][:,1]) if (np.abs(Pr[:,2]-z)<3).any() else 0 for z in zz])
M_DOME=zz[ww>0.35*ww.max()].max(); M_CHIN=Pr[:,2].min()
s=(K_DOME-K_CHIN)/(M_DOME-M_CHIN)
cr=Pr[(Pr[:,2]>M_DOME-90)&(Pr[:,2]<M_DOME-50)]; ccx=(cr[:,0].min()+cr[:,0].max())/2; ccy=(cr[:,1].min()+cr[:,1].max())/2
print(f"Meshy: crown {M_DOME:.0f}, chin {M_CHIN:.0f}, scale {s*1000:.2f} um/unit -> width {ww.max()*s:.2f} mm (Keshig {kw.max():.2f})")
h.data.transform(Matrix.Translation((axis[0]-ccx*s,axis[1]-ccy*s,0))@Matrix.Scale(s,4)@R); h.data.update()
Ph=np.array([v.co[:] for v in h.data.vertices])
# seat: underside over the BACK edge of the ring touches ring top (front of ring then sits inside the chin)
dz=K_DOME-(Ph[:,2].min()+(M_DOME-M_CHIN)*s)   # crown at the Keshig crown height
h.data.transform(Matrix.Translation((0,0,dz))); h.data.update()
Ph=np.array([v.co[:] for v in h.data.vertices])
ctr=Ph[np.hypot(Ph[:,0]-axis[0],Ph[:,1]-axis[1])<conn_r*0.9]; under=ctr[:,2].min()
top_r=np.hypot(*(K[np.abs(K[:,2]-(RING_TOP-0.05))<0.05][:,:2]-axis).T); top_r=top_r[top_r<3.0].max()
print(f"seated: crown {Ph[:,2].min()+(M_DOME-M_CHIN)*s:.2f} (Keshig {K_DOME:.2f}); chin {Ph[:,2].min():.2f}; underside over the ring {under:.2f} -> neck {max(0,under-RING_TOP):.2f} mm tall, r {top_r:.2f}")
nb=bmesh.new(); bmesh.ops.create_cone(nb,cap_ends=True,segments=64,radius1=top_r*0.92,radius2=top_r*0.92,depth=(under-RING_TOP)+0.5)
nb.transform(Matrix.Translation((axis[0],axis[1],(RING_TOP-0.1+under+0.4)/2)))
nme=bpy.data.meshes.new("neck"); nb.to_mesh(nme); nb.free(); neck=bpy.data.objects.new("neck",nme); bpy.context.scene.collection.objects.link(neck)
# Head_2 connector below the helmet, capped
kb=bmesh.new(); kb.from_mesh(kh.data); kb.transform(kh.matrix_world)
bmesh.ops.bisect_plane(kb,geom=kb.verts[:]+kb.edges[:]+kb.faces[:],plane_co=(0,0,RING_TOP+0.1),plane_no=(0,0,-1),clear_inner=True)
# drop anything of the Keshig helmet that dips below (faceplate tip): keep only near the axis
bmesh.ops.delete(kb,geom=[f for f in kb.faces if math.hypot(f.calc_center_median().x-axis[0],f.calc_center_median().y-axis[1])>conn_r+0.15],context='FACES')
bmesh.ops.holes_fill(kb,edges=[e for e in kb.edges if e.is_boundary],sides=0)
me=bpy.data.meshes.new("conn"); kb.to_mesh(me); kb.free(); conn=bpy.data.objects.new("conn",me); bpy.context.scene.collection.objects.link(conn)
for o in bpy.data.objects: o.select_set(o in (h,conn,neck))
bpy.context.view_layer.objects.active=h; bpy.ops.object.join()
r=h.modifiers.new("v",'REMESH'); r.mode='VOXEL'; r.voxel_size=0.018; bpy.ops.object.modifier_apply(modifier="v")
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
d=h.modifiers.new("d",'DECIMATE'); d.ratio=min(1,600000/len(h.data.polygons)); bpy.ops.object.modifier_apply(modifier="d")
b=bmesh.new(); b.from_mesh(h.data)
for _ in range(3):
    bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4); bmesh.ops.dissolve_degenerate(b,dist=1e-4,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
nm=sum(1 for e in b.edges if not e.is_manifold); bd=sum(1 for e in b.edges if e.is_boundary)
print(f"new head: {len(b.faces):,} tris NM {nm} boundary {bd} vol {b.calc_volume(signed=True):.2f} mm3")
b.to_mesh(h.data); b.free()
# clash with torso
tor=bpy.data.objects["Torso_1"]; from mathutils.bvhtree import BVHTree
tb=bmesh.new(); tb.from_mesh(tor.data); tb.transform(tor.matrix_world); tv=BVHTree.FromBMesh(tb)
deep=0; cnt=0
for v in h.data.vertices:
    if v.co.z>7.6: continue
    loc,nor,fi,dist=tv.find_nearest(v.co)
    if loc is not None and (v.co-loc).dot(nor)<0: cnt+=1; deep=max(deep,dist)
print(f"torso clash: {cnt} head verts inside torso, deepest {deep:.2f} mm")
for o in bpy.data.objects: o.select_set(o is h)
bpy.ops.wm.stl_export(filepath=DST,export_selected_objects=True)
kh.hide_render=True; kh.hide_viewport=True
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/scenes/rider-chinese-head.blend")
print("saved")
