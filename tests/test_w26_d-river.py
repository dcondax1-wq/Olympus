"""Wave 12-26, lane d-river: the Order river and First 30 minutes hubs. No network, no browser.   python -X utf8 tests/test_w26_d-river.py"""
import json
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import opening_build as O       # noqa: E402
import river_build as R         # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
HUB = os.path.join(WEB, "nq", "hubs")
load = lambda i: json.load(open(os.path.join(HUB, i + ".json"), encoding="utf-8"))


def flat(*c):
    """one day of 78 bars from the closes given for bars 0..n, the last one held"""
    c = np.array(list(c) + [c[-1]] * (78 - len(c)), float)[None]
    o = np.concatenate([[[100.0]], c[:, :-1]], 1)
    return o, np.maximum(o, c), np.minimum(o, c), c


def test_five_kinds_by_hand():
    days = {0: (102, 104, 106, 108, 109, 110), 1: (98, 96, 94, 92, 91, 90), 2: (96, 90, 94, 100, 105, 108), 3: (104, 110, 106, 100, 95, 92), 4: (104, 96, 104, 96, 103, 100)}
    for k, c in days.items():
        assert O.kind(*flat(*c))[0] == k, k


def test_became_by_hand():
    b = O.became(*flat(102, 104, 106, 108, 109, 110, 112, 99, 105)[1:])      # broke both sides, closed back inside, lower than 10 AM
    assert [bool(b[q][0]) for q in ("above", "inside", "below", "hiBroke", "loBroke", "both", "higher")] == [False, True, False, True, True, True, False]


def test_coin_keeps_bar_sizes():
    rng = np.random.default_rng(3)
    c = 100 + np.cumsum(rng.normal(size=(4, 78)), 1)
    o = np.concatenate([np.full((4, 1), 100.0), c[:, :-1]], 1)
    h, l = np.maximum(o, c) + .5, np.minimum(o, c) - .25
    H, L, C = O.coin(o, h, l, c, rng)
    assert np.allclose(H - L, h - l) and np.allclose(C[:, :6], c[:, :6]) and np.allclose(np.abs(np.diff(C)), np.abs(np.diff(c)))


def test_opening_file():
    d = load("opening")
    n = d["n"]
    assert n >= 1200 and [len(d[k]) for k in ("days", "k", "e", "r", "rest", "paths")] == [n] * 6 and sum(t["n"] for t in d["kinds"]) == n
    for t in d["kinds"] + [d["all"]]:
        assert abs(t["above"]["p"] + t["inside"]["p"] + t["below"]["p"] - 100) < 0.3
        for q in ("above", "hiBroke", "higher"):
            assert t[q]["ci"][0] - 1 <= t[q]["p"] <= t[q]["ci"][1] + 1
    g = d["trade"]["again"]["nq"]["all"]      # the second way to count it gives the same trades
    assert (g["n"], g["avg"]) == (d["trade"]["stop"][1]["n"], d["trade"]["stop"][1]["avg"]), g
    for t in d["trade"]["stop"]:
        assert abs(sum(v for _y, v in t["years"]) - t["avg"] * t["n"]) < 0.06 * t["n"] + 4 and t["ci"][0] <= t["avg"] <= t["ci"][1]
    # the packed lines say the same as the counted shares: 10 AM is point 6, 4 PM the last one
    ix = {c: i for i, c in enumerate(d["abc"])}
    val = lambda s, j: (ix[s[2 * j]] * 90 + ix[s[2 * j + 1]]) / 8099 * 16 - 8
    up = [val(s, len(d["at"]) - 1) > val(s, 6) for s in d["paths"]]
    assert all(len(s) == 2 * len(d["at"]) for s in d["paths"]) and abs(100 * np.mean(up) - d["all"]["higher"]["p"]) < 1.5


def test_agree_by_hand():
    net = np.tile([1.0, -1.0], (3, 39))
    o = np.full((3, 78), 100.0)
    s = R.agree(net, o, o + net)
    assert s[0]["same"] == 100 and s[0]["next"]["same"] == 0 and s[0]["n"] == 234


def test_river_file():
    d = load("river")
    src = {r[0]: r for r in json.load(open(os.path.join(WEB, "nq", "of_days.json"), encoding="utf-8"))["days"]}
    assert d["n"] == len(d["days"]) >= 40 and d["shaped"] == sum(r["cum"] is not None for r in d["days"])
    for r in d["days"]:
        assert len(r["px"]) == len(r["fast"]) == 26 and abs(r["o"] + r["px"][-1] - r["c"]) <= 1
        if r["d"] in src:
            assert r["net"] == src[r["d"]][1]
        if r["cum"]:
            assert len(r["cum"]) == 26 and abs(r["cum"][-1] - r["net"]) <= max(5, 0.02 * r["vol"])
    full = [r for r in d["days"] if not r["short"]]
    assert d["day"]["same"] == sum(r["net"] * (r["c"] - r["o"]) > 0 for r in full)       # counted a second way


def test_pages_clean():
    for i in ("river", "opening"):
        assert os.path.getsize(os.path.join(HUB, i + ".json")) < 200_000
        h = open(os.path.join(WEB, "renaissance", "hubs", i + ".html"), encoding="utf-8").read()
        s = open(os.path.join(WEB, "renaissance", "hubs", "s_%s.js" % i), encoding="utf-8").read()
        assert "theme.js" in h and "data-theme-slot" in h and "http" not in s
        assert not re.search(r"\b(LIT|ATLAS|Zlarior|BLITZ)\b|gold", h + s) and "Math.random" not in s
        for k in set(re.findall(r'data-k="(\w+)"', h)):
            assert "'%s'" % k in s or k == "netK", k


if __name__ == "__main__":
    for n, f in sorted(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
