"""For friday/patches/book_own_fills.patch: fails without it, passes with it. From the repo root: python -X utf8 friday/patches/test_book_own_fills.py [folder of the code to test]
The numbers are the real trade of Tue 2026-12-22, 04:10 ET (ATLAS MACD long, 1 micro). The two brokers here are stand-ins: nothing can be sent."""
import os, sys, tempfile

sys.path.insert(0, os.path.abspath(sys.argv.pop(1) if len(sys.argv) > 1 else os.getcwd())); os.environ["OLYMPUS_NO_NET"] = "1"
import unittest
from engine import account_b as AB, live  # noqa: E402
from tests import test_atlas_miss as AM  # noqa: E402

T, OUT, KEY = 1797930600, 1797931800, "macd_sweep"
MODEL = {"entry_t": T, "exit_t": OUT, "dir": 1, "entry": 27913.5, "exit_kind": "STOP", "qty": 1, "usd": -85.9}
def leg(fill, out, **k): return {"entry_t": T, "dir": 1, "filled": 1, "exit_qty": 1, "fill_px": fill, "exit_fill_px": out, "instrument": "MNQ 03-27", "closed": "stop filled", "closed_at": OUT, **k}
VIEW = {"strategies": {KEY: {"short": "MACD", "trades": [MODEL]}}}
PV = {"key": KEY, "short": "MACD", "qty": 1, "dir": 1, "entry": 27913.5, "stop": 27871.75, "target": 28247.5, "day": "2026-12-22", "combo": True}


def on_50k(*legs):
    """the lane of the incident: ATLAS on Zlarior's 50K (engine/live.py)"""
    ad = AM.NTStub(); ad.history = list(legs); ad.route_all_exits = True; b = live.LiveBot(); b.clock = lambda: OUT + 60; b.cfg = {"sym": "NQ", "tf": "5m", "adapter": "ninjatrader"}; b.state_path = os.path.join(tempfile.mkdtemp(), "s.json"); b.adapter = ad; b.state = {}
    b._open_routed, b._open_qty, b._open_src, b._second_prov, b.combo = T, 1, KEY, {T: dict(PV)}, {"conflict": "first_in", "guards": {}}; b._push_send = lambda p: None
    b._second_past_flat = lambda *a: False; b._second_manage(VIEW, "NQ", OUT + 60, OUT); return [a for a in ad.sent if a["side"] == "exit"][-1]


def on_funded(*legs):
    """ATLAS on its own account (engine/account_b.py)"""
    ad = AM.NTStub(); ad.history = list(legs); ad.route_all_exits = True; _, b = AM.make(tempfile.mkdtemp(), ad, now=OUT + 60); b.open_t = T; b.prov[T] = dict(PV); b._past_flat = lambda *a: False; b.manage(VIEW, "NQ", OUT + 60, OUT)
    return [a for a in ad.sent if a["side"] == "exit"][-1]


class T_(unittest.TestCase):
    def test_the_incident(self):
        for lane in (on_50k, on_funded): self.assertEqual(lane(leg(27927.0, 27871.75))["pnl"], -112.4, lane.__name__)      # the account moved -$112.38; without the patch -85.90

    def test_a_healthy_trade_stays_the_same(self):
        for lane in (on_50k, on_funded): self.assertEqual(lane(leg(27913.5, 27871.5))["pnl"], -85.9, lane.__name__)

    def test_a_missing_fill_keeps_the_model_and_says_so(self):
        for lane in (on_50k, on_funded):
            for legs in ((), (leg(27927.0, None),), (leg(27927.0, 27871.75, closed="closed outside the bot"),), (leg(27927.0, 27871.75, filled=2),), (leg(27927.0, 27871.75, adds=[{"n": 1}]),)):
                r = lane(*legs); self.assertEqual((r["pnl"], r["pnl_basis"]), (-85.9, "model"), (lane.__name__, legs))

    def test_with_the_real_order_code_and_its_own_stand_in_broker(self):
        from tests import test_atlas_stopmoved as SM; from engine import hand_truth as HT
        with tempfile.TemporaryDirectory() as tmp:
            now = [T + 5]; ad, fake = SM.adapter(tmp, now); fake.move(27927.0); self.assertTrue(ad.send({"sym": "NQ", "side": "buy", "qty": 1, "stop": 27871.75, "target": 28247.5, "entry": 27913.5, "entry_t": T})["ok"])
            fake.move(27871.0); SM.tick(ad, fake, now); self.assertEqual(HT.booked(ad, T, -85.9), (-112.4, "fills"), ad.history)

    def test_lit_books_its_own_fills_too(self):
        b = live.LiveBot(); b.adapter = AM.NTStub(); b.adapter.history = [leg(27927.0, 27871.75)]; b._open_adds = []; self.assertEqual(b._routed_pnl({"entry_t": T, "pnl": -85.9, "qty": 1}, 1), -112.4)


if __name__ == "__main__": unittest.main()
