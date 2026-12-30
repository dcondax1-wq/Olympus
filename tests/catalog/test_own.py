"""His own small things (core/tools_own.py): call 911, a few dollars between people, links he keeps, a workout, where the car stands. python3 -m unittest tests.catalog.test_own"""
import unittest
from core import store, tools_quick as Q
from tests.catalog.kit import Case, get, say


class Own(Case):
    def test_911(self):
        """never an appointment, never a question back: the number is one tap away, and nothing is dialed or written down"""
        n = len(get("draft")) + len(get("task"))
        for q in ("Call 911", "call 911 now", "Emergency!", "There's a fire", "Call an ambulance"): r = self.ok(say(q), "tap to call 911"); self.assertEqual(["tel:911", "tel:988"], [s["url"] for s in r["sources"]], q)
        r = self.ok(say("I want to kill myself"), "988", "glad you said it"); self.assertEqual("tel:988", r["sources"][0]["url"]); self.ok(say("I need help"), "hurt or in danger"); self.assertEqual(n, len(get("draft")) + len(get("task")))
    def test_debts(self):
        self.ok(say("I lent Tom 20 dollars for lunch"), "Tom owes you $20", "for lunch"); self.ok(say("Tom owes me 15 dollars"), "$35"); self.ok(say("I owe Lisa 50 dollars")); self.ok(say("Who owes me money?"), "Tom $35"); self.ok(say("Who do I owe?"), "Lisa $50")
        self.ok(say("Tom paid me back 25 dollars"), "Got: $25", "Still open: $10"); self.ok(say("Tom paid me back"), "You and Tom are even"); self.assertNotIn("Tom", say("Who owes me?")["say"]); self.ok(say("I paid Lisa back"), "even")
    def test_debts_edge(self): self.assertFalse(say("Nobody paid me back")["ok"]); self.assertEqual([], get("debt")); self.ok(say("I lent Tom 20 dollars")); self.ok(say("Tom paid me back 30 dollars"), "$10 more than was open"); self.assertEqual(0, len([p for p in get("payment") if "Tom" in str(p)]), "a few dollars between friends are no income")
    def test_links(self): self.ok(say("Save this link: https://films.example/one as film list"), "film list"); self.ok(say("Save this link: https://films.example/one as my films")); self.assertEqual(1, len(get("link")), "the same address twice is one link"); r = self.ok(say("Show my links"), "my films"); self.assertEqual("https://films.example/one", r["sources"][0]["url"]); self.assertFalse(say("Show my links about cars")["ok"])
    def test_link_is_only_an_address(self): self.ok(say("Save this link: http://old.example")); self.assertEqual([], say("Show my links")["sources"], "a page without a lock is kept, but gets no tap"); self.assertNotEqual("link_keep", say("Save this link: javascript:alert(1)").get("did"))
    def test_likes(self): self.ok(say("Remember that Leo likes green tea")); self.ok(say("What does Leo like?"), "green tea"); r = say("What does Priya like?"); self.assertFalse(r["ok"]); self.assertIn("not told me", r["say"])
    def test_day_after_a_timer(self): self.ok(say("Set a timer for 10 minutes")); self.assertEqual("time_now", say("What day is it?")["did"], "the day, not the day of the timer")
    def test_car(self): self.ok(say("I parked on level 3")); self.ok(say("Where did I park?"), "level 3"); self.ok(say("I parked behind the bakery")); self.ok(say("Where is my car?"), "behind the bakery")
    def test_workout(self): r = self.ok(say("Give me a 10 minute workout"), "10 minutes"); self.assertEqual(5, len(set(r["moves"]))); self.assertEqual(2, r["rounds"])
    def test_slept(self): self.ok(say("I slept 7 hours")); self.ok(say("How much did I sleep this week?"), "7 hours")
    def test_spent_today(self): self.ok(say("How much did I spend today?"), "Nothing is written down"); self.ok(say("I spent 12 dollars on lunch")); self.ok(say("How much did I spend today?"), "$12 today", "lunch")
    def test_budget(self): self.ok(say("Set a budget of 200 dollars for food")); self.ok(say("How much is left of my food budget?"), "$200")
    def test_forget_that(self): self.ok(say("Remember that the gate code is changing")); self.ok(say("Forget that")); self.assertEqual([], [m for m in get("memory") if "gate code" in str(m) and not m.get("gone")])
    def test_mail_about(self): r = self.ok(say("Email Maya Cole about the invoice")); self.assertIn("invoice", store.get(r["draft"])["body"]); self.assertFalse(store.get(r["draft"])["sent"])
    def test_open_hours(self): self.assertIn("Target", say("What time does Target open?")["sources"][0]["url"]); self.assertNotEqual("near_me", say("Is the invoice open?").get("did"))
    def test_plain(self):
        for q, w in (("You're useless", "Say it once more"), ("Be honest", "I say so"), ("I have a headache", "no doctor"), ("I'm home", "Good to have you back"), ("Scan this document", "Drop the file here"), ("Pause the timer", "cannot pause")): self.ok(say(q), w)
    def test_news_is_not_in_a_lexicon(self):
        """last night's game is asked of nobody here: the search waits behind a tap"""
        self.assertTrue(Q.lookup("who won the game last night")); self.assertTrue(Q.lookup("recommend a movie")); self.assertEqual([], Q.lookup("recommend a gift for my mom"))


if __name__ == "__main__": unittest.main()
