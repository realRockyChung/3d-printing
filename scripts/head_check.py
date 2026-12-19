import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Plume strand thickness of a head STL (scene frame). The plume is everything connected to the tail tip beyond the holder.
Thickness at a surface point = distance straight through the material to the opposite surface.
usage: -- head.stl [samples=40000]"""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; src=a[0]; NS=int(a[1]) if len(a)>1 else 40000
PIV=np.array([-5.65,-0.10,14.35]); RR=1.35
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); o=bpy.context.selected_objects[0]; me=o.data
n=len(me.vertices); P=np.zeros(n*3); me.vertices.foreach_get("co",P); P=P.reshape(-1,3); N=np.zeros(n*3); me.vertices.foreach_get("normal",N); N=N.reshape(-1,3)
E=np.zeros(len(me.edges)*2,dtype=np.int64); me.edges.foreach_get("vertices",E); E=E.reshape(-1,2)
r=np.linalg.norm(P-PIV,axis=1); out=r>RR
k=out[E[:,0]]&out[E[:,1]]; s2=np.r_[E[k,0],E[k,1]]; d2=np.r_[E[k,1],E[k,0]]; order=np.argsort(s2,kind='stable'); s2=s2[order]; d2=d2[order]; ptr=np.searchsorted(s2,np.arange(n+1))
cand=np.where(out&(P[:,2]>PIV[2]+1.0))[0]; seed=int(cand[np.argmax(r[cand])]); vis=np.zeros(n,bool); vis[seed]=True; fr=np.array([seed])
while fr.size:
    st=ptr[fr]; cnt=ptr[fr+1]-st; tot=int(cnt.sum())
    if tot==0: break
    idx=np.repeat(st-np.r_[0,np.cumsum(cnt)[:-1]],cnt)+np.arange(tot); nb=d2[idx]; nb=np.unique(nb[~vis[nb]]); vis[nb]=True; fr=nb
print(f"HC {src.split('/')[-1]}: {len(me.polygons):,} tris, {n:,} verts; plume {int(vis.sum()):,} verts, box {P[vis].min(0).round(2)} {P[vis].max(0).round(2)}; plume reach from the holder {r[vis].max():.1f} mm",flush=True)
bm=bmesh.new(); bm.from_mesh(me); bv=BVHTree.FromBMesh(bm)
GAP=0.15      # grooves between strands narrower than this are counted as solid (they print fused): the result is the structural section
pid=np.where(vis)[0]; samp=np.random.default_rng(7).choice(pid,min(NS,len(pid)),replace=False); T=np.full(len(samp),np.nan); T0=np.full(len(samp),np.nan)
for j,i in enumerate(samp):
    d=-Vector(N[i]); p=Vector(P[i])+d*2e-3; t=2e-3; first=None
    for _ in range(80):
        h=bv.ray_cast(p,d,20.0)
        if h[0] is None: break
        t+=h[3]; first=first if first is not None else t          # leaving the material
        h2=bv.ray_cast(h[0]+d*1e-4,d,GAP)
        if h2[0] is None: break
        t+=h2[3]+1e-4; p=h2[0]+d*1e-4; t+=1e-4                   # a narrow groove: carry on into the next strand
    if first is not None: T[j]=t; T0[j]=first
print("HC strand ridge width (straight through one strand): median %.2f mm, 5%% %.2f, 95%% %.2f"%(np.nanmedian(T0),np.nanpercentile(T0,5),np.nanpercentile(T0,95)),flush=True)
ok=~np.isnan(T); T2=T[ok]; rr=r[samp][ok]
print("HC structural thickness (narrow grooves filled) at %d surface points: 1%% %.2f, 5%% %.2f, 25%% %.2f, median %.2f, 75%% %.2f mm"%(len(T2),*np.percentile(T2,[1,5,25,50,75])),flush=True)
for lim in (0.10,0.15,0.20,0.30): print("HC   thinner than %.2f mm: %.1f%% of the plume surface"%(lim,100*np.mean(T2<lim)),flush=True)
Rm=r[vis].max()
for lo,hi in ((0,0.25),(0.25,0.5),(0.5,0.75),(0.75,0.9),(0.9,1.01)):
    m=(rr>=RR+lo*(Rm-RR))&(rr<RR+hi*(Rm-RR))
    if m.sum()>50: print("HC   %3d-%3d%% of the way from holder to tip: median %.2f, 5%% %.2f, thinner than 0.20: %.1f%%, thinner than 0.30: %.1f%%"%(lo*100,min(hi,1)*100,np.median(T2[m]),np.percentile(T2[m],5),100*np.mean(T2[m]<0.2),100*np.mean(T2[m]<0.3)),flush=True)

# picture: side and top view of the plume, coloured by structural thickness
G=0.025; Q=P[samp][ok]
def img(ia,ib,name):
    lo=Q[:,[ia,ib]].min(0)-0.4; hi=Q[:,[ia,ib]].max(0)+0.4; na=int((hi[0]-lo[0])/G); nb=int((hi[1]-lo[1])/G); im=np.ones((nb,na,3))*0.12
    order=np.argsort(-T2); col=np.where((T2<0.2)[:,None],(1,0.1,0.1),np.where((T2<0.3)[:,None],(1,0.55,0.1),np.where((T2<0.5)[:,None],(0.95,0.9,0.2),(0.2,0.7,0.3))))
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            i=np.clip(((Q[order,ia]-lo[0])/G).astype(int)+dx,0,na-1); j=np.clip(((hi[1]-Q[order,ib])/G).astype(int)+dy,0,nb-1); im[j,i]=col[order]
    out=bpy.data.images.new(name,na,nb); px=np.ones((nb,na,4)); px[...,:3]=im[::-1]; out.pixels=px.ravel(); out.filepath_raw=_ROOT+f"/exports/work/scratch/{name}.png"; out.file_format='PNG'; out.save()
img(0,2,"plume_thick_side"); img(0,1,"plume_thick_top")
