import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Find the right foot's own mirror plane (toe cap) and write a toe frame square-on to it: regions.json["toe_R_sym"]."""
import bpy, bmesh, json, numpy as np
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=_ROOT; W=f"{ROOT}/exports/work/legs"
exec(open(f"{ROOT}/scripts/legs_crest_extract.py").read().split("d=np.load")[0].split("W=f\"{ROOT}/exports/work/legs\"")[1]); S=W
REG=json.load(open(f"{W}/regions.json"))
n=np.array([0.6,0,0.8]); u=np.array([0,1.0,0]); v=np.cross(n,u); c0=np.array([11.5,-6.7,-11.5])+u*(-2.0)+v*(-0.8)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=f"{W}/legs_debolt_world.stl"); L=bpy.context.selected_objects[0]
b=bmesh.new(); b.from_mesh(L.data); bv=BVHTree.FromBMesh(b)
def hmap(c,n,u,v,au,av):
    h=np.full((len(au),len(av)),np.nan)
    for i,a in enumerate(au):
        for j,bb in enumerate(av):
            loc,nor,fi,d=bv.ray_cast(Vector(c+u*a+v*bb+n*6.0),Vector(-n))
            if loc is not None: h[i,j]=6.0-d
    return h
au=np.arange(-4.6,4.6,0.1); av=np.arange(-3.6,2.2,0.1); h=hmap(c0,n,u,v,au,av); AU,AV=np.meshgrid(au,av,indexing="ij")
top=np.nanmax(h); ok=~np.isnan(h)&(h>top-3.2)
P=np.array([c0+u*a+v*bb+n*hh for a,bb,hh in zip(AU[ok],AV[ok],h[ok])]); print("TOEF samples",len(P),"top",round(top,2))
def cost(a,bb,s,Q=P):
    m=u+a*n+bb*v; m/=np.linalg.norm(m); p0=c0+s*u
    Rf=Q-2*np.outer((Q-p0)@m,m); d=np.array([bv.find_nearest(Vector(q))[3] for q in Rf]); d.sort(); return d[:int(len(d)*0.75)].mean()
best=(9,0,0,0)
for a in np.arange(-0.6,0.61,0.2):
    for bb in np.arange(-0.6,0.61,0.2):
        for s in np.arange(-2.0,2.01,0.4):
            c=cost(a,bb,s,P[::3])
            if c<best[0]: best=(c,a,bb,s)
c,a,bb,s=best; print("TOEF coarse",np.round(best,3))
for step in (0.1,0.05,0.02,0.01):
    imp=True
    while imp:
        imp=False
        for da,db,ds in ((step,0,0),(-step,0,0),(0,step,0),(0,-step,0),(0,0,step*2),(0,0,-step*2)):
            c2=cost(a+da,bb+db,s+ds)
            if c2<c-1e-5: c,a,bb,s=c2,a+da,bb+db,s+ds; imp=True
    print("TOEF refine",step,"cost",round(c,4),"a,b,s",round(a,3),round(bb,3),round(s,3))
m=u+a*n+bb*v; m/=np.linalg.norm(m); p0=c0+s*u
n2=n-(n@m)*m; n2/=np.linalg.norm(n2); u2=m if m@u>0 else -m; v2=np.cross(n2,u2); c2=c0-((c0-p0)@m)*m
S_=REG["shin_R_sym"]; print("TOEF foot plane vs shin plane: %.1f deg"%np.degrees(np.arccos(abs(m@np.array(S_["u"])))),"; vs world Y: %.1f deg"%np.degrees(np.arccos(abs(m[1]))))
print("TOEF frame c",c2.round(3),"n",n2.round(4),"u",u2.round(4),"v",v2.round(4))
REG["toe_R_sym"]={"c":c2.tolist(),"n":n2.tolist(),"u":u2.tolist(),"v":v2.tolist()}; json.dump(REG,open(f"{W}/regions.json","w"),indent=1)
G=0.02; au=np.arange(-4.6,4.6,G); av=np.arange(-4.6,3.4,G); h=hmap(c2,n2,u2,v2,au,av); np.savez_compressed(f"{W}/lib_toe_R_sym.npz",h=h,au=au,av=av)
for vv in (2.0,1.0,0.0,-1.0,-2.0,-3.0):
    j=int(round((vv-av[0])/G)); row=h[:,j]; okr=np.where(~np.isnan(row)&(row>np.nanmax(h)-3.5))[0]
    if len(okr): print(f"TOEF v {vv:4.1f}: foot from u {au[okr[0]]:5.2f} to {au[okr[-1]]:5.2f} centre {(au[okr[0]]+au[okr[-1]])/2:5.2f}")
im=np.dstack([shade(h,G)]*3); i0=int(round((0-au[0])/G)); im[i0,::2]=(1,0,0)
for k in range(-4,5):
    ii=int(round((k-au[0])/G)); 
    if 0<=ii<len(au): im[ii,::8]=im[ii,::8]*0.5+np.array([0,0,0.5])
for k in range(-4,4):
    jj=int(round((k-av[0])/G)); im[::8,jj]=im[::8,jj]*0.5+np.array([0,0.5,0])
bpy.ops.wm.read_factory_settings(use_empty=True); save(im,"preview_toe_frame")
