import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Plan the ankle scroll (volute) and toe-cap ornament for the library right leg from the Meshy legs.
volute: positive relief above the Meshy shin plate, set on the library's outer shin face beside the arch.
toe:    fine detail (high-pass) of the Meshy toe cap added to the library toe dome.
Height maps only: writes exports/work/legs/plan_{volute,toe}_R.npz and previews.  usage: -- <legs_world.stl> [volute|toe]"""
import bpy, bmesh, json, sys, os, numpy as np
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"; G=0.01
args=sys.argv[sys.argv.index("--")+1:]; SRC=args[0]; ONLY=args[1:] or ["volute","toe"]
exec(open(f"{ROOT}/scripts/legs_crest_extract.py").read().split("d=np.load")[0].split("W=f\"{ROOT}/exports/work/legs\"")[1]); S=W
def gauss(a,sig):
    r=int(3*sig); k=np.exp(-0.5*(np.arange(-r,r+1)/sig)**2); k/=k.sum()
    a=np.apply_along_axis(lambda x:np.convolve(np.pad(x,r,mode='edge'),k,'valid'),0,a); return np.apply_along_axis(lambda x:np.convolve(np.pad(x,r,mode='edge'),k,'valid'),1,a)
def sample(tag,c0,n,u,au,av):
    cache=f"{W}/cache_{tag}_{os.path.basename(SRC)}.npy"
    if os.path.exists(cache): return np.load(cache)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); L=bpy.context.selected_objects[0]
    b=bmesh.new(); b.from_mesh(L.data); bv=BVHTree.FromBMesh(b); v=np.cross(n,u); h=np.full((len(au),len(av)),np.nan)
    for i,a in enumerate(au):
        for j,bb in enumerate(av):
            loc,nor,fi,d=bv.ray_cast(Vector(c0+u*a+v*bb+n*6.0),Vector(-n))
            if loc is not None: h[i,j]=6.0-d
    np.save(cache,h); return h
def to_meshy(AU,AV,cl,cm,s,rot):
    t=np.radians(rot); dx=(AU-cl[0])/s; dy=(AV-cl[1])/s
    return cm[0]+dx*np.cos(t)+dy*np.sin(t), cm[1]-dx*np.sin(t)+dy*np.cos(t)
def bilin(A,mu,mv,um,vm):
    fi=um-mu[0]; fj=vm-mv[0]; ins=(fi>=0)&(fi<len(mu)-1)&(fj>=0)&(fj<len(mv)-1)
    i0=np.clip(np.floor(fi).astype(int),0,len(mu)-2); j0=np.clip(np.floor(fj).astype(int),0,len(mv)-2); a=np.clip(fi-i0,0,1); b=np.clip(fj-j0,0,1)
    return np.where(ins,A[i0,j0]*(1-a)*(1-b)+A[i0+1,j0]*a*(1-b)+A[i0,j0+1]*(1-a)*b+A[i0+1,j0+1]*a*b,0.0),ins
def tophat_small(h,k):
    H=np.nan_to_num(h,nan=np.nanmin(h)); o=H.copy()
    def mn(a):
        o=a.copy(); o[1:]=np.minimum(o[1:],a[:-1]); o[:-1]=np.minimum(o[:-1],a[1:]); a=o.copy(); o[:,1:]=np.minimum(o[:,1:],a[:,:-1]); o[:,:-1]=np.minimum(o[:,:-1],a[:,1:]); return o
    for _ in range(k): o=mn(o)
    for _ in range(k): o=-mn(-o)
    return H-o
def finish(name,c0,n,u,au,av,h,hNew,Z,extra=None):
    v=np.cross(n,u); np.savez_compressed(f"{W}/plan_{name}_R.npz",c0=c0,u=u,v=v,n=n,au=au,av=av,h=h,hNew=np.where(Z,hNew,np.nan),Z=Z)
    s1=shade(h,G); s2=shade(np.where(Z,hNew,h),G); im1=np.dstack([s1]*3)
    if extra is not None: im1[extra]=im1[extra]*0.6+np.array([0.4,0,0])
    bpy.ops.wm.read_factory_settings(use_empty=True); save(np.concatenate([im1,np.dstack([s2]*3)],0),f"preview_{name}_R")
if "volute" in ONLY:
    d=np.load(f"{W}/meshy_views/hm_mvol.npz"); hm=d["h"]; mu=d["au"]; mv=d["av"]; MU,MV=np.meshgrid(mu,mv,indexing="ij"); px=lambda x,r:(x-300,340-r)
    Pg=poly_mask([px(*t) for t in [(118,215),(150,178),(200,163),(270,168),(322,196),(350,235),(352,285),(338,330),(312,368),(250,383),(190,384),(158,350),(128,300),(112,255)]],MU,MV)&~np.isnan(hm)
    plate=(((MU>-285)&(MU<-60)&(MV>195)&(MV<285))|((MU>-285)&(MU<-205)&(MV>-30)&(MV<195)))&~np.isnan(hm)
    A=lambda a,b:np.stack([np.ones_like(a),a,b,a*a,a*b,b*b],-1); cf,*_=np.linalg.lstsq(A(MU[plate],MV[plate]),hm[plate],rcond=None); fitm=A(MU,MV)@cf
    print("VOL meshy plate fit rms",np.sqrt(np.mean((hm-fitm)[plate]**2)).round(2))
    relm=np.where(Pg,np.maximum(np.nan_to_num(hm-fitm),0),0); Fm=comp_from((relm>4)&Pg,(int(-25-mu[0]),int(95-mv[0])))
    print("VOL meshy relief max",relm[Fm].max().round(1),"median",np.median(relm[Fm]).round(1),"area",Fm.sum())
    c0=np.array([9,-6.7,-10.5]); n=np.array([0,-1.0,0]); u=np.array([1.0,0,0]); au=np.arange(-5.6,-0.9,G); av=np.arange(-2.6,2.2,G); AU,AV=np.meshgrid(au,av,indexing="ij")
    h=sample("volR",c0,n,u,au,av)
    CL=(-2.12,-0.30); SC=0.0085; SH=0.0042; ROT=0.0
    um,vm=to_meshy(AU,AV,CL,(-25,95),SC,ROT); rel,ins=bilin(relm,mu,mv,um,vm); Ff,_=bilin(Fm.astype(float),mu,mv,um,vm); FL=ins&(Ff>0.5)&~np.isnan(h)
    th=tophat_small(h,18); riv=dil(th>0.03,2); kill=np.zeros_like(riv); seen=np.zeros_like(riv)
    for s0 in zip(*np.where(riv&dil(FL,5))):
        if seen[s0]: continue
        c=comp_from(riv,s0); seen|=c
        if c.sum()*G*G<0.7: kill|=c
    Zb=FL|dil(kill,10)
    pl=dil(Zb,60)&~dil(Zb,6)&~np.isnan(h)&~dil(th>0.03,6); B=lambda a,b:np.stack([np.ones_like(a),a,b,a*a,a*b,b*b],-1)
    w=pl.copy()
    for it in range(10):
        cf,*_=np.linalg.lstsq(B(AU[w],AV[w]),h[w],rcond=None); fit=B(AU,AV)@cf; r=h-fit; w=pl&(np.abs(np.nan_to_num(r,nan=9))<0.05)
    print("VOL library plate fit rms",np.sqrt(np.mean(r[w]**2)).round(4),"used",w.sum(),"of",pl.sum())
    Zk=dil(kill,12)&~np.isnan(h); base=fit+lap(np.nan_to_num(h-fit),~(Zk|FL)|np.isnan(h),it=400)
    hN=base+np.where(FL,rel*SH,0.0); Z=(FL&(hN>np.nan_to_num(h)+0.01))|Zk
    Z&=~np.isnan(h); print(f"VOL scroll footprint {FL.sum()*G*G:.2f} mm2, placed {Z.sum()*G*G:.2f} mm2, rivets removed {kill.sum()*G*G:.2f} mm2, height max {(rel*SH)[FL].max():.2f} mm")
    finish("volute",c0,n,u,au,av,h,hN,Z)
if "toe" in ONLY:
    d=np.load(f"{W}/meshy_views/hm_mtoe.npz"); hm=d["h"]; mu=d["au"]; mv=d["av"]
    Hf=np.where(np.isnan(hm),np.nanmedian(hm),hm); hp=Hf-gauss(Hf,28.0); hp=np.where(dil(np.isnan(hm),20),0,hp)
    print("TOE meshy detail range",np.percentile(hp,[1,50,99]).round(1))
    c0=np.array([11.5,-6.7,-11.5]); n=np.array([0.6,0,0.8]); u=np.array([0,1.0,0]); au=np.arange(-5.4,1.4,G); av=np.arange(-4.2,2.6,G); AU,AV=np.meshgrid(au,av,indexing="ij")
    h=sample("toeR",c0,n,u,au,av); px=lambda x,r:(-5+0.02*x,6-0.02*r)
    Pt=poly_mask([px(*t) for t in [(15,300),(40,238),(100,212),(150,207),(215,228),(268,265),(283,300),(283,400),(250,438),(190,462),(100,472),(32,440),(12,380)]],AU,AV)&~np.isnan(h)
    dist=np.zeros(Pt.shape); m=Pt.copy()
    for k in range(1,31): m=~dil(~m,1); dist+=m
    wgt=np.clip(dist/25.0,0,1); wgt=wgt*wgt*(3-2*wgt)
    CL=(-2.0,-0.8); SC=0.0130; SH=0.0085; ROT=-10.7
    um,vm=to_meshy(AU,AV,CL,(-50,-80),SC,ROT); det,ins=bilin(hp,mu,mv,um,vm)
    hN=np.nan_to_num(h)+det*SH*wgt; Z=Pt&ins&(wgt>0.02)
    print(f"TOE area {Z.sum()*G*G:.2f} mm2, detail added {np.percentile((det*SH*wgt)[Z],[1,99]).round(3)} mm")
    finish("toe",c0,n,u,au,av,h,hN,Z,extra=(dil(Pt,1)&~Pt))
