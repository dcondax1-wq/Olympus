"""Addendum A of PREREG.md: post-hoc controls on Q4 / R4, plus an independent look-ahead check. python -X utf8 research/flowbase/k-options/addendum_a.py"""
import json, os
import numpy as np, pandas as pd
import run as R
H = R.H
g = R.G("NQ"); gx = H.context_1d("GEX"); s = gx["price"]
g.reb = R.rebal_signal(s, g.days)
y = R.sess(g)
r1, r5 = s.pct_change() * 100, s.pct_change(5) * 100
X = pd.DataFrame({"x": g.reb, "r1": R.before(r1, g.days), "r5": R.before(r5, g.days)})
m, d = R.hac(y, X)
tr = H.simulate(R.r4(g), "NQ")
o = {"A1": {k: {"coef": round(float(m.params[k]), 4), "t": round(float(m.tvalues[k]), 2), "p": round(float(m.pvalues[k]), 4)} for k in X}, "n": len(d),
     "A2": {n: R.st(tr[tr.side == v]) for n, v in (("long", 1), ("short", -1))}}
# look-ahead check: truncate the inputs at a random day, the signal for that day must not change
rng = np.random.default_rng(1); bad = 0
gz, tc = R.tz(gx["gex"]), R.trend_change(g)
full, gfull = g.reb, R.before(gz, g.days)
for D in rng.choice(g.days[300:], 25, replace=False):
    D = pd.Timestamp(D); a = R.rebal_signal(s[s.index < D], pd.DatetimeIndex([D])).iloc[0]; b = R.before(R.tz(gx["gex"][gx.index < D]), pd.DatetimeIndex([D])).iloc[0]
    c = g.dclose[g.dclose.index < D]; sc = sum(np.sign(c - c.rolling(k).mean()) for k in (20, 50, 100, 200)) / 4
    t = R.before(sc.diff(), pd.DatetimeIndex([D])).iloc[0]
    bad += sum(not (np.isclose(p, q, equal_nan=True)) for p, q in ((a, full[D]), (b, gfull[D]), (t, tc[D])))
o["lookahead_mismatches_of_75"] = int(bad)
json.dump(o, open(os.path.join(R.HERE, "addendum_a.json"), "w"), indent=1, default=float); print(json.dumps(o, indent=0, default=float))
