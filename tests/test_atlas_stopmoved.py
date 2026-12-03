"""day-atlasmiss (2026-12-02): ATLAS funded's record stayed OPEN after its broker stop filled.

02:30 ET MACD LONG 2 MNQ @ 27,257.50 (stop 27,236.25, target 27,427.50 = 8R). The owner dragged ATLAS funded's stop to breakeven
in NinjaTrader; it filled there (NinjaTrader realized -$1). The adapter retired its leg "stop filled", but account B books exits
only from the model, which ran on to its 8R target: B said "still open" every 5 min and skipped every ATLAS entry. Now:

  A  adapter: a stop filled clearly better than the bot's stop = moved by hand: the exit fill + "stop_moved" ride on the retired
     leg, the order problem is noted (status post), the normal stop fill is not flagged
  B  account B books it at once from the real fill ("STOP (moved by hand)", $ from the fill), frees the account, sends no order;
     an ordinary bracket fill is left to the model for BRACKET_GRACE_S, then booked from the fill if the model never did;
     the owner's Close (filled-then-flat) stays the HAND CLOSE path
  C  entries that never filled: rejected / cancelled after the first answer / working-then-expired are retired by the adapter
     and dropped by B ("entry not filled", no $, one push with the reason); a still-working entry is never treated as dead
  D  the status post's "op" block: the last order problem per lane, no account ids

    python -X utf8 -m tests.test_atlas_stopmoved     # a few seconds, temp folders only, nothing sent to a broker
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import hand_truth as HT  # noqa: E402
from engine import ninjatrader as NT  # noqa: E402
from tests import test_atlas_miss as AM  # noqa: E402
from tools import pc_report as PR  # noqa: E402

FAILS = []
ET0 = int(dt.datetime(2026, 12, 2, 2, 30, tzinfo=NT.ET).timestamp())
ENTRY, STOP, TARGET = 27257.5, 27236.25, 27427.5


def check(name, ok, detail=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(detail)[:500]}"), flush=True)
    if not ok:
        FAILS.append(name)


def adapter(tmp, now):
    folder = os.path.join(tmp, "NinjaTrader 8")
    fake = NT._FakeNT(folder, price=ENTRY)
    cfg = {"adapter": "ninjatrader", "sym": "NQ", "armed": True, "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
           "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, "ninjatrader_state_acctb.json"),
           "nt_audit_log": os.path.join(tmp, "oif.log")}
    ad = NT.NinjaTraderAdapter(cfg, clock=lambda: now[0])
    ad._test_cfg = cfg
    ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
    ad._alert_fn = lambda *_: None
    return ad, fake


def tick(ad, fake, now, n=1, step=5):
    for _ in range(n):
        fake.process()
        now[0] += step
        ad.tick()


def part_a(tmp):
    now = [ET0 + 5]
    ad, fake = adapter(tmp, now)
    r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": STOP, "target": TARGET, "entry": ENTRY, "entry_t": ET0})
    lg = ad.legs[0] if ad.legs else {}
    check("A: the 02:30 LONG 2 MNQ goes in with its stop + target (Sim stand-in)", r.get("ok") and lg.get("status") == "protected", r)
    # the owner drags the stop to breakeven in NinjaTrader: same order id, new price (NinjaTrader keeps the order)
    fake.orders[lg["stop_id"]]["stop"] = ENTRY
    fake.move(ENTRY)                                   # price comes back to the entry: the moved stop fills there
    tick(ad, fake, now)
    h = ad.history[-1] if ad.history else {}
    check("A: retired 'stop filled' with the exit fill on the leg and stop_moved (fill 21 pts better than the bot's stop)",
          not ad.legs and h.get("closed") == "stop filled" and h.get("exit_fill_px") == ENTRY and h.get("stop_moved") is True
          and h.get("exit_kind") == "STOP", h)
    op = ad.order_problem or {}
    check("A: the order problem is noted for the status post (no account name)",
          "moved by hand" in op.get("text", "") and ad.account not in op.get("text", ""), op)
    st = json.load(open(ad.state_path, encoding="utf-8"))
    check("A: ... and saved in the adapter's state file", (st.get("order_problem") or {}).get("text") == op.get("text"), st.get("order_problem"))
    ad2 = NT.NinjaTraderAdapter(dict(ad._test_cfg), clock=lambda: now[0])
    check("A: ... and restored after a restart", (ad2.order_problem or {}).get("text") == op.get("text"), ad2.order_problem)

    # an ordinary stop fill at the bot's own stop: not flagged
    tmp2 = tempfile.mkdtemp(dir=tmp)
    now2 = [ET0 + 5]
    adb, fakeb = adapter(tmp2, now2)
    adb.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": STOP, "target": TARGET, "entry": ENTRY, "entry_t": ET0})
    fakeb.move(STOP - 1.0)
    tick(adb, fakeb, now2)
    hb = adb.history[-1] if adb.history else {}
    check("A: a normal stop fill (at the bot's stop) is not 'moved by hand'", hb.get("closed") == "stop filled"
          and hb.get("exit_fill_px") == STOP and not hb.get("stop_moved") and adb.order_problem is None, hb)


def lane(tmp, history, now, legs=None):
    ad = AM.NTStub(legs=legs)
    ad.history = list(history)
    bot, B = AM.make(tmp, ad, now=now)
    bot.state["price"] = 27390.0                       # the market at 6.46R when the record was seen
    B.open_t = ET0
    B.prov[ET0] = {"key": "macd_sweep", "short": "MACD", "qty": 2, "dir": 1, "entry": ENTRY, "fill": ENTRY, "stop": STOP,
                   "target": TARGET, "day": "2026-12-02"}
    return bot, B, ad


def leg(closed, exit_px, closed_at, moved=False, kind="STOP", filled=2):
    return {"entry_t": ET0, "dir": 1, "filled": filled, "fill_px": ENTRY, "instrument": "MNQ 12-26", "stop": STOP, "closed": closed,
            "closed_at": closed_at, "exit_fill_px": exit_px, "exit_kind": kind, **({"stop_moved": True} if moved else {})}


def part_b(tmp):
    from engine.sizing import LIVE_COMM
    tc = ET0 + 1200
    # 1) the 12-02 case: stop moved to breakeven by hand, filled at 27,257.75
    bot, B, ad = lane(tmp, [leg("stop filled", 27257.75, tc, moved=True)], tc + 10)
    ok = B.heal_hand_close("NQ", tc + 10)
    rows = [r for r in B.ledger if r.get("side") == "exit"]
    want = round(2 * ((27257.75 - ENTRY) * 2.0 - float(LIVE_COMM)), 2)
    check("B: 12-02 case booked at once as 'STOP (moved by hand)', $ from the real fill, not the model's +$680",
          ok and len(rows) == 1 and rows[0]["reason"] == "STOP (moved by hand)" and rows[0]["pnl"] == want
          and rows[0]["pnl_src"] == "fill" and rows[0]["pnl_est"] is False, rows)
    check("B: account B freed (open_t None, record final), the close in its day's book, no order sent",
          B.open_t is None and B.prov[ET0]["final"] and B.prov[ET0]["flat"]["reason"] == "STOP (moved by hand)"
          and any(len(c) > 3 and int(c[3]) == ET0 for c in B.closes) and ad.sent == [], (B.open_t, B.closes, ad.sent))
    check("B: the log line says the broker's stop closed it, not 'by hand'",
          any("broker's STOP (moved by hand) closed the LONG 2 MNQ" in t for _, t in bot.logs), bot.logs[-3:])
    check("B: the model's later 8R exit can no longer book it (final + seen)", ("exit", "macd_sweep", ET0) in B.seen)
    check("B: a second poll books nothing more", B.heal_hand_close("NQ", tc + 70) is False and len(B.ledger) == 1)

    # 2) an ordinary stop fill: the model books it (grace), only after BRACKET_GRACE_S the fill does
    bot, B, ad = lane(tmp, [leg("stop filled", STOP - 0.25, tc)], tc + 30)
    check("B: a normal stop fill is left to the model's own exit first (no booking inside the grace)",
          B.heal_hand_close("NQ", tc + 30) is False and B.open_t == ET0 and not B.ledger)
    ok = B.heal_hand_close("NQ", tc + HT.BRACKET_GRACE_S + 1)
    rows = [r for r in B.ledger if r.get("side") == "exit"]
    check("B: ... the model never booked it -> booked 'STOP' from the fill after the grace, account freed",
          ok and rows and rows[0]["reason"] == "STOP" and rows[0]["pnl_src"] == "fill" and B.open_t is None, rows)
    bot, B, ad = lane(tmp, [leg("target filled", TARGET, tc, kind="TARGET")], tc + HT.BRACKET_GRACE_S + 1)
    B.heal_hand_close("NQ", tc + HT.BRACKET_GRACE_S + 1)
    rows = [r for r in B.ledger if r.get("side") == "exit"]
    check("B: a target fill the model never booked -> 'TARGET' at +$680 less costs",
          rows and rows[0]["reason"] == "TARGET" and abs(rows[0]["pnl"] - round(2 * ((TARGET - ENTRY) * 2.0 - float(LIVE_COMM)), 2)) < 0.01,
          rows)
    # 3) filled-then-flat (the owner's Close): still the hand-close path
    h = {"entry_t": ET0, "dir": 1, "filled": 2, "fill_px": ENTRY, "instrument": "MNQ 12-26", "closed": "closed outside the bot",
         "closed_at": tc}
    bot, B, ad = lane(tmp, [h], tc + 10)
    B.heal_hand_close("NQ", tc + 10)
    check("B: filled-then-flat (Close in NinjaTrader) stays HAND CLOSE", [r.get("reason") for r in B.ledger] == ["HAND CLOSE"],
          B.ledger)
    # 4) no-ops
    for label, hist, legs in (("a leg still open", [leg("stop filled", ENTRY, tc, moved=True)], [{"entry_t": ET0, "status": "protected"}]),
                              ("stop filled, remainder closed (not the whole position)",
                               [leg("stop filled, remainder closed", ENTRY, tc, moved=True)], None),
                              ("no exit fill on the leg (an older adapter)", [{**leg("stop filled", ENTRY, tc), "exit_fill_px": None}], None),
                              ("another entry's leg", [{**leg("stop filled", ENTRY, tc, moved=True), "entry_t": ET0 - 300}], None)):
        bot, B, ad = lane(tmp, hist, tc + HT.BRACKET_GRACE_S + 5, legs=legs)
        r = B.heal_hand_close("NQ", tc + HT.BRACKET_GRACE_S + 5)
        check(f"B no-op: {label}", r is False and B.open_t == ET0 and not B.ledger and ad.sent == [])
    # 5) the extras / LiveBot use the same helper
    hh, why = HT.closed_leg(type("A", (), {"legs": [], "history": [leg("stop filled", ENTRY, tc, moved=True)]})(), ET0, tc + 1)
    check("helper: closed_leg -> STOP (moved by hand) with the fill (shared by LiveBot / the extras / ATLAS lanes)",
          why == "STOP (moved by hand)" and hh["exit_fill_px"] == ENTRY)
    two = [{**leg("target filled", TARGET, tc, kind="TARGET"), "instrument": "NQ 12-26", "filled": 1},
           {**leg("target filled", TARGET, tc, kind="TARGET"), "filled": 2}]
    hh, why = HT.closed_leg(type("A", (), {"legs": [], "history": two})(), ET0, tc + HT.BRACKET_GRACE_S + 1)
    check("helper: minis + micros merged into one MNQ-equivalent leg (1 NQ + 2 MNQ = 12)", why == "TARGET" and hh["filled"] == 12, hh)


def part_c(tmp):
    from engine import account_b as AB
    # adapter level: entry REJECTED after the first answer (market held, then refused)
    for label, setup, expect in (("rejected after the first answer", "reject", "entry rejected"),
                                 ("working, never filled, cancelled by the bot (expired)", "expire", "entry cancelled (cancel confirmed)")):
        t2 = tempfile.mkdtemp(dir=tmp)
        now = [ET0 + 5]
        ad, fake = adapter(t2, now)
        fake.hold_market = True
        r = ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": STOP, "target": TARGET, "entry": ENTRY, "entry_t": ET0})
        lg = ad.legs[0] if ad.legs else {}
        check(f"C {label}: answered NOT OK (fill not reported yet), the leg pending", r.get("ok") is False and lg.get("status") == "pending",
              r)
        check(f"C {label}: while the entry still WORKS it is never 'never placed'",
              NT.entry_never_placed(ad, ET0, r, now=now[0]) is False)
        if setup == "reject":
            o = fake.orders[lg["entry_id"]]
            o["state"] = "REJECTED"
            fake._state(lg["entry_id"], o)
            tick(ad, fake, now)
        else:
            now[0] += ad.pending_timeout + 1
            tick(ad, fake, now)                        # the bot sends the CANCEL (cancel_pending, not retired yet)
            check(f"C {label}: past the timeout the bot cancels first (cancel_pending, still a leg, not retired)",
                  ad.legs and ad.legs[0]["status"] == "cancel_pending" and not ad.history, [x.get("status") for x in ad.legs])
            check(f"C {label}: ... and a cancel_pending entry is still not 'never placed'",
                  NT.entry_never_placed(ad, ET0, r, now=now[0]) is False)
            tick(ad, fake, now)                        # NinjaTrader confirms CANCELLED
        h = ad.history[-1] if ad.history else {}
        check(f"C {label}: retired '{expect}', nothing filled", not ad.legs and str(h.get("closed", "")).startswith(expect)
              and int(h.get("filled") or 0) == 0, h)
        check(f"C {label}: the retired leg (old status kept) no longer blocks entry_never_placed (the 12-02 fix)",
              NT.entry_never_placed(ad, ET0, r, now=now[0]) is True)
        check(f"C {label}: the order problem is noted", "entry" in (ad.order_problem or {}).get("text", ""), ad.order_problem)
        # account B drops the record: no $, freed, one push with NinjaTrader's reason
        t3 = tempfile.mkdtemp(dir=tmp)
        bot, B = AM.make(t3, ad, now=now[0])
        B.open_t = ET0
        B.prov[ET0] = {"key": "macd_sweep", "short": "MACD", "qty": 2, "dir": 1, "entry": ENTRY, "day": "2026-12-02"}
        B.ledger.append({"side": "buy", "entry_t": ET0, "qty": 2, "result": r})
        B.reconcile_unplaced(now[0])
        pushes = [p for p in bot.pushed if "NOT placed" in str(p.get("title"))]
        check(f"C {label}: account B drops it as 'entry not filled' (open_t freed, nothing booked, one push with the reason)",
              B.open_t is None and B.prov[ET0].get("not_placed") and not B.closes and len(pushes) == 1
              and "entry not filled" in pushes[0].get("body", "") and expect.split(" (")[0] in pushes[0].get("body", ""),
              (B.open_t, B.prov[ET0], pushes))
    assert AB  # imported for the lane class


def part_d(tmp):
    d = os.path.join(tmp, "rep", "data")
    os.makedirs(d)
    now = ET0 + 3600
    json.dump({"order_problem": {"t": ET0 + 1200, "text": "stop filled at 27257.75, not at the bot's stop 27236.25: moved by hand"}},
              open(os.path.join(d, "ninjatrader_state_acctb.json"), "w"))
    json.dump({"order_problem": {"t": ET0 + 60, "text": "entry REJECTED by NinjaTrader / the broker: account 1234567890 locked"}},
              open(os.path.join(d, "ninjatrader_state_x123456789combo_.json"), "w"))
    json.dump({"order_problem": {"t": ET0 - 5 * 86400, "text": "old"}}, open(os.path.join(d, "ninjatrader_state.json"), "w"))
    json.dump({"order_problem": {"t": ET0, "text": "self-test"}}, open(os.path.join(d, "ninjatrader_state_simcheck.json"), "w"))
    op = PR.order_problems(os.path.join(tmp, "rep"), now=now)
    blob = json.dumps(op)
    check("D: 'op' = the last problem per lane (atlas + the combo lane), newest first; old and self-test files left out",
          op and list(op) == ["atlas", "x#combo"] and op["atlas"][0] == ET0 + 1200 and "moved by hand" in op["atlas"][1], op)
    check("D: no account ids in it (long digit runs masked)", "1234567890" not in blob and "123456789" not in blob, blob)
    out = PR.full({"t": now, "op": op})
    check("D: full() carries it as an ext block", out.get("op") == op and "op" in PR.EXT_ORDER and "op" not in PR.CORE_KEYS)
    check("D: no file / no problem -> None", PR.order_problems(os.path.join(tmp, "nothing"), now=now) is None)


def part_e(tmp):
    """red team (day-atlasmiss-rt): the bot's OWN stop move that fills before its verify is not 'moved by hand'; a partial
    exit on the sibling leg is part of the exit price; BLITZ never shows in the public 'op' block."""
    now = [ET0 + 5]
    t1 = tempfile.mkdtemp(dir=tmp)
    ad, fake = adapter(t1, now)
    ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": STOP, "target": TARGET, "entry": ENTRY, "entry_t": ET0})
    fake.move(ENTRY + 30)
    tick(ad, fake, now)
    m = ad.send({"side": "modify", "stop": ENTRY, "entry_t": ET0})
    lg = ad.legs[0] if ad.legs else {}
    lg["stop"] = STOP                         # the race: the CHANGE filled before the verify read it, so lg["stop"] stayed old
    check("E: the bot's own stop move is remembered as stop_req", m.get("ok") and lg.get("stop_req") == ENTRY, (m, lg.get("stop_req")))
    fake.move(ENTRY - 0.25)
    tick(ad, fake, now)
    h = ad.history[-1] if ad.history else {}
    check("E: a fill at the bot's own requested stop is NOT 'moved by hand' (no instant booking, no 'moved' problem)",
          h.get("closed") == "stop filled" and not h.get("stop_moved") and "moved by hand" not in str((ad.order_problem or {}).get("text")), h)
    hh, why = HT.closed_leg(ad, ET0, now[0] + 10)
    check("E: ... so the model's own BE exit books it inside the grace (closed_leg waits)", hh is None and why is None, why)

    now = [ET0 + 5]
    t2 = tempfile.mkdtemp(dir=tmp)
    ad, fake = adapter(t2, now)
    ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": STOP, "target": TARGET, "entry": ENTRY, "entry_t": ET0})
    lg = ad.legs[0]
    fake._fill(lg["target_id"], 1, TARGET)    # the target fills 1 of 2 (thin book)
    tick(ad, fake, now)
    fake.move(STOP - 1.0)                     # then the resized stop takes the other 1
    tick(ad, fake, now, n=2)
    h = ad.history[-1] if ad.history else {}
    want = round((STOP + TARGET) / 2, 2)
    check("E: partial target + stop: the exit price blends both fills and the qty is the whole position",
          h.get("closed") == "stop filled" and h.get("exit_fill_px") == want and h.get("exit_qty") == 2, h)

    d = os.path.join(tmp, "repb", "data")
    os.makedirs(d)
    json.dump({"order_problem": {"t": ET0 + 60, "text": "entry REJECTED"}}, open(os.path.join(d, "ninjatrader_state_blitzlane.json"), "w"))
    json.dump({"order_problem": {"t": ET0 + 30, "text": "entry REJECTED"}}, open(os.path.join(d, "ninjatrader_state_acctb.json"), "w"))
    for tag in ("acctc", "acctrb", "acctrb2", "acctrb3"):   # e6-hideblitz: BLITZ's account C + BLITZ on each Rapid (engine/rapid_blitz "acctrb*")
        json.dump({"order_problem": {"t": ET0 + 90, "text": "stop moved"}}, open(os.path.join(d, f"ninjatrader_state_{tag}.json"), "w"))
    json.dump({"order_problem": {"t": ET0 + 20, "text": "entry REJECTED"}}, open(os.path.join(d, "ninjatrader_state_acctr2.json"), "w"))
    op = PR.order_problems(os.path.join(tmp, "repb"), now=ET0 + 600)
    check("E: BLITZ's lanes (blitzlane, account C acctc, BLITZ on the Rapids acctrb / acctrb2 / acctrb3) never appear in the public 'op' "
          "block; the Rapid #2's ATLAS lane does", op and list(op) == ["atlas", "acctr2"], op)


def main():
    tmp = tempfile.mkdtemp(prefix="le_stopmoved_")
    saved = {k: os.environ.get(k) for k in (NT.LIVE_ENV, "NINJATRADER_ACCOUNT", "NINJATRADER_FOLDER", NT.ALLOW_ENV)}
    for k in saved:
        os.environ.pop(k, None)
    try:
        part_a(tmp)
        part_b(tmp)
        part_c(tmp)
        part_d(tmp)
        part_e(tmp)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
