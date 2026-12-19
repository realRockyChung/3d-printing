import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Second pass on the grafted legs: re-sample each filled area along its own local
surface normal and fill leftover slivers of the old marks (ridges the first pass could
not reach because the bolt walls overhang its view direction). Rivets and the new cloud
motif are excluded. usage: -- in_world.stl out_world.stl out_lib.stl"""
import bpy, bmesh, sys, numpy as np
from collections import deque
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"; G=0.01
src,out_w,out_l=sys.argv[sys.argv.index("--")+1:]
exec(open(f"{ROOT}/scripts/legs_greaves_graft.py").read().split("bpy.ops.wm.open_mainfile")[0].split("REG=json.load")[1].split("\n",1)[1])  # helpers: lap, dil, ero, tophat, components, hfield, blur, ss_
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
MW=bpy.data.objects["Legs_Pose1"].matrix_world.copy()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); L=bpy.context.selected_objects[0]
print("in:",HB.stats(L))
for name in ("shin_L","knee_R","knee_L","shin_R"):
    m=np.load(f"{W}/masks_{name}.npz"); c0,u,v,n,au,av,B,Sm=[m[k] for k in ("c0","u","v","n","au","av","B","Sm")]
    if B.sum()==0: continue
    b=bmesh.new(); b.from_mesh(L.data); bv=BVHTree.FromBMesh(b)
    AU,AV=np.meshgrid(au,av,indexing="ij")
    ii,jj=np.where(B); pts=[]; nrm=[]
    for i,j in list(zip(ii,jj))[::max(1,len(ii)//1500)]:
        hit=bv.ray_cast(Vector(c0+u*au[i]+v*av[j]+n*2.5),Vector(-n))
        if hit[0] is not None: pts.append(hit[0][:]); nrm.append(hit[1][:])
    P=np.array(pts); N=np.array(nrm); n2=N.mean(0); n2/=np.linalg.norm(n2); cB=P.mean(0)
    u2=u-n2*(u@n2); u2/=np.linalg.norm(u2); v2=np.cross(n2,u2)
    Q=P-cB; a0,a1=np.percentile(Q@u2,[0,100]); b0,b1=np.percentile(Q@v2,[0,100])
    au2=np.arange(a0-0.35,a1+0.35,G); av2=np.arange(b0-0.35,b1+0.35,G); AU2,AV2=np.meshgrid(au2,av2,indexing="ij")
    h2=hfield(bv,cB,u2,v2,n2,au2,av2)
    # look up the first-pass masks at these surface points
    Wp=cB+AU2[...,None]*u2+AV2[...,None]*v2+np.nan_to_num(h2)[...,None]*n2
    oi=np.clip(np.round(((Wp-c0)@u-au[0])/G).astype(int),0,len(au)-1); oj=np.clip(np.round(((Wp-c0)@v-av[0])/G).astype(int),0,len(av)-1)
    Bo=dil(B,12)[oi,oj]&~np.isnan(h2); So=dil(Sm,8)[oi,oj]
    th2=np.where(dil(np.isnan(h2),30),0,tophat(h2,0.25))
    lab,info=components((th2>0.015)&Bo&~So)
    ghost=np.zeros_like(Bo)
    for k,area,ext,border in info:
        compact=area/max(ext,1e-6)**2
        if ext>0.25 and not (compact>0.4 and ext<0.6): ghost|=lab==k     # lines, not rivets
    Gm=dil(ghost,6)&~So&~np.isnan(h2)
    print(f"{name}: local normal tilt {np.degrees(np.arccos(np.clip(n2@n,-1,1))):.1f} deg, ghost {ghost.sum()*G*G:.3f} mm2")
    if Gm.sum()<20: continue
    band=dil(Gm,18)&~dil(Gm,3)&~np.isnan(h2)&~So&(th2<0.015)
    Aq=np.stack([np.ones(band.sum()),AU2[band],AV2[band],AU2[band]**2,AU2[band]*AV2[band],AV2[band]**2],1); cf,*_=np.linalg.lstsq(Aq,h2[band],rcond=None)
    fit=cf[0]+cf[1]*AU2+cf[2]*AV2+cf[3]*AU2**2+cf[4]*AU2*AV2+cf[5]*AV2**2
    hN=np.where(Gm,fit+lap(np.nan_to_num(h2-fit),~Gm),np.nan)
    r=HB.graft(L,cB,u2,v2,n2,au2,av2,h2,hN,tol=0.004); print(f"  {name} cleanup graft:",r,HB.stats(L))
for x in bpy.data.objects: x.select_set(x is L)
bpy.ops.wm.stl_export(filepath=out_w,export_selected_objects=True)
L.data.transform(MW.inverted()); bpy.ops.wm.stl_export(filepath=out_l,export_selected_objects=True)
print("done")
