# FROZEN copy of tools/quant/harness.py before the foundry additions (2026-12-21). tests/test_foundry.py checks the live harness
# still gives byte-identical 5m bars / simulate / stats. Do not edit.
"""Shared research harness (paper research only). pandas + numpy, stdlib stats.

tools/quant/harness.py = the 2026-12-07 shared kit (research/handoff/2026-12-07/quant/harness.py), same API, plus (lane
day-1220-quant-markets): ANY instrument of tools/quant/instruments.json (tick, $ per point, MFFU commission, cash session for
the rth column, flat time via flat_mod(sym)), data read from the repo's data/ (env QUANT_DATA overrides), the FRESH window
2026-10-17..2026-12-17 as its own period, and current_daily() built from the bots' ledgers in research/handoff/2026-10-25.

    import sys; sys.path.insert(0, QUANT); import harness as H
    b   = H.load_bars("NQ", "5m")                 # ET index, rth/session/day/seg columns
    sig = pd.DataFrame({"time": [...], "side": [1,-1,...], "stop": [...], "target": [...]})   # see simulate()
    tr  = H.simulate(sig, "NQ")                   # 5m bar sim, costs in, roll seams respected
    print(H.report(tr)); H.placebo(sig, "NQ", n=200); H.deflated_sharpe(H.daily(tr), n_variants=3)

Data: back-adjusted continuous contracts (additive, data/NQ_rolls.json). Point P&L is exact inside one contract segment;
a position is never held across a roll switch (forced out at the last bar before the seam, reason "ROLL"), and entries in
the last bar before a seam are skipped.
"""
from __future__ import annotations

import functools
import json
import math
import os
from statistics import NormalDist

import numpy as np
import pandas as pd

