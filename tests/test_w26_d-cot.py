"""Wave 12-26, lane d-cot: the Big money and Auctions data hubs. No network, a few seconds.

    python -X utf8 "tests/test_w26_d-cot.py"
"""
import importlib
import json
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
W = os.path.join(ROOT, "tools", "web_public")
B = importlib.import_module("tools.hubs.bigmoney_build")
A = importlib.import_module("tools.hubs.auctions_build")
bad = []


def check(name, ok, why=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  %s" % (why,)))
    if not ok:
        bad.append(name)


# ---- no look-ahead: a rank only knows the past; the forward move starts after the report could be read
x = np.cumsum(np.random.default_rng(1).normal(size=400))
r1, y = B.ranks(x), x.copy()
y[300:] += 50
check("rank: later weeks never change an earlier rank", np.allclose(r1[:300], B.ranks(y)[:300], equal_nan=True))
check("rank: 0 to 100, empty until 156 weeks are in", np.isnan(r1[:155]).all() and 0 <= np.nanmin(r1) and np.nanmax(r1) <= 100)
days = ["2024-01-%02d" % d for d in range(1, 32)]
px = (days, [100.0 + i for i in range(31)], [100.0 + i for i in range(31)])
f = B.forward([["2024-01-02", 1]], px, 5)
check("forward: a Tuesday count is entered on Monday's close, 6 days later", abs(f[0] - 100 * 5 / 107) < 1e-9, f)
check("forward: a week the CFTC published late is left out", np.isnan(B.forward([["2025-10-14", 1]], (["2025-10-20"] * 9, [1.0] * 9, [1.0] * 9), 1)[0]))
check("episodes: a run of crowded weeks is one spell", B.episodes(np.array([1, 1, 1, 0, 0, 0, 0, 0, 0, 1], bool)) == 2)
g = B.roll_gap("NQ")
check("prices: old days come back to what really traded", g(0) > 1000 and g(2 ** 31) == 0)

# ---- auctions: the score uses earlier sales of the same maturity only
mk = lambda i, **k: {"d": "2024-%02d-10" % (i + 1), "t": "10-Year", "size": 40.0, "btc": 2.5 + 0.02 * (i % 3), "y": 4.0, "gap": 5.0 + (i % 2), "ind": 70.0, "dir": 15.0, "deal": 15.0 - (i % 2), **k}  # noqa: E731
rows = A.score([mk(i) for i in range(8)] + [mk(8, btc=2.9, deal=8.0, gap=3.0), mk(9, btc=2.1, deal=30.0, gap=9.0)])
check("score: none until 8 earlier sales are on file", all(r["s"] is None for r in rows[:8]))
check("score: many bids = strong, few bids = soft", rows[8]["w"] == "strong" and rows[9]["w"] == "soft", (rows[8]["s"], rows[9]["s"]))
one = A.score([mk(i) for i in range(8)] + [mk(8, btc=2.9, deal=8.0, gap=3.0)])
check("score: a later sale never changes an earlier score", one[8]["s"] == rows[8]["s"])
check("sale: only ordinary notes and bonds at 1 PM", A.sale("2024-01-10", "10-Year", 1e9, 2.5, 4, 3.9, 1, 1, 1, 3, "11:30 AM") is None and A.sale("2024-01-10", "10-Year", 1e9, 2.5, 4, 3.9, 1, 1, 1, 3, "01:00 PM"))
check("move: starts at the 1:05 PM close", A.moves({"12:55": 100.0, "13:00": 101.0, "13:25": 101.0, "13:55": 101.0, "15:55": 102.01})["close"] == 100 * (102.01 / 101 - 1))

# ---- the files on the site
MONEY = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b", re.I)
for hid, keys in (("bigmoney", ("weeks", "groups", "price", "asof", "headline", "src")), ("auctions", ("sales", "cols", "study", "next", "asof", "headline", "src"))):
    p = os.path.join(W, "nq", "hubs", hid + ".json")
    raw = open(p, encoding="utf-8").read(); j = json.loads(raw)
    check(hid + ".json: every part is there, under 200 KB", all(k in j for k in keys) and len(raw) < 200000)
    check(hid + ".json: no money, account or bot word", not MONEY.search(raw), MONEY.search(raw))
    h = open(os.path.join(W, "renaissance", "hubs", hid + ".html"), encoding="utf-8").read()
    js = open(os.path.join(W, "renaissance", "hubs", "s_%s.js" % hid), encoding="utf-8").read()
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    check(hid + ": theme button, back link, own scene, own css", all(s in h for s in ("../theme.js", 'href="../data.html"', "s_%s.js" % hid, 'href="%s.css' % hid)))
    check(hid + ": poster on disk", os.path.isfile(os.path.join(W, "renaissance", "hubs", "poster-%s.jpg" % hid)))
    check(hid + ": no web address, no unseeded random", not re.search(r"https?://", code) and "Math.random" not in code)
    check(hid + ": every slot the page has is filled by the scene", all("put('%s'" % k in js for k in re.findall(r'data-k="(\w+)"', h)), re.findall(r'data-k="(\w+)"', h))
j = json.load(open(os.path.join(W, "nq", "hubs", "bigmoney.json"), encoding="utf-8"))
check("bigmoney: net = long less short, every group", all(q["net"] == q["long"] - q["short"] for q in j["groups"]) and len(j["groups"]) == 4)
j = json.load(open(os.path.join(W, "nq", "hubs", "auctions.json"), encoding="utf-8"))
s = j["study"]
check("auctions: n and the base rate next to every odds", all(s[k][w]["n"] > 30 for k in ("first", "m25", "m55", "close") for w in ("strong", "soft", "none")))
print("\n%s" % ("ALL GOOD" if not bad else "%d FAILED: %s" % (len(bad), bad)))
sys.exit(1 if bad else 0)
