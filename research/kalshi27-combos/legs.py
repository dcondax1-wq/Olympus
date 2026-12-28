"""python3 legs.py <combos.jsonl> <out.jsonl> <part> <parts>: bid and ask of every leg (combos of 2-6 legs) in the last full minute before the combo was created. Public data, no key."""
import sys,json
from kget import get
src,out,part,parts=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); f=open(out,'a')
for i,l in enumerate(open(src)):
    if i%parts!=part: continue
    w=json.loads(l); t=w['t']; e=t-t%60; L=sorted({a for m in w['m'] if 2<=len(m[10])<=6 for a,_ in m[10]}); Q={}; err=0
    for k in range(0,len(L),100):
        r=get('/markets/candlesticks',market_tickers=','.join(L[k:k+100]),start_ts=e-60,end_ts=e,period_interval=1,include_latest_before_start='true')
        if r.get('_err'): err+=1; continue
        for m in r.get('markets') or []:
            c=[x for x in m.get('candlesticks') or [] if x['end_period_ts']<=e]
            if c: x=max(c,key=lambda x:x['end_period_ts']); Q[m['market_ticker']]=[x['yes_bid'].get('close_dollars'),x['yes_ask'].get('close_dollars'),e-x['end_period_ts']]
    f.write(json.dumps({'day':w['day'],'t':t,'err':err,'want':len(L),'q':Q})+'\n'); f.flush()
