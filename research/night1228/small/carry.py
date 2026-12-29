"""PREREG C: Bitcoin carry. Public data only (Coinbase API; Binance files as a price gauge)."""
import os,json,time,io,zipfile,csv,urllib.request,datetime as dt,sys
import numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); C=sys.argv[1] if len(sys.argv)>1 else '/tmp/carry'; os.makedirs(C,exist_ok=True)
def raw(u):
    f=os.path.join(C,u.split('//')[1].replace('/','_').replace('?','_')[-180:])
    if os.path.exists(f): return open(f,'rb').read()
    for i in range(4):
        try: b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'research'}),timeout=30).read(); break
        except urllib.error.HTTPError as e:
            if e.code==404: b=b''; break
            time.sleep(2*(i+1)); b=None
        except Exception: time.sleep(2*(i+1)); b=None
    if b is None: raise SystemExit('fetch failed '+u)
    open(f,'wb').write(b); return b
def cb(p,a,z):
    r=[]; s=a
    while s<z:
        e=min(z,s+300*3600); r+=json.loads(raw(f"https://api.coinbase.com/api/v3/brokerage/market/products/{p}/candles?start={s}&end={e-1}&granularity=ONE_HOUR&limit=350"))['candles']; s=e
    d=pd.DataFrame(r).astype(float).drop_duplicates('start').set_index('start').sort_index(); return d
a=int(dt.datetime(2025,7,21,tzinfo=dt.timezone.utc).timestamp()); z=int(dt.datetime(2026,12,29,tzinfo=dt.timezone.utc).timestamp())
f,s=cb('BIP-20DEC30-CDE',a,z),cb('BTC-USD',a,z)
j=f.join(s,lsuffix='f',rsuffix='s',how='inner'); m=lambda q:(j['open'+q]+j['high'+q]+j['low'+q]+j['close'+q])/4
j['prem']=m('f')/m('s')-1; j['fund']=j.prem/24; j.index=pd.to_datetime(j.index,unit='s',utc=True)
TB=json.load(open(os.path.join(H,'tbill.json')))['yr']   # one number per year
COST={'app 0.85%':(.0085,0.),'0.40%':(.004,0.),'ETF':(.0003,.0025)}
FUT=2*(.20+.01*2.5)          # $ a round trip per 0.01 BTC: fee + half a $5 tick each side
def line(gross,yrs,px,yr):   # gross = fraction of position over the span
    o={}
    for n,(c,er) in COST.items():
        net=gross-2*c-er*yrs-FUT/(px*.01); o[n]=dict(net_pct_position=round(100*net,2),yr_on_tied_up_pct=round(100*net/yrs/1.5,2),usd_month_on_500=round(500/1.5*net/yrs/12,2),beats_tbill=bool(net/yrs/1.5>yr))
    return o
R={'made':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'C1':{},'C2':{}}
tb=lambda i:float(np.mean([TB[str(y)] for y in i]))
hours=len(j); yrs=(j.index[-1]-j.index[0]).total_seconds()/31557600
mid=j.index[0]+(j.index[-1]-j.index[0])/2
for n,q in (('all',j),('half1',j[:mid]),('half2',j[mid:])):
    y=(q.index[-1]-q.index[0]).total_seconds()/31557600
    R['C1'][n]=dict(start=str(q.index[0])[:10],end=str(q.index[-1])[:10],funding_yr_pct=round(100*q.fund.sum()/y,2),mean_premium_pct=round(100*q.prem.mean(),4),hours_negative_pct=round(100*(q.fund<0).mean()),tbill_pct=round(100*tb(q.index.year),2),**line(q.fund.sum(),y,q.closes.mean(),tb(q.index.year)))
