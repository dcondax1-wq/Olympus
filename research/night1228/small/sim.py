"""PREREG A + B. accounts.json (rules) + trades.json (rule P, 1 MNQ) -> prop.json / own.json. 5,000 one-year paths, one purchase."""
import os,json,random,sys
from multiprocessing import Pool
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); T=json.load(open(os.path.join(H,'trades.json')))
N,Y=5000,252
POOLS={'all':('2021','2027'),'2025-26':('2025','2027')}; EDGE={'full':0.,'half':.5,'none':1.}
def pool(p,e):
    a,z=POOLS[p]; X=[v for d,v in T if a<=d<z]; m=np.mean([t[0] for v in X for t in v])*EDGE[e]
    return [[(t[0]-m,min(t[1],t[0]-m),max(t[2],t[0]-m)) for t in v] for v in X]
def paths(pl,seed,n=N):
    r=random.Random(seed); k=len(pl)-5
    for _ in range(n):
        s=[]
        while len(s)<Y: i=r.randrange(k); s+=pl[i:i+5]
        yield s[:Y]
def lim(x,peak,A,L): # floor from the highest counted equity
    return -L if A['trail']=='static' else min(A['lock'],peak-L)
def day(v,x,fl,peak,A,L,dll,hard):
    """-> (end equity or None if the account is lost, floor, peak)"""
    x0=x; intr=A['trail']=='intraday'
    for p,lo,hi in v:
        seq=(hi,lo,p) if p<0 else (lo,hi,p)
        for q in seq:
            e=x+q
            if e<=fl: return None,fl,peak
            if dll and e-x0<=-dll:
                if hard: return None,fl,peak
                x=x0-dll; return (None if x<=fl else x),fl,peak
            if intr and e>peak: peak=e; fl=lim(e,peak,A,L)
        x+=p
    if x>peak: peak=x
    if A['trail']!='static': fl=max(fl,lim(x,peak,A,L))
    return x,fl,peak
def one(A,s):
    if A.get('extra_fee'): z=A['extra_fee']; s=[[(p-z,lo-z,hi-z) for p,lo,hi in v] for v in s]
    fee=A['price']; res=A.get('resets',0); t=0; x=0.; L=A['max_loss']; x_pass=None; dtp=None
    if A.get('target'):
        fl=-L; pk=0.; best=0.; nd=0; ok=False
        while t<Y:
            if A.get('monthly') and t and t%21==0: fee+=A['monthly']
            if A.get('api') and t%21==0: fee+=A['api']
            if A.get('eval_days') and t>=A['eval_days']: return fee,0.,None,None,'time out'
            y,fl,pk=day(s[t],x,fl,pk,A,L,A.get('dll'),A.get('dll_hard'))
            if y is None and res: res-=1; x=0.; fl=-L; pk=0.; best=0.; nd=0; t+=1; continue
            if y is None: return fee,0.,None,None,'lost in the test'
            nd+=bool(s[t]); best=max(best,y-x); x=y; t+=1
            c=A.get('cons_eval')
            base=A['target'] if A.get('cons_of_target') else x
            if x>=A['target'] and nd>=A.get('min_days',1) and (not c or best<=c*base or (A.get('cons_of_target') and best<=c*x)): ok=True; break
        if not ok: return fee,0.,None,None,'still in the test'
        dtp=t; t+=A.get('wait',3); fee+=A.get('activation',0)
    F=dict(A); F.update(A.get('funded',{})); P=F['payout']; L=F['max_loss']; x=0.; fl=-L; pk=0.; got=0.; n=0; first=None; cyc=0.; best=0.; wd=0; nd=0
    t0=t; mn=P['min'] if isinstance(P['min'],list) else [P['min']]
    while t<Y:
        if A.get('api') and t%21==0: fee+=A['api']
        if P.get('days_limit') and t-t0>=P['days_limit']: return fee,got,dtp,first,'time out'
        y,fl,pk=day(s[t],x,fl,pk,F,L,F.get('dll'),F.get('dll_hard'))
        if y is None: return fee,got,dtp,first,'lost funded'
        g=y-x; cyc+=g; best=max(best,g); nd+=bool(s[t]); wd+=g>=P.get('win_min',1) if s[t] else 0; x=y; t+=1
        c=P.get('cons')
        if wd>=P.get('win_days',0) and nd>=P.get('days',0) and cyc>=P.get('cycle',0) and x>0 and (not c or best<=c*max(cyc,1e-9)):
            mx=P['max'][min(n,len(P['max'])-1)]; a=min(mx,x-P.get('buffer',0),P.get('pct',1.)*x,x-max(fl,P.get('floor_after',-1e9))-P.get('keep',0))
            if a>=mn[min(n,len(mn)-1)]:
                x-=a; got+=a*P['split']; n+=1; first=first or t; cyc=best=0.; wd=nd=0
                if P.get('floor_after') is not None: fl=max(fl,P['floor_after']); 
                if n>=P.get('count',99): return fee,got,dtp,first,'all payouts taken'
                if x<=fl: return fee,got,dtp,first,'emptied by payout'
    return fee,got,dtp,first,'still funded'
