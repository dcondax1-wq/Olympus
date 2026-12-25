# independent rebuild of k-ai test A1/A2 on 5m and a conservative / optimistic bracket on 1m
import sys,numpy as np,pandas as pd
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import kit; R=kit.ROOT+'/'
def days(name,n):
    b=kit.bars(name); b['d']=b.et.dt.date.astype(str); m=b.et.dt.hour*60+b.et.dt.minute; b=b[(m>=570)&(m<960)]
    return {d:g[['open','high','low','close']].values for d,g in b.groupby('d') if len(g)>=n}
d5=days('NQ_5m',78); d5={d:v for d,v in d5.items() if d>='2021-10-18'}; ks=sorted(d5)
def run(src,last,fillrule,sgn):
    out=[]
    for i in range(20,len(ks)):
        b=src.get(ks[i]); 
        if b is None: continue
        a=np.mean([d5[k][:,1].max()-d5[k][:,2].min() for k in ks[i-20:i]]); p=d5[ks[i-1]]; o=d5[ks[i]][0,0]
        for L,up in ((p[:,1].max(),1),(p[:,2].min(),-1)):
            if up*(L-o)<=0: continue
            # flip so the approach is always upward
            H,Lo=(b[:,1],b[:,2]) if up>0 else (-b[:,2],-b[:,1]); O,C=up*b[:,0],up*b[:,3]; lv=up*L
            h=np.nonzero(H[:last]>=lv)[0]
            if not len(h): continue
            j=h[0]; s=sgn; e=lv+s*.25; st=lv-s*.11*a; tg=lv+s*.22*a; x=None
            adv=(Lo if s>0 else H); fav=(H if s>0 else Lo)
            if fillrule and s*(adv[j]-st)<=0: x=st
            j+=1
            while x is None:
                if j>=len(b)-1: x=C[len(b)-2];break
                if s*(O[j]-st)<=0: x=O[j]
                elif s*(adv[j]-st)<=0: x=st
                elif s*(fav[j]-tg)>=0: x=tg
                j+=1
            out.append((ks[i],s*(x-e)*2-2.9,(s*(x-e)*2-2.9)/(abs(e-st)*2+2.9)))
    t=pd.DataFrame(out,columns=['d','usd','R']); m=kit.day_ci(t.R,t.d); return len(t),round(t.usd.sum()),round(t.usd.mean(),2),[round(q,3) for q in m]
for s,n in ((-1,'fade'),(1,'break')):
    print(n,'5m stop-first',run(d5,30,True,s)); print(n,'5m fill bar ignored',run(d5,30,False,s))
d1=days('NQ_1m',388)
for s,n in ((-1,'fade'),(1,'break')):
    print(n,'1m stop-first',run(d1,150,True,s)); print(n,'1m fill bar ignored',run(d1,150,False,s))
