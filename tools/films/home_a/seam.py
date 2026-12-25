import loop_home as Q, numpy as np, sys
from PIL import Image
W,H=402,874
f=lambda i: Q.frame(i/60,W,H,8,.55/60,grain=0).astype(float)/257
a,b,c,d=f(478),f(479),f(0),f(1)
for n,x,y in (('478-479',a,b),('479-0',b,c),('0-1',c,d)): print(n,np.abs(x-y).mean().round(3))
g=lambda x,y: np.clip(np.abs(x-y)*6,0,255).astype(np.uint8)
Image.fromarray(np.concatenate([g(b,c),g(c,d)],1)).save('../f/seam.png')
