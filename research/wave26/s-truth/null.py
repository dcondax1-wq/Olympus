"""Tests 3 + 4c read-out: where the real ATLAS sits among the no-pattern markets. -> null.json"""
import json, os
import numpy as np
import lib as L

TMP = os.environ["ATL_TMP"]
p1 = lambda real, x: round((1 + int((np.asarray(x) >= real - 1e-9).sum())) / (len(x) + 1), 4)
R = [json.loads(x) for x in open(os.path.join(TMP, "nopattern.jsonl"))]
real = next(r for r in R if r["seed"] == -1)["s"]
N = [r for r in R if r["seed"] >= 0]
out = {"rules_unchanged": {"markets": len(N), "redraws_mean": round(float(np.mean([r["tries"] for r in N])), 1)}}
for k in real:
    out["rules_unchanged"][k] = {}
    for p in real[k]:
        a = real[k][p]["C1"]
        x = [r["s"][k][p]["C1"].get("avg_r") or 0.0 for r in N]
        n = [r["s"][k][p]["C1"].get("net") or 0.0 for r in N]
        out["rules_unchanged"][k][p] = {"real_n": a["n"], "null_n_mean": round(float(np.mean([r["s"][k][p]["C1"].get("n") or 0 for r in N]))), "real_avg_r": a["avg_r"],
                                        "null_avg_r": round(float(np.mean(x)), 3), "null_95": round(float(np.percentile(x, 95)), 3), "p_avg_r": p1(a["avg_r"], x),
                                        "real_net": a["net"], "null_net_mean": round(float(np.mean(n))), "null_net_95": round(float(np.percentile(n, 95))), "p_net": p1(a["net"], n)}
Q = [json.loads(x) for x in open(os.path.join(TMP, "search_null.jsonl"))]
sr = next(r for r in Q if r["seed"] == -1)["s"]
M = [r for r in Q if r["seed"] >= 0]
live = real["BOOK"]
o = out["search"] = {"markets": len(M), "versions": {m: sr["screened"][m]["versions"] for m in L.MEM}}
for tag in ("screened", "no_screen"):
    o[tag] = {"found_all_three_pct": round(100 * float(np.mean([all(r["s"][tag][m]["pick"] for m in L.MEM) for r in M])), 1), "real_search": {m: [sr[tag][m]["t"], sr[tag][m]["pick"]] for m in L.MEM}}
    for m in (*L.MEM, "BOOK"):
        g = lambda s, p: ((s[tag][m]["s"] if m != "BOOK" else s[tag][m])[p].get("avg_r"))
        o[tag][m] = {}
        if m != "BOOK":
            t = [r["s"][tag][m]["t"] for r in M]
            o[tag][m]["Jan-Jun t"] = {"real_search": sr[tag][m]["t"], "null_mean": round(float(np.mean(t)), 2), "null_95": round(float(np.percentile(t, 95)), 2), "p": p1(sr[tag][m]["t"], t)}
        for p in ("2021-25", "2026 Jan-Jun", "2026 Jul-Dec", "UNSEEN"):
            x = [v if (v := g(r["s"], p)) is not None else 0.0 for r in M]
            a, b = g(sr, p), real[m][p]["C1"]["avg_r"]
            o[tag][m][p] = {"real_search_avg_r": a, "live_avg_r": b, "null_avg_r": round(float(np.mean(x)), 3), "null_95": round(float(np.percentile(x, 95)), 3), "p_real_search": p1(a, x), "p_live": p1(b, x)}
json.dump(out, open(os.path.join(L.HERE, "null.json"), "w"), indent=1)
for k in real:
    for p in real[k]:
        print(k, p, out["rules_unchanged"][k][p])
print(json.dumps(o))
