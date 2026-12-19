"""Rebuild a mesh watertight: keep the largest shell, voxel-remesh at VOXEL mm
(below a 35 um print pixel), decimate to TARGET tris, verify. Writes A, then B
as A's Y-mirror. usage: -- <A.stl> <B.stl> [voxel_mm] [target_tris]"""
import bpy, bmesh, sys
a=sys.argv[sys.argv.index("--")+1:]; A,B=a[0],a[1]
VOXEL=float(a[2]) if len(a)>2 else 0.018; TARGET=int(a[3]) if len(a)>3 else 600000
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=A); o=bpy.context.selected_objects[0]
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
shells.sort(key=len,reverse=True)
drop=[f for s in shells[1:] for f in s]
if drop: bmesh.ops.delete(bm,geom=drop,context='FACES'); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
vol0=bm.calc_volume(signed=True); bm.to_mesh(o.data); bm.free()
print(f"kept largest shell; dropped {len(shells)-1} fragment(s), {len(drop)} faces; vol {vol0:+.2f}")
bpy.context.view_layer.objects.active=o
r=o.modifiers.new("vox",'REMESH'); r.mode='VOXEL'; r.voxel_size=VOXEL; r.use_smooth_shade=False
bpy.ops.object.modifier_apply(modifier="vox"); n=len(o.data.polygons)
print(f"voxel {VOXEL*1000:.0f} um -> {n:,} faces")
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
n=len(o.data.polygons)
if n>TARGET:
    d=o.modifiers.new("dec",'DECIMATE'); d.ratio=TARGET/n; bpy.ops.object.modifier_apply(modifier="dec")
def check(me):
    b=bmesh.new(); b.from_mesh(me)
    s=(sum(1 for e in b.edges if not e.is_manifold), sum(1 for e in b.edges if e.is_boundary), b.calc_volume(signed=True), len(b.faces)); b.free(); return s
# STL stores float32: verts closer than ~1e-5 mm merge on re-import and tear the
# mesh. Merge them now (and dissolve the slivers) so the file round-trips clean.
for _ in range(3):
    b=bmesh.new(); b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-4)
    bmesh.ops.dissolve_degenerate(b,dist=1e-4,edges=b.edges[:])
    bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3])
    b.to_mesh(o.data); b.free()
nm,bd,vol,nf=check(o.data); print(f"A: {nf:,} tris NM {nm} boundary {bd} vol {vol:+.2f} mm3 (before {vol0:+.2f})")
bpy.ops.wm.stl_export(filepath=A)
b=bmesh.new(); b.from_mesh(o.data); ys=[v.co.y for v in b.verts]; cy=(min(ys)+max(ys))/2
for v in b.verts: v.co.y=2*cy-v.co.y
bmesh.ops.reverse_faces(b,faces=b.faces[:]); b.to_mesh(o.data); b.free()
bpy.ops.wm.stl_export(filepath=B)
for p,tag in ((A,"A"),(B,"B")):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=p); q=bpy.context.selected_objects[0]
    nm,bd,vol,nf=check(q.data); V=[v.co for v in q.data.vertices]
    s=[max(v[i] for v in V)-min(v[i] for v in V) for i in range(3)]
    print(f"VERIFY {tag}: {nf:,} tris NM {nm} boundary {bd} vol {vol:+.2f} mm3 size {s[0]:.2f} x {s[1]:.2f} x {s[2]:.2f}")
