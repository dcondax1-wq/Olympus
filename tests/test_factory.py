"""Strategy factory tests (tools/factory, contract research/factory/SPEC.md). PAPER RESEARCH ONLY.

    python -X utf8 -m tests.test_factory          # synthetic checks (1 s) + the 2 example specs on real bars if data/NQ_5m.csv exists
"""
from __future__ import annotations

import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "factory"))
sys.path.insert(0, ROOT)
import core as K  # noqa: E402
import run as RUN  # noqa: E402

D = {"symbol": "NQ", "tf": "5m", "risk_usd": 250, "entry_slip_ticks": 1, "flat_by": "15:55", "name": "t", "hypothesis": "t"}
FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def day(rows, start_mod=9 * 60 + 30):
    """rows = [(o, h, l, c)] 5m bars from start_mod."""
    n = len(rows)
    a = np.array(rows, float)
    mod = np.array([(start_mod + 5 * k) % 1440 for k in range(n)])
    return {"t": np.arange(n) * 300 + 1_767_000_000, "o": a[:, 0], "h": a[:, 1], "l": a[:, 2], "c": a[:, 3], "v": np.ones(n) * 100,
            "mod": mod, "smod": K.smod(mod), "date": "2026-03-02", "dow": 0}


def test_sim():
    # long at the open of bar 1 (100 + 1 tick slip), stop 95, target 110 hit on bar 3 (needs 110.25)
    d = day([(100, 101, 99, 100), (100, 102, 99, 101), (101, 105, 100, 104), (104, 110.25, 103, 109), (109, 111, 108, 110)])
    t = K.simulate_one(d, {"i": 0, "dir": 1, "stop": 95.0, "target": 110.0}, D)
    check(t["kind"] == "TARGET" and t["exit"] == 110.0 and t["fill"] == 100.25, f"target fill after 1 tick through: {t['kind']} {t['exit']}")
    q = int(250 // ((100.25 - 95 + 2 * 0.25) * 2 + 1.9))
    check(t["qty"] == q and abs(t["usd"] - ((110 - 100.25) * 2 * q - 1.9 * q)) < 1e-6, f"size follows the stop + costs: qty {t['qty']} usd {t['usd']}")
    # touch only (110.00) = no target fill
    d2 = day([(100, 101, 99, 100), (100, 102, 99, 101), (101, 110.0, 100, 104), (104, 105, 103, 104)])
    t2 = K.simulate_one(d2, {"i": 0, "dir": 1, "stop": 95.0, "target": 110.0}, D)
    check(t2["kind"] != "TARGET", f"a touch of the target is not a fill ({t2['kind']})")
    # same bar stop + target -> stop
    d3 = day([(100, 101, 99, 100), (100, 111, 94, 101)])
    t3 = K.simulate_one(d3, {"i": 0, "dir": 1, "stop": 95.0, "target": 110.0}, D)
    check(t3["kind"] == "STOP" and t3["exit"] == 95.0 - 0.5, f"same-bar stop and target = stop, 2 ticks slip ({t3['exit']})")
    # gap through the stop fills at the open
    d4 = day([(100, 101, 99, 100), (100, 101, 99, 100), (90, 91, 89, 90)])
    t4 = K.simulate_one(d4, {"i": 0, "dir": 1, "stop": 95.0, "target": None}, D)
    check(t4["kind"] == "STOP" and t4["exit"] == 90 - 0.5, f"gap through the stop fills at the open ({t4['exit']})")
    # short mirrors
    d5 = day([(100, 101, 99, 100), (100, 101, 95, 96), (96, 97, 89.75, 90)])
    t5 = K.simulate_one(d5, {"i": 0, "dir": -1, "stop": 105.0, "target": 90.0}, D)
    check(t5["kind"] == "TARGET" and t5["fill"] == 99.75 and t5["pts"] == 9.75, f"short target ({t5['kind']} {t5['pts']})")
    # flat_by time exit
    d6 = day([(100, 101, 99, 100), (100, 101, 99, 100), (101, 102, 100, 101)], start_mod=15 * 60 + 45)
    t6 = K.simulate_one(d6, {"i": 0, "dir": 1, "stop": 95.0, "target": 120.0}, D)
    check(t6["kind"] == "TIME", f"flat_by 15:55 closes the trade ({t6['kind']})")
    # invalid stop
    t7 = K.simulate_one(d, {"i": 0, "dir": 1, "stop": 105.0, "target": 110.0}, D)
    check(bool(t7 and t7.get("invalid")), "stop on the wrong side = invalid")
    # limit: needs 1 tick through
    d8 = day([(100, 101, 99, 100), (100, 101, 98.0, 99), (99, 100, 97.75, 99), (99, 104, 99, 103)])
    t8 = K.simulate_one(d8, {"i": 0, "dir": 1, "stop": 95.0, "target": None, "entry": 98.0, "limit_bars": 6}, D)
    check(t8 is not None and "usd" in t8 and t8["j"] == 2 and t8["fill"] == 98.0, f"limit fills only 1 tick through (bar {t8 and t8.get('j')})")
    # flip twin mirrors distances
    f = K.simulate_one(d, {"i": 0, "dir": 1, "stop": 95.0, "target": 110.0}, D, flip=True)
    check(f["dir"] == -1 and f["stop"] == 105.0 and f["target"] == 90.0, f"placebo flip mirrors stop / target ({f['stop']} {f['target']})")


def test_stats():
    check(K.holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06], f"Holm {K.holm([0.01, 0.04, 0.03])}")
    check(K.pf([100, -50, 50]) == 3.0, "PF")
    check(K.max_dd([100, -50, -100, 20]) == -150.0, "max DD")
    tr = [{"date": "2026-01-02", "usd": 100.0}, {"date": "2026-01-05", "usd": 40.0}]
    fl = [{"date": "2026-01-02", "usd": -110.0}, {"date": "2026-01-05", "usd": -30.0}]
    p = K.placebo_p(tr, fl, {"2026-01-02", "2026-01-05"}, runs=400)
    check(0.15 < p["p"] < 0.4, f"placebo p for 2 winners whose flips lose ~ 1/4 ({p['p']})")
    tr = [{"date": "2026-01-02", "usd": 50.0 + k % 3} for k in range(40)]
    fl = [{"date": "2026-01-02", "usd": -60.0} for _ in range(40)]
    check(K.placebo_p(tr, fl, {"2026-01-02"}, runs=400)["p"] < 0.01, "a planted edge (40 winners) gets p < 0.01")


