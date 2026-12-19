import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Lamellar thigh skirts (tassets), left + right, as separate printable parts.
Style from the Chinese-marine concept: framed panel of fish-scale lamellar, gold
triangle hem band, fringe below, a cord knot at the top front corner; scale size
matched to the tabard (part 11).
Construction (same as the tabard): raycast from outside (+-Y) onto legs+torso over
an (X,Z) grid; back face = body surface + 0.02 mm (keys on when glued); front face =
smoothed max-filter of the surface + backing T + relief. Masked heightfield solid ->
manifold by construction.  Output in the scene frame (like 11_Tabard)."""
import bpy, bmesh, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,_ROOT+"/scripts"); import hf_boolean as HB
ROOT=_ROOT; G=0.015
XB,XF=-5.5,0.3            # back / front edge at the top (x): hangs from the hip, behind the lower leg (Jade Lancer riding skirt)
SWEEP=0.55                # the hem trails this far backwards
FLARE=0.35                # each side widens this much toward the hem
ZTOP,ZHEM=-3.75,-12.30    # top edge, bottom of hem band: a long panel, to about ankle height
FRINGE=1.00               # deep pleated fringe below the hem band
T=0.40                    # backing thickness
SC_W,SC_P,SC_A=0.80,0.62,0.28   # scale width, row pitch, relief (tabard: 1.0/0.85/0.35, scaled to the smaller panel)
FR,TOPB,HEMB=0.30,0.42,0.80     # frame width, top band, hem band
GOLD=0.24                 # raised gold trim height
def ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def filt(a,r,mode):
    out=a.copy()
    for di in range(-r,r+1):
        for dj in range(-r,r+1):
            if di*di+dj*dj>r*r: continue
            s=np.roll(np.roll(a,di,0),dj,1); out=np.maximum(out,s) if mode=="max" else out+s
    if mode=="mean": out=out/sum(1 for di in range(-r,r+1) for dj in range(-r,r+1) if di*di+dj*dj<=r*r)
    return out
def edge_pad(a,r):
    p=np.pad(a,r,mode="edge"); return p
bpy.ops.wm.open_mainfile(filepath=f"{ROOT}/scenes/rider-printset.blend"); bpy.context.view_layer.update()
def tree(names):
    bm=bmesh.new()
    for n in names:
        o=bpy.data.objects[n]; t=bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); me=bpy.data.meshes.new("t"); t.to_mesh(me); bm.from_mesh(me)
    return BVHTree.FromBMesh(bm)
bv=tree(("Legs_Pose1","Torso_1")); bvL=tree(("Legs_Pose1",)); bvT=tree(("Torso_1",))
xs=np.arange(XB-FLARE-SWEEP-0.1,XF+FLARE+0.1+G/2,G); zs=np.arange(ZHEM-FRINGE-0.05,ZTOP+G/2,G)
X,Z=np.meshgrid(xs,zs,indexing="ij")
for side,label in (((1,"LEFT"),) if "--probe" in sys.argv else ((1,"LEFT"),(-1,"RIGHT"))):
    hit=np.full(X.shape,np.nan); hitL=np.full(X.shape,np.nan); hitT=np.full(X.shape,np.nan)
    for i,x in enumerate(xs):
        for j,z in enumerate(zs):
            o_,d_=Vector((x,30*side,z)),Vector((0,-side,0))
            loc,nor,fi,d=bvL.ray_cast(o_,d_)
            if loc is not None: hitL[i,j]=side*loc.y
            loc,nor,fi,d=bvT.ray_cast(o_,d_)
            if loc is not None: hitT[i,j]=side*loc.y
    hit=np.fmax(hitL,hitT)
    # fill any misses from the nearest valid row above (hangs straight)
    for i in range(len(xs)):
        col=hit[i]; last=np.nanmax(hit)
        for j in range(len(zs)-1,-1,-1):
            if np.isnan(col[j]): col[j]=last
            else: last=col[j]
    # front face: a hanging-cloth drape over the body (natural fall, not a stiff plate).
    #  - hangs from the top edge; where the thigh bulges out it rides over the bulge;
    #  - below a bulge it falls almost straight down (swings back at most SWING per mm);
    #  - above a bulge it cannot kink sharply (APPR per mm); sideways stiffness smooths along the panel.
    def box(a,r,axis):
        pad=[(0,0),(0,0)]; pad[axis]=(r+1,r); c=np.cumsum(np.pad(a,pad,mode="edge"),axis=axis)
        n=a.shape[axis]; hi=np.take(c,np.arange(2*r+1,2*r+1+n),axis=axis); lo=np.take(c,np.arange(0,n),axis=axis); return (hi-lo)/(2*r+1)
    def blur(a,r_mm):
        r=max(1,int(round(r_mm/G)))
        for ax in (0,1): a=box(box(a,r,ax),r,ax)
        return a
    SWING,APPR=0.18,1.1
    def smax(a,r_mm):                            # separable max filter (edge-padded)
        r=max(1,int(round(r_mm/G)))
        for ax in (0,1):
            pad=[(0,0),(0,0)]; pad[ax]=(r,r); p_=np.pad(a,pad,mode="edge"); n=a.shape[ax]
            a=np.max(np.stack([np.take(p_,np.arange(k,k+n),axis=ax) for k in range(0,2*r+1,max(1,r//6))]),0)
        return a
    hs=np.maximum(blur(smax(hit,0.92),0.45),hit)   # lamellar is semi-rigid: rivets and plate edges must not print through
    cloth=hs.copy()
    for it in range(5):
        for j in range(len(zs)-2,-1,-1): cloth[:,j]=np.maximum(cloth[:,j],cloth[:,j+1]-SWING*G)      # falling below a bulge
        for j in range(1,len(zs)): cloth[:,j]=np.maximum(cloth[:,j],cloth[:,j-1]-APPR*G)              # easing out above a bulge
        sm=cloth.copy()
        for ax,r_mm in ((0,1.10),(1,0.70)):
            r=max(1,int(round(r_mm/G))); sm=box(box(sm,r,ax),r,ax)
        cloth=np.maximum(sm,hs)
    wn=np.clip((ZTOP-Z)/(ZTOP-ZHEM+FRINGE),0,1)
    fit=cloth+0.22*wn**2                       # the free hem kicks out a little, clear of the leg
    lift=0.0
    base=fit+lift+0.02+T
    # ---- panel outline (u: back->front, w: top->down) ----
    w=ZTOP-Z                                   # 0 at the top edge
    flare=FLARE*np.clip(w/(ZTOP-ZHEM),0,1)
    sweep=SWEEP*np.clip(w/(ZTOP-ZHEM+FRINGE),0,1)**2
    xb=XB-flare-sweep; xf=XF+flare-sweep
    inside=(X>=xb)&(X<=xf)&(Z>=ZHEM-FRINGE)&(Z<=ZTOP)
    d_side=np.minimum(X-xb,xf-X)               # distance to the side edges
    # fringe strands below the hem band: 0.16 strands, 0.08 slots, slots 0.42 deep
    fr=(Z<ZHEM)
    q=((X-xb)/0.34)%1.0
    slot=fr&(q>0.72)&(Z<ZHEM-0.18)
    cell=inside&~slot
    # ---- relief ----
    rel=np.zeros(X.shape)
    dz_top=ZTOP-Z; dz_hem=Z-ZHEM
    # fish-scale field
    s=(dz_top-TOPB)/SC_P; r=np.floor(s)
    field=np.zeros(X.shape)
    for k in (-1,0):                           # upper row first: it overlaps the lower (roof tiles)
        rr=r+k; off=0.5*(np.mod(rr,2)); qq=(X-xb-FR)/SC_W+off; uc=qq-np.floor(qq)-0.5; v=s-rr
        e=1.0+0.85*(1-np.abs(2*uc))                 # pointed bottom: diamond lamellar as in the concept
        ok=(rr>=0)&(v>=0)&(v<=e)
        val=SC_A*(0.20+0.80*np.clip(v/e,0,1)**0.7)*(1-0.30*np.abs(2*uc))+0.05*np.clip(1-np.abs(uc)/0.07,0,1)*np.clip(v/e,0,1)
        field=np.where(ok&(field==0),val,field)
    field=np.where(field==0,0.05,field)
    rel=field
    # frame (sides), with a 0.04 bevel on the inner edge
    fside=ss((FR-d_side)/0.04+0.5)
    rel=np.maximum(rel,GOLD*fside*(dz_hem>0))
    # top band with two rivets
    top=dz_top<TOPB
    rel=np.where(top,GOLD,rel)
    for rx in (XB+0.55,XF-0.55):
        rd=np.hypot(X-rx,Z-(ZTOP-TOPB/2)); rel=np.where(rd<0.13,GOLD+np.sqrt(np.clip(0.13**2-rd**2,0,None))*0.9,rel)
    # hem band: gold, with a row of alternating triangles (crisp, raised a further 0.12)
    hem=(dz_hem>=0)&(dz_hem<HEMB)
    tw=0.46; u=((X-xb)/tw)%1.0; hv=(dz_hem-0.12)/(HEMB-0.24)  # 0..1 inside the inner strip
    tri_up=(hv>=0)&(hv<=1)&(np.abs(u-0.5)*2<=1-hv)
    rel=np.where(hem,GOLD+0.12*tri_up,rel)
    band2=(dz_hem>=HEMB+0.07)&(dz_hem<HEMB+0.40)      # second, lower band above the gold one: layered hem
    rel=np.where(band2,np.maximum(rel,0.17),rel); rel=np.where((dz_hem>=HEMB)&(dz_hem<HEMB+0.07),0.03,rel)
    # fringe: strands with a rounded profile, slightly lower than the gold
    fv=0.10+0.09*np.sin(np.pi*np.clip(q/0.72,0,1))
    rel=np.where(fr,fv,rel)
    # cord knot at the top front corner (boss) and the cord running down the front frame
    kx,kz=XF-0.05,ZTOP-TOPB-0.15
    kd=np.hypot(X-kx,Z-kz); rel=np.where(kd<0.24,GOLD+0.06+np.sqrt(np.clip(0.24**2-kd**2,0,None)),rel)
    # cord hanging from the knot with a tassel (concept: red cords with tassels at the panel corners)
    cz=np.clip((kz-Z)/2.8,0,1); cx=kx-0.42-0.22*np.sin(cz*np.pi)*1.0-0.10*cz
    onc=(Z<kz)&(Z>kz-2.8); cdist=np.abs(X-cx)
    rel=np.where(onc&(cdist<0.085),np.maximum(rel,SC_A+0.10+np.sqrt(np.clip(0.085**2-cdist**2,0,None))),rel)
    tx,tz0=kx-0.42-0.10,kz-2.8                 # tassel: a bound head and a flared skirt of strands
    hd=np.hypot(X-tx,Z-(tz0-0.02)); rel=np.where(hd<0.15,np.maximum(rel,SC_A+0.10+np.sqrt(np.clip(0.15**2-hd**2,0,None))),rel)
    tv=np.clip((tz0-0.12-Z)/0.85,0,1); half=0.11+0.13*tv; tin=(Z<tz0-0.12)&(Z>tz0-0.97)&(np.abs(X-tx)<half)
    strand=0.5+0.5*np.cos((X-tx)/np.maximum(half,1e-6)*np.pi*2.5)
    rel=np.where(tin,np.maximum(rel,SC_A+0.07+0.07*strand*np.sqrt(np.clip(1-((X-tx)/half)**2,0,None))),rel)
    top_h=base+rel; bot_h=np.maximum(hit+0.02,base-1.10)
    # thin plate edge: within 0.4 mm of the outline the plate is at most 0.55 mm (+relief) thick
    d_edge=np.minimum(np.minimum(d_side,ZTOP-Z),Z-(ZHEM-FRINGE))
    edge_cap=base-np.where(d_edge<0.4,0.55+(1.10-0.55)*ss(d_edge/0.4),1.10)
    bot_h=np.maximum(hit+0.02,edge_cap)
    cell&=~(bot_h>top_h-0.35)                  # never thinner than 0.35: trim the odd cell where the body pokes out   # a plate <=1.1 mm (+relief) thick: hangs free where the body falls away
    # cells: inside the outline; node heights fine everywhere
    cm=cell[:-1,:-1]&cell[1:,:-1]&cell[:-1,1:]&cell[1:,1:]
    o,nm=HB.hf_solid(f"Tasset_{label}",np.zeros(3),np.array([1.0,0,0]),np.array([0,0,1.0]),np.array([0,side*1.0,0]),xs,zs,top_h,bot_h,cm)
    f,nm2,bd,vol=HB.stats(o)
    thin=np.min((top_h-bot_h)[cell])
    out=f"{ROOT}/exports/print-set/{12 if side>0 else 13}_Tasset_{label}_Lamellar.stl"
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=out,export_selected_objects=True)
    # ---- fused version: embedded 0.15 mm into the legs (no thin slits), 0.05 mm clear of the torso
    gapL=edge_cap-hitL
    botF=np.where(np.isnan(hitL)|(gapL>0.6),edge_cap,hitL-0.15)
    botF=np.where(np.isnan(hitT),botF,np.maximum(botF,hitT+0.05))
    cellF=cell&(botF<top_h-0.35)
    cmF=cellF[:-1,:-1]&cellF[1:,:-1]&cellF[:-1,1:]&cellF[1:,1:]
    oF,nmF=HB.hf_solid(f"TassetFuse_{label}",np.zeros(3),np.array([1.0,0,0]),np.array([0,0,1.0]),np.array([0,side*1.0,0]),xs,zs,top_h,botF,cmF)
    for x in bpy.data.objects: x.select_set(x is oF)
    bpy.ops.wm.stl_export(filepath=f"{ROOT}/exports/work/legs/tasset_fuse_{label}.stl",export_selected_objects=True)
    print(f"fuse solid {label}: {HB.stats(oF)}, embedded cells {np.mean((botF<hitL)[cellF])*100:.0f}%")
    co=np.array([v.co[:] for v in o.data.vertices])
    touch=np.mean((bot_h-hit)[cell]<0.05); print(f"lift {lift:.2f} max thick {np.max((top_h-bot_h)[cell]):.2f} contact {touch*100:.0f}% of panel, median gap {np.median((bot_h-hit-0.02)[cell]):.2f}"); print(f"TASSET {label}: {f:,} tris NM {nm2} boundary {bd} vol {vol:.2f} mm3 min thick {thin:.2f} size {np.ptp(co,0).round(2)} -> {out.split('/')[-1]}")
bpy.ops.wm.save_mainfile(filepath=f"{ROOT}/scenes/rider-tassets.blend")
