"""A withdrawn scale-in add that NinjaTrader ran anyway is protected (find-bot 2026-12-02).

    python -X utf8 -m tests.test_nt_add_withdrawn        (~2 s, offline: engine/ninjatrader._FakeNT, Sim101)

add_to_position marked an add whose order file was withdrawn (NinjaTrader did not take it within ack_wait) "rejected" at
once. NinjaTrader can read the file at the last moment (the entry's withdrawn list is watched for that reason); tick()
only follows adds "sent" / "cancel_sent", so a late run never grew the stop / target: those micros had no stop until a
bracket leg filled. Now the withdrawn add stays watched for pending_timeout: a late fill grows the bracket; no report in
that window -> "rejected" (no cancel), and the next add is allowed again.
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


def _world():
    tmp = tempfile.mkdtemp(prefix="nt_addwd_")
    folder = os.path.join(tmp, "NinjaTrader 8")
    fake = _FakeNT(folder)
    now = [dt.datetime(2026, 12, 3, 10, 5, tzinfo=ET).timestamp()]
    cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
           "nt_session_from": 480, "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, "s.json"),
           "nt_audit_log": os.path.join(tmp, "a.log"), "nt_instrument": "MNQ 12-26"}
    ad = NinjaTraderAdapter(cfg, clock=lambda: now[0])
    ad._alert_fn = lambda *a, **k: None
    ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
    T = int(now[0])
    r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": 24990, "target": 25080, "entry": 25020, "entry_t": T})
    assert r.get("ok"), r
    return tmp, fake, ad, now, T


def add(ad, T, n):
    lg = ad.legs[0]
    return ad.add_to_position({"sym": "NQ", "side": "add", "qty": 1, "stop": lg["stop"], "entry_t": T, "n": n, "dir": 1})


def ticks(ad, fake, now, k=3, step=5):
    for _ in range(k):
        now[0] += step
        ad.tick()
        fake.process()


def case_ran_late():
    tmp, fake, ad, now, T = _world()
    try:
        fake.running = False
        r = add(ad, T, 1)
        fake.running = True
        a = (ad.legs[0].get("adds") or [{}])[0]
        check("add withdrawn: answer NOT OK", r.get("ok") is False and "did not pick up" in str(r.get("error")), str(r)[:200])
        fake._do(place_line("Sim101", "MNQ 12-26", "BUY", 1, "MARKET", order_id=a["id"]))     # NinjaTrader ran it anyway
        ticks(ad, fake, now)
        lg = ad.legs[0]
        q = sum(v[0] for v in fake.pos.values() if v)
        check("the late add is seen: position 3, the stop / target cover 3", q == 3 and lg["bracket_qty"] == 3
              and int(fake.orders[lg["stop_id"]]["qty"]) == 3, f"broker {fake.pos}, bracket {lg['bracket_qty']}, "
              f"stop qty {fake.orders[lg['stop_id']].get('qty')}, add {a}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_never_ran():
    tmp, fake, ad, now, T = _world()
    try:
        fake.running = False
        add(ad, T, 1)
        fake.running = True
        ticks(ad, fake, now, k=2, step=ad.pending_timeout)
        lg = ad.legs[0]
        a = lg["adds"][0]
        check("withdrawn add never ran: 'rejected' after the window, bracket still 2", a["status"] == "rejected"
              and lg["bracket_qty"] == 2, str(a))
        r = add(ad, T, 2)
        check("withdrawn add never ran: the next add goes in", r.get("ok") is True and lg["bracket_qty"] == 3, str(r)[:200])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case_flatten_pending():
    """Red team: a flatten while the withdrawn add is still 'sent': the retired leg must not stay watched for 4 h."""
    tmp, fake, ad, now, T = _world()
    try:
        fake.running = False
        add(ad, T, 1)
        fake.running = True
        ad.send({"side": "exit", "reason": "TARGET", "entry_t": T})
        check("flatten with a withdrawn add pending: the retired leg is watched (the add may still run)", len(ad.watch) == 1,
              len(ad.watch))
        ticks(ad, fake, now, k=2, step=ad.pending_timeout)
        a = (ad.history[-1].get("adds") or [{}])[0] if ad.history else {}
        check("... never reported within the window: 'rejected', the watch ends (not 4 h)", not ad.watch,
              f"watch {len(ad.watch)}, add {[x.get('adds') for x in ad.watch]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    case_ran_late()
    case_never_ran()
    case_flatten_pending()
    bad = [n for n, ok in RESULTS if not ok]
    print(f"nt add withdrawn: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
