"""Addendum A: volatility-shock pause (VS1.3 / VS1.5) judged by the LIT rule. -> fix.json"""
from __future__ import annotations
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B
M, C = B.M, B.C
wr = {}
for day, s, e in M.days:
    mod = M.mod[s:e]; w = (mod >= 120) & (mod < 480)
    if w.sum() >= 60:
        wr[str(day)] = float(M.h[s:e][w].max() - M.l[s:e][w].min())
days = sorted(wr); vals = np.array([wr[d] for d in days])
ratio = {}
for i, d in enumerate(days):
    if i >= 120:
        ratio[d] = vals[i - 20:i].mean() / vals[i - 120:i].mean()

def stats(T, sp):
    a, z = B.SPANS[sp]; p = np.array([t["pnl"] for t in T if a <= t["day"] <= z])
    gl = -p[p < 0].sum(); eq = np.cumsum(p) if len(p) else np.zeros(1)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(p) else 0.0
    ss = [d for d in B.ALL if a <= d <= z]
    return {"n": len(p), "net": round(float(p.sum())), "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None,
            "per_month": round(float(p.sum()) / (len(ss) / 21)), "dd": round(dd), "tpw": round(len(p) / (len(ss) / 5), 2)}
OUT = {"ratio_share_days": {}}
live = B.live_trades()
OUT["LIVE"] = {sp: stats(live, sp) for sp in B.SPANS}
for k in (1.3, 1.5):
    sk = [[z["day"], int(z["i"]), int(z["dir"])] for z in C if ratio.get(z["day"], 0) >= k]
    T = B.live_trades({"skip_keys": sk})
    st = {sp: stats(T, sp) for sp in B.SPANS}
    ok = all(st[sp]["net"] >= OUT["LIVE"][sp]["net"] and (st[sp]["pf"] or 0) >= (OUT["LIVE"][sp]["pf"] or 0) for sp in ("H1", "H2")) \
        and any(st[sp]["net"] != OUT["LIVE"][sp]["net"] for sp in ("H1", "H2"))
    OUT[f"VS{k}"] = {**st, "PASS": bool(ok)}
    OUT["ratio_share_days"][f"VS{k}"] = {sp: round(100 * np.mean([ratio.get(d, 0) >= k for d in B.ALL if B.span_of(d) == sp]), 1) for sp in B.SPANS}
json.dump(OUT, open(os.path.join(B.HERE, "fix.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))
