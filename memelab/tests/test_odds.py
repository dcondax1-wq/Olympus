"""python -X utf8 -m memelab.tests.test_odds : the odds count every coin, dead and unknown ones too, and the chain readers read right. No network."""
import json
import os
import tempfile
import unittest

from memelab import costs
from memelab.odds import base, crowd, net, nightly, pump, report, stats

GRID = [60, 300, 3900, 90300]


def look(t, price=1.0, liq=2e4, found=True, **k):
    return dict(dict(id="solana:A", t=t, found=found, price=price, liq=liq, depth=liq, fee=.01, vol_h1=None), **k)


def unit(looks, moment=1, i="solana:A"):
    return {"id": i, "chain": "solana", "kind": "x", "cohort": "pump", "moment": moment, "early": 5, "looks": looks, "ages": GRID, "born": 0, "hook": None}


def at(prices, liqs=None):
    liqs = liqs or [2e4] * 4
    return [look(g, p, q) for g, p, q in zip(GRID, prices, liqs)]


class Counting(unittest.TestCase):
    def test_states(self):
        for p, q, want in ((2, 2e4, "up"), (.5, 2e4, "down"), (.05, 2e4, "down90"), (.5, 40, "dead"), (None, None, "unknown")):
            self.assertEqual(stats.one(unit(at([1, 1, p, 1], [2e4, 2e4, q, 2e4])), 60, 3600)["state"], want)

    def test_empty_at_the_buy_is_counted_not_hidden(self):
        us = [unit(at([1] * 4, [0, 0, 0, 0]))] * 5 + [unit(at([1] * 4), m) for m in range(40)]
        c = stats.cell(us, 60, 3600)
        self.assertEqual((c["seen"], c["not_buyable"], c["n"]), (45, 5, 40))

    def test_unknown_is_shown_and_counted_as_dead_again(self):
        us = [unit(at([1, 1, None, 1], [2e4, 2e4, None, 2e4]), m) for m in range(10)] + [unit(at([1, 1, 2, 1]), m) for m in range(30)]
        c = stats.cell(us, 60, 3600)
        self.assertEqual((c["states"]["unknown"]["k"], c["states"]["up"]["p"], c["dead_with_unknown"]["p"]), (10, 1.0, .25))
        m = c["money"]["100"]
        self.assertAlmostEqual(m["mean_if_unknown_is_zero"], m["mean"] * .75)

    def test_too_few_says_so(self):
        c = stats.cell([unit(at([1] * 4))] * 29, 60, 3600)
        self.assertTrue(c["too_few"])
        self.assertNotIn("money", c)

    def test_a_look_too_late_is_unknown(self):
        u = unit([look(60), look(60 + 6000)])
        self.assertEqual(stats.one(u, 60, 3600)["state"], "unknown")


class Money(unittest.TestCase):
    def test_same_as_the_shared_cost_model(self):
        a, b = look(0, 1.0, 1e4), look(1, 3.0, 2e4)
        self.assertAlmostEqual(stats.payout(100, a, b, "solana"), costs.pool_round_trip(100, 1e4, 1.0, 2e4, 3.0, .01, "solana")["back"])

    def test_never_more_than_was_in_the_pool(self):
        a, b = look(0, 1.0, 1e4), look(1, 1000.0, 200, depth=1e7)
        self.assertLessEqual(stats.payout(100, a, b, "solana"), 200)

    def test_dead_pays_nothing_and_the_kind_reading_is_kept_beside_it(self):
        us = [unit([look(60), look(300), look(3900, .9, 10, depth=9000)], m) for m in range(30)]
        m = stats.cell(us, 60, 3600)["money"]["100"]
        self.assertEqual(m["mean"], 0)
        self.assertGreater(m["pool_buys_back"]["mean"], 50)

    def test_without_the_best(self):
        rows = [{"state": "up", "moment": i, "back": {100: v}} for i, v in enumerate([10] * 19 + [10000])]
        m = stats.money(rows)
        self.assertEqual((m["median"], m["mean_without_best"], m["mean"]), (10, 10, 509.5))

    def test_ranges(self):
        lo, hi = stats.wilson(0, 100)
        self.assertEqual(lo, 0)
        self.assertAlmostEqual(hi, .037, 3)
        together = stats.share([{"state": "up" if m < 3 else "dead", "moment": m} for m in range(6) for _ in range(50)], "up")
        self.assertGreater(together["hi"] - together["lo"], .4)      # 300 coins from 6 moments are 6 facts, not 300


