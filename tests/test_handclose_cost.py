"""night-handcost: tools/handclose_cost.py with synthetic bars. Pure, no PC data, nothing sent.
    python -X utf8 -m tests.test_handclose_cost"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import handclose_cost as H  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        FAILS.append(name)


def et(h, m, d=4):
    return int(datetime(2026, 12, d, h, m, tzinfo=ZoneInfo("America/New_York")).timestamp())


T_IN, T_OUT = et(9, 40), et(11, 26)
ENTRY, STOP, TGT = 26950.0, 26883.0, 27102.75


def at(kind="HAND CLOSE", ids=("mffu50k_eval",), banked=190.0):
    tr = [T_IN, T_OUT, 1, 2, ENTRY, STOP, TGT, kind, banked, 0.5]
    return {"a": [{"id": i, "l4": "1234", "tr": [list(tr)]} for i in ids]}


def flat_bars(start, end, px=27040.0, hi=None, lo=None):
    return [(t, hi or px + 2, lo or px - 2, px) for t in range(start, end, 60)]


def run(a, bars, now, last_px=None):
    return H.build(a, bars, now, [], last_px)


# target hit after the close
b = flat_bars(T_OUT, et(12, 0)) + [(et(12, 0), 27110.0, 27060.0, 27100.0)] + flat_bars(et(12, 1), et(12, 5))
d = run(at(), b, et(13, 0))
r = d["trades"][0]
check("target hit", r["out"] == "target" and r["px"] == TGT, r)
check("target $ = pts*2*qty - comm", abs(r["cf"] - ((TGT - ENTRY) * 2 * 2 - 3.8)) < 0.01, r["cf"])
check("diff = cf - banked", abs(r["diff"] - (r["cf"] - 190.0)) < 0.01 and d["totals"]["all"]["cost"] > 0, d["totals"])

# stop hit
b = flat_bars(T_OUT, et(12, 0)) + [(et(12, 0), 27000.0, 26880.0, 26890.0)]
r = run(at(), b, et(13, 0))["trades"][0]
check("stop hit", r["out"] == "stop" and r["cf"] < 0 and r["diff"] < 0, r)
d = run(at(), b, et(13, 0))
check("saved side counted", d["totals"]["all"]["saved_n"] == 1 and d["totals"]["all"]["saved"] > 0 and d["totals"]["all"]["bot_lost_n"] == 1, d["totals"])

# both stop and target inside one bar: stop first
b = flat_bars(T_OUT, et(12, 0)) + [(et(12, 0), 27110.0, 26880.0, 27000.0)]
r = run(at(), b, et(13, 0))["trades"][0]
check("same bar = stop first", r["out"] == "stop", r)

# the bar of the close itself is skipped
b = [(T_OUT - 26 + 0, 27110.0, 26880.0, 27000.0)] + flat_bars(et(11, 28), et(11, 40))
r = run(at(), [(et(11, 26), 27110.0, 26880.0, 27000.0)] + flat_bars(et(11, 27), et(11, 40)), et(11, 41), 27040.0)["trades"][0]
check("close bar skipped", r["out"] == "open", r)

# EOD flat at 15:55
b = flat_bars(T_OUT, et(15, 55), px=27040.0) + flat_bars(et(15, 55), et(16, 5), px=27300.0)
r = run(at(), b, et(16, 10))["trades"][0]
check("EOD flat at last close before 15:55", r["out"] == "eod" and r["px"] == 27040.0, r)
check("EOD money", abs(r["cf"] - ((27040.0 - ENTRY) * 4 - 3.8)) < 0.01, r)

# still open: marked at last price, kept apart from the settled totals
b = flat_bars(T_OUT, et(11, 40), px=27044.0)
d = run(at(), b, et(11, 41))
r = d["trades"][0]
check("open marked at last price", r["out"] == "open" and r["px"] == 27044.0, r)
check("open kept out of settled total", d["totals"]["all"]["n"] == 0 and d["totals"]["all"]["open_n"] == 1 and d["totals"]["today"]["open_n"] == 1)
r = run(at(), [], et(11, 41), 27044.0)["trades"][0]
check("no bars: last-px mark", r["out"] == "open" and r["px"] == 27044.0, r)
r = run(at(), [], et(11, 41))["trades"][0]
check("no bars, no px: nodata", r["out"] == "nodata" and r["cf"] is None, r)

# short side
a = at()
a["a"][0]["tr"][0][2] = -1
a["a"][0]["tr"][0][5], a["a"][0]["tr"][0][6] = 27100.0, 26800.0
r = run(a, flat_bars(T_OUT, et(12, 0)) + [(et(12, 0), 26900.0, 26790.0, 26800.0)], et(13, 0))["trades"][0]
check("short target", r["out"] == "target" and r["cf"] > 0, r)

# no hand closes
d = run(at(kind="TARGET"), [], et(13, 0))
check("no hand closes", d["trades"] == [] and "No hand closes" in d["summary"] and d["totals"]["all"]["n"] == 0, d)
d = run(None, [], et(13, 0))
check("no at block", d["trades"] == [], d)

# moved stop counted from the entry; blitz never shown
d = run(at(kind="STOP (MOVED BY HAND)"), flat_bars(T_IN, et(15, 55)) + flat_bars(et(15, 55), et(16, 0)), et(16, 5))
check("moved-stop row", d["trades"] and d["trades"][0]["kind"] == "moved", d["trades"])
d = run(at(ids=("blitz_paper",)), [], et(13, 0))
check("blitz hidden", d["trades"] == [])

# windows + merge keeps a settled row; no ids / digits-only tokens in the output
d1 = run(at(ids=("mffu50k_eval", "b25k_2", "weird_acct_77")), flat_bars(T_OUT, et(12, 0)) + [(et(12, 0), 27110.0, 27060.0, 27100.0)], et(13, 0))
txt = json.dumps(d1)
check("names only", "weird_acct" not in txt and "1234" not in txt and "Account A" in txt and "Zlarior 50K" in txt, txt[:300])
check("no digits-only ids", not re.search(r'"[0-9]{4,}"', txt) and not re.search(r"(?<![\d.,$:-])\b\d{4}\b(?![\d.,])", re.sub(r'"(t|t_in|t_out|px|cf|banked|diff)":-?[\d.]+', "", txt)), txt[:400])
check("5 windows", set(d1["totals"]) == {"today", "d7", "d30", "month", "all"})
# night-holdclose: "month" = the ET calendar month (a close on the 30th of last month is not in it, today's is)
_m_old = H.totals([{"t_out": int(datetime(2026, 11, 30, 12, tzinfo=H.ET).timestamp()), "out": "target", "diff": 50.0, "cf": 60.0},
                   {"t_out": int(datetime(2026, 12, 2, 12, tzinfo=H.ET).timestamp()), "out": "stop", "diff": 20.0, "cf": -10.0}],
                  datetime(2026, 12, 7, 12, tzinfo=H.ET).timestamp())
check("month window", _m_old["month"]["n"] == 1 and _m_old["month"]["cost"] == 20.0 and _m_old["d30"]["n"] == 2, _m_old)
old = H.merge([], H.build_rows(at(), flat_bars(T_OUT, et(12, 0)) + [(et(12, 0), 27110.0, 27060.0, 27100.0)], et(13, 0)))
new = H.merge(old, H.build_rows(at(), [], et(14, 0)))
check("settled row kept", new[0]["out"] == "target", new)

# file write
with tempfile.TemporaryDirectory() as td:
    st, site = os.path.join(td, "s.json"), os.path.join(td, "site.json")
    doc = H.run(at(), et(13, 0), store=st, site=site, bars_path=os.path.join(td, "none.csv"), last_px=27044.0)
    check("files written", os.path.exists(st) and os.path.exists(site) and json.load(open(site))["v"] == 1 and "all_rows" not in json.load(open(site)))

print("FAILED: " + ", ".join(FAILS) if FAILS else "all ok")
sys.exit(1 if FAILS else 0)
