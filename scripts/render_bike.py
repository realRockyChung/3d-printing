import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
import bpy, bmesh, os, json, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; LIB=f"{ROOT}/stl-library-final/Shamshir Jetbike"
fit=json.load(open(f"{ROOT}/scripts/bike_fit.json")); t=Vector(fit["bike_offset"])
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.blend")
BIKE={"Bike_Front":"Shamshir Jetbike Front fixed.stl","Bike_Mid":"Shamshir Jetbike Mid fixed(with hole).stl",
      "Bike_Back":"Shamshir Jetbike Back fixed.stl","Bike_Control":"Shamshir Jetbike Control fixed.stl"}
bikes=[]
for n,f in BIKE.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(LIB,f)); o=bpy.context.selected_objects[0]; o.name=n; o.location=t; bikes.append(o)
bpy.context.view_layer.update()
def bvh(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.normal_update(); return BVHTree.FromBMesh(bm)
bv={o.name:bvh(o) for o in bikes}
# seat: rays down from the rider's lowest points (between the thighs = crotch/seat)
legs=bpy.data.objects["Legs_Pose1"]; L=[legs.matrix_world@v.co for v in legs.data.vertices]
seat=[p for p in L if abs(p.y-0.17)<3.0 and p.x<2]; zs=min(p.z for p in seat)
seat=[p for p in seat if p.z<zs+1.0]
g=[]
for p in seat[::5]:
    hs=[b.ray_cast(p,Vector((0,0,-1)),20) for b in bv.values()]; hs=[h[3] for h in hs if h[0]]
    if hs: g.append(min(hs))
# penetration per rider part
def pen(o):
    P=[o.matrix_world@v.co for v in o.data.vertices][::10]; n=0; dmax=0
    for p in P:
        for b in bv.values():
            loc,nor,i,d=b.find_nearest(p)
            if loc and (p-loc).dot(nor)<0 and d<8: n+=1; dmax=max(dmax,d); break
    return n/len(P)*100,dmax
print(f"SEAT  lowest seat point Z {zs:.2f}; gap down to bike: "+(f"min {min(g):.2f} / median {sorted(g)[len(g)//2]:.2f} mm" if g else "no bike below"))
for n in ("Legs_Pose1","Torso_1","Arm_L","Arm_R","Pad_R","Pad_L","Tabard","Head_2"):
    o=bpy.data.objects.get(n)
    if o: c,d=pen(o); print(f"CLASH {n:11s} {c:5.2f}% of verts inside bike, deepest {d:.2f} mm")
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.show_object_outline=True; sh.color_type='OBJECT'
for o in bpy.data.objects:
    if o.type=='MESH': o.color=(0.80,0.80,0.80,1) if o.name.startswith("Bike") else (0.55,0.68,0.85,1)
bpy.data.objects["Tabard"].color=(0.85,0.68,0.25,1)
cam=bpy.data.objects["View_Camera"]; sc.camera=cam
C=Vector((16,0,-4))
for v,(d,r,s) in {"side":((0,-1,0),(90,0,0),105),"three_q":((1,-1,0.75),(60,0,45),105),
                  "front":((1,0,0),(90,0,90),70),"rider_close":((1,-1,0.6),(64,0,45),45)}.items():
    c=C if v!="rider_close" else Vector((2,0,0))
    cam.location=c+Vector(d).normalized()*200; cam.rotation_euler=tuple(math.radians(a) for a in r)
    cam.data.ortho_scale=s; cam.data.clip_end=1000
    sc.render.resolution_x=1100 if v!="rider_close" else 800; sc.render.resolution_y=700 if v!="rider_close" else 800
    sc.render.filepath=f"{ROOT}/exports/preview/BIKE_{v}.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/scenes/rider-on-shamshir.blend"); print("saved")
