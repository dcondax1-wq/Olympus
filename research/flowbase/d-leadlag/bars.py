"""Part 2: 11 pre-registered tests on data/ES_5m, NQ_5m, NQ_1m. usage: python bars.py [out.json]"""
import sys,os,json,numpy as np,pandas as pd,statsmodels.api as sm
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../data/'); PV=2.0; COST=1.90+2*.25*PV
rd=lambda f:pd.read_csv(D+f+'.csv').drop_duplicates('time').set_index('time').sort_index()
E,N,M=rd('ES_5m'),rd('NQ_5m'),rd('NQ_1m'); ix=E.index.intersection(N.index); E,N=E.loc[ix],N.loc[ix]; END=pd.Timestamp('2026-12-24',tz='America/New_York').timestamp()
# points inside one contract only: bars that cross a roll switch are dropped
sw=[r['switch_t'] for f in ('ES_rolls','NQ_rolls') for r in json.load(open(D+f+'.json'))['rolls']]
X=pd.DataFrame({'t':ix}); et=pd.to_datetime(ix,unit='s',utc=True).tz_convert('America/New_York'); X['m']=et.hour*60+et.minute; X['day']=(et+pd.Timedelta(hours=6)).strftime('%Y-%m-%d'); X['dow']=et.dayofweek
pr=np.r_[False,np.diff(ix)==300]&~np.isin(ix,sw)
for k,d in (('e',E),('n',N)):
    c=d.close.values; X[k]=np.where(pr,np.log(c/np.r_[np.nan,c[:-1]]),np.nan)*1e4; X[k+'c']=c; X[k+'o']=d.open.values
nx=np.r_[pr[1:],False]
for k in 'en': X[k+'1']=np.where(nx,np.r_[X[k].values[1:],np.nan],np.nan); X[k+'pts']=np.where(nx,np.r_[(X[k+'c']-X[k+'o']).values[1:],np.nan],np.nan)
X['rth']=(X.m>=570)&(X.m<960); PER=[('2025','2025-01-01','2025-12-31'),('2026H1','2026-01-01','2026-06-30'),('2026Jul1-Oct16','2026-07-01','2026-10-16'),('Oct17-Dec23','2026-10-17','2026-12-23')]
def reg(y,x,ctrl=None,lag=6):
    Z=np.c_[x] if ctrl is None else np.c_[x,ctrl]; ok=np.isfinite(y)&np.isfinite(Z).all(1); r=sm.OLS(y[ok],sm.add_constant(Z[ok])).fit(cov_type='HAC',cov_kwds={'maxlags':lag}); return {'n':int(ok.sum()),'b':round(float(r.params[1]),5),'t':round(float(r.tvalues[1]),2),'p':float(r.pvalues[1]),'min_detectable_b_80pct':round(2.8*float(r.bse[1]),5),'R2_%':round(100*float(r.rsquared),4)}
def money(pts,s,pv=PV,cost=COST):
    v=(pts*s)[np.isfinite(pts*s)]*pv; return {'n':len(v),'gross_$':round(float(v.mean()),2),'net_$':round(float(v.mean()-cost),2),'se_$':round(float(v.std()/max(1,len(v))**.5),2)}
def per(d,f): 
    o={'ALL':f(d),'ALL_TO_OCT16':f(d[d.day<='2026-10-16'])}   # second line: before the file seam and the ES hole
    for n,a,b in PER:
        q=d[(d.day>=a)&(d.day<=b)]
        if len(q)>8:o[n]=f(q)
    return o
R={}; days=sorted(X.day[X.rth].unique()); g=X[X.rth&X.e.notna()&X.n.notna()&(X.m>570)].groupby('day'); xy=g.apply(lambda d:pd.Series({'xy':(d.e*d.n).sum(),'xx':(d.e**2).sum()}),include_groups=False).reindex(days).fillna(0).rolling(20,min_periods=20).sum().shift(1); X['beta']=X.day.map(xy.xy/xy.xx)
# B1: NQ's lag against ES at a 5-minute close, NQ over the next 1 / 2 / 5 minutes on 1m bars
M['c0']=M.index; o1=M.open; c1=M.close; b=X[X.rth&(X.m>570)&(X.m<=950)&X.beta.notna()].copy(); b['gap']=b.beta*b.e-b.n; swn=set(sw)
for h in (1,2,5):
    a0=o1.reindex(b.t+300).values; a1=c1.reindex(b.t+300+(h-1)*60).values; b['pts']=a1-a0; b['y']=np.log(a1/a0)*1e4; q=b[b.pts.notna()&b.gap.notna()]
    def f(d):
        th=d.gap.abs()>=2*q.gap.std(); return {**reg(d.y.values,d.gap.values),'trade_gap_over_2sd':money(d.pts.values[th],np.sign(d.gap.values[th]))}
    R[f'B1 NQ next {h} min on (beta*ES - NQ) of the 5m bar just closed']=per(q,f)
