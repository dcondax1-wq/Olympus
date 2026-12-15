"""The Dec 2026 roll step NinjaTrader left inside its own history, repaired by the bot (engine/pcbars.roll_repair, wired in
engine/live.py LiveBot._merged). day-rollfix 2026-12-14.

    python -X utf8 -m tests.test_rollfix         (~1 min; temp folders only, fake NinjaTrader files, no network)

What happened on the owner's PC: the LE_BarFeed chart names MNQ 03-27, but its history up to Fri 12-11 is December's own
prices (NinjaTrader did not merge back-adjusted), so the bot's series steps up ~1% at the Sun 12-13 18:00 ET open and LIT's
levels from before it sit ~275 pts low ("Friday's high taken, shorts only" while March's Friday high was not taken).

U. roll_step / roll_repair on real NQ bars moved onto the December 2026 dates (Feb 2026 is EST like December, so 44 whole
   weeks keep every session on its clock): repaired = truth bar for bar; nothing changes without the new month's chart,
   for a wrong-sized step, two steps, a step outside the roll week, an already adjusted series, a second pass; ES too.
I. The PC bot itself (tests/test_roll.py's harness: LiveBot, paper adapter, its own data dir + NinjaTrader folder + archive):
   the chart file carries the step -> the merged 5m and 1m LIT window equals the truth bar for bar on two polls (the archive
   keeps the raw step, the repair runs on every read), LIT's levels, Monday rule, signals and trades equal LIT on the truth,
   the log says what moved; chart still on 12-26 / already adjusted / a 60-pt step: nothing moved (the band is 50% of the gap since 12-15).
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import pcbars  # noqa: E402
from engine.ninjatrader import ET  # noqa: E402

RES = []
COLS = ["time", "open", "high", "low", "close", "volume"]
PX = ["open", "high", "low", "close"]
def _rec_gap(sym, to):
    """The recorded Z26->H27 gap the TradingView history is back-adjusted by (data/<SYM>_rolls.json): night-1215 rolllevels,
    the bot lifts by this (was a hand-measured 275.50 for NQ / 65.00 for ES: 5 ticks off the backtest's levels)."""
    import json
    with open(os.path.join(ROOT, "data", f"{sym}_rolls.json"), encoding="utf-8") as fh:
        return float(next(r["gap"] for r in json.load(fh)["rolls"] if r["to"] == to))


GAP = _rec_gap("NQ", "NQH27")                # 276.75
ES_GAP = _rec_gap("ES", "ESH27")             # 63.75
SHIFT = 308 * 86400                          # Sun 2026-02-08 18:00 EST -> Sun 2026-12-13 18:00 EST (44 weeks)


def check(name, ok, info=None):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:600]) if not ok and info is not None else ''}", flush=True)
    RES.append(bool(ok))


def at(y, m, d, hh=0, mm=0):
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp())


STEP_T = at(2026, 12, 13, 18, 0)


def truth(tf, days=40):
    """Real NQ bars (data/NQ_<tf>.csv) of the 40 days before Tue 2026-02-10, moved onto the December 2026 dates."""
    df = pd.read_csv(os.path.join(ROOT, "data", f"NQ_{tf}.csv"))
    z = at(2026, 2, 10, 17, 0)
    df = df[(df["time"] >= z - days * 86400) & (df["time"] < z)]
    df = df[~((df["high"] == df["low"]) & (df["volume"] <= 0))].copy()
    df["time"] = df["time"] + SHIFT
    return df[COLS].reset_index(drop=True)


def plus(df, pts, before=None):
    df = df.copy()
    m = np.ones(len(df), bool) if before is None else (df["time"].to_numpy() < before)
    for c in PX:
        df.loc[m, c] = df.loc[m, c] + pts
    return df


def maxdiff(a, b, t0=None, t1=None):
    if t0 is not None:
        a = a[(a["time"] >= t0) & (a["time"] < t1)]
        b = b[(b["time"] >= t0) & (b["time"] < t1)]
    m = a.merge(b, on="time", suffixes=("", "_r"))
    if not len(m):
        return float("inf"), False
    return max(float(np.abs(m[c] - m[c + "_r"]).max()) for c in PX), len(m) == len(a) == len(b)


