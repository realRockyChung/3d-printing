import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Thicken the free-standing thin wisps at the tail tip of the helmet plume so they print.
Stage 1 (this file, mode 'plan'): fill the tip with 0.03 mm cubes, find the members thinner than MIN even after the narrow grooves between
strands are closed, and grow those by a ramped amount (nothing before START of the way from holder to tip, full growth from FULL on).
Stage 2 (mode 'build'): turn the added material into a smooth closed solid and union it onto the head.
usage: -- plan|build in.stl out.stl"""
import bpy, bmesh, sys, os, time, numpy as np
sys.path.insert(0,_ROOT+"/scripts")
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index("--")+1:]; MODE,SRC,OUT=a[:3]; t0=time.time()
R=_ROOT; WK=f"{R}/exports/work/head"; NPZ=f"{WK}/plume_thicken_plan.npz"
PIV=np.array([-5.65,-0.10,14.35]); RR=1.35; H=0.03
MIN=0.30; FUSE=float(os.environ.get('FUSE','0.22')); GROW=float(os.environ.get('GROW','0.08')); START,FULL=0.62,0.80
def ball(rv):
    k=int(np.ceil(rv)); return [(i,j,l) for i in range(-k,k+1) for j in range(-k,k+1) for l in range(-k,k+1) if i*i+j*j+l*l<=rv*rv+1e-9]
def shift(A,s):
    B=np.zeros_like(A); sl=[slice(None)]*3; dl=[slice(None)]*3
    for ax,v in enumerate(s):
        if v>0: sl[ax]=slice(0,-v); dl[ax]=slice(v,None)
        elif v<0: sl[ax]=slice(-v,None); dl[ax]=slice(0,v)
    B[tuple(dl)]=A[tuple(sl)]; return B
def dil(A,r):
    D=np.zeros_like(A)
    for s in ball(r/H): D|=shift(A,s)
    return D
def ero(A,r):
    E=A.copy()
    for s in ball(r/H): E&=shift(A,s)
    return E
def voxelize(bv,xs,ys,zs):
    V=np.zeros((len(xs),len(ys),len(zs)),bool); d=Vector((0,0,1)); z0=zs[0]-0.5
    for i,x in enumerate(xs):
        for j,y in enumerate(ys):
            p=Vector((x,y,z0)); ts=[]
            for _ in range(400):
                h=bv.ray_cast(p,d)
                if h[0] is None: break
                ts.append(h[0].z); p=h[0]+d*1e-5
            if len(ts)%2: ts=ts[1:]                       # started inside something: drop the first exit
            for k in range(0,len(ts)-1,2): V[i,j,np.searchsorted(zs,ts[k]):np.searchsorted(zs,ts[k+1])]=True
    return V
def thin_share(V,rad,Rm):
    out=[]
    for dia in (0.2,0.3):
        th=V&~dil(ero(V,dia/2),dia/2); row=[]
        for a0,a1 in ((0.62,0.75),(0.75,0.9),(0.9,1.01)):
            m=V&(rad>=RR+a0*(Rm-RR))&(rad<RR+a1*(Rm-RR)); row.append(100*(th&m).sum()/max(m.sum(),1))
        out.append((dia,row))
    return out
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.stl_import(filepath=SRC); head=bpy.context.selected_objects[0]; me=head.data
bm=bmesh.new(); bm.from_mesh(me); bv=BVHTree.FromBMesh(bm); P=np.array([v.co[:] for v in bm.verts]); r=np.linalg.norm(P-PIV,axis=1)
pl=(r>RR)&(P[:,2]>13.9)&(P[:,0]<-4.5); Rm=r[pl].max(); r0=RR+(START-0.06)*(Rm-RR); sel=pl&(r>r0); lo=P[sel].min(0)-0.5; hi=P[sel].max(0)+0.5
xs=np.arange(lo[0],hi[0],H); ys=np.arange(lo[1],hi[1],H); zs=np.arange(lo[2],hi[2],H); X,Y,Z=np.meshgrid(xs,ys,zs,indexing="ij"); rad=np.sqrt((X-PIV[0])**2+(Y-PIV[1])**2+(Z-PIV[2])**2)
if MODE=="plan":
    V=voxelize(bv,xs,ys,zs); V&=rad>r0; print(f"TH grid {V.shape}, tip volume {V.sum()*H**3:.2f} mm3, plume reach {Rm:.2f} mm; {time.time()-t0:.0f} s",flush=True)
    w=np.clip((rad-RR)/(Rm-RR),0,1)
    # 1) fuse neighbouring wisps: close the gaps between them (gap width up to 2*FUSE), more strongly toward the tip. This fills between strands
    #    and leaves the outline where it was.
    A=np.zeros_like(V)
    for f_,a0 in ((FUSE*0.4,START),(FUSE*0.7,(START+FULL)/2),(FUSE,FULL)):
        Cf=ero(dil(V,f_),f_); A|=Cf&(w>=a0)
    T1=V|A
    # 2) whatever is still a thin free-standing member after that gets grown
    thin=T1&~dil(ero(T1,MIN/2),MIN/2)
    for g,a0 in ((GROW*0.5,(START+FULL)/2),(GROW,FULL)): A|=dil(thin&(w>=a0),g)
    A&=(w>=START)
    T=V|A; add=T&~V
    print(f"TH fuse {FUSE} grow {GROW}: still thin after fusing: {100*(thin&(w>=FULL)).sum()/max((T1&(w>=FULL)).sum(),1):.1f}% of the last fifth; material added {add.sum()*H**3:.3f} mm3 ({100*add.sum()/V.sum():.1f}% of the tip)",flush=True)
    for nm,S_ in (("before",V),("after",T)):
        for dia,row in thin_share(S_,rad,Rm): print(f"TH {nm:6s} volume in features thinner than {dia} mm: 62-75% of the way {row[0]:.1f}%, 75-90% {row[1]:.1f}%, 90-100% {row[2]:.1f}%",flush=True)
    # the solid to union on: the new outer surface where material is added, otherwise kept EMBED below the existing surface (so the
    # original strand detail is untouched wherever nothing is added)
    EMBED=0.07; tool=(dil(add,EMBED)&T)|(ero(V,EMBED)&A)
    np.savez_compressed(NPZ,tool=tool,lo=lo,xs=xs,ys=ys,zs=zs); print(f"TH tool solid {tool.sum()*H**3:.2f} mm3"); print("TH plan saved",time.time()-t0)
    tipx=np.where(V.any((1,2)))[0]; cols=[]
    for fr in (0.08,0.2,0.35,0.5,0.7):
        i=int(tipx[0]+fr*(tipx[-1]-tipx[0])); im=np.ones((len(zs),len(ys),3))*0.12; im[V[i].T]=(0.75,0.75,0.78); im[(add[i]).T]=(0.9,0.3,0.2); cols.append(im[::-1]); cols.append(np.ones((len(zs),4,3)))
    im=np.concatenate(cols,1)[::-1]; out=bpy.data.images.new("xs",im.shape[1],im.shape[0]); px=np.ones(im.shape[:2]+(4,)); px[...,:3]=im; out.pixels=px.ravel(); out.filepath_raw=_ROOT+"/exports/work/scratch/plume_thicken_sections.png"; out.file_format='PNG'; out.save()
    # side-view picture: grey = plume, red = added
    sideV=V.any(1); sideA=add.any(1); im=np.ones((len(zs),len(xs),3))*0.12; im[sideV.T]=(0.7,0.7,0.72); im[(sideA&~sideV).T]=(0.9,0.25,0.2); im[(sideA&sideV).T]=(0.85,0.6,0.55)
    out=bpy.data.images.new("pv",len(xs),len(zs)); px=np.ones((len(zs),len(xs),4)); px[...,:3]=im; out.pixels=px.ravel(); out.filepath_raw=_ROOT+"/exports/work/scratch/plume_thicken_side.png"; out.file_format='PNG'; out.save()

if MODE=="build":
    import hf_boolean as HB
    d=np.load(NPZ); tool=d["tool"]; nx,ny,nz=tool.shape; Tp=np.zeros((nx+2,ny+2,nz+2),bool); Tp[1:-1,1:-1,1:-1]=tool
    def vid(i,j,k): return (i*(ny+3)+j)*(nz+3)+k
    quads=[]
    for ax in range(3):
        for sgn in (1,-1):
            nb=np.roll(Tp,-sgn,ax); f=Tp&~nb; i,j,k=np.where(f); c=[i,j,k]; c[ax]=c[ax]+(1 if sgn>0 else 0); b1=(ax+1)%3; b2=(ax+2)%3
            def corner(d1,d2):
                q=[c[0].copy(),c[1].copy(),c[2].copy()]; q[b1]=q[b1]+d1; q[b2]=q[b2]+d2; return vid(*q)
            Q=np.stack([corner(0,0),corner(1,0),corner(1,1),corner(0,1)],1); quads.append(Q if sgn>0 else Q[:,::-1])
    Q=np.concatenate(quads); ids,inv=np.unique(Q,return_inverse=True); inv=inv.reshape(Q.shape)
    kk=ids%(nz+3); jj=(ids//(nz+3))%(ny+3); ii=ids//((nz+3)*(ny+3)); lo=d["lo"]; VC=np.stack([lo[0]+(ii-1.5)*H,lo[1]+(jj-1.5)*H,lo[2]+(kk-1.5)*H],1)   # cell (i) spans xs[i]-H/2 .. xs[i]+H/2
    mt=bpy.data.meshes.new("tool"); mt.from_pydata(VC.tolist(),[],inv.tolist()); mt.update(); tl=bpy.data.objects.new("tool",mt); bpy.context.scene.collection.objects.link(tl)
    bpy.context.view_layer.objects.active=tl
    m=tl.modifiers.new("r",'REMESH'); m.mode='VOXEL'; m.voxel_size=0.02; m.adaptivity=0.0; bpy.ops.object.modifier_apply(modifier="r")
    b=bmesh.new(); b.from_mesh(tl.data)
    for _ in range(4): bmesh.ops.smooth_vert(b,verts=b.verts[:],factor=0.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bmesh.ops.triangulate(b,faces=b.faces[:]); b.to_mesh(tl.data); b.free(); print("TH tool mesh:",HB.stats(tl),f"{time.time()-t0:.0f} s",flush=True)
    for x in bpy.data.objects: x.select_set(x is tl)
    bpy.ops.wm.stl_export(filepath=f"{WK}/plume_tip_tool.stl",export_selected_objects=True)
    print("TH head in:",HB.stats(head),flush=True)
    HB.boolean(head,tl,'UNION')
    b=bmesh.new(); b.from_mesh(head.data); bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=1e-5); bmesh.ops.dissolve_degenerate(b,dist=1e-6,edges=b.edges[:]); bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3]); b.to_mesh(head.data); b.free()
    print("TH head out:",HB.stats(head),f"{time.time()-t0:.0f} s",flush=True)
    for x in bpy.data.objects: x.select_set(x is head)
    bpy.ops.wm.stl_export(filepath=OUT,export_selected_objects=True); print("TH built",OUT)
