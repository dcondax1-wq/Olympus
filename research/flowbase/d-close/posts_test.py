"""Addendum A: the free public closing-imbalance post against NQ. python posts_test.py POSTS.json [SIDES.json]  (statistics only are written)"""
import sys,os,json,re
import numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); R=f'{H}/../../..'; COST=2.90; NY='America/New_York'
st=json.load(open(sys.argv[1])); rows=[]
for k,(i,t,x) in st['found'].items():
    g=lambda n:(lambda m:float(m[1].replace(' ','').replace(',','')) if m else np.nan)(re.search(n+r'\s*:\s*([+-]?\s*[\d,.]+)\s*(?:MLN|M)\b',x,re.I))
    rows.append((k,t,g(r'NASDAQ\s*100'),g(r'S&P\s*500'),bool(re.search('BLN|BN',x,re.I))))
p=pd.DataFrame(rows,columns=['day','t','n','s','bln']).set_index('day').sort_index(); raw=len(p)
base=pd.Series([pd.Timestamp(d+' 15:50',tz=NY).timestamp() for d in p.index],index=p.index); p['late']=p.t-base
p=p[(p.late>=0)&(p.late<=270)&p.n.notna()&p.s.notna()&~p.bln]
def ld(f): return pd.read_csv(f'{R}/data/{f}').drop_duplicates('time').set_index('time').open
f5,f1=ld('NQ_5m.csv'),ld('NQ_1m.csv'); days=sorted(set(pd.to_datetime(f5.index,unit='s',utc=True).tz_convert(NY).strftime('%Y-%m-%d')))
at=lambda F,d,h:F.get(int(pd.Timestamp(f'{d} {h}',tz=NY).timestamp()),np.nan)
def nxt(d):
    for q in range(1,6):
        e=(pd.Timestamp(d)+pd.Timedelta(days=q)).strftime('%Y-%m-%d'); v=at(f5,e,'09:30')
        if v==v: return v
    return np.nan
mk={}
for d,z in p.iterrows():
    e=int(np.ceil((z.t+5)/60)*60); a=f1.get(e,np.nan); o=lambda h:at(f5,d,h)
    # 18:00 the same evening; on Friday the first 18:00 open is Sunday
    on=next((v for v in (at(f5,(pd.Timestamp(d)+pd.Timedelta(days=q)).strftime('%Y-%m-%d'),'18:00') for q in range(0,4)) if v==v),np.nan)
    mk[d]=dict(M1=at(f1,d,'15:55')-a,M2=at(f1,d,'16:00')-a,M3=o('16:00')-o('15:55'),M4=-(o('16:10')-o('16:00')),M5=-(nxt(d)-on),gone=a-at(f1,d,'15:50'),px=o('15:50'))
m=pd.DataFrame(mk).T; big=p.n.abs()>p.n.abs().shift(1).rolling(60).quantile(2/3); rng=np.random.default_rng(1)
P=lambda i:np.where(i<'2026','to 2025',np.where(i<'2026-07','2026H1',np.where(i<='2026-10-16','Jul1-Oct16','fresh')))
out={'posts_found':raw,'used':len(p),'first':p.index[0],'last':p.index[-1],'days_without_post':len(st['none']),'seconds_after_1550':{q:float(p.late.quantile(v)) for q,v in (('median',.5),('p90',.9))},
     'n100_abs_median_$m':float(p.n.abs().median()),'share_buy':float((p.n>0).mean()),'tests':{}}
half=p.index[len(p)//2]
for k in ('M1','M2','M3','M4','M5'):
    for v,s,q in (('all',p.n,None),('big',p.n,big),('sp500',p.s,None)):
        g=(np.sign(s)*m[k]*2)[q if q is not None else slice(None)].dropna(); g=g[g.index.isin(p.index)]; n=len(g)
        if n<5: continue
        a=g.values; sh=(rng.choice([-1,1],(2000,n))*a).mean(1); net=g-COST; pp=P(g.index.values.astype(str))
        r=dict(n=n,gross=round(a.mean(),2),net=round(net.mean(),2),total=round(net.sum()),t=round(a.mean()/a.std(ddof=1)*n**.5,2),p=round((1+(abs(sh)>=abs(a.mean())).sum())/2001,4),sd=round(a.std(ddof=1),1),hit=round((a>0).mean()*100,1),
               half1=round(net[net.index<half].sum()),half2=round(net[net.index>=half].sum()),**{x:round(net[pp==x].sum()) for x in ('to 2025','2026H1','Jul1-Oct16','fresh')})
        out['tests'][f'{k}|{v}']=r; print(k,v,r)
g=(np.sign(p.n)*m.gone*2).dropna(); out['gone_before_entry']={'n':len(g),'signed_$':round(g.mean(),2),'t':round(g.mean()/g.std()*len(g)**.5,2),'hit':round((g>0).mean()*100,1)}
out['rank_corr']={k:round(float(p.n.rank().corr(m[k].dropna().rank() if False else (m[k]*(1 if k in('M1','M2','M3','gone') else -1)).rank())),3) for k in ('gone','M1','M2','M3','M4','M5')}
if len(sys.argv)>2 and os.path.exists(sys.argv[2]):
    s=pd.read_json(sys.argv[2],convert_axes=False); j=s.join(p[['n']],how='inner'); out['vs_exchange']={c:f"{int((np.sign(j[c])==np.sign(j.n)).sum())}/{len(j)}" for c in ('BIG15_c0','ALL_c0','QQQ_c0')}; print(j[['BIG15_c0','ALL_c0','QQQ_c0','n']])
print(json.dumps({k:v for k,v in out.items() if k!='tests'},indent=1)); json.dump(out,open(f'{H}/posts_test.json','w'),indent=1)
