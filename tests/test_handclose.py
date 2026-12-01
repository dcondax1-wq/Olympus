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

    flat_mtime = None                                  # when NinjaTrader's position file went FLAT (None = unknown)

    def position_for(self, inst):
        return {"instrument": inst, "side": "FLAT", "qty": 0, "mtime": self.flat_mtime} if self.flat_mtime else None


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


# ---------------------------------------------------------------- day-handclose-truth: NinjaTrader's own $ (engine/hand_truth)
T0 = 1796112000                     # 2026-12-01 03:00 ET: the ATLAS EMA LONG 2 MNQ @ 25,000 (illustrative entry)
TC = 1796135700                     # 09:35 ET: the owner's Close in NinjaTrader
ACCT = "MFFU50KEVAL1"               # a real (non-Sim) NinjaTrader account name (made up)


def write_csv(path, acct, t, realized, cash=50000.0):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(f"name,time,cash,realized,unrealized,netliq\n{acct},{int(t)},{cash + realized:.2f},{realized:.2f},0,\n")
    os.utime(path, (t, t))                             # a new mtime: engine/broker_balance.Broker re-reads it


def hc(et_, closed_at, d=1, q=2, fill=25000.0, **kw):
    return {"entry_t": et_, "dir": d, "filled": q, "fill_px": fill, "instrument": "MNQ 12-26", "closed": "closed outside the bot",
            "closed_at": closed_at, **kw}


def truth_bot(tmp, px=25168.0):
    from engine import broker_balance as BB
    from engine import hand_truth as HT
    HT._SEEN.clear()
    ad = FakeAd()
    lb = live.LiveBot()
    clk = {"t": T0 + 60}
    lb.clock = lambda: clk["t"]
    lb.cfg = {"sym": "NQ", "tf": "5m", "adapter": "ninjatrader", "nt_account": ACCT, "broker_balance": True}
    lb.state_path = os.path.join(tmp, "le_truth_state.json")
    lb._broker_bal = BB.Broker(os.path.join(tmp, "accounts.csv"), os.path.join(tmp, "bb.json"), clock=lb.clock)
    lb.adapter = ad
    lb.state = {"price": px}
    lb._open_routed, lb._open_qty, lb._open_src = T0, 2, "ema_lon_vix"
    lb._second_prov = {T0: {"key": "ema_lon_vix", "short": "EMA", "dir": 1, "combo": True, "qty": 2, "entry": 25000.0, "day": "2026-12-01"}}
    lb.combo = {"conflict": "first_in", "guards": {}}
    sent = []
    lb._push_send = lambda p: sent.append(p)
    return lb, ad, clk, sent


def poll(lb, clk, t):
    clk["t"] = t
    lb._hand_close_sync("NQ", t)


