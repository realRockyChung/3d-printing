import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""A minimal scene containing ONLY the rider, centred on the origin.

keshig-base.blend spans 288 mm (plate layout, parts scattered X -141..112) and
keshig-assembly.blend spans 69 mm because of the Meshy comparison model. Pressing
Home in either frames mostly empty space, so the rider looks tiny. This file
spans ~36 mm with nothing else in it.
"""
import bpy, math
SRC=_ROOT+"/scenes/keshig-assembly.blend"
OUT=_ROOT+"/scenes/rider-only.blend"
bpy.ops.wm.open_mainfile(filepath=SRC)

for o in list(bpy.data.objects):
    if o.type!='MESH' or "Meshy" in o.name:
        bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects:
    o.hide_select=False; o.hide_viewport=False

# a camera framing the rider, so Numpad 0 always works even if Home misbehaves
cd=bpy.data.cameras.new("View_Camera"); cd.type='ORTHO'; cd.ortho_scale=40
cam=bpy.data.objects.new("View_Camera",cd)
bpy.context.scene.collection.objects.link(cam)
cam.location=(55,-55,38)
cam.rotation_euler=(math.radians(62),0,math.radians(45))
bpy.context.scene.camera=cam

bpy.ops.wm.save_as_mainfile(filepath=OUT)
xs=[];ys=[];zs=[]
for o in bpy.data.objects:
    if o.type!='MESH': continue
    for v in o.data.vertices:
        w=o.matrix_world@v.co; xs.append(w.x); ys.append(w.y); zs.append(w.z)
print(f"rider-only: {len([o for o in bpy.data.objects if o.type=='MESH'])} parts, "
      f"span {max(max(xs)-min(xs),max(ys)-min(ys),max(zs)-min(zs)):.1f} mm, "
      f"centred X {min(xs):.1f}..{max(xs):.1f} Y {min(ys):.1f}..{max(ys):.1f} Z {min(zs):.1f}..{max(zs):.1f}")
print("saved:",OUT)
