import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Decimate the Meshy mesh, then find its true torso cross-section per height.

Bounding-box slices are contaminated by the outstretched arm and tabard, so
instead bisect at each height and keep only the LARGEST closed loop - that is
the torso core.
"""
import bpy, bmesh, os, math
from mathutils import Vector

SRC = _os.path.expanduser("~/Downloads/Meshy_AI_Ironclad_Vanguard_20260526_generate.stl")
DEC = _ROOT+"/exports/meshy_decimated.stl"
TARGET_TRIS = 180000

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=SRC, global_scale=1.0)
ob = [o for o in bpy.data.objects][0]; ob.name = "Meshy"
n0 = len(ob.data.polygons)

m = ob.modifiers.new("dec", 'DECIMATE')
m.decimate_type = 'COLLAPSE'; m.ratio = min(1.0, TARGET_TRIS/n0)
bpy.context.view_layer.objects.active = ob
bpy.ops.object.modifier_apply(modifier="dec")
n1 = len(ob.data.polygons)
print(f"\ndecimated {n0:,} -> {n1:,} tris (ratio {m.ratio:.4f})")

os.makedirs(os.path.dirname(DEC), exist_ok=True)
ob.select_set(True)
bpy.ops.wm.stl_export(filepath=DEC, export_selected_objects=True,
                      global_scale=1.0, ascii_format=False)

def loops_at(z):
    """Return closed cut-loops at height z as lists of 2D points."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:],
                                 plane_co=Vector((0,0,z)), plane_no=Vector((0,0,1)),
                                 clear_outer=True, clear_inner=True)
    edges = [g for g in res['geom_cut'] if isinstance(g, bmesh.types.BMEdge)]
    adj = {}
    for e in edges:
        for v in e.verts: adj.setdefault(v, []).append(e)
    seen, out = set(), []
    for e0 in edges:
        if e0 in seen: continue
        stack, comp = [e0], []
        while stack:
            x = stack.pop()
            if x in seen: continue
            seen.add(x); comp.append(x)
            for v in x.verts:
                for y in adj.get(v, []):
                    if y not in seen: stack.append(y)
        pts = []
        vs = set()
        for e in comp:
            for v in e.verts:
                if v not in vs: vs.add(v); pts.append((v.co.x, v.co.y))
        out.append(pts)
    bm.free()
    return sorted(out, key=len, reverse=True)

def pca(pts):
    n = len(pts)
    cx = sum(p[0] for p in pts)/n; cy = sum(p[1] for p in pts)/n
    sxx = sum((p[0]-cx)**2 for p in pts)/n
    syy = sum((p[1]-cy)**2 for p in pts)/n
    sxy = sum((p[0]-cx)*(p[1]-cy) for p in pts)/n
    th = 0.5*math.atan2(2*sxy, sxx-syy)
    c, s = math.cos(th), math.sin(th)
    u = [ (p[0]-cx)*c + (p[1]-cy)*s for p in pts]
    v = [-(p[0]-cx)*s + (p[1]-cy)*c for p in pts]
    return cx, cy, math.degrees(th), max(u)-min(u), max(v)-min(v)

print(f"\n{'Z':>6}{'loops':>7}{'core pts':>10}{'cx':>8}{'cy':>8}{'angle':>8}{'major':>8}{'minor':>8}")
print("="*71)
for z in [14,16,17,18,19,20,21,22,23,24,26,28]:
    L = loops_at(z)
    if not L: print(f"{z:>6}   (no cut)"); continue
    core = L[0]
    cx, cy, ang, maj, mnr = pca(core)
    print(f"{z:>6}{len(L):>7}{len(core):>10}{cx:>8.2f}{cy:>8.2f}{ang:>8.1f}{maj:>8.2f}{mnr:>8.2f}")
