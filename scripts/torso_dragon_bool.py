import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Torso_1 + dragon head (chest) + dragon buckle (waist) by exact booleans.
Writes exports/work/torso/torso_dragon_world.stl and the library-frame part."""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB
ROOT=_ROOT; W=f"{ROOT}/exports/work/torso"; G=0.01
FOCZ=float(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else 1.3; DS=1.12; DZ=1.55
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
t=bpy.data.objects["Torso_1"]; MT=t.matrix_world.copy()
for o in list(bpy.data.objects):
    if o is not t: bpy.data.objects.remove(o,do_unlink=True)
t.data=t.data.copy(); t.data.transform(MT); t.matrix_world=Matrix.Identity(4)
print("Torso_1 in:",HB.stats(t))
tb=bmesh.new(); tb.from_mesh(t.data); bvT=BVHTree.FromBMesh(tb)
X=np.array([1.,0,0]); Y=np.array([0,1.,0]); Z=np.array([0,0,1.])
# chest: crescent removed (wing feathers continued in towards the centre), larger dragon head
from collections import deque
def lap(D,known,it=4000):
    C=np.where(known,D,np.nanmean(D[known]))
    for _ in range(it):
        Cn=C.copy(); Cn[1:-1,1:-1]=0.25*(C[2:,1:-1]+C[:-2,1:-1]+C[1:-1,2:]+C[1:-1,:-2]); C=np.where(known,D,Cn)
    return C
def comp(mask,seed):
    lab=np.zeros_like(mask); q=deque([seed]); lab[seed]=True
    while q:
        i,j=q.popleft()
        for di,dj in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
            a_,b_=i+di,j+dj
            if 0<=a_<mask.shape[0] and 0<=b_<mask.shape[1] and mask[a_,b_] and not lab[a_,b_]: lab[a_,b_]=True; q.append((a_,b_))
    return lab
ch=np.load(f"{W}/chest_hf.npz"); ys,zs,h=ch["ys"],ch["zs"],ch["h"]
YY,ZZ=np.meshgrid(ys,zs,indexing="ij")
C=np.load(f"{W}/crescent_mask.npy")
ok=~np.isnan(h); Aq=np.stack([np.ones(ok.sum()),YY[ok],ZZ[ok],YY[ok]**2,YY[ok]*ZZ[ok],ZZ[ok]**2],1); cf,*_=np.linalg.lstsq(Aq,h[ok],rcond=None)
fit=cf[0]+cf[1]*YY+cf[2]*ZZ+cf[3]*YY**2+cf[4]*YY*ZZ+cf[5]*ZZ**2; r=np.nan_to_num(h-fit)
# refill the crescent with the plain chest surface: residual solved from chest-level cells only
def circ(p1,p2,p3):
    ax,ay=p1; bx,by=p2; cx,cy=p3; dd=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/dd; uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/dd
    return ux,uy,np.hypot(ax-ux,ay-uy)
oc=circ((-2.80,3.25),(3.10,3.25),(0.15,0.55)); ic=circ((-2.80,3.25),(3.10,3.25),(0.15,1.85))
inner=(np.hypot(YY-ic[0],ZZ-ic[1])<ic[2]+0.2)&(ZZ<3.05)&(ZZ>1.7)
below=(np.hypot(YY-oc[0],ZZ-oc[1])>oc[2]-0.2)&(abs(YY-0.17)<0.75)&(ZZ<0.75)&(ZZ>-0.3)
K=(inner|below)&~C&~np.isnan(h)
res=lap(np.where(K,r,0.0),K,6000)
hF=np.where(C,fit+res,h)
print(f"crescent refill: chest-level anchors {K.sum()} cells; fill depth below old crescent {np.nanmax((h-hF)[C]):.2f} mm")
# dragon head (relief from the Meshy torso), scaled DS about its centre and moved to (0.17, DZ)
e=np.load(f"{W}/emblem_dragon_src.npz"); ey,ez,rel0,fill0=e["ey"],e["ez"],e["relief"],e["fill"]
rel0=np.where((rel0>0.035)&(ez<2.80)[None,:],rel0,0)
# soften Meshy's own crescent edge that crosses the forehead (z ~2.0): blur along z in a thin band
band=(ez>1.86)&(ez<2.14); rb=rel0.copy()
for _ in range(12):
    rb[:,1:-1]=np.where(band[None,1:-1],(rb[:,:-2]+2*rb[:,1:-1]+rb[:,2:])/4,rb[:,1:-1])
rel0=np.where(rel0>0,rb,0)
# keep only the head itself: core = clearly proud part (>0.25 mm), widened 0.12 mm, holes filled;
# relief re-based on the core outline so Meshy's crescent plateau under it drops out
YS,ZS=np.meshgrid(ey,ez,indexing="ij"); sd=(np.argmin(abs(ey-0.17)),np.argmin(abs(ez-1.3)))
core=comp(rel0>0.25,sd)
for _ in range(12):
    o_=core.copy(); o_[1:]|=core[:-1]; o_[:-1]|=core[1:]; o_[:,1:]|=core[:,:-1]; o_[:,:-1]|=core[:,1:]; core=o_
out=np.zeros_like(core); q=deque([(i,j) for i in range(core.shape[0]) for j in (0,core.shape[1]-1)]+[(i,j) for i in (0,core.shape[0]-1) for j in range(core.shape[1])])
for p_ in list(q): out[p_]=not core[p_]
while q:
    i,j=q.popleft()
    for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
        a_,b_=i+di,j+dj
        if 0<=a_<core.shape[0] and 0<=b_<core.shape[1] and not core[a_,b_] and not out[a_,b_]: out[a_,b_]=True; q.append((a_,b_))
core=~out
rel0=np.clip(rel0-lap(rel0,~core,3000),0,None)*core
dist=np.zeros(rel0.shape); cur=core.copy()
for k in range(10):
    e_=cur.copy(); e_[1:]&=cur[:-1]; e_[:-1]&=cur[1:]; e_[:,1:]&=cur[:,:-1]; e_[:,:-1]&=cur[:,1:]
    dist+=cur; cur=e_
wf=np.clip(dist/10.0,0,1); rel0=rel0*wf*wf*(3-2*wf)
print(f"dragon core {core.sum()*G*G:.2f} mm2, y {YS[core].min():.2f}..{YS[core].max():.2f} z {ZS[core].min():.2f}..{ZS[core].max():.2f}")
sy=(YY-0.17)/DS+0.17; sz=(ZZ-DZ)/DS+1.62
fi=(sy-ey[0])/G; fj=(sz-ez[0])/G; i0=np.floor(fi).astype(int); j0=np.floor(fj).astype(int); wi=fi-i0; wj=fj-j0
inb=(i0>=0)&(i0<len(ey)-1)&(j0>=0)&(j0<len(ez)-1); i0c=np.clip(i0,0,len(ey)-2); j0c=np.clip(j0,0,len(ez)-2)
Rb=(rel0[i0c,j0c]*(1-wi)*(1-wj)+rel0[i0c+1,j0c]*wi*(1-wj)+rel0[i0c,j0c+1]*(1-wi)*wj+rel0[i0c+1,j0c+1]*wi*wj)
R=np.where(inb,Rb,0)*DS
seed=(np.argmin(abs(ys-0.17)),np.argmin(abs(zs-DZ)))
Dm=R>0.004
if not Dm[seed]:
    k=np.argmax(np.where(Dm,1,0)[seed[0]]); seed=(seed[0],k)
Dm=comp(Dm,seed)
Dd=Dm.copy()
for _ in range(6):
    o_=Dd.copy(); o_[1:]|=Dd[:-1]; o_[:-1]|=Dd[1:]; o_[:,1:]|=Dd[:,:-1]; o_[:,:-1]|=Dd[:,1:]; Dd=o_
base=lap(np.nan_to_num(hF,nan=np.nanmin(hF)),~Dd)
base=hF.copy()                                      # the refilled chest itself (no smoothing up to the collar)
hNew=np.where(Dm,np.maximum(hF,base+R),hF)          # dragon on the plain chest; wings untouched
chg=(C|Dm)&~np.isnan(h)
print(f"chest: crescent {C.sum()*G*G:.2f} mm2 refilled; dragon {Dm.sum()*G*G:.2f} mm2 y {YY[Dm].min():.2f}..{YY[Dm].max():.2f} z {ZZ[Dm].min():.2f}..{ZZ[Dm].max():.2f}, relief max {R.max():.2f}")
np.savez(f"{W}/chest_new.npz",ys=ys,zs=zs,h=h,hNew=hNew,chg=chg)
r_=HB.graft(t,np.zeros(3),Y,Z,X,ys,zs,h,np.where(chg,hNew,np.nan),tol=0.012); print("chest graft:",r_,HB.stats(t))
# buckle
d=np.load(f"{W}/buckle_hf.npz"); by,bz,bh=d["ys"],d["zs"],d["h"]
PY=(-1.40,1.75); PZ=(-4.36,-2.26); SC=0.85; CY=0.165; ZB0=-3.15; FACE=0.10; DEPTH_X=1.5
w=(PY[1]-PY[0])*SC; hgt=(PZ[1]-PZ[0])*SC
ty=np.arange(CY-w/2-0.03,CY+w/2+0.03,G); tz=np.arange(ZB0-0.03,ZB0+hgt+0.03,G)
yq=PY[0]+(ty-(CY-w/2))/SC; zq=PZ[0]+(tz-ZB0)/SC
iy=np.clip(np.round((yq-by[0])/(by[1]-by[0])).astype(int),0,len(by)-1); iz=np.clip(np.round((zq-bz[0])/(bz[1]-bz[0])).astype(int),0,len(bz)-1)
P=bh[np.ix_(iy,iz)]
TY,TZ=np.meshgrid(ty-(CY-w/2),tz-ZB0,indexing="ij")
inr=(TY>=0)&(TY<=w)&(TZ>=0)&(TZ<=hgt); rim=np.nanpercentile(P[inr],90)
plate=inr&~np.isnan(P)&(P>rim-0.25); ch=0.12*w
plate&=~((TY+TZ<ch)|((w-TY)+TZ<ch)|(TY+(hgt-TZ)<ch)|((w-TY)+(hgt-TZ)<ch))
hTb=np.full(P.shape,np.nan)
for i,yy in enumerate(ty):
    for j,zz in enumerate(tz):
        loc,nor,fi,dd=bvT.ray_cast(Vector((6,yy,zz)),Vector((-1,0,0)))
        if loc is not None: hTb[i,j]=loc.x
hB=np.where(plate,FACE+(P-rim)*DEPTH_X*SC,np.nan)
r=HB.graft(t,np.zeros(3),Y,Z,X,ty,tz,hTb,hB,add_bottom=np.full(P.shape,-2.4)); print("buckle:",r,HB.stats(t))
b=bmesh.new(); b.from_mesh(t.data)
bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-5); bmesh.ops.dissolve_degenerate(b,dist=1e-6,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3]); b.to_mesh(t.data); b.free()
print("torso out:",HB.stats(t))
for x in bpy.data.objects: x.select_set(x is t)
bpy.ops.wm.stl_export(filepath=f"{W}/torso_dragon_world.stl",export_selected_objects=True)
t.data.transform(MT.inverted()); bpy.ops.wm.stl_export(filepath=f"{W}/torso_dragon_lib.stl",export_selected_objects=True)
