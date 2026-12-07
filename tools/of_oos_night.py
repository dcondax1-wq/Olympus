"""POSEIDON out-of-sample, nightly (day-hygiene 2026-11-28): when the cloud holds NEW order-flow trading days (data/pc_days, filled by
tools/of_backfill.py's nightly step), re-run research/orderflow/oos/run.py and write research/orderflow/oos/result.json in the contract
the OF control room reads (day-ofroom2 LEAD_WIRES): made, days, first, last, verdict pass | fail | weak, line, laneA {n, tpw, mean_R, pf,
win_pct, usd_1, max_dd, halves {h1_2026, h2_2026, dec_2025}}, books {first, one_at_a_time}, rule. Paper research only.
Verdict rule (fixed here, before the year arrives): the 'first' book on the NEW (out-of-sample) days -> weak while n < 20; pass when
mean_R > 0 and PF >= 1.3 and the 2026 H1 and H2 halves each have mean_R >= 0 (where they have >= 5 trades); else fail.
    python -X utf8 tools/of_oos_night.py [--force]
night-of 2026-12-07: + the POSEIDON DRIVE-STACK lane (engine/of_drivestack.py: the 12-04 lead as one frozen, costed rule, verdict
pre-registered there) on the same days -> research/orderflow/oos/drivestack.json + result.json "drivestack". THE ONE COMMAND the moment
the order-flow year lands (branch of-store, from the PC's `python -X utf8 -m engine.ofgitpush --signin` or the ntfy last call):
    python -X utf8 tools/of_oos_night.py --pull --force     # restore branch of-store + of-days into data/pc_days, then both checks
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OOS = os.path.join(ROOT, "research", "orderflow", "oos")
LANE = os.path.join(OOS, "lane_a.json")
RESULT = os.path.join(OOS, "result.json")
PC_DAYS = os.path.join(ROOT, "data", "pc_days")
DRIVESTACK = os.path.join(OOS, "drivestack.json")
RULE = "first book, new days: weak if n < 20; pass if mean_R > 0, PF >= 1.3, 2026 H1 + H2 mean_R >= 0 (each >= 5 trades); else fail"


def _rj(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def day_count(pc_days: str = PC_DAYS) -> int:
    try:
        return sum(1 for d in os.listdir(pc_days) if len(d) == 10 and os.path.exists(os.path.join(pc_days, d, "of", "NQ_meta.json")))
    except OSError:
        return 0


def verdict(b: dict) -> tuple:
    new = (b or {}).get("new") or {}
    n = int(new.get("n") or 0)
    if n < 20:
        return "weak", f"{n} out-of-sample trades (needs 20)"
    halves_ok = all((b.get(h) or {}).get("mean_R") is None or int((b.get(h) or {}).get("n") or 0) < 5 or float(b[h]["mean_R"]) >= 0
                    for h in ("h1_2026", "h2_2026"))
    ok = float(new.get("mean_R") or 0) > 0 and float(new.get("pf") or 0) >= 1.3 and halves_ok
    return ("pass" if ok else "fail"), (f"{n} out-of-sample trades, mean {float(new.get('mean_R') or 0):+.2f}R, PF {new.get('pf')}"
                                         + ("" if halves_ok else ", a 2026 half below 0"))


def result_of(lane: dict) -> dict:
    books = lane.get("books") or {}
    f = books.get("first") or {}
    v, why = verdict(f)
    new = f.get("new") or {}
    pick = lambda x: {k: (x or {}).get(k) for k in ("n", "tpw", "mean_R", "pf", "win_pct", "usd_1", "max_dd")}   # noqa: E731
    return {"made": lane.get("made"), "days": lane.get("trading_days"), "first": lane.get("first"), "last": lane.get("last"),
            "new_days": lane.get("new_days"), "verdict": v, "rule": RULE,
            "line": f"POSEIDON full-year check: {v.upper()} - {why} ({lane.get('trading_days')} trading days {lane.get('first')}..{lane.get('last')})",
            "laneA": {**pick(new), "halves": {h: pick(f.get(h)) for h in ("h1_2026", "h2_2026", "dec_2025")},
                      "new_halves": f.get("new_halves")},   # day-of-ready: out-of-sample days in two by date (DESIGN_graduation.md)
            "books": {"first": {p: pick(f.get(p)) for p in ("in_sample", "new", "all")},
                      "one_at_a_time": {p: pick((books.get("onepos") or {}).get(p)) for p in ("in_sample", "new", "all")}},
            "eval": f.get("eval")}


def drivestack(pc_days: str = PC_DAYS, say=print, out: str = DRIVESTACK) -> dict | None:
    """The drive-stack lane on every order-flow day here (engine/of_drivestack.run) -> drivestack.json; the compact block. Never raises."""
    try:
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        from engine import of_drivestack as D
        r = D.run(pc_days, os.path.join(ROOT, "data", "NQ_1d.csv"))
        if r.get("error"):
            say(f"POSEIDON drive-stack: {r['error']}")
            return None
        r.pop("_S", None)
        with open(out + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(r, fh, indent=1, default=str)
        os.replace(out + ".tmp", out)
        o, a = r.get("oos") or {}, r.get("all") or {}
        line = (f"POSEIDON drive-stack: {r['verdict'].upper()} - {r['why']} | all {r['sessions']} sessions {r['first']}..{r['last']}: "
                f"{a.get('n')} trades, {a.get('tpw')}/wk, PF {a.get('pf')}, ${a.get('net')} per micro (${a.get('per_month')}/mo), DD ${a.get('max_dd')}")
        say(line)
        return {"verdict": r["verdict"], "why": r["why"], "line": line, "sessions": r["sessions"], "first": r["first"], "last": r["last"],
                "oos": o, "all": a, "ungated": r.get("ungated"), "halves": r.get("halves"), "forward": r.get("forward")}
    except Exception as e:  # noqa: BLE001
        say(f"POSEIDON drive-stack: error {e.__class__.__name__}: {str(e)[:160]}")
        return None


def pull(say=print) -> int:
    """Restore branch of-store (+ seed of-days) into data/pc_days (tools/of_backfill.restore / seed). -> days here."""
    try:
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        from tools import of_backfill as BF
        n, k = BF.restore(PC_DAYS), BF.seed(PC_DAYS)
        say(f"pull: {n} day(s) from branch of-store, {k} from of-days; {day_count()} order-flow days here")
    except Exception as e:  # noqa: BLE001
        say(f"pull: error {e.__class__.__name__}: {str(e)[:120]}")
    return day_count()


def run(force: bool = False, say=print, runner=None) -> dict:
    """Re-run the check when data/pc_days holds more days than the last lane_a.json saw (or --force); write result.json. Never raises."""
    try:
        have, prev = day_count(), _rj(LANE) or {}
        if not force and have and int(prev.get("files") or 0) >= have and os.path.exists(RESULT):
            say(f"POSEIDON oos: no new order-flow days ({have} held, last run saw {prev.get('files')}): nothing to do")
            return {"ran": False, "days": have}
        if have == 0:
            say("POSEIDON oos: no order-flow days here (tools/of_backfill.py --restore-only first)")
            return {"ran": False, "days": 0}
        r = (runner or (lambda: subprocess.run([sys.executable, "-X", "utf8", os.path.join(OOS, "run.py")], cwd=ROOT,
                                                capture_output=True, text=True, timeout=3000)))()
        if getattr(r, "returncode", 0) != 0:
            say(f"POSEIDON oos: run.py failed: {(getattr(r, 'stderr', '') or '')[-300:]}")
            drivestack(say=say)                       # the drive-stack lane does not depend on lane A's run.py
            return {"ran": False, "error": "run.py failed"}
        lane = _rj(LANE)
        if not lane:
            return {"ran": False, "error": "no lane_a.json"}
        res = result_of(lane)
        ds = drivestack(say=say)
        if ds:
            res["drivestack"] = ds
        with open(RESULT + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
        os.replace(RESULT + ".tmp", RESULT)
        say(res["line"])
        return {"ran": True, "verdict": res["verdict"], "days": have}
    except Exception as e:  # noqa: BLE001
        say(f"POSEIDON oos: error {e.__class__.__name__}: {str(e)[:160]}")
        return {"ran": False, "error": e.__class__.__name__}


if __name__ == "__main__":
    if "--pull" in sys.argv:
        pull()
    sys.exit(0 if not run(force="--force" in sys.argv).get("error") else 1)
