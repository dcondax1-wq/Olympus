"""TWINS hub (brain-twins 2026-12-02): tools/hubs/twins.py (twins_for), build_twins.py, grade_twins.py.

  a. no future trades: every twin of a signal exited before the signal's entry; walk-forward calls never see later trades
  b. no future bars: a signal's features are identical when the bar file is cut at the signal's entry (later bars removed)
  c. hub contract: id / title / asof / headline / today / stats / score / src / method, <= 40 KB, no account-like ids,
     the honest verdict shown, score has hits <= tries
  d. twins_for never raises on junk; grade() returns right <= graded
Run: python -X utf8 -m tests.test_hub_twins
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.hubs import twins as TW  # noqa: E402
from tools.hubs import build_twins as BT  # noqa: E402
from tools.hubs import grade_twins as GT  # noqa: E402

RESULTS: list = []


def check(name, ok, info=""):
    RESULTS.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  -> {info}"))


def no_future_trades():
    mem = TW.memory()
    bad = 0
    picks = mem[::97] + mem[-5:]
    for t in picks:
        pool = TW.pool_for(t["bot"], t["entry_t"], mem)
        if len(pool) < TW.MIN_POOL:
            continue
        nb, _ = TW.neighbours(t["f"], pool)
        bad += sum(x["exit_t"] >= t["entry_t"] or x["bot"] != t["bot"] for x in nb)
    check("a. every twin is the same bot and exited before the signal", bad == 0, bad)
    # walk_forward == twins_for on the same trade (same pool, same answer)
    t = [x for x in mem if x["bot"] == "LIT"][-1]
    wf = [r for r in TW.walk_forward("LIT", mem=mem) if r["entry_t"] == t["entry_t"]][0]
    tw = TW.twins_for(t, mem=mem)
    check("a. walk-forward call == twins_for call", abs(wf["er"] - tw["summary"]["mean_r"]) < 1e-3, (wf["er"], tw))
    # a trade still open at entry (exit after) is never a twin: inject a fake perfect twin that exits later
    fake = dict(t, entry_t=t["entry_t"] - 600, exit_t=t["entry_t"] + 600, R=99.0, day=t["day"])
    tw2 = TW.twins_for(t, mem=mem + [fake])
    check("a. a trade that exits after the signal is ignored", tw2["summary"]["mean_r"] == tw["summary"]["mean_r"], tw2["summary"])


def no_future_bars():
    mem = TW.memory()
    picks = [[x for x in mem if x["bot"] == "LIT"][-1], [x for x in mem if x["bot"] == "ATLAS"][-1], mem[len(mem) // 2]]
    old_bars, old_cache = TW.BARS, dict(TW._CACHE)
    ok = True
    info = []
    try:
        for t in picks:
            full = TW.features(t)
            with open(old_bars, encoding="utf-8") as f, tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as g:
                g.write(f.readline())
                for line in f:
                    ts = line.split(",", 1)[0]
                    if ts.isdigit() and int(ts) + 300 <= t["entry_t"]:
                        g.write(line)
                path = g.name
            TW.BARS = path
            TW._CACHE.pop("bars", None)
            cut = TW.features(t)
            os.unlink(path)
            TW._CACHE.pop("bars", None)
            TW.BARS = old_bars
            if full != cut:
                ok = False
                info.append((t["day"], [(n, a, b) for n, a, b in zip(TW.FEATS, full, cut) if a != b]))
    finally:
        TW.BARS = old_bars
        TW._CACHE.clear()
        TW._CACHE.update(old_cache)
    check("b. features are the same with every bar after entry removed", ok, info)


def hub():
    rec = BT.build(asof="2026-12-02T12:00:00-05:00")
    need = ("id", "title", "asof", "headline", "today", "stats", "score", "src", "method")
    check("c. contract keys", all(k in rec for k in need) and rec["id"] == "twins", [k for k in need if k not in rec])
    check("c. today / stats rows", all({"k", "v", "why"} <= set(r) for r in rec["today"]) and all({"k", "v", "n"} <= set(r) for r in rec["stats"]))
    s = json.dumps(rec)
    check("c. <= 40 KB", len(s.encode()) <= 40_000, len(s))
    check("c. no account-like ids / emails", not re.search(r"(MFFU|[A-Z]{2,}\d{5,}|@[a-z]+\.)", s), re.findall(r"[A-Z]{2,}\d{5,}", s)[:3])
    check("c. score hits <= tries > 0", 0 < rec["score"]["tries"] and rec["score"]["hits"] <= rec["score"]["tries"], rec["score"])
    v = rec.get("verdict", {})
    check("c. headline matches the verdict", ("does NOT" in rec["headline"]) == all(x != "RANKS" for x in v.values()), (v, rec["headline"]))
    check("c. src is the build script", rec["src"] == "tools/hubs/build_twins.py")


def junk():
    outs = [TW.twins_for(x) for x in ({}, {"bot": "LIT"}, {"bot": "XYZ", "entry_t": 1}, {"bot": "LIT", "entry_t": "a", "dir": 1, "entry": 1, "stop": 1},
                                        {"bot": "ATLAS", "entry_t": 10 ** 10, "dir": 1, "entry": 20000, "stop": 19990})]
    check("d. twins_for never raises, says why", all(o.get("ok") is False and o.get("why") for o in outs), outs)
    g = GT.grade()
    check("d. grade(): right <= graded", g["graded"] >= 1 and g["right"] <= g["graded"], g)


def main() -> int:
    no_future_trades()
    no_future_bars()
    hub()
    junk()
    bad = RESULTS.count(False)
    print(f"\n{len(RESULTS) - bad}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
