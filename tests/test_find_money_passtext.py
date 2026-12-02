"""find-money 2026-12-02: the 50K "EVAL PASSED" push and checklist send the owner to the one-tap Start page (engine/onboard
"Move Zlarior here (funded)"), never to a command line (owner rule 2026-11-26), and name MFFU's one-Builder-funded line.

    python -X utf8 -m tests.test_find_money_passtext       (< 1 s, no files)
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import eval_life as E  # noqa: E402

RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({info})" if info and not cond else ""), flush=True)


def main() -> int:
    p = E.passed_payload({"balance": 53010.0, "profit": 3010.0, "start": "2026-11-10"}, "Zlarior 50K", 1764700000)
    b = p.get("body") or ""
    check("push: the one tap on the Start page, no python line", "Move Zlarior here (funded)" in b and "python" not in b, b)
    check("push: MFFU's one-Builder-funded line named", "one Builder funded" in b, b)
    check("push: the $2,000 payout at $4,100 MFFU profit", "$2,000" in b and "$4,100" in b, b)
    check("push: short (<= 600 characters)", len(b) <= 600, len(b))
    st = " ".join(E.passed_steps())
    check("checklist: the Start page tap first, the console line kept as the fallback",
          "Move Zlarior here (funded)" in st and "--to-funded" in st and "MFFU_SUPPORT_ASKS" in st, st)
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed", flush=True)
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
