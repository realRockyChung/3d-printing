import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Graft the Meshy dragon head (chest, replacing the crescent's centre + its 3
centre rivets) and the dragon belt buckle (waist notch, above the tabard) onto
Torso_1, in the rider frame. Everything else is snapped back to Torso_1.
usage: -- <out_world.stl>"""
import bpy, bmesh, sys, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT=sys.argv[sys.argv.index("--")+1]; W=_ROOT+"/exports/work/torso"; t0=time.time(); VOX=0.02
def lap(D,known,it=4000):
    C=np.where(known,D,np.nanmean(D[known]))
    for _ in range(it):
        Cn=C.copy(); Cn[1:-1,1:-1]=0.25*(C[2:,1:-1]+C[:-2,1:-1]+C[1:-1,2:]+C[1:-1,:-2]); C=np.where(known,D,Cn)
    return C
def dil2(m,k=1):
    for _ in range(k):
        o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; m=o
    return m
def hfield(bv,ys,zs):
    h=np.full((len(ys),len(zs)),np.nan)
    for i,y in enumerate(ys):
        for j,z in enumerate(zs):
            loc,nor,fi,d=bv.ray_cast(Vector((6,y,z)),Vector((-1,0,0)))
            if loc is not None: h[i,j]=loc.x
    return h
def load(p):
    bpy.ops.wm.stl_import(filepath=p); o=bpy.context.selected_objects[0]; b=bmesh.new(); b.from_mesh(o.data); return o,b,BVHTree.FromBMesh(b)
bpy.ops.wm.read_factory_settings(use_empty=True)
_,mb,bvM=load(f"{W}/meshy_aligned.stl"); src,tb,bvT=load(f"{W}/torso1_world.stl")
G=0.01
# ---------- chest dragon head
ey=np.arange(-1.15,1.50,G); ez=np.arange(0.0,3.30,G)
hM=hfield(bvM,ey,ez); hT=hfield(bvT,ey,ez)
border=np.zeros(hM.shape,bool); border[[0,-1],:]=True; border[:,[0,-1]]=True
r0=hM-lap(hM,border)
F=r0>0.06
# keep the component through the dragon's centre
from collections import deque
c=(np.argmin(abs(ey-0.16)),np.argmin(abs(ez-1.6))); 
if not F[c]: F[c]=True
lab=np.zeros_like(F); q=deque([c]); lab[c]=True
while q:
    i,j=q.popleft()
    for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
        a,b_=i+di,j+dj
        if 0<=a<F.shape[0] and 0<=b_<F.shape[1] and F[a,b_] and not lab[a,b_]: lab[a,b_]=True; q.append((a,b_))
F=dil2(lab,3)
# fill holes in F
out=np.zeros_like(F); q=deque([(i,j) for i in range(F.shape[0]) for j in (0,F.shape[1]-1)]+[(i,j) for i in (0,F.shape[0]-1) for j in range(F.shape[1])])
for p in q: out[p]=not F[p]
while q:
    i,j=q.popleft()
    for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
        a,b_=i+di,j+dj
        if 0<=a<F.shape[0] and 0<=b_<F.shape[1] and not F[a,b_] and not out[a,b_]: out[a,b_]=True; q.append((a,b_))
F=~out
YY,ZZ=np.meshgrid(ey,ez,indexing="ij")
F&=((YY-0.17)/1.05)**2+((ZZ-1.72)/1.42)**2<1          # dragon head only (drops the bridge above the horns)
relief=np.clip(hM-lap(hM,~F),0,None)*F
F2=relief>0.035
riv=np.zeros_like(F)
for ry,rz in ((-0.68,1.31),(0.16,1.21),(1.02,1.31)): riv|=np.hypot(YY-ry,ZZ-rz)<0.34
hTr=np.where(riv,lap(hT,~riv),hT)                       # Torso_1 with the 3 centre rivets removed
baseT=lap(hTr,~F)
hNewE=np.where(F2,np.maximum(hTr,baseT+relief),hTr)      # dragon sits on the crescent; crescent kept around it
fillT=F2|riv
print(f"dragon head: footprint {F.sum()*G*G:.2f} mm2, bbox y {YY[F].min():.2f}..{YY[F].max():.2f} z {ZZ[F].min():.2f}..{ZZ[F].max():.2f}, relief max {relief.max():.2f} mm")
np.savez(f"{W}/emblem.npz",ey=ey,ez=ez,hNew=hNewE,hT=hT,fill=fillT,relief=relief)
# ---------- buckle
d=np.load(f"{W}/buckle_hf.npz"); by,bz,bh=d["ys"],d["zs"],d["h"]
PY=(-1.40,1.75); PZ=(-4.36,-2.26)                       # meshy plate
SC=0.85; CY=0.165; ZB0=-3.15; FACE=0.10; DEPTH_X=1.5
w=(PY[1]-PY[0])*SC; hgt=(PZ[1]-PZ[0])*SC
ty=np.arange(CY-w/2,CY+w/2,G); tz=np.arange(ZB0,ZB0+hgt,G)
iy=np.clip(((PY[0]+(ty-ty[0])/SC)-by[0])/(by[1]-by[0]),0,len(by)-1).round().astype(int)
iz=np.clip(((PZ[0]+(tz-tz[0])/SC)-bz[0])/(bz[1]-bz[0]),0,len(bz)-1).round().astype(int)
P=bh[np.ix_(iy,iz)]
rim=np.nanpercentile(P,90)
plate=~np.isnan(P)&(P>rim-0.25)
# chamfered corners like the Meshy plate
TY,TZ=np.meshgrid(ty-ty[0],tz-tz[0],indexing="ij"); ch=0.12*w
plate&=~((TY+TZ<ch)|((w-TY)+TZ<ch)|(TY+(hgt-TZ)<ch)|((w-TY)+(hgt-TZ)<ch))
hB=np.where(plate,FACE+(P-rim)*DEPTH_X*SC,np.nan)
print(f"buckle: {w:.2f} x {hgt:.2f} mm at y {ty[0]:.2f}..{ty[-1]:.2f} z {tz[0]:.2f}..{tz[-1]:.2f}; face x {FACE}, relief {np.nanmin(hB):.2f}..{np.nanmax(hB):.2f}")
# ---------- voxelize Torso_1
T=np.array([v.co[:] for v in tb.verts]); lo=T.min(0)-0.3; hi=T.max(0)+0.4; n=np.ceil((hi-lo)/VOX).astype(int)
g=[lo[k]+(np.arange(n[k])+0.5)*VOX for k in range(3)]
votes=np.zeros(tuple(n),np.uint8)
for ax in range(3):
    u,v=[k for k in range(3) if k!=ax]; dvec=Vector([1.0 if k==ax else 0.0 for k in range(3)])
    for i in range(n[u]):
        for j in range(n[v]):
            p=[0,0,0]; p[u]=g[u][i]; p[v]=g[v][j]; p[ax]=lo[ax]; qv=Vector(p); hits=[]
            while True:
                loc,nor,fi,dist=bvT.ray_cast(qv,dvec)
                if loc is None: break
                if not hits or loc[ax]-hits[-1]>1e-5: hits.append(loc[ax])
                qv=loc+dvec*1e-5
            if len(hits)%2: hits=hits[:-1]
            for k in range(0,len(hits),2):
                sl=[None]*3; sl[u]=i; sl[v]=j; sl[ax]=slice(np.searchsorted(g[ax],hits[k]),np.searchsorted(g[ax],hits[k+1])); votes[tuple(sl)]+=1
S=votes>=2; del votes
print(f"voxelized {n} ({time.time()-t0:.0f}s): {S.sum()*VOX**3:.1f} mm3")
zone=np.zeros(tuple(n),bool); gx=g[0]
def apply(ys,zs,hnew,hold,mask,xback):
    for jy,y in enumerate(g[1]):
        if y<ys[0] or y>ys[-1]: continue
        iy_=int(round((y-ys[0])/G))
        for kz,z in enumerate(g[2]):
            if z<zs[0] or z>zs[-1]: continue
            iz_=int(round((z-zs[0])/G))
            if iy_>=len(ys) or iz_>=len(zs) or not mask[iy_,iz_]: continue
            hn=hnew[iy_,iz_]; xb=xback(iy_,iz_)
            col=(gx>xb)
            S[col,jy,kz]=gx[col]<hn; zone[col,jy,kz]=True
apply(ey,ez,hNewE,hT,fillT,lambda a,b: min(hT[a,b],hNewE[a,b])-0.3)
apply(ty,tz,hB,None,plate,lambda a,b: -2.35)
# make sure the buckle's back is fused to the recess (fill between recess back and plate)
print(f"after graft: {S.sum()*VOX**3:.1f} mm3")
# ---------- cube shell -> remesh -> snap outside zones
Fp=np.pad(S,1); N1=np.array(Fp.shape)+1
def vid(i,j,k): return (i*N1[1]+j)*N1[2]+k
corner={0:[(0,0,0),(0,1,0),(0,1,1),(0,0,1)],1:[(0,0,0),(0,0,1),(1,0,1),(1,0,0)],2:[(0,0,0),(1,0,0),(1,1,0),(0,1,0)]}; allq=[]
for ax in range(3):
    sh=[0,0,0]; sh[ax]=1; A_=Fp[:Fp.shape[0]-sh[0],:Fp.shape[1]-sh[1],:Fp.shape[2]-sh[2]]; B_=Fp[sh[0]:,sh[1]:,sh[2]:]
    for sign,cells in ((1,np.argwhere(A_&~B_)),(-1,np.argwhere(~A_&B_))):
        base=cells+np.array(sh); qq=np.stack([vid(base[:,0]+dx,base[:,1]+dy,base[:,2]+dz) for dx,dy,dz in corner[ax]],1)
        allq.append(qq[:,::-1] if sign<0 else qq)
Q=np.concatenate(allq); uq,inv=np.unique(Q,return_inverse=True); Q=inv.reshape(-1,4)
V=np.stack([uq//(N1[1]*N1[2]),(uq//N1[2])%N1[1],uq%N1[2]],1)*VOX+(lo-VOX)
me=bpy.data.meshes.new("shell"); me.from_pydata(V.tolist(),[],Q.tolist()); me.update(); o=bpy.data.objects.new("shell",me); bpy.context.scene.collection.objects.link(o)
for x in bpy.data.objects: x.select_set(x is o)
bpy.context.view_layer.objects.active=o
r=o.modifiers.new("v",'REMESH'); r.mode='VOXEL'; r.voxel_size=0.012; bpy.ops.object.modifier_apply(modifier="v")
print(f"remeshed: {len(o.data.polygons):,} faces ({time.time()-t0:.0f}s)")
X=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",X); X=X.reshape(-1,3)
ijk=np.clip(((X-lo)/VOX).astype(int),0,n-1)
Zd=zone.copy()
for _ in range(2): 
    z2=Zd.copy(); z2[1:]|=Zd[:-1]; z2[:-1]|=Zd[1:]; z2[:,1:]|=Zd[:,:-1]; z2[:,:-1]|=Zd[:,1:]; z2[:,:,1:]|=Zd[:,:,:-1]; z2[:,:,:-1]|=Zd[:,:,1:]; Zd=z2
inzone=Zd[ijk[:,0],ijk[:,1],ijk[:,2]]
moved=0
for i in np.where(~inzone)[0]:
    loc,nor,fi,dist=bvT.find_nearest(Vector(X[i]))
    if dist is not None and dist<0.06: X[i]=loc; moved+=1
o.data.vertices.foreach_set("co",X.ravel()); o.data.update()
print(f"snapped {moved:,} verts back onto Torso_1")
# capped smoothing in the graft zones (removes voxel terraces, keeps detail)
me=o.data; nv=len(me.vertices); E=np.zeros(len(me.edges)*2,np.int64); me.edges.foreach_get("vertices",E); E=E.reshape(-1,2)
deg=np.bincount(E.ravel(),minlength=nv).astype(float); w=inzone.astype(float); cap=np.where(inzone,0.014,0.0); tot=np.zeros(nv)
for it in range(12):
    me.vertices.foreach_set("co",X.ravel()); me.update(); Nn=np.zeros(nv*3); me.vertices.foreach_get("normal",Nn); Nn=Nn.reshape(-1,3)
    Sm=np.zeros((nv,3)); np.add.at(Sm,E[:,0],X[E[:,1]]); np.add.at(Sm,E[:,1],X[E[:,0]]); avg=Sm/np.maximum(deg,1)[:,None]
    dn=np.clip(np.einsum("ij,ij->i",avg-X,Nn)*w,-0.004,0.004); nt=np.clip(tot+dn,-cap,cap); X=X+Nn*(nt-tot)[:,None]; tot=nt
me.vertices.foreach_set("co",X.ravel()); me.update()
dm=o.modifiers.new("d",'DECIMATE'); dm.ratio=min(1,900000/len(o.data.polygons)); bpy.ops.object.modifier_apply(modifier="d")
b=bmesh.new(); b.from_mesh(o.data)
for _ in range(3):
    bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4); bmesh.ops.dissolve_degenerate(b,dist=1e-4,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
print(f"torso: {len(b.faces):,} tris NM {sum(1 for e in b.edges if not e.is_manifold)} boundary {sum(1 for e in b.edges if e.is_boundary)} vol {b.calc_volume(signed=True):.2f} mm3 ({time.time()-t0:.0f}s)")
b.to_mesh(o.data); b.free()
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=OUT,export_selected_objects=True)
