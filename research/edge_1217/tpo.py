"""Night 1217 edge tests: TPO (time) Market Profile rules. Pre-registered in DESIGN.md (commit 4682c249) before any run.

    python -X utf8 research/edge_1217/tpo.py            # all rules -> results_tpo.json (+ prints the table)
    python -X utf8 research/edge_1217/tpo.py --seeds 200

Paper research only: reads data/NQ_5m.csv (+ the LIT/ATLAS backtest trade days for overlap), writes research/edge_1217/.
Trades nothing, never touches live config.

Interface (also used by tools/other_markets_battery.py for other markets): module constants TICK, PV, COST, COST_MINI,
MIN_RISK, MAX_RISK; load(path, open_min, close_min, min_bars) -> list[Day]; RULES; trades(days, rule) -> list[dict].
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import importlib.util
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TICK = 0.25
PV = 2.0             # MNQ $ per point (1 micro)
COST = 2.90          # $ per micro round trip: $1.90 MFFU commission + 1 tick slippage each side
COST_MINI = 1.468    # $ per micro-equivalent when traded as NQ minis: $4.68 / 10 + the same 1 tick each side
MINI = 10            # micros per mini
MIN_RISK, MAX_RISK = 4.0, 120.0
ENTRY_LAST = 29      # last bar index a signal / fill may happen on (bar 29 = 11:55-12:00 for NQ)
RULES = ("EXF", "POF", "PRB", "EXB", "SHAPE")
CANDIDATES = ("EXF", "PRB", "SHAPE")
CONTROLS = ("POF", "EXB")
SPANS = {"2021-25": ("2021-10-18", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"),
         "2026H2": ("2026-07-01", "2026-10-31"), "NovDec": ("2026-11-01", "2026-12-31")}
BAR_SPANS = ("2021-25", "2026H1", "2026H2")     # the three spans of the survivor bar


# ============================================================================================== data
class Day:
    __slots__ = ("date", "o", "h", "l", "c", "v", "hm", "prev", "on_h", "on_l", "adr", "H", "L", "r", "per_lo", "per_hi",
                 "counts", "base", "poc", "exc_hi", "exc_lo", "poor_hi", "poor_lo", "tb_hi", "tb_lo", "t_hi", "t_lo",
                 "shape", "hi_per", "lo_per", "nper")


def load(path=None, open_min=570, close_min=955, min_bars=70, tz="America/New_York", period_min=30):
    """RTH sessions (bars opening open_min..close_min, minutes after midnight in `tz`) with TPO profiles."""
    path = path or os.path.join(ROOT, "data", "NQ_5m.csv")
    d = pd.read_csv(path)
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert(tz)
    hm = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    date = et.dt.date.astype(str).to_numpy()
    wd = et.dt.weekday.to_numpy()
    O, H, L, C, V = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    rth = (hm >= open_min) & (hm <= close_min) & (wd < 5)
    rows = collections.OrderedDict()
    for i in np.flatnonzero(rth):
        rows.setdefault(date[i], []).append(i)
    days, prev_last, prev_day = [], None, None
    for ds, ii in rows.items():
        ii = np.array(ii)
        if hm[ii[0]] != open_min or len(ii) < min_bars:
            prev_last, prev_day = None, None
            continue
        x = Day()
        x.date = ds
        x.o, x.h, x.l, x.c, x.v, x.hm = O[ii], H[ii], L[ii], C[ii], V[ii], hm[ii]
        x.H, x.L = float(x.h.max()), float(x.l.min())
        x.prev, x.on_h, x.on_l = None, None, None
        if prev_day is not None and (dt.date.fromisoformat(ds) - dt.date.fromisoformat(prev_day.date)).days <= 4:
            x.prev = prev_day
            on = np.arange(prev_last + 1, ii[0])
            if len(on):
                x.on_h, x.on_l = float(H[on].max()), float(L[on].min())
        per = (x.hm - open_min) // period_min
        x.nper = int((close_min - open_min) // period_min) + 1
        x.per_lo = np.array([x.l[per == p].min() if (per == p).any() else np.nan for p in range(x.nper)])
        x.per_hi = np.array([x.h[per == p].max() if (per == p).any() else np.nan for p in range(x.nper)])
        x.hi_per = int(per[int(np.argmax(x.h))])
        x.lo_per = int(per[int(np.argmin(x.l))])
        days.append(x)
        prev_last, prev_day = ii[-1], x
    rng = np.array([x.H - x.L for x in days])
    for k, x in enumerate(days):
        x.adr = float(rng[max(0, k - 14):k].mean()) if k >= 10 else np.nan
        tpo_profile(x)
    return days


def tpo_profile(x):
    """TPO rows (size r = ADR14/40 on the tick grid), counts, POC, excess / poor extremes, P / b shape."""
    x.r = x.counts = None
    x.exc_hi = x.exc_lo = x.poor_hi = x.poor_lo = False
    x.tb_hi = x.tb_lo = x.poc = None
    x.t_hi = x.t_lo = 0
    x.shape = 0
    if not np.isfinite(x.adr):
        return
    r = max(4 * TICK, round(x.adr / 40.0 / TICK) * TICK)
    base = math.floor(x.L / r) * r
    top = int(math.floor((x.H - base) / r))
    counts = np.zeros(top + 1, dtype=int)
    for lo, hi in zip(x.per_lo, x.per_hi):
        if not np.isfinite(lo):
            continue
        a, b = int(math.floor((lo - base) / r)), int(math.floor((hi - base) / r))
        counts[max(a, 0):min(b, top) + 1] += 1
    x.r, x.counts, x.base = r, counts, base
    mid = top / 2.0
    best = counts.max()
    cand = np.flatnonzero(counts == best)
    pk = int(cand[np.argmin(np.abs(cand - mid))])
    x.poc = base + (pk + 0.5) * r
    last = x.nper - 1
    t = 0
    k = top
    while k >= 0 and counts[k] == 1:
        t += 1
        k -= 1
    x.t_hi = t
    x.exc_hi = t >= 2 and x.hi_per != last and top >= 3
    x.poor_hi = counts[top] >= 2 and x.hi_per != last
    x.tb_hi = base + (top - t + 1) * r if t >= 1 else None
    t = 0
    k = 0
    while k <= top and counts[k] == 1:
        t += 1
        k += 1
    x.t_lo = t
    x.exc_lo = t >= 2 and x.lo_per != last and top >= 3
    x.poor_lo = counts[0] >= 2 and x.lo_per != last
    x.tb_lo = base + t * r if t >= 1 else None
    R = x.H - x.L
    if R > 0 and top >= 4:
        mids = base + (np.arange(top + 1) + 0.5) * r
        tot = counts.sum()
        pos = (x.poc - x.L) / R
        low_share = counts[mids < x.L + 0.4 * R].sum() / tot
        high_share = counts[mids > x.L + 0.6 * R].sum() / tot
        if pos >= 0.6 and low_share <= 0.20:
            x.shape = 1
        elif pos <= 0.4 and high_share <= 0.20:
            x.shape = -1


# ============================================================================================== execution
def _exit_scan(x, start, d, entry, stop, tgt):
    """Walk bars start..end with the position already on. Returns (pts, worst, kind, bar)."""
    n = len(x.o)
    worst = 0.0
    for i in range(start, n):
        o, h, l = x.o[i], x.h[i], x.l[i]
        if d > 0:
            if o <= stop:
                return o - entry, min(worst, o - entry), "stop", i
            if l <= stop:
                return stop - entry, stop - entry, "stop", i
            if h > tgt:
                return tgt - entry, min(worst, l - entry), "target", i
            worst = min(worst, l - entry)
        else:
            if o >= stop:
                return entry - o, min(worst, entry - o), "stop", i
            if h >= stop:
                return entry - stop, entry - stop, "stop", i
            if l < tgt:
                return entry - tgt, min(worst, entry - h), "target", i
            worst = min(worst, entry - h)
    return (x.c[-1] - entry) * d, worst, "time", n - 1


def walk_market(x, j, d, stop, tgt=None):
    """Signal on bar j's close, market entry at bar j+1's open."""
    if j + 1 >= len(x.o):
        return None
    entry = x.o[j + 1]
    risk = (entry - stop) * d
    if not (MIN_RISK <= risk <= MAX_RISK):
        return None
    tgt = entry + d * 2.0 * risk if tgt is None else tgt
    if (tgt - entry) * d <= 0:
        return None
    # the entry bar itself: stop checked from its open (the open is the entry, so only the intrabar path counts)
    pts, worst, kind, bar = _exit_scan(x, j + 1, d, entry, stop, tgt)
    return dict(day=x.date, d=d, risk=risk, entry=entry, pts=pts, worst=worst, kind=kind, bar=bar, ebar=j + 1)


def walk_limit(x, i, d, entry, stop, tgt=None):
    """Limit filled on bar i (trade-through). Fill bar reaching the stop = stopped; no target on the fill bar."""
    risk = (entry - stop) * d
    if not (MIN_RISK <= risk <= MAX_RISK):
        return None
    tgt = entry + d * 2.0 * risk if tgt is None else tgt
    if (d > 0 and x.l[i] <= stop) or (d < 0 and x.h[i] >= stop):
        return dict(day=x.date, d=d, risk=risk, entry=entry, pts=-risk, worst=-risk, kind="stop", bar=i, ebar=i)
    worst = (x.l[i] - entry) if d > 0 else (entry - x.h[i])
    if i + 1 >= len(x.o):
        return dict(day=x.date, d=d, risk=risk, entry=entry, pts=(x.c[-1] - entry) * d, worst=worst, kind="time", bar=i, ebar=i)
    pts, w2, kind, bar = _exit_scan(x, i + 1, d, entry, stop, tgt)
    return dict(day=x.date, d=d, risk=risk, entry=entry, pts=pts, worst=min(worst, w2), kind=kind, bar=bar, ebar=i)


# ============================================================================================== rules -> signals
# a signal = ("mkt", j, d, stop, tgt) or ("lim", i, d, entry, stop, tgt)

def _limit_fade(x, sides):
    """sides: list of (d, limit, stop). Scan bars 0..ENTRY_LAST for the first trade-through fill."""
    live = [s for s in sides if (s[0] < 0 and x.o[0] < s[1]) or (s[0] > 0 and x.o[0] > s[1])]
    if not live:
        return None
    for i in range(0, min(ENTRY_LAST, len(x.o) - 1) + 1):
        hit = [s for s in live if (s[0] < 0 and x.h[i] >= s[1] + TICK) or (s[0] > 0 and x.l[i] <= s[1] - TICK)]
        if len(hit) == 1:
            d, lim, stop = hit[0]
            return ("lim", i, d, lim, stop, None)
        if len(hit) > 1:
            return None          # both sides in one bar: ambiguous, skip the day
    return None


def s_exf(days, k):
    x = days[k]
    p = x.prev
    if p is None or p.counts is None:
        return None
    sides = []
    if p.exc_hi:
        sides.append((-1, p.tb_hi, p.H + TICK))
    if p.exc_lo:
        sides.append((1, p.tb_lo, p.L - TICK))
    return _limit_fade(x, sides) if sides else None


def s_pof(days, k):
    x = days[k]
    p = x.prev
    if p is None or p.counts is None:
        return None
    sides = []
    if p.poor_hi:
        sides.append((-1, p.H - 2 * p.r, p.H + TICK))
    if p.poor_lo:
        sides.append((1, p.L + 2 * p.r, p.L - TICK))
    return _limit_fade(x, sides) if sides else None


def _break(x, hi_ok, lo_ok, PH, PL):
    O = x.o[0]
    up = hi_ok and O <= PH
    dn = lo_ok and O >= PL
    if not (up or dn):
        return None
    for j in range(0, min(ENTRY_LAST, len(x.o) - 2) + 1):
        if up and x.c[j] > PH + TICK:
            return ("mkt", j, 1, x.l[j] - TICK, None)
        if dn and x.c[j] < PL - TICK:
            return ("mkt", j, -1, x.h[j] + TICK, None)
    return None


def s_prb(days, k):
    x = days[k]
    p = x.prev
    if p is None or p.counts is None or not (p.poor_hi or p.poor_lo):
        return None
    return _break(x, p.poor_hi, p.poor_lo, p.H, p.L)


def s_exb(days, k):
    x = days[k]
    p = x.prev
    if p is None or p.counts is None or not (p.exc_hi or p.exc_lo):
        return None
    return _break(x, p.exc_hi, p.exc_lo, p.H, p.L)


def s_shape(days, k):
    x = days[k]
    p = x.prev
    if p is None or p.counts is None or p.shape == 0 or len(x.o) < 8:
        return None
    if not (p.L < x.o[0] < p.H):
        return None
    d = p.shape
    stop = (x.l[:6].min() - TICK) if d > 0 else (x.h[:6].max() + TICK)
    return ("mkt", 5, d, stop, None)          # signal at the 09:55 bar's close -> entry at the 10:00 bar's open


def s_spike(days, k):
    """ADDENDUM A: Dalton spike rules (late-day breakout; next-day open accepts or rejects it)."""
    x = days[k]
    p = x.prev
    if p is None or not np.isfinite(p.adr) or len(p.o) < 78 or len(x.o) < 3:
        return None
    hp, lp = p.h[:66].max(), p.l[:66].min()
    fh, fl = p.h[66:].max(), p.l[66:].min()
    up = fh >= hp + 0.15 * p.adr and p.c[-1] > hp
    dn = fl <= lp - 0.15 * p.adr and p.c[-1] < lp
    if up == dn:
        return None
    c0 = x.c[0]
    if up:
        base, top = hp, p.H
        if c0 > top:
            return ("mkt", 0, 1, min(x.l[0], top) - TICK, None)
        if c0 < base:
            return ("mkt", 0, -1, max(x.h[0], base) + TICK, None)
        return None
    base, bot = lp, p.L
    if c0 < bot:
        return ("mkt", 0, -1, max(x.h[0], bot) + TICK, None)
    if c0 > base:
        return ("mkt", 0, 1, min(x.l[0], base) - TICK, None)
    return None


def s_nex(days, k):
    """ADDENDUM A: neutral-extreme day (IB extended both ways, close in the outer 15%) -> next-day continuation from 10:00."""
    x = days[k]
    p = x.prev
    if p is None or len(p.o) < 78 or len(x.o) < 8:
        return None
    ibh, ibl = p.h[:12].max(), p.l[:12].min()
    if not (p.h[12:].max() > ibh and p.l[12:].min() < ibl):
        return None
    R = p.H - p.L
    if R <= 0:
        return None
    pos = (p.c[-1] - p.L) / R
    d = 1 if pos >= 0.85 else -1 if pos <= 0.15 else 0
    if not d:
        return None
    stop = (x.l[:6].min() - TICK) if d > 0 else (x.h[:6].max() + TICK)
    return ("mkt", 5, d, stop, None)


SIG = {"EXF": s_exf, "POF": s_pof, "PRB": s_prb, "EXB": s_exb, "SHAPE": s_shape, "SPIKE": s_spike, "NEX": s_nex}
BATCHES = {"1": (RULES, CANDIDATES, CONTROLS, "results_tpo.json"),
           "A": (("SPIKE", "NEX"), ("SPIKE", "NEX"), (), "results_dalton.json")}


def _run(x, sg, d_over=None):
    if sg[0] == "mkt":
        _, j, d, stop, tgt = sg
        if d_over is not None and d_over != d:
            entry = x.o[j + 1] if j + 1 < len(x.o) else None
            if entry is None:
                return None
            rd = (entry - stop) * d
            stop = entry + d * rd          # mirrored at the same distance
            d = d_over
        return walk_market(x, j, d, stop, tgt)
    _, i, d, lim, stop, tgt = sg
    if d_over is not None and d_over != d:
        rd = (lim - stop) * d
        stop = lim + d * rd
        d = d_over
    return walk_limit(x, i, d, lim, stop, tgt)


def trades(days, rule, with_flip=True):
    """Every trade of a rule; each carries its coin-flip twin's $ (same entry / time, opposite side) for the placebo."""
    out = []
    f = SIG[rule]
    for k in range(len(days)):
        sg = f(days, k)
        if sg is None:
            continue
        x = days[k]
        t = _run(x, sg)
        if t is None:
            continue
        t["usd"] = t["pts"] * PV - COST
        t["usd_mini"] = t["pts"] * PV - COST_MINI
        t["low"] = t["worst"] * PV - COST
        if with_flip:
            tf = _run(x, sg, d_over=-t["d"])
            t["usd_flip"] = (tf["pts"] * PV - COST) if tf is not None else t["usd"]
        t["rule"] = rule
        out.append(t)
    return out


