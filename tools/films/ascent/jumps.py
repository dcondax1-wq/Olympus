import subprocess,sys,numpy as np
f=sys.argv[1]; fps=float(sys.argv[2]); W,H=136,294
r=subprocess.run(['ffmpeg','-v','error','-i',f,'-vf',f'scale={W}:{H}','-pix_fmt','rgb24','-f','rawvideo','-'],capture_output=True).stdout
a=np.frombuffer(r,np.uint8).reshape(-1,H,W,3).astype(np.float32); d=np.abs(np.diff(a,axis=0)).mean((1,2,3)); m=a.mean((1,2,3))
print('frames',len(a),'brightest %.0f at %.2f'%(m.max(),m.argmax()/fps),'frames over 170:',int((m>170).sum()))
for i in range(2,len(d)-2):
    n=np.median(np.r_[d[i-2:i],d[i+1:i+3]])
    if d[i]>4 and d[i]>2.2*n+1: print('jump %.2f s: %.1f vs %.1f'%((i+1)/fps,d[i],n))
R,G,B=a[...,0],a[...,1],a[...,2]; print('gold/yellow px',int(((R>B+18)&(G>B+10)).sum()),'edge rows', round(float(a[:,0].mean()),1), round(float(a[:,-1].mean()),1), 'edge cols',round(float(a[:,:,0].mean()),1),round(float(a[:,:,-1].mean()),1))
