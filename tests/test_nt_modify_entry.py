"""A stop move for one entry never moves another entry's stop (find-bot 2026-12-02).

    python -X utf8 -m tests.test_nt_modify_entry        (~1 s, offline: engine/ninjatrader._FakeNT, Sim101)

NinjaTraderAdapter.modify_stop filtered the protected legs by the action's entry_t, but fell back to EVERY protected leg
when none matched (`[...] or legs`). A stale stop move (the model's trail for a trade already closed, BLITZ's lane, which
does not ask has_open_bracket first) then moved the CURRENT trade's stop to the old trade's price: a stop on the wrong
side is filled at once, a far one leaves the trade under-protected. flatten() already refused that case ("not touched").
Now modify_stop refuses too; the matching entry_t and a move without entry_t work as before.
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

from engine.ninjatrader import ET, NinjaTraderAdapter, _FakeNT  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="nt_modent_")
    try:
        folder = os.path.join(tmp, "NinjaTrader 8")
        fake = _FakeNT(folder)
        now = [dt.datetime(2026, 12, 3, 10, 5, tzinfo=ET).timestamp()]
        cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
               "nt_session_from": 480, "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, "s.json"),
               "nt_audit_log": os.path.join(tmp, "a.log"), "nt_instrument": "MNQ 12-26"}
        ad = NinjaTraderAdapter(cfg, clock=lambda: now[0])
        ad._alert_fn = lambda *a, **k: None
        ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
        A = int(now[0])
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": A})
        check("trade A protected, stop 24990", r.get("ok") is True and ad.legs[0]["stop"] == 24990, str(r)[:200])
        B = A - 3600                                  # an older trade, already closed
        r = ad.send({"side": "modify", "stop": 25015, "entry_t": B})
        check("a stop move for another entry is refused", r.get("ok") is False, str(r)[:200])
        check("... trade A's stop is untouched (24990)", ad.legs[0]["stop"] == 24990, str(ad.legs[0]["stop"]))
        r = ad.send({"side": "modify", "stop": 25000, "entry_t": A})
        check("A's own stop move still works (25000)", r.get("ok") is True and ad.legs[0]["stop"] == 25000, str(r)[:200])
        r = ad.send({"side": "modify", "stop": 25005})
        check("a move without entry_t still moves the open bracket (as before)", r.get("ok") is True and ad.legs[0]["stop"] == 25005,
              str(r)[:200])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [n for n, ok in RESULTS if not ok]
    print(f"nt modify entry: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
