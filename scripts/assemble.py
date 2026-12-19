import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Assemble the Keshig rider.

Key fact: the Control Arms are ALREADY in assembly position relative to
Legs Pose 1 (Pose 1 arms sit at X -83.50..-67.02, Z 150.45 - exactly on the
shoulders of a torso mated to those legs). They are imported untransformed and
used as ground truth for pad placement.

Everything is then recentred on the world origin so the scene is easy to view.
"""
import bpy, bmesh, os
from mathutils import Vector

LIB   = _ROOT+"/stl-library-final"
MESHY = _ROOT+"/exports/meshy_decimated.stl"
OUT   = _ROOT+"/scenes/keshig-assembly.blend"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=0.001
sc.unit_settings.length_unit='MILLIMETERS'

def imp(name, rel, lib=LIB):
    p = rel if lib is None else os.path.join(lib, rel)
    b=set(bpy.data.objects); bpy.ops.wm.stl_import(filepath=p, global_scale=1.0)
    o=list(set(bpy.data.objects)-b)[0]; o.name=name; return o

def wbb(o):
    vs=[o.matrix_world @ v.co for v in o.data.vertices]
    return (min(v.x for v in vs),max(v.x for v in vs),
            min(v.y for v in vs),max(v.y for v in vs),
            min(v.z for v in vs),max(v.z for v in vs))

# ---------- measured mating geometry ----------
LEG_HIP   = Vector((-80.54, -1.135, 149.95))
TORSO_CUT = Vector((-29.75, -1.280, 134.78))
dT = LEG_HIP - TORSO_CUT                       # exact torso transform

legs  = imp("Legs_Pose1","Golden Keshig Rider Bodies/Golden Keshig Mk3 Legs Pose 1.stl")
torso = imp("Torso_1","Golden Keshig Rider Bodies/Golden Keshig Mk3 Torso 1.stl")
torso.location = dT

# arms: already in assembly position, no transform
armL = imp("Arm_L","Golden Keshig Rider Bodies/Control Arms For Pose 1 Golden Keshig/Golden Keshig Rider Mk3 Pose 1 Arm Left.stl")
armR = imp("Arm_R","Golden Keshig Rider Bodies/Control Arms For Pose 1 Golden Keshig/Golden Keshig Rider Mk3 Pose 1 Arm Right.stl")
aL = wbb(armL)

# ---------- pads, driven off the arms ----------
# Pad is a dome: flat open face at local Ymin (-6.79), widest there (12.00 x 9.57),
# tapering to a rounded top at Ymax. So AS SHIPPED it is the RIGHT pad - open face
# onto the torso's +Y shoulder, dome bulging outboard. Left = mirrored in Y.
# Place it over the arm's shoulder: back edge on the arm's back edge, top on the
# arm's top.
PAD_REL = "Golden Keshig Shoulderpads/White Scars Mk3 Shoulderpad.stl"
# Aligning pad Zmax to arm Zmax leaves the pauldron 2.9 mm below the torso top,
# reading as a slab beside the arm. Lifting 4.0 mm seats it as a dome over the
# shoulder, 1.1 mm proud of the torso top. Found by rendering a sweep.
PAD_Z_LIFT = 4.0
padR = imp("Pad_R", PAD_REL)
pb = wbb(padR)
TORSO_SHOULDER_R_Y = 4.99 + dT.y
padR.location = Vector((
    aL[0] - pb[0],                     # pad Xmin -> arm Xmin
    TORSO_SHOULDER_R_Y - pb[2],        # pad open face -> torso +Y shoulder
    aL[5] - pb[5] + PAD_Z_LIFT,        # pad Zmax -> arm Zmax, then lifted
))
YMIRROR = -1.053 + dT.y
padL = imp("Pad_L", PAD_REL)
padL.location = padR.location.copy()
padL.scale = (1,-1,1)
padL.location.y = 2*YMIRROR - padR.location.y

# ---------- head ----------
HEAD_NECK = Vector((5.77, -9.80, 76.10))
head = imp("Head_2", "Golden Keshig Heads/Golden Keshig Mk3 Head 2.stl")
head.location = (Vector((-30.9, -1.28, 145.2)) + dT) - HEAD_NECK

# ---------- meshy, parked alongside ----------
S = 0.56
meshy = imp("Meshy_x056_COMPARE", MESHY, lib=None)
meshy.scale = (S,S,S)
meshy.location = (LEG_HIP.x, LEG_HIP.y + 42.0, LEG_HIP.z - 19.4*S)

# ---------- recentre the whole scene on the origin ----------
rider = [legs,torso,armL,armR,padR,padL,head]
bb = [wbb(o) for o in rider]
cx = (min(b[0] for b in bb)+max(b[1] for b in bb))/2
cy = (min(b[2] for b in bb)+max(b[3] for b in bb))/2
cz = (min(b[4] for b in bb)+max(b[5] for b in bb))/2
shift = Vector((-cx,-cy,-cz))
for o in bpy.data.objects:
    o.location = o.location + shift
print(f"\nrecentred by  X{shift.x:+8.2f} Y{shift.y:+7.2f} Z{shift.z:+8.2f}")

for o in bpy.data.objects: o.hide_select = False
bpy.ops.wm.save_as_mainfile(filepath=OUT)

print(f"\n{'PART':<22}{'Xmin':>8}{'Xmax':>8}{'Ymin':>8}{'Ymax':>8}{'Zmin':>8}{'Zmax':>8}")
print("="*70)
for o in sorted(bpy.data.objects, key=lambda o:o.name):
    b=wbb(o)
    print(f"  {o.name:<20}{b[0]:>8.2f}{b[1]:>8.2f}{b[2]:>8.2f}{b[3]:>8.2f}{b[4]:>8.2f}{b[5]:>8.2f}")
rb=[wbb(o) for o in rider]
print(f"\nrider envelope  X {min(b[0] for b in rb):.2f}..{max(b[1] for b in rb):.2f}"
      f"   Y {min(b[2] for b in rb):.2f}..{max(b[3] for b in rb):.2f}"
      f"   Z {min(b[4] for b in rb):.2f}..{max(b[5] for b in rb):.2f}")
print(f"shoulder span (pad to pad): {max(wbb(padR)[3],wbb(padL)[3]) - min(wbb(padR)[2],wbb(padL)[2]):.2f} mm")
print(f"saved: {OUT}")
