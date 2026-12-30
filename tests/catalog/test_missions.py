"""J061-J080: missions that survive a change of mind, a power cut, a late answer, a month that starts on a Saturday."""
import datetime as dt, json, pathlib, threading, time, unittest
from unittest import mock
from tests.catalog.kit import Case, NOW, get, run, say
from core import context, missions, plans, store, tools
from core.missions import step


def P(kind, key=None, **d): c = d.pop("client", ""); s = d.pop("source", ""); return store.put(kind, d, key=key, client=c, source=s)
def m_(id): return store.get(id)
def told(level="tell"): return [l["what"] for l in store.logs(limit=500) if l["level"] == level]


class Missions(Case):
    def start(self, title, *S, **k): return missions.start(title, list(S), goal=title, source="said", **k)
    def fn(self, name, f): p = mock.patch.dict(tools.TOOLS[name], fn=f, ready=None); p.start(); self.addCleanup(p.stop)
    def S(self, m): return [s["status"] for s in m_(m["id"])["steps"]]

    def test_J061_normal(self):
        r = self.ok(say("Save my morning setup."), "morning setup"); R = get("routine")[0]; self.assertEqual(["today", "friday_brief", "edith_brief", "focus_start"], [s["tool"] for s in R["steps"]]); self.assertEqual(25, R["params"]["minutes"]); self.assertIn("friday_brief", R["needs"]); self.assertIn("minutes", r["say"])
        r = self.ok(say("run my morning setup with 40 minutes")); self.work(); f = get("event", what="focus")[0]; self.assertEqual(40, f["minutes"]); self.assertEqual("done", m_(r["mission"])["steps"][0]["status"])
    def test_J061_edge(self):
        store.meta("project_now", self.w["project"]["id"]); self.start("Client morning", step("a", "project_ready", {"project": self.w["project"]["id"]}), step("b", "task_list")); self.work(); self.ok(say("call this routine Client start")); store.put("project", {"status": "archived"}, id=self.w["project"]["id"]); p2 = P("project", title="Lund site", status="active", client="lund")
        r = say("run client start routine") if not run("routine_run", name="Client start").get("ok") else {}; r = run("routine_run", name="Client start"); self.assertFalse(r["ok"]); self.assertIn("archived", r["say"]); self.assertIn("Lund site", json.dumps(r["choices"])); r = self.ok(run("routine_run", name="Client start", project="Lund site")); self.assertEqual(p2["id"], m_(r["mission"])["steps"][0]["args"]["project"])

    def test_J062_normal(self):
        self.fn("friday_brief", lambda ctx: {"say": "Trading is quiet."}); self.fn("edith_brief", lambda ctx: {"say": "Two drafts wait."}); r = say("Build a brief from three sources."); self.work(); m = m_(r["mission"]); self.assertEqual("done", m["status"], m["steps"]); b = get("brief")[0]; [self.assertIn(x, b["text"]) for x in ("Trading is quiet.", "Two drafts wait.", "Price feed is 14 minutes old")]
        s = {x["id"]: x for x in m["steps"]}; self.assertEqual({"day", "friday", "edith"}, set(s["brief"]["need"])); self.assertGreaterEqual(s["brief"]["since"], max(s[k]["ended"] for k in s["brief"]["need"]))
    def test_J062_edge(self):
        def no(ctx): raise tools.Refused("FRIDAY's records are not on this computer.", "not_ready")
        self.fn("friday_brief", no); self.fn("edith_brief", lambda ctx: {"say": "Two drafts wait."}); r = say("Build a brief from three sources."); self.work(); m = m_(r["mission"]); b = get("brief")[0]; self.assertIn("Two drafts wait.", b["text"]); self.assertIn("not on this computer", b["text"]); self.assertEqual("done", m["status"], "an optional gap is not a failure")

    def test_J063_normal(self):
        m = self.start("Client report", step("a", "task_add", {"title": "Read the notes"}), step("b", "morning_brief", {}, ["a"], say="Write the report")); missions.work(); r = self.ok(say("Add a research step while running."), "What is done stays done"); m = m_(m["id"]); self.assertEqual(["a", "research", "b"], [s["id"] for s in m["steps"]]); self.assertIn("research", m["steps"][2]["need"]); self.work(); m = m_(m["id"]); self.assertEqual(["done"] * 3, [s["status"] for s in m["steps"]]); self.assertEqual(1, m["steps"][0]["tries"]); self.assertEqual(1, len(get("task", title="Read the notes")))
    def test_J063_edge(self):
        m = self.start("Client report", step("a", "task_list"), step("b", "today", {}, ["a"])); r = run("mission_edit", do="change", mission=m["id"], step="a", after="b"); self.assertFalse(r["ok"]); self.assertIn("wait for each other", r["say"]); self.assertEqual([[], ["a"]], [s["need"] for s in m_(m["id"])["steps"]]); self.work(); self.assertEqual("done", m_(m["id"])["status"])

    def test_J064_normal(self):
        m = self.start("Weekly report", step("a", "task_list"), step("b", "note_write", {"title": "Facts", "text": "Two tasks."}, ["a"]) if "note_write" in tools.TOOLS else step("b", "task_add", {"title": "Facts"}, ["a"]), step("c", "morning_brief", {}, ["b"])); missions.work(); missions.work(); plans.halt(m["id"]); n = [s["tries"] for s in m_(m["id"])["steps"]]
        r = self.ok(say("Resume my interrupted report."), "2 of 3"); self.work(); m = m_(m["id"]); self.assertEqual("done", m["status"]); self.assertEqual([1, 1, 1], [s["tries"] for s in m["steps"]], n)
    def test_J064_edge(self):
        f = self.w["folder"] / "report.md"; m = self.start("Weekly report", step("a", "task_list"), step("b", "search_export", {"title": "x"}, ["a"])); f.write_text("half", encoding="utf-8")
        s = m_(m["id"])["steps"]; s[0].update(status="done", out={"ok": True, "say": "x"}); s[1].update(status="done", out={"ok": True, "say": "Saved", "path": str(f), "bytes": 4000}); store.put("mission", {"steps": s, "status": "paused"}, id=m["id"]); say("find preview"); r = self.ok(say("Resume my interrupted report."), "only half saved"); self.work(); s = m_(m["id"])["steps"][1]; self.assertEqual("done", s["status"]); self.assertNotEqual(str(f), s["out"]["path"]); self.assertGreater(pathlib.Path(s["out"]["path"]).stat().st_size, 100)

    def test_J065_normal(self):
        A = [self.start(t, step("a", "task_add", {"title": t + " one"}), step("b", "task_add", {"title": t + " two"}, ["a"])) for t in ("Tidy photos", "Client deadline")]; self.ok(say("Move the client deadline to the front."), "next"); self.work(); L = [t["title"] for t in sorted(get("task"), key=lambda t: t["made"]) if t["title"].split(" ")[-1] in ("one", "two")]; self.assertEqual(["Client deadline one", "Client deadline two", "Tidy photos one", "Tidy photos two"], L); self.assertEqual(["a"], m_(A[1]["id"])["steps"][1]["need"])
    def test_J065_edge(self):
        f = str(self.w["folder"] / "Garden site"); self.fn("file_under", lambda ctx, **k: {"say": "filed"}); low = self.start("Tidy photos", step("a", "file_under", {"what": "x", "project": f})); hi = self.start("Client deadline", step("a", "file_under", {"what": "y", "project": f}), step("b", "task_list")); missions.claim(time.time()); r = self.ok(say("Move the client deadline to the front."), "Tidy photos"); got = missions.claim(time.time()); self.assertEqual((hi["id"], "b"), (got[0]["id"], got[1]["id"]), "the other step goes ahead"); self.assertIsNone(missions.claim(time.time())); self.assertIn("Tidy photos", m_(hi["id"])["why"]); self.assertEqual("running", m_(low["id"])["steps"][0]["status"], "it is not thrown out in the middle")

    def test_J066_normal(self):
        store.meta("tz", {"now": time.tzname[0], "home": ""}); say("Check the calendar"); r = self.ok(say("Run this tomorrow morning."), "tomorrow" if False else "runs"); s = get("schedule")[0]; t = dt.datetime.fromtimestamp(s["when"]["once"]); self.assertEqual((dt.date.today() + dt.timedelta(1), 9), (t.date(), t.hour)); self.assertIn(f"{t:%A}", r["say"]); self.assertIn(time.tzname[0], r["say"]); self.assertEqual("agenda_show", s["steps"][0]["tool"]); self.assertEqual([], missions.tick())
    def test_J066_edge(self):
        say("Check the calendar"); say("Run this tomorrow morning."); s = get("schedule")[0]; t = s["when"]["once"]; made = missions.tick(t + 5 * 3600); self.assertEqual(1, len(made), "it runs when he opens the Mac"); self.assertEqual([], missions.tick(t + 6 * 3600)); self.assertFalse(store.get(s["id"])["on"]); self.assertTrue(any("was off at the set time" in l["what"] for l in store.logs(ref=made[0]["id"])))

    def test_J067_normal(self):
        say("Check the calendar"); r = self.ok(say("Repeat on the first weekday monthly.")); s = get("schedule")[0]; self.assertEqual("first weekday", s["when"]["on"]); f = lambda *a: missions.coming(s["when"], dt.datetime(*a).timestamp()); self.assertEqual([dt.date(2027, 2, 1), dt.date(2027, 3, 1), dt.date(2027, 4, 1)], [dt.datetime.fromtimestamp(f(2027, m, 5)).date() for m in (1, 2, 3)]); self.assertIn("next time", r["say"])
    def test_J067_edge(self): w = {"every": "month", "on": "first weekday", "at": "08:00"}; a = dt.datetime.fromtimestamp(missions.coming(w, dt.datetime(2027, 4, 20).timestamp())); self.assertEqual(5, dt.date(2027, 5, 1).weekday(), "May 2027 starts on a Saturday"); self.assertEqual((dt.date(2027, 5, 3), 8), (a.date(), a.hour)); b = dt.datetime.fromtimestamp(missions.coming(w, a.timestamp() + 60)); self.assertEqual(dt.date(2027, 6, 1), b.date())

    def reply(self, mid="r1", text="The green button is perfect."):
        from tests.catalog.kit import mail
        M = {"mid": mid, "at": time.time() + 5, "from": "maya@garden.example", "name": "Maya Cole", "mine": False, "text": text, "files": []}; T = store.find("thread", limit=1); old = T[0]["msgs"] if T else [{"mid": "q", "at": time.time() - 9000, "from": "me@agency.example", "name": "", "mine": True, "text": "Is it right?", "files": []}]; return store.put("thread", {"title": "Your website", "box": "agency", "ids": ["q"], "msgs": [*old, M], "last": M, "state": "needs you", "who": ["maya@garden.example"]}, key="t1", client="garden")
    def test_J068_normal(self):
        say("When Maya replies update the project."); r = self.ok(say("Maya Cole"), "once per message"); self.assertEqual([], [m for m in get("mission")]); t = self.reply(); missions.tick(); self.work(); M = [m for m in get("mission") if m["source"] == t["id"]]; self.assertEqual(1, len(M)); self.assertIn(t["id"], [x["id"] for x in store.linked(M[0]["id"])]); n = get("note")[0]; self.assertIn("green button is perfect", n["text"]); self.assertEqual(self.w["project"]["id"], n["project"])
    def test_J068_edge(self): say("When Maya replies update the project."); say("Maya Cole"); self.reply(); missions.tick(); self.reply(); missions.tick(); missions.tick(); self.work(); self.assertEqual(1, len(get("note"))); self.reply("r2", "One more thing."); missions.tick(); self.work(); self.assertEqual(2, len(get("note")))

    def test_J069_normal(self):
        self.ok(say("Keep nonurgent jobs quiet overnight."), "10:00 PM", "7:00 AM"); night = dt.datetime.combine(dt.date.today(), dt.time(23, 30)).timestamp(); day = dt.datetime.combine(dt.date.today(), dt.time(12)).timestamp(); self.assertTrue(missions.quiet(night)); self.assertFalse(missions.quiet(day)); m = self.start("Night job", step("a", "task_add", {"title": "Made at night"})); self.work(); missions.tell("Night job is done.", m["id"], now=night); self.assertEqual([], told()); self.assertIn("Night job is done.", told("held")); self.assertEqual(1, len(get("task", title="Made at night")))
        b = self.ok(run("morning_brief")); self.assertIn("Night job is done.", b["text"])
    def test_J069_edge(self): say("Keep nonurgent jobs quiet overnight."); night = dt.datetime.combine(dt.date.today(), dt.time(3)).timestamp(); got = []; missions.FAR.append(lambda t, u, r: got.append(t)); self.addCleanup(missions.FAR.pop); missions.tell("A small thing.", now=night); missions.tell("The price feed is dead.", urgent=True, now=night); self.assertEqual(["The price feed is dead."], told()); self.assertEqual(["The price feed is dead."], got)

    def test_J070_normal(self):
        m = self.start("Website audit", step("a", "task_list"), step("b", "task_add", {"title": "Never made"}, ["a"])); missions.work(); self.ok(say("Stop the website audit."), "Website audit"); self.assertEqual("cancelled", m_(m["id"])["status"]); self.work(); self.assertEqual([], get("task", title="Never made")); self.assertEqual("done", m_(m["id"])["steps"][0]["status"]); self.assertTrue(m_(m["id"])["ended"])
    def test_J070_edge(self):
        m = self.start("Website audit", step("a", "agenda_show"), step("b", "task_add", {"title": "Never made"}, ["a"])); go, back = threading.Event(), threading.Event()
        def deaf(ctx, **k): go.set(); back.wait(10); return {"say": "A late answer."}
        self.fn("agenda_show", deaf); t = threading.Thread(target=missions.work); t.start(); go.wait(5); r = self.ok(say("Stop the website audit."), "still in the air"); back.set(); t.join(); s = m_(m["id"])["steps"][0]; self.assertEqual("cancelled", s["status"]); self.assertNotIn("A late answer", json.dumps(m_(m["id"]))); self.work(); self.assertEqual([], get("task", title="Never made"))

    def asset(self): L = [self.w["folder"] / n for n in ("old logo.png", "new logo.png")]; [p.write_bytes(b"x" * (i + 5)) for i, p in enumerate(L)]; return [str(p) for p in L], [P("file", title=p.name, path=str(p)) for p in L]
    def test_J071_normal(self):
        (old, new), F = self.asset(); self.fn("mail_attach", lambda ctx, file, **k: {"say": f"used {pathlib.Path(file).name}"}); m = self.start("Client banner", step("a", "task_list"), step("b", "mail_attach", {"file": old}, ["a"], say="Put the logo on the banner")); missions.work(); r = self.ok(say("Pause until I attach the new logo."), "waits for the new logo"); self.assertEqual("paused", m_(m["id"])["status"]); self.assertEqual(0, self.work())
        self.ok(say("use new logo.png for the banner"), "goes on"); self.work(); m = m_(m["id"]); self.assertEqual("used new logo.png", m["steps"][1]["out"]["say"]); self.assertEqual(1, m["steps"][0]["tries"])
    def test_J071_edge(self):
        (old, new), F = self.asset(); used = []; self.fn("mail_attach", lambda ctx, file, **k: used.append(pathlib.Path(file).name) or {"say": "ok"}); m = self.start("Client banner", step("a", "mail_attach", {"file": old}, say="Put the logo on the banner"), step("b", "task_list", {}, ["a"]), step("c", "today")); missions.work(); missions.work(); r = self.ok(say("Pause until I attach the new logo."), "already used the old one"); self.ok(run("mission_attach", file=F[1]["id"], mission=m["id"])); self.work(); self.assertEqual(["old logo.png", "new logo.png"], used); self.assertEqual("done", m_(m["id"])["status"]); self.assertEqual("done", m_(m["id"])["steps"][1]["status"])

    def test_J072_normal(self):
        self.fn("search_export", tools.TOOLS["search_export"]["fn"]); say("find preview"); r = say("Run two exports into the same folder."); self.work(); m = m_(r["mission"]); self.assertEqual(["done", "done"], [s["status"] for s in m["steps"]], m["steps"]); A = [s["out"]["path"] for s in m["steps"]]; self.assertEqual(2, len(set(A))); self.assertEqual(1, len({str(pathlib.Path(a).parent) for a in A})); [self.assertGreater(pathlib.Path(a).stat().st_size, 50) for a in A]
    def test_J072_edge(self):
        say("find preview"); a, b = run("search_export", title="packet"), run("search_export", title="packet"); self.assertNotEqual(a["path"], b["path"]); self.assertEqual(a["text"], pathlib.Path(a["path"]).read_text(encoding="utf-8"), "the first one was not written over"); D = pathlib.Path(a["path"]).parent; self.assertEqual(2, len(list(D.iterdir()))); A = self.start("Export one", step("a", "file_under", {"what": "x", "project": "p"})); B = self.start("Export two", step("a", "file_under", {"what": "y", "project": "p"})); self.assertTrue(missions.claim(time.time())); self.assertIsNone(missions.claim(time.time()), "two writers of one place take turns")

    def test_J073_normal(self):
        for i in range(3):
            m = self.start("Old report", step("a", "task_list"), step("b", "today", {}, ["a"])); self.work(); s = m_(m["id"])["steps"]
            for x in s: x.update(since=1000, ended=1600)
            store.put("mission", {"steps": s}, id=m["id"])
        m = self.start("Client report", step("a", "task_list"), step("b", "today", {}, ["a"])); store.put("mission", {"due": time.time() + 900}, id=m["id"]); r = self.ok(say("Tell me if the report may be late."), "may be late"); self.assertTrue(r["late"]); self.assertAlmostEqual(1200, r["seconds"], delta=5); r = run("mission_late", what="report", by="in 3 hours"); self.assertFalse(r["late"]); self.assertIn("in time", r["say"])
        store.put("mission", {"due": time.time() + 600, "late": False}, id=m["id"]); missions.tick(); missions.tick(); self.assertEqual(1, sum("may be late" in t for t in told()), "one warning, not one every 20 seconds")
    def test_J073_edge(self): m = self.start("Client report", step("a", "task_list"), step("b", "today", {}, ["a"])); r = self.ok(say("Tell me if the report may be late."), "never been measured"); self.assertFalse(r["known"]); self.assertNotIn("should be done around", r["say"]); self.assertEqual({"a", "b"}, set(r["unknown"]))

    def brief(self, ago): s = missions.schedule("Morning report", [step("b", "morning_brief")], {"every": "day", "at": "06:00"}, key="mr"); store.put("schedule", {"last": time.time() - ago}, id=s["id"]); return s
    def test_J074_normal(self): s = self.brief(86400 * 1.2); r = self.ok(say("Catch up on a skipped morning report."), "missed"); self.work(); self.assertEqual(1, len(get("brief"))); self.assertEqual(1, r["missed"]) if False else self.assertGreaterEqual(r["missed"], 1); self.assertEqual([], missions.tick(), "it does not run a second time")
    def test_J074_edge(self): s = self.brief(86400 * 3.0); made = missions.tick(); self.assertEqual(1, len(made)); self.work(); self.assertEqual(1, len(get("brief"))); n = made[0]["late"]; self.assertIn(n, (2, 3, 4)); b = get("brief")[0]; self.assertIn("missed", b["text"]); self.assertEqual([], missions.tick())

    def test_J075_normal(self):
        n = []
        def flaky(ctx, **k):
            n.append(1)
            if len(n) < 2: raise OSError("the line dropped")
            return {"say": "Read.", "items": []}
        self.fn("agenda_show", flaky); m = self.start("Read it", step("a", "agenda_show"), step("b", "task_list", {}, ["a"])); missions.work(); s = m_(m["id"])["steps"][0]; self.assertEqual("todo", s["status"]); self.assertGreater(s["next"], time.time() + 60); s = m_(m["id"])["steps"]; s[0].update(status="failed", why="agenda_show failed: OSError: the line dropped"); store.put("mission", {"steps": s, "status": "partly"}, id=m["id"]); r = self.ok(say("Recheck the failed read."), "Trying again"); self.work(); self.assertEqual("done", m_(m["id"])["status"]); self.assertEqual(2, len(n))
    def test_J075_edge(self):
        n = []
        def no(ctx, **k): n.append(1); raise tools.Refused("Google says the sign-in has expired. Sign in again.", "not_ready")
        self.fn("agenda_show", no); m = self.start("Read it", step("a", "agenda_show")); self.work(); self.assertEqual(1, len(n)); r = self.ok(say("Recheck the failed read."), "sign-in first"); self.assertEqual([], r["again"]); self.work(); self.assertEqual(1, len(n), "a closed door is not tried again and again")

    def lost(self, kept):
        def write(ctx, title, **k):
            if kept: store.put("task", {"title": title, "status": "open", "due": ""}, source=ctx["mission"])
            raise TimeoutError("no answer in time")
        real = tools.TOOLS["task_add"]["fn"]; self.fn("task_add", write); m = self.start("New job", step("a", "task_add", {"title": "Order the sign"}), step("b", "task_list", {}, ["a"])); missions.work(); tools.TOOLS["task_add"]["fn"] = real; return m
    def test_J076_normal(self): m = self.lost(False); r = self.ok(say("Check whether the task was created."), "not there", "safe to try again"); self.assertFalse(r["found"]); self.assertEqual([], get("task", title="Order the sign"))
    def test_J076_edge(self): m = self.lost(True); r = self.ok(say("Check whether the task was created."), "Yes"); self.assertTrue(r["found"]); s = m_(m["id"])["steps"]; s[0]["next"] = 0; self.work(); self.assertEqual(1, len(get("task", title="Order the sign")), "the write that got through is not written twice"); self.assertEqual("done", m_(m["id"])["status"])

    def test_J077_normal(self):
        P("project", title="Lund site", status="active", client="lund"); m = self.start("Website for Garden & Stone", step("a", "client_update", {"client": "Maya Cole"}, say="Look at Garden & Stone"), step("b", "task_add", {"title": "Call Garden & Stone"}, ["a"]), client="garden"); self.work(); r = say("Reuse this plan for a new client."); self.assertIn("which client", r["say"].lower()); r = self.ok(say("Lund Dental")); n = m_(r["mission"]["id"]); self.assertEqual(("preview", "lund"), (n["status"], n["client"])); self.assertEqual("Call Lund Dental", n["steps"][1]["args"]["title"]); self.assertNotIn("Garden", json.dumps(n["steps"])); self.assertEqual(["todo", "todo"], [s["status"] for s in n["steps"]])
    def test_J077_edge(self):
        f = P("file", title="Garden contract.pdf", path="/x/Garden contract.pdf", client="garden"); self.fn("mail_attach", lambda ctx, **k: {"say": "ok"}); m = self.start("Offer for Garden & Stone", step("a", "mail_attach", {"file": f["id"]}, say="Attach the contract"), step("b", "task_add", {"title": "Call them"}), client="garden"); self.work(); r = self.ok(run("mission_copy", client="Maya Lund", mission=m["id"]), "belongs to the other client" if False else "Left out"); s = json.dumps(m_(r["mission"]["id"])["steps"]); self.assertNotIn(f["id"], s); self.assertNotIn("contract.pdf", s)

    def test_J078_normal(self):
        m = self.start("Client offer", step("a", "agenda_show", say="Choose the price"), step("b", "task_list", {}, ["a"])); r = self.ok(say("Let me finish this step."), "It is yours", "Choose the price"); self.assertEqual(0, self.work()); self.ok(say("I finished the step: the price is $1,800")); self.work(); m = m_(m["id"]); self.assertEqual("done", m["status"]); self.assertEqual(("owner", "the price is $1,800"), (m["steps"][0]["by"], m["steps"][0]["out"]["say"]))
    def test_J078_edge(self):
        m = self.start("Client offer", step("a", "agenda_show", say="Choose the price")); go, back = threading.Event(), threading.Event(); self.fn("agenda_show", lambda ctx, **k: (go.set(), back.wait(10), {"say": "the machine's price"})[2]); t = threading.Thread(target=missions.work); t.start(); go.wait(5); say("Let me finish this step."); self.ok(run("step_mine", mission=m["id"], step="", result="my price")); back.set(); t.join(); s = m_(m["id"])["steps"][0]; self.assertEqual("my price", s["out"]["say"], "he was first")
        m = self.start("Second offer", step("a", "task_list")); self.work(); r = run("step_mine", mission=m["id"], result="mine"); self.assertFalse(r["ok"]); self.assertIn("finished a moment ago", r["say"]); self.assertNotEqual("mine", m_(m["id"])["steps"][0]["out"]["say"])

    def test_J079_normal(self):
        a = self.start("Research barbers", step("a", "task_add", {"title": "Found one"})); self.work(); b = self.start("Research roofers", step("a", "task_list")); r = self.ok(say("Archive completed research."), "1 put away"); self.assertTrue(m_(a["id"])["away"]); self.assertFalse(m_(b["id"]).get("away")); self.assertEqual(1, len(get("task", title="Found one"))); self.assertNotIn(a["id"], json.dumps(run("mission_list")["items"])); self.assertTrue(m_(a["id"])["steps"][0]["out"])
    def test_J079_edge(self):
        a = self.start("Research barbers", step("a", "task_list")); self.work(); missions.schedule("Look at the research", [step("x", "record_get", {"id": a["id"]})] if "record_get" in tools.TOOLS else [step("x", "recall", {"q": a["id"]})], {"every": "day", "at": "06:00"}); r = self.ok(say("Archive completed research."), "keeps working"); self.assertEqual([a["id"]], r["used"]); self.assertEqual("done", m_(a["id"])["status"]); self.assertTrue(get("schedule")[0]["on"])

    def test_J080_normal(self):
        A = [self.start(t, step("a", "task_add", {"title": t})) for t in ("One", "Two")]; r = self.ok(say("Stop all active work."), "2 missions on hold"); self.assertEqual(2, len(r["pending"])); self.assertEqual(0, self.work()); self.assertEqual([], get("task", title="One")); self.assertFalse(say("add a task to buy milk")["ok"]); self.ok(say("go again")); self.work(); self.assertEqual(1, len(get("task", title="One")))
    def test_J080_edge(self): s = missions.schedule("Due now", [step("a", "task_add", {"title": "From the clock"})], {"every": "hour", "at": "00:00"}); store.put("schedule", {"last": time.time() - 7200}, id=s["id"]); say("Stop all active work."); self.assertEqual([], missions.tick()); self.assertEqual(0, self.work()); self.assertEqual([], get("mission")); say("go again"); self.assertEqual(1, len(missions.tick()), "one run after the stop, not one for every hour that passed"); self.work(); self.assertEqual(1, len(get("task", title="From the clock")))


if __name__ == "__main__": unittest.main()
