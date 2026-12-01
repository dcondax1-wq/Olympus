"""DESIGN.md addendum P-F4: ATLAS reversal-leg delta skip on the BVC-5m proxy, 2026 H1 / Jul-Nov / 2021-25. Paper only."""
import json
import os
import sys
from math import erf, sqrt

import numpy as np
import pandas as pd

S = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad"
REPO = S + "/research-night"
OUT = S + "/night-research/verify-of-filter"
sys.path.insert(0, REPO)
from engine.analytics import PLANS, simulate_eval  # noqa: E402

TICK = 0.25
J = lambda p: json.load(open(os.path.join(REPO, p)))
B = pd.read_csv(os.path.join(REPO, "data", "NQ_5m.csv"))
t, o, h, l, c, v = (B[k].to_numpy() for k in ("time", "open", "high", "low", "close", "volume"))
dc = c - o
sd = pd.Series(dc).rolling(100, min_periods=50).std().to_numpy()
z = np.nan_to_num(dc / sd)
bvc = v * (2 * (0.5 * (1 + np.vectorize(erf)(z / sqrt(2)))) - 1)

et = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York")
wd = np.array([x.weekday() for x in et])
mins = np.array([x.hour * 60 + x.minute for x in et])
rth = (mins >= 570) & (mins < 960) & (wd < 5)
SESS = sorted(set(str(x.date()) for x, r in zip(et, rth) if r))


def load():
    T = []
    a = J("research/anatomy/trades_atlas.json")
    cc = a["cols"]
    for r in a["rows"]:
        x = dict(zip(cc, r))
        T.append(dict(day=x["day"], t=int(x["entry_t"]), dir=int(x["dir"]), usd=float(x["usd"]), r=float(x["r"]),
                      risk_pts=float(x["risk_pts"]), stop=None))
    for x in J("research/strats_refresh/atlas.json")["trades"]:
        T.append(dict(day=x["day"], t=int(x["entry_t"]), dir=int(x["dir"]), usd=float(x["usd"]), r=float(x["r"]),
                      risk_pts=abs(x["entry"] - x["stop"]), stop=float(x["stop"])))
    seen, out = set(), []
    for x in sorted(T, key=lambda q: q["t"]):
        k = (x["t"], x["dir"])
        if k not in seen:
            seen.add(k)
            out.append(x)
    return out


def leg(x):
    e, d = x["t"], x["dir"]
    k = int(np.searchsorted(t, e, side="right") - 1)       # bar containing / at entry
    last = k - 1 if t[k] + 300 > e else k                 # last completed bar
    while last >= 0 and t[last] + 300 > e:
        last -= 1
    lo = int(np.searchsorted(t, e - 6 * 3600))
    if last - lo < 13:
        return None
    ent = o[k] if t[k] == e else c[last]
    stop = x["stop"] if x["stop"] is not None else ent - d * x["risk_pts"]
    ext = stop + d * TICK
    rng = np.arange(lo, last + 1)
    m = rng[(l[rng] <= ext + 2 * TICK)] if d == 1 else rng[(h[rng] >= ext - 2 * TICK)]
    if len(m):
        si, matched = int(m[-1]), True
    else:
        w = rng[-36:]
        si, matched = int(w[np.argmin(l[w])] if d == 1 else w[np.argmax(h[w])]), False
    s = float(bvc[si + 1:last + 1].sum()) if last > si else 0.0
    return dict(leg=s, matched=matched, si=si)


def span(day):
    if "2021-01-01" <= day <= "2025-12-31":
        return "2021-25"
    if "2026-01-01" <= day <= "2026-06-30":
        return "2026 H1"
    if "2026-07-01" <= day <= "2026-11-30":
        return "2026 Jul-Nov"
    return None