def job(a):
    A,p,e=a; R=[one(A,s) for s in paths(pool(p,e),1228)]
    fee=np.array([r[0] for r in R]); got=np.array([r[1] for r in R]); d=[r[2] for r in R if r[2]]; f=[r[3] for r in R if r[3]]
    h=[got[i::10].sum()/fee[i::10].sum() for i in range(10)]
    ends={}
    for r in R: ends[r[4]]=ends.get(r[4],0)+1
    return A['id'],p,e,dict(pass_pct=round(100*len(d)/N,1) if A.get('target') else None,first_payout_pct=round(100*len(f)/N,1),days_to_pass=round(float(np.median(d))) if d else None,days_to_payout=round(float(np.median(f))) if f else None,avg_fee=round(float(fee.mean()),2),avg_back=round(float(got.mean()),2),back_per_dollar=round(float(got.sum()/fee.sum()),2),noise=round(float(np.std(h)/10**.5),2),net_avg=round(float((got-fee).mean()),2),middle_net=round(float(np.median(got-fee)),2),lose_money_pct=round(100*float((got<fee).mean()),1),ends={k:round(100*v/N,1) for k,v in ends.items()})
CON={'MNQ':(1.,1.90,100),'NNQ NinjaTrader':(.1,.88,20),'NNQ Interactive Brokers':(.1,1.22,20),'QNDX Interactive Brokers':(.05,.92,20)} # size against MNQ, $ round trip, day margin $
def own(a):
    p,e,cap,con=a; k,fee,mar=CON[con]; f=lambda q:(q+1.9)*k-fee; r=0; E=[]; dd=[]
    pl=pool(p,e); per=np.mean([f(t[0]) for v in pl for t in v])
    for s in paths(pl,77,2000):
        x=pk=cap; m=0; dead=x<mar
        for v in s:
            if dead: break
            for q,lo,hi in v:
                if x+f(lo)<=mar*.5: x=max(0.,x+f(lo)); dead=True; break
                x+=f(q)
                if x<mar: dead=True; break
                pk=max(pk,x); m=max(m,pk-x)
        r+=dead; E.append(x-cap); dd.append(m)
    return dict(pool=p,edge=e,capital=cap,contract=con,day_margin=mar,per_trade=round(float(per),2),ruined_pct=round(100*r/2000,1),avg_month=round(float(np.mean(E))/12,2),middle_year=round(float(np.median(E)),2),worst10_year=round(float(np.percentile(E,10)),2),middle_worst_drop=round(float(np.median(dd))))
if __name__=='__main__':
    ACC=json.load(open(os.path.join(H,'accounts.json')))
    J=[(A,p,e) for A in ACC for p in POOLS for e in EDGE]
    O=[(p,e,c,k) for p in POOLS for e in EDGE for c in (100,500,1000,2500,5000) for k in CON]
    with Pool(4) as q: a=q.map(job,J,chunksize=1); b=q.map(own,O,chunksize=2)
    out={}
    for i,p,e,r in a: out.setdefault(i,{}).setdefault(p,{})[e]=r
    json.dump(out,open(os.path.join(H,'prop.json'),'w'),indent=1); json.dump(b,open(os.path.join(H,'own.json'),'w'),indent=1)
    for i,v in out.items(): print(i,*(f"| {p} {e}: pass {r['pass_pct']} pay {r['first_payout_pct']} d {r['days_to_pass']} back {r['back_per_dollar']}±{r['noise']}" for p in v for e,r in v[p].items()))
    for r in b:
        pass
