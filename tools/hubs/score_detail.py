"""Per-hub score detail for one finished day (hubs nightly 2026-12-10; redone on night-shipfix after the run's push was refused):
hits, tries, an error score and its naive baseline.

    python -X utf8 tools/hubs/score_detail.py --day 2026-12-09 [--out f.json]   one day's detail (print, or write f.json)

Adds what today_grade.json does not carry, so scores.json shows real accuracy against a baseline per hub (nightly.py stores it
as each row's "detail"):
  dayplan      hits/tries over every graded yes/no piece; brier vs brier_base (the base-rate guess)
  liquidity    level-touch brier of the model vs brier_dist_only (distance-only baseline); draw hit
  intermarket  range inside its 80% band; abs error vs the 20-day-average error (baseline)
  news         p80 bands held; baseline = 0.8 expected hits per band
  edge         range 0.6-1.4x of ATR; error = |ratio-1|; bias direction when the bias is not 0
  twins        trades called better/worse right vs naive_right
  orderflow    pattern + next-session calls right vs base_hits (expected hits of the same-hour drift)
Read-only. A grader that fails gives {"error": ...}. Never raises.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)


def _mean(xs):
    xs = [float(x) for x in xs if isinstance(x, (int, float))]
    return round(sum(xs) / len(xs), 4) if xs else None


def dayplan(day):
    import grade_dayplan as G
    g = G.grade(day)
    yn = [p for p in (g.get("pieces") or {}).values() if isinstance(p, dict) and "brier" in p]
    return {"hits": sum(1 for p in yn if p.get("hit")), "tries": len(yn),
            "brier": _mean(p["brier"] for p in yn), "base": _mean(p.get("brier_base") for p in yn), "metric": "brier"}


def liquidity(day):
    import grade_liquidity as G
    g = G.grade(day)
    d = g.get("draw") or {}
    hit = None if d.get("reached") is None or d.get("p") is None else int(bool(d["reached"]) == (d["p"] >= 0.5))
    return {"hits": hit or 0, "tries": 0 if hit is None else 1, "brier": g.get("brier"), "base": g.get("brier_dist_only"),
            "metric": "brier"}


def intermarket(day):
    import grade_intermarket as G
    g = G.grade(day)
    ok = g.get("range_in_band")
    return {"hits": int(bool(ok)), "tries": 0 if ok is None else 1, "err": g.get("range_err"), "base": g.get("avg20_err"),
            "metric": "abs range error (pts) vs 20-day average"}


def news(day):
    import grade_news as G
    g = G.grade(day)
    t = int(g.get("tries") or 0)
    return {"hits": int(g.get("hits") or 0), "tries": t, "base_hits": round(0.8 * t, 2), "metric": "p80 band held"}


def edge(day):
    import grade_edge as G
    g = G.grade(day)
    r = g.get("range_ratio")
    hits = int(bool(g.get("range_inside"))) + int(bool(g.get("dir_hit")))
    tries = int(r is not None) + int(g.get("dir_hit") is not None)
    return {"hits": hits, "tries": tries, "err": None if r is None else round(abs(r - 1), 3), "metric": "|range/ATR - 1|"}


def twins(day):
    import grade_twins as G
    g = G.grade(day)
    return {"hits": int(g.get("right") or 0), "tries": int(g.get("graded") or 0), "base_hits": g.get("naive_right"),
            "metric": "better/worse call vs naive"}


def orderflow(day):
    import grade_orderflow as G
    g = G.grade(day)
    calls = (g.get("intraday") or []) + (g.get("next") or [])
    out = {"hits": sum(1 for c in calls if c.get("hit")), "tries": len(calls), "base_hits": g.get("base_hits"),
           "metric": "calls right vs same-hour drift"}
    if g.get("note") and not calls:
        out["note"] = str(g["note"])[:80]
    return out


FNS = {"dayplan": dayplan, "news": news, "liquidity": liquidity, "twins": twins, "intermarket": intermarket,
       "orderflow": orderflow, "edge": edge}


def detail(day: str) -> dict:
    out = {}
    for hid, fn in FNS.items():
        try:
            out[hid] = fn(day)
        except Exception as e:  # noqa: BLE001
            out[hid] = {"error": f"{e.__class__.__name__}: {str(e)[:80]}"}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", required=True)
    ap.add_argument("--out", default=None, help="write the JSON here instead of printing it")
    a = ap.parse_args(argv)
    s = json.dumps(detail(a.day), indent=1, default=str)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(s + "\n")
        print(f"{a.day}: score detail -> {a.out}")
    else:
        print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
