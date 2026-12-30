"""Lists by any name, reminders that come again, a free hour, a diary, the short money questions (core/tools_lists.py). python3 -m unittest tests.catalog.test_lists"""
import datetime as dt, unittest
from unittest import mock
from core import brain, search, store, tools_lists as L
from tests.catalog.kit import Case, cal, get, say, whole


class Lists(Case):
    def test_any_name(self):
        self.ok(say("Make a list called gifts"), "gifts list is ready"); self.ok(say("Add a scarf and a book to gifts"), "a scarf, a book"); self.ok(say("Show all my lists"), "gifts (2)"); self.ok(say("Take the scarf off the list"), "Still on it: a book"); self.ok(say("Make a list called gifts"), "already", "1 thing")
        self.assertEqual(1, len([r for r in get("list") if r["title"] == "gifts"]))
    def test_a_name_that_is_no_list(self):
        """add ... to something that is no list stays what it was"""
        self.assertNotEqual("list_put", say("Add a logo to the garden project").get("did")); r = say("Take the lamp off the list"); self.assertFalse(r["ok"]); self.assertIn("no lamp on any list", r["say"])
    def test_drop_and_back(self): self.ok(say("Make a list called gifts")); self.ok(say("Delete the gifts list"), "put away"); self.assertIsNone(L.named("gifts")); self.ok(say("Undo that")); self.assertIsNotNone(L.named("gifts")); r = say("Delete the unicorn list"); self.assertFalse(r["ok"]); self.assertIn("You have", r["say"])
    def test_reminders_that_come_again(self):
        self.ok(say("Remind me every morning to drink water")); self.ok(say("Remind me every Friday to call the bank")); self.ok(say("Stop reminding me to drink water"), "drink water", "off"); self.assertEqual(1, len(L.again())); self.ok(say("Remind me tomorrow at 9 to buy paper")); self.ok(say("Cancel all my reminders"), "call the bank", "buy paper"); self.assertEqual([], L.again()); r = say("Cancel all my reminders"); self.assertFalse(r["ok"]); self.assertIn("No reminder", r["say"])
    def test_free_hour(self):
        d = dt.date.today() + dt.timedelta(1); cal("Studio visit", dt.datetime(d.year, d.month, d.day, 15).astimezone(), 60); r = self.ok(say("Am I free tomorrow at 3?"), "Studio visit"); self.assertFalse(r["free"]); self.assertFalse(self.ok(say("Am I free at 3:30 pm tomorrow?"))["free"]); r = self.ok(say("Am I free tomorrow at 5 pm?"), "Yes", "5:00 PM"); self.assertTrue(r["free"]); self.assertTrue(self.ok(say("Am I free tomorrow at noon?"), "12:00 PM")["free"])
    def test_diary(self): self.ok(say("How was I feeling last week?"), "Nothing"); self.ok(say("Dear diary, today was good. I finished the logo")); self.ok(say("Read my diary"), "I finished the logo"); self.assertEqual("today was good. I finished the logo", get("diary")[0]["text"])
    def test_last_note(self): self.ok(say("Take a note: the gate is blue")); self.ok(say("Take a note: the key is red")); self.ok(say("Delete my last note"), "Put away"); self.assertEqual(["the gate is blue"], [n["text"] for n in get("note") if "is" in n.get("text", "") and n["text"].startswith("the ")])
    def test_money(self):
        for q in ("What's my profit?", "What's my biggest expense?", "What's my budget?"): r = say(q); self.assertFalse(r["ok"], q); self.assertIn("Say:", r["say"]); self.assertNotIn("$0", r["say"])
        self.ok(say("Cedar paid me $500")); self.ok(say("I spent 120 dollars on a chair")); self.ok(say("I spent 30 dollars on lunch")); self.ok(say("What's my biggest expense?"), "a chair, $120", "$150"); self.assertEqual(35000, self.ok(say("What's my profit this month?"), "$350 is left", "before tax")["cents"]); self.ok(say("Who is my best client?"), "Cedar", "$500"); self.ok(say("My food budget is $200")); self.ok(say("What's my budget?"), "food")
    def test_invoices(self): self.ok(say("I sent Cedar an invoice for $500 due Friday")); self.ok(say("Show my invoices"), "Open: Cedar"); self.ok(say("Which client owes me the most?"), "Cedar"); self.ok(say("Cedar paid me $500")); self.assertNotIn("Open: Cedar", say("Show my invoices")["say"])
    def test_never_cancels(self): r = self.ok(say("Cancel Netflix"), "never cancel or pay for you"); self.assertEqual("https://www.netflix.com/cancelplan", r["sources"][0]["url"]); self.ok(say("How do I cancel my gym membership?"), "yourself"); self.assertNotEqual("sub_cancel", say("Cancel the garden mission").get("did"))
    def test_tax(self):
        r = self.ok(say("How much tax do I owe?"), "cannot say what you owe", "tax adviser"); self.assertIn("irs.gov", r["sources"][0]["url"]); self.assertIn("April", say("When are taxes due?")["say"])
    def test_plain(self):
        for q, w in (("Is there traffic?", "map"), ("Find a flight to Miami", "never book or pay"), ("Is my internet working?", "fast.com"), ("Who called me?", "Recents"), ("Read my texts", "Messages"), ("Restart my phone", "side button"), ("What's your name?", "Jarvis"), ("Lock the door", "No lock is connected"), ("Make me a price list", "$1,500")): self.ok(say(q), w)
    def test_years_of_talk_hide_nothing(self):
        """after a hundred talks about the same word, what he told is still found"""
        self.ok(say("Remember that the stone supplier is closed in July")); [store.put("chat", {"text": f"stone {i}", "say": "stone", "agent": "jarvis"}) for i in range(100)]; self.ok(say("What do you know about stone?"), "closed in July")
        store.put("note", {"title": "Marble price", "text": "The marble costs 90 dollars"}); store.put("chat", {"text": "marble", "say": "marble", "agent": "jarvis"}); self.assertEqual(["note"], [r["kind"] for r in store.find(None, "marble", limit=1, but=search.NOT_SHOWN)]); self.ok(say("Find the marble price"), "Marble price")
    def test_long_use_reads_each_thing_once(self):
        """years of records: what needs you reads a thing once, not once per open mail; who is tied to whom is one question for all"""
        with store.db():
            for i in range(120): t = store.put("task", {"title": f"job {i}", "due": "2020-01-02", "status": "open"}); store.link(t["id"], self.w["project"]["id"], "for")
            for i in range(60): store.put("thread", {"subject": f"mail {i}", "title": f"mail {i}", "state": "needs you", "box": "agency", "last": {"at": i}, "msgs": [{"from": "x@firm.example", "name": "Pat", "text": "?"}]})
        n, real = [0], store.get
        def count(*a): n[0] += 1; return real(*a)
        with mock.patch.object(store, "get", count): r = self.ok(say("What needs my attention?"))
        self.assertGreater(len(r["needs"]), 150); self.assertLess(n[0], 700); T = [t["id"] for t in store.find("task", limit=5)]; self.assertEqual({t: {x["id"] for x in store.linked(t)} for t in T if store.linked(t)}, store.ties(T))
    def test_what_he_says_in_between(self):
        """short things people say all day; each does its one thing or asks for the one word that is missing"""
        for q, did in (("End my day", "day_close"), ("What missions are running?", "mission_list"), ("What did you do today?", "activity"), ("What's connected?", "connection_list"), ("New reminder", "remind_ask"), ("Turn on focus mode", "focus_start"), ("I have a call in 10 minutes", "timer_set"), ("Make a task", "task_ask")): r = say(q); self.assertEqual(did, r["did"], (q, r["say"])); self.assertTrue(r["ok"], (q, r["say"]))
        self.ok(say("Never mind")); self.assertEqual("What is the project called?", say("New project")["say"]); r = self.ok(say("Harbor shop")); self.assertEqual("project_save", r["did"]); self.assertTrue([p for p in get("project") if p["title"].lower() == "harbor shop"])
        r = self.ok(say("I signed a new client")); self.assertIn("business called", r["say"]); self.ok(say("Harbor Bakes")); self.assertTrue([c for c in get("company") if c.get("stage") == "client" and c["name"] == "Harbor Bakes"])
    def test_keep_the_answer(self):
        self.ok(say("How much is 45 times 12?")); r = self.ok(say("Save that as a note")); n = store.get(r["items"][0]["id"]); self.assertIn("540", n["text"]); self.assertIn("45 times 12", n["title"])
        with mock.patch.object(brain, "claude_ready", lambda *a: False): r = self.ok(say("Write a thank you note to my grandma")); self.ok(say("Save this")); self.assertTrue([n for n in get("note") if r["text"] in n.get("text", "")], "the whole letter, not only the line he heard")
    def test_what_can_wait(self):
        store.put("task", {"title": "sort old photos", "status": "open"}); store.put("task", {"title": "pay the water bill", "due": str(dt.date.today()), "status": "open"}); r = self.ok(say("What can wait?")); T = [t["title"] for t in r["items"]]; self.assertIn("sort old photos", T); self.assertNotIn("pay the water bill", T)
    def test_quiet_people(self):
        r = self.ok(say("Who haven't I talked to in a while?")); self.assertEqual("quiet_people", r["did"]); self.assertTrue(r["items"] or "everybody" in r["say"])
        for p in get("contact"): store.link(p["id"], store.put("call", {"title": "a call", "start": dt.datetime.now().isoformat()})["id"], "with")
        self.assertIn("everybody", say("Who should I follow up with?")["say"])
    def test_what_it_cannot_know(self):
        """no price, no news calendar, no visitors: it says so and gives the page that knows"""
        for q in ("Is there FOMC today?", "When is the next CPI?", "Is there any high impact news tomorrow"): r = self.ok(say(q), "do not know today's times"); self.assertIn("federalreserve.gov", r["sources"][0]["url"])
        for q in ("What's NQ at", "What's the market doing", "How is the Nasdaq today"): r = self.ok(say(q), "no live price"); self.assertNotRegex(whole(r), r"\d{4}")
        self.ok(say("Who visited my website?"), "will not guess"); n = len(get("task")) + len(get("draft")); self.ok(say("Schedule a post for Friday"), "never post by myself"); self.ok(say("Undo everything"), "one thing at a time"); self.assertEqual(n, len(get("task")) + len(get("draft")))
    def test_first_mail_and_answers(self):
        with mock.patch.object(brain, "claude_ready", lambda *a: False):
            r = self.ok(say("Write a cold email to a dentist")); self.assertIn("[one real thing you saw", r["text"]); self.assertIn("no more mail", r["text"]); self.assertFalse(store.get(r["draft"])["sent"])
            self.ok(say("What do I say when they say it's too expensive?"), "Compared to what"); self.ok(say("What should I say if they say they already have a website"), "on your phone"); self.ok(say("What do I say when they say my cat is purple"), "have to be different")
    def test_first_post(self):
        with mock.patch.object(brain, "claude_ready", lambda *a: False):
            r = self.ok(say("Write a caption for a photo of my dog")); self.assertTrue(r["text"].startswith("My dog. [Where")); self.assertIn(r["text"], r["detail"]); self.assertNotIn("Tomorrow", self.ok(say("Make a post for tomorrow"))["text"]); self.assertIn("get wrong", self.ok(say("Write a post about bread"))["text"])
    def test_end_my_day_stops_no_job(self):
        J = [s["id"] for s in store.find("schedule", limit=200) if s.get("on")] or [store.put("schedule", {"title": "Agency day", "on": True, "when": {"every": "day", "at": "08:00"}})["id"]]; store.put("schedule", {"title": "Agency day", "on": True, "when": {"every": "day", "at": "08:00"}}, key="t:agency")
        r = self.ok(say("End my day")); self.assertEqual("day_close", r["did"]); self.assertTrue(all(store.get(i)["on"] for i in J)); self.assertTrue(all(s["on"] for s in get("schedule") if s["title"] == "Agency day"))
    def test_loss(self): self.ok(say("I spent 120 dollars on a chair")); self.ok(say("What's my profit?"), "$120 is missing")
    def test_yesterday(self): self.assertEqual("talked_about", say("What did I ask you yesterday?")["did"])


if __name__ == "__main__": unittest.main()
