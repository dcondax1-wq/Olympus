"""find-leak-handmove2 (2026-12-02): a TARGET the owner pulls in by hand is booked at once from its real fill, like a moved stop.

day-atlasmiss(-rt) already books a stop moved by hand at once ("STOP (moved by hand)") and any other bracket fill the model did not
book after BRACKET_GRACE_S (7 min). Left open: the owner drags the target closer, it fills there, and within those 7 min the model
makes its OWN exit (stop / BE / time / 15:55): the model's exit is then booked at the model's price (a $ that never happened) and
the account stays "in trade" until it does. Now a target filled > STOP_MOVED_PTS short of the bot's target (a limit fills at its
price or better, so a normal target fill never trips it) is flagged target_moved and booked at once: "TARGET (moved by hand)",
$ from the fill. One booking path (hand_truth.closed_leg), so never a double booking with the model's exit.

    python -X utf8 -m tests.test_hand_move          # seconds, temp folders only, nothing sent to a broker
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import hand_truth as HT  # noqa: E402
from tests import test_atlas_stopmoved as SM  # noqa: E402

FAILS = []
ET0, ENTRY, STOP, TARGET = SM.ET0, SM.ENTRY, SM.STOP, SM.TARGET
PULLED = 27380.0                                     # the owner's target, 47.5 pts short of the bot's 8R target


def check(name, ok, detail=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(detail)[:500]}"), flush=True)
    if not ok:
        FAILS.append(name)


def adapter_part(tmp):
    now = [ET0 + 5]
    ad, fake = SM.adapter(tmp, now)
    ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": STOP, "target": TARGET, "entry": ENTRY, "entry_t": ET0})
    lg = ad.legs[0] if ad.legs else {}
    fake.orders[lg["target_id"]]["limit"] = PULLED   # the owner drags the target closer in NinjaTrader (same order id)
    fake.move(PULLED + 0.25)
    SM.tick(ad, fake, now)
    h = ad.history[-1] if ad.history else {}
    check("adapter: a target filled 47.5 pts short of the bot's target -> target_moved + the exit fill on the leg",
          h.get("closed") == "target filled" and h.get("exit_fill_px") == PULLED and h.get("target_moved") is True
          and not h.get("stop_moved"), h)
    check("adapter: the order problem is noted ('target ... moved by hand')", "target" in str((ad.order_problem or {}).get("text"))
          and "moved by hand" in str((ad.order_problem or {}).get("text")), ad.order_problem)
    tmp2 = tempfile.mkdtemp(dir=tmp)
    now2 = [ET0 + 5]
    adb, fakeb = SM.adapter(tmp2, now2)
    adb.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": STOP, "target": TARGET, "entry": ENTRY, "entry_t": ET0})
    fakeb.move(TARGET + 1.0)
    SM.tick(adb, fakeb, now2)
    hb = adb.history[-1] if adb.history else {}
    check("adapter: a normal target fill (at the bot's target) is not 'moved'", hb.get("closed") == "target filled"
          and not hb.get("target_moved") and adb.order_problem is None, hb)


def bot_change_part(tmp):
    """red team (lead, 2026-12-02): the bot's OWN target CHANGE (the scale-in Sim proof engine/ninjatrader._add_proof puts the target
    20 pts under the market) must never read as 'moved by hand'."""
    from engine import ninjatrader as NT
    now = [ET0 + 5]
    ad, fake = SM.adapter(tempfile.mkdtemp(dir=tmp), now)
    ad.send({"sym": "NQ", "side": "buy", "qty": 2, "stop": STOP, "target": TARGET, "entry": ENTRY, "entry_t": ET0})
    lg = ad.legs[0] if ad.legs else {}
    fake.fill_on_change = True
    ad._send_lines([NT.change_line(lg["target_id"], limit=ENTRY - 20.0)], "SIM PROOF: TARGET UNDER THE MARKET")
    fake.move(ENTRY - 19.0)
    SM.tick(ad, fake, now)
    h = ad.history[-1] if ad.history else {}
    check("bot's own target CHANGE (scale-in proof) filled -> NOT target_moved, no 'moved by hand' problem",
          h.get("closed") == "target filled" and not h.get("target_moved")
          and "moved by hand" not in str((ad.order_problem or {}).get("text")), (h.get("target_moved"), h.get("target_req"), ad.order_problem))
    check("... the bot's requested target rides on the leg (target_req)", h.get("target_req") == ENTRY - 20.0, h.get("target_req"))


def restore_part(tmp):
    """red team LOW: an E5 (target_rr) bracket found already at NinjaTrader after a crash may carry a recomputed target that is not
    the price NinjaTrader holds: its target fill is never 'moved by hand'."""
    src = open(os.path.join(ROOT, "engine", "ninjatrader.py"), encoding="utf-8").read()
    i = src.index("were already at NinjaTrader: not sent again")
    j = src.rindex("def _protect", 0, i)
    check("restore: the 'bracket already placed' path marks an E5 leg target_px_unsure", 'lg["target_px_unsure"] = True' in src[j:i])
    check("restore: _tick_leg skips target_moved for a target_px_unsure leg", 'not lg.get("target_px_unsure")' in src)


def leg(exit_px, closed_at, moved=True):
    return {"entry_t": ET0, "dir": 1, "filled": 2, "fill_px": ENTRY, "instrument": "MNQ 12-26", "stop": STOP, "target": TARGET,
            "closed": "target filled", "closed_at": closed_at, "exit_fill_px": exit_px, "exit_kind": "TARGET",
            **({"target_moved": True} if moved else {})}


def lane_part(tmp):
    from engine.sizing import LIVE_COMM
    tc = ET0 + 1200
    bot, B, ad = SM.lane(tmp, [leg(PULLED, tc)], tc + 10)
    ok = B.heal_hand_close("NQ", tc + 10)
    rows = [r for r in B.ledger if r.get("side") == "exit"]
    want = round(2 * ((PULLED - ENTRY) * 2.0 - float(LIVE_COMM)), 2)
    check("ATLAS lane: a moved target booked AT ONCE (inside the grace) as 'TARGET (moved by hand)', $ from the fill",
          ok and len(rows) == 1 and rows[0]["reason"] == "TARGET (moved by hand)" and rows[0]["pnl"] == want
          and rows[0]["pnl_src"] == "fill", rows)
    check("ATLAS lane: freed, final, the model's later exit marked seen, no order sent",
          B.open_t is None and B.prov[ET0]["final"] and ("exit", "macd_sweep", ET0) in B.seen and ad.sent == [])
    check("ATLAS lane: no double booking on the next polls (incl. after the grace)",
          B.heal_hand_close("NQ", tc + 70) is False and B.heal_hand_close("NQ", tc + HT.BRACKET_GRACE_S + 5) is False
          and len([r for r in B.ledger if r.get("side") == "exit"]) == 1
          and sum(1 for c in B.closes if len(c) > 3 and int(c[3]) == ET0) == 1, B.ledger)
    bot, B, ad = SM.lane(tmp, [leg(TARGET, tc, moved=False)], tc + 10)
    check("ATLAS lane: an ordinary target fill still waits for the model inside the grace (unchanged)",
          B.heal_hand_close("NQ", tc + 10) is False and B.open_t == ET0 and not B.ledger)
    hh, why = HT.closed_leg(type("A", (), {"legs": [], "history": [leg(PULLED, tc)]})(), ET0, tc + 1)
    check("helper: closed_leg -> 'TARGET (moved by hand)' for LiveBot / the extras too", why == "TARGET (moved by hand)"
          and hh and hh["exit_fill_px"] == PULLED, why)
    both = [{**leg(PULLED, tc), "stop_moved": True}]
    check("helper: a leg flagged both ways reads as the moved stop (one reason, one booking)",
          HT.closed_leg(type("A", (), {"legs": [], "history": both})(), ET0, tc + 1)[1] == "STOP (moved by hand)")


def main():
    tmp = tempfile.mkdtemp()
    try:
        adapter_part(tmp)
        bot_change_part(tmp)
        restore_part(tmp)
        lane_part(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
