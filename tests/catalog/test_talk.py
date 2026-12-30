"""Real talk (core/tools_follow.py): one conversation in which every sentence only makes sense after the one before it. Each is checked for what it should mean, not for its words."""
import datetime as dt, time
from tests.catalog.kit import Case, ai, cal, get, run, say, whole
from core import context, store, tools_follow

class Talk(Case):
    def setUp(self):
        super().setUp(); now = dt.datetime.now().astimezone(); at = lambda d, h, m=0: (now + dt.timedelta(d)).replace(hour=h, minute=m, second=0, microsecond=0); self.asked = []
        cal("Call with Leo Park", at(1, 10), 45, **{"with": ["Leo Park"]}); cal("Tax papers", at(2, 9)); cal("Studio visit", at(7, 14), 60, place="Elm Street 4")
        self.leo = store.put("contact", {"name": "Leo Park", "company": "Park Yoga", "email": "leo@park.example", "phone": "555-0103"}, key="leo park", client="park")
        def answer(q): self.asked.append(q); return "Dough needs hours to rise. That is why they start at night. Ovens take an hour to heat." if len(self.asked) == 1 else f"Answer {len(self.asked)}."
        ai(answer, self)
    def go(self, text, *words, did=None, ok=True, no=()):
        r = say(text); t = whole(r); self.n = getattr(self, "n", 0) + 1; self.assertEqual(ok, bool(r["ok"]), f"{text}: {t}"); did and self.assertEqual(did, r.get("did"), f"{text}: {t}")
        for w in words: self.assertIn(w.lower(), t.lower(), text)
        for w in no: self.assertNotIn(w.lower(), t.lower(), text)
        return r
    def new(self, *a, **k):
        """a sentence that starts something new: not one of the sixty"""
        r = self.go(*a, **k); self.n -= 1; return r
    def task(self, title): return next((t for t in get("task") if t["title"] == title), None)

    def test_forty_more(self):
        """the second long talk: a timer, a reminder before a meeting, a task built up piece by piece, a wrong one taken back, a list sorted"""
        go, new, D = self.go, self.new, dt.date.today; iso = lambda n: (D() + dt.timedelta(n)).isoformat(); wd = lambda n: (D() + dt.timedelta(n)).strftime("%A");
        new("Start a 25 minute timer", "25 minutes"); go("make it 40 minutes", "Changed", "40 minutes", did="timer_set"); go("how long is left?", "minutes left", did="timer_left"); go("stop it", "1 timer stopped")
        new("Show my tasks", "2 open tasks"); go("sort them by date", "2: Send Maya the mobile preview"); go("which one is the oldest?", "mobile preview"); go("the hosting one", "hosting bill"); go(f"move it to {wd(3)}", did="task_set"); self.assertEqual(iso(3), self.task("Pay the hosting bill")["due"][:10]); go(f"actually {wd(4)}"); self.assertEqual(iso(4), self.task("Pay the hosting bill")["due"][:10])
        new("Add a task to order the tiles", did="task_add"); go("for Garden", "Garden", did="file_under"); self.assertTrue(self.task("order the tiles")["project"]); go(f"due {wd(3)}"); self.assertEqual(iso(3), self.task("order the tiles")["due"][:10]); go("what was that again?", "order the tiles"); go("and how many tasks are open now?", "3 open tasks")
        new("Show my tasks", "3 open tasks"); go("mark the first as done", "Done", did="task_done"); go("no, not that one", "Taken back", did="undo_last"); self.assertEqual(3, len(get("task", status="open"))); new("Show my tasks"); go("delete the second", "Off your list"); self.assertEqual(2, len(get("task", status="open"))); go("keep it", "Taken back"); self.assertEqual(3, len(get("task", status="open")))
        new("What's on my calendar today?"); go("the dentist one", "Dentist")
        r = go("remind me an hour before", "I remind you", "Dentist", did="remind_before"); go("no, two hours before", "Changed", "Dentist"); L = get("reminder"); self.assertEqual([120], [x["before"] for x in L]); self.assertEqual(get("event", "Dentist")[0]["id"], L[0]["of"])
        new("Set a reminder to call the bank", "When should I remind you", ok=True); go("tomorrow at 10", "call the bank", "10 AM"); go("no, at 11", "11 AM"); go(f"and one for {wd(3)}", "call the bank", "11 AM"); self.assertEqual([iso(1), iso(3)], sorted(t["due"][:10] for t in get("task", status="open", title="call the bank")))
        new("What did we decide about the garden?", "Two revision rounds"); go("when was that?", "oday"); go("ok thanks"); new("What should I do first?", "Start with"); go("and after that?", did="thing_tell")
        r = say("and tomorrow?"); self.assertNotIn("called and tomorrow", whole(r))
        r = say("Read my mail"); self.assertEqual("mail_today", r["did"]); r = say("Which of my projects is late?"); self.assertNotEqual("day_late", r.get("did"))

    def test_sixty_in_a_row(self):
        """a calendar, a list, a task, a person, a reminder, a draft, a sum, a question to the AI: 60 short sentences, one conversation"""
        go, new, D = self.go, self.new, dt.date.today; iso = lambda n: (D() + dt.timedelta(n)).isoformat(); wd = lambda n: (D() + dt.timedelta(n)).strftime("%A")
        new("What's on my calendar today?", "Garden & Stone", "Dentist")
        go("and tomorrow?", "Call with Leo Park", no=["Dentist"], did="agenda_show"); go("and the day after?", "Tax papers", no=["Leo"]); go(f"what about {wd(7)}?", did="agenda_show"); go("back to today", "Dentist")
        go("the first one", "Garden & Stone: website call", "30 minutes", no=["Dentist"]); go("who is in it?", "With Maya Cole"); go("how long is it?", "30 minutes"); go("where is it?", "no place is written"); go("when does it end?", "It ends today"); go("and the dentist?", "tomorrow" if get("event", "Dentist")[0]["end"][:10] == iso(1) else "today")
        new("Show my tasks", "2 open tasks"); go("only the ones for Maya", "1 of 2", "mobile preview", no=["hosting"]); go("how many are there?", "1:"); go("all of them again", "2 open tasks", did="task_list"); go("the first one", "mobile preview", "Promised on the call"); go("why is it on my list?", "Promised on the call"); go("which client is it for?", "Garden & Stone"); go("is it done?", "is open"); go("the second one", "hosting bill", "no day set"); go("when is it due?", "no day is set")
        go(f"make that {wd(3)}", "hosting bill"); self.assertEqual(iso(3), self.task("Pay the hosting bill")["due"][:10]); go(f"no, {wd(4)}"); self.assertEqual(iso(4), self.task("Pay the hosting bill")["due"][:10]); go("mark it as done", did="task_done"); self.assertEqual("done", self.task("Pay the hosting bill")["status"]); go("undo that"); self.assertEqual("open", self.task("Pay the hosting bill")["status"])
        new("Add a task to call Maya Cole tomorrow"); go("do that again but for Leo Park", did="task_add"); self.assertEqual(iso(1), self.task("call Leo Park")["due"][:10]); self.assertIsNotNone(self.task("call Maya Cole"))
        go("no, Maya Lund"); self.assertIsNone(self.task("call Leo Park")); self.assertEqual(iso(1), self.task("call Maya Lund")["due"][:10]); go("no, the other one"); self.assertIsNone(self.task("call Maya Lund")); go("and one to buy paper"); self.assertEqual("open", self.task("buy paper")["status"])
        go("delete it"); self.assertIsNone(self.task("buy paper")); go("no, keep it"); self.assertIsNotNone(self.task("buy paper")); go("what did you just do?", "Taken back", "buy paper")
        new("Who is Leo Park?", "Park Yoga"); go("what's his phone number?", "555-0103"); go("and his email?", "leo@park.example"); go("when is my meeting with him?", "Call with Leo Park", "10:00 AM"); go("and Maya Cole?", "website call", no=["Leo"])
        new("Remind me at 4 pm to stretch", "4 PM"); go("make it 5", "5 PM"); go("and again tomorrow", "5 PM"); S = sorted(t["due"][:10] for t in get("task", status="open", title="stretch")); self.assertEqual([iso(0), iso(1)], S) if dt.datetime.now().hour < 17 else self.assertIn(iso(1), S); go("cancel that"); self.assertEqual(len(S) - 1, len(get("task", status="open", title="stretch")))
        new("Draft a follow-up to Maya Cole about the booking page", did="followup_make"); d = get("draft")[0]; first = d["body"]; go("shorter", did="mail_rewrite"); self.assertNotEqual(first, store.get(d["id"])["body"]); go("read it to me", "mobile preview", did="draft_read"); go("go back to the first version", did="draft_back"); self.assertEqual(first, store.get(d["id"])["body"]); self.assertFalse(store.get(d["id"]).get("sent"))
        self.asked.clear(); new("Why do bakeries open so early?", "Dough needs hours"); go("shorter"); self.assertIn("shorter", self.asked[-1]); self.assertIn("Dough needs hours", self.asked[-1]); go("in German"); self.assertIn("German", self.asked[-1]); go("why?"); self.assertIn("bakeries", self.asked[-1]); go("give me an example"); self.assertIn("example", self.asked[-1]); go("in simple words"); self.assertIn("simple words", self.asked[-1]); go("more"); self.assertIn("Go on", self.asked[-1])
        n = len(self.asked); new("What is 15% of 1800", "270"); go("and of 2400?", "360"); go("plus 100", "460"); go("half of that", "230"); go("divide that by 5", "46")
        new("What time is it in Lisbon?", "Lisbon"); go("and in Tokyo?", "Tokyo", no=["Lisbon"]); go("no, Denver", "Denver"); go("and here?", did="time_now"); new("Put milk on my shopping list", "milk"); go("and eggs", "eggs", "2 things"); go("no, butter", "butter", "2 things"); go("how many is that?", "2 things")
        new("How many days until Friday?", "Friday"); go("and until March 3?", "March 3"); new("Convert 5 miles to km", "8.047"); go("and 10?", "16.093"); new("Is Friday free?", "Fri"); go("and Saturday?", "Sat"); new("When did I last talk to Maya Cole?", "Call with Maya Cole"); go("and Leo Park?", "Leo Park"); new("Show my projects", "Garden site"); go("the first one", "Garden site"); go("who is it for?", "Garden & Stone"); go("say that again", "Garden & Stone")
        go("what did I ask first?", "What's on my calendar today?"); self.assertEqual(n, len(self.asked), "none of these needed an AI"); self.assertGreaterEqual(self.n, 60, "sixty that lean on the one before")
    def test_two_that_fit_are_a_question(self):
        """he does not say which: one short question, and his answer goes on with what he wanted"""
        self.go("What's on my calendar today?"); r = self.go("how long is it?", "Which one", ok=False); self.assertEqual("which", r["kind"]); self.go("the second one", "1 hour"); self.go("Show my tasks"); self.go("the fifth one", "only 2", ok=False)
    def test_without_the_sentence_before(self):
        """nothing before it, or half an hour ago, or on the other side of a border: it is not guessed"""
        self.assertIsNone(tools_follow.meant("jarvis", "and tomorrow?")); self.go("What's on my calendar today?"); self.assertEqual(("say", "What's on my calendar tomorrow"), tools_follow.meant("jarvis", "and tomorrow?")); t = context.talk()["turns"]; context.keep(turns=[{**x, "at": time.time() - 1900} for x in t]); self.assertIsNone(tools_follow.meant("jarvis", "and tomorrow?"))
        self.go("Who is Leo Park?"); self.go("Switch to my personal workspace"); self.assertEqual(1, len(context.talk()["turns"])); self.assertNotIn("555-0103", whole(say("what's his phone number?")))
    def test_the_page_answers_some_itself(self):
        """the page asks first who takes a sentence; what it answered itself is not mixed up with what I said before"""
        from core import planner
        self.go("What's on my calendar today?"); self.assertTrue(planner.can("and tomorrow?")["ask"]); self.assertFalse(planner.can("and tomorrow?", "page")["ask"]); self.assertFalse(planner.can("and tomorrow?")["ask"]); self.go("Show my tasks"); self.assertTrue(planner.can("the second one")["ask"]); self.assertFalse(planner.can("how is the weather")["ask"])
    def test_a_sentence_of_its_own_stays_one(self):
        """what says everything itself is never bent to fit the one before"""
        self.go("What's on my calendar today?")
        for t in ("What time is it?", "Show my tasks", "Add a task to buy paper and glue", "and remind me at 5 to call Leo Park", "Remind me tomorrow to stretch", "Open the second one", "undo that", "stop", "Who is Maya Cole?", "Now show my drafts", "Take a note: the other one is green", "What is 12 times 12", "again and again he asks for the same thing and i want to know what the reason for it is"): self.assertIsNone(tools_follow.meant("jarvis", t), t)
    def test_what_he_takes_away_is_gone(self):
        """a thing he removes takes what was said about it out of the talk; a secret is never kept in it"""
        self.go("Who is Leo Park?"); context.forget(self.leo["id"]); self.assertNotIn("Leo", str(context.talk()["turns"])); self.assertNotIn(self.leo["id"], str(context.talk()))
        say("my key is sk-ant-api03-" + "a1B2" * 20); self.assertNotIn("a1B2a1B2", str(context.talk()["turns"]))
