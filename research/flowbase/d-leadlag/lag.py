"""Q1 lag curve. usage: python -I lag.py <es dir> <mnq dir> <book.so> <out.json>. Positive lag = ES first."""
import sys,json,ctypes as C,numpy as np
ed,md,so,out=sys.argv[1:5]; L=C.CDLL(so); P=lambda a:a.ctypes.data_as(C.c_void_p); T0=1794234600*10**9; T1=T0+int(6.5*3600e9); rng=np.random.default_rng(1)
N0=T0-int(15.5*3600e9)   # 18:00 the evening before
def ser(d,a,b,recv=False):
    p=np.load(d+'/p.npy',mmap_mode='r'); i=np.searchsorted(p[:,0],[a,b]); p=np.array(p[i[0]:i[1]]); t=p[:,0]
    if recv: t=np.maximum.accumulate(np.load(d+'/precv.npy',mmap_mode='r')[i[0]:i[1]].astype(np.int64))
    m=np.log((p[:,1]+p[:,2])/2.); k=np.r_[True,np.diff(m)!=0]; return np.ascontiguousarray(t[k]),np.ascontiguousarray(m[k]*1e4)
pos=np.array([1,2,5,10,20,50,100,200,300,500,1000,2000,3000,5000,7000,10000,15000,20000,30000,50000,75000,100000,150000,200000,300000,500000,750000,1000000,2000000,3000000,5000000])*1000
lags=np.r_[-pos[::-1],0,pos].astype(np.int64); z=len(pos)
def curve(a,b,bl=300,recv=False):
    tx,x=ser(ed,a,b,recv); ty,y=ser(md,a,b,recv); nb=int((b-a)//(bl*10**9)); blk=((tx-a)//(bl*10**9)).astype(np.int32); blk[blk>=nb]=-1; o=np.zeros((len(lags),nb))
    L.hy(P(tx),P(x),C.c_int64(len(x)),P(ty),P(y),C.c_int64(len(y)),P(lags),len(lags),P(blk),nb,P(o))
    by=((ty-a)//(bl*10**9)).astype(int); vx=np.bincount(blk[1:].clip(0),np.diff(x)**2,nb); vy=np.bincount(by[1:].clip(0,nb-1),np.diff(y)**2,nb); return o,vx,vy
def summ(o,vx,vy,w=None):
    w=np.ones(o.shape[1]) if w is None else w; r=(o*w).sum(1)/np.sqrt((vx*w).sum()*(vy*w).sum()); return r
def stats(o,vx,vy,B=400):
    r=summ(o,vx,vy); nb=o.shape[1]; W=rng.multinomial(nb,np.ones(nb)/nb,B); rb=np.array([summ(o,vx,vy,w) for w in W])
    f=lambda r:(float(lags[r.argmax()]/1e3),float((r[z+1:]**2).sum()/(r[:z]**2).sum())); s=[f(q) for q in rb]; pk,ll=f(r)
    # centre of mass of correlation above the 1 s shoulder
    return {'peak_lag_us':pk,'peak_ci95':np.quantile([a for a,_ in s],[.025,.975]).tolist(),'corr_at_peak':float(r.max()),'lead_lag_ratio':ll,'llr_ci95':np.quantile([b for _,b in s],[.025,.975]).tolist(),'curve_us_corr':[(float(l/1e3),round(float(v),4)) for l,v in zip(lags,r)]}
R={}; o,vx,vy=curve(T0,T1); R['RTH']=stats(o,vx,vy); m=np.arange(78)*5
for n,a,b in (('0930-1000',0,30),('1000-1130',30,120),('1130-1400',120,270),('1400-1530',270,360),('1530-1600',360,390)): k=(m>=a)&(m<b); R[n]=stats(o[:,k],vx[k],vy[k])
# big-move minutes: 5-minute blocks with the most ES movement against the quietest (by ES realised variance)
s=np.argsort(vx); R['busiest_quarter']=stats(o[:,s[-20:]],vx[s[-20:]],vy[s[-20:]]); R['quietest_quarter']=stats(o[:,s[:20]],vx[s[:20]],vy[s[:20]])
R['night_1800-0930']=stats(*curve(N0,T0)); R['RTH_capture_time']=stats(*curve(T0,T1,recv=True))
# 1 ms grid, mid against size-weighted (micro) price: does ES look slow only because its tick is coarse?
ge,gm=np.load(ed+'/g.npy'),np.load(md+'/g.npy'); K=[0,1,2,3,5,10,20,50,100,200,500,1000,2000,5000]
for n,j in (('grid_mid',0),('grid_micro',1)):
    a=np.diff(np.log(ge[:,j])); b=np.diff(np.log(gm[:,j])); s=np.sqrt((a*a).sum()*(b*b).sum()); R[n]={'ms_corr_ES_first':[(k,round(float((a[:len(a)-k]*b[k:]).sum()/s),4)) for k in K],'ms_corr_MNQ_first':[(k,round(float((b[:len(b)-k]*a[k:]).sum()/s),4)) for k in K]}
    # correlation of returns by bar size: how fast the two become one market
    R[n]['corr_by_bar_ms']=[(w,round(float(np.corrcoef(np.diff(np.log(ge[::w,j])),np.diff(np.log(gm[::w,j])))[0,1]),3)) for w in (1,10,100,1000,5000,60000,300000)]
json.dump(R,open(out,'w'),indent=1)
for k,v in R.items(): print(k,{a:b for a,b in v.items() if a!='curve_us_corr'})
print(R['RTH']['curve_us_corr'])
