"""Wave 12-26, lane m-data: the collectors write only what the shared shape allows, keep the dead, and hold nothing that can trade. No network."""
import base64
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from memelab import loader, schema
from memelab.data import chain, launches, listed, store


class Listed(unittest.TestCase):
    def test_store_is_clean(self):
        idx = loader.listed()
        self.assertGreater(len(idx), 40)
        self.assertTrue({"BTC", "DOGE", "SHIB", "PEPE"} <= set(idx))
        self.assertTrue(any(v["dead"] for v in idx.values()), "a list with no dead coin is a survivor list")
        for s, v in idx.items():
            b = loader.bars(s)
            if not b:                                                  # bars stay on the machine that made them (public repo)
                continue
            self.assertEqual((b[0][0], b[-1][0], len(b)), (v["first"], v["last"], v["days"]), s)
            self.assertTrue(all(r[0] % 86400 == 0 for r in b), s)

    def test_open_bar_is_dropped(self):
        rows = [(0, 1, 2, .5, 1, 9), (86400, 1, 2, .5, 1, 9), (172800, 1, 2, .5, 1, 9), (86400, 1, 2, .5, 3, 9)]
        out = listed.clean(rows, "1d", 172800 + 3600)
        self.assertEqual([r[0] for r in out], [0, 86400])
        self.assertEqual(out[1][2], 3)                     # high is never below the close

    def test_bad_prints(self):
        rows = [(i * 86400,) + (1.0 if i != 10 else 30.0,) * 4 + (0,) for i in range(20)]
        out, dropped, cut = listed.unglitch(rows)
        self.assertEqual((len(out), dropped, cut), (19, 1, None))
        crash = [(i * 86400,) + (1.0 if i < 10 else 0.02,) * 4 + (0,) for i in range(20)]
        self.assertEqual(listed.unglitch(crash)[0], crash)                  # a real crash stays in
        swap = [(i * 86400,) + (1.0 if i < 10 else 1e6,) * 4 + (0,) for i in range(20)]
        self.assertEqual(listed.unglitch(swap)[2], 10 * 86400)


class Chain(unittest.TestCase):
    def test_curve_state(self):
        raw = bytes(range(32))
        tok = launches.b58(raw)
        d = launches.TRADE + raw + bytes(8 + 8 + 1 + 32 + 8) + struct.pack("<4Q", 30 * 10 ** 9, 1073 * 10 ** 12, 5 * 10 ** 9, 700 * 10 ** 12)
        t = {"meta": {"logMessages": ["Program data: " + base64.b64encode(d).decode()]}}
        s = launches.state(t, tok)
        self.assertEqual(s, (30.0, 1073e6, 5.0, 700e6))
        self.assertIsNone(launches.state(t, "another"))
        price, liq = launches.mark(s, 60)
        self.assertAlmostEqual(price, 30 / 1073e6 * 60)
        self.assertEqual(liq, 600)                                          # twice the REAL money, not the pretend money

    def test_b58(self):
        self.assertEqual(launches.b58(bytes(32)), "1" * 32)

    def test_pool_holdings(self):
        b = lambda m, a, d, o: {"mint": m, "owner": o, "uiTokenAmount": {"amount": str(a), "decimals": d}}
        t = {"meta": {"postTokenBalances": [b("C", 5 * 10 ** 6, 6, "P"), b(chain.WSOL, 2 * 10 ** 9, 9, "P"), b("C", 9, 6, "someone")]}}
        self.assertEqual(chain.held(t, "P"), {"C": 5.0, chain.WSOL: 2.0})

    def test_pretend_cash_is_not_money(self):
        price, liq = chain.value(1e9, 0.0, 17.58, 60)                       # an emptied pool: still shows a price, holds nothing
        self.assertGreater(price, 1e-6)
        self.assertEqual(liq, 0)
        from memelab.data import watch
        s = watch.to_snap("solana:Aa", {"dexId": "pumpswap", "priceUsd": "0.0000011", "priceNative": "0.0000000183", "liquidity": {"usd": 1060, "base": 9.6e8, "quote": 0.02}}, 1)
        self.assertLess(s["liq"], 3)

    def test_jump_lands_just_after_the_moment(self):
        from unittest import mock
        asked = []

        def node(url, method, params, tries=1):             # a pretend chain: one block every 0.31 s, every 7th slot empty
            slot = params[0]
            t = 1000000 + int(slot * 0.31)
            if slot % 7 == 0:
                return True, None
            asked.append(method)
            return True, t if method == "getBlockTime" else {"blockTime": t, "signatures": ["s%d" % slot]}
        with mock.patch.object(chain.net, "rpc", node):
            slot = 50000
            for back in (30, 400, 5000):
                at = 1000000 + int(slot * 0.31) - back
                got = chain.block_mark(slot, 1000000 + int(slot * 0.31), at)
                self.assertTrue(got, back)
                self.assertTrue(1 <= 1000000 + int(int(got[1:]) * 0.31) - at <= 6)

    def test_two_sources_agree(self):
        from memelab.data import check
        got = check.run()
        n, ok = sum(v[0] for v in got.values()), sum(v[1] for v in got.values())
        if not n:
            self.skipTest("the 1-minute bars are not in the public repo: python -m memelab.data poolbars makes them")
        self.assertGreater(n, 100)
        self.assertGreater(ok / n, 0.95)

    def test_first_look_is_not_the_opening(self):
        for p in loader.pools():
            if p["how"] in ("graduated", "launch_chain", "base_v2_chain"):
                self.assertEqual(p["first_seen"], p["created"] + 60)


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
