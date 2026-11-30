"""day-handclose (2026-11-30): a position the owner closes by hand at the broker is booked and the account freed.

The 50K's ATLAS combo SHORT 3 (02:10 ET) was closed by hand ~08:25 ET; NinjaTrader's adapter retired the leg "closed outside
the bot" and cancelled the leftovers, but the bot kept _open_routed: "SHORT 3 · $0" on every screen and Zlarior's entries
skipped (conflict first_in) until ATLAS's model exit. Pure state, no data, nothing sent to any broker.

    python -X utf8 -m tests.test_handclose
"""
from __future__ import annotations

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import live  # noqa: E402
from engine import push  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        FAILS.append(name)


class FakeAd:
    name = "ninjatrader"
    reports_fills = True

    def __init__(self, legs=None, history=None):
        self.legs, self.history, self.sent = list(legs or []), list(history or []), []

    def send(self, a):
        self.sent.append(a)
        return {"ok": True}


def bot(ad, combo=True, price=26975.0):
    lb = live.LiveBot()
    now = 1796024700                                   # 2026-11-30 ~02:45 ET-ish; only differences matter
    lb.clock = lambda: now
    lb.cfg = {"sym": "NQ", "tf": "5m", "adapter": "ninjatrader"}
    lb.state_path = os.path.join(tempfile.mkdtemp(), "le_handclose_state.json")
    lb.adapter = ad
    lb.state = {"price": price}
    tb = 1796022600
    lb._open_routed, lb._open_qty = tb, 3
    if combo:
        lb._open_src = "ema_lon_vix"
        lb._second_prov = {tb: {"key": "ema_lon_vix", "short": "EMA", "dir": -1, "combo": True, "qty": 3, "entry": 27127.0,
                                "day": "2026-11-30"}}
        lb.combo = {"conflict": "first_in", "guards": {}}
    else:
        lb._open_src = None
        lb.state["position"] = {"entry_t": tb, "dir": -1, "entry": 27127.0, "qty": 3}
    sent = []
    lb._push_send = lambda p: sent.append(p)
    return lb, tb, now, sent


def hist(tb, why="closed outside the bot"):
    return {"entry_t": tb, "dir": -1, "filled": 3, "fill_px": 27127.0, "closed": why, "closed_at": 1796045100}


