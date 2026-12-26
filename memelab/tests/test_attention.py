"""m-attention: the timing, the counting and the honesty of the attention tests, on made-up bars. No network."""
import json
import os
import unittest

import numpy as np

from memelab.attention import study as S

D0 = S.day("2024-01-01")


def coin(sym, closes, views=None, dead=False, close_only=False, vol=100.0):
    b, prev = [], closes[0]
    for i, c in enumerate(closes):
        v = vol[i] if hasattr(vol, "__len__") else vol
        b.append(((D0 + i) * S.DAY, prev, max(prev, c), min(prev, c), c, v))
        prev = c
    return S.Coin(sym, b, dead, close_only, views)


def rule():
    R = S.rules()
    R["coins_own_page"], R["coins_joke_page"] = {"AAA": "A"}, {}
    return R


class Timing(unittest.TestCase):
    def test_view_entry_waits_until_the_count_is_public(self):
        v = {D0 + i: 100 for i in range(60)}
        v[D0 + 40] = 1000
        ev = S.events({"AAA": coin("AAA", [1.0] * 60, v)}, rule())
        self.assertEqual(ev["views"], [("AAA", D0 + 40, D0 + 42)])
        self.assertEqual(ev["quiet"], ev["views"])

    def test_volume_enters_next_open_and_listing_after_first_day(self):
        vol = [100.0] * 60
        vol[40] = 900.0
        ev = S.events({"BBB": coin("BBB", [1.0] * 60, vol=vol)}, rule())
        self.assertEqual(ev["volume"], [("BBB", D0 + 40, D0 + 41)])
        self.assertEqual(ev["listing"], [("BBB", D0, D0 + 1)])

    def test_a_jump_never_looks_ahead(self):
        rng = np.random.default_rng(1)
        s = {i: float(x) for i, x in enumerate(rng.lognormal(5, 1, 300))}
        full = S.jumps(s, 3, 28, 21, 7, 50)
        self.assertTrue(full)
        for cut in (100, 200):
            self.assertEqual([d for d in full if d < cut], S.jumps({k: v for k, v in s.items() if k < cut}, 3, 28, 21, 7, 50))

    def test_one_price_a_day_opens_at_the_last_close(self):
        c = coin("X", [1.0, 2.0, 4.0], close_only=True)
        self.assertEqual(c.open_at(D0 + 2, 0), 2.0)
        self.assertIsNone(c.open_at(D0, 0))


class Money(unittest.TestCase):
    def test_costs_are_in_and_dead_is_zero(self):
        flat = coin("X", [1.0] * 10)
        self.assertLess(flat.net(D0 + 1, 1), -1.5)
        gone = coin("X", [1.0] * 10, dead=True)
        self.assertEqual(gone.net(D0 + 9, 7), -100)
        self.assertEqual(flat.net(D0 + 9, 7), "open")

    def test_same_week_counts_as_one(self):
        x = np.r_[np.full(50, 10.0), np.full(50, -10.0)]
        two = S.boot(x, [1] * 50 + [2] * 50, 2000, 1)
        self.assertEqual(two, [-10.0, 10.0])
        self.assertLess(S.boot(x, list(range(100)), 2000, 1)[1], 3)
        self.assertEqual(S.week(S.day("2024-01-07")) + 1, S.week(S.day("2024-01-08")))


class LeadLag(unittest.TestCase):
    def made(self, shift):
        """Views follow (shift > 0) or lead (shift < 0) the return by |shift| days."""
        rng = np.random.default_rng(3)
        r = rng.normal(0, .05, 800)
        lv = 6 + np.cumsum(.5 * np.roll(r, shift) + rng.normal(0, .01, 800))
        px = np.cumprod(1 + r)
        return {"AAA": coin("AAA", list(px), {D0 + i: float(np.exp(x)) for i, x in enumerate(lv)})}

    def test_finds_which_side_came_first(self):
        for shift, lag in ((2, -2), (-3, 3)):
            L = S.lead_lag(S.panel(self.made(shift), ["AAA"]), rule(), D0 + 400, 60)
            self.assertEqual([r["lag"] for r in L["rows"] if r["ret"]["out"]], [lag])

    def test_noise_stays_inside_the_band(self):
        rng = np.random.default_rng(5)
        c = coin("AAA", list(np.cumprod(1 + rng.normal(0, .05, 800))), {D0 + i: float(x) for i, x in enumerate(rng.lognormal(6, .5, 800))})
        L = S.lead_lag(S.panel({"AAA": c}, ["AAA"]), rule(), D0 + 400, 100)
        self.assertLessEqual(sum(r[k]["out"] for r in L["rows"] for k in ("ret", "size")), 1)


class Trades(unittest.TestCase):
    def test_a_planted_gain_is_found_and_luck_is_not(self):
        rng = np.random.default_rng(7)
        r = rng.normal(0, .02, 1500)
        days = np.arange(60, 1400, 21)
        good = r.copy()
        good[days + 2] += .15
        for rets, want in ((good, True), (r, False)):
            co = {"AAA": coin("AAA", list(np.cumprod(1 + rets))), "BTC": coin("BTC", [1.0] * 1500)}
            R, bk = rule(), S.Book(co, [1, 3, 7])
            ev = [("AAA", D0 + d, D0 + d + 2) for d in days]
            t, raw = S.trade(ev, 1, "views", bk, R, D0 + 700)
            bar = float(np.percentile(S.luck({("views", 1): raw}, bk, 200, 1), 95))
            self.assertEqual(all(S.marks(t, bar)), want)
            self.assertEqual(t["n"], len(days))


class Answer(unittest.TestCase):
    def test_words_follow_the_numbers(self):
        from memelab.attention.report import answer
        a = {"clean_before": dict(pct=33, base_pct=11, diff_range=[10, 35])}
        self.assertIn("no sign that it comes before", answer(dict(after=True, before=False), a, 0))
        self.assertIn("no order", answer(dict(after=False, before=False), a, 0))
        a["clean_before"]["diff_range"] = [-3, 35]
        self.assertIn("no order", answer(dict(after=True, before=False), a, 0))
        self.assertIn("needs weeks on paper", answer(dict(after=True, before=True), a, 1))


class Written(unittest.TestCase):
    def test_count_of_tests_matches_the_rules(self):
        R = S.rules()
        n = R["tests_counted"]
        self.assertEqual(n["trade"], 5 * len(R["holds_days"]))
        self.assertEqual(n["lead_lag"], 2 * (R["lead_lag"]["lags"][1] - R["lead_lag"]["lags"][0] + 1))
        self.assertEqual(n["total"], n["trade"] + n["lead_lag"] + n["shares"])

    def test_result_file_is_small_and_complete(self):
        p = os.path.join(os.path.dirname(os.path.dirname(S.HERE)), "research", "memelab", "attention.json")
        if not os.path.exists(p):
            self.skipTest("not run yet")
        self.assertLess(os.path.getsize(p), 60000)
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(next(iter(d)), "answer")
        self.assertTrue(d["answer"])
        self.assertTrue(d["written_first"]["unchanged"])
        self.assertEqual(len(d["trades"]), S.rules()["tests_counted"]["trade"])
        for t in d["trades"]:
            if t["n"]:
                self.assertTrue({"n", "weeks", "base", "range", "older", "newer"} <= set(t))
            self.assertEqual(t["passed"], all(t["marks"]))


if __name__ == "__main__":
    unittest.main()
