"""retouch.py in out : removes one tiny arrow-shaped glint below the closed eye (Laplace fill of the marked pixels)."""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, binary_dilation
def fix(a,seed=1):
    H,W=a.shape[:2]; s=W/1206; x0,x1,y0,y1=[int(v*s) for v in (575,650,900,960)]; r=a[y0:y1,x0:x1].astype(float); l=r.max(2)
    m=binary_dilation(l>gaussian_filter(l,14*s)+16,iterations=max(2,int(4*s))); m[:2]=m[-2:]=0; m[:,:2]=m[:,-2:]=0
    f=r.copy(); f[m]=r[~m].mean(0)
    for _ in range(900):
        g=(np.roll(f,1,0)+np.roll(f,-1,0)+np.roll(f,1,1)+np.roll(f,-1,1))/4; f[m]=g[m]
    o=a.copy(); o[y0:y1,x0:x1]=np.clip(f+(np.random.default_rng(seed).normal(size=l.shape)*1.3)[:,:,None]*m[:,:,None],0,255); return o
if __name__=='__main__': Image.fromarray(fix(np.asarray(Image.open(sys.argv[1]).convert('RGB')))).save(sys.argv[2],quality=92,subsampling=0)
