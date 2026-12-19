import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Align the Meshy dragon torso to Torso_1 (rider frame) and write front heightmaps.
Outputs exports/work/torso/{torso1_world.stl, meshy_aligned.stl, hf.npz, hf_*.png}"""
import bpy, bmesh, numpy as np, math, os
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"; os.makedirs(W,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
t=bpy.data.objects["Legs_Pose1"]; MT=t.matrix_world.copy()
tb=bmesh.new(); tb.from_mesh(t.data); tb.transform(MT)
T=np.array([v.co[:] for v in tb.verts])
print("Legs world bbox",T.min(0).round(2),T.max(0).round(2)); np.save(f"{W}/MT.npy",np.array(MT))
me=bpy.data.meshes.new("t1w"); tb.to_mesh(me); o=bpy.data.objects.new("t1w",me); bpy.context.scene.collection.objects.link(o)
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=f"{W}/legs_world.stl",export_selected_objects=True)
bvT=BVHTree.FromBMesh(tb)
# meshy
bpy.ops.wm.stl_import(filepath=f"{ROOT}/exports/meshy/legs_greaves_01a28b02/model.stl"); m=bpy.context.selected_objects[0]
mb=bmesh.new(); mb.from_mesh(m.data)
M0=np.array([v.co[:] for v in mb.verts]); print("meshy raw bbox",M0.min(0).round(1),M0.max(0).round(1))
# face -Y -> +X : rotate +90 about Z
R=np.array([[0,-1,0],[1,0,0],[0,0,1]],float)   # (x,y)->(-y,x): -Y -> +X
M1=M0@R.T
s=np.ptp(T[:,1])/np.ptp(M1[:,1])   # width match
M2=M1*s; off=(T.min(0)+T.max(0))/2-(M2.min(0)+M2.max(0))/2; M2=M2+off
# ICP similarity on front-facing points
kd=KDTree(len(T)); [kd.insert(p,i) for i,p in enumerate(T)]; kd.balance()
front=M1[:,0]>np.percentile(M1[:,0],20)
idx=np.where(front)[0][::max(1,front.sum()//40000)]
A=M2[idx].copy(); S=1.0; Rc=np.eye(3); tc=np.zeros(3)
for it in range(60):
    B=np.array([kd.find(p)[0][:] for p in A]); d=np.linalg.norm(A-B,axis=1); keep=d<np.percentile(d,80)
    a,b=A[keep],B[keep]; ma,mb_=a.mean(0),b.mean(0); aa,bb=a-ma,b-mb_
    U,Sg,Vt=np.linalg.svd(bb.T@aa); D=np.diag([1,1,np.sign(np.linalg.det(U@Vt))]); Ri=U@D@Vt
    si=(Sg*np.diag(D)).sum()/(aa**2).sum(); ti=mb_-si*Ri@ma
    A=(si*(Ri@A.T)).T+ti; Rc=Ri@Rc; S*=si; tc=si*Ri@tc+ti
    if it%10==9: print(f"icp {it+1}: median {np.median(d)*1000:.0f} um, scale step {si:.4f}")
MA=(S*(Rc@M2.T)).T+tc
for v,p in zip(mb.verts,MA): v.co=p
mb.to_mesh(m.data)
for x in bpy.data.objects: x.select_set(x is m)
bpy.ops.wm.stl_export(filepath=f"{W}/meshy_aligned.stl",export_selected_objects=True)
bvM=BVHTree.FromBMesh(mb)
print("meshy aligned bbox",MA.min(0).round(2),MA.max(0).round(2), "total scale", round(s*S,5))
