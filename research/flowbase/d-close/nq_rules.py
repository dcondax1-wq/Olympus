"""Part 4 of PREREG.md: the 15:50 reaction and the 09:25 bar on NQ 5m 2021-10..2026-12. python nq_rules.py [--smoke]"""
import json, os, sys
import numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(H,'..','..','..')
COST=2.90   # 1 MNQ round trip: $1.90 + 1 tick ($0.50) each fill
N=200 if '--smoke' in sys.argv else 2000
d=pd.read_csv(f'{R}/data/NQ_5m.csv').drop_duplicates('time')
t=pd.to_datetime(d.time,unit='s',utc=True).dt.tz_convert('America/New_York')
d['day']=t.dt.strftime('%Y-%m-%d'); d['hm']=t.dt.strftime('%H:%M')
o=d.pivot(index='day',columns='hm',values='open'); c=d.pivot(index='day',columns='hm',values='close')
need=['09:25','09:30','09:35','09:45','15:50','15:55','16:00','16:10']
ok=o[need].notna().all(axis=1); o,c=o[ok],c[ok]
# early closes: futures stop at 13:00/13:15, so the 15:50 bars do not exist and the day is dropped by the rule above
def third(x): # absolute move in % in the top third of the PRIOR 60 days
    a=x.abs(); return a>a.shift(1).rolling(60).quantile(2/3)
m50=c['15:50']-o['15:50']; m10=o['16:00']-o['15:50']; pre=c['09:25']-o['09:25']
rules={'N1':(np.sign(m50),o['16:00']-o['15:55'],None),'N2':(np.sign(m50),o['16:00']-o['15:55'],third(m50/o['15:50'])),
 'N3':(-np.sign(m10),o['16:10']-o['16:00'],None),'N4':(-np.sign(m10),o['16:10']-o['16:00'],third(m10/o['15:50'])),
 'N5':(np.sign(pre),o['09:35']-o['09:30'],None),'N6':(np.sign(pre),o['09:45']-o['09:30'],None)}
def per(i): return np.where(i<'2026','2021-25',np.where(i<'2026-07','2026H1',np.where(i<='2026-10-16','Jul1-Oct16','fresh')))
rng=np.random.default_rng(1); out={}
for k,(s,mv,f) in rules.items():
    q=(s!=0)&mv.notna()
    if f is not None: q&=f
    g=(s*mv)[q]*2; net=g-COST; P=per(g.index.values); a=g.values
    sh=(rng.choice([-1,1],(N,len(a)))*a).mean(1); p=(1+(abs(sh)>=abs(a.mean())).sum())/(N+1)
    r={'n':len(g),'gross_$':round(a.mean(),2),'p':round(p,4),'t':round(a.mean()/a.std(ddof=1)*len(a)**.5,2),'sd_$':round(a.std(ddof=1),1),'win':round((net>0).mean()*100,1),'worst_$':round(net.min(),0)}
    b=a[P!='2021-25']; sh=(rng.choice([-1,1],(N,len(b)))*b).mean(1); r['gross_2026_$']=round(b.mean(),2); r['p_2026']=round((1+(abs(sh)>=abs(b.mean())).sum())/(N+1),4)
    for pp in ['2021-25','2026H1','Jul1-Oct16','fresh']:
        z=net[P==pp]; r[pp]={'n':len(z),'net_$':round(z.sum(),0),'per_trade':round(z.mean(),2),'PF':round(z[z>0].sum()/max(1e-9,-z[z<0].sum()),2)}
    r['goes_on']=all(r[x]['net_$']>0 for x in ['2021-25','2026H1','Jul1-Oct16']); out[k]=r
    print(k,json.dumps(r))
# power: sd of the windows, days for 80% power (PREREG formula), recent regime = 2026
pw={}
for nm,mv in {'15:55-16:00':o['16:00']-o['15:55'],'15:50-16:00':m10,'09:30-09:35':o['09:35']-o['09:30'],'09:30-09:45':o['09:45']-o['09:30']}.items():
    z=(mv[mv.index>='2026']*2).dropna(); sd=z.std()
    pw[nm]={'sd_$_per_MNQ':round(sd,1),'cost_as_%_of_mean_abs_move':round(100*COST/z.abs().mean(),1),
      **{f'days_edge_{x}x_cost':int(np.ceil((2.80*sd/(x*COST))**2)) for x in (1,2,5)}}
    print(nm,pw[nm])
if '--smoke' not in sys.argv: json.dump({'days':len(o),'first':o.index[0],'last':o.index[-1],'rules':out,'power':pw},open(f'{H}/nq_rules.json','w'),indent=1)
