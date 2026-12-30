"""The right tool, the right place, and three agents that work as one: J041-J060 of the catalog."""
import datetime as dt, json, pathlib, time
from unittest import mock
from tests import pretend_mac
from tests.catalog import test_accounts as TA
from tests.catalog.kit import NOW, Case, ai, get, run, say
from core import connections as C, context, missions, store, tools, tools_able as AB, tools_docs as D, tools_team as TM

STEP = missions.step


class Able(Case):
    def setUp(self): super().setUp(); context.given({}); store.meta("project_now", self.w["project"]["id"])
    def folder(self): store.meta("folders", [str(self.w["folder"])]); return self.w["folder"]

    def test_J041_normal(self):
        r = self.ok(say("What can you do on this Mac"), "work here right now", "wait for your yes every time"); on = [t for t, s, w in AB.able() if s == "ready"]; self.assertEqual(len(on), r["ready"]); self.assertEqual(r["ready"], sum(x["works"] for x in r["rows"])); self.assertEqual(r["ready"], sum(r["levels"].values()))
        self.assertTrue(all(x["read"] + x["write"] + x["ask"] == x["works"] for x in r["rows"]))
    def test_J041_edge(self):
        """installed, but its account is not there any more: listed with the reason, never counted as working"""
        t = tools.TOOLS["mail_find"]; n = say("What can you do on this Mac")["ready"]
        with mock.patch.dict(t, {"ready": lambda: "Gmail is installed, but you are signed out. Sign in in Connections."}): r = self.ok(say("What can you do on this Mac")); self.assertEqual(n - 1, r["ready"]); m = next(x for x in r["missing"] if "mail_find" in x["tools"]); self.assertIn("signed out", m["why"]); self.assertNotIn(t["say"], json.dumps(r["rows"]))
    def test_J042_normal(self):
        r = self.ok(say("Find a tool for comparing two reports"), "Say: "); self.assertIn(r["best"], ("copies_compare", "contract_compare", "records_compare", "pages_compare")); x = r["tools"][0]; self.assertTrue(x["example"]); self.assertIn(x["state"], ("ready", "needs setup"))
        self.assertTrue(tools.match(x["example"].replace("<", "").replace(">", "")), "the example itself must call a tool"); bad = say("Find a tool for knitting a sweater"); self.assertFalse(bad["ok"]); self.assertIn("no tool for knitting", bad["say"])
    def test_J042_edge(self):
        with mock.patch.dict(tools.TOOLS):
            for n, f in (("report_zebra_pdf", "PDF"), ("report_zebra_table", "spreadsheet")): tools.tool(n, f"Export a zebra report as a {f}", "Documents", "read", {}, hear=[rf"^zebra as {f}$"])(lambda ctx: {"say": "x"})
            r = self.ok(say("Find a tool for exporting a zebra report"), "Two fit, and they give different things", "Which one do you want"); self.assertTrue(r["two"]); self.assertEqual({"report_zebra_pdf", "report_zebra_table"}, {x["tool"] for x in r["tools"][:2]}); self.assertIn("Pdf", r["say"].title())
    def test_J043_normal(self):
        n = len(get("task")); r = say("Create a task to call Maya on February 31"); self.assertEqual("which", r["kind"]); self.assertIn("There is no February 31", r["say"]); self.assertEqual(n, len(get("task")), "nothing is written before the date is right")
        self.assertEqual(2, len(r["choices"])); r = self.ok(say("the first one")); t = get("task", "call maya")[0]; self.assertIn(t["due"][5:10], ("02-28", "02-29")); self.assertEqual(n + 1, len(get("task")))
    def test_J043_edge(self):
        n = len(get("task")); r = say("Create a task to pay the rent on 2199-01-01"); self.assertEqual("which", r["kind"]); self.assertIn("next 10 years", r["say"]); r = say("Add a task to pay the rent due 2019-05-02"); self.assertIn("over already", r["say"]); self.assertEqual(n, len(get("task")))
        d = dt.date.today() + dt.timedelta(400); self.ok(say(f"Create a task to pay the rent on {d.isoformat()}")); self.assertEqual(d.isoformat(), get("task", "pay the rent")[0]["due"][:10])
    def mac(self): self.folder(); f = self.w["folder"] / "Garden site/Offer.pages"; f.write_text("x"); return pretend_mac.on(self), f
    def test_J044_normal(self): M, f = self.mac(); r = self.ok(say("Open a Pages file in the current project"), "Offer.pages is open in Pages"); self.assertEqual((str(f), "Pages"), M.opened[-1]); self.assertNotIn("Old Editor", r["could"], "an app that is not installed is never offered")
    def test_J044_edge(self):
        M, f = self.mac(); L = M.openers("x.pages"); M.openers = lambda p: L; M.A.pop("Pages"); r = self.ok(say("Open a Pages file in the current project"), "open in TextEdit", "Pages is set for this kind, but it is not here"); self.assertEqual((str(f), "TextEdit"), M.opened[-1])
        M.openers = lambda p: {"all": ["/Applications/Old Editor.app"], "first": "/Applications/Old Editor.app"}; n = len(M.opened); r = say("Open a Pages file in the current project"); self.assertFalse(r["ok"]); self.assertIn("No app on this computer can read Offer.pages", r["say"]); self.assertEqual(n, len(M.opened))
    def test_J046_normal(self):
        self.folder(); r = self.ok(say("Show what EDITH can access"), "EDITH has", "Files: Work"); self.assertTrue(r["actions"]); self.assertEqual({"Agency", "Documents"}, {tools.TOOLS[a["tool"]]["group"] for a in r["actions"]}); self.assertTrue(all(tools.state(tools.TOOLS[a["tool"]])[0] == "ready" for a in r["actions"]))
    def test_J047_normal(self):
        self.folder(); r = self.ok(say("Save this project brief"), "Saved and read back"); f = pathlib.Path(r["path"]); self.assertEqual("Garden site", f.parent.name); t = f.read_text(); self.assertIn("Two revision rounds", t); self.assertIn("Send Maya the mobile preview", t); self.assertTrue(r["confirmed"])
        import hashlib; self.assertEqual(r["sha"], hashlib.sha256(f.read_bytes()).hexdigest()[:12]); store.put("task", {"title": "Choose the font", "status": "open", "due": "", "why": ""}, client="garden"); r = self.ok(say("Save this project brief")); self.assertIn("Choose the font", f.read_text()); self.assertEqual(1, len(list(f.parent.glob("Brief (before*"))), "the version before is kept")
    def test_J047_edge(self):
        self.folder()
        with mock.patch.object(AB, "back", lambda p: b"# Garden site: brief\n\nan older version"): r = self.ok(say("Save this project brief"), "Not confirmed", "older version", "Nothing is lost")
        self.assertFalse(r["confirmed"]); self.assertNotIn("Saved and read back", r["say"]); d = store.get(r["doc"]); self.assertFalse(d["confirmed"]); self.assertIn("Two revision rounds", D.text(d))
    def test_J048_normal(self):
        t = "The weather was fine. Maya wants a green button. We talked for a while about nothing. We promised the preview by Friday. The room was warm. The price is $1,800."; asked = []; ai(lambda q: asked.append(q), self)
        r = self.ok(say(f"Summarize locally when the model is offline: {t}"), "without an AI", "word for word", "did not rewrite, judge or check"); self.assertFalse(asked); self.assertTrue(all(x in t for x in r["lines"])); self.assertIn("We promised the preview by Friday.", r["lines"]); self.assertTrue(r["whole"])
        f = self.folder() / "Garden site/long.txt"; f.write_text(t); self.ok(say("Summarize long.txt without AI"), "of long")
    def test_J048_edge(self):
        t = "Maya wants a green button. " * 3000; r = self.ok(say(f"Summarize locally: {t}"), "too long for me at once", "% is not in this"); self.assertFalse(r["whole"]); self.assertLessEqual(r["read"], AB.MOST); self.assertEqual(len(t.strip()), r["of"])
    def routine(self, *steps): return store.put("routine", {"title": "Morning garden", "steps": list(steps), "status": "active"}, key="morning garden")
    def test_J049_normal(self):
        self.routine(STEP("a", "today", say="Look at today"), STEP("b", "task_add", {"title": "Water the garden"}, ["a"], say="Add the task")); r = self.ok(say("Show what this routine will change"), "without changing anything", "Add the task"); self.assertFalse(get("task", "Water the garden"))
        x = {s["say"]: s for s in r["steps"]}; self.assertEqual("ran", x["Look at today"]["state"]); self.assertEqual("only checked", x["Add the task"]["state"]); self.assertEqual(["Look at today"], x["Add the task"]["after"]); self.assertIn("after look at today", r["say"].lower())
    def test_J049_edge(self): self.routine(STEP("a", "today", say="Look at today"), STEP("b", "gone_tool", say="Water the garden")); r = self.ok(say("What will this routine change"), "Water the garden", "not there any more"); self.assertEqual("gone", r["steps"][1]["state"]); self.assertIn("Not ready: Water the garden", r["say"])
    def stick(self): d = self.home / "Archive stick"; d.mkdir(); (d / "garden plan.txt").write_text("x"); store.meta("folders", [str(self.w["folder"]), str(d)]); return d
    def test_J050_normal(self):
        t = time.time(); r = say("Find a file on an unavailable drive"); self.assertLess(time.time() - t, 3); self.assertEqual("which", r["kind"]); self.assertEqual(["Try again", "Search this computer"], [c["title"] for c in r["choices"]]); r = say("Find the garden plan on the Archive drive"); self.assertEqual("which", r["kind"]); self.assertIn("not connected", r["say"])
        self.folder(); store.put("note", {"title": "Garden plan", "text": "green"}, key="gp"); self.ok(say("search this computer"), "On this computer instead", "Garden plan"); self.stick(); r = self.ok(say("Find the garden plan on the Archive stick"), "1 file", "garden plan.txt"); self.assertFalse(r["late"])
    def test_J050_edge(self):
        d = self.stick(); real = AB.look_in
        def slow(root, W): time.sleep(.5); return real(root, W)
        with mock.patch.object(AB, "WAIT", .1), mock.patch.object(AB, "look_in", slow):
            r = say("Find the garden plan on the Archive stick"); self.assertEqual("which", r["kind"]); self.assertIn("did not answer", r["say"]); self.assertNotIn("garden plan.txt", r["say"]); time.sleep(.8)
        r = self.ok(say("try again"), "after I stopped waiting", "garden plan.txt", "may have changed"); self.assertTrue(r["late"]); self.assertFalse(run("drive_find", what="garden plan", place="Archive stick")["late"], "a late answer is told once")


