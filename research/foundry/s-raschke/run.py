"""Foundry wave 3 lane s-raschke runner (paper research). Rules: PREREG.md (commit c256e589).

    python -X utf8 research/foundry/s-raschke/run.py [--placebo 200] [--jobs 3] [--only T1,F1]
Writes results.json, results.md, run.log, trades_*.csv next to this file. If the PC's full 1m history lands
(data/ltf/<SYM>NT_1m.csv via tools/data_pull_private.py), the 5m bars are rebuilt from it so ES gets 2021-25 too.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

RISK, QMAX = 250.0, 40
N_VARIANTS = 21
ENTRY_FROM, ENTRY_TO, FLAT = 570, 900, 955
SIM = {"one_at_a_time": True}
EVAL = {"50k": (3000.0, 2000.0, 40), "25k": (1500.0, 1000.0, 20)}
_ORIG = H.load_bars


# ------------------------------------------------------------------------------------------------ data
def use_full_history():
    got = {}
    for sym in ("NQ", "ES"):
        if not H.full_1m_path(sym):
            continue
        m = _ORIG(sym, "1m")
        g = m.groupby((m["t"] // 300) * 300)
        b = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                          "close": g["close"].last(), "volume": g["volume"].sum()})
        b["t"] = b.index.astype(np.int64)
        idx = pd.to_datetime(b["t"], unit="s", utc=True).dt.tz_convert(H.ET)
        b = b.set_index(pd.DatetimeIndex(idx))
        got[sym] = H._frame(b, sym, H._rolls_full(sym))
    if got:
        def lb(s, tf="5m"):
            if tf == "5m" and H.data_sym(s) in got:
                return got[H.data_sym(s)]
            return _ORIG(s, tf)
        H.load_bars = lb
        H._ARR.clear()
    return sorted(got)


_CACHE = {}


def rth5(sym):
    if ("r5", sym) not in _CACHE:
        b = H.load_bars(sym, "5m")
        _CACHE[("r5", sym)] = b[b.rth].copy()
    return _CACHE[("r5", sym)]


def rth_bars(sym, minutes):
    r = rth5(sym)
    k = (r["mod"] - 570) // minutes
    g = r.groupby([r["day"], k])
    out = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
                t0=("t", "first"), t_last=("t", "last"), mod0=("mod", "first"))
    out["t_end"] = out["t_last"] + 300
    return out.reset_index()


def daily_rth(sym):
    if ("d", sym) not in _CACHE:
        r = rth5(sym)
        d = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"),
                                 n=("t", "size"))
        _CACHE[("d", sym)] = d[d["n"] >= 12].copy()
    return _CACHE[("d", sym)]


def day_slices(sym):
    """day -> (T, O, H, L, MOD) arrays of that day's RTH 5m bars."""
    if ("ds", sym) not in _CACHE:
        r = rth5(sym)
        out = {}
        for day, g in r.groupby("day"):
            out[day] = (g["t"].to_numpy(np.int64), g["high"].to_numpy(float), g["low"].to_numpy(float), g["mod"].to_numpy())
        _CACHE[("ds", sym)] = out
    return _CACHE[("ds", sym)]


def flat_at(day, mod=FLAT):
    return int(pd.Timestamp(day).tz_localize(H.ET).value // 10**9 + 60 * mod)


def wilder(x, n):
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    for i in range(n, len(x)):
        out[i] = out[i - 1] + (x[i] - out[i - 1]) / n
    return out


def adx(df, n):
    h, l, c = df["high"].to_numpy(float), df["low"].to_numpy(float), df["close"].to_numpy(float)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.c_[h - l, np.abs(h - pc), np.abs(l - pc)], axis=1)
    up, dn = h - np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]] - l
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr[0], pdm[0], mdm[0] = h[0] - l[0], 0, 0
    atr = wilder(tr, n)
    pdi = 100 * wilder(pdm, n) / atr
    mdi = 100 * wilder(mdm, n) / atr
    dx = 100 * np.abs(pdi - mdi) / (pdi + mdi)
    a = np.full(len(dx), np.nan)
    ok = np.flatnonzero(~np.isnan(dx))
    if len(ok) >= n:
        a[ok[0]:] = wilder(dx[ok[0]:], n)
    return a, pdi, mdi


