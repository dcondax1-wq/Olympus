"""The animated-image copy of a film, for a phone that refuses video (iPhone Low Power Mode). Every frame is stored WHOLE (kmax=1): the
usual frame-to-frame WebP goes blocky on dark pictures (seen 2026-12-25, never shipped).

    python3 tools/films/still_copy.py film.mp4 /abs/out.webp START SECONDS WIDTH FPS QUALITY
    opening film: 15.2 6.7 720 24 38    dashboards: 0 4.4 720 30 45 (data 600 30 34)
"""
import sys,subprocess
from PIL import Image
src,out,ss,t,w,fps,q=sys.argv[1:8]; w=int(w);fps=int(fps);q=int(q)
h=int(round(w*(2622/1206 if 'film/fin' in src else 2348/1080)/2)*2)
p=subprocess.run(['ffmpeg','-v','error','-ss',ss,'-i',src,'-t',t,'-an','-vf',f'fps={fps},scale={w}:{h}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
n=len(p)//(w*h*3); fr=[Image.frombytes('RGB',(w,h),p[i*w*h*3:(i+1)*w*h*3]) for i in range(n)]
fr[0].save(out,save_all=True,append_images=fr[1:],duration=[round((i+1)*1000/fps)-round(i*1000/fps) for i in range(n)],loop=1,quality=q,method=4,kmin=0,kmax=1,allow_mixed=False)
b=open(out,'rb').read();print(out.split('/')[-1],n,b.count(b'ANMF'),round(len(b)/1e6,2),'MB')
