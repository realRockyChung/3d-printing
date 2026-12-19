import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Export the component parts for the concept-art rider as separate STLs.

User glues the parts, so nothing is merged. The only part that does not exist in
the library is the mirrored shoulder pad - both shipped pads are the same hand.
Mirroring inverts winding, so normals are recalculated before export.
"""
import bpy, bmesh, os, shutil

LIB=_ROOT+"/stl-library-final"
OUT=_ROOT+"/exports/print-set"
if os.path.isdir(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)

COPY=[  # straight copies, already correct
 ("01_Legs_Pose1.stl",        "Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 1.stl"),
 ("02_Torso_1.stl",           "Golden Keshig Rider Bodies/Golden Keshig Mk3 Torso 1.stl"),
 ("03_Head_2_crested.stl",    "Golden Keshig Heads/Golden Keshig Mk3 Head 2.stl"),
 ("04_Arm_Left.stl",          "Golden Keshig Rider Bodies/Control Arms For Pose 1 Golden Keshig/Golden Keshig Rider Mk3 Pose 1 Arm Left.stl"),
 ("05_Arm_Right.stl",         "Golden Keshig Rider Bodies/Control Arms For Pose 1 Golden Keshig/Golden Keshig Rider Mk3 Pose 1 Arm Right.stl"),
 ("06_Shoulderpad_A.stl",     "Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl"),
# ("08_BoltPistol_Hand.stl",   "Golden Keshig Bits And Weapons/Bolt Pistol With Hand.stl"),
# ("09_PowerSword.stl",        "Golden Keshig Bits And Weapons/WS Power Sword.stl"),
# ("10_PowerSword_Holster.stl","Golden Keshig Bits And Weapons/WS Power Sword Holster.stl"),
]
MIRROR=[("07_Shoulderpad_B_MIRRORED.stl",
         "Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl")]

for dst, rel in COPY:
    shutil.copy2(os.path.join(LIB, rel), os.path.join(OUT, dst))
    print(f"copied   {dst}")

bpy.ops.wm.read_factory_settings(use_empty=True)
for dst, rel in MIRROR:
    b=set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=os.path.join(LIB,rel), global_scale=1.0)
    ob=list(set(bpy.data.objects)-b)[0]
    me=ob.data
    bm=bmesh.new(); bm.from_mesh(me)
    for v in bm.verts: v.co.y = -v.co.y          # mirror in Y
    # Mirroring one axis inverts handedness, so winding must be reversed.
    # recalc_face_normals is NOT reliable here (multi-shell parts came out with
    # negative signed volume, i.e. inside-out).
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    for o in bpy.data.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active=ob
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT,dst), export_selected_objects=True,
                          global_scale=1.0, ascii_format=False)
    print(f"mirrored {dst}")
    bpy.data.objects.remove(ob,do_unlink=True); bpy.data.meshes.remove(me)

# verify every exported part
bpy.ops.wm.read_factory_settings(use_empty=True)
print(f"\n{'PART':<34}{'TRIS':>9}{'NM':>4}{'HOLE':>6}{'SHELL':>7}{'VOL mm3':>10}{'  X     Y     Z (mm)'}")
print("="*94)
bad=0
for f in sorted(os.listdir(OUT)):
    p=os.path.join(OUT,f)
    b=set(bpy.data.objects); bpy.ops.wm.stl_import(filepath=p, global_scale=1.0)
    ob=list(set(bpy.data.objects)-b)[0]; me=ob.data
    bm=bmesh.new(); bm.from_mesh(me)
    nm=sum(1 for e in bm.edges if not e.is_manifold)
    bd=sum(1 for e in bm.edges if e.is_boundary)
    vol=bm.calc_volume(signed=True)
    seen=set(); ns=0
    for f0 in bm.faces:
        if f0.index in seen: continue
        ns+=1; st=[f0]
        while st:
            x=st.pop()
            if x.index in seen: continue
            seen.add(x.index)
            for e in x.edges:
                for g in e.link_faces:
                    if g.index not in seen: st.append(g)
    bm.free()
    vs=[v.co for v in me.vertices]
    dims=(max(v.x for v in vs)-min(v.x for v in vs),
          max(v.y for v in vs)-min(v.y for v in vs),
          max(v.z for v in vs)-min(v.z for v in vs))
    if nm or bd or vol<=0: bad+=1
    print(f"{f:<34}{len(me.polygons):>9,}{nm:>4}{bd:>6}{ns:>7}{vol:>10.1f}"
          f"  {dims[0]:5.2f} {dims[1]:5.2f} {dims[2]:5.2f}")
    bpy.data.objects.remove(ob,do_unlink=True); bpy.data.meshes.remove(me)
print("="*94)
print("ALL PARTS WATERTIGHT + CORRECTLY WOUND (shells>1 = separate closed solids, fine)" if bad==0
      else f"{bad} PART(S) NEED ATTENTION")
print(f"-> {OUT}")