def truth():
    """The 12-01 case and every source (fill / nt_realized / mark) on the combo 50K (LiveBot)."""
    import shutil
    from engine import hand_truth as HT
    from engine import msg_style
    tmp = tempfile.mkdtemp()
    csv = os.path.join(tmp, "accounts.csv")
    est = round(2 * ((25168.0 - 25000.0) * 2.0 - 1.90), 2)          # the market estimate: +$668.20
    try:
        # 1) 12-01: NinjaTrader's realized today $0 while open, +$662 after the owner's Close -> booked +$662 (old: "BE" +$0.21)
        lb, ad, clk, sent = truth_bot(tmp)
        write_csv(csv, ACCT, T0 + 30, 0.0)
        poll(lb, clk, T0 + 60)
        b = (lb._hand_truth.base or {}).get(T0) or {}
        check("truth: NinjaTrader's realized $ read once while the trade is open (baseline $0)", b.get("r") == 0.0, lb._hand_truth.base)
        write_csv(csv, ACCT, TC + 3, 662.0)
        ad.flat_mtime = TC + 1
        ad.history = [hc(T0, TC + 6)]
        poll(lb, clk, TC + 8)
        rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
        check("12-01: 2 MNQ closed by hand, NinjaTrader realized +$662 -> booked +$662 (not $0.21, not the $668 estimate)",
              len(rows) == 1 and rows[0]["pnl"] == 662.0 and rows[0]["pnl_src"] == "nt_realized" and rows[0]["pnl_est"] is False
              and lb._open_routed is None and abs(lb.day_pnl_routed() - 662.0) < 0.01, rows)
        t = msg_style.styled(sent[0]).get("title", "") if len(sent) == 1 else ""
        check("12-01: the phone line says the real $ ('+$662 (NinjaTrader)', no 'about')",
              "+$662 (NinjaTrader)" in t and "about" not in t and sent[0].get("pnl_src") == "nt_realized", t)
        check("12-01: no order sent", ad.sent == [], ad.sent)

        # 2) accounts.csv not written since the close yet: wait (still open, nothing booked), then book it when it is
        lb, ad, clk, sent = truth_bot(tmp)
        write_csv(csv, ACCT, T0 + 30, 0.0)
        poll(lb, clk, T0 + 60)
        write_csv(csv, ACCT, TC - 30, 0.0)
        ad.flat_mtime, ad.history = TC + 1, [hc(T0, TC + 6)]
        poll(lb, clk, TC + 8)
        check("truth: accounts.csv older than the close -> waits (nothing booked, still open)",
              lb._open_routed == T0 and not lb.ledger and not sent, lb.ledger)
        write_csv(csv, ACCT, TC + 12, 662.0)
        poll(lb, clk, TC + 14)
        rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
        check("truth: ...then booked at NinjaTrader's +$662 once it is written",
              len(rows) == 1 and rows[0]["pnl"] == 662.0 and rows[0]["pnl_src"] == "nt_realized" and len(sent) == 1, rows)

        # 3) never written within WAIT_S -> the market estimate, flagged
        lb, ad, clk, sent = truth_bot(tmp)
        write_csv(csv, ACCT, T0 + 30, 0.0)
        poll(lb, clk, T0 + 60)
        write_csv(csv, ACCT, TC - 30, 0.0)
        ad.flat_mtime, ad.history = TC + 1, [hc(T0, TC + 6)]
        poll(lb, clk, TC + 8)
        poll(lb, clk, TC + 8 + int(HT.WAIT_S) + 1)
        rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
        t = msg_style.styled(sent[0]).get("title", "") if len(sent) == 1 else ""
        check("truth: accounts.csv never updated -> booked at the market estimate after the wait (pnl_est, src mark, 'about')",
              len(rows) == 1 and rows[0]["pnl"] == est and rows[0]["pnl_est"] is True and rows[0]["pnl_src"] == "mark"
              and lb._open_routed is None and "about +$668" in t, (rows, t))

        # 4) the closing fill on the leg wins (an adapter that sees it)
        lb, ad, clk, sent = truth_bot(tmp)
        write_csv(csv, ACCT, T0 + 30, 0.0)
        poll(lb, clk, T0 + 60)
        ad.history = [hc(T0, TC + 6, exit_fill_px=25165.0)]
        poll(lb, clk, TC + 8)
        rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
        check("truth: the closing fill (25,165) -> booked from it (src fill, not estimated)",
              len(rows) == 1 and rows[0]["pnl"] == round(2 * (165 * 2.0 - 1.90), 2) and rows[0]["pnl_src"] == "fill"
              and rows[0]["pnl_est"] is False, rows)

        # 5) falls back to the market estimate (booked at once, no wait) when NinjaTrader's number cannot be proven
        def fallback(label, prep, after=None, realized=662.0):
            lb, ad, clk, sent = truth_bot(tmp)
            write_csv(csv, ACCT, T0 + 30, 0.0)
            if prep != "no_baseline":
                poll(lb, clk, T0 + 60)
            if prep == "other_lane":
                HT.Truth("x:b25k2").watch(None, ACCT, T0 + 300, TC - 100)        # another bot position on the same account
            if prep == "new_day":
                lb._hand_truth.base[T0]["day"] = "2026-11-30"
            write_csv(csv, ACCT, TC + 3, realized)
            ad.flat_mtime, ad.history = TC + 1, [hc(T0, TC + 6)]
            poll(lb, clk, TC + 8)
            rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
            check(f"truth fallback (market estimate, flagged): {label}",
                  len(rows) == 1 and rows[0]["pnl"] == est and rows[0]["pnl_src"] == "mark" and rows[0]["pnl_est"] is True
                  and lb._open_routed is None, rows)
        fallback("no baseline (the position was never seen open with a NinjaTrader row before the close)", "no_baseline")
        fallback("another bot position on the same NinjaTrader account in the window", "other_lane")
        fallback("NinjaTrader's day changed since the baseline", "new_day")
        fallback("NinjaTrader's change is far from the market (+$2,000 vs ~$668: a reset / the owner's own trade)", "", realized=2000.0)
        # 6) red team 12-01: a row written in the SAME second as the FLAT still holds the old realized $ -> waits (old: booked
        #    $0 as NinjaTrader's on a near-flat trade, est -$1.80 within the $100 band)
        lb, ad, clk, sent = truth_bot(tmp, px=25000.5)
        write_csv(csv, ACCT, T0 + 30, 0.0)
        poll(lb, clk, T0 + 60)
        write_csv(csv, ACCT, TC + 1, 0.0)
        ad.flat_mtime, ad.history = TC + 1.6, [hc(T0, TC + 6)]
        poll(lb, clk, TC + 8)
        check("red team: accounts.csv row of the FLAT's own second (old realized $) -> waits, never books $0 as NinjaTrader's",
              lb._open_routed == T0 and not lb.ledger and lb._hand_waiting(T0, TC + 8), lb.ledger)
        # ...while it waits, the combo ATLAS model exit (here: NO TRADE) is not sent and nothing else is booked
        view = {"strategies": {"ema_lon_vix": {"trades": []}}}
        lb._second_manage(view, "NQ", TC + 9, TC + 9)
        check("red team: during the wait no model exit / flatten is sent for the hand-closed entry (CLOSEPOSITION could hit a "
              "trade the owner opened by hand)", ad.sent == [] and not lb.ledger and lb._open_routed == T0, (ad.sent, lb.ledger))
        poll(lb, clk, TC + 8 + int(HT.WAIT_S) + 1)
        rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
        check("red team: ...then the market estimate (src mark), the guard released",
              len(rows) == 1 and rows[0]["pnl_src"] == "mark" and not lb._hand_waiting(T0, TC + 8 + int(HT.WAIT_S) + 2), rows)
        lb2, ad2, clk2, _ = truth_bot(tmp)                      # control: without a waiting hand close that exit IS sent
        lb2._second_manage(view, "NQ", TC + 9, TC + 9)
        check("red team control: the same model exit is sent when no hand close waits", len(ad2.sent) == 1, ad2.sent)
        check("red team: the guard is bounded (never stuck)", not HT.Truth("t").waiting(T0, 0) and
              (lambda t: (t._wait.__setitem__(T0, 100.0), t.waiting(T0, 100 + HT.GUARD_S + 1))[1])(HT.Truth("t")) is False)

        # 7) red team 12-01: NinjaTrader reset its realized $ in the window (+$60 earlier -> 0), then the close +$50: realized
        #    change -$10 is within $100 of the ~+$50 estimate, but the cash moved +$50 -> the market estimate, not -$10
        lb, ad, clk, sent = truth_bot(tmp, px=25013.5)
        write_csv(csv, ACCT, T0 + 30, 60.0)
        poll(lb, clk, T0 + 60)
        write_csv(csv, ACCT, TC + 3, 50.0, cash=50000.0 + 60.0)   # cash 50,110: +$50 vs the baseline 50,060
        ad.flat_mtime, ad.history = TC + 1, [hc(T0, TC + 6)]
        poll(lb, clk, TC + 8)
        rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
        check("red team: realized $ reset in the window (cash disagrees) -> the market estimate, not -$10",
              len(rows) == 1 and rows[0]["pnl_src"] == "mark" and rows[0]["pnl"] == round(2 * (13.5 * 2.0 - 1.90), 2), rows)
        HT._SEEN.clear()
        from engine import account_c as AC
        c = AC.AccountC.__new__(AC.AccountC)
        c.open_t, c.name, c.label, c.adapter = T0 + 120, ACCT.lower(), "BLITZ", FakeAd()
        c._hand_seen(TC - 200)
        lb, ad, clk, sent = truth_bot(tmp)
        HT._SEEN.clear()
        write_csv(csv, ACCT, T0 + 30, 0.0)
        poll(lb, clk, T0 + 60)
        c._hand_seen(TC - 200)                                   # BLITZ (account C) held a position on the same account
        write_csv(csv, ACCT, TC + 3, 662.0)
        ad.flat_mtime, ad.history = TC + 1, [hc(T0, TC + 6)]
        poll(lb, clk, TC + 8)
        rows = [r for r in lb.ledger if r.get("reason") == "HAND CLOSE"]
        check("red team: BLITZ's position on the same NinjaTrader account (name in another case) -> the market estimate",
              len(rows) == 1 and rows[0]["pnl_src"] == "mark", rows)

        lb, ad, clk, sent = truth_bot(tmp)
        lb.cfg = {**lb.cfg, "nt_account": "Sim101"}
        write_csv(csv, "Sim101", T0 + 30, 0.0)
        poll(lb, clk, T0 + 60)
        check("truth: a Sim account never reads NinjaTrader's row", not lb._hand_truth.base, lb._hand_truth.base)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        HT._SEEN.clear()


