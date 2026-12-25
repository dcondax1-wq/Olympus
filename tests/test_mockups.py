"""The bot's mock-ups on the chart (tools/mockups_build.py -> nq/mockups.json, nq/planner_core.js): about a minute, no browser, no network.

  1. the trades drawn are the engine's own (engine/second.run on the same bars), to the cent, costs in; the ones left out are the account's
     one-at-a-time / two-a-day rule
  2. no look-ahead: the files cut at a bar give the same steps as the whole files give up to that bar (Python, sampled bars of every session)
  3. the JS core draws the same as Python at EVERY bar and one second into every bar of every recorded session (tests/mockups_parity.cjs)
  4. the published file: small, no other bot, no account words, the record with costs
Run: python -X utf8 -m tests.test_mockups
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import mockups_build as B  # noqa: E402

PASS = FAIL = 0
TYP = {"sr": 50.0, "macd": 40.0, "ema": 30.0}
CUTS = 6                                          # bars per session (moments with a step on them first, then plain ones)


def check(name, ok, info=""):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(ok), FAIL + (not ok)
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f"  -> {str(info)[:900]}"), flush=True)


def upto(mock, T):
    M = [{**m, "steps": [z for z in m["steps"] if z["t"] <= T]} for m in mock]
    return [m for m in M if m["steps"]]


def cut_job(a):
    """Both files as they stood when the bar closed at T: the same steps as the whole files give up to T."""
    day, T, want = a
    d5, d1 = B.frames()
    got = B.run_days(d5[d5["time"] + 300 <= T].reset_index(drop=True), d1[d1["time"] + 60 <= T].reset_index(drop=True), [day], TYP)
    got = (got.get(day) or {"mock": []})["mock"]
    if got == want:
        return None
    q = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
    return day, T, "cut", (got[q:q + 1]), "whole", (want[q:q + 1])


def engine_trades(d5, d1):
    from engine import second
    R = second.run(d5, d1)["strategies"]
    return {k: [t for t in R[key].get("trades") or []] for k, key in B.KEYS}


def main():
    d5, d1 = B.frames()
    days = B.replay_days()
    py = B.run_days(d5, d1, days, TYP)
    check(f"every recorded session is there ({len(days)})", sorted(py) == days, set(days) - set(py))

    # 1 ---- the engine's own trades
    E, bad, n, left = engine_trades(d5, d1), [], 0, 0
    for kind, T in E.items():
        for t in (x for x in T if x["day"] in py):
            ms = [m for m in py[t["day"]]["mock"] if m["kind"] == kind and m["side"] == ("long" if t["dir"] > 0 else "short")]
            on = [(m, z) for m in ms for z in m["steps"] if z["c"] == "on" and z["e"] == B.r2(t["entry"]) and z["st"] == B.r2(t["stop"])]
            if not on:
                if any(m["steps"][-1]["c"] in ("no.busy", "no.two") for m in ms):
                    left += 1
                else:
                    bad.append(("missing", kind, t["day"], t["entry"]))
                continue
            m, z = on[0]
            last = m["steps"][-1]
            n += 1
            if t["exit"] is not None and (last.get("x") != B.r2(t["exit"]) or abs(last["usd"] - t["usd"] / t["qty"]) > 0.011 or abs(z["tg"] - t["target"]) > 0.011):
                bad.append(("numbers", kind, t["day"], last, z, t["exit"], t["usd"] / t["qty"], t["target"]))
    drawn = sum(any(z["c"] == "on" for z in m["steps"]) for x in py.values() for m in x["mock"])
    check(f"the drawn trades are the engine's, costs in ({n} taken, {left} left out by the account's own limits)", n > 0 and not bad and drawn == n, bad[:3] or (drawn, n))
    over = []
    for day, x in py.items():
        P = sorted((next(z["t"] for z in m["steps"] if z["s"] == "on"), m["steps"][-1]["t"]) for m in x["mock"] if any(z["s"] == "on" for z in m["steps"]))
        if len(P) > B.POOL_MAX or any(b[0] - 1 < a[1] for a, b in zip(P, P[1:])):
            over.append(day)
    from engine import account_b
    check("at most two a day, never two at once, as the account does", not over and B.POOL_MAX == account_b.MAX_PER_DAY, over)

    # 2 + 3 ---- cut at a bar; the phone's core (four parts at once)
    jobs = []
    for q, day in enumerate(days):
        ts = sorted({(z["t"] - 1) // 300 * 300 + 300 if z["t"] % 300 != 1 else z["t"] - 1 for m in py[day]["mock"] for z in m["steps"]})
        t0 = int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(3), B.NY).timestamp())
        pick = [ts[(q + i * len(ts) // (CUTS - 1)) % len(ts)] for i in range(CUTS - 1)] if ts else []
        pick.append(t0 + 300 * ((q * 37) % 150))
        jobs += [(day, T, upto(py[day]["mock"], T)) for T in sorted(set(pick)) if T <= int(d5["time"].max()) + 300]
    with ProcessPoolExecutor(max_workers=min(3, os.cpu_count() or 1)) as ex:
        res = [r for r in ex.map(cut_job, jobs, chunksize=4) if r]
    check(f"no look-ahead: {len(jobs)} cuts of the files give the same plans", not res, res[:1])

    if not shutil.which("node"):
        check("node is here for the JS parity", False, "node not found")
    else:
        out = {}
        for day in days:
            t0 = int(dt.datetime.combine(dt.date.fromisoformat(day) - dt.timedelta(days=1), dt.time(18), B.NY).timestamp())
            ctx = B.context(d5, day, t0)
            ctx["tail"] = B.small_tail(ctx["tail"])
            five, one = (d[(d["time"] >= t0) & (d["time"] < t0 + 82800)].iloc[:, :5].values.tolist() for d in (d5, d1))
            out[day] = {"ctx": ctx, "bars": five, "ones": one, "py": py[day]}
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "par.json")
            with open(f, "w", encoding="utf-8") as fh:
                json.dump({"typ": TYP, "days": out, "sizes": [[r / 4, g / 4, B.ref_qty(r / 4, g / 4)] for r in range(24, 321, 7) for g in (int(r * 1.5), r * 2, r * 5, r * 8)]}, fh)
            run = lambda p: subprocess.run(["node", os.path.join(ROOT, "tests", "mockups_parity.cjs"), f, str(p), "3"], capture_output=True, text=True, encoding="utf-8", timeout=240)
            with ThreadPoolExecutor(3) as ex:
                for p, r in enumerate(ex.map(run, range(3))):
                    try:
                        rows = json.loads(r.stdout)
                    except ValueError:
                        rows = [["the node part ran", False, r.stderr[-600:]]]
                    for name, ok, *info in rows:
                        check(f"[js {p + 1}] {name}", ok, info)

    # 4 ---- the published file
    s = open(B.OUT, encoding="utf-8").read()
    doc = json.loads(s)
    check(f"mockups.json is small ({len(s.encode()) // 1024} KB, limit 150)", len(s.encode()) <= 150 * 1024)
    low = s.lower()
    check("no other bot, no account or person in it", not [w for w in ("blitz", "poseidon", "account_id", "@", "mffu", "zlarior") if w in low], [w for w in ("blitz", "poseidon", "account_id", "@", "mffu", "zlarior") if w in low])
    check("the size table is the engine's own today", doc["size"] == B.ref_size(), doc["size"])
    keep = [d for d in doc["days"] if d in py]
    same = B.run_days(d5, d1, keep, doc["typ0"]) if keep else {}
    check(f"the file holds what the builder gives today ({len(keep)} days)", keep and all(doc["days"][d] == same[d] for d in keep), [d for d in keep if doc["days"][d] != same[d]][:3])
    ok = all(doc["hist"][k]["n"] >= doc["hist0"][k]["n"] > 0 and doc["hist"][k]["avg"] < doc["hist"][k]["test"] and all(p in doc["hist"][k] for p in ("h1", "h2", "old")) for k in B.KIND)
    check("each record: both 2026 halves and 2021-25, real costs under the backtest's", ok, doc["hist"])
    lose = [k for k in B.KIND if any(doc["hist"][k][p]["n"] and doc["hist"][k][p]["avg"] <= 0 for p in ("h1", "h2", "old"))]
    check("a losing stretch is said in words", all("lost money" in doc["hist"][k]["note"] for k in lose), lose)
    check("the next session is after the last bar", doc["next"]["opens"] >= doc["next"]["asof"] and doc["next"]["ctx"]["tail"][0] < doc["next"]["asof"])
    print(f"mockups: {PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
