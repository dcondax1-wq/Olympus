"""HUB `orderflow` (team "Market Brain", 2026-12-02): tools/hubs/of_brain.py + build_orderflow.py + grade_orderflow.py.

  a. units: value area, stacked imbalances, Holm, verdict, the next-session grader rules (no data needed)
  b. the committed hub JSON: contract shape, <= 40 KB, no account ids / emails / names
  c. real order-flow days (skipped when data/pc_days is empty: `python tools/of_backfill.py --restore-only`):
     build() deterministic + contract, no look-ahead (calls up to a cut day are identical with and without the later days),
     grade() returns hits / tries consistent with the hub score
    python -X utf8 -m tests.test_hub_orderflow
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import of_brain as B  # noqa: E402
import grade_orderflow as G  # noqa: E402
import build_orderflow as H  # noqa: E402

FAILS = []
PASSES = [0]


def check(ok, what):
    if ok:
        PASSES[0] += 1
    else:
        FAILS.append(what)
        print("FAIL", what)


def contract(h: dict, where: str):
    for k in ("id", "title", "asof", "headline", "today", "stats", "score", "src", "method"):
        check(k in h, "%s: key %s" % (where, k))
    check(h.get("id") == "orderflow", where + ": id")
    check(h.get("src") == "tools/hubs/build_orderflow.py", where + ": src")
    for t in h.get("today", []):
        check(set(t) >= {"k", "v", "why"} and all(isinstance(t[x], str) for x in ("k", "v", "why")), where + ": today row " + str(t)[:60])
    for s in h.get("stats", []):
        check(set(s) >= {"k", "v", "n"} and isinstance(s["n"], int), where + ": stats row " + str(s)[:60])
    sc = h.get("score", {})
    check(isinstance(sc.get("hits"), int) and isinstance(sc.get("tries"), int) and 0 <= sc["hits"] <= max(sc["tries"], 0) and sc.get("what"),
          where + ": score")
    for lv in h.get("levels", []):
        check(isinstance(lv.get("price"), (int, float)) and lv.get("name") and lv.get("kind"), where + ": level " + str(lv)[:60])
    raw = json.dumps(h, ensure_ascii=False)
    check(len(raw.encode("utf-8")) <= 40_000, where + ": <= 40 KB (%d)" % len(raw))
    check(not re.search(r"[\w.+-]+@[\w-]+\.\w+", raw), where + ": no email")
    check(not re.search(r"\b(MFFU|LIT|APEX|TPT|FTDY)[A-Z]*-?\d{4,}\b|\b\d{7,}\b", raw), where + ": no account-like id")
    check("_study" not in h, where + ": no internal keys")


def part_a():
    # value area: POC is the max, 70 % covered, VAL <= POC <= VAH
    prof = pd.Series([1, 2, 10, 30, 12, 3, 1], index=[100 + i * .25 for i in range(7)], dtype=float)
    poc, vah, val = B.value_area(prof)
    check(poc == 100.75 and val <= poc <= vah, "value area poc")
    inside = prof[(prof.index >= val) & (prof.index <= vah)].sum()
    check(inside >= .7 * prof.sum(), "value area covers 70%")
    # stacked imbalances: 3 levels of buy[k] >= 3 x sell[k-1]
    px = np.array([100, 100.25, 100.5, 100.75])
    a = np.array([0, 30, 30, 30.])
    s = np.array([5, 5, 5, 5.])
    check(B.stacks(px, a, s, np.zeros(4)) == (True, False), "buy stack found")
    check(B.stacks(px, np.array([5, 5, 5, 5.]), np.array([30, 30, 30, 0.]), np.zeros(4)) == (False, True), "sell stack found")
    check(B.stacks(px, np.array([1, 2, 1, 2.]), np.array([2, 1, 2, 1.]), np.zeros(4)) == (False, False), "no stack in balance")
    # Holm is monotone, never below the raw p
    hp = B.holm({"a": .01, "b": .04, "c": .03})
    check(hp["a"] == .03 and hp["c"] >= .03 and hp["b"] >= hp["c"], "holm %s" % hp)
    # verdicts
    st = {"n": 50, "edge": 5.0, "edge_ci": [1.0, 9.0]}
    check(B.verdict(st, {"n": 20, "edge": 3}, {"n": 30, "edge": 6}, .05) == "PREDICTS", "verdict predicts")
    check(B.verdict(st, {"n": 20, "edge": -3}, {"n": 30, "edge": 6}, .05) == "NO", "verdict halves disagree")
    check(B.verdict({"n": 10, "edge": 5, "edge_ci": [1, 9]}, {}, {}, .01) == "TOO FEW", "verdict too few")
    check(B.verdict({"n": 50, "edge": 5, "edge_ci": [-1, 9]}, {"n": 20, "edge": 3}, {"n": 30, "edge": 6}, .5) == "HINT", "verdict hint")
    # next-session rules
    prev = {"hi": 100.0, "lo": 90.0, "poc": 95.0, "delta": 500.0, "poor_high": True, "poor_low": False, "close": 99, "open": 92}
    calls = G.next_reads(prev)
    check([c["id"] for c in calls] == ["N1", "N2", "N3"], "next reads %s" % [c["id"] for c in calls])
    nxt = {"hi": 100.25, "lo": 96.0, "open": 99.0, "close": 98.0}
    got = [G.score_next(c, nxt) for c in calls]
    check(got == [True, False, False], "next scored %s" % got)
    check(G.score_next(calls[0], {"hi": 100.0, "lo": 96, "open": 0, "close": 0}) is False, "touching the high is not trading through")


def part_b():
    p = H.OUT
    if not os.path.exists(p):
        check(False, "committed hub exists: " + p)
        return
    contract(json.load(open(p, encoding="utf-8")), "committed")


def part_c():
    D = B.load()
    if D["bars"].empty:
        print("SKIP part c: no order-flow days (python tools/of_backfill.py --restore-only)")
        return
    h1 = H.public(H.build())
    h2 = H.public(H.build())
    contract(h1, "built")
    check(json.dumps(h1, sort_keys=True) == json.dumps(h2, sort_keys=True), "build deterministic")
    check(len(h1["stats"]) >= 9 and len(h1["today"]) >= 5, "build has the 9 patterns + a session read")
    # no look-ahead: the calls on days <= cut are the same whether or not later days exist
    calls, F, _ = B.detect(D)
    days = B.signal_days(F)
    cut = days[len(days) // 2]
    Dc = B.load(upto=cut)
    cc, _, _ = B.detect(Dc)
    a = calls[calls.day <= cut][["day", "mod", "pat", "d", "px"]].reset_index(drop=True)
    b = cc[["day", "mod", "pat", "d", "px"]].reset_index(drop=True)
    check(a.equals(b), "no look-ahead: %d vs %d calls up to %s" % (len(a), len(b), cut))
    # every called day's features use only the past: thresholds come from prior days
    check(B.thresholds(F, days[:B.WARMUP]) is not None, "warm-up seeds thresholds")
    # grade = the hub score
    tot = 0
    hits = 0
    for d in days[B.WARMUP:]:
        g = G.grade(d, D, {"calls": calls, "F": F})
        check(g["hits"] <= g["tries"], "grade %s hits <= tries" % d)
        tot += g["tries"]
        hits += g["hits"]
    check(tot == h1["score"]["tries"] and hits == h1["score"]["hits"], "grade sums = hub score (%d/%d vs %s/%s)" % (hits, tot, h1["score"]["hits"], h1["score"]["tries"]))
    g = G.grade(days[-1])          # standalone path (detect up to the day)
    check(g["tries"] > 0 and all("hit" in x for x in g["intraday"]), "standalone grade of the newest day")
    # an old cut-off builds too (replay)
    ho = H.public(H.build(asof=days[B.WARMUP + 6]))
    contract(ho, "asof replay")


def main() -> int:
    part_a()
    part_b()
    if "--quick" not in sys.argv:
        part_c()
    print("test_hub_orderflow: %d passed, %d failed" % (PASSES[0], len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
