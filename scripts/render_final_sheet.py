import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, bmesh, math, mathutils, numpy as np, os, glob
R=_ROOT
# ---- audit every print-set file
for p in sorted(glob.glob(f"{R}/exports/print-set/*.stl")):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=p); o=bpy.context.selected_objects[0]
    b=bmesh.new(); b.from_mesh(o.data); P=np.array([v.co[:] for v in b.verts])
    print(f"AUDIT {os.path.basename(p):42s} tris {len(b.faces):9,d} NM {sum(1 for e in b.edges if not e.is_manifold)} open {sum(1 for e in b.edges if e.is_boundary)} size {np.ptp(P,0).round(2)} vol {b.calc_volume(signed=True):8.2f}"); b.free()
# ---- coloured + on-bike renders
bpy.ops.wm.open_mainfile(filepath=f"{R}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
with bpy.data.libraries.load(f"{R}/scenes/rider-on-shamshir.blend") as (src,dst): dst.objects=[n for n in src.objects if n.startswith("Bike_")]
bikes=list(dst.objects)
for o in bikes: bpy.context.scene.collection.objects.link(o)
def mat(n,c):
    m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); return m
SIL=mat("silver",(0.80,0.80,0.82)); BIKE=mat("bike",(0.42,0.43,0.46)); GOLD=mat("gold",(0.90,0.66,0.16)); DARK=mat("lam",(0.22,0.04,0.04)); RED=mat("red",(0.62,0.05,0.05))
for o in bpy.data.objects:
    if o.type=='MESH': o.data.materials.clear(); o.data.materials.append(BIKE if o in bikes else SIL)
from mathutils.bvhtree import BVHTree
_lg=bpy.data.objects["Legs_Pose1"]; _ref=bpy.data.meshes.new("ref"); _b=bmesh.new()
bpy.ops.wm.stl_import(filepath=f"{R}/exports/work/legs/legs_debolt_world.stl"); _ro=bpy.context.selected_objects[0]; _b.from_mesh(_ro.data); _bv=BVHTree.FromBMesh(_b); bpy.data.objects.remove(_ro,do_unlink=True)
_lg.data.materials.clear(); _lg.data.materials.append(SIL); _lg.data.materials.append(GOLD); _MW=_lg.matrix_world; _n=0
for p in _lg.data.polygons:
    hit=_bv.find_nearest(_MW@p.center)
    if hit[0] is not None and hit[3]>0.035: p.material_index=1; _n+=1
print("FINAL gold faces on legs",_n)
import sys
MONO='--mono' in sys.argv
XB,XF,FL,ZTOP,ZHEM=-6.3,-2.1,0.60,-3.30,-10.50; TH=np.radians(17.0); X0=(XB+XF)/2
IVORY=mat("ivory",(0.86,0.84,0.76)); GREEN=mat("green",(0.10,0.36,0.16))
for n,fn in (("12_Tasset_LEFT","12_Tasset_LEFT_Lamellar"),("13_Tasset_RIGHT","13_Tasset_RIGHT_Lamellar")):
    bpy.ops.wm.stl_import(filepath=f"{R}/exports/print-set/{fn}.stl"); tmp=bpy.context.selected_objects[0]
    o=bpy.data.objects[n]; o.data=tmp.data; bpy.data.objects.remove(tmp,do_unlink=True); o.data.materials.clear(); [o.data.materials.append(m) for m in (IVORY,GOLD,GREEN,SIL)]
    for p in o.data.polygons:
        x,y,z=p.center; zo=z; dx=x-X0; dz=ZTOP-z; x=X0+dx*np.cos(TH)+dz*np.sin(TH); z=ZTOP-(dz*np.cos(TH)-dx*np.sin(TH))
        w=ZTOP-z; Lh=ZTOP-ZHEM; fl=FL*np.clip(w/Lh,0,1); pc=x-X0; hw=(XF-XB)/2+fl
        p.material_index=3 if MONO else (2 if w>Lh else (1 if (hw-pc<0.56 or Lh-w<0.52 or hw+pc<0.20 or (-3.90-zo)<0.40) else 0))
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.cavity_type='BOTH'; sh.color_type='MATERIAL'; sh.show_shadows=False
sc.world=bpy.data.worlds.new("w"); sc.world.color=(0.55,0.55,0.57); sc.render.film_transparent=False
sc.render.resolution_x=sc.render.resolution_y=1100
cd=bpy.data.cameras.new("c"); cd.type='ORTHO'; cam=bpy.data.objects.new("cam",cd); sc.collection.objects.link(cam); sc.camera=cam
def shot(tag,tgt,az,el,s,bike):
    for o in bikes: o.hide_render=not bike
    t=mathutils.Vector(tgt); a,e=math.radians(az),math.radians(el); cd.ortho_scale=s
    cam.location=t+mathutils.Vector((160*math.cos(a)*math.cos(e),160*math.sin(a)*math.cos(e),160*math.sin(e))); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=f"{R}/exports/preview/FINAL_{tag}.png"; bpy.ops.render.render(write_still=True)
shot("rider_front",(-2,0,0),0,8,38,False); shot("rider_3q",(-2,0,0),40,15,38,False); shot("rider_left",(-2,0,0),90,5,38,False); shot("rider_back3q",(-2,0,0),145,15,38,False)
shot("head_close",(-7.5,0,10),35,10,16,False); shot("pad_frontL",(-4,8,3),20,12,22,False); shot("pad_sideL",(-5.5,10,2.5),90,8,20,False); shot("pad_frontR",(-4,-8,3),-20,12,22,False); shot("pad_top",(-5,0,4),0,70,34,False); shot("legs_front",(5,0,-9),0,30,30,False); shot("legs_right",(7,-7,-9),-60,22,17,False); shot("legs_left",(7,7,-9),60,22,17,False); shot("legs_shinR",(5.9,-7.9,-8.6),-34.5,43.9,12,False); shot("legs_toeR",(12.0,-9.06,-12.0),-27.5,52.7,10,False); shot("legs_toeL",(12.0,9.06,-12.0),27.5,52.7,10,False); shot("legs_shinL",(5.9,7.9,-8.6),34.5,43.9,12,False)
shot("bike_3q",(8,0,-4),45,18,95,True); shot("bike_left",(8,0,-4),90,5,95,True); shot("bike_close",(0,0,-2),55,18,46,True)
print("FINAL ok")
