"""Why two honest rebuilds of the clock disagree: same windows, two ways to weigh a bet."""
import datetime as dt, json, clock, kx, os
R=[r for r in clock.run(0,15) if r[3] is not None]
out={}
for name,w in (("same number of contracts each bet",lambda p:1.0),("same dollars each bet",lambda p:1/p)):
    pn=[w(r[4])*(r[3]-r[4]-kx.fee(r[4],100)/100) for r in R]; c=[w(r[4])*r[4] for r in R]
    out[name]=[round(x,4) for x in kx.boot(pn,c,[r[0] for r in R])]
for cap in (.55,.60,.65):
    S=[r for r in R if r[4]<=cap]; out[f"cap {cap}"]=[len(S)]+[round(x,3) for x in kx.boot([r[3]-r[4]-kx.fee(r[4],100)/100 for r in S],[r[4] for r in S],[r[0] for r in S])]
W=[r[4] for r in R if r[3]]; L=[r[4] for r in R if not r[3]]
out["avg price of winners / losers"]=[round(sum(W)/len(W),3),round(sum(L)/len(L),3),len(W),len(L)]
print(json.dumps(out,indent=1)); json.dump(out,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"clock_reconcile.json"),"w"),indent=1)