CHEAT = '''
import numpy as np
DESIGN = {"name": "cheat", "hypothesis": "uses the day's close", "variants": [{}]}
def signals(day_bars, context, params):
    c = day_bars["c"]; m = day_bars["mod"]
    idx = np.flatnonzero(m == 9 * 60 + 30)
    if not len(idx):
        return []
    i = int(idx[0]); d = 1 if c[-1] > c[i] else -1
    return [{"i": i, "dir": d, "stop": float(c[i] - d * 20), "target": None}]
'''


def test_lookahead_and_spec():
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "cheat.py")
        open(p, "w").write(CHEAT)
        mod, Dd = K.load_spec(p)
        check(Dd["symbol"] == "NQ" and Dd["risk_usd"] == 250, "DESIGN defaults filled")
        days = [(f"2026-03-0{k}", day([(100 + k, 102 + k, 99 + k, 101 + k)] * 3 + [(101, 130, 100, 125 - 10 * (k % 2))]), {}) for k in range(1, 5)]
        r = K.run_variant(mod, Dd, {}, days)
        check(r["counts"]["lookahead"] > 0, f"look-ahead caught ({r['counts']['lookahead']})")
        card = {"counts": r["counts"], "splits": {"PICK": {}, "CHECK": {}}}
        v, why = K.verdict(card, 0.001)
        check(v == "NO" and "look-ahead" in why[0], "look-ahead = NO")
        bad = os.path.join(td, "bad.py")
        open(bad, "w").write("DESIGN = {'name': 'bad'}\ndef signals(a, b, c):\n    return []\n")
        try:
            K.load_spec(bad)
            check(False, "missing hypothesis refused")
        except ValueError:
            check(True, "missing hypothesis refused")


def test_verdict():
    s = lambda net, pf, tpw=3.0: {"trades": 60, "net": net, "pf": pf, "per_week": tpw, "sessions": 120}  # noqa: E731
    base = {"counts": {"lookahead": 0}, "placebo": {"p": 0.01}, "portfolio": {"available": True, "adds": True}}
    c = {**base, "splits": {"PICK": s(5000, 1.5), "CHECK": s(3000, 1.3), "REF": s(2000, 1.1)}}
    check(K.verdict(c, 0.01)[0] == "PASS", "all gates = PASS")
    check(K.verdict(c, 0.2)[0] == "WATCH", "Holm p 0.2 = WATCH")
    c2 = {**base, "splits": {"PICK": s(5000, 1.5), "CHECK": s(-300, 0.9), "REF": s(2000, 1.1)}}
    check(K.verdict(c2, 0.01)[0] == "NO", "CHECK loses = NO")
    c3 = {**base, "splits": {"PICK": s(5000, 1.5), "CHECK": s(3000, 1.3, 9.0), "REF": s(2000, 1.1)}}
    check(K.verdict(c3, 0.01)[0] == "WATCH", "9 trades/week = WATCH")


def test_real():
    if not os.path.exists(os.path.join(ROOT, "data", "NQ_5m.csv")):
        print("skip real-data run (no data/NQ_5m.csv)")
        return
    for name in ("orb_breakout", "vwap_fade"):
        c = RUN.evaluate(os.path.join(ROOT, "tools", "factory", "specs", f"{name}.py"), None, placebo_runs=100, say=lambda *_: None)
        S = c["splits"]
        check(c["counts"]["lookahead"] == 0, f"{name}: no look-ahead")
        check(S["PICK"]["trades"] > 20 and S["CHECK"]["trades"] > 10 and S.get("REF", {}).get("trades", 0) > 100,
              f"{name}: trades in every split ({S['PICK']['trades']} / {S['CHECK']['trades']} / {S.get('REF', {}).get('trades')})")
        check(c["verdict"] in ("PASS", "WATCH", "NO") and "50K" in c["evals"]["PICK"], f"{name}: verdict {c['verdict']} + evals")
        md = RUN.card_md({**c, "portfolio": {"available": False, "note": "test"}})
        check("| 2026 Jan-Jun (pick) |" in md, f"{name}: card renders")


if __name__ == "__main__":
    test_sim()
    test_stats()
    test_lookahead_and_spec()
    test_verdict()
    test_real()
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    sys.exit(1 if FAILS else 0)
