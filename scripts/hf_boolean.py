"""Exact-boolean relief graft: keeps every original library triangle outside the
relief. A masked heightfield (along a local axis n, grid au x av) is turned into
closed solids: CUT where the new surface is below the original, ADD where above."""
import bpy, bmesh, numpy as np
def clean_mask(M):
    M=M.copy()
    for _ in range(4):
        a=M[:-1,:-1]&M[1:,1:]&~M[1:,:-1]&~M[:-1,1:]; M[1:,:-1]|=a
        b=M[1:,:-1]&M[:-1,1:]&~M[:-1,:-1]&~M[1:,1:]; M[:-1,:-1]|=b
    return M
def hf_solid(name,c0,u,v,n,au,av,top,bot,cellmask):
    """cells (i,j) between nodes i..i+1, j..j+1; node heights top/bot (len(au) x len(av))"""
    M=clean_mask(cellmask)
    ni,nj=len(au),len(av); idx=lambda i,j,layer: (layer*ni+i)*nj+j
    A,B=np.meshgrid(au,av,indexing="ij")
    base=c0[None,None,:]+A[...,None]*u+B[...,None]*v
    Vt=base+top[...,None]*n; Vb=base+bot[...,None]*n
    V=np.concatenate([Vt.reshape(-1,3),Vb.reshape(-1,3)])
    ci,cj=np.where(M); F=[]
    for i,j in zip(ci,cj):
        F.append((idx(i,j,0),idx(i+1,j,0),idx(i+1,j+1,0),idx(i,j+1,0)))
        F.append((idx(i,j,1),idx(i,j+1,1),idx(i+1,j+1,1),idx(i+1,j,1)))
    P=np.pad(M,1)
    for i,j in zip(ci,cj):
        I,J=i+1,j+1
        if not P[I-1,J]: F.append((idx(i,j,0),idx(i,j+1,0),idx(i,j+1,1),idx(i,j,1)))
        if not P[I+1,J]: F.append((idx(i+1,j,0),idx(i+1,j,1),idx(i+1,j+1,1),idx(i+1,j+1,0)))
        if not P[I,J-1]: F.append((idx(i,j,0),idx(i,j,1),idx(i+1,j,1),idx(i+1,j,0)))
        if not P[I,J+1]: F.append((idx(i,j+1,0),idx(i+1,j+1,0),idx(i+1,j+1,1),idx(i,j+1,1)))
    used=np.unique(np.array(F).ravel()); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used))
    F=[tuple(remap[list(f)]) for f in F]
    me=bpy.data.meshes.new(name); me.from_pydata(V[used].tolist(),[],F); me.update()
    b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces[:]); bmesh.ops.triangulate(b,faces=b.faces[:])
    nm=sum(1 for e in b.edges if not e.is_manifold); b.to_mesh(me); b.free()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o,nm
def tidy(o):
    b=bmesh.new(); b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=2e-6); bmesh.ops.dissolve_degenerate(b,dist=2e-6,edges=b.edges[:])
    bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>3]); b.to_mesh(o.data); b.free()
def boolean(target,tool,op):
    """exact boolean; tries plain/nudged/self-intersection variants and keeps the cleanest valid result"""
    from mathutils import Matrix
    keep=target.data.copy(); v0=stats(target)[3]; best=None
    for k,(jit,selfx) in enumerate(((0,False),(0.0017,False),(-0.0043,False),(0.0061,False),(0,True))):
        target.data=keep.copy(); tool.matrix_world=Matrix.Translation((jit,jit*0.7,-jit*0.4))
        m=target.modifiers.new(tool.name,'BOOLEAN'); m.operation=op; m.solver='EXACT'; m.object=tool; m.use_self=selfx; m.use_hole_tolerant=selfx
        for x in bpy.data.objects: x.select_set(x is target)
        bpy.context.view_layer.objects.active=target; bpy.ops.object.modifier_apply(modifier=m.name)
        tidy(target); f,nm,bd,v=stats(target)
        if abs(v-v0)<0.2*abs(v0) and (best is None or nm+bd<best[0]): best=(nm+bd,target.data.copy(),k)
        if nm==0 and bd==0 and abs(v-v0)<0.2*abs(v0): break
    if best is not None: target.data=best[1]
    print(f"  boolean {op}: kept try {best[2] if best else None}, bad edges {best[0] if best else 'n/a'}")
    bpy.data.objects.remove(tool,do_unlink=True)
def graft(target,c0,u,v,n,au,av,h,hNew,embed=0.25,clear=0.3,tol=0.015,add_bottom=None):
    """h: original surface height along n; hNew: wanted surface (nan = untouched)"""
    c0,u,v,n=[np.asarray(x,float) for x in (c0,u,v,n)]
    ok=~np.isnan(h)&~np.isnan(hNew)
    cut=ok&(hNew<h-tol); add=ok&(hNew>h+tol)
    cellc=cut[:-1,:-1]&cut[1:,:-1]&cut[:-1,1:]&cut[1:,1:]
    cella=add[:-1,:-1]|add[1:,:-1]|add[:-1,1:]|add[1:,1:]
    cella&=ok[:-1,:-1]&ok[1:,:-1]&ok[:-1,1:]&ok[1:,1:]
    hh=np.nan_to_num(h); hn=np.nan_to_num(hNew)
    rep={}
    if cellc.any():
        o,nm=hf_solid("cut",c0,u,v,n,au,av,hh+clear,np.minimum(hn,hh)-0.002,cellc); rep["cut_cells"]=int(cellc.sum()); rep["cut_nm"]=nm; boolean(target,o,'DIFFERENCE')
        tidy(target)
    if cella.any():
        bot=(np.minimum(hh,hn)-embed) if add_bottom is None else add_bottom
        o,nm=hf_solid("add",c0,u,v,n,au,av,np.maximum(hn,np.minimum(hh,hn)+0.004),bot,cella); rep["add_cells"]=int(cella.sum()); rep["add_nm"]=nm; boolean(target,o,'UNION')
    return rep
