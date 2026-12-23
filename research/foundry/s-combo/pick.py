"""s-combo rule M (PREREG a3f5f577): members from 2021-10..2025-12 equal-risk numbers ONLY. Prints the walk."""
from __future__ import annotations
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import universe as UV, members as MB
H = MB.H

A, Z = "2021-10-01", "2025-12-31"
BLOCKS = [("2021Q4-2022", "2021-10-01", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"),
          ("2024", "2024-01-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31")]


def days_index(start=A, end=Z):
    d = pd.to_datetime(H.day_table("NQ").index)
    d = pd.DatetimeIndex(d).tz_localize(None) if getattr(d, "tz", None) is not None else pd.DatetimeIndex(d)
    return d[(d >= pd.Timestamp(start)) & (d <= pd.Timestamp(end))]


def daily(t, start=A, end=Z):
    idx = days_index(start, end)
    return t.groupby(t["day"])["usd"].sum().reindex(idx, fill_value=0.0)


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else float("inf")


def stats_2125(t):
    w = t[(t["day"] >= A) & (t["day"] <= Z)]
    yrs = {n: float(w[(w["day"] >= a) & (w["day"] <= b)]["usd"].sum()) for n, a, b in BLOCKS}
    dl = daily(t)
    return {"trades": len(w), "net": float(w["usd"].sum()), "pf": pf(w["usd"]), "years": yrs,
            "sharpe": float(dl.mean() / dl.std(ddof=1) * np.sqrt(252)) if dl.std() > 0 else 0.0}


def pick(cap=0.30, maxn=8, pf_floor=1.05, verbose=False):
    U, _ = UV.universe()
    S = UV.screen(U)
    cand, log = [], []
    for u in S:
        t = MB.member(u["lane"], u["id"], "NQ")
        if t is None or len(t) == 0:
            log.append((u["id"], "no trades (dropped)")); continue
        s = stats_2125(t)
        ok1 = all(v > 0 for v in s["years"].values())
        ok2 = s["pf"] >= pf_floor
        s.update(lane=u["lane"], id=u["id"], name=u["name"], m1=ok1, m2=ok2, stored_trades=u["trades"])
        cand.append(s)
    passing = sorted([c for c in cand if c["m1"] and c["m2"]], key=lambda c: -c["sharpe"])
    members, D = [], {}
    for c in passing:
        d = daily(MB.member(c["lane"], c["id"], "NQ"))
        cors = {m["id"]: float(np.corrcoef(d, D[m["id"]])[0, 1]) for m in members}
        c["corr_in"] = cors
        if len(members) < maxn and all(v < cap for v in cors.values()):
            members.append(c); D[c["id"]] = d; c["taken"] = True
        else:
            c["taken"] = False
    if verbose:
        print(f"cap {cap}: {len(cand)} candidates, {len(passing)} pass M1+M2, members:", [m['id'] for m in members])
    return members, cand, passing


if __name__ == "__main__":
    mem, cand, passing = pick(verbose=True)
    for c in sorted(cand, key=lambda c: -c["sharpe"]):
        print(f"{c['id']:14s} tr {c['trades']:4d}/{c['stored_trades']:4d} net {c['net']:8.0f} pf {c['pf']:.2f} sh {c['sharpe']:.2f} "
              f"yrs {[round(v) for v in c['years'].values()]} M1 {c['m1']} M2 {c['m2']} "
              f"{'IN' if c.get('taken') else ('corr-out ' + str({k: round(v, 2) for k, v in c.get('corr_in', {}).items() if v >= 0.3}) if 'corr_in' in c else '')}")
    for cap in (0.20, 0.40):
        pick(cap=cap, verbose=True)
