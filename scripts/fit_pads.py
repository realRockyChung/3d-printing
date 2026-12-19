import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Fit the pauldron so its hollow cups the arm's shoulder boss.

Score per candidate pose:
  cover = fraction of arm shoulder-top verts whose upward ray hits the pad
          within 3 mm (pad is over the shoulder)
  clash = fraction of sampled pad verts inside the arm or torso solid
  gap   = mean upward clearance arm-top -> pad underside
  score = cover - 4*clash - 0.08*gap
Search: translation dx,dy,dz + tilt about X + yaw about Z, pivot at pad centre.
"""
import bpy, bmesh, math, itertools, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

SCENE = _ROOT+"/scenes/rider-only.blend"
bpy.ops.wm.open_mainfile(filepath=SCENE)

def world_bm(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update()
    return bm

pad, arm, torso = (bpy.data.objects[n] for n in ("Pad_R", "Arm_L", "Torso_1"))
bm_arm, bm_tor, bm_pad = world_bm(arm), world_bm(torso), world_bm(pad)
bvh_arm = BVHTree.FromBMesh(bm_arm); bvh_tor = BVHTree.FromBMesh(bm_tor)

# pad in local coords centred on its bbox centre
pv = [v.co.copy() for v in bm_pad.verts]
pc = Vector((sum(v.x for v in pv)/len(pv), sum(v.y for v in pv)/len(pv), sum(v.z for v in pv)/len(pv)))
bb = [(min(v[i] for v in pv), max(v[i] for v in pv)) for i in range(3)]
pc = Vector(((bb[0][0]+bb[0][1])/2, (bb[1][0]+bb[1][1])/2, (bb[2][0]+bb[2][1])/2))
bm_pad.transform(Matrix.Translation(-pc))
bvh_pad_local = BVHTree.FromBMesh(bm_pad)
samp = [v.co.copy() for i, v in enumerate(bm_pad.verts) if i % 12 == 0]

# arm shoulder-top: rear 6 mm of the arm, upper half, topmost vert per 0.5mm XY cell
av = [v.co.copy() for v in bm_arm.verts]
axmin = min(v.x for v in av); azmin = min(v.z for v in av); azmax = max(v.z for v in av)
cells = {}
for v in av:
    if v.x < axmin + 6.0 and v.z > (azmin + azmax)/2:
        k = (round(v.x*2), round(v.y*2))
        if k not in cells or v.z > cells[k].z: cells[k] = v
shoulder = list(cells.values())
print(f"pad samples {len(samp)}, shoulder-top verts {len(shoulder)}")

def inside(bvh, p):
    loc, nor, idx, d = bvh.find_nearest(p)
    return loc is not None and (p - loc).dot(nor) < 0 and d < 3.0

def evaluate(dx, dy, dz, tilt, yaw):
    R = Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(-tilt), 4, 'X')
    M = Matrix.Translation(pc + Vector((dx, dy, dz))) @ R
    Mi = M.inverted()
    clash = sum(1 for s in samp if inside(bvh_arm, M @ s) or inside(bvh_tor, M @ s)) / len(samp)
    up = (Mi.to_3x3() @ Vector((0, 0, 1))).normalized()
    hits = 0; gaps = []
    for p in shoulder:
        loc, nor, idx, d = bvh_pad_local.ray_cast(Mi @ p, up, 3.0)
        if loc is not None: hits += 1; gaps.append(d)
    cover = hits / len(shoulder)
    gap = sum(gaps)/len(gaps) if gaps else 3.0
    return cover - 4*clash - 0.08*gap, cover, clash, gap

base = evaluate(0, 0, 0, 0, 0)
print(f"current pose: score {base[0]:.3f} cover {base[1]:.2f} clash {base[2]:.3f} gap {base[3]:.2f}")

best = None
grid = itertools.product([-3, -2, -1, 0, 1], [-1.0, -0.5, 0, 0.5, 1.0],
                         [-2.5, -1.5, -0.5, 0.5], [0, 8, 16, 24], [-10, 0, 10])
for dx, dy, dz, t, yw in grid:
    r = evaluate(dx, dy, dz, t, yw)
    if best is None or r[0] > best[0][0]: best = (r, (dx, dy, dz, t, yw))
# refine around best
(dx0, dy0, dz0, t0, y0) = best[1]
for dx, dy, dz, t, yw in itertools.product(
        [dx0-0.5, dx0, dx0+0.5], [dy0-0.25, dy0, dy0+0.25], [dz0-0.5, dz0, dz0+0.5],
        [t0-4, t0, t0+4], [y0-5, y0, y0+5]):
    r = evaluate(dx, dy, dz, t, yw)
    if r[0] > best[0][0]: best = (r, (dx, dy, dz, t, yw))

(sc, cv, cl, gp), (dx, dy, dz, t, yw) = best
print(f"BEST: dx {dx:+.2f} dy {dy:+.2f} dz {dz:+.2f}  tilt {t:.0f} deg  yaw {yw:.0f} deg")
print(f"      score {sc:.3f}  cover {cv:.2f}  clash {cl:.3f}  gap {gp:.2f} mm")
json.dump({"dx":dx,"dy":dy,"dz":dz,"tilt":t,"yaw":yw,"pivot":list(pc),
           "cover":cv,"clash":cl,"gap":gp},
          open(_ROOT+"/scripts/pad_fit.json","w"), indent=1)
