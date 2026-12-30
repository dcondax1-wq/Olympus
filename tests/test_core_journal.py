"""python3 -m unittest tests.test_core_journal   (everything into Obsidian: the queue, the day files, taking back, settings, whole notes, work found). A made-up vault only."""
import os, pathlib, re, shutil, tempfile, threading, time, unittest
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp(); os.environ["TZ"] = "America/New_York"; getattr(time, "tzset", lambda: None)()
os.environ["OLYMPUS_DEVICE"] = "Mac"; NONE = os.environ["OLYMPUS_VAULT"] = tempfile.mkdtemp() + "/none"
from core import journal as J, store, tools, tools_journal
tools.load()
KEY = "sk-" + "ant-api03-" + "Ab1" * 12
def run(n, **a): return tools.TOOLS[n]["fn"]({}, **a)
def chat(text, say, agent="jarvis", **k): return store.put("chat", {"agent": agent, "text": text, "say": say, **k})


class Journal(unittest.TestCase):
    def setUp(self):
        with J.table() as c: c.execute("DELETE FROM journal"); c.execute("DELETE FROM records"); c.execute("DELETE FROM revisions")
        [store.meta(k, None) for k in ("journal", "journal.at", "journal.why", "work.found", "work.done")]; J._names.clear(); self.v = pathlib.Path(tempfile.mkdtemp()) / "Olympus Notes"; (self.v / ".obsidian").mkdir(parents=True); (self.v / "ZEUS Brain").mkdir(); self.on()
    def tearDown(self): shutil.rmtree(self.v.parent, ignore_errors=True)
    def on(self): os.environ["OLYMPUS_VAULT"] = str(self.v)
    def off(self): os.environ["OLYMPUS_VAULT"] = NONE
    def go(self): J.gather(); return J.flush()
    def day(self, dev="Mac", t=None): return J.read(self.v / J.part("Journal", J.day_of(t or time.time()), dev))
    def test_talk_and_answer_land_once(self):
        (self.v / "ZEUS Brain/Prop rules.md").write_text("his"); chat("What are the Prop rules?", "Two losing days end it."); store.put("task", {"title": "Call the baker", "status": "open"}); self.go(); self.go(); store.meta("journal.at", 0); self.go(); s = self.day()
        self.assertEqual(1, s.count("You to JARVIS")); self.assertIn("Two losing days", s); self.assertIn("[[ZEUS Brain/Prop rules|Prop rules]]", s.replace("[[Prop rules]]", "[[ZEUS Brain/Prop rules|Prop rules]]")); self.assertEqual(1, s.count("Call the baker")); self.assertEqual("his", J.read(self.v / "ZEUS Brain/Prop rules.md"))
        self.assertEqual(J.page("Journal", J.day_of(time.time())), J.read(self.v / J.folder("Journal", J.day_of(time.time())) / f"{J.day_of(time.time())}.md"))
    def test_no_vault_waits_and_nothing_is_lost(self):
        self.off(); [chat(f"question {i}", f"answer {i}") for i in range(30)]; self.go(); self.assertEqual(30, J.status()["waiting"]); self.assertIn("30 lines wait", run("journal_status")["say"]); self.on(); self.assertEqual(30, self.go()); s = self.day()
        self.assertTrue(all(s.count(f"question {i} ") == 1 for i in range(30)), s); self.assertEqual(0, J.status()["waiting"])
    def test_crash_between_disk_and_table_repeats_nothing(self):
        J.line("one line", id="abcdef1"); J.flush()
        with J.table() as c: c.execute("UPDATE journal SET state='waiting', text='one line', more='{}'")
        J.flush(); self.assertEqual(1, self.day().count("one line"))
    def test_many_threads(self):
        T = [threading.Thread(target=lambda i=i: (J.line(f"thread {i:02}", id=f"thread{i:02}"), J.flush())) for i in range(20)]; [t.start() for t in T]; [t.join() for t in T]; J.flush(); s = self.day(); self.assertTrue(all(s.count(f"thread {i:02} ") == 1 for i in range(20)), s)
    def test_two_devices_do_not_clash(self):
        J.line("from the Mac"); J.flush(); a = self.day(); p = next(self.v.glob("Journal/*/*.md")); page = p.read_bytes()
        os.environ["OLYMPUS_DEVICE"] = "PC"
        try: J.line("from the PC"); J.flush()
        finally: os.environ["OLYMPUS_DEVICE"] = "Mac"
        self.assertEqual((a, page), (self.day(), p.read_bytes())); self.assertIn("from the PC", self.day("PC"))
    def test_secrets_never_land(self):
        chat(f"my key is {KEY} and my card 4111 1111 1111 1111", f"the password is Hunter22x, long " + "word " * 200); J.note("Videos/x.md", f"# x\n{KEY}", source=f"https://a.example/?t={KEY}"); self.go(); raw = b"".join(f.read_bytes() for f in [*self.v.rglob("*.md"), *pathlib.Path(os.environ["OLYMPUS_HOME"]).glob("core.db*")] if f.suffix == ".md")
        for bad in (KEY, "4111 1111", "Hunter22x"): self.assertNotIn(bad.encode(), raw)
        with J.table() as c: self.assertNotIn(KEY, str([tuple(r) for r in c.execute("SELECT * FROM journal")]))
    def test_long_answer_is_its_own_note(self):
        chat("Tell me about bakeries", "Bakeries. " * 200); self.go(); n = list(self.v.glob("Journal/*/notes/*.md")); self.assertEqual(1, len(n)); self.assertIn("all of it]]", self.day()); self.assertLess(len(self.day()), 1500)
    def test_missions_and_approvals(self):
        m = store.put("mission", {"title": "Find bakeries", "agent": "friday", "status": "done", "ended": time.time(), "steps": [{"id": "s1", "tool": "x", "status": "done", "ended": time.time(), "out": {"say": "9 found"}}]}, by="friday"); a = store.put("approval", {"say": "Send the mail", "status": "waiting"}, by="friday"); self.go(); store.put("approval", {"status": "yes"}, id=a["id"], by="owner"); self.go(); s = self.day()
        for x in ("Mission started: Find bakeries", "9 found (Find bakeries)", "Mission finished", "Needs your OK: Send the mail", "You said yes: Send the mail"): self.assertIn(x, s)
    def test_forty_leads_are_one_line(self):
        [store.put("lead", {"name": f"Shop {i}"}, by="friday") for i in range(40)]; self.go(); s = self.day(); self.assertIn("40 times: lead added", s); self.assertEqual(1, s.count("**FRIDAY:**")); self.assertIn("Shop 39", J.read(next(self.v.glob("Journal/*/notes/*.md"))))
    def test_do_not_write_that_down(self):
        chat("first thing", "ok"); time.sleep(.01); chat("a secret plan", "Fine. " * 200); self.go(); self.assertIn("a secret plan", run("journal_forget")["say"]); s = self.day(); self.assertNotIn("secret", s); self.assertIn("first thing", s); self.assertFalse(list(self.v.glob("Journal/*/notes/*.md")))
        store.meta("journal.at", 0); self.go(); self.assertNotIn("secret", self.day()); chat("don't write that down", "Taken out."); self.go(); self.assertNotIn("don't write", self.day()); self.assertEqual("journal_forget", tools.match("Don’t write that down.".replace("’", "'"))[0])
    def test_switches(self):
        run("journal_set", on=False); chat("while off", "x"); self.go(); run("journal_set", on=True); self.go(); run("journal_set", minutes=60); chat("in the pause", "x"); self.go(); self.assertTrue(J.status()["until"]); run("journal_set", minutes=0); self.go(); run("journal_set", on=False, kind="plans"); store.put("task", {"title": "not this", "status": "open"}); chat("after", "x"); self.go(); s = self.day()
        for x in ("while off", "in the pause", "not this"): self.assertNotIn(x, s)
        self.assertIn("after", s)
    def test_what_he_wrote_is_never_touched(self):
        d = J.day_of(time.time()); p = self.v / J.part("Journal", d, "Mac"); p.parent.mkdir(parents=True); p.write_text("my own words"); J.line("x"); J.flush(); self.assertEqual("my own words", p.read_text()); self.assertEqual(1, J.status()["waiting"]); self.assertTrue(J.status()["why"])
        (self.v / "Videos").mkdir(); (self.v / "Videos/a.md").write_text("his"); self.assertFalse(J.note("Videos/a.md", "x")["ok"]); self.assertEqual("his", (self.v / "Videos/a.md").read_text())
        for bad in ("Inbox/x.md", "Claude/MONEY.md", "ZEUS Brain/x.md", "Videos/../Inbox/x.md", "Videos/.x.md", "/etc/x.md", "Videos/x.txt", "Videos/a:b.md"): self.assertFalse(J.note(bad, "x")["ok"], bad)
    def test_note_door(self):
        self.off(); r = J.note("Videos/Olympus/A film.md", "# A film\n```dataviewjs\nalert(1)\n```\n<script>x</script>", ["video"]); self.assertTrue(r["ok"] and r["waiting"]); self.on(); J.flush(); s = J.read(self.v / "Videos/Olympus/A film.md"); self.assertIn("  - video", s); self.assertNotIn("dataviewjs", s); self.assertNotIn("<script", s)
        self.assertFalse(J.note("Videos/Olympus/A film.md", "# A film\nnew")["waiting"]); self.assertIn("new", J.read(self.v / "Videos/Olympus/A film.md"))
    def test_from_the_dashboards(self):
        x = {"id": "page12345", "at": time.time() * 1000, "app": "Planner", "say": "Task done: Water the plants"}; self.assertEqual(["page12345"], run("journal_add", items=[x, {"id": "../x", "say": "bad"}, 7])["ids"]); run("journal_add", items=[x]); self.assertEqual(1, self.day().count("Water the plants")); self.assertIn("**Planner:**", self.day())
        run("journal_forget"); run("journal_add", items=[x]); self.assertNotIn("Water the plants", self.day())
    def test_one_line_for_what_page_and_core_both_saw(self):
        page = lambda id, app, say, a="": run("journal_add", items=[{"id": id, "at": time.time() * 1000, "app": app, "say": say, "answer": a}]); chat("What is on today?", "Two tasks."); page("dup000001", "You to JARVIS", "What is on today?", "Two tasks."); page("dup000002", "You to JARVIS", "Asked on the page only", "Fine.")
        t = store.put("task", {"title": "Pick photos", "status": "open"}, by="jarvis"); page("dup000003", "Planner", "New task: Pick photos, 2026-12-31"); self.go(); store.put("task", {"status": "done", "pid": "p1"}, id=t["id"], by="owner"); page("dup000004", "Planner", "Done: Pick photos")
        store.put("task", {"title": "Mine", "status": "open", "pid": "p2"}, source="Planner", by="owner"); page("dup000005", "Planner", "New task: Mine"); u = store.put("task", {"title": "Mine too", "status": "open", "pid": "p3"}, source="Planner", by="owner"); self.go(); time.sleep(.01); store.put("task", {"status": "done"}, id=u["id"], by="jarvis"); self.go(); s = self.day()
        for x in ("What is on today?", "Asked on the page only", "New task: Pick photos", "Done: Pick photos", "New task: Mine", "Done: Mine too"): self.assertEqual(1, s.count(x + " ") + s.count(x + ","), x + s)
        page("dup000006", "You to JARVIS", "don't write that down", "Taken out."); self.assertNotIn("don't write", self.day())
    def test_work_found(self):
        old = time.time() - 3 * 86400
        def said(s, t, id): J.line(s, "You to JARVIS", "talk", t, id)
        said("We should sell a menu check to bakeries for 40 dollars a month", old, "idea00001"); said("Remind me later to renew the passport", old, "loose0001"); said("The clap microphone does not work", old, "prob00001"); said("The clap microphone still does not work", time.time() - 60, "prob00002")
        said("The weather widget is not working", old, "prob00003"); said("The weather widget is fixed, works now", time.time() - 50, "prob00004"); said("Remind me to buy flour", old, "loose0002"); store.put("task", {"title": "Buy flour", "status": "done"}); self.go(); r = run("work_find"); t = " | ".join(x["title"] for x in r["items"])
        for x in ("menu check", "passport", "microphone"): self.assertIn(x, t)
        for x in ("weather", "flour"): self.assertNotIn(x, t)
        self.assertEqual(1, t.count("microphone")); s = J.read(self.v / "Claude/Work found.md"); L = re.findall(r"\[\[([^\]#|]+)#\^(\w+)\|", s); self.assertGreaterEqual(len(L), 4); [self.assertIn(f"^{i}", J.read(self.v / f"{p}.md")) for p, i in L]
        self.assertIn("menu check", run("work_found")["say"]); (self.v / "Claude/Work found.md").write_text(re.sub(r"- \[ \] (\*\*Remind me later to renew)", r"- [x] \1", s)); self.assertNotIn("passport", str(run("work_find")["items"])); self.assertNotIn("passport", str(run("work_find")["items"]))
    def test_at_most_ten(self):
        N = "apple bridge candle dragon engine forest guitar harbor island jungle kettle lantern".split(); [J.line(f"Someday look at the {n} {n[::-1]}", "You to JARVIS", "talk", id=f"many{i:05}") for i, n in enumerate(N)]; J.flush(); self.assertEqual(10, len(run("work_find")["items"]))
    def test_runs_by_itself(self):
        stop = threading.Event(); t = tools_journal.start(stop); self.assertTrue(store.find("schedule", asked="work_find:day")); chat("by itself", "yes"); end = time.time() + 15
        while "by itself" not in self.day() and time.time() < end: time.sleep(.1)
        stop.set(); t.join(5); self.assertIn("by itself", self.day())


if __name__ == "__main__": unittest.main()
