import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Fit a solid Meshy head onto the Keshig neck ball (rider-only world frame).
usage: -- <head_solid.stl> <yaw_normal_deg> <out.stl>"""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Matrix, Vector
a=sys.argv[sys.argv.index("--")+1:]; SRC,NDEG,DST=a[0],float(a[1]),a[2]
ROOT=_ROOT
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.blend")
kh=bpy.data.objects["Head_2"]
K=np.array([kh.matrix_world@v.co for v in kh.data.vertices])
def lat_w(Pz,z,ax=1,tol=0.08):
    q=Pz[np.abs(Pz[:,2]-z)<tol]; return (q[:,ax].max()-q[:,ax].min()) if len(q) else 0
# Keshig references
kz=np.linspace(6.3,12.6,64); kw=np.array([lat_w(K,z) for z in kz])
K_W=kw.max(); K_DOME=kz[kw>0.35*K_W].max(); ball_c=K[K[:,2]<K[:,2].min()+1.5][:,:2].mean(0)
band=K[(K[:,2]>7.5)&(K[:,2]<10)]; K_XC=(band[:,0].min()+band[:,0].max())/2
print(f"Keshig: max width {K_W:.2f} mm, dome top z {K_DOME:.2f}, ball xy {ball_c.round(2)}, helmet depth centre x {K_XC:.2f}")
# Meshy head
bpy.ops.wm.stl_import(filepath=SRC); h=bpy.context.selected_objects[0]; h.name="NewHead"
d=h.modifiers.new("d",'DECIMATE'); d.ratio=900000/len(h.data.polygons); bpy.context.view_layer.objects.active=h; bpy.ops.object.modifier_apply(modifier="d")
P=np.array([v.co[:] for v in h.data.vertices])
face=math.radians(NDEG-90)   # facing = normal rotated -90 (toward -Y side)
R=Matrix.Rotation(-face,4,'Z')   # facing -> +X
Pr=(np.array(R)[:3,:3]@P.T).T
zz=np.linspace(Pr[:,2].min()+5,Pr[:,2].max()-5,120); ww=np.array([lat_w(Pr,z,1,3) for z in zz])
M_W=ww[(zz<250)].max(); M_DOME=zz[(ww>0.35*M_W)&(zz<300)].max()
s=K_W/M_W
bandm=Pr[(Pr[:,2]>-150)&(Pr[:,2]<150)]
M_XC=(bandm[:,0].min()+bandm[:,0].max())/2; M_YC=(bandm[:,1].min()+bandm[:,1].max())/2
print(f"Meshy: max width {M_W:.0f} u, dome top {M_DOME:.0f}, scale {s*1000:.3f} um/unit")
T=Matrix.Translation((K_XC-M_XC*s, ball_c[1]-M_YC*s, K_DOME-M_DOME*s))@Matrix.Scale(s,4)@R
h.data.transform(T); h.data.update()
Ph=np.array([v.co[:] for v in h.data.vertices]); zb=Ph[:,2].min()
print(f"placed: bbox {Ph.min(0).round(2)}..{Ph.max(0).round(2)}; cut bottom at z {zb:.2f} (Keshig chin ~6.15)")
# chin guard prism: hull of the bottom section, from zb+0.15 down to 6.0
ring=Ph[Ph[:,2]<zb+0.06][:,:2]
bm=bmesh.new()
for z in (6.0,zb+0.15):
    for p in ring[::max(1,len(ring)//400)]*0.985+ring.mean(0)*0.015: bm.verts.new((p[0],p[1],z))
bmesh.ops.convex_hull(bm,input=bm.verts[:]); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
pm=bpy.data.meshes.new("chin"); bm.to_mesh(pm); bm.free(); chin=bpy.data.objects.new("chin",pm); bpy.context.scene.collection.objects.link(chin)
# Keshig neck ball: below z 6.25, capped
kb=bmesh.new(); kb.from_mesh(kh.data); kb.transform(kh.matrix_world)
bmesh.ops.bisect_plane(kb,geom=kb.verts[:]+kb.edges[:]+kb.faces[:],plane_co=(0,0,6.25),plane_no=(0,0,-1),clear_inner=True)
bmesh.ops.holes_fill(kb,edges=[e for e in kb.edges if e.is_boundary],sides=0)
bm_=bpy.data.meshes.new("ball"); kb.to_mesh(bm_); kb.free(); ball=bpy.data.objects.new("ball",bm_); bpy.context.scene.collection.objects.link(ball)
# union by voxel remesh
for o in bpy.data.objects: o.select_set(o.name in ("NewHead","chin","ball"))
bpy.context.view_layer.objects.active=h; bpy.ops.object.join()
r=h.modifiers.new("v",'REMESH'); r.mode='VOXEL'; r.voxel_size=0.018; bpy.ops.object.modifier_apply(modifier="v")
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
d=h.modifiers.new("d",'DECIMATE'); d.ratio=min(1,600000/len(h.data.polygons)); bpy.ops.object.modifier_apply(modifier="d")
b=bmesh.new(); b.from_mesh(h.data)
for _ in range(3):
    bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4); bmesh.ops.dissolve_degenerate(b,dist=1e-4,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
nm=sum(1 for e in b.edges if not e.is_manifold); bd=sum(1 for e in b.edges if e.is_boundary)
print(f"new head: {len(b.faces):,} tris NM {nm} boundary {bd} vol {b.calc_volume(signed=True):.2f} mm3 (Keshig head {sum(0 for _ in [])}"+")")
b.to_mesh(h.data); b.free()
for o in bpy.data.objects: o.select_set(o is h)
bpy.ops.wm.stl_export(filepath=DST,export_selected_objects=True)
# scene with the new head in place of Head_2
kh.hide_render=True; kh.hide_viewport=True; h.name="Head_ChineseMarine"
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/scenes/rider-chinese-head.blend")
print("saved scene + head")
