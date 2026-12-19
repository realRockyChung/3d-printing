import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Apply the head resize (helmet band -> Keshig helmet band, z unchanged, faded
to identity at the ring) using the constants measured on the pre-resize head.
usage: -- <in.stl> <out.stl>"""
import bpy, sys, numpy as np
a=sys.argv[sys.argv.index("--")+1:]; R=_ROOT+"/exports"
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=p); o=bpy.context.selected_objects[0]
    P=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get("co",P); return o,P.reshape(-1,3)
def band(Q): q=Q[(Q[:,2]>8.0)&(Q[:,2]<9.4)]; return q[:,0].min(),q[:,0].max(),q[:,1].min(),q[:,1].max()
_,K=load(f"{R}/variants/keshig_head_2_crested/03_Head_2_crested.stl"); kx0,kx1,ky0,ky1=band(K+np.array([-12.24,9.74,-69.45]))
_,Pp=load(f"{R}/work/pre_resize/03_Head_ChineseMarine.stl"); nx0,nx1,ny0,ny1=band(Pp)
o,P=load(a[0]); ax=(kx1-kx0)/(nx1-nx0); ay=(ky1-ky0)/(ny1-ny0)
t=np.clip((P[:,2]-6.2)/0.4,0,1)[:,None]; P2=P.copy()
P2[:,:2]=(1-t)*P[:,:2]+t*np.stack([kx0+(P[:,0]-nx0)*ax,ky0+(P[:,1]-ny0)*ay],1)
o.data.vertices.foreach_set("co",P2.ravel()); o.data.update()
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=a[1],export_selected_objects=True)
h=P2[(P2[:,2]>8.0)&(P2[:,2]<9.4)]; print(f"resized: depth x{ax:.3f} width x{ay:.3f} -> helmet {np.ptp(h[:,0]):.2f} x {np.ptp(h[:,1]):.2f} (Keshig {kx1-kx0:.2f} x {ky1-ky0:.2f})")
