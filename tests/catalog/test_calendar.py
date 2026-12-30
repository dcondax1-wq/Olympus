"""J181-J200: calendar and time. A fixed Wednesday, 6 January 2027, 10:00 in New York."""
import datetime as dt, os, time
from unittest import mock
from core import connections as C, store, tools_accounts as A
from tests.catalog.kit import Case, cal, run, say, get

class Day(Case):
    NOW = (2027, 1, 6, 10, 0)
    def setUp(self):
        old = os.environ.get("TZ"); os.environ["TZ"] = "America/New_York"; time.tzset(); self.addCleanup(lambda: (os.environ.pop("TZ") if old is None else os.environ.__setitem__("TZ", old), time.tzset()))
        super().setUp(); self.now = dt.datetime(*self.NOW).astimezone(); p = mock.patch.object(A, "_now", lambda: self.now); p.start(); self.addCleanup(p.stop)
        for e in get("event"): store.drop(e["id"])
    def t(self, h, m=0, day=0): return (dt.datetime(2027, 1, 6, h, m) + dt.timedelta(day)).astimezone()
    def at(self, iso): return dt.datetime.fromisoformat(iso).astimezone().strftime("%d %H:%M")

class Calendar(Day):
    def test_J181_normal(self):
        cal("Garden & Stone: website call", self.t(14)); cal("Garden & Stone: website call", self.t(14), source="google-calendar:agency", cal="Main"); cal("Gym", self.t(18, day=0)); cal("Tomorrow's thing", self.t(9, day=1))
        r = self.ok(say("Show today's schedule."), "2 appointments", "2:00 PM: Garden & Stone"); self.assertEqual(["Garden & Stone: website call", "Gym"], [e["title"] for e in r["events"]]); self.assertEqual(["Apple Calendar", "Google Calendar (agency)"], r["events"][0]["from"])
    def test_J181_edge(self):
        cal("Gym", self.t(18)); C.pulse("google-calendar:agency", read=1.0, ok=1.0, trouble={"kind": "expired", "say": "Sign in again."}); r = self.ok(say("Show today's schedule."), "1 appointment", "Google Calendar (agency) cannot be read right now"); self.assertEqual(1, len(r["missing"]))
    def test_J182_normal(self):
        cal("Client call", self.t(14)); cal("Client call", self.t(14), source="google-calendar:agency", cal="Main"); r = self.ok(say("Why is my client call listed twice."), "one appointment that two calendars show"); self.assertTrue(r["same"]); self.assertEqual(2, len(r["ids"])); self.assertEqual(1, len(A.between(self.now, self.t(23))))
    def test_J182_edge(self):
        cal("Client call", self.t(14)); cal("Dentist", self.t(14), source="google-calendar:personal", cal="Home"); r = self.ok(say("Why is my client call listed twice."), "two different appointments"); self.assertFalse(r["same"]); self.assertEqual(2, len(A.between(self.now, self.t(23))))
    def test_J183_normal(self):
        cal("Call", self.t(13), 60); cal("Review", self.t(15), 30); r = self.ok(say("Find 45 minutes this afternoon.")); self.assertEqual([("06 12:00", "06 13:00"), ("06 14:00", "06 15:00"), ("06 15:30", "06 18:00")], [(self.at(f["start"]), self.at(f["end"])) for f in r["free"]])
    def test_J183_edge(self):
        cal("Workshop", self.t(12), 160); cal("Call", self.t(15), 180); r = self.ok(say("Find 45 minutes this afternoon."), "No free 45 minutes"); self.assertEqual([], r["free"]); self.assertEqual("07 09:00", self.at(r["next"]))
    def test_J184_normal(self):
        e = cal("Garden & Stone: website call", self.t(14)); r = self.ok(say("Give me ten minutes before my call."), "1:50 PM"); t = store.get(r["task"]); self.assertEqual((e["id"], 10, 10, "06 13:50"), (t["event"], t["minutes"], t["before"], self.at(t["due"]))); self.assertIn("BEGIN:VEVENT", r["files"][0]["text"])
    def test_J184_edge(self):
        cal("Standup", self.t(13), 60); cal("Garden & Stone: website call", self.t(14)); r = self.ok(say("Give me ten minutes before my call about the website"), "right when it starts"); self.assertEqual("06 12:50", self.at(r["start"]))
    def test_J185_normal(self):
        cal("London partners", self.t(11, day=1), tz="Europe/London", place="London"); r = self.ok(say("When is this London meeting here."), "11:00 AM here", "4:00 PM in London"); self.assertNotIn("clocks change", r["say"])
    def test_J185_edge(self):
        a = dt.datetime(2027, 3, 18, 15, tzinfo=dt.UTC); cal("London partners", a, tz="Europe/London"); self.ok(say("When is this London meeting here."), "11:00 AM here", "3:00 PM in London", "4 hours ahead that day, not 5")
    def test_J186_normal(self):
        for i in range(4): a = dt.datetime(2027, 2, 2 + 7 * i, 9).astimezone(); cal("Weekly check-in", a, uid="wk", origin=a.isoformat())
        cal("Weekly check-in", self.t(9, day=1), uid="wk", origin=self.t(9, day=1).isoformat()); r = self.ok(say("Show every weekly check-in next month."), "4 dates"); self.assertEqual(["02", "09", "16", "23"], [d["start"][8:10] for d in r["dates"]])
    def test_J186_edge(self):
        for i in range(4): a = dt.datetime(2027, 2, 2 + 7 * i, 9).astimezone(); cal("Weekly check-in", a, uid="wk", origin=a.isoformat(), status="cancelled" if i == 2 else "confirmed")
        r = self.ok(say("Show every weekly check-in next month."), "3 dates", "Cancelled: Tuesday, February 16"); self.assertEqual(3, len(r["dates"]))
    def test_J187_normal(self):
        cal("Trade fair", "2027-01-07"); cal("Call", self.t(9, day=1)); r = self.ok(say("What is on my calendar tomorrow."), "All day: Trade fair", "9:00 AM: Call"); self.assertEqual("2027-01-07", r["events"][0]["start"])
    def test_J187_edge(self):
        cal("Trade fair", "2027-01-07", tz="Asia/Tokyo"); r = self.ok(say("What is on my calendar tomorrow.")); self.assertEqual(["Trade fair"], [e["title"] for e in r["events"]]); self.assertEqual([], say("What is on my calendar today.")["events"])
    def test_J188_normal(self):
        cal("Garden & Stone: website call", self.t(14)); r = self.ok(say("Find three options for Maya."), "Maya Cole", "nothing is sent"); self.assertEqual(3, len({t[:10] for t in r["times"]})); d = store.get(r["draft"]); self.assertEqual("maya@garden.example", d["to"]); self.assertIn("Would one of these work", d["body"])
    def test_J188_edge(self): cal("Garden & Stone: website call", self.t(14)); self.ok(say("Find three options for Maya."), "cannot see their calendar")
    def test_J189_normal(self):
        cal("Visit Lund Dental", self.t(13), 60, place="12 Oak St"); cal("Garden & Stone", self.t(14, 5), place="4 Mill Rd"); r = self.ok(say("Leave time between these appointments."), "5 minutes; 30 would be better", "rule of thumb"); self.assertEqual(30, r["pairs"][0]["want"])
    def test_J189_edge(self):
        cal("Visit Lund Dental", self.t(13), 60, place="12 Oak St"); cal("Garden & Stone", self.t(14)); r = self.ok(say("Leave time between these appointments."), "I do not know where Garden & Stone is"); self.assertEqual(10, r["pairs"][0]["want"])
    def test_J190_normal(self):
        cal("Workshop", self.t(13), 120); cal("Client call", self.t(14), 30); r = self.ok(say("Explain why I'm double booked."), "Workshop (1:00 PM to 3:00 PM) and Client call (2:00 PM to 2:30 PM) overlap", "would fit"); self.assertEqual(1, len(r["real"]))
    def test_J190_edge(self):
        cal("Focus hold", self.t(13), 120, busy=False); cal("Client call", self.t(14), 30); r = self.ok(say("Explain why I'm double booked."), "marked free", "no real clash"); self.assertEqual([], r["real"])
    def test_J191_normal(self):
        self.ok(say("Keep the morning clear for research."), "nothing in the morning"); self.assertTrue(all(dt.datetime.fromtimestamp(a).hour >= 12 for a, _ in A.free(30, 7))); self.boot(); self.assertTrue(get("rule", part="morning", on=True))
    def test_J191_edge(self): e = cal("Standup", self.t(9, day=1)); r = self.ok(say("Keep the morning clear for research."), "Standup on Thursday, January 7, 9:00 AM is already there", "left it alone"); self.assertEqual(e["start"], store.get(e["id"])["start"])

