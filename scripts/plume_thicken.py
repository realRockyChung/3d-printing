import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Thicken the strands at the tail tip of the helmet plume so they print, keeping their shape.
Every strand surface in the tip zone is moved outward along its own normal by an amount that ramps smoothly from 0 (at START of the way
from holder to tip) to D (from FULL on). The swollen tip is rebuilt as one clean solid (overlapping strands fuse) and unioned onto the head.
usage: -- in.stl out.stl [D=0.11] [voxel=0.015]"""
import bpy, bmesh, sys, os, time, numpy as np
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB
from mathutils import Vector
a=sys.argv[sys.argv.index("--")+1:]; SRC,OUT=a[:2]; D=float(a[2]) if len(a)>2 else 0.125; VOX=float(a[3]) if len(a)>3 else 0.012; t0=time.time()
R=_ROOT; WK=f"{R}/exports/work/head"
PIV=np.array([-5.65,-0.10,14.35]); RR=1.35; START,FULL=0.55,0.88; E=0.015     # the rebuilt tip starts E below the existing surface and rises through it, so there is no step where it begins
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); head=bpy.context.selected_objects[0]; me=head.data
n=len(me.vertices); P=np.zeros(n*3); me.vertices.foreach_get("co",P); P=P.reshape(-1,3); N=np.zeros(n*3); me.vertices.foreach_get("normal",N); N=N.reshape(-1,3)
r=np.linalg.norm(P-PIV,axis=1); pl=(r>RR)&(P[:,2]>13.9)&(P[:,0]<-4.5); Rm=r[pl].max(); w=np.where(pl,(r-RR)/(Rm-RR),0.0)
t=np.clip((w-START)/(FULL-START),0,1); d=D*t*t*(3-2*t)-E                                 # smooth ramp, starting just under the surface
wc=START-0.03                                                                           # cut where the piece is still buried
print(f"TK plume reach {Rm:.2f} mm; swelling 0 at {START:.0%}, {D} mm from {FULL:.0%}; tip piece starts at {wc:.0%} of the way, {E} mm under the surface",flush=True)
# tip piece: displaced copy, cut by a plane across the plume where the swelling is DCUT
tip=bpy.data.objects.new("tip",me.copy()); bpy.context.scene.collection.objects.link(tip); Q=P+N*d[:,None]; tip.data.vertices.foreach_set("co",Q.ravel()); tip.data.update()
c1=P[pl&(np.abs(w-wc)<0.03)].mean(0); c2=P[pl&(w>wc+0.05)&(w<wc+0.15)].mean(0); pn=c2-c1; pn/=np.linalg.norm(pn)
b=bmesh.new(); b.from_mesh(tip.data); b.verts.ensure_lookup_table()
far=[v for v in b.verts if not (pl[v.index] and w[v.index]>wc-0.12)]; bmesh.ops.delete(b,geom=far,context='VERTS')
bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],dist=1e-6,plane_co=Vector(c1),plane_no=Vector(pn),clear_inner=True,clear_outer=False)
bd=[e for e in b.edges if e.is_boundary]; bmesh.ops.holes_fill(b,edges=bd,sides=0)
bd2=[e for e in b.edges if e.is_boundary]
if bd2: bmesh.ops.triangle_fill(b,edges=bd2,use_beauty=True)
bmesh.ops.triangulate(b,faces=b.faces[:]); b.to_mesh(tip.data); b.free()
print("TK tip piece (swollen, capped):",HB.stats(tip),f"cut plane at {c1.round(2)}, normal {pn.round(2)}; {time.time()-t0:.0f} s",flush=True)
bpy.context.view_layer.objects.active=tip
m=tip.modifiers.new("r",'REMESH'); m.mode='VOXEL'; m.voxel_size=VOX; m.adaptivity=0.0; m.use_smooth_shade=False; bpy.ops.object.modifier_apply(modifier="r")
b=bmesh.new(); b.from_mesh(tip.data); bmesh.ops.smooth_vert(b,verts=b.verts[:],factor=0.3,use_axis_x=True,use_axis_y=True,use_axis_z=True); bmesh.ops.triangulate(b,faces=b.faces[:]); b.to_mesh(tip.data); b.free()
print("TK rebuilt as one solid:",HB.stats(tip),f"{time.time()-t0:.0f} s",flush=True)
m=tip.modifiers.new("d",'DECIMATE'); m.ratio=0.5; bpy.ops.object.modifier_apply(modifier="d")
b=bmesh.new(); b.from_mesh(tip.data); bmesh.ops.triangulate(b,faces=b.faces[:]); b.to_mesh(tip.data); b.free(); print("TK reduced:",HB.stats(tip),flush=True)
for x in bpy.data.objects: x.select_set(x is tip)
bpy.ops.wm.stl_export(filepath=f"{WK}/plume_tip_swollen.stl",export_selected_objects=True)
print("TK head in:",HB.stats(head),flush=True)
HB.boolean(head,tip,'UNION')
b=bmesh.new(); b.from_mesh(head.data); bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-5); bmesh.ops.dissolve_degenerate(b,dist=1e-6,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3]); b.to_mesh(head.data); b.free()
print("TK head out:",HB.stats(head),f"{time.time()-t0:.0f} s",flush=True)
for x in bpy.data.objects: x.select_set(x is head)
bpy.ops.wm.stl_export(filepath=OUT,export_selected_objects=True); print("TK built",OUT)
