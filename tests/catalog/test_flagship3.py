"""J014-J019: the second half of the big jobs. Invented people and pages, real files, real git, real tests that run; nothing is read from the network and nothing leaves this computer."""
import datetime as dt, json, pathlib, time, zipfile
from unittest import mock
from agency.os import studio
from core import connections as C, context, missions, store, tools, tools_flag2 as F, tools_research as R, web
from core.tools import Refused
from tests.catalog.kit import Case, NOW, ai, get, mail, run, say, yes
from tests.catalog.test_code import Code
from tests.catalog.test_research import html
P = store.put; T = dt.date.today(); D = lambda n: (T + dt.timedelta(n)).isoformat()


class Big(Case):
    def ask(self, t, *w, agent="jarvis"): return self.ok(say(t, agent), *w)

    # ---- J014 an idea into something he can use
    def pages(self, d):
        def g(u, wait=20):
            v = d.get(u)
            if v is None: raise Refused(f"{web.host(u)} did not answer.", "no_connection")
            return {"url": u, "status": v if isinstance(v, int) else 200, "type": "text/html", "body": b"" if isinstance(v, int) else v.encode(), "modified": "", "at": time.time()}
        p = mock.patch.object(web, "get", g); p.start(); self.addCleanup(p.stop); return d
    def idea(self):
        P("note", {"title": "Night booking for roofers", "text": "A page that takes bookings at night for $300. Roofers will need it every week. Maybe plumbers want it too."}, key="i")
        d = self.pages({"https://acme.example/pricing": html("Acme booking", "<p>Acme night booking costs $49 per month for each roofer.</p><p>You may cancel your booking plan at any time.</p>", pub=D(-30)), "https://bolt.example/": html("Bolt calls", "<p>Bolt answers night calls of roofers for $120 per month.</p>"), "https://shut.example/": None})
        ai({"say": "Here.", "route": "claude", "sources": [{"title": u, "url": u} for u in d]}, self); return d
    def test_J014_normal(self):
        self.idea(); r = self.ask("Research this idea and give me something I can use.", "2 pages read today", "Acme booking $49 per month", "No date on Bolt calls", "Only assumed", "First test: 20 people", "Not read: shut.example"); t = store.get(r["report"])["text"]
        for w in ("[Acme booking](https://acme.example/pricing)", "| [Bolt calls](https://bolt.example/) | $120 per month | no date |", "Roofers will need it every week", "Maybe plumbers want it too", "Go on at 3 of 20", "shut.example"): self.assertIn(w, t)
        self.assertEqual("planned", store.get(r["experiment"])["status"]); self.assertEqual("open", store.get(r["recheck"])["status"]); self.assertTrue(all(f["on"] for f in r["findings"]))
    def test_J014_edge(self):
        d = self.idea(); r = self.ask("Research this idea and give me something I can use."); before = store.get(r["report"])["text"]; d["https://acme.example/pricing"] = html("Acme booking", "<p>Acme night booking costs $99 per month for each roofer.</p><p>You may cancel your booking plan at any time.</p>", pub=D(0))
        x = self.ask("Recheck this report now", "1 changed", "That touches 1 finding", "costs $49 per month", "Acme booking no longer says this", "Do not build on it", "2 other findings still stand"); b = store.get(r["report"]); self.assertEqual(before, b["text"]); S = {f["text"][:12]: f["state"] for f in b["conclusions"]}; self.assertEqual("look again", S["Acme night b"]); self.assertEqual("stands", S["You may canc"]); self.assertEqual(["Acme booking"], x["changed"])
        self.pages({}); ai(None, self); n = self.ask("Research a dog walking app and give me something I can use", "I could read no page", "no AI with web search is connected", "20 people"); self.assertIsNone(n["report"])

    # ---- J016 a week of mail
    def test_J016_normal(self):
        mail("Booking page", ("me", "Shall we go with green?", 200), ("Maya Cole <maya@garden.example>", "Yes, let's go with green. Can you send me the price for a second page?", 30)); mail("Cleaning", ("Maya Lund <maya@lund.example>", "Could you tell me when you can come?", 50)); mail("Old one", ("Ben <ben@old.example>", "Is it done?", 400))
        P("task", {"title": "Send Ben the invoice", "status": "open", "due": D(-3), "why": "", "room": "agency"}, key="late"); r = self.ask("Help me catch up after a week away.", "2 conversations in 2 groups", "Garden site 1", "2 people wait for you", "2 answers prepared", "let's go with green", "Send Ben the invoice", "Nothing was sent")
        self.assertEqual({"Garden site", "Lund Dental"}, set(r["groups"])); self.assertEqual(2, len(r["drafts"])); self.assertTrue(all(store.get(d)["status"] != "sent" for d in r["drafts"])); self.assertNotIn("Is it done", json.dumps(r)); self.assertIn("## Late", store.get(r["brief"])["text"])
    def test_J016_edge(self):
        w = P("draft", {"title": "One short reminder to Maya", "to": "maya@garden.example", "body": "Hi Maya, did you have a look?", "status": "ready", "due": D(1), "step": "follow-up"}, key="fu"); other = P("draft", {"title": "Reminder to Lund", "to": "maya@lund.example", "body": "Hi, any news?", "status": "ready", "due": D(1), "step": "follow-up"}, key="fu2")
        with store.db() as c: c.execute("UPDATE records SET made=? WHERE id IN (?,?)", (time.time() - 5 * 86400, w["id"], other["id"]))
        mail("Your page", ("me", "Here is the page.", 170), ("Maya Cole <maya@garden.example>", "Looks good, thank you.", 20)); mail("Your check", ("me", "Here it is.", 170), ("Maya Lund <maya@lund.example>", "Automatic reply: I am out of the office until Monday.", 20))
        r = self.ask("Help me catch up after a week away.", "The follow-up to Maya Cole is stopped: they already answered"); self.assertEqual([w["id"]], r["stopped"]); self.assertEqual("stopped", store.get(w["id"])["status"]); self.assertEqual("ready", store.get(other["id"])["status"]); self.assertEqual([], self.ask("Help me catch up after a week away.")["stopped"])

    # ---- J017 the approved project, handed over
    PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    def site(self):
        P("company", {"name": "Garden & Stone", "slug": "garden", "trade": "garden studio", "stage": "client", "title": "Garden & Stone"}, key="garden", client="garden"); studio.facts_put("garden", {"areas": ["Portland", "Salem"], "phone": "503-555-0142"}, "real", "call:1"); store.meta("project_now", self.w["project"]["id"]); studio.create("garden"); studio.project("garden")
        studio.asset_add("garden", "wall.png", self.PNG, "A wall", "Photo by Maya Cole, for this website"); return store.find("site", client="garden", limit=1)[0]
    def test_J017_normal(self):
        s = self.site(); self.ok(run("form_build", site=s["id"])); studio.approve(s["id"]); r = self.ask("Finish the approved project.", "the one you approved", "the rights list", "the invoice draft over $750", "Every picture has its rights line", "nothing was sent"); z = zipfile.ZipFile(r["path"])
        self.assertLessEqual({"index.html", "TESTS.txt", "INVOICE DRAFT.txt", "START HERE.txt", "pictures/RIGHTS.txt", "pictures/wall.png"}, set(z.namelist())); self.assertIn("a test request arrived", z.read("TESTS.txt").decode()); self.assertIn("Not sent", z.read("INVOICE DRAFT.txt").decode()); self.assertEqual("draft", store.get(r["invoice"])["status"])
    def test_J017_edge(self):
        s = self.site(); r = say("Finish the approved project."); self.assertFalse(r["ok"]); self.assertIn("you approved none", r["say"]); a = P("asset", {"file": "found.png", "title": "found.png", "alt": "A garden", "rights": "", "focus": "50% 50%", "upload": True}, key="found.png", client="garden"); f = store.home() / "assets/garden/found.png"; f.write_bytes((store.home() / "assets/garden/wall.png").read_bytes()); studio.approve(s["id"])
        r = self.ask("Finish the approved project.", "Not in it: found.png, because nobody wrote down the rights", "The original stays here"); z = zipfile.ZipFile(r["path"]); self.assertNotIn("pictures/found.png", z.namelist()); self.assertNotIn("found.png", z.read("pictures/RIGHTS.txt").decode()); self.assertIn("found.png", z.read("NOT IN THE PARCEL.txt").decode()); self.assertTrue(f.is_file()); self.assertEqual("Ask who made found.png and where it may be used", store.get(r["tasks"][0])["title"]); self.assertEqual(["found.png"], r["kept_back"])

    # ---- J018 back online
    def tool(self, name, f): p = mock.patch.dict(tools.TOOLS[name], fn=f, ready=None); p.start(); self.addCleanup(p.stop)
    def cut_off(self, tool, args, why, **k):
        m = missions.start("Evening work", [missions.step("s0", tool, args, say=k.get("say", "Write it down")), missions.step("s1", "task_list", {}, ["s0"], say="Read the list")], "jarvis", source="said"); S = m["steps"]; S[0].update(status="failed", tries=3, why=why); S[1].update(status="skipped", why="The step before it failed."); return store.put("mission", {"steps": S, "status": "failed"}, id=m["id"], keep=False)
    def test_J018_normal(self):
        C.pulse("gmail:agency", ok=False, why="Your sign-in ran out", read=time.time() - 9000); a = self.cut_off("task_list", {}, "The internet connection was lost"); b = self.cut_off("task_list", {}, "Sign-in expired", say="Read the shop"); r = self.ask("What happened while I was offline.", "Going on now: Write it down", "Not answering", "Your sign-in ran out", "Open, needs you: Read the shop: Sign-in expired")
        self.assertEqual("queued", store.get(a["id"])["status"]); self.assertEqual("failed", store.get(b["id"])["status"]); self.work(); self.assertEqual("done", store.get(a["id"])["status"]); self.ask("What happened while I was offline.", "Read the shop")
    def test_J018_edge(self):
        n = []; self.tool("task_add", lambda ctx, **k: n.append(k) or {"say": "Again."}); m = self.cut_off("task_add", {"title": "Order the new camera"}, "The service did not answer in time: connection timed out"); t = P("task", {"title": "Order the new camera", "status": "open", "due": "", "why": "", "room": "agency"}, key="cam", source=m["id"])
        r = self.ask("What happened while I was offline.", "Already done the first time, so I do not do it twice: Order the new camera"); self.assertEqual(["Order the new camera"], r["confirmed"]); self.work(); x = store.get(m["id"]); self.assertEqual("done", x["status"]); self.assertEqual([], n); self.assertEqual(t["id"], x["steps"][0]["out"]["record"]["id"])
        m = self.cut_off("task_add", {"title": "Call the printer"}, "connection timed out"); self.ask("What happened while I was offline.", "Going on now"); self.work(); self.assertEqual(1, len(n))

    # ---- J019 teach a workflow
    def test_J019_normal(self):
        store.meta("folders", [str(self.w["folder"].resolve())]); self.ask("Learn how I prepare for proposal reviews.", "I am watching"); self.ask("Find the latest proposal and show what changed."); self.ask("Add a task to call Maya Cole about the proposal"); r = self.ask("That's it", "Learned \"Prepare for proposal reviews\"", "2 steps"); P("project", {"title": "Lund test", "status": "active", "private": True}, key="lund test", client="lund"); k = len(store.find("task", limit=100))
        x = self.ask("Use this routine for Maya Lund", "The same 2 steps for Lund Dental"); self.assertEqual("lund", x["routine"]["client"]); self.assertIn("Maya Lund", json.dumps(x["routine"]["params"]) + json.dumps(x["routine"]["steps"])); self.assertNotIn("Maya Cole", json.dumps(x["routine"]["steps"]) + json.dumps(x["routine"]["params"])); self.assertEqual("Lund test", store.get(x["routine"]["project"])["title"]); self.assertEqual(k, len(store.find("task", limit=100)))
    def test_J019_edge(self):
        s = self.site(); self.ask("Learn how I prepare for proposal reviews."); self.ask("Add a task to call Maya Cole about the proposal"); store.meta("site_now", s["id"]); t = store.meta("teach"); t["steps"].append({"tool": "site_check", "args": {"site": s["id"]}, "say": "Check the page", "hidden": []}); store.meta("teach", t); self.ask("That's it")
        x = self.ask("Use this routine for Maya Lund", "Lund Dental has no website here", "Give me that first"); self.assertTrue(x["gaps"]); r = say("run " + x["routine"]["title"]); self.work(); m = next(m for m in get("mission") if "Lund" in m["title"]); self.assertEqual(["done", "waiting"], [q["status"] for q in m["steps"]]); self.assertIn("which site?", m["steps"][1]["why"]); n = len(store.find("task", limit=100))
        P("company", {"name": "Lund Dental", "slug": "lund", "trade": "dentist", "stage": "client", "title": "Lund Dental"}, key="lund", client="lund"); studio.facts_put("lund", {"areas": ["Salem"]}, "real", "call:2"); studio.create("lund"); new = store.find("site", client="lund", limit=1)[0]; self.ok(run("mission_answer", mission=m["id"], step=m["steps"][1]["id"], pick=new["id"])); self.work(); self.assertEqual("done", store.get(m["id"])["status"], store.get(m["id"])); self.assertEqual(n, len(store.find("task", limit=100)))


