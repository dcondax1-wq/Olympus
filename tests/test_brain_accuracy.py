"""MARKET BRAIN ACCURACY (tools/brain_accuracy.py, night-prometheus round 3 2026-12-10). Offline, ~1 s (no grading).
  a. the math: Wilson 95% interval by hand, hits vs chance (expected, z), the verdict words and their small-n guard
  b. one day's calls = exactly what the phone counts (grade_all.combine on the same grader output), each with its chance line
     (yes/no and middle half 50%, 80% bands 80%); the direction lean and edge-less pieces are kept apart, never counted
  c. the per-day cache: graded once, re-read after; a scoring fix needs no re-grade (raw grader output is cached)
  d. each hub's own walk-forward record read from small hub files (n, hit rate, interval, naive guess)
  e. the lane JSON (night brief envelope): keys, lane brainacc, card / table / finding shape, files exist, < 200 KB, honest small n
    python -X utf8 -m tests.test_brain_accuracy
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import brain_accuracy as BA  # noqa: E402

RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:700]}"))


def parts_fixture(day_shift=0):
    """Grader outputs in the hubs' real shapes (grade_dayplan / grade_liquidity / grade_intermarket / grade_news)."""
    return {
        "dayplan": {"pieces": {
            "L_lon_asiah": {"name": "London takes the Asia high", "edge": True, "p": 0.6, "base": 0.45, "y": 1, "hit": True},
            "L_lon_asial": {"name": "London takes the Asia low", "edge": True, "p": 0.24, "base": 0.55, "y": 1, "hit": False},
            "N_rth_range": {"name": "NY RTH range", "edge": True, "q": [424.0, 520.0, 695.0], "y": 498.0, "hit": True},
            "N_trend": {"name": "Trend day", "edge": False, "p": 0.3, "base": 0.29, "y": 0, "hit": True},
            "L_lon_range": {"name": "London 02-08 range", "edge": False, "q": [100.0, 150.0, 200.0], "y": 300.0, "hit": False},
            "N_hod_time": {"name": "Time of the RTH high", "edge": False, "p": [0.2, 0.8], "y": "09:30"},
            "N_pdh": {"name": "PDH taken in RTH", "edge": True, "skip": "no outcome"}}},
        "liquidity": {"draw": {"name": "equal lows (stops)", "price": 27039.75, "p": 0.32, "reached": True}, "touched": 33, "levels": 52,
                      "expected_touched": 22.7},
        "intermarket": {"range_band": [413.0, 1051.0], "range_fc": 665.0, "range_actual": 781.0, "range_in_band": True, "pup": 0.56,
                        "up": False, "dir_hit": False},
        "news": {"events": [{"time": "08:30", "name": "Jobless claims", "h15": {"p80": 99, "real": 50, "in80": True},
                             "h60": {"p80": 144, "real": 154, "in80": False}}]},
    }


