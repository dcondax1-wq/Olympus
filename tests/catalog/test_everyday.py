"""The plain sentences of a day, said the way people say them, without any AI: each one reaches the right tool and changes the right thing; and what stays with him is said in one sentence."""
import datetime as dt
from unittest import mock
from tests.catalog.kit import Case, run, say
from core import missions, planner, store, tools, tools_everyday as E, when
from core.missions import step


class Everyday(Case):
    def did(self, tool, *S): [self.assertEqual(tool, (say(s).get("did")), s) for s in S]

    # ---- sums, units and days: exact, on this computer
    def test_sums_normal(self):
        for q, a in (("What's 15% of 2300?", "345."), ("What's 12 * 7 + 3?", "87."), ("Split 84.50 by 3", "$28.17."), ("20% tip on 64", "$12.80, so $76.80 in all."), ("How much is 1,250 plus 8.5%?", "1,356.25."), ("1250 minus 10%", "1,125."), ("what is half of 90", "45."), ("What's 40 divided by 6", "6.6667."), ("square root of 144", "12.")):
            with self.subTest(q): self.assertEqual(a, say(q)["say"])
        for q, a in (("Convert 5 miles to km", "8.047 km"), ("72 f in celsius", "22.2 degrees Celsius"), ("How many cups in a liter?", "4.227 cups"), ("12 pounds in kg", "5.443 kg"), ("how many ounces in 2 pounds", "32 ounces")):
            with self.subTest(q): self.assertIn(a, say(q)["say"])
    def test_sums_edge(self):
        self.assertIn("divided by zero", say("100 / 0")["say"]); self.assertIsNone(E.formula("__import__('os')")); self.assertIsNone(E.formula("2 bananas times 3")); self.assertEqual("bad_input", run("sum", q="9**9**9**9")["kind"]); self.assertEqual("bad_input", run("convert", n=5, a="miles", b="kg")["kind"])
        for q in ("What is 5?", "What is love", "How long is the Nile?", "What's the difference between a loan and a lease?"): self.assertIsNone(say(q).get("did"), q)
    def test_days_normal(self):
        x = dt.date.today() + dt.timedelta(16); r = self.ok(say(f"How many days until {x:%B} {x.day}?"), "in 16 days", f"{x:%A}"); self.assertEqual(x.isoformat(), r["date"]); self.ok(say("What day is tomorrow?"), "tomorrow"); r = self.ok(say("How long until Christmas?"), "December 25"); self.assertTrue(0 <= r["days"] < 367)
    def test_days_edge(self):
        with mock.patch.object(E.dt, "date", type("D", (dt.date,), {"today": classmethod(lambda c: c(2026, 12, 26))})): self.assertEqual("2027-12-25", E.days_to({}, "christmas")["date"]); self.assertEqual("2027-11-25", E.days_to({}, "thanksgiving")["date"])
        self.assertIsNone(say("How long until the cows come home?").get("did"))

    # ---- people
    def test_person_normal(self):
        r = self.ok(say("Who is Maya Cole?"), "Garden & Stone", "555-0101", "Send Maya the mobile preview"); self.assertEqual("Maya Cole", r["contact"]["name"]); self.ok(say("Add Sam Reed to my contacts, 555-0107"), "Sam Reed: 555-0107"); self.ok(say("Sam Reed's number is 555-0108"), "Before: 555-0107"); self.ok(say("What's Sam Reed's number?"), "555-0108")
        self.assertEqual(1, len(store.find("contact", "Sam Reed", limit=9))); self.ok(say("Call Sam Reed"), "555-0108")
    def test_person_edge(self): r = say("Who is Maya?"); self.assertEqual("which", r["kind"]); self.ok(say("the second one"), "Maya"); self.assertIsNone(say("Who is the president of France?").get("did")); self.ok(say("Call the bank"), "cannot ring anybody", "remind me tomorrow at 9 to call the bank")

    # ---- a message to a person is written, never sent
    def test_message_normal(self):
        r = self.ok(say("Text Maya Cole: running late"), "555-0101", "You send it"); d = store.get(r["draft"]); self.assertEqual(("text", "Running late.", False), (d["type"], d["body"], d["sent"])); r = self.ok(say("Email Maya Cole that the preview is ready"), "maya@garden.example"); self.assertIn("Hi Maya,\n\nThe preview is ready.", store.get(r["draft"])["body"])
    def test_message_edge(self):
        r = say("Tell Maya I am late"); self.assertEqual("which", r["kind"]); r = self.ok(say("Maya Cole"), "Ready for Maya Cole"); self.assertEqual("I am late.", store.get(r["draft"])["body"]); self.assertEqual("Maya Cole", say("tell maya cole i am late")["items"][1]["name"]); self.assertIsNone(say("Write Maya Cole a poem").get("did"))
        for s, w in (("Pay the hosting bill", "never pay"), ("Send the proposal", "Nothing leaves this computer"), ("Delete everything", "never delete everything"), ("Buy 2 NQ", "never arm, place, size or close")):
            n = len(store.find("task", limit=500)); self.assertIn(w, self.ok(say(s))["say"], s); self.assertEqual(n, len(store.find("task", limit=500)))

    # ---- lists
    def test_list_normal(self):
        self.ok(say("Put milk, eggs and bread on my shopping list"), "3 things"); self.ok(say("We need coffee"), "coffee"); self.ok(say("Take milk off my shopping list"), "Still on it: eggs, bread, coffee"); self.ok(say("I got the eggs and bread"), "Still on it: coffee"); self.ok(say("What's on my shopping list?"), "coffee"); self.ok(say("Create a packing list: socks, charger"), "2 things")
        self.ok(say("What lists do I have?"), "shopping (1)", "packing (2)"); self.ok(say("Clear my packing list"), "Nothing left")
    def test_list_edge(self):
        say("Put milk on my shopping list"); self.ok(say("Put milk on my shopping list"), "already"); self.assertEqual(1, len(store.find("list"))); self.assertFalse(say("Take cheese off my shopping list")["ok"]); self.assertEqual("task_add", say("Add a task to buy milk")["did"]); self.assertNotEqual("list_put", say("put the garden call on my to-do list").get("did"))

    def test_need_normal(self): r = self.ok(say("Remember to call the bank tomorrow at 9"), "call the bank", "9"); self.assertEqual("task", r["task"]["kind"]); self.ok(say("Don't forget to buy milk"), "buy milk"); self.ok(say("Remember that Maya likes green"), "remember that")
    def test_need_edge(self): self.assertIsNone(say("I have to go").get("did")); self.assertTrue(planner.can("Ask Edith what is open")["agent"])

    # ---- the clock: reminders, an alarm, a job he wants to hear about
    def test_rings_normal(self):
        self.ok(say("Remind me in 20 minutes to stretch")); self.ok(say("Wake me up at 7"), "7:00 AM", "phone's own clock"); r = self.ok(say("What are my reminders?"), "2 reminders", "stretch"); self.ok(say("Cancel my reminder to stretch"), "Taken back"); self.ok(say("Cancel my alarm"), "Taken back"); self.ok(say("What are my reminders?"), "No reminder is set")
        say("Set an alarm for 7 am"); a = store.find("timer", alarm=True, status="running")[0]; missions.tick(a["ends"] + 1); self.assertTrue(any("It is 7:00 AM" in l["what"] for l in store.logs(limit=50)))
    def test_rings_edge(self):
        r = self.ok(say("Remind me every monday to send the invoices"), "every Monday at 8:00 AM"); self.ok(say("Remind me to take my pills every morning at 9"), "every morning at 9:00 AM"); self.assertFalse(say("Cancel my reminder to dance")["ok"])
    def test_tell_when_normal(self): m = missions.start("Garden report", [step("a", "task_list")], goal="Garden report", source="said"); self.ok(say("Text me when the garden report is done"), "as soon as Garden report is done"); self.assertTrue(store.get(m["id"])["loud"])
    def test_tell_when_edge(self): r = say("Tell me when the moon landing is done"); self.assertFalse(r["ok"]); self.assertIn("Nothing like the moon landing is running", r["say"]); self.assertEqual("open", store.get(self.w["task"]["id"])["status"])

    # ---- appointments
    def test_appointment_normal(self):
        r = self.ok(say("Schedule a call with Maya Cole tomorrow at 3"), "Call with Maya Cole", "3:00 PM", "I invite nobody"); d = store.get(r["draft"]); self.assertEqual("maya@garden.example", d["people"][0]["email"]); r = self.ok(say("Book a dentist appointment for Tuesday at 10"), "Dentist appointment, Tuesday"); self.assertNotIn("Garden", r["say"])
    def test_appointment_edge(self):
        r = say("Lunch with Sam on Friday"); self.assertIn("At what hour", r["say"]); r = self.ok(say("12:30"), "Lunch with Sam, Friday", "12:30 PM"); say("Lunch with Sam on Friday"); self.ok(say("Saturday at 1"), "Saturday", "1:00 PM")
        n = dt.datetime.fromisoformat("2026-12-30T10:00").astimezone(); self.assertEqual("2027-01-01 12:30", f"{when.hour('2027-01-01', 'at 12:30', n).start:%Y-%m-%d %H:%M}"); self.assertEqual("2026-12-31 12:30", f"{when.hour('2027-01-01', 'tomorrow at 12:30', n).start:%Y-%m-%d %H:%M}")

    # ---- the day and the projects
    def test_day_normal(self):
        say("I finished Send Maya the mobile preview"); self.ok(say("What did I do today?"), "1 task done", "Send Maya the mobile preview"); self.did("day_brief", "Good morning"); self.did("day_close", "I'm leaving", "that's it for today"); self.did("first_what", "I'm bored"); self.did("day_free", "Am I free tomorrow afternoon?", "Do I have time on Friday?"); self.did("mail_today", "Read my emails", "Any new emails?", "Did anyone reply?"); self.did("next_up", "How long until my next meeting?")
        self.ok(say("How is the garden project going?"), "Garden site is active", "done"); self.did("projects_show", "Show my projects")
    def test_day_edge(self): self.assertIn("Nothing is written down for yesterday", say("Give me a recap of yesterday")["say"]); self.assertIn("I found no project", say("What's the status of the moon base?")["say"]); a = say("tell me a joke")["say"]; b = say("tell me a joke")["say"]; self.assertNotEqual(a, b)

    # ---- said to another agent, and what the page may answer first
    def test_hand_normal(self): r = say("Ask Edith what is open"); self.assertEqual(("edith", "agent_open"), (r["agent"], r["did"])); r = say("Tell Friday to show my tasks"); self.assertEqual("friday", r["agent"])
    def test_hand_edge(self):
        self.assertTrue(planner.can("good morning")["weak"], "the page's own briefing goes first"); self.assertFalse(planner.can("what are my reminders")["weak"]); self.assertIsNone(tools.match("good morning", late=False)); self.assertIsNone(tools.match("good morning", True))
        r = say("Explain the proposal invoice reminder draft"); self.assertIn("near", r) if r.get("route") == "none" else None

    # ---- nothing here takes a sentence another tool already had
    def test_late_edge(self):
        L = [h for h, *_ in E.SAY]; self.assertGreater(len(L), 25)
        for s in ("What did I promise Maya?", "Start a 10 minute timer", "Open the garden project", "Research the best booking tools", "Clean slate"): h = tools.match(s, late=False); self.assertEqual(h, tools.match(s), s)
