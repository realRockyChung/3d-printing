import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Find the vambrace plate (the one carrying the lightning bolt) on a library arm by fitting the Pose 1 left arm's vambrace surface onto it:
coarse search over surface points x spin angle x mirror, then ICP. Writes scripts/arm_frames/<name>.json with the bolt frame in the arm's own file frame.
usage: -- arm.stl [arm.stl ...]"""
import bpy, bmesh, sys, os, json, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=_ROOT; L=f"{R}/stl-library-final"; files=sys.argv[sys.argv.index("--")+1:]; os.makedirs(f"{R}/scripts/arm_frames",exist_ok=True)
def load(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=os.path.realpath(f)); o=bpy.context.selected_objects[0]; me=o.data
    P=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co",P); P=P.reshape(-1,3); N=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("normal",N); N=N.reshape(-1,3)
    bm=bmesh.new(); bm.from_mesh(me); return P,N,BVHTree.FromBMesh(bm)
bpy.ops.wm.open_mainfile(filepath=f"{R}/scenes/rider-printset.blend"); MW=np.array(bpy.data.objects["Arm_L"].matrix_world); Mi=np.linalg.inv(MW)
c0w=np.array([2.25,10.33,1.9]); nw=np.array([0.192,0.24,0.95]); nw/=np.linalg.norm(nw); uw=np.array([1.0,0,0]); uw-=nw*(uw@nw); uw/=np.linalg.norm(uw)
c0=Mi[:3,:3]@c0w+Mi[:3,3]; n0=Mi[:3,:3]@nw; u0=Mi[:3,:3]@uw; v0=np.cross(n0,u0)
Pr,Nr,bvr=load(f"{L}/Golden Keshig Rider Bodies/Control Arms For Pose 1 Golden Keshig/Golden Keshig Rider Mk3 Pose 1 Arm Left.stl")
d=Pr-c0; loc=np.stack([d@u0,d@v0,d@n0],1); m=(np.hypot(loc[:,0],loc[:,1])<4.0)&(np.abs(loc[:,2])<2.0)&(Nr@n0>0.2); Q=loc[m]; rng=np.random.default_rng(5)
print(f"REG reference patch: {len(Q)} points within 4 mm of the bolt",flush=True)
Q1=Q[rng.choice(len(Q),40,replace=False)]; Q2=Q[rng.choice(len(Q),300,replace=False)]; Q3=Q[rng.choice(len(Q),min(4000,len(Q)),replace=False)]
def score(bv,W,cap=0.3):
    s=0.0
    for p in W:
        r=bv.find_nearest(Vector(p),cap); s+=cap if r[0] is None else r[3]
    return s/len(W)
def place(Qs,q,u,v,n): return q+Qs[:,[0]]*u+Qs[:,[1]]*v+Qs[:,[2]]*n
def icp(bv,Qs,fr,it=40):
    q,u,v,n=fr; mir=np.dot(np.cross(n,u),v)<0
    for _ in range(it):
        W=place(Qs,q,u,v,n); T=[]; k=[]
        for i,p in enumerate(W):
            r=bv.find_nearest(Vector(p),0.6)
            if r[0] is not None: T.append(r[0][:]); k.append(i)
        if len(k)<len(Qs)*0.3: return fr,9.0
        T=np.array(T); A=W[k]; dd=np.linalg.norm(A-T,axis=1); keep=dd<=np.percentile(dd,85); A=A[keep]; T=T[keep]
        ca,cb=A.mean(0),T.mean(0); H=(A-ca).T@(T-cb); U,S_,Vt=np.linalg.svd(H); D=np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))]); Rm=Vt.T@D@U.T
        q=Rm@(q-ca)+cb; u=Rm@u; v=Rm@v; n=Rm@n
    W=place(Qs,q,u,v,n); dd=np.array([(bv.find_nearest(Vector(p),2.0) or (0,0,0,2.0))[3] or 2.0 for p in W]); return (q,u,v,n),dd
for f in files:
    t0=time.time(); name=os.path.basename(f)[24:-4]; P,N,bv=load(f)
    # candidate seats: surface points about 0.6 mm apart, with a locally averaged normal
    cell={}; 
    for i,k in enumerate(map(tuple,np.floor(P/0.3).astype(int))): cell.setdefault(k,[]).append(i)
    cand=[]
    for k,ix in cell.items():
        nn=N[ix].mean(0); ln=np.linalg.norm(nn)
        if ln>0.8: cand.append((P[ix].mean(0),nn/ln))
    res=[]
    for q,n in cand:
        r=bv.find_nearest(Vector(q)); q=np.array(r[0]); a=np.cross(n,[1,0,0]) if abs(n[0])<0.9 else np.cross(n,[0,1,0]); a/=np.linalg.norm(a); b=np.cross(n,a)
        for th in np.radians(np.arange(0,360,5)):
            u=np.cos(th)*a+np.sin(th)*b; vv=np.cross(n,u)
            for sg in (1,-1): res.append((score(bv,place(Q1,q,u,sg*vv,n)),q,u,sg*vv,n))
    res.sort(key=lambda r:r[0]); t1=time.time()
    res2=sorted(((score(bv,place(Q2,*r[1:])),)+r[1:] for r in res[:3000]),key=lambda r:r[0])[:80]
    best=None
    for r in res2:
        fr,dd=icp(bv,Q2,r[1:],25)
        if isinstance(dd,float): continue
        sc=np.percentile(dd,80)
        if best is None or sc<best[0]: best=(sc,fr)
    fr,dd=icp(bv,Q3,best[1],40); q,u,v,n=fr; mir=bool(np.dot(np.cross(n,u),v)<0)
    json.dump({"file":f,"name":name,"mirror":mir,"c0":q.tolist(),"u":u.tolist(),"v":v.tolist(),"n":n.tolist(),"fit_um":[float(np.median(dd)*1000),float(np.percentile(dd,90)*1000)]},open(f"{R}/scripts/arm_frames/{name}.json","w"),indent=1)
    print(f"REG {name}: {len(cand)} seats tried; best fit is a {'mirrored' if mir else 'rotated'} copy: surface distance median {np.median(dd)*1000:.1f} um, 90% {np.percentile(dd,90)*1000:.1f} um, within 20 um: {100*np.mean(dd<0.02):.0f}%; bolt centre {q.round(2)}; {t1-t0:.0f}+{time.time()-t1:.0f} s",flush=True)
print("REG done")
