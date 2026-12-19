import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Check every rider part of scenes/rider-printset.blend against the Shamshir jetbike (Bike_* from scenes/rider-on-shamshir.blend):
verts inside the bike (ray parity, two directions) and the smallest gap."""
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=_ROOT
bpy.ops.wm.open_mainfile(filepath=f"{R}/scenes/rider-printset.blend")
with bpy.data.libraries.load(f"{R}/scenes/rider-on-shamshir.blend") as (src,dst): dst.objects=[n for n in src.objects if n.startswith("Bike_")]
for o in dst.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
bm=bmesh.new()
for o in dst.objects:
    me=o.data.copy(); me.transform(o.matrix_world); bm.from_mesh(me)
B=np.array([v.co[:] for v in bm.verts]); print("BIKE box",B.min(0).round(1),B.max(0).round(1),"tris",len(bm.faces))
bv=BVHTree.FromBMesh(bm)
def inside(p):
    c=0
    for d in (Vector((0.31,0.52,0.79)).normalized(),Vector((-0.6,0.3,0.74)).normalized()):
        o=Vector(p); k=0
        for _ in range(200):
            hit=bv.ray_cast(o,d)
            if hit[0] is None: break
            k+=1; o=hit[0]+d*1e-4
        c+=k%2
    return c==2
rng=np.random.default_rng(1)
for o in sorted((o for o in bpy.data.objects if o.type=="MESH" and not o.name.startswith("Bike_")),key=lambda o:o.name):
    n=len(o.data.vertices); P=np.zeros(n*3); o.data.vertices.foreach_get("co",P); P=P.reshape(-1,3); M=np.array(o.matrix_world); P=P@M[:3,:3].T+M[:3,3]
    idx=rng.choice(n,min(n,20000),replace=False); deep=0.0; cnt=0; gap=9.0
    for i in idx:
        loc,nor,fi,d=bv.find_nearest(Vector(P[i]),3.0)
        if loc is None: continue
        if inside(P[i]): cnt+=1; deep=max(deep,d)
        else: gap=min(gap,d)
    print(f"BIKE {o.name}: {cnt} of {len(idx)} sampled verts inside the bike, deepest {deep:.2f} mm; smallest gap elsewhere {gap if gap<9 else float('nan'):.2f} mm")
