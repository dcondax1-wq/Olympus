"""Regime-gated TREND / momentum family (day-1215-regime-trend). Rules + gates pre-registered in DESIGN.md (commit 45b7120f1).

    python -X utf8 research/day-1215-regime-trend/trend.py      # -> results.json + printed tables

Paper research only: reads data/*.csv, writes research/day-1215-regime-trend/results.json (backtest tables only). Trades nothing.
Window 2024-01-01 .. 2026-12-11 (owner override). Walk-forward: month M learns only on months M-12..M-1; OOS = 2025-01 ..
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TICK, PV, COST, SLIP = 0.25, 2.0, 2.90, 2.45
START, END, OOS0 = "2024-01-01", "2026-12-11", "2025-01"
WARM = "2022-12-01"          # bars / daily values read ONLY for ADR + trailing-median thresholds (no trade before START)
SETUPS = ("HPX", "IMOM", "ODR", "IBX", "BALGO", "VMIG")
HYP = ("H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8")
SPANS = {"2025": ("2025-01", "2025-12"), "2026H1": ("2026-01", "2026-06"), "2026H2": ("2026-07", "2026-12")}


# ============================================================================================== data
class Day:
    __slots__ = ("date", "o", "h", "l", "c", "v", "on_h", "on_l", "prev", "poc", "vah", "val", "adr", "rng", "k")


def profile(H, L, V, va=0.70):
    """5m-bar volume profile (copied from research/day-1215-amt/amt.py). Returns POC, VAH, VAL."""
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


def load_days(path=None, start=WARM, end=END):
    d = pd.read_csv(path or os.path.join(ROOT, "data", "NQ_5m.csv"))
    et = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    date = et.dt.strftime("%Y-%m-%d").to_numpy()
    keep = (date >= start) & (date <= end)
    d, et, date = d[keep].reset_index(drop=True), et[keep].reset_index(drop=True), date[keep]
    hm = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    O, H, L, C, V = (d[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    rth = (hm >= 570) & (hm <= 955) & (et.dt.weekday.to_numpy() < 5)
    rows = collections.OrderedDict()
    for i in np.flatnonzero(rth):
        rows.setdefault(date[i], []).append(i)
    days, prev_last, prev_day = [], None, None
    for ds, ii in rows.items():
        ii = np.array(ii)
        if hm[ii[0]] != 570 or len(ii) < 70:
            prev_last, prev_day = None, None
            continue
        x = Day()
        x.date, x.o, x.h, x.l, x.c, x.v = ds, O[ii], H[ii], L[ii], C[ii], V[ii]
        x.poc, x.vah, x.val = profile(x.h, x.l, x.v)
        x.prev = x.on_h = x.on_l = None
        if prev_day is not None and (dt.date.fromisoformat(ds) - dt.date.fromisoformat(prev_day.date)).days <= 4:
            on = np.arange(prev_last + 1, ii[0])
            on = on[(hm[on] >= 960) | (date[on] == ds)]
            if len(on) >= 60:
                x.prev, x.on_h, x.on_l = prev_day, H[on].max(), L[on].min()
        x.rng = x.h.max() - x.l.min()
        x.k = len(days)
        days.append(x)
        prev_last, prev_day = ii[-1], x
    rng = np.array([x.rng for x in days])
    for k, x in enumerate(days):
        x.adr = rng[max(0, k - 14):k].mean() if k >= 10 else np.nan
    return days


def prior_series(path, col, dates):
    """Value of `col` on the last row dated strictly before each session date."""
    s = pd.read_csv(path)[["date", col]].dropna().sort_values("date")
    sd, sv = s.date.to_numpy(), s[col].to_numpy(float)
    idx = np.searchsorted(sd, np.array(dates), side="left") - 1
    return np.where(idx >= 0, sv[np.clip(idx, 0, None)], np.nan)


def trailing_median(v, n=252, min_n=120):
    """Median over the previous n values (excluding today). NaN until min_n are available."""
    out = np.full(len(v), np.nan)
    for i in range(len(v)):
        w = v[max(0, i - n):i]
        w = w[np.isfinite(w)]
        if len(w) >= min_n:
            out[i] = np.median(w)
    return out


def regimes(days):
    """Per session: regime values known before the open + the favoured-bucket flag for H1..H7 (H8 is per setup)."""
    D = os.path.join(ROOT, "data")
    dates = [x.date for x in days]
    gex = prior_series(os.path.join(D, "GEX_1d.csv"), "gex", dates)
    vix = prior_series(os.path.join(D, "VIX_1d.csv"), "close", dates)
    v3m = prior_series(os.path.join(D, "CBOE_vol_1d.csv"), "vix3m", dates)
    ev = pd.read_csv(os.path.join(D, "news", "events.csv"))
    ev = ev[ev.event.str.match(r"^(CPI|Non-Farm|FOMC rate)")]
    evd = set(ev.date)
    rng = np.array([x.rng for x in days])
    adr = np.array([x.adr for x in days])
    onr = np.array([(x.on_h - x.on_l) / x.adr if x.on_h is not None and np.isfinite(x.adr) else np.nan for x in days])
    gap = np.array([abs(x.o[0] - x.prev.c[-1]) / x.adr if x.prev is not None and np.isfinite(x.adr) else np.nan for x in days])
    a5 = np.array([rng[max(0, k - 5):k].mean() if k >= 5 else np.nan for k in range(len(days))])
    a20 = np.array([rng[max(0, k - 20):k].mean() if k >= 20 else np.nan for k in range(len(days))])
    adrx = a5 / a20
    gm, om, pm = trailing_median(gex), trailing_median(onr), trailing_median(gap)
    R = {}
    for k, x in enumerate(days):
        R[x.date] = {
            "gex": gex[k], "vix": vix[k], "vixr": vix[k] / v3m[k] if v3m[k] else np.nan, "event": x.date in evd,
            "onr": onr[k], "adrx": adrx[k], "gap": gap[k], "adr": adr[k],
            "H1": bool(gex[k] < gm[k]) if np.isfinite(gm[k]) and np.isfinite(gex[k]) else None,
            "H2": bool(vix[k] >= 20) if np.isfinite(vix[k]) else None,
            "H3": bool(vix[k] / v3m[k] >= 0.95) if np.isfinite(vix[k]) and np.isfinite(v3m[k]) else None,
            "H4": x.date in evd,
            "H5": bool(onr[k] < om[k]) if np.isfinite(onr[k]) and np.isfinite(om[k]) else None,
            "H6": bool(adrx[k] > 1) if np.isfinite(adrx[k]) else None,
            "H7": bool(gap[k] >= pm[k]) if np.isfinite(gap[k]) and np.isfinite(pm[k]) else None,
        }
    return R


# ============================================================================================== execution
def sim(x, e, d, stop, tgt, mode):
    """Enter at x.o[e]. mode: '2R' (tgt given), 'time' (stop only, out at 15:55), 'SO' (half at +1R, rest BE to 15:55).
    Returns (pts, worst_pts) per 1 micro-equivalent, or None."""
    n = len(x.o)
    if e >= n:
        return None
    entry = x.o[e]
    risk = (entry - stop) * d
    worst, leg1, cur = 0.0, None, stop
    t1 = entry + d * risk
    for i in range(e, n):
        o, h, l = x.o[i], x.h[i], x.l[i]
        hit = (l <= cur) if d > 0 else (h >= cur)
        if hit:
            px = o if (i > e and ((d > 0 and o <= cur) or (d < 0 and o >= cur))) else cur
            p = (px - entry) * d
            worst = min(worst, p if leg1 is None else 0.5 * leg1 + 0.5 * p)
            return (p if leg1 is None else 0.5 * leg1 + 0.5 * p), worst
        adv = (l - entry) if d > 0 else (entry - h)
        worst = min(worst, adv if leg1 is None else 0.5 * leg1 + 0.5 * adv)
        if mode == "2R" and ((h > tgt) if d > 0 else (l < tgt)):
            return (tgt - entry) * d, worst
        if mode == "SO" and leg1 is None and ((h >= t1) if d > 0 else (l <= t1)):
            leg1, cur = risk, entry          # BE from the next bar
    p = (x.c[-1] - entry) * d
    return (p if leg1 is None else 0.5 * leg1 + 0.5 * p), worst


# ============================================================================================== setups -> signal (e, d, stop, tgt, mode, maxrisk)
def s_hpx(days, k):
    x = days[k]
    if len(x.o) < 13 or x.c[11] == x.o[0]:
        return None
    d = 1 if x.c[11] > x.o[0] else -1
    stop = x.l[:12].min() - TICK if d > 0 else x.h[:12].max() + TICK
    return 12, d, stop, None, "SO", 200.0


def s_imom(days, k):
    x = days[k]
    if x.prev is None or len(x.o) < 78 or not np.isfinite(x.adr):
        return None
    r1 = x.c[5] - x.prev.c[-1]
    if r1 == 0:
        return None
    d = 1 if r1 > 0 else -1
    return 72, d, x.o[72] - d * 0.25 * x.adr, None, "time", 1e9


def s_odr(days, k):
    x = days[k]
    if not np.isfinite(x.adr):
        return None
    O, mv = x.o[0], x.c[2] - x.o[0]
    if abs(mv) < 0.15 * x.adr:
        return None
    d = 1 if mv > 0 else -1
    against = (O - x.l[:3].min()) if d > 0 else (x.h[:3].max() - O)
    if against > 0.05 * x.adr:
        return None
    stop = x.l[:3].min() - TICK if d > 0 else x.h[:3].max() + TICK
    return 3, d, stop, "2R", "2R", 1e9


def s_ibx(days, k):
    x = days[k]
    ih, il = x.h[:12].max(), x.l[:12].min()
    mid = (ih + il) / 2
    for j in range(12, min(48, len(x.c) - 1)):
        if x.c[j] > ih:
            return j + 1, 1, mid - TICK, "2R", "2R", 120.0
        if x.c[j] < il:
            return j + 1, -1, mid + TICK, "2R", "2R", 120.0
    return None


def balance(days, k):
    """copied from research/day-1215-amt/amt.py"""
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
    """amt.py rule 5 (verbatim logic)."""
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
                    return j + 7, s, stop, "2R", "2R", 120.0
                return None
    return None


def s_vmig(days, k):
    """amt.py rule 7 (verbatim logic)."""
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
            return j + 1, 1, x.l[j] - TICK, "2R", "2R", 120.0
        if s < 0 and x.h[j] >= lvl - TICK and x.c[j] < lvl:
            return j + 1, -1, x.h[j] + TICK, "2R", "2R", 120.0
    return None


SIG = {"HPX": s_hpx, "IMOM": s_imom, "ODR": s_odr, "IBX": s_ibx, "BALGO": s_balgo, "VMIG": s_vmig}


def trade(x, e, d, stop, tgt, mode, maxrisk):
    if e >= len(x.o):
        return None
    entry = x.o[e]
    risk = (entry - stop) * d
    if not (4.0 <= risk <= maxrisk):
        return None
    tp = entry + d * 2 * risk if tgt == "2R" else None
    r = sim(x, e, d, stop, tp, mode)
    if r is None:
        return None
    rf = sim(x, e, -d, entry + d * risk, (entry - d * 2 * risk) if tp is not None else None, mode)  # coin-flip twin
    return {"day": x.date, "m": x.date[:7], "d": d, "risk": risk, "usd": r[0] * PV - COST, "low": r[1] * PV - COST,
            "usd_f": rf[0] * PV - COST, "low_f": rf[1] * PV - COST}


def all_trades(days):
    out = {}
    for s in SETUPS:
        T = []
        for k, x in enumerate(days):
            if x.date < START:
                continue
            sg = SIG[s](days, k)
            if sg is None:
                continue
            t = trade(x, *sg)
            if t:
                T.append(t)
        out[s] = T
    return out


# ============================================================================================== walk-forward gates
def months(a="2024-01", b="2026-12"):
    y, m = int(a[:4]), int(a[5:])
    out = []
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def shift(m, k):
    ms = months("2023-01", "2027-12")
    return ms[ms.index(m) + k]


def h8_flags(T):
    """Per month: the setup's own trailing-3-month net $ > 0 (None if no trade in the 3 months or before 2024-04)."""
    net = collections.defaultdict(float); cnt = collections.Counter()
    for t in T:
        net[t["m"]] += t["usd"]; cnt[t["m"]] += 1
    out = {}
    for m in months():
        prev = [shift(m, -i) for i in (1, 2, 3)]
        if prev[-1] < START[:7] or sum(cnt[p] for p in prev) == 0:
            out[m] = None
        else:
            out[m] = bool(sum(net[p] for p in prev) > 0)
    return out


