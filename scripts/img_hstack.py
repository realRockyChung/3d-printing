import bpy, numpy as np, sys
a=sys.argv[sys.argv.index("--")+1:]; out=a[0]; H=int(a[1]); ims=[]
for p in a[2:]:
    im=bpy.data.images.load(p); w,h=im.size; im.scale(max(1,int(w*H/h)),H); ims.append(np.array(im.pixels[:]).reshape(H,-1,4))
o=np.concatenate(ims,1); img=bpy.data.images.new("m",o.shape[1],H); img.pixels.foreach_set(o.ravel().astype(np.float32)); img.filepath_raw=out; img.file_format='PNG'; img.save(); print("ok",o.shape)
