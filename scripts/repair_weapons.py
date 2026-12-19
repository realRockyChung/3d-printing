import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Make every library part watertight.

Diagnosis: the 15 non-manifold files are NOT holed. Each is a watertight main
shell plus 1-15 floating debris shells of 1-12 faces (areas 1e-8 .. 2.4e-3 mm2),
left over from sculpting/export. A 35 um print pixel covers 1.2e-3 mm2, so even
the largest speck is ~2 pixels and physically unprintable.

Fix: keep the largest shell, delete the rest. Originals are never modified;
repaired copies mirror the source tree under stl-library-repaired/.
"""
import bpy, bmesh, os, glob

LIB = _ROOT+"/stl-library"
OUT = _ROOT+"/stl-library-repaired"

def stats(me):
    bm = bmesh.new(); bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    lo = sum(1 for v in bm.verts if not v.link_edges)
    vol = bm.calc_volume(signed=False)
    bm.free()
    return nm, bd, lo, vol

def bbox(me):
    vs = [v.co for v in me.vertices]
    return (min(v.x for v in vs), max(v.x for v in vs),
            min(v.y for v in vs), max(v.y for v in vs),
            min(v.z for v in vs), max(v.z for v in vs))

def shells(bm):
    seen, out = set(), []
    for f0 in bm.faces:
        if f0.index in seen: continue
        stack, comp = [f0], []
        while stack:
            f = stack.pop()
            if f.index in seen: continue
            seen.add(f.index); comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen: stack.append(g)
        out.append(comp)
    return sorted(out, key=len, reverse=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
files = sorted(glob.glob(os.path.join(LIB, "**", "*.stl"), recursive=True))

hdr = (f"{'PART':<46}{'NM':>4}{'HOLE':>6} -> {'NM':>3}{'HOLE':>5}"
       f"{'shells':>7}{'specks':>7}{'dBBOX':>8}{'dVOL %':>9}  STATUS")
print("\n" + "="*len(hdr)); print(hdr); print("="*len(hdr))

fixed = clean = failed = 0
for p in files:
    rel = os.path.relpath(p, LIB)
    before = set(bpy.data.objects)
    bpy.ops.wm.stl_import(filepath=p, global_scale=1.0)
    ob = list(set(bpy.data.objects) - before)[0]; me = ob.data
    nm0, bd0, lo0, vol0 = stats(me)
    if not (nm0 or bd0 or lo0):
        clean += 1
        bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)
        continue
    bb0 = bbox(me)

    bm = bmesh.new(); bm.from_mesh(me)
    sh = shells(bm)
    kill = [f for comp in sh[1:] for f in comp]
    nspeck = len(sh) - 1
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        loose = [v for v in bm.verts if not v.link_edges]
        if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()

    nm1, bd1, lo1, vol1 = stats(me); bb1 = bbox(me)
    dbb = max(abs(a-b) for a, b in zip(bb0, bb1))
    dvol = (vol1-vol0)/vol0*100 if vol0 else 0.0
    ok = (nm1 == 0 and bd1 == 0 and lo1 == 0)
    if ok:
        dst = os.path.join(OUT, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        for o in bpy.data.objects: o.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.wm.stl_export(filepath=dst, export_selected_objects=True,
                              global_scale=1.0, ascii_format=False)
        fixed += 1
    else:
        failed += 1
    nm = rel.replace("Golden Keshig ", "GK ")
    print(f"{nm[:45]:<46}{nm0:>4}{bd0:>6} -> {nm1:>3}{bd1:>5}{len(sh):>7}{nspeck:>7}"
          f"{dbb:>8.4f}{dvol:>9.4f}  {'FIXED' if ok else 'FAILED'}")
    bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)

print("="*len(hdr))
print(f"already clean: {clean}   repaired: {fixed}   failed: {failed}")
print(f"repaired copies -> {OUT}")