class Drives(TA.Accounts):
    """a pretend Google with two Drives"""
    for _n in [n for n in dir(TA.Accounts) if n.startswith("test_")]: locals()[_n] = None                  # only the tests below run here
    def both(self, project=None):
        self.drive(self.dfile("p1", "Agency", True), self.dfile("p2", "Holiday pictures", up="p1")); C.sync("drive:personal"); self.drive(self.dfile("a1", "Agency", True), self.dfile("a2", "Price list", up="a1"), self.dfile("a3", "Deep", True, "a1"), self.dfile("a4", "Garden offer", up="a3"), who="agency"); C.sync("drive:agency"); store.meta("project_now", self.w["project"]["id"])
    def test_J045_normal(self):
        self.both(); store.put("project", {"drive": {"ref": "drive:agency|drive:a1", "title": "Agency"}}, id=self.w["project"]["id"]); r = self.ok(say("Search the agency folder"), "agency@me.example", "Price list", "Garden offer"); self.assertNotIn("Holiday pictures", json.dumps(r)); self.assertEqual({"drive:agency"}, {x["via"] for x in r["items"]})
        r = self.ok(say("Search the agency folder for price"), "Price list"); self.assertEqual(1, len(r["items"]))
    def test_J045_edge(self): self.both(); r = say("Search the agency folder"); self.assertEqual("which", r["kind"]); self.assertIn("personal@me.example", r["say"]); self.assertIn("agency@me.example", r["say"]); self.assertNotIn("Price list", r["say"]); r = self.ok(run("folder_search", folder="agency", take=r["choices"][1]["id"])); self.assertEqual(1, len({x["via"] for x in r["items"]}))
    def test_J046_edge(self):
        self.box(); r = self.ok(say("Show what EDITH can access"), "Gmail (agency)"); self.assertEqual("verified", next(s for s in r["sources"] if "Gmail" in s["name"])["state"]); self.expire(); self.A["/mail/history"] = [(401, {})]; self.assertRaises(tools.Refused, C.sync, "gmail:agency"); r = self.ok(say("Show what EDITH can access"), "Not any more: Gmail (agency)", "sign-in has ended", "still here")
        self.assertNotIn("Sources right now: Gmail", r["say"])


