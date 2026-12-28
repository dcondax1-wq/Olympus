import sys,os,math,random,collections,json
import numpy as np, pandas as pd
R='/home/user/olympus'; sys.path.insert(0,R+'/tools')
import div_search as S
def days(sym):
    if sym=='NQ': return S.D()
    rd=pd.read_csv
    def f(p,*a,**k): return rd(p.replace('NQ_5m','ES_5m') if isinstance(p,str) else p,*a,**k)
    S.pd.read_csv=f; b=S.Days(); S.pd.read_csv=rd; return b
P=dict(fam='NA',vm=1.0,start=(10,0),maxn=99,exit='trail',upd='check'); J=dict(fam='NA',vm=1.25,start=(10,0),maxn=99,exit='fixed',upd='check')
SP=[('2021',"2021-01-01","2021-12-31"),('2022',"2022-01-01","2022-12-31"),('2023',"2023-01-01","2023-12-31"),('2024',"2024-01-01","2024-12-31"),('2025',"2025-01-01","2025-12-31"),('2021-25',"2021-01-01","2025-12-31"),('26H1',"2026-01-01","2026-06-30"),('JulOct16',"2026-07-01","2026-10-16"),('FRESH',"2026-10-17","2026-12-31"),('all',"2000-01-01","2100-01-01")]
def pnl(w,ti,to,pv,comm,risk=None):
    x=w['pts']-(ti-1)*.25-((to-1)*.25 if w['exit']=='STOP' else 0); u=(w['risk']+(ti-1)*.25)*pv
    q=1 if risk is None else min(40,int(risk//(u+comm)))
    return (x*pv-comm)*q
def table(B,W,ti,to,pv,comm,risk):
    out=[]
    for n,a,z in SP:
        X=[pnl(w,ti,to,pv,comm,risk) for w in W if a<=B.days[w['k']]<=z]; X=[x for x in X if x]
        nd=sum(a<=d<=z for d in B.days)
        if len(X)<5: continue
        p=np.array(X); e=np.cumsum(p); dd=(e-np.maximum.accumulate(np.concatenate([[0],e]))[1:]).min(); g=-p[p<0].sum()
        out.append(f"{n}: {len(X)}t {p.sum():+,.0f}$ {p.sum()/(nd/21):+,.0f}/mo PF {p[p>0].sum()/g:.2f} win {100*(p>0).mean():.0f}% dd {dd:,.0f}")
    return out
if __name__=='__main__':
    for sym,pv,comm in(('NQ',2.0,1.9),('ES',5.0,1.9)):
        B=days(sym); S._D['d']=B
        print(sym,B.days[0],B.days[-1],len(B.days))
        for nm,c in(('P paper',P),('J frozen pick',J)):
            W=S.run_na(c,B=B); st=np.array([w['risk'] for w in W]); print(f"\n## {sym} {nm}: {len(W)} trades, median stop {np.median(st):.1f} pts")
            for ti,to in((1,1),(4,2),(8,4)):
                for r in((250,None) if (ti,to)!=(1,1) else (250,)):
                    print(f"-- in {ti} out {to} ticks, {'$250 risk' if r else '1 micro'}"); print('   '+'\n   '.join(table(B,W,ti,to,pv,comm,r)))