def qty(sym, dist):
    if not dist > 0:
        return 0
    return int(min(QMAX, max(1, math.floor(RISK / (dist * H.pv_of(sym))))))


def frame(rows):
    cols = ["time", "side", "stop", "target", "exit_time", "qty"]
    return pd.DataFrame(rows, columns=cols) if rows else pd.DataFrame(columns=cols)


def fill_after(T, Hh, L, MOD, i0, side, trig):
    """First bar >= i0 (entry window) trading through trig -> index of the NEXT bar (the fill bar) or None."""
    for i in range(i0, len(T) - 1):
        if MOD[i] >= ENTRY_TO:
            return None
        if (side == 1 and Hh[i] >= trig) or (side == -1 and L[i] <= trig):
            return i + 1 if MOD[i + 1] < FLAT else None
    return None


# ------------------------------------------------------------------------------------------------ strategies
def taylor(sym, k=2, hold=True):
    d = daily_rth(sym)
    days, h, l = list(d.index), d["h"].to_numpy(), d["l"].to_numpy()
    S, tk = day_slices(sym), H.tick_of(sym)
    rows = []
    for s in range(1, len(d) - 1 - k):
        b = s + k                                      # buy / short-sell day
        if b >= len(d) - 1:
            break
        if h[s] > h[s - 1] and h[s] > h[s + 1]:
            side, lvl = 1, l[b - 1]
        elif l[s] < l[s - 1] and l[s] < l[s + 1]:
            side, lvl = -1, h[b - 1]
        else:
            continue
        T, Hh, L, MOD = S[days[b]]
        # undercut (overshoot) first, then back through the level
        under = np.flatnonzero((L < lvl) if side == 1 else (Hh > lvl))
        if not len(under) or MOD[under[0]] >= ENTRY_TO:
            continue
        u = under[0]
        trig = lvl + tk if side == 1 else lvl - tk
        # the bar that made the undercut may also be the bar that reclaims: require a LATER bar
        f = fill_after(T, Hh, L, MOD, u + 1, side, trig)
        if f is None:
            continue
        ext = L[:f].min() if side == 1 else Hh[:f].max()
        stop = ext - tk if side == 1 else ext + tk
        ex = flat_at(days[b + 1]) if hold else flat_at(days[b])
        rows.append((int(T[f]), side, stop, np.nan, ex, qty(sym, abs(trig - stop))))
    return frame(rows)


def first_cross(sym, minutes=15, slow_n=16):
    b = rth_bars(sym, minutes)
    c = b["close"]
    fast = (c.rolling(3).mean() - c.rolling(10).mean()).to_numpy()
    slow = pd.Series(fast).rolling(slow_n).mean().to_numpy()
    hi, lo = b["high"].to_numpy(float), b["low"].to_numpy(float)
    day, mod0 = b["day"].to_numpy(), b["mod0"].to_numpy()
    t0, tend = b["t0"].to_numpy(np.int64), b["t_end"].to_numpy(np.int64)
    r = rth5(sym)
    T5, H5, L5, M5 = r["t"].to_numpy(np.int64), r["high"].to_numpy(float), r["low"].to_numpy(float), r["mod"].to_numpy()
    tk = H.tick_of(sym)
    rows = []
    state, side, cross_t, pb_t = 0, 0, -1, -1       # 0 idle, 1 armed, 2 in pullback
    for t in range(1, len(b) - 1):
        if np.isnan(slow[t]) or np.isnan(slow[t - 1]):
            continue
        if slow[t - 1] <= 0 < slow[t]:
            state, side, cross_t = 1, 1, t
            continue
        if slow[t - 1] >= 0 > slow[t]:
            state, side, cross_t = 1, -1, t
            continue
        if state == 1 and ((side == 1 and fast[t] <= slow[t]) or (side == -1 and fast[t] >= slow[t])):
            state, pb_t = 2, t
            continue
        if state == 2 and ((side == 1 and fast[t] > fast[t - 1]) or (side == -1 and fast[t] < fast[t - 1])):
            if day[t + 1] != day[t] or mod0[t + 1] >= ENTRY_TO:
                continue                                # wait for a bar whose next bar is inside the window
            trig = hi[t] + tk if side == 1 else lo[t] - tk
            stop = lo[pb_t:t + 1].min() - tk if side == 1 else hi[pb_t:t + 1].max() + tk
            tgt = hi[cross_t:pb_t + 1].max() if side == 1 else lo[cross_t:pb_t + 1].min()
            if (side == 1 and tgt <= trig) or (side == -1 and tgt >= trig):
                state = 0
                continue
            i0, i1 = np.searchsorted(T5, t0[t + 1]), np.searchsorted(T5, tend[t + 1])
            hit = (H5[i0:i1] >= trig) if side == 1 else (L5[i0:i1] <= trig)
            if hit.any():
                i = i0 + int(np.argmax(hit))
                if i + 1 < len(T5) and M5[i + 1] < FLAT and r["day"].iat[i + 1] == day[t]:
                    rows.append((int(T5[i + 1]), side, stop, tgt, flat_at(day[t]), qty(sym, abs(trig - stop))))
                    state = 0
            # not hit: the setup stays in pullback; the next up-turn bar re-arms the trigger
    return frame(rows)


