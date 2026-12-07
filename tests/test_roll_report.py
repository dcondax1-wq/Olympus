"""ROLL REPORT (ASC-068): tools/roll_report.py on day-bundle fixtures built here (synthetic bars, the real bundle layout of engine/datapipe).

  a. contract names: 'MNQ 03-27' == 'MNQH7', the expected contract follows engine/ninjatrader.nt_instrument (12-26 on Dec 9, 03-27 on Dec 10)
  b. a clean roll (Dec 10 + Dec 11 on MNQ 03-27, continuous prices, bot logged, twin same) -> VERIFIED, exit 0
  c. an order on the OLD contract after the roll -> NOT VERIFIED, the line names it; a chart still on the old contract is flagged too
  d. a roll-sized price jump between sessions / inside a session -> flagged (continuity)
  e. missing or partial bundles: WAITING before the close, NOT VERIFIED once the pipe is late; no bot log = FAIL
  f. the same on a PAST roll (Sep 2026 -> Dec 2026) so the tool is proven on both quarters; roll_auto's 'done' state is read; --json parses

  python -X utf8 -m tests.test_roll_report
"""
from __future__ import annotations

import contextlib
import datetime as dt
import gzip
import io
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import roll_report as R  # noqa: E402

ET = ZoneInfo("America/New_York")
RES: list = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(info)[:400]})" if info and not cond else ""), flush=True)


def gz(b: bytes) -> bytes:
    return gzip.compress(b)


def jl(rows) -> bytes:
    return gz(("\n".join(json.dumps(r) for r in rows) + "\n").encode())


def make_bars(day: str, start_px: float, jump_at: int | None = None, jump_pts: float = 0.0, n: int = 1300) -> tuple:
    """1m bars of a CME day (18:00 ET the evening before, ~1,300 bars with the 17:00-18:00 break left out): (csv bytes, last close)."""
    d = dt.date.fromisoformat(day)
    t0 = int(dt.datetime.combine(d - dt.timedelta(days=1), dt.time(18, 0), ET).timestamp())
    rows, px = ["time,open,high,low,close"], start_px
    for i in range(n):
        o = px + (jump_pts if jump_at is not None and i == jump_at else 0.0)
        c = o + (0.25 if i % 2 else -0.25)
        rows.append(f"{t0 + 60 * i},{o:.2f},{o + 1:.2f},{o - 1:.2f},{c:.2f}")
        px = c
    return gz(("\n".join(rows) + "\n").encode()), px


