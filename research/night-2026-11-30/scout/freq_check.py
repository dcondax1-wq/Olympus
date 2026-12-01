# Scout lane: how often would each idea's DAY-LEVEL condition fire? (frequency only, no P&L, no look-ahead questions)
import sys, pandas as pd, numpy as np
R='/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night'
df=pd.read_csv(R+'/data/NQ_5m.csv'); df['dt']=pd.to_datetime(df.time,unit='s',utc=True).dt.tz_convert('America/New_York')
df['d']=df.dt.dt.date; df['mod']=df.dt.dt.hour*60+df.dt.dt.minute
rth=df[(df['mod']>=570)&(df['mod']<960)]
g=rth.groupby('d')
D=pd.DataFrame({'o':g.open.first(),'h':g.high.max(),'l':g.low.min(),'c':g.close.last(),'n':g.size()})
D=D[D.n>=70]
f5=rth[rth['mod']==570].set_index('d'); D['v5']=f5.volume; D['o5']=f5.open; D['c5']=f5.close; D['h5']=f5.high; D['l5']=f5.low
D.index=pd.to_datetime(D.index)
D['rng']=D.h-D.l; D['atr']=D.rng.rolling(14).mean().shift(1)
ph,pl,pc=D.h.shift(1),D.l.shift(1),D.c.shift(1)
roc=D.c-D.c.shift(2)  # LBR: close vs close 2 bars back (skips one)
def rsi(x,n=3):
    d=x.diff(); up=d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean(); dn=(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean(); return 100-100/(1+up/dn)
D['lbr']=rsi(roc).shift(1)
D['oops_long']=(D.o < pl-0.1*D.atr); D['oops_short']=(D.o > ph+0.1*D.atr)
D['oops_long_tr']=D.oops_long&(D.h>=pl); D['oops_short_tr']=D.oops_short&(D.l<=ph)
po=(D.o-D.l)/D.rng; pcl=(D.c-D.l)/D.rng
D['b8020_prev']=((po<=0.2)&(pcl>=0.8)).shift(1); D['s8020_prev']=((po>=0.8)&(pcl<=0.2)).shift(1)
D['rvol']=D.v5/D.v5.rolling(14).mean().shift(1)
P=(ph+pl+pc)/3; M=(ph+pl)/2; D['cprw']=(2*(P-M)).abs()/pc*100
D['cpr_narrow']=D.cprw < D.cprw.rolling(20).quantile(0.25).shift(1)
v=pd.read_csv(R+'/data/VIX_1d.csv'); print('VIX cols',list(v.columns)[:6], len(v))
for nm,sub in [('2021-25',D[(D.index>='2021-11-01')&(D.index<'2026-01-01')]),('2026H1',D[(D.index>='2026-01-01')&(D.index<'2026-07-01')]),('2026JulNov',D[D.index>='2026-07-01'])]:
    w=len(sub)/5
    out={'days':len(sub),'lbr<30 or >70 /wk':((sub.lbr<30)|(sub.lbr>70)).sum()/w,
     'open outside prior range by .1ATR /wk':(sub.oops_long|sub.oops_short).sum()/w,
     'oops triggered /wk':(sub.oops_long_tr|sub.oops_short_tr).sum()/w,
     '80-20 prior day /wk':(sub.b8020_prev.fillna(False)|sub.s8020_prev.fillna(False)).sum()/w,
     'rvol5>=1.5 /wk':(sub.rvol>=1.5).sum()/w,'rvol5>=2 /wk':(sub.rvol>=2).sum()/w,
     'cpr narrow /wk':sub.cpr_narrow.sum()/w,
     'first5 range pts med':(sub.h5-sub.l5).median(),'atr_d med':sub.atr.median()}
    print(nm,{k:round(float(x),2) for k,x in out.items()})
print('rvol quantiles', D.rvol.quantile([.5,.7,.8,.9,.95]).round(2).to_dict())

# Momentum pinball: how often does day-2 break the first-hour range (09:30-10:30)?
fh=rth[(rth['mod']>=570)&(rth['mod']<630)].groupby('d').agg(fhh=('high','max'),fhl=('low','min')); fh.index=pd.to_datetime(fh.index)
D2=D.join(fh); sig=D2[(D2.lbr<30)|(D2.lbr>70)]
print('pinball signal days with first-hour break in signal dir:', round(((sig.lbr<30)&(sig.h>sig.fhh)|(sig.lbr>70)&(sig.l<sig.fhl)).mean(),2), 'first-hour range med pts', round((D2.fhh-D2.fhl).median(),1))
v['date']=pd.to_datetime(v['date']); v=v.set_index('date').close
st=(v>1.05*v.rolling(10).mean()); st3=st.rolling(3).sum()==3; jump=v.pct_change()>=0.15
sig=pd.DataFrame({'st3':st3,'jump':jump}).shift(1)  # known at prior close -> today
J=D.join(sig,how='left')
for nm,a,b in [('2021-25','2021-11-01','2026-01-01'),('2026H1','2026-01-01','2026-07-01'),('2026JulNov','2026-07-01','2027-01-01')]:
    s=J[(J.index>=a)&(J.index<b)]; w=len(s)/5
    pr=D.rng.shift(1); s2=D[(D.index>=a)&(D.index<b)]; p=pr[(pr.index>=a)&(pr.index<b)]
    print(nm,'vix stretch3 /wk',round(s.st3.fillna(False).sum()/w,2),'vix jump15 /wk',round(s.jump.fillna(False).sum()/w,2),
      {k:round(float(((s2.h>=s2.o+k*p)|(s2.l<=s2.o-k*p)).sum()/w),2) for k in (0.25,0.35,0.5,0.6)})
