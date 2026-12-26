"""Fresh eyes on the 12-26 data hubs N to Z: the claims on the page follow from the numbers in the file. Fast, no network.

    python -X utf8 -m tests.test_w26_v-hubs-b
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import statistics
import sys
import zoneinfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[ok] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {why}"))


def read(*p):
    with open(os.path.join(WEB, *p), encoding="utf-8") as fh:
        return fh.read()


def hub(i):
    return json.loads(read("nq", "hubs", i + ".json"))


def page(i):
    return read("renaissance", "hubs", f"s_{i}.js") + read("renaissance", "hubs", f"{i}.html")


def main() -> int:
    d = hub("tradesky")
    r = [t[5] for t in d["t"]]
    won, even = sum(x >= .1 for x in r), sum(abs(x) < .1 for x in r)
    check("tradesky: an exit at the entry price is not a win", (d["won"], d["even"]) == (won, even), (d["won"], d["even"], won, even))
    check("tradesky: the sentence says both", f"{round(100 * won / len(r))} of 100 won, {round(100 * even / len(r))} came out even" in d["one"], d["one"])
    run = best = 0
    for x in r:
        run = 0 if x >= .1 else run + 1
        best = max(best, run)
    check("tradesky: longest wait for a win", d["dry_run"] == best, (d["dry_run"], best))
    check("tradesky: which rule wins least often is read, not typed", "wins least often and made the most.'" not in page("tradesky").replace("d.rules[lo] + ' wins least often and made the most.'", ""))
    s = hub("skyline")
    check("skyline: a price in the middle of a day is not called a close", "'last close · '" not in page("skyline") and s["asof_t"] > 0)
    check("skyline: no '42% did not beat 36%'", "did not beat" not in s["headline"], s["headline"])
    w = hub("web")
    by = {m["k"]: m for m in w["markets"]}
    top = max((m for m in w["markets"] if m["g"] != "stocks" and m["k"] != "vix"), key=lambda m: abs(m["r"]))
    check("web: the headline is the tightest thread outside stocks", w["tight"] == top["k"] and f"{abs(by[w['tight']]['nq_pts']):,} points" in w["headline"], w["headline"])
    check("web: the phone shows the day the ties end", "to ' + H.md(w.asof)" in page("web"))
    q = page("shortside")
    check("shortside: off-exchange trading, not all trading; not 'the 15 biggest'", "15 biggest" not in q and "off-exchange" in open(os.path.join(WEB, "renaissance", "hubs", "shortside.html"), encoding="utf-8").read())
    x = hub("shortside")
    last = [v[-1] for t, v in x["r"].items() if t != "QQQ" and v[-1] is not None]
    check("shortside: the big number is the plain average of the names", abs(sum(last) / len(last) - x["big"][-1]) <= .51, (sum(last) / len(last), x["big"][-1]))
    t = hub("titans")
    tot = [round(sum((c["q"][-1] or [0] * 4)[k] or 0 for c in t["cos"]), 1) for k in range(3)]
    check("titans: the totals are the sum of the companies", all(abs(a - b) < .11 for a, b in zip(tot, t["tot"][-1])), (tot, t["tot"][-1]))
    k = hub("worldclock")
    et = zoneinfo.ZoneInfo("America/New_York")
    days = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data", "NQ_5m.csv"))):
        u = dt.datetime.fromtimestamp(int(r["time"]), et)
        days.setdefault((u + dt.timedelta(hours=6)).date(), {})[(u.hour, u.minute)] = float(r["high"]) - float(r["low"])
    near = [b[9, 30] for d, b in sorted(days.items()) if d.weekday() < 5 and len(b) >= .95 * 276 and str(d) <= k["to"]][-k["pts_n"]:]
    check("worldclock: the usual 9:30 move is the middle one of the last 60 days, not a model", abs(k["pts"][186] - statistics.median(near)) < .1, (k["pts"][186], statistics.median(near)))
    check("worldclock: the page shows those points", "D.pts[s]" in page("worldclock") and "unit_pts" not in page("worldclock"))
    check("oddsboard: a tapped question shows the day on the slider", "const n = cur[b], h" in page("oddsboard"))
    check("river: a day recorded in part says so", "in the part of the day that was recorded" in page("river"))
    check("storm: the end of the slider is the close on the card", "r.last.toFixed(1) : Math.round(V[i])" in page("storm"))
    check("vol: the small word next to VXN is the one the sentence uses", "(lvl ? ' · ' + lvl : bandX" in page("vol"))
    print(f"{sum(RES)} of {len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
