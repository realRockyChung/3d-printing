import bpy, numpy as np, sys
a=sys.argv[sys.argv.index("--")+1:]; out=a[0]; ims=[]
for p in a[1:]:
    im=bpy.data.images.load(p); w,h=im.size; ims.append(np.array(im.pixels[:]).reshape(h,w,4))
o=np.concatenate(ims[::-1],0); img=bpy.data.images.new("m",o.shape[1],o.shape[0]); img.pixels.foreach_set(o.ravel().astype(np.float32)); img.filepath_raw=out; img.file_format='PNG'; img.save(); print("ok",o.shape)
