"""After a contract roll, every LIT / ATLAS level is on ONE contract (night-1215 rolllevels).

    python -X utf8 -m tests.test_roll_levels        (~2 min; temp folders only, fake NinjaTrader files, no network)

What it guards: after the Dec->Mar 2026 roll (NQZ26->NQH27, recorded gap +276.75, data/NQ_rolls.json) the PC kept part of its
bar history on December's own prices (NinjaTrader's chart + the bot's archive: a ~1% step at the Sun 12-13 18:00 ET open)
while the TradingView export it merges with is back-adjusted onto March. The 12-14 repair (one hand-made +275.50 entry, run
on the final merged frame) left every level 1.25 pts (5 ticks) under the backtest's, and once the export held bars after the
roll it lifted the export's own adjusted bars a second time (November's high 226 pts off). Fixed at the source
(engine/pcbars.roll_repair on NinjaTrader's bars before the merge, by the RECORDED gap, for every future roll).

R. The PC bot (LiveBot._merged, tests/test_roll.PC harness) on real NQ bars moved onto the December dates, three histories:
   export to Fri 12-11 + archive since 10-19 / since 11-20, export to Mon 12-14: merged 5m + 1m window = the clean
   back-adjusted truth bar for bar; LIT's levels, signals and trades = LIT on the truth; ATLAS (engine/second.run) reads
   the same frame (its view = the truth's).
F. A FUTURE roll with no hand-made entry (Jun->Sep 2027, chart MNQ 09-27, real Jul 2026 bars moved 47 weeks on): recorded
   gap -> the truth exactly; not yet recorded -> lifted by the carry estimate (within 30 pts, never left 300 pts off); the
   chart still on the old month / no rolls file: nothing moves.
U. Units: a mid-week (daily 18:00 open) step is found when there is no weekend one; a 120-day archive that still holds the
   older roll is lifted for both; a second pass changes nothing; a step outside the roll window changes nothing.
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

from engine import pcbars  # noqa: E402
from tests import test_rollfix as F  # noqa: E402

RES = []
COLS, PX = F.COLS, F.PX
GAP = F.GAP                                   # the recorded Z26->H27 gap (+276.75)


def check(name, ok, info=None):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:600]) if not ok and info is not None else ''}", flush=True)
    RES.append(bool(ok))


def pc_with(tmp, name, tv5, tv1, rolls=None):
    from tests import test_roll as R
    pc = R.PC(tmp, name, tv5, tv1)
    if rolls is None:
        for f in ("NQ_rolls.json", "ES_rolls.json"):
            shutil.copy(os.path.join(ROOT, "data", f), os.path.join(pc.data, f))
    elif rolls:
        with open(os.path.join(pc.data, "NQ_rolls.json"), "w", encoding="utf-8") as fh:
            json.dump(rolls, fh)
    return pc


def seed_archive(pc, mix5, mix1, arc_from, now):
    os.makedirs(pc.arc, exist_ok=True)
    mix5[(mix5.time >= arc_from) & (mix5.time + 300 <= now)][COLS].to_csv(pcbars.archive_path("NQ", "5m", pc.arc), index=False)
    mix1[(mix1.time >= max(arc_from, now - 40 * 86400)) & (mix1.time + 60 <= now)][COLS].to_csv(
        pcbars.archive_path("NQ", "1m", pc.arc), index=False)


def window_err(d5, T5, now):
    from engine.lit_live import window_start
    ws = window_start(now)
    return F.maxdiff(d5, T5, ws, now - 300), ws


def atlas_view(df5, df1, now):
    """Every ATLAS strategy switched on (second_model.json's list): [(strategy, entry_t, dir, entry, stop)] of the window."""
    from engine import second
    cfg = second.load_cfg()
    cfg = {**cfg, "strategies": {k: {**v, "on": True} for k, v in (cfg.get("strategies") or {}).items()}}
    try:
        r = second.run(df5[df5["time"] + 300 <= now].reset_index(drop=True), one_min=df1, now=now, cfg=cfg)
    except Exception as e:                       # noqa: BLE001
        return ("error", type(e).__name__)
    return [(k, t.get("entry_t"), t.get("dir"), round(float(t.get("entry") or 0), 2), round(float(t.get("stop") or 0), 2))
            for k, s in sorted((r.get("strategies") or {}).items()) for t in (s.get("trades") or [])]


# ------------------------------------------------------------------------------------------------ R. the PC bot, Dec roll
def real_dec(tmp):
    from tests import test_roll as R
    T5, T1 = F.truth("5m", 75), F.truth("1m", 75)
    mix5, mix1 = F.plus(T5, -GAP, before=F.STEP_T), F.plus(T1, -GAP, before=F.STEP_T)
    now = F.at(2026, 12, 15, 10, 0)
    days = ["2026-12-11", "2026-12-14", "2026-12-15"]
    for tag, tv_end, arc_from in (("export to Fri 12-11, archive since 10-19", F.at(2026, 12, 11, 17), F.at(2026, 10, 19)),
                                  ("export to Fri 12-11, archive since 11-20", F.at(2026, 12, 11, 17), F.at(2026, 11, 20)),
                                  ("export to Mon 12-14 (after a data refresh)", F.at(2026, 12, 14, 17), F.at(2026, 11, 20))):
        pc = pc_with(tmp, "R" + str(abs(hash(tag)) % 10 ** 6), T5[T5.time < tv_end], T1[T1.time < tv_end])
        seed_archive(pc, mix5, mix1, arc_from, now)
        F.write_feed(pc.folder, mix1, mix5, now - now % 60, "MNQ 03-27")
        d5, d1 = pc.poll(now)
        (e5, s5), ws = window_err(d5, T5, now)
        e1, s1 = F.maxdiff(d1, T1, int(d1["time"].min()), now - 60)
        lv = R.lvl_diff(R.levels(d5[d5.time >= ws], days), R.levels(T5[(T5.time >= ws) & (T5.time < now)], days))
        check(f"R. {tag}: merged 5m + 1m LIT window = the clean back-adjusted bars, LIT levels (PDH/PDL, PWH/PWL, "
              f"PMH/PML, gaps) = the truth's", e5 < 1e-9 and s5 and e1 < 1e-9 and s1 and lv < 1e-9, (e5, s5, e1, s1, lv))
        rr = (pc.bot.health.get("roll_repair") or {}).get("NQ_5m") or {}
        check(f"R. {tag}: the bot says what it lifted (recorded gap {GAP:+.2f} onto NQH27)",
              rr.get("gap") == GAP and rr.get("src") in ("recorded", "aligned") and rr.get("to") == "NQH27"
              and any("recorded roll gap" in x for x in pc.log()), (rr, pc.log()[-3:]))
        if tag.startswith("export to Mon"):
            t1w = T1[T1.time.isin(set(d1.time))]
            got, want = F.lit_all(d5, d1, now), F.lit_all(T5[T5.time < now], t1w, now)
            check("R. LIT's signals and trades on the bot's frame = LIT on the truth", got == want,
                  (len(got[0]), len(want[0]), len(got[1]), len(want[1])))
            a, b = atlas_view(d5, d1, now), atlas_view(T5[T5.time < now].reset_index(drop=True), t1w, now)
            check("R. ATLAS (engine/second.run, same frame as LIT): its trades on the bot's frame = on the truth",
                  a == b and a != ("error",), (a[:3] if isinstance(a, list) else a, b[:3] if isinstance(b, list) else b))


# ------------------------------------------------------------------------------------------------ F. a future roll
J_SHIFT = 329 * 86400                         # Jul 2026 -> Jun 2027 (Sun 07-19 -> Sun 06-13), same weekdays, both EDT


def june(tf):
    df = pd.read_csv(os.path.join(ROOT, "data", f"NQ_{tf}.csv"))
    a, z = F.at(2026, 5, 1), F.at(2026, 7, 21, 17)   # no roll inside the moved roll window (Jun 14 2026 lands on May 9)
    df = df[(df["time"] >= a) & (df["time"] < z)]
    df = df[~((df["high"] == df["low"]) & (df["volume"] <= 0))].copy()
    df["time"] = df["time"] + J_SHIFT
    return df[COLS].reset_index(drop=True)


def future(tmp):
    import engine.ninjatrader as NT
    T5, T1 = june("5m"), june("1m")
    step_t = F.at(2027, 6, 13, 18)
    G = 289.25                                  # a Jun->Sep sized gap (Jun 2026's recorded one)
    mix5, mix1 = F.plus(T5, -G, before=step_t), F.plus(T1, -G, before=step_t)
    now = F.at(2027, 6, 15, 10, 0)
    tv_end = F.at(2027, 6, 4, 17)
    rec = {"sym": "NQ", "anchor": "NQU27", "carry_pct": 0.01017289649718963,
           "rolls": [{"from": "NQM27", "to": "NQU27", "gap": G}]}
    est = {"sym": "NQ", "anchor": "NQM27", "carry_pct": 0.01017289649718963, "rolls": []}
    real = NT.nt_instrument
    NT.nt_instrument = lambda root="MNQ", today=None: f"{root} 09-27"
    try:
        pc = pc_with(tmp, "F_rec", T5[T5.time < tv_end], T1[T1.time < tv_end], rec)
        seed_archive(pc, mix5, mix1, F.at(2027, 5, 10), now)
        F.write_feed(pc.folder, mix1, mix5, now - now % 60, "MNQ 09-27")
        d5, _ = pc.poll(now)
        (e5, s5), _ = window_err(d5, T5, now)
        check(f"F. Jun->Sep 2027 (no hand-made entry), gap recorded {G:+.2f}: the window = the truth bar for bar",
              e5 < 1e-9 and s5, (e5, s5, pc.bot.health.get("roll_repair")))
        pc = pc_with(tmp, "F_est", F.plus(T5[T5.time < tv_end], -G), F.plus(T1[T1.time < tv_end], -G), est)
        seed_archive(pc, mix5, mix1, F.at(2027, 5, 10), now)
        F.write_feed(pc.folder, mix1, mix5, now - now % 60, "MNQ 09-27")
        d5, _ = pc.poll(now)
        (e5, s5), _ = window_err(d5, T5, now)
        rr = (pc.bot.health.get("roll_repair") or {}).get("NQ_5m") or {}
        check("F. not recorded yet: lifted by the carry estimate (price x carry_pct), within 30 pts of the truth, one basis",
              e5 < 30 and s5 and rr.get("src") == "estimate", (e5, s5, rr))
        pc = pc_with(tmp, "F_none", F.plus(T5[T5.time < tv_end], -G), F.plus(T1[T1.time < tv_end], -G), {})
        seed_archive(pc, mix5, mix1, F.at(2027, 5, 10), now)
        F.write_feed(pc.folder, mix1, mix5, now - now % 60, "MNQ 09-27")
        d5, _ = pc.poll(now)
        check("F. no rolls file at all: nothing moves (fails closed, as before)",
              not (pc.bot.health.get("roll_repair") or {}).get("NQ_5m"), pc.bot.health.get("roll_repair"))
    finally:
        NT.nt_instrument = real
    st = pcbars.roll_repair(mix5, "NQ", "MNQ 06-27")[1]
    check("F. chart still on the old month (MNQ 06-27 has no step of its own here): nothing moves", st is None, st)


# ------------------------------------------------------------------------------------------------ U. units
def units(tmp):
    T5 = F.truth("5m", 60)
    d = os.path.join(tmp, "U")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "NQ_rolls.json"), "w", encoding="utf-8") as fh:
        json.dump({"sym": "NQ", "rolls": [{"from": "NQZ26", "to": "NQH27", "gap": GAP}]}, fh)
    t_thu = F.at(2026, 12, 10, 18)
    mid = F.plus(T5, -GAP, before=t_thu)
    rep, info = pcbars.roll_repair(mid, "NQ", "MNQ 03-27", data_dir=d)
    check("U1. a chart switched mid-week (step at the Thu 12-10 18:00 daily open, no weekend step): found, = the truth",
          info is not None and info["t"] == t_thu and F.maxdiff(rep, T5)[0] < 1e-9, info)
    check("U2. a second pass over the repaired frame changes nothing",
          pcbars.roll_repair(rep, "NQ", "MNQ 03-27", data_dir=d)[1] is None)
    with open(os.path.join(d, "NQ_rolls.json"), "w", encoding="utf-8") as fh:
        json.dump({"sym": "NQ", "rolls": [{"from": "NQZ26", "to": "NQH27", "gap": GAP},
                                          {"from": "NQH27", "to": "NQM27", "gap": 250.0}]}, fh)
    mixed = F.plus(T5, -GAP, before=F.STEP_T)
    rep, info = pcbars.roll_repair(mixed, "NQ", "MNQ 06-27", data_dir=d)
    check("U3. chart already on the NEXT contract (MNQ 06-27) with the older Dec step still in a 120-day archive: the older "
          "roll is lifted too", info is not None and info["to"] == "NQH27" and F.maxdiff(rep, T5)[0] < 1e-9, info)
    early = F.plus(T5, -GAP, before=F.at(2026, 11, 29, 18))
    check("U4. the same step outside the roll window (Sun 11-29) changes nothing",
          pcbars.roll_repair(early, "NQ", "MNQ 03-27", data_dir=d)[1] is None)
    check("U5. contract names: 'MNQ 03-27' / 'NQ 03-27' -> NQH27; nonsense -> None",
          pcbars.contract_code("NQ", "MNQ 03-27") == "NQH27" and pcbars.contract_code("NQ", "NQ 03-27") == "NQH27"
          and pcbars.contract_code("NQ", "MNQ 13-27") is None and pcbars.contract_code("NQ", None) is None)
    sp = pcbars.roll_spec("NQ", "NQH27")
    check("U6. the repo's own rolls file gives the Dec 2026 roll as recorded (+276.75, window 12-09..12-19 ET)",
          sp and sp["gap"] == 276.75 and sp["src"] == "recorded"
          and dt.datetime.fromtimestamp(sp["from_t"], F.ET).strftime("%m-%d") == "12-09"
          and dt.datetime.fromtimestamp(sp["until_t"], F.ET).strftime("%m-%d") == "12-19", sp)


def main():
    from engine import alerts, news
    alerts.send = lambda *a, **kw: None
    news.volatility = lambda *a, **kw: None
    news.ff_calendar = lambda: []
    tmp = tempfile.mkdtemp(prefix="le_rolllevels_")
    undo = pcbars.install_yahoo_guard()
    try:
        units(tmp)
        real_dec(tmp)
        future(tmp)
    finally:
        undo()
        shutil.rmtree(tmp, ignore_errors=True)
    n = sum(RES)
    print(f"\n{n}/{len(RES)} roll-levels checks passed")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
