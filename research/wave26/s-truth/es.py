"""Test 10: the same rules on ES (the stored port, k 0.28): random side and random day, C1 costs, $ per micro ES = $5 a point. -> es.json"""
import json, os
import numpy as np, pandas as pd
import lib as L
import research_search as RSX
from tools import retail_standalone as RS
from tools import atlas_es as AE

df = pd.read_csv(os.path.join(L.ROOT, "data", "ES_5m.csv"))[["time", "open", "high", "low", "close", "volume"]]
RS.load_frame(df)
d = RS.D
tp = RSX.Tape(type("G", (), {"d": d})())
h, l, c = d["h"], d["l"], d["c"]
pc = np.r_[c[0], c[:-1]]
atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
pos = {int(t): i for i, t in enumerate(d["t"])}
by = {}
for i in range(d["n"]):
    by.setdefault(int(d["mod"][i]), {})[int(d["sid"][i])] = i
T = json.load(open(os.path.join(L.ROOT, "research/foundry/s-live-cg1/runs/atlas_ES_1.0.json")))
R = lambda p, rk: (p * 5 - 1.9) / (rk * 5)
rng = np.random.default_rng(10)
out, allr = {}, []


def go(m, k, dr, rk, tg):
    e = d["o"][k] * dr + L.TICK
    w = tp.go(k, dr, e, e - rk, rk, e + tg, *((1.0, AE.BEO_ES, False) if m == "EMA" else (None, 0.0, True)))
    return None if w is None else R(w[0], rk)


for m in L.MEM:
    rows = []
    for t in T[m]:
        k = pos.get(t["entry_t"])
        if k is None or t["target"] is None:
            continue
        rk, tg = t["risk_pts"], abs(t["target"] - t["entry"])
        a, b = go(m, k, t["dir"], rk, tg), go(m, k, -t["dir"], rk, tg)
        rd = []
        for s in range(int(d["sid"][k]) - 30, int(d["sid"][k]) + 31):
            j = by[int(d["mod"][k])].get(s)
            if j and s != d["sid"][k] and not (m == "EMA" and d["dow"][j] == 0):
                f = atr[j - 1] / atr[k - 1]
                x = go(m, j, t["dir"], rk * f, tg * f)
                if x is not None:
                    rd.append(x)
        if a is not None and b is not None and rd:
            rows.append((t["day"], a, b, rd, R(t["pts"], rk)))
    allr += rows
    out[m] = rows
out["ALL THREE"] = allr
res = {}
for m, rows in out.items():
    res[m] = {}
    for p, (a, z) in {"all (2025-04 on)": ("2025-01-01", L.END), "2025 Apr-Dec": ("2025-01-01", "2025-12-31"), "2026": ("2026-01-01", L.END), "2026 Jul-Dec": ("2026-07-01", L.END)}.items():
        q = [r for r in rows if a <= r[0] <= z]
        x, y = np.array([r[1] for r in q]), np.array([r[2] for r in q])
        side = np.where(rng.integers(0, 2, (1000, len(q))) == 1, x, y).sum(1)
        day = np.array([np.array(r[3])[rng.integers(0, len(r[3]), 1000)] for r in q]).sum(0)
        res[m][p] = {"n": len(q), "stored_R": round(float(sum(r[4] for r in q)), 1), "real_R": round(float(x.sum()), 1), "other_side_R": round(float(y.sum()), 1),
                     "p_side": round((1 + int((side >= x.sum()).sum())) / 1001, 3), "p_day": round((1 + int((day >= x.sum()).sum())) / 1001, 3)}
        print(m, p, res[m][p])
json.dump(res, open(os.path.join(L.HERE, "es.json"), "w"), indent=1)
