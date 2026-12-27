"""Attack on the weather lane's calm-day favourite (needs its folder, its cache and May - Nov 9 quotes): full books only, quote age, price, city.  KW=<its folder> python weather_attack.py"""
import sys,os; sys.path.insert(0,os.environ["KW"])
from lib import *
ST=stations(); ev=events(load(False)); B=[]; miss=collections.Counter(); n=collections.Counter()
for e,v in ev.items():
    m=v[0]
    if m["kind"]!="x": continue
    n[(len(v),sum(x["y"] for x in v))]+=1
    t=day0(m["stn"],m["day"])-5*3600; b=ST[m["stn"]].blend("x",m["day"],t)
    if not b or b[1]!=b[1]: miss["no blend"]+=1; continue
    qs=[quote(x,t,4*3600) for x in v]
    if any(q is None for q in qs): miss[("quote missing",int(min(b[1],4)))]+=1
    g=[(q[0]+q[1],i) for i,q in enumerate(qs) if q]
    if not g: continue
    i=max(g)[1]; r=bet(v[i],"yes",qs[i],t,"G")
    if not r: continue
    lastq=max(c[0] for c in v[i]["q"] if c[0]<=t)
    r.update(sp=int(min(b[1],4)),full=all(q is not None for q in qs),age=(t-lastq)/3600,summid=sum((q[0]+q[1])/2 for q in qs if q),sprd=qs[i][1]-qs[i][0],off=v[i]["lo"]<=b[0]<=v[i]["hi"]+.99,edge=v[i]["st"]!="between"); B.append(r)
print(n.most_common(12)); print(miss)
def show(name,X):
    s=stat(X,3000); print(f"{name:34s} n{s['n']} days {len({b['day'] for b in X})} {s['price']} won {s['won']} {s['cents']}c {s['ci']}")
C=[b for b in B if b["sp"]<=1]; F=[b for b in C if b["full"]]
show("calm all",C); show("calm full book",F); show("not full",[b for b in C if not b["full"]]) if any(not b["full"] for b in C) else None
print("ages",collections.Counter(round(b["age"]) for b in F))
for nm,f in (("fresh quote",lambda b:b["age"]<=0),("old quote",lambda b:b["age"]>0),("blend in bucket",lambda b:b["off"]),("blend elsewhere",lambda b:not b["off"]),("end bucket",lambda b:b["edge"]),("middle bucket",lambda b:not b["edge"]),("<50c",lambda b:b["price"]<.5),("50-65",lambda b:.5<=b["price"]<.65),(">65",lambda b:b["price"]>=.65)):
    X=[b for b in F if f(b)]; 
    if len(X)>5: show(nm,X)
for c in sorted({b["s"] for b in F}): 
    X=[b for b in F if b["s"]==c]; print(c,len(X),round(100*np.mean([b["pnl"] for b in X]),1),end="; ")
