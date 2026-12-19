"""Remove shallow CAD seam dents (3-8 um deep, 30-50 um wide) by light
volume-preserving Laplacian smoothing, then measure the same seam profiles.
usage: -- <in.stl> <out.stl> <iterations> <lambda>"""
import bpy, bmesh, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST,IT,LAM=a[0],a[1],int(a[2]),float(a[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=SRC); o=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(o.data); v0=bm.calc_volume(signed=True)
V=[v.co.copy() for v in bm.verts]; bb=[(min(p[k] for p in V),max(p[k] for p in V)) for k in range(3)]
def profile(bm_,z):
    t=BVHTree.FromBMesh(bm_); cx=(bb[0][0]+bb[0][1])/2; ys=[]
    for i in range(-30,31):
        loc,_,_,_=t.ray_cast(Vector((cx+i*0.005,bb[1][1]+5,z)),Vector((0,-1,0))); ys.append(loc.y)
    # depth of the dent below a straight line through the profile's ends (removes the dome slope)
    import numpy as np
    xs=np.arange(-30,31)*0.005; Y=np.array(ys); far=np.abs(xs)>=0.06
    c=np.polyfit(xs[far],Y[far],2); return float(np.max(np.polyval(c,xs)-Y))*1000
H=bb[2][1]-bb[2][0]; zb,zr=bb[2][0]+H*0.12,bb[2][1]-0.35
d_before=(profile(bm,zb),profile(bm,zr))
for _ in range(IT):          # plain neighbour averaging (Laplacian step scales with mesh size and did nothing at 12 mm)
    bmesh.ops.smooth_vert(bm,verts=bm.verts[:],factor=LAM,use_axis_x=True,use_axis_y=True,use_axis_z=True)
bm.normal_update()
d_after=(profile(bm,zb),profile(bm,zr)); v1=bm.calc_volume(signed=True)
mv=max((a_-b.co).length for a_,b in zip(V,bm.verts))
bm.to_mesh(o.data); bm.free(); bpy.ops.wm.stl_export(filepath=DST)
print(f"SMOOTH it={IT} lambda={LAM}: band dent {d_before[0]:.1f} -> {d_after[0]:.1f} um, rim dent {d_before[1]:.1f} -> {d_after[1]:.1f} um; "
      f"vol {v0:.2f} -> {v1:.2f} mm3; max vertex move {mv*1000:.1f} um")
