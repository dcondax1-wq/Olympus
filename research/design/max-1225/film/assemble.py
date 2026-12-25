"""assemble.py frames_dir out.mp4 [first last] : 90 rendered frames (15/s) -> seamless 6 s loop at 30/s.
Motion is under a pixel per frame, so in-betweens are flow-free blends. Render noise in cloud and sky is calmed across time, sharp lights are left alone."""
import sys, os, subprocess, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from retouch import fix
d,out=sys.argv[1:3]; N=90; rng=range(N) if len(sys.argv)<5 else range(int(sys.argv[3]),int(sys.argv[4])+1); loop=len(rng)==N
F=[fix(np.asarray(Image.open(f'{d}/f{i:03d}.jpg').convert('RGB'))) .astype('f4') for i in rng]; n=len(F)
at=lambda i:F[i%n] if loop else F[min(max(i,0),n-1)]
w=np.array([1,2,3,4,3,2,1],'f4'); w/=w.sum()
low=lambda a:np.stack([gaussian_filter(a[:,:,c],3) for c in range(3)],2)
def clean(i):
    a=at(i); m=sum(k*at(i+j-3) for j,k in enumerate(w)); la,lm=low(a),low(m)
    det=np.abs(a-la).max(2); s=np.clip((gaussian_filter(det,4)-1.2)/2.5,0,1)[:,:,None]      # 1 where there is real detail
    return a*s+m*(1-s)
C=[clean(i) for i in range(n)]; cat=lambda i:C[i%n] if loop else C[min(i,n-1)]
H,W=F[0].shape[:2]; g=np.random.default_rng(3).normal(size=(12,H,W)).astype('f4'); g=np.stack([gaussian_filter(x,.6) for x in g])*2.6
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','veryslow','-crf',os.environ.get('CRF','19'),
  '-maxrate','7400k','-bufsize','7400k','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709:out_range=tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','-an',out],stdin=subprocess.PIPE)
for k in range(2*n):
    i=k//2; a=(.90*cat(i)+.05*cat(i-1 if loop else max(i-1,0))+.05*cat(i+1)) if k%2==0 else .5*cat(i)+.5*cat(i+1)
    p.stdin.write(np.clip(a+g[k%12][:,:,None]*(.35+.4*np.exp(-a.mean(2,keepdims=True)/60))+.5,0,255).astype('u1').tobytes())
p.stdin.close(); p.wait(); print(out,os.path.getsize(out)/1e6,'MB',2*n,'frames')