def bucket(t, h, R, H8):
    return H8[t["m"]] if h == "H8" else R[t["day"]][h]


def gated(T, R, H8):
    """Returns {variant: [trades]} for G1..G8 (favoured bucket), G1'..G8' (opposite) and WF (learned monthly selector)."""
    V = {"U": list(T)}
    for i, h in enumerate(HYP, 1):
        V[f"G{i}"] = [t for t in T if bucket(t, h, R, H8) is True]
        V[f"G{i}'"] = [t for t in T if bucket(t, h, R, H8) is False]
    by_m = collections.defaultdict(list)
    for t in T:
        by_m[t["m"]].append(t)
    wf, picks = [], {}
    cands = ["U"] + [f"G{i}" for i in range(1, 9)] + [f"G{i}'" for i in range(1, 9)]
    sets = {c: set(id(t) for t in V[c]) for c in cands}
    for m in months(OOS0, "2026-12"):
        lo = shift(m, -12)
        best, bv = "U", None
        for c in cands:
            tr = [t for t in T if lo <= t["m"] < m and id(t) in sets[c]]
            if len(tr) < 20:
                continue
            v = sum(t["usd"] for t in tr)
            if bv is None or v > bv + 1e-9:
                best, bv = c, v
        picks[m] = best
        wf += [t for t in by_m[m] if id(t) in sets[best]]
    V["WF"] = wf
    return V, picks


