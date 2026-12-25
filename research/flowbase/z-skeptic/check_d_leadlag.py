"""Own rebuild of d-leadlag-12 (big ES 5m bar 09:30-10:30, does NQ go on) and of the 5-minute catch-up.  python -X utf8 check_d_leadlag.py"""
import os, json, numpy as np, pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); D = os.path.join(R, "data")
rd = lambda f: pd.read_csv(os.path.join(D, f+".csv")).drop_duplicates("time").set_index("time").sort_index()
e, n = rd("ES_5m"), rd("NQ_5m"); x = e[["open", "close"]].join(n[["open", "close"]], how="inner", lsuffix="_e", rsuffix="_n")
t = pd.to_datetime(x.index, unit="s", utc=True).tz_convert("America/New_York"); x["m"] = t.hour*60+t.minute; x["day"] = t.strftime("%Y-%m-%d")
sw = {r["switch_t"] for f in ("ES_rolls", "NQ_rolls") for r in json.load(open(os.path.join(D, f+".json")))["rolls"]}
i = x.index.to_numpy(); ok = np.r_[False, np.diff(i) == 300] & ~np.isin(i, list(sw))
for k in "en": x["r"+k] = np.where(ok, np.log(x["close_"+k]/x["close_"+k].shift(1))*1e4, np.nan)
nx = np.r_[ok[1:], False]; x["pts"] = np.where(nx, (x.close_n-x.open_n).shift(-1), np.nan); x["bp"] = np.where(nx, x.rn.shift(-1), np.nan)
w = x[(x.m >= 570) & (x.m < 960)]; sd = {k: (w.pivot_table(index="day", columns="m", values="r"+k)**2).rolling(20, min_periods=15).mean().shift(1)**.5 for k in "en"}
def pick(k, mult, a, b):
    s = sd[k].stack().rename("sd"); q = w.join(s, on=["day", "m"]); return q[(q.m >= a) & (q.m < b) & (q["r"+k].abs() >= mult*q.sd) & q.pts.notna()]
rng = np.random.default_rng(3)
def show(name, q, k):
    v = np.sign(q["r"+k])*q.pts*2-2.9; d = v.groupby(q.day).sum(); c = v.groupby(q.day).size().reindex(d.index).to_numpy(); d = d.to_numpy(); j = rng.integers(0, len(d), (4000, len(d))); b = d[j].sum(1)/c[j].sum(1)
    mo = v.groupby(q.day.str[:7]).sum().sort_values(ascending=False); pos = v[v > 0].sum(); neg = -v[v < 0].sum()
    print(f"{name}: n {len(v)} days {len(d)} net ${v.mean():+.2f} [{np.percentile(b,2.5):+.1f} {np.percentile(b,97.5):+.1f}] median ${v.median():+.1f} PF {pos/neg:.2f} best month {mo.index[0]} ${mo.iloc[0]:.0f} of ${v.sum():.0f}; without it ${(v.sum()-mo.iloc[0])/max(1,(q.day.str[:7]!=mo.index[0]).sum()):+.2f}")
show("ES big 3 sd, first hour", pick("e", 3, 570, 630), "e")
for m in (2, 2.5, 3.5, 4): show(f"  neighbour {m} sd", pick("e", m, 570, 630), "e")
q = pick("e", 3, 570, 630); show("  only from the 09:30 bar", q[q.m == 570], "e"); show("  later bars", q[q.m > 570], "e")
q["opp"] = 1; both = q[q.rn.abs() >= 3*q.join(sd["n"].stack().rename("sn"), on=["day", "m"]).sn]; show("  NQ bar big too", both, "e"); show("  NQ bar not big", q.drop(both.index), "e")
