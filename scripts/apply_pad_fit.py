import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Apply pad_fit.json to Pad_R, rebuild Pad_L as its mirror, save, render."""
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix
SCENE=_ROOT+"/scenes/rider-only.blend"
OUTD=_ROOT+"/exports/preview"
fit=json.load(open(_ROOT+"/scripts/pad_fit.json"))
bpy.ops.wm.open_mainfile(filepath=SCENE)

def bake(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    if o.matrix_world.determinant()<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free(); o.matrix_world=Matrix.Identity(4)

R_=bpy.data.objects["Pad_R"]; L_=bpy.data.objects["Pad_L"]
bake(R_)
mirror_y=(min(v.co.y for v in R_.data.vertices)+max((L_.matrix_world@v.co).y for v in L_.data.vertices))/2
pc=Vector(fit["pivot"]); d=Vector((fit["dx"],fit["dy"],fit["dz"]))
R=Matrix.Rotation(math.radians(fit["yaw"]),4,'Z')@Matrix.Rotation(math.radians(-fit["tilt"]),4,'X')
M=Matrix.Translation(pc+d)@R@Matrix.Translation(-pc)
R_.data.transform(M); R_.data.update()

# rebuild left pad as exact mirror of the fitted right pad
me=R_.data.copy(); L_.data=me; L_.matrix_world=Matrix.Identity(4)
bm=bmesh.new(); bm.from_mesh(me)
for v in bm.verts: v.co.y=2*mirror_y-v.co.y
bmesh.ops.reverse_faces(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free()
print(f"mirror plane y={mirror_y:.3f}")
bpy.ops.wm.save_mainfile(filepath=SCENE)

sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=760; sc.render.resolution_y=820
sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.show_object_outline=True
cam=bpy.data.objects["View_Camera"]; cam.data.ortho_scale=34; sc.camera=cam
for n,(l,r) in {"FIT_front":((80,0,0),(90,0,90)),"FIT_three_q":((55,-55,30),(66,0,45)),
                "FIT_side":((0,-80,0),(90,0,0))}.items():
    cam.location=l; cam.rotation_euler=tuple(math.radians(a) for a in r)
    sc.render.filepath=os.path.join(OUTD,n+".png"); bpy.ops.render.render(write_still=True)
    print("rendered",n)
