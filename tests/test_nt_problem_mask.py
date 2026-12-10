"""night-pcfix (2026-12-10): the order-problem line masks the account Name as a whole word only (engine/ninjatrader._note_problem).

    python -X utf8 -m tests.test_nt_problem_mask          (< 1 s, no NinjaTrader, no files)

A live order problem read "entry not filled within <account>5s": the plain str.replace ate a short account Name inside a
number. Now: normal words / numbers survive ("within 5s", "within 45s", "Sim1012"), the real Name is still hidden (any letter
case, quoted, at the start / end), and digit runs of 6+ are still masked.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine.ninjatrader import NinjaTraderAdapter  # noqa: E402

RES = []


def check(name, ok, info=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + str(info)[:300]) if info and not ok else ''}")
    RES.append(bool(ok))


def problem(account, text) -> str:
    ad = NinjaTraderAdapter.__new__(NinjaTraderAdapter)     # only _note_problem's own attributes
    ad.account, ad.clock, ad.order_problem = account, (lambda: 1000.0), None
    ad._note_problem(text)
    return (ad.order_problem or {}).get("text")


def main() -> int:
    line = "entry not filled within 5s (state None): cancel sent"
    check("1 account '5': 'within 5s' survives", problem("5", line) == line, problem("5", line))
    l45 = "entry not filled within 45s (state None): cancel sent"
    check("2 account '4': 'within 45s' survives", problem("4", l45) == l45, problem("4", l45))
    check("3 account 's': no letter inside a word is eaten", problem("s", line) == line, problem("s", line))
    t = problem("MFFUEVAL98765", "NinjaTrader shows LONG 2 MNQ on MFFUEVAL98765: is the account name 'MFFUEVAL98765' right?")
    check("4 the real Name is hidden (bare and quoted)", "MFFUEVAL98765" not in t and t.count("<account>") == 2 and "98765" not in t, t)
    t = problem("MFFUEVAL98765", "mffueval98765 refused the order")
    check("5 any letter case", t == "<account> refused the order", t)
    t = problem("Sim101", "Sim1012 and Sim101 differ")
    check("6 a longer Name that starts with it is left alone", t == "Sim1012 and <account> differ", t)
    t = problem("APEX-7", "entry rejected on APEX-7 (APEX-7a is another)")
    check("7 a Name with a dash / regex characters is matched literally", t == "entry rejected on <account> (APEX-7a is another)", t)
    t = problem("Sim101", "order LE1796826435 rejected")
    check("8 digit runs of 6+ are still masked", t == "order LE# rejected", t)
    check("9 an empty / blank Name masks nothing", problem("", line) == line and problem("  ", line) == line)
    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
