"""Checks for the order-flow lane code: the simulator's fills / costs and every detector firing on a planted pattern.
    python -X utf8 research/foundry/orderflow/test_of_lab.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import of_lab as L  # noqa: E402


def day(n=390, px=20000.0, book=True):
    hm = np.array([930 + (m // 60) * 100 + m % 60 for m in range(n)])
    t = 1780000200 + 60 * np.arange(n)
    c = np.full(n, px); o = c.copy(); h = c + 1; l = c - 1
    vol = np.full(n, 500.0); d = np.zeros(n)
    bk = {k: np.zeros(n) for k in ("imb", "imb1", "ofi", "pull_a", "pull_b", "stack_a", "stack_b")}
    bk["amax"] = np.full(n, 20.0); bk["bmax"] = np.full(n, 20.0)
    bk["ofi"] = np.where(np.arange(n) % 2, 10.0, -10.0)
    return L.Day("2026-06-02", "NQ", 1, hm, t, o, h, l, c, vol, d, c.copy(), np.zeros(n), bk if book else None, {})


def first(D, sid, **kw):
    name, fn, pname, main, *_ = L.STRATS[sid]
    return next(iter(fn(D, **({pname: main} | kw))), None)


def test_sim():
    D = day()
    D.o[101:] = 20000.0; D.h[101:] = 20000.5; D.l[101:] = 19999.5
    D.h[110] = 20020.0                                   # target hit at row 110
    tr = L.sim(D, 100, 1, 19995.0)
    fill = 20000.25; risk = fill - 19995.0
    assert tr["why"] == "TGT" and abs(tr["entry"] - fill) < 1e-9
    assert abs(tr["exit"] - (fill + 2 * risk - 0.25)) < 1e-9
    assert tr["qty"] == int(250 // (risk * 2 + 1.90))
    assert abs(tr["usd1"] - ((tr["exit"] - fill) * 2 - 1.90)) < 1e-9
    D2 = day(); D2.l[105] = 19990.0; D2.h[105] = 20030.0  # stop and target in one bar: stop first
    assert L.sim(D2, 100, 1, 19995.0)["why"] == "STOP"
    assert L.sim(D2, 100, 1, 19999.9) is None            # risk < 1 pt skipped
    D3 = day(); assert L.sim(D3, 100, 1, 19990.0, None, 5)["why"] == "TIME"
    assert L.sim(day(), 100, -1, 20010.0)["why"] == "EOD"


def test_detectors():
    D = day(); i = 120                                   # S02: new high, 3x volume, buyers +40%, closes low
    D.h[i] = 20010; D.c[i] = 19999.5; D.l[i] = 19999; D.vol[i] = 1500; D.d[i] = 600
    s = first(D, "S02"); assert s and s[0] == i and s[1] == -1
    D = day(); i = 120                                   # S01: new high later with lower CVD
    D.h[60] = 20005; D.d[60] = 500; D.h[i] = 20006; D.d[i] = -800
    s = first(D, "S01"); assert s and s[0] == i and s[1] == -1
    D = day(); i = 150                                   # S05: new high with new CVD high, strong close
    D.h[i] = 20010; D.c[i] = 20009.5; D.d[i] = 900
    s = first(D, "S05"); assert s and s[0] == i and s[1] == 1
    D = day(); i = 150                                   # S06: ofi burst
    D.book["ofi"][i] = 200.0; D.book["imb1"][i] = 0.3; D.d[i] = 50
    s = first(D, "S06"); assert s and s[0] == i and s[1] == 1 and s[4] == 5
    D = day(); i = 150                                   # S07: 3 minutes of imbalance and rising
    D.book["imb"][i - 2:i + 1] = 0.5; D.c[i] = 20003
    s = first(D, "S07"); assert s and s[0] == i and s[1] == 1
    D = day(); i = 150                                   # S08: breakout with offers pulled
    D.c[i] = 20005; D.h[i] = 20005.5; D.book["pull_a"][i - 60:i] = 1; D.book["pull_a"][i] = 6; D.book["stack_b"][i] = 2
    s = first(D, "S08"); assert s and s[0] == i and s[1] == 1
    D = day(); i = 150                                   # S09: wall at the 30-min high holds
    D.book["amax"][i] = 200; D.d[i] = 40; D.c[i] = 19999.5; D.o[i] = 20000.5
    s = first(D, "S09"); assert s and s[0] == i and s[1] == -1
    D = day(); i = 150                                   # S10: big buyers above VWAP
    D.net_big[i] = 300; D.c[i] = 20002; D.o[i] = 20000
    s = first(D, "S10", hist=np.r_[np.zeros(1000), np.full(20, 100.0)]); assert s and s[0] == i and s[1] == 1
    D = day(); D.h[:] = 19999; D.h[:60] = 20000; D.l[:] = 19991; D.l[:60] = 19990; D.c[:] = 19995  # S11: IB 19990-20000; break up with buyers, back in
    D.h[70] = 20003; D.c[70] = 20002; D.d[70] = 300; D.c[72] = 19998
    s = first(D, "S11"); assert s and s[0] == 71 and s[1] == -1 and s[3] == ("px", 19995.0)
    D = day()                                            # S03 / S04 on planted footprints (minutes 120-124 = one 5m bar)
    for m in range(120, 125):
        D.fp[m] = (np.array([80000, 80001, 80002, 80003]), np.array([40.0, 40, 40, 40]), np.array([5.0, 5, 5, 5]))
    D.o[120] = 20000; D.c[124] = 20000.75
    assert any(x[1] == 1 for x in L.s03_stk(D, 3.0))
    D = day()
    for m in range(1, 390):
        D.fp[m] = (np.array([80000]), np.array([50.0]), np.array([50.0]))
    for m in range(150, 155):
        D.h[m] = 20004; D.c[m] = 20002; D.vol[m] = 900
        D.fp[m] = (np.array([80008, 80016]), np.array([500.0, 1.0]), np.array([10.0, 3.0]))
    s = next(iter(L.s04_exh(D, 9)), None); assert s and s[1] == -1


if __name__ == "__main__":
    test_sim(); test_detectors(); print("of_lab checks OK")
