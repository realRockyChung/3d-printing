import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Lay the symmetric Meshy toe-cap detail on the library right toe cap, centred on the foot's own centre line.
Frame: regions.json["toe_R_sym"] (scripts/legs_toe_frame.py).  Detail: toe_detail_sym.npz (scripts/legs_toe_symmetric.py).
Writes exports/work/legs/plan_toe_R.npz + preview_toe_R.png.   usage: -- <legs_world.stl>"""
import bpy, bmesh, json, sys, os, numpy as np
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"; G=0.01
SRC=sys.argv[sys.argv.index("--")+1]
exec(open(f"{ROOT}/scripts/legs_crest_extract.py").read().split("d=np.load")[0].split("W=f\"{ROOT}/exports/work/legs\"")[1]); S=W
R=json.load(open(f"{W}/regions.json"))["toe_R_sym"]; c0,n,u,v=[np.array(R[k]) for k in ("c","n","u","v")]
au=np.arange(-3.595,3.6,G); av=np.arange(-3.895,3.1,G); AU,AV=np.meshgrid(au,av,indexing="ij")   # half-step offset: no grid line lies on the foot centre plane, where the library mesh has its own edges
CACHE=f"{W}/cache_toeRsymH_{os.path.basename(SRC)}.npy"
if os.path.exists(CACHE): h=np.load(CACHE)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); L=bpy.context.selected_objects[0]
    b=bmesh.new(); b.from_mesh(L.data); bv=BVHTree.FromBMesh(b); h=np.full(AU.shape,np.nan)
    for i,a in enumerate(au):
        for j,bb in enumerate(av):
            loc,nor,fi,d=bv.ray_cast(Vector(c0+u*a+v*bb+n*6.0),Vector(-n))
            if loc is not None: h[i,j]=6.0-d
    np.save(CACHE,h)
# the toe dome: smooth surface reached from its middle without crossing a step (arch above, silhouette, rivets)
SLOPE=2.2                                   # the ornament stays on the part of the dome flatter than this (steeper walls cut badly)
H=np.nan_to_num(h,nan=-99.0); ok=np.zeros(h.shape,bool); i0=int((0.6-au[0])/G); j0=int((-1.0-av[0])/G); ok[i0,j0]=True; q=deque([(i0,j0)])
while q:
    i,j=q.popleft()
    for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
        a,b=i+di,j+dj
        if 0<=a<h.shape[0] and 0<=b<h.shape[1] and not ok[a,b] and abs(H[a,b]-H[i,j])<SLOPE*G: ok[a,b]=True; q.append((a,b))
ok=~dil(~ok,3); ok=dil(ok,3)
# the cap ends where the ankle arch overhangs it: first step up in every column, fitted with a symmetric curve
jm=int((-1.0-av[0])/G); us=[]; vt=[]
for i in range(0,len(au),4):
    col=H[i]; js=np.where((col[jm+2:]-col[jm:-2]>0.04))[0]
    if len(js) and abs(au[i])<2.6: us.append(au[i]); vt.append(av[jm+js[0]])
us=np.array(us); vt=np.array(vt); Af=np.stack([np.ones_like(us),us**2,us**4],-1); wk=np.ones(len(us),bool)
for it in range(6):
    cf,*_=np.linalg.lstsq(Af[wk],vt[wk],rcond=None); r=vt-Af@cf; wk=np.abs(r)<max(0.08,1.5*np.std(r[wk]))
VTOP=cf[0]+cf[1]*AU**2+cf[2]*AU**4; print("TOEP cap top edge under the arch at u=0,1,2:",(cf[0]+cf[1]*np.array([0,1,4.0])+cf[2]*np.array([0,1,16.0])).round(2),"rms",np.sqrt(np.mean(r[wk]**2)).round(3))
ok&=AV<VTOP-0.12
cols=np.where(ok.any(1))[0]; rows=np.where(ok.any(0))[0]; jc=np.where(ok[int((0-au[0])/G)])[0]
LW=(au[cols[-1]]-au[cols[0]])/2; LT=av[jc[0]]; LB=av[jc[-1]]
jz=int((0.0-av[0])/G); cz=np.where(ok[:,jz])[0]; print(f"TOEP usable dome at v=0: u {au[cz[0]]:.2f}..{au[cz[-1]]:.2f}; at v=-1.5: u {au[np.where(ok[:,jz-150])[0][0]]:.2f}..{au[np.where(ok[:,jz-150])[0][-1]]:.2f}")
print(f"TOEP library toe cap: u {au[cols[0]]:.2f}..{au[cols[-1]]:.2f} (centre {(au[cols[0]]+au[cols[-1]])/2:.2f}), tip v {LT:.2f}, top v {LB:.2f}")
d=np.load(f"{W}/toe_detail_sym.npz"); det=d["det"]; mu=d["au"]; mv=d["av"]; nz=np.abs(det)>1e-6
ic=int(-mu[0]); jn=np.where(nz[ic-3:ic+4].any(0))[0]; MT=mv[jn[0]]-20
# Meshy cap half width: widest run of detail across the cap body (below its band)
jb=(mv>MT+60)&(mv<MT+260); MW=np.abs(mu[nz[:,jb].any(1)]).max()+20
SC=0.0122; SH=0.0085; VT=LT+0.12        # ornament sits just inside the cap edge
print(f"TOEP Meshy toe cap: tip y {MT:.0f}, half width {MW:.0f} units -> scale {SC:.4f} mm/unit, height scale {SH:.4f}")
um=AU/SC; vm=MT+(AV-VT)/SC
fi=um-mu[0]; fj=vm-mv[0]; ins=(fi>=0)&(fi<len(mu)-1)&(fj>=0)&(fj<len(mv)-1)
a0=np.clip(np.floor(fi).astype(int),0,len(mu)-2); b0=np.clip(np.floor(fj).astype(int),0,len(mv)-2); a=np.clip(fi-a0,0,1); b=np.clip(fj-b0,0,1)
bil=lambda A:np.where(ins,A[a0,b0]*(1-a)*(1-b)+A[a0+1,b0]*a*(1-b)+A[a0,b0+1]*(1-a)*b+A[a0+1,b0+1]*a*b,0.0)
D=bil(det); Mv=(bil(nz.astype(float))>0.99)&(vm<MT+392)          # nothing from above the Meshy toe band (that is its ankle arch)
# symmetric working region: the dome and its mirror image both inside the cap and inside the Meshy detail
Pt=ok&ok[::-1]&Mv&Mv[::-1] if abs(au[0]+au[-1])<2*G else ok&Mv
dist=np.zeros(Pt.shape); m=Pt.copy()
for k in range(1,31): m=~dil(~m,1); dist+=m
wgt=np.clip((dist-4)/22.0,0,1); wgt=wgt*wgt*(3-2*wgt)
add=D*SH*wgt; add=(add+add[::-1])/2 if abs(au[0]+au[-1])<2*G else add
hN=np.nan_to_num(h)+add; Z=Pt&(wgt>0.02)
print(f"TOEP area {Z.sum()*G*G:.2f} mm2, detail added {np.percentile(add[Z],[1,99]).round(3)} mm, region centre u {AU[Z].mean():.3f}, left/right mismatch {np.abs(add-add[::-1]).max():.4f} mm")
np.savez_compressed(f"{W}/plan_toe_R.npz",c0=c0,u=u,v=v,n=n,au=au,av=av,h=h,hNew=np.where(Z,hN,np.nan),Z=Z)
s1=shade(h,G); s2=shade(np.where(Z,hN,h),G); im1=np.dstack([s1]*3); e=dil(Pt,1)&~Pt; im1[e]=im1[e]*0.4+np.array([0.6,0,0]); im1[int((0-au[0])/G),::3]=(0,0,1)
bpy.ops.wm.read_factory_settings(use_empty=True); save(np.concatenate([im1,np.dstack([s2]*3)],0),"preview_toe_R")
