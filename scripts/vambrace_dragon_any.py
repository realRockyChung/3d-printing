import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Replace the lightning bolt on any library arm's vambrace with the buckle dragon, keeping the arm otherwise unchanged.
The plate is located beforehand by scripts/arm_register.py + arm_chirality.py (scripts/arm_frames/<name>.json, in the arm's own file frame).
Left arms get the dragon as on 04_Arm_Left, right arms its mirror image (decided from the shape of the arm's own bolt).
usage: -- "<arm name>" <out.stl>"""
import bpy, bmesh, sys, os, json, time, numpy as np
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from collections import deque
a_=sys.argv[sys.argv.index("--")+1:]; NAME,OUT=a_; t0=time.time(); VOX=0.02; G=0.01
ROOT=_ROOT; W=f"{ROOT}/exports/work/torso"; os.makedirs(f"{ROOT}/exports/work/arms",exist_ok=True)
def lap(D,known,it=3000):
    C=np.where(known,D,np.nanmean(D[known]))
    for _ in range(it):
        Cn=C.copy(); Cn[1:-1,1:-1]=0.25*(C[2:,1:-1]+C[:-2,1:-1]+C[1:-1,2:]+C[1:-1,:-2]); C=np.where(known,D,Cn)
    return C
def dil2(m,k=1):
    for _ in range(k):
        o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; m=o
    return m
J=json.load(open(f"{ROOT}/scripts/arm_frames/{NAME}.json"))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=os.path.realpath(_os.path.join(_ROOT,J["file"]))); arm=bpy.context.selected_objects[0]
tb=bmesh.new(); tb.from_mesh(arm.data); bvT=BVHTree.FromBMesh(tb)
c0=np.array(J["c0"]); n=np.array(J["n"]); n/=np.linalg.norm(n)
u=np.array(J["u"]); u-=n*(u@n); u/=np.linalg.norm(u); v=np.cross(n,u)
sgn=-1 if J["mirror"] else 1          # provisional; settled from the bolt's own shape below
# heightfield of the arm along n
au=np.arange(-2.3,2.3,G); av=np.arange(-1.6,1.6,G)
def hf():
    h=np.full((len(au),len(av)),np.nan)
    for i,a in enumerate(au):
        for j,b in enumerate(av):
            org=c0+u*a+v*b+n*2.0; loc,nor,fi,d=bvT.ray_cast(Vector(org),Vector(-n))
            if loc is not None: h[i,j]=2.0-d
    return h
h=hf()
AU,AV=np.meshgrid(au,av,indexing="ij")
H0=np.nan_to_num(h,nan=np.nanmin(h)-1)
def morph(Hh,rad,fn):
    out=Hh.copy(); R=int(rad/G)
    for di in range(-R,R+1,2):
        for dj in range(-R,R+1,2):
            if di*di+dj*dj<=R*R: out=fn(out,np.roll(np.roll(Hh,di,0),dj,1))
    return out
opn=morph(morph(H0,0.6,np.minimum),0.6,np.maximum)
th=H0-opn
cand=(th>0.07)&((AU/2.1)**2+(AV/1.2)**2<1)
lab=np.zeros(cand.shape,int); best=None; k=0
for s0 in zip(*np.where(cand)):
    if lab[s0]: continue
    k+=1; q=deque([s0]); lab[s0]=k; cnt=0
    while q:
        i,j=q.popleft(); cnt+=1
        for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
            p=(i+di,j+dj)
            if 0<=p[0]<cand.shape[0] and 0<=p[1]<cand.shape[1] and cand[p] and not lab[p]: lab[p]=k; q.append(p)
    if best is None or cnt>best[1]: best=(k,cnt)
B=dil2(lab==best[0],4)
REFM=f"{ROOT}/scripts/arm_frames/_ref_bolt_mask.npy"
if NAME=="Pose 1 Arm Left": np.save(REFM,B)
Br=np.load(REFM)
def iou(A_,B_):
    best=0
    for di in range(-60,61,6):
        for dj in range(-60,61,6):
            S_=np.roll(np.roll(B_,di,0),dj,1); best=max(best,(A_&S_).sum()/max((A_|S_).sum(),1))
    return best
i_same,i_flip=iou(B,Br),iou(B,Br[:,::-1]); sgn=1 if i_same>=i_flip else -1
print(f"{NAME}: bolt shape matches the left-arm bolt {i_same:.2f}, its mirror image {i_flip:.2f} -> {'LEFT' if sgn>0 else 'RIGHT'} arm (plate fit said {'right' if J['mirror'] else 'left'})")
img=bpy.data.images.new("th",th.shape[0],th.shape[1]); vv=(np.clip(th/0.4,0,1)*0.7+B*0.3)
img.pixels.foreach_set(np.dstack([vv.T,vv.T,vv.T,np.ones_like(vv.T)]).ravel().astype(np.float32)); img.filepath_raw=f"{ROOT}/exports/work/arms/{NAME.replace(chr(32),chr(95))}_tophat.png"; img.file_format='PNG'; img.save()
# fill the bolt with the vambrace's own curved surface: quadratic fit on a band round it + smooth residual
band=dil2(B,20)&~dil2(B,3)&(th<0.03)&~np.isnan(h)
Aq=np.stack([np.ones(band.sum()),AU[band],AV[band],AU[band]**2,AU[band]*AV[band],AV[band]**2],1)
cf,*_=np.linalg.lstsq(Aq,h[band],rcond=None)
fit=cf[0]+cf[1]*AU+cf[2]*AV+cf[3]*AU**2+cf[4]*AU*AV+cf[5]*AV**2
print(f"surface fit rms {np.sqrt(np.mean((Aq@cf-h[band])**2))*1000:.1f} um")
hb=fit+lap(np.nan_to_num(h-fit),~B)
print(f"{NAME}: bolt {best[1]*G*G:.2f} mm2, u {AU[B].min():.2f}..{AU[B].max():.2f} v {AV[B].min():.2f}..{AV[B].max():.2f}, height {np.nanmax((h-hb)[B]):.2f} mm")
# dragon relief from the Meshy buckle interior
d=np.load(f"{W}/buckle_hf.npz"); by,bz,bh=d["ys"],d["zs"],d["h"]
iy=(by>-1.18)&(by<1.53); iz=(bz>-4.14)&(bz<-2.48); D=bh[np.ix_(iy,iz)]; Dy=by[iy]; Dz=bz[iz]
bd=np.zeros(D.shape,bool); bd[[0,-1],:]=True; bd[:,[0,-1]]=True
R=np.clip(D-lap(D,bd),0,None)
m=R>0.02; ys_=Dy[m.any(1)]; zs_=Dz[m.any(0)]; cy,cz=(ys_.min()+ys_.max())/2,(zs_.min()+zs_.max())/2; dw,dh=np.ptp(ys_),np.ptp(zs_)
SC=min(3.2/dw,1.75/dh); DEPTH=1.3
# map: forearm u (toward the hand) <- buckle -y (dragon's head side); v <- buckle z (flip v on the right arm so both read the same way from outside)
yq=cy-(AU)/SC; zq=cz+(AV*sgn)/SC
iyq=np.clip(np.round((yq-Dy[0])/G).astype(int),0,len(Dy)-1); izq=np.clip(np.round((zq-Dz[0])/G).astype(int),0,len(Dz)-1)
inside=(yq>Dy[0])&(yq<Dy[-1])&(zq>Dz[0])&(zq<Dz[-1])
rel=np.where(inside,R[iyq,izq],0)*SC*DEPTH
rel=np.where(rel>0.02*SC*DEPTH,rel,0)
hN=np.where(B,hb,h); hN=np.maximum(hN,hb+rel) if True else hN
hN=np.where(np.isnan(h),np.nan,np.where(rel>0,np.maximum(np.where(B,hb,h),hb+rel),np.where(B,hb,h)))
Z2=(rel>0)|B
print(f"dragon: {dw*SC:.2f} x {dh*SC:.2f} mm, relief max {rel.max():.2f} mm")
# exact boolean on the library arm, in its own file frame
print("in:",HB.stats(arm))
hNz=np.where(Z2,hN,np.nan)
r=HB.graft(arm,c0,u,v,n,au,av,h,hNz,tol=0.004); print("graft:",r)
b=bmesh.new(); b.from_mesh(arm.data)
bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-5); bmesh.ops.dissolve_degenerate(b,dist=1e-6,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3]); b.to_mesh(arm.data); b.free()
print(f"{NAME} out:",HB.stats(arm))
os.makedirs(os.path.dirname(OUT),exist_ok=True)
for x in bpy.data.objects: x.select_set(x is arm)
bpy.ops.wm.stl_export(filepath=OUT,export_selected_objects=True)
json.dump({"name":NAME,"side":"left" if sgn>0 else "right","c0":c0.tolist(),"u":u.tolist(),"v":v.tolist(),"n":n.tolist(),"bolt_mm2":float(best[1]*G*G),"out":OUT},open(f"{ROOT}/exports/work/arms/{NAME.replace(chr(32),chr(95))}_result.json","w"),indent=1)
print(f"{NAME} DONE {time.time()-t0:.0f} s")
