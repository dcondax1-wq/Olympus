"""An extra account whose close is NOT confirmed by NinjaTrader still counts for the hedging guard (find-bot 2026-12-02).

    python -X utf8 -m tests.test_hedge_unconfirmed_close        (~1 s, offline, paper fakes)

multi_account.Account._flatten (NO TRADE / NEWS FLAT / TIME SAFETY / PRICE LIMIT) clears open_t right after sending the
exit, even when NinjaTrader did not confirm it (the adapter keeps the leg "closing"). AccountRouter.opposite_open only
looked at open_t, and hand_hedge treats a position with an open bot leg as the bot's, so ATLAS (or the bot's own
account) could go SHORT while the 25K #2 was still LONG = MFFU's no-hedging rule broken across accounts.
Now an open / closing NinjaTrader leg of another account blocks the opposite direction until NinjaTrader shows it flat.
Controls: the same direction is still allowed; a confirmed close frees the account.
"""
from __future__ import annotations

import os
import sys
import threading
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import multi_account as MA  # noqa: E402

RESULTS = []
T0 = 1764772800          # 2025-12-03 09:40 ET (a weekday morning)
ET_ = T0 - 300


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


class FakeAd:
    def __init__(self, confirm):
        self.confirm, self.legs, self.history = confirm, [], []

    def send(self, a):
        if a["side"] == "exit":
            if self.confirm:
                self.history += self.legs
                self.legs = []
                return {"ok": True, "flat_confirmed": True}
            for lg in self.legs:
                lg["status"] = "closing"
            return {"ok": False, "flat_confirmed": False, "error": "flatten sent, not confirmed by NinjaTrader yet"}
        self.legs.append({"entry_t": a["entry_t"], "status": "protected", "dir": 1 if a["side"] == "buy" else -1,
                          "side": "BUY" if a["side"] == "buy" else "SELL"})
        return {"ok": True}


def world(confirm):
    bot = types.SimpleNamespace(cfg={}, state={}, ledger=[], _open_routed=None, kill=False, accts=None, fleet=None,
                                adapter=None)
    spec = MA.normalize({"id": "b25k_2", "name": "X", "adapter": "paper", "preset": "mffu_builder_25k", "mode": "two_week",
                         "eval_start": "2026-12-01"})
    r = MA.AccountRouter.__new__(MA.AccountRouter)
    r.bot, r.accounts, r._kill, r.state_path, r.mx = bot, [], False, None, threading.RLock()
    r.clock = lambda: T0
    r.log = lambda k, t: None
    r.notify = lambda *a, **k: None
    a = MA.Account(spec, r)
    a.adapter = FakeAd(confirm)
    a.save = lambda *x, **k: None
    r.accounts = [a]
    a.route({"sym": "NQ", "side": "buy", "qty": 2, "stop": 1, "target": 2, "entry": 1.5, "entry_t": ET_})
    a.open_t, a.open_qty = ET_, 2
    return r, a


def main() -> int:
    r, a = world(confirm=False)
    check("open LONG: a SHORT elsewhere is refused (control)", r.opposite_open(-1, exclude=object()) is not None)
    a._flatten("NQ", "NO TRADE", ET_, pnl=0.0)
    check("close NOT confirmed: the leg is still closing", a.adapter.legs and a.adapter.legs[0]["status"] == "closing")
    why = r.opposite_open(-1, exclude=object())
    check("close NOT confirmed: a SHORT on another account is still refused (no hedge)", why is not None, str(why))
    check("close NOT confirmed: the bot's own SHORT is refused too", r.opposite_open(-1, exclude=None) is not None)
    check("close NOT confirmed: a LONG elsewhere is not blocked by it", r.opposite_open(1, exclude=object()) is None)
    r2, a2 = world(confirm=True)
    a2._flatten("NQ", "NO TRADE", ET_, pnl=0.0)
    check("close confirmed: the account is free (SHORT allowed)", r2.opposite_open(-1, exclude=object()) is None)
    # red team (find-bot-hedgeclose-rt): the bot's OWN exit sent but not confirmed: live.py already cleared _open_routed
    r3, a3 = world(confirm=True)
    a3._flatten("NQ", "NO TRADE", ET_, pnl=0.0)
    own = FakeAd(confirm=False)
    own.legs = [{"entry_t": ET_, "status": "closing", "dir": 1, "side": "BUY"}]
    r3.bot.adapter, r3.bot._open_routed = own, None
    why3 = r3.opposite_open(-1, exclude=a3)
    check("bot's own close NOT confirmed: a SHORT on an extra account is refused", why3 is not None, str(why3))
    check("bot's own close NOT confirmed: a LONG on an extra account is not blocked", r3.opposite_open(1, exclude=a3) is None)
    own.legs = []
    check("bot's own close confirmed: the extra account may go SHORT", r3.opposite_open(-1, exclude=a3) is None)
    bad = [n for n, ok in RESULTS if not ok]
    print(f"hedge unconfirmed close: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