def lanes():
    """ATLAS's own lanes (engine/account_b.AccountB: ATLAS funded; RapidAtlas / combo25.ComboAtlas inherit it): the same
    hand close on ATLAS funded + the 25K #2 (both SHORT 1 @ 27,127 from 02:10 ET, closed by hand ~10:05 ET at ~27,035)."""
    import shutil
    from tests import test_atlas_miss as AM
    tmp = tempfile.mkdtemp()
    try:
        et_ = 1796022600

        def setup(hist_why="closed outside the bot", legs=None, closing=None):
            ad = AM.NTStub(legs=legs)
            bot, B = AM.make(tmp, ad, now=1796050000)
            bot.state["price"] = 27035.0
            B.open_t = et_
            B.prov[et_] = {"key": "macd_sweep", "short": "MACD", "qty": 1, "dir": -1, "entry": 27127.0, "fill": 27127.0,
                           "stop": 27166.75, "target": 26809.0, "day": "2026-11-30", **({"closing": closing} if closing else {})}
            if hist_why:
                ad.history.append({"entry_t": et_, "dir": -1, "filled": 1, "fill_px": 27127.0, "closed": hist_why,
                                   "closed_at": 1796049900})
            return bot, B, ad

        bot, B, ad = setup()
        ok = B.heal_hand_close("NQ", 1796050000)
        want = round(1 * ((27127.0 - 27035.0) * 2.0 - 1.90), 2)
        rows = [r for r in B.ledger if r.get("reason") == "HAND CLOSE"]
        check("ATLAS lane: hand close booked once (est.), open_t freed, the record final, the close in its day's book",
              ok and len(rows) == 1 and rows[0]["pnl"] == want and B.open_t is None and B.prov[et_]["final"]
              and any(len(c) > 3 and int(c[3]) == et_ and abs(c[2] - want) < 0.01 for c in B.closes), (ok, rows, B.closes[-2:]))
        check("ATLAS lane: no order sent", ad.sent == [], ad.sent)
        check("ATLAS lane: one 'closed by hand' phone notice", any("closed by hand" in str(p.get("body")) for p in bot.pushed),
              bot.pushed)
        check("ATLAS lane: a second tick books nothing more", B.heal_hand_close("NQ", 1796050060) is False
              and len([r for r in B.ledger if r.get("reason") == "HAND CLOSE"]) == 1)
        for label, kw in (("a leg still open", {"legs": [{"entry_t": et_, "status": "protected"}]}),
                          ("the bracket's stop filled", {"hist_why": "stop filled"}),
                          ("no history (after a restart: heal_stale owns it)", {"hist_why": None}),
                          ("our own close in flight", {"closing": {"reason": "TIME", "done": False}})):
            _, Bx, adx = setup(**kw)
            r = Bx.heal_hand_close("NQ", 1796050000)
            check(f"ATLAS lane no-op: {label}", r is False and Bx.open_t == et_ and not Bx.ledger and adx.sent == [])
        from engine import combo25, rapid
        check("the 25K #2 lane (combo25.ComboAtlas) and Rapid's ATLAS (rapid.RapidAtlas) inherit it",
              issubclass(combo25.ComboAtlas, rapid.RapidAtlas) and issubclass(rapid.RapidAtlas, B.__class__)
              and combo25.ComboAtlas.heal_hand_close is B.__class__.heal_hand_close)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    tb = 1796022600
    ad = FakeAd(history=[hist(tb)])
    lb, tb, now, sent = bot(ad)
    lb._hand_close_sync("NQ", now)
    rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
    want = round(3 * ((27127.0 - 26975.0) * 2.0 - 1.90), 2)
    check("combo 50K: hand close booked once at the market (est.), the account freed",
          len(rows) == 1 and rows[0]["pnl"] == want and rows[0]["pnl_est"] and lb._open_routed is None and lb._open_src is None
          and lb._second_prov[tb]["final"] and tb in lb._flattened, (rows, lb._open_routed))
    check("combo 50K: no order sent (the account is already flat)", ad.sent == [], ad.sent)
    check("combo 50K: the row carries the combo tags + day P&L counts it",
          bool(rows) and rows[0].get("combo") == "atlas50k" and abs(lb.day_pnl_routed() - want) < 0.01, (rows, lb.day_pnl_routed()))
    check("combo 50K: Zlarior is no longer skipped (one position freed)", lb._combo_lit_skip({"entry_t": now, "dir": -1}) is None)
    check("phone: one 'closed by hand' outcome", len(sent) == 1 and "closed by hand" in sent[0].get("body", ""), sent)
    lb._hand_close_sync("NQ", now)
    check("a second poll books nothing more", len([r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]) == 1)

    for label, a in (("a leg of ours still open", FakeAd(legs=[{"entry_t": tb, "status": "protected"}], history=[hist(tb)])),
                     ("the bracket closed it (stop filled)", FakeAd(history=[hist(tb, "stop filled")])),
                     ("no history (restart)", FakeAd()),
                     ("another trade's hand close", FakeAd(history=[hist(tb - 300)]))):
        b, _, n, s = bot(a)
        b._hand_close_sync("NQ", n)
        check(f"no-op: {label}", b._open_routed == tb and not any(r.get("reason") == "HAND CLOSE" for r in b.ledger) and not s)

    b, _, n, s = bot(FakeAd(history=[hist(tb)]))
    b._flattened.add(tb)
    b._hand_close_sync("NQ", n)
    check("no-op: already flattened by the bot", b._open_routed == tb and not b.ledger)

    b, _, n, s = bot(FakeAd(history=[hist(tb)]), combo=False, price=27000.0)
    b._hand_close_sync("NQ", n)
    r = [x for x in b.ledger if x.get("reason") == "HAND CLOSE"]
    check("Zlarior's own trade: booked from the leg's fill, the model's later exit is not sent (_flattened)",
          len(r) == 1 and r[0]["pnl"] == round(3 * ((27127.0 - 27000.0) * 2 - 1.90), 2) and b._open_routed is None and tb in b._flattened
          and "combo" not in r[0], r)

    lanes()
    p = push.outcome_payload("Zlarior 50K", "SHORT", "HAND CLOSE", 906.3, tb, 1796045100)
    check("push text: '+$906 closed by hand'", p["body"].endswith("closed by hand") and "906" in p["body"], p["body"])
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
