"""Night 1217, ADDENDUM B / C08: price drift before 10:00 ET macro releases (Kurov, Sancetta, Strasser, Halova Wolfe 2019 JFQA).

    python -X utf8 research/edge_1217/c08_prerelease.py      # -> c08.json

Pre-registered in DESIGN.md addendum B (commit 47eec21e) before this run. Paper research only.
(1) hit test on 5m bars, all spans: does the 09:40 -> 10:00 move predict the 10:00 -> 10:05 release move on release days?
(2) trade test on 1m bars (2026 only): enter at 09:58 in the drift's direction, out 10:05 / 10:15.
"""
from __future__ import annotations

import calendar
import collections
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import tpo  # noqa: E402

TICK, PV = 0.25, 2.0
COST = 1.90 + 1 * 0.5 + 3 * 0.5          # $3.90 a micro: commission + 1 tick entry + 3 ticks exit (news)
SPANS = tpo.SPANS


def biz_days(path=None):
    """Weekdays with an NQ 09:30 bar in the 5m file (half days included) = business days."""
    d = pd.read_csv(path or os.path.join(ROOT, "data", "NQ_5m.csv"))
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    m = (et.dt.hour == 9) & (et.dt.minute == 30) & (et.dt.weekday < 5)
    return sorted(set(et[m].dt.date.astype(str)))


def release_days(bdays):
    """ISM Mfg = 1st business day, ISM Services = 3rd business day, CB confidence = last Tuesday, UMich prelim = 2nd Friday."""
    by_month = collections.defaultdict(list)
    for x in bdays:
        by_month[x[:7]].append(x)
    out = {}
    for ym, ds in by_month.items():
        ds = sorted(ds)
        y, m = int(ym[:4]), int(ym[5:])
        # skip partial months at the file's edges (the 1st business day must be the month's first weekday-ish)
        first_wd = next(dt.date(y, m, k) for k in range(1, 8) if dt.date(y, m, k).weekday() < 5)
        if (dt.date.fromisoformat(ds[0]) - first_wd).days > 4:
            continue
        out.setdefault(ds[0], []).append("ISM_MFG")
        if len(ds) >= 3:
            out.setdefault(ds[2], []).append("ISM_SVC")
        last = max(k for k in range(1, calendar.monthrange(y, m)[1] + 1) if dt.date(y, m, k).weekday() == 1)
        lt = dt.date(y, m, last).isoformat()
        if lt in ds:
            out.setdefault(lt, []).append("CB_CONF")
        fr = [k for k in range(1, calendar.monthrange(y, m)[1] + 1) if dt.date(y, m, k).weekday() == 4]
        f2 = dt.date(y, m, fr[1]).isoformat()
        if f2 in ds:
            out.setdefault(f2, []).append("UMICH_PRE")
    return out


def atr5_by_day(days):
    """Median 5m bar range (RTH) of the prior 20 sessions."""
    rngs = [np.median(x.h - x.l) for x in days]
    return {x.date: (float(np.median(rngs[max(0, k - 20):k])) if k >= 10 else np.nan) for k, x in enumerate(days)}


def hit_test(days, rel, atr5, kk=(0.5, 1.0)):
    out = {}
    for k in kk:
        out[str(k)] = {}
        for sp, (a, z) in SPANS.items():
            rows = {"release": [], "other": []}
            for x in days:
                if not (a <= x.date <= z) or len(x.o) < 8 or not np.isfinite(atr5.get(x.date, np.nan)):
                    continue
                d = x.c[5] - x.c[1]
                mv = x.c[6] - x.c[5]
                if abs(d) < k * atr5[x.date] or mv == 0:
                    continue
                rows["release" if x.date in rel else "other"].append((np.sign(d) == np.sign(mv), np.sign(d) * mv))
            res = {}
            for g, r in rows.items():
                if r:
                    hit = np.array([q[0] for q in r], dtype=float)
                    sm = np.array([q[1] for q in r], dtype=float)
                    res[g] = {"n": len(r), "hit_pct": round(100 * hit.mean(), 1), "mean_signed_pts": round(float(sm.mean()), 2)}
            out[str(k)][sp] = res
    return out


def load_1m():
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    d["date"] = et.dt.date.astype(str)
    d["hm"] = et.dt.hour * 60 + et.dt.minute
    return d[(d.hm >= 9 * 60 + 39) & (d.hm <= 10 * 60 + 14)]


def _walk1m(g, s, entry, stop, ex):
    """1m walk from the 09:58 bar to the exit bar's close; stop first (fills at the stop or the bar's open if through)."""
    for t in range(598, ex + 1):
        b = g.loc[t]
        if (s > 0 and b.low <= stop) or (s < 0 and b.high >= stop):
            px = (min(b.open, stop) if s > 0 else max(b.open, stop))
            return (px - entry) * s, "stop"
    return (g.close[ex] - entry) * s, "time"


