import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Cut the arm/torso out of the posed Meshy pad (exact boolean) so it seats
flush, bring it back to the library frame, mirror, verify, export."""
import bpy, bmesh, sys, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT
# usage: blender -b --python finish_meshy_pads.py -- <tag> <name for print-set files>
ARGS=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
TAG=ARGS[0] if ARGS else ""; NAME=ARGS[1] if len(ARGS)>1 else "MeshyDragon"
LIBFRAME=f"{ROOT}/exports/work/meshy_pad_A_libframe{TAG and '_'+TAG}.stl"
OUT_A=f"{ROOT}/exports/print-set/06_Shoulderpad_A_{NAME}.stl"
OUT_B=f"{ROOT}/exports/print-set/07_Shoulderpad_B_{NAME}_MIRRORED.stl"
MIRROR_Y=0.166
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-meshy-pads{TAG and '-'+TAG}.blend")
pad=bpy.data.objects["Pad_R"]
# pose matrix: libframe -> posed (same vertex order, so solve directly)
bpy.ops.wm.stl_import(filepath=LIBFRAME); lf=bpy.context.selected_objects[0]
L=np.array([v.co[:] for v in lf.data.vertices]); S=np.array([v.co[:] for v in pad.data.vertices])
idx=np.linspace(0,len(L)-1,6000).astype(int); P,Q=L[idx],S[idx]
pc,qc=P.mean(0),Q.mean(0); U,_,Vt=np.linalg.svd((P-pc).T@(Q-qc)); D=np.eye(3); D[2,2]=np.sign(np.linalg.det(Vt.T@U.T))
R=Vt.T@D@U.T; t=qc-R@pc
M=Matrix.Identity(4)
for i in range(3):
    for j in range(3): M[i][j]=R[i,j]
    M[i][3]=t[i]
print(f"pose solve error {np.abs((R@L.T).T+t-S).max()*1000:.2f} um")
bpy.data.objects.remove(lf,do_unlink=True)
import json, os
SH=f"{ROOT}/scripts/pad_shift_{TAG}.json"
if TAG and os.path.exists(SH):      # clearance shift from pad_clearance.py: keeps the cut off the visible rim
    t_sh=Vector(json.load(open(SH))["shift_world"]); pad.data.transform(Matrix.Translation(t_sh)); pad.data.update()
    M=Matrix.Translation(t_sh)@M; print(f"applied clearance shift {tuple(round(x,2) for x in t_sh)}")
for cutter in ("Arm_L","Torso_1"):
    mod=pad.modifiers.new("cut",'BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'
    mod.object=bpy.data.objects[cutter]
    bpy.context.view_layer.objects.active=pad; bpy.ops.object.modifier_apply(modifier="cut")
    print(f"cut {cutter}: {len(pad.data.polygons):,} faces")
# back to library frame, export A, mirror -> B
pad.data.transform(M.inverted()); pad.data.update()
def export(o,path):
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=path,export_selected_objects=True)
export(pad,OUT_A)
b=bmesh.new(); b.from_mesh(pad.data); ys=[v.co.y for v in b.verts]; cy=(min(ys)+max(ys))/2
for v in b.verts: v.co.y=2*cy-v.co.y
bmesh.ops.reverse_faces(b,faces=b.faces[:]); b.to_mesh(pad.data); b.free()
export(pad,OUT_B)
def verify(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=path); o=bpy.context.selected_objects[0]
    bm=bmesh.new(); bm.from_mesh(o.data)
    nm=sum(1 for e in bm.edges if not e.is_manifold); bd=sum(1 for e in bm.edges if e.is_boundary)
    V=[v.co for v in bm.verts]; s=[max(v[i] for v in V)-min(v[i] for v in V) for i in range(3)]
    return f"{len(bm.faces):,} tris NM {nm} boundary {bd} vol {bm.calc_volume(signed=True):+.1f} mm3 size {s[0]:.2f} x {s[1]:.2f} x {s[2]:.2f}"
print("A:",verify(OUT_A)); print("B:",verify(OUT_B))
