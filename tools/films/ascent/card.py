import numpy as np, film as F, looks as L
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor as P
NAMES={'neon':'1  Neon purple','ice':'2  Ice blue','emerald':'3  Emerald','crimson':'4  Crimson','synth':'5  Pink + blue','chrome':'6  Chrome'}
A=np.load('lookset.npy'); TS=[1.72,4.4,7.0,11.95,13.4,16.0,17.05,19.7]
def g(t): return F.shot(t,402,874,14,log=True)
if __name__=='__main__':
    for n in L.LOOKS:
        c=0
        for j,t in enumerate(TS): a=(L.grade(A[j],n,F.TAU(t))>>8).astype(int); r,gr,b=a[...,0],a[...,1],a[...,2]; c+=int(((r>b+22)&(gr>b+12)&(r>=gr-6)&(r>70)).sum())
        print(n,'gold-like pixels: %d of %d'%(c,A[:,0].size))
    with P(2) as p: Z=list(p.map(g,[13.4,19.9]))
    w,h=402,874; pad=26; top=84; cw=2*w+8; S=Image.new('RGB',(3*cw+4*pad,2*(h+top)+pad),(0,0,0)); d=ImageDraw.Draw(S); f=ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf',44)
    for i,n in enumerate(L.LOOKS):
        x=pad+(i%3)*(cw+pad); y=(i//3)*(h+top)
        d.text((x+2,y+20),NAMES[n],font=f,fill=(238,240,248))
        for k,t in enumerate((13.4,19.9)): S.paste(Image.fromarray((L.grade(Z[k],n,F.TAU(t))>>8).astype(np.uint8)),(x+k*(w+8),y+top))
    S.save('olympus-intro-colors.png')
