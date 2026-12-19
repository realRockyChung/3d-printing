import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Generate a lamellar (fish-scale) tabard that conforms to the rider's groin plate.

Construction:
  * Raycast from +X onto legs+torso over a (Y,Z) grid -> exact body surface.
  * BACK face = exact surface + 0.02 mm, so it keys onto the plate's rivets when
    glued. Below the plate (gap between legs) it hangs straight down.
  * FRONT face = smooth(max-filter(surface)) + T + scale relief, clamped so the
    panel is never thinner than T anywhere (rivets can't punch through).
  * Relief = overlapping shingled scales, rounded bottoms, half-offset rows,
    upper row overlapping the lower like roof tiles (Chinese fish-scale lamellar).
  * Plain belt band at top, gold-trim band with sawtooth at bottom, side borders.
Result is one closed heightfield solid -> manifold by construction.
"""
import bpy, bmesh, math, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCENE = _ROOT+"/scenes/rider-only.blend"
YC    = 0.166                  # body centreline
HALFW = 3.0                    # panel half-width  (6.0 mm)
ZTOP, ZBOT = -3.2, -7.95        # belt line -> where the hem rests; the saddle wedge closes below -8.3
LP    = 5.6                    # panel length along its own surface: longer than the drop, so it bows forward (seated fold)
SKEW  = 1.35                   # >1 moves the fold below mid-height
RES   = 0.025                  # grid step mm (0.05 showed stair-steps on scale edges)
T     = 0.50                   # backing thickness
A     = 0.30                   # scale relief
COLW, PITCH = 0.80, 0.62       # scale width, row pitch (same as the tassets)
TOPBAND, HEMBAND, SIDEB = 0.45, 0.70, 0.30

bpy.ops.wm.open_mainfile(filepath=SCENE)
bm = bmesh.new()
for n in ("Legs_Pose1", "Torso_1"):
    o = bpy.data.objects[n]; t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
    me = bpy.data.meshes.new("tmp"); t.to_mesh(me); bm.from_mesh(me); t.free()
bvh = BVHTree.FromBMesh(bm)
_o = bpy.data.objects['Legs_Pose1']; _t = bmesh.new(); _t.from_mesh(_o.data); _t.transform(_o.matrix_world); bvhL = BVHTree.FromBMesh(_t)

NY = int(round(2*HALFW/RES)) + 1
NZ = int(round(LP/RES)) + 1
def _curve(a, n=4000):          # bowed centreline: t in 0..1 -> (z, forward offset d); returns cumulative arc length
    ts=[k/n for k in range(n+1)]; zz=[ZTOP-t*(ZTOP-ZBOT) for t in ts]; dd=[a*math.sin(math.pi*t**SKEW) for t in ts]
    L=[0.0]
    for k in range(1,n+1): L.append(L[-1]+math.hypot(zz[k]-zz[k-1],dd[k]-dd[k-1]))
    return zz,dd,L
lo,hi=0.0,4.0
for _ in range(40):
    mid=(lo+hi)/2
    if _curve(mid)[2][-1]<LP: lo=mid
    else: hi=mid
BOW=lo; _zz,_dd,_L=_curve(BOW)
def _at(sl):
    import bisect
    k=min(max(bisect.bisect_left(_L,sl),1),len(_L)-1); f=(sl-_L[k-1])/max(_L[k]-_L[k-1],1e-12)
    return _zz[k-1]+f*(_zz[k]-_zz[k-1]), _dd[k-1]+f*(_dd[k]-_dd[k-1])
ys = [YC - HALFW + i*RES for i in range(NY)]
_rows=[_at(min(j*RES,LP)) for j in range(NZ)]
zs = [r[0] for r in _rows]; ds = [r[1] for r in _rows]   # j=0 top; row j is j*RES along the panel

hit = [[None]*NZ for _ in range(NY)]
onlegs = [[False]*NZ for _ in range(NY)]
for i, y in enumerate(ys):
    last = None
    for j, z in enumerate(zs):
        loc, nor, idx, d = bvh.ray_cast(Vector((40, y, z)), Vector((-1, 0, 0)))
        if loc is not None and loc.x > -3.0:      # ignore deep hits behind the plate
            last = loc.x
            l2 = bvhL.ray_cast(Vector((40, y, z)), Vector((-1, 0, 0)))
            onlegs[i][j] = l2[0] is not None and abs(l2[0].x - loc.x) < 0.02
        hit[i][j] = last
    # fill any leading misses at the top from first valid value
    first = next((h for h in hit[i] if h is not None), -0.4)
    hit[i] = [h if h is not None else first for h in hit[i]]

def filt(grid, r_mm, mode):
    r = max(1, int(round(r_mm/RES))); out = [[0]*NZ for _ in range(NY)]
    # separable: rows then columns
    tmp = [[0]*NZ for _ in range(NY)]
    for i in range(NY):
        for j in range(NZ):
            win = grid[i][max(0,j-r):j+r+1]
            tmp[i][j] = max(win) if mode == "max" else sum(win)/len(win)
    for i in range(NY):
        for j in range(NZ):
            win = [tmp[k][j] for k in range(max(0,i-r), min(NY,i+r+1))]
            out[i][j] = max(win) if mode == "max" else sum(win)/len(win)
    return out

smooth = filt(filt(hit, 0.45, "max"), 0.35, "mean")
smooth = filt(smooth, 0.35, "mean")

def edge(uc):                       # scale bottom edge, in rows: pointed (diamond lamellar, as in the concept)
    return 1.0 + 0.85*(1 - abs(2*uc))

def relief(y, j):
    dz_top = j*RES; dz_bot = LP - j*RES; dy = HALFW - abs(y - YC)
    if dz_top < TOPBAND:                         # belt band
        return 0.22
    if dz_bot < HEMBAND:                         # hem band + sawtooth
        tri_w = 0.8; u = ((y - YC + HALFW) / tri_w) % 1.0
        tooth_h = (HEMBAND - 0.12) * (1 - abs(2*u - 1))   # triangle pointing up
        return 0.22 + (0.18 if dz_bot > 0.12 and dz_bot < 0.12 + tooth_h else 0.0)
    if dy < SIDEB:                               # side border
        return 0.22
    s = (dz_top - TOPBAND) / PITCH              # rows down from first scale row
    r = math.floor(s)
    for rr in (r - 1, r):                        # upper row overlaps lower
        if rr < 0: continue
        off = 0.5 * (rr % 2)
        q = (y - YC + HALFW - SIDEB) / COLW + off
        uc = q - math.floor(q) - 0.5
        v = s - rr
        e = edge(uc)
        if 0 <= v <= e:
            crown = 1 - 0.30*abs(2*uc)
            return A * (0.20 + 0.80 * (v/e)**0.7) * crown + 0.05*max(0, 1-abs(uc)/0.07)*(v/e)
    return 0.05

def build(name, fuse):
    me = bpy.data.meshes.new(name); tb = bmesh.new()
    F = [[None]*NZ for _ in range(NY)]; B = [[None]*NZ for _ in range(NY)]
    thin = 99.0
    for i, y in enumerate(ys):
        for j, z in enumerate(zs):
            if fuse:   # embedded 0.15 mm into the legs; 0.05 mm clear of the torso / free-hanging part
                xb = hit[i][j] - 0.15 if onlegs[i][j] else hit[i][j] + 0.05
            else:
                xb = hit[i][j] + 0.02
            xf = max(smooth[i][j], hit[i][j]) + 0.02 + T + ds[j] + relief(y, j)
            thin = min(thin, xf - xb)
            B[i][j] = tb.verts.new((xb, y, z)); F[i][j] = tb.verts.new((xf, y, z))
    for i in range(NY-1):
        for j in range(NZ-1):
            tb.faces.new((F[i][j], F[i+1][j], F[i+1][j+1], F[i][j+1]))
            tb.faces.new((B[i][j], B[i][j+1], B[i+1][j+1], B[i+1][j]))
    for i in range(NY-1):                       # top & bottom walls
        for j in (0, NZ-1):
            tb.faces.new((F[i][j], B[i][j], B[i+1][j], F[i+1][j]))
    for j in range(NZ-1):                       # side walls
        for i in (0, NY-1):
            tb.faces.new((F[i][j], F[i][j+1], B[i][j+1], B[i][j]))
    bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
    bmesh.ops.triangulate(tb, faces=tb.faces[:])
    nm = sum(1 for e in tb.edges if not e.is_manifold)
    vol = tb.calc_volume(signed=True)
    tb.to_mesh(me); tb.free()
    return me, nm, vol, thin
meF, nmF, volF, thinF = build("TabardFuse", True)
obF = bpy.data.objects.new("TabardFuse", meF); bpy.context.scene.collection.objects.link(obF)
for x in bpy.data.objects: x.select_set(x is obF)
bpy.ops.wm.stl_export(filepath=_ROOT+"/exports/work/legs/tabard_fuse.stl", export_selected_objects=True)
bpy.data.objects.remove(obF, do_unlink=True)
print(f"TABARD fuse solid: non-manifold {nmF} volume {volF:.2f} mm3 min thickness {thinF:.3f}; on-legs cells {sum(map(sum,onlegs))/(NY*NZ)*100:.0f}%")
me, nm, vol, thin = build("Tabard", False)
old = bpy.data.objects.get("Tabard")
if old: bpy.data.objects.remove(old, do_unlink=True)
ob = bpy.data.objects.new("Tabard", me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.wm.save_mainfile(filepath=SCENE)
print(f"TABARD  {len(me.polygons):,} faces  non-manifold {nm}  volume {vol:.2f} mm3  "
      f"min thickness {thin:.3f} mm  size {2*HALFW:.1f} x {LP:.1f} mm along the panel, drop {ZTOP-ZBOT:.1f} mm, forward bow {BOW:.2f} mm")