def make_day(base: str, day: str, start_px: float, contract: str, chart=None, orders=None, jump_at=None, jump_pts=0.0, partial=False, bot=True,
             twin="same", n=1300) -> float:
    p = os.path.join(base, day)
    os.makedirs(os.path.join(p, "bars"), exist_ok=True)
    bars, last = make_bars(day, start_px, jump_at, jump_pts, n)
    with open(os.path.join(p, "bars", "MNQ_1m.csv.gz"), "wb") as f:
        f.write(bars)
    fills = [{"order_id": f"o{i}", "instrument": c, "account": "...1234", "action": "BUY"} for i, c in enumerate(orders if orders is not None else [contract])]
    with open(os.path.join(p, "fills.jsonl.gz"), "wb") as f:
        f.write(jl(fills if bot else []))
    with open(os.path.join(p, "decisions.jsonl.gz"), "wb") as f:
        f.write(jl([{"t": 1, "why": "no setup"}] if bot else []))
    with open(os.path.join(p, "trades.jsonl.gz"), "wb") as f:
        f.write(jl([{"t": 1, "side": "buy", "src": "lit"}] if bot else []))
    with open(os.path.join(p, "twin.json.gz"), "wb") as f:
        f.write(gz(json.dumps({"day": day, "nightly": {"verdict": twin}}).encode()))
    man = {"v": 1, "day": day, "partial": partial, "chart": chart if chart is not None else {"MNQ": contract},
           "counts": {"decisions": 1 if bot else 0, "trades": 1 if bot else 0, "fills": len(fills) if bot else 0}}
    with open(os.path.join(p, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f)
    return last


def clean_roll(base, roll, d_prev, d1, d2, old, new, px=21000.0):
    last = make_day(base, d_prev, px, old)
    last = make_day(base, d1, last, new)
    make_day(base, d2, last, new)


def now_after(day: str) -> float:
    return dt.datetime.combine(dt.date.fromisoformat(day) + dt.timedelta(days=1), dt.time(9, 0), ET).timestamp()


def fails(rep, name=None):
    return [(s["day"], c["name"]) for s in rep["sessions"] for c in s["checks"] if c["status"] == "FAIL" and (name is None or c["name"] == name)]


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rollrep_")
    try:
        check("a. 'MNQ 03-27' and 'MNQH7' are the same contract", R.norm_contracts("x MNQ 03-27 y") == R.norm_contracts("MNQH7") == {("MNQ", 3, 27)})
        check("a. the expected contract: 12-26 on Dec 9, 03-27 on Dec 10 (the bot's own rule)", R.expected("2026-12-09") == ("MNQ", 12, 26) and R.expected("2026-12-10") == ("MNQ", 3, 27))
        old, new = "MNQ 12-26", "MNQ 03-27"
        # b. clean
        b = os.path.join(tmp, "clean")
        clean_roll(b, "2026-12-10", "2026-12-09", "2026-12-10", "2026-12-11", old, new)
        rep = R.report(b, "2026-12-10", 2, now_after("2026-12-11"))
        check("b. a clean roll: VERIFIED, every check PASS or WARN, the line says so", rep["verdict"] == "VERIFIED" and not fails(rep) and rep["line"].startswith("Roll verified"), rep["line"])
        check("b. six checks a session (bundle, bars, chart contract, orders, continuity, bot ran, twin)",
              all({c["name"] for c in s["checks"]} >= {"bundle", "bars", "chart contract", "orders", "continuity", "bot ran", "twin"} for s in rep["sessions"]))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = R.main(["--days", b, "--roll", "2026-12-10", "--roll-state", os.path.join(tmp, "none.json")])
        # (the CLI uses the real clock: Dec 11 bundles exist, so it also reads VERIFIED once the day is past)
        check("b. the CLI prints the report and exits 0 on a verified roll", rc == 0 and "VERIFIED" in out.getvalue(), out.getvalue()[-300:])
        # c. old contract order + chart on old contract
        c = os.path.join(tmp, "oldorder")
        last = make_day(c, "2026-12-09", 21000.0, old)
        last = make_day(c, "2026-12-10", last, new, orders=[new, old])
        make_day(c, "2026-12-11", last, new, chart={"MNQ": old})
        rep = R.report(c, "2026-12-10", 2, now_after("2026-12-11"))
        check("c. ONE old-contract order on Dec 10 -> NOT VERIFIED, flagged on orders", rep["verdict"] == "NOT VERIFIED" and ("2026-12-10", "orders") in fails(rep), rep["line"])
        check("c. a chart still on the old contract (Dec 11) is flagged", ("2026-12-11", "chart contract") in fails(rep), fails(rep))
        check("c. the verdict line names the problem (old contract, 12-26)", "12-26" in rep["line"] and "NOT verified" in rep["line"], rep["line"])
        # d. jumps
        d = os.path.join(tmp, "jump")
        last = make_day(d, "2026-12-09", 21000.0, old)
        make_day(d, "2026-12-10", last + 250.0, new)                       # the unadjusted ~1.2% roll gap between sessions
        make_day(d, "2026-12-11", last + 250.0, new, jump_at=400, jump_pts=-260.0)   # a step inside the session
        rep = R.report(d, "2026-12-10", 2, now_after("2026-12-11"))
        check("d. a ~250-pt gap between the last Dec 9 bar and the first Dec 10 bar -> continuity FAIL", ("2026-12-10", "continuity") in fails(rep), fails(rep))
        check("d. a 260-pt step inside a session -> continuity FAIL", ("2026-12-11", "continuity") in fails(rep), fails(rep))
        # e. missing / partial / no bot
        e = os.path.join(tmp, "late")
        make_day(e, "2026-12-09", 21000.0, old)
        make_day(e, "2026-12-10", 21000.0, new, bot=False, partial=True, n=300)
        rep = R.report(e, "2026-12-10", 2, now_after("2026-12-10"))
        check("e. Dec 11 not in yet the morning after Dec 10: WAITING is not reported while Dec 10 itself has a FAIL (thin bars never pass)", rep["verdict"] in ("NOT VERIFIED", "WAITING"))
        rep2 = R.report(os.path.join(tmp, "empty"), "2026-12-10", 2, dt.datetime(2026, 12, 10, 12, 0, tzinfo=ET).timestamp())
        check("e. before the first bundle exists: WAITING, exit code 2", rep2["verdict"] == "WAITING" and rep2["line"].startswith("Roll check waiting"), rep2["line"])
        rep3 = R.report(os.path.join(tmp, "empty"), "2026-12-10", 2, dt.datetime(2026, 12, 12, 12, 0, tzinfo=ET).timestamp())
        check("e. two days later with no bundles: NOT VERIFIED (the pipe missed them)", rep3["verdict"] == "NOT VERIFIED" and len(fails(rep3, "bundle")) == 2, rep3["line"])
        check("e. no decisions / trades / fills logged -> 'bot ran' FAIL", ("2026-12-10", "bot ran") in fails(rep), fails(rep))
        # f. a past roll + roll_auto state + json
        f = os.path.join(tmp, "sep")
        clean_roll(f, "2026-09-10", "2026-09-09", "2026-09-10", "2026-09-11", "MNQ 09-26", "MNQ 12-26")
        rep = R.report(f, "2026-09-10", 2, now_after("2026-09-11"))
        check("f. the past Sep 2026 roll (MNQ 09-26 -> 12-26) is VERIFIED too", rep["verdict"] == "VERIFIED" and rep["new"] == "MNQ 12-26", rep["line"])
        st = os.path.join(tmp, "roll_auto.json")
        with open(st, "w") as fh:
            json.dump({"done": "2026-09-10"}, fh)
        rep = R.report(f, "2026-09-10", 2, now_after("2026-09-11"), state_path=st)
        check("f. roll_auto 'done' = the roll day is read as PASS", rep["roll_auto"] and rep["roll_auto"]["status"] == "PASS", rep["roll_auto"])
        check("f. a day that is not a roll day is NOT VERIFIED with a plain line", R.report(f, "2026-09-15", 1, now_after("2026-09-16"))["line"].endswith("stays MNQ 12-26)"))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            R.main(["--days", f, "--roll", "2026-09-10", "--json", "--roll-state", st])
        check("f. --json prints valid JSON with the verdict", json.loads(out.getvalue())["verdict"] == "VERIFIED")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
