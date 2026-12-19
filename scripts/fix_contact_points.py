"""Separate surfaces that touch along a micro-edge or at a point (e.g. plume strands):
collapse each edge shared by >2 faces, then give every face fan at a pinched vertex its
own copy of the vertex, nudged 5 um into its own surface.  usage: -- in.stl out.stl"""
import bpy, bmesh, sys
from mathutils import Vector
a=sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=a[0]); o=bpy.context.selected_objects[0]
b=bmesh.new(); b.from_mesh(o.data)
for it in range(6):
    bad=[e for e in b.edges if len(e.link_faces)>2]
    for e in bad:
        if e.is_valid: bmesh.ops.pointmerge(b,verts=list(e.verts),merge_co=(e.verts[0].co+e.verts[1].co)/2)
    bmesh.ops.dissolve_degenerate(b,dist=1e-7,edges=b.edges[:])
    b.normal_update(); pinched=[v for v in b.verts if not v.is_manifold and not v.is_boundary]
    n=0
    for v in pinched:
        faces=set(v.link_faces); fans=[]
        while faces:
            f=faces.pop(); fan={f}; st=[f]
            while st:
                g=st.pop()
                for e in g.edges:
                    if v in e.verts:
                        for h2 in e.link_faces:
                            if h2 in faces: faces.discard(h2); fan.add(h2); st.append(h2)
            fans.append(fan)
        if len(fans)<2: continue
        n+=1
        for fan in fans[1:]:
            nrm=sum((f.normal for f in fan),Vector()).normalized(); nv=b.verts.new(v.co-nrm*0.005)
            for f in list(fan):
                vs=[nv if w is v else w for w in f.verts]; b.faces.new(vs); 
            bmesh.ops.delete(b,geom=list(fan),context='FACES_ONLY')
        nrm=sum((f.normal for f in fans[0]),Vector()).normalized(); v.co-=nrm*0.005
    print(f"pass {it}: collapsed {len(bad)} contact edges, separated {n} pinched vertices")
    if not bad and not n: break
bmesh.ops.recalc_face_normals(b,faces=b.faces[:])
nm=sum(1 for e in b.edges if not e.is_manifold); bd=sum(1 for e in b.edges if e.is_boundary); pv=sum(1 for v in b.verts if not v.is_manifold)
b.to_mesh(o.data); b.free()
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=a[1],export_selected_objects=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=a[1]); o=bpy.context.selected_objects[0]
b=bmesh.new(); b.from_mesh(o.data)
print(f"CONTACTFIX before save: NM {nm} boundary {bd} pinched {pv}; after reload: tris {len(b.faces)} NM {sum(1 for e in b.edges if not e.is_manifold)} boundary {sum(1 for e in b.edges if e.is_boundary)} pinched {sum(1 for v in b.verts if not v.is_manifold)} volume {b.calc_volume(signed=True):.3f}")
