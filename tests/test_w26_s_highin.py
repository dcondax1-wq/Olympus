"""s-highin (wave 12-26). python -X utf8 -m tests.test_w26_s_highin   (about 10 s, no network)"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "research", "wave26", "s-highin")
sys.path.insert(0, D)
import highin as H  # noqa: E402

BAD = []


def ok(name, cond, got=""):
    print(("ok   " if cond else "FAIL ") + name, "" if cond else got)
    if not cond:
        BAD.append(name)


def main():
    M = H.load("NQ")
    F = H.facts(M, "REG")
    n = len(F["days"])
    # the plain definition, bar by bar, on 40 days
    bad = 0
    for d in range(5, n, n // 40):
        h, l = M["H"][d, 186:], M["L"][d, 186:]
        for b in range(0, 77, 7):
            bad += bool(F["in"][0, d, b]) != (max(h[b + 1:]) <= max(h[:b + 1]))
            bad += bool(F["in"][1, d, b]) != (min(l[b + 1:]) >= min(l[:b + 1]))
    ok("high in / low in = the plain definition", bad == 0, bad)
    # nothing after the bar may change a fact known at it
    X = {k: v.copy() for k, v in M.items()}
    d, b = n - 1, 20
    for k in "OHLC":
        X[k][d, 186 + b + 1:] += 500
    G = H.facts(X, "REG")
    ok("no look-ahead: later bars do not change room, pace or lean", all(np.array_equal(F[k][..., d, :b + 1], G[k][..., d, :b + 1]) for k in ("room", "pace", "lean")))
    ok("both extremes are in at the last bar", F["in"][:, :, -1].all())
    ok("clock labels", H.clock(186 + 5) == "10:00" and H.clock(263) == "16:00" and H.clock(0) == "18:05")
    y, dist = H.coin(M, "REG", np.random.default_rng(1))
    ok("coin-flip days: both sides alike", abs(y[0].mean() - y[1].mean()) < .03 and (dist >= -1e-9).all())
    f, e, h = (json.load(open(os.path.join(D, x))) for x in ("facts.json", "exits.json", "habit.json"))
    ok("odds hold on unseen months (within 6 points)", all(abs(c["said"] - c["was"]) < .06 for s in f.values() for c in s["calibration_M2_2025_on"]))
    ok("9 exits reported, none claimed", len(e) == 10 and not any(v.get("pass") for v in e.values()))
    ok("today's exits unchanged by the new hook", [p["net"] for p in e["TODAY"]["periods"]] == [19000, 21326, 4884, 5000])
    ok("no market habit claimed", h["habits"] == 0)
    p = os.path.join(ROOT, "tools", "web_public", "nq", "highin.json")
    t = json.load(open(p))
    ok("chart file: small, 12 clock rows, odds match the facts", os.path.getsize(p) < 20000 and len(t["clock"]) == 12
       and t["clock"]["12:00"]["odds"] == [c and c["p"] for c in f["REG"]["table"]["12:00"]["cells"]])
    print("FAILED: " + ", ".join(BAD) if BAD else "all good")
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
