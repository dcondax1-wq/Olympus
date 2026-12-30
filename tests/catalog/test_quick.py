"""The small questions of a day without an AI (core/tools_quick.py), the emergency stop next to jobs that run by themselves, and what a phone says. The outside services are pretended here. python3 -m unittest tests.catalog.test_quick"""
import datetime as dt, json, unittest, urllib.error
from unittest import mock
from core import brain, missions, store, tools, tools_quick as Q, tools_world, web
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
    def test_currency(self): self.net(); r = self.ok(say("What is 100 dollars in euros?"), "€90.00", "Dec 29"); say("How much is 50 dollars in euros"); self.assertEqual(1, len(self.asked), "one question a day is enough"); self.ok(say("Convert 10 pounds to kilograms"), "kilogram"); self.assertTrue(r["sources"][0]["url"].startswith("https://"))
    def test_currency_offline(self): self.net(gone=True); r = say("What is 100 dollars in euros?"); self.assertFalse(r["ok"]); self.assertIn("did not answer", r["say"])
    def test_word(self): self.net(); self.ok(say("What does ephemeral mean?"), "short time")
    def test_world_private(self):
        """a question about him or his people never goes out"""
        out = []; p = mock.patch.object(tools_world, "get", lambda u: out.append(u) or {}); p.start(); self.addCleanup(p.stop); self.net()
        for t in ("Who is Maya Cole?", "What is Maya allergic to?", "What did we decide about the garden?", "What is my rent?", "How old is my son?"): say(t)
        self.assertEqual([], self.asked + out)
    def test_famous(self):
        """a well known name nobody has on file is a question about the world, not a missing contact"""
        r = say("Who is Marie Curie?"); self.assertNotIn("Marie Curie to my contacts", r["say"]); self.assertIsNone(r.get("did"))
    def test_links(self): self.assertIn("destination=airport", say("How do I get to the airport?")["sources"][0]["url"]); self.assertIn("UPS", say("Track my package 1Z999AA10123456784")["say"]); self.assertFalse(say("Track my package 12-34-56-78")["ok"]); self.assertIn("dentist", say("Find a dentist near me")["sources"][0]["url"])
    def test_birthday(self): self.ok(say("Maya Cole's birthday is March 3"), "March 3"); r = self.ok(say("When is Maya's birthday?"), "March 3"); self.assertEqual(1, len(get("birthday"))); self.assertFalse(say("When is Sam's birthday?")["ok"]); self.assertEqual((2, 28), (lambda d: (d.month, d.day))(Q.next_("02-28")[0])); self.assertTrue(Q.next_("02-29")[0])
    def test_did(self): self.ok(say("I went to the gym yesterday")); self.ok(say("I went to the gym")); r = say("How many times did I go to the gym this month?"); self.assertGreaterEqual(r["count"], 1); self.ok(say("Did I drink water today?"), "does not mean it did not happen")
    def test_weight(self): self.ok(say("I weigh 170 pounds")); self.ok(say("What do I weigh?"), "170 pounds")
    def test_lists(self): self.ok(say("Make a checklist for packing"), "Phone and charger"); self.ok(say("What is on my packing list?"), "Passport"); r = self.ok(say("Make a checklist for the garage"), "What goes on"); self.ok(say("tape, boxes and a pen")); self.ok(say("What is on my garage list?"), "tape")
    def test_mail_unknown(self): r = say("Read my emails"); self.assertFalse(r["ok"]); self.assertIn("No mailbox is read here", r["say"], "an unread mailbox is not an empty one")
    def test_plain(self):
        for t, w in (("Turn on the lights", "No lamp"), ("Shut down my computer", "never switch"), ("Book a table for two tomorrow at 7", "never book"), ("Which AI are you using?", "without any AI"), ("Are my things safe?", "not on a server"), ("What can't you do?", "Never, anywhere"), ("What is EDITH working on?", "EDITH"), ("What is running?", "running"), ("Connect my Google calendar", "your own, or the agency's"), ("Build me a landing page", "For which business"), ("Track my habits", "Which one")): self.assertIn(w, say(t)["say"], t)
    def alone(self): p = mock.patch.object(brain, "claude_ready", lambda *a: "No key here."); p.start(); self.addCleanup(p.stop)
    # ---- a tap, never a send (what a phone can do without an AI)
    def test_text_tap(self):
        """words for somebody without a number on file: his own Messages opens with them in it, and nothing is kept as sent"""
        r = self.ok(say("Text my brother that I'm running late"), "You pick who and press send", "I'm running late"); self.assertEqual("sms:&body=I%27m%20running%20late", r["sources"][0]["url"]); self.assertEqual([], [d for d in get("draft") if "running late" in str(d.get("body"))])
        self.assertTrue(say("WhatsApp dad I'm here")["sources"][0]["url"].startswith("https://wa.me/?text=I%27m%20here")); self.assertTrue(say("Email my landlord: the heating is off again")["sources"][0]["url"].startswith("mailto:?body="))
    def test_text_tap_known(self):
        """somebody on file gets a draft, with their own number behind the tap; two of the same name are asked about"""
        self.ok(say("Add Sam Reed to my contacts, 212-555-0108")); r = self.ok(say("Text Sam Reed that I'm running late")); self.assertRegex(r["sources"][0]["url"], r"^sms:\+1\d{10}&body=I%27m%20running%20late"); self.assertFalse(store.get(r["draft"])["sent"]); self.assertEqual("which", say("Message Maya: on my way")["kind"])
    def test_text_is_no_order(self):
        """words that only begin like a text go nowhere"""
        for t in ("Text me when the garden report is done", "Message a client", "Email the invoice"): self.assertNotEqual("text_tap", say(t).get("did"), t)
    def test_call_tap(self): self.ok(say("Add Sam Reed to my contacts, 212-555-0108")); r = self.ok(say("Call Sam Reed")); self.assertRegex(r["sources"][0]["url"], r"^tel:\+?\d{10,11}$")
    def test_translate(self):
        self.alone(); r = self.ok(say("Translate good morning to Spanish"), "in Spanish"); self.assertIn("tl=es&text=good%20morning", r["sources"][0]["url"]); self.assertIn("tl=fr", say("How do you say thank you in French?")["sources"][0]["url"])
        with mock.patch.object(brain, "claude_ready", lambda *a: True): self.assertNotEqual("translate_tap", (tools.match("Translate good morning to Spanish") or [""])[0], "with an AI the AI translates")
    def test_post(self): self.alone(); r = self.ok(say("Write a post for Instagram about a new website"), "without an AI", "New website, live today"); d = store.get(r["draft"]); self.assertEqual(("instagram", "draft", False), (d["platform"], d["status"], d["sent"])); self.assertIn("[the business]", d["text"], "nothing is made up")
    def test_phone_only(self):
        """what only the phone can do comes with its taps there, and stays an order for the program on a Mac"""
        with mock.patch.object(brain, "phone", lambda: True), mock.patch.dict("os.environ", OLYMPUS_PHONE="1"):
            for t, w in (("Turn on wifi", "Wi-Fi sign"), ("Turn up the volume", "side of the phone"), ("Open settings", "cog"), ("Turn on the flashlight", "tap the flashlight"), ("Turn on do not disturb", "Do Not Disturb")): self.ok(say(t), w)
            self.assertIn("music.apple.com", say("Play some music")["sources"][0]["url"]); self.assertEqual("https://open.spotify.com/search/Blue%20Lake", say("Play Blue Lake")["sources"][1]["url"]); self.ok(say("Find me a new client"), "a phone cannot")
        self.assertNotEqual("phone_taps", say("Open settings").get("did"))
    def test_words_come_after(self):
        """"text mom" asks what it should say and takes the next sentence for it"""
        self.assertIn("What should it say to mom", say("Text mom")["say"]); r = self.ok(say("I am on my way")); self.assertEqual("sms:&body=I%20am%20on%20my%20way", r["sources"][0]["url"]); self.alone(); self.assertIn("What should be in German", say("Translate this to German")["say"])
    def test_coin(self):
        """the price is read, never guessed; no answer = no number; nothing about buying"""
        with mock.patch.object(Q, "fetch", lambda u, wait=12: {"data": {"amount": "48000" if "date" in u else "50400"}}): r = self.ok(say("How is bitcoin doing?"), "$50,400", "up 5.0 percent"); self.assertEqual("coin_price", r["did"])
        self.net(gone=True); r = say("How much is bitcoin?"); self.assertFalse(r["ok"]); self.assertNotIn("$", r["say"]); self.assertIn("Tesla+stock+price", say("What is the price of Tesla stock?")["sources"][0]["url"]); self.assertNotEqual("stock_link", say("What is in stock?").get("did"))
    def test_no_project(self): self.assertNotIn("project", say("How is bitcoin doing?")["say"].lower()); self.ok(say("How is the garden project going?"), "Garden site")
    def test_waiting(self): self.assertEqual("attention", say("What is waiting for me?")["did"])
    def test_market(self):
        D = dt.date; N = Q.nyse
        for d, w in ((D(2026, 12, 30), 16), (D(2026, 11, 27), 13), (D(2026, 12, 24), 13), (D(2025, 7, 3), 13), (D(2026, 10, 12), 16), (D(2027, 12, 31), 16)): self.assertEqual((True, w), N(d)[:2], d)
        for d, w in ((D(2026, 4, 3), "Good Friday"), (D(2027, 1, 1), "New Year's Day"), (D(2026, 7, 3), "Independence Day"), (D(2027, 7, 5), "Independence Day"), (D(2027, 12, 24), "Christmas Day"), (D(2026, 11, 26), "Thanksgiving"), (D(2027, 1, 2), "a weekend")): self.assertEqual((False, 0, w), N(d), d)
        r = self.ok(say("Is the stock market open tomorrow?"), "New York time"); self.assertEqual(N(dt.datetime.now(__import__("zoneinfo").ZoneInfo("America/New_York")).date() + dt.timedelta(1))[0], r["open"]); r = self.ok(say("Is the stock market open on January 1?"), "New Year's Day", "It opens again"); self.assertFalse(r["open"]); self.ok(say("When does the market close?"))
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
