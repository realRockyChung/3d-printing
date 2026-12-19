"""Local voxel repair of the head's back: close (fill) the band notch, open
(remove) the thin lower-back shelf, add a neck to Head_2's ring, then snap
everything outside the repair zones back onto the original surface and smooth
inside them. usage: -- <in.stl> <out.stl>"""
import bpy, bmesh, sys, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST=a[0],a[1]; VOX=0.02; t0=time.time()
AX=(-7.10,-0.06); RING_TOP=6.15; NECK_R=1.95
ZA=((-10.7,-8.0),(0.2,4.0),(8.40,9.70))                     # band notch  -> close
ZB=[((-10.9,-6.6),(0.2,4.0),(6.45,7.25)),((-10.9,-6.6),(-4.0,-0.3),(6.45,7.25))]   # shelves -> open
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); src=bpy.context.selected_objects[0]; src.name="src"
bm=bmesh.new(); bm.from_mesh(src.data); bvh=BVHTree.FromBMesh(bm)
P=np.array([v.co[:] for v in bm.verts]); lo=P.min(0)-0.3; hi=P.max(0)+0.3; lo[2]=min(lo[2],RING_TOP-0.3); n=np.ceil((hi-lo)/VOX).astype(int)
g=[lo[k]+(np.arange(n[k])+0.5)*VOX for k in range(3)]
votes=np.zeros(tuple(n),np.uint8)
for ax in range(3):
    u,v=[k for k in range(3) if k!=ax]; d=Vector([1.0 if k==ax else 0.0 for k in range(3)])
    for i in range(n[u]):
        for j in range(n[v]):
            p=[0,0,0]; p[u]=g[u][i]; p[v]=g[v][j]; p[ax]=lo[ax]; q=Vector(p); hits=[]
            while True:
                loc,nor,fi,dist=bvh.ray_cast(q,d)
                if loc is None: break
                if not hits or loc[ax]-hits[-1]>1e-5: hits.append(loc[ax])
                q=loc+d*1e-5
            if len(hits)%2: hits=hits[:-1]
            for k in range(0,len(hits),2):
                sl=[None]*3; sl[u]=i; sl[v]=j; sl[ax]=slice(np.searchsorted(g[ax],hits[k]),np.searchsorted(g[ax],hits[k+1])); votes[tuple(sl)]+=1
S=votes>=2; del votes
print(f"voxelized {n} at {VOX*1000:.0f} um ({time.time()-t0:.0f}s): {S.sum()*VOX**3:.2f} mm3")
def zmask(z):
    m=np.ones(tuple(n),bool)
    for k in range(3):
        sh=[1,1,1]; sh[k]=n[k]; m&=((g[k]>z[k][0])&(g[k]<z[k][1])).reshape(sh)
    return m
def dil(m):
    o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; o[:,:,1:]|=m[:,:,:-1]; o[:,:,:-1]|=m[:,:,1:]; return o
def ero(m): return ~dil(~m)
# zone A: continue the design from the other side (mirror across the symmetry plane), blended
import math
YM=-0.07; YAW=math.radians(-0.6); C0=(AX[0],YM)
TH=(math.radians(95),math.radians(178)); ZZ=(7.0,9.75)
th=np.arange(math.radians(80),math.radians(180.01),math.radians(0.25)); zz=np.arange(6.9,9.95,0.015)
def radial(t_arr,z_arr):
    out=np.full((len(t_arr),len(z_arr)),np.nan)
    for i,t in enumerate(t_arr):
        dv=Vector((math.cos(t),math.sin(t),0))
        for j,z in enumerate(z_arr):
            loc,nor,fi,dist=bvh.ray_cast(Vector((C0[0],C0[1],z))+dv*9.0,-dv)
            if loc is not None: out[i,j]=9.0-dist
    return out
