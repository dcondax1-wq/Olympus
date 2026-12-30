"""Changing things with a plain sentence, without any AI: tasks, projects, hours, invoices, quiet, the last answer again; what stays with him is said."""
import time
from unittest import mock
from tests.catalog.kit import Case, run, say
from core import context, missions, store, tools
from core.missions import step


class Change(Case):
    def later(self, s): p = mock.patch("time.time", return_value=time.time() + s); p.start(); self.addCleanup(lambda: p in mock._patch._active_patches and p.stop()); return p

    def test_task_normal(self):
        t = self.ok(say("Add a task to buy paint"))["task"]; self.ok(say("Delete the task about paint"), "Off your list: buy paint"); self.assertTrue(store.get(t["id"])["gone"]); self.ok(say("undo that")); self.assertFalse(store.get(t["id"])["gone"]); self.ok(say("Rename the task buy paint to buy green paint"), "is called Buy green paint")
    def test_task_edge(self): n = len(store.find("task", limit=99)); r = say("Delete the task about the moon"); self.assertFalse(r["ok"]); self.assertEqual(n, len(store.find("task", limit=99)))
    def test_project_normal(self):
        p = self.w["project"]["id"]; self.ok(say("Put the garden project on hold"), "on hold now"); self.assertEqual("paused", store.get(p)["status"]); self.ok(say("Reactivate the garden project"), "active now"); self.assertEqual("active", store.get(p)["status"])
        self.ok(say("Rename the garden project to Lund and Sons"), "still understand the old name"); self.assertEqual(p, context.one("project", "garden site")["id"]); self.assertEqual(p, context.one("project", "lund and sons")["id"])
    def test_project_edge(self): self.assertFalse(say("Put the moon project on hold")["ok"]); self.ok(say("Put the garden project on hold")); self.ok(say("Put the garden project on hold"), "on hold already")
    def test_due_normal(self): store.put("task", {"title": "Old thing", "status": "open", "due": "2026-01-05"}); r = self.ok(say("What's overdue?"), "Old thing"); self.assertEqual(1, len(r["items"])); self.ok(say("What is due next week?"))
    def test_due_edge(self): [store.drop(t["id"]) for t in store.find("task", limit=99)]; self.assertEqual("Nothing is late.", say("What's overdue?")["say"])

    def test_hours_normal(self):
        self.ok(say("Start tracking time on the garden site"), "Garden site"); x = self.later(5400); self.ok(say("How many hours did I work this week?"), "The clock runs on Garden site: 1 hour 30 minutes"); r = self.ok(say("Stop tracking"), "1 hour 30 minutes on Garden site, written down"); self.assertEqual(1.5, r["hours"]); self.assertEqual("garden", store.get(r["id"])["client"]); self.ok(say("How many hours did I work this week?"), "1.5 hours this week: Garden site 1.5")
    def test_hours_edge(self): self.assertFalse(say("stop tracking")["ok"]); say("track my time on the garden site"); self.ok(say("stop tracking"), "under a minute"); self.assertEqual([], store.find("hours")); say("track my time on the garden site"); self.later(600); self.ok(say("Track my time on admin"), "10 minutes on Garden site, written down", "Counting your time on Admin")

    def test_invoice_normal(self): r = self.ok(say("Make an invoice for Maya Cole for 500 dollars"), "$500", "Still blank"); d = store.get(r["draft"]); self.assertEqual((50000, "", "garden"), (d["cents"], d["sent"], d["client"])); self.assertIn("Garden & Stone", r["body"]); self.assertIn(f"{time.strftime('%Y')}-002", self.ok(say("Make an invoice for Maya Cole for $20 for the logo"))["body"])
    def test_invoice_edge(self): r = say("Make an invoice for Garden & Stone"); self.assertIn("How much", r["say"]); self.ok(say("$750"), "$750"); self.assertEqual(["Garden & Stone"], [i["client_name"] for i in store.find("invoice", status="draft")]); self.assertNotIn("$750", say("Who owes me money?")["say"])

    def test_quiet_normal(self):
        self.ok(say("Turn off notifications for 2 hours"), "Quiet until"); self.assertTrue(missions.quiet()); self.assertTrue(missions.tell("A small thing").get("held")); self.ok(say("Turn my notifications back on"), "speak up again"); self.assertFalse(missions.quiet())
    def test_quiet_edge(self): say("Don't disturb me for an hour"); self.assertFalse(missions.tell("Your own reminder", urgent=True).get("held")); x = self.later(3700); self.assertFalse(missions.quiet(time.time())); x.stop(); self.assertIn("Until when", say("don't disturb me until the cows come home")["say"])

    def test_again_normal(self): a = say("What's 12 * 7?")["say"]; self.assertEqual(a, say("Say that again")["say"]); self.assertEqual(a, say("Repeat that")["say"]); self.ok(say("What was my last question?"), "12 * 7")
    def test_again_edge(self): self.assertFalse(say("What did you say?")["ok"])
    def test_stop_normal(self):
        m = missions.start("Garden report", [step("a", "task_list")], source="said"); r = self.ok(say("Stop"), "Stopped: Garden report"); self.assertEqual("cancelled", store.get(m["id"])["status"]); self.ok(say("Stop it"), "Nothing is running")
    def test_stop_edge(self): m = missions.start("Morning report", [step("a", "task_list")], source="schedule"); self.ok(say("stop"), "Nothing is running"); self.assertNotEqual("cancelled", store.get(m["id"])["status"])

    def test_event_normal(self):
        r = self.ok(say("Cancel the meeting with Maya"), "website call", "I do not touch other people's invitations", "message to Maya Cole is ready"); self.assertIn("I have to cancel", store.get(r["draft"])["body"]); self.assertEqual("event_move", say("Move my meeting with Maya to 4")["did"])
    def test_event_edge(self): self.assertFalse(say("Cancel the meeting with Zoltan")["ok"]); r = self.ok(say("Move my call with Maya to 4")); self.assertIn("4:00 PM", r["say"])
    def test_decided_normal(self): self.ok(say("We decided to use green for the button"), "Use green for the button"); self.ok(say("What did we decide about the button?"), "Use green for the button")
    def test_decided_edge(self): self.ok(say("We decided to go with Stripe for the garden project"), "Added to Garden site: Go with Stripe")
    def test_about_normal(self): self.ok(say("What do I know about Maya Cole?"), "555-0101"); self.ok(say("What do I know about the garden project?"), "Garden site is active"); self.ok(say("Remember that my rate is 95 dollars an hour")); self.ok(say("What's my rate?"), "95 dollars")
    def test_about_edge(self): self.assertIn("Nothing saved", say("Tell me about my sister's wedding")["say"]); self.assertNotIn("Nothing saved", say("Tell me about the French revolution")["say"], "the world is no missing note of his"); self.assertIn("free", say("How much space do I have left?")["say"]); self.assertIn("tools are ready", say("Which version are you?")["say"])
    def test_focus_edge(self): self.assertEqual("first_what", say("What should I focus on this week?")["did"]); self.assertEqual([], store.find("event", what="focus")); self.assertEqual("focus_start", tools.match("Let's focus on the garden site for 25 minutes")[0])
    def test_trip_edge(self): r = say("Make a packing list for a three day trip to Chicago in January"); self.assertIn("leave for Chicago", r["say"]); r = self.ok(say("January 12"), "Trip to Chicago", "January 12", "clothes for 3 days"); self.assertEqual(2, r["trip"]["nights"]); self.assertIsNone(tools.match("Make a packing list for a 3 day trip to Chicago in January and remind me the evening before to pack"))
    def test_when_normal(self): self.ok(say("What time is my dentist appointment?"), "Dentist"); self.ok(say("When did I last talk to Maya Cole?"), "Call with Maya Cole"); self.ok(say("Is Friday free?"), "Fri"); r = self.ok(say("Move my dentist appointment to Friday")); self.assertIn("Friday", r["say"].split(" to ", 1)[1]); self.ok(say("Find an hour for the proposal this week"), "Proposal")
    def test_when_edge(self): self.assertIn("Nothing saved", say("When does my passport expire?")["say"]); say("Remember that my passport expires in May 2029"); self.ok(say("When does my passport expire?"), "2029"); self.assertFalse(say("When did I last talk to Zoltan?")["ok"])
    def test_owed_normal(self): self.ok(say("I sent Garden & Stone an invoice for $500 due Friday")); self.ok(say("How much does Garden & Stone owe me?"), "$500"); self.ok(say("How much does Maya Cole owe me?"), "$500")
    def test_owed_edge(self): self.ok(say("How much does Lund Dental owe me?"), "Nothing that I know of")
    def test_paid_normal(self):
        for s, w in (("I paid 45 dollars for lunch", "$45 for lunch"), ("I paid $15 for Figma yesterday", "$15 for Figma, yesterday"), ("I earned 300 from Garden and Stone", "$300 from Garden and Stone")): self.ok(say(s), w)
    def test_paid_edge(self):
        """a pattern that ends in free text has to run to the end of the sentence: "for lunch" was once heard as "for l" """
        import re; free = re.compile(r"\.\+\?\)(?:\((?!\?[:P]).*?\)\?|\(\?:(?:[^()]|\([^()]*\))*\)\?)*$")
        self.assertEqual([], [(t["name"], h.pattern[-60:]) for t in tools.TOOLS.values() for h in [*t["hear"], *tools.ALSO.get(t["name"], [])] if free.search(h.pattern)]); self.assertTrue(free.search(r"i paid (?P<a>\d+) for (?P<what>.+?)(?: (?P<when>today|on .+))?"))
    def test_list_with_meals_edge(self): store.put("list", {"title": "Shopping", "rows": [{"food": "flour", "qty": 500, "unit": "g"}], "status": "open"}, key="shopping"); self.ok(say("Add butter to the list"), "2 things"); self.ok(say("What's on my shopping list?"), "butter", "flour"); self.ok(say("Take flour off my shopping list"), "Still on it: butter"); self.assertEqual(1, len(store.find("list")))
