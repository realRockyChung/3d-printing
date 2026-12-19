import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Locate flat cut/mating planes by clustering coplanar faces."""
import bpy, bmesh, os, math
from collections import defaultdict

LIB = _ROOT+"/stl-library-final"
PARTS = [
    ("Torso_1",    "Golden Keshig Rider Bodies/Golden Keshig Mk3 Torso 1.stl"),
    ("Legs_Pose1", "Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 1.stl"),
    ("Legs_Pose3", "Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 3.stl"),
]
bpy.ops.wm.read_factory_settings(use_empty=True)

for name, rel in PARTS:
    p = os.path.join(LIB, rel)
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        print(f"\n{name}: not hydrated"); continue
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=p, global_scale=1.0)
    ob = list(set(bpy.data.objects) - before)[0]
    bm = bmesh.new(); bm.from_mesh(ob.data)

    groups = defaultdict(lambda: [0.0, []])
    for f in bm.faces:
        n = f.normal
        if n.length < 1e-6: continue
        n = n.normalized()
        key = (round(n.x, 1), round(n.y, 1), round(n.z, 1),
               round(n.dot(f.calc_center_median()), 1))
        g = groups[key]
        g[0] += f.calc_area()
        g[1].append(f.calc_center_median())

    top = sorted(groups.items(), key=lambda kv: -kv[1][0])[:6]
    print(f"\n{'='*70}\n{name}  —  largest coplanar face clusters")
    print(f"{'normal (x,y,z)':<22}{'offset':>8}{'area mm2':>10}  extent of that plane")
    for (nx, ny, nz, off), (area, pts) in top:
        if area < 1.0: continue
        xs=[q.x for q in pts]; ys=[q.y for q in pts]; zs=[q.z for q in pts]
        print(f"({nx:4.1f},{ny:4.1f},{nz:4.1f})      {off:8.1f}{area:10.2f}  "
              f"X {min(xs):7.2f}..{max(xs):7.2f}  Y {min(ys):6.2f}..{max(ys):6.2f}  Z {min(zs):7.2f}..{max(zs):7.2f}")
    bm.free()