QUANT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "tools", "quant")
ROOT = os.path.dirname(os.path.dirname(QUANT))
DATA = os.environ.get("QUANT_DATA") or os.path.join(ROOT, "data")
LEDGERS = os.path.join(ROOT, "research", "handoff", "2026-10-25")
ET = "America/New_York"
TICK = 0.25                                              # NQ / ES; other markets: tick_of(sym)
PV = {"NQ": 2.0, "MNQ": 2.0, "ES": 5.0, "MES": 5.0}      # $ per point per MICRO (MNQ / MES); other markets: pv_of(sym)
COMM = 1.90                                              # $ round trip per micro (MNQ / MES); other markets: comm_of(sym)
SLIP_TICKS = 1                                           # per side, every fill (entry and exit)
PERIODS = [("2021-10..2025-12", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"),
           ("2026Jul1-Oct16", "2026-07-01", "2026-10-16"), ("FRESH Oct17-Dec17", "2026-10-17", "2026-12-17")]
END = "2026-12-17"
OLD_PERIODS = [("2021-10..2024-12", "2021-10-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"),
               ("2026H1", "2026-01-01", "2026-06-30"), ("2026Jul-Dec4", "2026-07-01", "2026-12-04")]   # the 12-07 kit's periods (kept for old scripts)
SURVIVE_PF = 1.15
_N = NormalDist()


# ============================================================================================ instruments
def _inst(sym):
    try:
        from tools.quant import instruments as I
    except ImportError:                                  # run from inside tools/quant
        import instruments as I
    try:
        return I.get(sym)
    except KeyError:
        return None


def data_sym(sym: str) -> str:
    """data/<prefix>_<tf>.csv prefix: MNQ -> NQ, MES -> ES, GC / MGC -> MGC, CL -> MCL, 6E / M6E -> 6E, ZN -> ZN ..."""
    if sym in ("NQ", "ES"):
        return sym
    m = _inst(sym)
    return m.data if m else sym


def tick_of(sym):
    m = _inst(sym)
    return m.tick if m else TICK


def pv_of(sym):
    m = _inst(sym)
    return PV.get(sym) or (m.pv if m else 2.0)


def comm_of(sym):
    m = _inst(sym)
    return COMM if (m is None or m.comm is None) else m.comm


def flat_mod(sym):
    """The research flat time (ET minutes): equity / FX 15:55 (the bots), gold 13:25, crude 14:25 (5 min before the settle)."""
    m = _inst(sym)
    return m.flat if m else 955


def rth_of(sym):
    m = _inst(sym)
    return tuple(m.rth) if m else (570, 960)


# ============================================================================================ data
def _rolls(sym):
    p = os.path.join(DATA, f"{sym}_rolls.json")
    if not os.path.exists(p):
        return np.zeros(0, np.int64)
    return np.array(sorted(int(r["switch_t"]) for r in json.load(open(p))["rolls"]), np.int64)


@functools.lru_cache(maxsize=8)
def load_bars(sym: str = "NQ", tf: str = "5m") -> pd.DataFrame:
    """Bars of data/<sym>_<tf>.csv (sym NQ/ES; tf 1m/5m/15m/1h/1d). Index = bar START in America/New_York.
    Columns: open high low close volume t (epoch s), day (CME trading date as naive Timestamp: 18:00 ET starts the next day),
    rth (bar starts 09:30 <= t < 16:00 ET), session ("RTH"/"ETH"), mod (minute of day ET), seg (roll segment id).
    Daily files: index = the date (midnight ET), rth True. Do NOT mutate the returned frame (cached): .copy() first."""
    r0, r1 = rth_of(sym)
    sym = data_sym(sym)
    df = pd.read_csv(os.path.join(DATA, f"{sym}_{tf}.csv"))
    t = df["time"].astype(np.int64).to_numpy()
    if tf == "1d":   # stamped 00:00 UTC of the trading day
        idx = pd.DatetimeIndex(pd.to_datetime(t, unit="s").date).tz_localize(ET)
        out = df[["open", "high", "low", "close", "volume"]].set_index(idx)
        out["t"], out["day"] = t, idx.tz_localize(None)
        out["rth"], out["session"], out["mod"] = True, "RTH", 0
    else:
        idx = pd.to_datetime(t, unit="s", utc=True).tz_convert(ET)
        out = df[["open", "high", "low", "close", "volume"]].set_index(idx)
        out["t"] = t
        mod = idx.hour * 60 + idx.minute
        out["mod"] = mod
        out["day"] = (idx + pd.Timedelta(hours=6)).tz_localize(None).normalize()   # 18:00 ET -> next trading day (naive Timestamp)
        out["rth"] = (mod >= r0) & (mod < r1)                      # the market's cash / pit session
        out["session"] = np.where(out["rth"], "RTH", "ETH")
    out["seg"] = np.searchsorted(_rolls(sym), t, side="right")
    out.index.name = "et"
    return out[~out.index.duplicated()].sort_index()


def day_table(sym="NQ"):
    """One row per trading day from the 5m bars: RTH open/high/low/close, ETH high/low, prior-day RTH H/L/C."""
    b = load_bars(sym, "5m")
    r = b[b.rth]
    g = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    e = b[~b.rth].groupby("day").agg(eh=("high", "max"), el=("low", "min"))
    g = g.join(e)
    g[["ph", "pl", "pc"]] = g[["h", "l", "c"]].shift(1)
    return g


def context_1d(name):
    """VIX_1d / VXN_1d / GEX_1d / CBOE_vol_1d as a date-indexed frame. Published after the close: use .shift(1) for day D."""
    df = pd.read_csv(os.path.join(DATA, f"{name}_1d.csv"))
    c = "date" if "date" in df.columns else df.columns[0]
    df[c] = pd.to_datetime(df[c])
    return df.set_index(c)


# ============================================================================================ simulator
def _arrays(sym):
    b = load_bars(sym, "5m")
    day = b["day"].values.astype("datetime64[D]").astype(np.int64)
    return (b["t"].to_numpy(np.int64), b["open"].to_numpy(float), b["high"].to_numpy(float), b["low"].to_numpy(float),
            b["close"].to_numpy(float), b["seg"].to_numpy(np.int64), b["mod"].to_numpy(np.int64), day)


_ARR = {}


def arrays(sym):
    s = data_sym(sym)
    if s not in _ARR:
        _ARR[s] = _arrays(s)
    return _ARR[s]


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


def simulate(sig: pd.DataFrame, sym: str = "NQ", slip_ticks: int = SLIP_TICKS, comm: float | None = None,
             eod_mod: int = 16 * 60 + 55, one_at_a_time: bool = False) -> pd.DataFrame:
    """Event backtest on 5m bars.
    sig columns:
      time    : when the signal is KNOWN (epoch s, or ET timestamp/str). Market entry = open of the first bar starting >= time.
      side    : +1 long / -1 short
      stop    : stop PRICE, or stop_pts (distance from the fill) -- one of them required
      target  : target PRICE, or target_pts, or omitted/NaN (no target)
      exit_time (optional): flat at the open of the first bar starting >= exit_time. Default: flat at the close of the
                last bar starting before eod_mod (16:55 ET) of the entry's trading day ("EOD").
      limit (optional): limit entry price instead of market; valid until limit_until (default: 12 bars)
      qty (optional, default 1 micro)
    Rules: stop checked before target when both are inside one bar; gaps through the stop fill at the bar open; on the
    fill bar of a limit entry only the stop is checked. Every fill pays slip_ticks; comm per micro round trip.
    Never across a roll seam (forced exit "ROLL"). Returns one row per filled trade."""
    T, O, Hh, L, C, SEG, MOD, DAY = arrays(sym)
    pv = pv_of(sym)
    comm = comm_of(sym) if comm is None else comm
    slip = slip_ticks * tick_of(sym)
    n = len(T)
    s = sig.reset_index(drop=True)
    times = np.array([_ts(x) for x in s["time"]], np.int64)
    side = s["side"].to_numpy(int)
    get = lambda c: s[c].to_numpy(float) if c in s else np.full(len(s), np.nan)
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
            seg_i = SEG[i]
            seg_ok = SEG[i:iz] == seg_i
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
            j_end = int(np.searchsorted(T, xt[k], side="left"))          # exit at open of bar j_end
            end_kind = "TIME"
        else:
            # last bar of the same trading day starting before eod_mod
            j = i
            dd = DAY[i]
            j_end = int(np.searchsorted(DAY[i:], dd, side="right")) + i  # first bar of next day
            while j_end - 1 > i and MOD[j_end - 1] >= eod_mod and MOD[j_end - 1] < 18 * 60:
                j_end -= 1
            end_kind = "EOD"
        j_end = min(max(j_end, i + 1), n)
        segs = SEG[i:j_end]
        if (segs != SEG[i]).any():
            j_end = i + int(np.argmax(segs != SEG[i]))
            end_kind = "ROLL"
        a = i + (1 if limit_bar else 0)
        hi, lo, op = Hh[i:j_end], L[i:j_end], O[i:j_end]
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


# ============================================================================================ stats
def _pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else (float("inf") if g > 0 else float("nan"))


def _dd(x):
    if len(x) == 0:
        return 0.0
    eq = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())


