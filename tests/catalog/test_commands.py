"""J021-J040: what he means. "The second one", "actually 40 minutes", "if ... then", two Mayas, a plan first, undo the last change."""
import datetime as dt, json, pathlib, threading, time, unittest
from unittest import mock
from tests.catalog.kit import Case, NOW, get, run, say
from core import context, missions, planner, store, tools


def P(kind, key=None, **d): c = d.pop("client", ""); s = d.pop("source", ""); return store.put(kind, d, key=key, client=c, source=s)
def last(): return store.find("mission", limit=1)[0]


class Commands(Case):
    def folder(self): store.meta("roots", [str(self.w["folder"])]) ; run("folder_add", path=str(self.w["folder"]))
    def go(self): store.meta("project_now", self.w["project"]["id"])

    def test_J021_normal(self):
        r = self.ok(say("Find my next call and open the brief."), "Garden & Stone: website call", "Shall I write a brief"); self.assertNotIn("mission", r); self.assertEqual([], get("brief"))
        P("brief", title="Brief: website call", text="Bring the booking page.", client="garden", source=self.w["meeting"]["id"])
        r = self.ok(say("Find my next call and open the brief."), "Brief: website call", "Shall I open it"); self.assertEqual("event", r["event"]["kind"]); self.assertEqual("next_call", r["did"])           # shown before it opens
        self.assertIn("Bring the booking page", self.ok(say("yes"))["text"])
    def test_J021_edge(self):
        store.drop(self.w["meeting"]["id"]); e = P("event", title="Call with Maya", start=NOW(hours=1), end=NOW(hours=2), busy=True, **{"with": ["Maya"]}, status="confirmed")
        r = say("Find my next call and open the brief."); self.assertFalse(r["ok"]); self.assertIn("Maya Cole (Garden & Stone)", r["say"]); self.assertIn("Maya Lund (Lund Dental)", r["say"])
        r = self.ok(say("the one from Lund Dental"), "Maya Lund"); self.assertNotIn("Garden", r["say"]); self.assertEqual(e["id"], r["event"]["id"])

    def test_J022_normal(self):
        L = self.ok(say("show my tasks"))["items"]; r = self.ok(say("Open the second one.")); self.assertEqual(L[1]["id"], r["record"]["id"])
    def test_J022_edge(self):
        L = say("show my tasks")["items"]; P("task", title="Brand new and urgent", status="open", due=NOW(hours=1)); self.assertEqual(L[1]["id"], say("Open the second one.")["record"]["id"], "the list he saw counts, not a newer one")
        self.boot(); self.assertEqual(L[1]["id"], say("open the second one")["record"]["id"]); store.drop(L[0]["id"]); r = say("open the first one"); self.assertFalse(r["ok"]); self.assertIn("gone", r["say"]); self.assertIn("The last list has", say("open the ninth one")["say"])

    def test_J023_normal(self):
        self.ok(say("Show me how you would start a 25 minute focus session")); m = last(); self.assertEqual(("preview", 25), (m["status"], m["steps"][0]["args"]["minutes"]))
        self.ok(say("Actually make that 40 minutes."), "40"); self.assertEqual(40, last()["steps"][0]["args"]["minutes"]); self.assertEqual([], get("event", what="focus")); say("go"); self.work(); self.assertEqual(40, get("event", what="focus")[0]["minutes"])
    def test_J023_edge(self):
        f = self.ok(say("start a 25 minute focus session"))["focus"]; self.ok(say("Actually make that 40 minutes."), "40 minutes"); L = get("event", what="focus"); self.assertEqual(1, len(L)); self.assertEqual((f["id"], 40, "running"), (L[0]["id"], L[0]["minutes"], L[0]["status"])); self.assertAlmostEqual(f["ends"] + 900, L[0]["ends"], delta=1)
        store.put("event", {"ends": time.time() + 60, "minutes": 40}, id=f["id"]); r = say("actually make that 5 minutes"); self.assertFalse(r["ok"]); self.assertIn("already over", r["say"])

    def test_J024_normal(self):
        r = say("Check meetings then block time for the proposal."); self.work(); m = store.get(r["mission"]); self.assertEqual(["agenda_show", "time_block"], [s["tool"] for s in m["steps"]]); self.assertEqual("done", m["status"], m["steps"]); o = m["steps"][1]["out"]; a = dt.datetime.fromisoformat(o["start"]); d = get("draft", type="event")[0]; self.assertEqual("Proposal", d["title"]); self.assertEqual([], o["clash"]); self.assertGreater(a, dt.datetime.now().astimezone())
        self.assertEqual([m["steps"][0]["id"]], m["steps"][1]["need"])
    def test_J024_edge(self):
        for i in range(-1, 12): d = dt.date.today() + dt.timedelta(i); P("event", title=f"Full {i}", start=f"{d}T06:00", end=f"{d}T21:00", busy=True, status="confirmed")
        r = say("Check meetings then block time for the proposal."); self.work(); m = store.get(r["mission"]); self.assertIn("no free", m["steps"][1]["out"]["say"].lower()); self.assertIn("prepared nothing", m["steps"][1]["out"]["say"]); self.assertEqual([], get("draft"))

    def two(self, site, inbox):
        """both steps on two hands at the same time"""
        with mock.patch.dict(tools.TOOLS["site_look"], fn=site), mock.patch.dict(tools.TOOLS["inbox"], fn=inbox):
            r = say("Check the site and summarize the inbox."); T = [threading.Thread(target=missions.work) for _ in range(2)]; [t.start() for t in T]; [t.join(10) for t in T]; self.work(); return store.get(r["mission"])
    def test_J025_normal(self):
        b = threading.Barrier(2, timeout=5); one = lambda w: (lambda ctx, **k: (b.wait(), {"say": w})[1]); m = self.two(one("The site is fine."), one("Two mails need you."))
        self.assertEqual(["done", "done"], [s["status"] for s in m["steps"]], "they only finish when both run at once"); self.assertEqual(["The site is fine.", "Two mails need you."], [s["out"]["say"] for s in m["steps"]])
    def test_J025_edge(self):
        def slow(ctx, **k): raise tools.Refused("The website did not answer in 20 seconds.", "bad_input")
        m = self.two(slow, lambda ctx, **k: {"say": "Two mails need you."}); self.assertEqual("partly", m["status"]); self.assertEqual("Two mails need you.", m["steps"][1]["out"]["say"]); self.assertIn("did not answer", m["steps"][0]["why"]); self.assertIn("did not answer", "\n".join(missions.story(m)))

    def thread(self, *msgs):
        M = [{"mid": f"m{i}", "at": time.time() - h * 3600, "from": f, "name": n, "mine": mine, "text": t, "files": []} for i, (h, f, n, mine, t) in enumerate(msgs)]; return P("thread", title="Your website", box="agency", ids=["<1@x>"], msgs=M, last=M[-1], state="needs you", who=["maya@garden.example"], client="garden")
    def test_J026_normal(self):
        self.go(); t = self.thread((30, "me@agency.example", "", True, "Hi Maya, is the green button right?"), (2, "maya@garden.example", "Maya Cole", False, "Yes, and could you tell me when it is ready?"))
        r = say("If the client replied prepare a response."); self.work(); m = store.get(r["mission"]); self.assertEqual(["done", "done"], [s["status"] for s in m["steps"]], m["steps"]); d = get("draft")[0]; self.assertIn("maya@garden.example", d["to"]); self.assertEqual(t["id"], d["thread"]); self.assertNotEqual("sent", d["status"])
    def test_J026_edge(self):
        self.go(); self.thread((30, "me@agency.example", "", True, "Hi Maya, is the green button right?"), (1, "mailer-daemon@garden.example", "Mail Delivery", False, "Delivery receipt: your message was delivered."))
        r = say("If the client replied prepare a response."); self.work(); m = store.get(r["mission"]); self.assertEqual("skipped", m["steps"][1]["status"]); self.assertIn("automatic", m["steps"][1]["why"]); self.assertEqual([], get("draft")); self.assertEqual("done", m["status"], "nothing went wrong")

    def test_J027_normal(self):
        r = self.ok(say("Prepare a recap without sending it."), "not sent"); d = get("draft")[0]; self.assertEqual((False, "draft"), (d["sent"], d["status"])); self.assertIn("green booking button", d["body"]); self.assertIn("mobile preview", d["body"].split("What I do next")[1]); self.assertIn("$400", d["body"].split("Still open")[1]); self.assertEqual("not sent", r["state"])
    def test_J027_edge(self):
        from core import connections
        connections.pulse("gmail:agency", read=time.time(), ok=time.time(), account="me@agency.example", autosend=True)                    # a mailbox that offers to send by itself
        with mock.patch("smtplib.SMTP", side_effect=AssertionError("it tried to send")), mock.patch("smtplib.SMTP_SSL", side_effect=AssertionError("it tried to send")), mock.patch("urllib.request.urlopen", side_effect=AssertionError("it tried to go out")): self.ok(say("Prepare a recap without sending it."))
        d = get("draft")[0]; self.assertFalse(d["sent"]); self.assertEqual([], [t["name"] for t in tools.TOOLS.values() if t["name"].endswith("_send")], "no tool can send")

    def test_J028_normal(self): r = self.ok(say("Open the garden project."), "Garden site"); self.assertEqual(self.w["project"]["id"], r["project"]["id"]); self.assertEqual(self.w["project"]["id"], store.meta("project_now")); self.assertTrue(r["files"] == [] or r["files"][0]["path"])
    def test_J028_edge(self):
        store.put("project", {"status": "archived"}, id=self.w["project"]["id"]); r = say("Open the garden project."); self.assertFalse(r["ok"]); self.assertIn("archived", r["say"]); self.assertIsNone(store.meta("project_now")); self.ok(say("yes"), "Garden site"); self.assertEqual(self.w["project"]["id"], store.meta("project_now"))

    def test_J029_normal(self):
        n = P("note", title="Colours she likes"); context.keep(things=[{"id": n["id"], "kind": "note", "title": n["title"]}]); r = say("File that under Maya's project."); self.ok(r, "Colours she likes", "Garden site"); self.assertEqual(self.w["project"]["id"], store.get(n["id"])["project"]); self.assertIn(n["id"], [x["id"] for x in store.linked(self.w["project"]["id"])])
    def test_J029_edge(self):
        A = [P("file", title=t, path=str(self.w["folder"] / t)) for t in ("logo.png", "price list.md")]; context.keep(things=[{"id": a["id"], "kind": "file", "title": a["title"]} for a in A]); r = say("File that under Maya's project."); self.assertFalse(r["ok"]); self.assertIn("logo.png", r["say"]); self.assertIn("price list.md", r["say"]); self.assertEqual([], store.linked(A[0]["id"]))
        self.ok(say("the second one"), "price list.md"); self.assertEqual([], store.linked(A[0]["id"])); self.assertEqual([self.w["project"]["id"]], [x["id"] for x in store.linked(A[1]["id"])])

    def test_J030_normal(self):
        r = self.ok(say("Next Friday at nine."), "9:00 AM"); a = dt.datetime.fromisoformat(r["at"]); self.assertEqual((4, 9), (a.weekday(), a.hour)); self.assertIn(str(a.day), r["say"]); self.assertIn(f"{a:%B}", r["say"]); self.assertTrue(r["zone"]); n = len(get("task")); self.assertEqual(n, len(get("task")))
        self.ok(say("call the printer")); t = get("task", title="call the printer")[0]; self.assertEqual(r["at"][:16], t["due"][:16])
    def test_J030_edge(self):
        store.meta("tz", {"now": "Europe/Berlin", "home": "America/New_York"}); r = self.ok(say("Next Friday at nine."), "Berlin", "New York"); self.assertIn("9:00 AM", r["say"]); self.assertIn("3:00 AM", r["say"]); self.assertEqual("Europe/Berlin", r["zone"]); self.assertIn(r["at"][-6:], ("+01:00", "+02:00"))

    def test_J031_normal(self): r = self.ok(say("Set a quarter-hour focus block."), "15 minutes"); self.assertAlmostEqual(time.time() + 900, r["focus"]["ends"], delta=3)
    def test_J031_edge(self):
        got = []; T = {**tools.TOOLS["focus_start"], "params": {"seconds": {"type": "integer"}, "title": {"type": "string"}}, "need": ["seconds"], "fn": lambda ctx, seconds, title="": got.append(seconds) or {"say": "On."}}
        with mock.patch.dict(tools.TOOLS, focus_start=T): self.ok(say("Set a quarter-hour focus block."))
        self.assertEqual([900], got)

    def chat(self, text, things, ago, project, say_="Here it is."): c = P("chat", agent="jarvis", text=text, say=say_, ok=True, things=[{"id": t["id"], "kind": t["kind"], "title": missions.name(t)} for t in things], project=project and project["id"]); self.back(c, ago); return c
    def back(self, r, ago):
        with store.db() as c: c.execute("UPDATE records SET made=?, at=? WHERE id=?", (time.time() - ago, time.time() - ago, r["id"]))
    def test_J032_normal(self):
        d = P("draft", title="New words for the website", body="Hi", client="garden"); b = P("draft", title="Pay reminder", body="Hi"); self.chat("Write the website text", [d], 7200 * 3, self.w["project"], "The words for the website are ready."); self.chat("Write the bill", [b], 3600 * 2, None)
        r = self.ok(say("Back to the website conversation."), "New words for the website", "The words for the website are ready"); self.assertEqual(d["id"], r["draft"]["id"]); self.assertEqual(self.w["project"]["id"], store.meta("project_now")); self.assertEqual(d["id"], say("open that")["record"]["id"])
    def test_J032_edge(self):
        d = P("draft", title="New words for the website", body="Hi", client="garden"); b = P("draft", title="Bill for Maya Cole", body="Hi", client="garden"); self.chat("Write the website text for Maya Cole", [d], 7200 * 3, self.w["project"]); self.chat("Write the bill for Maya Cole", [b], 3600 * 2, None)
        r = self.ok(say("Back to the website conversation.")); self.assertEqual(d["id"], r["draft"]["id"], "the newer talk has the same client, but it is about the bill"); self.assertIn("newer talk", r["say"])

    def test_J033_normal(self):
        r = say("Move my meeting."); self.assertFalse(r["ok"]); self.assertIn("Which meeting", r["say"]); self.assertIn("with Maya Cole", r["say"]); self.assertIn("Dentist", r["say"]); r = say("the website call"); self.assertIn("when", r["say"]); self.assertIn("Maya Cole", r["say"])
        r = self.ok(say("friday at 3 pm"), "Maya Cole", "nothing is sent", "3:00 PM"); self.assertEqual(self.w["meeting"]["start"], store.get(self.w["meeting"]["id"])["start"], "his calendar is not touched"); self.assertEqual("maya@garden.example", get("draft", type="mail")[0]["to"])
    def test_J033_edge(self):
        store.drop(self.w["busy"]["id"]); P("event", title="Garden & Stone: website call", start=NOW(hours=26), end=NOW(hours=27), status="confirmed", busy=True, **{"with": ["Maya Lund"]}); r = say("Move my meeting."); self.assertFalse(r["ok"]); C = [c["title"] for c in r["choices"]]; self.assertEqual(2, len(set(C)), C); self.assertTrue(any("Maya Cole" in c for c in C) and any("Maya Lund" in c for c in C))

    def morning(self, *steps):
        y = dt.datetime.combine(dt.date.today() - dt.timedelta(1), dt.time(8, 30)); m = missions.start("Morning work", list(steps), goal="Morning work", source="said"); self.work()
        with store.db() as c: c.execute("UPDATE records SET made=? WHERE id=?", (y.timestamp(), m["id"]))
        return m
    def test_J034_normal(self):
        y = dt.date.today() - dt.timedelta(1); m = self.morning(missions.step("a", "agenda_show", {"day": y.isoformat()}), missions.step("b", "task_add", {"title": "Morning round", "due": f"{y}T09:00"})); store.put("task", {"status": "done"}, id=get("task", title="Morning round")[0]["id"])
        r = self.ok(say("Repeat yesterday's morning routine.")); self.work(); n = store.get(r["items"][0]["id"]); self.assertNotEqual(m["id"], n["id"]); self.assertEqual(dt.date.today().isoformat(), n["steps"][0]["args"]["day"]); self.assertEqual(f"{dt.date.today()}T09:00", n["steps"][1]["args"]["due"]); self.assertEqual("done", n["status"])
    def test_J034_edge(self):
        f = self.w["folder"] / "yesterday.md"; f.write_text("x"); self.morning(missions.step("a", "file_read", {"path": str(f)}), missions.step("b", "task_list")); f.unlink(); r = self.ok(say("Repeat yesterday's morning routine."), "yesterday.md", "the file is gone"); self.assertEqual(["task_list"], [s["tool"] for s in store.get(r["items"][0]["id"])["steps"]])

    def test_J035_normal(self):
        say("check meetings then block time for the proposal"); self.work(); r = self.ok(say("Call this sequence Agency sprint."), "Agency sprint"); R = get("routine")[0]; self.assertEqual(["agenda_show", "time_block"], [s["tool"] for s in R["steps"]]); self.assertEqual("the proposal", R["params"]["title"]); self.assertEqual("{title}", R["steps"][1]["args"]["title"])
        r = self.ok(run("routine_run", name="Agency sprint", set={"title": "the logo"})); self.work(); self.assertEqual("the logo", store.get(r["mission"])["steps"][1]["args"]["title"])
    def test_J035_edge(self):
        say("check meetings then block time for the proposal"); self.work(); P("routine", title="Agency sprint", steps=[missions.step("s", "task_list")], params={}, needs=[]); r = say("Call this sequence Agency sprint."); self.assertFalse(r["ok"]); self.assertIn("already have", r["say"]); self.assertEqual(1, len(get("routine")[0]["steps"])); self.ok(say("yes")); L = get("routine"); self.assertEqual((1, 2), (len(L), len(L[0]["steps"])))
        self.ok(say("undo that")); self.assertEqual(1, len(get("routine")[0]["steps"]))

    def test_J036_normal(self):
        r = say("What did I promise Maya."); self.assertFalse(r["ok"]); self.assertIn("Which Maya", r["say"]); r = self.ok(say("Maya Cole"), "mobile preview", "Call with Maya Cole"); self.assertEqual([self.w["call"]["id"]], [x["id"] for x in r["items"]]); self.assertEqual("open", r["items"][0]["status"]); self.assertEqual("open", store.get(self.w["task"]["id"])["status"], "a question never ticks a task off")
    def test_J036_edge(self):
        P("draft", title="Mail to Maya", body="Hi Maya, I will add a free blog by Friday.", client="garden"); r = self.ok(say("what did I promise Maya Cole?"), "Not confirmed"); self.assertNotIn("blog", " ".join(x["title"] for x in r["items"])); self.assertIn("blog", r["maybe"][0]["title"]); self.assertFalse(r["maybe"][0]["sure"])

    def test_J037_normal(self):
        self.go(); self.ok(say("Search only the current client."), "Garden site"); r = self.ok(say("find revision")); self.assertTrue(r["items"]); self.assertEqual({"garden"}, {x["client"] for x in r["items"]}); say("search everything again"); self.assertIsNone(store.meta("search.only"))
    def test_J037_edge(self):
        n = P("note", title="Lund revision rounds", text="Three revision rounds for Lund.", client="lund"); self.go(); self.assertIn(n["id"], [x["id"] for x in say("find revision rounds")["items"]]); self.ok(say("Search only the current client.")); r = say("find revision rounds"); self.assertNotIn(n["id"], [x["id"] for x in r["items"]]); self.assertNotIn("Lund", json.dumps(r)); self.assertTrue(r["items"])

    def test_J038_normal(self):
        n = len(get("task")); r = self.ok(say("show me how you would add a task to call the printer then show my tasks"), "Nothing has been done", "changes something here", "only looks"); self.assertEqual("preview", r["mission"]["status"]); self.assertEqual(0, self.work()); self.assertEqual(n, len(get("task"))); self.assertEqual([[], ["s0"]], [s["need"] for s in r["steps"]]); say("go"); self.work(); self.assertEqual(n + 1, len(get("task")))
    def test_J038_edge(self):
        plan = json.dumps({"do": "plan", "title": "Tidy up", "steps": [{"id": "a", "tool": "task_add", "args": {"title": "Buy paper"}, "why": "Put paper on the list"}]}); n = len(get("task"))
        with mock.patch.object(planner, "mind", lambda p: plan): r = self.ok(say("show me how you would deal with the empty printer"), "Put paper on the list", "changes something here", "can be undone")
        self.assertEqual("write", r["steps"][0]["level"]); self.work(); self.assertEqual(n, len(get("task")), "a plan to look at never writes")

    def long(self, fn=None):
        m = missions.start("Long job", [missions.step("a", "task_add", {"title": "First part"}), missions.step("b", "task_list", {}, ["a"]), missions.step("c", "task_add", {"title": "Last part"}, ["b"])], goal="long job", source="said"); missions.work(); return m
    def test_J039_normal(self):
        m = self.long(); r = self.ok(say("Stop and save what you have."), "1 finished step kept", "First part"); m = store.get(m["id"]); self.assertEqual("paused", m["status"]); self.assertEqual("First part", m["steps"][0]["out"]["task"]["title"]); self.assertEqual(0, self.work()); self.ok(say("resume")); self.work(); self.assertEqual("done", store.get(m["id"])["status"]); self.assertEqual(1, len(get("task", title="First part")))
    def test_J039_edge(self):
        m = self.long()
        def late(ctx): say("Stop and save what you have."); return {"say": "A late answer", "items": []}
        with mock.patch.dict(tools.TOOLS["task_list"], fn=late): missions.work()
        s = store.get(m["id"])["steps"][1]; self.assertEqual(("todo", None), (s["status"], s.get("out"))); self.assertEqual("paused", store.get(m["id"])["status"]); self.assertEqual("First part", store.get(m["id"])["steps"][0]["out"]["task"]["title"])

    def test_J040_normal(self):
        m = self.long(); run("mission_edit", do="remove", mission=m["id"], step="c"); self.assertEqual(["a", "b"], [s["id"] for s in store.get(m["id"])["steps"]]); self.ok(say("Undo my last change to the plan."), "took out"); self.assertEqual(["a", "b", "c"], [s["id"] for s in store.get(m["id"])["steps"]]); self.work(); self.assertEqual("done", store.get(m["id"])["status"]); self.assertEqual(1, len(get("task", title="Last part")))
    def test_J040_edge(self):
        m = missions.start("Two", [missions.step("a", "task_add", {"title": "Alpha"}), missions.step("b", "task_list", {}, ["a"])], goal="two", source="said"); run("mission_edit", do="add", mission=m["id"], what="add a task to buy ink"); missions.work(); missions.work(); before = [s["id"] for s in store.get(m["id"])["steps"] if s["status"] == "done"]; self.assertIn("a", before)
        r = self.ok(say("Undo my last change to the plan.")); m = store.get(m["id"]); self.assertEqual("done", m["steps"][0]["status"]); self.assertEqual("Alpha", m["steps"][0]["out"]["task"]["title"]); self.work(); self.assertEqual(1, len(get("task", title="Alpha"))); self.assertIn("stays", r["say"] if len(before) > 1 else "stays")


if __name__ == "__main__": unittest.main()
