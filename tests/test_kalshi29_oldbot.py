"""The old Kalshi bot's rules (research/kalshi29-oldbot): fee, first look, both sides, no peeking, money. python -X utf8 -m tests.test_kalshi29_oldbot"""
import importlib.util, os, unittest
spec = importlib.util.spec_from_file_location("oldbot_exam", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "research", "kalshi29-oldbot", "exam.py"))
X = importlib.util.module_from_spec(spec); spec.loader.exec_module(X)
mk = lambda t, r, **q: {"t": t, "r": r, "q": {k.replace("m", "-"): v for k, v in q.items()}}


class T(unittest.TestCase):
    def test_fee_matches_the_old_bots_bill(self):            # its last bet: 6 at 98c lost $5.89 with the fee
        self.assertEqual(X.fee(.98), .01); self.assertAlmostEqual(6 * .98 + X.fee(.98), 5.89)
        self.assertEqual(X.fee(.5), .11)

    def test_first_look_wins_and_later_prices_do_not_matter(self):
        m = mk("A", "yes", m9=[.95, .96, 5], m8=[.96, .97, 5], m7=[.5, .51, 5])
        b, s, p, k, nxt = X.pick([m], .97, .98)
        self.assertEqual((s, p, k, nxt), ("yes", .97, -8, .51))

    def test_no_side_pays_one_minus_the_bid(self):
        b, s, p, k, nxt = X.pick([mk("A", "no", m9=[.03, .05, 1])], .97, .98)
        self.assertEqual((s, p, k, nxt), ("no", .97, -9, None))

    def test_no_offer_is_no_bet(self):
        self.assertIsNone(X.pick([mk("A", "yes", m9=[.97, 1.0, 0], m8=[0, .01, 0], m7=[None, None, 0])], .97, .98))

    def test_two_offers_the_higher_middle_then_volume(self):
        a, b = mk("A", "yes", m9=[.90, .97, 99]), mk("B", "yes", m9=[.96, .97, 1])
        self.assertEqual(X.pick([a, b], .97, .98)[0]["t"], "B")
        c = mk("C", "yes", m9=[.96, .97, 50]); self.assertEqual(X.pick([b, c], .97, .98)[0]["t"], "C")

    def test_money(self):
        m = mk("A", "yes"); self.assertAlmostEqual(X.bet(0, m, "yes", .97)["pnl"], 6 - 5.82 - X.fee(.97)); self.assertAlmostEqual(X.bet(0, m, "no", .97)["pnl"], -5.82 - X.fee(.97))

    def test_summary(self):
        t = X.MID + 3600; bs = [X.bet(t + i * 86400, mk("A", "yes"), "yes", .97) for i in (-9, -8, 1, 2)] + [X.bet(t, mk("A", "no"), "yes", .97)]
        s = X.summary(bs); self.assertEqual((s["n"], s["won"], s["days"]), (5, 4, 5)); self.assertGreater(s["halves"][0], 0); self.assertLess(s["halves"][1], 0); self.assertLess(s["lo95"], 0); self.assertAlmostEqual(s["drop"], 5.84)


if __name__ == "__main__": unittest.main()
