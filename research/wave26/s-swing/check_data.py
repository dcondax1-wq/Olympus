import sys; sys.path.insert(0,'.')
from lab import *
for s in SERIES:
    x=fred(s); g=np.diff(x.index.to_numpy()).astype('timedelta64[D]').astype(int); q=x.pct_change().dropna()
    print(s,len(x),x.index[0].date(),x.index[-1].date(),'maxgap',g.max(),x.index[1:][g>6].date.tolist()[:6], '' if s=='DTB3' else [(k.date().isoformat(),round(v*100,1)) for k,v in q[q.abs().sort_values(ascending=False).index[:6]].items()], 'weekend',(x.index.weekday>4).sum())
for a,b in(("NASDAQCOM","NASDAQXCMP"),("NASDAQ100","NASDAQXNDX")):
    p,t=fred(a),fred(b); j=pd.concat([p,t],axis=1,keys=['p','t']).dropna(); e=(j.t.pct_change()-j.p.pct_change()).dropna()
    print(a,'TR minus price %/yr',e.mean()*25200,'worst',e.nsmallest(5).round(4).to_dict(),e.nlargest(5).round(4).to_dict(),'missing TR days',len(p[p.index>=t.index[0]])-len(j))
    print({y:round(v*100,2) for y,v in e.groupby(e.index.year).sum().items()})
n=pd.read_csv(ROOT+'/data/NQ_1d.csv');ix=pd.to_datetime(n.time,unit='s').dt.normalize();q=pd.Series(n.close.to_numpy(),index=ix);x=fred('NASDAQ100').reindex(ix)
dp=q.diff();dx=x.diff();k=dp.notna()&dx.notna();print('NQ vs NDX daily point corr',np.corrcoef(dp[k],dx[k])[0,1],'dups',ix.duplicated().sum(),'weekday',ix.dt.weekday.value_counts().to_dict(),'no cash',int(x.isna().sum()))