# ============================================================================================== scoring
def oos(T):
    return [t for t in T if t["m"] >= OOS0]


def stats(T, weeks, nmonths, key="usd"):
    if not T:
        return {"n": 0, "tpw": 0, "win": None, "pf": None, "net": 0, "pm": 0, "dd": 0, "stress": 0}
    u = np.array([t[key] for t in T])
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0], eq]))[1:]).min())
    g, l = u[u > 0].sum(), -u[u < 0].sum()
    return {"n": len(T), "tpw": round(len(T) / weeks, 2), "win": round(100 * (u > 0).mean(), 1),
            "pf": round(g / l, 2) if l > 0 else None, "net": round(float(u.sum())), "pm": round(float(u.sum()) / nmonths),
            "dd": round(min(dd, 0.0)), "stress": round(float(u.sum() - SLIP * len(T)))}


def eval_sim(T, sessions, target, dd, horizon=30):
    """MFFU Builder eval: EOD trailing floor (locks at +100), open losses count, risk = 0.4 x room per trade."""
    by = collections.defaultdict(list)
    for t in T:
        by[t["day"]].append(t)
    res = []
    for i in range(len(sessions)):
        bal, hi, out = 0.0, 0.0, None
        for n, day in enumerate(sessions[i:i + horizon], 1):
            floor = min(hi - dd, 100.0)
            for t in by.get(day, ()):
                room = bal - floor
                q = int(0.4 * room // (t["risk"] * PV + COST))
                if q >= 1:
                    if bal + q * t["low"] <= floor:
                        out = ("F", n); break
                    bal += q * t["usd"]
            if out:
                break
            if bal >= target:
                out = ("P", n); break
            hi = max(hi, bal)
            if bal <= floor:
                out = ("F", n); break
        if out is None and i + horizon > len(sessions):
            continue
        res.append(out or ("O", horizon))
    if not res:
        return {}
    N = len(res)
    f = lambda r, h: round(100 * sum(1 for a, n in res if a == r and n <= h) / N, 1)
    pdays = [n for a, n in res if a == "P"]
    return {"starts": N, "pass10": f("P", 10), "fail10": f("F", 10), "pass30": f("P", 30), "fail30": f("F", 30),
            "stuck30": round(100 * sum(1 for a, n in res if a == "O") / N, 1),
            "med_pass_days": int(np.median(pdays)) if pdays else None}


def p_dir(T, seeds=20000, rng=None):
    """Coin-flip-direction placebo; p = (k + 1) / (seeds + 1) so it is never 0."""
    if not T:
        return 1.0
    rng = rng or np.random.default_rng(7)
    a, b = np.array([t["usd"] for t in T]), np.array([t["usd_f"] for t in T])
    act, k = a.sum(), 0
    for _ in range(seeds // 2000):
        flips = rng.random((2000, len(T))) < 0.5
        k += int((np.where(flips, b, a).sum(1) >= act - 1e-9).sum())
    return (k + 1) / (seeds + 1)


def p_gate(G, U, seeds=2000, rng=None):
    if not G or len(G) >= len(U):
        return 1.0
    rng = rng or np.random.default_rng(11)
    u = np.array([t["usd"] for t in U])
    act = sum(t["usd"] for t in G)
    sims = np.array([u[rng.choice(len(u), len(G), replace=False)].sum() for _ in range(seeds)])
    return (int((sims >= act - 1e-9).sum()) + 1) / (seeds + 1)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def bot_days():
    p = os.path.join(ROOT, "research", "wave1211", "bot-errors", "bt_trades_full.json")
    try:
        tr = json.load(open(p))["trades"]
    except Exception:
        return None, None
    return set(t["day"] for t in tr), max(t["day"] for t in tr)


def spearman(a, b):
    a, b = pd.Series(a), pd.Series(b)
    ok = a.notna() & b.notna()
    if ok.sum() < 6:
        return None
    return round(float(a[ok].rank().corr(b[ok].rank())), 2)


# ============================================================================================== main
def main():
    days = load_days()
    R = regimes(days)
    sess = [x.date for x in days if START <= x.date <= END]
    oos_sess = [d for d in sess if d[:7] >= OOS0]
    W_oos = len(oos_sess) / 5.0
    M_oos = len(set(d[:7] for d in oos_sess)) - 1 + len([d for d in oos_sess if d[:7] == "2026-12"]) / 21.0
    span_m = {"2025": 12, "2026H1": 6, "2026H2": 5 + 9 / 21.0}
    TR = all_trades(days)
    lit, lit_last = bot_days()
    out = {"window": [START, END], "oos_from": OOS0, "sessions": len(sess), "oos_sessions": len(oos_sess),
           "setups": {}, "variants": {}, "when": {}, "picks": {}}
    rng = np.random.default_rng(2026)
    pvals = []
    for s in SETUPS:
        T = TR[s]
        H8 = h8_flags(T)
        V, picks = gated(T, R, H8)
        out["picks"][s] = picks
        # WHEN: monthly per-micro net / PF 2024-01..2026-12 + regime means
        mon = []
        for m in months():
            tt = [t for t in T if t["m"] == m]
            st = stats(tt, 4.3, 1)
            dd_ = [R[d] for d in sess if d[:7] == m]
            mon.append({"m": m, "n": st["n"], "net": st["net"], "pf": st["pf"],
                        "gex": float(np.nanmean([r["gex"] for r in dd_])) / 1e9 if dd_ else None,
                        "vix": float(np.nanmean([r["vix"] for r in dd_])) if dd_ else None,
                        "vixr": float(np.nanmean([r["vixr"] for r in dd_])) if dd_ else None,
                        "adr": float(np.nanmean([r["adr"] for r in dd_])) if dd_ else None,
                        "adrx": float(np.nanmean([r["adrx"] for r in dd_])) if dd_ else None,
                        "onr": float(np.nanmean([r["onr"] for r in dd_])) if dd_ else None})
        mon = [r for r in mon if r["m"] <= END[:7]]
        df = pd.DataFrame(mon)
        corr = {v: spearman(df.net, df[v]) for v in ("gex", "vix", "vixr", "adr", "adrx", "onr")}
        out["when"][s] = {"monthly": mon, "spearman_net_vs": corr}
        # in-sample (2024) bucket means: favoured vs opposite, per hypothesis (descriptive)
        bk = {}
        for i, h in enumerate(HYP, 1):
            for lab, key in (("fav", f"G{i}"), ("opp", f"G{i}'")):
                tt = [t for t in V[key]]
                bk[f"{h}_{lab}"] = {"all_n": len(tt), "all_mean": round(float(np.mean([t["usd"] for t in tt])), 1) if tt else None,
                                    "oos_n": len(oos(tt)), "oos_mean": round(float(np.mean([t["usd"] for t in oos(tt)])), 1) if oos(tt) else None}
        out["setups"][s] = {"is2024": stats([t for t in T if t["m"] < OOS0], 52, 12), "buckets": bk}
        U_oos = oos(V["U"])
        for v in ["U"] + [f"G{i}" for i in range(1, 9)] + ["WF"]:
            G = oos(V[v])
            row = stats(G, W_oos, M_oos)
            row["spans"] = {sp: stats([t for t in G if a <= t["m"] <= b], 1, span_m[sp]) for sp, (a, b) in SPANS.items()}
            row["is2024"] = stats([t for t in V[v] if t["m"] < OOS0], 52, 12) if v != "WF" else None
            row["b25"] = eval_sim(G, oos_sess, 1500, 1000)
            row["b50"] = eval_sim(G, oos_sess, 3000, 2000)
            seed = sum(map(ord, f"{s}:{v}"))           # per-variant seed: p does not depend on run order
            row["p_dir"] = round(p_dir(G, rng=np.random.default_rng(seed)), 5)
            row["p_gate"] = round(p_gate(G, U_oos, rng=np.random.default_rng(seed + 1)), 4) if v != "U" else None
            if lit is not None:
                gd = sorted(set(t["day"] for t in G if t["day"] <= lit_last))
                row["no_bot_day_pct"] = round(100 * sum(1 for d in gd if d not in lit) / len(gd), 1) if gd else None
            out["variants"][f"{s}:{v}"] = row
            if v != "U":
                pvals.append((f"{s}:{v}", row["p_dir"]))
    adj = holm([p for _, p in pvals])
    for (k, _), a in zip(pvals, adj):
        out["variants"][k]["p_holm"] = round(a, 4)
    for k, r in out["variants"].items():
        if k.endswith(":U"):
            r["survivor"] = None
            continue
        sp = r["spans"]
        r["survivor"] = bool(r["n"] >= 40 and (r["pf"] or 0) >= 1.30 and all(sp[x]["net"] > 0 for x in SPANS)
                             and r["stress"] > 0 and r["p_holm"] < 0.05 and (r["p_gate"] or 1) < 0.10)
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    return out


def show(out):
    print(f"OOS {out['oos_from']}..{out['window'][1]}  sessions {out['oos_sessions']}")
    print("variant | n | /wk | win | PF | net | $/mo | maxDD | stress | 2025 | 26H1 | 26H2 | b25 p10/f10 p30/f30 | b50 p30/f30 | p_dir | holm | p_gate | noBot% | 2024 IS net/PF | SURV")
    for k, r in out["variants"].items():
        sp = r["spans"]
        is_ = r.get("is2024") or {}
        print(f"{k} | {r['n']} | {r['tpw']} | {r['win']} | {r['pf']} | {r['net']} | {r['pm']} | {r['dd']} | {r['stress']} | "
              f"{sp['2025']['net']} | {sp['2026H1']['net']} | {sp['2026H2']['net']} | "
              f"{r['b25'].get('pass10')}/{r['b25'].get('fail10')} {r['b25'].get('pass30')}/{r['b25'].get('fail30')} | "
              f"{r['b50'].get('pass30')}/{r['b50'].get('fail30')} st{r['b25'].get('stuck30')} | {r['p_dir']} | {r.get('p_holm')} | {r.get('p_gate')} | "
              f"{r.get('no_bot_day_pct')} | {is_.get('net')}/{is_.get('pf')} | {r['survivor']}")


if __name__ == "__main__":
    show(main())
