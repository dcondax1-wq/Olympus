"""research/kit/sim.py -- the one event simulator for research (paper only). Same fills as the 12-07 quant harness.

    tr = simulate(sig, "NQ")            # 5m bars from research.kit.bars, costs in
    tr = simulate(sig, bars=my_frame)   # any kit bar frame (synthetic bars in tests)

Fill rules (hand-checked in tests/test_research_kit.py):
  * market entry = open of the first bar starting >= signal time, + 1 tick slippage against you
  * stop checked BEFORE target when both are inside one bar
  * a gap through the stop fills at the bar open (worse than the stop), a gap through the target fills at the open (better)
  * every fill (entry and exit) pays slip_ticks; comm $ per micro round trip; $/pt per micro from bars.PV
  * default flat at the close of the last bar starting before eod_mod (16:55 ET; 955 = the bots' 15:55)
  * never across a roll seam: forced exit "ROLL"; no entry in the last bar before a seam
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import bars as B

ET = B.ET


def _ts(x):
    """epoch seconds from epoch / str / Timestamp (naive = ET)."""
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, float):
        return int(x)
    ts = pd.Timestamp(x)
    if ts.tzinfo is None:
        ts = ts.tz_localize(ET)
    return int(ts.timestamp())


def simulate(sig: pd.DataFrame, sym: str = "NQ", slip_ticks: int = B.SLIP_TICKS, comm: float = B.COMM,
             eod_mod: int = 16 * 60 + 55, one_at_a_time: bool = False, bars: pd.DataFrame | None = None) -> pd.DataFrame:
    """Event backtest on 5m bars.
    sig columns:
      time    : when the signal is KNOWN (epoch s, or ET timestamp/str). Market entry = open of the first bar starting >= time.
      side    : +1 long / -1 short
      stop    : stop PRICE, or stop_pts (distance from the fill) -- one of them required
      target  : target PRICE, or target_pts, or omitted/NaN (no target)
      exit_time (optional): flat at the open of the first bar starting >= exit_time. Default: EOD flat (see module doc).
      limit (optional): limit entry price instead of market; valid until limit_until (default: 12 bars)
      qty (optional, default 1 micro)
    Returns one row per filled trade: entry_t exit_t side entry exit stop target reason pts usd qty r risk_pts et day."""
    T, O, Hh, L, C, SEG, MOD, DAY = B.arrays_of(bars) if bars is not None else B.arrays(sym)
    pv = B.PV[sym]
    slip = slip_ticks * B.TICK
    n = len(T)
    s = sig.reset_index(drop=True)
    times = np.array([_ts(x) for x in s["time"]], np.int64)
    side = s["side"].to_numpy(int)
    get = lambda c: s[c].to_numpy(float) if c in s else np.full(len(s), np.nan)  # noqa: E731
    stop_p, stop_d, tgt_p, tgt_d = get("stop"), get("stop_pts"), get("target"), get("target_pts")
    lim, qty = get("limit"), (s["qty"].to_numpy(float) if "qty" in s else np.ones(len(s)))
    lim_until = np.array([_ts(x) for x in s["limit_until"]], np.int64) if "limit_until" in s else None
    xt = np.array([(_ts(x) if pd.notna(x) else -1) for x in s["exit_time"]], np.int64) if "exit_time" in s else None
    rows, busy = [], -1
    order = np.argsort(times, kind="stable")
    for k in order:
        i = int(np.searchsorted(T, times[k], side="left"))
        if i >= n - 1:
            continue
        if one_at_a_time and T[i] < busy:
            continue
        d = side[k]
        # ---- entry
        if not np.isnan(lim[k]):
            iz = int(np.searchsorted(T, lim_until[k], side="right")) if lim_until is not None else i + 12
            iz = min(iz, n)
            seg_ok = SEG[i:iz] == SEG[i]
            hit = (L[i:iz] <= lim[k]) if d == 1 else (Hh[i:iz] >= lim[k])
            hit &= seg_ok
            if not hit.any():
                continue
            i = i + int(np.argmax(hit))
            fill = (min(lim[k], O[i]) if d == 1 else max(lim[k], O[i])) + d * slip
            limit_bar = True
        else:
            fill = O[i] + d * slip
            limit_bar = False
        if i + 1 < n and SEG[i + 1] != SEG[i]:
            continue                                        # last bar before a roll seam: no entry
        ref = fill - d * slip
        sp = stop_p[k] if not np.isnan(stop_p[k]) else ref - d * stop_d[k]
        tp = tgt_p[k] if not np.isnan(tgt_p[k]) else (ref + d * tgt_d[k] if not np.isnan(tgt_d[k]) else np.nan)
        if (sp - ref) * d >= 0:
            continue                                        # stop on the wrong side of the fill: invalid
        # ---- exit window
        if xt is not None and xt[k] > 0:
            j_end = int(np.searchsorted(T, xt[k], side="left"))
            end_kind = "TIME"
        else:
            dd = DAY[i]
            j_end = int(np.searchsorted(DAY[i:], dd, side="right")) + i  # first bar of the next trading day
            while j_end - 1 > i and MOD[j_end - 1] >= eod_mod and MOD[j_end - 1] < 18 * 60:
                j_end -= 1
            end_kind = "EOD"
        j_end = min(max(j_end, i + 1), n)
        segs = SEG[i:j_end]
        if (segs != SEG[i]).any():
            j_end = i + int(np.argmax(segs != SEG[i]))
            end_kind = "ROLL"
        hi, lo = Hh[i:j_end], L[i:j_end]
        if d == 1:
            st_hit = lo <= sp
            tg_hit = hi >= tp if not np.isnan(tp) else np.zeros_like(st_hit)
        else:
            st_hit = hi >= sp
            tg_hit = lo <= tp if not np.isnan(tp) else np.zeros_like(st_hit)
        if limit_bar and len(tg_hit):
            tg_hit = tg_hit.copy()
            tg_hit[0] = False
        ks = int(np.argmax(st_hit)) if st_hit.any() else 10 ** 9
        kt = int(np.argmax(tg_hit)) if tg_hit.any() else 10 ** 9
        if ks <= kt and ks < 10 ** 9:
            j = i + ks
            px = (min(sp, O[j]) if d == 1 else max(sp, O[j])) if j > i else sp
            why, jx = "STOP", j
        elif kt < 10 ** 9:
            j = i + kt
            px = (max(tp, O[j]) if d == 1 else min(tp, O[j])) if j > i else tp
            why, jx = "TARGET", j
        else:
            if end_kind == "TIME" and j_end < n and SEG[j_end] == SEG[i]:
                px, jx = O[j_end], j_end
            else:
                jx = j_end - 1
                px = C[jx]
            why = end_kind
        px = px - d * slip
        pts = (px - fill) * d
        q = qty[k]
        usd = (pts * pv - comm) * q
        risk = abs(ref - sp)
        rows.append((int(T[i]), int(T[jx]) + (300 if why in ("EOD", "ROLL") else 0), d, fill, px, sp, tp, why, pts, usd, q,
                     pts / risk if risk > 0 else np.nan, risk))
        busy = int(T[jx]) + 300
    cols = ["entry_t", "exit_t", "side", "entry", "exit", "stop", "target", "reason", "pts", "usd", "qty", "r", "risk_pts"]
    tr = pd.DataFrame(rows, columns=cols)
    if len(tr):
        tr["et"] = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(ET)
        tr["day"] = (tr["et"] + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
        tr = tr.sort_values("entry_t").reset_index(drop=True)
    return tr
