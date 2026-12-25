"""depth.py in.exr out.png : 8 bit depth, near = white, 603 x 1311. Figure from the render, clouds as a smooth plane
(the raw depth inside cloud is noise and would tear), edges spread outward a little."""
import sys, math, numpy as np, grade
from PIL import Image
from scipy.ndimage import grey_dilation, gaussian_filter, label
def make(d):
    H,W=d.shape; near,far=4.5,60.; N=lambda z:np.clip((1/np.clip(z,near,far)-1/far)/(1/near-1/far),0,1)
    y=(np.arange(H)+.5)/H; th=math.atan(.85/14.0)+np.arctan((2*y-1)*math.tan(math.radians(16.2)))
    plane=N(np.where(th>.004,1.65/np.tan(np.maximum(th,.004)),1e3))[:,None]*np.ones((1,W))
    m=(d>11)&(d<14.6); lb,_=label(m); big=lb==np.bincount(lb[m]).argmax(); fig=np.where(big,N(np.where(big,d,1e3)),0)
    c=int(.53*H); base=fig[c-20:c].max(0)                    # below the first clouds: carry the sloping shoulder line on down
    on=np.where(base>0)[0]; a,b=on[0],on[-1]; xs=np.arange(W); full=np.interp(xs,on,base[on])
    for r in range(c,H): fig[r]=full*((xs>=a-2.4*(r-c))&(xs<=b+2.4*(r-c)))
    k=np.clip((y-.53)/.13,0,1); k=(k*k*(3-2*k))[:,None]          # the chest melts into the cloud plane
    q=plane+(np.maximum(fig,plane)-plane)*(1-k); im=np.asarray(Image.fromarray(q.astype('f4')).resize((603,1311),Image.BOX))
    im=gaussian_filter(grey_dilation(im,size=(9,9)),2.2); return (im/im.max()*255+.5).astype('u1')
if __name__=='__main__': Image.fromarray(make(grade.load(sys.argv[1])[1])).save(sys.argv[2])
