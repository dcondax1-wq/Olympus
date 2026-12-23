"""Checks for d-flow: every rule fires on a planted pattern, in the right direction, and the loaders read the real layout.
    python -X utf8 research/discretion/d-flow/test_dflow.py
"""
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dflow as F  # noqa: E402

L = F.L


def day(n=390, px=20000.0, seed=0, noise=0.5):
    rng = np.random.default_rng(seed)
    hm = np.array([((570 + m) // 60) * 100 + (570 + m) % 60 for m in range(n)])
    t = 1780000200 + 60 * np.arange(n)
    c = px + np.cumsum(rng.normal(0, noise, n)).round(0) * 0.25 * 0 + np.round(rng.normal(0, noise, n) / .25) * .25
    o = np.r_[px, c[:-1]]
    h = np.maximum(o, c) + 0.5; l = np.minimum(o, c) - 0.5
    vol = np.full(n, 500.0); d = np.round(rng.normal(0, 40, n))
    D = L.Day("2026-06-02", "NQ", 1, hm, t, o, h, l, c, vol, d, c.copy(), np.zeros(n), None, {})
    D.buy, D.sell, D.ntr, D.has_big, D.es = (vol + d) / 2, (vol - d) / 2, vol / 2, True, None
    return D


def first(D, sid, prev=(), **kw):
    name, fn, pname, main, *_ = F.STRATS[sid]
    return next(iter(fn(D, kw.get(pname, main), prev)), None)


def row(hhmm):
    return (hhmm // 100) * 60 + hhmm % 100 - 570


def test_d01():
    prev = [day(seed=s) for s in (1, 2, 3)]
    D = day(seed=4)
    i = row(1129)
    D.d[i - 29:i + 1] = 300.0                         # 30 minutes of one-sided buying
    D.c[i] = D.c[i - 1] + 40; D.h[i] = D.c[i] + 0.5   # and price above VWAP
    s = first(D, "D01", prev)
    assert s is not None and s[1] == 1 and s[0] == i


def test_d02():
    D = day(seed=5)
    rng = np.random.default_rng(55)
    r = np.round(rng.normal(0.1, 1.0, D.n) / .25) * .25          # a drifting-up walk: we sit near the day high
    D.c = 20000 + np.cumsum(r); D.o = np.r_[20000, D.c[:-1]]
    D.d = r * 40 + rng.normal(0, 5, D.n)                          # price follows flow: beta ~ 1/40
    i = row(1200)
    D.c[i - 14:i + 1] = D.c[i - 15]; D.o[i - 14:i + 1] = D.c[i - 15]
    D.d[i - 14:i + 1] = 60.0                                      # steady buying, price flat: absorbed
    D.h = np.maximum(D.o, D.c) + .25; D.l = np.minimum(D.o, D.c) - .25
    s = first(D, "D02")
    assert s is not None and s[1] == -1


def test_d03():
    prev = [day(seed=s) for s in (6, 7, 8)]
    D = day(seed=9)
    a = row(1100)
    D.buy[a:a + 60] = 480; D.sell[a:a + 60] = 20; D.d[a:a + 60] = 460
    D.c[a:a + 60] = D.c[a] + np.arange(60) * 0.5; D.h[a:a + 60] = D.c[a:a + 60] + 0.5; D.l[a:a + 60] = D.c[a:a + 60] - 0.5
    s = first(D, "D03", prev)
    assert s is not None and s[1] == 1


def test_d04():
    prev = [day(seed=s) for s in (10, 11, 12)]
    for P in prev:
        P.net_big = np.round(np.random.default_rng(P.n + int(P.c[0])).normal(0, 5, P.n))
    D = day(seed=13)
    D.net_big = np.zeros(D.n)
    i = row(1144)
    D.net_big[i - 29:i + 1] = 40.0; D.d[i - 29:i + 1] = -10.0      # big buy, small sell
    s = first(D, "D04", prev)
    assert s is not None and s[1] == 1 and i - 15 <= s[0] <= i      # the 11:29 block already holds half the planted flow


def test_d05():
    D = day(seed=14)
    D.c[row(959)] = D.o[0] + 30; D.d[0:30] = 50
    s = first(D, "D05")
    assert s is not None and s[1] == 1 and s[0] == row(1529) and s[3] is None


def test_d06():
    D = day(seed=15)
    D.d = np.where(np.arange(D.n) % 2, 20.0, -20.0)
    i = row(1300)
    D.d[i - 19:i + 1] = 30.0
    D.c[i] = D.c[i - 20] + 10; D.h[i] = D.c[i] + .5
    s = first(D, "D06")
    assert s is not None and s[1] == 1


def _shock(D, i, up=True):
    D.c[i - 4:i + 1] = D.c[i - 5] + (1 if up else -1) * np.arange(1, 6) * 8
    D.o[i - 4:i + 1] = np.r_[D.c[i - 5], D.c[i - 4:i]]
    D.h[i - 4:i + 1] = np.maximum(D.o, D.c)[i - 4:i + 1] + .5; D.l[i - 4:i + 1] = np.minimum(D.o, D.c)[i - 4:i + 1] - .5
    D.vol[i - 4:i + 1] = 2000.0


def test_d07_d08():
    D = day(seed=16); i = row(1100); _shock(D, i); D.d[i - 4:i + 1] = 0.0
    s = first(D, "D07")
    assert s is not None and s[1] == -1 and s[3][0] == "px"
    D = day(seed=17); i = row(1100); _shock(D, i); D.d[i - 4:i + 1] = 1000.0
    s = first(D, "D08")
    assert s is not None and s[1] == 1
    assert first(D, "D07") is None


def test_d09():
    D = day(seed=18)
    k = lambda p: np.array([int(round(p / .25))])
    for i in range(D.n):
        D.fp[i] = (k(20000.0), np.array([10.0]), np.array([10.0]))
    for i in range(row(1030), row(1130)):
        D.fp[i] = (k(20010.0), np.array([40.0]), np.array([40.0]))  # value migrates up 10 pts (IB range ~ few pts)
    D.c[row(1030):] += 12; D.o[row(1030):] += 12; D.h[row(1030):] += 12; D.l[row(1030):] += 12
    D.vwap_px[row(1030):] += 12
    i = row(1200)
    D.l[i] = 20010.0; D.c[i] = 20011.0; D.h[i] = 20011.5; D.d[i] = 50
    s = first(D, "D09")
    assert s is not None and s[1] == 1


def test_d10():
    D = day(seed=19); i = row(1100)
    D.ntr[i] = 2000; D.d[i] = 300; D.c[i] = D.h[i] - .25
    s = first(D, "D10")
    assert s is not None and s[1] == 1 and s[4] == 10


def test_d11():
    D = day(seed=20)
    j0 = row(1100)
    D.h[j0:j0 + 5] = D.l[:j0].min() + 6; D.l[j0:j0 + 5] = D.l[:j0].min() - 5; D.vol[j0:j0 + 5] = 2000
    for i in range(D.n):
        D.fp[i] = (np.array([int(round(D.c[i] / .25))]), np.array([5.0]), np.array([5.0]))
    lo = int(round(D.l[j0] / .25))
    for i in range(j0, j0 + 5):
        D.fp[i] = (np.array([lo, lo + 1]), np.array([50.0, 5.0]), np.array([300.0, 5.0]))
    s = first(D, "D11")
    assert s is not None and s[1] == 1


def test_d12():
    D = day(seed=21)
    ec = 6000 + np.cumsum(np.full(D.n, 0.0)); ed = np.where(np.arange(D.n) % 2, 10.0, -10.0); ev = np.full(D.n, 300.0)
    i = row(1100)
    ed[i - 4:i + 1] = 250.0; ec[i - 4:i + 1] = 6000 + np.arange(1, 6)
    D.c[i - 5:i + 1] = D.c[i - 5]
    D.es = {"c": ec.astype(float), "d": ed, "vol": ev}
    s = first(D, "D12")
    assert s is not None and s[1] == 1


def test_loaders():
    tmp = tempfile.mkdtemp()
    F.write_synthetic(tmp, 6)
    days = F.load(tmp)
    assert len(days) >= 5 and days[0].es is not None and len(days[0].fp) > 300
    assert np.allclose(days[0].buy - days[0].sell, days[0].d)
    tr = F.run_strategy(days, "D06")
    assert tr.empty or set(tr["side"]) <= {-1, 1}


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
