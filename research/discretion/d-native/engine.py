"""d-native trade engine: one simulator for the template AND the native rulebooks (partials, breakeven, trailing, time stops,
re-entry exits, stop / limit entries, multi-day 'first profitable open'). Research only. Rules: PREREG.md (commit 3e9e3aa4).

A spec is RELATIVE to the signal bar i (decision at its close, ref = close[i]) and to its side, so the placebo can move it to a
random side / another day exactly like tools/quant/harness.placebo does:
  ent   ('mkt',) | ('stop', e_off, valid_bars) | ('limit', e_off, valid_bars)   order price = ref + side * e_off
  stop_d  stop price = ref - side * stop_d (> 0)
  tg    [(kind, value, frac)]  kind 'pts' (ref + side*value) or 'R' (fill + side*value*actual risk); frac None = the rest
  be_R  move the stop to the fill price once price has gone be_R x risk in favour (effective next bar)
  trail ('bucket', N): after each completed N-minute bar (from 09:30) the stop goes 1 tick beyond the bar BEFORE it (if tighter)
  reent (lvl_d, N): level = ref - side*lvl_d; exit at the next open when an N-minute bar aligned to 10:30 closes back beyond it
  tstop minute of day: exit at the open of the first bar starting at / after it
  hold  ('eod',) | ('oops', max_days)
  size  ('risk', usd, cap) planned-entry-to-stop | ('qty', q)
  cut   no entry fill at / after this minute (default 15:30)
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

TICK, COMM, EOD = 0.25, 1.90, 955
_A = {}


def arrays(sym):
    if sym in _A:
        return _A[sym]
    b = H.load_bars(sym, "5m")
    T, O, Hh, L, C, SEG, MOD, DAY = H.arrays(sym)
    rng = pd.Series(Hh - L)
    med = rng.rolling(20).median().shift(1).to_numpy()
    n = len(T)
    # EOD index per bar: last bar of the same trading day starting before 15:55 (and not in the 18:00+ evening part)
    eod = np.full(n, -1, np.int64)
    starts = np.r_[0, np.flatnonzero(np.diff(DAY)) + 1, n]
    for a, z in zip(starts[:-1], starts[1:]):
        m = MOD[a:z]
        ok = np.flatnonzero((m < EOD) & (m < 18 * 60) & (m >= 0))
        # bars of the evening part (>= 18:00) come first in a trading day; RTH bars are mod < 16:55
        ok = ok[m[ok] < 17 * 60]
        e = a + int(ok[-1]) if len(ok) else z - 1
        eod[a:z] = e
    rth = b["rth"].to_numpy()
    _A[sym] = dict(T=T, O=O, H=Hh, L=L, C=C, SEG=SEG, MOD=MOD, DAY=DAY, MED=med, EOD=eod, RTH=rth, n=n, pv=H.pv_of(sym))
    return _A[sym]


def sim_one(s, A):
    T, O, Hh, L, C, SEG, MOD, DAY = A["T"], A["O"], A["H"], A["L"], A["C"], A["SEG"], A["MOD"], A["DAY"]
    n, pv = A["n"], A["pv"]
    i, d = int(s["i"]), int(s["side"])
    if i < 0 or i >= n - 2:
        return None
    ref = C[i]
    ent = s.get("ent", ("mkt",))
    cut = s.get("cut", 930)
    slip = TICK
    j = None
    if ent[0] == "mkt":
        j = i + 1
        if SEG[j] != SEG[i] or DAY[j] != DAY[i]:
            return None
        planned = ref
        fill0 = O[j]
        fill = fill0 + d * slip
        tgt_on_fill = True
    else:
        P = ref + d * ent[1]
        planned = P
        for k in range(i + 1, min(i + 1 + int(ent[2]), n - 1)):
            if DAY[k] != DAY[i] or SEG[k] != SEG[i] or MOD[k] >= cut:
                break
            if ent[0] == "stop":
                if (d == 1 and Hh[k] >= P) or (d == -1 and L[k] <= P):
                    fill0 = max(P, O[k]) if d == 1 else min(P, O[k])
                    extra = slip if (np.isfinite(A["MED"][k]) and Hh[k] - L[k] >= 2 * A["MED"][k]) else 0.0
                    fill = fill0 + d * (slip + extra)
                    j = k
                    break
            else:
                if (d == 1 and L[k] <= P - TICK) or (d == -1 and Hh[k] >= P + TICK):
                    fill0 = min(P, O[k]) if d == 1 else max(P, O[k])
                    fill = fill0 + d * slip
                    j = k
                    break
        if j is None:
            return None
        tgt_on_fill = False
    if j + 1 >= n or SEG[j + 1] != SEG[j]:
        return None
    if ent[0] == "mkt" and cut <= MOD[j] < 18 * 60:
        return None
    SP = ref - d * s["stop_d"]
    if (fill0 - SP) * d <= 0:
        return None
    risk0 = abs(planned - SP)
    if risk0 < TICK:
        return None
    sz = s.get("size", ("risk", 250.0, 40))
    if sz[0] == "risk":
        q = int(max(1, min(sz[2], math.floor(sz[1] / (risk0 * pv)))))
    else:
        q = int(sz[1])
    R = abs(fill0 - SP)
    # targets
    tgs, left = [], q
    for kind, val, frac in s.get("tg", []):
        px = ref + d * val if kind == "pts" else fill0 + d * val * R
        if (px - fill0) * d <= 0:
            return None
        if frac is None:
            nq = left
        else:
            nq = int(math.floor(q * frac))
            if q == 1:
                nq = 0
        nq = min(nq, left)
        left -= nq
        if nq > 0:
            tgs.append([px, nq])
    hold = s.get("hold", ("eod",))
    end = A["EOD"][j]
    if hold[0] == "oops":
        dj = DAY[j]
        days_seen = 0
        k = j
        end = None
        oops_opens = []
        while k < n - 1:
            k += 1
            if DAY[k] != DAY[k - 1]:
                days_seen += 1
                if days_seen > hold[1]:
                    break
            if SEG[k] != SEG[j]:
                end = k - 1
                break
            if MOD[k] == 570 and DAY[k] != dj:
                oops_opens.append(k)
            if days_seen == hold[1] and k == A["EOD"][k]:
                end = k
                break
        if end is None:
            end = min(k, n - 1)
        oops = set(oops_opens)
    else:
        oops = set()
    # roll seam
    segs = SEG[j:end + 1]
    if (segs != SEG[j]).any():
        end = j + int(np.argmax(segs != SEG[j])) - 1
    be_R, trail, reent, tstop = s.get("be_R"), s.get("trail"), s.get("reent"), s.get("tstop")
    lvl = ref - d * reent[0] if reent else None
    rem = q
    pnl_pts_q = 0.0
    mae = 0.0
    be_done = False
    why = "EOD"
    k_exit = end
    k = j
    while k <= end and rem > 0:
        # time stop / oops exit at the open
        if k > j and ((tstop is not None and MOD[k] >= tstop and MOD[k] < 18 * 60) or (k in oops and (O[k] - fill0) * d > 0)):
            px = O[k] - d * slip
            pnl_pts_q += (px - fill) * d * rem
            rem = 0
            why, k_exit = ("TIME" if k not in oops else "OOPS"), k
            break
        first = (k == j)
        lo, hi = L[k], Hh[k]
        mae = min(mae, (lo - fill0) if d == 1 else (fill0 - hi))
        # stop first
        if (d == 1 and lo <= SP) or (d == -1 and hi >= SP):
            px = SP if first else (min(SP, O[k]) if d == 1 else max(SP, O[k]))
            px -= d * slip
            pnl_pts_q += (px - fill) * d * rem
            rem = 0
            why, k_exit = "STOP", k
            break
        if not first or tgt_on_fill:
            for tg in tgs:
                if tg[1] == 0:
                    continue
                px = tg[0]
                if (d == 1 and hi >= px) or (d == -1 and lo <= px):
                    fp = px if first else (max(px, O[k]) if d == 1 else min(px, O[k]))
                    fp -= d * slip
                    pnl_pts_q += (fp - fill) * d * tg[1]
                    rem -= tg[1]
                    tg[1] = 0
                    why, k_exit = "TARGET", k
            if rem == 0:
                break
        # end-of-bar updates (effective next bar)
        if be_R is not None and not be_done:
            fav = (hi - fill0) if d == 1 else (fill0 - lo)
            if fav >= be_R * R:
                be_done = True
                SP = max(SP, fill0) if d == 1 else min(SP, fill0)
        if trail is not None and MOD[k] >= 570:
            N = trail[1]
            m = N // 5
            if (MOD[k] + 5 - 570) % N == 0 and k - 2 * m + 1 >= 0:
                a0 = k - 2 * m + 1
                if MOD[a0] == MOD[k] + 5 - 2 * N and DAY[a0] == DAY[k] and MOD[a0] >= 570:
                    if d == 1:
                        SP = max(SP, L[a0:a0 + m].min() - TICK)
                    else:
                        SP = min(SP, Hh[a0:a0 + m].max() + TICK)
        if reent is not None and k < end and MOD[k] >= 630:
            N = reent[1]
            if (MOD[k] + 5 - 630) % N == 0 and (C[k] - lvl) * d < 0:
                px = O[k + 1] - d * slip
                pnl_pts_q += (px - fill) * d * rem
                rem = 0
                why, k_exit = "REENTRY", k + 1
                break
        k += 1
    if rem > 0:
        px = C[end] - d * slip
        pnl_pts_q += (px - fill) * d * rem
        k_exit = end
        why = "EOD" if why == "EOD" else why
    usd = pnl_pts_q * pv - COMM * q
    return (int(T[j]), int(T[k_exit]) + 300, d, fill, usd, q, risk0, usd / (risk0 * pv * q), why, mae)


COLS = ["entry_t", "exit_t", "side", "entry", "usd", "qty", "risk_pts", "r", "reason", "mae"]


def simulate(specs, sym):
    A = arrays(sym)
    rows = [r for r in (sim_one(s, A) for s in specs) if r is not None]
    tr = pd.DataFrame(rows, columns=COLS)
    if len(tr):
        et = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
        tr["day"] = (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
        tr = tr.sort_values("entry_t").reset_index(drop=True)
    else:
        tr["day"] = pd.Series(dtype="datetime64[ns]")
    return tr


def placebo(specs, sym, n=200, mode="direction", seed=7):
    """harness.placebo nulls on this engine: random side at the same bars, or the same time of day on a random other day within
    +-20 calendar days (same RTH/ETH). Specs are relative, so stops / targets / order offsets travel as distances."""
    A = arrays(sym)
    T, RTH = A["T"], A["RTH"]
    rng = np.random.default_rng(seed)
    act = float(simulate(specs, sym)["usd"].sum()) if specs else 0.0
    ii = np.array([s["i"] for s in specs], np.int64)
    null = []
    for _ in range(n):
        p = [dict(s) for s in specs]
        if mode == "direction":
            sides = rng.choice([-1, 1], len(p))
            for s, x in zip(p, sides):
                s["side"] = int(x)
        else:
            j = ii.copy()
            todo = np.ones(len(p), bool)
            for _t in range(12):
                if not todo.any():
                    break
                k = rng.integers(1, 21, todo.sum()) * rng.choice([-1, 1], todo.sum())
                want = T[ii[todo]] + k * 86400
                cand = np.clip(np.searchsorted(T, want), 0, len(T) - 3)
                ok = (np.abs(T[cand] - want) <= 600) & (RTH[cand] == RTH[ii[todo]])
                idx = np.flatnonzero(todo)
                j[idx[ok]] = cand[ok]
                todo[idx[ok]] = False
            for s, x in zip(p, j):
                s["i"] = int(x)
        tr = simulate(p, sym)
        null.append(float(tr["usd"].sum()) if len(tr) else 0.0)
    null = np.array(null)
    return {"mode": mode, "actual": round(act, 2), "null_mean": round(float(null.mean()), 2),
            "null_p95": round(float(np.percentile(null, 95)), 2), "p": round(float((1 + (null >= act).sum()) / (n + 1)), 4), "n": n}
