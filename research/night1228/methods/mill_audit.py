"""Part A: what the nightly mill really does, and what a plain loosening would let in. -> mill_audit.json"""
import collections, json, os, numpy as np, core as K, ideamill as IM, grammar as G
T=[t for t in IM.load_trials() if t.get("proto")==IM.PROTO]; nid=len({I["id"] for I in G.ideas()}); by=collections.defaultdict(list)
for t in T: by[t["id"]].append(t)
rep={k:v for k,v in by.items() if len(v)>1}; ends=collections.Counter(t["data_end"] for t in T); days=collections.Counter(t["t"][:10] for t in T)
same=sum(1 for v in rep.values() if len({(x.get("disc") or {}).get("mean_r") for x in v})==1 and len({(x.get("disc") or {}).get("p") for x in v})==1)
print("ideas in the grammar",nid,"| trials",len(T),"| different ideas tried",len(by),"| ideas tried more than once",len(rep),"most",max(map(len,by.values())),"| repeats with exactly the same answer",same)
print("runs by data end",dict(ends)); print("by day",dict(days)); print("repeated ideas by family",collections.Counter("|".join(k.split("|")[:3]) for k in rep).most_common(5))
X={tf:G.context(tf) for tf in G.TFS}; seen=set(); U=[]
for t in T:
    if t["id"] not in seen: seen.add(t["id"]); U.append(t)
S=[t for t in U if t["status"]=="scored"]; out={}
def hold(d,r,XX): return [IM.span_stats(d,r,XX,s) for s in IM.HOLD.values()]
def ok3(H): return all(h["n"]>=10 and (h["mean_r"] or 0)>0 and (h["pf"] or 0)>=1.1 for h in H)
for lab,key in (("real","disc"),("sign flipped","placebo")):
    P=[t for t in S if t[key]["p"]<.05 and (t[key]["mean_r"] or 0)>0]; n3=n1=0; w=[]
    for t in P:
        XX=X[t["spec"]["tf"]]; d,r,g=G.run_idea(XX,t["spec"]); r=r if lab=="real" else IM.placebo_r(t["id"],r,g); H=hold(d,r,XX); m=XX["udays"][d]>="2025-01-01"
        if ok3(H): n3+=1; w.append(t["id"])
        n1+=bool(m.sum()>=30 and r[m].mean()>0)
    out[lab]=dict(p05=len(P),and_3_holdouts=n3,and_money_since_2025=n1,ids=w[:40]); print(lab,{k:v for k,v in out[lab].items() if k!="ids"},w[:12])
gr=[];
for t in S[::7]:
    XX=X[t["spec"]["tf"]]; d,r,g=G.run_idea(XX,t["spec"]); m=XX["udays"][d]<="2024-12-31"; gr.append((t["spec"]["tf"],t["spec"]["exit"],g[m].mean(),r[m].mean()))
for tf in G.TFS:
    q=np.array([(a,b) for x,_,a,b in gr if x==tf]); print(tf,"mean gross R",q[:,0].mean().round(3),"net R",q[:,1].mean().round(3),"cost R",(q[:,0]-q[:,1]).mean().round(3)); out[f"cost_{tf}"]=[float(q[:,0].mean()),float(q[:,1].mean())]
out.update(grammar=nid,trials=len(T),different=len(by),repeated=len(rep),same_answer=same,max_times=max(map(len,by.values())),runs=dict(ends)); json.dump(out,open(os.path.join(K.HERE,"mill_audit.json"),"w"),indent=1)
