import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, math, os, sys
ROOT=_ROOT; tag=sys.argv[-1]; scene=sys.argv[-2] if len(sys.argv)>2 and sys.argv[-2].endswith(".blend") else f"{ROOT}/scenes/rider-only.blend"
bpy.ops.wm.open_mainfile(filepath=scene)
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.show_object_outline=True
sh.color_type='OBJECT'
for o in bpy.data.objects:
    if o.type=='MESH': o.color=(0.80,0.80,0.82,1)
for n in ("Pad_R","Pad_L","Tabard"):
    if n in bpy.data.objects: bpy.data.objects[n].color=(0.86,0.68,0.30,1)
cam=bpy.data.objects["View_Camera"]; sc.camera=cam
V={"left":((0,80,3),(90,0,180),30),"right":((0,-80,3),(90,0,0),30),
   "three_q":((55,-55,28),(66,0,45),32),"front":((80,0.17,2),(90,0,90),32),
   "pad_close":((10,-60,6),(84,0,10),13)}
for n,(l,r,s) in V.items():
    cam.location=l; cam.rotation_euler=tuple(math.radians(a) for a in r); cam.data.ortho_scale=s
    sc.render.resolution_x=800; sc.render.resolution_y=800
    sc.render.filepath=f"{ROOT}/exports/preview/{tag}_{n}.png"; bpy.ops.render.render(write_still=True)
print("rendered",tag)
