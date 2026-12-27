"""python -X utf8 -m memelab.tests.test_guard : fakes die, a real edge lives, the sums are right, every rule has its source. No network."""
import json
import os
import re
import unittest

from memelab import costs
from memelab.guard import deskcheck, house, newcoins, plants, redteam, scorecheck

HERE = os.path.dirname(os.path.abspath(redteam.__file__))


def run(make, seed=1, tried=1, **k):
    t, b = make(seed)
    return redteam.attack(t, b, b["BTC"], tried=tried, seed=seed, **k)


def state(r, name):
    return next(x["state"] for x in r["attacks"] if x["attack"] == name)


class RedTeam(unittest.TestCase):
    def test_real_edge_survives(self):
        for s in range(3):
            self.assertEqual(run(plants.real, s, 40)["verdict"], "survived")

    def test_fakes_are_killed_for_the_right_reason(self):
        for make, why, tried in ((plants.noise, "boot", 1), (plants.peek, "later", 1), (plants.ghost, "prices", 1), (plants.lucky, "best5", 1), (plants.misprint, "clean", 1), (plants.tide, "random", 1), (plants.fluke, "random", 40)):
            r = run(make, 1, tried)
            self.assertEqual((r["verdict"], state(r, why)), ("killed", "killed"), make.__name__)

    def test_never_survives_on_little_or_missing_data(self):
        t, b = plants.real(1)
        self.assertNotEqual(redteam.attack(t[:12], b, b["BTC"])["verdict"], "survived")
        self.assertNotEqual(redteam.attack(t, None, b["BTC"])["verdict"], "survived")
        self.assertNotEqual(redteam.attack(t, b)["verdict"], "survived")
        self.assertEqual(redteam.attack([], b)["verdict"], "not proven")

    def test_one_coin_is_killed(self):
        t, b = plants.real(1)
        self.assertEqual(state(redteam.attack([x for x in t if x["coin"] == "PLANT0"], b, b["BTC"]), "coin"), "killed")

    def test_dead_is_a_full_loss_and_costs_match(self):
        self.assertEqual(redteam.gross_net(dict(p_in=1, p_out=None)), (-1, -1))
        self.assertEqual(redteam.gross_net(dict(p_in=1, p_out=None, liq_in=1e4, liq_out=None))[1], -1)
        self.assertAlmostEqual(redteam.gross_net(dict(p_in=1, p_out=2))[1], costs.listed_round_trip(100, 1, 2)["ret"])
        self.assertAlmostEqual(redteam.gross_net(dict(p_in=1, p_out=2, liq_in=1e4, liq_out=1.4e4))[1], costs.pool_round_trip(100, 1e4, 1, 1.4e4, 2)["ret"])

    def test_new_coin_numbering_is_not_a_profit(self):
        """SAITAMA, June 2022, seen in the real store, rebuilt here so no price file is needed: it jumps ten million times when the coin was renumbered."""
        t, b = plants.noise(1)
        c, when = t[5]["coin"], t[5]["t_out"]
        b[c] = [tuple([r[0]] + [v * 1e7 for v in r[1:5]] + [r[5]]) if r[0] >= when else r for r in b[c]]
        t = [dict(x, p_in=x["p_in"] * (1e7 if x["coin"] == c and x["t_in"] >= when else 1), p_out=x["p_out"] * (1e7 if x["coin"] == c and x["t_out"] >= when else 1)) for x in t]
        r = redteam.attack(t, b, b["BTC"])
        self.assertGreater(r["avg"], 1e5)
        self.assertEqual((state(r, "clean"), r["verdict"]), ("killed", "killed"))

    def test_one_price_a_day_never_survives(self):
        t, b = plants.real(1)
        self.assertEqual(redteam.attack(t, {c: [r[:5] + (0.0,) for r in v] for c, v in b.items()}, b["BTC"])["verdict"], "not proven")

    def test_same_answer_twice(self):
        self.assertEqual(run(plants.real, 4), run(plants.real, 4))

    def test_backwards_trade_is_refused(self):
        with self.assertRaises(ValueError):
            redteam.attack([dict(coin="A", t_in=2, t_out=1, p_in=1, p_out=1)])


