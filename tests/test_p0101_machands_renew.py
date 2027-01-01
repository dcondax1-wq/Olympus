"""python3 -m unittest tests.test_p0101_machands_renew   the Mac helper renews itself (core/mac/renew.py, core/tools_macrenew.py): the real fetch.py, a pretend GitHub on this computer, a tiny Olympus, no launchd"""
import hashlib, http.server, json, os, pathlib, re, shutil, sqlite3, subprocess, sys, tempfile, threading, time, types, unittest, urllib.parse
from unittest import mock
os.environ.setdefault("OLYMPUS_HOME", tempfile.mkdtemp())
from core import brain, context, server, store, tools, tools_macrenew as R
from core.mac import fetch, renew
from tests import pretend_mac
tools.load()
ROOT = pathlib.Path(__file__).resolve().parent.parent; A, B, C, D = ("a1" * 20, "b2" * 20, "c3" * 20, "d4" * 20)
TINY = {"core/__init__.py": b"", "core/__main__.py": b"""import http.server, os
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b'{"at": 1}')
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", int(os.environ["OLYMPUS_PORT"])), H).serve_forever()
""", "core/server.py": b"", "core/store.py": b"def find(**k): return []\n", "core/tools.py": b"TOOLS, BROKEN = {}, {}\ndef load(): pass\n", "core/mac/__init__.py": b"", "core/mac/fetch.py": (ROOT / "core/mac/fetch.py").read_bytes(),
        "connector/a.txt": b"a", "friday/a.txt": b"a", "agency/os/a.txt": b"a", "docs/os/a.txt": b"a", "data/board.json": b"1", "core/mac/NEEDS.txt": b"# one file\nsite/calls/steps.json   # why\n", "site/calls/steps.json": b"1"}


class Hub:
    """GitHub: commits that hold files, a branch, the three questions fetch.py and renew.py ask"""
    def __init__(self, case):
        me = self; self.has, self.at, self.bad, self.off, self.asked = {A: TINY}, A, set(), 0, []
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                me.asked.append(self.path); b = me.answer(urllib.parse.unquote(self.path), self.headers.get("Accept", "")); c = me.off or (200 if b is not None else 404); self.send_response(c); b = b or b""; self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); case.addCleanup(s.server_close); case.addCleanup(s.shutdown); self.url = f"http://127.0.0.1:{s.server_address[1]}"
    def answer(self, p, accept):
        if "/commits/" in p: return (self.at.encode() if accept.endswith("github.sha") else json.dumps({"sha": self.at}).encode()) if p.split("/commits/")[1] == "pc" else None
        if "/git/trees/" in p:
            sha, _, d = p.split("/git/trees/")[1].split("?")[0].partition(":"); F = {k[len(d) + 1 if d else 0:]: v for k, v in self.has[sha].items() if k.startswith(d + "/" if d else "")}
            if not F: return None
            if "recursive" in p: return json.dumps({"tree": [{"path": k, "type": "blob", "mode": "100644", "sha": fetch.blob(v)} for k, v in F.items()]}).encode()
            return json.dumps({"tree": [{"path": n, "type": "tree", "sha": hashlib.sha1(repr(sorted((k, v) for k, v in F.items() if k.split("/")[0] == n)).encode()).hexdigest()} for n in sorted({k.split("/")[0] for k in F})]}).encode()
        _, _, _, sha, f = p.split("/", 4); return b"broken" if f in self.bad else self.has[sha].get(f)
    def push(self, sha, **files): self.has[sha] = {**self.has[self.at], **{k.replace("__", "/").replace("_py", ".py").replace("_json", ".json"): v for k, v in files.items()}}; self.at = sha


