"""day-hygiene 2026-11-28: test-written result files never ship; POSEIDON's full-year check runs by itself at night.
    python -X utf8 -m tests.test_hygiene
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"), flush=True)


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)


def main():
    import results_guard as G
    with tempfile.TemporaryDirectory() as td:
        git(td, "init", "-q"); git(td, "config", "user.email", "t@t"); git(td, "config", "user.name", "t")
        for f in G.GUARDED:
            os.makedirs(os.path.join(td, os.path.dirname(f)), exist_ok=True)
            open(os.path.join(td, f), "w").write('{"ok": 1}')
        open(os.path.join(td, "x.py"), "w").write("a = 1\n")
        git(td, "add", "-A"); git(td, "commit", "-qm", "base"); git(td, "branch", "base")
        open(os.path.join(td, "x.py"), "w").write("a = 2\n")
        git(td, "commit", "-qam", "code only")
        check("a. a code-only range: no problem", G.problem("base", env={}, cwd=td) is None)
        open(os.path.join(td, G.GUARDED[0]), "w").write('{"tick_days": 0}')
        check("a. the battery results changed in the tree -> ship refuses, names the file",
              (G.problem("base", env={}, cwd=td) or "").find("battery_results.json") > 0)
        git(td, "commit", "-qam", "oops")
        p = G.problem("base", env={}, cwd=td)
        check("a. ... and committed in the range -> still refused", p and "battery_results.json" in p, p)
        check("a. LE_SHIP_RESULTS=1 lets a meant change through", G.problem("base", env={"LE_SHIP_RESULTS": "1"}, cwd=td) is None)
    src = open(os.path.join(ROOT, "tools", "ship.py"), encoding="utf-8").read()
    check("a. tools/ship.py runs the guard before it pushes", "results_guard.problem(" in src
          and src.index("results_guard.problem(") < src.index("ok = push(rem"))
    trk = os.path.join(ROOT, "research", "scalp", "blitz_rehearsal.json")
    before = open(trk, "rb").read() if os.path.exists(trk) else None
    import importlib
    T = importlib.import_module("tests.test_rehearsal_blitz")
    saved = sys.argv
    sys.argv = ["x"]
    try:
        T.summary([], [])
    finally:
        sys.argv = saved
    after = open(trk, "rb").read() if os.path.exists(trk) else None
    check("b. a rehearsal test run never rewrites the tracked research/scalp/blitz_rehearsal.json", before == after)
    import of_oos_night as O
    def books(n, mean, pf, h1=0.1, h2=0.1):
        return {"books": {"first": {"new": {"n": n, "mean_R": mean, "pf": pf}, "h1_2026": {"n": 10, "mean_R": h1}, "h2_2026": {"n": 10, "mean_R": h2}},
                          "onepos": {}}, "made": "x", "trading_days": 260, "first": "2025-11-01", "last": "2026-11-27"}
    check("c. verdict: < 20 new trades = weak", O.result_of(books(12, 0.5, 2.0))["verdict"] == "weak")
    check("c. verdict: pass needs mean > 0, PF >= 1.3, both 2026 halves >= 0", O.result_of(books(40, 0.3, 1.5))["verdict"] == "pass"
          and O.result_of(books(40, 0.3, 1.5, h1=-0.2))["verdict"] == "fail" and O.result_of(books(40, 0.3, 1.1))["verdict"] == "fail")
    r = O.result_of(books(40, 0.3, 1.5))
    check("c. result.json has the room's contract keys", set(("made", "days", "first", "last", "verdict", "line", "laneA", "books")) <= set(r)
          and set(r["laneA"]["halves"]) == {"h1_2026", "h2_2026", "dec_2025"} and set(r["books"]) == {"first", "one_at_a_time"}, r)
    import learn_night as LN
    class A: skip = ""; no_pull = False; wait = None; fetch = False; full = False
    steps = [s for s, _ in LN.plan(A())]
    check("d. learn_night runs the oos step right after the backfill", "oos" in steps and steps.index("oos") == steps.index("backfill") + 1
          and LN.plan(A())[steps.index("oos")][1] == [["tools/of_oos_night.py"]], steps)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
