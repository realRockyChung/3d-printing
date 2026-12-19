import os as _os; _ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # project root: this file lives in <root>/scripts
"""Trace the dragon (incl. flame) from refs/dragon_pad_design.png into a mask.
Outputs refs/dragon_mask.npy (bool, row 0 = top), refs/dragon_mask_preview.png,
and the pad silhouette bbox in image px so the mask can be mapped onto the STL.
"""
import bpy, numpy as np, json
ROOT=_ROOT
img=bpy.data.images.load(f"{ROOT}/refs/dragon_pad_design.png")
w,h=img.size; a=np.array(img.pixels[:],dtype=np.float32).reshape(h,w,4)[::-1]
rgb=a[...,:3]*255; r,g,b=rgb[...,0],rgb[...,1],rgb[...,2]
luma=0.299*r+0.587*g+0.114*b

def shift(m,dy,dx):
    o=np.zeros_like(m); H,W=m.shape
    o[max(0,dy):H+min(0,dy), max(0,dx):W+min(0,dx)] = m[max(0,-dy):H+min(0,-dy), max(0,-dx):W+min(0,-dx)]
    return o
def erode(m,n):
    for _ in range(n):
        m=m&shift(m,1,0)&shift(m,-1,0)&shift(m,0,1)&shift(m,0,-1)
    return m
def dilate(m,n):
    for _ in range(n):
        m=m|shift(m,1,0)|shift(m,-1,0)|shift(m,0,1)|shift(m,0,-1)
    return m

sil=np.abs(rgb-rgb[5,5]).sum(-1)>40
ys,xs=np.where(sil); bb=dict(x0=int(xs.min()),x1=int(xs.max()),y0=int(ys.min()),y1=int(ys.max()))
import sys
from numpy.lib.stride_tricks import sliding_window_view as swv
TH=float(sys.argv[-1]) if sys.argv[-1].replace('.','',1).isdigit() else 35.0
H,W=sil.shape
def gfilt(a,k,fn):                       # separable grayscale min/max filter
    p=k//2; a=np.pad(a,((p,p),(0,0)),mode='edge'); a=fn(swv(a,k,axis=0),axis=-1)
    a=np.pad(a,((0,0),(p,p)),mode='edge'); return fn(swv(a,k,axis=1),axis=-1)
# Region-grow the background field from its dark areas through SMOOTH shading;
# the dragon's sculpted outline is a sharp luma step that stops the growth.
STEP=TH                                     # max luma change between neighbours
yy,xx=np.mgrid[0:H,0:W]
interior=erode(sil,20)&(yy<383)&~((yy>282)&((xx<194)|(xx>516)))
flame=(r>110)&(r-g>55)
dark=interior&(luma<72)&~flame
# seeds: only the big dark areas (open background), not dark grooves inside the dragon
def comps(m):
    lab=np.zeros(m.shape,np.int32); n=0; sz={}
    for y0,x0 in zip(*np.where(m)):
        if lab[y0,x0]: continue
        n+=1; st=[(y0,x0)]; lab[y0,x0]=n; c=0
        while st:
            y,x=st.pop(); c+=1
            for y2,x2 in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
                if 0<=y2<H and 0<=x2<W and m[y2,x2] and not lab[y2,x2]:
                    lab[y2,x2]=n; st.append((y2,x2))
        sz[n]=c
    return lab,sz
dl,dsz=comps(dark)
seeds=np.isin(dl,[k for k,c in dsz.items() if c>=400])
field=np.zeros_like(seeds); st=list(zip(*np.where(seeds)))
for y,x in st: field[y,x]=True
while st:
    y,x=st.pop(); L=luma[y,x]
    for y2,x2 in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
        if interior[y2,x2] and not field[y2,x2] and not flame[y2,x2] and abs(luma[y2,x2]-L)<=STEP:
            field[y2,x2]=True; st.append((y2,x2))
cand=interior&~field
cand=erode(dilate(cand,1),1)             # close hairline gaps
cand=dilate(erode(cand,2),2)             # open: drop specks < ~0.1 mm
print(f"seeds {int(seeds.sum())} from {sum(1 for c in dsz.values() if c>=400)} dark areas")
def components(m):
    lab=np.zeros(m.shape,np.int32); n=0; info={}
    for y0,x0 in zip(*np.where(m)):
        if lab[y0,x0]: continue
        n+=1; st=[(y0,x0)]; lab[y0,x0]=n; c=0
        while st:
            y,x=st.pop(); c+=1
            for y2,x2 in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
                if 0<=y2<H and 0<=x2<W and m[y2,x2] and not lab[y2,x2]:
                    lab[y2,x2]=n; st.append((y2,x2))
        info[n]=(c,False)
    return lab,info
lab,info=components(cand); n=len(info)
keep=[k for k,(c,b) in info.items() if c>=60]; sizes={k:v[0] for k,v in info.items()}
field=interior&~cand
print(f"threshold {TH}: field px {int(field.sum())}")
print(f"components {n}, kept {len(keep)}: sizes {sorted([sizes[k] for k in keep],reverse=True)[:12]}")
mask=np.isin(lab,keep)
print(f"dragon px {int(mask.sum())}, pad bbox {bb}")
np.save(f"{ROOT}/refs/dragon_mask.npy",mask)
json.dump(bb,open(f"{ROOT}/refs/dragon_pad_bbox.json","w"))
# preview: dragon white on the dimmed original
pv=(rgb*0.35).astype(np.float32); pv[mask]=[255,255,255]
out=bpy.data.images.new("pv",w,h,alpha=True)
px=np.concatenate([pv/255.0,np.ones((h,w,1))],-1)[::-1].astype(np.float32).ravel()
out.pixels.foreach_set(px); out.filepath_raw=f"{ROOT}/refs/dragon_mask_preview.png"; out.file_format='PNG'; out.save()
print("saved mask")
