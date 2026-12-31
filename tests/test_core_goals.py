"""the goal line and the one money move (core/tools_goals.py)"""
import datetime as dt, unittest
from unittest import mock
from tests.catalog import kit
from tests.test_core_ideas import NEVER, wire
from core import store, tools, tools_bills as B, tools_goals as M, tools_ideas as I

T0 = dt.date.today()
class Goals(kit.Case):
    def setUp(self): super().setUp(); wire(self, I.first); store.meta("bills.hunt", {})
    def day(self, n): return mock.patch.object(M, "today", lambda: T0 + dt.timedelta(n))
    def ok(self, s, tool, *has):
        r = kit.say(s); self.assertEqual(r.get("did"), tool, f"{s}: {r['say'][:100]}"); self.assertNotRegex(r["say"] + (r.get("detail") or ""), NEVER, s)
        for h in has: self.assertIn(h.lower(), (r["say"] + (r.get("detail") or "")).lower(), s)
        return r

    def test_the_line(self):
        self.ok("what is my goal", "goal_line", "first paying client", "Nobody has been asked", "No day is set"); store.put("goal", {"title": "my first paying client", "by_day": str(T0 + dt.timedelta(70)), "status": "active"}); store.meta("earn.log", {"asked": 10})
        self.ok("how far am I from my first client", "goal_line", "70 days left", "10 businesses asked", "About 2 emails a week", "not a promise"); self.assertEqual(kit.say("what's my goal")["line"], {"asked": 10, "of": 30, "paid": False})
    def test_a_day_that_is_over(self): store.put("goal", {"title": "first client", "by_day": str(T0 - dt.timedelta(2)), "status": "active"}); self.ok("what is my goal", "goal_line", "its day is over")
    def test_other_goals_stay_his(self): store.put("goal", {"title": "read 12 books", "number": 12, "done": 3, "status": "active"}); self.assertIn("read 12 books", kit.say("what is my goal")["say"])
    def test_when_it_is_reached(self): kit.say("Cedar pays $79 a month"); self.ok("what is my goal", "goal_line", "is on file", "who else needs a site"); self.ok("money move", "move_today", "who else needs a website")

    def test_one_move_all_day(self):
        a = self.ok("what's my money move today", "move_today", "first email", "15 minutes"); self.assertEqual(kit.say("money move")["say"], a["say"]); self.ok("did it", "move_mark", "Counted", "1 day"); self.ok("money move", "move_today", "Done for today"); self.assertEqual(tools.call("move_today", {"morning": True}, "jarvis")["say"], "")
        with self.day(1): self.ok("money move", "move_today", "first email")
    def test_another_one_and_not_today(self): self.ok("money move", "move_today", "first email"); self.ok("another one", "move_mark", "statement"); self.ok("not today", "move_mark", "Fine"); self.ok("I did my money move", "move_mark", "No move is open")
    def test_the_emails_he_counts_finish_it(self): self.ok("money move", "move_today", "first email"); store.meta("earn.log", {"asked": 3}); self.ok("money move", "move_today", "Done for today")
    def test_undone_three_days_makes_it_smaller(self):
        for i in range(3):
            with self.day(i): self.assertIn("first email", kit.say("money move")["say"])
        with self.day(3): self.ok("money move", "move_today", "name of one business", "5 minutes")
        with self.day(4): self.assertIn("first email", kit.say("money move")["say"])

    def test_what_costs_money_comes_first(self):
        store.put("subscription", {"title": "Lumo", "payee": "lumo", "cents": 1799, "currency": "USD", "every": "month", "next": str(T0 + dt.timedelta(2)), "status": "cut"}); self.ok("money move", "move_today", "cancel Lumo yourself", "$17.99")
        store.put("bonus", {"title": "Cedar Bank", "cents": 30000, "need": 100000, "done": 40000, "until": str(T0 + dt.timedelta(5)), "status": "open"}); self.assertEqual(M.moves()[0]["do"], "finish the Cedar Bank bonus")
    def test_money_owed(self): store.put("invoice", {"title": "Invoice 7", "number": "7", "client_name": "Birch Lane", "total": 750, "due": str(T0 - dt.timedelta(6)), "status": "sent", "day": str(T0 - dt.timedelta(20))}); self.ok("money move", "move_today", "Birch Lane", "$750", "6 days late")
    def test_a_buyer_comes_before_an_idea(self): kit.say("what if I make candles"); kit.say("my friend offered to pay me for one"); self.ok("money move", "move_today", "answer the person who wants to pay")
    def test_no_trade_is_a_move(self):
        for s in ("what if I trade gold", "should I bet on Kalshi"): kit.say(s); kit.say("do it anyway")
        self.assertNotRegex(str(M.moves()).lower(), r"trade|gold|kalshi|account|bot\b")
    def test_what_is_not_mine(self):
        for s in ("done", "another one", "not today", "my goal is to read 12 books", "how do I get my first client", "move my dentist to friday", "how is my reading goal going"): self.assertIsNone(M.mine(s), s)


if __name__ == "__main__": unittest.main()
