"""Exploratory, after the pre-registered number: does the honest number hang on my own formula? Other block lengths, one block left out at a time, Jan-Jun 2026 put
back at a haircut, and the old trades charged today's cost in R (stops are wider today, so the same ticks eat less of a trade). True price level. -> formula.json"""
import json, math, os
import numpy as np, pandas as pd
import lib as L
from ranges import boot, daily, HALF, W, TMP

rng = np.random.default_rng(11)
B = L.book(json.load(open(os.path.join(TMP, "T_true.json"))), W)


def re_mean(X):
    m = np.array([x.mean() * 21 for x in X])
    s2 = np.array([boot(x, len(x), 5, rng, 3000).var() / len(x) ** 2 * 441 for x in X])
    w = 1 / s2
    mu0 = (w * m).sum() / w.sum()
    tau2 = max(0.0, ((w * (m - mu0) ** 2).sum() - (len(m) - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
    w = 1 / (s2 + tau2)
    mu, se = (w * m).sum() / w.sum(), 1 / math.sqrt(w.sum())
    return {"mean_mo": round(float(mu)), "long_run_5_95": [round(float(mu - 1.645 * se)), round(float(mu + 1.645 * se))], "tau": round(math.sqrt(tau2)), "blocks": len(m)}


def cuts(months):
    e = list(pd.date_range("2021-10-01", "2026-01-01", freq=f"{months}MS").strftime("%Y-%m-%d"))
    if e[-1] != "2026-01-01":
        e = e[:-1] + ["2026-01-01"] if months > 3 else e + ["2026-01-01"]
    last = lambda d: (pd.Timestamp(d) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    return [(max(a, L.SINCE), last(z)) for a, z in zip(e, e[1:])] + [("2026-07-01", "2026-10-16"), ("2026-10-17", L.END)]


out = {}
for c in ("C1", "CM"):
    o = out[c] = {}
    H = [(a, z) for n, a, z in HALF if n != "2026 Jan-Jun"]
    X = [daily(B, a, z, c) for a, z in H]
    o["as pre-registered"] = re_mean(X)
    for k, t in ((3, "quarters"), (12, "years")):
        o[f"blocks of {t}"] = re_mean([daily(B, a, z, c) for a, z in cuts(k)])
    loo = [re_mean(X[:i] + X[i + 1:])["mean_mo"] for i in range(len(X))]
    o["one block left out, lowest / highest"] = [min(loo), max(loo)]
    o["every day counts the same"] = round(float(np.concatenate(X).mean() * 21))
    j = daily(B, "2026-01-01", "2026-06-30", c)
    for h in (0.25, 0.5, 1.0):
        o[f"Jan-Jun 2026 put back at {round(100 * h)}%"] = re_mean(X + [j - j.mean() * (1 - h)])
    o["only days nobody searched (after Oct 16 2026)"] = {"mean_mo": round(float(X[-1].mean() * 21)), "p5_95": [round(float(q)) for q in np.percentile(boot(X[-1], len(X[-1]), 5, rng) / len(X[-1]) * 21, [5, 95])], "days": len(X[-1])}

# today's cost in R on the old trades
gross = lambda u: (u["pts"] + L.TICK * (1 + (u["ex"] != "TARGET"))) / u["risk"]
old, new = L.sel(B, "2021-10-18", "2025-12-31"), L.sel(B, "2026-07-01", L.END)
months = len([s for s in W.sessions if "2021-10-18" <= s <= "2025-12-31"]) / 21
usd_risk = float(np.mean([L.micros(u["risk"]) * u["risk"] * L.PV for u in new]))
t = out["old trades at today's stop size"] = {"trades_a_month": round(len(old) / months, 1), "gross_R": round(float(np.mean([gross(u) for u in old])), 3), "usd_risk_today": round(usd_risk),
     "median_stop_old_new": [round(float(np.median([u["risk"] for u in q])), 1) for q in (old, new)]}
g = np.array([gross(u) for u in old])
for c in ("C1", "CM"):
    k_old, k_new = (float(np.mean([gross(u) - L.rr(u, c) for u in q])) for q in (old, new))
    x = g - k_new
    i = rng.integers(0, len(x), (10000, len(x)))
    b = x[i].mean(1) * usd_risk * len(old) / months
    t[c] = {"cost_R_old": round(k_old, 3), "cost_R_today": round(k_new, 3), "usd_mo": round(float(x.mean() * usd_risk * len(old) / months)), "p5_95": [round(float(q)) for q in np.percentile(b, [5, 95])], "above0_pct": round(100 * float((b > 0).mean()))}
json.dump(out, open("formula.json", "w"), indent=1)
print(json.dumps(out, indent=1))
