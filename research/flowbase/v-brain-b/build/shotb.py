import numpy as np,sys
from PIL import Image,ImageDraw
S=sys.argv[1]+'/';d=np.load(S+'brain.npz');V,T,N,r,dp=d['V'],d['T'],d['N'],d['reg'],d['depth'];c=(V.min(0)+V.max(0))/2
import colorsys
C=np.array([colorsys.hsv_to_rgb(i/12,.55,1) for i in range(12)]);im=Image.new('RGB',(2100,700));dr=ImageDraw.Draw(im)
for i,(yaw,p) in enumerate([(0,-15),(50,-5),(90,0)]):
    a=np.radians(yaw);p=np.radians(p);R=np.array([[1,0,0],[0,np.cos(p),-np.sin(p)],[0,np.sin(p),np.cos(p)]])@np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
    P=(V-c)@R.T*3300;M=N@R.T;f=T[np.argsort(P[T].mean(1)[:,2])];n=M[f].mean(1);f=f[n[:,2]>0];n=n[n[:,2]>0]
    l=np.clip(n@np.array([-.5,.6,.62]),0,1)*.85+.15
    for t,k in zip(f,l): dr.polygon([(P[j,0]+350+700*i,350-P[j,1]) for j in t],fill=tuple((C[r[t[0]]]*k*(1-.75*dp[t].mean())*255).astype(int)))
im.save(S+'br.png')
