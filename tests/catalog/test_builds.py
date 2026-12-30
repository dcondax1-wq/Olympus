"""The extra builds of docs/os/queue/X_BUILDS.md that stand on records alone: the map of his work, promises on both sides, skills, failures as tests, bot incidents, niche bets, AI scoreboard, his own routine work."""
import datetime as dt, re, time, unittest
from tests.catalog.kit import NOW, Case, get, mail, say, whole
from core import context, store, tools, tools_map as M, tools_watch, when
P = store.put


class Map(Case):
    """X08: a private map of his work, and why something is late"""
    def ties(self): return {(e["how"], store.get(e["b"])["title"] if "title" in store.get(e["b"]) else store.get(e["b"])["name"]) for e in M.threads(self.w["project"])[1]}
    def test_X08_normal(self):
        g = {"client": "garden"}; P("draft", {"title": "Proposal for Garden & Stone", "type": "proposal", "text": "5 pages"}, source=self.w["call"]["id"], **g); P("site", {"title": "Garden & Stone", "state": "review"}, **g); P("invoice", {"title": "Garden start payment", "total": 90000, "status": "sent"}, **g); P("thread", {"title": "Photos", "msgs": [], "who": ["maya@garden.example"], "ids": []}, **g)
        r = self.ok(say("Show me a map of my work for the garden project"), "each with its proof"); K = {n["kind"] for n in r["nodes"]}; self.assertLessEqual({"project", "contact", "call", "thread", "decision", "draft", "site", "invoice", "task"}, K)
        for e in r["ties"]: self.assertTrue(e["proof"]["words"] and e["proof"]["day"] and store.get(e["proof"]["id"]), e)
        self.assertTrue(any(e["how"] == "comes from" and e["a"] == self.w["task"]["id"] and "mobile preview" in e["proof"]["words"] for e in r["ties"]), "the task cites the sentence of the call")
        self.assertFalse([n for n in r["nodes"] if n["title"] == "Maya Lund"], "another client is not on it")
        say("Open the garden project"); self.ok(say("Add a task Build the gallery to the garden project"), "in Garden site"); self.ok(say("Build the gallery comes after Send Maya the mobile preview")); self.ok(say("Send Maya the mobile preview waits for the photos from Maya"))
        r = self.ok(say("Why is this delayed?"), "waits for the photos", "Maya Cole's turn"); self.assertEqual([self.w["project"]["id"], self.w["task"]["id"]], [s["id"] for s in r["chain"][:2]]); self.assertTrue(all(s["proof"] for s in r["chain"][1:]))
    def test_X08_edge(self):
        """take the tie away and the answer changes; what is only alike is never a tie"""
        a = P("task", {"title": "Collect the plant pictures", "status": "open", "due": NOW(days=-3), "why": ""}); b = P("task", {"title": "Build the gallery", "status": "open", "due": "", "why": "", "project": self.w["project"]["id"], "after": [a["id"]]})
        r = self.ok(say("Why is the garden site late?"), "Build the gallery", "Collect the plant pictures", "should have been done"); self.assertEqual([self.w["project"]["id"], b["id"], a["id"]], [s["id"] for s in r["chain"]]); self.assertIn("comes first", r["chain"][-1]["proof"]["words"])
        self.ok(say("Build the gallery no longer waits for the plant pictures"), "no longer waits"); r = self.ok(say("Why is the garden site late?"), "prove nothing"); self.assertEqual([], r["chain"]); self.assertEqual("open", store.get(a["id"])["status"])
        self.ok(say("Undo that")); self.ok(say("Why is the garden site late?"), "Collect the plant pictures")
        r = say("Untie the dentist from the hosting bill"); self.assertFalse(r["ok"]); self.assertIn("not tied", r["say"])


