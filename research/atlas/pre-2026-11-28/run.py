import json,collections,numpy as np
d=json.load(open('../../anatomy/trades_atlas.json'));c=d['cols'];R=[dict(zip(c,r)) for r in d['rows']]
SP={'2021-25':'2021-25','Jan-Jun 2026':'H1','Jul-Oct 2026':'H2'}
def w(r,v):
    pre = r['member']=='EMA' and '08:00'<=r['hm']<'09:30'
    lon = r['member'] in('MACD','S/R') and '02:00'<=r['hm']<'05:00'
    if v in('V1','V3') and pre: return 1.25
    if v in('V2','V3') and lon: return 0.0
    return 1.0
def stats(rs,v):
    days=collections.defaultdict(float);n=0;p=0;l=0
    for r in rs:
        u=r['usd']*w(r,v)
        if w(r,v)==0: continue
        n+=1;days[r['day']]+=u
        p+=max(u,0);l+=max(-u,0)
    ds=sorted(days);eq=np.cumsum([days[x] for x in ds]);net=float(eq[-1]) if len(eq) else 0
    dd=float((eq-np.maximum.accumulate(np.r_[0,eq])[1:]).min()) if len(eq) else 0
    pay=next((i+1 for i,e in enumerate(eq*0.5) if e>=2100),None)  # 25K x0.5, first day cum >= $2,100
    wk=len({x for x in ds})/5 or 1
    return dict(trades=n,tpw=round(n/ (len(ds)/5),2),pf=round(p/l,2) if l else None,net=round(net),per_month=round(net/(len(ds)/21)),max_dd=round(dd),payout_day_idx_25K=pay)
out={}
for v in('base','V1','V2','V3'):
    out[v]={k:stats([r for r in R if r['span']==s],v) for k,s in SP.items()}
    print(v);[print('  ',k,x) for k,x in out[v].items()]
out['n_affected']={k:{'EMA_pre':sum(1 for r in R if r['span']==s and r['member']=='EMA' and '08:00'<=r['hm']<'09:30'),'MACD_SR_london':sum(1 for r in R if r['span']==s and r['member'] in('MACD','S/R') and '02:00'<=r['hm']<'05:00')} for k,s in SP.items()}
print(out['n_affected']);json.dump(out,open('results.json','w'),indent=1)
