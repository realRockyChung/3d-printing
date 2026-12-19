import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Install a scaled dragon shoulder pad. Input: the left pad in rider (world) position, already scaled and seated (from the pad size mock).
Writes 06/07 in the same file frame as before, so scripts/assemble_printset.py poses them unchanged.
usage: -- pad_left_world.stl"""
import bpy, bmesh, sys, os, json, numpy as np
R=_ROOT; PS=f"{R}/exports/print-set"; src=sys.argv[sys.argv.index("--")+1]
def verts(f):
    bpy.ops.wm.stl_import(filepath=f); o=bpy.context.selected_objects[0]; return o,np.array([v.co[:] for v in o.data.vertices])
bpy.ops.wm.open_mainfile(filepath=f"{R}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
pad=bpy.data.objects["06_Shoulderpad_LEFT"]; W=np.array([(pad.matrix_world@v.co)[:] for v in pad.data.vertices])
o6,F6=verts(f"{PS}/06_Shoulderpad_LEFT_DragonRiveted.stl"); o7,F7=verts(f"{PS}/07_Shoulderpad_RIGHT_DragonRiveted.stl")
ix=np.linspace(0,len(F6)-1,5000).astype(int); pc,qc=F6[ix].mean(0),W[ix].mean(0); U,_,Vt=np.linalg.svd((F6[ix]-pc).T@(W[ix]-qc)); Rm=Vt.T@U.T; tt=qc-Rm@pc
print("PI pose fit error %.5f mm"%np.abs(F6[ix]@Rm.T+tt-W[ix]).max())
# the right pad file is the left one mirrored in file y about the library pad's box centre (measured: y = -3.823, difference 0.00000)
rel=(1,-3.8233)
on,Wn=verts(src); Fn=(Wn-tt)@Rm; on.data.vertices.foreach_set("co",Fn.ravel()); on.data.update()
def export(o,path):
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=path,export_selected_objects=True)
export(on,f"{PS}/06_Shoulderpad_LEFT_DragonRiveted.stl")
ax,c=rel; b=bmesh.new(); b.from_mesh(on.data)
for v in b.verts: v.co[ax]=2*c-v.co[ax]
bmesh.ops.reverse_faces(b,faces=b.faces[:]); b.to_mesh(on.data); b.free(); export(on,f"{PS}/07_Shoulderpad_RIGHT_DragonRiveted.stl")
print("PI installed: size",np.ptp(Fn,0).round(2),"(file frame); was",np.ptp(F6,0).round(2))