def stats(tr: pd.DataFrame, col: str = "usd", periods=PERIODS, sym: str | None = None) -> pd.DataFrame:
    """Per-period table: trades, trades/wk, win%, PF, net $, $/month, max DD $ (closed-trade, within the period), avg R.
    Plus ALL row; attrs: worst_year, worst_year_usd, survivor (net > 0 and PF >= 1.15 in every period)."""
    if len(tr) == 0:
        return pd.DataFrame()
    d = pd.to_datetime(pd.Series(tr["day"]).astype(str))
    out = []
    # sym given: a period starts no earlier than the market's first bar (ES from 2025-04-14), so trades/week and $/month are
    # per covered week / month
    first_day = pd.Timestamp(load_bars(sym, "5m")["day"].min()) if sym else pd.Timestamp("2021-10-18")
    for name, a, z in list(periods) + [("ALL", "2021-10-01", END)]:
        A, Z = max(pd.Timestamp(a), pd.Timestamp("2021-10-18"), first_day), pd.Timestamp(z)
        if Z < A:
            A = Z
        m = ((d >= A) & (d <= Z)).to_numpy()
        x = tr.loc[m, col].to_numpy(float)
        days = (Z - A).days + 1
        out.append({"period": name, "trades": int(m.sum()), "tr_wk": round(m.sum() / (days / 7), 2),
                    "win%": round(100 * (x > 0).mean(), 1) if len(x) else np.nan, "PF": round(_pf(x), 2) if len(x) else np.nan,
                    "net$": round(x.sum(), 0), "$/mo": round(x.sum() / (days / 30.44), 0), "maxDD$": round(_dd(x), 0),
                    "avgR": round(tr.loc[m, "r"].mean(), 3) if "r" in tr and m.any() else np.nan})
    df = pd.DataFrame(out).set_index("period")
    yr = tr.groupby(d.dt.year.values)[col].sum()
    df.attrs["by_year"] = yr.round(0).to_dict()
    df.attrs["worst_year"] = int(yr.idxmin())
    df.attrs["worst_year_usd"] = round(float(yr.min()), 0)
    p = df.loc[[n for n, _, _ in periods]]
    df.attrs["survivor_periods"] = bool(((p["net$"] > 0) & (p["PF"] >= SURVIVE_PF)).all())
    df.attrs["empty_periods"] = [n for n in p.index if p.loc[n, "trades"] == 0]   # no trades (or no data) = not passed
    return df


