"""Verify lane: stress the BVC-proxy ATLAS F4 on history (per year, dead-band, leave-one-out, cost). Read-only on the repo."""
import json, sys
import numpy as np
D = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/night-research/verify-of-filter"
sys.path.insert(0, D)
import proxy_copy as P
T = P.load()
rows = []
for x in T:
    sp = P.span(x["day"])
    if sp is None:
        continue
    f = P.leg(x)
    if f is None:
        continue
    k = int(np.searchsorted(P.t, x["t"], side="right") - 1)
    last = k - 1 if P.t[k] + 300 > x["t"] else k
    lv = float(P.v[f["si"] + 1:last + 1].sum()) if last > f["si"] else 0.0
    rows.append({**x, **f, "sp": sp, "legvol": lv, "nb": last - f["si"], "yr": x["day"][:4]})
out = {}
def g(rs, fn, extra=0):
    s = [r for r in rs if fn(r)]
    return dict(n=len(s), saved_usd=round(-sum(r["usd"] - extra * 2 * 0.25 * (r["usd"] / r["r"] if abs(r["r"]) > 0.05 else 250 / r["risk_pts"]) / r["risk_pts"] * 0 - 0 for r in s)),
                saved_R=round(-sum(r["r"] for r in s), 2))
F4 = lambda r: r["leg"] * r["dir"] < 0
def saved(rs, fn, extra_ticks=0):
    s = [r for r in rs if fn(r)]
    # cost: extra ticks each side = 2*extra*0.25 pts per trade, in $ = pts * ($ per R / risk_pts); ATLAS $ per R ~ 250
    return dict(n=len(s), saved_usd=round(-sum(r["usd"] - 250 * 2 * extra_ticks * 0.25 / r["risk_pts"] for r in s)),
                skipped_R=[round(r["r"], 2) for r in s] if len(s) <= 6 else round(float(np.mean([r["r"] for r in s])), 3))
by = {}
for key in ["2026 H1", "2026 Jul-Nov"] + [str(y) for y in range(2021, 2026)]:
    rs = [r for r in rows if (r["sp"] == key if key.startswith("2026") else r["yr"] == key)]
    by[key] = dict(trades=len(rs), F4=saved(rs, F4), F4_cost_plus1=saved(rs, F4, 1), F4_cost_plus2=saved(rs, F4, 2),
                   deadband_1pct_vol=saved(rs, lambda r: r["leg"] * r["dir"] < -0.01 * r["legvol"]),
                   deadband_5pct_vol=saved(rs, lambda r: r["leg"] * r["dir"] < -0.05 * r["legvol"]),
                   incl_sweep_bar=saved(rs, lambda r: (r["leg"] + P.bvc[r["si"]]) * r["dir"] < 0),
                   empty_leg_share=round(float(np.mean([r["nb"] == 0 for r in rs])), 3) if rs else None)
out["by_span"] = by
h1 = [r for r in rows if r["sp"] == "2026 H1" and F4(r)]
out["H1_skips"] = [dict(day=r["day"], dir=r["dir"], r=round(r["r"], 3), usd=r["usd"], leg=round(r["leg"]), legvol=r["legvol"], share=round(r["leg"] / r["legvol"], 4) if r["legvol"] else None, nb=r["nb"]) for r in h1]
jn = [r for r in rows if r["sp"] == "2026 Jul-Nov" and F4(r)]
out["JulNov_skips"] = [dict(day=r["day"], dir=r["dir"], r=round(r["r"], 3), usd=r["usd"], share=round(r["leg"] / r["legvol"], 4) if r["legvol"] else None, nb=r["nb"]) for r in jn]
# H1: what if one skipped trade had been a +2R winner? (knife edge)
w = [r["usd"] for r in rows if r["sp"] == "2026 H1" and r["r"] > 1.5]
out["H1_median_winner_usd"] = float(np.median(w)) if w else None
json.dump(out, open(D + "/stress_proxy.json", "w"), indent=1)
print(json.dumps(out, indent=1))
