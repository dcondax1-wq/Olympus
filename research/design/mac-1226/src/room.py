import sys,numpy as np
from PIL import Image
f,W,H,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
a=np.fromfile(f,'<f4').reshape(H,W,3)*float(sys.argv[5] if len(sys.argv)>5 else 1.6)

try:
    import pyoidn; b=np.ascontiguousarray(a.astype('<f4')); r=pyoidn.denoise(b,hdr=True) if 'nodn' not in sys.argv else b; a=np.asarray(r).reshape(H,W,3)
except Exception as e: print('no denoise',e)
a=a*(1+a/6)/(1+a); a=np.clip(a,0,1)**(1/2.2)
a=np.clip(a*255+np.random.default_rng(1).uniform(-.5,.5,a.shape),0,255).round().astype('uint8')
Image.fromarray(a).save(out,quality=86,method=6) if out.endswith('webp') else Image.fromarray(a).save(out)
