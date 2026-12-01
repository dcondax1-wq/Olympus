"""day-handclose-extras (2026-12-01): Zlarior's LIT copy on an EXTRA account (engine/multi_account.Account: the Builder 25K #2,
the Rapid EOD's LIT lane, any extra) closed by hand at the broker is booked and the account freed, like LiveBot._hand_close_sync
and AccountB.heal_hand_close (tests/test_handclose.py). Red team note 2026-11-30: these lanes stayed "open · $0" until the model's
exit. Pure state, no data, nothing sent to any broker.

    python -X utf8 -m tests.test_handclose_extras
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import msg_style  # noqa: E402
from engine import multi_account as MA  # noqa: E402

FAILS = []
ET0 = 1796022600                       # 2026-11-30 02:10 ET: the LIT copy's entry (SHORT 1 @ 27,127)
NOW = 1796050000                       # ~09:46 ET: the poll that sees the hand close
PX = 27035.0                           # the market when seen


def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        FAILS.append(name)


class FakeAd:
    name = "ninjatrader"
    reports_fills = True
    route_all_exits = True

    def __init__(self, legs=None, history=None):
        self.legs, self.history, self.sent = list(legs or []), list(history or []), []

    def send(self, a):
        self.sent.append(a)
        return {"ok": True}


class FakeBot:
    acct_x = None
    acct_b = None
    acct_r = acct_r2 = acct_rb = acct_rb2 = None
    fleet = None
    cfg = {}


class FakeRouter:
    """The bits of AccountRouter an Account uses; notify_outcome / _tag are the real ones, _push records."""
    notify_outcome = MA.AccountRouter.notify_outcome
    _tag = MA.AccountRouter._tag

    def __init__(self):
        self.bot, self.pushed, self.logs, self.saves = FakeBot(), [], [], 0

    def clock(self):
        return NOW

    def log(self, kind, text):
        self.logs.append((kind, text))

    def save(self):
        self.saves += 1

    def killed(self):
        return False

    def notify(self, *a, **k):
        pass

    def _push(self, p):
        self.pushed.append(p)

    def opposite_open(self, d, exclude=None):
        return None

    def others_opposite(self, d, acc=None):
        return None


def hist(et_=ET0, why="closed outside the bot"):
    return {"entry_t": et_, "dir": -1, "filled": 1, "fill_px": 27127.0, "closed": why, "closed_at": NOW - 100}


def account(ad, lane=None, flattened=(), price=PX, nt="Sim125"):
    spec = MA.normalize({"id": "b25k2", "name": "Zlarior 25K #2", "adapter": "ninjatrader", "nt_account": nt,
                         "preset": "mffu_builder_25k" if "mffu_builder_25k" in MA.PRESETS else MA.DEFAULT_PRESET,
                         "mode": "two_week", "eval_start": "2026-11-20", **({"lane": lane} if lane else {})})
    r = FakeRouter()
    a = MA.Account(spec, r)
    a.adapter = ad
    a.seen.add(("entry", ET0))
    a.ledger.append({"t": ET0 + 5, "sym": "NQ", "side": "sell", "qty": 1, "stop": 27166.75, "target": 26809.0, "entry": 27127.0,
                     "entry_t": ET0, "result": {"ok": True}})
    a.open_t, a.open_qty = ET0, 1
    a.flattened |= set(flattened)
    return a, r, {"price": price}


def ctx(a, st, trades=()):
    return {"res": {"trades": list(trades), "events": []}, "state": {**st, "position": None}, "sym": "NQ", "now": NOW, "secs": 300,
            "start": ET0 - 3600, "flat_mod": 955, "entry_block": None, "fill_bar_seen": lambda _t: True}


def truth():
    """day-handclose-truth: the 25K #2 on 12-01 (+$335 in NinjaTrader) is booked at NinjaTrader's realized $ change, not the market."""
    import shutil
    import tempfile
    from engine import broker_balance as BB
    from engine import hand_truth as HT
    from tests.test_handclose import write_csv
    HT._SEEN.clear()
    tmp = tempfile.mkdtemp()
    try:
        csv = os.path.join(tmp, "accounts.csv")
        nt = "MFFU25KNO2"                                  # a real (non-Sim) NinjaTrader account name (made up)
        px = 27127.0 - 168.5                               # the market when seen: ~+$335.10 estimated on SHORT 1 @ 27,127

        def setup(realized):
            HT._SEEN.clear()
            ad = FakeAd()
            a, r, st = account(ad, price=px, nt=nt)
            r.bot.cfg = {"broker_balance": True}
            r.bot._broker_bal = BB.Broker(csv, os.path.join(tmp, "bb.json"), clock=r.clock)
            write_csv(csv, nt, ET0 + 30, 0.0, cash=25000.0)
            first = a.heal_hand_close("NQ", ET0 + 60, st)  # open, no hand close yet: NinjaTrader's realized $ read once
            write_csv(csv, nt, NOW - 95, realized, cash=25000.0)
            ad.history.append(hist())
            return a, r, st, ad, first

        a, r, st, ad, first = setup(335.0)
        ok = a.heal_hand_close("NQ", NOW, st)
        rows = [x for x in a.ledger if x.get("reason") == "HAND CLOSE"]
        s_ = msg_style.styled(r.pushed[0]).get("title", "") if len(r.pushed) == 1 else ""
        check("25K #2 12-01: NinjaTrader realized +$335 -> booked +$335 (src nt_realized, not estimated), freed, in its book",
              first is False and ok and len(rows) == 1 and rows[0]["pnl"] == 335.0 and rows[0]["pnl_src"] == "nt_realized"
              and rows[0]["pnl_est"] is False and a.open_t is None and abs(a.closes[0][2] - 335.0) < 0.01, (first, ok, rows))
        check("25K #2 12-01: phone line '... Zlarior 25K #2: +$335 (NinjaTrader)', no order sent",
              "Zlarior 25K #2: +$335 (NinjaTrader)" in s_ and ad.sent == [], s_)
        a, r, st, ad, _ = setup(0.0)                       # accounts.csv not written since the close: wait, then the estimate
        w1 = a.heal_hand_close("NQ", NOW, st)
        tr = {"entry_t": ET0, "exit_t": NOW, "exit_reason": "TIME", "pnl": -50.0, "qty": 1, "dir": -1}
        a.process({**ctx(a, st, [tr]), "now": NOW + 1, "state": {**st, "position": {"entry_t": ET0}}})
        check("red team: while the hand close waits, the model's exit is not sent or booked (still open, nothing in the book)",
              ad.sent == [] and a.open_t == ET0 and not a.closes and ("exit", ET0) not in a.seen, (ad.sent, a.closes))
        w2 = a.heal_hand_close("NQ", NOW + int(HT.WAIT_S) + 1, st)
        rows = [x for x in a.ledger if x.get("reason") == "HAND CLOSE"]
        check("25K #2: NinjaTrader's realized $ unchanged -> waits, then books the market estimate (src mark, pnl_est)",
              w1 is False and w2 and len(rows) == 1 and rows[0]["pnl_src"] == "mark" and rows[0]["pnl_est"] is True
              and rows[0]["pnl"] == round(168.5 * 2.0 - 1.90, 2) and a.open_t is None, (w1, w2, rows))
        a, r, st, ad, _ = setup(335.0)                     # the ATLAS lane on the same NinjaTrader account was open too
        HT.Truth("b:ATLAS").watch(None, nt, ET0 + 600, NOW - 200)
        a.heal_hand_close("NQ", NOW, st)
        rows = [x for x in a.ledger if x.get("reason") == "HAND CLOSE"]
        check("25K #2: another bot position on the same NinjaTrader account in the window -> the market estimate",
              len(rows) == 1 and rows[0]["pnl_src"] == "mark" and rows[0]["pnl_est"] is True, rows)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        HT._SEEN.clear()


