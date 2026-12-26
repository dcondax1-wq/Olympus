"""Wave 12-26, lane d-macro: the Economy and Release days data hubs. No network, a few seconds.

    python -X utf8 "tests/test_w26_d-macro.py"
"""
import json
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.hubs import economy_build as E  # noqa: E402
from tools.hubs import macro_core as M  # noqa: E402
from tools.hubs import release_build as R  # noqa: E402

W = os.path.join(ROOT, "tools", "web_public")
bad = []


def check(name, ok, why=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  %s" % (why,)))
    if not ok:
        bad.append(name)


# ---- dates: official lists, weekdays, one a month
d = M.release_days()
check("dates: all three kinds on file, weekdays only", all(len(d[k]) > 40 for k in d) and all(__import__("datetime").date.fromisoformat(x).weekday() < 5 for v in d.values() for x in v))
check("dates: the shutdown autumn uses what really happened, not the plan", "2025-10-24" in d["cpi"] and "2025-10-15" not in d["cpi"] and "2025-11-20" in d["jobs"] and "2025-11-07" not in d["jobs"])
check("dates: no month with two CPI reports", len({x[:7] for x in d["cpi"]}) == len(d["cpi"]))
check("month: a report carries the month before; Nov 20 2025 carried September", M.data_month("cpi", "2026-01-13") == "2025-12" and M.data_month("jobs", "2025-11-20") == "2025-09")
# ---- parsers
fed = M.parse_fed('<h4>2024</h4><table><tr><th>Date</th><th>Increase</th><th>Decrease</th><th>Level (%)</th></tr><tr><td>December 19</td><td>0</td><td>25</td><td>4.25-4.50</td></tr><tr><td>September 19*</td><td>0</td><td>50</td><td>4.75-5.00</td></tr></table>')
check("Fed table: change with its sign, middle of the range, oldest first", fed == [["2024-09-19", -50, 4.875], ["2024-12-19", -25, 4.375]], fed)
check("BEA: months and quarters", M.parse_bea('DPCERX,2026M01,"16,596,821"\nA191RL,2026Q3,"-4.3"\n', "DPCERX") == {"2026-01": 16596821.0} and M.parse_bea('A191RL,2026Q3,"-4.3"\n', "A191RL") == {"2026-Q3": -4.3})
check("G.17: one line a year", M.parse_g17('"B50001"   2026   100.5  101.5\n"B5000X" 2026 1 2\n') == {"2026-01": 100.5, "2026-02": 101.5})
check("on a year: a missing month stays missing", M.yoy({"2024-10": 100, "2025-11": 103, "2024-11": 100}) == {"2025-11": 3.0})
# ---- moves: the price before is the bar that ENDS at the release, nothing later leaks in
b = {505: 100.0, 510: 101.0, 565: 102.0, 955: 99.0}
x = R.line(b, 510)
check("move: from the 8:30 price to 8:35, 9:30 and 4 PM", (x["m5"], x["h1"], x["day"]) == (1.0, 2.0, -1.0), x)
check("move: no price before = no event", R.line({510: 101.0}, 510) is None)
check("up share: an unchanged price counts half", R.upshare([1, 0, -1, 0]) == 0.5)
check("goes on: after the first 5 minutes, same way or not", list(R.goes_on([{"m5": 1, "day": 2}, {"m5": 1, "day": 0.5}, {"m5": -1, "day": -3}], "day")) == [1, -1, 1])
p = np.random.default_rng(1).normal(size=2000)
check("luck: a fair sample is luck, a loaded one is not", M.luck(R.upshare(p[:60]), p, 60, R.upshare, 1) > 0.05 and M.luck(0.9, p, 60, R.upshare, 1) < 0.001)
check("way: against 3 months earlier", E.way([1, 1, 1, 1, 2], 0.5)["way"] == "up" and E.way([2, None, 2, 2, 2.1], 0.5)["way"] == "flat")
# ---- the crowd's forecast
from tools.hubs import release_crowd as C  # noqa: E402
check("crowd: a sure 0.4 reads 0.4, inflation comes in tenths", abs(C.expected([[0.2, 1.0], [0.3, 1.0], [0.4, 0.0], [0.5, 0.0]], 0.1) - 0.4) < 1e-9)
check("crowd: a stale price cannot make the ladder rise", C.falling([0.9, 0.4, 0.6, 0.1]) == [0.9, 0.5, 0.5, 0.1])
check("crowd: a ladder that misses the middle is no forecast", C.expected([[0.1, 0.3], [0.2, 0.2], [0.3, 0.1]]) is None)
check("crowd: event names to months", C.month_of("KXCPI-26NOV") == "2026-11" and C.month_of("PROLLS-23DECB") == "2023-12")
# ---- the files on the site
MONEY = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b", re.I)
for hid, keys in (("economy", ("months", "cams", "study", "next", "headline", "src")), ("release", ("events", "study", "looks", "grid", "next", "headline", "src"))):
    raw = open(os.path.join(W, "nq", "hubs", hid + ".json"), encoding="utf-8").read(); j = json.loads(raw)
    check(hid + ".json: every part is there, under 200 KB", all(k in j for k in keys) and len(raw) < 200000)
    check(hid + ".json: no money, account or bot word", not MONEY.search(raw), MONEY.search(raw))
    h = open(os.path.join(W, "renaissance", "hubs", hid + ".html"), encoding="utf-8").read()
    js = open(os.path.join(W, "renaissance", "hubs", "s_%s.js" % hid), encoding="utf-8").read()
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    check(hid + ": theme button, back link, own scene, own css", all(s in h for s in ("../theme.js", 'href="../data.html"', "s_%s.js" % hid, "macro.css")))
    check(hid + ": poster on disk", os.path.isfile(os.path.join(W, "renaissance", "hubs", "poster-%s.jpg" % hid)))
    check(hid + ": no web address, no unseeded random", not re.search(r"https?://", code) and "Math.random" not in code)
    check(hid + ": every slot the page has is filled by the scene", all("put('%s'" % k in js for k in re.findall(r'data-k="(\w+)"', h)), re.findall(r'data-k="(\w+)"', h))
j = json.load(open(os.path.join(W, "nq", "hubs", "economy.json"), encoding="utf-8"))
check("economy: eight parts, one value a month", len(j["cams"]) == 8 and all(len(c["v"]) == len(j["months"]) for c in j["cams"]))
check("economy: n, base rate and luck next to every split", all(j["study"][k][s]["n"] >= 15 for k in ("cpi", "jobs", "unemp") for s in ("a", "b", "base")) and all(0 < j["study"][k]["p"] <= 1 for k in ("cpi", "jobs", "unemp")))
j = json.load(open(os.path.join(W, "nq", "hubs", "release.json"), encoding="utf-8"))
check("release: n and the base rate next to every odds", all(j["study"][k][s]["n0"] > 900 and "up0" in j["study"][k][s] for k in ("cpi", "jobs", "fed") for s in R.SPAN))
check("release: one path point for every grid step", all(len(e[6]) == len(j["grid"]["fed" if e[0] == "fed" else "am"]) for e in j["events"]))
sq = j["surprise"]
check("release: the older reports that tested the lean back are kept apart from the ones it was seen in", all(sq[k]["old"]["n"] == sum(1 for e in j["events"] if e[0] == "cpi" and e[1] < "2023" and e[i]) for k, i in (("cpi", 7), ("core", 8))))
check("release: the surprise groups add up, luck next to each", all(sq[k]["hot"]["n"] + sq[k]["in"]["n"] + sq[k]["cool"]["n"] == sq[k]["n"] and 0 < sq[k]["r5"]["p"] <= 1 for k in ("cpi", "jobs")))
print("\n%s" % ("ALL GOOD" if not bad else "%d FAILED: %s" % (len(bad), bad)))
sys.exit(1 if bad else 0)
