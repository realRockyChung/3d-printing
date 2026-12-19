import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Legs_Pose1: replace the lightning bolt / X marks with the cloud-scroll designs
from the Meshy legs (knee pads + shin plates), by exact booleans (library triangles
kept elsewhere). Writes exports/work/legs/legs_greaves_{world,lib}.stl + diagnostics."""
import bpy, bmesh, sys, json, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from collections import deque
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB, cloud_motif as CM
PREVIEW='--preview' in sys.argv
NOORN='--no-ornament' in sys.argv      # bolt/mark removal only
OUT='legs_plain' if NOORN else 'legs_greaves'
# motif placement per panel (local u across the leg, v toward the hip/knee): kind, scale, rotation, offset
PLACE={'knee_R':('knee',1.75,0,(0.0,0.0)),'knee_L':('knee',1.75,0,(0.0,0.0)),'shin_R':('shin',1.65,0,(0.0,0.0)),'shin_L':('shin',1.65,0,(0.0,0.0))}
W_BAND=0.20
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"; G=0.01
REG=json.load(open(f"{W}/regions.json"))
def lap(D,known,it=600):
    """Membrane fill: coarse-to-fine so wide holes converge (no step at the rim)."""
    D=np.where(known,D,0.0); n0,n1=D.shape
    if min(n0,n1)>=24 and (~known).sum()>64:
        f=4; m0,m1=-(-n0//f),-(-n1//f)
        Dp=np.zeros((m0*f,m1*f)); Kp=np.zeros((m0*f,m1*f)); Dp[:n0,:n1]=D*known; Kp[:n0,:n1]=known
        ks=Kp.reshape(m0,f,m1,f).sum((1,3)); ds=Dp.reshape(m0,f,m1,f).sum((1,3))
        kc=ks>0; Dc=np.where(kc,ds/np.maximum(ks,1),0)
        Cc=lap(Dc,kc,it)
        C=np.repeat(np.repeat(Cc,f,0),f,1)[:n0,:n1]
    else: C=np.full(D.shape,D[known].mean() if known.any() else 0.0)
    C=np.where(known,D,C)
    for _ in range(it):
        Cn=C.copy(); Cn[1:-1,1:-1]=0.25*(C[2:,1:-1]+C[:-2,1:-1]+C[1:-1,2:]+C[1:-1,:-2]); C=np.where(known,D,Cn)
    return C
def ss_(t):
    t=np.clip(t,0,1); return t*t*(3-2*t)
def blur(a,k=3):
    for _ in range(k):
        a=(a+np.roll(a,1,0)+np.roll(a,-1,0)+np.roll(a,1,1)+np.roll(a,-1,1))/5
    return a
def dil(m,k=1):
    for _ in range(k):
        o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; m=o
    return m
def morph(H,rad,fn):
    out=H.copy(); R=int(rad/G)
    for di in range(-R,R+1,2):
        for dj in range(-R,R+1,2):
            if di*di+dj*dj<=R*R: out=fn(out,np.roll(np.roll(H,di,0),dj,1))
    return out
def ero(m,k=1):
    return ~dil(~m,k)
def tophat(h,rad):
    H0=np.nan_to_num(h,nan=np.nanmin(h)-1); return H0-morph(morph(H0,rad,np.minimum),rad,np.maximum)
def components(m):
    lab=np.zeros(m.shape,int); k=0; info=[]
    for s in zip(*np.where(m)):
        if lab[s]: continue
        k+=1; q=deque([s]); lab[s]=k; pts=[]
        while q:
            i,j=q.popleft(); pts.append((i,j))
            for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
                p=(i+di,j+dj)
                if 0<=p[0]<m.shape[0] and 0<=p[1]<m.shape[1] and m[p] and not lab[p]: lab[p]=k; q.append(p)
        P=np.array(pts); ext=np.ptp(P,0).max()*G; border=(P.min(0)<=2).any() or (P[:,0].max()>=m.shape[0]-3) or (P[:,1].max()>=m.shape[1]-3)
        info.append((k,len(pts)*G*G,ext,border))
    return lab,info
def hfield(bv,c0,u,v,n,au,av):
    h=np.full((len(au),len(av)),np.nan)
    for i,a in enumerate(au):
        for j,b in enumerate(av):
            loc,nor,fi,d=bv.ray_cast(Vector(c0+u*a+v*b+n*2.5),Vector(-n))
            if loc is not None: h[i,j]=2.5-d
    return h
def png(a,name):
    img=bpy.data.images.new(name,a.shape[0],a.shape[1]); v=np.clip(a,0,1)
    img.pixels.foreach_set(np.dstack([v[...,0].T,v[...,1].T,v[...,2].T,np.ones(v.shape[:2]).T]).ravel().astype(np.float32)); img.filepath_raw=f"{W}/{name}.png"; img.file_format='PNG'; img.save()
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
L=bpy.data.objects["Legs_Pose1"]; MW=L.matrix_world.copy()
for ob in list(bpy.data.objects):
    if ob is not L: bpy.data.objects.remove(ob,do_unlink=True)
L.data=L.data.copy(); L.data.transform(MW); L.matrix_world=Matrix.Identity(4)
print("legs in:",HB.stats(L))
plans=[]
lb=bmesh.new(); lb.from_mesh(L.data); bvL=BVHTree.FromBMesh(lb)
for name,R in REG.items():
    c0,n,u,v=[np.array(R[k]) for k in ("c","n","u","v")]; e=R["ext"]
    au=np.arange(e[0]-0.9,e[1]+0.9,G); av=np.arange(e[2]-1.1,e[3]+0.9,G)
    h=hfield(bvL,c0,u,v,n,au,av)
    AU,AV=np.meshgrid(au,av,indexing="ij")
    # library marks (lightning / X): proud, elongated, not touching the window edge, not rivets
    th=np.where(dil(np.isnan(h),60),0,tophat(h,0.5)); cand=th>0.06
    ce=ero(cand,3); lab,info=components(ce)
    marks=np.zeros_like(cand); E=np.zeros_like(cand)
    for k,area,ext,border in info:
        if border or area>3.0: E|=lab==k
        elif area>0.06 and ext>0.5: marks|=lab==k
    marks=dil(marks,3)&cand; E=dil(E,5)&cand
    if name=="shin_L":                                   # the bolt + slash touch the plate edge: take them from a box
        bx=np.zeros_like(cand); bx[420:600,38:372]=True
        marks|=dil((th>0.03)&bx,7)&bx
    KNEE_DOME=None
    if name=="knee_R":                                   # bolt spans the whole dome: rebuild the dome interior
        rr=np.hypot(AU+0.26,AV-0.12)
        thL0=tophat(h,0.3); rv=np.zeros_like(cand); labR0,infoR0=components(thL0>0.05)
        for k,area,ext,border in infoR0:
            if ext<0.5: rv|=labR0==k
        rv=dil(rv,4)
        ring=(rr>2.05)&(rr<2.30)&~rv&~np.isnan(h)
        Aq_=lambda a,b: np.stack([np.ones_like(a),a,b,a*a,a*b,b*b],-1)
        cf_,*_=np.linalg.lstsq(Aq_(AU[ring],AV[ring]),h[ring],rcond=None); fitD=Aq_(AU,AV)@cf_
        known=(rr>=2.05)|np.isnan(h)
        resid=np.where(rv,0.0,np.nan_to_num(h-fitD))           # rivets: anchor at the dome, keep the rivet itself
        domeF=fitD+lap(resid,known|rv)
        KNEE_DOME=(rr<2.05)&~rv, domeF
        print(f"knee_R dome rebuilt: ring rms {np.sqrt(np.mean((h-fitD)[ring]**2))*1000:.0f} um")
    B=dil(marks,9)
    band=dil(B,22)&~dil(B,4)&(th<0.03)&~np.isnan(h)
    if B.any() and band.sum()>50:
        Aq=np.stack([np.ones(band.sum()),AU[band],AV[band],AU[band]**2,AU[band]*AV[band],AV[band]**2],1); cf,*_=np.linalg.lstsq(Aq,h[band],rcond=None)
        fit=cf[0]+cf[1]*AU+cf[2]*AV+cf[3]*AU**2+cf[4]*AU*AV+cf[5]*AV**2
        hb=np.where(B,fit+lap(np.nan_to_num(h-fit),~B),h)
    else: hb=h.copy()
    if KNEE_DOME is not None: B=B|KNEE_DOME[0]; hb=np.where(KNEE_DOME[0],KNEE_DOME[1],hb)
    # library rivets (kept; the motif is placed clear of them)
    thL=tophat(h,0.3); riv=np.zeros_like(cand); labR,infoR=components(thL>0.05)
    for k,area,ext,border in infoR:
        if ext<0.5: riv|=labR==k
    kind=PLACE[name][0]; mir=name.endswith("_R")           # volute curls to the outside of each leg
    # allowed area: the plate itself (rims, creases, holes and the window border excluded; rivets may be covered)
    Hf=blur(np.where(np.isnan(hb),np.nanmin(h),hb),4); k=8
    Lc=(np.roll(Hf,k,0)+np.roll(Hf,-k,0)+np.roll(Hf,k,1)+np.roll(Hf,-k,1)-4*Hf)/(k*G)**2
    crease=(np.abs(Lc)>5.0)&~B&~dil(riv,8)
    Fb=dil(E&~B,8)|dil(crease,3)|dil(np.isnan(h),20)
    Fb[:30]=Fb[-30:]=True; Fb[:,:30]=Fb[:,-30:]=True
    # reference footprint of the ornament (motif units)
    gr=np.arange(-1.5,1.5,0.02); GU,GV=np.meshgrid(gr,gr,indexing="ij")
    rref,mref=CM.greave_relief(kind,GU,GV,1.0,0,(0,0),mirror_x=mir)
    pts=np.stack([GU[mref],GV[mref]],1)[::3]
    best=None
    for sc in np.arange(1.50 if kind=='knee' else 1.80,1.04,-0.05):
        for du in np.arange(-1.5,1.51,0.1):
            for dv in np.arange(-1.5,1.51,0.1):
                Pq=pts*sc+(du,dv)
                ii=np.round((Pq[:,0]-au[0])/G).astype(int); jj=np.round((Pq[:,1]-av[0])/G).astype(int)
                if ii.min()<0 or jj.min()<0 or ii.max()>=len(au) or jj.max()>=len(av): continue
                if Fb[ii,jj].mean()>0.004: continue
                # prefer centred in the free area: distance of the footprint centre from the nearest forbidden cell
                score=sc-0.05*np.hypot(du,dv)
                if best is None or score>best[0]: best=(score,sc,(round(float(du),2),round(float(dv),2)))
        if best is not None and best[1]>=sc+0.15: break
    if best is None: print(f"{name}: NO PLACEMENT FOUND"); best=(0,1.3,(-0.26,0.12) if name=="knee_R" else (0.0,0.0))
    _,sc,off=best; print(f"{name}: placed {kind} scale {sc:.2f} offset {off} mirror {mir}")
    rel,Sm=CM.greave_relief(kind,AU,AV,sc,0,off,mirror_x=mir)
    if NOORN: rel=np.zeros_like(rel); Sm=np.zeros_like(Sm)
    rivR=dil(riv,6); base_s=np.where(rivR,lap(np.nan_to_num(hb),~rivR|np.isnan(hb)),hb)   # rivet-free base under the ornament
    clash=(Sm&riv).sum()*G*G
    S2=Sm
    hNew=np.where(S2,np.maximum(hb,base_s+rel),hb)
    chg=(B|S2)&~np.isnan(h)&~np.isnan(hb)
    print(f"{name}: marks {marks.sum()*G*G:.2f} mm2, motif {Sm.sum()*G*G:.2f} mm2, covers rivets {clash:.3f} mm2")
    img=np.zeros(h.shape+(3,)); img[...,0]=np.clip(th/0.3,0,1)*0.6+marks*0.4; img[...,1]=Sm*0.8+np.clip(th/0.3,0,1)*0.3; img[...,2]=riv*0.9+np.clip(th/0.3,0,1)*0.3+Fb*0.35
    png(img,f"diag_{name}")
    np.savez_compressed(f'{W}/masks_{name}.npz',c0=c0,u=u,v=v,n=n,au=au,av=av,B=B,Sm=Sm,riv=riv)
    plans.append((name,c0,u,v,n,au,av,h,np.where(chg,hNew,np.nan)))
if PREVIEW: sys.exit(0)
for name,c0,u,v,n,au,av,h,hN in plans:
    r=HB.graft(L,c0,u,v,n,au,av,h,hN,tol=0.008); print(name,"graft:",r,HB.stats(L))
for x in bpy.data.objects: x.select_set(x is L)
bpy.ops.wm.stl_export(filepath=f"{W}/{OUT}_world.stl",export_selected_objects=True)
L.data.transform(MW.inverted()); bpy.ops.wm.stl_export(filepath=f"{W}/{OUT}_lib.stl",export_selected_objects=True)
print("done")
