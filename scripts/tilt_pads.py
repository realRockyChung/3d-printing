import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Pitch pauldrons FORWARD with the upper arm (per the Warhammer Community Scimitar photo),
pivoting about the shoulder joint, then search translation so the cup sits on
top of the shoulder.  Earlier attempts used the opposite rotation sign, which
tipped the face downward.

usage: blender -b --python tilt_pads.py -- sweep 20 30 40
       blender -b --python tilt_pads.py -- apply 30
"""
import bpy, bmesh, math, sys, os, itertools, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT=_ROOT
SRC=f"{ROOT}/scenes/rider-only.before-padtilt.blend"
DST=f"{ROOT}/scenes/rider-only.blend"
OUTD=f"{ROOT}/exports/preview"
MIRROR_Y=0.166
args=sys.argv[sys.argv.index("--")+1:]; mode=args[0]; thetas=[float(a) for a in args[1:]]

def wbm(o):
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    if o.matrix_world.determinant()<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    bm.normal_update(); return bm

def fit(theta):
    bpy.ops.wm.open_mainfile(filepath=SRC)
    pad=bpy.data.objects["Pad_R"]; arm=bpy.data.objects["Arm_L"]; tor=bpy.data.objects["Torso_1"]
    bm_arm,bm_tor=wbm(arm),wbm(tor)
    bvh_arm,bvh_tor=BVHTree.FromBMesh(bm_arm),BVHTree.FromBMesh(bm_tor)
    pv=[pad.matrix_world@v.co for v in pad.data.vertices]
    side=1 if sum(v.y for v in pv)/len(pv)>MIRROR_Y else -1
    av=[v.co.copy() for v in bm_arm.verts]
    axmin=min(v.x for v in av); zmid=(min(v.z for v in av)+max(v.z for v in av))/2
    cells={}
    for v in av:
        if v.x<axmin+6 and v.z>zmid:
            k=(round(v.x*2),round(v.y*2))
            if k not in cells or v.z>cells[k].z: cells[k]=v
    shoulder=list(cells.values())
    joint=Vector([sum(p[i] for p in shoulder)/len(shoulder) for i in range(3)])
    # PITCH forward about Y so the rim follows the upper arm toward the elbow (+X is forward).
    # Ry(b) maps (0,0,-1) -> (-sin b,0,-cos b); rim swings to +X when b = -pitch.
    R=Matrix.Translation(joint)@Matrix.Rotation(math.radians(-theta),4,'Y')@Matrix.Translation(-joint)
    base=[R@p for p in pv]
    samp=base[::12]
    # pad BVH in rotated pose
    bm_pad=wbm(pad); bm_pad.transform(R); bvh_pad=BVHTree.FromBMesh(bm_pad)
    def inside(bvh,p):
        loc,nor,i,d=bvh.find_nearest(p); return loc is not None and (p-loc).dot(nor)<0 and d<3
    best=None
    for dx,dy,dz in itertools.product([x*0.5 for x in range(-4,5)],[y*0.5 for y in range(-3,4)],[z*0.5 for z in range(-4,5)]):
        t=Vector((dx,dy,dz))
        clash=sum(1 for s in samp if inside(bvh_arm,s+t) or inside(bvh_tor,s+t))/len(samp)
        hits=0;gaps=[]
        for p in shoulder:
            loc,nor,i,d=bvh_pad.ray_cast(p-t,Vector((0,0,1)),3.0)
            if loc is not None: hits+=1;gaps.append(d)
        cover=hits/len(shoulder); gap=sum(gaps)/len(gaps) if gaps else 3
        sc=cover-4*clash-0.08*gap
        if best is None or sc>best[0]: best=(sc,cover,clash,gap,t)
    sc,cover,clash,gap,t=best
    M=Matrix.Translation(t)@R
    print(f"THETA {theta:>4.0f}: side {side:+d} joint ({joint.x:.2f},{joint.y:.2f},{joint.z:.2f}) "
          f"move ({t.x:+.1f},{t.y:+.1f},{t.z:+.1f})  cover {cover:.2f} clash {clash:.3f} gap {gap:.2f}")
    # apply to Pad_R, rebuild Pad_L as mirror
    pad.data.transform(pad.matrix_world); pad.matrix_world=Matrix.Identity(4)
    pad.data.transform(M); pad.data.update()
    L=bpy.data.objects["Pad_L"]; me=pad.data.copy(); L.data=me; L.matrix_world=Matrix.Identity(4)
    b=bmesh.new(); b.from_mesh(me)
    for v in b.verts: v.co.y=2*MIRROR_Y-v.co.y
    bmesh.ops.reverse_faces(b,faces=b.faces[:]); b.to_mesh(me); b.free()
    return dict(theta=theta,move=list(t),joint=list(joint),cover=cover,clash=clash,gap=gap)

def render(tag):
    sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
    sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True; sh.show_object_outline=True
    sh.color_type='OBJECT'
    for o in bpy.data.objects:
        if o.type=='MESH': o.color=(0.62,0.62,0.62,1)
    for n in ("Pad_R","Pad_L"): bpy.data.objects[n].color=(0.55,0.68,0.85,1)
    tb=bpy.data.objects.get("Tabard")
    if tb: tb.color=(0.85,0.68,0.25,1)
    cam=bpy.data.objects["View_Camera"]; sc.camera=cam; cam.data.ortho_scale=34
    sc.render.resolution_x=720; sc.render.resolution_y=760
    for v,(l,r) in {"front":((80,0.17,2),(90,0,90)),"three_q":((55,-55,30),(66,0,45))}.items():
        cam.location=l; cam.rotation_euler=tuple(math.radians(a) for a in r)
        sc.render.filepath=os.path.join(OUTD,f"PT_{tag}_{v}.png"); bpy.ops.render.render(write_still=True)

if mode=="sweep":
    for th in thetas:
        fit(th); render(f"{int(th):02d}")
elif mode=="apply":
    info=fit(thetas[0]); render("FINAL")
    bpy.ops.wm.save_as_mainfile(filepath=DST)
    json.dump(info,open(f"{ROOT}/scripts/pad_tilt.json","w"),indent=1)
    print("saved",DST)
