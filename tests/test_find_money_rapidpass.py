"""find-money 2026-12-02: a Rapid EOD eval must keep trading until MFFU really passes it.

    python -X utf8 -m tests.test_find_money_rapidpass        (~5 s; paper bots, Sim names, temp files)

Before: both lanes stopped at +$1,500 ("eval target reached"), but MFFU's Rapid EOD eval also needs 4 trading days and the best
day <= 30% of the profit. A Rapid at +$1,600 with a $700 best day (MFFU: pass at $2,334) or at +$1,650 after 3 days (3 days never meet 30%) sat idle
for good (no pass, then the 7-day inactivity rule). Now:
  a. pass_target: no best-day rule = the target; $700 best -> $2,343.33 (700 / 0.3 + $10); $400 best -> $1,500
  c. Rapid 25K, $1,600 in 4 days, best $700: LIT's lane AND ATLAS still trade (pass line $2,343, the 30% day cap still on)
  d. Rapid 25K, $1,650 in 3 days (3 days can never meet 30%: best $550 -> line $1,843): both lanes trade on
  e. Rapid 25K, $1,600 in 4 days, best $400: passed -> no trade on either lane (as before)
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import multi_account as MA, rapid  # noqa: E402
from tests.test_rapid import Clock, T0, lane, make_bot, pos_at, ts  # noqa: E402

RESULTS = []
P25 = "mffu_rapid_eod_25k"


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({info})" if info and not cond else ""), flush=True)
    return bool(cond)


def put(A, rows):
    A.closes[:] = [[d, T0 + i * 86400, v, T0 + i * 86400 - 60] for i, (d, v) in enumerate(rows)]


def main() -> int:
    R25 = MA.PRESETS[P25]["rules"]
    check("a. no best-day rule: the target", MA.pass_target({"target": 3000.0, "best_day": None}, {"2026-11-02": 2900.0}) == 3000.0)
    check("a. $700 best day on the Rapid 25K: pass line $2,343.33", MA.pass_target(R25, {"0000-00-00": 900.0, "d1": 700.0, "d2": 300.0})
          == 2343.33, MA.pass_target(R25, {"d1": 700.0}))
    check("a. $400 best day: $1,500", MA.pass_target(R25, {"d1": 400.0, "d2": 400.0}) == 1500.0)
    tmp = tempfile.mkdtemp(prefix="fm_rapidpass_")
    os.environ["LE_LIT_LEARNING"] = os.path.join(tmp, "no_learning.json")
    try:
        clock = Clock(ts(2026, 10, 27, 10, 0))
        b = make_bot(os.path.join(tmp, "b1"), clock, {"account": "Sim205", "eval_start": "2026-10-21", "armed": False, "plan": P25})
        L, A = lane(b), b.acct_r
        now = ts(2026, 10, 27, 10, 0)
        ent = {**pos_at(now, entry=25020.0, stop=25010.0, target=25040.0), "tgt_pts": 20.0}
        put(A, (("2026-10-21", 700.0), ("2026-10-22", 300.0), ("2026-10-23", 300.0), ("2026-10-26", 300.0)))
        st = A._state_raw(now)
        check("c. the eval view says NOT passed ($700 > 30% of $1,600)", A.eval_view(now)["status"] == "open", A.eval_view(now))
        s = A.size({"risk_pts": 10.0, "tgt_pts": 20.0}, st)
        check("c. ATLAS keeps trading toward the real pass line", s["qty"] > 0 and s.get("lock") is None, s)
        q = L.qty_for(ent, now)
        check("c. LIT's lane keeps trading, a winner still <= $427 (30% day cap)",
              q > 0 and q * (20.0 * 2.0 - 1.9) <= 427.5 and any("pass line $2,343" in x for x in L.last_size["reasons"]), (q, L.last_size))
        put(A, (("2026-10-21", 550.0), ("2026-10-22", 550.0), ("2026-10-23", 550.0)))
        clock.t = now = ts(2026, 10, 26, 10, 0)
        ent = {**ent, "entry_t": now}
        check("d. 3 days: NOT passed", A.eval_view(now)["status"] == "open", A.eval_view(now))
        q = L.qty_for(ent, now)
        check("d. 3 days at $1,650 (best $550 > 30%): LIT's lane trades on to the $1,843 line",
              q > 0 and any("pass line $1,843" in x for x in L.last_size["reasons"]), L.last_size)
        s = A.size({"risk_pts": 10.0, "tgt_pts": 20.0}, A._state_raw(now))
        check("d. ATLAS trades on too", s["qty"] > 0, s)
        put(A, (("2026-10-21", 400.0), ("2026-10-22", 400.0), ("2026-10-23", 400.0), ("2026-10-26", 400.0)))
        clock.t = now = ts(2026, 10, 27, 10, 0)
        ent = {**ent, "entry_t": now}
        check("e. $1,600, 4 days, best $400: passed", A.eval_view(now)["status"] == "passed", A.eval_view(now))
        s = A.size({"risk_pts": 10.0, "tgt_pts": 20.0}, A._state_raw(now))
        check("e. passed: ATLAS no trade", s["qty"] == 0 and s.get("lock") == "passed", s)
        check("e. passed: LIT's lane no trade", L.qty_for(ent, now) == 0, L.last_size)
    finally:
        MA.ADAPTER_FACTORY = None
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed", flush=True)
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
