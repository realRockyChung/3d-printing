import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Fast mockup of the gold greave ornament: thin overlay solids on the legs (no booleans).
Writes exports/work/legs/mock_<panel>.stl (scene frame). Edit PLACE and rerun."""
import bpy, bmesh, sys, json, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB, cloud_motif as CM
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"; G=0.02
REG=json.load(open(f"{W}/regions.json"))
# panel: kind, scale, rotation deg, (du, dv) in the panel frame (u across the leg, v toward the knee/hip), relief height
PLACE=json.loads(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else {}
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
L=bpy.data.objects["Legs_Pose1"]; b=bmesh.new(); b.from_mesh(L.data); b.transform(L.matrix_world); bv=BVHTree.FromBMesh(b)
for name,(kind,sc,rot,off,H) in PLACE.items():
    R=REG[name]; c0,n,u,v=[np.array(R[k]) for k in ("c","n","u","v")]
    ext=3.6*sc/3.0 if kind=="shin" else 2.6*sc/1.5
    au=np.arange(off[0]-ext,off[0]+ext,G); av=np.arange(off[1]-ext,off[1]+ext,G); AU,AV=np.meshgrid(au,av,indexing="ij")
    h=np.full(AU.shape,np.nan)
    for i,a in enumerate(au):
        for j,bb in enumerate(av):
            loc,nor,fi,d=bv.ray_cast(Vector(c0+u*a+v*bb+n*3.0),Vector(-n))
            if loc is not None and d<5.0: h[i,j]=3.0-d
    rel,Sm=CM.greave_relief(kind,AU,AV,sc,rot,off,mirror_x=name.endswith("_R"),H=H,G=G)
    ok=Sm&~np.isnan(h); hh=np.nan_to_num(h)
    cm=ok[:-1,:-1]&ok[1:,:-1]&ok[:-1,1:]&ok[1:,1:]
    o,nm=HB.hf_solid(f"mock_{name}",c0,u,v,n,au,av,hh+rel+0.01,hh-0.10,cm)
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=f"{W}/mock_{name}.stl",export_selected_objects=True)
    print(f"{name}: {kind} scale {sc} -> {np.ptp(AU[ok]):.1f} x {np.ptp(AV[ok]):.1f} mm, off-surface cells {np.mean(Sm&np.isnan(h))/max(np.mean(Sm),1e-9)*100:.0f}%")
