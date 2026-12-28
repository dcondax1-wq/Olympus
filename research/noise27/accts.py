import numpy as np,random,collections
from run import *
B=days('NQ'); S._D['d']=B; W=S.run_na(P,B=B)
D={k:[] for k in range(14,len(B.days))}
for w in W: D[w['k']].append((pnl(w,4,2,2.,1.9),w['mae']*2-1.9-1.5))
def day(L,sub=0.):
    c=0.;lo=0.;n=0
    for p,m in L: lo=min(lo,c+min(m,p)-0*sub); c+=p-sub; n+=1
    return c,min(lo,c),n
mean=np.mean([pnl(w,4,2,2.,1.9) for w in W])
def pool(a,z,flat=False):
    ks=[k for k in D if a<=B.days[k]<=z]; m=np.mean([p for k in ks for p,_ in D[k]]); return [day(D[k],m if flat else 0.) for k in ks]
A={'Builder 50K eval':(51238-50000,79,100,2000,3000,None,'b50'),'Builder 25K #2 eval':(155,-119,100,1000,1500,None,'b25'),'Rapid 25K eval':(238,-614,100,1000,1500,.30,'r25'),'Rapid 25K #2 eval':(-114,-980,100,1000,1500,.30,'r25'),'ATLAS 25K funded':(429,-117,100,1000,None,None,'b25')}
PAY={'b50':(2100,500,2000,.8,.5),'b25':(1100,250,1000,.8,.5),'r25':(1100,500,1e9,.9,None)}; START={'b50':2000,'b25':1000,'r25':1000}
def funded(x,fl,cap,tr,kind,days_,rnd):
    buf,mn,mx,sp,cons=PAY[kind]; paid=0; got=0.; best=0.; cyc=0.; nd=0; first=None
    for t,(c,lo,n) in enumerate(days_):
        if x+lo<=fl: return got,paid,'lost',first
        x+=c; cyc+=c; best=max(best,c); nd+=n>0; fl=min(cap,max(fl,x-tr))
        if x>=buf+mn and nd>=2 and (cons is None or best<=cons*max(cyc,1e-9)) and paid<5:
            a=min(mx,x-buf); x-=a; got+=a*sp; paid+=1; best=0.;cyc=0.;nd=0; first=first if first is not None else t
            if paid==5: return got,paid,'done',first
    return got,paid,'open',first
def sim(name,pl,N=5000,H=252,seed=3):
    x0,fl0,cap,tr,goal,con,kind=A[name]; rnd=random.Random(seed); R=collections.Counter(); G=[]; T=[]
    for _ in range(N):
        seq=[]
        while len(seq)<H: i=rnd.randrange(len(pl)-5); seq+=pl[i:i+5]
        seq=seq[:H]; i0=0
        if goal:
            x,fl=x0,fl0; best=0.; r='open'
            for t,(c,lo,n) in enumerate(seq):
                if x+lo<=fl: r='fail'; break
                x+=c; best=max(best,c); fl=min(cap,max(fl,x-tr))
                if x>=goal and (con is None or best<=con*x): r='pass'; break
            R['eval '+r]+=1
            if r!='pass': G.append(0.); continue
            T.append(t); i0=min(H,t+3); g=funded(0.,-START[kind],100,START[kind],kind,seq[i0:],rnd)
        else: g=funded(x0,fl0,cap,tr,kind,seq,rnd)
        R['paid']+=g[1]>0; G.append(g[0])
    return {k:round(100*v/N) for k,v in R.items()},'days to pass',round(np.median(T)) if T else None,'avg $ in a year',round(np.mean(G)),'middle',round(np.median(G))
for nm,a,z in(('2021-25','2021','2025-12-31'),('2025-26','2025','2026-12-31'),('all','2021','2026-12-31')):
    for f in(False,True):
        pl=pool(a,z,f); print(f"== {nm} {'NO EDGE' if f else 'as tested'}: $/day {np.mean([d[0] for d in pl]):.1f} sd {np.std([d[0] for d in pl]):.0f}")
        for n in A: print('  ',n,*sim(n,pl,N=2000))
