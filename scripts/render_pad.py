import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, math, sys
ROOT=_ROOT
src=sys.argv[-2]; tag=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=src); o=bpy.context.selected_objects[0]
V=[v.co for v in o.data.vertices]; bb=[(min(p[k] for p in V),max(p[k] for p in V)) for k in range(3)]
c=[(a+b)/2 for a,b in bb]; outside=1 if (c[1]-bb[1][0])<(bb[1][1]-c[1]) or True else -1
# outer face is the side away from the flat mating face; for A it's +Y, for mirrored B it's -Y
side=-1 if "MIRRORED" in src else 1   # A: outer dome faces +Y; mirrored B: -Y
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'
sh.color_type='SINGLE'; sh.single_color=(0.85,0.68,0.32)
sc.render.resolution_x=900; sc.render.resolution_y=900
cd=bpy.data.cameras.new("c"); cd.type='ORTHO'; cd.ortho_scale=13.0
cam=bpy.data.objects.new("c",cd); sc.collection.objects.link(cam); sc.camera=cam
for v,(loc,rot) in {"face":((c[0],c[1]+side*60,c[2]),(90,0,180 if side>0 else 0)),
                    "oblique":((c[0]+side*0+35,c[1]+side*45,c[2]+25),(65,0,180-37 if side>0 else 37))}.items():
    cam.location=loc; cam.rotation_euler=tuple(math.radians(a) for a in rot)
    sc.render.filepath=f"{ROOT}/exports/preview/{tag}_{v}.png"; bpy.ops.render.render(write_still=True)
print("rendered",tag,"side",side)