# ------------------------------------------------------------------------------------------------ U. the function
def unit():
    T5 = truth("5m")
    mixed = plus(T5, -GAP, before=STEP_T)                # the chart: old month before the Sunday open, new month after
    st = pcbars.roll_step(mixed, "NQ", "MNQ 03-27")
    check("U1. the step is found at Sun 12-13 18:00 ET (spread + the weekend's +46 move)",
          st is not None and st[0] == STEP_T and abs(st[1] - (GAP + 46.0)) < 1e-6 and st[2] == GAP, st)
    rep, info = pcbars.roll_repair(mixed, "NQ", "MNQ 03-27")
    d, same = maxdiff(rep, T5)
    check(f"U2. repaired = the truth bar for bar (older bars {GAP:+.2f}, the recorded gap; newer untouched), the input frame untouched",
          d < 1e-9 and same and info and info["bars"] == int((T5["time"] < STEP_T).sum())
          and maxdiff(mixed, plus(T5, -GAP, before=STEP_T))[0] < 1e-9, (d, same, info))
    check("U3. NQ chart contract names: 'NQ 03-27' works, 'MNQ 12-26' / None / '' change nothing",
          pcbars.roll_step(mixed, "NQ", "NQ 03-27") is not None
          and all(pcbars.roll_repair(mixed, "NQ", c)[1] is None for c in ("MNQ 12-26", None, "")))
    check("U4. an already adjusted series (no step) changes nothing; a second pass over the repaired one changes nothing",
          pcbars.roll_repair(T5, "NQ", "MNQ 03-27")[1] is None and pcbars.roll_repair(rep, "NQ", "MNQ 03-27")[1] is None)
    wrong = plus(T5, -60.0, before=STEP_T)
    check("U5. a step of the wrong size (60 pts + the weekend's 46: not this roll) changes nothing (fails closed)",
          pcbars.roll_repair(wrong, "NQ", "MNQ 03-27")[1] is None)
    t_wed = at(2026, 12, 9, 18, 0)
    wed = plus(plus(T5, -GAP, before=STEP_T), -GAP, before=t_wed)
    check("U6a. a roll-sized jump at a mid-week open (1 h pause) is never a candidate: only the weekend step is repaired",
          (pcbars.roll_repair(wed, "NQ", "MNQ 03-27")[1] or {}).get("t") == STEP_T)
    tt, h0, h1 = T5["time"].to_numpy(), at(2026, 12, 9, 9, 0), at(2026, 12, 10, 14, 0)   # a 29-h feed hole Wed-Thu
    move = float(T5["open"][tt >= h1].iloc[0] - T5["close"][tt < h0].iloc[-1])     # the market's own move over the hole
    hole = plus(plus(T5, -GAP, before=STEP_T), -(GAP - move), before=h1)[(tt < h0) | (tt >= h1)].reset_index(drop=True)
    check("U6b. two roll-sized steps after >= 24 h pauses in the roll week (a feed hole): ambiguous, nothing changes",
          pcbars.roll_repair(hole, "NQ", "MNQ 03-27")[1] is None)
    early = plus(T5, -GAP, before=at(2026, 12, 6, 18, 0))
    check("U7. the same step before the roll week (Sun 12-06) changes nothing",
          pcbars.roll_repair(early, "NQ", "MNQ 03-27")[1] is None)
    real_gap = T5.copy()
    i = int(np.nonzero(real_gap["time"].to_numpy() >= t_wed)[0][0])
    real_gap.loc[i:, PX] = real_gap.loc[i:, PX] + 87.25
    check("U8. a real +87.25 market gap at a session open (Wed 12-09 18:00 on the PC) is not a roll: nothing changes",
          pcbars.roll_repair(real_gap, "NQ", "MNQ 03-27")[1] is None)
    T1 = truth("1m")
    rep1, info1 = pcbars.roll_repair(plus(T1, -GAP, before=STEP_T), "NQ", "MNQ 03-27")
    check("U9. 1m bars: the same step, repaired to the truth", info1 is not None and maxdiff(rep1, T1)[0] < 1e-9, info1)
    es = T5.copy()
    for c in PX:
        es[c] = (es[c] / 3.66).round(2)                  # an ES-sized price (~7,080), same shape
    es_mixed = plus(es, -ES_GAP, before=STEP_T)
    rep_es, info_es = pcbars.roll_repair(es_mixed, "ES", "MES 03-27")
    check(f"U10. ES (MES 03-27): repaired by {ES_GAP:+.2f}; a 120-pt (NQ-sized) ES step changes nothing",
          info_es is not None and info_es["gap"] == ES_GAP and maxdiff(rep_es, es)[0] < 1e-6
          and pcbars.roll_repair(plus(es, -120.0, before=STEP_T), "ES", "MES 03-27")[1] is None, info_es)
    check("U11. a symbol without a known roll (GC) and an empty frame change nothing",
          pcbars.roll_repair(mixed, "GC", "MGC 02-27")[1] is None and pcbars.roll_repair(T5.iloc[0:0], "NQ", "MNQ 03-27")[1] is None)