def report(tr, col="usd", title="", sym=None):
    s = stats(tr, col, sym=sym)
    if s.empty:
        return f"{title}: no trades"
    return (f"{title}\n{s.to_string()}\nby year: {s.attrs['by_year']}  worst year {s.attrs['worst_year']} "
            f"({s.attrs['worst_year_usd']:+.0f}$)  all-periods net>0 & PF>={SURVIVE_PF}: {s.attrs['survivor_periods']}")


def daily(tr, col="usd", sym="NQ", start="2021-10-18", end=END):
    """Daily P&L series over EVERY trading day of the data (zeros on no-trade days), indexed by trading date."""
    b = load_bars(sym, "5m")
    days = pd.Index(sorted(set(b["day"])))
    days = days[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))]
    s = tr.groupby("day")[col].sum() if len(tr) else pd.Series(dtype=float)
    return s.reindex(days, fill_value=0.0)


@functools.lru_cache(maxsize=1)
def current_daily():
    """The current bots' daily $ for correlation / combine checks, columns lit_usd, atlas_usd, indexed by trading date
    (zeros on no-trade days), 2021-10-19..2026-10-16: LIT = COMPLETE_TRADE_LEDGER (T-2026 + REF-2021-25 rows, LIT rule size)
    and ATLAS = ATLAS_TRADE_LEDGER book ALONE_USD500 (research/handoff/2026-10-25). A current_daily.csv next to this file wins."""
    p = os.path.join(QUANT, "current_daily.csv")
    if os.path.exists(p):
        return pd.read_csv(p, parse_dates=["date"]).set_index("date")
    lit = pd.read_csv(os.path.join(LEDGERS, "COMPLETE_TRADE_LEDGER.csv"), usecols=["trade_id", "entry_fill_at", "net_pnl"])
    lit = lit[lit["trade_id"].str.match(r"^(T-2026|REF-)")]
    ld = lit.groupby(pd.to_datetime(lit["entry_fill_at"].str[:10]))["net_pnl"].sum()
    at = pd.read_csv(os.path.join(LEDGERS, "ATLAS_TRADE_LEDGER.csv"), usecols=["day", "pnl", "book"])
    ad = at[at["book"] == "ALONE_USD500"].groupby(pd.to_datetime(at["day"]))["pnl"].sum()
    days = pd.Index(sorted(set(load_bars("NQ", "5m")["day"])))
    days = days[(days >= pd.Timestamp("2021-10-19")) & (days <= pd.Timestamp("2026-10-16"))]
    out = pd.DataFrame({"lit_usd": ld.reindex(days, fill_value=0.0), "atlas_usd": ad.reindex(days, fill_value=0.0)})
    out["bots_usd"] = out["lit_usd"] + out["atlas_usd"]
    out.index.name = "date"
    return out


def corr_with_current(dly: pd.Series):
    c = current_daily()
    j = c.join(dly.rename("new"), how="inner")
    j = j[j.index <= max(c.index)]
    out = {k: round(float(j["new"].corr(j[k])), 3) for k in ("lit_usd", "atlas_usd", "bots_usd") if k in j}
    out["days"] = int(len(j))
    return out


