"""find-money 2026-12-02: the payout / pass lines Claude and the owner read are the real ones.

    python -X utf8 -m tests.test_find_money_paylines        (~3 s, temp files only)

  a. engine/mffu_view.money_view: ATLAS's first payout at MFFU's minimum (owner 2026-11-23, first_at_min) = $250 at $1,350 on a
     25K ($467 to go at $883); without it the max request as before ($1,000 at $2,100)
  b. engine/board_events.account_rows: the PC's own "to go" wins when it is larger (a Rapid's 30% best-day line); the plan's
     target when it is not; the first_at_min flag reaches the board row (tools/board.py prints "to the first $250 request")
  c. engine/rapid.RapidAtlas.eval_view: a Rapid eval at +$1,600 with a $700 best day reports pass_line $2,343 and $743 to go;
     with a $400 best day, today's $1,500 target
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import board_events as BE  # noqa: E402
from engine import mffu_view as MV  # noqa: E402

RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:500]}"), flush=True)


def main() -> int:
    a = MV.money_view(25883.0, 24401.0, None, True, "Builder 25K ATLAS", first_at_min=True)
    check("a. first at the minimum: $250 at $1,350, $467 to go", (a["payout_ask"], a["payout_at"], a["payout_need"]) == (250.0, 1350.0, 467.0), a)
    b = MV.money_view(25883.0, 24401.0, None, True, "Builder 25K ATLAS")
    # owner rule 2026-11-23: the FIRST payout is at MFFU's minimum by default ($250 at $1,350), then the max request ($1,000 at $2,100)
    check("a. default: the minimum first ($250 at $1,350, $467 to go), then the max request $1,000 at $2,100",
          (b["payout_ask"], b["payout_at"], b["payout_need"], b.get("then_ask"), b.get("then_at")) == (250.0, 1350.0, 467.0, 1000.0, 2100.0), b)
    c = MV.money_view(50500.0, None, 2000.0, True, "Builder 50K", first_at_min=True)
    check("a. a 50K first at the minimum: $500 at $2,600", (c["payout_ask"], c["payout_at"]) == (500.0, 2600.0), c)

    plan = {"accounts": [{"key": "rapid1", "name": "Rapid EOD 25K", "plan": "MFFU Rapid EOD 25K", "stage": "eval"},
                         {"key": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K", "stage": "funded"}]}
    now = time.time()
    live = {"rapid1": {"balance": 26600.0, "room": 900.0, "floor": 25700.0, "to_pass": 743.0, "t": now, "stage": "eval"},
            "atlas": {"balance": 25883.0, "room": 1482.0, "floor": 24401.0, "t": now, "stage": "funded", "first_at_min": True}}
    rows = {r["key"]: r for r in BE.account_rows([], plan, live, now)}
    r = rows.get("rapid1") or {}
    rules = BE._rules("MFFU Rapid EOD 25K")
    if rules:
        check("b. Rapid: the PC's $743 (30% line) beats the plan's $0 (balance over $26,500): not 'passed'",
              r.get("to_pass") == 743.0 and r.get("stage") == "eval", r)
    else:
        check("b. Rapid: the PC's $743 is kept (no plan rules for it)", r.get("to_pass") == 743.0, r)
    live["rapid1"]["to_pass"] = 100.0
    live["rapid1"]["balance"] = 26000.0
    rows = {r["key"]: r for r in BE.account_rows([], plan, live, now)}
    check("b. a smaller PC 'to go' never hides the plan's target", rows["rapid1"].get("to_pass") in (500.0, 100.0) and
          (not rules or rows["rapid1"]["to_pass"] == 500.0), rows["rapid1"])
    check("b. ATLAS's first_at_min reaches the board row", rows["atlas"].get("first_at_min") is True, rows["atlas"])

    from engine import multi_account as MA, rapid
    from tests.test_rapid import Clock, T0, make_bot, ts
    tmp = tempfile.mkdtemp(prefix="fm_paylines_")
    os.environ["LE_LIT_LEARNING"] = os.path.join(tmp, "no_learning.json")
    try:
        clock = Clock(ts(2026, 10, 27, 10, 0))
        bot = make_bot(os.path.join(tmp, "b"), clock, {"account": "Sim205", "eval_start": "2026-10-21", "armed": False,
                                                       "plan": "mffu_rapid_eod_25k"})
        A = bot.acct_r
        A.closes[:] = [[d, T0 + i * 86400, v, T0 + i * 86400 - 60] for i, (d, v) in
                       enumerate((("2026-10-21", 700.0), ("2026-10-22", 300.0), ("2026-10-23", 300.0), ("2026-10-26", 300.0)))]
        ev = A.eval_view(clock.t)
        check("c. +$1,600, best $700: pass line $2,343.33, $743 to go, not passed",
              ev.get("pass_line") == 2343.33 and ev.get("to_target") == 743.33 and ev.get("status") == "open", ev)
        A.closes[:] = [[d, T0 + i * 86400, 400.0, T0 + i * 86400 - 60] for i, d in
                       enumerate(("2026-10-21", "2026-10-22", "2026-10-23", "2026-10-26"))]
        ev = A.eval_view(clock.t)
        check("c. best $400: no pass line, passed", "pass_line" not in ev and ev.get("status") == "passed", ev)
    finally:
        MA.ADAPTER_FACTORY = None
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed", flush=True)
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
