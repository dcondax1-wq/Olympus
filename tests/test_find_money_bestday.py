"""find-money 2026-12-02: a Rapid EOD eval day over the bot's 30% day cap ($427 on the 25K; usually a hand close) moves MFFU's
pass line to best day / 30%: ONE push that day with the new line.

    python -X utf8 -m tests.test_find_money_bestday        (~3 s; paper bot, Sim name, temp files)

  a. +$300 today: no push
  b. +$900 today (a hand close): one push "... MFFU now needs $3,000 profit to pass", one sentence <= 110 characters
  c. a second poll the same day: no second push; funded: never
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import multi_account as MA  # noqa: E402
from tests.test_rapid import Clock, make_bot, ts  # noqa: E402

RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:500]}"), flush=True)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="fm_bestday_")
    os.environ["LE_LIT_LEARNING"] = os.path.join(tmp, "no_learning.json")
    try:
        now = ts(2026, 12, 3, 11, 0)
        b = make_bot(os.path.join(tmp, "b"), Clock(now), {"account": "Sim205", "eval_start": "2026-12-01", "armed": False,
                                                          "plan": "mffu_rapid_eod_25k"})
        A = b.acct_r
        sent = []
        A._push_text = lambda title, body, key: sent.append((title, body, key))
        A.closes[:] = [["2026-12-03", now - 600, 300.0, now - 900]]
        A._bestday_watch(now)
        check("a. +$300: no push", sent == [], sent)
        A.closes.append(["2026-12-03", now - 300, 600.0, now - 400])
        A._bestday_watch(now)
        check("b. +$900: one push with the new pass line ($3,000)", len(sent) == 1 and "$3,000" in sent[0][1] and "$900" in sent[0][1]
              and sent[0][2] == "bestday:2026-12-03" and len(sent[0][1]) <= 110, sent)
        A._bestday_watch(now + 60)
        check("c. same day again: no second push", len(sent) == 1, sent)
        A.spec["stage"] = "funded"
        A._bd_sent = None
        A._bestday_watch(now + 120)
        check("c. funded: never", len(sent) == 1 or not A.funded(), sent)
    finally:
        MA.ADAPTER_FACTORY = None
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed", flush=True)
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
