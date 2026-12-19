import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Make the Meshy crest relief exactly symmetric: straighten it along its own centre ridge, then mirror the fuller half.
Reads exports/work/legs/crest_relief.npz, writes crest_relief_sym.npz (au = 0 on the centre ridge) + preview_crest_sym.png."""
import bpy, sys, numpy as np
from collections import deque
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"
exec(open(f"{ROOT}/scripts/legs_crest_extract.py").read().split("d=np.load")[0].split("W=f\"{ROOT}/exports/work/legs\"")[1])   # helpers: save, shade
S=W
cr=np.load(f"{W}/crest_relief.npz"); rel=cr["rel"].astype(float); F=cr["F"]; mu=cr["au"]; mv=cr["av"]
rel=np.where(F,rel,0.0); rows=np.where(F.any(0))[0]
# centre ridge: centroid of the tall central part of every row, smoothed to a cubic in v
c=np.full(len(mv),-12.0)
for it in range(4):
    cen=[]; vs=[]
    for j in rows:
        r=rel[:,j]; w=np.where((np.abs(mu-c[j])<55)&(r>0.45*r.max()),r,0.0)
        if w.sum()>0: cen.append((w*mu).sum()/w.sum()); vs.append(mv[j])
    pf=np.polyfit(vs,cen,3); c=np.polyval(pf,mv)
print("SYMC centre ridge at v=337,250,150,50,-50,-150,-243:",np.polyval(pf,[337,250,150,50,-50,-150,-243]).round(1),"rms",np.sqrt(np.mean((np.polyval(pf,vs)-np.array(cen))**2)).round(1))
HW=200; au2=np.arange(-HW,HW+1.0)
def row_at(A,j,x):                                   # sample row j of A at Meshy u = x (linear)
    f=x-mu[0]; i0=np.clip(np.floor(f).astype(int),0,len(mu)-2); a=np.clip(f-i0,0,1); return A[i0,j]*(1-a)+A[i0+1,j]*a
st=np.zeros((len(au2),len(mv))); Fs=np.zeros((len(au2),len(mv)))
for j in rows: st[:,j]=row_at(rel,j,c[j]+au2); Fs[:,j]=row_at(F.astype(float),j,c[j]+au2)
side=sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "left"
half=st[:HW+1] if side=="left" else st[HW:][::-1]; hF=Fs[:HW+1] if side=="left" else Fs[HW:][::-1]
sym=np.concatenate([half,half[:-1][::-1]],0); Fsym=np.concatenate([hF,hF[:-1][::-1]],0)>0.5
print("SYMC side",side,"footprint",int(Fsym.sum()),"units2, half width",np.abs(au2[Fsym.any(1)]).max(),"relief max",sym.max().round(1),"asymmetry removed (mean |orig - sym|)",np.abs(st-sym)[Fsym].mean().round(2))
np.savez_compressed(f"{W}/crest_relief_sym.npz",rel=sym,F=Fsym,au=au2,av=mv)
j0,j1=rows[0]-10,rows[-1]+10; i0=np.argmin(np.abs(mu-(-200))); A=shade(rel[i0:i0+401,j0:j1],1.0); B=shade(sym[:,j0:j1],1.0)
A=np.dstack([A]*3); B=np.dstack([B]*3)
for j in range(j0,j1):
    k=int(round(c[j]-mu[i0]))
    if 0<=k<401 and j%6<3: A[k,j-j0]=(1,0,0)
save(np.concatenate([A,B],0),"preview_crest_sym")
