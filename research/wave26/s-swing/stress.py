"""python -X utf8 research/wave26/s-swing/stress.py -> stress.json (PREREG addendum C; seconds)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import *
d = frame("NASDAQCOM", "NASDAQXCMP"); k = d.index >= START
r, rf, ix, c = d.r.to_numpy()[k], d.rf.to_numpy()[k], d.index[k], d.c.to_numpy()
HV = {"1972-98": ix < "1999-01-01", "1999-26": ix >= "1999-01-01"}
S = lambda g, m: curve_stats(g[m], rf[m], ix[m]); H = {n: S(r, m) for n, m in HV.items()}; out = {}
for ru, size in (("T1", 1.0), ("L1", 2.0)):
    cells = []
    for n in range(100, 301, 10):
        s = np.where(c > np.nan_to_num(sma(c, n), nan=np.inf), size, 0.0)
        for lag in range(1, 6):
            g = growth(np.r_[np.zeros(1 + lag), s[:-(1 + lag)]][k], r, rf); q = {h: S(g, m) for h, m in HV.items()}
            cells.append([n, lag] + [round(q[h][z], 3) for h in HV for z in ("cagr", "dd", "sharpe")])
    a = np.array(cells); h1, h2 = H["1972-98"], H["1999-26"]
    m1, m2 = a[:, 2] > h1["cagr"], a[:, 5] > h2["cagr"]
    out[ru] = {"cells": len(a), "more_money": [round(float(x.mean()), 2) for x in (m1, m2, m1 & m2)], "drop_third_smaller": [round(float(x.mean()), 2) for x in (a[:, 3] >= h1["dd"] * 2 / 3, a[:, 6] >= h2["dd"] * 2 / 3)],
               "better_sharpe": [round(float(x.mean()), 2) for x in (a[:, 4] > h1["sharpe"], a[:, 7] > h2["sharpe"])], "cagr_range": [[float(a[:, i].min()), float(np.median(a[:, i])), float(a[:, i].max())] for i in (2, 5)], "dd_range": [[float(a[:, i].min()), float(np.median(a[:, i])), float(a[:, i].max())] for i in (3, 6)], "grid": cells}
rk, rb = month_marks(d.index); rows = []
for q in range(-1, 19):
    at = np.flatnonzero(rb == 0) if q < 0 else np.flatnonzero(rk == q)
    ok = np.full(len(c), np.nan); ok[at] = c[at] > np.nan_to_num(sma(c[at], 10), nan=np.inf)
    s = pd.Series(ok).ffill().fillna(0).to_numpy(); g = growth(np.r_[0, 0, s[:-2]][k], r, rf); z = curve_stats(g, rf, ix)
    rows.append([("last" if q < 0 else q + 1), round(z["cagr"], 4), round(z["dd"], 3)])
out["check_day"] = {"rows": rows, "cagr": [min(x[1] for x in rows), max(x[1] for x in rows)], "beat_hold": sum(x[1] > curve_stats(r, rf, ix)["cagr"] for x in rows), "dd": [min(x[2] for x in rows), max(x[2] for x in rows)]}
out["start_year"] = {}
for ru in ("T1", "T2", "L1", "M5"):
    g = growth(weights(ru, 0, d)[k], r, rf); v = {y: float(np.log1p(g[ix.year >= y]).sum() - np.log1p(r[ix.year >= y]).sum()) for y in range(1972, 2017)}
    out["start_year"][ru] = {"ahead": sum(x > 0 for x in v.values()), "of": len(v), "ahead_1990_on": sum(x > 0 for y, x in v.items() if y >= 1990), "of_1990_on": 27}
R = json.load(open(os.path.join(HERE, "results.json")))
out["markets"] = {m: {"hold": R["hold"][m]["all"], **{ru: R["rules"][ru][0][m] if m != "NIK" else R["rules"][ru][0][m]["all"] for ru in ("T1", "T2", "L1")}} for m in ("NIK", "NDX", "SPX")}
nd = frame("NASDAQ100", "NASDAQXNDX"); p2, _ = futures("NQ", nd); l2, w2 = futures("NQ", nd, "L1", 0)
out["nq_two"] = {"hold_2": fut_stats(p2 * 2), "L1": fut_stats(l2, w2)}
w = weights("L1", 0, d)[k]; g = growth(w, r, rf) - (w > 0) * .01 / 252
out["L1_fund_fee"] = {h: {a: round(b, 4) for a, b in S(g, m).items()} for h, m in {**HV, "all": np.ones(len(r), bool)}.items()}
json.dump(out, open(os.path.join(HERE, "stress.json"), "w"), indent=1)
for a, b in out.items(): print("##", a, {x: y for x, y in b.items() if x != "grid"})
