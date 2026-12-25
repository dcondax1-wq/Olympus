# independent rebuild of k-options Q1, Q2 sign, Q4 (own code, only kit.py)
import sys,numpy as np,pandas as pd
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import kit; R=kit.ROOT+'/'
b=kit.bars(); b['real']=kit.real_price(b.open,b.time); b['d']=b.et.dt.date; b['hm']=b.et.dt.strftime('%H:%M')
r=b[(b.hm>='09:30')&(b.hm<='15:55')]; g=r.groupby('d'); ok=g.size()==78
rng=((g.high.max()-g.low.min())/g.real.first()*100)[ok]; rng.index=pd.to_datetime(rng.index); y=np.log(rng)
gx=pd.read_csv(R+'data/GEX_1d.csv',parse_dates=['date']).set_index('date'); vix=pd.read_csv(R+'data/VIX_1d.csv',parse_dates=['date']).set_index('date').close
z=(gx.gex-gx.gex.rolling(252).mean())/gx.gex.rolling(252).std()
def prior(s,ix): return pd.Series([s[:d-pd.Timedelta(days=1)].iloc[-1] for d in ix],index=ix)
D=pd.DataFrame({'y':y,'l1':y.shift(),'l5':y.shift().rolling(5).mean(),'l22':y.shift().rolling(22).mean()}); D['v']=np.log(prior(vix,D.index)); D['g']=prior(z.dropna(),D.index)
D['v1']=np.log(prior(vix,D.index)); D=D.dropna(); print('n',len(D),'spearman y,g',round(D.y.corr(D.g,'spearman'),3))
def walk(c):
    X=np.c_[np.ones(len(D)),D[c]]; Y=D.y.values
    return np.array([X[i]@np.linalg.lstsq(X[:i],Y[:i],rcond=None)[0] for i in range(250,len(D))])
Y=D.y.values[250:]; fb,fa=walk(['l1','l5','l22','v']),walk(['l1','l5','l22','v','g'])
print('mse cut %',round(100*(1-((Y-fa)**2).mean()/((Y-fb)**2).mean()),2))
cw=(Y-fb)**2-((Y-fa)**2-(fb-fa)**2); w=pd.Series(cw,index=D.index[250:]).resample('ME').sum(); print('clark-west by month t',round(w.mean()/w.std()*len(w)**.5,2),len(w))
# placebo: gamma of another time (shifted by k days)
c=[]
for k in (20,40,60,90,120,180,250,-20,-60,-120):
    D['g']=np.roll(D.g.values,k); f=walk(['l1','l5','l22','v','g']); c.append(round(100*(1-((Y-f)**2).mean()/((Y-fb)**2).mean()),2)); D['g']=np.roll(D.g.values,-k)
print('placebo cuts',c)