def holy_grail(sym, minutes=60, thr=30.0):
    b = rth_bars(sym, minutes)
    a, pdi, mdi = adx(b, 14)
    e = b["close"].ewm(span=20, adjust=False).mean().to_numpy()
    hi, lo = b["high"].to_numpy(float), b["low"].to_numpy(float)
    day, mod0 = b["day"].to_numpy(), b["mod0"].to_numpy()
    t0, tend = b["t0"].to_numpy(np.int64), b["t_end"].to_numpy(np.int64)
    r = rth5(sym)
    T5, H5, L5, M5, D5 = r["t"].to_numpy(np.int64), r["high"].to_numpy(float), r["low"].to_numpy(float), r["mod"].to_numpy(), r["day"].to_numpy()
    tk = H.tick_of(sym)
    rows = []
    for t in range(22, len(b) - 1):
        if not (a[t - 1] > thr and a[t - 1] > a[t - 2]):
            continue
        if day[t + 1] != day[t] or mod0[t + 1] >= ENTRY_TO:
            continue
        if pdi[t - 1] > mdi[t - 1] and lo[t] <= e[t]:
            side, trig, stop, tgt = 1, hi[t] + tk, lo[t] - tk, hi[t - 20:t].max()
            if tgt <= trig:
                continue
        elif mdi[t - 1] > pdi[t - 1] and hi[t] >= e[t]:
            side, trig, stop, tgt = -1, lo[t] - tk, hi[t] + tk, lo[t - 20:t].min()
            if tgt >= trig:
                continue
        else:
            continue
        i0, i1 = np.searchsorted(T5, t0[t + 1]), np.searchsorted(T5, tend[t + 1])
        hit = (H5[i0:i1] >= trig) if side == 1 else (L5[i0:i1] <= trig)
        if hit.any():
            i = i0 + int(np.argmax(hit))
            if i + 1 < len(T5) and M5[i + 1] < FLAT and D5[i + 1] == day[t]:
                rows.append((int(T5[i + 1]), side, stop, tgt, flat_at(day[t]), qty(sym, abs(trig - stop))))
    return frame(rows)