def births(back, n=120, liq=1e6):
    """n births over 30 moments: price 1 at two looks, then back[k] times that."""
    L = lambda t, p: dict(t=t, price=p, liq=liq if p else 0.0, depth=liq if p else 0.0, fee=0.003)
    return [dict(moment=k % 30, looks=[L(60, 1.0), L(300, 1.0), L(3900, back(k))]) for k in range(n)]


class NewCoins(unittest.TestCase):
    def test_a_few_giants_do_not_count(self):
        r = newcoins.attack(births(lambda k: 60.0 if k % 40 == 0 else 0.4), 0, 2, "base")
        self.assertGreater(r["avg"], 0)
        self.assertEqual(r["verdict"], "killed")

    def test_real_and_dead(self):
        self.assertEqual(newcoins.attack(births(lambda k: 1.6 if k % 3 else 0.7), 0, 2, "base")["verdict"], "survived")
        r = newcoins.attack(births(lambda k: 0), 0, 2, "base")
        self.assertEqual((r["avg"], r["verdict"]), (-100, "killed"))

    def test_false_pools_are_left_out_and_counted(self):
        r = newcoins.attack(births(lambda k: 1.1, liq=2e8), 0, 2, "base")
        self.assertEqual((r["n"], r["fake"]), (0, 120))

    def test_never_more_than_the_pool_holds(self):
        a, b = dict(price=1.0, liq=500, depth=1e9, fee=0), dict(price=9.0, liq=300, depth=1e9, fee=0)
        self.assertLessEqual(newcoins.pnl(a, b, "base"), 50)


def scored(good, pool, n=240):
    """n coins, half die. `good` = the score knows, `pool` = the pool size knows."""
    import random
    r, out = random.Random(5), []
    for k in range(n):
        died = k % 2 == 0
        f = lambda knows: r.gauss(65 if died else 35, 12) if knows else r.gauss(50, 12)
        out.append(dict(id="solana:%d" % k, t=100, maker=None, score=f(good), facts=dict(liq_usd=1e4 - 50 * f(pool)), looks=[[100, True, 1.0, 5000.0], [3760, True, 0.01 if died else 1.0, 5000.0]]))
    return out


class ScoreCheck(unittest.TestCase):
    def test_real_warning_survives_and_noise_dies(self):
        self.assertEqual(scorecheck.attack(scored(True, False), 3600)["verdict"], "survived")
        self.assertEqual(scorecheck.attack(scored(False, False), 3600)["verdict"], "killed")

    def test_a_copy_of_the_pool_size_adds_nothing(self):
        C = scored(False, True)
        for r in C:
            r["score"] = (1e4 - r["facts"]["liq_usd"]) / 50
        self.assertEqual(scorecheck.attack(C, 3600)["verdict"], "adds nothing over one simple fact")

    def test_scored_when_dead_is_caught(self):
        C = scored(True, False)
        C[0]["looks"][0][3] = 0.0
        self.assertEqual(scorecheck.attack(C, 3600)["verdict"], "killed")

    def test_no_answer_yet(self):
        self.assertEqual(scorecheck.attack([dict(r, looks=r["looks"][:1]) for r in scored(True, True)], 3600)["verdict"], "not proven")


def desk(change=None):
    """A small honest ledger in the paper desk's words: one coin sold, one coin dead. `change(rows)` breaks it, then the hashes are made again (a careful cheat)."""
    look = lambda t, price=1.0, liq=1e4: dict(t=t, price=price, liq=liq, fee=0.003, ok=True)
    n = costs.network("ethereum")
    c = costs.buy(25 - n, 1e4, 1.0, 0.003)
    d = dict(desk="new_hour", coin="x")
    rows = [dict(ev="start", at=1000, settings=dict(fills=dict(delay_s=60), account=dict(max_usd_a_coin=25, max_open=10), desks=[dict(id="new_hour", kind="chain", hold_s=3600)]))]
    for k in "ab":
        rows.append(dict(d, ev="decide", at=1010, key=k))
    for k in "ab":
        rows.append(dict(d, ev="buy", at=1090, key=k, usd=25, t=1080, look=look(1080), coins=c, fee=0.003))
    rows.append(dict(d, ev="sell", at=4800, key="a", t=4745, look=look(4745, 2.0, 1.4e4), back=round(costs.sell(c, 1.4e4, 2.0, 0.003) - n, 4), dead=False, why="time"))
    rows.append(dict(d, ev="sell", at=4800, key="b", t=4745, look=look(4745, 0.0, 0.0), back=0.0, dead=True, why="dead"))
    if change:
        change(rows)
    prev = "0" * 64
    for i, r in enumerate(rows):
        r.update(n=i, simulated=True, prev=prev)
        prev = r["hash"] = deskcheck.fresh(r)
    return rows


