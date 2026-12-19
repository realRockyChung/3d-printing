"""Cut a Meshy mesh with a plane and keep the connected piece nearest a seed
point, capping the cut flat. usage: -- <in.stl> <out.stl> <plane z> <keep above|below> <seed x,y,z>"""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index("--")+1:]; SRC,DST,Z,SIDE=a[0],a[1],float(a[2]),a[3]; seed=Vector([float(t) for t in a[4].split(",")])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); o=bpy.context.selected_objects[0]
bm=bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-4)
nz=Vector((0,0,1 if SIDE=="above" else -1))
r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,Z),plane_no=nz,clear_inner=True)
# connected pieces
bm.verts.ensure_lookup_table(); seen=set(); parts=[]
for v in bm.verts:
    if v.index in seen: continue
    stack=[v]; comp=[]; seen.add(v.index)
    while stack:
        w=stack.pop(); comp.append(w)
        for e in w.link_edges:
            u=e.other_vert(w)
            if u.index not in seen: seen.add(u.index); stack.append(u)
    parts.append(comp)
def score(c):
    P=np.array([v.co[:] for v in c]); return np.min(np.linalg.norm(P-np.array(seed[:]),axis=1))
parts.sort(key=score); keep=set(parts[0])
print(f"{len(parts)} pieces after cut; keeping one with {len(keep):,} verts (nearest {score(parts[0]):.1f} from seed); next nearest {score(parts[1]) if len(parts)>1 else 0:.1f} ({len(parts[1]) if len(parts)>1 else 0} verts)")
bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context='VERTS')
bnd=[e for e in bm.edges if e.is_boundary]
print(f"boundary edges on cut: {len(bnd)}")
if bnd:
    f=bmesh.ops.holes_fill(bm,edges=bnd,sides=0)
    bmesh.ops.triangulate(bm,faces=[x for x in bm.faces if len(x.verts)>3])
nm=sum(1 for e in bm.edges if not e.is_manifold); bd=sum(1 for e in bm.edges if e.is_boundary)
P=np.array([v.co[:] for v in bm.verts])
print(f"piece: {len(bm.faces):,} tris NM {nm} boundary {bd}; bbox {P.min(0).round(0)} .. {P.max(0).round(0)}")
bm.to_mesh(o.data); bm.free(); bpy.ops.wm.stl_export(filepath=DST)
