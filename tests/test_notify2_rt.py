"""red team #51 (day-notify2 2026-11-30): (1) the one-message topic gate is per account for EVERY topic (a second account's no-stop /
not-armed / hedge is never swallowed as a repeat); (2) "flat time passed" is not an "eval passed"; (3) scrub keeps prices and $
amounts, still drops account ids.
    python -X utf8 -m tests.test_notify2_rt
"""
from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {info!r}"), flush=True)


def main():
    from engine import alert_bus as A
    from engine.msg_style import scrub
    pairs = [(("LIT: no stop on the open trade", "cond:no_stop:lit"), ("ATLAS funded: no stop on the open trade", "cond:no_stop:atlas")),
             (("LIT: not ready at 09:00", "guard:notready:lit"), ("ATLAS funded: not ready at 09:00", "guard:notready:atlas")),
             (("Zlarior 50K: hedge blocked", "hedge:a"), ("ATLAS funded: hedge blocked", "hedge:b"))]
    with tempfile.TemporaryDirectory() as td:
        st = os.path.join(td, "s.json")
        old = A.one_message
        A.one_message = lambda *a, **k: True
        try:
            for (t1, k1), (t2, k2) in pairs:
                a = A.topic_gate({"kind": "problem", "key": k1, "title": t1}, path=st, now=1000)
                b = A.topic_gate({"kind": "problem", "key": k2, "title": t2}, path=st, now=1060)
                check(f"a second account's '{t2}' is sent, not held as a repeat", a is None and b is None, (a, b))
            same = A.topic_gate({"kind": "problem", "key": "ops:nostop:lit", "title": "LIT: no stop on the open trade"}, path=st, now=1100)
            check("the same account's repeat from another watcher is still held", same is not None, same)
        finally:
            A.one_message = old
    check("'flat time ... passed' is not the eval-passed topic",
          not str(A.topic_of({"kind": "problem", "key": "cond:flat", "title": "NinjaTrader: flat time 15:55 ET passed with the trade open"})[0] or "").startswith("passed"))
    for s, keep in (("Stop at 25630.25 is missing", "25630.25"), ("near MFFU's $10000 live line", "$10000"), ("balance $51250", "$51250")):
        check(f"scrub keeps '{keep}'", keep in scrub(s), scrub(s))
    for s, gone in (("account MFFUEVBLDR1234567 flat", "1234567"), ("firm FFN12345678", "12345678"), ("acct 98765432", "98765432")):
        check(f"scrub drops the id in '{s}'", gone not in scrub(s), scrub(s))
    n = sum(RES)
    print(f"\n{n}/{len(RES)} passed")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