Rt=radial(th,zz)                  # this (damaged) side
Rm=radial(2*YAW-th,zz)            # the other side, mirrored into this side's angles
inside_z=((th>TH[0])&(th<TH[1]))[:,None]&((zz>ZZ[0])&(zz<ZZ[1]))[None,:]
D=np.where(inside_z,0.0,Rt-Rm); D=np.nan_to_num(D)
known=~inside_z
Cc=D.copy()
for _ in range(8000):
    Cn=Cc.copy(); Cn[1:-1,1:-1]=0.25*(Cc[2:,1:-1]+Cc[:-2,1:-1]+Cc[1:-1,2:]+Cc[1:-1,:-2])
    lo_j=np.searchsorted(zz,ZZ[0]); Cn[:,lo_j]=Cn[:,lo_j+1]           # free (no pinning) along the bottom edge
    Cc=np.where(known&~((np.arange(len(zz))<=lo_j)[None,:]),D,Cn)
Rn=Rm+Cc
print(f"mirror patch: correction {np.nanmin(Cc[inside_z])*1000:.0f}..{np.nanmax(Cc[inside_z])*1000:.0f} um; mirrored relief range {np.nanmin(Rm[inside_z]):.2f}-{np.nanmax(Rm[inside_z]):.2f} mm")
GX,GY=np.meshgrid(g[0],g[1],indexing="ij"); TT=np.arctan2(GY-C0[1],GX-C0[0]); RR=np.hypot(GX-C0[0],GY-C0[1])
za=np.zeros(tuple(n),bool)
for k,z in enumerate(g[2]):
    if not (ZZ[0]<z<ZZ[1]): continue
    m=(TT>TH[0])&(TT<TH[1])&(RR>1.0)
    ti=np.clip(((TT[m]-th[0])/(th[1]-th[0])).round().astype(int),0,len(th)-1); zj=int(round((z-zz[0])/(zz[1]-zz[0])))
    val=Rn[ti,zj]; ok=~np.isnan(val)
    sub=S[:,:,k][m]; sub[ok]=RR[m][ok]<val[ok]; S[:,:,k][m]=sub
    za[:,:,k]=m
# open the shelves (remove only, zones B)
O=S.copy()
for _ in range(14): O=ero(O)
for _ in range(14): O=dil(O)
zb=zmask(ZB[0])|zmask(ZB[1]); rem=S&~O&zb; S&=~rem; del O
print(f"shelves removed: -{rem.sum()*VOX**3:.3f} mm3")
# neck: from just below Head_2's ring top up into the head
rr=np.hypot(g[0][:,None]-AX[0],g[1][None,:]-AX[1])[:,:,None]<NECK_R
S|=rr&((g[2]>RING_TOP-0.1)&(g[2]<8.2))[None,None,:]
zone=za|zb
# keep only the main shell (drop any crumbs the opening left)
seed=tuple(((np.array([AX[0],AX[1],9.0])-lo)/VOX).astype(int)); F=np.zeros_like(S); F[seed]=True
while True:
    prev=F.sum()
    for _ in range(25): F=dil(F)&S
    if F.sum()==prev: break
print(f"crumbs dropped: {(S&~F).sum()*VOX**3:.4f} mm3"); S=F
# cube shell -> remesh -> snap outside zones -> smooth inside
Fp=np.pad(S,1); N1=np.array(Fp.shape)+1
def vid(i,j,k): return (i*N1[1]+j)*N1[2]+k
corner={0:[(0,0,0),(0,1,0),(0,1,1),(0,0,1)],1:[(0,0,0),(0,0,1),(1,0,1),(1,0,0)],2:[(0,0,0),(1,0,0),(1,1,0),(0,1,0)]}; allq=[]
for ax in range(3):
    sh=[0,0,0]; sh[ax]=1; A_=Fp[:Fp.shape[0]-sh[0],:Fp.shape[1]-sh[1],:Fp.shape[2]-sh[2]]; B_=Fp[sh[0]:,sh[1]:,sh[2]:]
    for sign,cells in ((1,np.argwhere(A_&~B_)),(-1,np.argwhere(~A_&B_))):
        base=cells+np.array(sh); q=np.stack([vid(base[:,0]+dx,base[:,1]+dy,base[:,2]+dz) for dx,dy,dz in corner[ax]],1)
        allq.append(q[:,::-1] if sign<0 else q)
