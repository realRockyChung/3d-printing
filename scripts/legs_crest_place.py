import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Lay the Meshy crest relief (finial, leaf cluster, spine, flames) onto the library right shin.
Works on height maps only: writes exports/work/legs/plan_crest_R.npz (frame, h, hNew, Z) + a preview."""
import bpy, bmesh, json, sys, os, numpy as np
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"; G=0.01
_a=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
SRC=_a[0] if _a else f"{W}/legs_world.stl"
UC=0.0; SU=0.0105; SV=0.0090; SH=0.0100      # centre line, mm per Meshy unit across / along / in height
VC_M=55.0; VCUT=-243.0; APEX_L=2.70; TILT=0.0
BASE='tuck'; TAG=''
if len(_a)>=5: UC=float(_a[1]); TILT=float(_a[2]); BASE=_a[3]; TAG='_'+_a[4]             # Meshy: bottom of the leaf cluster, flame ends; library: where the finial tip sits
exec(open(f"{ROOT}/scripts/legs_crest_extract.py").read().split("d=np.load")[0].split("W=f\"{ROOT}/exports/work/legs\"")[1])   # helpers: save, shade, dil, lap, poly_mask, comp_from
S=W
def tophat_small(h,k):
    H=np.nan_to_num(h,nan=np.nanmin(h)); o=H.copy()
    def mn(a):
        o=a.copy(); o[1:]=np.minimum(o[1:],a[:-1]); o[:-1]=np.minimum(o[:-1],a[1:]); a=o.copy(); o[:,1:]=np.minimum(o[:,1:],a[:,:-1]); o[:,:-1]=np.minimum(o[:,:-1],a[:,1:]); return o
    for _ in range(k): o=mn(o)
    for _ in range(k): o=-mn(-o)
    return H-o
REG=json.load(open(f"{W}/regions.json")); R=REG["shin_R_sym"]; c0,n,u,v=[np.array(R[k]) for k in ("c","n","u","v")]
au=np.arange(-3.595,3.6,G); av=np.arange(-6.195,4.2,G); AU,AV=np.meshgrid(au,av,indexing="ij")
CACHE=f"{W}/cache_shinRsymH_{os.path.basename(SRC)}.npy"
if os.path.exists(CACHE): h=np.load(CACHE)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); L=bpy.context.selected_objects[0]
    b=bmesh.new(); b.from_mesh(L.data); bv=BVHTree.FromBMesh(b); h=np.full(AU.shape,np.nan)
    for i,a in enumerate(au):
        for j,bb in enumerate(av):
            loc,nor,fi,d=bv.ray_cast(Vector(c0+u*a+v*bb+n*4.0),Vector(-n))
            if loc is not None: h[i,j]=4.0-d
    np.save(CACHE,h)
# plate surface (flat along the shin, curved across it), rivets and the ankle arch found against it
def basis(A,B): return np.stack([A**i*B**j for i in range(5) for j in range(2)],-1)
th=tophat_small(h,18); riv=(th>0.03)
plate=(AV>-1.5)&(AV<1.05)&(np.abs(AU-UC)<2.7)&~np.isnan(h)&~dil(riv,6)
cf,*_=np.linalg.lstsq(basis(AU[plate],AV[plate]),h[plate],rcond=None); fit=basis(AU,AV)@cf
print("PLACE plate fit rms",np.sqrt(np.mean((h-fit)[plate]**2)).round(4))
arch=(np.nan_to_num(h-fit)>0.14)&(AV<-1.3)&~np.isnan(h)&~dil(riv&(np.nan_to_num(h-fit)<0.30),4); arch=dil(~dil(~arch,22),22)        # opened: rivets dropped
for i in range(arch.shape[0]):                                                               # everything below the arch's top edge
    js=np.where(arch[i])[0]
    if len(js): arch[i,:js.max()+1]=True
# crest axes: tilted about the finial tip so the spine runs from the knee toward the toe
t=np.radians(TILT); P=(AU-UC)*np.cos(t)-(AV-APEX_L)*np.sin(t); Q=(AU-UC)*np.sin(t)+(AV-APEX_L)*np.cos(t)
QC=-(337.0-VC_M)*SV                                    # bottom of the leaf cluster
pb=np.round(P/0.02).astype(int); qa={}
for k in np.unique(pb[arch]): qa[k]=Q[arch&(pb==k)].max()
ks=np.array(sorted(k for k in qa if abs(k*0.02)<2.2)); qv=np.array([qa[k] for k in ks]); pcf=np.polyfit(ks*0.02,qv,3)
QA=np.polyval(pcf,np.clip(P,-2.2,2.2)); print("PLACE arch top along the crest axis at p=-1.5,-0.75,0,0.75,1.5:",np.polyval(pcf,[-1.5,-0.75,0,0.75,1.5]).round(2),"rms",np.sqrt(np.mean((np.polyval(pcf,ks*0.02)-qv)**2)).round(3))
# the crest relief is the symmetric one (scripts/legs_crest_symmetric.py): its centre ridge is u = 0 and sits on the leg's centre line
cr=np.load(f"{W}/crest_relief_sym.npz"); rel=cr["rel"]; Fm=cr["F"]; mu=cr["au"]; mv=cr["av"]; UCM=0.0
HWM=np.abs(mu[Fm.any(1)]).max()
um=P/SU
# below the leaf cluster the crest is stretched by one factor for every column, just far enough to reach the
# arch at its lowest point under the crest: the crest stays straight and symmetric and simply tucks under the arch
PR=(-HWM*SU,HWM*SU); P0=0.0
if BASE=='tuck': LREACH=QC-np.polyval(pcf,np.linspace(PR[0],PR[1],50)).min()+0.05; CHEV=None
else:
    QTIP=np.polyval(pcf,P0)+0.15; LREACH=QC-QTIP; CHEV=Q>QTIP+0.9*np.abs(P-P0)       # pointed base: spine ends in a tip just above the arch
print("PLACE lower crest length",round(LREACH,2),"mm (stretch x%.2f)"%(LREACH/((VC_M-VCUT)*SV)))
vm=np.where(Q>=QC,VC_M+(Q-QC)/SV,VC_M+(Q-QC)*(VC_M-VCUT)/LREACH)
fi=(um-mu[0]); fj=(vm-mv[0]); inside=(fi>=0)&(fi<len(mu)-1)&(fj>=0)&(fj<len(mv)-1)
i0=np.clip(np.floor(fi).astype(int),0,len(mu)-2); j0=np.clip(np.floor(fj).astype(int),0,len(mv)-2); a=np.clip(fi-i0,0,1); bq=np.clip(fj-j0,0,1)
bil=lambda A:(A[i0,j0]*(1-a)*(1-bq)+A[i0+1,j0]*a*(1-bq)+A[i0,j0+1]*(1-a)*bq+A[i0+1,j0+1]*a*bq)
relL=np.where(inside,bil(rel),0.0)*SH; FL=inside&(bil(Fm.astype(float))>0.5)&dil(~arch,3)&~np.isnan(h)
FL=(FL&CHEV) if CHEV is not None else FL|(dil(FL,4)&dil(arch,1)&~arch&inside)            # no sliver between the flames and the arch
# library rivets touched by the crest are removed with it
rl=dil(riv&~arch,2)&(AV<1.25); kill=np.zeros_like(rl); seen=np.zeros_like(rl)
for s0 in zip(*np.where(rl&dil(FL,5))):
    if seen[s0]: continue
    c=comp_from(rl,s0); seen|=c
    if c.sum()*G*G<0.7: kill|=c
Z=FL|dil(kill,10)&~arch
res=np.nan_to_num(h-fit); res=np.where(arch,0.0,res)
base=fit+lap(res,~Z|arch|np.isnan(h),it=600)
hNew=np.where(Z,base+np.where(FL,relL,0.0),np.nan)
print(f"PLACE crest footprint {FL.sum()*G*G:.2f} mm2, rivets removed {kill.sum()*G*G:.2f} mm2, relief max {relL[FL].max():.2f} mm, crest spans u {AU[FL].min():.2f}..{AU[FL].max():.2f} v {AV[FL].min():.2f}..{AV[FL].max():.2f}")
np.savez_compressed(f"{W}/plan_crest{TAG}_R.npz",c0=c0,u=u,v=v,n=n,au=au,av=av,h=h,hNew=hNew,Z=Z)
hv=np.where(Z,hNew,h); s1=shade(h,G); s2=shade(hv,G)
bpy.ops.wm.read_factory_settings(use_empty=True)
im1=np.dstack([s1]*3); im1[arch]=im1[arch]*0.6+np.array([0.4,0,0]); im1[dil(riv,1)&~arch]=im1[dil(riv,1)&~arch]*0.6+np.array([0,0,0.4])
save(np.concatenate([im1,np.dstack([s2]*3)],0),f"preview_crest{TAG}_R")
