import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Render orthographic views of the assembly so placement can be judged by eye."""
import bpy, os, math
from mathutils import Vector
SCENE=_ROOT+"/scenes/keshig-assembly.blend"
OUTD =_ROOT+"/exports/preview"
bpy.ops.wm.open_mainfile(filepath=SCENE)
os.makedirs(OUTD, exist_ok=True)

for o in list(bpy.data.objects):
    if "Meshy" in o.name: bpy.data.objects.remove(o, do_unlink=True)

mats={}
def col(name, rgba):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=rgba
    b.inputs["Roughness"].default_value=0.45
    return m
PAL={"Legs_Pose1":(0.55,0.57,0.60,1),"Torso_1":(0.80,0.82,0.85,1),
     "Arm_L":(0.45,0.50,0.58,1),"Arm_R":(0.45,0.50,0.58,1),
     "Pad_R":(0.85,0.65,0.15,1),"Pad_L":(0.85,0.65,0.15,1),
     "Head_2":(0.75,0.25,0.22,1)}
for n,c in PAL.items():
    o=bpy.data.objects.get(n)
    if o: o.data.materials.clear(); o.data.materials.append(col(n,c))

sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=900; sc.render.resolution_y=1100
sc.render.film_transparent=False
sh=sc.display.shading
sh.light='STUDIO'; sh.color_type='OBJECT'; sh.show_cavity=True
sh.show_object_outline=True

cam_d=bpy.data.cameras.new("cam"); cam_d.type='ORTHO'; cam_d.ortho_scale=42
cam=bpy.data.objects.new("cam",cam_d); sc.collection.objects.link(cam); sc.camera=cam

VIEWS={
 "side_L": ((0,-80,0),(math.radians(90),0,0)),
 "front":  ((80,0,0),(math.radians(90),0,math.radians(90))),
 "top":    ((0,0,80),(0,0,0)),
 "three_q":((55,-55,38),(math.radians(62),0,math.radians(45))),
}
for name,(loc,rot) in VIEWS.items():
    cam.location=loc; cam.rotation_euler=rot
    sc.render.filepath=os.path.join(OUTD,f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)
