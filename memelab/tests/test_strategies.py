"""python -X utf8 -m memelab.tests.test_strategies : the 12 rules cannot see the future, the sums are right by hand, noise does not pass. No network, no real bars."""
import unittest

import numpy as np

from memelab import costs
from memelab.strategies import engine as E, fetch as F, pools as P, score as S, second as Z

MON = 1704067200                                  # Mon 2024-01-01
CFG = E.rules()
SET = {r["key"]: r for r in CFG["rules"]}


def bars(closes, t0=MON, step=E.DAY, vol=1e9, wick=0.0):
    rows, prev = [], closes[0]
    for i, c in enumerate(closes):
        rows.append((t0 + i * step, prev, max(prev, c) * (1 + wick), min(prev, c) * (1 - wick), c, vol))
        prev = c
    return rows


def noise(n, seed, sd=0.11, t0=MON, step=E.DAY):
    g = np.random.default_rng(seed)
    r = bars(list(np.exp(np.cumsum(g.normal(-sd * sd / 2, sd, n)))), t0, step, wick=0.02)
    v = np.exp(g.normal(20, 0.8, n))
    return [x[:5] + (v[i],) for i, x in enumerate(r)]


def ctx(btc_h, end):
    d = {}
    for t, o, h, l, c, v in btc_h:
        x = d.setdefault(t // E.DAY * E.DAY, [t // E.DAY * E.DAY, o, h, l, c, v])
        x[2], x[3], x[4] = max(x[2], h), min(x[3], l), c
    return dict(end=end, filter=CFG["size_filter"], btc=E.coin("BTC", d.values()), btc_h=E.coin("BTC", btc_h))


def world(days=300, coins=12):
    btc = noise(days * 24, 1, 0.008, step=E.HOUR)
    daily = [E.coin("C%d" % i, noise(days, 10 + i)) for i in range(coins)]
    hourly = [E.coin("C%d" % i, noise(days * 24, 50 + i, 0.012, step=E.HOUR)) for i in range(3)]
    return daily, hourly, btc


def cut(k, t):
    n = int(np.searchsorted(k["t"], t))
    return E.coin(k["name"], [tuple(k[q][i] for q in "tohlcv") for i in range(n)])


class NoFuture(unittest.TestCase):
    def test_cutting_the_future_changes_nothing_already_done(self):
        daily, hourly, btc = world()
        for days in (150, 223):
            t = MON + days * E.DAY
            full, part = ctx(btc, MON + 300 * E.DAY), ctx([b for b in btc if b[0] < t], t)
            for r in CFG["rules"]:
                a = E.run(r, daily, hourly, full)
                b = E.run(r, [cut(k, t) for k in daily], [cut(k, t) for k in hourly], part)
                done = [x for x in a if x["t1"] < t]
                self.assertEqual(done, [x for x in b if x["why"] not in ("open", "stopped") and x["t1"] < t], r["key"])
                self.assertGreater(len(a), 0, r["key"] + " never traded in the test world")
                self.assertEqual({(x["coin"], x["t0"], x["p0"]) for x in a if x["t0"] < t}, {(x["coin"], x["t0"], x["p0"]) for x in b}, r["key"])

    def test_never_two_at_once(self):
        daily, hourly, btc = world()
        for r in CFG["rules"]:
            last = {}
            for x in E.run(r, daily, hourly, ctx(btc, MON + 300 * E.DAY)):
                self.assertGreaterEqual(x["t0"], last.get(x["coin"], 0) - (E.DAY if r["key"] == "exit_stop_target" else 0), r["key"])
                self.assertGreater(x["t1"], x["t0"])
                last[x["coin"]] = x["t1"]


class ByHand(unittest.TestCase):
    X = ctx(bars([100.0] * 24 * 90, step=E.HOUR), MON + 90 * E.DAY)

    def go(self, key, closes, **k):
        return E.ALL[key](E.coin("A", bars(closes, **k)), SET[key]["set"], self.X)

    def test_crash_dip(self):                      # -30% on day 5: buy the open of day 6, sell the open of day 9
        r, = self.go("crash_dip", [1.0] * 5 + [0.7, 0.8, 0.9, 1.0, 1.1, 1.1])
        self.assertEqual((r["t0"], r["p0"], r["t1"], r["p1"]), (MON + 6 * E.DAY, 0.7, MON + 9 * E.DAY, 1.0))

    def test_breakout_and_exit(self):
        r, = self.go("breakout", [1.0] * 25 + [1.2] * 12 + [0.9, 0.8, 0.8])
        self.assertEqual((r["t0"], r["t1"]), (MON + 26 * E.DAY, MON + 38 * E.DAY))

    def test_weekend(self):
        r = self.go("weekend", [1 + i / 10 for i in range(9)])
        self.assertEqual([(E.weekday(x["t0"]), E.weekday(x["t1"]), x["t1"] - x["t0"]) for x in r], [(5, 0, 2 * E.DAY)])

    def test_new_listing(self):
        r, = self.go("new_listing", [float(i + 1) for i in range(20)])
        self.assertEqual((r["p0"], r["p1"], r["t1"] - r["t0"]), (1.0, 8.0, 7 * E.DAY))

    def test_stop_comes_before_target(self):
        rows = bars([1.0] * 25 + [1.2]) + [(MON + 26 * E.DAY, 1.2, 2.0, 0.5, 1.2, 1e9), (MON + 27 * E.DAY, 1.2, 1.2, 1.2, 1.2, 1e9)]
        r = E.exit_stop_target(E.coin("A", rows), SET["exit_stop_target"]["set"], self.X)[0]
        self.assertEqual(r["why"], "stop")
        self.assertAlmostEqual(r["p1"], 1.2 * 0.85)

    def test_gap_through_the_stop_pays_the_open(self):
        rows = bars([1.0] * 25 + [1.2, 1.2]) + [(MON + 27 * E.DAY, 0.4, 0.5, 0.3, 0.4, 1e9), (MON + 28 * E.DAY, 0.4, 0.4, 0.4, 0.4, 1e9)]
        self.assertEqual(E.exit_stop_target(E.coin("A", rows), SET["exit_stop_target"]["set"], self.X)[0]["p1"], 0.4)

    def test_bitcoin_lead(self):
        b = [100.0] * 480 + [102.0] * 20
        x = ctx(bars(b, step=E.HOUR), MON + 30 * E.DAY)
        r, = E.bitcoin_lead(E.coin("A", bars([1.0] * 482 + [1.1] * 18, step=E.HOUR)), SET["bitcoin_lead"]["set"], x)
        self.assertEqual((r["t0"], r["t1"], r["p0"], r["p1"]), (MON + 481 * E.HOUR, MON + 485 * E.HOUR, 1.0, 1.1))

    def test_stopped_pair_is_zero_and_shown_both_ways(self):
        r, = self.go("breakout", [1.0] * 25 + [1.2] * 5)
        self.assertEqual(r["why"], "stopped")
        self.assertEqual(E.pnl(r), -100)
        self.assertGreater(E.pnl(r, stopped_zero=False), -5)

    def test_thin_coin_is_left_alone(self):
        self.assertEqual(self.go("crash_dip", [1.0] * 5 + [0.7, 0.8, 0.9, 1.0, 1.1, 1.1], vol=1000.0), [])

    def test_rsi(self):
        self.assertAlmostEqual(E.rsi(np.array([1.0, 2.0, 1.0]), 2)[2], 50.0)
        self.assertEqual(E.rsi(np.array([3.0, 2.0, 1.0]), 2)[2], 0.0)

    def test_flat_price_costs_one_round_trip(self):
        self.assertAlmostEqual(E.money(1, 1), 100 * ((1 - costs.LISTED_FEE) * (1 - costs.LISTED_SLIP)) ** 2 - 100, 9)


class Scores(unittest.TestCase):
    def test_money_by_day_adds_up(self):
        daily, hourly, btc = world(200)
        x = ctx(btc, MON + 200 * E.DAY)
        clock = S.Clock(x["btc_h"], MON, x["end"])
        tr = S.prepare(E.run(SET["breakout"], daily, hourly, x), clock)
        closes = {k["name"]: S.coin_closes(k, clock) for k in daily}
        me, b, out = S.paths(tr, closes, clock)
        self.assertAlmostEqual(me.sum(), sum(r["pnl"] for r in tr), 6)
        self.assertAlmostEqual(b.sum(), sum(r["btc"] for r in tr), 6)
        self.assertAlmostEqual(S.by_week(me).sum(), me.sum(), 6)

    def test_drawdown(self):
        self.assertEqual(S.drawdown(np.array([5.0, -3, -4, 10])), 7)

    def test_twelve_coin_flips_look_good_alone_not_together(self):
        g, bad = np.random.default_rng(3), 0
        for i in range(40):
            a, b = S.luck(g.normal(0, 1, (12, 150)), n=600, seed=i)
            self.assertTrue((b >= a - 1e-9).all())
            bad += b.min() <= 0.05
        self.assertLessEqual(bad, 8)               # about 2 of 40 expected; one alone would "win" in about 18

    def test_a_real_edge_is_found(self):
        g = np.random.default_rng(4).normal(0, 1, (12, 150))
        g[5] += 0.5
        b = S.luck(g, n=1000)[1]
        self.assertLess(b[5], 0.05)

    def test_rule_that_never_trades_cannot_win(self):
        self.assertGreater(S.luck(np.vstack([np.zeros(100), np.random.default_rng(1).normal(0, 1, 100)]), n=500)[1][0], 0.9)


class Pools(unittest.TestCase):
    def look(self, t, price, liq=1e5, found=True):
        return dict(id="solana:A", t=t, found=found, price=price, liq=liq)

    def test_buys_after_the_decision(self):
        looks = [self.look(0, 1.0), self.look(600, 1.5), self.look(1200, 1.4), self.look(4900, 2.8)]
        self.assertEqual(P.buy_look("P2", looks)["t"], 1200)
        r = P.one("P2", dict(id="solana:A", chain="solana"), looks)
        self.assertGreater(r["pnl"], 80)
        self.assertLess(r["pnl"], 100)

    def test_gone_is_a_full_loss_and_unseen_is_unknown(self):
        p = dict(id="solana:A", chain="solana")
        self.assertEqual(P.one("P1", p, [self.look(0, 1.0), self.look(4000, None, None, False)])["pnl"], -100)
        self.assertEqual(P.one("P1", p, [self.look(0, 1.0), self.look(9000, 1.0)])["state"], "unknown")
        self.assertEqual(P.one("P1", p, [self.look(0, 1.0), self.look(900, 1.0)])["state"], "too early")
        self.assertEqual(P.one("P1", p, [self.look(0, 1.0), self.look(900, 1.0)], now=9000)["state"], "unknown")


class CoinbaseTrap(unittest.TestCase):
    """Seen on 2026-12-26: asked for hours, Coinbase put a whole month's bar on the first empty hour of the month. Its high and low are the future."""

    def test_long_bars_in_disguise_are_dropped(self):
        h = [(MON + i * E.HOUR, 1.0, 1.1, 0.9, 1.0, 10.0) for i in range(1, 24)]
        d = [(MON, 1.0, 1.1, 0.9, 1.0, 230.0)]
        month, whole_day = (MON, 1.0, 5.0, 0.1, 4.0, 9999.0), (MON, 1.0, 1.1, 0.9, 1.0, 230.0)
        self.assertEqual(F.clean_hours([month] + h, d), h)
        self.assertEqual(F.clean_hours([whole_day] + h, d), h)
        self.assertEqual(F.clean_hours(h, d), h)
        week = [(MON + i * E.DAY, 1.0, 1.1 + i / 100, 0.9, 1.0, 10.0 + i) for i in range(1, 7)]
        self.assertEqual(F.whole_period([(MON, 1.0, 1.16, 0.9, 1.0, 81.0)] + week), {MON})
        self.assertEqual(F.whole_period([(MON, 1.0, 1.1, 0.9, 1.0, 12.0)] + week), set())


class BrokenPrints(unittest.TestCase):
    def test_one_bad_print_goes_and_a_real_run_stays(self):
        good = bars([1.0] * 10 + [2.0, 4.0, 8.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0])
        bad = list(good)
        bad[4] = (bad[4][0],) + (4e-6,) * 4 + (0.0,)
        out, broken = Z.repair(bad)
        self.assertFalse(broken)
        self.assertNotIn(bad[4], out)
        self.assertGreaterEqual(len(out), 18)
        self.assertTrue(Z.repair(bars([1.0] * 20 + [1e6] * 20))[1])


class Written(unittest.TestCase):
    def test_twelve_rules_all_coded(self):
        self.assertEqual([r["key"] for r in CFG["rules"]], list(E.ALL))
        self.assertEqual(len(CFG["rules"]) + len(CFG["pools"]["rules"]), CFG["tries"])
        self.assertRegex(CFG["split"]["date"], r"^20\d\d-\d\d-\d\d$")


if __name__ == "__main__":
    unittest.main()
