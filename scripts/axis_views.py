import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Ortho views of a raw mesh along each axis, 1000 px over a fixed scale, so
pixel -> model coords is exact: u = c_h + (px-500)*S/1000, v = c_v - (py-500)*S/1000.
usage: -- <stl> <tag> [decimate_ratio]"""
import bpy, math, sys, json
a=sys.argv[sys.argv.index("--")+1:]; src,tag=a[0],a[1]; dr=float(a[2]) if len(a)>2 else 0.15
ROOT=_ROOT
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); o=bpy.context.selected_objects[0]
m=o.modifiers.new("d",'DECIMATE'); m.ratio=dr; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier="d")
V=[v.co for v in o.data.vertices]; bb=[(min(p[k] for p in V),max(p[k] for p in V)) for k in range(3)]; c=[(x+y)/2 for x,y in bb]
S=max(b-a_ for a_,b in bb)*1.1
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True
sc.render.resolution_x=sc.render.resolution_y=1000
cd=bpy.data.cameras.new("c"); cd.type='ORTHO'; cd.ortho_scale=S; cd.clip_end=S*10; cam=bpy.data.objects.new("c",cd); sc.collection.objects.link(cam); sc.camera=cam
D=S*3
# name: (location, rotation, horizontal axis(+sign), vertical axis(+sign))
views={"from_negY":((c[0],c[1]-D,c[2]),(90,0,0),"+X","+Z"),
       "from_posY":((c[0],c[1]+D,c[2]),(90,0,180),"-X","+Z"),
       "from_posX":((c[0]+D,c[1],c[2]),(90,0,90),"+Y","+Z"),
       "from_posZ":((c[0],c[1],c[2]+D),(0,0,0),"+X","+Y"),
       "from_negZ":((c[0],c[1],c[2]-D),(180,0,0),"+X","-Y")}
for n,(loc,rot,h,v) in views.items():
    cam.location=loc; cam.rotation_euler=[math.radians(x) for x in rot]
    sc.render.filepath=f"{ROOT}/exports/preview/{tag}_{n}.png"; bpy.ops.render.render(write_still=True)
json.dump({"center":c,"scale":S,"bbox":bb,"views":{k:[v[2],v[3]] for k,v in views.items()}},open(f"{ROOT}/exports/preview/{tag}_axes.json","w"),indent=1)
print("rendered",tag,"center",[round(x,1) for x in c],"scale",round(S,1))
