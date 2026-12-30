"""What each lane books when the fills are untidy, with book_own_fills.patch. From the repo root: python -X utf8 friday/patches/test_booking_cases.py [folder of the patched code]
SAMPLES: the real booking code of the three lanes (LiveBot, AccountB, multi_account.Account) on the real order code (NinjaTraderAdapter) with its own stand-in broker. Nothing can be sent."""
import os, sys, tempfile

sys.path.insert(0, os.path.abspath(sys.argv.pop(1) if len(sys.argv) > 1 else os.getcwd())); os.environ["OLYMPUS_NO_NET"] = "1"
import unittest
from engine import account_b as AB, live, multi_account as MA, ninjatrader as NT  # noqa: E402
from tests import test_atlas_miss as AM, test_atlas_stopmoved as SM, test_handclose_extras as HX  # noqa: E402

T, OUT, KEY, STOP, TGT = 1797930600, 1797931800, "macd_sweep", 27871.75, 28247.5      # Tue 2026-12-22 04:10 ET, out 20 minutes later
MODEL = -85.9                                                                          # the strategy's $ for one micro (27,913.50 to 27,871.50 less $1.90)


class Desk:
    """one lane on its own order code and stand-in broker"""
    def __init__(self, lane, qty=2):
        self.lane, self.qty, self.now, self.tmp = lane, qty, [T + 5], tempfile.mkdtemp(); self.ad, self.nt = SM.adapter(self.tmp, self.now); self.nt.move(27927.0); self.boot()

    def boot(self):
        pv = {"key": KEY, "short": "MACD", "qty": self.qty, "dir": 1, "entry": 27913.5, "stop": STOP, "target": TGT, "day": "2026-12-22", "combo": True}; clock = lambda: self.now[0]
        if self.lane == "LiveBot":
            b = live.LiveBot(); b.clock, b.cfg, b.state_path, b.adapter, b.state = clock, {"sym": "NQ", "tf": "5m", "adapter": "ninjatrader"}, os.path.join(self.tmp, "live.json"), self.ad, {}; b._push_send = lambda p: None
            b._open_routed, b._open_qty, b._open_src, b._second_prov, b.combo = T, self.qty, KEY, {T: pv}, {"conflict": "first_in", "guards": {}}; b._second_past_flat = lambda *a: False; b._second_mark = lambda *a: (27900.0, 0); self.b, self.free = b, lambda: b._open_routed is None
        elif self.lane == "AccountB":
            _, b = AM.make(tempfile.mkdtemp(), self.ad, now=self.now[0]); b.clock = clock; b.open_t = T; b.prov[T] = pv; b._past_flat = lambda *a: False; b.mark = lambda *a: (27900.0, 0); self.b, self.free = b, lambda: b.open_t is None
        else:
            b, r, _ = HX.account(self.ad, nt="Sim101"); r.clock = clock; b.ledger.clear(); b.seen = {("entry", T)}; b.open_t, b.open_qty = T, self.qty; self.b, self.free = b, lambda: b.open_t is None

    def enter(self): self.ad.send({"sym": "NQ", "side": "buy", "qty": self.qty, "stop": STOP, "target": TGT, "entry": 27913.5, "entry_t": T}); return self
    def tick(self, n=1): SM.tick(self.ad, self.nt, self.now, n); return self
    def leg(self): return self.ad.legs[0]
    def restart(self): self.ad = NT.NinjaTraderAdapter(self.ad._test_cfg, clock=lambda: self.now[0]); self.ad._sleep = lambda s: (self.nt.process(), self.now.__setitem__(0, self.now[0] + s)); self.ad._alert_fn = lambda *_: None; self.boot(); return self

    def poll(self, closed=True, kind="STOP"):
        """one round of the lane, in its own order: hand close first, then the strategy's exit"""
        self.now[0] = max(self.now[0] + 5, OUT + 60 if closed else 0); n = self.now[0]
        tr = {"entry_t": T, "exit_t": OUT, "dir": 1, "entry": 27913.5, "exit_kind": kind if closed else "OPEN", "exit_reason": kind, "qty": 1, "usd": MODEL, "pnl": MODEL}; view = {"strategies": {KEY: {"short": "MACD", "trades": [tr]}}}
        if self.lane == "LiveBot": self.b._hand_close_sync("NQ", n); self.b._second_manage(view, "NQ", n, OUT)
        elif self.lane == "AccountB": self.b.heal_hand_close("NQ", n); self.b.manage(view, "NQ", n, OUT)
        else: self.b.process({"res": {"trades": [tr] if closed else [], "events": []}, "state": {"price": 27900.0, "position": None if closed else {"entry_t": T, "dir": 1, "qty": self.qty, "entry": 27913.5, "stop": STOP}}, "sym": "NQ", "now": n, "secs": 300, "start": T - 3600, "flat_mod": 955, "entry_block": None, "fill_bar_seen": lambda _t: True})
        return self

    def rows(self): return [r for r in self.b.ledger if r.get("side") == "exit" and r.get("entry_t") == T]
    def says(self): return [(r["pnl"], r.get("pnl_basis") or r.get("pnl_src"), r["reason"]) for r in self.rows()]
    def cash(self):
        """what the stand-in broker really paid: every fill, less $1.90 a micro"""
        o = [x for x in self.nt.orders.values() if x["filled"]]; return round(sum((1 if x["action"] == "SELL" else -1) * x["filled"] * x["avg"] * 2 for x in o) - 1.9 * sum(x["filled"] for x in o if x["action"] == "BUY"), 2)