def main():
    want = round(1 * ((27127.0 - PX) * 2.0 - 1.90), 2)
    ad = FakeAd(history=[hist()])
    a, r, st = account(ad)
    ok = a.heal_hand_close("NQ", NOW, st)
    rows = [x for x in a.ledger if x.get("reason") == "HAND CLOSE"]
    check("25K #2 LIT copy: hand close booked once at the market (est.), open_t freed, the close in its day's book",
          ok and len(rows) == 1 and rows[0]["pnl"] == want and rows[0]["pnl_est"] and a.open_t is None and a.open_qty is None
          and ET0 in a.flattened and any(len(c) > 3 and int(c[3]) == ET0 and abs(c[2] - want) < 0.01 for c in a.closes),
          (ok, rows, a.closes))
    check("25K #2: no order sent (the account is already flat)", ad.sent == [], ad.sent)
    check("25K #2: day P&L counts it", abs(a.day_pnl(MA.trading_day(NOW - 100)) - want) < 0.01, a.day_pnl(MA.trading_day(NOW - 100)))
    p = r.pushed[0] if len(r.pushed) == 1 else {}
    s = msg_style.styled(p).get("title", "")
    check("phone: one push, the account's key, '✋ You closed Short 1 MNQ on Zlarior 25K #2: about +$182'",
          len(r.pushed) == 1 and p.get("key") == f"out:{ET0}:b25k2" and p.get("exit") == "HAND CLOSE"
          and s.startswith("✋ You closed Short 1 MNQ on Zlarior 25K #2") and "about +$182" in s, (r.pushed, s))
    check("a second poll books nothing more", a.heal_hand_close("NQ", NOW + 60, st) is False
          and len([x for x in a.ledger if x.get("reason") == "HAND CLOSE"]) == 1 and len(r.pushed) == 1)
    # the model's later exit: never sent, never booked again
    tr = {"entry_t": ET0, "exit_t": NOW + 3600, "exit_reason": "TIME", "pnl": -50.0, "qty": 3, "dir": -1}
    a.process({**ctx(a, st, [tr]), "now": NOW + 3600})
    check("the model's later exit (TIME): no order, no second booking, no second push",
          ad.sent == [] and len(a.closes) == 1 and abs(a.closes[0][2] - want) < 0.01 and len(r.pushed) == 1, (ad.sent, a.closes))

    # wired into the poll: Account.process heals before anything else reads open_t
    a2, r2, st2 = account(FakeAd(history=[hist()]))
    a2.process(ctx(a2, st2))
    check("wired: a poll (Account.process) heals it", a2.open_t is None and len(a2.closes) == 1 and a2.adapter.sent == [])
    src = open(os.path.join(ROOT, "engine", "multi_account.py"), encoding="utf-8").read()
    b = src.index("    def begin(")
    check("wired: AccountRouter.begin heals every live account before the hedge checks",
          b < src.index("a.heal_hand_close(", b) < src.index("self._hedge_first(live, ctx)", b))

    # the Rapid EOD's LIT lane (shares the account with ATLAS): the same rule
    a3, r3, st3 = account(FakeAd(history=[hist()]), lane="rapid")
    check("the Rapid EOD's LIT lane: healed the same way, no order",
          a3.heal_hand_close("NQ", NOW, st3) and a3.open_t is None and a3.adapter.sent == [] and len(a3.closes) == 1)

    for label, kw in (("a leg of ours still open", {"ad": FakeAd(legs=[{"entry_t": ET0, "status": "protected"}], history=[hist()])}),
                      ("the bracket closed it (stop filled)", {"ad": FakeAd(history=[hist(why="stop filled")])}),
                      ("no history (restart)", {"ad": FakeAd()}),
                      ("another trade's hand close", {"ad": FakeAd(history=[hist(ET0 - 300)])}),
                      ("our own close in flight (NEWS FLAT / TIME SAFETY / KILL: flattened)",
                       {"ad": FakeAd(history=[hist()]), "flattened": (ET0,)})):
        ax, rx, sx = account(kw["ad"], flattened=kw.get("flattened", ()))
        res = ax.heal_hand_close("NQ", NOW, sx)
        check(f"no-op: {label}", res is False and ax.open_t == ET0 and not ax.closes and kw["ad"].sent == [] and not rx.pushed
              and not any(x.get("reason") == "HAND CLOSE" for x in ax.ledger))

    ax, rx, _ = account(FakeAd(history=[hist()]), price=None)
    check("no market price: booked at $0 (est.), still freed, no order",
          ax.heal_hand_close("NQ", NOW, {}) and ax.open_t is None and ax.closes[0][2] == 0.0 and ax.adapter.sent == [])
    truth()
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
