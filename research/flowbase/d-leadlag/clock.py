"""Q0: do both files share a clock? usage: python -I clock.py <es.npz> <mnq.npz> <out.json>"""
import sys,json,numpy as np
D={k:np.load(f) for k,f in zip(('ES','MNQ'),sys.argv[1:3])}; T0=1794234600*10**9; T1=T0+int(6.5*3600e9); R={}
assert np.datetime64(T0,'ns')==np.datetime64('2026-11-09T14:30'); lat={}
for k,d in D.items():
    l=d['lat']; u=np.unique(l[:,0]); a=np.zeros((len(u),5))   # merge minutes that straddle row groups
    for i,m in enumerate(u):
        s=l[l[:,0]==m]; w=s[:,1]; a[i]=[m,s[:,2].min(),np.average(s[:,4],weights=w),np.average(s[:,5],weights=w),s[:,6].sum()]
    r=a[(a[:,0]>=T0//60e9)&(a[:,0]<T1//60e9)]; lat[k]=r
    R[k]={'capture_delay_us':{'floor_day':a[:,1].min()/1e3,'minute_floor_p5_p50_p95':(np.quantile(r[:,1],[.05,.5,.95])/1e3).tolist(),'median':float(np.median(r[:,2])/1e3),'p99_median_minute':float(np.median(r[:,3])/1e3)},'negative_delays':int(a[:,4].sum()),'stat':json.loads(str(d['stat']))}
    t=d['t']; f=np.r_[True,np.diff(t[:,0])!=0]; m=f&(t[:,0]>=T0)&(t[:,0]<T1)&(t[:,4]!=0)
    R[k]['first_print_at_best']=float((((t[m,4]>0)&(t[m,2]==t[m,6]))|((t[m,4]<0)&(t[m,2]==t[m,5]))).mean()); R[k]['rth_prints']=int(((t[:,0]>=T0)&(t[:,0]<T1)).sum())
c=np.intersect1d(lat['ES'][:,0],lat['MNQ'][:,0]); a=lat['ES'][np.isin(lat['ES'][:,0],c),1]; b=lat['MNQ'][np.isin(lat['MNQ'][:,0],c),1]; x=(b-a)/1e3
R['floor_MNQ_minus_ES_us']={'p5':np.quantile(x,.05),'median':np.median(x),'p95':np.quantile(x,.95),'hourly_median':[float(np.median(y)) for y in np.array_split(x,13)]}
# fastest reaction both ways: leader's mid move -> next aggressive print in the same direction in the other market, minus the wrong-direction count
def moves(q):
    m=q[:,2]+q[:,3]; i=np.flatnonzero(np.diff(m))+1; i=i[(q[i,0]>=T0)&(q[i,0]<T1)]; return i,np.sign(m[i]-m[i-1])
edges=np.r_[0,5,10,15,20,25,30,40,50,60,80,100,150,200,300,500,1000,2000,5000]*1000
for a,b in (('ES','MNQ'),('MNQ','ES')):
    q=D[a]['q']; i,s=moves(q); t=D[b]['t']; t=t[t[:,4]!=0]; f=np.r_[True,np.diff(t[:,0])!=0]; t=t[f]
    for col,name in ((0,'exchange'),(1,'capture')):
        tt=q[i,col]; o=np.argsort(t[:,col],kind='stable'); u,sd=t[o,col],t[o,4]; ex=[]
        for e0,e1 in list(zip(edges[:-1],edges[1:]))+[(-y,-x) for x,y in zip(edges[:-1],edges[1:])]:
            n=[]
            for g in (1,-1):
                v=u[sd==g]; h=(np.searchsorted(v,tt+e1)-np.searchsorted(v,tt+e0)); n.append((int(h[s==g].sum()),int(h[s==-g].sum())))
            same=n[0][0]+n[1][0]; opp=n[0][1]+n[1][1]; ex.append((float(e0/1e3),float(e1/1e3),round((same-opp)/len(i)/((e1-e0)/1e3)*1e4,3),same,opp))
        R[f'{a}_move_to_{b}_print_{name}']={'moves':len(i),'cols':'from_us,to_us,excess per 10k moves per us,same,opposite','bins':sorted(ex)}
json.dump(R,open(sys.argv[3],'w'),indent=1,default=float)
for k,v in R.items():
    if 'bins' in v: print(k,v['moves'],[(b[0],b[1],b[2]) for b in v['bins'] if -300<=b[0]<=500])
    else: print(k,json.dumps(v,default=float))