class Promises(Case):
    """X15: what was promised on both sides, and what is missing"""
    def test_X15_normal(self):
        P("call", {"title": "Call on Tuesday", "text": "Maya will send the photos by Friday. I'll send the price list by Friday.", "start": "2026-12-22T10:00:00-05:00"}, client="garden"); P("draft", {"title": "Price list", "text": "Five pages: $1,800"}, client="garden")
        r = self.ok(say("Show the promise timeline for Garden & Stone"), "3 promises", "2 yours", "Maya Cole promised \"Send the photos\", until Friday, December 25"); T = {x["what"]: x for x in r["rows"]}
        self.assertEqual("Maya Cole", T["Send the photos"]["who"]); self.assertIn("Friday, December 25", T["Send the photos"]["until"]); self.assertIn("nothing is there", T["Send the photos"]["state"])
        L = next(x for k, x in T.items() if "price list" in k); self.assertEqual((1, "you"), (len(L["made"]), L["who"])); self.assertNotIn(L["id"], [m["id"] for m in r["missing"] if "price" in m["what"]]); self.assertEqual("Send Maya the mobile preview", store.get(next(x for k, x in T.items() if "mobile preview" in k)["task"])["title"])
        self.ok(say("What did Maya Cole promise us?"), "Send the photos", "Call on Tuesday")
        say("Tell me when a promise is late"); w = next(iter(store.find("lookout"))); tools_watch.look(w); A = [a["title"] for a in store.find("alert")]; self.assertTrue(any("Maya Cole promised" in a and "That day is over" in a for a in A)); n = len(A); tools_watch.look(store.get(w["id"])); self.assertEqual(n, len(store.find("alert")), "told once")
    def test_X15_edge(self):
        """a maybe is no promise, a cancelled one is over, a note nobody confirmed does not count, photos that came are done"""
        for t, d, s in (("Maya might send a video. She will send the logo by Friday. I'll send the hosting offer by Friday.", 22, ""), ("She no longer needs the hosting offer, that is cancelled.", 24, ""), ("I'll send the wedding plan by Friday.", 22, "draft")): P("call", {"title": f"Call {d}", "text": t, "start": f"2026-12-{d}T10:00:00-05:00", "status": s}, client="garden")
        r = self.ok(say("Show the promise timeline for Garden & Stone"), "Cancelled later"); T = {x["what"].lower(): x["state"] for x in r["rows"]}; self.assertNotIn("Maya Cole promised \"Send a video", r["say"]); self.assertEqual("cancelled later", next(v for k, v in T.items() if "hosting offer" in k)); self.assertIn("maybe", next(v for k, v in T.items() if "wedding" in k)); self.assertFalse([m for m in r["missing"] if "hosting" in m["what"] or "wedding" in m["what"]])
        self.assertIn("Send the logo", [m["what"] for m in r["missing"]])
        mail("Logo", ("Maya Cole <maya@garden.example>", "Here is our logo.", 1, {"files": ["logo.png"]})); r = self.ok(say("Show the promise timeline for Garden & Stone")); self.assertNotIn("Send the logo", [m["what"] for m in r["missing"]])