# B2: big 5m moves only, three windows, both directions
for k in 'en': 
    w=X.pivot_table(index='day',columns='m',values=k).pow(2); v=(w.rolling(20,min_periods=15).mean().shift(1))**.5; v=v.stack().rename(k+'sd').reset_index(); X=X.merge(v,on=['day','m'],how='left')
for l,f_,nm in (('e','n','ES->NQ'),('n','e','NQ->ES')):
    for wn,a,z in (('09:30-10:30',570,630),('10:30-15:00',630,900),('15:00-16:00',900,955)):
        q=X[X.rth&(X.m>=a)&(X.m<z)&(X[l].abs()>=3*X[l+'sd'])&X[f_+'1'].notna()]
        def f(d,l=l,f_=f_):
            s=np.sign(d[l].values); y=d[f_+'1'].values*s; se=y.std(ddof=1)/len(y)**.5; from_p=float(2*(1-__import__('scipy.stats',fromlist=['t']).t.cdf(abs(y.mean()/se),len(y)-1))); pv=(2.,2.9) if f_=='n' else (5.,1.9+2.5); return {'n':len(y),'next_bar_bp':round(float(y.mean()),3),'t':round(float(y.mean()/se),2),'p':from_p,**{k:v for k,v in money(d[f_+'pts'].values,s,*pv).items() if k!='n'}}
        R[f'B2 {nm} big moves {wn}']=per(q,f)
# B3: the night
q=X[~X.rth&((X.m>=1080)|(X.m<565))]
for l,f_,nm in (('e','n','ES->NQ'),('n','e','NQ->ES')): 
    pv=(2.,2.9) if f_=='n' else (5.,1.9+2.5)
    R[f'B3 {nm} night lag 1']=per(q,lambda d:{**reg(d[f_+'1'].values,d[l].values,d[f_].values),'trade_leader_over_2sd':money(d[f_+'pts'].values[(z:=(d[l].abs()>=2*q[l].std()).values)],np.sign(d[l].values[z]),*pv)})
# after the fact (test 12, not pre-registered): is the one low p in B2 about ES at all? NQ's own big bar, same rule, 2021-26 (NQ only)
A=rd('NQ_5m'); t=pd.to_datetime(A.index,unit='s',utc=True).tz_convert('America/New_York'); A['m']=t.hour*60+t.minute; A['day']=t.strftime('%Y-%m-%d'); ok=np.r_[False,np.diff(A.index)==300]&~np.isin(A.index,sw)
A['r']=np.where(ok,np.log(A.close/A.close.shift(1))*1e4,np.nan); on=np.r_[ok[1:],False]; A['y']=np.where(on,A.r.shift(-1),np.nan); A['pts']=np.where(on,(A.close-A.open).shift(-1),np.nan)
A=A[(A.m>=570)&(A.m<630)]; w=A.pivot_table(index='day',columns='m',values='r').pow(2); v=(w.rolling(20,min_periods=15).mean().shift(1)**.5).stack().rename('sd').reset_index(); A=A.reset_index().merge(v,on=['day','m'],how='left'); A=A[(A.r.abs()>=3*A.sd)&A.y.notna()]
def f(d): y=d.y.values*np.sign(d.r.values); z=y.mean()/(y.std(ddof=1)/len(y)**.5); from math import erfc; return {'n':len(y),'next_bar_bp':round(float(y.mean()),3),'t':round(float(z),2),'p':erfc(abs(z)/2**.5),**{k:v for k,v in money(d.pts.values,np.sign(d.r.values)).items() if k!='n'}}
PER.insert(0,('2021-10..2024','2021-10-01','2024-12-31')); R['POSTHOC NQ own big bar -> NQ next bar 09:30-10:30']=per(A,f)
for k,v in R.items():
    a=[x.get('b',x.get('next_bar_bp')) for n,x in v.items() if not n.startswith('ALL')]; m=v['ALL'].get('net_$'); m=m if m is not None else next(x for y,x in v['ALL'].items() if y.startswith('trade'))['net_$']; v['verdict']='PASS' if len({np.sign(x) for x in a})==1 and v['ALL']['p']<=.05/11 and m>0 else 'no'
    print(k,'|',v['verdict']); [print('   ',n,json.dumps(x)) for n,x in v.items() if n!='verdict']
if len(sys.argv)>1: json.dump(R,open(sys.argv[1],'w'),indent=1)
