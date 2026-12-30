"""X18: one call from picking up to the work that follows. Invented people; nothing is recorded, nothing is sent."""
import datetime as dt, json
from unittest import mock
from core import context, store, tools_accounts as A, tools_call as K
from tests.catalog.kit import Case, get, run, say

WED = dt.datetime(2026, 12, 30, 10, 0).astimezone()                 # a Wednesday: "next Friday" can be the 1st or the 8th
class Call(Case):
    def setUp(self): super().setUp(); store.meta("folders", [str(self.w["folder"])])
    def test_X18_normal(self):
        r = self.ok(say("Start the call with Maya Cole"), "I record nothing"); k = r["card"]; self.assertEqual("Maya Cole (Garden & Stone)", k["with"]); self.assertTrue(any("blog" in x for x in k["ask"]), k); self.assertEqual("Proposal v2.md", k["offer"]["title"]); self.assertEqual("off", k["recording"])
        busy = [(e["start"], e["end"]) for e in get("event")]; self.assertEqual(4, len(k["free"])); self.assertIn("Send Maya the mobile preview", k["promised"]); self.assertTrue(k["papers"]); self.assertNotIn("Lund", json.dumps(r)); self.assertTrue(busy)
        day = (A._now() + dt.timedelta(9)).date(); said = f"{day:%B} {day.day}"
        self.assertEqual("Noted.", self.ok(say("Note: she wants a gallery page with twelve photos"))["say"]); self.ok(say(f"Note for the call: I will send the new preview by {said}")); self.ok(say("Note: maybe a shop next year")); self.assertEqual([], get("memory"), "a note on a call is not a memory")
        r = self.ok(say("Open the card for this call"), "gallery page"); self.assertEqual(3, len(r["card"]["lines"])); n = len(get("task")); r = self.ok(say("The call is over"), "nothing is sent", "gallery"); self.assertEqual(n, len(get("task")), "no task before his yes"); self.assertEqual("ended", store.get(r["call"]["id"])["status"])
        self.assertEqual(2, len(r["work"]), r["work"]); self.assertEqual(day.isoformat(), next(x for x in r["work"] if "preview" in x["title"])["due"][:10]); self.assertNotIn("shop", json.dumps(r["work"])); d = store.get(r["recap"]); self.assertEqual(("draft", False, "maya@garden.example"), (d["status"], d["sent"], d["to"])); self.assertIn("gallery page", d["body"]); self.assertLess(d["body"].index("Still open"), d["body"].index("shop"))
        r = self.ok(say("Yes")); T = [store.get(i) for i in r["tasks"]]; self.assertEqual(2, len(T)); self.assertTrue(any(t["due"][:10] == day.isoformat() for t in T), T); self.assertFalse(any("shop" in t["title"] for t in T)); q = store.get(r["draft"]); self.assertEqual(("draft", False), (q["status"], q["sent"])); self.assertNotIn("shop", q["body"])
        self.assertEqual([], [x for x in get("send") if x], "nothing left the house"); r = say("The call is over"); self.assertFalse(r["ok"]); self.assertIn("not on a call", r["say"])
    def test_X18_edge(self):
        with mock.patch.object(A, "_now", lambda: WED):
            self.ok(say("I am on the call with Maya Cole")); self.assertIn("Friday, January 1 or Friday, January 8", self.ok(say("Note: I will send the new prices next Friday"))["say"]); n = len(get("task")); r = say("End the call"); self.assertIn("Friday, January 1 or Friday, January 8", r["say"]); self.assertEqual([], r["work"]); self.assertEqual([], get("draft"), "nothing is written before the day is clear")
            r = self.ok(say("January 8")); self.assertEqual("2027-01-08", r["work"][0]["due"][:10]); self.assertIn("(Friday, January 8)", store.get(r["recap"])["body"]); self.assertEqual(n, len(get("task"))); r = self.ok(say("Yes")); self.assertEqual("2027-01-08", store.get(r["tasks"][0])["due"][:10])
    def test_X18_edge_later(self):
        """a client who wants to decide another day: no brief, no quote, no price; one task to ask again on the day they named"""
        with mock.patch.object(A, "_now", lambda: WED):
            self.ok(say("Start the call with Maya Cole")); self.ok(say("Note: she wants a gallery page")); self.ok(say("Note: she would like to talk it over and decide in February")); r = self.ok(say("The call is over"), "decide later"); self.assertEqual(["2027-02-01"], [x["due"] for x in r["work"]]); self.assertIn("gallery", " ".join(r["thoughts"]))
            r = self.ok(say("Yes"), "no brief, no quote"); self.assertEqual(1, len(r["tasks"])); self.assertIsNone(r["draft"]); self.assertEqual([], [b for b in get("brief") if b.get("type") == "project"]); self.assertFalse(any(d.get("price") for d in get("draft"))); self.assertFalse(any("gallery" in t["title"] for t in get("task")))
    def test_X18_edge_who(self):
        """two people of one name, a second call while one runs, the microphone, a note without a call"""
        r = say("Note for the call: she wants more photos"); self.assertFalse(r["ok"]); self.assertIn("not on a call", r["say"]); store.put("contact", {"name": "Maya Reed", "company": "Reed Bikes", "phone": "555-0109"}, client="reed"); store.put("call", {"title": "Call with Maya Reed", "text": "Hello."}, client="reed"); r = say("Start the call with Maya"); self.assertEqual([], [c for c in get("call") if c.get("status") == "live"]); self.assertIn("Maya Reed", r["say"])
        r = self.ok(say("Maya Reed"), "The card for Maya Reed"); self.assertNotIn("garden", json.dumps(r).lower()); r = say("Start the call with Maya Cole"); self.assertFalse(r["ok"]); self.assertIn("still on the call with Maya Reed", r["say"])
        r = self.ok(say("Record this call"), "recording is off"); self.assertEqual([], get("routine")); r = self.ok(say("The call is over"), "nothing down"); self.assertEqual([], r["work"]); self.assertEqual([], get("draft")); self.ok(say("Note: I like green tea")); self.assertEqual(1, len(get("memory")))
    def test_days(self):
        D = lambda s: [d.isoformat() for d, _ in K.days_of(s, WED)]
        for s, want in (("by Friday", ["2027-01-01"]), ("next Friday", ["2027-01-01", "2027-01-08"]), ("next Monday", ["2027-01-04"]), ("Monday or Tuesday", ["2027-01-04", "2027-01-05"]), ("by 3/4", ["2027-03-04", "2027-04-03"]), ("by 1/25", ["2027-01-25"]), ("by the 5th", ["2027-01-05"]), ("soon", [])): self.assertEqual(want, D(f"I will send it {s}."), s)
