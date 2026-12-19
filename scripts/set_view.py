"""Bake a usable viewport into the .blend so it opens already framed.

Parts are ~12-35 mm and Blender's default near-clip (0.1 m) plus a 10 m default
view distance means a fresh open looks empty or impossibly far away.
"""
import bpy, sys, math
from mathutils import Euler

path = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=path)

n = 0
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type != 'VIEW_3D':
            continue
        for sp in area.spaces:
            if sp.type != 'VIEW_3D':
                continue
            sp.clip_start = 0.1          # mm - default 100 mm clips these parts
            sp.clip_end   = 10000.0
            sp.shading.type = 'SOLID'
            sp.shading.light = 'STUDIO'
            sp.shading.show_cavity = True
            sp.shading.show_object_outline = True
            sp.overlay.show_relationship_lines = False
            for r in area.regions:
                if r.type == 'WINDOW' and r.data:
                    r.data.view_location = (0.0, 0.0, 0.0)
                    r.data.view_distance = 55.0
                    r.data.view_rotation = Euler(
                        (math.radians(66), 0.0, math.radians(42))
                    ).to_quaternion()
                    r.data.view_perspective = 'PERSP'
                    n += 1
bpy.ops.wm.save_mainfile(filepath=path)
print(f"framed {n} viewport(s) -> {path}")
