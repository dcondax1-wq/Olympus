"""red team #51 (day-notify2 2026-11-30): (1) the one-message topic gate is per account for EVERY topic (a second account's no-stop /
not-armed / hedge is never swallowed as a repeat); (2) "flat time passed" is not an "eval passed"; (3) scrub keeps prices and $
amounts, still drops account ids. day-onesentence: (4) the cap (msg_style.one) never cuts a number, fuzzed; (5) a hand close from the
real payload path (push.outcome_payload -> alert_bus.from_trade -> lines) is the ✋ sentence; (6) ntfy gets the sentence as its message.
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
    for t_ in ("Apex PA: no stop on the open trade", "Lucid Flex: no stop on the open trade"):      # red team #55
        check(f"an account name outside ACCT_RX keeps its own topic: {t_}", "|" in str(A.topic_of({"kind": "problem", "key": "x", "title": t_})[0]))
    check("a styled problem phrase prefix does not split the topic", A.topic_of({"kind": "problem", "key": "cond:feed_stale:1764",
          "title": "Feed stale: new entries blocked"})[0] == "feed_stale")
    for s, keep in (("Stop at 25630.25 is missing", "25630.25"), ("near MFFU's $10000 live line", "$10000"), ("balance $51250", "$51250")):
        check(f"scrub keeps '{keep}'", keep in scrub(s), scrub(s))
    for s, gone in (("account MFFUEVBLDR1234567 flat", "1234567"), ("firm FFN12345678", "12345678"), ("acct 98765432", "98765432")):
        check(f"scrub drops the id in '{s}'", gone not in scrub(s), scrub(s))
    import random
    import re
    from engine import msg_style as M, push as P
    rnd, bad = random.Random(51), []
    num = re.compile(r"[+\-]?\$?\d[\d,]*(?:\.\d+)?")
    for _ in range(400):
        words = [rnd.choice(["Long", "MNQ", "on", "Zlarior", "50K", "@", "→", "(", ")", "and", "the", "stop"]) if rnd.random() < .6 else
                 rnd.choice([f"{rnd.randint(1000, 99999):,}", f"{rnd.randint(1000, 30000):,}.{rnd.randint(0, 99):02d}",
                             f"+${rnd.randint(1, 9999):,}", f"-${rnd.randint(1, 999)}.{rnd.randint(0, 99):02d}"]) for _ in range(40)]
        s = "\u2705 " + " ".join(words)
        n = rnd.randint(40, 110)
        o = M.one(s, n)
        whole = set(num.findall(s))
        if len(o) > n or "\n" in o or any(t not in whole for t in num.findall(o.rstrip("…"))):
            bad.append((n, o))
    check("the cap: 400 random lines, every cut <= its cap, one line, never a number cut in two", not bad, bad[:2])
    from engine import alert_bus as A2
    p = P.outcome_payload("ATLAS 25K", "SHORT", "HAND CLOSE", 180.0, 1795050000, 1795050900, src="pc", qty=1)
    ev = A2.from_trade(p, "exit")
    a, b = M.lines(ev, *A2.text(ev))
    check("a hand close through the bus: '✋ You closed Short 1 MNQ on ATLAS 25K: about +$180.'",
          (a, b) == ("✋ You closed Short 1 MNQ on ATLAS 25K: about +$180.", ""), (a, b))
    check("ntfy: the sentence is the message, no Title (never an empty 'triggered' post)",
          M.ntfy_parts("✅ Won +$300.", "") == ("", "✅ Won +$300.") and M.ntfy_parts("T", "B") == ("T", "B"))
    n = sum(RES)
    print(f"\n{n}/{len(RES)} passed")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