qs=[]
for k,q in j.groupby(j.index.tz_localize(None).to_period('Q')):
    y=len(q)/8766; qs.append(dict(q=str(k),funding_yr_pct=round(100*q.fund.sum()/y,2),carry_only_on_tied_up_yr_pct=round(100*q.fund.sum()/y/1.5,2),beats_tbill_before_entry_cost=bool(q.fund.sum()/y/1.5>tb(q.index.year)),**{'holds':line(q.fund.sum(),y,q.closes.mean(),tb(q.index.year))}))
R['C1']['quarters']=qs
now=json.loads(raw(f"https://api.coinbase.com/api/v3/brokerage/market/products/BIP-20DEC30-CDE?x={int(time.time())//3600}"))
R['C1']['live']=dict(quoted_hourly=float(now['future_product_details']['funding_rate']),quoted_yr_pct=round(float(now['future_product_details']['funding_rate'])*876600,2),proxy_last24h_yr_pct=round(100*j.fund[-24:].mean()*8766,2),proxy_last_hour=round(float(j.fund.iloc[-1]),7),time=now['future_product_details']['funding_time'])
# gauge: Binance funding file (offshore, price gauge only)
bf=[]
for y in range(2020,2027):
    for mo in range(1,13):
        b=raw(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{y}-{mo:02d}.zip")
        if b:
            t=zipfile.ZipFile(io.BytesIO(b)); 
            for r in csv.reader(io.TextIOWrapper(t.open(t.namelist()[0]))):
                if r[0].isdigit(): bf.append((y,mo,float(r[-1])))
g=pd.DataFrame(bf,columns=['y','m','r']); R['C1']['gauge_offshore_funding_yr_pct']={int(y):round(100*v.r.sum()*12/v.m.nunique(),1) for y,v in g.groupby('y')}
# C2 dated futures held ~90 days to expiry
import calendar
def lastfri(y,m):
    d=dt.date(y,m,calendar.monthrange(y,m)[1])
    while d.weekday()!=4: d-=dt.timedelta(1)
    return d
def close(kind,sym,d):
    b=raw(f"https://data.binance.vision/data/{kind}/daily/klines/{sym}/1h/{sym}-1h-{d}.zip")
    if not b: return None
    t=zipfile.ZipFile(io.BytesIO(b)); r=[x for x in csv.reader(io.TextIOWrapper(t.open(t.namelist()[0]))) if x[0].isdigit()]
    return float(r[12][1])     # noon UTC open, same minute on both legs
rows=[]
for y in range(2021,2028):
    for mo in (3,6,9,12):
        e=lastfri(y,mo); d=e-dt.timedelta(90)
        if d>=dt.date(2026,12,28) : continue
        sym='BTCUSDT_'+e.strftime('%y%m%d'); F=close('futures/um',sym,d); S=close('spot','BTCUSDT',d)
        if not F or not S: rows.append(dict(expiry=str(e),missing=True)); continue
        g_=F/S-1; rows.append(dict(expiry=str(e),entry=str(d),basis_pct=round(100*g_,2),basis_yr_pct=round(100*g_*365/90,2),tbill_pct=round(100*TB[str(d.year)],2),**line(g_,90/365,S,TB[str(d.year)])))
R['C2']['quarters']=rows; ok=[r for r in rows if 'entry' in r]
for c in COST: R['C2'][c]=dict(quarters=len(ok),beats=sum(r[c]['beats_tbill'] for r in ok),usd_month_on_500_mean=round(np.mean([r[c]['usd_month_on_500'] for r in ok]),2),by_half=[f"{sum(r[c]['beats_tbill'] for r in h)}/{len(h)}" for h in (ok[:len(ok)//2],ok[len(ok)//2:])])
json.dump(R,open(os.path.join(H,'carry.json'),'w'),indent=1); print(json.dumps({k:v for k,v in R['C1'].items() if k!='quarters'},indent=0)); print([(q['q'],q['funding_yr_pct'],q['holds']['ETF']['beats_tbill']) for q in qs]); print({c:R['C2'][c] for c in COST}); print([(r['expiry'],r.get('basis_yr_pct')) for r in rows])