def fake(name, fn, level="read", **params): return tools.tool(name, name.replace("_", " ").capitalize(), "Missions and memory", level, {k: {"type": "string"} for k in params}, need=[k for k, v in params.items() if v])(fn)
class Skills(Case):
    """X11: a routine that proved itself becomes a skill with tests and versions. X31: what he does by hand, measured"""
    def setUp(self):
        super().setUp(); self.mail = {"thread": "t1", "count": 3}; self.seen = []; was = dict(tools.TOOLS); self.addCleanup(lambda: (tools.TOOLS.clear(), tools.TOOLS.update(was)))
        fake("mailbox_look", lambda ctx, box="": {"say": "3 new mails.", **self.mail}, box=True); fake("recap_note", lambda ctx, about="", text="": self.seen.append(about) or {"say": f"Noted {about}."}, "write", about=True, text=False)
        from core.missions import step; self.r = P("routine", {"title": "Mail recap", "steps": [step("a", "mailbox_look", {"box": "{box}"}, say="Look at the mail"), step("b", "recap_note", {"about": "$a.thread"}, ["a"], say="Write the recap")], "params": {"box": "agency"}, "needs": [], "project": None, "from": None, "goal": "Look at my mail and write a recap"}, key="mail recap", by="owner")
    def test_X11_normal(self):
        r = self.ok(say("Turn Mail recap into a skill"), "Mail recap", "only these 2 tools", "2 tests passed"); k = store.get(self.r["id"])["skill"]; self.assertEqual((["mailbox_look", "recap_note"], "ready"), (k["tools"], k["state"])); self.assertEqual([["count", "thread"], None], [t["gives"] for t in k["tests"]]); self.assertEqual([], self.seen, "its tests write nothing")
        r = self.ok(say("Do I have a skill for a mail recap"), "Mail recap"); self.assertNotIn("steps", r["skills"][0], "a list carries no instructions"); self.assertEqual(["box"], r["skills"][0]["inputs"]); self.assertEqual(2, len(self.ok(say("Show the mail recap skill"), "Look at the mail", "Example")["steps"]))
        say("Look at my mail and write a recap"); self.work(); self.assertEqual(["t1"], self.seen, "his own words start it")
        """the mail service renames a field: the skill says so, does not run, is repaired, and the version before stays"""
        old = 1; self.mail = {"thread_id": "t2", "count": 3}; r = self.ok(say("Test my skills"), "needs repair", "no longer"); self.assertEqual("repair", r["skills"][0]["state"]); r = say("Run mail recap"); self.assertFalse(r["ok"]); self.assertIn("needs repair first", r["say"]); self.assertEqual(["t1"], self.seen)
        r = self.ok(say("Repair the mail recap skill"), "gives thread_id instead of thread", f"Version {old} is kept"); say("Run mail recap"); self.work(); self.assertEqual(["t1", "t2"], self.seen); self.assertEqual([1], [v["version"] for v in say("Show the mail recap skill")["versions"]])
        r = self.ok(say(f"Go back to version {old} of the mail recap skill"), "does not work with today's tools"); self.assertEqual("$a.thread", store.get(self.r["id"])["steps"][1]["args"]["about"]); self.mail = {"thread": "t3", "count": 1}; say("Run mail recap"); self.work(); self.assertEqual("t3", self.seen[-1], "the provider went back, so the old version runs again")
    def test_X11_edge(self):
        """a tool that is gone, a tool slipped in, a job that failed: none of them runs or becomes a skill"""
        say("Turn Mail recap into a skill"); r = store.get(self.r["id"]); store.put("routine", {"steps": [*r["steps"], {**r["steps"][1], "id": "c", "tool": "task_add", "args": {"title": "x"}, "say": "Add a task"}]}, id=r["id"], by="owner"); n = len(get("task")); r = say("Run mail recap"); self.assertFalse(r["ok"]); self.assertIn("not on its list", r["say"]); self.assertEqual(n, len(get("task"))); say("Undo that")
        store.put("routine", {"steps": self.r["steps"]}, id=self.r["id"], by="owner"); tools.TOOLS.pop("recap_note"); r = self.ok(say("Test the mail recap skill"), "not there any more"); r = self.ok(say("Repair the mail recap skill"), "cannot repair", "left it as it was"); self.assertEqual("recap_note", store.get(self.r["id"])["steps"][1]["tool"]); self.assertFalse(say("Run mail recap")["ok"])
        m = P("mission", {"title": "Broken job", "status": "failed", "steps": self.r["steps"], "goal": "x", "agent": "jarvis", "source": "said"}); r = say("Make a skill from Broken job"); self.assertFalse(r["ok"]); self.assertIn("did not end well", r["say"]); self.assertEqual(1, len([x for x in get("routine") if x.get("skill")]))
    def sat(self, project, days, minutes, *L):
        """he typed these one after the other, that long apart"""
        for i, (t, d) in enumerate(L):
            c = P("chat", {"agent": "jarvis", "text": t, "say": "", "did": d, "ok": True, "mission": None, "things": [], "project": project, "used": []}); at = time.time() - days * 86400 + i * minutes * 60
            with store.db() as x: x.execute("UPDATE records SET made=? WHERE id=?", (at, c["id"]))
    def test_X31_normal(self):
        lund = P("project", {"title": "Lund site", "status": "active"}, client="lund")["id"]; g = self.w["project"]["id"]
        for p, d in ((g, 6), (g, 4), (lund, 2)): self.sat(p, d, 3, ("Show my agenda for today", "agenda_show"), ("Show my open tasks", "task_list"), (f"Add a task to call the printer about job {d}", "task_add"))
        r = self.ok(say("What should I automate?"), "3 times", "3 commands each time", "6 minutes", "1 command", "after it has run three times"); f = r["found"][0]; self.assertEqual(({"commands": 3, "yes": 0}, {"commands": 1, "yes": 0}, 360, None, 2), (f["before"], f["after"], f["measured_seconds"], f["estimate_minutes"], f["projects"]))
        n = len(get("task")); r = self.ok(say("Automate that as Day start"), "3 commands before, 1 now", "Garden site", "Lund site"); self.assertEqual([True, True], [t["ready"] for t in r["proof"]]); self.assertEqual(2, len({t["id"] for t in r["proof"]})); self.assertEqual(n, len(get("task")), "the trial wrote nothing")
        s = r["routine"]; self.assertEqual("{title}", s["steps"][2]["args"]["title"], "what changed each time is an input"); self.ok(say("Run Day start")); self.work(); self.assertEqual(n + 1, len(get("task")))
        self.assertIn("Estimated, your own number", (say("Checking my agenda takes me 10 minutes"), whole(say("What should I automate?")))[1])
    def test_X31_edge(self):
        """twenty done tasks prove no saved time; twice is chance; a routine that runs already is no work by hand"""
        [P("task", {"title": f"Job {i}", "status": "done"}) for i in range(20)]; r = self.ok(say("What should I automate?"), "20 tasks as done", "nothing about time saved"); self.assertEqual([], r["found"])
        for d in (3, 2): self.sat("", d, 1, ("Show my open tasks", "task_list"), ("Show my agenda for today", "agenda_show"))
        self.assertEqual([], say("What should I automate?")["found"]); self.sat("", 1, 60, ("Show my open tasks", "task_list"), ("Show my agenda for today", "agenda_show")); self.assertEqual([], say("What should I automate?")["found"], "an hour apart is not one sitting")
        self.assertFalse(say("Automate that as Nothing")["ok"])


