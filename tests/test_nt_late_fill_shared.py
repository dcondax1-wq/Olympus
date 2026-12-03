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


def _mk():
    tmp = tempfile.mkdtemp(prefix="nt_lfshared2_")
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


def _trade_slow_cancel(fake, ad, now):
    """Open + close one trade whose stop / target cancels do not land: returns its stop id (the leg stays watched)."""
    T = int(now[0])
    r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": T})
    assert r.get("ok"), r
    stop_id = ad.legs[0]["stop_id"]
    orig0 = ad._send_lines
    ad._send_lines = lambda lines, label: orig0([ln for ln in lines if not ln.startswith("CANCEL")], label) \
        if [ln for ln in lines if not ln.startswith("CANCEL")] else {"ok": True, "picked_up": True}
    ad.send({"side": "exit", "reason": "TIME", "entry_t": T})
    ad._send_lines = orig0
    for x in ad.watch:
        x["watch"]["cancel_at"] = now[0] + 3600
    o = fake.orders.get(stop_id) or {}
    if o.get("state") in ("CANCELLED", "CANCELED"):
        o["state"] = "WORKING"
    now[0] += 60
    return stop_id


def _pos_path(fake):
    return os.path.join(fake.out, "MNQ 12-26 Globex_Sim101_Position.txt") if hasattr(fake, "out") else None


def case_lag():
    """Red team (stalealert4, REAL): the position file is written one tick AFTER the order report."""
    tmp, fake, ad, now, alerts = _mk()
    try:
        fake.close_cancels = False
        stop_id = _trade_slow_cancel(fake, ad, now)
        pp = [os.path.join(dp, f) for dp, _, fs in os.walk(tmp) for f in fs if f.endswith("_Sim101_Position.txt")]
        old = {q: (open(q).read(), os.path.getmtime(q)) for q in pp}
        fake._fill(stop_id, 2, 24990.0)
        for q, (txt, mt) in old.items():               # NinjaTrader has not rewritten the position file yet
            with open(q, "w") as fh:
                fh.write(txt)
            os.utime(q, (mt, mt))
        now[0] += 5
        ad.tick()
        fake._write_pos("Sim101", "MNQ 12-26")          # the position file catches up (LONG 0 -> SHORT 2)
        for _ in range(3):
            now[0] += 35
            ad.tick()
            fake.process()
        q = sum(v[0] for v in fake.pos.values() if v)
        check("position file one tick late: the late SHORT 2 is still closed (never cleared as flat)", q == 0, f"broker {fake.pos}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_two_legs():
    """Red team (stalealert4, minor 1): two closed trades' stops fill late on one contract: compare the SUM."""
    tmp, fake, ad, now, alerts = _mk()
    try:
        fake.close_cancels = False
        s1 = _trade_slow_cancel(fake, ad, now)
        s2 = _trade_slow_cancel(fake, ad, now)
        fake._fill(s1, 2, 24990.0)
        fake._fill(s2, 2, 24990.0)
        n0 = len(alerts)
        for _ in range(3):
            now[0] += 35
            ad.tick()
            fake.process()
        q = sum(v[0] for v in fake.pos.values() if v)
        check("two watched legs fill late (SHORT 4 = -2 + -2): closed, not alert-only", q == 0, f"broker {fake.pos}")
        check("... no 'by hand' alert", not any("by hand" in str(a) for a in alerts[n0:]), str(alerts[n0:])[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_rearm():
    """Red team (stalealert4, minor 2): alert-only while another lane's trade is open; once it ends, close the rest."""
    tmp, fake, ad, now, alerts = _mk()
    try:
        fake.close_cancels = False
        stop_id = _trade_slow_cancel(fake, ad, now)
        fake._do(place_line("Sim101", "MNQ 12-26", "BUY", 1, "MARKET", order_id="OTHERLANE1E"))
        fake.process()
        fake._fill(stop_id, 2, 24990.0)                  # net SHORT 1: alert only
        for _ in range(2):
            now[0] += 35
            ad.tick()
            fake.process()
        q1 = sum(v[0] for v in fake.pos.values() if v)
        fake._do(place_line("Sim101", "MNQ 12-26", "SELL", 1, "MARKET", order_id="OTHERLANE1X"))   # the other lane exits
        fake.process()
        for _ in range(3):
            now[0] += 35
            ad.tick()
            fake.process()
        q2 = sum(v[0] for v in fake.pos.values() if v)
        check("re-arm: alert-only while the other trade was open (SHORT 1 kept)", q1 == -1, q1)
        check("re-arm: the other trade ended (SHORT 2 = the late fill): closed now", q2 == 0, f"broker {fake.pos}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_missing_file():
    """Red team (stalealert5): the position file is missing (outgoing wiped on a NinjaTrader restart) for > 10 s after a
    late fill: never read as a fresh FLAT (leftover kept); once the file is back, the late lot is closed."""
    tmp, fake, ad, now, alerts = _mk()
    try:
        fake.close_cancels = False
        stop_id = _trade_slow_cancel(fake, ad, now)
        fake._fill(stop_id, 2, 24990.0)
        pp = [os.path.join(dp, f) for dp, _, fs in os.walk(tmp) for f in fs if f.endswith("_Sim101_Position.txt")]
        for q in pp:
            os.remove(q)                               # NinjaTrader restarted: outgoing\ position files gone
        for _ in range(3):
            now[0] += 20                               # > LATE_POS_WAIT_S
            ad.tick()
        kept = any((x.get("watch") or {}).get("leftover") or (x.get("watch") or {}).get("no_close") for x in ad.watch)
        miss = [a for a in alerts if "position file is missing" in str(a)]
        check("position file missing > 10 s: ONE alert (late fill, check NinjaTrader Positions), nothing sent",
              len(miss) == 1, str(alerts)[-400:])
        check("position file missing > 10 s after a late fill: still watched (never cleared as flat)", kept,
              [x.get("watch") for x in ad.watch])
        fake._write_pos("Sim101", "MNQ 12-26")          # the file is back: SHORT 2
        for _ in range(3):
            now[0] += 35
            ad.tick()
            fake.process()
        q = sum(v[0] for v in fake.pos.values() if v)
        check("... the file is back: the late SHORT 2 is closed", q == 0, f"broker {fake.pos}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_missing_4h():
    """Red team (stalealert6): the file never comes back: the 4 h watch cap alerts (it was silent with held False)."""
    tmp, fake, ad, now, alerts = _mk()
    try:
        fake.close_cancels = False
        stop_id = _trade_slow_cancel(fake, ad, now)
        fake._fill(stop_id, 2, 24990.0)
        for q in [os.path.join(dp, f) for dp, _, fs in os.walk(tmp) for f in fs if f.endswith("_Sim101_Position.txt")]:
            os.remove(q)
        ad.tick()
        n0 = len(alerts)
        now[0] += 4 * 3600 + 60
        ad.tick()
        check("4 h cap with the late fill unresolved: the drop alerts", any("stopped watching" in str(a) for a in alerts[n0:]),
              str(alerts[n0:])[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    case_missing_file()
    case_missing_4h()
    case_lag()
    case_two_legs()
    case_rearm()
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
