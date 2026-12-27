"""Wave 12-26, lane d-fear: the Storm and Bubble hubs. No network, a few seconds.
The sums are checked on made-up series with a known answer (never shown to anyone), the published files against themselves, the pages against the site rules."""
import json
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import bubble_build as B  # noqa: E402
import fear_core as F  # noqa: E402
import storm_build as S  # noqa: E402

HUBS = os.path.join(ROOT, "tools", "web_public", "renaissance", "hubs")
load = lambda n: json.load(open(os.path.join(F.OUT, n + ".json"), encoding="utf-8"))


def test_sums():
    c = np.array([100., 110., 121., 133.1]); assert np.allclose(S.ahead(c, 1)[:3], .1) and np.isnan(S.ahead(c, 1)[3])
    assert S.spells(np.array([1, 1, 0, 0, 1, 0, 0, 0, 0, 1], bool), 3) == [[0, 4], [9, 9]]
    assert S.cell(np.array([.1, -.1, np.nan]), np.ones(3, bool)) == {"avg": 0.0, "up": 50, "n": 2}
    # a pattern with nothing in it is not called special, one with a real edge is
    g = np.random.default_rng(1); r = g.normal(0, .01, 4000); f = np.zeros(4000, bool); f[1000:1400] = True
    assert F.shift_p(f, r, 400) > .02
    r[1000:1400] += .02; assert F.shift_p(f, r, 400) < .01
    assert S.season([8] * 12)["luck"] < .01 and S.season([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])["luck"] > .9


def test_bubble_sums():
    """Economy and profits flat, Nasdaq doubles for the last half: the price must read twice what it was, whatever the units."""
    d = pd.bdate_range("1971-01-01", "2026-12-24"); q = pd.date_range("1971-01-01", "2026-07-01", freq="QS")
    v = np.where(d < "2000-01-01", 100., 200.); v[(d >= "2000-03-01") & (d <= "2000-03-10")] = 260.; v[(d >= "2002-10-01") & (d < "2003-01-01")] = 50.; v[d >= "2015-01-01"] = 300.
    flat = pd.Series(50., q); o = B.make(pd.Series(v, d), flat, flat, flat * 1000, pd.Series(5., d))
    s = np.array(o["skin"]) / np.array(o["core"]); a, b = o["q"].index("1990Q1"), o["q"].index("2010Q1")
    assert abs(s[b] / s[a] - 2) < .01 and o["crash"]["fall"] == -81 and o["crash"]["back"][:4] == "2015" and o["gdp_q"] == "2026Q3" and o["q"][-1] == "2026Q4"


def test_files():
    s, b = load("storm"), load("bubble")
    assert sum(z["days"] for z in s["bands"]) == s["all"]["m1"]["n"] + 21 and abs(sum(z["share"] for z in s["bands"]) - 100) < .5
    wk = pd.Series(s["week"]); assert abs(wk.max() - max(z["vix"] for z in s["storms"])) < .06 and wk.min() > 8
    assert len(wk) == (pd.Timestamp(s["asof"]) - pd.Timestamp(s["w0"])).days // 7 + 1
    for z in s["storms"]:                                                       # each storm sits on its own week of the picture, and is measured from its first day, not its peak
        i = (pd.Timestamp(z["d"]) - pd.Timestamp(s["w0"])).days // 7; assert abs(wk[i] - z["vix"]) < .06, z["name"]
        assert z["first"] <= z["d"]
    f = [z["f12"] for z in s["storms"] if z["f12"] is not None]; assert s["first"]["n"] == len(f) and s["first"]["up"] == sum(x > 0 for x in f)
    o = s["s30"]["once"]; assert o["y1"]["n"] <= s["s30"]["spells"] and round(100 * o["ups"] / o["y1"]["n"]) == o["y1"]["up"]   # the headline counts storms, not days
    assert len(b["q"]) == len(b["skin"]) == len(b["core"]) == len(b["nasdaq"]) and abs(np.mean(b["skin"]) - 1) < .002 and abs(np.mean(b["core"]) - 1) < .002
    assert abs(b["now"]["skin"] / b["now"]["core"] - b["now"]["ratio"]) < .01
    n = b["now"]; assert abs(b["what_if"]["at_avg"] * n["ratio"] / n["nasdaq"] - 1) < .002 and abs(b["what_if"]["at_2000"] / n["nasdaq"] - b["then"]["ratio"] / n["ratio"]) < .002
    for x in ("storm", "bubble"): assert os.path.getsize(os.path.join(F.OUT, x + ".json")) < 200_000


def test_offline_keeps_the_file():
    for n, m in (("storm", S), ("bubble", B)):
        p = os.path.join(F.OUT, n + ".json"); a = open(p, "rb").read()
        assert F.run(n, m.build, ["--offline"]) == 0
        assert F.run(n, lambda: 1 / 0, []) == 0 and open(p, "rb").read() == a  # a broken build keeps the last good file


def test_pages():
    bad = re.compile(r"\$\s?\d|\bprofit|\bpayout|\bdrawdown|\bfunded\b|\beval\b|\baccount", re.I)
    for n in ("storm", "bubble"):
        h = open(os.path.join(HUBS, n + ".html"), encoding="utf-8").read(); j = open(os.path.join(HUBS, "s_" + n + ".js"), encoding="utf-8").read()
        keys = set(re.findall(r"put\('(\w+)'", j)); have = set(re.findall(r'data-k="(\w+)"', h)); assert keys <= have and have - keys <= {"bigK"}, (n, keys ^ have)
        assert set(re.findall(r"box\('(\w+)'\)", j)) == set(re.findall(r'<div id="(\w+)"', h)) and "theme.js" in h and "perf.js" in h
        assert "https://" not in j and "What it cannot tell" in h and "What it means for NQ" in h
        one = j[j.index("  one("):j.index("  async data()")]; assert not bad.search(one)       # the runtime would drop the headline
        assert os.path.getsize(os.path.join(HUBS, f"poster-{n}.jpg")) < 150_000


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
