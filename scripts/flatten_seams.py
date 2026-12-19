"""Amplitude-capped normal smoothing: removes surface dents/lines shallower than
CAP (um) while moving real detail (spikes, edges, rivets) by at most CAP.
Each pass moves a vertex along its normal toward its neighbours' average,
<= STEP um per pass and <= CAP um in total.
usage: -- <in.stl> <out.stl> [passes] [step_um] [cap_um]"""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST=a[0],a[1]
PASSES=int(a[2]) if len(a)>2 else 12; STEP=(float(a[3]) if len(a)>3 else 2.0)/1000; CAP=(float(a[4]) if len(a)>4 else 10.0)/1000
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=SRC); o=bpy.context.selected_objects[0]; me=o.data
nv=len(me.vertices); E=np.zeros(len(me.edges)*2,np.int64); me.edges.foreach_get("vertices",E); E=E.reshape(-1,2)
deg=np.bincount(E.ravel(),minlength=nv).astype(np.float64)
P=np.zeros(nv*3); me.vertices.foreach_get("co",P); P=P.reshape(-1,3); P0=P.copy()
bb=[(P0[:,k].min(),P0[:,k].max()) for k in range(3)]
def profile(Pc,z):
    me.vertices.foreach_set("co",Pc.ravel()); me.update()
    bm=bmesh.new(); bm.from_mesh(me); t=BVHTree.FromBMesh(bm); cx=(bb[0][0]+bb[0][1])/2; xs=np.arange(-30,31)*0.005; ys=[]
    for x in xs:
        loc,_,_,_=t.ray_cast(Vector((cx+x,bb[1][1]+5,z)),Vector((0,-1,0))); ys.append(loc.y)
    bm.free(); Y=np.array(ys); far=np.abs(xs)>=0.06; c=np.polyfit(xs[far],Y[far],2)
    return float(np.max(np.polyval(c,xs)-Y))*1000
H=bb[2][1]-bb[2][0]; zb,zr=bb[2][0]+H*0.12,bb[2][1]-0.35
before=(profile(P0,zb),profile(P0,zr))
total=np.zeros(nv)
for it in range(PASSES):
    me.vertices.foreach_set("co",P.ravel()); me.update()
    N=np.zeros(nv*3); me.vertices.foreach_get("normal",N); N=N.reshape(-1,3)
    S=np.zeros((nv,3)); np.add.at(S,E[:,0],P[E[:,1]]); np.add.at(S,E[:,1],P[E[:,0]])
    avg=S/np.maximum(deg,1)[:,None]
    dn=np.einsum("ij,ij->i",avg-P,N)
    dn=np.clip(dn,-STEP,STEP)
    newt=np.clip(total+dn,-CAP,CAP); dn=newt-total; total=newt
    P=P+N*dn[:,None]
after=(profile(P,zb),profile(P,zr))
me.vertices.foreach_set("co",P.ravel()); me.update()
bm=bmesh.new(); bm.from_mesh(me); vol=bm.calc_volume(signed=True); bm.free()
mv=np.linalg.norm(P-P0,axis=1).max()*1000
bpy.ops.wm.stl_export(filepath=DST)
print(f"FLATTEN passes={PASSES} step={STEP*1000:.1f}um cap={CAP*1000:.0f}um: band line {before[0]:.1f} -> {after[0]:.1f} um, "
      f"rim line {before[1]:.1f} -> {after[1]:.1f} um; max move {mv:.1f} um; vol {vol:+.2f} mm3")
