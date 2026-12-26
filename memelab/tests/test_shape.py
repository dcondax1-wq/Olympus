"""python -X utf8 -m memelab.tests.test_shape : the shared shape, the cost sums, dead coins kept, nothing that can trade. No network."""
import json
import os
import re
import tempfile
import unittest

import memelab
from memelab import costs, loader, schema

PKG = os.path.dirname(os.path.abspath(memelab.__file__))
P = dict(id="solana:Aa", chain="solana", address="Aa", token="T", symbol="X", dex="d", created=1000, first_seen=1000, how="new_pools", source="t")


def snap(i, t, price=1.0, liq=1e4, found=True):
    return dict(id=i, t=t, found=found, price=price, liq=liq, fdv=None, vol_h1=None, vol_h24=None, buys_h1=None, sells_h1=None, source="t")


class Costs(unittest.TestCase):
    def test_buy_by_hand(self):              # $1,000 a side, $100 in, no fee: 1000 * 100 / 1100
        self.assertAlmostEqual(costs.buy(100, 2000, 1.0, fee=0), 90.909, 3)

    def test_flat_price_loses(self):
        for liq in (1e3, 1e4, 1e6):
            self.assertLess(costs.pool_round_trip(100, liq, 1, liq, 1)["pnl"], -2)

    def test_small_pool_is_worse(self):
        r = [costs.pool_round_trip(100, liq, 1, liq, 1)["ret"] for liq in (1e3, 1e4, 1e5)]
        self.assertEqual(r, sorted(r))

    def test_dead_is_a_full_loss(self):
        for liq, price in ((None, None), (0, 1), (1e4, 0), (1e4, None)):
            self.assertEqual(costs.pool_round_trip(100, 1e4, 1, liq, price)["pnl"], -100)

    def test_never_more_than_the_pool_holds(self):
        self.assertLessEqual(costs.sell(1e12, 300, 1.0), 150)

    def test_breakeven(self):
        m = costs.breakeven_move(100, 1e4)
        r = costs.pool_round_trip(100, 1e4, 1, 1e4 * (1 + m) ** .5, 1 + m)
        self.assertAlmostEqual(r["pnl"], 0, 3)
        self.assertIsNone(costs.breakeven_move(100, 1e4, sell_tax=1.0))

    def test_listed(self):
        self.assertAlmostEqual(costs.listed_round_trip(100, 1, 1)["pnl"], -1.39, 1)
        self.assertEqual(costs.listed_round_trip(100, 1, None)["pnl"], -100)


class Store(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.old = os.environ.get("MEMELAB_STORE")
        os.environ["MEMELAB_STORE"] = self.d.name
        os.makedirs(os.path.join(self.d.name, "snaps"))
        rows = [snap("solana:Aa", 1000), snap("solana:Aa", 4700, found=False, price=None, liq=None), snap("solana:Bb", 1000), snap("solana:Bb", 4600, 2.0),
                snap("solana:Cc", 1000), snap("solana:Dd", 1000), snap("solana:Dd", 4650, .05)]
        with open(os.path.join(self.d.name, "snaps", "1970-01-01.jsonl"), "w") as f:
            f.write("\n".join(map(json.dumps, rows)) + '\n{"half')
        with open(os.path.join(self.d.name, "pools.jsonl"), "w") as f:
            f.write("".join(json.dumps(dict(P, id="solana:" + a, address=a)) + "\n" for a in ("Aa", "Bb", "Cc", "Dd", "Aa")))

    def tearDown(self):
        self.d.cleanup()
        os.environ.pop("MEMELAB_STORE")
        if self.old:
            os.environ["MEMELAB_STORE"] = self.old

    def test_dead_and_unknown_are_kept(self):
        self.assertEqual([p["address"] for p in loader.pools()], ["Aa", "Bb", "Cc", "Dd"])
        by = loader.snaps_by_pool()
        self.assertEqual([loader.outcome(p["id"], 3600, by[p["id"]])["state"] for p in loader.pools()], ["dead", "up", "unknown", "down90"])
        self.assertEqual(loader.outcome("solana:Zz", 3600)["state"], "unknown")


class Real(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(schema.check(P, schema.POOL), [])
        self.assertTrue(schema.check(dict(P, created=1700000000000), schema.POOL))
        self.assertTrue(schema.check(dict(P, how=None), schema.POOL))
        bad = [(r["id"], e) for r in loader.pools() for e in schema.check(r, schema.POOL)] + [(r.get("id"), e) for r in loader.snaps() for e in schema.check(r, schema.SNAP)]
        self.assertEqual(bad[:5], [], "%d bad rows in the store" % len(bad))

    def test_every_look_belongs_to_a_pool(self):
        self.assertEqual({r["id"] for r in loader.snaps()} - {p["id"] for p in loader.pools()}, set())

    def test_bars(self):
        for s in loader.listed():
            b = loader.bars(s)
            self.assertEqual(len({r[0] for r in b}), len(b), s + " has a day twice")
            self.assertTrue(all(l <= min(o, c) and h >= max(o, c) and l > 0 for _, o, h, l, c, _ in b), s + " has an impossible bar")

    def test_nothing_can_trade(self):
        pat = re.compile(r"private_?key|seed_?phrase|mnemonic|sign_?transaction|send_?(raw_)?transaction|from_secret|web3\.eth|solders|solana\.rpc|quote-api\.jup|/swap\b", re.I)
        hits = []
        for d, _, fs in os.walk(PKG):
            if os.sep + "tests" in d or os.sep + "store" in d:
                continue
            for f in fs:
                if f.endswith((".py", ".js", ".mjs")):
                    with open(os.path.join(d, f), encoding="utf-8") as h:
                        hits += ["%s:%d" % (f, n) for n, line in enumerate(h, 1) if pat.search(line) and "# words only" not in line]
        self.assertEqual(hits, [], "looks like trading code (a warning text? end the line with '# words only')")


if __name__ == "__main__":
    unittest.main()