class Week(Day):
    def setUp(self):
        super().setUp(); C.pulse("apple-calendar", read=time.time())
        for t in get("task"): store.drop(t["id"])
    def task(self, title, due="", **m): return store.put("task", {"title": title, "status": "open", "due": due, **m})
    def test_J192_normal(self):
        cal("Workshop", self.t(10), 240); a = self.task("Write the offer", "2027-01-06", minutes=60); b = self.task("Edit the photos", "2027-01-08", minutes=120); r = self.ok(say("Fit these tasks into the week."), "2 of 2 tasks fit"); B = {x["task"]: x for x in r["blocks"]}; self.assertEqual("06 14:15", self.at(B[a["id"]]["start"])); self.assertNotIn("planned", store.get(b["id"]))
        k = self.ok(say("do the plan"), "Kept: 2 planned"); self.assertEqual(B[b["id"]]["start"], store.get(b["id"])["planned"]); self.assertIn("Edit the photos", k["files"][0]["text"])
    def test_J192_edge(self):
        for i in range(5): self.task(f"Big job {i}", "2027-01-08", minutes=420)
        r = self.ok(say("Fit these tasks into the week."), "do not fit"); self.assertEqual(5, len(r["blocks"]) + len(r["left"])); self.assertGreaterEqual(len(r["left"]), 2); self.assertGreater(r["work"], r["free"])
    def test_J193_normal(self):
        cal("Workshop", self.t(9, day=1), 420); self.task("Rebuild the page", "2027-01-07", minutes=300); r = self.ok(say("What is unrealistic about this plan."), "Thursday, January 7 has 5 hours of work and 2 hours free"); self.assertEqual(1, len(r["over"]))
    def test_J193_edge(self): t = self.task("Rebuild the page", "2027-01-07"); r = self.ok(say("What is unrealistic about this plan."), "No length yet", "Rebuild the page"); self.assertEqual([t["id"]], r["no_length"])
    def test_J194_normal(self):
        cal("Garden & Stone: website call", self.t(14, day=1), uid="g"); p = say("Give me ten minutes before my call."); cal("Garden & Stone: website call", self.t(16, day=2), uid="g", updated=5); t = store.get(p["task"]); self.assertEqual(("08 15:50", "08 15:50"), (self.at(t["due"]), self.at(t["remind"])))
        self.ok(say("My meeting was moved."), "from Thursday, January 7, 2:00 PM to Friday, January 8, 4:00 PM", "Moved along: Prepare")
    def test_J194_edge(self):
        cal("Garden & Stone: website call", self.t(14, day=1), uid="g", updated=9); p = say("Give me ten minutes before my call."); cal("Garden & Stone: website call", self.t(9, day=1), uid="g", source="google-calendar:agency", cal="Main", updated=2)
        self.assertEqual("07 13:50", self.at(store.get(p["task"])["due"])); self.ok(say("My meeting was moved."), "still says", "Thursday, January 7, 2:00 PM")
    def test_J195_normal(self):
        cal("Garden & Stone: website call", self.t(14, day=1)); p = say("Give me ten minutes before my call."); store.put("task", {"notes": "Bring the old logo"}, id=p["task"]); self.ok(say("Cancel the preparation reminder."), "is gone"); t = store.get(p["task"]); self.assertEqual(("", "done", "Bring the old logo"), (t["remind"], t["status"], t["notes"]))
    def test_J195_edge(self):
        for i in (1, 8): a = self.t(9, day=i); e = cal("Weekly check-in", a, uid="wk", origin=a.isoformat()); store.put("task", {"title": "Prepare", "status": "open", "event": e["id"], "before": 10, "due": A._iso(a.timestamp() - 600), "remind": A._iso(a.timestamp() - 600)}, key=str(i))
        r = self.ok(say("Cancel the preparation reminder."), "Thursday, January 7", "1 other reminder stays"); self.assertEqual(1, len([t for t in get("task") if t.get("remind")])); self.assertNotEqual("done", next(t for t in get("task") if t["id"] != r["task"])["status"])
    def test_J196_normal(self):
        store.put("task", {"title": "Collect the photos", "status": "open"}, client="garden", key="c"); r = self.ok(say("Prepare a project kickoff."), "Garden site: project kickoff", "Maya Cole", "I invite nobody"); self.assertEqual("Work", r["calendar"]); self.assertIn("Open: Collect the photos", r["agenda"]); self.assertTrue(r["start"]); self.assertEqual("draft", store.get(r["draft"])["status"])
    def test_J196_edge(self):
        store.put("contact", {"name": "Sam Reed", "email": "sam@agency.example"}, key="sam"); store.put("project", {"team": [{"name": "Sam Reed", "email": "sam@agncy.example"}]}, id=self.w["project"]["id"]); r = self.ok(say("Prepare a project kickoff."), "Not added, please check", "sam@agncy.example", "sam@agency.example"); self.assertNotIn("Sam Reed", [p["name"] for p in r["people"]])
    def test_J197_normal(self):
        self.ok(say("Use my business calendar."), "prepared for Work (Apple Calendar)"); self.boot(); self.assertEqual("Work", say("Prepare a project kickoff.")["calendar"])
    def test_J197_edge(self):
        C.pulse("google-calendar:agency", read=time.time(), calendars={"w": "Work"}); r = say("Use my business calendar."); self.assertFalse(r["ok"]); self.assertEqual(2, len(r["options"])); self.assertIn("Google Calendar (agency)", r["say"]); self.assertEqual([], get("rule"))
    def test_J198_normal(self):
        self.now = dt.datetime(2027, 1, 6, 15).astimezone(); a = self.task("Write the offer", "2027-01-06", minutes=120); b = self.task("Sort the photos", "2027-01-06", minutes=120); r = self.ok(say("I lost two hours today."), "Today still: Write the offer", "Has to move to Thursday, January 7: Sort the photos"); self.assertEqual("2027-01-06", store.get(b["id"])["due"])
        say("do the plan"); self.assertEqual(("2027-01-06", "2027-01-07"), (store.get(a["id"])["due"], store.get(b["id"])["due"]))
    def test_J198_edge(self):
        self.now = dt.datetime(2027, 1, 6, 16).astimezone(); h = self.task("File the tax form", "2027-01-06", minutes=90, hard=True); s = self.task("Sort the photos", "2027-01-06", minutes=60); r = self.ok(say("I lost two hours today."), "Today still: File the tax form"); self.assertEqual([s["id"]], [m["task"] for m in r["moves"]]); store.put("task", {"minutes": 300}, id=h["id"]); r = self.ok(say("I lost two hours today."), "Cannot move and does not fit: File the tax form"); self.assertNotIn(h["id"], [m["task"] for m in r["moves"]])
    def test_J199_normal(self):
        real = time.time; old = real() - 3 * 86400
        with mock.patch.object(time, "time", lambda: old): cal("Garden & Stone: website call", self.t(14, day=1), uid="g"); cal("Demo", self.t(9, day=2), uid="d")
        with mock.patch.object(A, "_now", lambda: dt.datetime.now().astimezone()): cal("Garden & Stone: website call", self.t(16, day=1), uid="g", updated=5); cal("Demo", self.t(9, day=2), uid="d", updated=6, status="cancelled"); r = self.ok(say("What changed since yesterday."), "Moved: Garden & Stone", "Cancelled: Demo"); self.assertEqual({"moved", "cancelled"}, {c["what"] for c in r["changes"]})
    def test_J199_edge(self):
        real = time.time; old = real() - 3 * 86400
        with mock.patch.object(time, "time", lambda: old): cal("Garden & Stone: website call", self.t(14, day=1), uid="g")
        with mock.patch.object(A, "_now", lambda: dt.datetime.now().astimezone()): cal("Garden & Stone: website call", self.t(14, day=1), uid="g", updated=9, link="https://new.example"); r = self.ok(say("What changed since yesterday."), "Nothing in your calendar changed"); self.assertEqual([], r["changes"])
    def test_J200_normal(self):
        cal("Garden & Stone: website call", self.t(9, day=-1), 60); cal("Lund Dental visit", self.t(13, day=-1), 90); cal("Later", self.t(15), 60); r = self.ok(say("How much time went to meetings."), "2 hours 30 minutes in 2 meetings", "Garden & Stone: 1 hour"); self.assertEqual(150, r["minutes"])
    def test_J200_edge(self):
        for s in ("apple-calendar", "google-calendar:agency"): cal("Garden & Stone: website call", self.t(9, day=-1), 60, source=s)
        cal("Side talk", self.t(9, 30, day=-1), 60); r = self.ok(say("How much time went to meetings.")); self.assertEqual((90, 2), (r["minutes"], r["count"]))
