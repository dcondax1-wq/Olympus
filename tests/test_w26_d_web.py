"""Lane d-web (wave 12-26): the web + the mood. No network, a few seconds: python -X utf8 -m tests.test_w26_d_web"""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import mood_build as M  # noqa: E402
import web_build as W  # noqa: E402


def fake(n=700, seed=3):
    g = np.random.default_rng(seed)
    days = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2022-01-03", periods=n)]
    r = g.normal(0, 0.01, n)
    c = pd.Series(15000 * np.exp(np.cumsum(r)), index=days)
    nq = pd.DataFrame({"o": c, "h": c * 1.005, "l": c * 0.995, "c": c})
    ser = {}
    for i, m in enumerate(W.MARKETS):
        w = (1 if i % 2 else -1) * r * 0.8 + g.normal(0, 0.006, n)
        ser[m["k"]] = pd.Series(100 * np.exp(np.cumsum(w)), index=days)
    return nq, ser, days


def main():
    nq, ser, days = fake()
    # published dates: yields a session late, the dollar from Tuesday with last Friday's value, oil from Thursday with Monday's
    wk = ["2022-01-%02d" % d for d in (3, 4, 5, 6, 7, 10, 11, 12, 13, 14)]
    assert M.cutoffs(wk, 0) == wk and M.cutoffs(wk, 1)[1] == wk[0]
    fx = dict(zip(wk, M.cutoffs(wk, "fx")))
    assert fx["2022-01-10"] == "2021-12-31" and fx["2022-01-11"] == "2022-01-07", fx
    oil = dict(zip(wk, M.cutoffs(wk, "oil")))
    assert oil["2022-01-12"] == "2022-01-03" and oil["2022-01-13"] == "2022-01-10", oil
    hol = dict(zip([d for d in wk if d != "2022-01-10"], M.cutoffs([d for d in wk if d != "2022-01-10"], "fx")))
    assert hol["2022-01-11"] == "2021-12-31" and hol["2022-01-12"] == "2022-01-07", hol
    for rule in (1, "fx", "oil"):
        assert all(c is None or c < d for d, c in zip(days, M.cutoffs(days, rule)))
    # no look-ahead: changing everything after day k changes no mood up to k
    k, mv = 500, W.moves(days, ser)
    a = M.score(nq["c"], mv)
    c2, mv2 = nq["c"].copy(), mv.copy()
    c2.iloc[k + 1:] *= 1.3
    mv2.iloc[k + 1:] = 9.0
    b = M.score(c2, mv2)
    for x in "ABCDE":
        pd.testing.assert_series_equal(a[x].iloc[:k + 1], b[x].iloc[:k + 1])
    # a value that was not out yet moves only the same-date check E
    mv3 = mv.copy()
    mv3.iloc[k, mv3.columns.get_loc("y10")] += 50
    d = M.score(nq["c"], mv3)
    assert d["A"].iloc[k] == a["A"].iloc[k] and d["E"].iloc[k] != a["E"].iloc[k]
    # both documents build, are strict JSON and small; a tie is a tie
    web = W.build(nq, ser)
    mood = M.build(nq, ser, None)
    for doc in (web, mood):
        s = json.dumps(doc, allow_nan=False)
        assert len(s) < 200_000 and doc["source"]
    assert web["markets"][1]["r"] > 50 and web["markets"][0]["r"] < -50
    assert mood["n_tests"] == 11 and len(mood["tests"]) == 10
    # the files on the page: fresh shape, no raw series, table adds up
    for hid in ("web", "mood"):
        p = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", hid + ".json")
        j = json.load(open(p, encoding="utf-8"))
        assert j["id"] == hid and os.path.getsize(p) < 200_000 and dt.date.fromisoformat(j["asof"])
        html = open(os.path.join(ROOT, "tools", "web_public", "renaissance", "hubs", hid + ".html"), encoding="utf-8").read()
        assert "cannot tell" in html and "theme.js" in html
        if hid == "mood":
            w = j["whole"]["A"]
            assert w["on"]["n"] + w["mixed"]["n"] + w["off"]["n"] == w["all"]["n"] == sum(x[1]["all"]["n"] for x in j["spans"])
    print("ok d-web")


if __name__ == "__main__":
    main()
