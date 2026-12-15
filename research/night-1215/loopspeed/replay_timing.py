"""Real timing numbers of the live poll on a replay (night-1215-loopspeed / chronos engineering targets).

The real engine.live.LiveBot (LIT) + account B (ATLAS) on fake NinjaTrader, polled by its OWN scheduler (+2 s / +32 s) over
whole sessions, wall clock (LE_TEST_WALL_CLOCK=1). Reports p50 / p95 of: bars read, LIT strategy calc, ATLAS model run at
each 5m open, poll start -> ATLAS order prepared, whole poll; from engine/poll_waterfall rows + health poll_steps.

    python -X utf8 research/night-1215/loopspeed/replay_timing.py [--days 2026-02-10,2026-03-04] [--from 08:00 --to 16:00]
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time

os.environ.setdefault("LE_TEST_WALL_CLOCK", "1")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)

from engine import live, poll_waterfall as PW  # noqa: E402
from tests import test_loopspeed as T  # noqa: E402
from tests.test_second_account_b import ab_block, bot_b, install_factory  # noqa: E402
from tests.test_second_route import Harness, Ref, at  # noqa: E402


def q(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))], 1) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="2026-02-10,2026-03-04")
    ap.add_argument("--from", dest="a", default="08:00")
    ap.add_argument("--to", dest="z", default="16:00")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "replay_timing.json"))
    a = ap.parse_args()
    H = Harness(Ref())
    install_factory(H)
    steps, rows, t0 = {}, [], time.time()
    try:
        for day in a.days.split(","):
            h1, m1 = map(int, a.a.split(":"))
            h2, m2 = map(int, a.z.split(":"))
            start, end = at(day, h1, m1), at(day, h2, m2)
            b, fake = bot_b(H, f"rt_{day}", start, ab_block("builder25k", day))
            b.cfg["waterfall_path"] = os.path.join(H.tmp, f"wf_{day}.jsonl")
            polls = T.simulate(H, b, fake, start + 2, end)
            for _w, _e, p in polls:
                for k, v in (p.get("ms") or {}).items():
                    steps.setdefault(k, []).append(v)
                steps.setdefault("total", []).append(p.get("total_ms") or 0)
            rows += PW.load(b.cfg["waterfall_path"])
            print(f"{day}: {len(polls)} polls, B trades {sum(1 for r in b.acct_b.ledger if r.get('side') in ('buy', 'sell'))}, "
                  f"{time.time() - t0:.0f} s", flush=True)
    finally:
        H.close()
    op = [r for r in rows if r.get("open")]
    ms = lambda xs: [x * 1000 for x in xs if isinstance(x, (int, float))]
    out = {"days": a.days.split(","), "window": [a.a, a.z], "polls": len(rows), "open_polls": len(op), "clock": "wall",
           "steps_ms": {k: {"p50": q(v, 0.5), "p95": q(v, 0.95), "max": max(v)} for k, v in sorted(steps.items(), key=lambda x: -q(x[1], 0.95))},
           "open_ms": {
               "bars_read": {"p50": q(ms([r.get("read") for r in op]), .5), "p95": q(ms([r.get("read") for r in op]), .95)},
               "lit_calc": {"p50": q(ms([r["calc_end"] - r["calc_start"] for r in op if r.get("calc_end") is not None]), .5),
                            "p95": q(ms([r["calc_end"] - r["calc_start"] for r in op if r.get("calc_end") is not None]), .95)},
               "atlas_calc": {"p50": q(ms([r["atlas_open"]["calc_end_s"] - r["atlas_open"]["calc_start_s"] for r in op
                                            if "calc_end_s" in (r.get("atlas_open") or {})]), .5),
                              "p95": q(ms([r["atlas_open"]["calc_end_s"] - r["atlas_open"]["calc_start_s"] for r in op
                                            if "calc_end_s" in (r.get("atlas_open") or {})]), .95)},
               "poll_start_to_atlas_done": {"p50": q(ms([r.get("atlas") for r in op]), .5), "p95": q(ms([r.get("atlas") for r in op]), .95)},
               "whole_poll": {"p50": q(ms([r.get("end") for r in op]), .5), "p95": q(ms([r.get("end") for r in op]), .95)}},
           "summary_le_live": PW.summary(rows), "run_s": round(time.time() - t0)}
    json.dump(out, open(a.out, "w"), indent=1)
    print(json.dumps(out["open_ms"], indent=1))
    print("top steps p95 ms:", {k: v["p95"] for k, v in list(out["steps_ms"].items())[:8]})


if __name__ == "__main__":
    main()
