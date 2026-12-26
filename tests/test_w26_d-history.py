"""Wave 12-26, lane d-history: the canyon and Seasons hubs. No network, no browser.   python -X utf8 tests/test_w26_d-history.py"""
import json
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import canyon_build as C        # noqa: E402
import seasons_build as S       # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
HUB = os.path.join(WEB, "nq", "hubs")
load = lambda i: json.load(open(os.path.join(HUB, i + ".json"), encoding="utf-8"))
ser = lambda v: pd.Series([float(x) for x in v], index=pd.bdate_range("2001-01-01", periods=len(v)))


def test_falls_by_hand():
    # 100 -> 80 (20%) -> back at 101; then 95 (6%) -> 102; then 90 still open (11.8%)
    s = ser([100, 90, 80, 85, 101, 95, 102, 90, 91])
    f = C.falls(s, 10)
    assert [(x["d"], x["back"] is None) for x in f] == [(20.0, False), (11.8, True)]
    assert f[0]["low"] == str(s.index[2].date()) and f[0]["back"] == str(s.index[4].date())
    lad = {x["at"]: x for x in C.ladder(C.falls(s, 5))}
    assert lad[5]["n"] == 3 and lad[5]["to"]["10"] == 2 and lad[10]["to"]["20"] == 1


def test_halfway_by_hand():
    # half back at 90 (known that day), then a deeper 70, then the record; second fall: half back, straight to the record
    h = C.halfway(ser([100, 80, 90, 70, 101, 80, 95, 102]))
    assert (h["n"], h["deeper"], h["now"]) == (2, 1, None)
    h = C.halfway(ser([100, 80, 95, 102, 80, 92]))
    assert (h["n"], h["deeper"]) == (1, 0) and h["now"] is not None       # the open fall is "now", never counted as finished


def test_canyon_file():
    d = load("canyon")
    assert len(d["wk"]) > 2900 and min(d["wk"]) == 0 and max(d["wk"]) == round(10 * max(x["d"] for x in d["drops"]))
    deep = next(x for x in d["drops"] if x["top"] == "2000-03-10")
    assert deep["d"] == 77.9 and deep["low"] == "2002-10-09" and deep["back"] == "2015-04-23"
    assert all(x["d"] >= 10 and x["top"] < x["low"] for x in d["drops"]) and sum(x["back"] is None for x in d["drops"]) <= 1
    ten = next(x for x in d["ladder"] if x["at"] == 10)
    assert ten["n"] == len(d["drops"]) and ten["to"]["20"] == sum(x["d"] >= 20 for x in d["drops"])
    assert d["half_up"]["deeper"] <= d["half_up"]["n"] and d["nq"]["corr"] > 0.95
    assert not re.search(r'"(close|price)s?":\s*\[', json.dumps(d))          # no closing prices of the Composite in the public file


def test_shuffle_keeps_rows():
    rng = np.random.default_rng(3)
    m = rng.normal(size=(40, 7))
    m[3, 2] = m[5, 0] = np.nan
    x = S.shuffle_rows(m, rng)
    assert (np.isnan(x) == np.isnan(m)).all() and np.allclose(np.sort(x, 1), np.sort(m, 1), equal_nan=True) and not np.allclose(x, m, equal_nan=True)


def test_luck_test_works():
    """pure noise must look like luck about 95 times in 100, a planted Monday must be found"""
    rng = np.random.default_rng(5)
    b = (np.arange(400) >= 200).astype(int)
    ps = [S.ring(rng.normal(size=(400, 5)), b, 200, i)["p"] for i in range(40)]
    assert np.mean(np.array(ps) < 0.05) < 0.17
    m = rng.normal(size=(400, 5))
    m[:, 0] += 0.4
    r = S.ring(m, b, 200)
    assert r["p"] < 0.02 and abs(r["gap"][0]) > r["band"] and r["test"]["i"] == 0 and r["test"]["p"] < 0.05


def test_seasons_file():
    d = load("seasons")
    for r, n in (("month", 12), ("weekday", 5), ("hour", 23)):
        R = d["rings"][r]
        assert len(R["k"]) == n
        for q in ("way", "size"):
            x = R[q]
            assert len(x["gap"]) == n and x["band"] > 0 and 0 < x["p"] <= 1 and all(len(h) == n for h in x["half"]) and abs(sum(x["gap"])) < 6
            assert (max(map(abs, x["gap"])) > x["band"]) == (x["p"] < 0.05) or abs(x["p"] - 0.05) < 0.01
    assert len(d["say"]) == 10 and all(x["v"] in ("real", "faded", "maybe", "luck") for x in d["say"])
    for x in d["say"]:                                                       # held = beats the harder bar AND beats luck since 1999 alone
        assert x["v"] != "real" or (x["p"] <= x["need"] and x["p2"] < 0.05 and all(h * x["want"] > 0 for h in x["half"]))


def test_calendar():
    D = lambda *a: {pd.Timestamp(x) for x in a}
    assert S.closed(2026) == D("2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25")
    assert pd.Timestamp("2021-12-31") not in S.closed(2021) | S.closed(2022) and pd.Timestamp("2023-01-02") in S.closed(2023)
    k = {n: m for n, m, _ in S.patterns(pd.DatetimeIndex([d for d in pd.bdate_range("2026-12-01", "2027-01-29") if d not in S.closed(2026) | S.closed(2027)]))}
    i = pd.DatetimeIndex([d for d in pd.bdate_range("2026-12-01", "2027-01-29") if d not in S.closed(2026) | S.closed(2027)])
    santa = i[next(m for n, m in k.items() if n.startswith("Santa"))]
    assert [str(d.date()) for d in santa] == ["2026-12-24", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-04", "2027-01-05"]
    turn = i[next(m for n, m in k.items() if n.startswith("Turn"))]
    assert "2026-12-31" in map(lambda d: str(d.date()), turn) and "2027-01-06" in map(lambda d: str(d.date()), turn) and "2027-01-07" not in map(lambda d: str(d.date()), turn)


def test_hours_a_second_way():
    d = load("seasons")["rings"]["hour"]
    q = pd.read_csv(os.path.join(ROOT, "data", "NQ_1h.csv"))
    t = pd.to_datetime(q.time, unit="s", utc=True).dt.tz_convert("America/New_York")
    ten = (q.high - q.low)[t.dt.hour == 10]
    same = str(t.iloc[-1].date()) <= d["to"]
    assert not same or abs(ten.iloc[-60:].median() - d["rng"][d["k"].index(10)]) <= 6


def test_pages_clean():
    for i in ("canyon", "seasons"):
        assert os.path.getsize(os.path.join(HUB, i + ".json")) < 200_000
        h = open(os.path.join(WEB, "renaissance", "hubs", i + ".html"), encoding="utf-8").read()
        s = open(os.path.join(WEB, "renaissance", "hubs", "s_%s.js" % i), encoding="utf-8").read()
        assert "theme.js" in h and "data-theme-slot" in h and "http" not in re.sub(r"http://www.w3.org\S*", "", s)
        assert not re.search(r"\b(LIT|ATLAS|Zlarior|BLITZ)\b|gold", h + s) and "Math.random" not in s
        for k in set(re.findall(r'data-k="(\w+)"', h)) - {"nK", "n20K", "b10K"}:
            assert "'%s'" % k in s, k


if __name__ == "__main__":
    for n, f in sorted(globals().items()):
        if n.startswith("test_"):
            f(); print("ok", n)