def turtle_soup(sym, n=20, plus_one=False):
    d = daily_rth(sym)
    days, h, l, c = list(d.index), d["h"].to_numpy(), d["l"].to_numpy(), d["c"].to_numpy()
    S, tk = day_slices(sym), H.tick_of(sym)
    gap = 3 if plus_one else 4
    rows = []
    for i in range(n, len(d) - 5):
        lo_j = i - n + int(np.argmin(l[i - n:i]))
        hi_j = i - n + int(np.argmax(h[i - n:i]))
        plo, phi = l[lo_j], h[hi_j]
        for side in (1, -1):
            j = lo_j if side == 1 else hi_j
            lvl = plo if side == 1 else phi
            if i - j < gap:
                continue
            if plus_one:
                if not ((side == 1 and c[i] <= lvl) or (side == -1 and c[i] >= lvl)):
                    continue
                e = i + 1
                T, Hh, L, MOD = S[days[e]]
                trig = lvl + tk if side == 1 else lvl - tk
                f = fill_after(T, Hh, L, MOD, 0, side, trig)
                if f is None:
                    continue
                ext = min(l[i], L[:f].min()) if side == 1 else max(h[i], Hh[:f].max())
            else:
                e = i
                T, Hh, L, MOD = S[days[e]]
                br = np.flatnonzero((L < lvl) if side == 1 else (Hh > lvl))
                if not len(br) or MOD[br[0]] >= ENTRY_TO:
                    continue
                trig = lvl + tk if side == 1 else lvl - tk
                f = fill_after(T, Hh, L, MOD, br[0] + 1, side, trig)
                if f is None:
                    continue
                ext = L[:f].min() if side == 1 else Hh[:f].max()
            stop = ext - tk if side == 1 else ext + tk
            if e + 4 >= len(d):
                continue
            rows.append((int(T[f]), side, stop, np.nan, flat_at(days[e + 4]), qty(sym, abs(trig - stop))))
    return frame(rows)


# id, name, source, fn, main kwargs, (down, up), holds overnight
STRATS = [
    ("T1", "Taylor 3-day cycle buy / short-sell day, held to the sell day", "Taylor 1950 Book Method as mechanised by Raschke",
     lambda s, p: taylor(s, p, True), 2, (1, 3), True),
    ("T1i", "Taylor buy / short-sell day, day-flat", "Taylor 1950 Book Method as mechanised by Raschke",
     lambda s, p: taylor(s, p, False), 2, (1, 3), False),
    ("F1", "Raschke 3-10 First Cross, 15m", "Raschke 3-10 oscillator (Raschke & Connors lineage; LBR Group)",
     lambda s, p: first_cross(s, 15, p), 16, (14, 18), False),
    ("F2", "Raschke 3-10 First Cross, 60m", "Raschke 3-10 oscillator (Raschke & Connors lineage; LBR Group)",
     lambda s, p: first_cross(s, 60, p), 16, (14, 18), False),
    ("H1", "Holy Grail 60m (ADX14 > 30 rising, EMA20 touch)", "Connors & Raschke, Street Smarts (1995)",
     lambda s, p: holy_grail(s, 60, p), 30.0, (25.0, 35.0), False),
    ("S1", "Turtle Soup daily, held 4 days", "Connors & Raschke, Street Smarts (1995)",
     lambda s, p: turtle_soup(s, p, False), 20, (15, 25), True),
    ("S2", "Turtle Soup Plus One daily, held 4 days", "Connors & Raschke, Street Smarts (1995)",
     lambda s, p: turtle_soup(s, p, True), 20, (15, 25), True),
]


# ------------------------------------------------------------------------------------------------ metrics
def per_period(tr, sym):
    st = H.stats(tr, sym=sym)
    f = lambda v: None if (v is None or (isinstance(v, float) and (np.isnan(v) or np.isinf(v)))) else float(v)
    out = []
    for name, _, _ in H.PERIODS:
        if st.empty or name not in st.index or st.loc[name, "trades"] == 0:
            out.append({"name": name, "trades": 0, "per_week": 0, "pf": None, "net": 0, "usd_month": 0, "max_dd": 0, "win_pct": None})
            continue
        r = st.loc[name]
        out.append({"name": name, "trades": int(r["trades"]), "per_week": f(r["tr_wk"]), "pf": f(r["PF"]), "net": f(r["net$"]),
                    "usd_month": f(r["$/mo"]), "max_dd": f(r["maxDD$"]), "win_pct": f(r["win%"])})
    return out, st


def eval_odds(tr, sym, n=2000, horizon=120, seed=11):
    res = {}
    rng = np.random.default_rng(seed)
    for key, (target, dd, cap) in EVAL.items():
        t = tr.copy()
        if len(t):
            q = np.minimum(t["qty"].to_numpy(float), cap)
            t["usd"] = t["usd"] / t["qty"] * q
        d = H.daily(t, sym=sym).to_numpy()
        passes, days = 0, []
        for _ in range(n):
            x = d[rng.integers(0, len(d), horizon)]
            bal = peak = 0.0
            for k, v in enumerate(x):
                bal += v
                peak = max(peak, bal)
                if bal >= target:
                    passes += 1; days.append(k + 1); break
                if bal <= min(peak - dd, 100.0):
                    break
        res[key] = (round(passes / n, 3), float(np.median(days)) if days else None)
    return {"p50k": res["50k"][0], "days50k": res["50k"][1], "p25k": res["25k"][0], "days25k": res["25k"][1]}