class Mistakes(Case):
    """X25: a mistake becomes a test without names, wrong against the old code, right against the repaired code"""
    LIST = "Business name,Phone,Website,Town,Contact,Email\nZebulon Yoga LLC,(301) 867-5309,https://zebulonyoga.com,Frederick,Priscilla Vantongeren,priscilla@zebulonyoga.com\nZEBULON YOGA,301-867-5309,,Frederick,,\n"
    def older(self, *change):
        """a copy of Olympus as it was before the repair"""
        import shutil, tempfile, pathlib
        from tests.catalog.kit import ROOT
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(d.cleanup); r = pathlib.Path(d.name)
        for f in [*(ROOT / "core").glob("*.py"), *(ROOT / "core/mac").glob("*.py"), *(ROOT / "core/adapters").glob("*.py"), *(ROOT / "friday").glob("*.py"), *(ROOT / "agency").glob("*.*"), *(ROOT / "agency/autopilot").glob("*.py"), *(ROOT / "agency/nightly").glob("*.py"), *(ROOT / "agency/os").glob("*.*"), *(ROOT / "engine").glob("cme*.py"), ROOT / "engine/__init__.py", ROOT / "engine/instruments.py"]:
            if f.is_file(): t = r / f.relative_to(ROOT); t.parent.mkdir(parents=True, exist_ok=True); shutil.copy(f, t)
        for f, a, b in change: s = (r / f).read_text(); self.assertIn(a, s); (r / f).write_text(s.replace(a, b))
        return r
    BUG = ("agency/os/leads.py", "        if dom and dom in ids or nm in ids: return c, []\n        if ph and ph in ids:", "        if False:")
    def test_X25_normal(self):
        from core import missions, replay, tools_mistakes as X
        (self.home / "import").mkdir(exist_ok=True); (self.home / "import/zebulon.csv").write_text(self.LIST); m = missions.start("Bring in the list", [missions.step("a", "lead_import", {"file": "zebulon.csv", "go": True}, say="Read the list")], "edith", source="said"); self.work(); self.assertEqual("done", store.get(m["id"])["status"])
        r = self.ok(say("That made a duplicate lead for Zebulon Yoga, make a test of it"), "stand-ins", "Today it comes out right"); C = r["test"]["case"]; self.assertEqual([{"kind": "lead", "count": 1}], C["expect"]); t = str(C)
        for w in ("Zebulon", "zebulon", "867", "Priscilla", "Vantongeren"): self.assertNotIn(w.lower(), t.lower())
        a, b = C["files"]["import/list.csv"].splitlines()[1:]; self.assertEqual(a.split(",")[0].lower().replace(" llc", ""), b.split(",")[0].lower(), "one name in two spellings, as before"); self.assertEqual(1, len(get("lead")), "his own records were not touched")
        old = self.older(self.BUG); self.assertEqual((False, ["2 records of the kind lead instead of 1"]), ((g := replay.play(C, old))["ok"], g["wrong"]), g); self.assertTrue(replay.play(C, self.older())["ok"], "the same copy with the repair")
        r = self.ok(tools.call("mistakes_run", {"old": str(old)}), "the repair is what helped"); self.assertEqual(("right", "back"), (r["tests"][0]["state"], r["tests"][0]["before"]))
        """a later change brings it back: the lookout says so by itself, once"""
        w = next(iter(store.find("lookout", type="mistakes"))); store.put("lookout", {"at": "an older one"}, id=w["id"]); was = replay.HERE; play = replay.play; self.addCleanup(setattr, replay, "play", play); replay.play = lambda c, root=old, wait=60: play(c, root, wait)
        tools_watch.look(store.get(w["id"])); A = [a for a in store.find("alert") if "is back" in a["title"]]; self.assertEqual(1, len(A)); self.assertIn("instead of 1", A[0]["title"]); self.assertEqual("back", store.find("mistake")[0]["status"]); tools_watch.look(store.get(w["id"])); self.assertEqual(1, len([a for a in store.find("alert") if "is back" in a["title"]]))
    def test_X25_edge(self):
        """still broken, nothing to replay, no other version, and the mistakes that come with Olympus"""
        from core import missions
        m = missions.start("Look for something", [missions.step("a", "task_done", {"task": "Feed Nathaniel's parrot"}, say="Done")], "jarvis", source="said"); self.work(); self.assertIn(store.get(m["id"])["status"], ("failed", "partly")); r = self.ok(say("Turn this mistake into a test"), "goes wrong today too"); self.assertNotIn("nathaniel", str(r["test"]["case"]).lower()); self.assertEqual("open", r["test"]["status"])
        r = self.ok(say("Run the mistake tests against the old version"), "Not repaired yet", "no other version"); self.assertTrue(any(x["title"].startswith("A list with one business") and x["state"] == "right" for x in r["tests"]), "the duplicate lead is guarded in every copy")
        for x in store.find("mission"): store.drop(x["id"])
        missions.start("Only the Mac", [missions.step("a", "mac_lock", {}, say="Lock it")], "jarvis", source="said"); self.work(); self.assertFalse(say("Turn this mistake into a test")["ok"])


