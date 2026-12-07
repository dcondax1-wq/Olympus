"""OF2 candidates (quant/of2 2026-12-07): three order-flow rules from the 53-day battery (quant/of2/REPORT.md), FROZEN here for the
PC's full-year nightly test, in the engine/of_drivestack.py shape. READ-ONLY + PAPER: never trades, sizes, arms or routes.

All three need only the 5m bars of engine/ofsum (o h l c vol buy sell b20), not the footprint, so a year loads fast.
Common mechanics (all candidates): weekday RTH 09:30-15:55 ET; signal on a bar close 09:35-14:55, entry at the NEXT bar's open,
1 micro (MNQ $2/pt), cost $2.90 a trade; stop 1 tick beyond the named structure; ONE target 2R; else out at the 15:55 close;
a bar touching both = stop; first signal of the day only; skip when risk is outside 3..CAP points.
Levels: PDH/PDL = prior RTH session high/low; ONH/ONL = high/low of the 15.5 h before 09:30.

  LF  "large-lot fade" (battery S6b): a bar whose b20 (signed volume of single trades >= 20 lots) is >= B20_TH contracts in
      size -> trade AGAINST its sign; stop 1 tick beyond that bar's extreme. CAP 200.
  DF  "delta flip after a sweep" (battery S4a): a bar m first trades through PDH/ONH (PDL/ONL) of the session; within the next 3
      bars a bar closes back inside the level with its delta (buy - sell) against the sweep -> fade; stop 1 tick beyond the
      highest high (lowest low) from m to the flip bar. CAP 80.
  HC  "first-hour CVD agrees" (battery S5a): price change 09:30 open -> 10:25 close and the CVD of the 12 bars 09:30-10:25 have
      the same sign -> enter 10:30 open with them; stop 1 tick beyond the 09:30-10:25 range. CAP 200.
      Twin HP = the same trade on every day, price sign only (no order flow): on the 53 days HP beat HC (+$3,142 vs +$2,098).

Verdict (fixed before the year): sessions outside SAMPLE only. weak while < MIN_OOS trades; PASS when PF >= 1.3, net > 0, every
2026 half with >= 5 trades net >= 0, and (HC only) mean R beats its twin HP; else FAIL.
53-day in-sample numbers (per micro, costs in, this file): LF 21 tr PF 1.50 +$455 (mean R -0.09: wins came from wide stops); DF 11 tr PF 2.08 +$681; HC 16 tr PF 2.93 +$2,098.
"""
from __future__ import annotations

import os

TICK, PV = 0.25, 2.0
COST = 1.90 + 2 * TICK * PV
B20_TH = 200                       # 98th pct of |b20| on the 53 days' RTH bars was 202; frozen as a round 200
CAPS = {"LF": 200.0, "DF": 80.0, "HC": 200.0, "HP": 200.0}
SAMPLE = ("2026-09-27", "2026-11-26")
MIN_OOS = 30
V = 1


def load_bars(days_dir: str):
    import numpy as np
    import pandas as pd
    out = []
    for d in sorted(os.listdir(days_dir)):
        p = os.path.join(days_dir, d, "of", "NQ_bars5m.csv.gz")
        if len(d) == 10 and os.path.exists(p):
            try:
                out.append(pd.read_csv(p, usecols=["t", "o", "h", "l", "c", "vol", "buy", "sell", "b20"]))
            except Exception:  # noqa: BLE001
                pass
    if not out:
        return None
    B = pd.concat(out, ignore_index=True).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
    B["delta"] = B.buy - B.sell
    return B


def sessions(B) -> list:
    S, prev = [], None
    for d, g in B[(B.wd < 5) & (B.hm >= 930) & (B.hm <= 1555)].groupby("date"):
        if len(g) < 40:
            continue
        t0 = int(g.t.values[0])
        on = B[(B.t < t0) & (B.t >= t0 - int(15.5 * 3600))]
        s = {k: g[k].values.astype(float) for k in ("o", "h", "l", "c", "vol", "delta", "b20")}
        s.update(date=d, hm=g.hm.values.astype(int), rh=float(g.h.max()), rl=float(g.l.min()),
                 lv={"onh": float(on.h.max()) if len(on) else None, "onl": float(on.l.min()) if len(on) else None,
                     "pdh": prev["rh"] if prev else None, "pdl": prev["rl"] if prev else None})
        S.append(s)
        prev = s
    return S


