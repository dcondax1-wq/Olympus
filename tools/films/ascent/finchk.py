import subprocess,sys,numpy as np,glob
from concurrent.futures import ThreadPoolExecutor as T
W,H=96,208
def ck(f):
    r=subprocess.run(['ffmpeg','-v','error','-threads','1','-i',f,'-vf',f'scale={W}:{H}:flags=area,format=rgb24','-f','rawvideo','-'],capture_output=True); a=np.frombuffer(r.stdout,np.uint8).reshape(-1,H,W,3).astype(np.float32); d=np.abs(np.diff(a,axis=0)).mean((1,2,3)); j=[]
    for i in range(3,len(d)-3):
        n=np.median(np.r_[d[i-3:i],d[i+1:i+4]])
        if d[i]>4 and d[i]>2.2*n+1.5: j.append('%.2fs'%((i+1)/60))
    R,G,B=a[...,0],a[...,1],a[...,2]; mx,mn=a.max(-1),a.min(-1); gold=((R>=G)&(R>B+35)&(G>B+25)&(mx>80)).mean((1,2)).max()*100
    m=a.mean((1,2,3)); top=a[:,:2].mean((1,2,3)); bot=a[:,-2:].mean((1,2,3)); mid=a[:,70:140].mean((1,2,3)); e=((np.maximum(top,bot)>170)&(mid<120)).sum()
    return f.split('/')[-1],len(a),'errors' if r.stderr else 'ok','jumps',j,'gold max %.3f%%'%gold,'light edges',int(e),'first/last %.1f %.1f'%(m[0],m[-1]),'brightest %.0f, >170: %d frames'%(m.max(),(m>170).sum())
with T(4) as t:
    for x in t.map(ck,sorted(glob.glob('fin/*.mp4'))): print(*x)
