"""Make an STL survive its own save/reload. Blender's STL reader drops
triangles that are degenerate in float32 (corners in a line), leaving 3-edge
slit holes that no fill can close (the fill is degenerate too). Weld each
slit's middle corner onto its nearest neighbour, which closes it, then save and
reload until clean. usage: -- file1.stl [file2.stl ...]"""
import bpy, bmesh, sys
def load(p):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=p); return bpy.context.selected_objects[0]
def stats(bm): return sum(1 for e in bm.edges if not e.is_manifold), sum(1 for e in bm.edges if e.is_boundary)
for path in sys.argv[sys.argv.index("--")+1:]:
    for it in range(8):
        o=load(path); bm=bmesh.new(); bm.from_mesh(o.data); nm,bd=stats(bm)
        if (nm,bd)==(0,0):
            print(f"CLEAN {path.split('/')[-1]} after {it} pass(es): {len(bm.faces):,} tris vol {bm.calc_volume(signed=True):+.2f} mm3"); break
        bnd=[e for e in bm.edges if e.is_boundary]; seen=set(); tmap={}
        for e in bnd:
            if e in seen: continue
            loop=[e]; seen.add(e); v=e.verts[1]; start=e.verts[0]
            while v is not start and len(loop)<50:          # walk the hole
                nxt=[x for x in v.link_edges if x.is_boundary and x not in seen]
                if not nxt: break
                seen.add(nxt[0]); loop.append(nxt[0]); v=nxt[0].other_vert(v)
            vs=list({w for x in loop for w in x.verts})
            if len(vs)<3: continue
            # middle corner = the one with the largest interior angle; weld to its nearest
            def ang(w):
                a,b=[x for x in vs if x is not w][:2]
                d1=(a.co-w.co); d2=(b.co-w.co)
                return d1.angle(d2,0.0) if d1.length>0 and d2.length>0 else 3.1416
            mid=max(vs,key=ang); others=[x for x in vs if x is not mid]
            tgt=min(others,key=lambda x:(x.co-mid.co).length)
            if mid not in tmap and tgt not in tmap: tmap[mid]=tgt
        bmesh.ops.weld_verts(bm,targetmap=tmap)
        bmesh.ops.dissolve_degenerate(bm,dist=1e-6,edges=bm.edges[:])
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
        nm2,bd2=stats(bm); bm.to_mesh(o.data); bm.free()
        bpy.ops.wm.stl_export(filepath=path)
        print(f"  pass {it+1}: reloaded NM {nm} / boundary {bd}; welded {len(tmap)} slit(s) -> NM {nm2} / boundary {bd2}")
    else:
        print(f"NOT CLEAN {path}")
