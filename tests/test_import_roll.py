"""The quarterly roll in the importer (data/import_futures.py record_roll / measure_gap / roll CLI; night-athena 2026-12-10).

    python -X utf8 -m tests.test_import_roll        (~3 s, temp dirs only; the real data/ files are only read)

  a. next_code: NQZ26 -> NQH27, ESU26 -> ESZ26, MNQH27 -> MNQM27
  b. record_roll on a planted data dir: a gap that is not a number / too big, a bar at the switch, a dry run -> nothing written;
     a real run moves every bar before the switch by +gap in 1m / 5m / 15m / 1h / 1d (not one after), appends the roll, moves the
     anchor, drops next_roll, keeps a backup; a second run is refused
  c. after the roll, an old-contract bar from before the switch goes through apply_rolls onto the file's prices (no price-space
     refusal) and a new-contract bar after it stays as it is
  d. measure_gap: the median offset of overlapping new-contract bars; too few shared bars or an unsteady offset -> refused
  e. the real data/NQ_rolls.json + ES_rolls.json: the Dec 2026 roll is a PENDING next_roll (follows the anchor, switch
     2026-12-09 18:00 ET = trading date 12-10), never in "rolls" (so never applied), its carry estimate inside its own range
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("import_futures", os.path.join(ROOT, "data", "import_futures.py"))
IF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(IF)
ET = ZoneInfo("America/New_York")
T0 = int(dt.datetime(2026, 12, 9, 18, 0, tzinfo=ET).timestamp())
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"))


def plant(d, late=False):
    """NQ files ending 2026-12-09 16:55 ET (the old contract), a rolls file anchored on NQZ26 with the pending Dec roll."""
    os.makedirs(d, exist_ok=True)
    t_end = int(dt.datetime(2026, 12, 9, 16, 55, tzinfo=ET).timestamp())
    t1 = np.arange(t_end - 3 * 86400, t_end + 300, 60)
    px = 26800 + np.round(np.sin(np.arange(len(t1)) / 50) * 40 * 4) / 4
    one = pd.DataFrame({"time": t1, "open": px, "high": px + 1.0, "low": px - 1.0, "close": px + 0.25, "volume": 100})
    for tf, secs in (("1m", 60), ("5m", 300), ("15m", 900), ("1h", 3600)):
        g = one.assign(b=one["time"] // secs * secs).groupby("b")
        df = pd.DataFrame({"time": g["b"].first(), "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                           "close": g["close"].last(), "volume": g["volume"].sum()})
        if late and tf == "5m":
            df = pd.concat([df, pd.DataFrame([{"time": T0 + 300, "open": 27000, "high": 27001, "low": 26999, "close": 27000, "volume": 1}])])
        df.to_csv(os.path.join(d, f"NQ_{tf}.csv"), index=False)
    days = pd.DataFrame({"time": [T0 - 23 * 3600 - 86400, T0 - 23 * 3600], "open": [26790.0, 26795.0], "high": [26850.0, 26851.0],
                         "low": [26740.0, 26741.0], "close": [26800.0, 26801.0], "volume": [5000, 5001]})       # 00:00 UTC of Dec 8 / Dec 9
    days.to_csv(os.path.join(d, "NQ_1d.csv"), index=False)
    doc = {"sym": "NQ", "anchor": "NQZ26", "method": "additive", "rolls": [{"from": "NQU26", "to": "NQZ26", "switch_t": T0 - 86 * 86400, "gap": 294.75}],
           "next_roll": {"from": "NQZ26", "to": "NQH27", "ltd": "2026-12-18", "switch_day": "2026-12-10", "switch_t": T0,
                         "switch_et": "2026-12-09 18:00:00-05:00", "weekend_switch": False, "status": "PENDING"}}
    json.dump(doc, open(os.path.join(d, "NQ_rolls.json"), "w"), indent=1)
    return {tf: pd.read_csv(os.path.join(d, f"NQ_{tf}.csv")) for tf in ("1m", "5m", "15m", "1h", "1d")}


def files_of(d):
    return {f: open(os.path.join(d, f), "rb").read() for f in sorted(os.listdir(d)) if os.path.isfile(os.path.join(d, f))}


def refused(fn):
    try:
        fn()
    except ValueError as e:
        return str(e)
    return None


def main():
    tmp = tempfile.mkdtemp(prefix="t_roll_")
    try:
        check("a. next_code: NQZ26 -> NQH27, ESU26 -> ESZ26, MNQH27 -> MNQM27, junk -> None",
              (IF.next_code("NQZ26"), IF.next_code("ESU26"), IF.next_code("MNQH27"), IF.next_code("NQ")) == ("NQH27", "ESZ26", "MNQM27", None))

        d = os.path.join(tmp, "b")
        before = plant(d)
        snap = files_of(d)
        e1 = refused(lambda: IF.record_roll("NQ", "abc", out_dir=d))
        e2 = refused(lambda: IF.record_roll("NQ", 5000.0, out_dir=d))
        e3 = refused(lambda: IF.record_roll("NQ", None, out_dir=d))
        check("b. a gap that is not a measured number (text, None, 5000 pts) is refused and nothing is written",
              e1 and e2 and e3 and files_of(d) == snap, (e1, e2, e3))
        dry = IF.record_roll("NQ", 261.25, out_dir=d, dry=True)
        check("b. a dry run says what it would do and writes nothing", dry.get("dry") and files_of(d) == snap and dry["roll"]["to"] == "NQH27")
        rec = IF.record_roll("NQ", 261.25, out_dir=d, method="manual", uncertainty=1.0, stamp="t")
        after = {tf: pd.read_csv(os.path.join(d, f"NQ_{tf}.csv")) for tf in before}
        ok = True
        for tf in before:
            b, a = before[tf], after[tf]
            pre = b["time"] < T0
            ok &= len(a) == len(b) and bool(pre.all())
            for c in ("open", "high", "low", "close"):
                ok &= bool(np.allclose(a[c].values, b[c].values + 261.25))
            ok &= bool((a["volume"].values == b["volume"].values).all()) and bool((a["time"].values == b["time"].values).all())
        check("b. every bar before the switch (1m, 5m, 15m, 1h, 1d) moved by exactly +gap; times and volume unchanged; the result counts them",
              ok and rec["files"] == {tf: len(before[tf]) for tf in before} and rec["roll"]["price_before"] == float(before["5m"]["close"].iloc[-1]))
        doc = json.load(open(os.path.join(d, "NQ_rolls.json")))
        check("b. the roll is appended, the anchor moved to NQH27, next_roll is gone, the old roll kept",
              doc["anchor"] == "NQH27" and len(doc["rolls"]) == 2 and doc["rolls"][-1]["gap"] == 261.25 and doc["rolls"][-1]["switch_t"] == T0
              and doc["rolls"][-1]["method"] == "manual" and "next_roll" not in doc and doc["rolls"][0]["gap"] == 294.75)
        bk = os.path.join(d, "_import_backup", "t")
        check("b. a backup of the rolls file and every bar file is kept", sorted(os.listdir(bk)) == sorted(
            ["NQ_rolls.json"] + [f"NQ_{tf}.csv" for tf in before]) and open(os.path.join(bk, "NQ_5m.csv"), "rb").read() == snap["NQ_5m.csv"])
        e4 = refused(lambda: IF.record_roll("NQ", 261.25, out_dir=d))
        check("b. a second run is refused (no pending roll that follows the new anchor)", bool(e4), e4)

        # c. the importer after the roll: old-contract bars before the switch land on the file's prices, new ones stay
        rolls = IF.load_rolls("NQ", d)
        old_bar = before["5m"].tail(30).copy()                         # unadjusted NQZ26 prices, before the switch
        moved = IF.apply_rolls(old_bar, rolls)
        new_bar = pd.DataFrame({"time": [T0 + 300], "open": [27100.0], "high": [27101.0], "low": [27099.0], "close": [27100.0], "volume": [1]})
        check("c. after the roll an old-contract bar before the switch lands on the file (+gap), a new-contract bar after it is unchanged, "
              "and the overlap passes the price-space check",
              bool(np.allclose(moved["close"].values, after["5m"].tail(30)["close"].values)) and float(IF.apply_rolls(new_bar, rolls)["close"].iloc[0]) == 27100.0
              and refused(lambda: IF._check_price_space("NQ", "5m", after["5m"], IF.apply_rolls(before["5m"], rolls))) is None)

        d2 = os.path.join(tmp, "late")
        plant(d2, late=True)
        snap2 = files_of(d2)
        e5 = refused(lambda: IF.record_roll("NQ", 261.25, out_dir=d2))
        check("b. a bar on file at/after the switch (contract unknown) -> refused, nothing written", e5 and "switch" in e5 and files_of(d2) == snap2, e5)

        # d. measure_gap
        d3 = os.path.join(tmp, "m")
        base = plant(d3)
        five = base["5m"].tail(40)
        rng = np.random.default_rng(1)
        newc = five.assign(**{c: five[c] + 261.25 + rng.choice([-0.25, 0.0, 0.25], len(five)) for c in ("open", "high", "low", "close")})
        p = os.path.join(tmp, "march.csv")
        newc.to_csv(p, index=False)
        m = IF.measure_gap("NQ", p, out_dir=d3)
        check("d. measure_gap: 40 overlapping March bars 261.25 above (+- a tick of noise) -> gap 261.25, scatter <= 1 tick, tf 5m",
              m["gap"] == 261.25 and m["uncertainty"] <= 0.25 and m["shared"] == 40 and m["tf"] == "5m", m)
        newc.head(10).to_csv(p, index=False)
        e6 = refused(lambda: IF.measure_gap("NQ", p, out_dir=d3))
        drift = five.assign(**{c: five[c] + 261.25 + np.linspace(0, 20, len(five)) for c in ("open", "high", "low", "close")})
        drift.to_csv(p, index=False)
        e7 = refused(lambda: IF.measure_gap("NQ", p, out_dir=d3))
        check("d. measure_gap refuses 10 shared bars and a drifting (not constant) offset", e6 and e7 and "steady" in e7, (e6, e7))

        # e. the real roll files
        ok, why = True, []
        for sym, n in (("NQ", 20), ("ES", 6)):
            doc = json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json"), encoding="utf-8"))
            nr = doc.get("next_roll") or {}
            ce = nr.get("carry_estimate") or {}
            good = (nr.get("from") == doc["anchor"] and nr.get("to") == IF.next_code(doc["anchor"]) and nr.get("switch_t") == T0
                    and nr.get("switch_day") == "2026-12-10" and str(nr.get("status", "")).startswith("PENDING")
                    and all(r.get("to") != nr.get("to") for r in doc["rolls"]) and len(IF.load_rolls(sym, os.path.join(ROOT, "data"))) == len(doc["rolls"])
                    and ce.get("gap_range") and ce["gap_range"][0] <= ce["gap"] <= ce["gap_range"][1])
            ok &= bool(good)
            why.append((sym, doc["anchor"], nr.get("to"), len(doc["rolls"]), ce.get("gap")))
        check("e. data/NQ_rolls.json + ES_rolls.json: the Dec 2026 roll is PENDING (follows the anchor, switch 2026-12-09 18:00 ET), "
              "not in 'rolls' (never applied), the carry estimate inside its range", ok, why)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n_bad = sum(1 for _, ok in RESULTS if not ok)
    print(f"\n{len(RESULTS) - n_bad}/{len(RESULTS)} passed")
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())
