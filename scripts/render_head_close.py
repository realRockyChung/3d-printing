import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, math, sys
ROOT=_ROOT; blend,tag=sys.argv[-2],sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.color_type='OBJECT'
for o in bpy.data.objects:
    if o.type=='MESH': o.color=(0.85,0.68,0.32,1) if ("Head" in o.name and not o.hide_render) else (0.62,0.62,0.64,1)
sc.render.resolution_x=sc.render.resolution_y=900; sc.render.film_transparent=False
cd=bpy.data.cameras.new("hc"); cd.type='ORTHO'; cd.ortho_scale=17; cam=bpy.data.objects.new("hc",cd); sc.collection.objects.link(cam); sc.camera=cam
tgt=(-8.5,-1.5,11.0)
for name,az,el in (("front",0,5),("three_q",40,12),("side",90,5),("back3q",200,15)):
    a=math.radians(az); e=math.radians(el); D=80
    cam.location=(tgt[0]+D*math.cos(a)*math.cos(e),tgt[1]+D*math.sin(a)*math.cos(e),tgt[2]+D*math.sin(e))
    d=[t-l for t,l in zip(tgt,cam.location)]; import mathutils
    cam.rotation_euler=mathutils.Vector(d).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"{ROOT}/exports/preview/{tag}_{name}.png"; bpy.ops.render.render(write_still=True)
print("rendered",tag)
