import json,sys,os,random,datetime as dt
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,ROOT+"/k-cap"); import kx
random.seed(26)
for lane in (sys.argv[1],):
    d=json.load(open(f"{ROOT}/k-{lane}/bets.json")); rows=d if isinstance(d,list) else d.get("bets") or d.get("rows"); ok=n=pr=pn=0; miss=[]
    for r in random.sample(rows,8):
        m=kx.get("markets/"+r["ticker"]) or kx.get("historical/markets/"+r["ticker"])
        if not m: miss.append(r["ticker"]); continue
        m=m["market"]; w=r.get("won"); w=(r["result"]=="won") if w is None else bool(w); n+=1; good=((m.get("result")==r["side"].lower())==w); ok+=good
        t=r.get("decided_utc") or r.get("decided") or r.get("time_utc"); ts=int(dt.datetime.fromisoformat(t.replace("Z","+00:00")).timestamp())
        s=r["ticker"].split("-")[0]
        q=dict(start_ts=ts-3600,end_ts=ts+60,period_interval=1)
        c=kx.get(f"series/{s}/markets/{r["ticker"]}/candlesticks",**q) or kx.get(f"historical/markets/{r["ticker"]}/candlesticks",**q) or {}
        k=[x for x in c.get("candlesticks",[]) if x["end_period_ts"]<=ts+60]
        if k:
            f=lambda z,n:float(z[n+"_dollars"]) if z.get(n+"_dollars") else float(z[n]) if isinstance(z.get(n),str) else (z.get(n) or 0)/100
            near=[x for x in k if ts-60<=x["end_period_ts"]] or k[-1:]
            q="yes_ask" if r["side"].lower()=="yes" else "yes_bid"; vals=[f(x[q],n) for x in near for n in ("open","high","low","close")]; vals=[v if q=="yes_ask" else 1-v for v in vals]
            pn+=1; good2=min(vals)-.011<=r["price"]<=max(vals)+.011; pr+=good2
            if not good2: print("  price",lane,r["ticker"],t,r["side"],r["price"],"tape",round(min(vals),2),round(max(vals),2),len(near),flush=True)
        if not good: print("  RESULT",lane,r["ticker"],r["side"],w,m.get("result"),flush=True)
    print(lane,"results right",ok,"of",n,"| prices right",pr,"of",pn,"| not found",len(miss),flush=True)
