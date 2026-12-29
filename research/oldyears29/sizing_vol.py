"""SIZE.md, addendum: size follows how wild the market is. python -X utf8 sizing_vol.py OUT_FOLDER   (after sizing.py new)"""
import os, sys
FIVE_ONLY = "five" in sys.argv; sys.argv = [sys.argv[0], sys.argv[1], "lib"]; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sizing import *
s = open(F29, encoding="utf8").read(); a = s.index("    src = open(os.path.join(HERE"); b = s.index("    T1 = []"); V = dict(G); exec(compile("\n".join(l[4:] for l in s[a:b].splitlines()), "fleet29 set-up", "exec"), V); m, W = V["m"], V["W"]
import datetime as dt, pandas as pd
x = pd.read_csv(os.path.join(HERE, "..", "..", "data", "NQ_5m.csv")); e = pd.to_datetime(x.time, unit="s", utc=True).dt.tz_convert("America/New_York"); q = (e.dt.hour * 60 + e.dt.minute).between(570, 959); g = x[q].groupby(e[q].dt.strftime("%Y-%m-%d")); rg = (g.high.max() - g.low.min()); avg = rg.rolling(20).mean().shift(1)
from acct import dn
A = {dn(d): v for d, v in avg.items()}; Q = pickle.load(open(os.path.join(P, "days_new.pkl"), "rb"))
O = pickle.load(open(os.path.join(P, "days_old.pkl"), "rb")); FIVE = ["Builder 50K", "Builder 25K", "Builder 25K", "Rapid 25K", "Rapid 25K"]


def ranges(pool): z = W["POOL"][pool]; ks = [int(d) for d in m.day[m.rt] if max(z[0], dn("2021-12-01")) <= d <= z[1]]; r = np.array([A.get(d, np.nan) for d in ks]); return np.where(np.isnan(r), np.nanmean(r), r)


if FIVE_ONLY:
    for k in "BC":
        for pool in ("2016-21", "2021-25", "2025-26"):
            X, Z = O[k] if pool == "2016-21" else Q[k, pool]; r = np.full(len(X), 266.) if pool == "2016-21" else ranges(pool); ix = paths(len(X), N, H, 29); o = {}
            for en, v in EDGE.items():
                one = {}
                for pl in sorted(set(FIVE)): n = np.maximum(1, np.floor((3 if "50K" in pl else 1.5) * 266 / r + .5))[:, None]; E, F = keep(X, v), keep(Z if pl.startswith("Rapid") else X, v); E[:, :2] *= n; F[:, :2] *= n; one[pl] = sim(E, F, ix, PLANS[pl], 1, 1)
                o[en] = {**{pl: round((w[0].sum(1).mean() - w[1].mean()) / 12) for pl, w in one.items()}, "FIVE": show(sum(one[p][0].sum(1) for p in FIVE), sum(one[p][1] for p in FIVE)), "50K": show(one["Builder 50K"][0].sum(1), *one["Builder 50K"][1:])}
            print(k, pool, {en: {**{j: w[j] for j in w if j not in ("FIVE", "50K")}, "five": [w["FIVE"][j] for j in ("month", "middle", "losing", "best10", "fees")], "50K": [w["50K"][j] for j in ("passed", "paid", "paid_year")]} for en, w in o.items()}, flush=True)
    sys.exit()
for k in "BC":
    for pool in ("2021-25", "2025-26"):
        z = W["POOL"][pool]; ks = [int(d) for d in m.day[m.rt] if max(z[0], dn("2021-12-01")) <= d <= z[1]]; X = Q[k, pool][0]; assert len(ks) == len(X); r = np.array([A.get(d, np.nan) for d in ks]); r = np.where(np.isnan(r), np.nanmean(r), r); ix = paths(len(X), N, H, 29)
        for f in (1, 2, 3, 4):
            n = np.maximum(1, np.round(f * 266 / r)); o = {}
            for en, v in EDGE.items(): Y = keep(X, v); Y[:, :2] *= n[:, None]; o[en] = show(*[w if i else w.sum(1) for i, w in enumerate(sim(Y, Y, ix, PLANS["Builder 50K"], 1, 1))])
            print(k, pool, f"k={f} micros {n.min():.0f}-{n.max():.0f}, average {n.mean():.1f} | average range {r.mean():.0f} | full", {j: o["full"][j] for j in ("month", "middle", "passed", "paid", "paid_year", "losing")}, "| half", o["half"]["month"], "| none", o["none"]["month"], flush=True)
