"""python -X utf8 -m memelab.tests.test_paper : the paper desk. SIMULATED money, a made-up market, no network."""
import copy
import json
import os
import re
import tempfile
import unittest

from memelab.paper import book as B
from memelab.paper import desk, ledger
from memelab.paper.sources import Down

T0 = 1_800_000_000
DAY = 86400


def coin(i, born):
    return {"kind": "v2", "block": 1, "a": "0xa", "b": "0xb", "fee": .003, "pool": "0xp%s" % i, "quote": "0xb", "token": "0xt%s" % i, "coin_is0": True, "dec": 18, "born": born}


class Fake:
    """A market that knows every price at every second and remembers what it was asked."""

    def __init__(self, t=T0):
        self.t, self.new, self.old, self.after, self.down, self.asked, self.early, self.gone = t, [], [], {}, set(), [], 0, set()
        self.btc, self.daily = 50000.0, {}

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s

    def births(self, t0, t1=None):
        if "births" in self.down:
            raise Down("test")
        end = self.t if t1 is None else t1
        return [c for c in self.new if t0 < c["born"] <= end], end

    def drawn(self, seed, k, days):
        return self.old[:k]

    def looks(self, coins, t=None):
        if "looks" in self.down:
            raise Down("test")
        out = []
        for i, c in enumerate(coins):
            x = (t[i] if isinstance(t, list) else t) or self.t
            assert x <= self.t, "asked for the future"
            self.asked.append((c["pool"], x))
            price, liq = self.after.get(c["pool"], lambda x: (1.0, 20000.0))(x)
            out.append({"t": int(x) - self.early, "block": 1, "ok": True, "why": None, "price": price, "liq": liq, "fee": .003, "source": "test"})
        return out

    def buyers(self, c):
        return {"buys": 12, "wallets": ["w%d" % i for i in range(12)] if "bot" in c["pool"] else [c["pool"]]}

    def same_hands(self, books, need, part):
        n = {w: sum(w in b["wallets"] for b in books.values()) for b in books.values() for w in b["wallets"]}
        return {i for i, b in books.items() if len(b["wallets"]) >= need and sum(n[w] > 1 for w in b["wallets"]) >= part * len(b["wallets"])}

    def bars(self, s):
        return self.daily.get(s) or [[(int(self.t // DAY) - 40 + i) * DAY, 1, 1, 1, 1, 9] for i in range(40)]

    def quote(self, s):
        if "quote" in self.down:
            raise Down("test")
        p = self.btc if s == "BTC" else 1.0
        return {"t": int(self.t), "gone": s in self.gone, "bid": p, "ask": p, "source": "test"}


class Case(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.m = Fake()

    def run_it(self, **kw):
        return desk.Run(self.m, self.d.name, os.path.join(self.d.name, "state.json"), **kw).nightly()

    def rows(self, which="live"):
        return ledger.Ledger(os.path.join(self.d.name, which + ".jsonl")).rows

    def ev(self, ev, d="new_hour", which="live"):
        return [r for r in self.rows(which) if r["ev"] == ev and r.get("desk") == d]

    def desk(self, s, i="new_hour"):
        return next(d for d in s["desks"] if d["id"] == i)


class Fills(Case):
    def test_no_look_ahead(self):
        self.m.new = [coin(1, T0 - 100)]
        self.run_it()
        d, b = self.ev("decide")[0], self.ev("buy")[0]
        self.assertGreaterEqual(b["t"], d["at"] + 60)
        self.assertLess(d["n"], b["n"])
        self.assertTrue(all(t >= d["at"] + 60 for _, t in self.m.asked))      # no price of that pool was even read before
        self.assertNotIn("price", json.dumps(d))

    def test_a_stale_look_is_a_miss(self):
        self.m.new, self.m.early = [coin(1, T0 - 100)], 500
        self.run_it()
        self.assertEqual(self.ev("buy"), [])
        self.assertIn("60 s after", self.ev("miss")[0]["why"])

    def test_costs_by_hand(self):
        s = self.hour_later(lambda x: (1.0, 20000.0))
        want = B.costs.pool_round_trip(25, 20000, 1, 20000, 1, .003, "ethereum")["pnl"]
        self.assertAlmostEqual(self.desk(s)["net"], want, 1)
        self.assertLess(self.desk(s)["net_tax10"], self.desk(s)["net"] - 2)

    def hour_later(self, f, wait=3700):
        self.m.new, self.m.after["0xp1"] = [coin(1, T0 - 100)], f
        self.run_it()
        self.m.t += wait
        return self.run_it()

    def test_dead_is_zero(self):
        for liq in (0.0, 99.0):
            self.setUp()
            s = self.hour_later(lambda x: (1.0, 20000.0) if x < T0 + 1000 else (5.0, liq))
            d = self.desk(s)
            self.assertEqual((d["trades"], d["dead"], d["net"]), (1, 1, -25.0))

    def test_cannot_be_bought_is_a_miss(self):
        self.m.new, self.m.after["0xp1"] = [coin(1, T0 - 100)], lambda x: (1.0, 50.0)
        s = self.run_it()
        self.assertEqual((self.desk(s)["missed"], self.desk(s)["open"], self.desk(s)["cash"]), (1, 0, 1000.0))

    def test_unknown_stays_open_then_zero(self):
        self.m.new = [coin(1, T0 - 100)]
        self.run_it()
        self.m.down.add("looks")
        self.m.t += 4000
        s = self.run_it()
        self.assertEqual((self.desk(s)["trades"], self.desk(s)["unknown"], self.desk(s)["open"]), (0, 1, 1))
        self.m.t += 73 * 3600
        s = self.run_it()
        self.assertEqual((self.desk(s)["trades"], self.desk(s)["net"], self.desk(s)["dead"]), (1, -25.0, 0))
        self.assertIn("unknown for 72 hours", self.ev("sell")[0]["why"])

    def test_sold_at_the_planned_moment_even_if_read_late(self):
        self.hour_later(lambda x: (1.0, 20000.0) if x < T0 + 9000 else (99.0, 9e6), 90000)
        b, s = self.ev("buy")[0], self.ev("sell")[0]
        self.assertEqual(s["t"], b["t"] + 3660)
        self.assertLess(s["back"], 25)

    def test_cut_off_run_is_never_filled_later(self):
        self.m.new = [coin(1, T0 - 100)]
        self.run_it()
        p = os.path.join(self.d.name, "live.jsonl")
        with open(p, encoding="utf-8") as f:
            lines = f.readlines()
        k = next(i for i, x in enumerate(lines) if '"ev":"decide"' in x)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(lines[:k + 1])
        os.remove(os.path.join(self.d.name, "state.json"))
        self.m.t += 5000
        self.run_it()
        self.assertEqual((len(self.ev("buy")), self.ev("miss")[0]["why"]), (0, "the run stopped before the look"))


class Limits(Case):
    def test_ten_open_at_most(self):
        self.m.new = [coin(i, T0 - 100) for i in range(14)]
        s = self.run_it()
        self.assertEqual((self.desk(s)["open"], self.desk(s)["missed"]), (10, 4))
        self.assertTrue(all(x["usd"] <= 25 for x in self.ev("buy")))
        self.assertLessEqual(sum(x["usd"] for x in s["open"] if x["desk"] == "new_hour"), 300)

    def test_share_and_stop(self):
        a = desk.settings()["account"]
        b = B.Book([], "x", dict(a, max_open=99))
        self.assertIsNone(b.room(25, waiting=11))
        self.assertIn("30%", b.room(25, waiting=12))
        self.assertIn("a coin", b.room(26))
        for i in range(12):
            b.add({"ev": "buy", "desk": "x", "key": i, "coin": str(i), "usd": 25, "t": i})
            b.add({"ev": "sell", "desk": "x", "key": i, "back": 0.0, "back_tax": 0.0, "t": i, "why": "dead", "dead": True})
        self.assertIn("stopped for good", b.room(25))

    def test_the_stop_is_for_good(self):
        for i in range(3):
            born = self.m.t - 50
            self.m.new = [coin("%d_%d" % (i, k), born) for k in range(10)]
            self.m.after.update({c["pool"]: (lambda x, b=born: (1.0, 20000.0) if x < b + 1000 else (0.0, 0.0)) for c in self.m.new})
            s = self.run_it()
            self.m.t += 4000
        d = self.desk(s)
        self.assertTrue(d["stopped"])
        self.assertGreaterEqual(d["equity"], 500)
        n = len(self.ev("buy"))
        self.m.new = [coin("late", self.m.t - 50)]
        self.run_it()
        self.assertEqual(len(self.ev("buy")), n)

    def test_changed_settings_buy_nothing(self):
        self.run_it()
        c = copy.deepcopy(desk.settings())
        c["account"]["max_usd_a_coin"] = 500
        self.m.t += 4000
        self.m.new = [coin(1, self.m.t - 50)]
        s = self.run_it(cfg=c)
        self.assertEqual(self.ev("buy"), [])
        self.assertTrue(any("settings.json" in p for p in s["problems"]))


class ChainBook(Case):
    def test_only_coins_born_after_the_rule(self):
        self.m.new = [coin("before", T0 - 5), coin("after", T0 + 300)]
        self.run_it()
        self.assertEqual(self.ev("buy", "new_hour_chain", "chain"), [])
        self.m.t += 12000
        self.run_it()
        b = self.ev("buy", "new_hour_chain", "chain")
        self.assertEqual([x["pool"]["pool"] for x in b], ["0xpafter"])
        self.assertEqual((b[0]["t"], b[0]["delay_s"], self.ev("sell", "new_hour_chain", "chain")[0]["t"]), (T0 + 420, 60, T0 + 420 + 3660))

    def test_after_the_stop_no_money_but_still_counted(self):
        self.run_it()
        self.m.new = [coin(i, T0 + 300 + 400 * i) for i in range(40)]
        self.m.after = {c["pool"]: (lambda x, b=c["born"]: (1.0, 20000.0) if x < b + 600 else (0.0, 0.0)) for c in self.m.new}
        self.m.t += 30000
        self.run_it()
        d = self.desk(self.run_it(), "new_hour_chain")
        self.assertTrue(d["stopped"])
        self.assertGreater(d["after_the_stop"]["trades"], 0)
        self.assertEqual(d["trades"] + d["after_the_stop"]["trades"] + d["missed"], 40)
        self.assertEqual(d["net"], -25.0 * d["trades"])
        self.assertGreaterEqual(d["cash"], 500)

    def test_source_down_keeps_the_place(self):
        self.run_it()
        self.m.new = [coin(1, T0 + 300)]
        self.m.t += 12000
        self.m.down.add("looks")
        self.run_it()
        self.assertEqual(self.ev("read", "new_hour_chain", "chain"), [])
        self.m.down.clear()
        self.m.t += 700
        self.run_it()
        self.assertEqual(len(self.ev("buy", "new_hour_chain", "chain")), 1)


class Operator(Case):
    def test_both_groups_counted_apart_and_the_rule_came_first(self):
        self.m.new = [coin(k, T0 - 100) for k in ("bot1", "bot2", "free")]
        self.run_it()
        self.m.t += 4000
        g = self.desk(self.run_it())["groups"]
        self.assertEqual([g[k]["trades"] for k in ("operator_run", "others", "not_read_yet")], [2, 1, 0])
        rows = self.rows()
        self.assertLess(next(r["n"] for r in rows if r["ev"] == "rule"), next(r["n"] for r in rows if r["ev"] == "sell"))

    def test_buyers_not_readable_is_said(self):
        self.m.new, self.m.buyers = [coin(1, T0 - 100)], lambda c: (_ for _ in ()).throw(Down("test"))
        self.run_it()
        self.m.t += 4000
        self.assertEqual(self.desk(self.run_it())["groups"]["not_read_yet"]["trades"], 1)


class Listed(Case):
    def up(self, last):
        n = int(self.m.t // DAY)
        return [[(n - 30 + i) * DAY, 1, 1.01, .9, 1, 9] for i in range(29)] + [[(n - 1) * DAY, 1, last, 1, last, 9]]

    def test_breakout_then_trailing_stop(self):
        self.m.daily["DOGE"] = self.up(2)
        self.run_it()
        self.assertEqual([x["coin"] for x in self.ev("buy", "trail")], ["DOGE"])
        self.m.t += DAY
        self.m.daily["DOGE"] = self.up(2)[:-1] + [[(int(self.m.t // DAY) - 2) * DAY, 1, 2, 1, 2, 9], [(int(self.m.t // DAY) - 1) * DAY, 1, 2, 1, 1.4, 9]]
        self.run_it()
        self.assertEqual(self.ev("sell", "trail"), [])        # only the closes since the buy count: 1.4 is the first
        self.m.t += DAY
        self.m.daily["DOGE"].append([(int(self.m.t // DAY) - 1) * DAY, 1, 1, 1, 1.0, 9])
        self.run_it()
        s, w = self.ev("sell", "trail")[0], self.ev("wish_sell", "trail")[0]
        self.assertGreaterEqual(s["t"], w["at"] + 60)

    def test_a_delisted_coin_is_zero(self):
        self.m.daily["DOGE"] = self.up(2)
        self.run_it()
        self.m.t += DAY
        real, self.m.bars = self.m.bars, lambda s: None if s == "DOGE" else real(s)
        self.m.gone.add("DOGE")
        s = self.run_it()
        d = self.desk(s, "trail")
        self.assertEqual((d["trades"], d["dead"], d["net"]), (1, 1, -25.0))

    def test_no_price_for_days_is_zero_with_the_reason(self):
        self.m.daily["DOGE"] = self.up(2)
        self.run_it()
        real, self.m.bars = self.m.bars, lambda s: None if s == "DOGE" else real(s)
        self.m.down.add("quote")
        for _ in range(5):
            self.m.t += DAY
            s = self.run_it()
        self.assertEqual((self.desk(s, "trail")["trades"], self.desk(s, "trail")["net"]), (1, -25.0))
        self.assertIn("unknown for 72 hours", self.ev("sell", "trail")[0]["why"])

    def test_leaders_wait_for_a_new_week(self):
        self.m.daily = {"DOGE": self.up(2), "WIF": self.up(3)}
        self.run_it()
        self.assertEqual(self.ev("buy", "leaders"), [])
        self.m.t += 7 * DAY
        self.m.daily = {"DOGE": self.up(2), "WIF": self.up(3)}
        self.run_it()
        self.assertEqual({x["coin"] for x in self.ev("buy", "leaders")}, {"DOGE", "WIF"})


class TheLedger(Case):
    def test_run_twice_same_ledger(self):
        self.m.new = [coin(1, T0 - 100)]
        self.run_it()
        self.m.t = T0 + 200
        a = [self.rows(k) for k in ("live", "chain")]
        for down in ((), ("looks", "births", "quote")):
            self.m.down = set(down)
            self.run_it()
            self.assertEqual(a, [self.rows(k) for k in ("live", "chain")])

    def test_everything_down_leaves_a_good_ledger(self):
        self.m.down = {"looks", "births", "quote"}
        self.m.bars = lambda s: (_ for _ in ()).throw(Down("test"))
        s = self.run_it()
        self.assertTrue(s["ok"] and s["problems"])
        self.assertTrue(ledger.check(os.path.join(self.d.name, "live.jsonl"))[0])

    def change(self, f):
        p = os.path.join(self.d.name, "live.jsonl")
        with open(p, encoding="utf-8") as h:
            x = h.read().splitlines(True)
        with open(p, "w", encoding="utf-8", newline="\n") as h:
            h.write("".join(f(x)))
        return p

    def test_a_changed_line_is_caught(self):
        edits = {"number": lambda x: [y.replace('"usd":25', '"usd":20') for y in x], "gone": lambda x: x[:2] + x[3:], "swapped": lambda x: x[:1] + [x[2], x[1]] + x[3:], "end cut off": lambda x: x[:-1]}
        for name, f in edits.items():
            with self.subTest(name):
                self.setUp()
                self.m.new = [coin(1, T0 - 100)]
                self.run_it()
                p = self.change(f)
                with open(p, "rb") as h:
                    before = h.read()
                self.m.t += 4000
                s = self.run_it()
                self.assertFalse(s["ok"])
                with open(p, "rb") as h:
                    self.assertEqual(before, h.read())        # a broken ledger is never written to

    def test_half_line_is_cut_and_told(self):
        self.run_it()
        with open(os.path.join(self.d.name, "live.jsonl"), "a", encoding="utf-8") as h:
            h.write('{"n":99,"ev":"bu')
        self.m.t += 4000
        self.assertTrue(self.run_it()["ok"])
        self.assertEqual([r["ev"] for r in self.rows()].count("torn"), 1)

    def test_state_is_simulated_and_has_the_shape(self):
        s = self.run_it()
        self.assertTrue(s["simulated"])
        self.assertLessEqual({"at", "start", "equity", "cash", "desks", "open", "closed", "limits", "note"}, set(s))
        for d in s["desks"]:
            self.assertLessEqual({"id", "name", "why", "trades", "net", "median", "ahead", "dead", "unknown", "equity_line"}, set(d))
        self.assertTrue(all(r["simulated"] is True for k in ("live", "chain") for r in self.rows(k)))


class NoWallet(unittest.TestCase):
    def test_nothing_can_reach_a_wallet(self):
        bad = re.compile(r"private_?key|mnemonic|seed_?phrase|sendTransaction|sendRaw|signTransaction|eth_send|personal_|keypair|web3|eth_account|solders|/orders|api_?key|passphrase|secret", re.I)
        for f in os.listdir(ledger.HERE):
            if f.endswith(".py"):
                with open(os.path.join(ledger.HERE, f), encoding="utf-8") as h:
                    text = h.read()
                self.assertIsNone(bad.search(text), f)
                self.assertNotIn("data=", text.replace("metadata=", ""), f)      # no request with a body from here

    def test_said_in_every_file(self):
        for f in os.listdir(ledger.HERE):
            if f.endswith((".md", "settings.json")) or f in ("__init__.py", "ledger.py", "book.py", "desk.py", "__main__.py"):
                with open(os.path.join(ledger.HERE, f), encoding="utf-8") as h:
                    self.assertIn("simulated", h.read().lower(), f)


if __name__ == "__main__":
    unittest.main()