class Trouble(Case):
    """X21: one trouble across futures, prop accounts and Kalshi, from records only"""
    def put(self, *E): from friday import journal as J; got = J.add([e for x in E for e in (x if isinstance(x, list) else [x])]); self.assertFalse(got["refused"], got)
    def stale(self):
        """a feed that stops for 50 minutes; two strategies read it, a third one trades events on Kalshi"""
        from tests.catalog.test_trade import T0, ev, q, trade
        self.t = T0; k = dict(bot="Bot C", strategy="C", acct="k1", venue="kalshi", instrument="KXRAIN-26DEC:yes")
        self.put(*[q(T0 + 300 * i) for i in (0, 1, 2, 12, 13)], trade("d1", at=T0 + 300), ev("decision", T0 + 1500, decision="d2", side="buy", qty=1), ev("skip", T0 + 1800, bot="Bot B", strategy="B", acct="p2", decision="d3", why="the price was old", cause="stale"), ev("decision", T0 + 1700, decision="k9", side="buy", qty=1, **k), ev("reject", T0 + 1750, order="o9", why="market closed", **k))
    def test_X21_normal(self):
        self.stale(); r = self.ok(say("Show the incident map", "friday"), "First,", "NQ prices from feed.csv stopped for 50 open minutes", "Bot A", "Bot B", "Not touched: Bot C", "one cause explains it all"); self.assertEqual(["Bot A", "Bot B"], r["bots"]); self.assertIn("Kalshi", r["safe"]["Bot C"]); self.assertEqual(self.t + 600, r["first"]["at"]); self.assertIn("reads the NQ prices", str(r["groups"][0]["how"]) + str(r["groups"][1]["how"]))
        self.assertEqual(2, len(r["groups"]), "Kalshi's rejected order in the same minutes is a trouble of its own"); self.assertEqual(["Bot C"], next(g for g in r["groups"] if g["bots"] != r["bots"])["bots"]); n = len(store.find("trade_event", limit=10000)); say("Show the incident map", "friday"); self.assertEqual(n, len(store.find("trade_event", limit=10000)), "the replay stores nothing")
    def test_X21_edge(self):
        """something else went wrong inside the same gap: the replay does not blame the feed for it; without irregular records nothing is invented"""
        from friday import journal as J; from tests.catalog.test_trade import T0, ev, q, trade
        self.put(*[q(T0 + 300 * i) for i in range(6)], trade("d1", at=T0 + 300)); r = self.ok(say("What went wrong first?", "friday"), "Nothing irregular"); self.assertEqual([], r["groups"])
        self.stale(); self.put(ev("reject", T0 + 1600, order="o5", decision="d2", why="not enough margin")); r = self.ok(say("Show the incident map", "friday"), "would still have gone wrong", "another cause"); self.assertEqual(1, len(r["replay"]["left"]), r["replay"]["left"]); self.assertIn("margin", r["replay"]["left"][0])


