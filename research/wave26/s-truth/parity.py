"""Parity before anything else: the members here = the stored live-route trades, and the book = atlas-levels' published counts."""
import json, os, time
import lib as L

t0 = time.time()
G = L.Gen(L.tape(), one_min=True); t1 = time.time()
T = G.all(); t2 = time.time()
R = json.load(open(os.path.join(L.ROOT, "research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json")))
out = {}
for m in L.MEM:
    a = {t["entry_t"]: t for t in R[m] if L.SINCE <= t["day"] <= L.END}; b = {u["entry_t"]: u for u in T[m]}
    out[m] = {"stored": len(a), "here": len(b), "same": len(set(a) & set(b)), "pts_off": sum(abs(a[k]["pts"] - b[k]["pts"]) > 0.3 for k in set(a) & set(b))}
B = L.book(T, L.world())
out["book"] = {"n": len(B), "net_C1": round(sum(L.usd(u) for u in B)), "published_net_C1": 5078 + 4918 + 18330 + 9580}
print(json.dumps(out), "load %.0fs run %.0fs" % (t1 - t0, t2 - t1))
json.dump(out, open(os.path.join(L.HERE, "parity.json"), "w"), indent=1)
json.dump(T, open(os.path.join(os.environ["ATL_TMP"], "T.json"), "w"))
