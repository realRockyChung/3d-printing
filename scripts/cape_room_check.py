import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=_ROOT
bpy.ops.wm.open_mainfile(filepath=f"{R}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
with bpy.data.libraries.load(f"{R}/scenes/rider-on-shamshir.blend") as (src,dst): dst.objects=[n for n in src.objects if n.startswith("Bike_")]
for o in dst.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
bb=bmesh.new(); rb=bmesh.new(); parts={}
for o in bpy.data.objects:
    if o.type!='MESH': continue
    me=o.data.copy(); me.transform(o.matrix_world)
    if o.name.startswith("Bike_"): bb.from_mesh(me)
    else:
        rb.from_mesh(me); P=np.array([v.co[:] for v in me.vertices]); parts[o.name]=(P.min(0).round(1),P.max(0).round(1))
bvb=BVHTree.FromBMesh(bb); bvr=BVHTree.FromBMesh(rb)
for k,v in parts.items(): print("CR part %-24s %s .. %s"%(k,v[0],v[1]))
B=np.array([v.co[:] for v in bb.verts]); print("CR bike box",B.min(0).round(1),B.max(0).round(1))
print("CR room behind the rider's back (mm from the back surface to the first bike surface, going straight back); '  . ' = no rider there, ' inf' = nothing behind")
ys=np.arange(-9,9.1,1.5); print("CR      y="+"".join("%6.1f"%y for y in ys))
for z in np.arange(12,-14.1,-1.5):
    row=[]
    for y in ys:
        h=bvr.ray_cast(Vector((-60,y,z)),Vector((1,0,0)))
        if h[0] is None or h[0].x>6: row.append("    . "); continue
        g=bvb.ray_cast(h[0]-Vector((0.01,0,0)),Vector((-1,0,0)))
        row.append("   inf" if g[0] is None else "%6.1f"%g[3])
    print("CR z=%5.1f "%z+"".join(row)+"   back at x=%s"%("%.1f"%bvr.ray_cast(Vector((-60,0,z)),Vector((1,0,0)))[0].x if bvr.ray_cast(Vector((-60,0,z)),Vector((1,0,0)))[0] is not None else "-"))
print("CR bike top surface height behind the rider (z of the bike's top at x, on the centre line and at y=+-5):")
for x in np.arange(-6,-32,-2.0):
    r=[]
    for y in (0,5,-5,9):
        h=bvb.ray_cast(Vector((x,y,40)),Vector((0,0,-1))); r.append("%6.1f"%h[0].z if h[0] is not None else "   -  ")
    hr=bvr.ray_cast(Vector((x,0,40)),Vector((0,0,-1)))
    print("CR x=%6.1f  bike top z at y=0,5,-5,9: %s   rider top at y=0: %s"%(x," ".join(r),"%.1f"%hr[0].z if hr[0] is not None else "-"))
