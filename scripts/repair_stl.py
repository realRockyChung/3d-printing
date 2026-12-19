"""Close small decimation defects: merge near-coincident verts, drop faces on
edges shared by >2 faces, fill the resulting small holes, re-verify."""
import bpy, bmesh, sys
for path in sys.argv[sys.argv.index("--")+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=path); o=bpy.context.selected_objects[0]
    bm=bmesh.new(); bm.from_mesh(o.data)
    def stats():
        return (sum(1 for e in bm.edges if not e.is_manifold), sum(1 for e in bm.edges if e.is_boundary))
    before=stats()
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5)
    for _ in range(4):
        bad=[e for e in bm.edges if len(e.link_faces)>2]
        if bad: bmesh.ops.delete(bm,geom=list({f for e in bad for f in e.link_faces}),context='FACES')
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
        bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=64)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
        if stats()==(0,0): break
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    vol=bm.calc_volume(signed=True)
    if vol<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:]); vol=-vol
    after=stats(); bm.to_mesh(o.data); bm.free()
    bpy.ops.wm.stl_export(filepath=path)
    print(f"REPAIR {path.split('/')[-1]}: NM/boundary {before} -> {after}, vol {vol:+.1f} mm3")