class Readers(unittest.TestCase):
    def test_trade_record(self):
        n = lambda v, k=8: int(v).to_bytes(k, "little")
        b = pump.TRADE + bytes([7] * 32) + n(1e9) + n(5e6) + b"\1" + bytes(32) + n(1700000000) + n(31e9) + n(1e15) + n(1e9) + n(7e14) + bytes(32) + n(95) + n(0) + bytes(32) + n(30) + n(0)
        r = pump.read_trade(b)
        self.assertEqual((r["sol"], r["t"], r["vsol"], r["vtok"], r["rsol"], r["fee"]), (1.0, 1700000000, 31.0, 1e9, 1.0, .0125))
        self.assertIsNone(pump.read_trade(b"\0" * 300))

    def test_base58(self):
        self.assertEqual(pump.b58(bytes(32)), "1" * 32)

    def test_pool_words(self):
        old = net.usd
        net.usd = lambda s, t: 2000.0
        try:
            base.use("base")
            w = lambda *v: "0x" + "".join("%064x" % x for x in v)
            r = {"kind": "v2", "pool": "0xp", "fee": .003, "quote": "0x" + "0" * 40, "coin_is0": True}
            s = base.state(r, 5, w(10 ** 24, 10 ** 18), None, None, 18)
            self.assertAlmostEqual(s["price"], .002)
            self.assertAlmostEqual(s["liq"], 4000)
            r.update(kind="v4", sqrt0=2 ** 96)
            s = base.state(r, 5, w(2 ** 97, 0, 0, 3000), w(10 ** 18), None, 18)      # price went x4, one ETH of depth unit
            self.assertAlmostEqual(s["price"], 8000)
            self.assertAlmostEqual(s["depth"], 2 * 2 * 2000)
            self.assertAlmostEqual(s["liq"], 2 * 1 * 2000)
            self.assertIsNone(base.state(r, 5, None, None, None, 18)["price"])       # no answer is not a zero
        finally:
            net.usd = old

    def test_only_questions(self):
        with self.assertRaises(AssertionError):
            net.rpc(net.BASE, "eth_accounts", [])
        self.assertFalse([m for m in net.READ_ONLY if not m.startswith(("get", "eth_get", "eth_call", "eth_block"))])


class Hands(unittest.TestCase):
    def test_same_wallets_are_found_and_a_shared_doorway_is_not(self):
        ring = ["w%d" % i for i in range(20)]
        books = {"a": {"wallets": ring}, "b": {"wallets": ring[:15] + ["door"]}}
        books.update({"c%d" % k: {"wallets": ["door"] + ["p%d_%d" % (k, i) for i in range(12)]} for k in range(12)})
        self.assertEqual(crowd.same_hands(books), {"a", "b"})


class Night(unittest.TestCase):
    def test_same_day_same_draw_and_old_enough(self):
        import datetime as dt
        with open(os.path.join(os.path.dirname(base.__file__), "plan.json"), encoding="utf-8") as f:
            plan = json.load(f)
        d = dt.date(2026, 12, 27)
        a, b = nightly.nightly_plan(plan, d), nightly.nightly_plan(plan, d)
        now = 1798329600
        self.assertEqual(pump.draw(a, now)[0], pump.draw(b, now)[0])
        self.assertNotEqual(pump.draw(a, now)[0], pump.draw(nightly.nightly_plan(plan, d + dt.timedelta(1)), now)[0])
        self.assertTrue(all(m + max(plan["looks_after_birth_s"]) < now for m in pump.draw(a, now)[0]))
        self.assertNotEqual(plan["cohorts"]["pump"]["moments"], 2)


class Store(unittest.TestCase):
    """The shared store of the collectors, with a made-up one."""

    def test_store_cohort(self):
        snap = lambda i, t, **k: dict(dict(id=i, t=t, found=True, price=1.0, liq=1e4, fdv=None, vol_h1=500, vol_h24=None, buys_h1=1, sells_h1=1, source="t"), **k)
        with tempfile.TemporaryDirectory() as d:
            old, os.environ["MEMELAB_STORE"] = os.environ.get("MEMELAB_STORE"), d
            try:
                os.makedirs(os.path.join(d, "snaps"))
                with open(os.path.join(d, "pools.jsonl"), "w") as f, open(os.path.join(d, "snaps", "a.jsonl"), "w") as g:
                    for k in range(40):
                        i = "bsc:%d" % k
                        f.write(json.dumps(dict(id=i, chain="bsc", address=str(k), token=None, symbol=None, dex=None, created=900, first_seen=1000 + 600 * k, how="new_pools", source="t")) + "\n")
                        g.write(json.dumps(snap(i, 1000)) + "\n")
                        if k < 35:
                            g.write(json.dumps(snap(i, 4700, found=k % 2 == 0, price=None if k % 2 else .5, liq=None if k % 2 else 8e3)) + "\n")
                u = report.store_units("new_pools")
                c = report.cohort("new_pools", u, {})
                x = c["odds"][0]
                self.assertEqual((x["n"], x["known"], x["states"]["unknown"]["k"], x["states"]["dead"]["k"]), (40, 35, 5, 17))
                self.assertTrue(c["odds"][1]["too_few"])                 # nobody has waited a day yet: no number
            finally:
                os.environ.pop("MEMELAB_STORE")
                if old:
                    os.environ["MEMELAB_STORE"] = old


if __name__ == "__main__":
    unittest.main()
