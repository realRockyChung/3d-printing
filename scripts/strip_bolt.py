import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Remove the White Scars lightning-bolt emblem from the shoulder pad.
The bolt is its own closed shell sitting on the dome, so deleting that shell
leaves the dome intact underneath. Then render the bare face from +Y (outside)
with a known ortho scale so image px map to mm."""
import bpy, bmesh, math
ROOT=_ROOT
SRC=f"{ROOT}/stl-library-final/Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=SRC); o=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
seen=set(); shells=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; seen.add(f.index); comp=[]
    while st:
        g=st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    shells.append(comp)
for i,c in enumerate(shells):
    V={v for f in c for v in f.verts}; P=[v.co for v in V]
    bb=[(min(p[k] for p in P),max(p[k] for p in P)) for k in range(3)]
    print(f"SHELL {i}: {len(c):6d} faces  X {bb[0][0]:.2f}..{bb[0][1]:.2f}  Y {bb[1][0]:.2f}..{bb[1][1]:.2f}  Z {bb[2][0]:.2f}..{bb[2][1]:.2f}")
shells.sort(key=len)
bolt=shells[0]
bmesh.ops.delete(bm,geom=bolt,context='FACES')
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
nm=sum(1 for e in bm.edges if not e.is_manifold); vol=bm.calc_volume(signed=True)
bm.to_mesh(o.data); bm.free()
print(f"PLAIN PAD: removed bolt ({len(bolt)} faces); NM {nm}; vol {vol:.1f} mm3")
bpy.ops.wm.stl_export(filepath=f"{ROOT}/exports/work/pad_plain.stl")
V=[v.co for v in o.data.vertices]
bb=[(min(p[k] for p in V),max(p[k] for p in V)) for k in range(3)]
cx,cz=(bb[0][0]+bb[0][1])/2,(bb[2][0]+bb[2][1])/2
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'
sh=sc.display.shading; sh.light='STUDIO'; sh.show_cavity=True
sc.render.resolution_x=800; sc.render.resolution_y=800
cd=bpy.data.cameras.new("c"); cd.type='ORTHO'; cd.ortho_scale=14.0
cam=bpy.data.objects.new("c",cd); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(cx,60,cz); cam.rotation_euler=(math.radians(90),0,math.radians(180))
sc.render.filepath=f"{ROOT}/exports/preview/PAD_plain_face.png"; bpy.ops.render.render(write_still=True)
print(f"FACE RENDER: 800px = 14.0 mm; centre px (400,400) = X {cx:.3f} Z {cz:.3f}; image-right = -X; pad X {bb[0][0]:.2f}..{bb[0][1]:.2f} Z {bb[2][0]:.2f}..{bb[2][1]:.2f}")
