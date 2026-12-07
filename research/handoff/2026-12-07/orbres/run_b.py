"""Part B: ATLAS member new angles (pre-registered in DESIGN.md). Live member trades = research/targets-owner-2026-12-01/
atlas_results.json ("EMA live" / "MD live" / "SR live", live sims, identity-checked). python3 run_b.py -> results_b.json"""
import json, math, os, sys
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import orblib as O

R = json.load(open(os.path.join(O.ROOT, "research", "targets-owner-2026-12-01", "atlas_results.json")))
D, E, ctx, days = O.load()
days = [d for d in days if d <= "2026-11-27"]
h1 = pd.read_csv(os.path.join(O.DATA, "NQ_1h.csv"))
h1t = h1["time"].to_numpy(np.int64)
h1c = h1["close"].to_numpy(float)
ema50 = pd.Series(h1c).ewm(span=50, adjust=False).mean().to_numpy()
n5 = pd.read_csv(os.path.join(O.DATA, "NQ_5m.csv"))
t5 = n5["time"].to_numpy(np.int64); o5, h5, l5, c5 = (n5[k].to_numpy(float) for k in ("open", "high", "low", "close"))
vix = pd.read_csv(os.path.join(O.DATA, "VIX_1d.csv")).set_index("date")["close"]
orw = {d: ctx[d]["or30w"] for d in sorted(ctx)}
odays = sorted(orw)
med20 = {}
for k, d in enumerate(odays):
    h = [orw[x] for x in odays[max(0, k - 20):k]]
    med20[d] = float(np.median(h)) if len(h) >= 20 else np.nan
MEM = {"EMA": 1, "MD": 0, "SR": 0}   # min qty (live: EMA at least 1 micro, others skip if 0)


def et(t):
    return pd.Timestamp(t, unit="s", tz="UTC").tz_convert("America/New_York")


def h1_state(t):
    j = int(np.searchsorted(h1t, t - 3600, side="right")) - 1   # last 1h bar with start + 3600 <= t
    if j < 3:
        return None
    return h1c[j], ema50[j], ema50[j - 3]


def f_B1(x):
    s = h1_state(x["entry_t"]); return s is not None and (s[0] - s[1]) * x["dir"] > 0


def f_B2(x):
    s = h1_state(x["entry_t"]); return s is not None and (s[0] - s[1]) * x["dir"] > 0 and (s[1] - s[2]) * x["dir"] > 0


def f_B4(x):
    e = et(x["entry_t"]); d = e.strftime("%Y-%m-%d")
    if e.hour * 60 + e.minute < 600 or d not in orw or np.isnan(med20.get(d, np.nan)):
        return True
    return not (orw[d] > 2 * med20[d])


def f_B5(x):
    d = et(x["entry_t"]).strftime("%Y-%m-%d")
    v = vix[vix.index < d]
    return len(v) > 0 and 15 <= float(v.iloc[-1]) <= 30


def usd_uniform(pts, risk, mn):
    q = int(min(40, math.floor(500 / (risk * 2))))
    q = max(mn, q)
    if q <= 0:
        return None
    return q * (pts * 2 - 2.90 - 2 * 0.25 * 2)


def B3(x, mn):
    """wait for the entry 5m bar to close beyond entry; enter next 5m open; same stop price and same live exit."""
    t0 = x["entry_t"] - x["entry_t"] % 300
    j = int(np.searchsorted(t5, t0))
    if j + 1 >= len(t5) or t5[j] != t0:
        return None
    if x["exit_t"] <= t0 + 300:
        return None                                        # live trade already over inside the entry bar
    d = x["dir"]
    if (c5[j] - x["entry"]) * d <= 0:
        return None
    if (l5[j] <= x["stop"] if d == 1 else h5[j] >= x["stop"]):
        return None
    ne = o5[j + 1]
    risk = (ne - x["stop"]) * d
    if risk <= 0.25:
        return None
    u = usd_uniform((x["exit"] - ne) * d, risk, mn)
    return None if u is None else {**x, "usd500": u}