class Lab(Case):
    """X19: three offers against what is really on file, and what is left without the best source"""
    ASK = "Compare these three niche offers: booking pages for yoga studios, quote forms for roofers and menus for bakeries"
    def request(self, title, site="Gigsite", pay="", payer="", hours=None, text="", day="", **k): return store.put("opportunity", {"title": title, "site": site, "pay": pay or "not written: they ask for a price", "payer": payer, "hours": hours, "text": text, "status": "open", "deadline": "", "posted": day or time.strftime("%Y-%m-%d"), **k}, source=f"https://{site.lower()}.example/{title[:9]}")
    def fault(self, name, trade): from agency.os import leads as L; L.save({"name": name, "trade": trade, "town": "Frederick"}, [{"code": "form", "fact": "the form goes nowhere", "url": "https://x.example", "how": "opened it"}])
    def test_X19_normal(self):
        self.request("Booking page for a yoga studio", pay="USD 900", payer="Alder Yoga", hours=9); self.request("Yoga studio booking page", site="Otherboard", pay="USD 900", payer="Alder Yoga", hours=9); self.request("Yoga timetable with booking", site="Otherboard", pay="USD 700", payer="Birch Yoga", hours=7)
        self.request("Quote form for a roofer", site="Otherboard", pay="USD 1,200", payer="Clover Roofing", text="You must be a licensed and insured contractor."); n = len(store.find("message", limit=100))
        r = self.ok(say(self.ASK, "edith"), "Test booking pages for yoga studios first", "2 requests", "$800 for about 8 hours", "a license or insurance", "not one sign of demand", "no invoice was paid", "it stays first", "has failed with fewer than 2 of 10", "Nothing is sent")
        self.assertEqual(["booking pages for yoga studios", "quote forms for roofers", "menus for bakeries"], [x["name"] for x in r["ranking"]]); self.assertEqual("licensed and insured" in r["ranking"][1]["blocked"][0]["quote"], True); self.assertFalse(r["without"]["changes"]); self.assertEqual([], r["ranking"][0]["sales"]); self.assertEqual(n, len(store.find("message", limit=100)))
        e = store.find("experiment", type="niche")[0]; self.assertEqual((2, 10, "planned"), (e["yes_if"], e["of"], e["status"])); self.ok(say("1 of 10 asked for a price in the test", "edith"), "It failed", "drawn before we asked"); self.assertEqual("done", store.get(e["id"])["status"])
        """a paid invoice is a sale and is told apart"""
        store.put("invoice", {"title": "Booking page for a yoga studio", "client_name": "Alder Yoga", "total": 900, "currency": "USD", "status": "paid", "sent": "2026-12-01", "due": ""}); r = self.ok(say(self.ASK, "edith"), "Paid so far: booking pages for yoga studios $900", "signs, not sales"); self.assertEqual(900, r["ranking"][0]["sales"][0]["usd"])
    def test_X19_edge(self):
        """one site carries the winner: without it another offer is first, and that is said; found faults alone are no demand; nothing on file means no ranking"""
        self.assertFalse(say(self.ASK, "edith")["ok"]); self.assertEqual([], store.find("experiment", type="niche"))
        self.request("Booking page for a yoga studio", pay="USD 900", payer="Alder Yoga"); self.request("Yoga class booking", pay="USD 600", payer="Birch Yoga"); self.request("Roofer needs a quote form", site="Otherboard", pay="USD 1,200", payer="Clover Roofing"); [self.fault(f"{w} Bakery", "bakery") for w in ("Dune", "Ember", "Fennel", "Grove", "Harbor", "Iris")]
        r = self.ok(say(self.ASK, "edith"), "Test booking pages for yoga studios first", "Without Gigsite", "quote forms for roofers would be first", "not settled", "none of them from Gigsite", "nobody asked for it; there are only 6 faults"); self.assertTrue(r["without"]["changes"]); self.assertTrue(r["experiment"]["without"]["changes"]); self.assertLess(r["ranking"][2]["score"], 3); self.assertEqual("menus for bakeries", r["ranking"][2]["name"])
        self.ok(say("2 of 5 asked for a price in the test", "edith"), "passed the line"); self.assertFalse(say("3 of 10 asked for a price in the test", "edith")["ok"])


