"""F7 paper tracker (tools/f7_paper.py, day-1221-f7track). Real data/ files, temp ledger, no network (sockets blocked):
  a. signal parity: the tracker's signal days and stops = research/quant/study1221/f7_overnight.py's trades (trades_F7.csv)
  b. grade parity: a few historic trades graded to the cent as in trades_F7.csv; a day without a 09:30 bar is "no_session"
  c. update(): one row per session from start, a signal whose exit bar is not in data/ stays "pending", a day whose prior
     session data is missing is not decided yet
  d. idempotent re-run (same rows), a pending row is graded once later, decided fields never change
  e. static: paper only (no engine.live / ninjatrader / server / control / live_model, no network library)

  python -X utf8 -m tests.test_f7_paper        # ~5 s
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
import shutil
import socket
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

from tools import f7_paper as F  # noqa: E402

RES = []
ET = F.ET


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def _no_net(*a, **k):
    raise RuntimeError("network used in a test")


def ts(y, m, d, h, mi=0):
    return dt.datetime(y, m, d, h, mi, tzinfo=ET).timestamp()


def main() -> int:
    socket.socket = _no_net                                  # c. no network anywhere below
    socket.create_connection = _no_net
    tr = pd.read_csv(os.path.join(ROOT, "research", "quant", "study1221", "trades_F7.csv"))
    trades = tr.set_index("day")
    tab = F.signal_table(dt.date(2026, 12, 17))
    h = tab[tab.index <= "2026-12-17"]
    sig = set(h.index[h["signal"]].strftime("%Y-%m-%d"))
    # a. parity
    check("a. every backtest trade day is a tracker signal day (312)", set(trades.index) <= sig, sorted(set(trades.index) - sig)[:5])
    extra = sorted(sig - set(trades.index))
    check("a. extra signal days are only closed sessions (Good Fridays, 2025-01-09)", extra == ["2023-04-07", "2025-01-09", "2026-04-03"], extra)
    some = ["2023-01-12", "2024-08-06", "2026-03-10", "2026-11-20", "2026-12-17"]
    some = [d for d in some if d in trades.index] or list(trades.index[[0, 100, 200, -1]])
    check("a. stop pts = the backtest's risk pts on sample days",
          all(abs(h.loc[d, "stop_pts"] - trades.loc[d, "risk_pts"]) < 1e-6 for d in some), some)
    non = [d for d in h.index.strftime("%Y-%m-%d") if d >= "2024-01-01" and d not in sig][:5]
    check("a. non-signal days stay flat (q < 2/3)", len(non) == 5 and all(h.loc[d, "q"] < 2 / 3 for d in non), non)
    # b. grade parity
    for d in list(trades.index[[0, 150, -1]]):
        g = F.grade(dt.date.fromisoformat(d), h.loc[d, "stop_pts"])
        check(f"b. {d} graded as the backtest ({trades.loc[d, 'usd']:+.2f} $, {trades.loc[d, 'reason']})",
              g["status"] == "closed" and abs(g["usd_1mnq"] - trades.loc[d, "usd"]) < 0.01 and g["reason"] == trades.loc[d, "reason"], g)
    g = F.grade(dt.date(2026, 4, 3), 300.0)
    check("b. Good Friday 2026-04-03 (no 09:30 bar) -> no_session", g["status"] == "no_session", g)
    g = F.grade(dt.date(2027, 1, 5), 300.0)
    check("b. a day past the bars -> pending", g["status"] == "pending", g)
    # c/d. update on a temp ledger: start 2026-12-14, run Fri 2026-12-18 20:00 ET (decides through Mon 12-21)
    tmp = tempfile.mkdtemp()
    try:
        p = os.path.join(tmp, "f7", "ledger.json")
        out = []
        lg = F.update(now=ts(2026, 12, 18, 20), path=p, start="2026-12-14", say=out.append)
        rows = lg["rows"]
        days = [r["day"] for r in rows]
        check("c. one row per session 12-14..12-21 in order", days == ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17",
                                                                       "2026-12-18", "2026-12-21"], days)
        by = {r["day"]: r for r in rows}
        check("c. 12-21 decided from Friday's data, exit bar not in data/ -> pending",
              by["2026-12-21"]["status"] in ("pending", "flat") and (by["2026-12-21"]["status"] == "pending") == by["2026-12-21"]["signal"],
              by["2026-12-21"])
        okd = [d for d in days if d in trades.index]
        check("c. closed rows match the backtest $ per MNQ", okd and all(by[d]["status"] == "closed" and abs(by[d]["usd_1mnq"] - trades.loc[d, "usd"]) < 0.01 for d in okd), okd)
        s = lg["summary"]
        check("c. summary: trades, PF, net $ and running columns", s["trades"] == sum(1 for r in rows if r["status"] == "closed")
              and "run_pf" in by["2026-12-18"] and s["net_usd_1mnq"] == by["2026-12-18"]["run_net_usd"], s)
        check("c. one say() line with $", len(out) == 1 and "$" in out[0], out)
        # d. idempotent
        before = json.load(open(p, encoding="utf-8"))
        F.update(now=ts(2026, 12, 18, 20), path=p, start="2026-12-14", say=lambda *_: None)
        after = json.load(open(p, encoding="utf-8"))
        check("d. re-run with the same data: identical rows", before["rows"] == after["rows"])
        # c. Monday 12-21 22:00 run: 12-22 needs Monday's VIX/VIX1D close (not in data/) -> not decided yet
        F.update(now=ts(2026, 12, 21, 22), path=p, start="2026-12-14", say=lambda *_: None)
        rows2 = json.load(open(p, encoding="utf-8"))["rows"]
        check("c. a night whose prior-session data is missing is not decided", [r["day"] for r in rows2] == days, [r["day"] for r in rows2])
        # d. a pending row is graded once, later; decided fields unchanged
        lg0 = json.load(open(p, encoding="utf-8"))
        for r in lg0["rows"]:
            if r["day"] == "2026-12-21":
                r.update(signal=True, status="pending", stop_pts=380.0)
        json.dump(lg0, open(p, "w", encoding="utf-8"))
        real = F.grade
        calls = []
        F.grade = lambda day, stop, data_dir=None: (calls.append(day.isoformat()) or
                                                    {"status": "closed", "reason": "TIME", "usd_1mnq": 100.0, "usd_250risk": 32.9, "r": 0.13})
        try:
            F.update(now=ts(2026, 12, 22, 20), path=p, start="2026-12-14", say=lambda *_: None)
            F.update(now=ts(2026, 12, 22, 21), path=p, start="2026-12-14", say=lambda *_: None)
        finally:
            F.grade = real
        r21 = [r for r in json.load(open(p, encoding="utf-8"))["rows"] if r["day"] == "2026-12-21"][0]
        check("d. pending -> closed on a later run, graded once", calls == ["2026-12-21"] and r21["status"] == "closed"
              and r21["usd_1mnq"] == 100.0 and r21["stop_pts"] == 380.0 and "graded_at" in r21, (calls, r21))
        check("d. decided rows never re-decided", [r["decided_at"] for r in json.load(open(p, encoding="utf-8"))["rows"]][:5]
              == [r["decided_at"] for r in rows][:5])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # e. static
    src = open(os.path.join(ROOT, "tools", "f7_paper.py"), encoding="utf-8").read()
    bad = re.findall(r"engine\.live|ninjatrader|import server|control/|live_model|requests|urllib|http\.client|socket", src)
    check("e. paper only, no network library", not bad, bad)
    n = len(RES)
    print(f"\n{sum(RES)}/{n} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