class DeskCheck(unittest.TestCase):
    def test_honest_ledger_holds(self):
        self.assertEqual(deskcheck.audit(desk()), [])

    def test_every_cheat_is_seen(self):
        cheats = dict(price_before_decision=lambda r: (r[3].update(t=1015), r[3]["look"].update(t=1015)), dead_coin_paid=lambda r: r[6].update(back=25.0), too_much_back=lambda r: r[5].update(back=r[5]["back"] + 1),
                      no_decision=lambda r: r.pop(1), sold_when_it_suited=lambda r: (r[5].update(t=2500), r[5]["look"].update(t=2500)), over_the_limit=lambda r: r[3].update(usd=100), clock_back=lambda r: r[5].update(at=900))
        for name, f in cheats.items():
            self.assertTrue(deskcheck.audit(desk(f)), name)

    def test_changed_line_and_rewritten_file(self):
        rows = desk()
        rows[5]["back"] += 0.001
        self.assertIn("changed", deskcheck.audit(rows)[0][1])
        self.assertTrue(deskcheck.only_added(b"a\n", b"a\nb\n"))
        self.assertFalse(deskcheck.only_added(b"a\nb\n", b"a\nc\nd\n"))


class House(unittest.TestCase):
    def test_costs(self):
        c = house.cost_table()
        for p in c["pools"]:
            self.assertEqual(p["left"], sorted(p["left"], reverse=True))
            self.assertLess(p["left_new_coin"][0], p["left"][0])
        self.assertAlmostEqual(c["pools"][1]["left"][0], costs.pool_round_trip(100, 10000, 1, 10000, 1)["back"], 2)

    def test_plan(self):
        p = house.plan(200)
        self.assertEqual((p["each"], p["day_stop"], p["pause_at"], p["full_losses_until_done"]), (10, 20, 100, 20))
        with self.assertRaises(ValueError):
            house.plan(0)

    def test_every_source_is_there(self):
        with open(os.path.join(HERE, "rules.json"), encoding="utf-8") as f:
            d = json.load(f)
        for part in ("tax", "facts"):
            self.assertTrue(all(x.get("src") in d["sources"] for x in d[part]))
        for x in d["scams"]:
            self.assertIn(x.get("src", "ftc"), d["sources"])
        for s in d["sources"].values():
            self.assertTrue(s["url"].startswith("https://") and s["read"] and s["date"])

    def test_the_page_says_what_the_sums_say(self):
        with open(os.path.join(house.ROOT, "docs", "memelab", "RULES.md"), encoding="utf-8") as f:
            page = f.read()
        c = house.cost_table()
        rows = [(p["left"], p["breakeven"]) for p in c["pools"]] + [(c["pools"][1]["left_new_coin"], c["pools"][1]["breakeven_new_coin"])] + [(x["left"], 100 / x["left"][0] - 1) for x in c["listed"][1:]]
        for left, up in rows:
            self.assertIn("| " + " | ".join("$%.2f" % v for v in left) + " | %.1f%% |" % (100 * up), page)

    def test_shared_file_is_fresh(self):
        with open(house.OUT, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(d["costs"], json.loads(json.dumps(house.cost_table())), "run python -m memelab.guard.house")
        self.assertIsNone(re.search(r"[\w.]+@\w+\.\w+", json.dumps(d)))


if __name__ == "__main__":
    unittest.main()
