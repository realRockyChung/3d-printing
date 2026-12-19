import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""MOCK v3 (painted reference photo): rounded fish scales, plain gold hem, long loose fringe. Writes to exports/work/tassets_mock_v4/.
Lamellar thigh skirts (tassets), left + right, as separate printable parts.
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
XB,XF=-6.3,-2.1            # back / front edge at the top (x): hangs from the hip, behind the lower leg (Jade Lancer riding skirt)
SWEEP=0.0                # the hem trails this far backwards
FLARE=0.60                # each side widens this much toward the hem
ZTOP,ZHEM=-3.30,-10.50    # top edge, bottom of hem band: a long panel, to about ankle height
FRINGE=1.90               # deep pleated fringe below the hem band
T=0.40                    # backing thickness
SC_W,SC_P,SC_A=0.98,0.90,0.30   # scale width, row pitch, relief (tabard: 1.0/0.85/0.35, scaled to the smaller panel)
FR,TOPB,HEMB=0.20,0.40,0.52
FRONTB=0.56               # the wide double-ridge border on the leading edge
ZCUT=-3.90                # the top edge: level, 0.15 mm below the underside of the torso part (z=-3.75), so the skirt belongs to the legs alone
TILT=17.0                 # the panel leans back toward the hem, as in the painted reference
SIDE=0.8                  # sideways stiffness of the drape (mm per mm)
RC=0.25                    # radius of the rounded lower corners     # frame width, top band, hem band
GOLD=0.16                 # raised gold trim height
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
xs=np.arange(XB-FLARE-SWEEP-0.1-2.8,XF+FLARE+0.1+G/2,G); zs=np.arange(ZHEM-FRINGE-0.05,ZTOP+1.0+G/2,G)
X,Z=np.meshgrid(xs,zs,indexing="ij"); Xg,Zg=X,Z
for side,label in (((1,"LEFT"),) if "--probe" in sys.argv else ((1,"LEFT"),(-1,"RIGHT"))):
    X,Z=Xg,Zg                                   # the tilt below re-lays X,Z per side: start each side from the plain grid
    hit=np.full(X.shape,np.nan); hitL=np.full(X.shape,np.nan); hitT=np.full(X.shape,np.nan)
    for i,x in enumerate(xs):
        for j,z in enumerate(zs):
            o_,d_=Vector((x,30*side,z)),Vector((0,-side,0))
            loc,nor,fi,d=bvL.ray_cast(o_,d_)
            if loc is not None: hitL[i,j]=side*loc.y
            loc,nor,fi,d=bvT.ray_cast(o_,d_)
            if loc is not None: hitT[i,j]=side*loc.y
    hit=hitL.copy()
    # fill any misses from the nearest valid row above (hangs straight)
    for i in range(len(xs)):
        col=hit[i]; last=np.nan
        for j in range(len(zs)-1,-1,-1):
            if np.isnan(col[j]): col[j]=last
            else: last=col[j]
    for i in range(len(xs)):
        col=hit[i]; last=np.nan
        for j in range(len(zs)):
            if np.isnan(col[j]): col[j]=last
            else: last=col[j]
    hit=np.where(np.isnan(hit),np.nanmin(hit),hit)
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
    SWING,APPR=0.30,1.1
    def smax(a,r_mm):                            # separable max filter (edge-padded)
        r=max(1,int(round(r_mm/G)))
        for ax in (0,1):
            pad=[(0,0),(0,0)]; pad[ax]=(r,r); p_=np.pad(a,pad,mode="edge"); n=a.shape[ax]
            a=np.max(np.stack([np.take(p_,np.arange(k,k+n),axis=ax) for k in range(0,2*r+1,max(1,r//6))]),0)
        return a
    ho=np.minimum(smax(-smax(-hit,0.45),0.45),hit)      # rivets taken off the surface the skirt lies on (they sit inside the skirt's thickness)
    hs=np.maximum(blur(smax(ho,0.35),0.35),ho)                  # lies on the armour itself: only rivets are bridged   # lamellar is semi-rigid: rivets and plate edges must not print through
    cloth=hs.copy()
    for it in range(5):
        for j in range(len(zs)-2,-1,-1): cloth[:,j]=np.maximum(cloth[:,j],cloth[:,j+1]-SWING*G)      # falling below a bulge
        for j in range(1,len(zs)): cloth[:,j]=np.maximum(cloth[:,j],cloth[:,j-1]-APPR*G)              # easing out above a bulge
        for i in range(len(xs)-2,-1,-1): cloth[i,:]=np.maximum(cloth[i,:],cloth[i+1,:]-SIDE*G)
        for i in range(1,len(xs)): cloth[i,:]=np.maximum(cloth[i,:],cloth[i-1,:]-SIDE*G)
        sm=cloth.copy()
        for ax,r_mm in ((0,0.30),(1,0.25)):
            r=max(1,int(round(r_mm/G))); sm=box(box(sm,r,ax),r,ax)
        cloth=np.maximum(sm,hs)
    wn=np.clip((ZTOP-Z)/(ZTOP-ZHEM+FRINGE),0,1)
    _sm=blur(cloth,0.30); _d=np.maximum(hs-_sm,0); cloth=np.maximum(_sm+1.05*blur(smax(_d,0.60),0.50),hs)      # armour edges under the skirt become a soft swell, not a crease
    fit=cloth+0.05*wn**2                       # the free hem kicks out a little, clear of the leg
    lift=0.0
    base=fit+lift+0.02+T
    need=np.maximum(hit+0.42-base,0); base=np.maximum(base+1.05*blur(smax(need,0.70),0.45),hit+0.36)      # a broad low swell over rivets and the plate rim      # a soft swell over each rivet, no ridges
    # ---- panel outline (u: back->front, w: top->down) ----
    _th=np.radians(TILT); _x0=(XB+XF)/2; _dx=X-_x0; _dz=ZTOP-Z
    X=_x0+_dx*np.cos(_th)+_dz*np.sin(_th); Z=ZTOP-(_dz*np.cos(_th)-_dx*np.sin(_th))
    w=ZTOP-Z                                   # 0 at the top edge
    flare=FLARE*np.clip(w/(ZTOP-ZHEM),0,1)
    sweep=SWEEP*np.clip(w/(ZTOP-ZHEM+FRINGE),0,1)**2
    xb=XB-flare-sweep; xf=XF+flare-sweep
    pc=X-(xb+xf)/2; hw=(xf-xb)/2; Lh=ZTOP-ZHEM
    cx=np.abs(pc)-(hw-RC); cz=w-(Lh-RC); corner=(cx>0)&(cz>0)
    d_side=np.where(corner,RC-np.hypot(cx,cz),np.minimum(hw-np.abs(pc),Lh-w))      # distance to the side / lower outline
    plate=(d_side>0)&(Z<=ZTOP)&((ZTOP-_dz)<=ZCUT)
    zb=ZHEM+np.where(cx>0,RC-np.sqrt(np.clip(RC**2-np.clip(cx,0,RC)**2,0,None)),0.0)     # lower outline height in every column
    fr=(Z<zb)&~plate&(Z>=ZHEM-FRINGE)
    dep=np.clip(zb-Z,0,None); Xf=(xb+xf)/2+pc/(1+0.10*dep/FRINGE); PT=0.46
    def tufts(ph,lenf,hgt):
        qa=((Xf-xb)/PT+ph)%1.0-0.5; sid=np.floor((Xf-xb)/PT+ph); ln=FRINGE*lenf*(0.86+0.14*np.cos(sid*2.4)); t=np.clip(dep/ln,0,1)
        hwf=0.54*(1-t**1.7); ok=(dep<ln)&(np.abs(qa)<hwf)&(hwf*PT*2>0.15)
        return ok,np.where(ok,0.05+hgt*np.sqrt(np.clip(1-(qa/np.maximum(hwf,1e-6))**2,0,1))*(1-0.35*t),0.0)
    okA,hA=tufts(0.0,1.0,0.24); okB,hB=tufts(0.5,0.74,0.12)
    fr&=(np.abs(Xf-(xb+xf)/2)<hw-0.05); slot=fr&~(okA|okB); fv=np.maximum(hA,hB)
    inside=plate|fr
    cell=inside&~slot
    # ---- relief ----
    rel=np.zeros(X.shape)
    dz_top=ZTOP-Z; dz_hem=Z-ZHEM
    # fish-scale field
    s=(dz_top-TOPB)/SC_P; r=np.floor(s)
    field=np.zeros(X.shape)
    for k in (-1,0):                           # upper row first: it overlaps the lower (roof tiles)
        rr=r+k; off=0.5*(np.mod(rr,2)); qq=(X-xb-FR)/SC_W+off; uc=qq-np.floor(qq)-0.5; v=s-rr
        e=1.0+0.50*np.sqrt(np.clip(1-(2*uc)**2,0,1))      # round bottom: fish scales as in the painted reference
        ok=(rr>=0)&(v>=0)&(v<=e)
        val=SC_A*(0.22+0.78*np.clip(v/e,0,1)**0.8)*(1-0.28*(2*uc)**2)
        field=np.where(ok&(field==0),val,field)
    field=np.where(field==0,0.05,field)
    rel=field
    # frame (sides), with a 0.04 bevel on the inner edge
    d_front=hw-pc; d_rear=hw+pc; d_bot=(ZTOP-ZHEM)-(ZTOP-Z); d_top=ZCUT-(ZTOP-_dz)
    def ridge2(t): return np.maximum(np.clip(1-((t-0.26)/0.20)**2,0,1),np.clip(1-((t-0.76)/0.20)**2,0,1))**0.6
    g=np.zeros(X.shape)
    g=np.where(d_rear<FR,0.14+0.10*np.sin(np.pi*np.clip(d_rear/FR,0,1)),g)
    g=np.where(d_top<TOPB,0.20*ss(d_top/0.06),g)
    g=np.where(d_bot<HEMB,0.12+GOLD*ridge2(d_bot/HEMB),g)
    g=np.where(d_front<FRONTB,np.maximum(g,0.12+GOLD*ridge2(d_front/FRONTB)),g)
    rel=np.where((g>0)&plate,g,rel)
    # top band with two rivets
    top=dz_top<TOPB
    # hem band: gold, with a row of alternating triangles (crisp, raised a further 0.12)
    hem=(dz_hem>=0)&(dz_hem<HEMB)
    tw=0.46; u=((X-xb)/tw)%1.0; hv=(dz_hem-0.12)/(HEMB-0.24)  # 0..1 inside the inner strip
    tri_up=(hv>=0)&(hv<=1)&(np.abs(u-0.5)*2<=1-hv)
    pass
    band2=(dz_hem>=HEMB+0.07)&(dz_hem<HEMB+0.40)      # second, lower band above the gold one: layered hem
    pass
    # fringe: strands with a rounded profile, slightly lower than the gold
    rel=np.where(fr,fv,rel)
    top_h=base+rel; bot_h=np.maximum(hit+0.02,base-1.10)
    # thin plate edge: within 0.4 mm of the outline the plate is at most 0.55 mm (+relief) thick
    d_edge=np.minimum(np.minimum(d_side,d_top),Z-(ZHEM-FRINGE))
    edge_cap=base-np.where(d_edge<0.4,0.45+0.15*ss(d_edge/0.4),0.60)
    bot_h=np.maximum(hit+0.02,edge_cap)
    # (no cut against the torso: the skirt stays wholly below it and is shaped by the legs only)       # under the belt / torso: cut, so the skirt emerges from beneath it
    cell&=~(bot_h>top_h-0.30)                  # never thinner than 0.35: trim the odd cell where the body pokes out   # a plate <=1.1 mm (+relief) thick: hangs free where the body falls away
    # cells: inside the outline; node heights fine everywhere
    cm=cell[:-1,:-1]&cell[1:,:-1]&cell[:-1,1:]&cell[1:,1:]
    o,nm=HB.hf_solid(f"Tasset_{label}",np.zeros(3),np.array([1.0,0,0]),np.array([0,0,1.0]),np.array([0,side*1.0,0]),xs,zs,top_h,bot_h,cm)
    f,nm2,bd,vol=HB.stats(o)
    thin=np.min((top_h-bot_h)[cell])
    _pl=plate&~np.isnan(hitL); print('cells of the scale panel trimmed as too thin: %d of %d'%(int((_pl&~cell).sum()),int(_pl.sum())),flush=True)
    out=f"{ROOT}/exports/work/tassets_mock_v9/{12 if side>0 else 13}_Tasset_{label}_Lamellar.stl"
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=out,export_selected_objects=True)
    # ---- fused version: embedded 0.15 mm into the legs (no thin slits), 0.05 mm clear of the torso
    gapL=edge_cap-hitL
    botF=np.where(np.isnan(hitL)|(gapL>0.30),edge_cap,hitL-0.15)
    botF=np.where(np.isnan(hitT),botF,np.maximum(botF,hitT+0.05))
    cellF=cell&(botF<top_h-0.10)
    cmF=cellF[:-1,:-1]&cellF[1:,:-1]&cellF[:-1,1:]&cellF[1:,1:]
    oF,nmF=HB.hf_solid(f"TassetFuse_{label}",np.zeros(3),np.array([1.0,0,0]),np.array([0,0,1.0]),np.array([0,side*1.0,0]),xs,zs,top_h,botF,cmF)
    for x in bpy.data.objects: x.select_set(x is oF)
    bpy.ops.wm.stl_export(filepath=f"{ROOT}/exports/work/tassets_mock_v9/fuse_{label}.stl",export_selected_objects=True)
    print('free-hanging share of the panel: %.0f%%; stand-off over the armour where it lies on it: median %.2f mm'%(100*np.mean((gapL>0.30)[cellF]|np.isnan(hitL)[cellF]),np.nanmedian(gapL[cellF&(gapL<=0.30)]+0.45)),flush=True)
    print(f"fuse solid {label}: {HB.stats(oF)}, embedded cells {np.mean((botF<hitL)[cellF])*100:.0f}%")
    co=np.array([v.co[:] for v in o.data.vertices])
    touch=np.mean((bot_h-hit)[cell]<0.05); print(f"lift {lift:.2f} max thick {np.max((top_h-bot_h)[cell]):.2f} contact {touch*100:.0f}% of panel, median gap {np.median((bot_h-hit-0.02)[cell]):.2f}"); print(f"TASSET {label}: {f:,} tris NM {nm2} boundary {bd} vol {vol:.2f} mm3 min thick {thin:.2f} size {np.ptp(co,0).round(2)} -> {out.split('/')[-1]}")
print("mock done")
