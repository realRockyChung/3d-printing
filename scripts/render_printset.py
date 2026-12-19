import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, math, mathutils, numpy as np
ROOT=_ROOT
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
for n in ("08_BoltPistol_Hand","09_PowerSword","10_PowerSword_Holster"):
    if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend")
pts=np.array([(o.matrix_world@v.co)[:] for o in bpy.data.objects if o.type=='MESH' for v in list(o.data.vertices)[::97]])
c=mathutils.Vector(((pts.min(0)+pts.max(0))/2).tolist()); span=float((pts.max(0)-pts.min(0)).max())
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.color_type='OBJECT'
sc.render.resolution_x=sc.render.resolution_y=1100
cd=bpy.data.cameras.new("c"); cd.type='ORTHO'; cd.ortho_scale=span*1.08; cam=bpy.data.objects.new("c",cd); sc.collection.objects.link(cam); sc.camera=cam
for n,az,el in (("front",0,8),("three_q",35,15),("left",90,5),("right",-90,5),("back3q",-150,20)):
    a,e=math.radians(az),math.radians(el); cam.location=c+mathutils.Vector((200*math.cos(a)*math.cos(e),200*math.sin(a)*math.cos(e),200*math.sin(e)))
    cam.rotation_euler=(c-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"{ROOT}/exports/preview/PRINTSET_{n}.png"; bpy.ops.render.render(write_still=True)
print("rendered; parts:",sorted(o.name for o in bpy.data.objects if o.type=='MESH'))
