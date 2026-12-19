import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, math, sys
ROOT=_ROOT; src=sys.argv[-2]; tag=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=src); o=bpy.context.selected_objects[0]
V=[v.co for v in o.data.vertices]; bb=[(min(p[k] for p in V),max(p[k] for p in V)) for k in range(3)]
c=[(a+b)/2 for a,b in bb]
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.curvature_ridge_factor=2; sh.curvature_valley_factor=2
sh.color_type='SINGLE'; sh.single_color=(0.85,0.68,0.32)
sc.render.resolution_x=900; sc.render.resolution_y=900
cd=bpy.data.cameras.new("c"); cd.type='ORTHO'; cam=bpy.data.objects.new("c",cd); sc.collection.objects.link(cam); sc.camera=cam
W=bb[0][1]-bb[0][0]; H=bb[2][1]-bb[2][0]
shots={"top_rim":((c[0],c[2]+H*0.33),4.5,(90,0,180)),
       "band":((c[0],bb[2][0]+H*0.12),5.0,(90,0,180)),
       "left_side":((bb[0][1]-W*0.15,c[2]-H*0.05),4.5,(90,0,180)),
       "top_down":((c[0],c[2]),13,(20,0,180))}
for n,((x,z),s,rot) in shots.items():
    cd.ortho_scale=s
    if n=="top_down": cam.location=(c[0],c[1]+25,bb[2][1]+60)
    else: cam.location=(x,c[1]+60,z)
    cam.rotation_euler=tuple(math.radians(a) for a in rot)
    sc.render.filepath=f"{ROOT}/exports/preview/{tag}_{n}.png"; bpy.ops.render.render(write_still=True)
print("rendered",tag)