def main():
    t0 = time.time()
    tmp = tempfile.mkdtemp(prefix="brainacc_test_")
    try:
        _math()
        _day()
        _cache(tmp)
        _record(tmp)
        _site(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = sum(RES)
    print(f"\n{ok}/{len(RES)} passed in {time.time() - t0:.1f}s")
    return 0 if ok == len(RES) else 1


# ------------------------------------------------------------------------------------------------ a
def _math():
    lo, hi = BA.wilson(8, 10)
    check("a. Wilson 95% for 8 of 10 = 49.0%-94.3% (by hand: centre 0.7167, half-width 0.2266)", abs(lo - 0.4902) < 5e-4 and abs(hi - 0.9433) < 5e-4, (lo, hi))
    check("a. Wilson edge cases: 0 of 0 = 0-100%, 0 of 10 starts at 0, 10 of 10 ends at 100%",
          BA.wilson(0, 0) == (0.0, 1.0) and BA.wilson(0, 10)[0] == 0.0 and abs(BA.wilson(10, 10)[1] - 1.0) < 1e-12)
    lo, hi = BA.wilson(52, 100)
    check("a. 52 of 100 straddles a coin flip (interval holds 50%)", lo < 0.5 < hi, (lo, hi))
    s = BA.vs_chance([{"hit": i < 5, "p0": 0.5} for i in range(10)])
    check("a. 5 of 10 coin-flip calls: expected 5, z 0", s["right"] == 5 and s["expected"] == 5 and abs(s["z"]) < 1e-12 and s["chance"] == 0.5, s)
    mix = [{"hit": True, "p0": 0.8}] * 8 + [{"hit": False, "p0": 0.8}] * 2 + [{"hit": True, "p0": 0.5}] * 3 + [{"hit": False, "p0": 0.5}] * 7
    s = BA.vs_chance(mix)
    var = 10 * 0.8 * 0.2 + 10 * 0.25
    check("a. mixed chance lines add up: 10 bands (80%) + 10 yes/no (50%) -> expected 13, z = (11 - 13) / sqrt(4.1)",
          abs(s["expected"] - 13) < 1e-9 and abs(s["z"] - (11 - 13) / var ** 0.5) < 1e-9 and abs(s["chance"] - 0.65) < 1e-9, s)
    big = BA.vs_chance([{"hit": i < 70, "p0": 0.5} for i in range(100)])
    check("a. verdicts: 70 of 100 coin-flip calls = better than chance; 30 of 100 = worse; 26 calls = too few to judge",
          BA.verdict_word(big) == "better than chance"
          and BA.verdict_word(BA.vs_chance([{"hit": i < 30, "p0": 0.5} for i in range(100)])) == "worse than chance"
          and BA.verdict_word(BA.vs_chance([{"hit": True, "p0": 0.5}] * 26)).startswith("too few"))
    check("a. no calls: rate None, verdict 'no calls'", BA.vs_chance([])["rate"] is None and BA.verdict_word(BA.vs_chance([])) == "no calls")


# ------------------------------------------------------------------------------------------------ b
def _day():
    import grade_all as GA
    P = parts_fixture()
    calls = BA.calls_of_day("2026-12-03", P, None)
    counted = [c for c in calls if c["counted"]]
    phone = GA.combine("2026-12-03", P, now=0)
    check("b. the counted calls are exactly the phone's (grade_all.combine on the same grader output): same count, same hits",
          len(counted) == phone["calls"] and sum(c["hit"] for c in counted) == phone["right"], (len(counted), phone["calls"], phone["right"]))
    kinds = {(c["hub"], c["kind"], c["p0"]) for c in counted}
    check("b. chance lines: day-plan yes/no 50%, middle-half range 50%, liquidity draw 50%, 80% bands 80%",
          kinds == {("dayplan", "yesno", 0.5), ("dayplan", "half", 0.5), ("liquidity", "yesno", 0.5), ("intermarket", "band80", 0.8),
                    ("news", "band80", 0.8)}, kinds)
    d = [c for c in calls if c.get("direction")]
    check("b. the other-markets direction lean is kept (scored as a coin flip) but never counted",
          len(d) == 1 and not d[0]["counted"] and d[0]["hit"] is False and d[0]["p0"] == 0.5, d)
    ne = sorted(c["name"] for c in calls if not c["counted"] and not c.get("direction"))
    check("b. day-plan pieces without edge are 'shown, not counted'; skipped pieces and time buckets are left out",
          ne == ["London 02-08 range", "Trend day"], ne)
    u = [c for c in counted if "usual_hit" in c]
    check("b. day-plan yes/no calls carry the always-the-usual-answer guess (base rate >= 50% -> yes)",
          [(c["name"], c["usual_hit"]) for c in u] == [("London takes the Asia high", False), ("London takes the Asia low", True)], u)
    calls2 = BA.calls_of_day("2026-12-03", P, {"L_lon_asiah": True})
    check("b. an edge map (score.json) narrows the counted day-plan pieces", sum(c["counted"] for c in calls2 if c["hub"] == "dayplan") == 1)
    check("b. a hub with no output adds no call", BA.calls_of_day("2026-12-03", {"news": {"events": []}}, None) == [])


# ------------------------------------------------------------------------------------------------ c
def _cache(tmp):
    cache = os.path.join(tmp, "cache")
    ran = []

    def fake(day):
        ran.append(day)
        return {"v": BA.GRADER_VERSION, "day": day, "parts": parts_fixture(), "phone": {"right": 6, "calls": 7}, "errors": {}}
    docs = BA.grade_days(["2026-12-02", "2026-12-03"], cache, workers=1, log=lambda *a: None, grade=fake)
    docs2 = BA.grade_days(["2026-12-02", "2026-12-03"], cache, workers=1, log=lambda *a: None, grade=fake)
    check("c. each day graded once, then read from the cache", ran == ["2026-12-02", "2026-12-03"] and len(docs2) == 2, ran)
    check("c. calls are derived from the cached raw grader output (a scoring fix needs no re-grade)",
          docs2[0]["calls"] and docs2[0]["calls"] == docs[0]["calls"] and "parts" in json.load(open(os.path.join(cache, "2026-12-02.json"))))
    with open(os.path.join(cache, "2026-12-02.json"), "w") as fh:
        json.dump({"v": -1, "day": "2026-12-02"}, fh)
    BA.grade_days(["2026-12-02"], cache, workers=1, log=lambda *a: None, grade=fake)
    check("c. a cache entry from another grader version is re-graded", ran[-1] == "2026-12-02" and len(ran) == 3, ran)


# ------------------------------------------------------------------------------------------------ d
def _record(tmp):
    sc = os.path.join(tmp, "score.json")
    json.dump({"A": {"kind": "bin", "edge": True, "spans": {"2026 Jul-Nov": {"n": 100, "hit": 0.7, "hit_base": 0.6}}},
               "B": {"kind": "bin", "edge": False, "spans": {"2026 Jul-Nov": {"n": 100, "hit": 0.2, "hit_base": 0.6}}},
               "C": {"kind": "range", "edge": True, "spans": {"2026 Jul-Nov": {"n": 50, "cover": 0.4}}}}, open(sc, "w"))
    files = {}
    for h, doc in (("liquidity", {"draw_score": {"all": {"hits": 9, "tries": 9}, "2026 Jul-Nov": {"hits": 72, "tries": 111, "said": 0.626,
                                                                                                    "base_hits": 74, "base_tries": 111}}}),
                   ("intermarket", {"score": {"by_span": {"2026 Jul-Nov": {"n": 111, "range_cov80": 0.829, "dir_hit": 0.55, "dir_base_hit": 0.477}}}}),
                   ("news", {"score": {"by_h": {"60": {"n": 482, "in80": 384, "naive_n": 346, "naive80": 165}}}})):
        files[h] = os.path.join(tmp, h + ".json")
        json.dump(doc, open(files[h], "w"))
    rows = BA.record_rows(files, sc)
    got = {(r["hub"], r["what"][:12]): (r["right"], r["n"]) for r in rows}
    check("d. walk-forward records: day plan only the pieces with edge (70 of 100, ranges 20 of 50), liquidity per span (not 'all'), "
          "other-markets band + direction, news per horizon",
          got == {("dayplan", "yes/no piece"): (70, 100), ("dayplan", "RTH range in"): (20, 50), ("liquidity", "named draw l"): (72, 111),
                  ("intermarket", "day range in"): (92, 111), ("intermarket", "direction le"): (61, 111), ("news", "80% move ban"): (384, 482)}, got)
    dp = [r for r in rows if r["hub"] == "dayplan" and r["what"].startswith("yes/no")][0]
    lo, hi = BA.wilson(70, 100)
    check("d. each row carries its Wilson interval and the naive guess", dp["lo"] == lo and dp["hi"] == hi and abs(dp["naive"] - 0.6) < 1e-9, dp)
    liq = [r for r in rows if r["hub"] == "liquidity"][0]
    check("d. the liquidity chance line is the model's own stated chance (calibration), the naive guess the nearest-level pick",
          liq["p0"] == 0.626 and abs(liq["naive"] - 74 / 111) < 1e-9, liq)
    check("d. missing hub files: no rows, no crash", BA.record_rows({h: os.path.join(tmp, "nope") for h in files}, os.path.join(tmp, "nope")) == [])


# ------------------------------------------------------------------------------------------------ e
KEYS = {"v", "lane", "title", "generated", "status", "headline", "verdict", "cards", "tables", "findings", "next", "files"}


def contract(doc, where):
    check(f"e. {where}: every envelope key, v 1, lane brainacc, status in done|partial|insufficient_data",
          KEYS <= set(doc) and doc["v"] == 1 and doc["lane"] == "brainacc" and doc["status"] in ("done", "partial", "insufficient_data"),
          sorted(KEYS - set(doc)))
    check(f"e. {where}: generated ISO UTC; cards label/value/note/level; table rows match columns; finding kinds valid",
          re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", doc["generated"]) is not None
          and all({"label", "value", "note", "level"} <= set(c) and c["level"] in ("ok", "warn", "bad", "info") for c in doc["cards"])
          and all(len(r) == len(t["columns"]) for t in doc["tables"] for r in t["rows"])
          and all(f["kind"] in ("evidence", "math", "hypothesis", "unverified") and f["text"] for f in doc["findings"]))
    check(f"e. {where}: listed files exist, < 200 KB, no e-mail or account number",
          all(os.path.exists(os.path.join(ROOT, p)) for p in doc["files"]) and len(json.dumps(doc).encode()) < 200_000
          and not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}|\.\.\.\s?\d{3,4}\b", json.dumps(doc)))


def _site(tmp):
    docs = []
    for i, day in enumerate(["2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03"]):
        docs.append(BA.with_calls({"v": BA.GRADER_VERSION, "day": day, "parts": parts_fixture(), "phone": {"right": 6, "calls": 7}, "errors": {}}, {}))
    S = BA.summarize(docs, live_from="2026-12-02")
    check("e. live = sessions from the go-live day, replay = before it", S["live"]["days"] == ["2026-12-02", "2026-12-03"]
          and S["replay"]["days"] == ["2026-11-30", "2026-12-01"])
    site = BA.site_json(S, [], {"days": [{"day": "2026-12-02"}], "right": 4, "calls": 13}, "2026-12-10T06:00:00Z")
    contract(site, "synthetic brainacc.json")
    live = site["cards"][0]
    check("e. a 2-session live record says 'too few to judge' and is info, never ok/bad",
          "too few" in live["note"].lower() and live["level"] == "info" and "TOO EARLY" in site["verdict"], live)
    check("e. the up-or-down card says the brain does not predict direction", any(c["label"] == "Up or down day" and c["value"] == "not predicted"
                                                                                  for c in site["cards"]))
    check("e. the published scores.json total is shown next to the re-grade", any("scores.json" in c["label"] for c in site["cards"]))
    md = BA.report_md(site, S, docs)
    check("e. the write-up has the per-session table (right, chance, the phone's own count)", "| 2026-12-03 | " in md and "Phone's own count" in md)
    committed = os.path.join(ROOT, "tools", "web_public", "aegis", "data", "brainacc.json")
    if os.path.exists(committed):
        doc = json.load(open(committed, encoding="utf-8"))
        contract(doc, "committed aegis/data/brainacc.json")
        check("e. committed: the live card names its session count and interval", "95% range" in doc["cards"][0]["note"] or "no finished" in doc["cards"][0]["note"])


if __name__ == "__main__":
    sys.exit(main())