def truth_lane():
    """ATLAS funded 25K (AccountB) on 12-01: +$333 in NinjaTrader -> booked +$333 (no position-file time: realized changed)."""
    import shutil
    from engine import broker_balance as BB
    from engine import hand_truth as HT
    from engine import msg_style
    from tests import test_atlas_miss as AM
    HT._SEEN.clear()
    tmp = tempfile.mkdtemp()
    try:
        csv = os.path.join(tmp, "accounts.csv")
        ad = AM.NTStub()
        bot, B = AM.make(tmp, ad, now=T0 + 60)
        B.name = "MFFU25KATLAS"
        bot.cfg = {**bot.cfg, "broker_balance": True}
        bot._broker_bal = BB.Broker(csv, os.path.join(tmp, "bb.json"), clock=bot.clock)
        bot.state["price"] = 25167.0
        B.open_t = T0
        B.prov[T0] = {"key": "ema_lon_vix", "short": "EMA", "qty": 1, "dir": 1, "entry": 25000.0, "fill": 25000.0,
                      "stop": 24950.0, "target": 25400.0, "day": "2026-12-01"}
        write_csv(csv, B.name, T0 + 30, 0.0, cash=25000.0)
        check("ATLAS lane: open, no hand close yet -> nothing booked (baseline read)",
              B.heal_hand_close("NQ", T0 + 60) is False and B.open_t == T0 and (B._hand_truth.base.get(T0) or {}).get("r") == 0.0)
        write_csv(csv, B.name, TC + 3, 333.0, cash=25000.0)
        ad.history.append(hc(T0, TC + 6, q=1))
        bot._now = TC + 8
        ok = B.heal_hand_close("NQ", TC + 8)
        rows = [r for r in B.ledger if r.get("reason") == "HAND CLOSE"]
        p = next((x for x in bot.pushed if "closed by hand" in str(x.get("body"))), {})
        t = msg_style.styled(p).get("title", "")
        check("ATLAS funded 12-01: NinjaTrader realized +$333 -> booked +$333 (src nt_realized), freed, in its day's book",
              ok and len(rows) == 1 and rows[0]["pnl"] == 333.0 and rows[0]["pnl_src"] == "nt_realized" and not rows[0]["pnl_est"]
              and B.open_t is None and any(len(c) > 3 and int(c[3]) == T0 and abs(c[2] - 333.0) < 0.01 for c in B.closes),
              (ok, rows, B.closes[-2:]))
        check("ATLAS funded 12-01: phone line '+$333 (NinjaTrader)'", "+$333 (NinjaTrader)" in t, (t, bot.pushed))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        HT._SEEN.clear()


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
    truth()
    truth_lane()
    p = push.outcome_payload("Zlarior 50K", "SHORT", "HAND CLOSE", 906.3, tb, 1796045100)
    check("push text: '+$906 closed by hand'", p["body"].endswith("closed by hand") and "906" in p["body"], p["body"])
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
