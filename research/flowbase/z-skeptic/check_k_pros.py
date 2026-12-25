"""k-pros T1b, T2b, noise table, 5m bar size: rebuilt from the bars, own code. ~15 s"""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import kit,numpy as np,pandas as pd
b=kit.bars(); b['d']=b.et.dt.date.astype(str); b['m']=b.et.dt.hour*60+b.et.dt.minute; b=b[(b.m>=570)&(b.m<960)]
b['s']=(b.m-570)//30; b['r']=b.high-b.low; full=b.groupby('d').size(); b=b[b.d.isin(full[full==78].index)]
g=b.groupby(['d','s']); X=pd.DataFrame({'hi':g.high.max(),'lo':g.low.min(),'v':g.volume.sum(),'R5':g.r.mean()}).reset_index(); X['rng']=X.hi-X.lo
day=b.groupby('d').agg(h=('high','max'),l=('low','min')); adr=(day.h-day.l).rolling(20).mean().shift(); X['adr']=X.d.map(adr); X['y']=X.rng/X.adr
X['rv']=X.v/X.groupby('s').v.transform(lambda q:q.rolling(20).mean().shift())
X=X.sort_values(['d','s']); X['rvp']=X.groupby('d').rv.shift(); X['yp']=X.groupby('d').y.shift(); X=X.dropna(subset=['adr'])
P={'2021-25':X.d<'2026','2026 to 10-16':(X.d>='2026')&(X.d<='2026-10-16'),'after 10-16':X.d>'2026-10-16','2026 all':X.d>='2026'}
def diff(q,lab,val,n=2000,seed=1):
    q=q.dropna(subset=[lab,val]); t=q.groupby('d').apply(lambda z:pd.Series({'a':z[val][z[lab]==1].sum(),'na':(z[lab]==1).sum(),'b':z[val][z[lab]==0].sum(),'nb':(z[lab]==0).sum()}),include_groups=False).values
    i=np.random.default_rng(seed).integers(0,len(t),(n,len(t))); s=t[i].sum(1); m=t.sum(0); D=s[:,0]/s[:,1]-s[:,2]/s[:,3]
    return f"{m[0]/m[1]:.3f} vs {m[2]/m[3]:.3f}, ratio {m[0]/m[1]/(m[2]/m[3]):.2f}, diff range {np.quantile(D,.025):.3f}..{np.quantile(D,.975):.3f}, share low {m[1]/(m[1]+m[3]):.2f}, days {len(t)}"
X['low']=np.where(X.rvp.isna(),np.nan,(X.rvp<1)*1.); X['mid']=((X.s>=4)&(X.s<11))*1.
for k,m in P.items():
    print(k,'| low volume:',diff(X[m&(X.s>=1)&(X.s<=11)],'low','y')); print(' '*8,'| midday:',diff(X[m],'mid','y'))
    q=X[m&(X.s>=1)&(X.s<=11)].dropna(subset=['low']).copy(); q['yn']=q.y/q.groupby('s').y.transform('mean'); q['pt']=pd.qcut(q.yp/q.groupby('s').yp.transform('mean'),5,labels=False)
    w=q.groupby(['pt','low']).yn.mean().unstack(); print(' '*8,'| low / normal volume at the same size of the last half hour (5 groups):',(w[1]/w[0]).round(2).tolist())
last=sorted(X.d.unique())[-60:]; L=b[b.d.isin(last)]
print('last 60 days from',last[0],'median 5m bar by half hour it is IN:',{f'{(570+30*s)//60}:{(570+30*s)%60:02d}':round(v,1) for s,v in L.groupby('s').r.median().items()})
print('average of the 6 bars, median over days:',{f'{(570+30*s)//60}:{(570+30*s)%60:02d}':round(v,1) for s,v in X[X.d.isin(last)].groupby('s').R5.median().items()}, 'ADR',round(X[X.d.isin(last)].adr.median()))
A={d:z[['open','high','low']].values for d,z in b[b.d>='2026'].groupby('d')}
for name,ds in (('2026',list(A)),('last 60',last)):
    print(name,'20-point stop from 10:00, touched within 15/30/60 min:',[round(100*np.mean([((A[d][6:6+h,2].min()<=A[d][6,0]-20)+0.+(A[d][6:6+h,1].max()>=A[d][6,0]+20))/2 for d in ds])) for h in (3,6,12)])
T={}
for d,a in A.items():
    for s in range(1,12):
        R=(a[6*s-6:6*s,1]-a[6*s-6:6*s,2]).mean(); e=a[6*s,0]
        for q in (1,2,3): T.setdefault((q,'10:00' if s==1 else 'later'),[]).append(((a[6*s:6*s+6,2].min()<=e-q*R)+0.+(a[6*s:6*s+6,1].max()>=e+q*R))/2)
print('touched in 30 min %:',{k:round(100*np.mean(v)) for k,v in T.items()})

print('ADR: mean 2026',round(X[X.d>='2026'].groupby('d').adr.first().mean()),' last 20 days',round(X.groupby('d').adr.first().tail(20).mean()))
for k,m in (('2021-25',X.d<'2026'),('2026',X.d>='2026')):
    q=X[m]; print(k,'midday / 10:00-11:30:',round(q[q.mid==1].y.mean()/q[q.s.isin([1,2,3])].y.mean(),2),' midday / 15:00-16:00:',round(q[q.mid==1].y.mean()/q[q.s>=11].y.mean(),2),' midday / 09:30-10:00:',round(q[q.mid==1].y.mean()/q[q.s==0].y.mean(),2))
