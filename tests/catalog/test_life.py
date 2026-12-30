"""Daily life (J585-J600): tomorrow, a time for everybody, renewals, trips, food, chores, returns, service, goals, the end of the day, an outing. python3 -m unittest tests.catalog.test_life"""
import datetime as dt, os, time, zoneinfo
from unittest import mock
from core import context, missions, planner, store, tools, tools_accounts as A, tools_life as L, tools_mac, tools_watch
from core.tools import Refused
from tests.catalog.kit import NOW, Case, cal, get, run, say

DAY = 86400; TODAY = dt.date.today
def task(title, **d): return store.put("task", {"title": title, "status": "open", "due": "", "why": "", "room": "", **d})
def coming(i): t = TODAY(); return t + dt.timedelta((i - t.weekday() - 1) % 7 + 1)
class Life(Case):
    def clock(self, *t): self.now = dt.datetime(*t).astimezone(); p = mock.patch.object(A, "_now", lambda: self.now); p.start(); self.addCleanup(p.stop)
    def told(self, lvl="tell"): return [l["what"] for l in store.logs(limit=1000) if l["level"] == lvl]
    def at(self, d, h, m=0): return dt.datetime.combine(d, dt.time(h, m)).astimezone()

    def test_J585_normal(self):
        d = TODAY() + dt.timedelta(1); cal("Team call", self.at(d, 10), 60); a = task("Write the offer", minutes=120, due=self.at(d, 18).isoformat()); r = self.ok(say("Plan tomorrow."), "Write the offer (first part)", "do the plan"); B = r["blocks"]; self.assertIn(a["id"], [b["task"] for b in B]); self.assertLessEqual(sum(b["minutes"] for b in B), 270); x, y = self.at(d, 10).timestamp(), self.at(d, 11).timestamp()
        for b in B: s, e = (dt.datetime.fromisoformat(b[k]).timestamp() for k in ("start", "end")); self.assertTrue(e <= x or s >= y, b)
        self.ok(say("do the plan")); self.assertTrue(store.get(a["id"])["planned"].startswith(str(d)))
    def test_J585_edge(self): d = TODAY() + dt.timedelta(1); a, b = cal("Team call", self.at(d, 10), 60), cal("Bank", self.at(d, 10, 30), 60); r = self.ok(say("Plan tomorrow."), "Careful", "overlap"); self.assertEqual(1, len(r["overlap"])); self.assertTrue(all(dt.datetime.fromisoformat(x["start"]).hour != 10 for x in r["blocks"]))

    def test_J586_normal(self): self.clock(2027, 2, 1, 9, 0); self.ok(say("Maya Cole lives in Lisbon"), "Lisbon"); r = self.ok(say("Find a time with Maya Cole next week for 30 minutes."), "Lisbon"); self.assertTrue(r["times"]); [self.assertTrue(9 <= dt.datetime.fromisoformat(x["Maya Cole"]).hour < 17) for x in r["there"]]; [self.assertEqual(dt.datetime.fromisoformat(a), dt.datetime.fromisoformat(x["Maya Cole"])) for a, x in zip(r["times"], r["there"])]
    def test_J586_edge(self):
        old = os.environ.get("TZ"); os.environ["TZ"] = "America/New_York"; time.tzset(); self.addCleanup(lambda: (os.environ.pop("TZ", None) if old is None else os.environ.__setitem__("TZ", old), time.tzset()))
        self.clock(2027, 3, 10, 9, 0); say("Maya Cole lives in Lisbon"); r = self.ok(say("Find a time with Maya Cole next week for 30 minutes."), "clocks change in between"); self.assertTrue(r["clocks_change"]); a, b = dt.datetime.fromisoformat(r["times"][0]), dt.datetime.fromisoformat(r["there"][0]["Maya Cole"]); self.assertEqual(4, (b.utcoffset() - a.utcoffset()).total_seconds() / 3600, "four hours in that week, not five")

    def test_J587_normal(self): r = self.ok(say("Prepare me for my next meeting.")); self.work(); m = store.get(r["mission"]["id"] if isinstance(r["mission"], dict) else r["mission"]); b = get("brief")[0]; self.assertIn("mobile preview", b["text"]); self.assertEqual("done", m["status"])
    def test_J587_edge(self): store.put("event", {"status": "cancelled"}, id=self.w["meeting"]["id"]); r = say("Prepare me for my next meeting with Maya."); self.assertFalse(r["ok"]); self.assertIn("cancelled", r["say"]); self.assertEqual([], get("brief"))

    def test_J588_normal(self): self.ok(say("Start a focus session for 25 minutes.")); missions.tell("Two new leads."); missions.tell("A draft is ready."); self.assertEqual([], self.told()); L.breaks(); self.assertEqual([], self.told()); self.ok(say("stop focus")); L.breaks(); L.breaks(); self.assertEqual(1, len(self.told())); self.assertIn("Two new leads; A draft is ready", self.told()[0])
    def test_J588_edge(self): say("Start a focus session for 25 minutes."); missions.tell("Your call starts in 5 minutes.", urgent=True); self.assertEqual(["Your call starts in 5 minutes."], self.told()); say("stop focus"); L.breaks(); self.assertEqual(1, len(self.told()), "it is not told twice")

    def late(self): self.clock(2027, 2, 2, 13, 0); [store.drop(e["id"]) for e in get("event")]; [store.drop(t["id"]) for t in get("task")]; d = dt.date(2027, 2, 2); self.e = cal("Studio visit", self.at(d, 14), 60); self.t = store.put("task", {"title": "Send the offer", "status": "open", "due": self.at(d, 16).isoformat(), "minutes": 60, "hard": False, "why": "", "room": ""}); return d
    def test_J589_normal(self): self.late(); r = self.ok(say("My 2 o'clock is running 45 minutes late, replan my day."), "Studio visit then ends about 3:45 PM", "Send the offer at"); s = dt.datetime.fromisoformat(r["blocks"][0]["start"]); self.assertTrue(s.hour == 13 or (s.hour, s.minute) >= (15, 45)); self.assertEqual([], r["hit"])
    def test_J589_edge(self): d = self.late(); store.put("event", {"with": ["Maya Cole"]}, id=cal("Client call", self.at(d, 15, 30), 30)["id"]); hard = store.put("task", {"title": "File the form", "status": "open", "due": self.at(d, 15).isoformat(), "minutes": 180, "hard": True, "why": "", "room": ""}); r = self.ok(say("The studio visit is running 45 minutes late, replan my day."), "Client call at 3:30 PM is hit", "I do not move it", "Cannot move and does not fit: File the form"); self.assertEqual([hard["id"]], r["stuck"]); self.assertEqual(1, len(r["hit"]))

    def pay(self, text, days, cents): store.put("payment", {"date": str(TODAY() - dt.timedelta(days)), "text": text, "cents": -cents, "currency": "USD", "account": "bank", "status": "settled"}, key=f"{text}{days}")
    def test_J590_normal(self): store.put("subscription", {"title": "Figma", "payee": "figma", "cents": 1500, "currency": "USD", "every": "month", "next": str(TODAY() - dt.timedelta(20)), "status": "on"}, key="figma"); store.put("subscription", {"title": "Domain", "payee": "domain", "cents": 2000, "currency": "USD", "every": "year", "next": str(TODAY() + dt.timedelta(12)), "status": "on"}, key="domain"); r = self.ok(say("Which subscriptions renew soon?"), "Figma", "$15", "Domain", "$35 in all"); self.assertEqual([str(L.add(TODAY() - dt.timedelta(20), "month")), str(TODAY() + dt.timedelta(12))], [x["day"] for x in sorted(r["items"], key=lambda x: x["title"] == "Domain")])
    def test_J590_edge(self): self.ok(say(f"My Notely trial ends {TODAY() + dt.timedelta(9)}, then $12 a month"), "$12 a month"); store.put("subscription", {"since": str(TODAY() - dt.timedelta(5))}, id=get("subscription")[0]["id"]); self.pay("NOTELY INC", 2, 1200); r = self.ok(say("Which subscriptions renew soon?"), "charged $12", "though the trial ran until"); self.assertEqual(1, len(r["early"])); self.assertFalse(r["items"][0]["trial"]); self.assertEqual(str(L.add(TODAY() - dt.timedelta(2), "month")), r["items"][0]["day"])

    def flight(self, days=6): d = TODAY() + dt.timedelta(days); return store.put("event", {"start": self.at(d, 15).isoformat(), "end": self.at(d, 20).isoformat(), "title": "Flight TP 218 to Lisbon", "status": "confirmed", "busy": True, "day": False, "place": ""}, key="flight")
    def test_J591_normal(self): e = self.flight(); r = self.ok(say("Make a packing list for Lisbon."), "ID or passport", "Check in online", "two nights"); go = dt.datetime.fromisoformat(e["start"]); due = {t["before"]: dt.datetime.fromisoformat(t["due"]) for t in r["items"]}; self.assertEqual(go - dt.timedelta(hours=24), due[24]); self.assertEqual(go - dt.timedelta(hours=3), due[3]); self.assertEqual(sorted(due.values()), [due[h] for h in sorted(due, reverse=True)])
    def test_J591_edge(self): e = self.flight(); r = say("Make a packing list for Lisbon."); d = TODAY() + dt.timedelta(8); store.put("task", {"status": "done"}, id=r["items"][0]["id"]); was = store.get(r["items"][0]["id"])["due"]; store.put("event", {"start": self.at(d, 9).isoformat(), "end": self.at(d, 14).isoformat()}, id=e["id"]); L.trips(); L.trips(); self.assertEqual(1, len(self.told())); self.assertIn("I moved 4 steps", self.told()[0]); t = next(t for t in get("task") if t.get("before") == 24); self.assertEqual(self.at(d, 9) - dt.timedelta(hours=24), dt.datetime.fromisoformat(t["due"])); self.assertEqual(was, store.get(r["items"][0]["id"])["due"], "what is done stays")

    def test_J592_normal(self): r = self.ok(say("What can I cook with eggs, rice and spinach?"), "omelette", "you miss"); self.assertEqual("Spinach omelette", r["meals"][0]); self.assertEqual(["cheese"], r["missing"]["Spinach omelette"]); self.assertNotIn("egg", r["missing"].get("Fried rice with egg", []))
    def test_J592_edge(self): self.ok(say("remember that I am allergic to peanuts")); r = self.ok(say("What can I cook with noodles, carrots and peanut butter?")); self.assertNotIn("Peanut noodles", r["meals"]); self.assertIn("Peanut noodles", r["left_out"]); r = self.ok(say("What can I cook with eggs, rice and spinach, without dairy?")); self.assertIn("Spinach omelette", r["left_out"])

    def test_J593_normal(self): r = self.ok(say("Split the chores dishes 40 minutes, vacuum 30 minutes, laundry 30 minutes and trash 10 minutes between Sam, Alex and me"), "Sam", "Alex", "You"); self.assertLessEqual(max(r["minutes"].values()) - min(r["minutes"].values()), 10); self.assertEqual(4, sum(len(v) for v in r["split"].values())); mine = r["split"]["You"]; self.assertEqual(set(mine), {t["title"] for t in get("task") if t["why"].startswith("Chores")})
    def test_J593_edge(self): self.test_J593_normal(); r = self.ok(say("Split the chores, Alex is away this week"), "Alex is away and gets none"); self.assertEqual({"Sam", "You"}, set(r["split"])); self.assertEqual(4, sum(len(v) for v in r["split"].values()))

    def test_J594_normal(self): d = TODAY() - dt.timedelta(10); f = store.put("file", {"title": "Receipt desk lamp.txt", "path": "/x/r.txt", "text": f"Desk lamp, paid {d}"}); r = self.ok(say("Track the return of the lamp, 30 days"), "Receipt desk lamp", "three days before"); self.assertEqual(str(d + dt.timedelta(30)), r["until"]); self.assertEqual(str(d + dt.timedelta(27)), r["task"]["due"][:10]); self.assertIn(f["id"], [x["id"] for x in store.linked(r["task"]["id"])])
    def test_J594_edge(self): r = say("Track the return of the lamp, 30 days"); self.assertEqual("which", r["kind"]); self.assertIn("When did you buy", r["say"]); self.assertEqual([], get("return")); d = TODAY() - dt.timedelta(3); r = self.ok(say(str(d))); self.assertEqual(str(d + dt.timedelta(30)), r["until"])

    def test_J595_normal(self): self.ok(say("I have 100 g rice and 2 onions in the pantry")); store.put("meals", {"title": "Meals", "meals": [{"name": "a", "needs": [["rice", 200, "g"], ["onion", 1, ""]]}, {"name": "b", "needs": [["rice", 200, "g"], ["tomato", 1, "can"]]}], "status": "proposed"}, key="meals"); r = self.ok(say("Make a shopping list from my meal plan."), "300 g rice", "1 can tomato"); self.assertEqual({("rice", 300, "g"), ("tomato", 1, "can")}, {(x["food"], x["qty"], x["unit"]) for x in r["rows"]})
    def test_J595_edge(self): store.put("meals", {"title": "Meals", "meals": [{"name": "a", "needs": [["flour", 300, "g"]]}, {"name": "b", "needs": [["flour", 2, "cup"]]}], "status": "proposed"}, key="meals"); r = self.ok(say("Make a shopping list from my meal plan."), "I do not add those up"); self.assertEqual(2, len(r["rows"])); self.assertEqual(["flour"], r["apart"])

    def test_J596_normal(self): d = TODAY() - dt.timedelta(100); f = store.put("file", {"title": "Boiler manual.txt", "path": "/x/b.txt", "text": "Safety first.\nThe boiler has to be serviced every 12 months by a professional."}); r = self.ok(say(f"Plan the next service for the boiler, last {d}"), "every 12 months", "Boiler manual"); self.assertEqual(str(L.add(d, "month", 12)), r["next"]); self.assertEqual(r["next"], r["task"]["due"][:10]); self.assertIn(f["id"], [x["id"] for x in store.linked(r["task"]["id"])])
    def test_J596_edge(self): r = say("Plan the next service for the boiler"); self.assertEqual("which", r["kind"]); self.assertIn("How often", r["say"]); self.assertEqual([], get("service")); r = self.ok(say("every 6 months"), "count from today"); self.assertEqual(str(L.add(TODAY(), "month", 6)), r["next"])

    def goal(self): d = TODAY() + dt.timedelta(28); say(f"My goal is to sign eight clients by {d}"); say("Turn this goal into a weekly plan."); return get("goal")[0]
    def test_J597_normal(self): self.goal(); say("I have 3 for the goal"); r = self.ok(say("How is my goal going?"), "3 of 8", "on the way", "Next: 4 by"); self.assertFalse(r["stale"])
    def test_J597_edge(self):
        g = self.goal()
        for x in get("target", goal=g["id"])[:]: store.put("target", {"due": str(dt.date.fromisoformat(x["due"]) - dt.timedelta(15))}, id=x["id"])
        with store.db() as c: c.execute("UPDATE records SET made=made-?, at=at-? WHERE kind='goal'", (15 * DAY, 15 * DAY))
        r = self.ok(say("How is my goal going?"), "never told me a number", "4 behind", "how many do you have?"); self.assertTrue(r["stale"]); self.assertEqual(2, len(r["missed"]))

    def test_J598_normal(self): r = self.ok(say("Brief me.")); self.work(); r = self.ok(run("day_brief")); self.assertEqual("Send Maya the mobile preview", r["first"]["title"]); self.assertIn("Dentist", r["say"]); [self.assertTrue(x["from"], x) for x in r["rows"]]
    def test_J598_edge(self):
        with mock.patch.object(A, "_need_calendar", side_effect=Refused("No calendar is connected.", "not_ready")): r = self.ok(say("Brief me on today"), "calendar is not connected", "Send Maya"); self.assertNotIn("no appointments", r["say"].lower())

    def test_J599_normal(self): t = task("Answer the bank", due=NOW(hours=-1)); d = store.put("draft", {"title": "Offer for Cedar", "text": "x", "status": "draft"}); r = self.ok(say("Close the workday."), "The day is closed", "Answer the bank", "Offer for Cedar", "first"); self.assertEqual(([t["id"]], [d["id"]]), (r["open"], r["drafts"])); self.assertTrue(get("handoff")); self.assertTrue(r["closed"])
    def test_J599_edge(self):
        d = store.put("draft", {"title": "Offer for Cedar", "text": "old", "pending": "new words", "status": "unsaved"}); real = store.put
        def full(kind, *a, **k):
            if kind == "draft": raise OSError("database or disk is full")
            return real(kind, *a, **k)
        with mock.patch.object(store, "put", full): r = self.ok(say("Close the workday."), "Not closed yet", "Offer for Cedar could not be saved", "disk is full")
        self.assertFalse(r["closed"]); self.assertEqual("unsaved", store.get(d["id"])["status"]); r = self.ok(say("Close the workday."), "The day is closed"); self.assertEqual("new words", store.get(d["id"])["text"])

    MAP = [{"name": "Art House", "kind": "museum", "hours": "Tu-Su 10:00-17:00; PH off", "checked": "2026-10-01", "url": ""}, {"name": "City Garden", "kind": "garden", "hours": "Mo-Fr 08:00-12:00", "checked": "", "url": ""}, {"name": "Old Mill", "kind": "museum", "hours": "sunrise-sunset", "checked": "", "url": ""}]
    def out(self, s):
        with mock.patch.object(L, "places", lambda w: self.MAP): return self.ok(say(s))
    def test_J600_normal(self): r = self.out("Plan an outing in Portland on Saturday afternoon."); self.assertEqual(["Art House"], [p["name"] for p in r["options"]]); self.assertEqual([["13:00", "17:00"]], [list(p["stay"]) for p in r["options"]]); self.assertEqual((["Old Mill"], ["City Garden"]), (r["unsure"], r["closed"])); self.assertIn("checked 2026-10-01", r["say"])
    def test_J600_edge(self):
        with mock.patch.object(L, "holiday", lambda d: "Independence Day"): r = self.out("Plan an outing in Portland on Saturday afternoon."); self.assertEqual([], r["options"]); self.assertIn("Independence Day", r["say"]); self.assertIn("Art House", r["closed"])
        self.assertEqual([("09:00", "12:00")], L.hours("Mo-We,Fr 09:00-12:00", dt.date(2027, 1, 8))); self.assertEqual([], L.hours("Mo-We,Fr 09:00-12:00", dt.date(2027, 1, 7))); self.assertIsNone(L.hours("Jan-Mar 09:00-12:00", dt.date(2027, 1, 7)))


if __name__ == "__main__": import unittest; unittest.main()