class Team(Case):
    def setUp(self): super().setUp(); context.given({}); store.meta("project_now", self.w["project"]["id"]); store.meta("folders", [str(self.w["folder"])]); self.offer = D.save({"agent": "jarvis"}, "Garden proposal", "proposal", [{"id": "a", "head": "Price", "text": "The site costs $1,800.\nTwo revision rounds are included.\nLaunch is on January 20."}], client="garden")
    def test_J051_normal(self):
        store.put("note", {"title": "Maya's budget is a secret", "text": "x", "private": True}, client="garden", key="secret"); context.keep(things=[{"id": self.offer["id"], "kind": "doc", "title": "Garden proposal"}]); r = self.ok(say("Have EDITH finish this proposal")); m = store.get(r["mission"]); self.assertEqual(("edith", "jarvis"), (m["agent"], m["from"])); self.work()
        m = store.get(m["id"]); self.assertEqual("done", m["status"], m["steps"]); h = get("handoff")[0]; self.assertEqual((self.offer["id"], "edith", "jarvis"), (h["doc"], h["to"], h["from"])); self.assertIn(self.w["decision"]["id"], h["proof"]); self.assertIn(self.w["call"]["id"], h["proof"]); self.assertNotIn(get("note", "budget")[0]["id"], h["proof"]); self.assertIn("because it is private", r["say"])
    def test_J051_edge(self):
        """the client's permission ends after he asked and before EDITH takes the paper"""
        P = store.put("permission", {"title": "Use Maya's call notes", "until": (dt.datetime.now().astimezone() + dt.timedelta(hours=1)).isoformat(), "covers": [self.w["call"]["id"]]}, client="garden", key="perm"); context.keep(things=[{"id": self.offer["id"], "kind": "doc", "title": "x"}]); r = self.ok(say("Have EDITH finish this proposal")); self.assertIn(self.w["call"]["id"], r["went"])
        store.put("permission", {"until": NOW(minutes=-5)}, id=P["id"]); self.work(); m = store.get(r["mission"]); h = get("handoff")[0]; self.assertNotIn(self.w["call"]["id"], h["proof"]); self.assertEqual([self.w["call"]["id"]], h["left"]); self.assertIn("ended before the hand-over", m["steps"][0]["out"]["say"])
        store.put("permission", {"title": "Work with Garden & Stone's papers", "until": NOW(minutes=-5)}, client="garden", key="all"); r = self.ok(say("Have EDITH finish the garden proposal")); self.work(); m = store.get(r["mission"]); self.assertEqual("skipped", m["steps"][0]["status"]); self.assertFalse(m["status"] == "done"); self.assertIn("Stopped before anything went over", m["steps"][0]["why"])
    def report(self, *steps, status="done"):
        return store.put("mission", {"title": "Check the price feed", "goal": "check the price feed", "agent": "friday", "status": status, "answer": "", "origin": self.job["id"], "steps": [{**STEP(i, "today", say=s), "status": st, "out": {"say": o} if o else None, "why": w} for i, s, st, o, w in steps], "ended": time.time(), "from": "jarvis"}, by="friday")
    @property
    def job(self): return store.put("mission", {"title": "Morning check", "goal": "", "agent": "jarvis", "status": "done", "steps": [], "answer": ""}, key="morning")
    def test_J052_normal(self): m = self.report(("a", "Read the feed", "done", "The feed is 14 minutes old.", ""), ("b", "Find the cause", "done", "The feed program was closed.", "")); r = self.ok(say("Bring FRIDAY's report back here"), "FRIDAY's report on Check the price feed", "now with Morning check", "14 minutes old"); self.assertTrue(r["whole"]); self.assertEqual([r["report"]], store.get(self.job["id"])["reports"]); self.assertEqual(1, len(get("report")))
    def test_J052_edge(self): self.report(("a", "Read the feed", "done", "The feed is 14 minutes old.", ""), ("b", "Find the cause", "failed", "", "The log is not there."), status="partly"); r = self.ok(say("Bring FRIDAY's report back here"), "report so far, not finished", "Still missing, 1 of 2 parts", "Find the cause (The log is not there)"); self.assertFalse(r["whole"]); self.assertFalse(get("report")[0]["whole"])
    def advice(self, w, t, day=0, based=("the feed log",)): return store.put("advice", {"title": f"{w}: launch", "agent": w, "about": "launch the garden site", "text": t, "based": list(based), "as_of": (dt.date.today() - dt.timedelta(day)).isoformat()}, key=f"a:{w}", by=w)
    def test_J053_normal(self):
        self.advice("friday", "Wait with the launch until January 25, 2 pages are not tested.", based=["the test list"]); self.advice("edith", "Launch on January 20, the client is ready.", based=["the call with Maya"]); r = self.ok(say("Compare two agents' launch recommendations"), "FRIDAY", "EDITH", "the test list", "the call with Maya", "Still open, I do not decide it", "January 25", "January 20", "FRIDAY says wait")
        self.assertFalse(r["other_days"]); self.assertGreaterEqual(len(r["open"]), 2)
    def test_J053_edge(self): self.advice("friday", "Launch on January 20.", day=9); self.advice("edith", "Launch on January 20."); r = self.ok(say("Compare two agents' launch recommendations"), "did not look on the same day", "may only be out of date", "They say the same"); self.assertTrue(r["other_days"])
    def reviewed(self, rewrite, problems=()):
        t = D.text(self.offer); o = {"answer": "Mostly fine.", "problems": list(problems), "questions": [], "assumptions": [], "rewrite": rewrite}; m = store.put("mission", {"title": "Second opinion on Garden proposal", "goal": "", "agent": "jarvis", "status": "done", "answer": "", "steps": [{**STEP("review", "review_work", {"draft": t, "facts": ["Two revision rounds for Garden & Stone"]}), "status": "done", "out": {"say": "x", "verdict": "needs work", "opinion": o}}]}, by="jarvis"); store.link(m["id"], self.offer["id"], "about"); return t
    def test_J054_normal(self):
        from connector import link; link._ready.cache_clear(); self.addCleanup(link._ready.cache_clear)
        with mock.patch.dict("os.environ", {"OLYMPUS_LINK_ROUTE": "mock"}): r = self.ok(say("Ask GPT to review the garden proposal"), "Nothing else goes out"); self.work(); a = get("approval"); self.assertTrue(a, "the words only go out after his yes")
        self.assertEqual("waiting", store.get(r["mission"])["status"]) if r.get("mission") else None; t = self.reviewed(D.text(self.offer).replace("Two revision rounds are included.", "Two revision rounds are included, a third costs extra."), [{"severity": "minor", "what": "A third round is not covered", "fix": "Say what a third round costs"}]); r = self.ok(say("Check the suggestions"), "Say what a third round costs", "1 change stands"); self.assertEqual(1, len(r["good"]))
    def test_J054_edge(self):
        t = self.reviewed(D.text(self.offer).replace("$1,800", "$2,400"), [{"severity": "major", "what": "87% of clients ask for three rounds", "fix": "Offer three"}]); r = self.ok(say("Check the suggestions"), "$2400 stands in none of your papers", "87%"); self.assertFalse(r["good"]); r = say("Apply the verified suggestions"); self.assertFalse(r["ok"]); self.assertIn("stays as it is", r["say"]); self.assertEqual(t, D.text(store.get(self.offer["id"])))
    def test_J055_normal(self):
        t = D.text(self.offer); self.reviewed(t.replace("Two revision rounds are included.", "Two revision rounds are part of the price.").replace("$1,800", "$9,999")); r = self.ok(say("Apply the verified suggestions"), "1 suggestion went into a new version", "In: Two revision rounds are included.", "Not in:", "because $9999 stands in none of your papers"); self.assertIn("part of the price", r["text"]); self.assertIn("$1,800", r["text"]); self.assertEqual(t, D.text(store.get(self.offer["id"])), "the first version is not touched")
    def test_J055_edge(self):
        t = D.text(self.offer); self.reviewed(t.replace("Two revision rounds are included.", "Two revision rounds are part of the price.").replace("Launch is on January 20.", "We launch on January 20.")); store.put("doc", {"sections": [{"id": "a", "head": "Price", "text": "The site costs $1,900.\nThree revision rounds are included.\nLaunch is on January 20."}]}, id=self.offer["id"], by="owner")
        r = self.ok(say("Apply the verified suggestions"), "changed since the review", "you changed this part since the review"); self.assertIn("Three revision rounds", r["text"]); self.assertIn("$1,900", r["text"]); self.assertIn("We launch on January 20.", r["text"])
    def test_J056_normal(self):
        asked = []; ai(lambda q: asked.append(q) or f"Answer {len(asked)}: launch on January 20.", self); r = self.ok(say("Ask each agent to investigate independently: when do we launch")); self.work(); m = store.get(r["mission"]); self.assertEqual("done", m["status"], m["steps"]); self.assertEqual(3, len(asked)); self.assertEqual({"jarvis", "friday", "edith"}, {a["agent"] for a in get("advice")}); self.assertNotIn("Answer 1", "".join(asked), "no one sees another's answer")
        with mock.patch.object(missions, "spent", lambda: {"ai": missions.limits()["ai"] - 1, "calls": 0, "usd": 0}): r = self.ok(say("Ask each agent to investigate independently: why is it slow"), "allows only 1 question more", "were not asked"); self.assertEqual(["jarvis"], r["asked"])
        with mock.patch.object(missions, "spent", lambda: {"ai": 999, "calls": 0, "usd": 0}): self.assertIn("used up", say("Ask each agent to investigate independently: why is it red")["say"])
    def test_J056_edge(self):
        m = store.put("mission", {"title": "Each agent alone", "goal": "", "agent": "jarvis", "status": "running", "ceiling": 1, "steps": [], "answer": ""}); n = len(get("mission"))
        for t, a in (("agents_each", {"what": "do it for me"}), ("agent_give", {"who": "edith", "what": "Garden proposal"})): r = tools.call(t, a, "friday", m["id"], "a"); self.assertEqual("denied", r["kind"], r); self.assertIn("cannot give it on", r["say"])
        self.assertEqual(n, len(get("mission")))
    def live(self, beat): return store.put("mission", {"title": "Check the feed", "goal": "", "agent": "friday", "status": "running", "answer": "", "steps": [{**STEP("a", "today", say="Read the feed"), "status": "running", "run": "r1", "since": beat, "beat": beat}, {**STEP("b", "today", {}, ["a"], say="Tell him"), "status": "todo"}]})
    def test_J057_normal(self): self.live(time.time() - 20); r = self.ok(say("Who is working on what"), "FRIDAY: Check the feed, read the feed (last sign just now)", "EDITH: free"); self.assertEqual(1, r["busy"]); self.assertFalse(r["silent"])
    def test_J057_edge(self): self.live(time.time() - 700); r = self.ok(say("Who is working on what"), "No sign of life since 11 minutes ago", "try again"); self.assertEqual(["Check the feed"], r["silent"])
    def mine(self, first="done"):
        a = {**STEP("a", "today", say="Read the call"), "status": first, "since": time.time(), "beat": time.time(), **({"run": "r1"} if first == "running" else {"out": {"say": "Read."}})}
        return store.put("mission", {"title": "Finish the garden proposal", "goal": "finish the garden proposal", "agent": "edith", "status": "running", "answer": "", "steps": [a, {**STEP("b", "today", {}, ["a"], say="Write the price"), "status": "todo"}]})
    def test_J058_normal(self):
        m = self.mine(); r = self.ok(say("Take this over from EDITH"), "JARVIS has Finish the garden proposal now", "1 step done by EDITH stays as it is", "Next: Write the price"); x = store.get(m["id"]); self.assertEqual(("jarvis", "edith"), (x["agent"], x["from"])); self.assertEqual("edith", x["steps"][0]["by"]); self.assertEqual("Read.", x["steps"][0]["out"]["say"]); self.assertEqual("finish the garden proposal", x["goal"]); self.assertFalse(x["steps"][1].get("by"))
    def test_J058_edge(self):
        m = self.mine("running"); r = self.ok(say("Take this over from EDITH"), "EDITH is still writing", "nothing is written twice"); x = store.get(m["id"]); self.assertEqual(("running", "edith"), (x["steps"][0]["status"], x["steps"][0]["by"])); self.assertEqual("r1", x["steps"][0]["run"], "the step that is being written goes on"); self.assertEqual(["a"], r["writing"]); self.assertEqual("todo", x["steps"][1]["status"])
    def test_J059_normal(self):
        r = self.ok(say("Share this project decision with FRIDAY"), "FRIDAY knows this now", "Two revision rounds"); k = get("shared"); self.assertEqual(1, len(k)); self.assertEqual("friday", k[0]["to"]); self.ok(say("What does FRIDAY know about the project"), "Two revision rounds"); self.assertFalse(TM.told("edith")); from core import brain; self.assertIn("Two revision rounds", json.dumps(brain.known("friday"), default=str)) if hasattr(brain, "known") else None
    def test_J059_edge(self):
        n = store.put("note", {"title": "Garden notes", "text": "Maya is getting divorced, be gentle.\nDecision: we launch on January 20.\nHer card number ends in 4411."}, key="gn", client="garden"); context.keep(things=[{"id": n["id"], "kind": "note", "title": "Garden notes"}]); r = self.ok(say("Share this decision with FRIDAY"), "we launch on January 20", "2 lines of Garden notes stayed with you"); k = json.dumps(get("shared")); self.assertNotIn("divorced", k + r["say"]); self.assertNotIn("4411", k + r["say"])
    def failed(self):
        context.keep(things=[{"id": self.offer["id"], "kind": "doc", "title": "x"}]); store.put("permission", {"title": "Work with Garden & Stone's papers", "until": NOW(minutes=-5)}, client="garden", key="all"); r = self.ok(say("Have EDITH finish this proposal")); self.work(); return store.get(r["mission"])
    def test_J060_normal(self): m = self.failed(); r = self.ok(say("Show why this handoff failed"), "JARVIS handed finish Garden proposal to EDITH", "It broke at", "permission", "2 steps after it were left out"); self.assertEqual(m["id"], r["mission"]["id"]); self.assertEqual("pack", r["broke"]); s = r["steps"][0]; self.assertEqual("Garden proposal", s["in"]["doc"]); self.assertEqual("skipped", s["state"]); self.assertTrue(r["events"])
    def test_J060_edge(self):
        m = self.failed(); L = store.logs(ref=m["id"], limit=50); a = len(self.ok(say("Show why this handoff failed"))["events"]); l = L[0]
        with mock.patch("time.time", lambda: l["at"]): store.log(l["agent"], l["what"], ref=m["id"], level=l["level"], **l["data"])
        r = self.ok(say("Show why this handoff failed"), "written twice; I count it once"); self.assertEqual(a, len(r["events"])); self.assertEqual(1, r["twice"])
