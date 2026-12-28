"""python3 first.py <combos.jsonl> <out.jsonl> <part> <parts>: first traded minute of every 2-6 leg combo within 5 minutes of its creation. Public data, no key."""
import sys,json
from kget import get
from offer import game
src,out,part,parts=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); f=open(out,'a')
for i,l in enumerate(open(src)):
    if i%parts!=part: continue
    w=json.loads(l); t=w['t']; e=t-t%60; L=[m[0] for m in w['m'] if 2<=len(m[10])<=6 and len({game(a) for a,_ in m[10]})==len(m[10])]; Q={}; err=0
    for k in range(0,len(L),100):
        r=get('/markets/candlesticks',market_tickers=','.join(L[k:k+100]),start_ts=e+1,end_ts=e+360,period_interval=1)
        if r.get('_err'): err+=1; print(r,flush=True); continue
        for m in r.get('markets') or []:
            c=sorted((x for x in m.get('candlesticks') or [] if float(x.get('volume_fp') or 0)>0),key=lambda x:x['end_period_ts'])
            if c: x=c[0]; Q[m['market_ticker']]=[x['price'].get('open_dollars'),x['price'].get('close_dollars'),x['volume_fp'],x['end_period_ts']-e,sum(float(y['volume_fp']) for y in c)]
    f.write(json.dumps({'day':w['day'],'t':t,'err':err,'want':len(L),'q':Q})+'\n'); f.flush()
