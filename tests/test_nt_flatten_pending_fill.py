"""A flatten sent while the entry's fill is not reported yet must never leave an unwatched, unprotected position
(find-bot 2026-12-02).

    python -X utf8 -m tests.test_nt_flatten_pending_fill        (~2 s, offline: engine/ninjatrader._FakeNT, Sim101)

The case: a MARKET entry whose fill NinjaTrader has not reported inside fill_wait (leg "pending", no fill_mtime), then an
exit (model exit / 15:55 flat). An old FLAT position file from an earlier round trip makes the close look confirmed at
once, the entry is cancelled and the leg retired. When the entry's fill lands while that CANCEL is in flight, the retired
leg's watch snapshot used to copy NinjaTrader's filled count (2) as "already known", so the leg was not watched at all:
LONG 2 MNQ at the broker with no stop, no target and nothing watching it until the 15:55-17:00 account sweep.
Now the snapshot is what the bot accounted for (0 filled): the fill is a late fill, closed at once (CLOSEPOSITION) + alert.
Also: a normal close of a filled, protected leg still retires quietly (no late-fill alert, nothing re-closed).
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


def _world():
    tmp = tempfile.mkdtemp(prefix="nt_pendfill_")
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


def _held(fake):
    return {k: v for k, v in fake.pos.items() if v and v[0]}


def case_pending_fill_during_cancel():
    tmp, fake, ad, now, alerts = _world()
    try:
        fake._write("MNQ 12-26 Globex_Sim101_Position.txt", "FLAT;0;0")     # an earlier round trip today
        fake.hold_market, fake.close_cancels = True, False
        T = int(now[0])
        ad.send({"side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": T})
        check("entry fill not reported: the leg is pending", ad.legs and ad.legs[0]["status"] == "pending",
              str([lg["status"] for lg in ad.legs]))
        eid = ad.legs[0]["entry_id"]
        orig = ad._send_lines

        def sl(lines, label):
            if label.startswith("CANCEL (after flatten)"):
                fake._fill(eid, 2, 25021.0)       # the market entry fills while our CANCEL is on its way
            return orig(lines, label)

        ad._send_lines = sl
        ad.send({"side": "exit", "reason": "TIME STOP", "entry_t": T})
        ad._send_lines = orig
        check("the retired leg is watched (its entry fill is not accounted for)", len(ad.watch) == 1, f"watch={len(ad.watch)}")
        for _ in range(4):
            now[0] += 30
            ad.tick()
            fake.process()
        check("the late-filled position is closed (never naked)", not _held(fake), f"broker {fake.pos}")
        check("one late-fill alert", any("AFTER the bot closed it" in str(a) for a in alerts), str(alerts)[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_normal_close_quiet():
    tmp, fake, ad, now, alerts = _world()
    try:
        T = int(now[0])
        r = ad.send({"side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": T})
        check("normal entry protected", r.get("ok") and ad.legs and ad.legs[0]["status"] == "protected", str(r)[:200])
        ad.send({"side": "exit", "reason": "TARGET", "entry_t": T})
        for _ in range(3):
            now[0] += 30
            ad.tick()
            fake.process()
        check("normal close: flat, no leg left", not _held(fake) and not ad.legs, f"broker {fake.pos}")
        check("normal close: no late-fill alert", not any("AFTER the bot closed it" in str(a) for a in alerts), str(alerts)[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    case_pending_fill_during_cancel()
    case_normal_close_quiet()
    bad = [n for n, ok in RESULTS if not ok]
    print(f"nt flatten pending fill: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