def trade(s, j, d, stop, cap, name):
    if j >= len(s["o"]):
        return None
    e = s["o"][j]
    risk = (e - stop) * d
    if not (3 <= risk <= cap):
        return None
    tgt, px, how = e + d * 2 * risk, s["c"][-1], "close"
    for i in range(j, len(s["o"])):
        if (s["l"][i] <= stop) if d > 0 else (s["h"][i] >= stop):
            px, how = stop, "stop"
            break
        if (s["h"][i] >= tgt) if d > 0 else (s["l"][i] <= tgt):
            px, how = tgt, "target"
            break
    usd = (px - e) * d * PV - COST
    return dict(c=name, date=s["date"], dir=d, entry=e, stop=stop, risk_pts=risk, exit=how, usd=usd, R=usd / (risk * PV))


def signal(name: str, s: dict):
    """The day's trade for candidate name, or None."""
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    cap = CAPS[name]
    if name in ("HC", "HP"):
        if len(o) <= 12 or hm[11] != 1025:
            return None
        px, cv = c[11] - o[0], D[:12].sum()
        if px == 0 or (name == "HC" and not (cv != 0 and (cv > 0) == (px > 0))):
            return None
        d = 1 if px > 0 else -1
        return trade(s, 12, d, (l[:12].min() - TICK) if d > 0 else (h[:12].max() + TICK), cap, name)
    for j in range(1, len(o) - 1):
        if not (935 <= hm[j] <= 1455):
            continue
        if name == "LF":
            if abs(s["b20"][j]) >= B20_TH:
                d = -1 if s["b20"][j] > 0 else 1
                return trade(s, j + 1, d, (l[j] - TICK) if d > 0 else (h[j] + TICK), cap, name)
            continue
        for nm, lv in s["lv"].items():                       # DF
            if lv is None:
                continue
            hi = nm in ("pdh", "onh")
            for m in range(max(1, j - 3), j):
                crossed = (h[m] > lv and h[:m].max() <= lv) if hi else (l[m] < lv and l[:m].min() >= lv)
                if not crossed:
                    continue
                d = -1 if hi else 1
                if ((c[j] < lv) if hi else (c[j] > lv)) and D[j] * d > 0:
                    ext = h[m:j + 1].max() if d < 0 else l[m:j + 1].min()
                    return trade(s, j + 1, d, (ext + TICK) if d < 0 else (ext - TICK), cap, name)
    return None


def stats(tr, n_sessions):
    if not tr:
        return dict(n=0, pf=None, net=0, mean_R=None)
    u = [t["usd"] for t in tr]
    gw, gl = sum(x for x in u if x > 0), -sum(x for x in u if x < 0)
    eq = pk = dd = 0.0
    for x in u:
        eq += x
        pk = max(pk, eq)
        dd = min(dd, eq - pk)
    wk = max(n_sessions / 5, 1e-9)
    return dict(n=len(u), tpw=round(len(u) / wk, 2), pf=round(gw / gl, 2) if gl else None, net=round(sum(u)),
                per_month=round(sum(u) / wk * 52 / 12), max_dd=round(dd), mean_R=round(sum(t["R"] for t in tr) / len(tr), 3))


def verdict(S, name):
    oos = [s for s in S if not (SAMPLE[0] <= s["date"] <= SAMPLE[1])]
    tr = [t for t in (signal(name, s) for s in oos) if t]
    st = stats(tr, len(oos))
    halves = {k: stats([t for t in tr if lo <= t["date"] <= hi], 1) for k, lo, hi in
              (("h1_2026", "2026-01-01", "2026-06-30"), ("h2_2026", "2026-07-01", "2026-12-31"))}
    if st["n"] < MIN_OOS:
        return {"verdict": "weak", "oos": st, "halves": halves}
    ok = (st["pf"] or 0) >= 1.3 and st["net"] > 0 and all(h["n"] < 5 or h["net"] >= 0 for h in halves.values())
    if name == "HC":
        twin = stats([t for t in (signal("HP", s) for s in oos) if t], len(oos))
        ok = ok and (st["mean_R"] or -9) > (twin["mean_R"] or -9)
    return {"verdict": "pass" if ok else "fail", "oos": st, "halves": halves}


def run(days_dir):
    B = load_bars(days_dir)
    if B is None:
        return {"error": "no days"}
    S = sessions(B)
    out = {"v": V, "sessions": len(S), "first": S[0]["date"] if S else None, "last": S[-1]["date"] if S else None}
    for nm in ("LF", "DF", "HC", "HP"):
        out[nm] = {"all": stats([t for t in (signal(nm, s) for s in S) if t], len(S)), **verdict(S, nm)}
    return out


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(run(sys.argv[1]), indent=1, default=str))
