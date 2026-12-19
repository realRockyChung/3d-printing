import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Seat the rider on the Shamshir: move the bike so the handlebar grips land in
the rider's hands, then fine-search a small offset that minimises rider-bike
interpenetration while keeping hands on grips. Reports clearances.
(The Scimitar itself is not in the library; this checks against the Shamshir.)
"""
import bpy, bmesh, os, itertools, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; LIB=f"{ROOT}/stl-library-final/Shamshir Jetbike"
BIKE={"Bike_Front":"Shamshir Jetbike Front fixed.stl","Bike_Mid":"Shamshir Jetbike Mid fixed(with hole).stl",
      "Bike_Back":"Shamshir Jetbike Back fixed.stl","Bike_Control":"Shamshir Jetbike Control fixed.stl"}
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-only.before-padtilt.blend")
for n,f in BIKE.items():
    bpy.ops.wm.stl_import(filepath=os.path.join(LIB,f)); o=bpy.context.selected_objects[0]; o.name=n
def W(o): return [o.matrix_world@v.co for v in o.data.vertices]
def cen(P): return Vector([sum(p[i] for p in P)/len(P) for i in range(3)])

ctl=W(bpy.data.objects["Bike_Control"]); cy=cen(ctl).y
gripL=cen([p for p in ctl if p.y-cy> 8]); gripR=cen([p for p in ctl if p.y-cy<-8])
hands={}
for n in ("Arm_L","Arm_R"):
    P=W(bpy.data.objects[n]); xm=max(p.x for p in P); hands[n]=cen([p for p in P if p.x>xm-3.0])
handY=sorted(hands.values(),key=lambda v:v.y)
grips=sorted([gripL,gripR],key=lambda v:v.y)
print(f"grip span {grips[1].y-grips[0].y:.2f} mm   hand span {handY[1].y-handY[0].y:.2f} mm")
t0=((handY[0]-grips[0])+(handY[1]-grips[1]))/2

rider=[bpy.data.objects[n] for n in ("Legs_Pose1","Torso_1","Arm_L","Arm_R","Head_2") if n in bpy.data.objects]
samp=[]; 
for o in rider: samp+=W(o)[::15]
def bvh_of(o,t):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(Matrix.Translation(t)@o.matrix_world); bm.normal_update()
    return BVHTree.FromBMesh(bm)
bikes=[bpy.data.objects[n] for n in BIKE]
def score(t):
    bv=[bvh_of(o,t) for o in bikes]; inside=0; deep=0.0
    for p in samp:
        for b in bv:
            loc,nor,i,d=b.find_nearest(p)
            if loc is not None and (p-loc).dot(nor)<0 and d<6: inside+=1; deep=max(deep,d); break
    g=((handY[0]-(grips[0]+t)).length+(handY[1]-(grips[1]+t)).length)/2
    return inside/len(samp), deep, g
best=None
for d in itertools.product([-1.5,-0.75,0,0.75,1.5],[0],[-1.5,-0.75,0,0.75,1.5]):
    t=t0+Vector(d); c,dp,g=score(t); s=-c*100-0.6*g
    if best is None or s>best[0]: best=(s,t,c,dp,g)
s,t,c,dp,g=best
for o in bikes: o.location=t
print(f"BIKE OFFSET {tuple(round(x,2) for x in t)}")
print(f"hand->grip mean distance {g:.2f} mm   rider verts inside bike {c*100:.2f}%   deepest {dp:.2f} mm")
# seat clearance: rays straight down from the legs' underside onto the bike
bvm=[bvh_of(o,Vector()) for o in bikes]
legs=W(bpy.data.objects["Legs_Pose1"]); zmin=min(p.z for p in legs)
under=[p for p in legs if p.z<zmin+3.0][::20]; gaps=[]
for p in under:
    hs=[b.ray_cast(p,Vector((0,0,-1)),15) for b in bvm]; hs=[h[3] for h in hs if h[0] is not None]
    if hs: gaps.append(min(hs))
if gaps: print(f"legs underside -> bike below: min {min(gaps):.2f}  median {sorted(gaps)[len(gaps)//2]:.2f} mm  ({len(gaps)}/{len(under)} rays hit)")
mid=W(bpy.data.objects["Bike_Mid"])
print(f"Mid top Z {max(p.z for p in mid):.2f}   legs bottom Z {zmin:.2f}   bike X {min(p.x for o in bikes for p in W(o)):.1f}..{max(p.x for o in bikes for p in W(o)):.1f}")
cam=bpy.data.objects["View_Camera"]; sc=bpy.context.scene; sc.camera=cam
sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.show_object_outline=True
sh.color_type='OBJECT'
for o in bpy.data.objects:
    if o.type=='MESH': o.color=(0.78,0.78,0.78,1) if o.name.startswith("Bike") else (0.55,0.68,0.85,1)
sc.render.resolution_x=1000; sc.render.resolution_y=700; cam.data.ortho_scale=110
for v,(l,r) in {"side":((0,-200,0),(90,0,0)),"three_q":((150,-150,90),(65,0,45)),"front":((200,0,0),(90,0,90))}.items():
    cam.location=Vector(l)+Vector((t.x+10,0,t.z+20 if v!="front" else 0)) if v=="side" else Vector(l); cam.rotation_euler=tuple(math.radians(a) for a in r)
    sc.render.filepath=f"{ROOT}/exports/preview/BIKE_{v}.png"; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=f"{ROOT}/scenes/rider-on-shamshir.blend")
json.dump({"bike_offset":list(t),"hand_grip_mm":g,"inside_pct":c*100,"deepest_mm":dp},open(f"{ROOT}/scripts/bike_fit.json","w"),indent=1)
print("saved scenes/rider-on-shamshir.blend")
