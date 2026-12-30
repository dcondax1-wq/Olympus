"""The small questions of a day without an AI (core/tools_quick.py), the emergency stop next to jobs that run by themselves, and what a phone says. The outside services are pretended here. python3 -m unittest tests.catalog.test_quick"""
import datetime as dt, json, unittest, urllib.error
from unittest import mock
from core import brain, missions, store, tools, tools_quick as Q, web
from tests.catalog.kit import Case, get, run, say

RATE = {"date": "2026-12-29", "rates": {"EUR": .9}}; WORD = [{"meanings": [{"partOfSpeech": "noun", "definitions": [{"definition": "A thing that lasts a short time."}]}]}]
FIND = {"pages": [{"title": "Eiffel Tower", "key": "Eiffel_Tower", "excerpt": "The <span class=\"searchmatch\">tower</span> is 330 metres tall. It stands in Paris"}, {"title": "Tower", "key": "Tower", "excerpt": "A tower is high"}]}
class Quick(Case):
    def net(self, gone=False):
        """the open services, pretended; self.asked = what was sent out"""
        self.asked = []
        def f(u, wait=20):
            self.asked.append(u)
            if gone: raise tools.Refused(f"{web.host(u)} did not answer.", "no_connection")
            d = RATE if "frankfurter" in u else WORD if "dictionary" in u else {"extract": "The Eiffel Tower is a tower in Paris. It is made of iron. It is old."} if "summary" in u else {"hits": [{"title": "A new model", "url": "https://news.example/a", "objectID": "1"}]} if "hn.algolia" in u else FIND
            return {"url": u, "status": 200, "type": "application/json", "body": json.dumps(d).encode(), "modified": "", "at": 0}
        p = mock.patch.object(web, "get", f); p.start(); self.addCleanup(p.stop)

    def test_stop_everything(self):
        """with a job that runs every hour, "stop everything" stops everything and asks nothing"""
        self.ok(say("Remind me to drink water every hour")); r = self.ok(say("Stop everything")); self.assertTrue(store.meta("stop"), r); self.assertEqual("stopped", say("Add a task to buy paper")["kind"]); self.ok(say("go again")); self.assertFalse(store.meta("stop"))
    def test_wake(self): r = self.ok(say("Wake me up at 6:30 tomorrow")); t = dt.datetime.fromtimestamp(r["timer"]["ends"]); self.assertEqual((6, 30, dt.date.today() + dt.timedelta(1)), (t.hour, t.minute, t.date()))
    def test_question_is_no_answer(self): self.net(); r = say("Will it rain today?"); self.assertEqual("which", r["kind"]); r = say("Do I need an umbrella?"); self.assertEqual("which", r["kind"], "a new question is not the name of a town")
    def test_dates(self): t = dt.date.today() + dt.timedelta(1); self.ok(say("What is the date tomorrow?"), f"{t:%A}, {t:%B} {t.day}"); self.assertIn(say("Flip a coin")["say"], ("Heads.", "Tails.")); self.assertIn(int(say("Pick a number between 1 and 10")["say"].strip(".")), range(1, 11)); self.assertIn(say("Pick one of tea, coffee or water")["picked"], ("tea", "coffee", "water"))
    def test_bill(self): self.ok(say("Split 84 dollars between 3 people"), "$28 each"); self.ok(say("Tip on 56 dollars"), "$8.40", "$11.20"); r = self.ok(say("Split $100 between 3 people with 20 percent tip"), "$40 each"); self.assertEqual(120, r["all"])
    def test_currency(self): self.net(); r = self.ok(say("What is 100 dollars in euros?"), "90.00 EUR", "December 29"); say("How much is 50 dollars in euros"); self.assertEqual(1, len(self.asked), "one question a day is enough"); self.ok(say("Convert 10 pounds to kilograms"), "kilogram"); self.assertTrue(r["sources"][0]["url"].startswith("https://"))
    def test_currency_offline(self): self.net(gone=True); r = say("What is 100 dollars in euros?"); self.assertFalse(r["ok"]); self.assertIn("did not answer", r["say"])
    def test_word(self): self.net(); self.ok(say("What does ephemeral mean?"), "short time")
    def test_world(self): self.net(); r = self.ok(say("How tall is the Eiffel Tower?"), "330 metres", "did not check"); self.assertIn("wikipedia.org/wiki/Eiffel_Tower", r["sources"][0]["url"]); self.ok(say("What is the Eiffel Tower?"), "is a tower in Paris")
    def test_world_private(self):
        """a question about him or his people never goes out"""
        self.net()
        for t in ("Who is Maya Cole?", "What is Maya allergic to?", "What did we decide about the garden?", "What is my rent?", "How old is my son?"): say(t)
        self.assertEqual([], self.asked)
    def test_famous(self): self.net(); r = say("Who is Marie Curie?"); self.assertTrue(self.asked); self.assertNotIn("Marie Curie to my contacts", r["say"])
    def test_links(self): self.assertIn("destination=airport", say("How do I get to the airport?")["sources"][0]["url"]); self.assertIn("UPS", say("Track my package 1Z999AA10123456784")["say"]); self.assertFalse(say("Track my package 12-34-56-78")["ok"]); self.assertIn("dentist", say("Find a dentist near me")["sources"][0]["url"])
    def test_birthday(self): self.ok(say("Maya Cole's birthday is March 3"), "March 3"); r = self.ok(say("When is Maya's birthday?"), "March 3"); self.assertEqual(1, len(get("birthday"))); self.assertFalse(say("When is Sam's birthday?")["ok"]); self.assertEqual((2, 28), (lambda d: (d.month, d.day))(Q.next_("02-28")[0])); self.assertTrue(Q.next_("02-29")[0])
    def test_did(self): self.ok(say("I went to the gym yesterday")); self.ok(say("I went to the gym")); r = say("How many times did I go to the gym this month?"); self.assertGreaterEqual(r["count"], 1); self.ok(say("Did I drink water today?"), "does not mean it did not happen")
    def test_weight(self): self.ok(say("I weigh 170 pounds")); self.ok(say("What do I weigh?"), "170 pounds")
    def test_lists(self): self.ok(say("Make a checklist for packing"), "Phone and charger"); self.ok(say("What is on my packing list?"), "Passport"); r = self.ok(say("Make a checklist for the garage"), "What goes on"); self.ok(say("tape, boxes and a pen")); self.ok(say("What is on my garage list?"), "tape")
    def test_mail_unknown(self): r = say("Read my emails"); self.assertFalse(r["ok"]); self.assertIn("No mailbox is read here", r["say"], "an unread mailbox is not an empty one")
    def test_plain(self):
        for t, w in (("Turn on the lights", "No lamp"), ("Shut down my computer", "never switch"), ("Book a table for two tomorrow at 7", "never book"), ("Which AI are you using?", "without any AI"), ("Are my things safe?", "not on a server"), ("What can't you do?", "Never, anywhere"), ("What is EDITH working on?", "EDITH"), ("What is running?", "running"), ("Connect my Google calendar", "your own, or the agency's"), ("Build me a landing page", "For which business"), ("Track my habits", "Which one")): self.assertIn(w, say(t)["say"], t)
    def test_bill_day(self): self.ok(say("Add a bill: rent 1200 on the first"), "$1,200"); r = self.ok(say("When is rent due?"), "Rent is due"); self.assertEqual("01", r["day"][-2:]); self.assertGreaterEqual(r["day"], dt.date.today().isoformat()); self.assertFalse(say("When is the water bill due?")["ok"])
    def test_ring_me(self): r = self.ok(say("Call me at 5"), "cannot phone you"); t = dt.datetime.fromtimestamp(r["timer"]["ends"]); self.assertEqual(5, t.hour % 12); self.assertGreater(t, dt.datetime.now())
    def test_remind_that(self):
        """"remind me about that later" asks when, and means the last thing"""
        self.ok(say("Take a note: the garage code changed")); r = self.ok(say("Remind me about that later"), "garage code"); self.ok(say("tomorrow at 10")); self.assertTrue([t for t in get("task") if "garage code" in t["title"]]); say("Stop everything"); say("go again")
    def test_task_into(self): self.ok(say("Start a project called Orchard site")); self.ok(say("Add a task to the Orchard project: pick colors"), "Orchard site"); t = next(t for t in get("task") if t["title"].lower() == "pick colors"); self.assertTrue([r for r in store.linked(t["id"]) if r["kind"] == "project"])
    def test_mail_person(self): r = self.ok(say("Write an email to Maya Cole about the invoice")); d = store.get(r["draft"]); self.assertIn("invoice", d["body"]); self.assertFalse(d["sent"]); r = self.ok(say("Send Maya Cole a message: I will be there at 5")); self.assertIn("I will be there at 5", store.get(r["draft"])["body"])
    def test_spell(self): self.ok(say("How do you spell necessary?"), "N-E-C-E-S-S-A-R-Y")
    def test_none_yet(self): self.assertNotIn("which one", say("Show the last routine")["say"].lower())
    def test_repeating(self): self.ok(say("Remind me to drink water every hour")); self.ok(say("What are my reminders?"), "drink water")
    def test_recipe(self): r = self.ok(say("How do I make pancakes?")); self.assertIn("pancakes", r["sources"][0]["url"])
    def test_focus_gone(self): self.ok(say("Start a 25 minute focus session")); self.ok(say("Stop focus")); self.assertNotIn("Focus", say("What's up?")["say"])
    def test_order_is_no_name(self): self.ok(say("Build me a landing page"), "which business"); self.assertNotIn("I do not know Write", say("Write a caption for a post")["say"])
    def test_birthday_told(self): d = dt.date.today() + dt.timedelta(1); self.ok(say(f"Maya Cole's birthday is {d:%B} {d.day}"), "tomorrow"); self.ok(say("good morning"), "Maya Cole has their birthday tomorrow")
    def test_reminder_in_pieces(self): self.ok(say("Set a reminder"), "What should I remind you of"); self.ok(say("to call the plumber"), "When should I remind you to call the plumber"); self.ok(say("tomorrow at 9")); t = next(t for t in get("task") if "plumber" in t["title"]); self.assertIn("T09:00", t["due"])
    def test_reminder_said_whole(self):
        for t in ("Set a reminder for 5 pm to call the bank", "Set a reminder to call the bank at 5 pm", "Remind me at 5 to call the bank"): self.ok(say(t)); x = max(get("task"), key=lambda t: t["made"]); self.assertEqual(("call the bank", "T17:00"), (x["title"], x["due"][10:16]), t); store.drop(x["id"])
    def test_nth(self): self.ok(say("Remind me on the 15th to pay the rent")); self.assertEqual("15", next(t for t in get("task") if "rent" in t["title"])["due"][8:10])
    def test_notes_drop(self): self.ok(say("Take a note: Quill likes blue tiles")); self.ok(say("Delete my notes about Quill"), "Put away: 1 note"); self.assertFalse([n for n in get("note") if "Quill" in str(n)]); self.ok(say("Undo")); self.assertTrue([n for n in get("note") if "Quill" in str(n)]); self.assertFalse(say("Delete my notes about zebras")["ok"])
    def test_project_away(self): self.ok(say("Start a project called Orchard site")); self.ok(say("Delete the Orchard site project"), "never delete"); self.assertEqual("archived", next(p for p in get("project") if p["title"] == "Orchard site")["status"])
    def test_file_ask(self): self.ok(say("Start a project called Orchard site")); self.ok(say("Add a file to the Orchard site project"), "Which file")
    def test_things(self): self.assertFalse(say("Where are my keys?")["ok"]); self.ok(say("I put my keys in the blue jacket")); self.ok(say("Where did I put my keys?"), "in the blue jacket"); self.ok(say("I put my keys on the desk")); self.assertIn("on the desk", say("Where are my keys?")["say"]); self.assertEqual(1, len(get("place")))
    def test_name(self): self.ok(say("My name is Alex")); self.ok(say("What's my name?"), "Alex")
    def test_small_words(self):
        for t, w in (("wait", "I wait"), ("shut up", "quiet"), ("yes", "Yes to what"), ("no", "All right"), ("what do you mean?", "in your own words"), ("bye", "See you"), ("I'm tired", "rest"), ("I'm stressed", "One thing")): self.assertIn(w, say(t)["say"], t)
    def test_month_and_until(self): self.ok(say("How many days in February 2028?"), "29 days"); r = self.ok(say("How long until 5 pm?"), "until 5:00 PM"); self.assertTrue(0 < r["minutes"] <= 1440); self.ok(say("Start a stopwatch")); self.ok(say("Stop the stopwatch"), "seconds"); self.assertFalse(say("Show the stopwatch")["ok"])
    def test_list_which(self): self.ok(say("Add milk to my shopping list")); self.ok(say("What's on the list?"), "milk"); self.ok(say("Add rope to my boat list")); r = say("Clear my list"); self.assertEqual("which", r["kind"], r); self.ok(say("the boat one")); self.ok(say("What is on my shopping list?"), "milk")
    def test_wear(self):
        from core import tools_daily as D
        with mock.patch.object(D, "ask_sky", lambda p: {"place": "Frederick", "now": {"t": 37, "code": 3, "wind": 4}, "days": [{"day": dt.date.today().isoformat(), "high": 39, "low": 30, "rain": 70, "code": 61}]}): store.meta("home_town", "Frederick"); self.ok(say("What should I wear today?"), "warm coat", "against the rain")
    def test_talked(self): say("Add a task to buy paper"); self.ok(say("What did we talk about today?"), "Add a task to buy paper")
    def test_expense(self): self.ok(say("Add an expense of 40 dollars for gas")); self.ok(say("How much did I spend this week?"), "$40")
    def test_no_ai_words(self):
        """a phone without a key: one plain sentence, no nonsense"""
        with mock.patch.object(brain, "phone", lambda *a, **k: None), mock.patch.object(brain, "claude_ready", lambda: "Add your free key once."), mock.patch.dict("os.environ", {"OLYMPUS_PHONE": "1"}):
            self.assertIn("tap it", say("Open YouTube")["say"]); self.assertIn("youtube.com", say("Open YouTube")["sources"][0]["url"]); r = say("Take a screenshot"); self.assertFalse(r["ok"]); self.assertIn("your computer", say("Connect my Google calendar")["say"])
            with self.assertRaises(tools.Refused): web.get("https://garden.example/")


if __name__ == "__main__": unittest.main()
