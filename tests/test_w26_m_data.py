"""Wave 12-26, lane m-data: the collectors write only what the shared shape allows, keep the dead, and hold nothing that can trade. No network."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from memelab import loader, schema
from memelab.data import listed, store


class Listed(unittest.TestCase):
    def test_store_is_clean(self):
        idx = loader.listed()
        self.assertGreater(len(idx), 40)
        self.assertTrue({"BTC", "DOGE", "SHIB", "PEPE"} <= set(idx))
        self.assertTrue(any(v["dead"] for v in idx.values()), "a list with no dead coin is a survivor list")
        for s, v in idx.items():
            b = loader.bars(s)
            self.assertEqual((b[0][0], b[-1][0], len(b)), (v["first"], v["last"], v["days"]), s)
            self.assertTrue(all(r[0] % 86400 == 0 for r in b), s)

    def test_open_bar_is_dropped(self):
        rows = [(0, 1, 2, .5, 1, 9), (86400, 1, 2, .5, 1, 9), (172800, 1, 2, .5, 1, 9), (86400, 1, 2, .5, 3, 9)]
        out = listed.clean(rows, "1d", 172800 + 3600)
        self.assertEqual([r[0] for r in out], [0, 86400])
        self.assertEqual(out[1][2], 3)                     # high is never below the close


class Store(unittest.TestCase):
    def test_add_only_checked(self):
        with tempfile.TemporaryDirectory() as d:
            old, os.environ["MEMELAB_STORE"] = os.environ.get("MEMELAB_STORE"), d
            try:
                p = store.pool("solana", "Aa", "T", "X", "d", 1000, 1000, "graduated", "chain")
                self.assertEqual((len(store.add_pools([p])), len(store.add_pools([p]))), (1, 0))
                store.add_snaps([store.snap("solana:Aa", 1060, True, 1.23456789, 5000, source="chain"), store.snap("solana:Aa", 4660, False, source="chain")])
                self.assertEqual(loader.outcome("solana:Aa", 3600)["state"], "dead")
                self.assertEqual(loader.snaps()[0]["price"], 1.23457)
                with self.assertRaises(ValueError):
                    store.add_snaps([store.snap("solana:Zz", 1, True, 1, 1, source="chain")])
                with self.assertRaises(ValueError):
                    store.add_pools([dict(p, created=10 ** 12)])
            finally:
                os.environ.pop("MEMELAB_STORE")
                if old:
                    os.environ["MEMELAB_STORE"] = old

    def test_size(self):
        n = sum(os.path.getsize(os.path.join(a, f)) for a, _, fs in os.walk(loader.root()) for f in fs)
        self.assertLess(n, 15e6)


if __name__ == "__main__":
    unittest.main()
