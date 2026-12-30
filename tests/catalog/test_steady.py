"""The whole system holds (J689-J694, J698): a saved copy comes back, a cancelled job stays cancelled, the emergency stop, two runners, a hand-off, a failed inbox, a bad build.
python3 -m unittest tests.catalog.test_steady"""
import json, os, pathlib, subprocess, sys, threading, time, urllib.error
from unittest import mock
from core import missions, server, store, tools, tools_copies as copies
from core.mac import fetch
from core.missions import step
from core.tools import tool
from tests.catalog.kit import ROOT, Case, get, mail, run, say, yes

m_ = lambda id: store.get(id)
class Steady(Case):
    def outside(self, f=None):
        """a pretend action outside (level "ask"), counted: how often did it really happen?"""
        self.sent = []
        def go(ctx, what=""): self.sent.append(what); return (f() if f else None) or {"say": f"Delivered: {what}."}
        self.addCleanup(tools.TOOLS.pop, "test_deliver", None); tool("test_deliver", "Deliver a file to the test desk", "Research", "ask", {"what": {"type": "string"}})(go)
    def deliver(self, *what):
        """a mission: a note, then one delivery after the other"""
        return missions.start("Hand over the photos", [step("n", "task_add", {"title": "Pack the photos"}), *[step(f"d{i}", "test_deliver", {"what": w}, [f"d{i - 1}" if i else "n"], say=f"Deliver {w}") for i, w in enumerate(what)]], source="said")
    def wait(self): return [a for a in get("approval", status="waiting")]
    def wipe(self):
        """a new computer: the same home, an empty memory"""
        store._local.c.close(); store._local.path = None; [p.unlink() for p in store.home().glob("core.db*")]

    def test_J689_normal(self):
        self.outside(); m = self.deliver("photos 1", "photos 2"); self.work(); yes({"approval": self.wait()[0]["id"]}); self.work(); d = store.put("draft", {"title": "Mail to Maya", "text": "First words"}); store.put("draft", {"text": "Better words"}, id=d["id"], by="owner")
        self.assertEqual(["photos 1"], self.sent); self.ok(say("Back up everything"), "stays on this computer"); self.wipe(); self.assertEqual([], get("draft"))
        r = say("Restore the last backup"); self.assertEqual("waiting", r["kind"]); r = self.ok(yes(r), "paused", "Deliver photos 2", "nothing ran again"); self.assertEqual(1, len(r["open_jobs"]))
        self.assertEqual("Better words", m_(d["id"])["text"]); self.assertEqual("First words", store.history(d["id"])[0]["data"]["text"]); x = m_(m["id"]); self.assertEqual(("paused", ["done", "done", "todo"]), (x["status"], [s["status"] for s in x["steps"]])); self.assertIn("From the copy", x["why"]); self.assertTrue(get("draft", "better"))
    def test_J689_edge(self):
        self.outside(); m = self.deliver("photos 1", "photos 2"); self.work(); yes({"approval": self.wait()[0]["id"]}); self.work(); p, _ = copies.save(); yes({"approval": self.wait()[0]["id"]}); self.work(); self.assertEqual(["photos 1", "photos 2"], self.sent); self.assertEqual("done", m_(m["id"])["status"])
        r = copies.bring(p); self.work(); self.boot(); self.work(); self.assertEqual(["photos 1", "photos 2"], self.sent); self.assertEqual("done", m_(m["id"])["status"]); self.assertEqual([], r["open"])          # both were done since: the newer state stays
        self.wipe(); copies.bring(p); missions.tick(time.time() + 9e4); self.work(); self.boot(); self.work(); self.assertEqual(2, len(self.sent)); self.assertEqual([], self.wait())                                    # an empty computer does not know: it stays paused and asks nothing by itself
        missions.do(m["id"], "resume"); self.work(); self.assertEqual(2, len(self.sent)); self.assertEqual(1, len(self.wait()))                                                                                     # he goes on: the first one never runs again, the second needs a new yes
    def test_J689_bad(self):
        p, _ = copies.save(); n = len(get(None, limit=5000)); t = p.read_text(); p.write_text(t[: len(t) // 2])
        with self.assertRaises(tools.Refused) as e: copies.bring(p)
        self.assertIn("damaged", str(e.exception)); self.assertEqual(n, len(get(None, limit=5000)))

    def test_J690_normal(self):
        m = missions.start("Tidy the garden photos", [step("a", "task_add", {"title": "Sort the photos"})], source="said"); g, s = missions.claim(time.time()); s["holds"] and None; missions.do(m["id"], "cancel"); self.boot(); self.work()
        x = m_(m["id"]); self.assertEqual("cancelled", x["status"]); self.assertEqual([], [k for s in x["steps"] if s["status"] == "running" for k in s.get("holds", [])]); self.assertFalse(get("task", "Sort the photos"))
    def test_J690_edge(self):
        s = missions.schedule("Morning list", [step("a", "task_add", {"title": "Written by the clock"})], {"every": "hour", "at": "00:00"}); store.put("schedule", {"last": time.time() - 7200}, id=s["id"]); m = next(m for m in missions.tick() if m["title"] == "Morning list"); missions.do(m["id"], "cancel"); self.boot()
        store.put("schedule", {"last": time.time() - 7200}, id=s["id"]); again = [x for x in missions.tick() if x["title"] == "Morning list"]; self.work()          # the clock's message arrives late, a second time
        self.assertEqual([m["id"]], [x["id"] for x in again]); self.assertEqual("cancelled", m_(m["id"])["status"]); self.assertFalse(get("task", "Written by the clock"))

    def test_J691_normal(self):
        self.outside(); a = missions.start("Two small jobs", [step("a", "task_add", {"title": "First job"}), step("b", "task_add", {"title": "Second job"}, ["a"])], source="said"); missions.work(); b = self.deliver("photos"); [missions.work() for _ in range(1)]
        r = self.ok(say("Emergency stop"), "Finished before the stop", "Two small jobs"); self.assertTrue(r["done"]); n = len(get("task")); self.assertEqual(0, self.work()); self.assertEqual(n, len(get("task"))); self.assertEqual([], self.sent); self.ok(say("go again")); self.work(); self.assertTrue(get("task", "Second job")); self.assertEqual([], self.sent)
    def test_J691_edge(self):
        def dies(): raise SystemExit                                      # the power goes in the middle of the delivery
        self.outside(dies); m = self.deliver("photos"); self.work(); yes({"approval": self.wait()[0]["id"]})
        with self.assertRaises(SystemExit): self.work()
        self.boot(); s = m_(m["id"])["steps"][1]; self.assertEqual(("waiting", True), (s["status"], s["unsure"])); self.assertIn("cannot tell", s["why"]); r = self.ok(say("Emergency stop"), "Still unknown", "photos"); say("go again"); self.boot(); self.work(); self.assertEqual(1, len(self.sent))
        self.ok(run("mission_answer", mission=m["id"], step=s["id"], pick="keep")); self.work(); self.assertEqual("done", m_(m["id"])["status"]); self.assertEqual(1, len(self.sent))
    def test_J691_no_answer(self):
        def quiet(): raise urllib.error.URLError(TimeoutError("timed out"))
        self.outside(quiet); m = self.deliver("photos"); self.work(); yes({"approval": self.wait()[0]["id"]}); self.work(); self.work(); self.assertEqual(1, len(self.sent)); s = m_(m["id"])["steps"][1]; self.assertTrue(s["unsure"])
        self.ok(run("mission_answer", mission=m["id"], step=s["id"], pick="again")); self.work(); self.assertEqual(1, len(self.sent)); self.assertEqual(1, len(self.wait()))          # again = a new yes, never on the old one
    def test_J691_alone(self):
        def dies(): raise SystemExit
        self.outside(dies); r = run("test_deliver", what="one box")
        with self.assertRaises(SystemExit): yes(r)
        self.boot(); self.boot(); self.assertEqual(1, sum("cannot tell" in str(n.get("text") or n.get("title")) for n in [{"text": l["what"]} for l in store.logs(limit=500)])); self.assertEqual("waiting", run("test_deliver", what="one box")["kind"]); self.assertEqual(1, len(self.sent))

    def test_J692_normal(self):
        """two real programs on one memory, both reaching for the same twelve jobs"""
        s = missions.schedule("Hourly count", [step("a", "task_list")], {"every": "hour", "at": "00:00"}); store.put("schedule", {"last": time.time() - 7200}, id=s["id"]); missions.tick(); L = [missions.start(f"Job {i}", [step("a", "task_add", {"title": f"Counted {i}"})], source="said")["id"] for i in range(11)]
        code = "import json, sys, time\nfrom core import missions, tools\ntools.load(); got = []\nprint('up', flush=True); sys.stdin.readline()\nwhile (g := missions.claim(time.time())): got.append(g[0]['id'])\nprint(json.dumps(got))"
        P = [subprocess.Popen([sys.executable, "-c", code], cwd=ROOT, env={**os.environ}, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) for _ in range(2)]; [p.stdout.readline() for p in P]; [(p.stdin.write("go\n"), p.stdin.flush()) for p in P]; got = [json.loads(p.communicate(timeout=60)[0]) for p in P]
        self.assertEqual(12, len(got[0]) + len(got[1])); self.assertEqual(12, len({*got[0], *got[1]})); self.assertLessEqual({*L}, {*got[0], *got[1]})
    def test_J692_edge(self):
        m = missions.start("Left behind", [step("a", "task_add", {"title": "Only once"})], source="said"); g, s = missions.claim(time.time()); self.assertIsNone(missions.claim(time.time())); late = time.time() + missions.limits()["minutes"] * 60 + 5; self.assertIsNone(missions.claim(late)); g2, s2 = missions.claim(late + 600); self.assertNotEqual(s["run"], s2["run"])
        now = time.time; self.assertTrue(tools.call(s2["tool"], s2["args"], "jarvis", g2["id"], s2["id"])["ok"]); self.boot(); self.work(); self.assertEqual(1, len(get("task", "Only once"))); self.assertEqual("done", m_(m["id"])["status"])

    def test_J693_normal(self):
        seen = store.put("evidence", {"title": "Their page says two weeks", "source": "https://a.example"}, by="edith"); m = missions.start("Research: garden sites", [step("a", "task_add", {"title": "Read three garden sites"}), step("b", "task_add", {"title": "Write what they have in common"}, ["a"])], agent="edith", source="said", evidence=[seen["id"]]); missions.work()
        r = self.ok(say("Hand the garden sites research over to Jarvis")); x = m_(m["id"]); self.assertEqual(("jarvis", "edith"), (x["agent"], x["from"])); self.work(); x = m_(m["id"]); self.assertEqual(["edith", "jarvis"], [s["by"] for s in x["steps"]]); self.assertEqual(("done", [seen["id"]]), (x["status"], x["evidence"]))
    def test_J693_edge(self):
        m = missions.start("Research: garden sites", [step("a", "task_add", {"title": "Read three garden sites"}), step("b", "task_list", {}, ["a"])], agent="edith", source="said"); missions.work(); t = get("task", "Read three garden sites")[0]; missions.do(m["id"], "handoff", "jarvis"); self.boot(); missions.do(m["id"], "handoff", "edith"); missions.do(m["id"], "handoff", "jarvis"); self.work()
        x = m_(m["id"]); self.assertEqual(1, x["steps"][0]["tries"]); self.assertEqual(t["rev"], store.get(t["id"])["rev"]); self.assertEqual(1, len(get("task", "Read three garden sites")))

    def test_J694_normal(self):
        from core import connections as C
        mail("Booking page", ("Maya Cole <maya@garden.example>", "Can we move the button?", 5)); C.pulse("gmail:agency", ok=time.time() - 3 * 86400, trouble={"kind": "expired", "say": "The sign-in ran out."}); r = self.ok(say("Give me my morning briefing"), "website call", "Booking page"); self.assertRegex(r["say"], r"Gmail.*could not be read"); self.assertIn("missing, not empty", r["text"]); self.assertNotIn("Nothing waits", r["say"])
    def test_J694_edge(self):
        from core import connections as C
        C.pulse("gmail:agency", trouble={"kind": "expired", "say": "The sign-in ran out."}); r = self.ok(say("Give me my morning briefing")); self.assertNotRegex(json.dumps(r, default=str).lower(), r"no (new |unread |open )?(mail|messages)\b|inbox is (empty|clear)|nobody waits|inbox zero|nothing waits"); self.assertRegex(r["say"], "could not be read")

    def build(self, name, code):
        """one small build: just enough core to start"""
        d = self.home / name / "core"; d.mkdir(parents=True); (d / "__init__.py").write_text(""); (d / "server.py").write_text(""); (d / "tools.py").write_text("TOOLS = {1: 1}\ndef load(): pass\n"); (d / "store.py").write_text(code); (d.parent / "VERSION").write_text(f"pc {name[-3:] * 8}\n"); return d.parent
    GOOD = "import os, pathlib, sqlite3\ndef find(limit=5): return sqlite3.connect(pathlib.Path(os.environ['OLYMPUS_HOME']) / 'core.db').execute('SELECT id FROM records LIMIT 5').fetchall() or [][0]\n"
    def test_J698_normal(self):
        store.meta("limits", {"calls": 77}); old, new = self.build("app.old", self.GOOD), self.build("app", self.GOOD); (new / "core/new.txt").write_text("the development build")
        with mock.patch("builtins.print") as p: fetch.back(self.home); self.assertIn("Back to version oldoldol", p.call_args[0][0])
        self.assertFalse((self.home / "app/core/new.txt").exists()); self.assertTrue((self.home / "app.old/core/new.txt").exists()); self.assertEqual(77, missions.limits()["calls"]); self.assertTrue(get("task", "hosting"))
    def test_J698_edge(self):
        now = self.build("app", self.GOOD); bad = "import sqlite3, os, pathlib\nc = sqlite3.connect(pathlib.Path(os.environ['OLYMPUS_HOME']) / 'core.db'); c.execute('DELETE FROM records'); c.commit()\nraise ImportError('half a build')\n"; self.build("app.old", bad); n = len(get(None, limit=5000))
        self.assertIn("half a build", fetch.trial(self.home / "app.old", self.home)); self.assertEqual("", fetch.trial(now, self.home))
        with self.assertRaises(SystemExit) as e: fetch.back(self.home)
        self.assertIn("Nothing was changed", str(e.exception)); self.assertEqual("pc appappappappappappappapp", (self.home / "app/VERSION").read_text().strip()); self.assertEqual(n, len(get(None, limit=5000)))
        files = {f"core/{f}": c.encode() for f, c in {"__init__.py": "", "__main__.py": "", "server.py": "", "tools.py": "TOOLS = {}\ndef load(): pass\n", "store.py": bad}.items()}
        def github(url, tries=4):
            if "/commits/" in url: return b'{"sha": "' + b"b" * 40 + b'"}'
            if "/git/trees/" in url: return json.dumps({"tree": [{"path": k[5:], "type": "blob", "mode": "100644", "sha": fetch.blob(v)} for k, v in files.items()] if url.split(":")[-1].startswith("core?") else []}).encode()
            return files.get("core/" + url.split("/core/")[-1])
        with mock.patch.object(fetch, "get", github), self.assertRaises(SystemExit) as e: fetch.main(self.home)
        self.assertIn("stays as it is", str(e.exception)); self.assertIn("app", (self.home / "app/VERSION").read_text()); self.assertFalse((self.home / "app.new").exists()); self.assertEqual(n, len(get(None, limit=5000)))

    def test_J700_normal(self):
        sys.path.insert(0, str(ROOT / "tools")); import jarvis_release as R
        env = {k: v for k, v in os.environ.items() if not k.startswith("OLYMPUS")}; r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/jarvis_release.py"), "--show"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=110); self.assertEqual(0, r.returncode, r.stdout[:1800] + r.stderr[-500:]); self.assertEqual(9, r.stdout.count("\n- yes: ")); self.assertIn("one timer", r.stdout)
        j = {"ok": True, "seen": [["one preparation task", True, "Prepare for the call"]]}; L = {"J001": {"title": "Ready", "state": "proven"}, "J002": {"title": "Next call", "state": "open", "needs": "his calendar"}}; t = R.page(j, L, "abc1234567", "2026-12-30 05:00")
        for w in ("core.ps1", "olympus.sh", "olympus back", "build abc1234567", "**passed**", "one preparation task", "1 of 2 tasks proven", "J002 Next call: open (his calendar)", "Never tried for real"): self.assertIn(w, t)
        self.assertEqual(t, R.page(j, L, "abc1234567", "2026-12-30 05:00"))
    def test_J700_edge(self):
        sys.path.insert(0, str(ROOT / "tools")); import jarvis_release as R
        L = {"J001": {"title": "Ready", "state": "part", "normal": {"ok": True}, "edge": {"ok": False, "why": "skipped: no browser here"}}}; t = R.page(None, L, "abc"); self.assertIn("**UNVERIFIED**, it was not run", t); self.assertIn("Skipped, so UNVERIFIED: J001 Ready", t); self.assertNotIn("passed", t); self.assertIn("0 of 1 tasks proven", t)
        self.assertIn("**FAILED**", R.page({"ok": False, "seen": [["one timer", False, ""]]}, L, "abc"))
