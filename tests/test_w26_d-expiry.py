"""d-expiry: the two hubs' numbers are right and luck is judged fairly.   python3 -X utf8 tests/test_w26_d-expiry.py   (no network, ~25 s)"""
import datetime as dt
import json
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import expiry_build as E                     # noqa: E402
import roundnum_build as R                   # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public")
J = {k: json.load(open(os.path.join(WEB, "nq", "hubs", k + ".json"), encoding="utf-8")) for k in ("expiry", "roundnum")}
D = dt.date


def test_calendar():
    """known dates, written down by hand"""
    assert E.third_friday(2026, 12) == D(2026, 12, 18) and "quad" in E.kinds(D(2026, 12, 18))
    assert E.third_friday(2022, 4) == D(2022, 4, 14)                        # Good Friday: expiry was the Thursday
    assert E.third_friday(2026, 6) == D(2026, 6, 18)                        # Juneteenth on the 3rd Friday
    assert E.vix_day(2024, 12) == D(2024, 12, 18) and E.vix_day(2025, 4) == D(2025, 4, 16) and E.vix_day(2022, 5) == D(2022, 5, 18)
    assert "prehol" in E.kinds(D(2026, 12, 24)) and "posthol" in E.kinds(D(2026, 12, 28)) and "prehol" not in E.kinds(D(2026, 12, 23))
    assert "quarterend" in E.kinds(D(2026, 9, 30)) and "monthend" not in E.kinds(D(2026, 9, 30)) and "monthend" in E.kinds(D(2026, 10, 30))
    assert {"opexweek"} <= set(E.kinds(D(2026, 11, 16))) and "after" in E.kinds(D(2026, 11, 23))


def test_expiry_luck():
    """a planted effect is found, no effect is not (over many made-up histories)"""
    rng = np.random.default_rng(3)
    n = 1200
    st = np.repeat(np.arange(5), 240) * 10 + np.tile(np.arange(5), 240)
    p0 = []
    for i in range(60):
        m = np.zeros(n, bool)
        m[rng.choice(n, 60, False)] = True
        T = pd.DataFrame({"way": rng.normal(0, 1.4, n), "size": rng.normal(1, .3, n)})
        p0.append(E.test(T, m, st, ns=300, seed=i)["way"]["p"])
    assert 0.0 <= np.mean(np.array(p0) < 0.05) <= 0.15 and 0.35 < np.mean(p0) < 0.65, np.mean(p0)
    T.loc[m, "way"] += 1.2
    assert E.test(T, m, st, ns=2000)["way"]["p"] < 0.001


def test_touch_rules():
    """a hand-made path: reach 1000 from below and fall back (held), come again and go through (broke), come from above and bounce (held)"""
    c = np.array([900, 950, 1001, 960, 890, 950, 1000, 1060, 1110, 1050, 998, 1040, 1110, 1200], float)
    n = len(c)
    A = (c + 1, c - 1, c, np.full(n, 400.0), np.minimum(c - 1, np.r_[c[0], c[:-1]]), np.maximum(c + 1, np.r_[c[0], c[:-1]]), np.zeros(n, bool))
    s, ev = R.level(1000, A, True)
    assert s[0] == 3 and s[1] == 2 and [(e[1], e[2]) for e in ev] == [(-1, 1), (-1, -1), (1, 1)], ev
    A[6][3] = True                                                          # a contract roll inside the first touch: it does not count
    assert R.level(1000, A)[0][0] < 3


def test_round_numbers():
    """the published round-number figures come out again, and a wall planted at the 500s is found"""
    x, g = R.load()
    lv, S, A = R.table(x, g)
    f = R.family(lv, S, 500, ns=2000)
    for q in R.Q:
        assert abs(f[q]["v"] - J["roundnum"]["family"]["500"][q]["v"]) < 0.03, (q, f[q])
    assert f["n"] == J["roundnum"]["family"]["500"]["n"]
    rnd = np.isclose(lv % 500, 0)
    S2 = S.copy()
    S2[rnd, 1] = np.minimum(S2[rnd, 0], np.round(S2[rnd, 1] * 1.25))
    assert R.family(lv, S2, 500, ns=2000)["hold"]["p"] < 0.01
    assert sum(r["n"] for r in J["roundnum"]["levels"]) == f["n"] and sum(r["held"] for r in J["roundnum"]["levels"]) == round(f["hold"]["v"] * f["n"])
    off = x["c"].iloc[0]                                                    # true prices: Nov 2021 NQ traded near 16,200, the adjusted file says about 19,000
    assert 15800 < off < 16700, off


def test_files():
    e, r = J["expiry"], J["roundnum"]
    assert len(e["tower"]) == e["sessions"] and all(0 <= s[1] <= 1.0 for s in e["tower"]) and e["tests"] == 20
    for i, k in enumerate(e["order"][:8]):
        assert sum((s[4] >> i) & 1 for s in e["tower"]) == e["kinds"][k]["n"], k
    v = e["kinds"]["vixexp"]["way"]
    assert v["v2"] != "real" or e["older"]["vixexp"]["way"]["p"] < 0.05     # nothing is called real when the older days say no
    assert all(abs(a - b) <= 1 for a, b in ((len(r["paths"]), 240), (len(r["random"]), 240))) and all("L" not in p for p in r["random"])
    for k in J:
        assert os.path.getsize(os.path.join(WEB, "nq", "hubs", k + ".json")) < 200_000
        t = "".join(open(os.path.join(WEB, "renaissance", "hubs", f), encoding="utf-8").read() for f in (k + ".html", "s_" + k + ".js", "dexpiry.css"))
        assert "theme.js" in t and "Math.random" not in t and "http" not in t.replace("http-equiv", "")
        assert not re.search(r"\b(LIT|ATLAS|Zlarior|arm the|go live)\b", t)


if __name__ == "__main__":
    bad = 0
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            try:
                f()
                print("ok  ", n)
            except Exception as ex:                                         # noqa: BLE001
                bad += 1
                print("FAIL", n, type(ex).__name__, ex)
    sys.exit(1 if bad else 0)
