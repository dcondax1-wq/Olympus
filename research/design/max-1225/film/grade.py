"""grade.py in.exr out.(png|jpg) : bloom, haze, grain, grade. All colour decisions of the 'film stock' live here."""
import bpy, sys, os, glob, numpy as np
sys.path += glob.glob(bpy.utils.resource_path('LOCAL')+'/python/lib/python*/site-packages')
import OpenImageIO as oiio
from scipy.ndimage import gaussian_filter, zoom
from PIL import Image
def load(p):
    i=oiio.ImageInput.open(p); out={}; k=0
    while i.seek_subimage(k,0):
        s=i.spec(); a=np.asarray(i.read_image(k,0,0,s.nchannels,'float')).reshape(s.height,s.width,s.nchannels)
        for j,n in enumerate(s.channelnames): out[n]=a[:,:,j]
        k+=1
    i.close(); g=lambda e:next(out[n] for n in out if n.endswith(e))
    rgb=np.stack([g('Combined.'+c) for c in 'RGB'],2); d=next((out[n] for n in out if 'Depth' in n or n.endswith('.Z')),None); return rgb,d
def blur(a,s):
    f=max(1,int(s/4)); H,W=a.shape[:2]
    if f==1: return np.stack([gaussian_filter(a[:,:,c],s,mode='nearest') for c in range(3)],2)
    h,w=H//f*f,W//f*f; b=a[:h,:w].reshape(h//f,f,w//f,f,3).mean((1,3)); b=np.stack([gaussian_filter(b[:,:,c],s/f,mode='nearest') for c in range(3)],2)
    from PIL import Image as I
    return np.stack([np.asarray(I.fromarray(b[:,:,c].astype('f4')).resize((W,H),I.BICUBIC)) for c in range(3)],2)
def grade(rgb,seed=0,exposure=1.0,grain=.007):
    H,W=rgb.shape[:2]; x=np.nan_to_num(rgb)*exposure; x=np.minimum(x,40)
    b=0
    for s,k in ((.003,.10),(.010,.07),(.035,.06),(.11,.05)): b=b+k*blur(np.minimum(x,12),s*W)
    x=x*.86+b
    yy=np.linspace(0,1,H)[:,None,None]; xx=np.linspace(-1,1,W)[None,:,None]
    x=x*(1-.22*xx**2)*(1-.55*np.clip((yy-.76)/.2,0,1))
    l=x@np.array([.2126,.7152,.0722]); hot=np.clip((l-.9)/3.5,0,1)[:,:,None]; x=x*(1-.32*hot)+l[:,:,None]*.32*hot*np.array([.95,.98,1.05])
    l=x@np.array([.2126,.7152,.0722]); x=x*np.array([.88,.94,1.04]); l=x@np.array([.2126,.7152,.0722]); ch=1-x.min(2)/(x.max(2)+1e-6)          # cool print stock: weak colours lean blue, never brown
    x=np.maximum(l[:,:,None]+(x-l[:,:,None])*(1.12+.25*np.clip(1-ch/.75,0,1)*np.clip(1-l/.8,0,1))[:,:,None]-.0012,0); x[:,:,0]=np.minimum(x[:,:,0],x[:,:,2]*.97); y=1-np.exp(-x*1.45); y=np.clip(y,0,1)**(1/2.2); y=y+.42*(y*y*(3-2*y)-y)
    if not grain: return (np.clip(y,0,1)*255+.5).astype('u1')
    g=np.random.default_rng(seed).normal(size=(H,W)).astype('f4'); y=y+(gaussian_filter(g,.55)*1.6*grain)[:,:,None]*(1-.6*y)
    return (np.clip(y,0,1)*255+.5).astype('u1')
if __name__=='__main__':
    rgb,d=load(sys.argv[1]); print(rgb.shape,'max',rgb.max(),'depth',None if d is None else (d.min(),np.percentile(d,50)))
    Image.fromarray(grade(rgb)).save(sys.argv[2],quality=92)
