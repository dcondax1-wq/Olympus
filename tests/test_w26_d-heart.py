"""Wave 12-26, lane d-heart: the NQ heartbeat and Day DNA hubs. No network, no browser.   python -X utf8 tests/test_w26_d-heart.py"""
import json
import os
import re
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import daydna_build as D        # noqa: E402
import heartbeat_build as B     # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
HUB = os.path.join(WEB, "nq", "hubs")
load = lambda i: json.load(open(os.path.join(HUB, i + ".json"), encoding="utf-8"))


def test_clock_and_session():
    assert [B.clock(m) for m in (0, 360, 930, 1080, 1320)] == ["6:00 PM", "12:00 AM", "9:30 AM", "12:00 PM", "4:00 PM"]
    # Sunday 6 PM New York belongs to Monday, in summer and in winter time
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "x.csv")
        ts = [int(pd.Timestamp(x, tz="America/New_York").timestamp()) for x in ("2026-01-04 18:00", "2026-07-05 18:00", "2026-07-06 09:30", "2026-07-06 17:30")]
        pd.DataFrame({"time": ts, "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}).to_csv(p, index=False)
        d = B.load("1m", p)
    assert list(d.m) == [0, 0, 930] and [str(x.date()) for x in d.day] == ["2026-01-05", "2026-07-06", "2026-07-06"]


def test_heartbeat_file():
    d = load("nqbeat")
    q = np.array(d["q"])
    assert q.shape == (7, 1380) and (np.diff(q, axis=0) >= 0).all() and d["n"] >= 100
    days, g = B.grid(B.load("1m"), 1, 0.97)
    x = (g["high"] - g["low"])[:, 930]
    same = str(days[-1].date()) == d["to"]
    assert not same or abs(np.nanmedian(x) - q[2][930] / 4) < 0.26        # the 9:30 number counted a second way
    assert all(b["x"] > 1 or b["x90"] > 1 for b in d["beats"]) and d["check"]["n"] >= 60
    for w in d["after"]["way"]:
        assert w["ci"][0] <= w["same"] <= w["ci"][1] and w["n"] > 1000


def test_stops():
    # one session by hand: open 100, low 96, high 103 within 5 minutes -> 4 against a buyer, 3 against a seller
    g = {k: np.full((1, 6), 100.0) for k in ("open", "high", "low", "close")}
    g["low"][0, 2], g["high"][0, 3] = 96, 103
    assert B.against(g, 0, 5).tolist() == [[4.0, 3.0]]
    s = load("nqbeat")["stops"]
    assert [len(r) for r in s["q"]] == [138] * 4 and s["q"][3][-1] is None and abs(s["check"]["p50"] - 50) < 6 and abs(s["check"]["p80"] - 80) < 6
    for r in s["q"]:
        assert all(x is None or x == sorted(x) for x in r)


def test_daydna_file():
    d = load("daydna")
    for k, n in (("rth", 26), ("full", 46)):
        r = d[k]
        assert len(r["t"]) == n and r["n"] >= 500 and sum(r["wd"]["n"]) == r["n"]
        for a in (r["hi"], r["lo"], r["luck_hi"], r["luck_lo"], *r["wd"]["hi"], *r["wd"]["lo"]):
            assert len(a) == n and abs(sum(a) - 100) < 0.5
        assert r["by"]["one"] == sorted(r["by"]["one"]) and r["by"]["both"][-1] == 100
        for h in r["hold"]:
            assert all(0 <= a <= b for s in h["real"] for a, b in s)


def test_coin_keeps_sizes():
    rng = np.random.default_rng(1)
    c = 100 + np.cumsum(rng.normal(size=(5, 30)), axis=1)
    o = np.concatenate([np.full((5, 1), 100.0), c[:, :-1]], axis=1)
    h, l = np.maximum(o, c) + .5, np.minimum(o, c) - .25
    H, L, C = D.coin(o, h, l, c, rng)
    assert np.allclose(H - L, h - l) and (H >= C - 1e-9).all() and (L <= C + 1e-9).all()
    assert np.allclose(np.abs(np.diff(C, axis=1)), np.abs(np.diff(c, axis=1)))


def test_hold_by_hand():
    # one day: high 10 in the first two bars, price 8 now, later 11 -> the high did not hold; low 5 stays
    h, l, c = np.array([[10., 9, 11]]), np.array([[5., 6, 7]]), np.array([[9., 8, 10]])
    r = D.holds(h, l, c, np.array([10.0]), [2])
    assert r[0, 0].tolist() == [[0, 0], [0, 0], [0, 1], [0, 0], [0, 0]] and r[1, 0, 3].tolist() == [1, 1]


def test_pages_clean():
    for i in ("heartbeat", "daydna"):
        assert os.path.getsize(os.path.join(HUB, {"heartbeat": "nqbeat"}.get(i, i) + ".json")) < 200_000
        h = open(os.path.join(WEB, "renaissance", "hubs", i + ".html"), encoding="utf-8").read()
        s = open(os.path.join(WEB, "renaissance", "hubs", "s_%s.js" % i), encoding="utf-8").read()
        assert "theme.js" in h and "data-theme-slot" in h and "http" not in re.sub(r"http://www.w3.org\S*", "", s)
        assert not re.search(r"\b(LIT|ATLAS|Zlarior|BLITZ)\b|gold", h + s) and "Math.random" not in s
        for k in set(re.findall(r'data-k="(\w+)"', h)):
            assert "'%s'" % k in s or k in ("bothK", "luckK", "nK", "usdK", "p90K", "lateK"), k


if __name__ == "__main__":
    for n, f in sorted(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
