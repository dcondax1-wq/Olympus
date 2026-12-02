"""A withdrawn entry (NinjaTrader did not pick the order file up in time) can never lead to a double size
(find-bot 2026-12-02).

    python -X utf8 -m tests.test_nt_withdrawn_entry        (~2 s, offline: engine/ninjatrader._FakeNT, Sim101)

The adapter withdraws (deletes) an entry file NinjaTrader did not take within ack_wait, but keeps it in `withdrawn` for
pending_timeout (45 s) because NinjaTrader may have read it at the last moment (_tick_withdrawn adopts a late fill).
Before: entry_never_placed ignored `withdrawn` (the combo 50K freed the account and booked "refused" at once), and
place_bracket did not look at it either: a new signal inside those 45 s sent a 2nd entry, and the late fill of the 1st
was adopted on top = two legs, double size.
Now: while a withdrawn entry may still run, entry_never_placed says False (kept, managed) and a new entry is REFUSED;
once its window is over with no report, both behave exactly as before (never placed / new entry allowed).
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

from engine.ninjatrader import ET, NinjaTraderAdapter, _FakeNT, entry_never_placed, place_line  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


def _world():
    tmp = tempfile.mkdtemp(prefix="nt_withdrawn_")
    folder = os.path.join(tmp, "NinjaTrader 8")
    fake = _FakeNT(folder)
    now = [dt.datetime(2026, 12, 3, 10, 5, tzinfo=ET).timestamp()]
    cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
           "nt_session_from": 480, "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, "s.json"),
           "nt_audit_log": os.path.join(tmp, "a.log"), "nt_instrument": "MNQ 12-26"}
    ad = NinjaTraderAdapter(cfg, clock=lambda: now[0])
    ad._alert_fn = lambda *a, **k: None
    ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
    return tmp, fake, ad, now


def buy(ad, t):
    return ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": int(t)})


def case_late_run():
    tmp, fake, ad, now = _world()
    try:
        T1 = int(now[0])
        fake.running = False
        r1 = buy(ad, T1)
        check("NinjaTrader slow: the entry is withdrawn", r1.get("ok") is False and len(ad.withdrawn) == 1, str(r1)[:200])
        eid = ad.withdrawn[0]["entry_id"] if ad.withdrawn else None
        check("withdrawn and still inside its window: NOT 'never placed' (the account is not freed yet)",
              entry_never_placed(ad, T1, r1, now=now[0]) is False)
        fake.running = True
        now[0] += 10
        r2 = buy(ad, T1 + 60)
        check("a new entry while the withdrawn one may still run is REFUSED", r2.get("ok") is False and "withdrawn" in str(r2.get("error")),
              str(r2)[:200])
        # NinjaTrader had read the 1st file after all: it executes late
        if eid:
            fake._do(place_line("Sim101", "MNQ 12-26", "BUY", 2, "MARKET", order_id=eid))
        for _ in range(3):
            now[0] += 5
            ad.tick()
            fake.process()
        q = sum(v[0] for v in fake.pos.values() if v)
        check("the late run is adopted and protected: ONE position of 2, never 4", q == 2 and len(ad.legs) == 1,
              f"broker {fake.pos}, legs {len(ad.legs)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_window_over():
    tmp, fake, ad, now = _world()
    try:
        T1 = int(now[0])
        fake.running = False
        r1 = buy(ad, T1)
        fake.running = True
        now[0] += ad.pending_timeout + 5
        ad.tick()
        check("window over, nothing reported: dropped from withdrawn", not ad.withdrawn)
        check("window over: 'never placed' (as before)", entry_never_placed(ad, T1, r1, now=now[0]) is True)
        r2 = buy(ad, T1 + 120)
        check("window over: a new entry goes in (as before)", r2.get("ok") is True and len(ad.legs) == 1, str(r2)[:200])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    case_late_run()
    case_window_over()
    bad = [n for n, ok in RESULTS if not ok]
    print(f"nt withdrawn entry: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