# ------------------------------------------------------------------------------------------------ I. the PC bot
def _pc(tmp, name, tv5, tv1):
    """tests/test_roll.PC + the rolls files the real PC has in data/ (the bot reads the recorded gap there)."""
    from tests import test_roll as R
    pc = R.PC(tmp, name, tv5, tv1)
    for f in ("NQ_rolls.json", "ES_rolls.json"):
        shutil.copy(os.path.join(ROOT, "data", f), os.path.join(pc.data, f))
    return pc


DEC_GAP = 275.5                              # engine/contracts.LEGACY["NQH27"]: the fallback with no record of the roll


def _pc_dec(tmp, name, tv5, tv1):
    """tests/test_roll.PC with the roll calendar the PC has tonight: anchor NQZ26, the Z26->H27 roll not recorded yet."""
    import json
    from tests import test_roll as R
    pc = R.PC(tmp, name, tv5, tv1)
    for sym in ("NQ", "ES"):
        with open(os.path.join(ROOT, "data", f"{sym}_rolls.json"), encoding="utf-8") as fh:
            j = json.load(fh)
        j["rolls"] = [r for r in j["rolls"] if not str(r.get("to", "")).endswith("H27")]
        j["anchor"] = f"{sym}Z26"
        with open(os.path.join(pc.data, f"{sym}_rolls.json"), "w", encoding="utf-8") as fh:
            json.dump(j, fh)
    return pc


def write_feed(folder, b1, b5, upto, inst):
    d = os.path.join(folder, "le_feed")
    os.makedirs(d, exist_ok=True)
    for name, df, secs, days in (("MNQ_1m.csv", b1, 60, 14), ("MNQ_5m.csv", b5, 300, 29)):
        x = df[(df["time"] >= upto - days * 86400) & (df["time"] + secs <= upto)]
        x[COLS].to_csv(os.path.join(d, name), index=False)
    open(os.path.join(d, "MNQ_instrument.txt"), "w").write(inst)


def lit_all(df5, df1, now):
    from engine import lit, lit_live
    from engine.lab_adapter import live_model
    P = {**lit.DEFAULTS, **(live_model().get("lit") or {})}
    keep = {}
    res = lit_live.run(df5[df5["time"] + 300 <= now], P, one_min=df1[df1["time"] + 60 <= now], now=now, sym="NQ", keep=keep)
    sig = [(int(s["t"]), int(s["dir"]), round(float(s["limit_px"]), 2), round(float(s["stop_px"]), 2))
           for s in keep["R"]["signals"]]
    tr = [(t["entry_t"], t["dir"], round(t["entry"], 2), round(t["stop"], 2), round(t["target"], 2), t["qty"])
          for t in res["trades"]]
    return sig, tr


def monday(df5, upto):
    from engine import lit
    from engine.data import from_frame
    M = lit.Market(bars=from_frame("NQ", "5m", df5[COLS].reset_index(drop=True)))
    k = next((i for i, x in enumerate(M.ctx) if x["date"] == "2026-12-14"), None)
    if k is None:
        return None, None
    last = int(np.searchsorted(df5["time"].to_numpy(), upto, side="right")) - 1
    return lit.monday_state(M, k, last), M.ctx[k].get("pdh")


