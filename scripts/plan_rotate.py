"""Re-grid an ornament plan in a frame tilted away from its own: the cutting direction n is leaned TILT degrees toward u
(and the grid optionally turned ROT degrees about n). A cutting direction lying exactly in the leg's mirror plane makes the
exact booleans slow and leaves bad edges along the rim; 8 degrees of lean cuts clean.
The ornament stays where it is on the surface: every new node is ray-cast onto the mesh and the ornament height
(hNew - h) is read at that surface point's position in the old frame.
usage: -- plan_in.npz plan_out.npz legs_world.stl [tilt_deg=8] [rot_deg=0]"""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; pin,pout,src=a[:3]; TILT=float(a[3]) if len(a)>3 else 8.0; ROT=float(a[4]) if len(a)>4 else 0.0
p=np.load(pin); c0,u,v,n=[np.asarray(p[k],float) for k in ("c0","u","v","n")]; au=p["au"]; av=p["av"]; h=p["h"]; hN=p["hNew"]; Z=p["Z"]; G=round(float(au[1]-au[0]),6)
add=np.where(Z,np.nan_to_num(hN)-np.nan_to_num(h),0.0)
t=np.radians(TILT); n3=np.cos(t)*n+np.sin(t)*u; u3=np.cos(t)*u-np.sin(t)*n; r=np.radians(ROT); ur=np.cos(r)*u3+np.sin(r)*v; vr=-np.sin(r)*u3+np.cos(r)*v
AU,AV=np.meshgrid(au,av,indexing="ij"); P=AU[Z][:,None]*u+AV[Z][:,None]*v+np.nan_to_num(h)[Z][:,None]*n; pu=P@ur; pv=P@vr; M=0.35
bu=np.arange(np.floor((pu.min()-M)/G)*G+0.005,pu.max()+M,G); bv_=np.arange(np.floor((pv.min()-M)/G)*G+0.005,pv.max()+M,G)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); L=bpy.context.selected_objects[0]
b=bmesh.new(); b.from_mesh(L.data); bvh=BVHTree.FromBMesh(b); H0=float(np.nanmax(h))+4.0
hR=np.full((len(bu),len(bv_)),np.nan); aR=np.zeros(hR.shape); zR=np.zeros(hR.shape)
Zf=Z.astype(float); ni,nj=len(au),len(av)
for i in range(len(bu)):
    for j in range(len(bv_)):
        loc,nor,fi,d=bvh.ray_cast(Vector(c0+ur*bu[i]+vr*bv_[j]+n3*H0),Vector(-n3))
        if loc is None: continue
        hR[i,j]=H0-d; q=np.array(loc)-c0; fi_=(q@u-au[0])/G; fj_=(q@v-av[0])/G; i0=int(np.floor(fi_)); j0=int(np.floor(fj_))
        if 0<=i0<ni-1 and 0<=j0<nj-1:
            fa=fi_-i0; fb=fj_-j0
            aR[i,j]=add[i0,j0]*(1-fa)*(1-fb)+add[i0+1,j0]*fa*(1-fb)+add[i0,j0+1]*(1-fa)*fb+add[i0+1,j0+1]*fa*fb
            zR[i,j]=Zf[i0,j0]*(1-fa)*(1-fb)+Zf[i0+1,j0]*fa*(1-fb)+Zf[i0,j0+1]*(1-fa)*fb+Zf[i0+1,j0+1]*fa*fb
ZR=(zR>0.5)&~np.isnan(hR)
print(f"REFRAME {pin.split('/')[-1]} -> {pout.split('/')[-1]}: tilt {TILT} rot {ROT}, grid {hR.shape}, Z {ZR.sum()*G*G:.2f} mm2 (was {Z.sum()*G*G:.2f}), ornament range {aR[ZR].min():.3f}..{aR[ZR].max():.3f} (was {add[Z].min():.3f}..{add[Z].max():.3f}), largest sideways lean {np.abs(aR[ZR]).max()*np.sin(t):.3f} mm")
np.savez_compressed(pout,c0=c0,u=ur,v=vr,n=n3,au=bu,av=bv_,h=hR,hNew=np.where(ZR,hR+aR*np.cos(t),np.nan),Z=ZR)