chk = [d for d in days if "2021-10-01" <= d <= "2025-12-31" or "2026-07-01" <= d <= "2026-11-27"]


def perm_p(diff, n=10000, seed=7):
    diff = np.asarray(diff, float); diff = diff[np.abs(diff) > 0.5]
    if not len(diff):
        return 1.0
    rng = np.random.default_rng(seed); obs = diff.mean()
    sg = rng.choice([-1.0, 1.0], size=(n, len(diff)))
    return float(((sg * diff).mean(axis=1) >= obs).sum() + 1) / (n + 1)


def main():
    out = {"live": {}, "variants": {}, "p": {}, "pick": {}}
    for m, mn in MEM.items():
        T = [t for t in R["trades"][f"{m} live"] if t["usd500"] is not None]
        live = O.full_stats(T, days)
        Tu = [{**t, "usd500": usd_uniform(t["exit"] * t["dir"] - t["entry"] * t["dir"], t["risk"], mn)} for t in T]
        Tu = [t for t in Tu if t["usd500"] is not None]
        out["live"][m] = live
        out["live"][m + " (B3 cost basis)"] = O.full_stats(Tu, days)
        V = {"B1": [t for t in T if f_B1(t)], "B2": [t for t in T if f_B2(t)], "B4": [t for t in T if f_B4(t)],
             "B5": [t for t in T if f_B5(t)], "B3": [y for y in (B3(t, mn) for t in T) if y is not None]}
        for v, TV in V.items():
            st = O.full_stats(TV, days)
            base = Tu if v == "B3" else T
            st["vs_live_basis"] = "uniform cost basis" if v == "B3" else "live usd500"
            out["variants"][f"{m} {v}"] = st
            out["p"][f"{m} {v}"] = perm_p(O.daily(TV, chk) - O.daily(base, chk))
            print(f"{m} {v}: pick {st['pick']['tpw']}/wk PF {st['pick']['pf']} ${st['pick']['per_month']}/mo | "
                  f"Jul-Nov PF {st['julnov']['pf']} ${st['julnov']['per_month']}/mo | 21-25 PF {st['h2125']['pf']} ${st['h2125']['per_month']}/mo | p {out['p'][f'{m} {v}']:.3f}", flush=True)
        lb = live
        print(f"{m} live: pick {lb['pick']['tpw']}/wk PF {lb['pick']['pf']} ${lb['pick']['per_month']}/mo | Jul-Nov PF {lb['julnov']['pf']} ${lb['julnov']['per_month']}/mo | 21-25 PF {lb['h2125']['pf']} ${lb['h2125']['per_month']}/mo", flush=True)
        cands = []
        for v in V:
            ref = out["live"][m + (" (B3 cost basis)" if v == "B3" else "")]
            s = out["variants"][f"{m} {v}"]
            if s["pick"]["per_month"] > ref["pick"]["per_month"]:
                cands.append((s["pick"]["per_month"] - ref["pick"]["per_month"], v))
        if cands:
            v = max(cands)[1]
            ref = out["live"][m + (" (B3 cost basis)" if v == "B3" else "")]
            s = out["variants"][f"{m} {v}"]
            out["pick"][m] = {"variant": v, "beats_live_julnov": s["julnov"]["per_month"] > ref["julnov"]["per_month"],
                              "beats_live_2125": s["h2125"]["per_month"] > ref["h2125"]["per_month"]}
        else:
            out["pick"][m] = None
    # Holm over 15
    ps = sorted(out["p"].items(), key=lambda kv: kv[1])
    holm = {}
    mx = 0
    for i, (k, p) in enumerate(ps):
        mx = max(mx, min(1.0, p * (len(ps) - i))); holm[k] = round(mx, 4)
    out["holm"] = holm
    print("PICKS", out["pick"]); print("HOLM", holm)
    json.dump(out, open(os.path.join(O.HERE, "results_b.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
