"""Night 12-15 rolllevels: are the live LIT levels still built from a mix of December and March prices?

    python -X utf8 research/night-1215/rolllevels/prove_mixed.py

Replays the PC bot's own bar merge (engine/live.py LiveBot._merged via tests/test_roll.PC: TradingView export + NinjaTrader
archive + NinjaTrader chart file + roll repair) on real NQ bars moved onto the December 2026 dates, the way the PC holds them
TODAY: the TradingView export (data/NQ_5m.csv on the PC = this repo's file) is already back-adjusted onto March (NQH27,
+276.75) up to Fri 12-11; NinjaTrader's chart + the bot's archive still hold December's own prices before the Sun 12-13 open.
Then compares LIT's levels (PDH/PDL, PWH/PWL, PMH/PML, gaps) on the merged window with the clean back-adjusted truth.
"""
import os, sys, shutil, tempfile, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from tests import test_rollfix as F, test_roll as R
from engine import pcbars
from engine.lit_live import window_start

GAP = float(sys.argv[1]) if len(sys.argv) > 1 else 276.75     # the recorded Z26->H27 gap (data/NQ_rolls.json)
COLS = F.COLS


def scenario(tmp, name, tv_end, arc_from, now, days):
    T5, T1 = F.truth("5m", 75), F.truth("1m", 75)
    mix5, mix1 = F.plus(T5, -GAP, before=F.STEP_T), F.plus(T1, -GAP, before=F.STEP_T)
    pc = R.PC(tmp, name, T5[T5.time < tv_end], T1[T1.time < tv_end])
    for f in ("NQ_rolls.json", "ES_rolls.json"):
        shutil.copy(os.path.join(ROOT, "data", f), os.path.join(pc.data, f))
    os.makedirs(pc.arc, exist_ok=True)
    a5 = mix5[(mix5.time >= arc_from) & (mix5.time + 300 <= now)]
    a1 = mix1[(mix1.time >= max(arc_from, now - 40 * 86400)) & (mix1.time + 60 <= now)]
    a5[COLS].to_csv(pcbars.archive_path("NQ", "5m", pc.arc), index=False)
    a1[COLS].to_csv(pcbars.archive_path("NQ", "1m", pc.arc), index=False)
    F.write_feed(pc.folder, mix1, mix5, now - now % 60, "MNQ 03-27")
    d5, d1 = pc.poll(now)
    ws = window_start(now)
    w = d5[d5.time >= ws]
    t = T5[(T5.time >= ws) & (T5.time < now)]
    m = w.merge(t, on="time", suffixes=("", "_t"))
    off = (m["close"] - m["close_t"]).round(2)
    lv_live, lv_true = R.levels(w, days), R.levels(t, days)
    worst = R.lvl_diff(lv_live, lv_true)
    print(f"\n== {name}: window from {F.dt.datetime.fromtimestamp(ws, F.ET):%m-%d}, {len(w)} bars")
    print("   offset live - truth (pts) -> bars:", dict(off.value_counts().sort_index()))
    print(f"   worst LIT level error: {worst:.2f} pts")
    for d in days:
        for k in ("pdh", "pdl", "pwh", "pwl", "pmh", "pml"):
            a, b = lv_live.get(d, {}).get(k), lv_true.get(d, {}).get(k)
            if a != b:
                print(f"     {d} {k}: live {a}  truth {b}")
    T1w = T1[T1.time.isin(set(d1.time))]
    got, want = F.lit_all(d5, d1, now), F.lit_all(T5[T5.time < now], T1w, now)
    print(f"   LIT signals live/truth: {len(got[0])}/{len(want[0])}, differing: {len(set(got[0]) ^ set(want[0]))}; "
          f"trades differing: {len(set(got[1]) ^ set(want[1]))} of {len(want[1])}; by time+side only: signals "
          f"{len({x[:2] for x in got[0]} ^ {x[:2] for x in want[0]})}, trades {len({x[:2] for x in got[1]} ^ {x[:2] for x in want[1]})}")
    rr = pc.bot.health.get("roll_repair")
    print("   roll_repair:", rr)
    return worst


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(prefix="rolllevels_")
    try:
        now = F.at(2026, 12, 15, 10, 0)
        days = ["2026-12-14", "2026-12-15"]
        out = {}
        out["today_tv_to_1211_arc_since_1019"] = scenario(tmp, "A today: TV export (March) to Fri 12-11, archive since 10-19",
                                                          F.at(2026, 12, 11, 17, 0), F.at(2026, 10, 19), now, days)
        out["today_tv_to_1211_arc_since_1120"] = scenario(tmp, "B today: TV export to Fri 12-11, archive only since 11-20",
                                                          F.at(2026, 12, 11, 17, 0), F.at(2026, 11, 20), now, days)
        out["after_refresh_tv_to_1214"] = scenario(tmp, "C after the next data refresh: TV export to Mon 12-14 (March)",
                                                   F.at(2026, 12, 14, 17, 0), F.at(2026, 11, 20), now, days)
        print("\nworst level error per scenario (pts):", json.dumps(out))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
