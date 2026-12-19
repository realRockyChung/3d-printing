"""Tilt pauldrons about their own inboard-top edge (the shoulder hinge),
so the outboard edge drops and the dome follows the shoulder slope.

Rotating the objects directly fails: their origin is the STL's plate-layout
origin ~60 mm away, so any rotation swings the pad off the model. Instead the
mesh is baked to world space and rotated about a pivot on the pad itself.
"""
import bpy, bmesh, math, sys, os
from mathutils import Matrix, Vector

def bake_world(o):
    """Bake object transform into mesh; fix winding if transform mirrors."""
    mw = o.matrix_world.copy()
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    for v in bm.verts: v.co = mw @ v.co
    if mw.determinant() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    o.matrix_world = Matrix.Identity(4)

def tilt(o, deg, outboard_sign):
    """Rotate about X through the pad's inboard-top edge midpoint."""
    vs = [v.co for v in o.data.vertices]
    xs=[v.x for v in vs]; ys=[v.y for v in vs]; zs=[v.z for v in vs]
    inboard_y = min(ys) if outboard_sign > 0 else max(ys)
    pivot = Vector(((min(xs)+max(xs))/2, inboard_y, max(zs)))
    # +Y pad: negative rotation about X drops its +Y edge; mirror for -Y pad
    R = Matrix.Rotation(math.radians(-deg*outboard_sign), 4, 'X')
    T = Matrix.Translation(pivot) @ R @ Matrix.Translation(-pivot)
    o.data.transform(T)
    o.data.update()
    return pivot

if __name__ == "__main__":
    scene, deg, out_png = sys.argv[-3], float(sys.argv[-2]), sys.argv[-1]
    bpy.ops.wm.open_mainfile(filepath=scene)
    for nm, s in (("Pad_R", 1), ("Pad_L", -1)):
        o = bpy.data.objects.get(nm)
        bake_world(o)
        tilt(o, deg, s)
    if out_png.endswith(".png"):
        sc=bpy.context.scene
        sc.render.engine='BLENDER_WORKBENCH'
        sc.render.resolution_x=720; sc.render.resolution_y=800
        sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.show_object_outline=True
        cam=bpy.data.objects.get("View_Camera"); cam.data.ortho_scale=34
        cam.location=(55,-55,30); cam.rotation_euler=(math.radians(66),0,math.radians(45))
        sc.camera=cam; sc.render.filepath=out_png
        bpy.ops.render.render(write_still=True)
        # front view too
        cam.location=(80,0,0); cam.rotation_euler=(math.radians(90),0,math.radians(90))
        sc.render.filepath=out_png.replace(".png","_front.png")
        bpy.ops.render.render(write_still=True)
    print(f"tilted {deg} deg")
