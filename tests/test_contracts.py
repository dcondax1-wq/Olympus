"""Contract management (engine/contracts.py, night-1215 rolllevels): every price on one, named contract.

    python -X utf8 -m tests.test_contracts          (~2 min; temp folders only, fake NinjaTrader files, no network)

C. Names + calendar: 'MNQ 03-27' -> NQH27 -> 'MNQ 03-27'; the quarterly cycle, expiries; contract_at / label name the
   contract each bar of data/NQ_5m.csv traded on; to_raw -> to_adjusted is the identity to the tick (NQ + ES, whole history).
H. History: for every recorded roll whose switch is a session open (16 NQ, 4 ES), the raw prices of its window (the old
   contract's own prices before the switch, the new one's after) normalize back to the clean back-adjusted history to the
   tick; the guard calls the raw window mixed and the clean one clean.
G. Guard: two roll-sized steps (ambiguous) -> normalize changes nothing, the guard says mixed; one step -> clean after
   normalize; a 60-pt step is not a roll.
L. LIT + ATLAS on the Dec 2026 roll (real bars moved onto the December dates): a mixed history normalized = the clean one
   for EVERY LIT market value (each day's context: PDH/PDL, PWH/PWL, PMH/PML, gaps, session boxes, open18, ATR...; every
   level list; every per-bar array) and candidates, and for every ATLAS strategy's trades and state.
N. The NEXT roll, simulated end to end (Mar->Jun 2027, chart MNQ 06-27, real Jan-Mar 2026 bars moved 52 weeks on by ET wall
   clock, through DST): the PC bot's merged window = the truth bar for bar, LIT's levels / signals / trades and ATLAS's
   trades = the truth's, the guard is clean and the LIT state says basis NQM27; a window it cannot repair (two steps) with
   "contract_guard": "block" blocks NEW entries (MIXED CONTRACTS) and "warn" only logs.
P. The REAL Dec roll (the repo's March-basis data to Mon 12-14 as the export; NinjaTrader on December before the Sun 12-13
   open): NinjaTrader's real step was ~404 pts (+127.25 weekend move), which the 12-13 repair's 185-365 band never caught.
   The bot's window = the March history bar for bar (day-by-day alignment against the export), the guard clean; the raw
   mixed window is called mixed; the step rule alone (50% band) lifts it too.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import contracts as C  # noqa: E402
from engine import pcbars  # noqa: E402
from tests import test_rollfix as F  # noqa: E402
from tests import test_roll_levels as RL  # noqa: E402

RES = []
COLS, PX = F.COLS, F.PX
ET = C.ET


def check(name, ok, info=None):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:600]) if not ok and info is not None else ''}", flush=True)
    RES.append(bool(ok))


def real(sym, tf="5m"):
    df = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_{tf}.csv"))
    return df[~((df["high"] == df["low"]) & (df["volume"] <= 0))][COLS].reset_index(drop=True)


# ------------------------------------------------------------------------------------------------ C. names, calendar
def names():
    ok = (C.code("NQ", "MNQ 03-27") == "NQH27" and C.code("NQ", "NQ 03-27") == "NQH27" and C.code("NQ", "NQH27") == "NQH27"
          and C.code("ES", "MES 06-27") == "ESM27" and C.code("NQ", "MNQ 13-27") is None and C.code("NQ", None) is None
          and C.nt_name("NQH27") == "MNQ 03-27" and C.nt_name("ESM27") == "MES 06-27")
    check("C1. names: 'MNQ 03-27' / 'NQ 03-27' / 'NQH27' -> NQH27, MES 06-27 -> ESM27, and back to NinjaTrader's name", ok)
    check("C2. the cycle and expiries: NQZ26 -> NQH27 -> NQM27, NQH27 <- NQZ26; NQZ26 expires Fri 2026-12-18, NQH27 Fri 03-19",
          C.next_code("NQZ26") == "NQH27" and C.next_code("NQH27") == "NQM27" and C.prev_code("NQH27") == "NQZ26"
          and C.expiry("NQZ26") == dt.date(2026, 12, 18) and C.expiry("NQH27") == dt.date(2027, 3, 19))
    check("C3. the history's basis is the calendar's anchor (NQH27, ESH27); a Thu 12-10 bar traded NQZ26, a Mon 12-14 bar NQH27",
          C.basis_of_history("NQ") == "NQH27" and C.basis_of_history("ES") == "ESH27"
          and C.contract_at("NQ", F.at(2026, 12, 10, 10)) == "NQZ26" and C.contract_at("NQ", F.at(2026, 12, 14, 10)) == "NQH27")
    for sym in ("NQ", "ES"):
        df = real(sym)
        raw = C.to_raw(df, sym)
        back = C.to_adjusted(raw, sym)
        err = max(float(np.abs(back[c] - df[c]).max()) for c in PX)
        lab = raw.set_index("time")["contract"]
        check(f"C4. {sym}: to_raw labels every bar with its contract ({lab.nunique()} contracts), says basis 'raw'; "
              f"to_adjusted(to_raw(x)) == x to the tick over {len(df):,} bars, basis {C.basis_of_history(sym)}",
              err < 1e-9 and raw.attrs.get("basis") == "raw" and back.attrs.get("basis") == C.basis_of_history(sym)
              and lab.notna().all() and lab.nunique() >= 5, err)


# ------------------------------------------------------------------------------------------------ H. every recorded roll
def history():
    for sym, want in (("NQ", 16), ("ES", 4)):
        df = real(sym)
        raw = C.to_raw(df, sym)
        good, mixed_seen, clean_ok, skipped = 0, 0, 0, []
        for r in C.calendar(sym)["rolls"]:
            sw = dt.datetime.fromtimestamp(int(r["switch_t"]), ET)
            sp = C.roll_spec(sym, r["to"])
            sel = (raw["time"] >= sp["from_t"] - 20 * 86400) & (raw["time"] < sp["until_t"] + 5 * 86400)
            wr, wc = raw.loc[sel, COLS].reset_index(drop=True), df.loc[sel].reset_index(drop=True)
            if len(wr) < 50 or (sw.hour, sw.minute) != (18, 0):
                skipped.append(r["to"])                     # a mid-session switch: NinjaTrader never steps there
                continue
            n, info = C.normalize(wr, sym, r["to"])
            k = C.offsets(sym, [int(wr["time"].iloc[-1])])[0]
            if info is not None and info["src"] == "recorded" and float(np.abs(n["close"] + k - wc["close"]).max()) < 1e-9:
                good += 1
            mixed_seen += C.guard(wr, sym, r["to"])["clean"] is False
            clean_ok += C.guard(wc, sym, r["to"])["clean"] is True
        check(f"H1. {sym}: {good} recorded rolls' raw windows normalize to the clean back-adjusted history to the tick "
              f"(want >= {want}; mid-session switches skipped: {', '.join(skipped) or 'none'})", good >= want, good)
        check(f"H2. {sym}: the guard calls those raw windows mixed ({mixed_seen}) and the clean history clean on all but the "
              f"June 2026 splice (carry-model gap, a weekend jump left in the history: {clean_ok} clean)",
              mixed_seen >= want and clean_ok >= len(C.calendar(sym)["rolls"]) - len(skipped) - 3, (mixed_seen, clean_ok))


# ------------------------------------------------------------------------------------------------ G. guard
def guard_units():
    T5 = F.truth("5m", 60)
    mixed = F.plus(T5, -F.GAP, before=F.STEP_T)
    g0 = C.guard(mixed, "NQ", "MNQ 03-27")
    n, info = C.normalize(mixed, "NQ", "MNQ 03-27")
    g1 = C.guard(n, "NQ", "MNQ 03-27")
    check("G1. one step: the guard says mixed (names the Sun 12-13 18:00 open, roll into NQH27); after normalize clean, "
          "basis NQH27", g0["clean"] is False and g0["steps"][0]["t"] == F.STEP_T and g0["steps"][0]["to"] == "NQH27"
          and "Sun 12-13 18:00" in g0["why"] and g1["clean"] is True and g1["basis"] == "NQH27" and n.attrs.get("basis") == "NQH27",
          (g0, g1))
    tt = T5["time"].to_numpy()
    h0, h1 = F.at(2026, 12, 9, 9, 0), F.at(2026, 12, 10, 14, 0)
    move = float(T5["open"][tt >= h1].iloc[0] - T5["close"][tt < h0].iloc[-1])
    amb = F.plus(F.plus(T5, -F.GAP, before=F.STEP_T), -(F.GAP - move), before=h1)[(tt < h0) | (tt >= h1)].reset_index(drop=True)
    n2, info2 = C.normalize(amb, "NQ", "MNQ 03-27")
    g2 = C.guard(n2, "NQ", "MNQ 03-27")
    check("G2. two roll-sized steps (a feed hole + the roll): normalize changes nothing, the guard says mixed (2 steps)",
          info2 is None and g2["clean"] is False and len(g2["steps"]) == 2, (info2, g2))
    check("G3. a 60-pt step is not a roll (clean); since= ignores steps before the window start; guard_mode: default "
          "warn, 'block' / true block, false off",
          C.guard(F.plus(T5, -60.0, before=F.STEP_T), "NQ", "MNQ 03-27")["clean"] is True
          and C.guard(mixed, "NQ", "MNQ 03-27", since=F.STEP_T + 300)["clean"] is True
          and C.guard_mode({}) == "warn" and C.guard_mode({"contract_guard": "block"}) == "block"
          and C.guard_mode({"contract_guard": True}) == "block" and C.guard_mode({}, {"contract_guard": False}) == "off")


# ------------------------------------------------------------------------------------------------ L. every LIT / ATLAS value
def market_diff(a5, b5, since):
    """Largest difference between LIT's markets on two frames: every day's context value, every level, every per-bar array
    (from the bar at `since` on), and the candidates."""
    from engine import lit
    from engine.data import from_frame
    MA = lit.Market(bars=from_frame("NQ", "5m", a5[COLS].reset_index(drop=True)))
    MB = lit.Market(bars=from_frame("NQ", "5m", b5[COLS].reset_index(drop=True)))
    worst, n_vals, where = 0.0, 0, None
    i0 = int(np.searchsorted(MA.t, since))

    def cmp(x, y, tag):
        nonlocal worst, n_vals, where
        if isinstance(x, dict):
            for k in set(x) | set(y or {}):
                cmp(x.get(k), (y or {}).get(k), f"{tag}.{k}")
            return
        if isinstance(x, (list, tuple)) and x and not isinstance(x[0], (int, float, np.floating, np.integer)):
            if len(x) != len(y or []):
                worst, where = float("inf"), tag
                return
            for j, (u, v) in enumerate(zip(x, y)):
                cmp(u, v, f"{tag}[{j}]")
            return
        if isinstance(x, (str, bool)) or x is None or y is None:
            if x != y:
                worst, where = float("inf"), tag
            n_vals += 1
            return
        try:
            d = float(np.nanmax(np.abs(np.asarray(x, float) - np.asarray(y, float)))) if np.size(x) else 0.0
        except (TypeError, ValueError):
            if x != y:
                worst, where = float("inf"), tag
            return
        n_vals += 1
        if d > worst:
            worst, where = d, tag

    ka = [k for k, x in enumerate(MA.ctx) if x["e"] >= i0]
    kb = [k for k, x in enumerate(MB.ctx) if x["e"] >= i0]
    if [MA.ctx[k]["date"] for k in ka] != [MB.ctx[k]["date"] for k in kb]:
        return float("inf"), 0, "days"
    for k, j in zip(ka, kb):
        cmp(MA.ctx[k], MB.ctx[j], f"ctx[{MA.ctx[k]['date']}]")
        cmp([list(v) for v in MA.levels(k)], [list(v) for v in MB.levels(j)], f"levels[{MA.ctx[k]['date']}]")
    for name, v in vars(MA).items():
        if isinstance(v, np.ndarray) and v.ndim == 1 and len(v) == MA.n and v.dtype.kind in "fi":
            w = getattr(MB, name, None)
            if isinstance(w, np.ndarray) and len(w) == len(v):
                cmp(v[i0:], w[i0:], f"bars.{name}")
    ca, cb = lit.candidates(MA), lit.candidates(MB)
    cmp([{k: z[k] for k in sorted(z) if not callable(z[k])} for z in ca if z.get("k") is not None and MA.ctx[z["k"]]["e"] >= i0],
        [{k: z[k] for k in sorted(z) if not callable(z[k])} for z in cb if z.get("k") is not None and MB.ctx[z["k"]]["e"] >= i0],
        "candidates")
    return worst, n_vals, where


def lit_atlas():
    from engine.lit_live import window_start
    T5, T1 = F.truth("5m", 75), F.truth("1m", 75)
    now = F.at(2026, 12, 15, 15, 30)
    ws = window_start(now)
    mixed5 = F.plus(T5, -F.GAP, before=F.STEP_T)
    n5, _ = C.normalize(mixed5[mixed5.time < now].reset_index(drop=True), "NQ", "MNQ 03-27")
    t5 = T5[T5.time < now].reset_index(drop=True)
    w, nv, where = market_diff(n5, t5, ws)
    check(f"L1. LIT market on the normalized mixed history = on the clean one: {nv:,} values (every day's context, levels, "
          f"per-bar arrays, candidates) from {dt.datetime.fromtimestamp(ws, ET):%m-%d}", w < 1e-9 and nv > 1000, (w, where))
    wm, _, wherem = market_diff(mixed5[mixed5.time < now].reset_index(drop=True), t5, ws)
    check("L2. control: on the raw mixed history they differ (the guard's reason to exist)", wm > 100, (wm, wherem))
    mixed1 = F.plus(T1, -F.GAP, before=F.STEP_T)
    n1, _ = C.normalize(mixed1[mixed1.time < now].reset_index(drop=True), "NQ", "MNQ 03-27")
    a = RL.atlas_view(n5, n1, now)
    b = RL.atlas_view(t5, T1[T1.time < now], now)
    check(f"L3. ATLAS (all {len(set(x[0] for x in b))} strategies on): trades on the normalized history = the clean one's "
          f"({len(b)} trades)", a == b and len(b) > 10, (len(a), len(b)))


# ------------------------------------------------------------------------------------------------ N. the next roll, end to end
def wall_shift(df, days):
    """Move bars `days` on by ET wall clock (18:00 ET stays 18:00 ET across a DST change)."""
    loc = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert(ET).dt.tz_localize(None) + pd.Timedelta(days=days)
    t = loc.dt.tz_localize(ET, ambiguous=False, nonexistent="shift_forward").dt.tz_convert("UTC")
    out = df.copy()
    out["time"] = ((t - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1)).astype("int64")
    return out.drop_duplicates("time").sort_values("time").reset_index(drop=True)


def march(tf):
    df = real("NQ", tf)
    df = df[(df["time"] >= F.at(2026, 1, 5)) & (df["time"] < F.at(2026, 3, 17, 17))]
    return wall_shift(df, 364)


def next_roll(tmp):
    import engine.ninjatrader as NT
    from engine.lit_live import window_start
    from tests import test_roll as R
    T5, T1 = march("5m"), march("1m")
    step_t = F.at(2027, 3, 14, 18)                      # Sun 03-14 18:00 EDT (DST began that morning)
    G = 288.0
    mix5, mix1 = F.plus(T5, -G, before=step_t), F.plus(T1, -G, before=step_t)
    now = F.at(2027, 3, 16, 10, 0)
    tv_end = F.at(2027, 3, 5, 17)
    rec = {"sym": "NQ", "anchor": "NQM27", "carry_pct": 0.01017289649718963,
           "rolls": [{"from": "NQH27", "to": "NQM27", "gap": G, "switch_t": F.at(2027, 3, 11, 18)}]}
    real_inst = NT.nt_instrument
    NT.nt_instrument = lambda root="MNQ", today=None: f"{root} 06-27"
    try:
        pc = RL.pc_with(tmp, "N_rec", T5[T5.time < tv_end], T1[T1.time < tv_end], rec)
        RL.seed_archive(pc, mix5, mix1, F.at(2027, 1, 5), now)
        F.write_feed(pc.folder, mix1, mix5, now - now % 60, "MNQ 06-27")
        d5, d1 = pc.poll(now)
        ws = window_start(now)
        e5, s5 = F.maxdiff(d5, T5, ws, now - 300)
        e1, s1 = F.maxdiff(d1, T1, int(d1["time"].min()), now - 60)
        days = ["2027-03-12", "2027-03-15", "2027-03-16"]
        lv = R.lvl_diff(R.levels(d5[d5.time >= ws], days), R.levels(T5[(T5.time >= ws) & (T5.time < now)], days))
        cg = (pc.bot.health.get("contract") or {}).get("NQ_5m") or {}
        check("N1. Mar->Jun 2027 (no hand-made entry, through DST): merged 5m + 1m window = the truth bar for bar, LIT levels "
              "= the truth's, the guard clean, basis NQM27", e5 < 1e-9 and s5 and e1 < 1e-9 and s1 and lv < 1e-9
              and cg.get("clean") is True and cg.get("basis") == "NQM27", (e5, s5, e1, s1, lv, cg))
        w, nv, where = market_diff(d5[d5.time < now - 300 + 300], T5[T5.time < now].reset_index(drop=True), ws)
        check(f"N2. every LIT market value on the bot's frame = the truth's ({nv:,} values)", w < 1e-9 and nv > 1000, (w, where))
        t1w = T1[T1.time.isin(set(d1.time))]
        got, want = F.lit_all(d5, d1, now), F.lit_all(T5[T5.time < now], t1w, now)
        a, b = RL.atlas_view(d5, d1, now), RL.atlas_view(T5[T5.time < now].reset_index(drop=True), t1w, now)
        check(f"N3. LIT's signals + trades ({len(want[0])} / {len(want[1])}) and ATLAS's trades ({len(b)}) = on the truth",
              got == want and a == b and len(b) > 5, (len(got[0]), len(want[0]), len(a), len(b)))
        # a window it cannot repair: a second roll-sized step (a feed hole) -> ambiguous -> mixed
        tt = mix5["time"].to_numpy()
        h0, h1 = F.at(2027, 3, 10, 9), F.at(2027, 3, 11, 14)
        mv = float(T5["open"][T5["time"].to_numpy() >= h1].iloc[0] - T5["close"][T5["time"].to_numpy() < h0].iloc[-1])
        amb5 = F.plus(mix5, -(G - mv), before=h1)[(tt < h0) | (tt >= h1)].reset_index(drop=True)
        t1 = mix1["time"].to_numpy()
        amb1 = F.plus(mix1, -(G - mv), before=h1)[(t1 < h0) | (t1 >= h1)].reset_index(drop=True)
        for mode in ("block", "warn"):
            pcb = RL.pc_with(tmp, "N_amb_" + mode, T5[T5.time < tv_end], T1[T1.time < tv_end], rec)
            RL.seed_archive(pcb, amb5, amb1, F.at(2027, 1, 5), now)
            F.write_feed(pcb.folder, amb1, amb5, now - now % 60, "MNQ 06-27")
            pcb.poll(now)
            pcb.bot.cfg["contract_guard"] = mode
            st = full_poll(pcb, now + 30)
            h = pcb.bot.health
            cg = (h.get("contract") or {}).get("NQ_5m") or {}
            logs = [x["text"] for x in pcb.bot.log]
            if mode == "block":
                check("N4. an unrepairable mixed window + contract_guard 'block': the guard says mixed, NEW entries blocked "
                      "('mixed contracts in the window'), the log says MIXED CONTRACTS",
                      st is not None and cg.get("clean") is False and h.get("entries_blocked")
                      and h.get("feed_block") == "mixed contracts in the window" and any("MIXED CONTRACTS" in x for x in logs),
                      (st is None, cg.get("why"), h.get("entries_blocked"), h.get("feed_block"), logs[-4:]))
            else:
                check("N5. the same window with the default 'warn': logged (MIXED CONTRACTS), entries NOT blocked",
                      st is not None and cg.get("clean") is False and not h.get("entries_blocked")
                      and any("MIXED CONTRACTS" in x for x in logs), (h.get("entries_blocked"), h.get("feed_block")))
    finally:
        NT.nt_instrument = real_inst


def full_poll(pc, now):
    """One LiveBot.poll_once on the harness bot (its own data dir); None if it raised."""
    live = pc.live
    saved = live.DATA_DIR
    live.DATA_DIR = pc.data
    try:
        pc.clock[0] = now
        pc.bot._nt_feed = None
        return pc.bot.poll_once()
    except Exception as e:                                # noqa: BLE001
        print("   poll_once raised:", type(e).__name__, str(e)[:300])
        return None
    finally:
        live.DATA_DIR = saved


# ------------------------------------------------------------------------------------------------ P. the real Dec roll data
def real_pc(tmp):
    """The repo's own data (March basis, PC bars to Mon 12-14) as the TradingView export; NinjaTrader's chart + archive the
    same bars on December's own prices before the Sun 12-13 open: the REAL step there is ~404 pts (a +127.25 weekend
    move), outside every step-size band the 12-13 repair had (red-team 12-15: on the PC it never fired)."""
    from engine.lit_live import window_start
    from tests import test_roll as R
    step = F.at(2026, 12, 13, 18)
    gap = float(next(r["gap"] for r in C.calendar("NQ")["rolls"] if r["to"] == "NQH27"))
    T5, T1 = real("NQ", "5m"), real("NQ", "1m")
    T5, T1 = T5[T5.time >= F.at(2026, 9, 1)].reset_index(drop=True), T1[T1.time >= F.at(2026, 9, 1)].reset_index(drop=True)
    if int(T5["time"].max()) < step + 3600:
        check("P0. the repo's data reaches past the 12-13 roll (needs the PC bars to Mon 12-14)", False, int(T5["time"].max()))
        return
    M5, M1 = F.plus(T5, -gap, before=step), F.plus(T1, -gap, before=step)
    i = int(np.searchsorted(M5["time"].to_numpy(), step))
    raw_step = float(M5["open"].iloc[i] - M5["close"].iloc[i - 1])
    now = int(T5["time"].max()) - 3600
    for tag, arc_from in (("archive since 10-19", F.at(2026, 10, 19)), ("archive since 11-20", F.at(2026, 11, 20))):
        pc = RL.pc_with(tmp, "P" + tag[-5:].replace("-", ""), T5[T5.time < now], T1[T1.time < now])
        RL.seed_archive(pc, M5, M1, arc_from, now)
        F.write_feed(pc.folder, M1, M5, now - now % 60, "MNQ 03-27")
        d5, d1 = pc.poll(now)
        ws = window_start(now)
        e5, s5 = F.maxdiff(d5, T5, ws, now - 300)
        days = ["2026-12-11", "2026-12-14"]
        lv = R.lvl_diff(R.levels(d5[d5.time >= ws], days), R.levels(T5[(T5.time >= ws) & (T5.time < now)], days))
        cg = (pc.bot.health.get("contract") or {}).get("NQ_5m") or {}
        check(f"P1. real Dec roll data, {tag} (NinjaTrader's step {raw_step:+.2f} pts): the bot's window = the March "
              f"history bar for bar, LIT levels = its levels, guard clean", e5 < 1e-9 and s5 and lv < 1e-9 and cg.get("clean") is True,
              (e5, s5, lv, cg, pc.bot.health.get("roll_repair")))
    ref = T5[T5.time < now]
    mixed = M5[(M5.time >= F.at(2026, 11, 1)) & (M5.time < now)].reset_index(drop=True)
    g = C.guard(mixed, "NQ", "MNQ 03-27", ref=ref)
    n, info = C.normalize(mixed, "NQ", "MNQ 03-27")
    check("P2. without the reference the step rule alone (50% band) still lifts the 404-pt step by the recorded gap; with the "
          "reference the guard calls the raw mixed window mixed (old-contract days named)",
          info is not None and info["gap"] == gap and info["t"] == step and g["clean"] is False and g.get("off_days"), (info, g.get("why")))


def main():
    from engine import alerts, news
    alerts.send = lambda *a, **kw: None
    news.volatility = lambda *a, **kw: None
    news.ff_calendar = lambda: []
    news.guard = lambda now=None, params=None, vol=None, events=None: {"allowed": True, "reasons": [], "regime": None,
                                                                        "next_high": None, "now": now}
    tmp = tempfile.mkdtemp(prefix="le_contracts_")
    undo = pcbars.install_yahoo_guard()
    try:
        names()
        history()
        guard_units()
        lit_atlas()
        next_roll(tmp)
        real_pc(tmp)
    finally:
        undo()
        shutil.rmtree(tmp, ignore_errors=True)
    n = sum(RES)
    print(f"\n{n}/{len(RES)} contract checks passed")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
