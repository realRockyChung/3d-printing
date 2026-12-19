import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Mirror the dragon pad, export A/B to the print set, and swap them into the
assembly at exactly the pose of the current (45 deg) pads.
The scene pads are rigid transforms of the library pad with identical vertex
order, so the pose is recovered with a Kabsch fit on corresponding vertices."""
import bpy, bmesh, numpy as np
from mathutils import Matrix
ROOT=_ROOT
LIBPAD=f"{ROOT}/stl-library-final/Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl"
A_STL=f"{ROOT}/exports/work/pad_dragon_A.stl"
OUT_A=f"{ROOT}/exports/print-set/06_Shoulderpad_A_Dragon.stl"
OUT_B=f"{ROOT}/exports/print-set/07_Shoulderpad_B_Dragon_MIRRORED.stl"
MIRROR_Y=0.166

def load(path,name):
    bpy.ops.wm.stl_import(filepath=path); o=bpy.context.selected_objects[0]; o.name=name; return o
def mirror_y(me,plane=0.0):
    bm=bmesh.new(); bm.from_mesh(me)
    for v in bm.verts: v.co.y=2*plane-v.co.y
    bmesh.ops.reverse_faces(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free()
def verify(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); o=load(path,"v")
    bm=bmesh.new(); bm.from_mesh(o.data)
    nm=sum(1 for e in bm.edges if not e.is_manifold); bd=sum(1 for e in bm.edges if e.is_boundary)
    vol=bm.calc_volume(signed=True); V=[v.co for v in bm.verts]
    s=[max(v[i] for v in V)-min(v[i] for v in V) for i in range(3)]
    return f"{len(bm.faces):,} tris  NM {nm}  boundary {bd}  vol {vol:+.2f} mm3  {s[0]:.2f} x {s[1]:.2f} x {s[2]:.2f}"

# --- B = mirror of A (about A's own centre plane, so it stays in place)
bpy.ops.wm.read_factory_settings(use_empty=True)
a=load(A_STL,"A")
cy=(min(v.co.y for v in a.data.vertices)+max(v.co.y for v in a.data.vertices))/2
b=a.copy(); b.data=a.data.copy(); b.name="B"; bpy.context.scene.collection.objects.link(b)
mirror_y(b.data,cy)
for o,p in ((a,OUT_A),(b,OUT_B)):
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=p,export_selected_objects=True)
print("A:",verify(OUT_A)); print("B:",verify(OUT_B))

# --- swap into the assembly
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.blend")
lib=load(LIBPAD,"lib")
L=np.array([v.co[:] for v in lib.data.vertices])
S=np.array([(bpy.data.objects["Pad_R"].matrix_world@v.co)[:] for v in bpy.data.objects["Pad_R"].data.vertices])
assert len(L)==len(S), "vertex count mismatch"
idx=np.linspace(0,len(L)-1,4000).astype(int); P,Q=L[idx],S[idx]
pc,qc=P.mean(0),Q.mean(0); U,_,Vt=np.linalg.svd((P-pc).T@(Q-qc)); D=np.eye(3); D[2,2]=np.sign(np.linalg.det(Vt.T@U.T))
R=Vt.T@D@U.T; t=qc-R@pc; err=np.abs((R@L.T).T+t-S).max()
print(f"POSE RECOVERED: max vertex error {err*1000:.2f} um")
M=Matrix.Identity(4)
for i in range(3):
    for j in range(3): M[i][j]=R[i,j]
    M[i][3]=t[i]
bpy.data.objects.remove(lib,do_unlink=True)
newA=load(A_STL,"tmp"); newA.data.transform(M); newA.data.update()
oldR=bpy.data.objects["Pad_R"]; oldL=bpy.data.objects["Pad_L"]
oldR.data=newA.data; oldR.matrix_world=Matrix.Identity(4)
meL=newA.data.copy(); mirror_y(meL,MIRROR_Y); oldL.data=meL; oldL.matrix_world=Matrix.Identity(4)
bpy.data.objects.remove(newA,do_unlink=True)
bpy.ops.wm.save_mainfile(filepath=f"{ROOT}/scenes/rider-only.blend"); print("scene updated")
