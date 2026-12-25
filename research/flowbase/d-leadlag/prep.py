"""python -I prep.py <b.npz> <outdir>: mmap-able arrays. p = quotes where bid or ask changed (t,bid,ask); g = 1 ms grid of mid and micro price (RTH, ticks)."""
import sys,numpy as np
q=np.load(sys.argv[1])['q']; o=sys.argv[2]; T0=1794234600*10**9; n=int(6.5*3600*1000)
k=np.r_[True,(np.diff(q[:,2])!=0)|(np.diff(q[:,3])!=0)]; np.save(o+'/p.npy',q[k][:,[0,2,3]]); np.save(o+'/precv.npy',q[k][:,1])
i=np.searchsorted(q[:,0],T0+np.arange(n+1)*10**6,side='right')-1; x=q[i].astype(float)
np.save(o+'/g.npy',np.c_[(x[:,2]+x[:,3])/2,(x[:,2]*x[:,5]+x[:,3]*x[:,4])/(x[:,4]+x[:,5])].astype(float)); print(k.sum(),len(q))
