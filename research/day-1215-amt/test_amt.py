"""Unit checks for the AMT lane engine: python -X utf8 research/day-1215-amt/test_amt.py"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import amt  # noqa: E402


class _D:
    pass


def day(o, h, l, c):
    x = _D(); x.date = "2026-01-02"
    x.o, x.h, x.l, x.c = (np.array(v, float) for v in (o, h, l, c))
    return x


def test_profile():
    H = np.array([110.0, 105, 104]); L = np.array([100.0, 99, 101]); V = np.array([100.0, 1000, 1000])
    poc, vah, val = amt.profile(H, L, V)
    assert val <= poc <= vah and 99 <= val and vah <= 110


def test_walk_target_stop_time():
    x = day([100, 100, 101, 105], [101, 102, 111, 106], [99, 99.5, 100, 104], [100, 101, 110, 105])
    t = amt.walk(x, 0, 1, 95.0, None)            # entry 100, risk 5, target 110 -> needs a trade-through (111)
    assert t["kind"] == "target" and t["pts"] == 10
    x2 = day([100, 100, 97], [101, 101, 98], [99, 94, 96], [100, 96, 97])
    t2 = amt.walk(x2, 0, 1, 95.0, None)
    assert t2["kind"] == "stop" and t2["pts"] == -5
    x3 = day([100, 100, 101], [101, 101, 102], [99, 99, 100], [100, 101, 102])
    t3 = amt.walk(x3, 0, 1, 95.0, None)
    assert t3["kind"] == "time" and t3["pts"] == 2


def test_same_bar_is_stop_and_short_side():
    x = day([100, 100], [101, 120], [99, 80], [100, 100])
    assert amt.walk(x, 0, 1, 95.0, None)["kind"] == "stop"
    assert amt.walk(x, 0, -1, 105.0, None)["kind"] == "stop"


def test_risk_cap():
    x = day([100, 100, 101], [101, 101, 102], [99, 99, 100], [100, 101, 102])
    assert amt.walk(x, 0, 1, 99.0, None) is None        # 1 pt < 4 pt minimum
    assert amt.walk(x, 0, 1, -100.0, None) is None      # > 120 pts


def test_holm():
    assert amt.holm([0.01, 0.04, 0.5]) == [0.03, 0.08, 0.5]


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
