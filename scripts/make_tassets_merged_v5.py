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
XB,XF=-6.1,-0.5            # back / front edge at the top (x): hangs from the hip, behind the lower leg (Jade Lancer riding skirt)
SWEEP=0.0                # the hem trails this far backwards
FLARE=0.0                # each side widens this much toward the hem
ZTOP,ZHEM=-3.30,-7.60    # top edge, bottom of hem band: a long panel, to about ankle height
FRINGE=1.10               # deep pleated fringe below the hem band
T=0.10                    # backing thickness
SC_W,SC_P,SC_A=1.12,0.86,0.30   # scale width, row pitch, relief (tabard: 1.0/0.85/0.35, scaled to the smaller panel)
FR,TOPB,HEMB=0.0,0.0,0.0
RC=0.8                    # radius of the rounded lower corners     # frame width, top band, hem band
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
    SWING,APPR=1.6,1.6
    def smax(a,r_mm):                            # separable max filter (edge-padded)
        r=max(1,int(round(r_mm/G)))
        for ax in (0,1):
            pad=[(0,0),(0,0)]; pad[ax]=(r,r); p_=np.pad(a,pad,mode="edge"); n=a.shape[ax]
            a=np.max(np.stack([np.take(p_,np.arange(k,k+n),axis=ax) for k in range(0,2*r+1,max(1,r//6))]),0)
        return a
    ho=np.minimum(smax(-smax(-hit,0.45),0.45),hit)      # rivets taken off the surface the skirt lies on (they sit inside the skirt's thickness)
    hs=np.maximum(blur(ho,0.22),ho)                  # lies on the armour itself: only rivets are bridged   # lamellar is semi-rigid: rivets and plate edges must not print through
    cloth=hs.copy()
    for it in range(5):
        for j in range(len(zs)-2,-1,-1): cloth[:,j]=np.maximum(cloth[:,j],cloth[:,j+1]-SWING*G)      # falling below a bulge
        for j in range(1,len(zs)): cloth[:,j]=np.maximum(cloth[:,j],cloth[:,j-1]-APPR*G)              # easing out above a bulge
        sm=cloth.copy()
        for ax,r_mm in ((0,0.20),(1,0.20)):
            r=max(1,int(round(r_mm/G))); sm=box(box(sm,r,ax),r,ax)
        cloth=np.maximum(sm,hs)
    wn=np.clip((ZTOP-Z)/(ZTOP-ZHEM+FRINGE),0,1)
    fit=cloth+0.05*wn**2                       # the free hem kicks out a little, clear of the leg
    lift=0.0
    base=fit+lift+0.02+T
    need=np.maximum(hit+0.10-base,0); base=np.maximum(base+1.2*blur(smax(need,0.30),0.22),hit+0.10)      # a soft swell over each rivet, no ridges
    # ---- panel outline (u: back->front, w: top->down) ----
    w=ZTOP-Z                                   # 0 at the top edge
    flare=FLARE*np.clip(w/(ZTOP-ZHEM),0,1)
    sweep=SWEEP*np.clip(w/(ZTOP-ZHEM+FRINGE),0,1)**2
    xb=XB-flare-sweep; xf=XF+flare-sweep
    pc=X-(xb+xf)/2; hw=(xf-xb)/2; Lh=ZTOP-ZHEM
    cx=np.abs(pc)-(hw-RC); cz=w-(Lh-RC); corner=(cx>0)&(cz>0)
    d_side=np.where(corner,RC-np.hypot(cx,cz),np.minimum(hw-np.abs(pc),Lh-w))      # distance to the side / lower outline
    plate=(d_side>0)&(Z<=ZTOP)
    def dside(xq,zq):
        pq=xq-(XB+XF)/2; wq=ZTOP-zq; cxq=np.abs(pq)-(hw-RC); czq=wq-(Lh-RC)
        return np.where((cxq>0)&(czq>0),RC-np.hypot(cxq,czq),np.minimum(hw-np.abs(pq),Lh-wq))
    zb=ZHEM+np.where(cx>0,RC-np.sqrt(np.clip(RC**2-np.clip(cx,0,RC)**2,0,None)),0.0)     # lower outline height in every column
    fr=(Z<zb)&~plate&(np.abs(pc)<hw-0.45*RC)&(Z>=ZHEM-FRINGE)
    q=((X-xb)/0.42)%1.0; sid=np.floor((X-xb)/0.42); slen=FRINGE*(0.84+0.16*np.cos(sid*2.4))
    slot=fr&(((q>0.72)&(Z<zb-0.30))|(Z<zb-slen))
    inside=plate|fr
    cell=inside&~slot
    # ---- relief ----
    rel=np.zeros(X.shape)
    dz_top=ZTOP-Z; dz_hem=Z-ZHEM
    # fish-scale field
    GAPMAX=0.45; _g=np.where(np.isnan(hitL),9.0,fit-hitL)[plate]; print('gap of the skirt surface over the armour inside the outline: median %.2f, 75%% %.2f, 90%% %.2f, share under 0.4: %.0f%%, under 0.85: %.0f%%'%(np.median(_g),np.percentile(_g,75),np.percentile(_g,90),100*np.mean(_g<0.4),100*np.mean(_g<0.85)),flush=True)
    s=(dz_top-TOPB)/SC_P; r=np.floor(s)
    field=np.zeros(X.shape)
    for k in (-1,0):                           # upper row first: it overlaps the lower (roof tiles)
        rr=r+k; off=0.5*(np.mod(rr,2)); qq=(X-xb-FR)/SC_W+off; uc=qq-np.floor(qq)-0.5; v=s-rr
        e=1.0+0.50*np.sqrt(np.clip(1-(2*uc)**2,0,1))      # round bottom: fish scales as in the painted reference
        ci=np.floor(qq); xc=XB+FR+(ci+0.5-off)*SC_W; zc=ZTOP-TOPB-(rr+0.6)*SC_P
        xcl=np.clip(xc,XB+0.35,XF-0.35); ix=np.clip(np.rint((xcl-xs[0])/G).astype(int),0,len(xs)-1); iz=np.clip(np.rint((zc-zs[0])/G).astype(int),0,len(zs)-1)
        gapc=np.where(np.isnan(hitL[ix,iz]),9.0,fit[ix,iz]-hitL[ix,iz])                    # how far the skirt would stand off the armour at this scale
        ok=(rr>=0)&(v>=0)&(v<=e)&(dside(xcl,zc)>0.10)&(np.abs(pc)<hw)&(gapc<GAPMAX)          # whole scales, only where they lie on the armour; straight sides
        val=SC_A*(0.22+0.78*np.clip(v/e,0,1)**0.8)*(1-0.28*(2*uc)**2)
        field=np.where(ok&(field==0),val,field)
    scale=field>0
    rel=field
    # frame (sides), with a 0.04 bevel on the inner edge
    fside=ss((FR-d_side)/0.04+0.5)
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
    fv=0.10+0.12*np.sin(np.pi*np.clip(q/0.72,0,1))
    zlow=np.where(scale,Z,99.0).min(axis=1); has=zlow<90; zref=zlow.copy(); rw=int(round(0.65/G))
    for i in range(len(xs)): zref[i]=zlow[max(0,i-rw):i+rw+1].min()
    fr=~scale&has[:,None]&(Z<zlow[:,None])&(Z>=zref[:,None]-slen)&(np.abs(pc)<hw-0.3)      # strands hang from the lowest scales
    slot=fr&(q>0.72)
    rel=np.where(scale,field,np.where(fr,fv,0.0)); cell=scale|(fr&~slot)
    top_h=base+rel; bot_h=np.maximum(hit+0.02,base-1.10)
    # thin plate edge: within 0.4 mm of the outline the plate is at most 0.55 mm (+relief) thick
    d_edge=np.minimum(np.minimum(d_side,ZTOP-Z),Z-(ZHEM-FRINGE))
    edge_cap=base-0.40
    bot_h=np.maximum(hit+0.02,edge_cap)
    cell&=~(~np.isnan(hitT)&(hitT>bot_h-0.05))       # under the belt / torso: cut, so the skirt emerges from beneath it
    cellS=cell&~(bot_h>top_h-0.22); cell=cell if True else cellS                  # never thinner than 0.35: trim the odd cell where the body pokes out   # a plate <=1.1 mm (+relief) thick: hangs free where the body falls away
    # cells: inside the outline; node heights fine everywhere
    cm=cell[:-1,:-1]&cell[1:,:-1]&cell[:-1,1:]&cell[1:,1:]
    o,nm=HB.hf_solid(f"Tasset_{label}",np.zeros(3),np.array([1.0,0,0]),np.array([0,0,1.0]),np.array([0,side*1.0,0]),xs,zs,top_h,bot_h,cm)
    f,nm2,bd,vol=HB.stats(o)
    thin=np.min((top_h-bot_h)[cell])
    out=f"{ROOT}/exports/work/tassets_mock_v5/{12 if side>0 else 13}_Tasset_{label}_Lamellar.stl"
    for x in bpy.data.objects: x.select_set(x is o)
    bpy.ops.wm.stl_export(filepath=out,export_selected_objects=True)
    # ---- fused version: embedded 0.15 mm into the legs (no thin slits), 0.05 mm clear of the torso
    gapL=edge_cap-hitL
    botF=np.where(np.isnan(hitL)|(gapL>0.25),edge_cap,hitL-0.15)
    botF=np.where(np.isnan(hitT),botF,np.maximum(botF,hitT+0.05))
    cellF=cell&(botF<top_h-0.10)
    cmF=cellF[:-1,:-1]&cellF[1:,:-1]&cellF[:-1,1:]&cellF[1:,1:]
    oF,nmF=HB.hf_solid(f"TassetFuse_{label}",np.zeros(3),np.array([1.0,0,0]),np.array([0,0,1.0]),np.array([0,side*1.0,0]),xs,zs,top_h,botF,cmF)
    for x in bpy.data.objects: x.select_set(x is oF)
    bpy.ops.wm.stl_export(filepath=f"{ROOT}/exports/work/tassets_mock_v5/fuse_{label}.stl",export_selected_objects=True)
    print(f"fuse solid {label}: {HB.stats(oF)}, embedded cells {np.mean((botF<hitL)[cellF])*100:.0f}%")
    co=np.array([v.co[:] for v in o.data.vertices])
    touch=np.mean((bot_h-hit)[cell]<0.05); print(f"lift {lift:.2f} max thick {np.max((top_h-bot_h)[cell]):.2f} contact {touch*100:.0f}% of panel, median gap {np.median((bot_h-hit-0.02)[cell]):.2f}"); print(f"TASSET {label}: {f:,} tris NM {nm2} boundary {bd} vol {vol:.2f} mm3 min thick {thin:.2f} size {np.ptp(co,0).round(2)} -> {out.split('/')[-1]}")
print("mock done")
