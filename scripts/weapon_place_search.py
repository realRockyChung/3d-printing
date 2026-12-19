import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Search stowed positions for the sheathed sword (left hip) and the bare bolt pistol (right side) on the seated rider:
both hands are on the handlebars, so the weapons are carried, not held. For every candidate pose the part is tested against
every rider part and the bike (inside test + nearest distance). Writes scripts/weapon_poses.json (best pose per weapon)."""
import bpy, bmesh, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=_ROOT
bpy.ops.wm.open_mainfile(filepath=f"{R}/scenes/rider-printset.blend")
with bpy.data.libraries.load(f"{R}/scenes/rider-on-shamshir.blend") as (s_,d_): d_.objects=[n for n in s_.objects if n.startswith("Bike_")]
for o in d_.objects: bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
OBS={}
def add(name,objs):
    bm=bmesh.new()
    for o in objs:
        me=o.data.copy(); me.transform(o.matrix_world); bm.from_mesh(me)
    P=np.array([v.co[:] for v in bm.verts][::25]); OBS[name]=(BVHTree.FromBMesh(bm),P.min(0),P.max(0))
add("bike",d_.objects)
for o in bpy.data.objects:
    if o.type=='MESH' and not o.name.startswith("Bike_"): add(o.name,[o])
print("WS obstacles:",list(OBS),flush=True)
body=BVHTree.FromBMesh((lambda bm:[bm.from_mesh((lambda m:(m.transform(bpy.data.objects[n].matrix_world),m)[1])(bpy.data.objects[n].data.copy())) for n in ("Legs_Pose1","Torso_1")] and bm)(bmesh.new()))
RD=[Vector(d).normalized() for d in ((0.31,0.52,0.79),(-0.6,0.3,0.74),(0.2,-0.9,0.38))]
def inside(bv,p):
    odd=0
    for d in RD:
        q=Vector(p); k=0
        for _ in range(200):
            h=bv.ray_cast(q,d)
            if h[0] is None: break
            k+=1; q=h[0]+d*1e-4
        odd+=k%2
    return odd>=2
def test(W,free):
    """W: world points of the part; free: mask of points that should be clear (away from the attachment). -> (n inside, min gap of free pts, min gap of all, who)"""
    lo,hi=W.min(0)-1.5,W.max(0)+1.5; nin=0; gfree=9.0; gall=9.0; who=""
    for name,(bv,blo,bhi) in OBS.items():
        if (blo>hi).any() or (bhi<lo).any(): continue
        for i,p in enumerate(W):
            loc,nor,fi,d=bv.find_nearest(Vector(p),1.5)
            if loc is None: continue
            if d>0.02 and inside(bv,p): nin+=1; who=name
            else:
                gall=min(gall,d)
                if free[i] and d<gfree: gfree=d; who=who or name
    return nin,gfree,gall,who
def loadpart(path,n=500):
    bpy.ops.wm.stl_import(filepath=path); o=bpy.context.selected_objects[0]; P=np.array([v.co[:] for v in o.data.vertices]); bpy.data.objects.remove(o,do_unlink=True)
    return P,P[np.random.default_rng(1).choice(len(P),n,replace=False)]
def frame(t,out):
    t=np.array(t)/np.linalg.norm(t); m=np.array(out,float); m=m-(m@t)*t; m/=np.linalg.norm(m); u=-t; s=np.cross(m,u); return s,m,u
res={}
# ---------- sheathed sword, left hip: local z = long axis (hilt at +z), local y = thickness ----------
Pf,Ps=loadpart(f"{R}/exports/print-set/10_PowerSword_Holster.stl"); zs=np.linspace(Pf[:,2].min(),Pf[:,2].max(),60)
wid=[np.ptp(Pf[np.abs(Pf[:,2]-z)<0.4,0]) if (np.abs(Pf[:,2]-z)<0.4).any() else 0 for z in zs]; zg=zs[int(np.argmax(wid))]; C=np.array([Pf[:,0].mean(),(Pf[:,1].min()+Pf[:,1].max())/2,zg-1.2])
print(f"WS sword: z {Pf[:,2].min():.1f}..{Pf[:,2].max():.1f}, crossguard at z {zg:.1f}, thickness {np.ptp(Pf[:,1]):.2f}; mouth anchor {C.round(2)}",flush=True)
best=[]
for ax in (-4.5,-6.0,-7.5):
    for az in (-3.4,-4.4,-5.4):
        h=body.ray_cast(Vector((ax,30,az)),Vector((0,-1,0)))
        if h[0] is None: continue
        for pitch in (15,30,45,60):
            for yaw in (0,15,30):
                ph,ps=np.radians(pitch),np.radians(yaw); t=(-np.cos(ph)*np.cos(ps),np.cos(ph)*np.sin(ps),-np.sin(ph)); s_,m,u=frame(t,(0,1,0)); L=Ps-C; free=np.abs(L[:,2])>4.0
                for off in np.arange(1.5,7.01,0.5):               # push outward until nothing is inside
                    A=np.array([ax,h[0].y+off,az]); W=A+L[:,[0]]*s_+L[:,[1]]*m+L[:,[2]]*u; nin,gf,ga,who=test(W,free)
                    if nin==0: break
                best.append((nin,off,ga,pitch,yaw,A.tolist(),off,who,gf)); print("WS sword pose: anchor x %.1f z %.1f pitch %d yaw %d -> off %.1f inside %d, free gap %.2f, touch gap %.2f, world box %s %s"%(ax,az,pitch,yaw,off,nin,gf,ga,W.min(0).round(1),W.max(0).round(1)),flush=True)
best.sort(key=lambda b:(b[0],b[1],b[2]))
for b in best[:8]: print("WS sword cand: inside %d, free gap %.2f, touch gap %.2f, pitch %d yaw %d anchor %s off %.1f (%s)"%(b[0],b[8],b[2],b[3],b[4],np.round(b[5],2),b[6],b[7]),flush=True)
print("WS sword: poses tried %d, with nothing inside %d"%(len(best),sum(1 for b in best if b[0]==0)),flush=True)
b=best[0]; res["sword"]={"anchor":b[5],"pitch":b[3],"yaw":b[4],"local_anchor":C.tolist(),"inside":b[0],"free_gap":b[8]}
# ---------- bare bolt pistol, right side: local y = thickness ----------
Pf,Ps=loadpart(f"{R}/stl-library-final/Golden Keshig Bits And Weapons/Bolt Pistol No Hand.stl"); C=(Pf.min(0)+Pf.max(0))/2
print(f"WS pistol: size {np.ptp(Pf,0).round(2)}",flush=True); best=[]
for ax in np.arange(-8.0,1.1,1.5):
    for az in np.arange(-8.5,-3.4,1.25):
        h=body.ray_cast(Vector((ax,-30,az)),Vector((0,1,0)))
        if h[0] is None or h[1].y>-0.6: continue
        for rot in (0,90,180,270):
            a=np.radians(rot); u=np.array([np.sin(a),0,np.cos(a)]); m=np.array([0,-1.0,0]); s_=np.cross(m,u); L=Ps-C; free=L[:,1]>0.3
            for off in np.arange(0.2,4.01,0.4):
                A=np.array([ax,h[0].y-np.ptp(Pf[:,1])/2-off,az]); W=A+L[:,[0]]*s_+L[:,[1]]*m+L[:,[2]]*u; nin,gf,ga,who=test(W,free)
                if nin==0: break
            best.append((nin,off,ga,rot,0,A.tolist(),off,who,gf)); print("WS pistol pose: anchor x %.1f z %.1f rot %d -> off %.1f inside %d, free gap %.2f, touch gap %.2f"%(ax,az,rot,off,nin,gf,ga),flush=True)
best.sort(key=lambda b:(b[0],b[1],b[2]))
for b in best[:8]: print("WS pistol cand: inside %d, free gap %.2f, touch gap %.2f, rot %d anchor %s (%s)"%(b[0],b[8],b[2],b[3],np.round(b[5],2),b[7]),flush=True)
print("WS pistol: poses tried %d, with nothing inside %d"%(len(best),sum(1 for b in best if b[0]==0)),flush=True)
b=best[0]; res["pistol"]={"anchor":b[5],"rot":b[3],"local_anchor":C.tolist(),"inside":b[0],"free_gap":b[8]}
json.dump(res,open(f"{R}/scripts/weapon_poses.json","w"),indent=1); print("WS done",flush=True)