def stats(TT, keep, sp):
    ss = [d for d in SESS if span(d) == sp]
    p = np.array([x["usd"] for x, k in zip(TT, keep) if k and span(x["day"]) == sp] or [0.0])
    n = int(sum(1 for x, k in zip(TT, keep) if k and span(x["day"]) == sp))
    gl = -p[p < 0].sum()
    eq = np.cumsum(p)
    dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
    # eval: Builder 50K, ATLAS alone at the stored $250 book x2 (= $500 a trade), start every 3rd session, 60-session horizon
    byd = {}
    for x, k in zip(TT, keep):
        if k and span(x["day"]) == sp:
            byd[x["day"]] = byd.get(x["day"], 0.0) + 2 * x["usd"]
    dp = [byd.get(d, 0.0) for d in ss]
    P = F = 0
    dd_days = []
    for i in range(0, max(len(dp) - 20, 1), 3):
        r = simulate_eval(dp[i:i + 60], PLANS["builder_50k"])
        P += r["result"] == "PASS"
        F += r["result"] == "FAIL"
        if r["result"] == "PASS":
            dd_days.append(r["days"])
    tot = max(1, len(range(0, max(len(dp) - 20, 1), 3)))
    return dict(n=n, tpw=round(n / (len(ss) / 5), 2), pf=round(float(p[p > 0].sum() / gl), 2) if gl else None, net=round(float(p.sum())),
                per_month=round(float(p.sum()) / (len(ss) / 21)), dd=round(dd), eval_pass=round(100 * P / tot, 1),
                eval_fail=round(100 * F / tot, 1), eval_med_days=float(np.median(dd_days)) if dd_days else None)


def main():
    T = load()
    rows = []
    for x in T:
        if span(x["day"]) is None:
            continue
        f = leg(x)
        if f is None:
            continue
        rows.append({**x, **f, "skip": f["leg"] * x["dir"] < 0})
    out = {"n_trades": len(rows), "matched_share": round(float(np.mean([r["matched"] for r in rows])), 3)}
    # validity vs real ticks
    real = json.load(open(f"{OUT}/results.json"))["trades"]
    rmap = {(q["t"], q["dir"]): q["of"]["leg_delta"] * q["dir"] < 0 for q in real if q["s"] == "ATLAS"}
    agree = [(r["skip"], rmap[(r["t"], r["dir"])]) for r in rows if (r["t"], r["dir"]) in rmap]
    out["validity_vs_real_F4"] = dict(n=len(agree), same=sum(a == b for a, b in agree),
                                      proxy_skips=sum(a for a, _ in agree), real_skips=sum(b for _, b in agree),
                                      both_skip=sum(a and b for a, b in agree))
    rng = np.random.default_rng(7)
    res = {}
    for sp in ("2026 H1", "2026 Jul-Nov", "2021-25"):
        R = [r for r in rows if span(r["day"]) == sp]
        base = stats(R, [True] * len(R), sp)
        filt = stats(R, [not r["skip"] for r in R], sp)
        usd = np.array([r["usd"] for r in R])
        sk = np.array([r["skip"] for r in R])
        obs = -usd[sk].sum()
        draws = np.array([-usd[rng.permutation(sk)].sum() for _ in range(20000)])
        p = float(((draws >= obs - 1e-9).sum() + 1) / (len(draws) + 1))
        res[sp] = dict(baseline=base, P_F4=filt, d_net=filt["net"] - base["net"], d_per_month=filt["per_month"] - base["per_month"],
                       skipped=int(sk.sum()), skipped_meanR=round(float(np.mean([r["r"] for r in R if r["skip"]])), 3) if sk.any() else None,
                       kept_meanR=round(float(np.mean([r["r"] for r in R if not r["skip"]])), 3), placebo_p=round(p, 4))
    out["results"] = res
    out["PASS"] = bool(all(res[s]["d_net"] > 0 for s in res) and res["2026 H1"]["placebo_p"] < 0.10
                       and all(res[s]["P_F4"]["tpw"] >= 2 for s in res))
    json.dump(out, open(f"{OUT}/proxy_f4.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