# ============================================================================================ placebo / deflation
def placebo(sig: pd.DataFrame, sym="NQ", n=200, mode="direction", seed=7, col="usd", sim_kw=None, metric="net"):
    """Null tests on the SAME simulator. Stops/targets become distances from the original entry bar open.
    mode "direction": same times, random side.  mode "time": same side/distances, entry moved to the SAME time of day on a
    random other day within +-20 calendar days (tests the day/setup selection, keeps intraday seasonality).  Returns dict(actual, p, null mean/p95).
    p = (1 + #null >= actual) / (n + 1)."""
    sim_kw = sim_kw or {}
    rng = np.random.default_rng(seed)
    T, O, *_ = arrays(sym)
    base = simulate(sig, sym, **sim_kw)
    def met(tr):
        if len(tr) == 0:
            return 0.0
        x = tr[col].to_numpy(float)
        return float(x.sum()) if metric == "net" else _pf(x)
    act = met(base)
    s = sig.reset_index(drop=True).copy()
    times = np.array([_ts(x) for x in s["time"]], np.int64)
    ii = np.clip(np.searchsorted(T, times), 0, len(T) - 1)
    ref = O[ii]
    side = s["side"].to_numpy(int)
    if "stop" in s and s["stop"].notna().any():
        s["stop_pts"] = np.abs(ref - s["stop"].to_numpy(float))
    if "target" in s and s["target"].notna().any():
        s["target_pts"] = np.abs(s["target"].to_numpy(float) - ref)
    s = s.drop(columns=[c for c in ("stop", "target", "limit", "limit_until") if c in s])
    if "exit_time" in s:
        s["hold"] = np.array([_ts(x) for x in s["exit_time"]]) - times
    b = load_bars(sym, "5m")
    rth = b["rth"].to_numpy()
    null = []
    for _ in range(n):
        p = s.copy()
        if mode == "direction":
            p["side"] = rng.choice([-1, 1], len(p))
        else:
            # same time of day, a random other day within +-20 calendar days (retry until the bar is within 10 min)
            j = ii.copy()
            todo = np.ones(len(p), bool)
            for _try in range(12):
                k = rng.integers(1, 21, todo.sum()) * rng.choice([-1, 1], todo.sum())
                cand = np.clip(np.searchsorted(T, times[todo] + k * 86400), 0, len(T) - 2)
                ok = (np.abs(T[cand] - (times[todo] + k * 86400)) <= 600) & (rth[cand] == rth[ii[todo]])
                idx = np.flatnonzero(todo)
                j[idx[ok]] = cand[ok]
                todo[idx[ok]] = False
                if not todo.any():
                    break
            p["time"] = T[j]
            if "exit_time" in p:
                p["exit_time"] = T[j] + p["hold"].to_numpy()
        null.append(met(simulate(p.drop(columns=["hold"], errors="ignore"), sym, **sim_kw)))
    null = np.array(null)
    return {"mode": mode, "metric": metric, "actual": round(act, 2), "null_mean": round(float(null.mean()), 2),
            "null_p95": round(float(np.percentile(null, 95)), 2), "p": round(float((1 + (null >= act).sum()) / (n + 1)), 4), "n": n}


def deflated_sharpe(dly: pd.Series, n_variants: int, sr_var_trials: float | None = None):
    """Bailey & Lopez de Prado (2014) deflated Sharpe on a DAILY P&L series (zeros included).
    n_variants = every variant tried for this idea (honest count). sr_var_trials = variance of the per-day Sharpe across
    the trials if known; default 1/T (null). Returns dict(sr_daily, sr_annual, sr0, dsr = P(true SR > 0 after selection))."""
    x = np.asarray(dly, float)
    T = len(x)
    sd = x.std(ddof=1)
    if T < 30 or sd == 0:
        return {"dsr": float("nan")}
    sr = x.mean() / sd
    z = (x - x.mean()) / sd
    sk, ku = float((z ** 3).mean()), float((z ** 4).mean())
    V = sr_var_trials if sr_var_trials is not None else 1.0 / T
    N = max(int(n_variants), 1)
    g = 0.5772156649
    sr0 = 0.0 if N == 1 else math.sqrt(V) * ((1 - g) * _N.inv_cdf(1 - 1 / N) + g * _N.inv_cdf(1 - 1 / (N * math.e)))
    den = math.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr ** 2))
    dsr = _N.cdf((sr - sr0) * math.sqrt(T - 1) / den)
    return {"sr_daily": round(float(sr), 4), "sr_annual": round(float(sr) * math.sqrt(252), 2), "sr0_daily": round(sr0, 4),
            "skew": round(sk, 2), "kurt": round(ku, 2), "T": T, "n_variants": N, "dsr": round(dsr, 4)}


def verdict(sig, sym="NQ", n_variants=1, n_placebo=200, sim_kw=None, title=""):
    """One call for a lane: sim + period table + both placebos + deflated Sharpe + survivor flag (prints, returns dict)."""
    sim_kw = sim_kw or {}
    tr = simulate(sig, sym, **sim_kw)
    st = stats(tr, sym=sym)
    pd_ = placebo(sig, sym, n_placebo, "direction", sim_kw=sim_kw)
    pt_ = placebo(sig, sym, n_placebo, "time", sim_kw=sim_kw)
    ds = deflated_sharpe(daily(tr, sym=sym), n_variants)
    ok = bool(st.attrs.get("survivor_periods")) and pd_["p"] < 0.05 and pt_["p"] < 0.05 and ds.get("dsr", 0) >= 0.95
    print(report(tr, title=title, sym=sym))
    print("placebo direction", pd_, "\nplacebo time", pt_, "\ndeflated Sharpe", ds, "\nSURVIVOR:", ok)
    return {"trades": tr, "stats": st, "placebo_dir": pd_, "placebo_time": pt_, "dsr": ds, "survivor": ok}
