import json, math, numpy as np, core as K, ideamill as IM
from statistics import NormalDist
N=NormalDist()
T0=[t for t in IM.load_trials() if t.get("proto")==IM.PROTO]; SC=[t for t in T0 if t["status"]=="scored"]
sr=np.array([t["disc"]["sr"] for t in SC]); mr=np.array([t["disc"]["mean_r"] for t in SC]); n=np.array([t["disc"]["n"] for t in SC]); p=np.array([t["disc"]["p"] for t in SC]); dsz=SC[0]["disc"]["days"]
NT=len(T0); g=0.5772156649
def sr0(NN,v): return math.sqrt(v)*((1-g)*N.inv_cdf(1-1/NN)+g*N.inv_cdf(1-1/(NN*math.e)))
print("days",dsz,"trials",NT,"scored",len(SC))
print("pool daily SR mean",sr.mean(),"sd",sr.std(),"-> luck-only sd 1/sqrt(T)",1/math.sqrt(dsz))
for lab,v in (("mill",sr.var()),("luck only 1/T",1/dsz)):
    s=sr0(NT,v); need=s+1.645/math.sqrt(dsz-1); print(lab,"sr0 annual",round(s*252**.5,2),"needed annual Sharpe for DSR .95",round(need*252**.5,2))
print("G1 needs z",N.inv_cdf(1-2.918e-6),"annual Sharpe",N.inv_cdf(1-2.918e-6)/math.sqrt(dsz)*252**.5)
print("best annual SR in pool",sr.max()*252**.5,"share mean>0",(mr>0).mean(),"mean R",mr.mean(),"median n",np.median(n))
print("raw p<.05",((p<.05)&(mr>0)).sum(),"of",len(p),"luck",.05*len(p))
import collections
c=collections.Counter((t["spec"]["trigger"],t["status"]) for t in T0); tr=sorted({k[0] for k in c})
print("too few share by trigger",{x:round(c[(x,"too_few")]/max(1,sum(c[(x,s)] for s in("too_few","scored","untestable"))),2) for x in tr})
