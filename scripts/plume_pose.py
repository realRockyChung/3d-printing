import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Re-pose the helmet plume as a whole: the plume (everything beyond its holder on top of the helmet) is turned about
the point where it leaves the holder -- lifted (about the side-to-side axis) and/or swept sideways (about the vertical).
The strands keep their shape, length and thickness; only a ~1 mm zone at the holder bends.
usage: -- in.stl out_dir tag:lift_deg:sweep_deg [tag:lift:sweep ...]      (scene frame; sweep + = toward the rider's left)"""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=_ROOT
a=sys.argv[sys.argv.index("--")+1:]; src,outdir=a[:2]; specs=[(t.split(":")[0],float(t.split(":")[1]),float(t.split(":")[2])) for t in a[2:]]
PIV=np.array([-5.65,-0.10,14.35]); RR=1.35; R0=0.40; LG=0.9
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(f"{R}/scenes/rider-on-shamshir.blend") as (s_,d_): d_.objects=[n for n in s_.objects if n.startswith("Bike_")]
bmb=bmesh.new()
for ob in d_.objects:
    bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.update()
for ob in d_.objects:
    me=ob.data.copy(); me.transform(ob.matrix_world); bmb.from_mesh(me)
bike=BVHTree.FromBMesh(bmb)
bpy.ops.wm.stl_import(filepath=src); o=bpy.context.selected_objects[0]; me=o.data
n=len(me.vertices); P=np.zeros(n*3); me.vertices.foreach_get("co",P); P=P.reshape(-1,3)
E=np.zeros(len(me.edges)*2,dtype=np.int64); me.edges.foreach_get("vertices",E); E=E.reshape(-1,2)
r=np.linalg.norm(P-PIV,axis=1); out=r>RR
# plume = the part connected to the tail tip without passing through the holder zone
k=out[E[:,0]]&out[E[:,1]]; s2=np.r_[E[k,0],E[k,1]]; d2=np.r_[E[k,1],E[k,0]]; order=np.argsort(s2,kind='stable'); s2=s2[order]; d2=d2[order]; ptr=np.searchsorted(s2,np.arange(n+1))
seed=int(np.argmin(np.where(out,P[:,0],1e9))); vis=np.zeros(n,bool); vis[seed]=True; fr=np.array([seed]); it=0
while fr.size:
    st=ptr[fr]; cnt=ptr[fr+1]-st; tot=int(cnt.sum())
    if tot==0: break
    idx=np.repeat(st-np.r_[0,np.cumsum(cnt)[:-1]],cnt)+np.arange(tot); nb=d2[idx]; nb=np.unique(nb[~vis[nb]]); vis[nb]=True; fr=nb; it+=1
plume=vis; print(f"POSE plume: {int(plume.sum()):,} of {n:,} verts ({it} steps); box",P[plume].min(0).round(2),P[plume].max(0).round(2),"; rest box",P[~plume&out].min(0).round(2),P[~plume&out].max(0).round(2),flush=True)
# inside the holder zone: surface distance from the plume decides how much each vertex follows it
zone=~out; zi=np.where(zone|plume)[0]; dg=np.full(n,1e9); dg[plume]=0
k=(zone[E[:,0]]|zone[E[:,1]])&((zone|plume)[E[:,0]])&((zone|plume)[E[:,1]]); Ez=E[k]; L=np.linalg.norm(P[Ez[:,0]]-P[Ez[:,1]],axis=1)
for _ in range(400):
    old=dg[zone].sum()
    np.minimum.at(dg,Ez[:,0],dg[Ez[:,1]]+L); np.minimum.at(dg,Ez[:,1],dg[Ez[:,0]]+L)
    if dg[zone].sum()==old: break
g=np.clip(1-dg/LG,0,1); g=g*g*(3-2*g); sr=np.clip((r-R0)/(RR-R0),0,1); sr=sr*sr*(3-2*sr)
w=np.where(plume,1.0,np.where(zone,g*sr,0.0)); print(f"POSE holder zone: {int(zone.sum()):,} verts, {int(((w>0.02)&(w<0.98)).sum()):,} partly following",flush=True)
# helmet without the plume, for the overlap check
bmh=bmesh.new(); bmh.from_mesh(me); bmh.verts.ensure_lookup_table(); bmesh.ops.delete(bmh,geom=[v for v in bmh.verts if w[v.index]>0.5],context='VERTS'); helm=BVHTree.FromBMesh(bmh)
def inside(bv,p):
    c=0
    for d in (Vector((0.31,0.52,0.79)).normalized(),Vector((-0.6,0.3,0.74)).normalized()):
        q=Vector(p); kk=0
        for _ in range(200):
            h=bv.ray_cast(q,d)
            if h[0] is None: break
            kk+=1; q=h[0]+d*1e-4
        c+=kk%2
    return c==2
pid=np.where(plume)[0]; rng=np.random.default_rng(3); samp=rng.choice(pid,min(20000,len(pid)),replace=False)
for tag,lift,sweep in specs:
    th=np.radians(lift)*w; ph=-np.radians(sweep)*w; q=P-PIV
    x=q[:,0]*np.cos(th)+q[:,2]*np.sin(th); z=-q[:,0]*np.sin(th)+q[:,2]*np.cos(th); y=q[:,1]
    x2=x*np.cos(ph)-y*np.sin(ph); y2=x*np.sin(ph)+y*np.cos(ph)       # about the vertical: + sweep turns the tail (behind the pivot) toward -y... sign set below
    P2=np.stack([x2,y2,z],1)+PIV
    nb=0; deep=0.0; gap=9.0; nh=0; deeph=0.0
    for i in samp:
        p=Vector(P2[i]); loc,nor,fi,d=bike.find_nearest(p,3.0)
        if loc is not None:
            if d>0.03 and inside(bike,p): nb+=1; deep=max(deep,d)
            else: gap=min(gap,d)
        if r[i]>RR+0.8:
            loc,nor,fi,d=helm.find_nearest(p,1.0)
            if loc is not None and d>0.05 and inside(helm,p): nh+=1; deeph=max(deeph,d)
    print(f"POSE {tag}: lift {lift:.0f} sweep {sweep:.0f} -> head box {P2.min(0).round(2)} {P2.max(0).round(2)}; bike: {nb} of {len(samp)} inside, deepest {deep:.2f}, smallest gap {gap:.2f} mm; helmet: {nh} inside, deepest {deeph:.2f}",flush=True)
    me.vertices.foreach_set("co",P2.ravel()); me.update()
    for x_ in bpy.data.objects: x_.select_set(x_ is o)
    bpy.ops.wm.stl_export(filepath=f"{outdir}/head_plume_{tag}.stl",export_selected_objects=True)
