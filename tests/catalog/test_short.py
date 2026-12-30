"""Short orders about the last thing, small sums in words, and first drafts of everyday letters without an AI (core/tools_short.py, core/tools_letters.py). python3 -m unittest tests.catalog.test_short"""
import datetime as dt, unittest
from unittest import mock
from core import brain, store, tools, tools_daily, tools_letters as L, tools_short as S
from tests.catalog.kit import Case, get, say
SKY = {"at": 0, "place": "Smallville", "now": {"t": 50, "code": 0, "wind": 3}, "days": [{"day": dt.date.today().isoformat(), "high": 60, "low": 40, "rain": 0, "code": 0, "up": "2026-12-30T07:26", "down": "2026-12-30T16:54"}]}
task = lambda w: next((t for t in get("task") if w in t["title"].lower()), None)


class Short(Case):
    def setUp(self): super().setUp(); p = mock.patch.object(brain, "claude_ready", lambda *a: "No key here."); p.start(); self.addCleanup(p.stop)
    # ---- "it" is the task he just talked about
    def test_it(self):
        self.ok(say("Add call the plumber")); self.ok(say("Push it to Monday")); d = dt.date.fromisoformat(task("plumber")["due"][:10]); self.assertEqual(0, d.weekday()); self.ok(say("Make it high priority"), "comes first"); self.assertTrue(task("plumber")["high"]); self.ok(say("I'm done with that")); self.assertEqual("done", task("plumber")["status"])
    def test_it_is_never_guessed(self):
        """nothing was talked about: he is asked, and no task changes"""
        was = [(t["id"], t["rev"]) for t in get("task")]
        for q in ("I'm done with that", "Push it to Monday", "Make it urgent"): r = say(q); self.assertFalse(r["ok"], q); self.assertIn("Which task", r["say"])
        self.assertEqual(was, [(t["id"], t["rev"]) for t in get("task")])
    def test_task_in_his_words(self): self.ok(say("Add call Tom at 3 pm")); self.assertIn("T15:00", task("call tom")["due"]); self.ok(say("Email Tom tomorrow")); self.assertTrue(task("email tom")["due"]); self.ok(say("Add a task"), "What is the task"); self.ok(say("what to buy for the party")); self.assertTrue(task("party"), "the words of a task can sound like a question")
    def test_new_order_is_no_time(self): self.ok(say("Remind me when I get home to water the plants"), "When should I remind you to water the plants"); self.ok(say("Remind me every Friday to send invoices"), "every Friday"); self.assertIsNone(task("water the plants"))
    def test_notes(self): self.ok(say("Note to self: ask about the parking")); self.ok(say("What was that note about parking"), "ask about the parking"); self.assertFalse(say("What was that note about giraffes")["ok"]); self.ok(say("Put that in my tasks")); self.assertTrue(task("parking"))
    def test_bought(self): self.ok(say("New shopping list: eggs, bread and butter"), "eggs, bread, butter"); self.ok(say("Got the eggs"), "Still on it: bread, butter"); self.assertFalse(say("I got the flu")["ok"])
    # ---- sums in words
    def test_sums(self):
        for q, w in (("What's 3/4 as a percent?", "75 percent"), ("20 is what percent of 80?", "25 percent"), ("Divide 100 by 8", "12.5."), ("What's my BMI if I weigh 180 pounds and am 6 feet tall?", "24.4")): self.ok(say(q), w)
        self.assertFalse(say("Divide 5 by 0")["ok"]); self.assertEqual(dt.date.today().year - 1990, self.ok(say("How old is someone born in 1990?"))["age"]); d = dt.date.today() + dt.timedelta(17); self.ok(say(f"How many weeks until {d:%B} {d.day}?"), "2 weeks and 3 days")
    def test_moon(self):
        """a night that is known: full on 3 January 2026, new on 18 January 2026"""
        for day, w in ((dt.datetime(2026, 1, 3, 10), "full moon"), (dt.datetime(2026, 1, 18, 20), "new moon")):
            with mock.patch.object(S.time, "time", lambda d=day: d.replace(tzinfo=dt.timezone.utc).timestamp()): self.assertIn(f"Tonight: {w}", S.moon({})["say"])
    def test_sun(self):
        with mock.patch.object(tools_daily, "ask_sky", lambda place: SKY): self.assertIn("which town", say("What time is sunset?")["say"]); self.ok(say("Smallville"), "sets at 4:54 PM"); self.ok(say("When does the sun rise?"), "rises at 7:26 AM"); self.assertEqual("Smallville", store.meta("home_town"))
    # ---- what no sentence here does
    def test_stop_trading(self):
        """it never pretends the bots stopped, and it does not switch my own look at them off"""
        for q in ("Stop trading", "Stop the bots", "Pause trading"): r = say(q); self.assertFalse(r["ok"], q); self.assertIn("never touch the bots", r["say"])
    def test_plain(self):
        for q, w in (("Can you hear me?", "I hear you"), ("Refresh", "Pull this page down"), ("What can EDITH do?", "She sends nothing"), ("What does FRIDAY do?", "never trades"), ("Let me talk to FRIDAY", "ask FRIDAY"), ("Delete my data", "nothing for good"), ("Hmm", "Take your time"), ("Check my grammar", "need an AI")): self.ok(say(q), w)
        with mock.patch.object(brain, "claude_ready", lambda *a: True): self.assertNotEqual("short_word", (tools.match("Check my grammar") or [""])[0], "with an AI the AI does it")
    def test_page_test(self): r = self.ok(say("Check bakery.example")); self.assertEqual("https://bakery.example", r["sources"][0]["url"]); self.assertIn("pagespeed.web.dev/analysis?url=https%3A%2F%2Fbakery.example", r["sources"][1]["url"])
    # ---- letters
    def test_letters(self):
        for q, w in (("Write a thank you note to my grandma for the scarf", ("Dear Grandma", "the scarf")), ("Write a birthday message for my dad", ("Happy birthday, Dad",)), ("Write a resignation letter", ("leaving my position",)), ("Write a cover letter for a job as a baker", ("a job as a baker",)), ("Write an email to my landlord about the broken heater", ("The heater is broken",)), ("What should I say to a client who is late paying?", ("invoice [number]",)), ("Write a text apologizing for being late", ("running late",)), ("Make a quote for Cedar for 900 dollars", ("Hi Cedar", "$900"))):
            n = len(get("draft")); r = self.ok(say(q), *w); d = store.get(r["draft"]); self.assertEqual(n + 1, len(get("draft")), q); self.assertEqual((False, "draft"), (d["sent"], d["status"])); self.assertTrue(r["sources"][0]["url"].startswith(("sms:", "mailto:")), q)
    def test_letters_make_nothing_up(self):
        """what he did not say stays in brackets, and his own name is used when he told it"""
        r = self.ok(say("Write a thank you letter")); self.assertIn("[what they did]", r["text"]); self.assertIn("[your name]", r["text"]); self.assertIn("fill the brackets", r["say"]); self.assertTrue(r["aloud"] and r["detail"].endswith(r["text"]), "the letter itself stands on the screen"); self.ok(say("My name is Alex")); self.assertTrue(say("Write a thank you letter")["text"].endswith("Alex"))
        with mock.patch.object(brain, "claude_ready", lambda *a: True): self.assertNotEqual("letter_make", (tools.match("Write a cover letter") or [""])[0], "with an AI the AI writes it")
    def test_ideas(self): r = self.ok(say("What should I post today?")); self.assertEqual(3, len(set(r["ideas"]))); self.assertTrue(set(r["ideas"]) <= set(L.IDEAS))


if __name__ == "__main__": unittest.main()
