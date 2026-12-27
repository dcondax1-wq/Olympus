"""The animated-image copy of a film, for a phone that refuses video (iPhone Low Power Mode). Every frame is stored WHOLE (kmax=1): the
usual frame-to-frame WebP goes blocky on dark pictures (seen 2026-12-25, never shipped).

    python3 tools/films/still_copy.py film.mp4 /abs/out.webp START SECONDS WIDTH FPS QUALITY
    opening film (12-27): 4.6 5.6 720 27 (tall), 1280 27 (wide)    dashboards: 0 4.4 720 30 45 (data 600 30 34)
"""
import sys,subprocess
from PIL import Image
src,out,ss,t,w,fps,q=sys.argv[1:8]; w=int(w);fps=int(fps);q=int(q)
W0,H0=map(int,subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',src],capture_output=True,text=True).stdout.strip().split(','));h=int(round(w*H0/W0/2)*2)
p=subprocess.run(['ffmpeg','-v','error','-ss',ss,'-i',src,'-t',t,'-an','-vf',f'fps={fps},scale={w}:{h}:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
n=len(p)//(w*h*3); fr=[Image.frombytes('RGB',(w,h),p[i*w*h*3:(i+1)*w*h*3]) for i in range(n)]
fr[0].save(out,save_all=True,append_images=fr[1:],duration=[round((i+1)*1000/fps)-round(i*1000/fps) for i in range(n)],loop=1,quality=q,method=4,kmin=0,kmax=1,allow_mixed=False)
b=open(out,'rb').read();print(out.split('/')[-1],n,b.count(b'ANMF'),round(len(b)/1e6,2),'MB')