class Rescue(Code):
    DASH = "def total(rows):\n    return sum(r['pay'] for r in rows) - rows[0]['pay']\n\n\ndef page(rows):\n    return f'<h1>Dashboard</h1><p>Total ${total(rows)}</p>'\n"
    TESTS = "import os, sys, unittest\nsys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\nimport dash\n\n\nclass D(unittest.TestCase):\n    def test_dashboard_total(self):\n        self.assertIn('Total $30', dash.page([{'pay': 10}, {'pay': 20}]))\n"
    GOOD = {"why": "The first row was taken off again.", "changes": [{"file": "dash.py", "old": " - rows[0]['pay']", "new": ""}, {"file": "index.html", "old": "<h1>Hello</h1>", "new": "<h1>Hello, total $30</h1>"}]}
    def broken(self): self.put("dash.py", self.DASH); self.put("tests/test_dash.py", self.TESTS); self.save("Dashboard"); self.allow()
    def test_J015_normal(self):
        self.broken(); ai(json.dumps(self.GOOD), self); r = self.ask("Fix the broken dashboard.", "I see it. Dashboard total", "dash.py:5", "The first row was taken off again", "only in the trial copy", "it said “Hello” and says “Hello, total $30” now"); self.assertIn("- rows[0]", (self.g / "dash.py").read_text()); self.go(r, "All 3 tests pass", "take it over"); self.assertIn("- rows[0]", (self.g / "dash.py").read_text())
        self.go(say("Take it over.")) if say("Take it over.").get("approval") else None; self.assertEqual("", self.sh("git", "status", "--porcelain", "--", "repro_bug.py"))
    def test_J015_edge(self):
        self.broken(); self.put("app.py", (self.g / "app.py").read_text().replace("return 2 *", "return 3 *")); self.save("Score"); ai(json.dumps(self.GOOD), self); r = self.ask("Fix the broken dashboard.", "Kept apart, not part of this: score fails"); o = store.get(r["others"][0]); self.assertEqual(("seen", True), (o["status"], "test_score" in o["test"])); self.assertNotIn("app.py", r["files"]); x = yes(r); self.assertIn("score", json.dumps(x)); self.assertIn("return 3 *", (self.g / "app.py").read_text())


for n in [n for n in dir(Code) if n.startswith("test_")]: setattr(Rescue, n, None)      # only the two of J015 run here
del Code
