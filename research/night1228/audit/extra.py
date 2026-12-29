"""Addendum (written after the first results): is a filter's money more than luck, and LIT with other stop limits. python -X utf8 extra.py"""
import sys; sys.argv=['extra.py']
from lite import *
from common import _Q     # the engine's own size rule: 0 micros over ~89 points from the stop; scaled up with a wider limit
OFF={'window':dict(window=[[0,1080]]),'depth':dict(depth=-1e9),'disp':dict(disp=-1e9),'idm':dict(idm_a=None),'monday':dict(monday=False),'min_stop':dict(min_stop=.5),'max_stop':dict(max_stop=1e9),
     'min_rr':dict(min_rr=0.),'small shift':dict(cisd1m=None),'15-min cut':dict(t_check=None),'breakeven':dict(be_r=None),'8R bank':dict(max_rr=None),'one a day':dict(max_per_day=99)}
P=live_params(); D=data(); MO=sorted({d[:7] for d in D['days'] if d<='2026-12-31'})
def bymonth(T): s=pd.Series([usd(t) for t in T],index=[t['day'][:7] for t in T]).groupby(level=0).sum(); return s.reindex(MO,fill_value=0.).to_numpy()
base=bymonth(run(P)); rng=np.random.default_rng(28); out={}; ps=[]
G={'2021-25':[i for i,m in enumerate(MO) if m<'2026'],'2026':[i for i,m in enumerate(MO) if m>='2026'],'all':list(range(len(MO)))}
print('1. each filter: live minus filter off, $ at 1 MNQ, 95% range from redrawn months')
for k,v in OFF.items():
    x=base-bymonth(run({**P,**v})); out[k]={}
    for g,ix in G.items():
        y=x[ix]; b=y[rng.integers(0,len(y),(5000,len(y)))].sum(1); p=min(1.,2*min((1+(b<=0).sum())/5001,(1+(b>=0).sum())/5001)); out[k][g]=dict(usd=round(y.sum()),lo=round(np.percentile(b,2.5)),hi=round(np.percentile(b,97.5)),p=round(float(p),3))
    print(f'{k:12s}',' | '.join(f"{g}: {r['usd']:+,} [{r['lo']:+,} to {r['hi']:+,}] p {r['p']}" for g,r in out[k].items()))
q=sorted((out[k]['all']['p'],k) for k in OFF); h=0.
for i,(p,k) in enumerate(q): h=max(h,min(1.,p*(len(q)-i))); out[k]['holm_all']=round(h,3)
print('after correcting for 13 looks (all years):',{k:out[k]['holm_all'] for _,k in q}); save('filter_luck',out)
print('2. LIT with other stop limits'); O={}
for cap in(60,80,100,125,1e7):
    m=max(1.,cap/80); lit.qty_for=lambda r,*a,**k:min(1,_Q(r/m)); Q={**P,'max_stop':cap}; nm='none' if cap>1e6 else str(cap)
    for tf in(None,'5m'):
        T=eng(run(Q,tf)); S=tab(T); S8=tab(T,8,4); L=tab(eng(run({**Q,'entry_delay':1},tf))); r=dict(real=S,worst_fills=S8,late=L,no10={},max_risk_usd=round(max(t['risk_pts'] for t in T)*2),med_risk_usd=round(float(np.median([t['risk_pts'] for t in T]))*2))
        for s,a,z in SP: x=sorted((money(t) for t in T if a<=t['day']<=z),reverse=True); r['no10'][s]=round(sum(x[10:]))
        if tf is None: r['eval']={g:{e:evals([t for t in T if lo<=t['day']<=hi],edge=e=='as tested') for e in('as tested','average removed')} for g,lo,hi in(('all','2021','2026-12-31'),)}
        O[f'{nm}|{tf or "1m in 2026"}']=r; show(f'limit {nm} {tf or "1m in 26"}',S)
        print('     all: net',S['all']['net'],'a week',S['all']['wk'],'PF',S['all']['pf'],'worst drop',S['all']['dd'],'losing months',S['all']['lose_mo'],'| worst fills',[S8[s]['net'] for s in MAIN],'| late',[L[s]['net'] for s in MAIN],'| no best 10',[r['no10'][s] for s in MAIN+('all',)],'| typical / biggest risk $',r['med_risk_usd'],r['max_risk_usd'],r.get('eval',''),'years',[S[y]['net'] for y in('2021','2022','2023','2024','2025')],'Oct17-Dec',S['26 Oct17-Dec']['n'],S['26 Oct17-Dec']['net'])
save('stop_limit',O)
