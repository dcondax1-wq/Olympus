"""What to do and when (J341-J360): ranking, today, launch steps, blockers, errands, room, goals, closing, review day. python3 -m unittest tests.catalog.test_productivity"""
import datetime as dt, json, time
from unittest import mock
from tests.catalog.kit import NOW, Case, cal, get, run, say
from core import context, missions, store, tools, tools_accounts as A, tools_work as W

DAY = 86400
def task(title, **d): c, s = d.pop("client", ""), d.pop("source", "said"); return store.put("task", {"title": title, "status": "open", "due": "", "why": "", "room": "", **d}, client=c, source=s)
def at(d, h=10): return dt.datetime.combine(d, dt.time(h))
def coming(i): t = dt.date.today(); return t + dt.timedelta((i - t.weekday() - 1) % 7 + 1)


class Work(Case):
    def test_J341_normal(self): t = task("Send the invoice", due=NOW(hours=-3), room="money"); task("Read a book"); r = self.ok(say("What should I finish first."), "late since", "money"); self.assertEqual(t["id"], r["first"]); self.assertEqual("Read a book", r["items"][-1]["title"])
    def test_J341_edge(self): t = task("Print the flyer", due=NOW(hours=2), client="garden"); self.ok(say("Print the flyer needs the logo first"), "logo first"); r = self.ok(say("What should I finish first."), "Print the flyer is the most urgent", "logo is missing", "Start with"); self.assertEqual(t["id"], r["blocked"]); self.assertNotEqual(t["id"], r["first"])

    def test_J342_normal(self): task("Build the whole shop", minutes=5000); task("Answer the bank", minutes=5, due=NOW(hours=-1)); r = self.ok(say("Show only what I can do today."), "free time", "Too long for today"); T = [t["title"] for t in r["items"]]; self.assertIn("Answer the bank", T) if r["free"] else None; self.assertNotIn("Build the whole shop", T)
    def test_J342_edge(self): self.ok(say("Send Maya the mobile preview waits for Maya Cole"), "waits for"); r = self.ok(say("Show only what I can do today."), "Left out", "waits for Maya Cole"); self.assertNotIn("Send Maya the mobile preview", [t["title"] for t in r["items"]])

    def test_J343_normal(self): store.put("note", {"title": "A video for the garden page", "text": "x"}, client="garden"); n = get("note")[0]; context.keep(things=[{"id": n["id"], "kind": "note", "title": n["title"]}]); r = self.ok(say("Add this idea to tomorrow."), "A video for the garden page"); t = store.get(r["task"]["id"]); self.assertEqual((dt.date.today() + dt.timedelta(1)).isoformat(), t["due"][:10]); self.assertIn(n["id"], [x["id"] for x in store.linked(t["id"])])
    def test_J343_edge(self): self.test_J343_normal(); n = len(get("task")); context.keep(things=[{"id": get("note")[0]["id"], "kind": "note", "title": "x"}]); r = self.ok(say("Add this idea to Friday."), "already on your list"); self.assertEqual(n, len(get("task"))); self.assertEqual(4, dt.date.fromisoformat(store.get(r["task"]["id"])["due"][:10]).weekday())

    def test_J344_normal(self): store.put("project", {"launch": (dt.date.today() + dt.timedelta(20)).isoformat()}, id=self.w["project"]["id"]); r = self.ok(say("Break this launch into steps."), "Launch Garden site", "7 steps"); L = r["items"]; self.assertTrue(all(t["done_when"] for t in L)); self.assertEqual([[], *[[t["id"]] for t in L[:-1]]], [t["after"] for t in L]); self.assertEqual(sorted(t["due"] for t in L), [t["due"] for t in L]); self.assertEqual((dt.date.today() + dt.timedelta(20)).isoformat(), L[5]["due"][:10])
    def test_J344_edge(self):
        for i, d in enumerate((20, 27)): store.put("call", {"title": f"Call {i}", "text": f"The launch is on {(dt.date.today() + dt.timedelta(d)).isoformat()}.", "at": NOW()}, client="garden")
        store.put("decision", {"title": f"The site goes live on {(dt.date.today() + dt.timedelta(27)).isoformat()}", "why": ""}, client="garden"); store.put("event", {"title": "Garden launch", "start": NOW(days=20), "end": NOW(days=20, hours=1), "status": "confirmed"}, client="garden"); r = self.ok(say("Break this launch into steps."), "disagree", "Which one"); self.assertFalse(r["dated"]); self.assertEqual([""] * 7, [t["due"] for t in r["items"]]); r = self.ok(say("the second one")); self.assertTrue(r["dated"]); self.assertEqual(7, len([t for t in get("task") if t.get("nr")]), "the same seven, now with dates")

    def test_J345_normal(self): a, b = task("Get the photos", project=self.w["project"]["id"], waits="Maya Cole"), None; b = task("Build the gallery", project=self.w["project"]["id"], after=[a["id"]], due=NOW(days=1)); say("open project garden"); r = self.ok(say("Why is this project blocked."), "first Get the photos", "Maya Cole's turn", "After that: Build the gallery"); self.assertEqual((a["id"], "Maya Cole"), (r["first"], r["owner"]))
    def test_J345_edge(self):
        a, b = task("Gallery", project=self.w["project"]["id"]), task("Photos", project=self.w["project"]["id"]); self.ok(say("Gallery comes after Photos")); self.ok(say("Photos comes after Gallery"), "circle"); say("open project garden"); r = self.ok(say("Why is this project blocked."), "wait for each other"); self.assertEqual({a["id"], b["id"]}, set(r["circle"])); store.put("task", {"after": []}, id=b["id"]); store.put("task", {"after": [a["id"]]}, id=a["id"]); self.ok(say("Why is this project blocked."), "waits for itself")

    def test_J346_normal(self): a = task("Call the printer", due=NOW(days=3), source="call:7"); b = task("Call the printer about the flyer", due=NOW(days=1), source="mail:9"); context.keep(things=[{"id": x["id"], "kind": "task", "title": ""} for x in (a, b)]); r = self.ok(say("Combine these two reminders."), "kept the earlier one"); L = [t for t in get("task") if "printer" in t["title"]]; self.assertEqual(1, len(L)); self.assertEqual({"call:7", "mail:9"}, set(L[0]["sources"])); self.assertEqual(NOW(days=1)[:10], L[0]["due"][:10]); self.assertEqual("Call the printer about the flyer", L[0]["title"])
    def test_J346_edge(self): a = task("Call the printer", owner="Sam Reed"); b = task("Call the printer again"); context.keep(things=[{"id": x["id"], "kind": "task", "title": ""} for x in (a, b)]); r = say("Combine these two reminders."); self.assertEqual("which", r["kind"]); self.assertEqual(2, len([t for t in get("task") if "printer" in t["title"]])); self.ok(say("Sam Reed")); self.assertEqual(["Sam Reed"], [t["owner"] for t in get("task") if "printer" in t["title"]])

    def test_J347_normal(self): task("Buy stamps at the post office", due=NOW(days=5)); task("Send the parcel at the post office", due=NOW(days=1)); task("Buy ink at the paper shop", due=NOW(days=3)); task("Call the dentist"); r = self.ok(say("Group similar errands."), "3 groups"); self.assertEqual(["post office", "paper shop", "by phone"], [g["place"] for g in r["groups"]]); self.assertEqual(2, len(r["groups"][0]["tasks"]))
    def test_J347_edge(self): task("Buy a new lamp"); task("Send the parcel at the post office"); r = self.ok(say("Group similar errands."), "I do not know where: Buy a new lamp"); self.assertEqual(["Buy a new lamp"], [t["title"] for t in r["unknown"]])

    def test_J348_normal(self): t = task("Answer the bank", minutes=15, due=NOW(hours=5)); task("Write the report", minutes=90, due=NOW(hours=2)); r = self.ok(say("Give me one thing for 20 minutes."), "Answer the bank, 15 minutes"); self.assertEqual(t["id"], r["task"]["id"]); r = self.ok(say("yes"), "Answer the bank"); self.assertEqual(15, get("event", what="focus")[0]["minutes"]); r["ok"] and say("stop focus")
    def test_J348_edge(self): task("Write the report", minutes=90); r = self.ok(say("Give me one thing for 20 minutes."), "Nothing on your list", "Write the report", "no length"); self.assertIsNone(r["task"])

    def before(self): say("open project garden"); say("show my tasks"); self.shift("chat", 7200); self.shift("call", 20 * 3600); cal("Bank call", dt.datetime.now().astimezone() - dt.timedelta(hours=1)); store.meta("project_now", None); context.keep(things=[])
    def shift(self, kind, s):
        with store.db() as c: c.execute("UPDATE records SET made=made-? WHERE kind=?", (s, kind))
    def test_J349_normal(self): self.before(); r = self.ok(say("What was I doing before the call."), "Before Bank call", "show my tasks", "Garden site"); self.assertEqual(self.w["project"]["id"], store.meta("project_now")); self.assertTrue(any(x["kind"] == "task" for x in r["items"]))
    def test_J349_edge(self): self.before(); store.put("project", {"status": "done"}, id=self.w["project"]["id"]); r = self.ok(say("What was I doing before the call."), "closed since then"); self.assertIsNone(store.meta("project_now")); self.assertIsNone(r["project"])

    def test_J350_normal(self): [store.put("task", {"minutes": 60}, id=t["id"]) for t in get("task")]; task("Build", minutes=240); r = self.ok(say("Can I take another project."), "Yes", "hours stay open"); self.assertTrue(r["answer"]); self.assertEqual(6, r["work"]); r = self.ok(say("400"), "No"); self.assertFalse(r["answer"])
    def test_J350_edge(self): r = self.ok(say("Can I take another project."), "cannot say yes", "have no length"); self.assertIsNone(r["answer"]); self.assertEqual(2, len(r["no_length"]))

    def told(self): return [l["what"] for l in store.logs(limit=300) if l["level"] in ("tell", "held")]
    def test_J351_normal(self): r = self.ok(say("Remind me before the client deadline."), "Send Maya the mobile preview"); self.assertEqual(self.w["task"]["id"], r["reminder"]["of"]); W.reminders(r["at"] - 60); self.assertEqual([], self.told()); W.reminders(r["at"] + 60); W.reminders(r["at"] + 120); self.assertEqual(1, len(self.told())); self.assertIn("Send Maya", self.told()[0])
    def test_J351_edge(self): r = self.ok(say("Remind me before the client deadline.")); store.put("task", {"due": NOW(days=6)}, id=self.w["task"]["id"], by="owner"); W.reminders(r["at"] + 60); self.assertEqual([], self.told(), "it moved with the deadline"); W.reminders(time.time() + 5 * DAY + 60); self.assertEqual(1, len(self.told()))

    def test_J352_normal(self): d = dt.date.today() + dt.timedelta(28); self.ok(say(f"My goal is to sign eight clients by {d.isoformat()}")); r = self.ok(say("Turn this goal into a weekly plan."), "4 weeks", "2.0 a week"); self.assertEqual([2, 4, 6, 8], [x["total"] for x in r["items"]]); self.assertEqual(d.isoformat(), r["items"][-1]["due"]); r = self.ok(say("I have 3 for the goal"), "on the way"); self.assertEqual("done", store.get(get("target", week=1)[0]["id"])["status"])
    def test_J352_edge(self): say("My goal is to sign eight clients"); r = say("Turn this goal into a weekly plan."); self.assertEqual("which", r["kind"]); self.assertIn("Until when", r["say"]); self.assertEqual([], get("target")); r = self.ok(say("in 3 weeks")); self.assertEqual(3, len(r["items"]))

    def test_J353_normal(self): t = task("File the taxes", due=NOW(days=1)); [store.put("task", {"due": NOW(days=d)}, id=t["id"], by="owner") for d in (3, 6)]; r = self.ok(say("What have I been avoiding."), "File the taxes", "moved 2 times"); self.assertEqual([t["id"]], [x["id"] for x in r["items"]])
    def test_J353_edge(self): t = task("Get the logo", due=NOW(days=-9), waits="Maya Cole"); r = self.ok(say("What have I been avoiding."), "Not you", "waits for Maya Cole"); self.assertEqual(([], [t["id"]]), ([x["id"] for x in r["items"]], [x["id"] for x in r["waiting"]]))

    def test_J354_normal(self): t = task("Write the recap"); self.ok(say("Write the recap is done when the draft is ready")); d = store.put("draft", {"title": "Recap for Maya", "text": "x", "status": "ready"}); store.link(t["id"], d["id"], "made"); say("mark write the recap done"); r = self.ok(say("What proves this is done."), "done when the draft is ready", "The proof: Recap for Maya"); self.assertEqual([d["id"]], r["proof"])
    def test_J354_edge(self): say("mark pay the hosting bill as done"); r = self.ok(say("What proves this is done."), "Pay the hosting bill", "marked it done yourself", "nothing is linked"); self.assertEqual(([], True), (r["proof"], r["by_hand"]))

    def test_J355_normal(self):
        p = store.put("project", {"title": "Flyer", "status": "active"}, key="flyer"); a, b = task("Print it", project=p["id"], status="done"), task("Send the bill", project=p["id"]); [store.link(t["id"], p["id"], "in") for t in (a, b)]; store.meta("project_now", p["id"]); r = self.ok(say("Close this finished project."), "Still open: Send the bill", "Close it anyway?"); self.assertEqual("active", store.get(p["id"])["status"]); self.assertTrue(store.get(a["id"])["away"]); self.ok(say("yes"), "is closed"); self.assertEqual("done", store.get(p["id"])["status"])
    def test_J355_edge(self): p = store.put("project", {"title": "Shop", "status": "active"}, key="shop", client="shop"); g = store.put("agreement", {"title": "Shop, every month", "every": "month", "until": ""}, client="shop"); store.meta("project_now", p["id"]); r = self.ok(say("Close this finished project."), "Still running by itself: Shop, every month", "did not stop it"); self.assertEqual([g["id"]], r["running"]); self.assertEqual("", store.get(g["id"])["until"])

    def test_J356_normal(self): r = self.ok(say("Make Fridays review days."), "Shall I turn it on"); s = get("schedule")[0]; self.assertEqual(("fri", False), (s["when"]["every"], s["on"])); self.assertEqual(4, len([x for x in s["steps"] if x["id"] != "free"])); self.ok(say("yes"), "runs every Friday"); self.assertTrue(get("schedule")[0]["on"]); self.assertEqual(1, len(get("schedule")))
    def test_J356_edge(self):
        self.assertEqual("Christmas Day", W.holiday(dt.date(2026, 12, 25))); self.assertEqual("Thanksgiving", W.holiday(dt.date(2026, 11, 26))); self.assertEqual(dt.date(2026, 12, 28), W.workday(dt.date(2026, 12, 25)))
        say("Make Fridays review days."); say("yes"); s = get("schedule")[0]
        with mock.patch.object(W, "off", lambda d: "Christmas Day" if d == dt.date.today() else None): missions.start(s["title"], s["steps"], source="schedule"); self.work()
        m = get("mission")[0]; self.assertEqual({"skipped"}, {x["status"] for x in m["steps"]}, "nothing of the review runs on a holiday"); n = next(x for x in get("schedule") if "once" in x["when"]); self.assertGreater(n["when"]["once"], time.time())

    def test_J357_normal(self): say("mark pay the hosting bill as done"); task("Old thing", due=NOW(days=-2)); r = self.ok(say("What went well this week."), "1 task done: Pay the hosting bill", "Still open and late: Old thing"); self.assertEqual(1, len(r["items"]))
    def test_J357_edge(self): say("mark pay the hosting bill as done"); store.put("task", {"status": "open"}, id=self.w["task2"]["id"], by="owner"); r = self.ok(say("What went well this week."), "No task was finished", "does not count"); self.assertEqual([self.w["task2"]["id"]], r["again"])

    def test_J358_normal(self): m = coming(0) + dt.timedelta(7); task("Menu", due=at(m).astimezone().isoformat(), owner="Sam Reed"); task("Prices", due=at(m + dt.timedelta(1)).astimezone().isoformat()); r = self.ok(say("Which deadlines are approaching."), "Sam Reed: Menu", "you: Prices"); w = next(x for x in r["weeks"] if x["from"] == m.isoformat()); self.assertEqual({"you", "Sam Reed"}, set(w["by"]))
    def test_J358_edge(self): a, b = task("Shoot the film", due=NOW(days=5), needs="the camera"), task("Take the photos", due=NOW(days=6), needs="the camera"); r = self.ok(say("Which deadlines are approaching."), "both need the camera"); self.assertEqual([[a["id"], b["id"]]], r["clash"])

    def test_J359_normal(self):
        f = lambda: [dt.date.fromtimestamp(a).weekday() for a, _ in A.free(30, 14, "09:00", "18:00", True)]; self.assertIn(5, f()); self.ok(say("Keep Saturday free."), "I propose nothing there"); self.assertNotIn(5, f()); self.assertIn(6, f()); r = self.ok(run("time_find", length="30 minutes", when="on saturday")); self.assertEqual([], r["free"])
    def test_J359_edge(self): d = coming(5); [cal("Football", at(d + dt.timedelta(7 * i)).astimezone(), 60, uid=f"f{i}") for i in range(4)]; r = self.ok(say("Keep Saturday free."), "Football, every week", "left it alone"); self.assertEqual(4, len([e for e in get("event") if e["title"] == "Football" and e["status"] == "confirmed"]))

    def test_J360_normal(self):
        say("open project garden")
        with mock.patch.object(W, "off", lambda d: None), mock.patch.object(W, "workday", lambda d: d): r = self.ok(say("Prepare tomorrow's first move."), "First thing tomorrow: Send Maya the mobile preview", "Garden site"); h = get("handoff")[0]; self.assertEqual((self.w["task"]["id"], self.w["project"]["id"]), (h["task"], h["project"])); self.boot(); self.assertEqual(h["id"], get("handoff")[0]["id"])
    def test_J360_edge(self): d = dt.date.today() + dt.timedelta(1); cal("Day off", d.isoformat()); r = self.ok(say("Prepare tomorrow's first move."), "Tomorrow is off"); self.assertGreater(r["day"], d.isoformat()); self.assertLess(dt.date.fromisoformat(r["day"]).weekday(), 5)


if __name__ == "__main__": import unittest; unittest.main()
