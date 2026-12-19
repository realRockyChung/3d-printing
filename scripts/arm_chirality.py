import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Decide for each arm whether its lightning bolt is the same hand as the Pose 1 left arm's or its mirror image (the plate itself is nearly symmetric,
so the first fit cannot tell), and so whether the arm is a left or a right arm. Updates scripts/arm_frames/*.json."""
import bpy, bmesh, sys, os, json, glob, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=_ROOT; L=f"{R}/stl-library-final"
def load(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=os.path.realpath(f)); o=bpy.context.selected_objects[0]; me=o.data
    P=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("co",P); P=P.reshape(-1,3); N=np.zeros(len(me.vertices)*3); me.vertices.foreach_get("normal",N); N=N.reshape(-1,3)
    bm=bmesh.new(); bm.from_mesh(me); return P,N,BVHTree.FromBMesh(bm)
bpy.ops.wm.open_mainfile(filepath=f"{R}/scenes/rider-printset.blend"); MW=np.array(bpy.data.objects["Arm_L"].matrix_world); Mi=np.linalg.inv(MW)
c0w=np.array([2.25,10.33,1.9]); nw=np.array([0.192,0.24,0.95]); nw/=np.linalg.norm(nw); uw=np.array([1.0,0,0]); uw-=nw*(uw@nw); uw/=np.linalg.norm(uw)
c0=Mi[:3,:3]@c0w+Mi[:3,3]; n0=Mi[:3,:3]@nw; u0=Mi[:3,:3]@uw; v0=np.cross(n0,u0); ref=f"{L}/Golden Keshig Rider Bodies/Control Arms For Pose 1 Golden Keshig/Golden Keshig Rider Mk3 Pose 1 Arm Left.stl"
json.dump({"file":ref,"name":"Pose 1 Arm Left","mirror":False,"c0":c0.tolist(),"u":u0.tolist(),"v":v0.tolist(),"n":n0.tolist(),"fit_um":[0,0]},open(f"{R}/scripts/arm_frames/Pose 1 Arm Left.json","w"),indent=1)
Pr,Nr,bvr=load(ref); d=Pr-c0; loc=np.stack([d@u0,d@v0,d@n0],1); m=(np.hypot(loc[:,0],loc[:,1])<4.0)&(np.abs(loc[:,2])<2.0)&(Nr@n0>0.2); Q=loc[m]; rng=np.random.default_rng(5)
Q3=Q[rng.choice(len(Q),4000,replace=False)]; bolt=(np.abs(Q3[:,0])<2.2)&(np.abs(Q3[:,1])<1.3)
def place(Qs,q,u,v,n): return q+Qs[:,[0]]*u+Qs[:,[1]]*v+Qs[:,[2]]*n
def icp(bv,Qs,fr,it=40):
    q,u,v,n=fr
    for _ in range(it):
        W=place(Qs,q,u,v,n); T=[]; k=[]
        for i,p in enumerate(W):
            r=bv.find_nearest(Vector(p),0.6)
            if r[0] is not None: T.append(r[0][:]); k.append(i)
        T=np.array(T); A=W[k]; dd=np.linalg.norm(A-T,axis=1); keep=dd<=np.percentile(dd,85); A=A[keep]; T=T[keep]
        ca,cb=A.mean(0),T.mean(0); H=(A-ca).T@(T-cb); U,S_,Vt=np.linalg.svd(H); D=np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))]); Rm=Vt.T@D@U.T
        q=Rm@(q-ca)+cb; u=Rm@u; v=Rm@v; n=Rm@n
    W=place(Qs,q,u,v,n); dd=np.array([(lambda r:2.0 if r[0] is None else r[3])(bv.find_nearest(Vector(p),2.0)) for p in W]); return (q,u,v,n),dd
for jf in sorted(glob.glob(f"{R}/scripts/arm_frames/*.json")):
    J=json.load(open(jf))
    if J["name"]=="Pose 1 Arm Left": continue
    P,N,bv=load(_os.path.join(_ROOT,J["file"])); q,u,v,n=(np.array(J[k]) for k in ("c0","u","v","n")); out=[]
    for vv in (v,-v):
        fr,dd=icp(bv,Q3,(q,u,vv,n)); out.append((np.percentile(dd[bolt],90),np.median(dd[bolt]),np.median(dd),np.mean(dd<0.02),fr))
    out.sort(key=lambda r:r[0]); b=out[0]; q,u,v,n=b[4]; mir=bool(np.dot(np.cross(n,u),v)<0)
    J.update({"mirror":mir,"c0":q.tolist(),"u":u.tolist(),"v":v.tolist(),"n":n.tolist(),"fit_um":[float(b[2]*1000),float(b[0]*1000)],"side":"right" if mir else "left"}); json.dump(J,open(jf,"w"),indent=1)
    print(f"CH {J['name']}: {'RIGHT arm (mirror of the reference)' if mir else 'LEFT arm (same hand as the reference)'}; bolt area fit 90% {b[0]*1000:.0f} um vs {out[1][0]*1000:.0f} um the other way; whole plate median {b[2]*1000:.1f} um, within 20 um {100*b[3]:.0f}%; bolt centre {q.round(2)}",flush=True)
print("CH done")