LANES = ("LiveBot", "AccountB", "Extra")
class Cases(unittest.TestCase):
    def each(self, play, want, qty=2):
        """play(desk) on every lane; want = [($, basis or source, reason)] on the books; returns the desks"""
        out = []
        for lane in LANES:
            with self.subTest(lane=lane): d = Desk(lane, qty); play(d); self.assertEqual((d.says(), d.free()), (want, True)); out.append(d)
        return out

    @staticmethod
    def stop(d): d.now[0] = OUT - 30; d.nt.move(27871.0); d.tick(3).poll()

    def test_1_entry_filled_in_two_parts(self):
        def play(d): d.nt.hold_partial = True; d.enter().tick(2); d.nt.price = 27929.0; d.nt.release(); d.tick(3); self.stop(d)
        for d in self.each(play, [(-228.8, "fills", "STOP")]): self.assertEqual(d.cash(), -228.8)

    def test_1b_the_second_part_never_fills(self):
        def play(d): d.nt.hold_partial = True; d.enter().tick(8); self.stop(d)
        for d in self.each(play, [(-112.4, "fills", "STOP")]): self.assertEqual(d.cash(), -112.4)

    def test_2_the_stop_fills_in_two_parts(self):
        def play(d): d.enter(); d.now[0] = OUT - 60; i = d.leg()["stop_id"]; d.nt._fill(i, 1, STOP); d.tick(2); d.nt._fill(i, 1, 27868.0); d.tick(2).poll()
        for d in self.each(play, [(-232.28, "fills", "STOP")]): self.assertAlmostEqual(d.cash(), -232.28, delta=.03)       # the average price is kept in cents

    def test_2b_one_at_the_target_one_at_the_stop(self):
        def play(d): d.enter(); d.now[0] = OUT - 60; d.nt._fill(d.leg()["target_id"], 1, TGT); d.tick(2); self.stop(d)
        for d in self.each(play, [(526.68, "fills", "STOP")]): self.assertAlmostEqual(d.cash(), 526.68, delta=.03)

    def test_3_closed_by_hand_is_an_estimate_and_booked_once(self):
        def play(d): d.enter(); d.now[0] = OUT - 60; d.nt.price = 27905.0; d.nt._do(f"CLOSEPOSITION;Sim101;{d.leg()['instrument']};;;;;;;;;;"); d.tick(4).poll(False).poll()
        for d in self.each(play, [(-111.8, "mark", "HAND CLOSE")]): self.assertEqual(d.cash(), -91.8)        # at the market when seen; a real account reads the broker's own $ first (engine/hand_truth.py, not touched)

    def late(self, play, paid):
        """KNOWN GAP: booked before the fill is known = the strategy's $, marked "model", and nothing corrects the row later"""
        def whole(d): d.enter(); d.now[0] = OUT - 60; play(d); d.poll(); d.tick(4).poll(); d.now[0] += 900; d.tick().poll()
        for d in self.each(whole, [(-171.8, "model", "STOP")]): self.assertEqual(d.cash(), paid); self.assertIsNone(d.ad.history[-1].get("exit_fill_px"))

    def test_4_the_stop_filled_but_the_bot_has_not_read_it(self): self.late(lambda d: d.nt.move(27871.0), -224.8)

    def test_4b_the_bot_closes_at_the_market(self): self.late(lambda d: setattr(d.nt, "price", 27880.0), -191.8)

    def test_5_restart_between_entry_and_exit(self):
        """the order code restores itself from its own file; the lane's open trade is handed back by the test"""
        def before(d): d.enter().tick().restart().tick(); self.stop(d)
        def down(d): d.enter().tick(); d.now[0] = OUT - 30; d.nt.move(27871.0); d.restart().tick(3).poll()
        def after(d): d.enter().tick(); d.now[0] = OUT - 30; d.nt.move(27871.0); d.tick(3).restart().poll()
        for play in (before, down, after): self.each(play, [(-224.8, "fills", "STOP")])


if __name__ == "__main__": unittest.main()
