"""What people say to a phone all day (core/tools_handy.py): a day, two towns, his birthday, money he got, lunch with Sam, a proverb, and the search behind a tap when nobody here knows. python3 -m unittest tests.catalog.test_handy"""
import datetime as dt, unittest
from unittest import mock
from core import brain, tools, tools_handy as H, tools_quick as Q
from tests.catalog.kit import Case, get, say


class Handy(Case):
    def alone(self): p = mock.patch.object(brain, "claude_ready", lambda *a: "No key here."); p.start(); self.addCleanup(p.stop)
    def test_a_day_is_one_answer(self):
        """tasks, birthdays and appointments of that day together; an empty day is not called free when no calendar is read"""
        t = dt.date.today() + dt.timedelta(1); self.ok(say("Remind me tomorrow at 9 to call the plumber")); self.ok(say(f"Maya Cole's birthday is {t:%B} {t.day}"))
        for q in ("What do I have tomorrow?", "What does tomorrow look like?", "What's my plan for tomorrow", "Anything tomorrow?"): r = self.ok(say(q), "call the plumber at 9:00 AM", "Maya Cole has a birthday"); self.assertEqual("day_look", r["did"], q)
        with mock.patch.object(H.A, "_seen", lambda: 0), mock.patch.object(H.A, "between", lambda a, b: []): self.ok(say("What do I have on Sunday?"), "No calendar is read here")
    def test_hours_between_towns(self): r = self.ok(say("What's the time difference between New York and London?"), "London is", "ahead of New York"); self.assertIn(r["hours"], (4, 5)); self.assertEqual(-3, self.ok(say("How many hours between Boston and Seattle"))["hours"]); r = say("What is the time difference between New York and Smallville?"); self.assertFalse(r["ok"]); self.assertIn("Smallville", r["say"])
    def test_week_and_leap(self): self.assertEqual(dt.date.today().isocalendar()[1], self.ok(say("What week is it?"))["week"]); self.assertTrue(self.ok(say("Is 2028 a leap year?"), "2032")["leap"]); self.assertFalse(self.ok(say("Is 2100 a leap year?"), "2104")["leap"])
    def test_my_birthday(self): self.assertFalse(say("How many days until my birthday?")["ok"]); d = dt.date.today() + dt.timedelta(10); self.ok(say(f"My birthday is {d:%B} {d.day}"), "in 10 days"); self.assertEqual(10, self.ok(say("When is my birthday?"))["days"]); self.ok(say("My birthday is May 3")); self.assertEqual(1, len([b for b in get("birthday") if b["who"] == "me"]), "told again is one birthday, not two")
    def test_dice(self): r = self.ok(say("Roll two dice")); self.assertEqual(2, len(r["rolled"])); self.assertTrue(all(1 <= x <= 6 for x in r["rolled"])); self.assertIn(self.ok(say("Give me a random number"))["rolled"][0], range(1, 101))
    def test_count(self): self.ok(say("Count to five"), "One, two, three, four, five."); self.assertFalse(say("Count to 5000")["ok"]); self.ok(say("Spell definitely"), "D-E-F-I-N-I-T-E-L-Y")
    def test_push_uses_his_own_numbers(self): self.ok(say("I finished Send Maya the mobile preview")); r = self.ok(say("Encourage me"), "1 thing in the last seven days"); self.assertTrue(r["items"]); self.ok(say("Give me a quote"), "proverb"); self.alone(); self.ok(say("Tell me a story"))
    def test_square_root(self): self.ok(say("What is the square root of 144?"), "12")
    def test_got_paid(self):
        """money without a name: asked from whom, then written down once"""
        n = len(get("payment")); self.ok(say("I got paid 500 dollars"), "From whom"); self.assertEqual(n, len(get("payment"))); self.ok(say("Cedar Bikes")); self.assertEqual(n + 1, len(get("payment")))
    def test_subscription(self): self.ok(say("Add a subscription: Example Films 15.49 a month"), "$15.49"); self.ok(say("What subscriptions do I have?"), "Example Films")
    def test_next_bill(self): self.assertFalse(say("When is my next bill?")["ok"]); self.ok(say("Add a bill: rent 1200 on the first")); self.ok(say("What is my next bill?"), "Rent", "$1,200")
    def test_lunch(self):
        """a meal with somebody and a time is an appointment, without the word appointment"""
        for q in ("Schedule lunch with Sam on Friday at noon", "Lunch with Sam on Friday at noon", "Add lunch with Sam to my calendar on Friday at noon"): r = self.ok(say(q), "Lunch with Sam, Friday", "12:00 PM"); self.assertEqual("appointment", r["did"], q)
        self.assertIn("hour", say("Dinner with Sam on Friday")["say"]); self.assertNotEqual("mission_stop", say("Cancel my lunch").get("did"))
    def test_learn(self): self.ok(say("Learn that I like short answers")); self.assertTrue([m for m in get("memory") if "short answers" in str(m)])
    def test_bring_back(self): self.ok(say("Take a note: the gate code is changing")); self.ok(say("Delete that note")); self.ok(say("Bring it back")); self.assertTrue([n for n in get("note") if "gate code" in str(n) and not n["gone"]])
    def test_plain_answers(self):
        for q, w in (("Who made you?", "Olympus"), ("Are you real?", "a program"), ("Do you love me?", "a program"), ("Sing me a song", "not for singing"), ("What's my IP address?", "cannot see"), ("Should I buy bitcoin?", "yours to decide"), ("Let's play a game", "roll two dice"), ("Send mom my location", "cannot see where you are"), ("FaceTime mom", "Open FaceTime")): self.ok(say(q), w)
    def test_no_ai_plain(self):
        """what an AI does better is only answered plainly while none is ready"""
        self.alone(); self.ok(say("Draw me a picture of a cat"), "need an AI"); self.ok(say("Is this a scam?"), "never asks for a code"); self.ok(say("Translate hello"), "Into which language"); self.assertIn("tl=es", self.ok(say("Spanish"))["sources"][0]["url"])
        with mock.patch.object(brain, "claude_ready", lambda *a: True): self.assertNotEqual("plain_word", (tools.match("Draw me a picture of a cat") or [""])[0]); self.assertNotEqual("plain_word", (tools.match("Is this a scam?") or [""])[0])
    def test_plan_without_a_calendar(self):
        with mock.patch.object(H.A, "_seen", lambda: 0), mock.patch.object(H.A, "between", lambda a, b: []): r = self.ok(say("Make a plan for tomorrow"), "No calendar is read here"); self.assertTrue(r["blocks"])
    def test_lookup(self):
        """nobody here knows: the search waits behind a tap; a question about him or his people gets no such link"""
        self.assertEqual("https://www.google.com/search?q=who+won+the+game+last+night", Q.lookup("who won the game last night?")[0]["url"]); self.assertIn("youtube.com", Q.lookup("How do I tie a tie?")[1]["url"])
        for q in ("How is Maya doing with her son?", "What is my rent?", "Why did you do that?", "Build a bridge", "How do I tell Maya?"): self.assertEqual([], Q.lookup(q), q)


if __name__ == "__main__": unittest.main()
