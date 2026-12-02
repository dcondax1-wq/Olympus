"""Calibrate a pre-registered BLITZ graduation test (research only). Day-block resampling of the stored BLITZ trades (BLITZ trades
cluster on trend days), R per trade (sizing-free), looks after a fixed number of forward trades only.
    python -X utf8 research/blitzlab-2026-12-02/gate_design.py -> gate_design.json"""
import collections, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
st = J("research/runs/blitz_2026_backtest.json"); rf = J("research/strats_refresh/blitz.json")
BL = [dict(zip(st["trade_cols"], r)) for r in st["trades"]] + [dict(zip(rf["cols"], r)) for r in rf["trades"]]

def pool(a, b, shift=0.0):
    d = collections.defaultdict(list)
    for t in BL:
        if a <= t["day"] <= b: d[t["day"]].append(float(t["r"]) - shift)
    return [np.array(v) for v in d.values()]

y26 = pool("2026-01-01", "2026-11-26"); y2125 = pool("2021-11-01", "2025-12-31")
m2125 = float(np.mean(np.concatenate(y2125))); m26 = float(np.mean(np.concatenate(y26)))
POOLS = {"2026 edge": y26, "2021-25 edge": y2125, "no edge": pool("2021-11-01", "2025-12-31", m2125),
         "half the 2026 edge": pool("2026-01-01", "2026-11-26", m26 / 2)}

def stream(p, rng, n):
    out = []
    while sum(len(x) for x in out) < n:
        out.append(p[rng.integers(len(p))])
    return np.concatenate(out)[:n]

def pf(r):
    g, l = r[r > 0].sum(), -r[r < 0].sum()
    return g / l if l else 99.0

def maxdd(r):
    e = np.cumsum(r); return float(np.max(np.maximum.accumulate(np.r_[0, e])[1:] - e))

def design(looks, up, pfmin, fut, dd_r=12.0, sims=4000, seed=3):
    res = {}
    for nm, p in POOLS.items():
        rng = np.random.default_rng(seed); c = collections.Counter(); at = []
        for _ in range(sims):
            r = stream(p, rng, looks[-1]); s = "collecting"
            for k, n in enumerate(looks):
                x = r[:n]
                if maxdd(x) > dd_r: s = "shelved"; break
                if x.mean() >= up[k] and pf(x) >= pfmin[k]: s = "graduated"; at.append(n); break
                if x.mean() <= fut[k]: s = "shelved"; break
            c[s] += 1
        res[nm] = {k: round(100 * v / sims, 1) for k, v in c.items()}
        res[nm]["median_n"] = float(np.median(at)) if at else None
    return res

r_sd = float(np.std(np.concatenate(y26)))
OUT = {"r_mean_2026": round(m26, 3), "r_mean_2021_25": round(m2125, 3), "r_sd_2026": round(r_sd, 3), "designs": {}}
D = {
 "A: 3 looks 60/120/180, mean>=+0.12/+0.09/+0.07R, PF>=1.30/1.22/1.18, futility mean<=-0.10/-0.02/+0.07": ((60, 120, 180), (0.12, 0.09, 0.07), (1.30, 1.22, 1.18), (-0.10, -0.02, 0.07)),
 "B: 2 looks 80/160, mean>=+0.12/+0.08R, PF>=1.30/1.20, futility mean<=-0.05/+0.08": ((80, 160), (0.12, 0.08), (1.30, 1.20), (-0.05, 0.08)),
 "C: 1 look 150, mean>=+0.08R, PF>=1.20": ((150,), (0.08,), (1.20,), (0.08,)),
 "D: 3 looks 40/80/120, mean>=+0.20/+0.12/+0.09R, PF>=1.45/1.30/1.22, futility mean<=-0.15/-0.03/+0.09": ((40, 80, 120), (0.20, 0.12, 0.09), (1.45, 1.30, 1.22), (-0.15, -0.03, 0.09)),
}
for k, (lk, up, pfm, fu) in D.items():
    OUT["designs"][k] = design(lk, up, pfm, fu)
json.dump(OUT, open(os.path.join(HERE, "gate_design.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))
