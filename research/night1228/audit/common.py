"""Shared pieces of the audit lane: LIT data once, honest 1-micro money, stats. Paper research only."""
import os,sys,json
import numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(os.path.dirname(H))); sys.path.insert(0,ROOT)
from engine import lit
END='2026-12-23'
SP=[('2021','2021-01-01','2021-12-31'),('2022','2022-01-01','2022-12-31'),('2023','2023-01-01','2023-12-31'),('2024','2024-01-01','2024-12-31'),('2025','2025-01-01','2025-12-31'),
    ('2021-25','2021-01-01','2025-12-31'),('26 Jan-Jun','2026-01-01','2026-06-30'),('26 Jul-Dec','2026-07-01','2026-12-31'),('26 Jul-Oct16','2026-07-01','2026-10-16'),('26 Oct17-Dec','2026-10-17','2026-12-31'),('all','2021-01-01','2026-12-31')]
MAIN=('2021-25','26 Jan-Jun','26 Jul-Dec')
def live_params(): return {**lit.DEFAULTS,**json.load(open(os.path.join(ROOT,'live_model_lit.json')))['lit']}
_D={}
def data():
    if not _D:
        M=lit.Market(); _D.update(M=M,C=lit.candidates(M,ref='cisd'),B1=lit.bars_1m(M),B5=lit.bars_5m(M))
        _D['days']=[d for d,_,_ in M.days]
    return _D
_Q=lit.qty_for; NOCAP=[False]
lit.qty_for=lambda r,*a,**k:1 if NOCAP[0] else min(1,_Q(r))   # one micro; as live, no trade when the size rule gives 0 (a fill more than 89 points from its stop)
def pts(t): return (t['pnl']/t['qty']+lit.COMM)/lit.PV     # engine points: 1 tick in, 1 tick out on market exits
def usd(t,ti=4,to=2,comm=1.9): return (pts(t)-(ti-1)*.25-((to-1)*.25 if t['exit']!='TARGET' else 0))*lit.PV-comm
def run(P,tf=None,cands=None,sess=None):
    """LIT at one micro. tf '5m' = 5-minute execution on every day."""
    D=data(); P=dict(P); P['wk_stop']=None
    if tf: P['tf']=tf
    NOCAP[0]=P['max_stop']>=1e8
    try: return lit.run_x(D['M'],D['C'] if cands is None else cands,P,sessions=sess,B1=D['B1'],B5=D['B5'])
    finally: NOCAP[0]=False
def ndays(a,z): return sum(a<=d<=z for d in data()['days'])
def stat(days,x,a,z,nd=None):
    d=np.asarray(days); x=np.asarray(x,float); m=(d>=a)&(d<=z); p=x[m]; nd=nd or ndays(a,z)
    if not len(p): return dict(n=0,wk=0.,win=0.,pf=0.,net=0.,mo=0.,avg=0.,dd=0.,lose_mo='0/0')
    e=np.cumsum(p); dd=float((e-np.maximum.accumulate(np.r_[0,e])[1:]).min()); mo=pd.Series(p,index=[s[:7] for s in d[m]]).groupby(level=0).sum()
    g=-p[p<0].sum(); return dict(n=int(len(p)),wk=round(len(p)/nd*5,2),win=round(100*float((p>0).mean()),1),pf=round(float(p[p>0].sum()/g),2) if g else 99.,net=round(float(p.sum())),mo=round(float(p.sum()/(nd/21))),avg=round(float(p.mean()),1),dd=round(dd),lose_mo=f"{int((mo<0).sum())}/{len(mo)}")
def table(T,ti=4,to=2,spans=SP): return {n:stat([t['day'] for t in T],[usd(t,ti,to) for t in T],a,z) for n,a,z in spans if n in [s[0] for s in SP]}
def show(name,S,spans=MAIN): print(f"{name:34s}",' | '.join(f"{s}: {S[s]['n']}t {S[s]['wk']}/wk {S[s]['net']:+,}$ {S[s]['mo']:+,}/mo PF {S[s]['pf']} win {S[s]['win']}" for s in spans))
def save(name,o):
    import fcntl; lk=open(os.path.join(H,'.lock'),'w'); fcntl.flock(lk,fcntl.LOCK_EX)     # scripts may run side by side
    p=os.path.join(H,'results.json'); R=json.load(open(p)) if os.path.exists(p) else {}
    R[name]=o; json.dump(R,open(p,'w'),indent=1,default=lambda v:v.item() if hasattr(v,'item') else str(v))