def month_share(tr):
    if not len(tr) or tr["usd"].sum() <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tr["usd"].sum()), 3)


def combined(tr, a, z):
    if not len(tr):
        return None, 0.0
    d = pd.to_datetime(tr["day"])
    x = tr.loc[(d >= a) & (d <= z), "usd"].to_numpy(float)
    return (H._pf(x) if len(x) else None), float(x.sum())


def resize(sig, sym):
    """Size follows the stop from the REAL fill (open of the fill bar), not the trigger: $250 risk."""
    if not len(sig):
        return sig
    T, O, *_ = H.arrays(sym)
    i = np.clip(np.searchsorted(T, sig["time"].to_numpy(np.int64)), 0, len(T) - 1)
    o = O[i]
    side, stop = sig["side"].to_numpy(int), sig["stop"].to_numpy(float)
    dist = (o - stop) * side
    s = sig.copy()
    s["qty"] = [qty(sym, x) for x in dist]
    return s[dist > 0].reset_index(drop=True)


def run_one(idx):
    spec = STRATS[idx]
    sid, name, src, fn, main, neigh, overnight = spec
    t0 = time.time()
    use_full_history()
    sig = {"main": resize(fn("NQ", main), "NQ"), "down": resize(fn("NQ", neigh[0]), "NQ"), "up": resize(fn("NQ", neigh[1]), "NQ"),
           "es": resize(fn("ES", main), "ES")}
    tr = {k: H.simulate(v, "ES" if k == "es" else "NQ", **SIM) for k, v in sig.items()}
    for k, t in tr.items():
        t.to_csv(os.path.join(HERE, f"trades_{sid}_{k}.csv"), index=False)
    periods, st = per_period(tr["main"], "NQ")
    extra = {k: per_period(tr[k], "ES" if k == "es" else "NQ")[0] for k in ("down", "up", "es")}
    m = sig["main"]
    pside = H.placebo(m, "NQ", ARGS.placebo, "direction", sim_kw=SIM) if len(m) else {"p": 1.0}
    ptime = H.placebo(m, "NQ", ARGS.placebo, "time", sim_kw=SIM) if len(m) else {"p": 1.0}
    dly = H.daily(tr["main"], sym="NQ")
    ds = H.deflated_sharpe(dly, N_VARIANTS)
    corr = H.corr_with_current(dly)
    ms = month_share(tr["main"])
    ev = eval_odds(tr["main"], "NQ")
    allp = st.loc["ALL"] if (not st.empty and "ALL" in st.index) else None
    wk = float(allp["tr_wk"]) if allp is not None else 0.0
    es21 = extra["es"][0]
    why = []
    for p in periods:
        if not (p["net"] > 0 and p["pf"] is not None and p["pf"] >= H.SURVIVE_PF):
            why.append(f"{p['name']} PF {p['pf'] if p['pf'] is None else round(p['pf'], 2)} net {p['net']:+.0f}")
    if pside["p"] >= 0.05: why.append(f"placebo side p {pside['p']:.3f}")
    if ptime["p"] >= 0.05: why.append(f"placebo time p {ptime['p']:.3f}")
    if not ((ds.get("dsr") or 0) >= 0.95): why.append(f"DSR {ds.get('dsr')}")
    if es21["trades"] == 0: why.append("ES Apr-Dec 2025: no trades")
    elif not es21["net"] > 0: why.append(f"ES Apr-Dec 2025 net {es21['net']:+.0f}")
    for k, pv in (("down", neigh[0]), ("up", neigh[1])):
        if not extra[k][0]["net"] > 0: why.append(f"neighbour {pv} 2021-25 net {extra[k][0]['net']:+.0f}")
    if ms is None or ms > 0.40: why.append(f"top month share {ms}")
    pf21 = periods[0]["pf"]
    pf26, _ = combined(tr["main"], "2026-01-01", H.END)
    watch = (all(p["net"] > 0 for p in periods) and pf21 is not None and pf21 >= 1.10 and pf26 is not None and pf26 >= 1.10
             and min(pside["p"], ptime["p"]) < 0.10 and extra["down"][0]["net"] > 0 and extra["up"][0]["net"] > 0)
    verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")
    prop = ("needs overnight / multi-day holds: no MFFU account allows them (every MFFU account auto-closes 16:10 ET)"
            if overnight else "fits every MFFU account (day-flat 15:55 ET)")
    res = {"id": sid, "name": name, "source": src, "family": "s-raschke", "data": "NQ / ES 5m RTH (daily / 15m / 60m built from 5m), 5m fills",
           "params": {"main": main}, "neighbours": {"down": {"param": neigh[0], "periods": extra["down"]},
                                                    "up": {"param": neigh[1], "periods": extra["up"]}},
           "variants": 3, "periods": periods,
           "all": {"trades": int(allp["trades"]) if allp is not None else 0, "per_week": wk,
                   "pf": float(allp["PF"]) if allp is not None else None, "net": float(allp["net$"]) if allp is not None else 0},
           "pf_2026": pf26, "es": {"periods": extra["es"]},
           "placebo_p_side": pside["p"], "placebo_p_time": ptime["p"], "dsr": ds.get("dsr"), "dsr_detail": ds,
           "month_share_max": ms, "eval": ev, "corr_live": corr, "prop_note": prop,
           "verdict": verdict, "why": "; ".join(why) if why else "passes every gauntlet line", "secs": round(time.time() - t0)}
    log = [f"== {sid} {name}", H.report(tr["main"], title=f"{sid} NQ main {main}", sym="NQ"),
           H.report(tr["es"], title=f"{sid} ES main", sym="ES"),
           f"neighbours {extra['down'][0]} / {extra['up'][0]}\nplacebo side {pside}\nplacebo time {ptime}\nDSR {ds}\n"
           f"corr {corr}\nmonth share {ms}\neval {ev}\nVERDICT {verdict}: {res['why']}"]
    return res, "\n".join(log)


