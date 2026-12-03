"""The generic late-fill catch never closes another lane's trade on a shared account (find-bot-stalealert3, 2026-12-03).

    python -X utf8 -m tests.test_nt_late_fill_shared        (~2 s, offline: engine/ninjatrader._FakeNT, Sim101)

A retired leg stays watched while one of its orders can still fill (a slow cancel of its stop / target, an add). A fill
after the bot closed the trade used to send CLOSEPOSITION for the instrument whenever this adapter held no other open leg
there. On a SHARED account (the Rapid's LIT lane + ATLAS, LIT + ATLAS on the funded 25K) another lane's trade can be on the
same contract: closing the instrument closed that trade too and left its stop / target working. Now CLOSEPOSITION goes
only when NinjaTrader's position equals exactly what the late fills explain (signed: an entry / add fill = the leg's side,
a stop / target fill = the other side); anything else = ONE alert, nothing sent ("close the extra N by hand").
Single-lane control: the same late stop fill on an account nobody else trades is closed at once, as before.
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


def scenario(other_lane):
    tmp = tempfile.mkdtemp(prefix="nt_lfshared_")
    try:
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
        T = int(now[0])
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": T})
        assert r.get("ok"), r
        stop_id = ad.legs[0]["stop_id"]
        fake.close_cancels = False                     # NinjaTrader slow to cancel the closed trade's stop / target:
        orig0 = ad._send_lines                         # its CANCEL lines do not take effect during the exit
        ad._send_lines = lambda lines, label: orig0([ln for ln in lines if not ln.startswith("CANCEL")], label) \
            if [ln for ln in lines if not ln.startswith("CANCEL")] else {"ok": True, "picked_up": True}
        ad.send({"side": "exit", "reason": "TIME", "entry_t": T})
        ad._send_lines = orig0
        w = ad.watch[0].get("watch", {}) if ad.watch else {}
        w["cancel_at"] = now[0] + 3600                 # and no re-cancel lands during the test
        if other_lane:
            fake._do(place_line("Sim101", "MNQ 12-26", "BUY", 1, "MARKET", order_id="OTHERLANE1E"))   # LIT lane's trade
            fake.process()
        sent = []
        orig = ad._send_lines
        ad._send_lines = lambda lines, label: (sent.extend(lines), orig(lines, label))[1]
        o = fake.orders.get(stop_id) or {}
        if o.get("state") in ("CANCELLED", "CANCELED"):
            o["state"] = "WORKING"                     # the cancel did not land in time
        fake._fill(stop_id, 2, 24990.0)                # the closed trade's stop fills late: SELL 2
        n0 = len(alerts)
        for _ in range(3):
            now[0] += 35
            ad.tick()
            fake.process()
        q = sum(v[0] for v in fake.pos.values() if v)
        closes = [ln for ln in sent if ln.startswith("CLOSEPOSITION")]
        return q, closes, alerts[n0:]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    q, closes, al = scenario(other_lane=False)
    check("single lane: the late stop fill (SHORT 2) is closed at once, as before", q == 0 and closes, (q, closes))
    check("single lane: the late-fill alert as before", any("AFTER" in str(a) for a in al), str(al)[:300])
    q, closes, al = scenario(other_lane=True)
    check("shared account (another lane LONG 1): NOT closed (net SHORT 1 left, the other trade untouched)", not closes and q == -1,
          (q, closes))
    check("shared account: ONE alert, close the extra by hand", sum("by hand" in str(a) for a in al) == 1, str(al)[:400])
    bad = [n for n, ok in RESULTS if not ok]
    print(f"nt late fill shared: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
