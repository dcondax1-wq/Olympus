import json,sys,os,collections,random,math,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def fee(p): return math.ceil(.07*p*(1-p)*1e4-1e-9)/1e4
sys.path.insert(0,ROOT+"/k-cap"); import kx
for lane in ("index","econ","weather","crypto"):
    d=json.load(open(f"{ROOT}/k-{lane}/bets.json")); rows=d if isinstance(d,list) else d.get("bets") or d.get("rows"); g=collections.defaultdict(list); bad=0
    for r in rows:
        w=r.get("won"); w=(r["result"]=="won") if w is None and isinstance(r.get("result"),str) else (r["result"] if w is None else w)
        fe=0 if lane=="maker" else fee(r["price"]); bad+=abs(fe-r["fee"])>.0011
        g[r.get("rule","all")].append((float(w)-r["price"]-fe,r["price"]+fe,r["day"]))
    print("==",lane,"fees that differ:",bad,"of",len(rows))
    out=[]
    for k,v in g.items():
        a,b,c=zip(*v); 
        if len(v)>=15: roi,lo,hi,_=kx.boot(a,b,c,B=2000); out.append((lo,k,len(v),len(set(c)),100*sum(a)/len(a),roi,hi))
    for lo,k,n,d,ct,roi,hi in sorted(out,reverse=True)[:6]: print(f"  {k[:46]:46} n{n:5} days{d:4} {ct:+6.1f}c {roi:+.1%} ({lo:+.1%} to {hi:+.1%})")
