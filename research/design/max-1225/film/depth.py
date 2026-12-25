"""depth.py in.exr out.png : 8 bit depth, near = white, 603 x 1311, near edges spread a little so parallax does not tear"""
import sys, numpy as np, grade
from PIL import Image
from scipy.ndimage import grey_dilation, gaussian_filter
_,d=grade.load(sys.argv[1]); d=np.where(np.isfinite(d)&(d<1e6),d,400.)
near,far=6.8,40.; q=np.clip((1/np.clip(d,near,far)-1/far)/(1/near-1/far),0,1)
im=np.asarray(Image.fromarray(q.astype('f4')).resize((603,1311),Image.BOX)); im=grey_dilation(im,size=(9,9)); im=gaussian_filter(im,2.2)
Image.fromarray((im/im.max()*255+.5).astype('u1')).save(sys.argv[2]); print('depth',im.min(),im.max(),im.shape)
