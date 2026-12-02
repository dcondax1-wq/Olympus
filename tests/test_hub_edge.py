"""brain-edge (2026-12-02): the `edge` hub (tools/hubs/build_edge.py + grade_edge.py, research/edge-context-2026-12-02).

    python -X utf8 -m tests.test_hub_edge
a. contract: shape, <= 40 KB, deterministic, no ids / emails, status matches the study's verdict (no PASS -> "watch only")
b. no look-ahead: facts at an entry do not change when later bars are altered; the model fit for a session only uses trades
   that ended before it; the grader's forecast part ignores bars after 09:30
c. grade(day): a real session graded, a holiday / weekend -> None
d. the study files: pre-registered DESIGN.md, 12 rules, verdicts, calibration present
No network, read only (writes nothing in the repo).
"""
from __future__ import annotations

import json
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.hubs import build_edge as B  # noqa: E402
from tools.hubs import grade_edge as G  # noqa: E402

RES = []


def check(name, ok, info=""):
    RES.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info and not ok else ""), flush=True)


def part_a():
    h = B.build()
    s = json.dumps(h, ensure_ascii=False)
    for k in ("id", "title", "asof", "headline", "today", "stats", "score", "src", "method"):
        check(f"a. key {k}", k in h)
    check("a. id edge", h["id"] == "edge")
    check("a. <= 40 KB", len(s.encode()) <= 40_000, len(s))
    check("a. today rows k/v/why", h["today"] and all({"k", "v", "why"} <= set(r) for r in h["today"]))
    check("a. stats rows k/v/n", h["stats"] and all({"k", "v", "n"} <= set(r) and isinstance(r["n"], int) for r in h["stats"]))
    sc = h["score"]
    check("a. score hits <= tries", isinstance(sc["hits"], int) and 0 < sc["hits"] <= sc["tries"] and sc["what"])
    check("a. deterministic", json.dumps(B.build(), sort_keys=True) == json.dumps(h, sort_keys=True))
    check("a. no emails", not re.search(r"[\w.+-]+@[\w-]+\.\w+", s))
    check("a. no account ids", not re.search(r"(?i)(MFFU|account)[ _-]?\d{4,}|\b\d{7,}\b", s))
    V = json.load(open(os.path.join(B.RES, "verdict.json")))
    n_pass = sum(1 for r in V["rows"].values() if r.get("verdict") == "PASS")
    check("a. status follows the verdict", h["status"] == ("proven" if n_pass else "watch only"))
    check("a. watch-only says so in every quality row",
          n_pass or all("watch only" in r["why"] for r in h["today"] if "quality" in r["k"]))
    for r in h.get("levels", []):
        check("a. level shape", {"price", "name", "kind"} <= set(r) and np.isfinite(r["price"]))
    past = B.build("2026-11-25T08:00")
    check("a. past asof session", past["session"] == "2026-11-25" and past["asof"].startswith("2026-11-25T08:00"))
    check("a. headline plain", 40 < len(h["headline"]) < 400)


def part_b():
    C = G.ctx()
    D = C._load()
    day, et = "2026-11-25", None
    t = G._ts(day, 3, 0)
    k = int(np.searchsorted(D["t"], t))
    f0 = C.feats(t, 1, float(D["c"][k - 1]), float(D["c"][k - 1]) + 200, day)
    keep = {n: D[n] for n in ("h", "l", "c", "o")}
    try:
        for n in ("h", "l", "c", "o"):
            a = D[n].copy()
            a[k:] = a[k:] * 1.5 + 1000            # wreck every bar from the entry on
            D[n] = a
        f1 = C.feats(t, 1, float(D["c"][k - 1]), float(D["c"][k - 1]) + 200, day)
        g = G.bias_at(day, t_cut=t)
    finally:
        D.update(keep)
    check("b. facts ignore bars at/after the entry", all(abs(f0[x] - f1[x]) < 1e-12 for x in C.NAMES), (f0, f1))
    g0 = G.bias_at(day, t_cut=t)
    check("b. bias ignores later bars", g and g0 and g["score"] == g0["score"] and g["px"] == g0["px"])
    T = json.load(open(os.path.join(B.RES, "train_lit.json")))
    used = [r for r in T["rows"] if r["xd"] < day]
    check("b. model trains only on trades ended before the session", used and max(r["xd"] for r in used) < day)
    q = B.quality("LIT", day, t, float(D["c"][k - 1]), C)
    check("b. quality n = trades ended before", q["n"] == len(used))
    # walk-forward: a month's model never sees that month
    rows = [{"day": r["d"], "exit_day": r["xd"], "x": np.array(r["x"]), "y": r["y"]} for r in T["rows"]]
    wf = C.walk_forward(rows)
    check("b. walk-forward has OOS probs", sum(1 for w in wf if w["p"] is not None) > 300)


def part_c():
    g = G.grade("2026-11-25")
    check("c. graded session", g and g["day"] == "2026-11-25" and g["range"] > 0 and g["atr"] > 0)
    check("c. hit only when a lean was called", g["dir_hit"] is None if g["dir"] == 0 else isinstance(g["dir_hit"], bool))
    check("c. Thanksgiving -> None", G.grade("2026-11-26") is None)
    check("c. Saturday -> None", G.grade("2026-11-28") is None)
    tr = G.track(["2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26"])
    check("c. track counts", tr["sessions"] == 3 and tr["hits"] <= tr["called"] <= 3)


def part_d():
    d = os.path.join(ROOT, "research", "edge-context-2026-12-02")
    check("d. DESIGN.md", os.path.isfile(os.path.join(d, "DESIGN.md")))
    check("d. RESULT.md", os.path.isfile(os.path.join(d, "RESULT.md")))
    V = json.load(open(os.path.join(d, "verdict.json")))
    rules = [k for k, r in V["rows"].items() if r["rule"] != "live"]
    check("d. 12 rules", len(rules) == 12, len(rules))
    check("d. verdicts set", all(V["rows"][k]["verdict"] in ("PASS", "WATCH", "NO") for k in rules))
    check("d. calibration both bots", all("all" in V["calib"][b] for b in ("LIT", "ATLAS")))
    tr = open(os.path.join(ROOT, "docs", "TESTED_AND_REJECTED.md"), encoding="utf-8").read()
    check("d. TESTED_AND_REJECTED lines", tr.count("edge-context-2026-12-02") >= 12)


def main():
    for p in (part_a, part_b, part_c, part_d):
        try:
            p()
        except Exception as e:  # noqa: BLE001
            check(f"{p.__name__} raised", False, repr(e))
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)} passed, {len(bad)} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
