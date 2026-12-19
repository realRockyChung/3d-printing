import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Measure + manifold-check every STL in the local library copy."""
import bpy, bmesh, os, glob

LIB = _ROOT+"/stl-library"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=0.001
sc.unit_settings.length_unit='MILLIMETERS'

files = sorted(glob.glob(os.path.join(LIB,"**","*.stl"), recursive=True))
print(f"\n{'='*118}")
print(f"{'PART':<52}{'TRIS':>9}{'X':>8}{'Y':>8}{'Z':>8}{'Ycent':>8}{'Zmin':>9}{'Zmax':>9}{'NM':>5}{'HOLE':>6}")
print("="*118)
rows=[]
for p in files:
    rel = os.path.relpath(p, LIB)
    before=set(bpy.data.objects)
    try:
        bpy.ops.wm.stl_import(filepath=p, global_scale=1.0)
    except Exception as e:
        print(f"{rel:<52}  IMPORT FAILED {e}"); continue
    new=list(set(bpy.data.objects)-before)
    if not new: print(f"{rel:<52}  no object"); continue
    ob=new[0]; me=ob.data
    vs=[v.co for v in me.vertices]
    xs=[v.x for v in vs]; ys=[v.y for v in vs]; zs=[v.z for v in vs]
    bm=bmesh.new(); bm.from_mesh(me)
    nm=sum(1 for e in bm.edges if not e.is_manifold)
    hole=sum(1 for e in bm.edges if e.is_boundary)
    bm.free()
    name=rel.replace("Golden Keshig ","GK ").replace("Golden Keshig Rider Mk3 ","GK ")
    print(f"{name[:51]:<52}{len(me.polygons):>9,}{max(xs)-min(xs):>8.2f}{max(ys)-min(ys):>8.2f}"
          f"{max(zs)-min(zs):>8.2f}{(min(ys)+max(ys))/2:>8.2f}{min(zs):>9.2f}{max(zs):>9.2f}{nm:>5}{hole:>6}")
    rows.append(((min(ys)+max(ys))/2, nm, hole))
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.meshes.remove(me)
print("="*118)
cents=[r[0] for r in rows]
bad=[r for r in rows if r[1] or r[2]]
print(f"parts: {len(rows)}   Y-centre min {min(cents):.3f} max {max(cents):.3f} spread {max(cents)-min(cents):.3f} mm")
print(f"parts with non-manifold edges or holes: {len(bad)}")
