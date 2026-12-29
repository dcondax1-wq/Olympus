"""AMT / Market Profile lane (day-1215-amt). Rules pre-registered in DESIGN.md (commit before any run).

    python -X utf8 research/day-1215-amt/amt.py          # all 7 rules -> results.json (+ prints the table)

Paper research only: reads data/NQ_5m.csv, writes research/day-1215-amt/results.json. Trades nothing.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TICK = 0.25
PV = 2.0            # MNQ $ per point
COST = 2.90         # $ per micro round trip (commission + 1 tick slippage each side)
MIN_RISK, MAX_RISK = 4.0, 120.0
RULES = ("ORR", "OTD", "ONI", "NPOC", "BALGO", "BALFAIL", "VMIG")
SPANS = {"2021-25": ("2021-10-17", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"),
         "2026H2": ("2026-07-01", "2026-12-11")}


# ============================================================================================== data
class Day:
    __slots__ = ("date", "o", "h", "l", "c", "v", "on_h", "on_l", "on_c", "prev", "poc", "vah", "val", "adr")


def profile(H, L, V, va=0.70):
    """5m-bar volume profile (each bar's volume spread evenly over 1-pt bins). Returns POC, VAH, VAL."""
    lo = int(math.floor(L.min())); hi = int(math.ceil(H.max()))
    vol = np.zeros(hi - lo + 1)
    for h, l, v in zip(H, L, V):
        a, b = int(math.floor(l)) - lo, int(math.ceil(h)) - lo
        vol[a:b + 1] += v / (b - a + 1)
    p = int(np.argmax(vol))
    tot, acc, i, j = vol.sum(), vol[p], p, p
    while acc < va * tot and (i > 0 or j < len(vol) - 1):
        up = vol[j + 1:j + 3].sum() if j < len(vol) - 1 else -1
        dn = vol[max(0, i - 2):i].sum() if i > 0 else -1
        if up >= dn:
            s = min(2, len(vol) - 1 - j); acc += vol[j + 1:j + 1 + s].sum(); j += s
        else:
            s = min(2, i); acc += vol[i - s:i].sum(); i -= s
    return lo + p + 0.5, lo + j + 1.0, lo + i + 0.0


def load(path=None):
    path = path or os.path.join(ROOT, "data", "NQ_5m.csv")
    d = pd.read_csv(path)
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    hm = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    date = et.dt.date.astype(str).to_numpy()
    O, H, L, C, V = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    rth = (hm >= 570) & (hm <= 955) & (et.dt.weekday.to_numpy() < 5)
    idx = np.arange(len(d))
    days = []
    # group RTH bars by date
    rows = collections.OrderedDict()
    for i in idx[rth]:
        rows.setdefault(date[i], []).append(i)
    prev_last = None          # index of the prior session's last RTH bar
    prev_day = None
    for ds, ii in rows.items():
        ii = np.array(ii)
        if hm[ii[0]] != 570 or len(ii) < 70:
            prev_last, prev_day = None, None
            continue
        x = Day()
        x.date = ds
        x.o, x.h, x.l, x.c, x.v = O[ii], H[ii], L[ii], C[ii], V[ii]
        x.poc, x.vah, x.val = profile(x.h, x.l, x.v)
        x.prev = None
        x.on_h = x.on_l = None
        x.on_c = None
        if prev_day is not None and (dt.date.fromisoformat(ds) - dt.date.fromisoformat(prev_day.date)).days <= 4:
            on = np.arange(prev_last + 1, ii[0])
            on = on[(hm[on] >= 960) | (date[on] == ds)]    # after the prior 16:00, before today's 09:30
            if len(on) >= 60:
                x.prev = prev_day
                x.on_h, x.on_l, x.on_c = H[on].max(), L[on].min(), C[on]
        days.append(x)
        prev_last, prev_day = ii[-1], x
    rng = np.array([x.h.max() - x.l.min() for x in days])
    for k, x in enumerate(days):
        x.adr = rng[max(0, k - 14):k].mean() if k >= 10 else np.nan
    return days


# ============================================================================================== execution
def walk(x, j, d, stop, tgt):
    """Enter at the open of bar j+1. Returns dict or None."""
    n = len(x.o)
    if j + 1 >= n:
        return None
    entry = x.o[j + 1]
    risk = (entry - stop) * d
    if not (MIN_RISK <= risk <= MAX_RISK):
        return None
    if tgt is None:
        tgt = entry + d * 2.0 * risk
    if (tgt - entry) * d <= 0:
        return None
    worst = 0.0
    for i in range(j + 1, n):
        o, h, l = x.o[i], x.h[i], x.l[i]
        adv = (l - entry) * d if d > 0 else (entry - h)
        if d > 0:
            if i > j + 1 and o <= stop:
                return dict(day=x.date, d=d, risk=risk, pts=o - entry, worst=min(worst, o - entry), kind="stop", bar=i)
            if l <= stop:
                return dict(day=x.date, d=d, risk=risk, pts=stop - entry, worst=stop - entry, kind="stop", bar=i)
            if h > tgt:
                return dict(day=x.date, d=d, risk=risk, pts=tgt - entry, worst=min(worst, adv), kind="target", bar=i)
        else:
            if i > j + 1 and o >= stop:
                return dict(day=x.date, d=d, risk=risk, pts=entry - o, worst=min(worst, entry - o), kind="stop", bar=i)
            if h >= stop:
                return dict(day=x.date, d=d, risk=risk, pts=entry - stop, worst=entry - stop, kind="stop", bar=i)
            if l < tgt:
                return dict(day=x.date, d=d, risk=risk, pts=entry - tgt, worst=min(worst, adv), kind="target", bar=i)
        worst = min(worst, adv)
    return dict(day=x.date, d=d, risk=risk, pts=(x.c[-1] - entry) * d, worst=worst, kind="time", bar=n - 1)


# ============================================================================================== rules -> signals
def s_orr(days, k):
    x = days[k]
    if not np.isfinite(x.adr):
        return None
    O, thr = x.o[0], 0.10 * x.adr
    up = x.h[:3].max() - O >= thr
    dn = O - x.l[:3].min() >= thr
    if up == dn:
        return None
    s = 1 if up else -1
    for j in range(1, 6):
        if (x.c[j] - O) * s < 0:
            ext = x.h[:j + 1].max() if s > 0 else x.l[:j + 1].min()
            return (j, -s, ext + s * TICK, None)
    return None


def s_otd(days, k):
    x = days[k]
    p = x.prev
    if p is None:
        return None
    O = x.o[0]
    refs = [p.vah, p.val, p.h.max(), p.l.min(), x.on_h, x.on_l]
    hi3, lo3 = x.h[:3].max(), x.l[:3].min()
    up = any(r > O and hi3 >= r - TICK for r in refs)
    dn = any(r < O and lo3 <= r + TICK for r in refs)
    if up == dn:
        return None
    s = 1 if up else -1
    for j in range(3, 12):
        if (s > 0 and x.c[j] < lo3) or (s < 0 and x.c[j] > hi3):
            ext = x.h[:j + 1].max() if s > 0 else x.l[:j + 1].min()
            return (j, -s, ext + s * TICK, None)
    return None


def s_oni(days, k):
    x = days[k]
    p = x.prev
    if p is None:
        return None
    PC, O = p.c[-1], x.o[0]
    if not (p.l.min() < O < p.h.max()):
        return None
    above = float((x.on_c > PC).mean())
    if above >= 0.80 and O > PC and x.c[0] < x.o[0]:
        d, stop = -1, x.h[0] + TICK
    elif above <= 0.20 and O < PC and x.c[0] > x.o[0]:
        d, stop = 1, x.l[0] - TICK
    else:
        return None
    entry = x.o[1]
    if (PC - entry) * d < (entry - stop) * d:
        return None
    return (0, d, stop, PC)


def s_npoc(days, k):
    x = days[k]
    if x.prev is None or not np.isfinite(x.adr) or k < 11:
        return None
    # naked = not traded through by any later bar (RTH + ON) up to today's bar 11. ON bars: use each later day's ON range.
    cands = []
    for q in range(k - 10, k):
        P = days[q].poc
        touched = False
        for r in range(q + 1, k + 1):
            y = days[r]
            if y.on_h is not None and y.on_l <= P <= y.on_h:
                touched = True; break
            hh = y.h if r < k else y.h[:12]
            ll = y.l if r < k else y.l[:12]
            if np.any((ll <= P) & (P <= hh)):
                touched = True; break
        # a gap in the chain (missing prior / ON) -> can't prove naked: skip that POC
        if not touched and all(days[r].prev is days[r - 1] for r in range(q + 1, k + 1)):
            cands.append(P)
    c = x.c[11]
    cands = [P for P in cands if abs(P - c) <= x.adr]
    if not cands:
        return None
    P = min(cands, key=lambda z: abs(z - c))
    d = 1 if P > c else -1
    stop = x.l[6:12].min() - TICK if d > 0 else x.h[6:12].max() + TICK
    entry = x.o[12]
    if (P - entry) * d < (entry - stop) * d:
        return None
    return (11, d, stop, P)


def balance(days, k):
    if k < 3 or not np.isfinite(days[k].adr):
        return None
    a, b, c = days[k - 1], days[k - 2], days[k - 3]
    if days[k].prev is not a or a.prev is not b or b.prev is not c:
        return None
    meet = lambda u, w: u.val <= w.vah and w.val <= u.vah
    if not (meet(a, b) and meet(b, c)):
        return None
    BH = max(a.h.max(), b.h.max(), c.h.max())
    BL = min(a.l.min(), b.l.min(), c.l.min())
    if BH - BL > 1.5 * days[k].adr:
        return None
    return BH, BL


def s_balgo(days, k):
    bb = balance(days, k)
    if bb is None:
        return None
    BH, BL = bb
    x = days[k]
    n = len(x.c)
    for j in range(0, 48):
        if j + 7 >= n:
            break
        for s, lvl in ((1, BH), (-1, BL)):
            if (x.c[j] - lvl) * s > 0:
                if all((x.c[i] - lvl) * s > 0 for i in range(j + 1, j + 7)):
                    stop = x.l[j:j + 7].min() - TICK if s > 0 else x.h[j:j + 7].max() + TICK
                    return (j + 6, s, stop, None)
                return None      # first close beyond a balance edge decides the day (pre-registered: first event)
    return None


def s_balfail(days, k):
    bb = balance(days, k)
    if bb is None:
        return None
    BH, BL = bb
    x = days[k]
    n = len(x.c)
    mid = (BH + BL) / 2
    for m in range(0, 48):
        up, dn = x.h[m] > BH, x.l[m] < BL
        if not (up or dn):
            continue
        if up and dn:
            return None
        s = 1 if up else -1
        lvl = BH if up else BL
        for j in range(m, min(m + 7, n - 1)):
            if (x.c[j] - lvl) * s < 0:
                ext = x.h[m:j + 1].max() if s > 0 else x.l[m:j + 1].min()
                stop = ext + s * TICK
                entry = x.o[j + 1]
                if (entry - mid) * s < (stop - entry) * s:
                    return None
                return (j, -s, stop, mid)
        return None
    return None


def s_vmig(days, k):
    x = days[k]
    a = x.prev
    if a is None or a.prev is None:
        return None
    b = a.prev
    O = x.o[0]
    if a.vah > b.vah and a.val > b.val and a.poc > b.poc and O > a.vah:
        s, lvl = 1, a.vah
    elif a.vah < b.vah and a.val < b.val and a.poc < b.poc and O < a.val:
        s, lvl = -1, a.val
    else:
        return None
    for j in range(1, 30):
        if s > 0 and x.l[j] <= lvl + TICK and x.c[j] > lvl:
            return (j, 1, x.l[j] - TICK, None)
        if s < 0 and x.h[j] >= lvl - TICK and x.c[j] < lvl:
            return (j, -1, x.h[j] + TICK, None)
    return None


SIG = {"ORR": s_orr, "OTD": s_otd, "ONI": s_oni, "NPOC": s_npoc, "BALGO": s_balgo, "BALFAIL": s_balfail, "VMIG": s_vmig}


def trades(days, rule, flip=None):
    out = []
    f = SIG[rule]
    for k in range(len(days)):
        sg = f(days, k)
        if sg is None:
            continue
        j, d, stop, tgt = sg
        x = days[k]
        if flip is not None and flip.random() < 0.5 and j + 1 < len(x.o):
            e = x.o[j + 1]
            rd = (e - stop) * d
            td = None if tgt is None else (tgt - e) * d
            d = -d
            stop = e - d * rd
            tgt = None if td is None else e + d * td
        t = walk(x, j, d, stop, tgt)
        if t is not None:
            t["usd"] = t["pts"] * PV - COST       # per micro
            t["low"] = t["worst"] * PV - COST
            out.append(t)
    return out


# ============================================================================================== scoring
def span_days(days, span):
    a, z = SPANS[span]
    return [x.date for x in days if a <= x.date <= z]


def stats(T, nd, usd_key="usd"):
    n = len(T)
    if not n:
        return {"n": 0}
    u = np.array([t[usd_key] for t in T])
    g, l = u[u > 0].sum(), -u[u < 0].sum()
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    return {"n": n, "per_wk": round(n / (nd / 5.0), 2), "win": round(100.0 * (u > 0).mean(), 1),
            "pf": round(g / l, 2) if l > 0 else None, "net": round(float(u.sum())), "mo": round(float(u.sum()) / (nd / 21.0)),
            "dd": round(dd), "avg_risk_pts": round(float(np.mean([t["risk"] for t in T])), 1)}


def fixed_risk(T, risk_usd=400.0):
    for t in T:
        q = max(1, int(risk_usd // (t["risk"] * PV + COST)))
        t["q400"] = q
        t["usd400"] = q * (t["pts"] * PV - COST)
    return T


def eval_sim(T, days_list, size, target, dd):
    """MFFU Builder eval: EOD trailing floor (locks at +100), open losses count, risk = 0.4 x room per trade."""
    by = {t["day"]: t for t in T}
    res = []
    for i in range(len(days_list)):
        bal, hi, out = 0.0, 0.0, None
        for n, day in enumerate(days_list[i:i + 30], 1):
            floor = min(hi - dd, 100.0)
            t = by.get(day)
            if t is not None:
                room = bal - floor
                q = int(0.4 * room // (t["risk"] * PV + COST))
                if q >= 1:
                    if bal + q * t["low"] <= floor:
                        out = ("F", n); break
                    bal += q * t["usd"]
            if bal >= target:
                out = ("P", n); break
            hi = max(hi, bal)
            if bal <= floor:
                out = ("F", n); break
        if out is None and i + 30 > len(days_list):
            continue
        res.append(out or ("O", 30))
    if not res:
        return {}
    N = len(res)
    p10 = sum(1 for r, n in res if r == "P" and n <= 10); f10 = sum(1 for r, n in res if r == "F" and n <= 10)
    p30 = sum(1 for r, n in res if r == "P"); f30 = sum(1 for r, n in res if r == "F")
    pd_ = [n for r, n in res if r == "P"]
    return {"starts": N, "pass10": round(100 * p10 / N, 1), "fail10": round(100 * f10 / N, 1),
            "pass30": round(100 * p30 / N, 1), "fail30": round(100 * f30 / N, 1),
            "med_days": int(np.median(pd_)) if pd_ else None}


def lit_atlas():
    p = os.path.join(ROOT, "research", "wave1211", "bot-errors", "bt_trades_full.json")
    d = json.load(open(p, encoding="utf-8"))
    by = collections.defaultdict(float)
    for t in d["trades"]:
        by[t["day"]] += float(t["R"])
    return by


def overlap(T, la, all_days):
    days = [x for x in all_days if x <= "2026-12-03"]
    td = [t["day"] for t in T if t["day"] <= "2026-12-03"]
    if not td:
        return {}
    off = sum(1 for x in td if x not in la)
    a = np.array([la.get(x, 0.0) for x in days])
    m = {t["day"]: t["pts"] / t["risk"] for t in T}
    b = np.array([m.get(x, 0.0) for x in days])
    c = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else None
    return {"trade_days": len(td), "off_lit_atlas_pct": round(100.0 * off / len(td), 1),
            "corr_daily_R": round(c, 3) if c is not None else None}


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps)
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def main(seeds=1000):
    days = load()
    la = lit_atlas()
    all_dates = [x.date for x in days]
    R = {}
    for rule in RULES:
        T = fixed_risk(trades(days, rule))
        row = {"spans": {}, "spans400": {}, "eval25": {}, "eval50": {}}
        for sp in SPANS:
            ds = span_days(days, sp)
            a, z = SPANS[sp]
            TT = [t for t in T if a <= t["day"] <= z]
            row["spans"][sp] = stats(TT, len(ds))
            row["spans400"][sp] = stats(TT, len(ds), "usd400")
            row["eval25"][sp] = eval_sim(TT, ds, None, 1500.0, 1000.0)
            row["eval50"][sp] = eval_sim(TT, ds, None, 3000.0, 2000.0)
        row["overlap"] = overlap(T, la, all_dates)
        real = sum(t["usd"] for t in T)
        rng = np.random.default_rng(1215)
        ge = 0
        for _ in range(seeds):
            if sum(t["usd"] for t in trades(days, rule, flip=rng)) >= real:
                ge += 1
        row["placebo_p"] = round((ge + 1) / (seeds + 1), 4)
        row["total_net"] = round(real)
        R[rule] = row
        print(rule, json.dumps(row["spans"]), "p", row["placebo_p"], flush=True)
    adj = holm([R[r]["placebo_p"] for r in RULES])
    for r, a in zip(RULES, adj):
        R[r]["holm_p"] = round(a, 4)
        S = R[r]["spans"]
        ok = all(S[s].get("n", 0) and S[s]["net"] > 0 and (S[s]["pf"] or 0) >= 1.15 for s in SPANS)
        ok = ok and S["2026H1"]["n"] >= 10 and S["2026H2"]["n"] >= 10 and a < 0.05
        R[r]["survivor"] = bool(ok)
    json.dump({"made": "2026-12-15", "design": "research/day-1215-amt/DESIGN.md", "cost_per_micro_rt": COST,
               "data_last_day": all_dates[-1], "rules": R}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    return R


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