def fmt(p):
    pf = "-" if p["pf"] is None else f"{p['pf']:.2f}"
    return f"{pf} / {p['net']:+,.0f} / {p['usd_month']:+,.0f}"


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--placebo", type=int, default=200)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only", default="")
    ARGS = ap.parse_args()
    specs = [i for i, s in enumerate(STRATS) if not ARGS.only or s[0] in ARGS.only.split(",")]
    with Pool(ARGS.jobs, initializer=_init, initargs=(ARGS,)) as pool:
        out = pool.map(run_one, specs, chunksize=1)
    res = [r for r, _ in out]
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    open(os.path.join(HERE, "run.log"), "w").write("\n\n".join(l for _, l in out))
    lines = ["| id | row | tr/wk | 2021-25 | 2026H1 | Jul-Oct16 | FRESH | ES Apr-Dec25 | placebo side/time | DSR | max DD 21-25 | verdict |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        es = r["es"]["periods"][0]
        lines.append(f"| {r['id']} | main {r['params']['main']} | {r['all']['per_week']:.2f} | " + " | ".join(fmt(p) for p in r["periods"]) +
                     f" | {es['net']:+,.0f} ({es['trades']}) | {r['placebo_p_side']:.3f} / {r['placebo_p_time']:.3f} | {r['dsr']} | "
                     f"{r['periods'][0]['max_dd']:,.0f} | {r['verdict']} |")
        for k in ("down", "up"):
            lines.append(f"| {r['id']} | nb {r['neighbours'][k]['param']} | | " + " | ".join(fmt(p) for p in r["neighbours"][k]["periods"]) + " | | | | | |")
    md = "cells = PF / net $ / $ a month ($250 risk a trade, costs in)\n\n" + "\n".join(lines) + "\n"
    open(os.path.join(HERE, "results.md"), "w").write(md)
    print(md)
    for r in res:
        print(r["id"], r["verdict"], r["why"], r["eval"], r["corr_live"], r["month_share_max"])


def _init(a):
    global ARGS
    ARGS = a


ARGS = None
if __name__ == "__main__":
    main()
