import pandas as pd,numpy as np
D=__import__('sys').argv[1].rstrip('/')+'/'   # folder with Cboe's <NAME>_History.csv files (cdn-api.cboe.com, free); not committed
S={}
for s in ('PUT','WPUT','BXM','CNDR','BFLY','CMBO','SPX'):
    d=pd.read_csv(D+s+'.csv'); d.columns=[c.strip().upper() for c in d.columns]
    d['DATE']=pd.to_datetime(d['DATE']); c='CLOSE' if 'CLOSE' in d.columns else [x for x in d.columns if x!='DATE'][-1]
    x=d.set_index('DATE')[c].astype(float); S[s]=x[x>0].sort_index()
    print(s,len(x),x.index[0].date(),x.index[-1].date(),'biggest gap days',int(x.index.to_series().diff().dt.days.max()))
def st(x):
    m=x.resample('ME').last().dropna(); r=m.pct_change().dropna(); y=(x.index[-1]-x.index[0]).days/365.25
    return dict(cagr=round(100*((x.iloc[-1]/x.iloc[0])**(1/y)-1),1),dd=round(100*(x/x.cummax()-1).min(),1),worst_m=round(100*r.min(),1),up_m=round(100*(r>0).mean()),yrs=round(y,1))
for a,b in (('2007-01-01','2026-12-31'),('2016-12-24','2026-12-31'),('2021-12-24','2026-12-31')):
    print('\n',a,b)
    for s,x in S.items():
        z=x[a:b]; 
        if len(z)>200: print(s,z.index[0].date(),st(z))
