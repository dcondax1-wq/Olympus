"""s-fillcost part A: what ATLAS's live entries really cost, one signal = one event. -> measure.json (derived numbers only)
    python -X utf8 research/wave26/s-fillcost/measure.py      # seconds, no network"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "wave26", "s-entry"))
import entry as E  # noqa: E402

ROLL_T, ROLL_GAP, T = 1796965200, 276.75, 0.25           # TradingView's continuous price against the contract traded then (s-fills)
LANES = ("z50k", "atlas25f", "rapid25", "rapid2", "z25k2")   # the order the bot sends them (3 to 15 seconds after the open)


def live(P):
    """one row a signal: mean ticks worse than the backtest price, the first minute's move our way, London or NY, ticks by lane"""
    g = {}
    for r in json.load(open(os.path.join(ROOT, "tools/web_public/trading/trades.json"), encoding="utf-8"))["trades"]:
        if r.get("src") == "live" and r["bot"] == "ATLAS":
            t, d = int(r["t"]), 1 if r["side"] == "LONG" else -1
            i = P.at(t)
            assert P.t[i] == t
            o = P.o[i] - (ROLL_GAP if t < ROLL_T else 0)
            s = g.setdefault(t, {"day": r["day"], "x": d * (P.c[i] - P.o[i]) / T, "ny": bool(570 <= P.mod[i] < 960), "lane": {}})
            s["lane"][r["ak"]] = d * (r["e"] - o) / T - 1
    out = [g[t] for t in sorted(g)]
    for s in out:
        s["y"] = float(np.mean(list(s["lane"].values())))
    return out


def crowd(lab):
    """the first minute of every 2026 ATLAS signal: ticks our way, and NY or not"""
    P, x, ny = lab.P, [], []
    for s in lab.sig:
        i = P.at(s["entry_t"])
        if s["day"] >= "2026-01-01" and P.t[i] == s["entry_t"]:
            x.append(s["dir"] * (P.c[i] - P.o[i]) / T)
            ny.append(570 <= P.mod[i] < 960)
    return np.array(x), np.array(ny)


def fit(y, x, ny, X, NY):
    """drift-corrected mean at the average signal: one slope, read at the crowd's average first minute"""
    b = ((x - x.mean()) * (y - y.mean())).sum() / max(((x - x.mean()) ** 2).sum(), 1e-9)
    return y.mean() + b * (X.mean() - x.mean()), b


def weighted(y, ny, NY):
    w = NY.mean()
    return y.mean() if ny.all() or not ny.any() else w * y[ny].mean() + (1 - w) * y[~ny].mean()


def main():
    lab = E.Lab("NQ", "1m")
    S = live(lab.P)
    X, NY = crowd(lab)
    y, x, ny = (np.array([s[k] for s in S], float if k != "ny" else bool) for k in ("y", "x", "ny"))
    small = np.abs(y) <= 60
    rng = np.random.default_rng(26)
    res = {"prereg": "PREREG.md", "signals": len(S), "fills": sum(len(s["lane"]) for s in S), "ny_signals": int(ny.sum()), "crowd_signals": len(X), "crowd_ny_share": round(float(NY.mean()), 2),
           "crowd_first_minute_ticks": {"all": round(float(X.mean()), 1), "london": round(float(X[~NY].mean()), 1), "ny": round(float(X[NY].mean()), 1), "sd": round(float(X.std()), 1)},
           "live_first_minute_ticks": round(float(x.mean()), 1), "estimates": {}}
    EST = {"mean": lambda i, j: y[i].mean(), "median": lambda i, j: np.median(y[i]), "mean_time_weighted": lambda i, j: weighted(y[i], ny[i], NY[j]),
           "drift_corrected": lambda i, j: fit(y[i], x[i], ny[i], X[j], NY[j])[0]}
    for lbl, keep in (("all", np.ones(len(y), bool)), ("without_2_huge_minutes", ~(ny & (x < -100))), ("london_only", ~ny)):
        idx = np.flatnonzero(keep)
        r = res["estimates"][lbl] = {"signals": len(idx)}
        pop = np.flatnonzero(~NY) if lbl == "london_only" else np.arange(len(X))
        for k, f in EST.items():
            b = []
            for _ in range(4000):
                i = idx[rng.integers(0, len(idx), len(idx))]
                b.append(f(i, pop[rng.integers(0, len(pop), len(pop))]))
            r[k] = {"ticks": round(float(f(idx, pop)), 1), "lo": round(float(np.percentile(b, 5)), 1), "hi": round(float(np.percentile(b, 95)), 1)}
        a, sl = fit(y[idx], x[idx], ny[idx], X[pop], NY[pop])
        e = y[idx] - y[idx].mean() - sl * (x[idx] - x[idx].mean())
        r["slope"], r["noise_raw"], r["noise_after"] = round(float(sl), 2), round(float(y[idx].std(ddof=1)), 1), round(float(np.sqrt((e ** 2).sum() / (len(idx) - 2))), 1)
        r["signals_for_3_ticks"] = int(np.ceil((1.645 * r["noise_after"] / 3) ** 2))
    res["by_time"] = {n: {"signals": int(m.sum()), "mean": round(float(y[m].mean()), 1), "median": round(float(np.median(y[m])), 1)} for n, m in (("London and before 09:30", ~ny), ("New York", ny))}
    lane = {}
    for k in LANES:                                       # against the other accounts of the same signal, so the minute's luck drops out
        d = [s["lane"][k] - np.mean([v for q, v in s["lane"].items() if q != k]) for s in S if k in s["lane"] and len(s["lane"]) > 1]
        lane[k] = {"signals": len(d), "worse_than_the_others": round(float(np.mean(d)), 1), "times_worse": int(sum(v > 0 for v in d))}
    res["lane_order"] = lane
    before = [s["y"] for s in S if s["day"] < "2026-12-15"], [s["y"] for s in S if s["day"] >= "2026-12-15"]
    res["fast_send"] = {n: {"signals": len(v), "mean": round(float(np.mean(v)), 1), "median": round(float(np.median(v)), 1)} for n, v in zip(("before", "since_dec_15"), before)}
    # what one tick costs a month at $250 a trade
    L5, res["tick_usd_month"] = E.Lab("NQ", "5m"), {}
    PER = [("2021-25", "2021-10-18", "2025-12-31"), ("2026", "2026-01-01", "2026-12-22")]
    for n, a, z in PER:
        l = L5 if n == "2021-25" else lab
        m = {k: E.stats(E.book(l.trades("TODAY", k)), a, z)["month"] for k in (1, 5, 9)}
        res["tick_usd_month"][n] = round((m[1] - m[9]) / 8, 1)
    json.dump(res, open(os.path.join(HERE, "measure.json"), "w"), indent=1)
    print(json.dumps(res, indent=0))


if __name__ == "__main__":
    main()
