import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Mating-surface analysis for the kitbash-critical parts."""
import bpy, bmesh, os
from collections import defaultdict
LIB=_ROOT+"/stl-library-final"
PARTS=[
 ("Torso_1",       "Golden Keshig Rider Bodies/Golden Keshig Mk3 Torso 1.stl"),
 ("Torso_2",       "Golden Keshig Rider Bodies/Golden Keshig Mk3 Torso 2.stl"),
 ("Pad_WS_Mk3",    "Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl"),
 ("Pad_GK_Special","Golden Keshig Shoulderpads/Golden Keshig Special Shoulderpad.stl"),
 ("Head_1",        "Golden Keshig Heads/Golden Keshig Mk3 Head 1.stl"),
 ("Head_2",        "Golden Keshig Heads/Golden Keshig Mk3 Head 2.stl"),
 ("EmptyArm_1",    "Golden Keshig Empty Arms/Golden Keshig Rider Mk3 Empty Arm 1.stl"),
]
bpy.ops.wm.read_factory_settings(use_empty=True)
for name,rel in PARTS:
    p=os.path.join(LIB,rel)
    before=set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=p, global_scale=1.0)
    ob=list(set(bpy.data.objects)-before)[0]
    bm=bmesh.new(); bm.from_mesh(ob.data)
    g=defaultdict(lambda:[0.0,[]])
    for f in bm.faces:
        n=f.normal
        if n.length<1e-6: continue
        n=n.normalized(); c=f.calc_center_median()
        k=(round(n.x,1),round(n.y,1),round(n.z,1),round(n.dot(c),1))
        g[k][0]+=f.calc_area(); g[k][1].append(c)
    print(f"\n{'='*76}\n{name}")
    vs=[v.co for v in ob.data.vertices]
    print(f"  bbox X {min(v.x for v in vs):7.2f}..{max(v.x for v in vs):7.2f}"
          f"  Y {min(v.y for v in vs):7.2f}..{max(v.y for v in vs):7.2f}"
          f"  Z {min(v.z for v in vs):7.2f}..{max(v.z for v in vs):7.2f}")
    print(f"  {'normal':<20}{'area':>8}   flat-region extent")
    for (nx,ny,nz,off),(area,pts) in sorted(g.items(),key=lambda kv:-kv[1][0])[:4]:
        if area<0.8: continue
        xs=[q.x for q in pts]; ys=[q.y for q in pts]; zs=[q.z for q in pts]
        print(f"  ({nx:4.1f},{ny:4.1f},{nz:4.1f})     {area:8.2f}   "
              f"X {min(xs):7.2f}..{max(xs):7.2f} ({max(xs)-min(xs):5.2f})  "
              f"Y {min(ys):6.2f}..{max(ys):6.2f} ({max(ys)-min(ys):5.2f})  "
              f"Z {min(zs):7.2f}..{max(zs):7.2f} ({max(zs)-min(zs):5.2f})")
    bm.free()
    bpy.data.objects.remove(ob, do_unlink=True)
