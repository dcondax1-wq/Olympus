"""A withdrawn entry whose report shows up only AFTER the 45 s window is still caught (find-bot 2026-12-02, red team).

    python -X utf8 -m tests.test_nt_withdrawn_late_report        (~2 s, offline: engine/ninjatrader._FakeNT, Sim101)

The adapter watches a withdrawn entry for pending_timeout (45 s): a report in that window is adopted (filled: protected;
working: a pending leg). A report that shows up later (NinjaTrader frozen, then catching up) used to find nothing watching:
the fill was a position no bracket of the bot knows, unstopped until the 15:55 account sweep. Now the dropped entry stays
on the retired-order watch for 30 min: a late fill = CLOSEPOSITION at once + one alert (the same path as any order of a
closed trade that fills late); nothing reported = the watch ends quietly.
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

from engine.ninjatrader import ET, NinjaTraderAdapter, _FakeNT, place_line  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


def world():
    tmp = tempfile.mkdtemp(prefix="nt_wdlate_")
    folder = os.path.join(tmp, "NinjaTrader 8")
    fake = _FakeNT(folder)
    now = [dt.datetime(2026, 12, 3, 10, 5, tzinfo=ET).timestamp()]
    cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
           "nt_session_from": 480, "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, "s.json"),
           "nt_audit_log": os.path.join(tmp, "a.log"), "nt_instrument": "MNQ 12-26"}
    ad = NinjaTraderAdapter(cfg, clock=lambda: now[0])
    alerts = []
    ad._alert_fn = lambda *a, **k: alerts.append(a)
    ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
    return tmp, fake, ad, now, alerts


def held(fake):
    return {k: v for k, v in fake.pos.items() if v and v[0]}


def main() -> int:
    tmp, fake, ad, now, alerts = world()
    try:
        T = int(now[0])
        fake.running = False
        ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": T})
        eid = ad.withdrawn[0]["entry_id"] if ad.withdrawn else None
        fake.running = True
        now[0] += ad.pending_timeout + 5
        ad.tick()
        check("45 s window over, nothing reported: no longer blocking entries", not ad.withdrawn_live(), ad.withdrawn)
        now[0] += 120                               # NinjaTrader catches up 2+ min later: it had read the file, it fills
        if eid:
            fake._do(place_line("Sim101", "MNQ 12-26", "BUY", 2, "MARKET", order_id=eid))
        n0 = len(alerts)
        for _ in range(3):
            now[0] += 5
            ad.tick()
            fake.process()
        check("the late-reported fill is closed at once (never left unstopped)", not held(fake), f"broker {fake.pos}")
        check("... with an alert", len(alerts) > n0 and any("AFTER" in str(a) or "withdrawn" in str(a) for a in alerts[n0:]),
              str(alerts[n0:])[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp, fake, ad, now, alerts = world()
    try:
        T = int(now[0])
        fake.running = False
        ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": T})
        fake.running = True
        n0 = len(alerts)
        for _ in range(4):
            now[0] += 600
            ad.tick()
        check("never reported: the watch ends quietly after 30 min (no alert, nothing sent)", not ad.watch and len(alerts) == n0,
              (len(ad.watch), alerts[n0:]))
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": int(now[0])})
        check("... and new entries go in as before", r.get("ok") is True, str(r)[:200])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [n for n, ok in RESULTS if not ok]
    print(f"nt withdrawn late report: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
