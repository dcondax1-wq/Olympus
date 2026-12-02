"""find-leak-handmove (2026-12-02): a stop / target the owner MOVED by hand, then filled by NinjaTrader, is booked at its real fill.

12-02 02:30 ET: ATLAS funded LONG 2 MNQ @ 27,257.50 (stop 27,236.25, target 27,427.50). The owner dragged the stop to breakeven; it
filled there (NinjaTrader realized -$1). The adapter retired the leg "stop filled", but the lane kept its record open (screens "in
trade", new entries skipped "one position") and, when the model's target was reached, booked TARGET +$676.20 at model prices: the
book was $677 too high until the 18:00 re-anchor. Now the retired leg carries its closing fill (exit_fill_px) and a fill on the
profit side of the bot's own stop (or short of its target) is the owner's hand: booked from the fill, the account freed, the model's
later exit never booked. A stop that slips (loss side) or fills at the bot's own level keeps the old path.
Pure state, no data, nothing sent to any broker.

    python -X utf8 -m tests.test_hand_move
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

FAILS = []
ENTRY, STOP, TARGET = 27257.5, 27236.25, 27427.5


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        FAILS.append(name)


def leg(et_, closed="stop filled", fx=ENTRY, d=1, q=2, stop=STOP, target=TARGET, **kw):
    h = {"entry_t": et_, "dir": d, "filled": q, "fill_px": ENTRY if d == 1 else 27257.5, "stop": stop, "target": target,
         "instrument": "MNQ 12-26", "closed": closed, "closed_at": et_ + 600, **kw}
    if fx is not None:
        h["exit_fill_px"] = fx
    return h


def unit():
    check("moved stop: LONG stop filled at breakeven (21 pts above the bot's stop) -> 'stop'", HT.moved_leg(leg(1)) == "stop")
    check("slipped stop: LONG stop filled 1.25 pts BELOW the bot's stop (loss side) -> not a hand move",
          HT.moved_leg(leg(1, fx=STOP - 1.25)) is None)
    check("stop filled at the bot's own level -> not a hand move", HT.moved_leg(leg(1, fx=STOP)) is None)
    check("stop 0.75 pt on the profit side (under MOVED_PTS) -> not a hand move", HT.moved_leg(leg(1, fx=STOP + 0.75)) is None)
    check("moved target: LONG target filled 27.5 pts short of the bot's target -> 'target'",
          HT.moved_leg(leg(1, closed="target filled", fx=27400.0)) == "target")
    check("target filled at / better than the bot's target -> not a hand move",
          HT.moved_leg(leg(1, closed="target filled", fx=TARGET)) is None
          and HT.moved_leg(leg(1, closed="target filled", fx=TARGET + 2)) is None)
    check("SHORT mirrored: stop moved down to entry -> 'stop'; slipped up -> None",
          HT.moved_leg(leg(1, d=-1, stop=27280.0, target=27100.0, fx=27257.5)) == "stop"
          and HT.moved_leg(leg(1, d=-1, stop=27280.0, target=27100.0, fx=27282.0)) is None)
    check("no closing fill on the leg (old adapter state) -> None (old path)", HT.moved_leg(leg(1, fx=None)) is None)
    check("outside_close: the Close button (closed outside the bot) and a moved leg; never a plain bracket fill or junk",
          HT.outside_close(leg(1, closed=HT.HAND_CLOSED, fx=None)) and HT.outside_close(leg(1))
          and not HT.outside_close(leg(1, fx=STOP)) and not HT.outside_close(None) and not HT.outside_close({"closed": None}))
    check("note: the moved-leg wording names the leg", "moved stop" in HT.note("fill", leg(1))
          and HT.note("mark", leg(1, fx=STOP)) == HT.NOTE["mark"])


def atlas_lane():
    """ATLAS funded (engine/account_b.AccountB): the 12-02 case end to end."""
    from tests import test_atlas_miss as AM
    tmp = tempfile.mkdtemp()
    try:
        et_ = 1796196600                       # 2026-12-02 02:30 ET

        def setup(h):
            ad = AM.NTStub()
            bot, B = AM.make(tmp, ad, now=et_ + 900)
            bot.state["price"] = 27300.0
            B.open_t = et_
            B.prov[et_] = {"key": "macd_sweep", "short": "MACD", "qty": 2, "dir": 1, "entry": ENTRY, "fill": ENTRY,
                           "stop": STOP, "target": TARGET, "day": "2026-12-02"}
            if h:
                ad.history.append(h)
            return bot, B, ad

        bot, B, ad = setup(leg(et_))
        ok = B.heal_hand_close("NQ", et_ + 900)
        rows = [r for r in B.ledger if r.get("side") == "exit"]
        want = round(2 * ((ENTRY - ENTRY) * 2.0 - 1.90), 2)           # -$3.80: breakeven minus commissions
        check("12-02 ATLAS funded: the moved stop is booked from its fill (-$3.80), not the model's TARGET +$676",
              ok and len(rows) == 1 and rows[0]["pnl"] == want and rows[0]["pnl_src"] == "fill" and rows[0]["pnl_est"] is False
              and "moved stop" in rows[0]["result"]["note"], rows)
        check("12-02: the account is free again (open_t None, record final), no order sent",
              B.open_t is None and B.prov[et_]["final"] and ad.sent == [], (B.open_t, ad.sent))
        check("12-02: the model's later exit is marked seen (never booked)", ("exit", "macd_sweep", et_) in B.seen, B.seen)
        check("12-02: the close is in the day's book once", sum(1 for c in B.closes if len(c) > 3 and int(c[3]) == et_) == 1,
              B.closes)
        check("12-02: a second poll books nothing more", B.heal_hand_close("NQ", et_ + 960) is False
              and len([r for r in B.ledger if r.get("side") == "exit"]) == 1)
        for label, h in (("the bot's own stop filled at its level", leg(et_, fx=STOP)),
                         ("the bot's stop slipped 2 pts", leg(et_, fx=STOP - 2.0)),
                         ("the target filled at the target", leg(et_, closed="target filled", fx=TARGET)),
                         ("an old leg with no closing fill", leg(et_, fx=None))):
            _, Bx, adx = setup(h)
            r = Bx.heal_hand_close("NQ", et_ + 900)
            check(f"ATLAS lane unchanged: {label} -> no-op (the model's exit books it as before)",
                  r is False and Bx.open_t == et_ and not Bx.ledger and adx.sent == [])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def lit_lane():
    """LiveBot (the 50K's LIT / combo): a moved target is booked from its fill."""
    from tests import test_handclose as TH
    lb, tb, now, sent = TH.bot(TH.FakeAd(), combo=True, price=26990.0)
    # combo SHORT 3 @ 27,127 (stop 27,166.75, target 26,809): the owner pulled the target in to 27,000 and it filled there
    lb.adapter.history = [{"entry_t": tb, "dir": -1, "filled": 3, "fill_px": 27127.0, "stop": 27166.75, "target": 26809.0,
                           "exit_fill_px": 27000.0, "instrument": "MNQ 12-26", "closed": "target filled", "closed_at": now - 60}]
    lb._hand_close_sync("NQ", now)
    rows = [r for r in lb.ledger if r.get("side") == "exit"]
    want = round(3 * ((27127.0 - 27000.0) * 2.0 - 1.90), 2)
    check("LiveBot: a moved target (filled 191 pts short) booked from its fill, the account freed, no order",
          len(rows) == 1 and rows[0]["pnl"] == want and rows[0]["pnl_src"] == "fill" and lb._open_routed is None
          and lb.adapter.sent == [] and int(tb) in lb._flattened, rows)
    lb2, tb2, now2, _ = TH.bot(TH.FakeAd(), combo=True)
    lb2.adapter.history = [{"entry_t": tb2, "dir": -1, "filled": 3, "fill_px": 27127.0, "stop": 27166.75, "target": 26809.0,
                            "exit_fill_px": 27168.0, "instrument": "MNQ 12-26", "closed": "stop filled", "closed_at": now2 - 60}]
    lb2._hand_close_sync("NQ", now2)
    check("LiveBot: its own stop slipping 1.25 pts -> untouched (the model's exit books it)",
          lb2._open_routed == tb2 and not [r for r in lb2.ledger if r.get("side") == "exit"])


def extras_lane():
    """An extra account (engine/multi_account.Account, e.g. the 25K #2's LIT copy): a moved stop on a SHORT."""
    from tests import test_handclose_extras as TX
    h = {**TX.hist(), "closed": "stop filled", "stop": 27166.75, "target": 26809.0, "exit_fill_px": 27127.0}
    a, r, st = TX.account(TX.FakeAd(history=[h]))
    ok = a.heal_hand_close("NQ", TX.NOW, st)
    rows = [x for x in a.ledger if x.get("reason") == "HAND CLOSE"]
    check("extra account: a SHORT's stop moved to entry and filled -> booked from the fill (-$1.90), freed",
          ok and len(rows) == 1 and rows[0]["pnl"] == -1.9 and rows[0]["pnl_src"] == "fill" and a.open_t is None, rows)
    h2 = {**TX.hist(), "closed": "stop filled", "stop": 27166.75, "target": 26809.0, "exit_fill_px": 27167.5}
    a2, _, st2 = TX.account(TX.FakeAd(history=[h2]))
    check("extra account: its own stop filled (slipped) -> no-op", a2.heal_hand_close("NQ", TX.NOW, st2) is False
          and a2.open_t == TX.ET0)


def adapter_wire():
    """engine/ninjatrader: a bracket fill retires the leg WITH its closing fill (the input moved_leg needs)."""
    src = open(os.path.join(ROOT, "engine", "ninjatrader.py"), encoding="utf-8").read()
    check("adapter: _retire(..., exit_fill_px=x.get('avg')) on a stop / target fill",
          'self._retire([lg], f"{name.lower()} filled", exit_fill_px=x.get("avg"))' in src)
    for f in ("live.py", "account_b.py", "multi_account.py"):
        s = open(os.path.join(ROOT, "engine", f), encoding="utf-8").read()
        check(f"wired: engine/{f} finds the leg with hand_truth.outside_close", "_ht.outside_close(lg)" in s)


def main():
    unit()
    atlas_lane()
    lit_lane()
    extras_lane()
    adapter_wire()
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
