import bpy, bmesh, sys
p=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=p); o=bpy.context.selected_objects[0]
me=o.data; V=[v.co for v in me.vertices]
bb=[(min(v[i] for v in V),max(v[i] for v in V)) for i in range(3)]
print(f"MESH {len(me.polygons):,} tris {len(V):,} verts")
for i,a in enumerate("XYZ"): print(f"  {a} {bb[i][0]:.4f}..{bb[i][1]:.4f}  size {bb[i][1]-bb[i][0]:.4f}")
bm=bmesh.new(); bm.from_mesh(me)
nm=sum(1 for e in bm.edges if not e.is_manifold); bd=sum(1 for e in bm.edges if e.is_boundary)
# shells
bm.faces.ensure_lookup_table(); seen=bytearray(len(bm.faces)); shells=[]
for f in bm.faces:
    if seen[f.index]: continue
    st=[f]; seen[f.index]=1; n=0
    while st:
        g=st.pop(); n+=1
        for e in g.edges:
            for h in e.link_faces:
                if not seen[h.index]: seen[h.index]=1; st.append(h)
    shells.append(n)
shells.sort(reverse=True)
print(f"  non-manifold edges {nm}, boundary edges {bd}, shells {len(shells)} (largest {shells[:5]}), signed vol {bm.calc_volume(signed=True):.5f}")
