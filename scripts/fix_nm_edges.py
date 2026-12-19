"""Fix non-manifold contact edges (4 faces on one edge): split them and nudge the
duplicated vertices 3 um apart along their own normals. usage: -- files..."""
import bpy, bmesh, sys
for p in sys.argv[sys.argv.index("--")+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=p); o=bpy.context.selected_objects[0]
    b=bmesh.new(); b.from_mesh(o.data)
    for it in range(4):
        bad=[e for e in b.edges if len(e.link_faces)>2]
        nmv=[v for v in b.verts if not v.is_manifold and not v.is_boundary]
        if not bad and not nmv: break
        if bad: bmesh.ops.split_edges(b,edges=bad)
        nmv=[v for v in b.verts if not v.is_manifold]
        if nmv: bmesh.ops.split_edges(b,edges=list({e for v in nmv for e in v.link_edges if not e.is_manifold}),verts=nmv,use_verts=True)
        b.normal_update()
        for v in b.verts:
            if v.is_boundary or not v.is_manifold:
                pass
        # nudge verts that share a position with another vert
        from mathutils.kdtree import KDTree
        cand=[v for v in b.verts if any(len(e.link_faces)<2 for e in v.link_edges) or True]
        kd=KDTree(len(b.verts)); [kd.insert(v.co,i) for i,v in enumerate(b.verts)]; kd.balance()
        vs=list(b.verts); moved=set()
        for e in [e for e in b.edges if e.is_boundary]:
            for v in e.verts:
                if v.index in moved: continue
                for co,i,d in kd.find_range(v.co,1e-6):
                    if i!=v.index: v.co+=v.normal*0.003; moved.add(v.index); break
        b.verts.index_update()
    nm=sum(1 for e in b.edges if not e.is_manifold); bd=sum(1 for e in b.edges if e.is_boundary)
    b.to_mesh(o.data); b.free()
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=p,export_selected_objects=True)
    print(f"{p.split('/')[-1]}: NM {nm} boundary {bd}")
