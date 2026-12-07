import json, pandas as pd, numpy as np, glob, sys
S=sys.argv[1] if len(sys.argv)>1 else 'research/handoff/2026-12-07/weird/'
A=json.load(open(S+'twins_all.json')); R1=json.load(open(S+'twins.json'))
days=pd.read_csv(S+'days.csv',parse_dates=['date']).set_index('date')
sess=sorted(set(A['sessions']))
lit=pd.DataFrame(A['lit'])[['day','r','exit']]
atl=[]
for f in glob.glob('research/second/*_best.json'):
    for t in json.load(open(f))['trades']: atl.append({'day':t['day'],'r':t['r'],'m':f.split('/')[-1][:2]})
atl=pd.DataFrame(atl)
rec_atl=pd.DataFrame([t for t in R1['atlas'] if not t['one_position_skip']])[['day','r','member']]
atl=pd.concat([atl[atl.day<'2026-10-27'],rec_atl.rename(columns={'member':'m'})])
lo,hi='2026-11-02','2026-12-04'
allsess=[s for s in sess if s>='2021-11-01']
def window_stats(T,name):
    T=T.copy(); byday=T.groupby('day').r.agg(['sum','count']).reindex(allsess).fillna(0)
    rec=byday.loc[lo:hi]; n=len(rec)
    sR,sN=rec['sum'].sum(),rec['count'].sum()
    rs=byday['sum'].rolling(n).sum().dropna(); rn=byday['count'].rolling(n).sum().dropna()
    hist=rs[rs.index<lo]; histn=rn[rn.index<lo]
    print(f"{name}: recent {n} sessions: {int(sN)} trades, {sR:+.2f}R | history {len(hist)} windows: median {hist.median():+.2f}R, "
          f"P(window <= recent) {(hist<=sR).mean():.2f}; trades median {histn.median():.0f}, P(trades <= recent) {(histn<=sN).mean():.2f}")
    # 2026 only
    h26=hist[hist.index>='2026-01-01']
    print(f"   2026-only windows: median {h26.median():+.2f}R, P(<=recent) {(h26<=sR).mean():.2f}")
    return byday
lb=window_stats(lit,'LIT'); ab=window_stats(atl,'ATLAS (3 members, one position)')
# LIT r by prior-day VXN band
vx=days['vxn'].shift(1)
for name,T in [('LIT',lit),('ATLAS',atl)]:
    T=T.copy(); T['vxn']=pd.to_datetime(T.day).map(vx)
    T['rng']=pd.to_datetime(T.day).map(days['rngp'].rolling(5).mean().shift(1))
    T['band']=pd.cut(T.vxn,[0,20,25,30,100])
    print(name,'R per trade by prior-day VXN band (all years / 2026):')
    for b,g in T.groupby('band',observed=True):
        g26=g[g.day>='2026-01-01']
        print(f"   {b}: n {len(g)}, avgR {g.r.mean():+.2f}, PF {g.r[g.r>0].sum()/max(1e-9,-g.r[g.r<0].sum()):.2f} | 2026 n {len(g26)} avgR {g26.r.mean():+.2f}")
    T['rb']=pd.cut(T.rng,[0,1.2,1.6,2.0,10])
    print(name,'R per trade by prior-5-day avg RTH range %:')
    for b,g in T.groupby('rb',observed=True):
        print(f"   {b}: n {len(g)}, avgR {g.r.mean():+.2f}, PF {g.r[g.r>0].sum()/max(1e-9,-g.r[g.r<0].sum()):.2f}")
print(lit[lit.day>='2026-10-27'].to_string())
