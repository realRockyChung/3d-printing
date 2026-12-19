import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, math, os
bpy.ops.wm.open_mainfile(filepath=_ROOT+"/scenes/rider-only.blend")
OUTD=_ROOT+"/exports/preview"
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.show_object_outline=True
sh.color_type='OBJECT'
for o in bpy.data.objects:
    if o.type=='MESH': o.color=(0.62,0.62,0.62,1)
bpy.data.objects["Tabard"].color=(0.85,0.68,0.25,1)   # gold, so it's distinguishable
cam=bpy.data.objects["View_Camera"]; sc.camera=cam
views={"TAB_front":((80,0.17,-5),(90,0,90),34,760,820),
       "TAB_closeup":((80,0.17,-6.6),(90,0,90),9,800,800),
       "TAB_three_q":((55,-55,25),(68,0,45),34,760,820),
       "TAB_side":((0,-80,-4),(90,0,0),34,760,820)}
for n,(l,r,s,w,h) in views.items():
    sc.render.resolution_x=w; sc.render.resolution_y=h
    cam.data.ortho_scale=s; cam.location=l; cam.rotation_euler=tuple(math.radians(a) for a in r)
    sc.render.filepath=os.path.join(OUTD,n+".png"); bpy.ops.render.render(write_still=True); print("rendered",n)
