import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Lift the helmet plume: re-pose it along its own centre line (side view), opening the arc so the tail streams back
above the jetbike's rear fairing instead of hanging down into it. Strand length and thickness are kept: every plume
vertex keeps its position along and across the centre line; only the line's bend is reduced.
usage: -- in.stl out.stl [lift_deg=45]     (scene frame, as exports/print-set/03_Head_ChineseMarine.stl)"""
import bpy, sys, numpy as np
a=sys.argv[sys.argv.index("--")+1:]; src,dst=a[:2]; LIFT=float(a[2]) if len(a)>2 else 45.0
S=_ROOT+"/exports/work/scratch"
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=src); o=bpy.context.selected_objects[0]
n=len(o.data.vertices); P=np.zeros(n*3); o.data.vertices.foreach_get("co",P); P=P.reshape(-1,3)
# helmet shell (an ellipsoid about the dome) is never moved
HC=np.array([-7.1,-0.06,10.3]); HR=np.array([4.15,3.75,3.85]); dh=np.sqrt((((P-HC)/HR)**2).sum(1))
cand=(dh>1.02)&(P[:,2]>9.3)
Q=P[cand][:,[0,2]]
# centre line in the side view: a hand-seeded polyline refined to the plume's own middle (Lloyd), then smoothed and resampled
seed=np.array([(-6.2,14.0),(-6.3,15.4),(-7.4,16.3),(-8.9,16.1),(-10.2,15.1),(-11.3,13.9),(-12.3,12.8),(-13.4,11.8)])
def resample(c,m=160):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; t=np.linspace(0,d[-1],m); return np.stack([np.interp(t,d,c[:,0]),np.interp(t,d,c[:,1])],1)
def nearest(c,q):
    out_i=np.zeros(len(q),int); out_d=np.zeros(len(q))
    for k in range(0,len(q),40000):
        D=((q[k:k+40000,None,:]-c[None])**2).sum(2); out_i[k:k+40000]=D.argmin(1); out_d[k:k+40000]=np.sqrt(D.min(1))
    return out_i,out_d
c=resample(seed,40); sub=Q[::7]
for it in range(6):
    i,d=nearest(c,sub); new=c.copy()
    for k in range(1,len(c)):
        m=(i==k)&(d<2.2)
        if m.sum()>30: new[k]=sub[m].mean(0)
    new[1:-1]=(new[:-2]+2*new[1:-1]+new[2:])/4; c=resample(new,40)
c=resample(c,240); seg=np.hypot(*np.diff(c,axis=0).T); s=np.r_[0,np.cumsum(seg)]; L=s[-1]
tan=np.gradient(c,axis=0); h=np.unwrap(np.arctan2(tan[:,1],tan[:,0]))
for _ in range(8): h[1:-1]=(h[:-2]+2*h[1:-1]+h[2:])/4
print("PLUME centre line length %.2f mm, heading at root %.0f deg, at tail %.0f deg (total turn %.0f)"%(L,np.degrees(h[0]),np.degrees(h[-1]),np.degrees(h[-1]-h[0])))
# new centre line: same length, the turn reduced by LIFT, spread over the arc (nothing changes in the first S0 mm)
S0=1.2; turn=h[-1]-h[0]; k=(abs(turn)-np.radians(LIFT))/abs(turn)
ramp=np.clip((s-S0)/1.2,0,1); ramp=ramp*ramp*(3-2*ramp); hS0=np.interp(S0,s,h)
h2=np.where(s<=S0,h,hS0+(h-hS0)*(1-(1-k)*ramp)); h2=h+(h2-h)*ramp
c2=np.zeros_like(c); c2[0]=c[0]
for j in range(1,len(c)): hm=(h2[j-1]+h2[j])/2; hm0=(h[j-1]+h[j])/2; c2[j]=c2[j-1]+seg[j-1]*np.array([np.cos(hm),np.sin(hm)])
# keep the true starting geometry exact: integrate the original the same way and carry only the difference
c1=np.zeros_like(c); c1[0]=c[0]
for j in range(1,len(c)): hm0=(h[j-1]+h[j])/2; c1[j]=c1[j-1]+seg[j-1]*np.array([np.cos(hm0),np.sin(hm0)])
c2=c+(c2-c1); dth=h2-h
print("PLUME tail tip moves from",c[-1].round(2),"to",c2[-1].round(2),"; tail heading now %.0f deg"%np.degrees(h2[-1]))
# plume membership: close to the centre line (half thickness grows along the plume) and off the helmet shell
i,d=nearest(c,Q); half=1.75+0.9*np.clip(s[i]/L,0,1)
w=np.clip((half-d)/0.25,0,1)*np.clip((dh[cand]-1.02)/0.10,0,1)
# vertices that would be only partly carried (tearing risk) are reported
part=(w>0.02)&(w<0.98)&(np.abs(dth[i])>np.radians(3))
print("PLUME vertices moved:",int((w>0.5).sum()),"of",n,"; partly carried where the pose changes:",int(part.sum()))
ci=c[i]; rel=Q-ci; ca,sa=np.cos(dth[i]),np.sin(dth[i]); newQ=c2[i]+np.stack([ca*rel[:,0]-sa*rel[:,1],sa*rel[:,0]+ca*rel[:,1]],1)
outQ=Q+(newQ-Q)*w[:,None]
P2=P.copy(); idx=np.where(cand)[0]; P2[idx,0]=outQ[:,0]; P2[idx,2]=outQ[:,1]
mv=np.linalg.norm(P2-P,axis=1); print("PLUME largest move %.2f mm; new head box"%mv.max(),P2.min(0).round(2),P2.max(0).round(2),"(was",P.min(0).round(2),P.max(0).round(2),")")
o.data.vertices.foreach_set("co",P2.ravel()); o.data.update()
for x in bpy.data.objects: x.select_set(x is o)
bpy.ops.wm.stl_export(filepath=dst,export_selected_objects=True)
# debug picture: side view before (grey) / after (white), centre lines
G=0.04; x0,x1,z0,z1=-17,-3,8,19; nx=int((x1-x0)/G); nz=int((z1-z0)/G); im=np.ones((nz,nx,3))*0.08
def put(X,Z,col):
    ii=((X-x0)/G).astype(int); jj=((z1-Z)/G).astype(int); ok=(ii>=0)&(ii<nx)&(jj>=0)&(jj<nz); im[jj[ok],ii[ok]]=col
put(P[:,0],P[:,2],(0.35,0.35,0.4)); put(P2[:,0],P2[:,2],(0.9,0.9,0.95))
for cc,col in ((c,(1,0.3,0.2)),(c2,(0.2,1,0.3))):
    for t in np.linspace(0,1,2000): 
        q=cc[int(t*(len(cc)-1))]; put(np.array([q[0]]),np.array([q[1]]),col)
img=bpy.data.images.new("dbg",nx,nz); px=np.ones((nz,nx,4)); px[...,:3]=im[::-1]; img.pixels=px.ravel(); img.filepath_raw=f"{S}/plume_lift_dbg.png"; img.file_format='PNG'; img.save()
