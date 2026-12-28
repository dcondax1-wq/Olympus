"""python3 pull.py <out.jsonl> <windows a day> <seed> <part> <parts> [first day] [days]: random 5-second CREATION windows, one in every equal block of every day."""
import sys,json,random,datetime as dt
from kget import get
out,per,seed,part,parts=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
first=int(sys.argv[6]) if len(sys.argv)>6 else 0; nd=int(sys.argv[7]) if len(sys.argv)>7 else 33
rnd=random.Random(seed); d0=dt.datetime(2026,11,18,5,tzinfo=dt.timezone.utc); W=[]
for d in range(first,first+nd):
    a=(d0+dt.timedelta(days=d)).timestamp(); s=86400/per
    for k in range(per): W.append((d,int(a+(k+rnd.random())*s)))
rnd.shuffle(W); f=open(out,'a')
for i,(d,t) in enumerate(W):
    if i%parts!=part: continue
    cur=None; M=[]; err=None
    for _ in range(12):
        q=dict(limit=1000,mve_filter='only',min_created_ts=t,max_created_ts=t+4)
        if cur: q['cursor']=cur
        r=get('/markets',**q); err=r.get('_err'); M+=r.get('markets') or []; cur=r.get('cursor')
        if err or not cur: break
    f.write(json.dumps({'day':d,'t':t,'n':len(M),'err':err,'cut':bool(cur),'m':[[x['ticker'],x.get('last_price_dollars'),x.get('settlement_value_dollars'),x.get('volume_fp'),x.get('open_interest_fp'),x['open_time'],x['close_time'],x.get('result'),x.get('status'),x.get('allowed_leg_misses'),[(l['market_ticker'],l['side']) for l in x.get('mve_selected_legs') or []]] for x in M if float(x.get('volume_fp') or 0)>0]})+'\n'); f.flush()