Q=np.concatenate(allq); uq,inv=np.unique(Q,return_inverse=True); Q=inv.reshape(-1,4)
V=np.stack([uq//(N1[1]*N1[2]),(uq//N1[2])%N1[1],uq%N1[2]],1)*VOX+(lo-VOX)
me=bpy.data.meshes.new("shell"); me.from_pydata(V.tolist(),[],Q.tolist()); me.update(); o=bpy.data.objects.new("shell",me); bpy.context.scene.collection.objects.link(o)
for x in bpy.data.objects: x.select_set(x is o)
bpy.context.view_layer.objects.active=o
r=o.modifiers.new("v",'REMESH'); r.mode='VOXEL'; r.voxel_size=0.012; bpy.ops.object.modifier_apply(modifier="v")
print(f"remeshed: {len(o.data.polygons):,} faces ({time.time()-t0:.0f}s)")
X=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",X); X=X.reshape(-1,3)
def inz(z,pad): return np.all([(X[:,k]>z[k][0]-pad)&(X[:,k]<z[k][1]+pad) for k in range(3)],axis=0)
VT=np.arctan2(X[:,1]-C0[1],X[:,0]-C0[0]); VR=np.hypot(X[:,0]-C0[0],X[:,1]-C0[1])
def inA(pa,pz): return (VT>TH[0]-pa)&(VT<TH[1]+pa)&(X[:,2]>ZZ[0]-pz)&(X[:,2]<ZZ[1]+pz)&(VR>1.0)
inzone=inA(0,0)|inz(ZB[0],0)|inz(ZB[1],0); feather=(inA(math.radians(5),0.2)|inz(ZB[0],0.25)|inz(ZB[1],0.25))&~inzone
neck=np.hypot(X[:,0]-AX[0],X[:,1]-AX[1])<NECK_R+0.05
# snap: everything outside zones (and not the neck) goes back onto the original surface
moved=0
for i in np.where(~inzone&~neck)[0]:
    loc,nor,fi,dist=bvh.find_nearest(Vector(X[i]))
    if dist is not None and dist<0.06:
        X[i]=loc if not feather[i] else 0.5*(X[i]+np.array(loc[:])); moved+=1
o.data.vertices.foreach_set("co",X.ravel()); o.data.update()
print(f"snapped {moved:,} verts to the original surface")
# smooth inside zones / feather / neck (capped)
me=o.data; nv=len(me.vertices); E=np.zeros(len(me.edges)*2,np.int64); me.edges.foreach_get("vertices",E); E=E.reshape(-1,2)
deg=np.bincount(E.ravel(),minlength=nv).astype(float)
w=np.where(inzone,1.0,np.where(feather,0.5,np.where(neck,0.7,0.0))); cap=np.where(inzone,0.015,np.where(feather|neck,0.02,0.0)); tot=np.zeros(nv)
for it in range(30):
    me.vertices.foreach_set("co",X.ravel()); me.update(); N=np.zeros(nv*3); me.vertices.foreach_get("normal",N); N=N.reshape(-1,3)
    Sm=np.zeros((nv,3)); np.add.at(Sm,E[:,0],X[E[:,1]]); np.add.at(Sm,E[:,1],X[E[:,0]]); avg=Sm/np.maximum(deg,1)[:,None]
    dn=np.clip(np.einsum("ij,ij->i",avg-X,N)*w,-0.004,0.004); nt=np.clip(tot+dn,-cap,cap); X=X+N*(nt-tot)[:,None]; tot=nt
me.vertices.foreach_set("co",X.ravel()); me.update()
d=o.modifiers.new("d",'DECIMATE'); d.ratio=min(1,600000/len(me.polygons)); bpy.ops.object.modifier_apply(modifier="d")
b=bmesh.new(); b.from_mesh(o.data)
for _ in range(3):
    bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4); bmesh.ops.dissolve_degenerate(b,dist=1e-4,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
print(f"head: {len(b.faces):,} tris NM {sum(1 for e in b.edges if not e.is_manifold)} boundary {sum(1 for e in b.edges if e.is_boundary)} vol {b.calc_volume(signed=True):.2f} mm3 ({time.time()-t0:.0f}s)")
b.to_mesh(o.data); b.free()
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=DST,export_selected_objects=True)