class Base(unittest.TestCase):
    def setUp(self):
        self.h = pathlib.Path(tempfile.mkdtemp()).resolve(); self.addCleanup(shutil.rmtree, self.h, True); self.hub = Hub(self); self.left = []
        for p in (mock.patch.dict(os.environ, {"OLYMPUS_HOME": str(self.h), "OLY_API": self.hub.url, "OLY_RAW": self.hub.url, "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}), mock.patch.object(renew, "ROOT", self.h / "app"), mock.patch.object(renew, "launched", lambda: True), mock.patch.object(renew, "leave", lambda stop=None: self.left.append(1) or True),
                  mock.patch.dict(R.S, {"stop": None, "run": None, "job": None, "now": False}), mock.patch.object(brain, "ask", side_effect=tools.Refused("No AI in this test."))): p.start(); self.addCleanup(p.stop)
        pretend_mac.on(self); self.put("app", A, TINY)
    def put(self, where, sha, files):
        for k, v in {**files, "VERSION": f"pc {sha}\n".encode()}.items(): f = self.h / where / k; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(v)
    def sha(self, where="app"): return (self.h / where / "VERSION").read_text().split()[1]
    def tree(self): return {str(p.relative_to(self.h)): p.read_bytes() for p in (self.h / "app").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    def say(self, t): r = server.post("say", {"agent": "jarvis", "text": t}); self.assertNotRegex(r["say"], "[\u2013\u2014!]"); return r
    def done(self): R.S["job"].join(30); self.assertFalse(R.S["job"].is_alive())
    def told(self): return [l["what"] for l in store.logs(limit=400) if l["level"] == "tell"]
    def quiet(self): p = mock.patch.object(R, "busy", lambda *a: ""); p.start(); self.addCleanup(p.stop)


class Words(Base):
    def test_his_sentences(self):
        for t, s in (("mac_update", ("update olympus", "update olympus on my mac", "update yourself", "Update yourself on my Mac.", "update the mac helper", "jarvis, update yourself please", "upgrade olympus now")),
                     ("mac_version", ("is there an update for you?", "is there a new version of olympus?", "is there a new version of jarvis", "which version are you?", "what version of olympus is this", "what version of the mac helper is this")),
                     ("mac_update_auto", ("stop updating yourself", "don't update yourself", "don’t update yourself anymore", "update yourself automatically", "update yourself by yourself on my mac"))):
            for x in s: self.assertEqual(t, (tools.match(x) or [""])[0], x)
        self.assertEqual([{"on": False}, {"on": True}], [tools.match(s)[1] for s in ("stop updating yourself", "update yourself automatically")])
    def test_near_misses(self):
        for s in ("update my mac", "update macos", "update the mac", "update my macbook", "is there an update for my mac", "which version of macos is this", "what version of the contract is this", "update the olympus proposal", "update yourself on the cedar project", "update my tasks", "stop updating the client", "update olympus and then call mike", "is there a new version of the brief", "which version", "update"):
            self.assertIsNone(R.early_renew(s), s); self.assertFalse((tools.match(s) or [""])[0].startswith(("mac_update", "mac_version")), s)
        self.assertEqual("mac_no", tools.match("update my mac")[0])
    def test_away_from_the_mac(self):
        with mock.patch.object(pretend_mac.Pretend, "on", False):
            for s in ("update yourself", "update olympus", "which version are you", "stop updating yourself"): self.assertIsNone(R.early_renew(s), s)
            self.assertEqual(("short_word", {"what": "reload"}), tools.match("update yourself"))
            for s in ("update yourself on my mac", "update the mac helper"): self.assertEqual("mac_update", tools.match(s)[0], s)
            r = tools.call("mac_update"); self.assertEqual("not_ready", r["kind"]); self.assertIn("works on your Mac", r["say"])
    def test_the_line_is_the_one_in_the_guide(self): self.assertIn(renew.LINE, (ROOT / "docs/os/MAC.md").read_text("utf-8"))


class Look(Base):
    def test_newest_already(self):
        r = self.say("is there an update for you"); self.assertTrue(r["ok"]); self.assertRegex(r["say"], r"^You have the version that came on \w+, \w+ \d+\. It is the newest\.$"); self.assertEqual((A, False), (r["version"], r["newer"]))
        self.assertEqual("You have the newest version.", self.say("update olympus")["say"]); self.assertIsNone(R.S["job"])
    def test_a_commit_that_touches_nothing_of_the_program_is_no_update(self):
        self.hub.push(B, data__board_json=b"2"); self.assertEqual({"new": False, "bad": False}, {k: v for k, v in renew.look(renew.here()).items() if k in ("new", "bad")}); n = len(self.hub.asked); renew.look(renew.here()); self.assertEqual(1, len(self.hub.asked) - n)          # the lists are kept: one small question from then on
        self.hub.push(D, site__calls__steps_json=b"2"); self.assertTrue(renew.look(renew.here())["new"]); self.assertFalse(renew.look({"ref": "pc", "sha": D})["new"])                  # a file the Mac parts need counts
        self.hub.push(C, core__server_py=b"x = 1\n"); self.assertTrue(renew.look(renew.here())["new"]); self.assertIn("A newer one is there", self.say("which version are you")["say"])
    def test_lists_that_do_not_come_compare_the_versions(self):
        self.hub.push(B, data__board_json=b"2"); ask = renew.ask
        with mock.patch.object(renew, "ask", lambda p, *a: ask(p, *a) if "commits" in p else b"no list"): self.assertTrue(renew.look(renew.here())["new"])
    def test_no_network_and_too_often(self):
        self.hub.off = 403; self.assertIn("in an hour", self.say("update yourself")["say"]); self.hub.off = 500; r = self.say("which version are you"); self.assertTrue(r["ok"]); self.assertIsNone(r["newer"])
        with mock.patch.dict(os.environ, {"OLY_API": "http://127.0.0.1:9"}): self.assertIn("online", self.say("update yourself")["say"])
        self.assertEqual(A, self.sha())
    def test_not_an_installed_copy(self):
        with mock.patch.object(renew, "ROOT", ROOT):
            self.assertIsNone(renew.here()); self.assertFalse(renew.renew()["ok"])
            for s in ("update olympus", "which version are you"): r = self.say(s); self.assertEqual("version" in s, r["ok"]); self.assertIn("cannot update itself", r["say"]); self.assertIn(renew.LINE, r["detail"]); self.assertNotIn("bash", r["say"])
            self.assertIn(renew.LINE, tools.call("mac_update")["detail"])
            with mock.patch.object(R.M, "MAC", True): self.assertIsNone(R.start(threading.Event()))
        self.assertEqual([], self.hub.asked)
    def test_a_strange_version_file_is_no_source(self):
        for s in ("pc", f"pc;rm {A}", f"pc {A[:-1]}", f"../x?y {A}", f"{'p' * 81} {A}", f"pc {A} more", ""): (self.h / "app/VERSION").write_text(s); self.assertIsNone(renew.here(), s)
        for s in ("", "a b", "x?y", "x" * 81, None): self.assertRaises(tools.Refused, renew.newest, s)
        self.assertEqual([], self.hub.asked)


class Update(Base):
    def test_he_says_it(self):
        self.hub.push(B, core__server_py=b"x = 1\n"); r = self.say("update yourself"); self.assertEqual("A newer version is there. I am updating; I am back in about a minute.", r["say"]); self.done()
        self.assertEqual((B, A, [1]), (self.sha(), self.sha("app.old"), self.left)); self.assertEqual(b"x = 1\n", (self.h / "app/core/server.py").read_bytes()); l = store.meta("renew.last"); self.assertEqual((B, A, 0, 0, True), tuple(l[k] for k in ("sha", "was", "starts", "fine", "asked"))); self.assertEqual([], self.told())
    def test_nobody_starts_it_again(self):
        self.hub.push(B, core__server_py=b"x = 1\n")
        with mock.patch.object(renew, "launched", lambda: False), mock.patch.object(renew, "leave", lambda stop=None: False):
            R.S["run"] = renew.here(); self.assertIn("I tell you when it is ready", self.say("update olympus")["say"]); self.done(); self.assertEqual(["The new version is here. Close Olympus and open it again, then it runs."], self.told()); self.assertIn("here already. Close Olympus", self.say("update olympus")["say"]); self.assertIn("runs from the next start", self.say("which version are you")["say"])
    def test_a_damaged_download_leaves_everything(self):
        self.hub.push(B, core__server_py=b"x = 1\n"); self.hub.bad.add("core/server.py"); was = self.tree(); self.say("update olympus"); self.done()
        self.assertEqual(was, self.tree()); self.assertEqual([], self.left); self.assertIsNone(store.meta("renew.last")); self.assertEqual(["A file came in damaged. Nothing was changed. Say it again later."], self.told()); self.assertFalse((self.h / "app.new").exists())
    def test_one_that_does_not_start_is_not_taken(self):
        self.hub.push(B, core__store_py=b"raise RuntimeError('no')\n"); was = self.tree(); r = renew.renew(); self.assertEqual("The new version did not start. The one you have stays as it is.", r["say"]); self.assertIn("RuntimeError", r["why"]); self.assertEqual(was, self.tree())
    def test_cut_off_between_the_two_moves(self):
        with mock.patch.object(renew, "run", lambda *a, **k: ((self.h / "app").rename(self.h / "app.old"), (False, "It took too long."))[1]): r = renew.renew()
        self.assertEqual((False, "It took too long.", A), (r["ok"], r["say"], self.sha()))
    def test_a_fault_of_python_gets_plain_words(self):
        self.assertEqual("The update did not work. The version you have stays as it is.", renew.plain("KeyError: 'sha'")); self.assertEqual(renew.plain("PermissionError"), renew.plain("OSError: [Errno 28] No space left on device."))
    def test_never_from_a_mission_and_not_while_one_runs(self):
        self.hub.push(B, core__server_py=b"x = 1\n"); self.assertEqual(["denied", "denied"], [tools.call(n, a, mission="mission_1")["kind"] for n, a in (("mac_update", {}), ("mac_update_auto", {"on": True}))])
        store.put("mission", {"title": "Find roofers", "status": "running", "steps": [], "agent": "jarvis", "goal": ""}); r = self.say("update olympus"); self.assertFalse(r["ok"]); self.assertIn("still running: Find roofers", r["say"]); self.assertEqual(A, self.sha())
    def test_only_one_at_a_time(self):
        self.hub.push(B, core__server_py=b"x = 1\n")
        with renew._one: self.assertEqual("I am already updating.", renew.renew()["say"]); self.assertIn("already updating", self.say("update olympus")["say"]); self.assertTrue(R.S["now"])
    def test_what_is_run(self):
        seen = []
        with mock.patch.object(renew.subprocess, "run", lambda c, **k: seen.append((c, k)) or types.SimpleNamespace(returncode=1, stdout="", stderr="The download did not come through.")): renew.renew()
        c, k = seen[0]; self.assertEqual([sys.executable, "-I", str(self.h / "app/core/mac/fetch.py"), str(self.h), "pc"], c); self.assertNotIn("shell", k); self.assertNotRegex((ROOT / "core/mac/renew.py").read_text("utf-8") + (ROOT / "core/tools_macrenew.py").read_text("utf-8"), r"shell=True|os\.system|eval\(|exec\(")


class Trial(unittest.TestCase):
    """a build is tried as a whole before it takes the place of the one he has"""
    def setUp(self):
        self.h = pathlib.Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.h, True); self.a = self.h / "app"
        for k, v in TINY.items(): p = self.a / k; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(v)
    def test_fine(self): self.assertEqual("", fetch.trial(self.a, self.h, new=True))
    def test_a_fault_in_the_program_itself(self): (self.a / "core/__main__.py").write_text("raise RuntimeError('no start')\n"); self.assertIn("no start", fetch.trial(self.a, self.h, new=True))
    def test_the_way_back_stays_open(self): (self.a / "core/__main__.py").write_text("raise RuntimeError('x')\n"); self.assertEqual("", fetch.trial(self.a, self.h))
    def test_it_starts_and_says_nothing(self): (self.a / "core/__main__.py").write_text("import time\ntime.sleep(60)\n"); self.assertEqual("it does not answer", fetch.answers(self.a, self.h, wait=1))
    def test_a_mac_part_that_is_broken(self):
        (self.a / "core/tools.py").write_text("TOOLS, BROKEN = {}, {'tools_macrenew': 'ImportError: x'}\ndef load(): pass\n")
        with mock.patch.dict(os.environ, {"OLY_MAC": "1"}): self.assertIn("tools_macrenew", fetch.trial(self.a, self.h, new=True))
    def test_his_notes_are_out_of_reach(self):
        from core import journal
        (self.h / "Olympus Notes/.obsidian").mkdir(parents=True); (self.a / "core/__main__.py").write_text("import os, sys\nsys.exit('vault: ' + os.environ['OLYMPUS_VAULT'])\n")
        with mock.patch.dict(os.environ, {"HOME": str(self.h)}):
            self.assertEqual(self.h / "Olympus Notes", journal.vault()); v = fetch.answers(self.a, self.h); self.assertRegex(v, r"^vault: .+/none$")
            with mock.patch.dict(os.environ, {"OLYMPUS_VAULT": v[7:]}): self.assertIsNone(journal.vault())
    def test_his_records_are_not_in_the_one_that_starts(self):
        sqlite3.connect(self.h / "core.db").close(); (self.a / "core/__main__.py").write_text("import os, pathlib, sys\nsys.exit('home: ' + ','.join(sorted(os.listdir(os.environ['OLYMPUS_HOME']))))\n"); self.assertEqual("home: out", fetch.trial(self.a, self.h, new=True))


class Again(Base):
    def bad(self):
        """the version that came last is B, and it is in place"""
        self.hub.push(B, core__server_py=b"x = 1\n"); self.assertTrue(renew.renew()["ok"])
    def test_three_bad_starts_go_back_once(self):
        self.bad(); self.assertEqual([False] * 3, [renew.born() for _ in range(3)]); self.assertEqual((B, 3), (self.sha(), store.meta("renew.last")["starts"])); self.assertTrue(renew.born()); self.assertEqual((A, B), (self.sha(), self.sha("app.old"))); self.assertEqual(["The new version did not run well on this Mac, so I went back to the one before."], self.told()); self.assertFalse(renew.born())
        v = renew.look(renew.here()); self.assertEqual((False, True), (v["new"], v["bad"])); self.assertIn("did not run well", self.say("update olympus")["say"]); self.assertIn("did not run well", self.say("which version are you")["say"]); self.quiet(); self.assertTrue(R.turn(threading.Event())); self.assertEqual(A, self.sha())
        self.hub.push(C, data__board_json=b"3"); self.assertTrue(renew.look(renew.here())["bad"])                  # another commit with the same program in it
        self.hub.push(D, core__server_py=b"x = 2\n"); self.assertTrue(R.turn(threading.Event())); self.assertEqual((D, [1]), (self.sha(), self.left))
    def test_going_back_that_fails_is_tried_once(self):
        self.bad(); shutil.rmtree(self.h / "app.old/core"); [renew.born() for _ in range(3)]; self.assertEqual([False, False], [renew.born(), renew.born()]); self.assertEqual(B, self.sha()); self.assertEqual(1, sum("going back did not work" in l["what"] for l in store.logs(limit=100)))
    def test_one_good_minute_is_enough(self):
        self.bad(); [renew.born() for _ in range(3)]; self.assertTrue(renew.fine()); self.assertTrue(store.meta("renew.last")["fine"]); self.assertEqual([False] * 5, [renew.born() for _ in range(5)]); self.assertEqual((B, None), (self.sha(), store.meta("renew.bad")))
    def test_who_starts_it_again(self):
        src = types.ModuleType("core.mac.renew_real"); src.__package__, src.__file__ = "core.mac", renew.__file__; exec(compile(pathlib.Path(renew.__file__).read_text("utf-8"), renew.__file__, "exec"), src.__dict__)          # launched() and leave() as they are, without the stand-ins of this test
        run = lambda pid: lambda c, **k: types.SimpleNamespace(stdout=f"state = running\n\tpid = {pid}\n", returncode=0)
        with mock.patch.object(sys, "platform", "darwin"), mock.patch.object(os, "getppid", lambda: 1), mock.patch.dict(os.environ, {"XPC_SERVICE_NAME": "0"}):
            with mock.patch.object(subprocess, "run", run(os.getpid())): self.assertTrue(src.launched())
            with mock.patch.object(subprocess, "run", run(77777777)): self.assertFalse(src.launched()); self.assertFalse(src.leave())
            os.environ["XPC_SERVICE_NAME"] = renew.LABEL; e, out = threading.Event(), []; self.assertTrue(src.launched())
            with mock.patch.object(os, "_exit", lambda c: out.append((c, e.is_set()))), mock.patch.object(time, "sleep", lambda s: None): src.leave(e)
            self.assertEqual([(0, True)], out)
            with mock.patch.object(os, "getppid", lambda: 4242): self.assertFalse(src.launched())                  # a child of the helper has the same environment
        with mock.patch.object(sys, "platform", "linux"): self.assertFalse(src.launched())


class Round(Base):
    def test_when_nothing_runs(self):
        self.assertEqual("", R.busy()); m = store.put("mission", {"title": "x", "status": "running", "steps": [], "agent": "jarvis", "goal": ""}); self.assertIn("mission", R.busy()); store.put("mission", {"status": "done"}, id=m["id"]); self.assertEqual("", R.busy())
        f = store.put("event", {"what": "focus", "status": "running", "ends": time.time() + 99}); self.assertIn("focus", R.busy()); store.put("event", {"status": "done"}, id=f["id"]); a = store.put("approval", {"status": "waiting", "asked": "x"}); self.assertIn("question", R.busy()); self.assertEqual("", R.busy(time.time() + 90000)); store.put("approval", {"status": "no"}, id=a["id"])
        store.put("chat", {"text": "hello", "say": "hi"}); self.assertIn("talking", R.busy()); self.assertEqual("", R.busy(time.time() + 601)); context.keep(ask={"slot": "x"}); self.assertIn("talking", R.busy(time.time() + 601)); context.keep(ask=None)
        store.meta("stop", True); self.assertIn("stopped", R.busy(time.time() + 601)); store.meta("stop", None)
    def test_by_itself_once_for_each_version(self):
        self.hub.push(B, core__store_py=b"raise RuntimeError('no')\n"); e = threading.Event(); store.put("chat", {"text": "hello"}); self.assertFalse(R.turn(e)); self.assertEqual([], self.hub.asked); self.quiet(); n = []
        real = renew.renew
        with mock.patch.object(renew, "renew", lambda *a, **k: n.append(1) or real(*a, **k)): self.assertEqual([True] * 3, [R.turn(e) for _ in range(3)])
        self.assertEqual(([1], A, []), (n, self.sha(), self.left)); self.assertEqual([], self.told()); self.hub.push(C, core__store_py=TINY["core/store.py"], core__server_py=b"y = 1\n"); self.assertTrue(R.turn(e)); self.assertEqual((C, [1], False), (self.sha(), self.left, store.meta("renew.last")["asked"]))
    def test_a_talk_that_began_meanwhile_is_not_cut(self):
        self.hub.push(B, core__server_py=b"x = 1\n"); L = ["", "he is talking", "he is talking", ""]; waited = []; e = types.SimpleNamespace(wait=lambda s: waited.append((s, len(self.left))) and False)
        with mock.patch.object(R, "busy", lambda *a: L.pop(0)): self.assertTrue(R.turn(e))
        self.assertEqual((B, [1], [(30, 0)] * 2), (self.sha(), self.left, waited))
    def test_he_asks_while_it_is_on_its_way(self):
        self.hub.push(B, core__store_py=b"raise RuntimeError('no')\n"); real = renew.renew
        with mock.patch.object(renew, "renew", lambda *a, **k: R.S.update(now=True) or real(*a, **k)):
            self.quiet(); self.assertTrue(R.turn(threading.Event())); self.assertEqual((["The new version did not start. The one you have stays as it is."], False), (self.told(), R.S["now"]))
            self.hub.push(C, core__store_py=TINY["core/store.py"], core__server_py=b"y = 1\n")
            with mock.patch.object(R, "busy", lambda *a: "he is talking" if R.S["now"] else ""): self.assertTrue(R.turn(types.SimpleNamespace(wait=lambda s: self.fail("he does not wait for a quiet moment"))))
        self.assertEqual((C, [1], True), (self.sha(), self.left, store.meta("renew.last")["asked"]))
    def test_off_and_on(self):
        self.hub.push(B, core__server_py=b"x = 1\n"); self.quiet(); self.assertIn("no longer update myself", self.say("stop updating yourself")["say"]); self.assertTrue(R.turn(threading.Event())); self.assertEqual((A, []), (self.sha(), self.hub.asked)); self.assertIn("do not update by myself", self.say("which version are you")["say"])
        self.assertIn("from now on", self.say("update yourself automatically")["say"]); R.turn(threading.Event()); self.assertEqual(B, self.sha())
    def test_the_thread(self):
        self.assertIsNone(R.start(threading.Event()))                                          # not a Mac
        store.meta("renew.last", {"sha": A, "was": B, "code": "", "at": 1, "starts": 1, "fine": 0, "asked": True}); e = threading.Event(); real, did = e.wait, []; e.wait = lambda s=None: real(.01)
        def turn(stop): did.append(1); raise OSError("the line is gone")
        with mock.patch.multiple(R, turn=turn, FIRST=0, GOOD=.02), mock.patch.object(R.M, "MAC", True):
            t = R.start(e); end = time.time() + 5
            while time.time() < end and not (did and store.meta("renew.last")["fine"]): time.sleep(.01)
            self.assertTrue(t.is_alive()); self.assertTrue(t.daemon); e.set(); t.join(5)
        self.assertEqual([1], did); self.assertEqual(["I am back, with the newest version."], self.told()); self.assertTrue(store.meta("renew.last")["fine"]); self.assertEqual(1, sum(l["what"] == "I could not look for a newer version: OSError" for l in store.logs(limit=100)))
    def test_nothing_starts_at_import(self):
        r = subprocess.run([sys.executable, "-c", "import threading; from core import tools_macrenew; print(threading.active_count())"], cwd=ROOT, capture_output=True, text=True, timeout=30, env={**os.environ, "OLYMPUS_HOME": str(self.h / "other")}); self.assertEqual("1", r.stdout.strip(), r.stderr[-400:])


if __name__ == "__main__": unittest.main()
