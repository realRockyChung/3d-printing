import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Make the Meshy toe-cap detail exactly symmetric: find the toe's own centre axis in the Meshy toe view, straighten to it,
mirror one half.  Writes exports/work/legs/toe_detail_sym.npz (au = 0 on the centre ridge) + preview_toe_sym.png.  usage: -- [left|right|mean]"""
import bpy, sys, numpy as np
from collections import deque
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"
exec(open(f"{ROOT}/scripts/legs_crest_extract.py").read().split("d=np.load")[0].split("W=f\"{ROOT}/exports/work/legs\"")[1]); S=W
def gauss(a,sig):
    r=int(3*sig); k=np.exp(-0.5*(np.arange(-r,r+1)/sig)**2); k/=k.sum()
    a=np.apply_along_axis(lambda x:np.convolve(np.pad(x,r,mode='edge'),k,'valid'),0,a); return np.apply_along_axis(lambda x:np.convolve(np.pad(x,r,mode='edge'),k,'valid'),1,a)
d=np.load(f"{W}/meshy_views/hm_mtoe.npz"); hm=d["h"]; mu=d["au"]; mv=d["av"]; print("TOES view",hm.shape,"mu",mu[0],mu[-1],"mv",mv[0],mv[-1])
Hf=np.where(np.isnan(hm),np.nanmedian(hm),hm); hp=Hf-gauss(Hf,28.0); hp=np.where(dil(np.isnan(hm),20),0,hp)
def samp(A,x,y):
    fi=x-mu[0]; fj=y-mv[0]; ins=(fi>=0)&(fi<len(mu)-1)&(fj>=0)&(fj<len(mv)-1)
    i0=np.clip(np.floor(fi).astype(int),0,len(mu)-2); j0=np.clip(np.floor(fj).astype(int),0,len(mv)-2); a=np.clip(fi-i0,0,1); b=np.clip(fj-j0,0,1)
    return np.where(ins,A[i0,j0]*(1-a)*(1-b)+A[i0+1,j0]*a*(1-b)+A[i0,j0+1]*(1-a)*b+A[i0+1,j0+1]*a*b,0.0)
C=np.array([-50.0,-80.0]); xs,ys=np.meshgrid(np.arange(-230,231,4.0),np.arange(-230,231,4.0),indexing="ij"); disc=xs**2+ys**2<230**2
X0=C[0]+xs[disc]; Y0=C[1]+ys[disc]; A0=samp(hp,X0,Y0); best=None
for th in np.arange(-30,30.1,1.0):
    t=np.radians(th); p=np.array([np.cos(t),-np.sin(t)])
    for off in np.arange(-80,80.1,2.0):
        dd=(X0-C[0])*p[0]+(Y0-C[1])*p[1]-off; e=np.abs(A0-samp(hp,X0-2*dd*p[0],Y0-2*dd*p[1])).mean()
        if best is None or e<best[0]: best=(e,th,off)
e,th,off=best; print("TOES centre axis: angle %.1f deg, offset %.1f units, mirror error %.2f (no-symmetry level %.2f)"%(th,off,e,np.abs(A0).mean()))
t=np.radians(th); p=np.array([np.cos(t),-np.sin(t)]); a=np.array([np.sin(t),np.cos(t)])
au=np.arange(-320,321.0); av=np.arange(-420,341.0); XU,YV=np.meshgrid(au,av,indexing="ij")
st=samp(hp,C[0]+(off+XU)*p[0]+YV*a[0],C[1]+(off+XU)*p[1]+YV*a[1])
side=sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "mean"
L=st[:321]; R=st[320:][::-1]; half={"left":L,"right":R,"mean":(L+R)/2}[side]; sym=np.concatenate([half,half[:-1][::-1]],0)
np.savez_compressed(f"{W}/toe_detail_sym.npz",det=sym,au=au,av=av)
print("TOES side",side,"detail range",np.percentile(sym,[1,99]).round(1),"left/right difference",np.abs(L-R).mean().round(2))
def relief(A): return shade(gauss(np.cumsum(A*0,0),1)+A,1.0)
o=np.dstack([shade(st,1.0)]*3); o[320,::2]=(1,0,0); outs=[o]
for k in ("left","right","mean"):
    hf={"left":L,"right":R,"mean":(L+R)/2}[k]; outs.append(np.dstack([shade(np.concatenate([hf,hf[:-1][::-1]],0),1.0)]*3))
bpy.ops.wm.read_factory_settings(use_empty=True); save(np.concatenate(outs,0),"preview_toe_sym")
