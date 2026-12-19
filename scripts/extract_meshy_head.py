"""Pull the head out of a Meshy bust: plane cut at ZB, keep only faces inside a
vertical cylinder (C,R) and in front of the back plane y<YB below Z0 (where it
touches collar/back plate), keep the piece connected to the seed, cap holes,
voxel-close. Then find yaw by left/right mirror symmetry of the helmet band.
usage: -- <in.stl> <out.stl> ZB Z0 cx,cy R YB"""
import bpy, bmesh, sys, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST=a[0],a[1]; ZB,Z0=float(a[2]),float(a[3])
cx,cy=[float(t) for t in a[4].split(",")]; R,YB=float(a[5]),float(a[6])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); o=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-4)
bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,ZB),plane_no=(0,0,1),clear_inner=True)
dead=[]
for f in bm.faces:
    c=f.calc_center_median()
    if c.z<Z0 and ((c.x-cx)**2+(c.y-cy)**2>R*R or c.y>YB): dead.append(f)
bmesh.ops.delete(bm,geom=dead,context='FACES')
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
# connected piece nearest seed (head centre)
seed=np.array([cx,cy,(ZB+Z0)/2]); bm.verts.ensure_lookup_table(); seen=np.zeros(len(bm.verts),bool); best=None
for v in bm.verts:
    if seen[v.index]: continue
    st=[v]; comp=[]; seen[v.index]=True
    while st:
        w=st.pop(); comp.append(w)
        for e in w.link_edges:
            u=e.other_vert(w)
            if not seen[u.index]: seen[u.index]=True; st.append(u)
    d=min(np.linalg.norm(np.array(w.co[:])-seed) for w in comp[::50] or comp)
    if best is None or d<best[0] or (abs(d-best[0])<1 and len(comp)>len(best[1])): best=(d,comp)
keep=set(best[1]); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context='VERTS')
bnd=[e for e in bm.edges if e.is_boundary]; print(f"kept {len(bm.faces):,} faces; {len(bnd)} open edges to cap")
bmesh.ops.holes_fill(bm,edges=bnd,sides=0); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
for it in range(4):   # strip faces on non-manifold edges / dangling fans and refill
    bad=[e for e in bm.edges if len(e.link_faces)>2]
    wire=[e for e in bm.edges if not e.link_faces]
    if wire: bmesh.ops.delete(bm,geom=wire,context='EDGES')
    if bad: bmesh.ops.delete(bm,geom=list({f for e in bad for f in e.link_faces}),context='FACES')
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bnd=[e for e in bm.edges if e.is_boundary]
    if bnd: bmesh.ops.holes_fill(bm,edges=bnd,sides=0); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    nm=sum(1 for e in bm.edges if not e.is_manifold); bd=sum(1 for e in bm.edges if e.is_boundary)
    print(f"  close pass {it+1}: NM {nm} boundary {bd} vol {bm.calc_volume(signed=True):.0f}")
    if nm==0 and bd==0: break
bm.to_mesh(o.data); bm.free()
bpy.ops.wm.stl_export(filepath=DST)
print('wrote open head piece')
