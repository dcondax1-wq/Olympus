"""Error bar by day for the distance odds (table D), 2025-26 check. python -X utf8 boot.py"""
import numpy as np, odds as O
from bars import load
df=load("NQ","5m"); df=df[df.day>="2021-10-18"]; r=df[(df.mins>=570)&(df.mins<960)]; px=df[df.mins==515].set_index("day")["close"]
S=[(d,g.high.max(),g.low.min(),g.close.iloc[-1]) for d,g in r.groupby("day",sort=True) if len(g)==78]; T=O.table(); X=[]
for i in range(20,len(S)):
    d,h,l,_=S[i]
    if d in px.index:
        a=np.mean([s[1]-s[2] for s in S[i-20:i]])
        for lv in S[i-1][1:]: X.append((d,next(x["p"] for x in T["rows"] if x["lo"]<=abs(lv-px[d])/a<x["hi"]),float(l<=lv<=h)))
b=np.mean([x[2] for x in X if x[0]<"2025"]); D={}
for d,p,y in X:
    if d>="2025": D.setdefault(d,[]).append(((p-y)**2,(b-y)**2))
A=np.array([np.sum(v,0) for v in D.values()]); rng=np.random.default_rng(1); k=[1-A[j][:,0].sum()/A[j][:,1].sum() for j in rng.integers(0,len(A),(2000,len(A)))]
print("days",len(A),"skill",round(1-A[:,0].sum()/A[:,1].sum(),3),"95% by day",np.percentile(k,[2.5,97.5]).round(3))