# ============================================================================================== scoring
def span_dates(days, span):
    a, z = SPANS[span]
    return [x.date for x in days if a <= x.date <= z]


def stats(T, nd, key="usd"):
    n = len(T)
    if not n or not nd:
        return {"n": 0}
    u = np.array([t[key] for t in T])
    g, l = u[u > 0].sum(), -u[u < 0].sum()
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    return {"n": n, "per_wk": round(n / (nd / 5.0), 2), "win": round(100.0 * (u > 0).mean(), 1),
            "pf": round(g / l, 2) if l > 0 else None, "net": round(float(u.sum())), "mo": round(float(u.sum()) / (nd / 21.0)),
            "dd": round(dd), "avg_risk_pts": round(float(np.mean([t["risk"] for t in T])), 1),
            "avg_R": round(float(np.mean([t["pts"] / t["risk"] for t in T])), 3)}


def size(risk_pts, usd_risk, mini=False, cap=None):
    """micro-equivalents for a $ risk; with mini=True the >= 10 part is costed as minis."""
    q = int(usd_risk // (risk_pts * PV + COST))
    if cap is not None:
        q = min(q, cap)
    if q < 1:
        return 0, 0.0
    if mini and q >= MINI:
        m = q // MINI
        return q, m * MINI * COST_MINI + (q - m * MINI) * COST
    return q, q * COST


def fixed_risk(T, usd_risk, mini=False, tag="400"):
    for t in T:
        q, c = size(t["risk"], usd_risk, mini)
        q = max(q, 1)
        if c == 0.0:
            c = COST
        t["q" + tag] = q
        t["usd" + tag] = q * t["pts"] * PV - c
    return T


def eval_sim(T, days_list, target, dd, cap, mini=False, horizon=30):
    """MFFU Builder eval: EOD trailing floor (locks at +100), open losses count, risk = 0.4 x room a trade, size cap."""
    by = {}
    for t in T:
        by.setdefault(t["day"], t)
    res = []
    for i in range(len(days_list)):
        bal, hi, out = 0.0, 0.0, None
        for n, day in enumerate(days_list[i:i + horizon], 1):
            floor = min(hi - dd, 100.0)
            t = by.get(day)
            if t is not None:
                room = bal - floor
                q, c = size(t["risk"], 0.4 * room, mini, cap)
                if q >= 1:
                    if bal + q * t["worst"] * PV - c <= floor:
                        out = ("F", n)
                        break
                    bal += q * t["pts"] * PV - c
            if bal >= target:
                out = ("P", n)
                break
            hi = max(hi, bal)
            if bal <= floor:
                out = ("F", n)
                break
        if out is None and i + horizon > len(days_list):
            continue
        res.append(out or ("O", horizon))
    if not res:
        return {}
    N = len(res)
    p10 = sum(1 for r, n in res if r == "P" and n <= 10)
    f10 = sum(1 for r, n in res if r == "F" and n <= 10)
    p30 = sum(1 for r, n in res if r == "P")
    f30 = sum(1 for r, n in res if r == "F")
    pdays = [n for r, n in res if r == "P"]
    return {"starts": N, "pass10": round(100 * p10 / N, 1), "fail10": round(100 * f10 / N, 1),
            "pass30": round(100 * p30 / N, 1), "fail30": round(100 * f30 / N, 1),
            "med_days": int(np.median(pdays)) if pdays else None}


def _amt():
    spec = importlib.util.spec_from_file_location("amt1215", os.path.join(ROOT, "research", "day-1215-amt", "amt.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def placebo_p(T, seeds, seed=1217):
    if not T:
        return None
    a = np.array([t["usd"] for t in T])
    b = np.array([t["usd_flip"] for t in T])
    real = a.sum()
    rng = np.random.default_rng(seed)
    ge = 0
    for _ in range(seeds):
        m = rng.random(len(a)) < 0.5
        if np.where(m, b, a).sum() >= real:
            ge += 1
    return round((ge + 1) / (seeds + 1), 4)


def portfolio(TT_by_rule, rules):
    """One position at a time: per day the earliest entry among the chosen rules wins (ties: rule order)."""
    by = collections.defaultdict(list)
    for r in rules:
        for t in TT_by_rule[r]:
            by[t["day"]].append(t)
    out = []
    for day in sorted(by):
        ts = sorted(by[day], key=lambda t: (t["ebar"], rules.index(t["rule"])))
        out.append(ts[0])
    return out


def report_rule(T, days, la, all_dates, amt):
    row = {"spans": {}, "spans_mini": {}, "spans400": {}, "spans800": {}, "spans800_mini": {}, "eval25": {}, "eval50": {},
           "eval50_mini": {}}
    fixed_risk(T, 400.0, False, "400")
    fixed_risk(T, 800.0, False, "800")
    fixed_risk(T, 800.0, True, "800m")
    for sp in SPANS:
        ds = span_dates(days, sp)
        a, z = SPANS[sp]
        TT = [t for t in T if a <= t["day"] <= z]
        row["spans"][sp] = stats(TT, len(ds))
        row["spans_mini"][sp] = stats(TT, len(ds), "usd_mini")
        row["spans400"][sp] = stats(TT, len(ds), "usd400")
        row["spans800"][sp] = stats(TT, len(ds), "usd800")
        row["spans800_mini"][sp] = stats(TT, len(ds), "usd800m")
        row["eval25"][sp] = eval_sim(TT, ds, 1500.0, 1000.0, 20)
        row["eval50"][sp] = eval_sim(TT, ds, 3000.0, 2000.0, 40)
        row["eval50_mini"][sp] = eval_sim(TT, ds, 3000.0, 2000.0, 40, mini=True)
    row["overlap"] = amt.overlap(T, la, all_dates) if T else {}
    row["total_net"] = round(sum(t["usd"] for t in T))
    return row


def survivor(row, p_adj):
    S = row["spans"]
    ok = all(S[s].get("n", 0) and S[s]["net"] > 0 and (S[s]["pf"] or 0) >= 1.15 for s in BAR_SPANS)
    ok = ok and S["2026H1"].get("n", 0) >= 10 and S["2026H2"].get("n", 0) >= 10
    ok = ok and p_adj is not None and p_adj < 0.05
    return bool(ok)


def main(seeds=1000, path=None, batch="1"):
    rules_b, cands_b, ctrls_b, out = BATCHES[batch]
    days = load(path)
    amt = _amt()
    la = amt.lit_atlas()
    all_dates = [x.date for x in days]
    T_by, R = {}, {}
    for rule in rules_b:
        T = trades(days, rule)
        T_by[rule] = T
        row = report_rule(T, days, la, all_dates, amt)
        row["placebo_p"] = placebo_p(T, seeds)
        R[rule] = row
        S = row["spans"]
        print(rule, " | ".join(f"{s}: n {S[s].get('n', 0)} pf {S[s].get('pf')} net {S[s].get('net')}" for s in SPANS),
              "| p", row["placebo_p"], flush=True)
    adj = holm([R[r]["placebo_p"] if R[r]["placebo_p"] is not None else 1.0 for r in cands_b])
    for r, a in zip(cands_b, adj):
        R[r]["holm_p"] = round(a, 4)
        R[r]["survivor"] = survivor(R[r], a)
    for r in ctrls_b:
        R[r]["holm_p"] = None
        R[r]["survivor"] = False
        R[r]["control"] = True
    # PORT: candidates positive with PF >= 1.10 in the pick half (2026 H1)
    pick = [r for r in cands_b if R[r]["spans"]["2026H1"].get("n", 0)
            and R[r]["spans"]["2026H1"]["net"] > 0 and (R[r]["spans"]["2026H1"]["pf"] or 0) >= 1.10]
    port = {"members": pick}
    if pick:
        PT = portfolio(T_by, pick)
        prow = report_rule(PT, days, la, all_dates, amt)
        prow["placebo_p"] = placebo_p(PT, seeds)
        S = prow["spans"]
        prow["survivor_shape"] = all(S[s].get("n", 0) and S[s]["net"] > 0 and (S[s]["pf"] or 0) >= 1.15 for s in BAR_SPANS) \
            and all(2.0 <= (S[s].get("per_wk") or 0) <= 4.0 for s in ("2026H1", "2026H2"))
        port.update(prow)
    # profile facts (how often each condition occurs) for the write-up
    facts = {}
    for sp in SPANS:
        a, z = SPANS[sp]
        dd = [x for x in days if a <= x.date <= z and x.counts is not None]
        if dd:
            facts[sp] = {"sessions": len(dd), "excess_hi_pct": round(100 * np.mean([x.exc_hi for x in dd]), 1),
                         "excess_lo_pct": round(100 * np.mean([x.exc_lo for x in dd]), 1),
                         "poor_hi_pct": round(100 * np.mean([x.poor_hi for x in dd]), 1),
                         "poor_lo_pct": round(100 * np.mean([x.poor_lo for x in dd]), 1),
                         "P_pct": round(100 * np.mean([x.shape == 1 for x in dd]), 1),
                         "b_pct": round(100 * np.mean([x.shape == -1 for x in dd]), 1),
                         "row_pts_median": float(np.median([x.r for x in dd]))}
    res = {"made": "2026-12-17", "batch": batch, "design": "research/edge_1217/DESIGN.md (batch 1: 4682c249, addendum A: 47eec21e)", "cost_per_micro_rt": COST,
           "cost_per_microeq_mini": COST_MINI, "data_last_day": all_dates[-1], "seeds": seeds, "rules": R, "PORT": port,
           "profile_facts": facts}
    json.dump(res, open(os.path.join(HERE, out), "w"), indent=1, default=float)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=1000)
    ap.add_argument("--path", default=None)
    ap.add_argument("--batch", default="1", choices=sorted(BATCHES))
    a = ap.parse_args()
    main(a.seeds, a.path, a.batch)
