"""Procedural Chinese cloud-scroll (xiangyun / ruyi) motifs as stroked vector paths.
motif(name) -> list of polylines (N x 2 arrays, motif units, centred on 0,0)
rasterise(polys, U, V, width) -> boolean mask on a grid (U,V in mm)"""
import numpy as np
def spiral(c,R,turns,a0,d,shrink=0.82,n=220):
    t=np.linspace(0,1,n); r=R*(1-shrink*t); a=a0+d*2*np.pi*turns*t
    return np.stack([c[0]+r*np.cos(a),c[1]+r*np.sin(a)],1)
def bez(p0,p1,p2,p3,n=60):
    t=np.linspace(0,1,n)[:,None]; return (1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*p3
def tang(P,i):
    k=1 if i==0 else -2; v=P[i+k]-P[i] if i==0 else P[-1]-P[-3]; return v/np.linalg.norm(v)
def s_scroll(cA,RA,cB,RB,dA=1,dB=-1,a0A=-np.pi/2,a0B=np.pi/2,turnsA=1.3,turnsB=1.1,k=0.5):
    A=spiral(cA,RA,turnsA,a0A,dA)[::-1]          # centre -> outer end
    B=spiral(cB,RB,turnsB,a0B,dB)                # outer end -> centre
    pa=A[-1]; ta=tang(A,-1); pb=B[0]; tb=tang(B,0)
    L=np.linalg.norm(pb-pa)*k
    return np.concatenate([A,bez(pa,pa+ta*L,pb-tb*L,pb),B])
def mirror(P): Q=P.copy(); Q[:,0]*=-1; return Q
def motif(name):
    if name=="shin":     # stem rising from the bottom, splitting into two outward-curling cloud spirals,
                         # each with a smaller scroll sweeping out below (front greave)
        big=spiral((0.62,0.30),0.40,1.35,np.pi,-1)
        stem=bez(np.array([0.0,-0.80]),np.array([0.0,-0.35]),np.array([0.22,-0.12]),big[0])
        small=spiral((1.02,-0.40),0.24,1.15,-np.pi/2,1)
        sweep=bez(np.array([0.03,-0.66]),np.array([0.35,-0.76]),np.array([0.70,-0.64]),small[0])
        wisp=spiral((0.17,0.70),0.13,1.0,np.pi*1.5,-1)
        half=[np.concatenate([stem,big]),np.concatenate([sweep,small]),wisp]
        return half+[mirror(p) for p in half]
    if name=="knee":     # ruyi cloud head: two inward spirals joined in a heart-shaped point
        L=spiral((-0.42,0.18),0.36,1.25,np.pi*0.95,-1)[::-1]
        tipL=bez(L[-1],L[-1]+np.array([0.0,-0.35]),np.array([-0.15,-0.55]),np.array([0.0,-0.72]))
        top=spiral((0.15,0.60),0.12,1.0,np.pi*1.5,-1)
        half=[np.concatenate([L,tipL]),top]
        return half+[mirror(p) for p in half]
    raise KeyError(name)
def place(polys,scale,rot_deg,off):
    a=np.radians(rot_deg); R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
    return [(P*scale)@R.T+np.asarray(off) for P in polys]
def rasterise(polys,U,V,width):
    """distance-to-polyline < width/2, with round caps"""
    D=np.full(U.shape,1e9)
    for P in polys:
        for a,b in zip(P[:-1],P[1:]):
            d=b-a; L2=max(d@d,1e-12)
            lo=np.minimum(a,b)-width; hi=np.maximum(a,b)+width
            i0,i1=np.searchsorted(U[:,0],[lo[0],hi[0]]); j0,j1=np.searchsorted(V[0],[lo[1],hi[1]])
            if i1<=i0 or j1<=j0: continue
            u=U[i0:i1,j0:j1]-a[0]; v=V[i0:i1,j0:j1]-a[1]
            t=np.clip((u*d[0]+v*d[1])/L2,0,1); dd=np.hypot(u-t*d[0],v-t*d[1])
            D[i0:i1,j0:j1]=np.minimum(D[i0:i1,j0:j1],dd)
    return D

# ---------------------------------------------------------------------------
# Bold gold greave ornament from the Chinese-marine concept: a pointed flame crest
# on the knee and a thick band running down the shin into a large volute.
def _ss(t): t=np.clip(t,0,1); return t*t*(3-2*t)
def greave_bands(kind):
    """list of (polyline in motif units, width in motif units)"""
    if kind=="shin":
        vol=spiral((0.54,-0.45),0.52,1.25,np.pi,1,shrink=0.78)
        stem=bez(np.array([-0.02,1.00]),np.array([-0.02,0.50]),np.array([0.04,0.00]),vol[0])
        br=spiral((-0.40,0.44),0.29,1.15,np.pi,-1,shrink=0.78)
        branch=bez(np.array([0.02,0.02]),np.array([-0.25,0.02]),np.array([-0.69,0.10]),br[0])
        return [(np.concatenate([stem,vol]),0.25),(np.concatenate([branch,br]),0.17)]
    if kind=="knee":      # curls flanking the crest
        c=spiral((0.52,-0.52),0.24,1.15,np.pi*0.5,-1,shrink=0.78)
        arm=bez(np.array([0.0,-0.95]),np.array([0.25,-0.95]),np.array([0.52,-0.60]),c[0]) if False else bez(np.array([0.05,-0.90]),np.array([0.30,-1.00]),np.array([0.80,-0.80]),c[0])
        half=[(np.concatenate([arm,c]),0.17)]
        return half+[(mirror(p),w) for p,w in half]
    return []
def leaf_halfwidth(y,y0=-0.95,y1=1.15,wmax=0.62):
    s=np.clip((y-y0)/(y1-y0),0,1); f=(s**0.55)*((1-s)**0.95); return wmax*f/0.5106
def greave_relief(kind,U,V,scale,rot_deg,off,mirror_x=False,H=0.28,G=0.01):
    """relief (mm) and mask on the grid U,V (mm) for the placed ornament"""
    a=np.radians(rot_deg); du=U-off[0]; dv=V-off[1]
    x=( np.cos(a)*du+np.sin(a)*dv)/scale; y=(-np.sin(a)*du+np.cos(a)*dv)/scale
    if mirror_x: x=-x
    rel=np.zeros(U.shape)
    xs=x[:,0] if abs(a)<1e-9 else None
    for P,w in greave_bands(kind):
        # distance in motif units via rasterise on (x,y): needs monotone grids, so do it per segment directly
        D=np.full(U.shape,1e9)
        for p,q in zip(P[:-1:2],P[2::2]):
            d=q-p; L2=max(d@d,1e-12); t=np.clip(((x-p[0])*d[0]+(y-p[1])*d[1])/L2,0,1)
            near=(np.abs(x-(p[0]+q[0])/2)<w+np.abs(d[0]))&(np.abs(y-(p[1]+q[1])/2)<w+np.abs(d[1]))
            dd=np.hypot(x-p[0]-t*d[0],y-p[1]-t*d[1]); D=np.where(near,np.minimum(D,dd),D)
        hw=w/2; Dmm=(hw-D)*scale                           # mm inside the band edge
        rel=np.maximum(rel,H*_ss(Dmm/0.09)*(1+0.12*_ss((Dmm-0.09)/max(hw*scale-0.09,1e-6))))
    if kind=="knee":
        w=leaf_halfwidth(y); inside=(np.abs(x)<w)&(y>-0.95)&(y<1.15)
        d_in=np.where(inside,(w-np.abs(x)),0)*scale        # ~mm from the outline (horizontal measure)
        d_in=np.minimum(d_in,np.minimum(y+0.95,1.15-y)*scale*0.8)
        body=H*_ss(d_in/0.10)
        groove=0.07*np.exp(-((d_in-0.20)/0.045)**2)        # inner contour line
        ridge=0.11*np.clip(1-np.abs(x)*scale/0.16,0,1)*_ss((y+0.75)/0.3)*_ss((1.0-y)/0.4)
        rel=np.maximum(rel,np.where(inside,body-groove*(d_in>0.1)+ridge*(d_in>0.22),0))
    return rel,rel>0.004
