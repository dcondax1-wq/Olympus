"""BLITZ on the Rapid EOD 25K eval: the 30% best-day cap must hold for BLITZ's REAL target (20R + trail), not a 2R winner.

    python -X utf8 -m tests.test_rapid_blitz_cap        # paper LiveBot, temp files, Sim names only (~5 s)

Bug (2026-12-02): RapidBlitz.size_entry sized the best-day cap on a 2R winner, but BLITZ's OCO limit sits at 20R and the trail
lets a winner run: one BLITZ winner could push a Rapid eval day far past 30% x $1,500 (the pass line $1,500 -> ~$1,980).
Fix (like engine/rapid.lit_bank): when the cap binds, the OCO limit goes at the cap price; the booking follows the broker
(the limit filled = the cap $, booked at once; else the model's $, never above the cap).
  a. size: 6 micros on a 10-pt stop -> the limit at +36.5 pts (6 x $71.10 = $426.60 <= $427.50), not 20R (+200 pts)
  b. _enter routes the OCO limit at the cap price
  c. the bars go 1 tick through the cap while the model still holds: booked as TARGET at the cap $ that poll (flat, no trail)
  d. the model's own later exit (a 20R-ish trail) books nothing more; the day stays <= 30% x $1,500 x 0.95
  e. the cap never reached: the model's own $ is booked
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import rapid_blitz as RB  # noqa: E402
from tests.test_rapid import Clock, T0, DAY, check, make_bot, RESULTS  # noqa: E402
from tests.test_rapid_blitz import BLK25  # noqa: E402

CAP = 0.3 * 1500 * 0.95                       # $427.50: the lane's best-day guard


def bars(t0, rows):
    return pd.DataFrame([{"time": t0 + 60 * i, "open": o, "high": h, "low": l, "close": c} for i, (o, h, l, c) in enumerate(rows)])


def enter(rb, b, sig_t, close=25000.0, stop=24990.0, d=1):
    tb = sig_t + 60
    b._forming = {("NQ", 60): (tb, close)}
    rb._enter({"t": sig_t, "dir": d, "close": close, "stop": stop, "band": 1}, "NQ", tb + 2)
    return tb


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="rapidblitzcap_")
    try:
        clk = Clock(T0)
        b = make_bot(os.path.join(tmp, "b"), clk, dict(BLK25))
        rb = b.acct_rb
        rb.startup_block = lambda now: None
        # ---- a. size
        s = rb.size_entry(10.0, rb.eval_state(T0))
        q, tp = s["qty"], s.get("tgt_pts")
        check("a. 10-pt stop: 6 micros (unchanged size)", q == 6, s)
        check("a. the cap binds on BLITZ's 20R target: OCO limit at +36.5 pts, not +200", tp == 36.5, s)
        check("a. ... 6 x (36.5 x $2 - $1.90) = $426.60 <= $427.50", tp is not None and q * (tp * 2 - 1.9) <= CAP + 1e-9, tp)
        s40 = rb.size_entry(40.0, rb.eval_state(T0))
        check("a. 40-pt stop, 1 micro: limit at +214.5 pts ($427.10), not 20R (+800 pts)", s40["qty"] == 1 and s40.get("tgt_pts") == 214.5, s40)

        # ---- b. routed at the cap
        sig = T0 + 60
        tb = enter(rb, b, sig)
        pv = rb.prov.get(tb) or {}
        fill = 25000.25
        check("b. routed: 6 micros, OCO limit at fill + 36.5 (25,036.75)", rb.open_t == tb and pv.get("qty") == 6
              and abs(float(pv.get("target") or 0) - 25036.75) < 1e-9 and pv.get("cap_pts") == 36.5,
              {k: pv.get(k) for k in ("qty", "target", "cap_pts")})
        sent = [r for r in rb.ledger if r.get("entry_t") == tb and r.get("side") == "buy"]
        check("b. the order's target is the cap price", sent and abs(float(sent[-1].get("target") or 0) - 25036.75) < 1e-9,
              sent[-1:] if sent else rb.ledger[-2:])

        # ---- c. the cap reached while the model holds
        pv["model_entry_t"] = tb
        pv["fill_model"] = fill
        rb._df1 = bars(tb, [(25000.25, 25020.0, 24999.0, 25019.0), (25019.0, 25037.25, 25018.0, 25030.0)])
        rb._cap_check("NQ", tb + 125)
        booked = sum(float(c[2]) for c in rb.closes if int(c[3]) == tb)
        check("c. 1 tick through the cap: booked as TARGET at once ($426.60), BLITZ flat", rb.open_t is None
              and abs(booked - 426.6) < 0.01 and pv.get("final"), (rb.open_t, booked))
        check("c. day total <= the 30% best-day guard", rb.day_pnl(DAY) <= CAP + 1e-9, rb.day_pnl(DAY))

        # ---- d. the model's later 20R-ish exit books nothing more
        rb._on_exit({"entry_t": tb, "exit_t": tb + 1800, "exit_bar_t": tb + 1740, "exit": 25150.0, "kind": "stop", "pts": 149.75,
                     "risk": 10.25, "r": 14.6, "pnl_pm": 149.75 * 2 - 1.9, "bars": 30}, "NQ", tb + 1802)
        check("d. the model's trail exit at +150 pts later: nothing more booked (was 6 x $297.60 = $1,786)",
              abs(rb.day_pnl(DAY) - 426.6) < 0.01, rb.day_pnl(DAY))

        # ---- e. the cap never reached: the model's own $; same poll exit beyond the cap: the cap $
        tb2 = enter(rb, b, tb + 1860)
        pv2 = rb.prov.get(tb2) or {}
        check("e. second entry routed with a tighter cap (the day has $426.60): limit near the entry or no trade",
              rb.open_t in (None, tb2), (rb.open_t, pv2.get("cap_pts")))
        with rb.mx:
            rb.closes = []
        rb.open_t = None
        tb3 = enter(rb, b, tb + 3600)
        pv3 = rb.prov.get(tb3) or {}
        pv3.update(model_entry_t=tb3, fill_model=fill)
        rb._df1 = bars(tb3, [(25000.25, 25010.0, 24999.0, 25009.0), (25009.0, 25012.0, 25004.0, 25005.0)])
        rb._on_exit({"entry_t": tb3, "exit_t": tb3 + 180, "exit_bar_t": tb3 + 60, "exit": 25005.0, "kind": "stop", "pts": 4.75,
                     "risk": 10.25, "r": 0.46, "pnl_pm": 4.75 * 2 - 1.9, "bars": 2}, "NQ", tb3 + 182)
        b3 = sum(float(c[2]) for c in rb.closes if int(c[3]) == tb3)
        check("e. the cap never reached: the model's own $ (6 x $7.60 = $45.60)", rb.open_t is None and abs(b3 - 45.6) < 0.01, b3)
        tb4 = enter(rb, b, tb + 5400)
        pv4 = rb.prov.get(tb4) or {}
        pv4.update(model_entry_t=tb4, fill_model=fill)
        cp = float(pv4.get("cap_pts") or 0)
        rb._df1 = bars(tb4, [(25000.25, 25000.25 + cp + 50, 24999.0, 25040.0), (25040.0, 25041.0, 25020.0, 25021.0)])
        rb._on_exit({"entry_t": tb4, "exit_t": tb4 + 180, "exit_bar_t": tb4 + 60, "exit": 25000.25 + cp + 30, "kind": "stop",
                     "pts": cp + 29.75, "risk": 10.25, "r": 5.0, "pnl_pm": (cp + 29.75) * 2 - 1.9, "bars": 2}, "NQ", tb4 + 182)
        b4 = sum(float(c[2]) for c in rb.closes if int(c[3]) == tb4)
        q4 = int(pv4.get("qty") or 0)
        check("e. the model exits past the cap in the same poll: the cap $ booked, not the model's",
              q4 > 0 and abs(b4 - q4 * (cp * 2 - 1.9)) < 0.01, (q4, cp, b4))
        check("e. the day still <= the guard", rb.day_pnl(DAY) <= CAP + 1e-9, rb.day_pnl(DAY))
        b.stop()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed" + ("" if ok == n else " -> FAILURES"))
    return 0 if ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
