"""Contract management (night-1215 rolllevels, lead scope "contract rollover engine"): which futures contract every price is
quoted on, the roll calendar as data, explicit and reversible back-adjustment, and a guard against mixed-contract windows.

Why: after the Dec 2026 roll (NQZ26 -> NQH27, +276.75) the PC's NinjaTrader bars still held December's own prices before
the Sun 12-13 open while the TradingView history was back-adjusted onto March: LIT's levels (PDH/PDL, PWH/PWL, PMH/PML,
gaps, VIX band anchor), session boxes, ATR and ATLAS's EMAs could be built from two price spaces at once
(research/night-1215/rolllevels/RESULT.md: 1.25 pts off today, 226 pts off after the next data refresh).

The pieces (all pure functions of the bars + data/<SYM>_rolls.json; NQ and ES the same way):
  code(sym, contract)          'MNQ 03-27' / 'NQ 03-27' / 'NQH27' -> 'NQH27' (the rolls file's names); nt_name() back
  expiry(code)                 the 3rd-Friday expiry; prev_code / next_code walk the quarterly cycle (H M U Z)
  calendar(sym)                data/<SYM>_rolls.json (the roll calendar: from, to, switch_t, gap), cached by mtime
  basis_of_history(sym)        the contract the back-adjusted history is quoted on (the file's "anchor", e.g. NQH27)
  contract_at(sym, t)          the contract a back-adjusted bar at t really traded (before its roll's switch_t: the old one)
  offsets(sym, times)          points to add to a raw bar at t to put it on the anchor (sum of the gaps of later rolls)
  to_raw / to_adjusted         explicit, reversible: adjusted = raw + offset; each frame says its basis in .attrs["basis"]
                               and to_raw labels every bar with its "contract"; to_adjusted(to_raw(x)) == x to the tick
  roll_spec(sym, to)           the roll INTO a contract: recorded gap > hand-made entry > carry estimate; its step window
  find_steps / normalize       a roll step a single feed still holds (NinjaTrader's chart / archive: old contract's own
                               prices before a session open, new after) found and lifted by the gap: one basis
  guard(df, sym, contract)     after normalize: is any roll-sized step left in a roll window? -> {"clean", "basis", ...}
                               (engine/live.py logs it every poll; start cfg / live_model "contract_guard": "block" also
                               blocks NEW entries like DATA STALE until the window is clean; default "warn" = log only)
Every LIT / ATLAS level and feature is computed on the frame LiveBot._merged returns; its basis is health["contract"]
["basis"] (the chart's contract) and the LIT state carries it as state["lit"]["basis"].
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
CYCLE = ["H", "M", "U", "Z"]
MONTH = {"H": 3, "M": 6, "U": 9, "Z": 12}
QM = {"03": "H", "06": "M", "09": "U", "12": "Z"}
SYMS = ("NQ", "ES")
NT_ROOT = {"NQ": "MNQ", "ES": "MES"}

WEEKEND_PAUSE_S = 24 * 3600           # the weekend open (red-team 12-13: a mid-week FOMC gap after a feed hole must not
                                      # make it ambiguous and silently switch the repair off)
DAILY_PAUSE_S = 50 * 60               # a chart switched mid-week steps at a daily 18:00 open (1 h halt) ...
TOL_WEEKEND = 0.35                    # ... the weekend step may sit the weekend's move away from the gap (Dec: +46 pts) ...
TOL_DAILY = 0.15                      # ... a daily open only the 1 h halt's move: tighter (weekend steps win when both exist)
TOL_SWITCH = 0.15                     # ... and the RECORDED switch moment (NQ_rolls.json switch_t; the Dec 2026 PC chart switched
                                      # mid-session at Fri 12-11 00:00 ET, no pause: lead red-team 12-15) only a bar's move
WINDOW_BEFORE_D = 9                   # the step window: 9 days before the old contract's expiry (NinjaTrader rolls at 8) ...
WINDOW_AFTER_D = 1                    # ... to the day after it
GUARD_MODES = ("off", "warn", "block")


# ---------------------------------------------------------------------------------------------------------- names
def code(sym: str, contract) -> str | None:
    """'MNQ 03-27' / 'NQ 03-27' / 'NQH27' -> 'NQH27'; anything else -> None."""
    s = str(contract or "").strip()
    m = re.fullmatch(rf"{sym}([HMUZ])(\d{{2}})", s)
    if m:
        return s
    m = re.search(r"(\d{2})-(\d{2})\s*$", s)
    if not m or m.group(1) not in QM:
        return None
    return f"{sym}{QM[m.group(1)]}{m.group(2)}"


def nt_name(c: str, root: str | None = None) -> str:
    """'NQH27' -> 'MNQ 03-27' (NinjaTrader's name; root defaults to the micro the bot trades)."""
    sym = c[:-3]
    return f"{root or NT_ROOT.get(sym, sym)} {MONTH[c[-3]]:02d}-{c[-2:]}"


def _split(c: str):
    return c[:-3], c[-3], int(c[-2:])


def prev_code(c: str) -> str:
    sym, L, yy = _split(c)
    i = CYCLE.index(L)
    return f"{sym}{CYCLE[i - 1]}{yy:02d}" if i else f"{sym}Z{(yy - 1) % 100:02d}"


def next_code(c: str) -> str:
    sym, L, yy = _split(c)
    i = CYCLE.index(L)
    return f"{sym}{CYCLE[i + 1]}{yy:02d}" if i < 3 else f"{sym}H{(yy + 1) % 100:02d}"


def expiry(c: str) -> dt.date:
    """The contract's last trading day: the 3rd Friday of its month."""
    _, L, yy = _split(c)
    d = dt.date(2000 + yy, MONTH[L], 15)
    return d + dt.timedelta(days=(4 - d.weekday()) % 7)


def _midnight(d: dt.date) -> int:
    return int(dt.datetime(d.year, d.month, d.day, tzinfo=ET).timestamp())


# ---------------------------------------------------------------------------------------------------------- calendar
_CAL: dict = {}


def calendar(sym: str, data_dir: str | None = None) -> dict:
    """data/<SYM>_rolls.json (the roll calendar the TradingView history is back-adjusted by), cached by mtime; {} if none."""
    p = os.path.join(data_dir or DATA_DIR, f"{sym}_rolls.json")
    try:
        k = os.stat(p).st_mtime_ns
    except OSError:
        return {}
    hit = _CAL.get(p)
    if hit and hit[0] == k:
        return hit[1]
    try:
        with open(p, encoding="utf-8") as fh:
            j = json.load(fh)
    except (OSError, ValueError):
        j = {}
    _CAL[p] = (k, j)
    return j


def basis_of_history(sym: str, data_dir: str | None = None) -> str | None:
    """The contract the back-adjusted history (data/<SYM>_*.csv) is quoted on: the calendar's anchor."""
    return calendar(sym, data_dir).get("anchor")


def _rolls(sym, data_dir):
    return sorted([r for r in calendar(sym, data_dir).get("rolls", []) if r.get("switch_t") is not None],
                  key=lambda r: int(r["switch_t"]))


def offsets(sym: str, times, data_dir: str | None = None) -> np.ndarray:
    """Points to ADD to a raw bar at each time to put it on the anchor: the sum of the gaps of every roll after it."""
    t = np.asarray(times, dtype=np.int64)
    out = np.zeros(len(t), dtype=float)
    for r in _rolls(sym, data_dir):
        out += np.where(t < int(r["switch_t"]), float(r.get("gap") or 0.0), 0.0)
    return out


def contract_at(sym: str, t: int, data_dir: str | None = None) -> str | None:
    """The contract a back-adjusted bar at t was really traded on (the 'from' of the first roll after it, else the anchor)."""
    for r in _rolls(sym, data_dir):
        if int(t) < int(r["switch_t"]):
            return r.get("from")
    return basis_of_history(sym, data_dir)


def label(df: pd.DataFrame, sym: str, data_dir: str | None = None) -> pd.DataFrame:
    """A copy with a "contract" column: the contract each bar traded on (by the calendar's switch times)."""
    out = df.copy()
    rolls = _rolls(sym, data_dir)
    t = out["time"].to_numpy(dtype=np.int64)
    lab = np.full(len(t), basis_of_history(sym, data_dir) or "", dtype=object)
    for r in reversed(rolls):
        lab = np.where(t < int(r["switch_t"]), r.get("from") or "", lab)
    out["contract"] = lab
    return out


PX = ("open", "high", "low", "close")


def to_raw(df: pd.DataFrame, sym: str, data_dir: str | None = None) -> pd.DataFrame:
    """Back-adjusted (anchor) bars -> each bar on its own contract's prices, labelled. Reversible (to_adjusted)."""
    out = label(df, sym, data_dir)
    off = offsets(sym, out["time"], data_dir)
    for c in PX:
        if c in out:
            out[c] = out[c].astype(float) - off
    out.attrs["basis"] = "raw"
    return out


def to_adjusted(raw: pd.DataFrame, sym: str, data_dir: str | None = None) -> pd.DataFrame:
    """Raw bars (to_raw's output, or any bars carrying a "contract" column) -> the anchor's back-adjusted prices.
    With a "contract" column each bar is lifted by the gaps from ITS contract on (a bar labelled with the anchor: 0)."""
    out = raw.copy()
    rolls = _rolls(sym, data_dir)
    if "contract" in out.columns:
        gap_from = {}
        acc = 0.0
        for r in reversed(rolls):
            acc += float(r.get("gap") or 0.0)
            gap_from[r.get("from")] = acc
        off = out["contract"].map(lambda c: gap_from.get(c, 0.0)).to_numpy(dtype=float)
        out = out.drop(columns=["contract"])
    else:
        off = offsets(sym, out["time"], data_dir)
    for c in PX:
        if c in out:
            out[c] = out[c].astype(float) + off
    out.attrs["basis"] = basis_of_history(sym, data_dir)
    return out


# ---------------------------------------------------------------------------------------------------------- the roll
LEGACY = {   # day-rollfix 2026-12-14's hand-measured Dec 2026 spreads (used only when the calendar has no record of the roll)
    "NQH27": 275.5,
    "ESH27": 65.0,
}


def roll_spec(sym: str, to: str, data_dir: str | None = None) -> dict | None:
    """The roll INTO `to`: {"from", "to", "gap" (None = estimate from the price), "carry", "src" recorded|table|estimate,
    "from_t", "until_t"}; None for a symbol with no calendar and no hand-made entry."""
    try:
        frm = prev_code(to)
        exp = expiry(frm)
    except (ValueError, IndexError, KeyError):
        return None
    a = _midnight(exp - dt.timedelta(days=WINDOW_BEFORE_D))
    z = _midnight(exp + dt.timedelta(days=WINDOW_AFTER_D))
    j = calendar(sym, data_dir)
    rec = next((r for r in j.get("rolls", []) if r.get("to") == to and r.get("from") == frm), None)
    base = {"from": frm, "to": to, "from_t": a, "until_t": z}
    if rec is not None and rec.get("gap") not in (None, 0):
        return {**base, "gap": float(rec["gap"]), "src": "recorded",
                "switch_t": int(rec["switch_t"]) if rec.get("switch_t") is not None else None}
    if to in LEGACY:
        return {**base, "gap": float(LEGACY[to]), "src": "table"}
    cp = j.get("carry_pct")
    if not cp:
        return None
    cp = float(cp)
    cp = cp / 100.0 if cp > 0.1 else cp                 # NQ stores a fraction (0.0102), ES a percent (0.856)
    return {**base, "gap": None, "carry": cp, "src": "estimate"}


def _arrays(df):
    return (df["time"].to_numpy(dtype=np.int64), df["open"].to_numpy(dtype=float), df["close"].to_numpy(dtype=float))


def _gap_fn(sp, c):
    if sp["gap"] is not None:
        return lambda i, g=sp["gap"]: g
    return lambda i, cp=sp["carry"]: round(c[i - 1] * cp * 4) / 4.0


def _candidates(t, o, c, sp):
    """[(index, kind)] of every roll-sized open in the spec's window: kind 'switch' (the first bar at / after the RECORDED
    switch_t, any pause, within 15% of the gap), 'weekend' (>= 24 h pause, within 35%) or 'daily' (>= 50 min, within 15%)."""
    gap_at = _gap_fn(sp, c)
    out = []
    sw = sp.get("switch_t")
    isw = None
    if sw is not None and sp["from_t"] - 3 * 86400 <= sw < sp["until_t"]:
        j = int(np.searchsorted(t, sw))
        if 0 < j < len(t) and t[j] - sw < 3600:
            g = gap_at(j)
            if g and abs((o[j] - c[j - 1]) - g) <= TOL_SWITCH * abs(g):
                out.append((j, "switch"))
                isw = j
    pause = t[1:] - t[:-1]
    inw = (t[1:] >= sp["from_t"]) & (t[1:] < sp["until_t"])
    for i in np.nonzero(inw & (pause >= DAILY_PAUSE_S))[0] + 1:
        if int(i) == isw:
            continue
        g = gap_at(int(i))
        if not g:
            continue
        weekend = (t[i] - t[i - 1]) >= WEEKEND_PAUSE_S
        tol = TOL_WEEKEND if weekend else TOL_DAILY
        if abs((o[i] - c[i - 1]) - g) <= tol * abs(g):
            out.append((int(i), "weekend" if weekend else "daily"))
    return out


def _pick(cands):
    """THE step: the recorded switch moment if it holds one, else exactly one weekend candidate, else (none of those)
    exactly one daily one; else None (ambiguous / none)."""
    for kind in ("switch", "weekend", "daily"):
        k = [i for i, x in cands if x == kind]
        if len(k) == 1:
            return k[0]
        if k:
            return None
    return None


def _specs(sym, contract, data_dir, depth=2):
    to = code(sym, contract)
    out = []
    for _ in range(depth):
        if to is None:
            break
        sp = roll_spec(sym, to, data_dir)
        if sp is None:
            break
        out.append(sp)
        to = sp["from"]
    return out


def find_steps(df, sym: str, contract, data_dir: str | None = None, after: int | None = None) -> list:
    """Every roll step a single feed still holds, newest roll first: [(bar time, measured step, gap, src, to)]. Looks at
    the roll into the chart's contract and the one before it (a 120-day archive can still hold the older one)."""
    if df is None or not len(df) or len(df) < 2:
        return []
    try:
        t, o, c = _arrays(df)
    except Exception:
        return []
    out = []
    for sp in _specs(sym, contract, data_dir):
        cands = _candidates(t, o, c, sp)
        if after is not None:                         # up to `after` the day-by-day alignment judged it (align())
            cands = [(i, k) for i, k in cands if t[i] > after]
        i = _pick(cands)
        if i is not None:
            out.append((int(t[i]), round(float(o[i] - c[i - 1]), 2), float(_gap_fn(sp, c)(i)), sp["src"], sp["to"]))
    return out


def normalize(df, sym: str, contract, data_dir: str | None = None, after: int | None = None):
    """(df with every bar before each roll step it holds lifted by that roll's gap: one basis = the chart's contract,
    info or None). A copy; df untouched. info = the newest roll's {"t", "step", "gap", "bars", "src", "to"} (+ "older")."""
    try:
        steps = find_steps(df, sym, contract, data_dir, after)
    except Exception:
        steps = []
    if not steps:
        return df, None
    out = df.copy()
    tt = out["time"].to_numpy(dtype=np.int64)
    infos = []
    for t0, step, gap, src, to in steps:
        m = (tt < t0) if after is None else ((tt < t0) & (tt > after))
        for col in PX:
            out.loc[m, col] = out.loc[m, col].astype(float) + gap
        infos.append({"t": t0, "step": step, "gap": gap, "bars": int(m.sum()), "src": src, "to": to})
    out.attrs["basis"] = code(sym, contract)
    info = infos[0]
    if len(infos) > 1:
        info = {**info, "older": infos[1:]}
    return out, info


ALIGN_MIN_BARS = 6                    # a trading day needs this many bars shared with the reference to be judged
ALIGN_TOL_PTS = 4.0                   # NinjaTrader MNQ vs TradingView NQ1! on one contract: median 0, within 1 pt on 92-94% ...
ALIGN_TOL_PCT = 0.04                  # ... so a day's median offset within 4 pts (4% of the gap) of -gap = the old contract


def _tday(t):
    """Trading-day number (days since 1970 of the ET date, 18:00 ET starts the next day), vectorized."""
    loc = pd.to_datetime(np.asarray(t, dtype=np.int64), unit="s", utc=True).tz_convert(ET) + pd.Timedelta(hours=6)
    return np.asarray(loc.tz_localize(None).values.astype("datetime64[D]").astype(np.int64))


def _switches(sym, data_dir):
    return [int(r["switch_t"]) for r in _rolls(sym, data_dir)]


def _seg_txt(key) -> str:
    return str(np.datetime64(int(key) // 64, "D"))


def _lifts(sym, contract, data_dir):
    """[(points, 'NQZ26')]: what a bar of each older contract needs to reach the chart's contract (recorded gaps only)."""
    out, acc = [], 0.0
    for sp in _specs(sym, contract, data_dir):
        if sp["src"] != "recorded":
            break
        acc += sp["gap"]
        out.append((acc, sp["from"]))
    return out


def _segments(t, switches):
    """Trading day x side of every recorded switch_t: a day the chart switched inside (Thu 18:00 - Fri 00:00 December,
    the rest March) is two segments, judged apart. Key = day * 64 + number of switch times at or before the bar."""
    d = _tday(t)
    if not switches:
        return d * 64
    k = np.searchsorted(np.sort(np.asarray(switches, dtype=np.int64)), np.asarray(t, dtype=np.int64), side="right")
    return d * 64 + k


def day_offsets(df, ref, switches=None) -> pd.DataFrame:
    """Per trading day (split at each recorded switch_t): the median of df.close - ref.close over their shared bars, and
    how many (columns day = segment key, med, n)."""
    if df is None or ref is None or not len(df) or not len(ref):
        return pd.DataFrame(columns=["day", "med", "n"])
    a = df[["time", "close"]].drop_duplicates("time", keep="last")
    b = ref[["time", "close"]].drop_duplicates("time", keep="last")
    m = a.merge(b, on="time", suffixes=("", "_r"))
    if not len(m):
        return pd.DataFrame(columns=["day", "med", "n"])
    m["day"] = _segments(m["time"].to_numpy(), switches)
    m["d"] = m["close"].astype(float) - m["close_r"].astype(float)
    g = m.groupby("day")["d"]
    return pd.DataFrame({"day": g.median().index, "med": g.median().to_numpy(), "n": g.size().to_numpy()})


def align(df, ref, sym: str, contract, data_dir: str | None = None):
    """Label-free repair against the back-adjusted history (ref = the TradingView export, quoted on the calendar's anchor):
    every trading day of df whose shared bars sit a RECORDED roll gap below ref (median within 4 pts / 4%) was the old
    contract's own prices -> that whole day is lifted by the gap. Works whatever the weekend move was (the step-size rule
    cannot see a 404-pt step). Only when the chart's contract IS the history's anchor (else merge_basis moves the history
    onto the chart instead). -> (df copy or df, info or None)."""
    try:
        basis = code(sym, contract)
        if df is None or ref is None or not len(df) or not len(ref) or basis is None or basis != basis_of_history(sym, data_dir):
            return df, None
        lifts = _lifts(sym, contract, data_dir)
        if not lifts:
            return df, None
        sws = _switches(sym, data_dir)
        off = day_offsets(df, ref, sws)
        off = off[off["n"] >= ALIGN_MIN_BARS]
        fix = {}
        for day, med in zip(off["day"], off["med"]):
            for g, frm in lifts:
                if abs(med + g) <= max(ALIGN_TOL_PTS, ALIGN_TOL_PCT * abs(g)):
                    fix[int(day)] = (g, frm)
                    break
        if not fix:
            return df, None
        out = df.copy()
        days = _segments(out["time"].to_numpy(), sws)
        add = np.array([fix.get(int(d), (0.0, None))[0] for d in days], dtype=float)
        for col in PX:
            out[col] = out[col].astype(float) + add
        out.attrs["basis"] = basis
        lifted = add != 0
        tl = out["time"].to_numpy()[lifted]
        return out, {"t": int(tl.max()) + 1, "step": None, "gap": float(sorted({v[0] for v in fix.values()})[0]),
                     "bars": int(lifted.sum()), "days": len(fix), "src": "aligned", "to": basis,
                     "from": sorted({v[1] for v in fix.values()})}
    except Exception:
        return df, None


def guard(df, sym: str, contract, data_dir: str | None = None, since: int | None = None, ref=None) -> dict:
    """Is this window on ONE contract? Any roll-sized open left in a roll window (after normalize: an ambiguous pair, a
    roll the calendar does not know) = mixed. since = only bars from here on count (the LIT window start). ref = the
    back-adjusted history: when the chart is on its anchor, any trading day sitting a roll-sized amount (>= half the gap)
    away from it is mixed too, whatever the step looked like.
    -> {"clean", "basis", "steps": [{"t", "jump", "to"}], "why"}; never raises (an error reads clean=None)."""
    basis = code(sym, contract)
    res = {"clean": True, "basis": basis, "steps": [], "why": ""}
    try:
        if df is None or len(df) < 2 or basis is None:
            return res
        t, o, c = _arrays(df)
        ref_end = None
        if ref is not None and len(ref) and basis == basis_of_history(sym, data_dir):
            ref_end = int(ref["time"].max())         # up to here the day check below is the judge (a big weekend move
        for sp in _specs(sym, contract, data_dir):  # right at the roll must not read as a step)
            for i, kind in _candidates(t, o, c, sp):
                if since is not None and t[i] < since:
                    continue
                if ref_end is not None and t[i] <= ref_end:
                    continue
                res["steps"].append({"t": int(t[i]), "jump": round(float(o[i] - c[i - 1]), 2), "to": sp["to"], "kind": kind,
                                     "gap": float(_gap_fn(sp, c)(i))})
        if ref is not None and basis == basis_of_history(sym, data_dir):
            sps = _specs(sym, contract, data_dir)
            g = next((sp["gap"] for sp in sps if sp["gap"]), None)
            if g:
                off = day_offsets(df if since is None else df[df["time"] >= since], ref, _switches(sym, data_dir))
                bad = off[(off["n"] >= ALIGN_MIN_BARS) & (off["med"].abs() >= 0.5 * abs(g))]
                if len(bad):
                    d0 = int(bad["day"].iloc[0])
                    res["off_days"] = [{"day": _seg_txt(d), "med": round(float(m), 2)}
                                       for d, m in zip(bad["day"], bad["med"])]
                    res.update(clean=False, why=f"{len(bad)} trading day(s) of the {sym} window sit a roll gap away from "
                                                f"the {basis} history (first {_seg_txt(d0)}: "
                                                f"{float(bad['med'].iloc[0]):+.2f} pts): old-contract prices")
        if res["steps"] and res["clean"] is not False:
            s = res["steps"][0]
            when = dt.datetime.fromtimestamp(s["t"], ET).strftime("%a %m-%d %H:%M")
            res.update(clean=False, why=f"{len(res['steps'])} roll-sized step(s) left in the {sym} window "
                                        f"(first {s['jump']:+.2f} pts at the {when} ET open, roll into {s['to']} "
                                        f"{s['gap']:+.2f}): the bars before it may be on the old contract")
    except Exception as e:                               # noqa: BLE001
        res.update(clean=None, why=f"guard error {type(e).__name__}: {e}")
    return res


def guard_mode(cfg: dict | None = None, model: dict | None = None) -> str:
    """'off' | 'warn' (default: log + health only) | 'block' (also block NEW entries while the window is mixed)."""
    for src in (cfg or {}, model or {}):
        v = src.get("contract_guard")
        if isinstance(v, str) and v in GUARD_MODES:
            return v
        if v is True:
            return "block"
        if v is False:
            return "off"
    return "warn"