def trade_test(rel, atr5):
    m1 = load_1m()
    m1days = sorted(set(m1.date))
    res = {}
    for k in (0.5, 1.0):
        for ex in (10 * 60 + 4, 10 * 60 + 14):
            key = f"k{k}_exit{ex // 60}:{ex % 60 + 1:02d}"
            T = []
            for day, g in m1.groupby("date"):
                if day not in rel or not np.isfinite(atr5.get(day, np.nan)):
                    continue
                g = g.set_index("hm")
                need = [579, 597, 598] + list(range(598, ex + 1))
                if any(t not in g.index for t in need):
                    continue
                d = g.close[597] - g.close[579]                    # 09:58:00 price - 09:40:00 price
                if abs(d) < k * atr5[day] or d == 0:
                    continue
                s = 1 if d > 0 else -1
                win = g.loc[580:597]
                stop = (win.low.min() - TICK) if s > 0 else (win.high.max() + TICK)
                entry = g.open[598]
                risk = (entry - stop) * s
                if risk <= 0:
                    continue
                pts, kind = _walk1m(g, s, entry, stop, ex)
                fpts, _ = _walk1m(g, -s, entry, entry + s * risk, ex)       # coin-flip twin: other side, same distance
                q = max(1, int(400.0 // (risk * PV + COST)))
                T.append({"day": day, "d": s, "risk": float(risk), "pts": float(pts), "kind": kind,
                          "usd": float(pts * PV - COST), "usd_flip": float(fpts * PV - COST), "R": float(pts / risk),
                          "usd400": float(q * (pts * PV - COST)), "events": rel[day]})
            row = {}
            for sp, (a, z) in SPANS.items():
                TT = [t for t in T if a <= t["day"] <= z]
                if not TT:
                    row[sp] = {"n": 0}
                    continue
                u = np.array([t["usd"] for t in TT])
                g_, l_ = u[u > 0].sum(), -u[u < 0].sum()
                nd = len([q for q in m1days if a <= q <= z])
                eq = np.cumsum(u)
                dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
                row[sp] = {"n": len(TT), "per_wk": round(len(TT) / (nd / 5.0), 2) if nd else None,
                           "mo": round(float(u.sum()) / (nd / 21.0)) if nd else None, "dd": round(dd),
                           "pf": round(g_ / l_, 2) if l_ > 0 else None, "net": round(float(u.sum())),
                           "win": round(100 * float((u > 0).mean()), 1), "avg_R": round(float(np.mean([t["R"] for t in TT])), 3),
                           "avg_risk_pts": round(float(np.mean([t["risk"] for t in TT])), 1),
                           "net400": round(float(sum(t["usd400"] for t in TT)))}
            T26 = [t for t in T if t["day"] >= "2026-01-01"]
            pp = tpo.placebo_p(T26, 2000, seed=817) if T26 else None
            res[key] = {"spans": row, "trades": T, "placebo_p_2026": pp}
    return res


def main():
    days = tpo.load()
    bd = biz_days()
    rel = release_days(bd)
    atr5 = atr5_by_day(days)
    ht = hit_test(days, rel, atr5)
    tt = trade_test(rel, atr5)
    keys = list(tt)
    adj = tpo.holm([tt[k]["placebo_p_2026"] if tt[k]["placebo_p_2026"] is not None else 1.0 for k in keys])
    for k, a in zip(keys, adj):
        tt[k]["holm_p"] = round(a, 4)
    # helper's kill test: hit < 55% in 2021-25 on |d| >= 0.5 ATR5 release days
    h = ht["0.5"]["2021-25"].get("release", {})
    killed = bool((h.get("hit_pct") or 0) < 55.0)
    n_rel = collections.Counter(e for v in rel.values() for e in v)
    out = {"made": "2026-12-17", "design": "DESIGN.md addendum B (47eec21e)", "release_days": len(rel), "events": dict(n_rel),
           "cost_per_micro_1m": COST, "hit_test_5m": ht, "trade_test_1m": {k: {"spans": v["spans"], "placebo_p_2026": v["placebo_p_2026"], "holm_p": v["holm_p"]} for k, v in tt.items()},
           "killed_by_hit_test": killed}
    json.dump(out, open(os.path.join(HERE, "c08.json"), "w"), indent=1)
    print("release days", len(rel), dict(n_rel))
    for k, v in ht.items():
        print("hit k", k, json.dumps(v))
    for k, v in tt.items():
        print("trade", k, json.dumps(v["spans"]), "placebo p", v["placebo_p_2026"], "holm", v["holm_p"])
    print("KILLED by hit test:", killed)
    return out


if __name__ == "__main__":
    main()
