"""POST-HOC robustness of the one survivor (ODR gated by H5 = quiet overnight). Labelled post-hoc: nothing here changes the
pre-registered rule or the verdict; it shows how fragile it is. -> posthoc.json"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trend as T

days = T.load_days()
R = T.regimes(days)
odr = T.all_trades(days)["ODR"]
onr = np.array([R[x.date]["onr"] for x in days])
out = {}
# 1) cutoff sensitivity: overnight range / ADR below the trailing q-quantile (q = 0.5 pre-registered)
for q in (0.3, 0.4, 0.5, 0.6, 0.7):
    thr = {}
    for i, x in enumerate(days):
        w = onr[max(0, i - 252):i]; w = w[np.isfinite(w)]
        thr[x.date] = np.quantile(w, q) if len(w) >= 120 else np.nan
    G = [t for t in odr if np.isfinite(R[t["day"]]["onr"]) and R[t["day"]]["onr"] < thr[t["day"]]]
    o = T.oos(G); i24 = [t for t in G if t["m"] < T.OOS0]
    out[f"q{q}"] = {"oos": T.stats(o, 484 / 5, 23.4), "is2024": T.stats(i24, 52, 12)}
# 2) concentration (pre-registered q = 0.5)
G = [t for t in odr if R[t["day"]]["H5"] is True]
o = sorted(T.oos(G), key=lambda t: -t["usd"])
u = np.array([t["usd"] for t in o])
out["top3_share_of_net"] = round(float(u[:3].sum() / u.sum()), 2)
out["net_without_top3"] = round(float(u[3:].sum()))
out["pf_without_top3"] = round(float(u[3:][u[3:] > 0].sum() / -u[3:][u[3:] < 0].sum()), 2)
# 3) monthly OOS
mm = {}
for t in T.oos(G):
    mm.setdefault(t["m"], [0, 0.0]); mm[t["m"]][0] += 1; mm[t["m"]][1] += t["usd"]
out["monthly_oos"] = {k: [v[0], round(v[1])] for k, v in sorted(mm.items())}
out["months_positive"] = f"{sum(1 for v in mm.values() if v[1] > 0)}/{len(mm)}"
# 4) the opposite bucket (busy overnight) OOS
Gp = [t for t in odr if R[t["day"]]["H5"] is False]
out["opposite_bucket_oos"] = T.stats(T.oos(Gp), 484 / 5, 23.4)
# 5) long vs short
out["long_oos"] = T.stats([t for t in T.oos(G) if t["d"] > 0], 484 / 5, 23.4)
out["short_oos"] = T.stats([t for t in T.oos(G) if t["d"] < 0], 484 / 5, 23.4)
out["median_risk_pts"] = round(float(np.median([t["risk"] for t in T.oos(G)])), 1)
json.dump(out, open(os.path.join(T.HERE, "posthoc.json"), "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