class Board(Case):
    """X27: one scoreboard over recorded answers and the computer's own tools; nobody is asked, nothing is set"""
    def chat(self, text, say, route="claude", model="sonnet", ok=True, seconds=4.0, **k): return store.put("chat", {"agent": "jarvis", "text": text, "say": say, "ok": ok, "route": route, "model": model, "seconds": seconds, "things": [], **k}, by="jarvis")
    def test_X27_normal(self):
        from core import brain
        for f in ("one_model", "ask"): self.addCleanup(setattr, brain, f, getattr(brain, f)); setattr(brain, f, lambda *a, **k: self.fail("an AI was asked"))
        Q = "How much is 15% of 80"; self.ok(say(f"Add a test question: {Q}? The right answer is 12"), "Kept as a test question", "I ask none by myself"); self.chat(Q, "15% of 80 is 12.", cost=.02); self.chat(Q + "?", "That is 12.", route="gpt", model="GPT", cost=.01, seconds=2.0)
        W = "Which town is the garden show in"; d = store.put("draft", {"title": "Garden show", "body": "Frederick"}, by="jarvis"); c = self.chat(W, "It is in Frederick.", cost=.03, things=[{"id": d["id"]}]); store.put("draft", {"body": "Frederick, not Baltimore"}, id=d["id"], by="owner"); self.chat(W, "", route="gpt", model="GPT", ok=False, cost=0, seconds=30.0); self.ok(say(f"Add a test question: {W}? The right answer is Frederick"), "2 recorded answers")
        was = store.meta("settings"); r = self.ok(say("Show the model scoreboard"), "This computer: 1 of 1 answer right", "free", "Claude (sonnet): 2 of 2 answers right on 2 of 2 questions, $0.05", "1 time you had to fix it", "GPT: 1 of 2", "1 failed", "This computer alone is enough for 1 of 2 questions", "changed no setting", "Too few answers")
        self.assertEqual({Q: "This computer", W: "Claude (sonnet)"}, r["enough"]); self.assertEqual(was, store.meta("settings")); self.assertEqual({"This computer", "Claude (sonnet)", "GPT"}, {x["who"] for x in r["board"]})
    def test_X27_edge(self):
        """two answers that contradict each other, a cost nobody reported, and a right word with a no in front of it"""
        self.assertFalse(say("Show the model scoreboard")["ok"]); Q = "In which year did the bakery open"; self.chat(Q, "The bakery opened in 1998."); self.chat(Q, "It opened in 2004.", route="gpt", model="GPT", cost=.01, seconds=None); self.ok(say("Use this as a test question, the right answer is 1998"), "In which year did the bakery open")
        r = self.ok(say("Do the AIs contradict each other?"), "contradict each other", "Claude (sonnet) is right", "cost not reported", "time not reported"); C = next(x for x in r["board"] if x["who"].startswith("Claude")); self.assertEqual((None, 1), (C["cost"], C["no_cost"])); self.assertEqual("not reported", next(x for x in r["rows"] if x[0] == "GPT")[3]); self.assertTrue(r["tests"][0]["unknown_price"])
        from core import tools_bench as X; self.assertFalse(X.right("It is not open.", "open")); self.assertTrue(X.right("Yes, it is open.", "open")); self.assertTrue(X.clash("Yes, it is.", "No.")); self.assertFalse(X.clash("80 gives 12", "12 of 80"))


if __name__ == "__main__": unittest.main()
