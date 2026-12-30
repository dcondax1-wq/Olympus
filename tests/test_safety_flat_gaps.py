"""The wall-clock flat nets never miss (find-bot 2026-12-02).

    python -X utf8 -m tests.test_safety_flat_gaps        (~3 s, offline: _FakeNT, a bare LiveBot, no network)

  1. CME early close (Thu 2026-12-24, halt 13:15 ET): the LiveBot / extra-account SAFETY FLATTEN is due at 13:13 (flat
     13:10 + 3), not 15:58 (after the halt, the position would sit through Christmas). Normal day: 15:58. all_hours 20:00: no.
  2. A poll that raises (no bars / a model error) past the flat time: the routed position is still flattened from the clock,
     once (it was skipped with the rest of poll_once). Before the flat time: nothing is sent.
  3. NinjaTrader adapter: a leg whose tick raises no longer skips the flat-time close of the account's trade.
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import live  # noqa: E402
from engine.ninjatrader import ET, NinjaTraderAdapter, _FakeNT  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


def ts(y, m, d, hh, mm):
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp())


def part1():
    due = getattr(live, "safety_flat_due", None)
    check("1. safety_flat_due exists", callable(due))
    if not callable(due):
        return
    check("1. Dec 24 (13:15 halt): due at 13:13", due(ts(2026, 12, 24, 13, 13), 955) is True)
    check("1. Dec 24: not yet at 13:12", due(ts(2026, 12, 24, 13, 12), 955) is False)
    check("1. normal day: 15:57 no, 15:58 yes", due(ts(2026, 12, 3, 15, 57), 955) is False and due(ts(2026, 12, 3, 15, 58), 955) is True)
    check("1. all_hours: 20:00 is the next trading day (not due)", due(ts(2026, 12, 3, 20, 0), 955, True) is False)


def _bot(now):
    b = live.LiveBot()
    b.clock = lambda: now[0]
    b.cfg = {"sym": "NQ", "tf": "5m", "params": {}}
    b.state_path = os.path.join(tempfile.mkdtemp(prefix="sfgap_"), "live_state.json")
    sent = []
    b._route = lambda a: sent.append(a) or {"ok": True}
    b._open_routed, b._open_qty = ts(2026, 12, 3, 10, 0), 3
    return b, sent


def part2():
    now = [ts(2026, 12, 3, 15, 0)]
    b, sent = _bot(now)
    fb = getattr(b, "_safety_flat_fallback", None)
    check("2. LiveBot has the failed-poll safety flatten", callable(fb))
    if not callable(fb):
        return
    fb()
    check("2. a failing poll before the flat time: nothing sent", not sent, str(sent))
    now[0] = ts(2026, 12, 3, 15, 59)
    fb()
    fb()
    ex = [a for a in sent if a.get("side") == "exit"]
    check("2. a failing poll past the flat: ONE exit of the routed 3 (TIME SAFETY)", len(ex) == 1 and ex[0]["qty"] == 3
          and ex[0]["reason"] == "TIME SAFETY" and b._open_routed is None, str(sent))


def part4():
    """The clock's close is booked once the strategy's own trade is complete (2026-12-29: Sep 7 booked $0, not +$172.80)."""
    et = ts(2026, 12, 3, 10, 0)
    tr = {"entry_t": et, "qty": 6, "pnl": 345.6, "dir": 1, "exit_t": et + 21600, "exit_reason": "EOD"}

    def bot(**row):
        b, sent = _bot([ts(2026, 12, 3, 16, 5)])
        b.ledger = [{"t": et, "side": "buy", "qty": 3, "entry_t": et, "result": {"ok": True}},
                    {"t": et + 21480, "side": "exit", "qty": 3, "reason": "TIME SAFETY", "entry_t": et, **row}]
        b._book_clock_exit(tr)
        return b, sent
    b, sent = bot()
    check("4. the row gets the strategy's $ at the routed size (3 of 6 micros: +172.80), no order sent", b.ledger[1].get("pnl") == 172.8
          and b.ledger[1].get("pnl_basis") == "model" and not sent, str(b.ledger[1]))
    b._book_clock_exit({**tr, "pnl": 999.0})
    check("4. booked once: a second pass changes nothing", b.ledger[1]["pnl"] == 172.8, str(b.ledger[1]))
    for name, row in (("a row that already has its $", {"pnl": -12.0}), ("a row booked at $0", {"pnl": 0.0}), ("a kill", {"reason": "KILL"}), ("a voided row", {"void": True})):
        b, _ = bot(**row)
        check(f"4. {name} is left alone", b.ledger[1].get("pnl") == row.get("pnl"), str(b.ledger[1]))
    b, _ = _bot([ts(2026, 12, 3, 16, 5)])
    b.ledger = []
    b._book_clock_exit(tr)
    check("4. no row of ours: nothing booked, nothing raised", b.ledger == [], str(b.ledger))


def part3():
    tmp = tempfile.mkdtemp(prefix="sfgap_nt_")
    try:
        folder = os.path.join(tmp, "NinjaTrader 8")
        fake = _FakeNT(folder)
        now = [float(ts(2026, 12, 3, 15, 40))]
        cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
               "nt_session_from": 480, "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, "s.json"),
               "nt_audit_log": os.path.join(tmp, "a.log"), "nt_instrument": "MNQ 12-26"}
        ad = NinjaTraderAdapter(cfg, clock=lambda: now[0])
        ad._alert_fn = lambda *a, **k: None
        ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": int(now[0])})
        check("3. trade protected", r.get("ok") is True, str(r)[:200])

        def boom(lg, t):
            raise RuntimeError("a leg tick bug")

        ad._tick_leg = boom
        now[0] = float(ts(2026, 12, 3, 15, 56))
        ad.tick()
        fake.process()
        held = {k: v for k, v in fake.pos.items() if v and v[0]}
        check("3. a leg tick that raises: the flat-time close still goes out (account flat)", not held, f"broker {fake.pos}")
        # red team nit: the flat time raising too must not hide the leg error (both logged)
        logs = []
        keep_log = ad._log
        ad._log = lambda kind, text, **kw: (logs.append(str(text)), keep_log(kind, text, **kw))[1]

        def boom2(t):
            raise RuntimeError("a flat time bug")

        def boom3(t):
            raise RuntimeError("a leg tick bug")

        ad._tick_flat_time = boom2
        ad._tick_watch = boom3                     # the leg part of the tick raises (no leg left after the close above)
        ad.tick()
        txt = " | ".join(logs)
        check("3. leg tick AND flat time raise: both errors are logged", "a leg tick bug" in txt and "a flat time bug" in txt, txt[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    part1()
    part2()
    part3()
    part4()
    bad = [n for n, ok in RESULTS if not ok]
    print(f"safety flat gaps: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
