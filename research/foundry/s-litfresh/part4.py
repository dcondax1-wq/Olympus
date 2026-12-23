"""Part 4: is FRESH inside LIT's normal bad-luck range? Stationary block bootstrap. -> part4.json"""
from __future__ import annotations
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B
from math import comb

T = B.live_trades()
day_pnl = collections.defaultdict(float)
for t in T:
    day_pnl[t["day"]] += t["pnl"]
def series(sps):
    return np.array([day_pnl.get(d, 0.0) for d in B.ALL if B.span_of(d) in sps])
fresh = series({"FRESH"}); nF = len(fresh); netF = float(fresh.sum())
trF = [t["pnl"] for t in T if B.span_of(t["day"]) == "FRESH"]; winF = sum(p > 0 for p in trF)
rng = np.random.default_rng(20261223)

def sbb(x, n, draws=20000, mean_block=10):
    """stationary block bootstrap sums of length-n windows"""
    L = len(x); out = np.empty(draws)
    p = 1.0 / mean_block
    for k in range(draws):
        idx = np.empty(n, int); i = rng.integers(L)
        for j in range(n):
            if j and rng.random() < p:
                i = rng.integers(L)
            idx[j] = i % L; i += 1
        out[k] = x[idx].sum()
    return out

OUT = {"fresh": {"sessions": nF, "net": round(netF), "trades": len(trF), "winners": int(winF)}}
for nm, sps in (("H1+H2", {"H1", "H2"}), ("REF 2021-25", {"REF"}), ("H1", {"H1"})):
    x = series(sps)
    s = sbb(x, nF)
    roll = np.convolve(x, np.ones(nF), "valid")
    tr = np.array([t["pnl"] for t in T if B.span_of(t["day"]) in sps])
    w = float((tr > 0).mean()); n = len(trF)
    p_bin = sum(comb(n, k) * w ** k * (1 - w) ** (n - k) for k in range(0, winF + 1))
    OUT[nm] = {"sessions": len(x), "mean_per_window": round(float(x.mean() * nF)),
               "p_net_le_fresh": round(float((s <= netF).mean()), 4), "p5_window": round(float(np.percentile(s, 5))),
               "p1_window": round(float(np.percentile(s, 1))),
               "worst_real_window": round(float(roll.min())), "share_real_windows_le_fresh": round(float((roll <= netF).mean()), 4),
               "trade_win_rate": round(100 * w, 1), "p_le_fresh_winners_in_14": round(p_bin, 4)}
json.dump(OUT, open(os.path.join(B.HERE, "part4.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))

# ---- R view (FRESH stops are wide -> fewer micros -> smaller $; R removes the sizing)
day_r = collections.defaultdict(float)
for t in T:
    day_r[t["day"]] += float(t.get("r") or 0.0)
def rseries(sps):
    return np.array([day_r.get(d, 0.0) for d in B.ALL if B.span_of(d) in sps])
fr = rseries({"FRESH"}); OUT["fresh"]["R"] = round(float(fr.sum()), 2)
for nm, sps in (("H1+H2", {"H1", "H2"}), ("REF 2021-25", {"REF"})):
    x = rseries(sps); s = sbb(x, nF)
    roll = np.convolve(x, np.ones(nF), "valid")
    OUT[nm]["R_mean_per_window"] = round(float(x.mean() * nF), 2)
    OUT[nm]["p_R_le_fresh"] = round(float((s <= fr.sum()).mean()), 4)
    OUT[nm]["share_real_windows_R_le_fresh"] = round(float((roll <= fr.sum()).mean()), 4)
# trade shape per period
shape = {}
for sp in ("H1", "H2", "FRESH", "REF"):
    tt = [t for t in T if B.span_of(t["day"]) == sp]
    tgtR = [abs(t["target_px"] - t["entry_px"]) / t["risk_pts"] for t in tt if t.get("risk_pts")]
    mfe = np.array([float(t.get("mfe") or 0) for t in tt])
    shape[sp] = {"n": len(tt), "target_R_med": round(float(np.median(tgtR)), 2), "mfe_ge1R": round(100 * float((mfe >= 1).mean()), 1),
                 "mfe_ge2R": round(100 * float((mfe >= 2).mean()), 1), "mean_R": round(float(np.mean([t.get("r") or 0 for t in tt])), 3),
                 "risk_pts_med": float(np.median([t["risk_pts"] for t in tt])), "qty_med": float(np.median([t["qty"] for t in tt])),
                 "loss_usd_med": round(float(np.median([t["pnl"] for t in tt if t["exit"] == "STOP"] or [0])))}
OUT["trade_shape"] = shape
json.dump(OUT, open(os.path.join(B.HERE, "part4.json"), "w"), indent=1)
print(json.dumps({k: OUT[k] for k in ("fresh", "trade_shape")}, indent=1))
print({k: {kk: v for kk, v in OUT[k].items() if "R" in kk} for k in ("H1+H2", "REF 2021-25")})
