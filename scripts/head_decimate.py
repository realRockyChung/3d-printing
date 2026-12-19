"""Reduce a head STL's triangle count (edge-collapse decimation) and measure how far the surface moved.
usage: -- in.stl out_dir ratio [ratio ...]"""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; src,outdir=a[:2]; ratios=[float(x) for x in a[2:]]
def load():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); return bpy.context.selected_objects[0]
o=load(); bm0=bmesh.new(); bm0.from_mesh(o.data); bv0=BVHTree.FromBMesh(bm0); P0=np.array([v.co[:] for v in bm0.verts]); vol0=bm0.calc_volume(); n0=len(o.data.polygons)
S0=P0[np.random.default_rng(1).choice(len(P0),60000,replace=False)]
for r in ratios:
    o=load(); bpy.context.view_layer.objects.active=o; m=o.modifiers.new("d",'DECIMATE'); m.ratio=r; bpy.ops.object.modifier_apply(modifier="d")
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm,faces=bm.faces[:]); nm=sum(1 for e in bm.edges if not e.is_manifold); op=sum(1 for e in bm.edges if e.is_boundary); bv=BVHTree.FromBMesh(bm); vol=bm.calc_volume()
    P=np.array([v.co[:] for v in bm.verts]); S1=P[np.random.default_rng(2).choice(len(P),min(60000,len(P)),replace=False)]
    d1=np.array([bv0.find_nearest(Vector(p))[3] for p in S1]); d0=np.array([bv.find_nearest(Vector(p))[3] for p in S0])
    out=f"{outdir}/head_dec_{int(r*100):02d}.stl"
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=out,export_selected_objects=True)
    print(f"DEC ratio {r}: {n0:,} -> {len(bm.faces):,} tris; NM {nm} open {op}; volume {vol0:.2f} -> {vol:.2f}; new surface to old: median {np.median(d1)*1000:.1f} um, 99% {np.percentile(d1,99)*1000:.1f}, max {d1.max()*1000:.1f}; old surface to new: median {np.median(d0)*1000:.1f} um, 99% {np.percentile(d0,99)*1000:.1f}, max {d0.max()*1000:.1f}; size {np.ptp(P,0).round(2)} -> {out.split('/')[-1]}",flush=True)
print("DEC done")
