import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Resize the new pads and head to the library (Keshig) part dimensions.
Pads: per-axis map of the pad's library-frame box onto the Keshig pad's box.
Head: per-axis (x,y) map of the helmet's widest band onto the Keshig helmet's,
faded to identity below z 6.6 so Head_2's ball + ring stay exact."""
import bpy, bmesh, numpy as np
R=_ROOT+"/exports"
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=p); o=bpy.context.selected_objects[0]
    P=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",P); return o,P.reshape(-1,3)
def save(o,P,path):
    o.data.vertices.foreach_set("co",P.ravel()); o.data.update()
    b=bmesh.new(); b.from_mesh(o.data); nm=sum(1 for e in b.edges if not e.is_manifold); bd=sum(1 for e in b.edges if e.is_boundary); v=b.calc_volume(signed=True); b.free()
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=path,export_selected_objects=True); return nm,bd,v
# ---- pads
_,K=load(f"{R}/work/superseded/06_Shoulderpad_A.stl"); klo,khi=K.min(0),K.max(0)
o,P=load(f"{R}/work/pre_resize/06_Shoulderpad_LEFT_DragonRiveted.stl"); lo,hi=P.min(0),P.max(0)
P2=klo+(P-lo)*(khi-klo)/(hi-lo)
print(f"pad scale x {((khi-klo)/(hi-lo))[0]:.3f} y {((khi-klo)/(hi-lo))[1]:.3f} z {((khi-klo)/(hi-lo))[2]:.3f}")
nm,bd,v=save(o,P2,f"{R}/print-set/06_Shoulderpad_LEFT_DragonRiveted.stl"); print(f"LEFT pad: size {(P2.max(0)-P2.min(0)).round(2)} (Keshig {(khi-klo).round(2)}) NM {nm} bd {bd} vol {v:.1f}")
cy=(P2[:,1].min()+P2[:,1].max())/2; P3=P2.copy(); P3[:,1]=2*cy-P3[:,1]
b=bmesh.new(); b.from_mesh(o.data)
for vv,p in zip(b.verts,P3): vv.co=p
bmesh.ops.reverse_faces(b,faces=b.faces[:]); b.to_mesh(o.data); b.free()
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=f"{R}/print-set/07_Shoulderpad_RIGHT_DragonRiveted.stl",export_selected_objects=True); print("RIGHT pad: mirror of LEFT")
# ---- head
_,K=load(f"{R}/variants/keshig_head_2_crested/03_Head_2_crested.stl"); K=K+np.array([-12.24,9.74,-69.45])
o,P=load(f"{R}/work/pre_resize/03_Head_ChineseMarine.stl")
def band(Q): q=Q[(Q[:,2]>8.0)&(Q[:,2]<9.4)]; return q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max()
kx0,kx1,ky0,ky1=band(K); nx0,nx1,ny0,ny1=band(P)
ax=(kx1-kx0)/(nx1-nx0); ay=(ky1-ky0)/(ny1-ny0)
X=kx0+(P[:,0]-nx0)*ax; Y=ky0+(P[:,1]-ny0)*ay
t=np.clip((P[:,2]-6.2)/0.4,0,1)[:,None]   # 0 at the ring, 1 from z 6.6 up
P2=P.copy(); P2[:,:2]=(1-t)*P[:,:2]+t*np.stack([X,Y],1)
print(f"head scale: depth x {ax:.3f}, width y {ay:.3f}, height unchanged")
nm,bd,v=save(o,P2,f"{R}/print-set/03_Head_ChineseMarine.stl")
h=P2[(P2[:,2]>8.0)&(P2[:,2]<9.4)]
print(f"head: helmet depth {np.ptp(h[:,0]):.2f} (Keshig {kx1-kx0:.2f}), width {np.ptp(h[:,1]):.2f} (Keshig {ky1-ky0:.2f}); overall {(P2.max(0)-P2.min(0)).round(2)}; NM {nm} bd {bd} vol {v:.1f}")
