import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Meshy crest relief: generous outline -> plate fit + membrane base -> threshold -> tight footprint -> relief"""
import bpy, numpy as np
from collections import deque
ROOT=_ROOT; S=_ROOT+"/exports/work/scratch"; W=f"{ROOT}/exports/work/legs"
def save(img,name):
    im=bpy.data.images.new(name,img.shape[0],img.shape[1]); im.pixels.foreach_set(np.dstack([img[...,0].T,img[...,1].T,img[...,2].T,np.ones(img.shape[:2]).T]).ravel().astype(np.float32)); im.filepath_raw=f"{S}/{name}.png"; im.file_format='PNG'; im.save()
def shade(h,g):
    H=np.nan_to_num(h,nan=np.nanmin(h)); gx,gy=np.gradient(H,g); nz=1/np.sqrt(1+gx*gx+gy*gy); L=np.array([-0.5,0.5,0.7]); L/=np.linalg.norm(L)
    s=np.clip((-gx*L[0]-gy*L[1]+L[2])*nz,0,1); return np.where(np.isnan(h),0,0.15+0.85*s)
def dil(m,k):
    for _ in range(k):
        o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; m=o
    return m
def lap(D,known,it=400):
    D=np.where(known,D,0.0); n0,n1=D.shape
    if min(n0,n1)>=24 and (~known).sum()>64:
        f=4; m0,m1=-(-n0//f),-(-n1//f); Dp=np.zeros((m0*f,m1*f)); Kp=np.zeros((m0*f,m1*f)); Dp[:n0,:n1]=D*known; Kp[:n0,:n1]=known
        ks=Kp.reshape(m0,f,m1,f).sum((1,3)); ds=Dp.reshape(m0,f,m1,f).sum((1,3)); kc=ks>0; Cc=lap(np.where(kc,ds/np.maximum(ks,1),0),kc,it); C=np.repeat(np.repeat(Cc,f,0),f,1)[:n0,:n1]
    else: C=np.full(D.shape,D[known].mean() if known.any() else 0.0)
    C=np.where(known,D,C)
    for _ in range(it):
        Cn=C.copy(); Cn[1:-1,1:-1]=0.25*(C[2:,1:-1]+C[:-2,1:-1]+C[1:-1,2:]+C[1:-1,:-2]); C=np.where(known,D,Cn)
    return C
def poly_mask(pts,AU,AV):
    m=np.zeros(AU.shape,bool); p=np.array(pts,float); x,y=AU,AV
    for k in range(len(p)):
        x0,y0=p[k]; x1,y1=p[(k+1)%len(p)]
        c=((y0<=y)&(y<y1))|((y1<=y)&(y<y0))
        with np.errstate(divide='ignore',invalid='ignore'): xi=x0+(y-y0)*(x1-x0)/(y1-y0)
        m^=c&(x<xi)
    return m
def comp_from(m,seed):
    out=np.zeros_like(m); q=deque([seed]); out[seed]=True
    while q:
        i,j=q.popleft()
        for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
            a,b=i+di,j+dj
            if 0<=a<m.shape[0] and 0<=b<m.shape[1] and m[a,b] and not out[a,b]: out[a,b]=True; q.append((a,b))
    return out
d=np.load(f"{W}/meshy_R_plate.npz"); h=d["h"]; au=d["au"]; av=d["av"]; AU,AV=np.meshgrid(au,av,indexing="ij")
px=lambda x,row:(x-380,459-row)
VCUT=-243                                   # flames end here (top of the ankle arch)
trace=[(380,105),(455,190),(478,240),(497,255),(500,315),(482,370),(450,410),(448,440),(455,490),(505,520),(525,575),(505,620),(500,702),(260,702),(262,672),(215,668),(190,615),(180,570),(225,515),(275,500),(280,440),(282,410),(248,385),(225,340),(222,285),(240,240),(285,235),(300,190)]
Pg=poly_mask([px(*t) for t in trace],AU,AV)&~np.isnan(h)
# plate fit from the bare plate either side
side=(AV>-235)&(AV<200)&(np.abs(AU)<275)&~dil(Pg,10)&~np.isnan(h)
def basis(a,b):
    a=a/300; b=b/300; return np.stack([a**i*b**j for i in range(5) for j in range(3)],-1)
w=side.copy()
for it in range(25):
    cf,*_=np.linalg.lstsq(basis(AU[w],AV[w]),h[w],rcond=None); fit=basis(AU,AV)@cf; r=h-fit; w=side&(r<3.5)&(r>-10)
print("CR4 plate fit rms",np.sqrt(np.mean(r[w]**2)).round(2),"used",w.sum(),"of",side.sum())
for vv in (150,50,-50,-150,-200,-235):
    j=int(vv-av[0]); print(f"CR4 v {vv:5d} res:"," ".join(f"{(h-fit)[int(uu-au[0]),j]:4.0f}" for uu in range(-260,261,20)))
res=np.nan_to_num(h-fit)
def base_for(F):
    known=~F; R=res.copy()
    low=(AV<=VCUT+2)                         # along the arch the plate is taken to carry on underneath
    R=np.where(low,0.0,R); R=np.where(AV<150,np.clip(R,-4,4),R)
    return fit+lap(R,known|low)
b1=base_for(Pg); rel1=np.where(Pg,h-b1,0)
F=comp_from((rel1>5)&Pg&(AV>VCUT),(int(0-au[0]),int(150-av[0])))
F=dil(F,5)&(AV>VCUT-1)&~np.isnan(h)
b2=base_for(F); rel=np.where(F,np.maximum(h-b2,0),0)
print("CR4 footprint area",F.sum(),"units2; relief max",rel.max().round(1),"p50",np.percentile(rel[F],50).round(1),"p90",np.percentile(rel[F],90).round(1),"u range",AU[F].min(),AU[F].max(),"v range",AV[F].min(),AV[F].max())
np.savez_compressed(f"{W}/crest_relief.npz",rel=rel,F=F,au=au,av=av)
s=shade(h,1.0); img=np.dstack([s,s,s]); e=dil(F,2)&~F; img[e]=(1,0.1,0.1); e2=dil(Pg,1)&~Pg; img[e2]=(0.1,0.4,1)
s2=shade(np.where(np.isnan(h),np.nan,fit+np.where(F,0,0)+rel),1.0); img2=np.dstack([s2,s2,s2])
save(np.concatenate([img,img2],0),"crest4")
