"""Q1b, unbiased by how often each price changes: covariance of ES mid jumps and MNQ mid jumps by exact time distance.
Mass at distance u = sum over ES jumps of dx * (MNQ move that happens u later). Swapping the two markets only mirrors it.
Control: a fake 'ES' made from MNQ itself on ES's coarser tick (it carries no news, it can only be late). Any method that calls it a leader is biased.
usage: python -I jump.py <es dir> <mnq dir> <book.so> <out.json>"""
import sys,json,ctypes as C,numpy as np
ed,md,so,out=sys.argv[1:5]; L=C.CDLL(so); P=lambda a:a.ctypes.data_as(C.c_void_p); T0=1794234600*10**9; H=3600*10**9; T1=T0+int(6.5*H); rng=np.random.default_rng(2)
def ser(d,a,b,recv=False):
    p=np.load(d+'/p.npy',mmap_mode='r'); i=np.searchsorted(p[:,0],[a-6*10**9,b+6*10**9]); p=np.array(p[i[0]:i[1]]); m=(p[:,1]+p[:,2])/2.
    if recv: p[:,0]=np.maximum.accumulate(np.load(d+'/precv.npy',mmap_mode='r')[i[0]:i[1]].astype(np.int64))
    l=np.r_[p[1:,0]!=p[:-1,0],True]; t,m=p[l,0],m[l]            # state at the end of each timestamp
    k=np.r_[True,np.diff(m)!=0]; return t[k],m[k]
def coarse(t,m,step):                                           # fake leader: MNQ mid on a coarse tick with a half-tick dead band, as a real mid behaves
    o=np.empty(len(m)); c=round(m[0]/step)*step
    for i,x in enumerate(m.tolist()):
        if abs(x-c)>=.75*step: c=round(x/step*2)/2*step
        o[i]=c
    k=np.r_[True,np.diff(o)!=0]; return t[k],o[k]
E=np.array([1,2,5,10,20,50,100,200,300,500,1000,2000,5000,10000,20000,50000,100000,200000,500000,1000000,2000000,5000000])*1000
edges=np.r_[-E[::-1]-1,-1,0,E]        # bins (e0,e1]; the bin (-1 ns,0] = same nanosecond stamp
def mass(X,Y,a,b,nb):
    tx,x=X; ty,y=Y; x,y=np.log(x)*1e4,np.log(y)*1e4; i=np.flatnonzero((tx[1:]>=a)&(tx[1:]<b))+1; dx=x[i]-x[i-1]; t=tx[i]; blk=((t-a)*nb//(b-a)).astype(int)
    v=np.array([y[np.searchsorted(ty,t+e,side='right')-1] for e in edges]); w=np.diff(v,axis=0)*dx; M=np.array([np.bincount(blk,q,nb) for q in w]); j=np.flatnonzero((ty[1:]>=a)&(ty[1:]<b))+1
    return M,len(i),len(j)
def rep(M,n):
    c=(edges[1:]+edges[:-1])/2; nb=M.shape[1]; W=np.vstack([np.ones(nb),rng.multinomial(nb,np.ones(nb)/nb,500)])
    def f(w):
        m=M@w; T=lambda u:m[(edges[1:]>0)&(edges[1:]<=u)].sum(); B=lambda u:m[(edges[:-1]>=-u-1)&(edges[1:]<0)].sum(); r=[]
        for u in (10**4,10**5,10**6,10**7,10**8,10**9): r.append(T(u)/(T(u)+B(u)))
        tot=m[(edges[1:]>-10**9-1)&(edges[1:]<=10**9)].sum(); a=lambda u:m[(edges[:-1]>=-u-1)&(edges[1:]<=u)].sum()/tot
        cs=np.cumsum(m[(edges[1:]>-10**9-1)&(edges[1:]<=10**9)])/tot; e=edges[1:][(edges[1:]>-10**9-1)&(edges[1:]<=10**9)]
        return r+[a(u) for u in (10**4,10**5,10**6,10**7,10**8)]+[m[(edges[1:]==0)].sum()/tot,float(e[np.argmax(cs>=.5)])/1e3]
    S=np.array([f(w) for w in W]); q=np.quantile(S[1:],[.025,.975],axis=0); g=lambda i:[round(float(S[0,i]),3),round(float(q[0,i]),3),round(float(q[1,i]),3)]
    return {'jumps_whole_window_ES_MNQ':n,'share_ES_first_within':dict(zip(('10us','100us','1ms','10ms','100ms','1s'),[g(i) for i in range(6)])),'share_of_joint_move_done_within':dict(zip(('10us','100us','1ms','10ms','100ms'),[g(i) for i in range(6,11)])),'same_stamp_share':g(11),'median_lag_us_bin_edge':g(12)}
if __name__=='__main__':
    X,Y=ser(ed,T0,T1),ser(md,T0,T1); R={}; M,*n=mass(X,Y,T0,T1,78); R['RTH']=rep(M,n); m=np.arange(78)*5; R['RTH']['mass_per_us_by_bin']=[(round(edges[i]/1e3,3),round(edges[i+1]/1e3,3),round(float(M[i].sum()/M.sum()/max(1e-3,(edges[i+1]-edges[i])/1e3)),7)) for i in range(len(M))]
    for k,a,b in (('0930-1000',0,30),('1000-1130',30,120),('1130-1400',120,270),('1400-1530',270,360),('1530-1600',360,390)): R[k]=rep(M[:,(m>=a)&(m<b)],n)
    v=np.bincount(((X[0][1:]-T0)//(300*10**9)).clip(0,77),np.diff(X[1])**2,78); s=np.argsort(v); R['busiest_quarter']=rep(M[:,s[-20:]],n); R['quietest_quarter']=rep(M[:,s[:20]],n)
    M,*n=mass(ser(ed,T0-int(15.5*H),T0),ser(md,T0-int(15.5*H),T0),T0-int(15.5*H),T0,186); R['night_1800-0930']=rep(M,n)
    M,*n=mass(ser(ed,T0,T1,True),ser(md,T0,T1,True),T0,T1,78); R['RTH_capture_time']=rep(M,n)
    F=coarse(*Y,3.7); M,*n=mass(F,Y,T0,T1,78); R['CONTROL_fake_ES_from_MNQ']=rep(M,n)
    # the pre-registered Hayashi-Yoshida ratio on the same control
    pos=E[E<=10**9]; lags=np.r_[-pos[::-1],0,pos].astype(np.int64); z=len(pos)
    def llr(X,Y):
        (tx,x),(ty,y)=X,Y; x,y=np.log(x)*1e4,np.log(y)*1e4; tx,ty=np.ascontiguousarray(tx),np.ascontiguousarray(ty); o=np.zeros((len(lags),1)); L.hy(P(tx),P(x),C.c_int64(len(x)),P(ty),P(y),C.c_int64(len(y)),P(lags),len(lags),P(np.zeros(len(x),np.int32)),1,P(o)); o=o[:,0]; return {'peak_lag_us':float(lags[o.argmax()]/1e3),'lead_lag_ratio':float((o[z+1:]**2).sum()/(o[:z]**2).sum())}
    R['HY_real']=llr(X,Y); R['HY_CONTROL_fake_ES_from_MNQ']=llr(F,Y)
    json.dump(R,open(out,'w'),indent=1)
    for k,v in R.items(): print(k,json.dumps(v))
