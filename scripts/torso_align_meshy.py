import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Align the Meshy dragon torso to Torso_1 (rider frame) and write front heightmaps.
Outputs exports/work/torso/{torso1_world.stl, meshy_aligned.stl, hf.npz, hf_*.png}"""
import bpy, bmesh, numpy as np, math, os
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
ROOT=_ROOT; W=f"{ROOT}/exports/work/torso"; os.makedirs(W,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
t=bpy.data.objects["Torso_1"]; MT=t.matrix_world.copy()
tb=bmesh.new(); tb.from_mesh(t.data); tb.transform(MT)
T=np.array([v.co[:] for v in tb.verts])
print("Torso_1 world bbox",T.min(0).round(2),T.max(0).round(2)); np.save(f"{W}/MT.npy",np.array(MT))
me=bpy.data.meshes.new("t1w"); tb.to_mesh(me); o=bpy.data.objects.new("t1w",me); bpy.context.scene.collection.objects.link(o)
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=f"{W}/torso1_world.stl",export_selected_objects=True)
bvT=BVHTree.FromBMesh(tb)
# meshy
bpy.ops.wm.stl_import(filepath=f"{ROOT}/exports/meshy/torso_dragon_01a28ad2/model.stl"); m=bpy.context.selected_objects[0]
mb=bmesh.new(); mb.from_mesh(m.data)
M0=np.array([v.co[:] for v in mb.verts]); print("meshy raw bbox",M0.min(0).round(1),M0.max(0).round(1))
# face -Y -> +X : rotate +90 about Z
R=np.array([[0,-1,0],[1,0,0],[0,0,1]],float)   # (x,y)->(-y,x): -Y -> +X
M1=M0@R.T
s=np.ptp(T[:,1])/np.ptp(M1[:,1])   # width match
M2=M1*s; off=np.array([T[:,0].max()-M2[:,0].max(), (T[:,1].min()+T[:,1].max()-M2[:,1].min()-M2[:,1].max())/2, T[:,2].max()-M2[:,2].max()]); M2=M2+off
# ICP similarity on front-facing points
kd=KDTree(len(T)); [kd.insert(p,i) for i,p in enumerate(T)]; kd.balance()
front=M1[:,0]>np.percentile(M1[:,0],35)
idx=np.where(front)[0][::max(1,front.sum()//40000)]
A=M2[idx].copy(); S=1.0; Rc=np.eye(3); tc=np.zeros(3)
for it in range(40):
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
# heightmaps from +X
H=0.02; ys=np.arange(T[:,1].min()-0.2,T[:,1].max()+0.2,H); zs=np.arange(T[:,2].min()-0.2,T[:,2].max()+0.2,H); X0=T[:,0].max()+5
def hf(bv):
    out=np.full((len(ys),len(zs)),np.nan)
    for i,y in enumerate(ys):
        for j,z in enumerate(zs):
            loc,nor,fi,dist=bv.ray_cast(Vector((X0,y,z)),Vector((-1,0,0)))
            if loc is not None: out[i,j]=loc.x
    return out
hT=hf(bvT); hM=hf(bvM); np.savez(f"{W}/hf.npz",ys=ys,zs=zs,hT=hT,hM=hM)
def png(a,name,lo,hi):
    img=bpy.data.images.new(name,a.shape[0],a.shape[1]); v=np.nan_to_num((a-lo)/(hi-lo),nan=0).clip(0,1)
    px=np.dstack([v.T,v.T,v.T,np.ones_like(v.T)]); img.pixels.foreach_set(px.ravel().astype(np.float32)); img.filepath_raw=f"{W}/{name}.png"; img.file_format='PNG'; img.save()
x1=np.nanmax(hT); png(hT,"hf_torso1",x1-6,x1); png(hM,"hf_meshy",x1-6,x1); png(hM-hT,"hf_diff",-1,1)
print("grid",len(ys),"x",len(zs),"y0",ys[0].round(3),"z0",zs[0].round(3),"H",H)
