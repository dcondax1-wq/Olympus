"""Wave 12-26 lane s-entry: the ATLAS entry study replays today's trades exactly, never sees the future and never moves the stop.

    python -X utf8 tests/test_w26_s_entry.py        # about 30 s, no network
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANE = os.path.join(ROOT, "research", "wave26", "s-entry")
sys.path.insert(0, LANE)
import entry as E  # noqa: E402


def test_today_is_the_live_route():
    n, bad = E.check()
    assert n == 1439 and bad == 0


def test_no_look_ahead(n=40):
    """scramble every price from the moment of each entry on: the decision to enter must not change"""
    lab = E.Lab("NQ", "1m")
    rng = np.random.default_rng(3)
    checked = 0
    keep = {id(p): (p.h.copy(), p.l.copy(), p.c.copy(), p.o.copy()) for p in (lab.P, lab.P5)}
    for s in [lab.sig[i] for i in rng.choice(len(lab.sig), n, replace=False)]:
        for v in E.VARS:
            legs = lab.legs(v, s)
            for m, (i, px, lim) in enumerate(legs):
                t = int(lab.P.t[i])
                a = i + 1 if lim else i                       # a limit is filled inside its bar; a market order only knows the open
                b = lab.P5.at(t)
                for p, j in ((lab.P, a), (lab.P5, b)):
                    z = j + 600
                    p.h[j:z], p.l[j:z], p.c[j:z] = 1.0, 0.5, 0.75
                    p.o[j + (0 if lim or p is lab.P5 else 1):z] = 0.75
                lab.dir5 = {q: lab.P5.ds(0, len(lab.P5.t), q) for q in (1, -1)}
                # scrambled bars may change LATER legs, never this one or the ones before it
                again = lab.legs(v, s)[:m + 1]
                for p in (lab.P, lab.P5):
                    p.h[:], p.l[:], p.c[:], p.o[:] = keep[id(p)]
                lab.dir5 = {q: lab.P5.ds(0, len(lab.P5.t), q) for q in (1, -1)}
                assert again == legs[:m + 1], (v, s["entry_t"], legs, again)
                checked += 1
    assert checked > 400
    print("entries checked for look-ahead:", checked)


def test_rules():
    lab = E.Lab("NQ", "5m")
    for s in lab.sig[::25]:
        dr, i0 = s["dir"], lab.P.at(s["entry_t"])
        plan = lab.P.o[i0] * dr + E.TICK
        for v in ("L1", "L3", "L4", "L5"):
            for i, px, lim in lab.legs(v, s):
                if lim:
                    assert px < plan and lab.P.ds(i, i + 1, dr)[2][0] <= px - E.TICK + 1e-9      # better price, traded through
        for v in ("C1", "C2", "C3", "C4"):
            assert lab.legs(v, s) in ([], [(i0, None, False)])
    base = {t["n"]: t for t in lab.trades("TODAY")}
    for t in lab.trades("E1"):
        assert t["q"] == base[t["n"]]["q"] and t["used"] <= t["q"]                               # a split never adds size


def test_report_matches_results():
    r = json.load(open(os.path.join(LANE, "results.json")))
    assert r["count"] == 23 == len(r["variants"]) - 1
    assert not [v for v, x in r["variants"].items() if x.get("pass") or x.get("better_in_all")]
    led = json.load(open(os.path.join(ROOT, "research", "wave1226", "s-entry.json")))
    assert led["lane"] == "s-entry" and len(led["items"]) >= 8


if __name__ == "__main__":
    for f in (test_today_is_the_live_route, test_no_look_ahead, test_rules, test_report_matches_results):
        f()
        print("ok", f.__name__)
