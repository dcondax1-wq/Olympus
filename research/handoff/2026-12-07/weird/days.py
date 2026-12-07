import pandas as pd, numpy as np, os, sys
R=os.getcwd()
d=pd.read_csv(f"{R}/data/NQ_5m.csv")
d['dt']=pd.to_datetime(d.time,unit='s',utc=True).dt.tz_convert('America/New_York')
d['date']=d.dt.dt.date
hm=d.dt.dt.hour*100+d.dt.dt.minute
# CME session date: bars from 18:00 belong to next day
sess=d.dt.dt.normalize()+pd.to_timedelta((d.dt.dt.hour>=18).astype(int),unit='D')
d['sess']=sess.dt.date
rth=d[(hm>=930)&(hm<1600)]
g=rth.groupby('date')
D=pd.DataFrame({'o':g.open.first(),'h':g.high.max(),'l':g.low.min(),'c':g.close.last(),'n':g.size()})
D=D[D.n>=60]
D['rng']=D.h-D.l
D['rngp']=D.rng/D.o*100
D['trend']=(D.c-D.o).abs()/D.rng   # 1 = closed at extreme
D['ret']=(D.c/D.o-1)*100
# overnight/london 18:00-09:30 range
on=d[(hm<930)|(hm>=1800)].groupby('sess')
O=pd.DataFrame({'onh':on.high.max(),'onl':on.low.min()})
D=D.join(O)
D['onrngp']=(D.onh-D.onl)/D.o*100
# full session close-to-close
full=d.groupby('sess').close.last()
D['prevc']=full.shift(1).reindex(D.index)
D['gapp']=(D.o/D.prevc-1)*100
# reversal days: big move one way in first half, closes other side of open
vx=pd.read_csv(f"{R}/data/VXN_1d.csv"); vx.columns=[c.lower() for c in vx.columns]
vx['date']=pd.to_datetime(vx.iloc[:,0]).dt.date
D=D.join(vx.set_index('date')['close'].rename('vxn'))
vi=pd.read_csv(f"{R}/data/VIX_1d.csv"); vi.columns=[c.lower() for c in vi.columns]
vi['date']=pd.to_datetime(vi.iloc[:,0]).dt.date
D=D.join(vi.set_index('date')['close'].rename('vix'))
D.index=pd.to_datetime(D.index)
D.to_csv(sys.argv[1])
rec=D[(D.index>='2026-11-02')&(D.index<='2026-12-04')]
hist={'2021-25':D[(D.index<'2026-01-01')],'2026 Jan-Oct':D[(D.index>='2026-01-01')&(D.index<'2026-11-01')]}
cols=['rngp','onrngp','trend','ret','gapp','vxn','vix']
print('recent days',len(rec), rec.index.min().date(), rec.index.max().date())
for c in cols:
    r=rec[c].dropna()
    line=f"{c:7s} recent mean {r.mean():6.2f} median {r.median():6.2f} |"
    for k,h in hist.items():
        hh=h[c].dropna()
        pct=(hh<r.median()).mean()*100
        # bootstrap: chance a random block of len(r) consecutive days has mean >= recent mean
        n=len(r); arr=hh.values; m=[arr[i:i+n].mean() for i in range(len(arr)-n)]
        p_hi=(np.array(m)>=r.mean()).mean()
        line+=f" {k}: med {hh.median():6.2f} (recent median at pct {pct:4.0f}) block-mean p(>=) {p_hi:.2f};"
    print(line)
# trend days count: trend>=0.7
for k,h in {**hist,'recent':rec}.items():
    print(k,'trend days(>=0.7) %',round((h.trend>=0.7).mean()*100,1),' reversal-ish (trend<0.2) %',round((h.trend<0.2).mean()*100,1), 'big range (>2%) %', round((h.rngp>2).mean()*100,1))
print(rec[['rngp','onrngp','trend','ret','gapp','vxn']].round(2).to_string())