def stats(o):
    b=bmesh.new(); b.from_mesh(o.data); r=(len(b.faces),sum(1 for e in b.edges if not e.is_manifold),sum(1 for e in b.edges if e.is_boundary),b.calc_volume(signed=True)); b.free(); return r
def replace(target,c0,u,v,n,au,av,h,hNew,Z,clear=0.35,depth=0.22):
    """Replace the surface inside node mask Z by hNew outright (no tolerance, so no ghosts):
    everything above hNew-depth is cut away, then a slab up to hNew is put back."""
    c0,u,v,n=[np.asarray(x,float) for x in (c0,u,v,n)]
    def dil(m,k):
        for _ in range(k):
            o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; m=o
        return m
    ok=~np.isnan(h)&~np.isnan(hNew); Z=Z&ok
    hh=np.nan_to_num(h); hn=np.where(np.isnan(hNew),hh,hNew)
    hmax=hh.copy()
    for _ in range(6):
        o=hmax.copy(); o[1:]=np.maximum(o[1:],hmax[:-1]); o[:-1]=np.maximum(o[:-1],hmax[1:]); o[:,1:]=np.maximum(o[:,1:],hmax[:,:-1]); o[:,:-1]=np.maximum(o[:,:-1],hmax[:,1:]); hmax=o
    cellc=Z[:-1,:-1]&Z[1:,:-1]&Z[:-1,1:]&Z[1:,1:]
    Za=dil(Z,2)&ok; cella=Za[:-1,:-1]&Za[1:,:-1]&Za[:-1,1:]&Za[1:,1:]
    rep={}
    if not cellc.any(): return rep
    o,nm=hf_solid("cut",c0,u,v,n,au,av,np.maximum(hmax,hn)+clear,np.minimum(hn,hh)-depth,cellc); rep["cut_cells"]=int(cellc.sum()); rep["cut_nm"]=nm; boolean(target,o,'DIFFERENCE'); tidy(target)
    top=np.where(Z,hn,np.minimum(hh,hn)-0.012)
    o,nm=hf_solid("add",c0,u,v,n,au,av,top,np.minimum(hn,hh)-depth-0.2,cella); rep["add_cells"]=int(cella.sum()); rep["add_nm"]=nm; boolean(target,o,'UNION'); tidy(target)
    return rep
def replace2(target,c0,u,v,n,au,av,h,hNew,Z,clear=0.4,depth=0.25,lip=0.005):
    """Swap the surface inside node mask Z for hNew: fill a block over Z, then carve the new surface out of it.
    Every cut crosses the old surface squarely (new surface sits `lip` proud at the rim), so nothing coincides."""
    import time
    c0,u,v,n=[np.asarray(x,float) for x in (c0,u,v,n)]
    def dil(m,k):
        for _ in range(k):
            o=m.copy(); o[1:]|=m[:-1]; o[:-1]|=m[1:]; o[:,1:]|=m[:,:-1]; o[:,:-1]|=m[:,1:]; m=o
        return m
    ok=~np.isnan(h)&~np.isnan(hNew); Z=Z&ok; Z=Z&~dil(~Z&np.isnan(h),3)
    Z[:3]=Z[-3:]=False; Z[:,:3]=Z[:,-3:]=False
    hh=np.nan_to_num(h); hn=np.where(Z,np.nan_to_num(hNew),hh)
    hmax=np.maximum(hh,hn)
    for _ in range(4):
        o=hmax.copy(); o[1:]=np.maximum(o[1:],hmax[:-1]); o[:-1]=np.maximum(o[:-1],hmax[1:]); o[:,1:]=np.maximum(o[:,1:],hmax[:,:-1]); o[:,:-1]=np.maximum(o[:,:-1],hmax[:,1:]); hmax=o
    inner=~dil(~Z,1)                                  # Z nodes whose neighbours are all in Z
    rim=Z&~inner
    cell1=Z[:-1,:-1]&Z[1:,:-1]&Z[:-1,1:]&Z[1:,1:]
    if not cell1.any(): return {}
    TOP=float(hmax[dil(Z,3)].max())+clear
    t=time.time(); o,nm1=hf_solid("fill",c0,u,v,n,au,av,np.full(hh.shape,TOP),np.minimum(hh,hn)-depth,cell1); boolean(target,o,'UNION'); tidy(target); t1=time.time()-t
    Z2=dil(Z,2); cell2=Z2[:-1,:-1]&Z2[1:,:-1]&Z2[:-1,1:]&Z2[1:,1:]
    bot=np.where(inner,hn,np.where(rim,np.maximum(hn,hh+lip),hmax+clear*0.5))
    t=time.time(); o,nm2=hf_solid("carve",c0,u,v,n,au,av,np.full(hh.shape,TOP+0.3),bot,cell2); boolean(target,o,'DIFFERENCE'); tidy(target)
    return {"cells":int(cell1.sum()),"tool_nm":(nm1,nm2),"sec":(round(t1),round(time.time()-t))}