def bot_part(tmp):
    # red-team 12-15: the PC's world tonight = a DECEMBER-basis TradingView export (to Thu 12-03) with the roll calendar of
    # that commit (anchor NQZ26, no Z26->H27 record), so the bot lifts by the hand-measured fallback (+275.50, engine/
    # contracts.LEGACY); with a March-basis export the day-by-day alignment takes over (tests/test_contracts P, test_roll_levels R)
    GAP = DEC_GAP
    from tests import test_roll as R
    from engine.lit_live import window_start
    T5, T1 = truth("5m"), truth("1m")
    O5, O1 = plus(T5, -GAP), plus(T1, -GAP)
    tv_end = at(2026, 12, 3, 17, 0)                       # the PC's TradingView export ends Thu 12-03 (old month)
    mix5, mix1 = plus(T5, -GAP, before=STEP_T), plus(T1, -GAP, before=STEP_T)

    pc = _pc_dec(tmp, "I_fix", O5[O5.time < tv_end], O1[O1.time < tv_end])
    polls = [at(2026, 12, 14, 9, 0), at(2026, 12, 14, 11, 30)]
    bad, levels_ok = [], []
    for now in polls:
        write_feed(pc.folder, mix1, mix5, now - now % 60, "MNQ 03-27")
        d5, d1 = pc.poll(now)
        ws = window_start(now)
        e5, s5 = maxdiff(d5, T5, ws, now - 300)
        e1, s1 = maxdiff(d1, T1, int(d1["time"].min()), now - 60)
        if not (e5 < 1e-9 and s5 and e1 < 1e-9 and s1):
            bad.append((now, e5, s5, e1, s1))
        t1w = T1[T1.time.isin(set(d1.time))]
        got, want = lit_all(d5, d1, now), lit_all(T5[T5.time < now], t1w, now)
        if got != want:
            bad.append(("lit", now, len(got[0]), len(want[0]), len(got[1]), len(want[1])))
        levels_ok.append(R.lvl_diff(R.levels(d5[d5.time >= ws], ["2026-12-11", "2026-12-14"]),
                                    R.levels(T5[(T5.time >= ws) & (T5.time < now)], ["2026-12-11", "2026-12-14"])))
    check("I1. chart file with the step, 2 polls Mon 12-14: the merged 5m + 1m LIT window = the truth bar for bar, LIT's "
          "signals and trades = LIT on the truth", not bad, bad)
    check("I2. LIT's levels (PDH/PDL, PWH/PWL, PMH/PML, gaps) for Fri 12-11 and Mon 12-14 = the truth's",
          max(levels_ok) < 1e-9, levels_ok)
    arc = pcbars.archive_read("NQ", "5m", pc.arc)
    check("I3. the files on disk are untouched: the archive still holds the raw step (the repair is on every read)",
          len(arc) and pcbars.roll_step(arc, "NQ", "MNQ 03-27") is not None)
    check("I4. the log names the repair once per symbol/frame ('moved ... onto MNQ 03-27'), health.roll_repair filled",
          any("moved" in x and "MNQ 03-27" in x for x in pc.log()) and (pc.bot.health.get("roll_repair") or {}).get("NQ_5m"),
          pc.log()[:6])

    # the Monday rule the owner saw: on the raw (unrepaired) series Friday's high reads 'taken'; repaired = the truth
    now = polls[-1]
    raw5 = mix5[mix5.time < now]
    mon_raw, pdh_raw = monday(raw5, now - 300)
    mon_fix, pdh_fix = monday(d5[d5.time < now], now - 300)
    mon_tru, pdh_tru = monday(T5[T5.time < now], now - 300)
    check("I5. Monday rule + Friday's high: repaired = truth; the raw series' Friday high sits the gap low",
          mon_fix == mon_tru and pdh_fix is not None and abs(pdh_fix - pdh_tru) < 1e-9
          and pdh_raw is not None and abs((pdh_tru - pdh_raw) - GAP) < 1e-6,
          (mon_raw, pdh_raw, mon_fix, pdh_fix, mon_tru, pdh_tru))

    # controls on the same bot: nothing moves
    for name, b5, b1, inst, want_off in (("chart still MNQ 12-26", mix5, mix1, "MNQ 12-26", GAP),
                                         ("already back-adjusted", T5, T1, "MNQ 03-27", 0.0),
                                         ("a 60-pt step (not this roll)", plus(T5, -60.0, before=STEP_T),
                                          plus(T1, -60.0, before=STEP_T), "MNQ 03-27", 60.0)):
        pc2 = _pc_dec(tmp, "I_" + name.split()[0] + name.split()[-1].strip("()"), O5[O5.time < tv_end] + 0 if want_off == GAP
                   else plus(O5[O5.time < tv_end], GAP - want_off), O1[O1.time < tv_end] if want_off == GAP
                   else plus(O1[O1.time < tv_end], GAP - want_off))
        now = polls[0]
        write_feed(pc2.folder, b1, b5, now - now % 60, inst)
        d5, _d1 = pc2.poll(now)
        fri = d5[(d5.time >= at(2026, 12, 11, 9, 30)) & (d5.time < at(2026, 12, 11, 16, 0))]
        tf = T5[T5.time.isin(set(fri.time))]
        off = float(np.median(tf["close"].to_numpy() - fri["close"].to_numpy())) if len(fri) else None
        check(f"I6. control, {name}: nothing moved (Friday sits {want_off:+.2f} pts under the truth as NinjaTrader gave it)",
              off is not None and abs(off - want_off) < 1e-6 and not (pc2.bot.health.get("roll_repair") or {}).get("NQ_5m"),
              (off, pc2.bot.health.get("roll_repair")))


def main():
    unit()
    tmp = tempfile.mkdtemp(prefix="rollfix_")
    try:
        bot_part(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n = sum(RES)
    print(f"\n{n}/{len(RES)} rollfix checks passed")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
