import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Clay pose guides for image generation: each Keshig part alone (and the
assembled rider for context), white background, soft studio light,
front / three-quarter / side. Feed these to an image tool as the pose and
proportion reference, then send the restyled image to Meshy."""
import bpy, math, os
from mathutils import Vector
ROOT=_ROOT; OUT=f"{ROOT}/refs/pose_guides"
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.blend")
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
if sc.world is None: sc.world=bpy.data.worlds.new("w")
sc.world.color=(1,1,1)
sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'
sh.color_type='SINGLE'; sh.single_color=(0.72,0.72,0.74); sh.show_object_outline=False
sc.view_settings.view_transform='Standard'
sc.render.resolution_x=1024; sc.render.resolution_y=1024
cam=bpy.data.objects["View_Camera"]; sc.camera=cam; cam.data.type='ORTHO'
SETS={"torso":["Torso_1"],"head":["Head_2"],"legs_seated":["Legs_Pose1"],
      "rider_full":[o.name for o in bpy.data.objects if o.type=='MESH']}
VIEWS={"front":((1,0,0),(90,0,90)),"three_q":((1,-1,0.45),(70,0,45)),"side":((0,-1,0),(90,0,0))}
for name,objs in SETS.items():
    for o in bpy.data.objects:
        if o.type=='MESH': o.hide_render=o.name not in objs
    P=[o.matrix_world@v.co for n in objs for o in [bpy.data.objects[n]] for v in o.data.vertices]
    lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)])
    c=(lo+hi)/2; span=max(hi-lo)
    for vn,(d,r) in VIEWS.items():
        cam.location=c+Vector(d).normalized()*200; cam.rotation_euler=tuple(math.radians(a) for a in r)
        cam.data.ortho_scale=span*1.35; cam.data.clip_end=1000
        sc.render.filepath=os.path.join(OUT,f"{name}_{vn}.png"); bpy.ops.render.render(write_still=True)
    print(f"GUIDE {name}: {len(objs)} part(s), span {span:.1f} mm")
