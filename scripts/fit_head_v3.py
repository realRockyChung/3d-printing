import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Fit the artwork helmet (Meshy head_art_v3) to the rider: library scale, library ball joint.
 - uniform scale so the helmet is as wide as the library Keshig head (6.79 mm)
 - Meshy's own neck plug is cut away; the library head's ball joint + flange are grafted on
 - output in the scene frame, like the other head files.   usage: -- <out.stl>"""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Matrix, Vector
ROOT=_ROOT; OUT=sys.argv[sys.argv.index("--")+1]
SRC=f"{ROOT}/exports/meshy/head_art_v3_01a28bd6/model.stl"
AX=(60.9,-158.7); RIM=-600.0; WIDTH=1020.7      # Meshy model: neck axis (x,y), lower rim height, helmet width (z up, face -y)
LIBW=6.79; S=LIBW/WIDTH
JX,JY=-7.116,-0.056; ZRIM=6.50                  # scene: library ball-joint axis, height of the helmet's lower rim
def stats(o):
    b=bmesh.new(); b.from_mesh(o.data); r=(len(b.faces),sum(1 for e in b.edges if not e.is_manifold),sum(1 for e in b.edges if e.is_boundary),round(b.calc_volume(signed=True),3)); b.free(); return r
def boolean(target,tool,op):
    m=target.modifiers.new("b",'BOOLEAN'); m.operation=op; m.solver='EXACT'; m.object=tool
    for x in bpy.data.objects: x.select_set(x is target)
    bpy.context.view_layer.objects.active=target; bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(tool,do_unlink=True); print(f"  {op}: {stats(target)}",flush=True)
def cyl(name,r,z0,z1,seg=128):
    b=bmesh.new(); bmesh.ops.create_cone(b,cap_ends=True,cap_tris=True,segments=seg,radius1=r,radius2=r,depth=z1-z0)
    bmesh.ops.translate(b,verts=b.verts[:],vec=(JX,JY,(z0+z1)/2)); me=bpy.data.meshes.new(name); b.to_mesh(me); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
# ---- library ball joint, in the scene frame
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-on-shamshir.blend"); bpy.context.view_layer.update()
h=bpy.data.objects["Head_2"]; jm=h.data.copy(); jm.transform(h.matrix_world)
keep=None
for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
joint=bpy.data.objects.new("Joint",jm); bpy.context.scene.collection.objects.link(joint)
print("library head:",stats(joint),flush=True)
boolean(joint,cyl("cut",2.45,3.0,6.35),'INTERSECT')
# ---- Meshy helmet
bpy.ops.wm.stl_import(filepath=SRC); helm=bpy.context.selected_objects[0]; helm.name="Helmet"
b=bmesh.new(); b.from_mesh(helm.data)
dead=[f for f in b.faces if all(v.co.z<-702 and math.hypot(v.co.x-AX[0],v.co.y-AX[1])<300 for v in f.verts)]
bmesh.ops.delete(b,geom=dead,context='FACES')
loose=[v for v in b.verts if not v.link_faces]; bmesh.ops.delete(b,geom=loose,context='VERTS')
bd=[e for e in b.edges if e.is_boundary]; print(f"plug removed: {len(dead)} faces, boundary edges {len(bd)}",flush=True)
bmesh.ops.holes_fill(b,edges=bd,sides=0); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
bmesh.ops.recalc_face_normals(b,faces=b.faces[:])
M=Matrix.Translation((JX,JY,ZRIM))@Matrix.Rotation(math.radians(90),4,'Z')@Matrix.Scale(S,4)@Matrix.Translation((-AX[0],-AX[1],-RIM))
b.transform(M); b.to_mesh(helm.data); b.free(); print("helmet placed:",stats(helm),flush=True)
boolean(helm,cyl("neck",2.10,5.90,7.15),'UNION')
boolean(helm,joint,'UNION')
b=bmesh.new(); b.from_mesh(helm.data); bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=2e-6); bmesh.ops.dissolve_degenerate(b,dist=2e-6,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3]); b.to_mesh(helm.data); b.free()
P=np.zeros(len(helm.data.vertices)*3); helm.data.vertices.foreach_get("co",P); P=P.reshape(-1,3)
band=P[(P[:,2]>7.0)&(P[:,2]<10.5)]
print(f"FIT result {stats(helm)}  box {P.min(0).round(2)} {P.max(0).round(2)}  helmet band width (y) {np.ptp(band[:,1]):.2f} depth (x) {np.ptp(band[:,0]):.2f}  (library 6.79 wide)")
for x in bpy.data.objects: x.select_set(x is helm)
bpy.ops.wm.stl_export(filepath=OUT,export_selected_objects=True); print("FIT saved",OUT)
