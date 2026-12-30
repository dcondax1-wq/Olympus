"""J401-J420: work on a project's code. A small real git project in the invented world; what the AI would write is passed in, what git, Python and the tests answer is real."""
import datetime as dt, json, os, pathlib, socket, subprocess, sys, threading, time
from core import store, tools, tools_code as K, tools_mac
from tests.catalog.kit import Case, ai, run, say, yes, whole
APP = '''import json, pathlib


def load(path):
    p = pathlib.Path(path)
    return json.loads(p.read_text()) if p.is_file() else []


def add_task(path, title):
    """adds one task to the board"""
    rows = load(path)
    rows.append(title)
    pathlib.Path(path).write_text(json.dumps(rows))
    return rows


def lead_score(lead):
    return 2 * bool(lead.get("phone")) + bool(lead.get("site"))
'''
TEST = '''import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app


class T(unittest.TestCase):
    def test_add(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(["Call Maya"], app.add_task(d + "/b.json", "Call Maya"))

    def test_score(self):
        self.assertEqual(3, app.lead_score({"phone": "1", "site": "x"}))
'''
DUP = '''import tempfile, app
p = tempfile.mkdtemp() + "/b.json"
r = app.add_task(p, "Call Maya")
print(f"STEP add the task | {len(r)} task | app.py:9")
r = app.add_task(p, "Call Maya")
print(f"STEP tap twice by mistake | {len(r)} task | app.py:12")
print(f"STEP open the board again | {len(app.load(p))} task | app.py:4")
print("WANT 1 task")
'''
FIX = {"why": "The same title was added twice.", "changes": [{"file": "app.py", "old": "    rows.append(title)\n", "new": "    if title not in rows: rows.append(title)\n"}]}

class Code(Case):
    def setUp(self):
        super().setUp(); self.g = self.w["folder"] / "Garden site"; store.meta("folders", [str(self.w["folder"].resolve())]); store.meta("project_now", self.w["project"]["id"]); self.addCleanup(lambda: [K.down(k) for k in list(K.PROCS)])
        self.put("app.py", APP); self.put("tests/test_app.py", TEST); self.put("README.md", "# Garden site\nThe Olympus example.\n"); self.put("index.html", "<!doctype html><title>Garden & Stone</title><h1>Hello</h1>"); self.sh("git", "init", "-q", "-b", "main"); self.save("First version")
    def put(self, n, t): f = self.g / n; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t, encoding="utf-8"); return f
    def sh(self, *a, d=None): return subprocess.run(a, cwd=d or self.g, check=True, capture_output=True, text=True, env={**os.environ, "GIT_AUTHOR_NAME": "Owner", "GIT_AUTHOR_EMAIL": "o@x.example", "GIT_COMMITTER_NAME": "Owner", "GIT_COMMITTER_EMAIL": "o@x.example"}).stdout.strip()
    def save(self, m): self.sh("git", "add", "-A"); self.sh("git", "commit", "-qm", m); return self.sh("git", "rev-parse", "--short", "HEAD")
    def ask(self, t, *w): return self.ok(say(t), *w)
    def allow(self, c="python tests", sub=""): store.meta("checks", sorted({f"{self.w['project']['id']}|{tools_mac.workspace(self.w['project']) / sub if sub else tools_mac.workspace(self.w['project'])}|{c}", *(store.meta("checks") or [])}))
    def good(self): self.allow(); return self.ask("What is already broken.")
    def go(self, r, *w): self.assertTrue(r.get("approval"), r); return self.ok(yes(r), *w)
    def seen(self, script=DUP, what="Why does the task appear twice."): ai(json.dumps({"script": script}), self); return self.go(self.ask(what, "small script", "only in the trial copy"))
    def fixed(self): self.seen(); ai(json.dumps(FIX), self); return self.go(self.ask("Fix the duplicate task."))

    def test_J401_normal(self): self.put("CLAUDE.md", "rules"); self.put("package.json", '{"scripts": {"dev": "vite"}}'); self.save("Rules"); r = self.ask("Find the active Olympus source.", "branch main", "Rules", "CLAUDE.md and README.md", "npm run dev"); self.assertEqual(str(self.g.resolve()), r["source"]["folder"])
    def test_J401_edge(self): (self.g / "README.md").write_text("# Garden\n"); a = self.w["folder"] / "Olympus Desk.app/Contents"; a.mkdir(parents=True); (a / "Info.plist").write_bytes(b'<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleShortVersionString</key><string>1.4</string></dict></plist>'); from unittest import mock; p = mock.patch.object(K, "own", lambda: self.g); p.start(); self.addCleanup(p.stop); r = self.ask("Find the active Olympus Desk source.", "Only the installed app is here: Olympus Desk.app 1.4", "not its source"); self.assertIsNone(r["source"])
    def test_J402_normal(self): r = say("What is already broken."); self.assertEqual("waiting", r["kind"]); self.assertIn("May I run python3 -m unittest", r["say"]); self.ok(yes(r)); self.put("app.py", APP.replace("return 2 *", "return 3 *")); r = self.ask("What is already broken.", "1 test fails of 2", "test_score", "4", "Saved as the state before we change anything"); r = self.ask("What is already broken.", "known"); self.assertEqual(1, len(r["known"]))
    def test_J402_edge(self): self.put("tests/test_db.py", "import socket, unittest\nclass D(unittest.TestCase):\n    def test_db(self):\n        raise ConnectionRefusedError('Connection refused: localhost:5432')\n"); self.allow(); r = self.ask("What is already broken.", "Nothing in the code is broken", "localhost:5432 is off", "not a fault of the code"); self.assertEqual([], r["fails"]); self.assertEqual(1, len(r["off"]))
    PLAN = {"flow": ["Open the leads", "See the best first"], "data": ["A score for each lead"], "done": ["The best lead stands on top"], "parts": [{"name": "Lead score", "files": ["app.py"]}, {"name": "Lead page", "files": ["leads.html", "style.css"]}, {"name": "Lead sorting", "files": ["sorting.py"]}]}
    def test_J403_normal(self): ai(json.dumps({**self.PLAN, "parts": self.PLAN["parts"][1:] + [{"name": "Bad", "files": ["../../etc/passwd", ".env"]}]}), self); r = self.ask("Build a better lead review.", "2 steps", "1 way to see that it is done"); t = store.get(r["doc"])["text"]; [self.assertIn(w, t) for w in ("See the best first", "A score for each lead", "The best lead stands on top")]; self.assertNotIn("passwd", t); self.assertNotIn(".env", t)
    def test_J403_edge(self): ai(json.dumps(self.PLAN), self); r = self.ask("Build a better lead review.", "Part of it is already there: lead_score (app.py:17)", "instead of building it twice"); self.assertEqual(["Lead score"], r["covered"]); self.assertNotIn("Lead score", [q["name"] for q in r["parts"]])
    def test_J404_normal(self): ai(json.dumps(self.PLAN), self); say("Build a better lead review."); r = self.ask("Divide this build across workers.", "Worker 1", "Worker 2", "No file has two workers"); a, b = (set(w["files"]) for w in r["crew"]); self.assertFalse(a & b); self.assertTrue(a and b)
    def test_J404_edge(self): self.put("shared.py", "def card(lead, size):\n    return lead\n"); self.put("list.py", "from shared import card\n"); self.put("detail.py", "import shared\n"); self.save("Shared"); ai(json.dumps({**self.PLAN, "parts": [{"name": "List view", "files": ["list.py", "shared.py"]}, {"name": "Detail view", "files": ["detail.py"]}]}), self); say("Build a better lead review."); r = self.ask("Divide this build across workers.", "First, by one alone, before the others start: shared.py", "def card(lead, size)"); self.assertEqual(["Detail view", "List view"], r["first"][0]["for"]); self.assertFalse(any("shared.py" in w["files"] for w in r["crew"]))
    def test_J405_normal(self): r = self.ask("Try this feature safely.", "branch jarvis/", "exactly as you left it"); self.assertTrue((pathlib.Path(r["path"]) / "app.py").is_file()); self.assertEqual("main", self.sh("git", "branch", "--show-current")); self.assertEqual("", self.sh("git", "status", "--porcelain"))
    def test_J405_edge(self): self.put("app.py", APP + "# my idea\n"); self.put("new.txt", "mine"); self.put(".env", "KEY=1"); a = self.sh("git", "status", "--porcelain"); r = self.ask("Try this feature safely.", "2 unsaved changes" if False else "came along as a copy"); d = pathlib.Path(r["path"]); self.assertIn("# my idea", (d / "app.py").read_text()); self.assertEqual("mine", (d / "new.txt").read_text()); self.assertFalse((d / ".env").exists()); self.assertEqual(a, self.sh("git", "status", "--porcelain"))
    def test_J406_normal(self): self.put("app.py", APP.replace("    rows.append(title)\n", "    rows.append(title)\n    rows = rows[:0] if len(rows) > 1 else rows\n")); self.save("Slip"); s = DUP.replace('"Call Maya")\nprint(f"STEP tap twice by mistake', '"Pay hosting")\nprint(f"STEP add a second one').replace("WANT 1 task", "WANT 1 task"); r = self.seen(s, "Why does the task disappear."); self.assertIn("I see it. add the task: right. Then add a second one: there is 0 task, there should be 1 task. The place: app.py:12", r["say"]); self.assertEqual("add a second one", r["first"])
    def test_J406_edge(self): s = 'import app\nrows = []\nrows.append("Call Maya")\nprint(f"STEP add the task | {len(rows)} task")\nprint(f"STEP open the board | {len(rows)} task")\nrows = app.load("nowhere.json")\nprint(f"STEP reload | {len(rows)} task | app.py:4")\nprint("WANT 1 task")\n'; r = self.seen(s, "Why does the task disappear."); self.assertTrue(r["after_reload"]); self.assertIn("shown but not saved", r["say"])
    def test_J407_normal(self): self.seen(); r = self.go(self.ask("Find the source of this duplicate.", "ten times"), "It happens in every run", "tap twice by mistake", "app.py:12"); self.assertEqual((10, 10), (r["bad"], r["runs"]))
    def test_J407_edge(self): n = self.home / "n"; s = f'import pathlib\np = pathlib.Path({str(n)!r}); i = int(p.read_text()) if p.is_file() else 0; p.write_text(str(i + 1))\nprint("STEP tap save | 1 task | app.py:9")\nprint(f"STEP the second write lands | {{2 if i % 4 == 0 else 1}} task | app.py:13")\nprint(f"STEP read the board | {{2 if i % 4 == 0 else 1}} task | app.py:4")\nprint("WANT 1 task")\n'; self.seen(s); r = self.go(self.ask("Find the source of this duplicate."), "so two things race", "The runs are the same until “tap save”", "app.py:13"); self.assertTrue(0 < r["bad"] < r["runs"]); self.assertEqual("the second write lands", r["first"])
    def test_J408_normal(self): r = self.fixed(); self.assertIn("The steps end right now: 1 task. All 2 tests pass", r["say"]); self.assertEqual(APP, (self.g / "app.py").read_text()); r = self.go(self.ask("Take it over.", "Take app.py into your folder"), "It is in your folder now: app.py"); self.assertIn("if title not in rows", (self.g / "app.py").read_text()); self.assertFalse((self.g / "repro_bug.py").exists())
    def test_J408_edge(self): self.put("bulk.py", "import app\ndef bulk(path, L):\n    return app.add_task(path, {\"title\": L[0], \"n\": 2})\n"); self.put("tests/test_bulk.py", "import os, sys, tempfile, unittest\nsys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))\nimport bulk\nclass B(unittest.TestCase):\n    def test_bulk(self): self.assertEqual(1, len(bulk.bulk(tempfile.mkdtemp() + '/b', ['x'])))\n"); self.save("Bulk"); self.seen(); ai(json.dumps({"why": "Compare in lower case.", "changes": [{"file": "app.py", "old": "    rows.append(title)\n", "new": "    if title.lower() not in [r.lower() for r in rows]: rows.append(title)\n"}]}), self); r = self.ask("Fix the duplicate task.", "add_task is also called in another way"); self.assertTrue(r["callers"]); r = self.go(r, "it breaks something else", "test_bulk", "bulk.py:3 calls add_task with another input", "Your folder has none of it"); self.assertFalse(r["good"]); self.assertEqual("not_ready", say("Take it over.")["kind"])
    def test_J409_normal(self): self.put("web.py", "import app\n\n@app_route('/add')\ndef add():\n    return app.add_task('b', 'x')\n"); r = self.ask("Where is adding a task to the board implemented.", "add_task in app.py:9", "tests/test_app.py", "web.py:3"); self.assertEqual("app.py:9", r["at"])
    def test_J409_edge(self): self.put("old/app.py", APP); self.put("web.py", "import app\nprint(app.add_task('b', 'x'))\n"); r = self.ask("Where is adding a task to the board implemented.", "Two places have a function called add_task", "The one in use is app.py:9, called by web.py. Nobody calls the other one"); self.assertEqual(["app.py:9"], r["live"])
    def test_J410_normal(self): self.put("requirements.txt", "requests>=2\nflask\npillow\n"); self.put("net.py", "import requests\nfrom PIL import Image\n"); r = self.ask("What packages does this project use.", "3 packages", "requests (asks other servers) in net.py", "pillow (pictures) in net.py", "used nowhere: flask"); self.assertEqual(["flask"], r["unused"])
    def test_J410_edge(self): self.put("requirements.txt", "zz-not-there\nzz-hard\n"); self.put("net.py", "import zz_hard\ntry:\n    import zz_not_there\nexcept ImportError:\n    zz_not_there = None\n"); r = self.ask("What packages does this project use.", "optional: zz-not-there. The project runs without", "does not start without: zz-hard"); self.assertEqual((["zz-hard"], ["zz-not-there"]), (r["missing"], r["optional_missing"]))
    def static(self): (self.g / "app.py").unlink(); (self.g / "tests/test_app.py").unlink()
    def test_J411_normal(self): self.static(); r = self.ask("Get this project running locally.", "it answers with “Garden & Stone”"); self.assertEqual(200, K.fetch(r["port"])[0]); self.assertEqual(404, K.fetch(r["port"], "/.git/config")[0]); self.assertEqual(404, K.fetch(r["port"], "/tests/")[0]); self.ask("Stop the preview.", "Stopped 1 preview"); self.assertTrue(K.free(r["port"]))
    def test_J411_edge(self): self.put(".env.example", "MAIL_KEY=\nCOLOR=green\n"); r = self.ask("Get this project running locally.", "1 value that only you have: MAIL_KEY", "not here in the chat"); self.assertFalse(r["running"]); (self.g / ".env").write_text("COLOR=x\n"); self.put("app.py", "import os\nprint(os.environ['MAIL_KEY'])\n"); self.allow("python app"); r = self.ask("Get this project running locally.", "started and stopped again", "MAIL_KEY is missing"); self.assertEqual(["MAIL_KEY"], r["missing"])
    def cover(self, t): ai(json.dumps({"file": "tests/test_twice.py", "text": TEST.split("\n\n\n")[0] + f"\n\n\nclass T(unittest.TestCase):\n    def test_twice(self):\n        p = tempfile.mkdtemp() + '/b'; app.add_task(p, 'x'); {t}\n"}), self); return self.go(self.ask("Cover this new workflow.", "fail on the old version"))
    def test_J412_normal(self): self.fixed(); r = self.cover("self.assertEqual(1, len(app.add_task(p, 'x')))"); self.assertIn("worth something: the old version fails it", r["say"]); self.assertEqual((False, True), (r["old"], r["new"])); self.assertIn("tests/test_twice.py", whole(self.ask("Take it over.")))
    def test_J412_edge(self): self.fixed(); r = self.cover("self.assertTrue(app.load(p))"); self.assertIn("The old version passes this test too", r["say"]); self.assertNotIn("test_twice", self.ask("Take it over.")["say"])
    def test_J413_normal(self): a = self.good()["commit"]; self.put("app.py", APP + "\nX = 1\n"); self.put("package.json", "{}"); self.save("Add X"); r = self.ask("What changed since the last good run.", a, "1 commit: “Add X”", "Code: app.py", "Settings: package.json"); self.assertTrue(r["comparable"])
    def test_J413_edge(self): self.put("tests/leads.json", "[1, 2, 3]"); self.save("Leads"); self.good(); self.put("tests/leads.json", "[1]"); r = self.ask("What changed since the last good run.", "the tests use other test data now", "tests/leads.json changed (3 rows then, 1 now)", "cannot be compared"); self.assertFalse(r["comparable"])
    def test_J414_normal(self): self.static(); self.put("menu.html", "<title>Menu</title>"); r = self.ask("Show me the feature at /menu.html", "It works", "shows “Menu”"); self.assertEqual(200, r["status"]); r = self.ask("Show me the feature at /no.html", "answers 404", "not there yet")
    def test_J414_edge(self):
        self.static(); s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); self.addCleanup(s.close); taken = 8000
        try: s.bind(("127.0.0.1", 8000)); s.listen()
        except OSError: pass
        r = self.ask("Show me the working feature.", "Port 8000 was in use by something else, which I left alone"); self.assertNotEqual(taken, r["port"]); self.assertEqual(200, K.fetch(r["port"])[0])
    def test_J415_normal(self): self.put("score.py", "def fresh():\n    return 1\n"); self.save("Score new leads\n\nCo-Authored-By: Claude <noreply@anthropic.com>"); self.good(); r = self.ask("What did Claude modify.", "1 change by Claude: “Score new leads”", "Files: score.py", "all 2 pass", "no test touches score.py"); self.assertEqual(["score.py"], r["files"])
    def test_J415_edge(self): self.put("score.py", "def fresh():\n    return 1\n"); self.save("Score new leads\n\nCo-Authored-By: Claude <noreply@anthropic.com>"); self.put("notes.txt", "my own line"); self.put("mine.py", "x = 1\n"); r = self.ask("What did Claude modify.", "Yours, not Claude's, and not saved to git: notes.txt and mine.py"); self.assertEqual(["score.py"], r["files"])
    def test_J416_normal(self): ai(json.dumps({"true": "yes", "why": "A double tap adds the task twice.", "changes": FIX["changes"]}), self); r = self.ask("Apply this review comment: app.py:12 `rows.append(title)` adds the same task twice", "The comment is right", "app.py"); r = self.go(r, "All 2 tests pass"); self.assertEqual(APP, (self.g / "app.py").read_text())
    def test_J416_edge(self): self.put("app.py", APP.replace("rows.append(title)", "rows += [title]")); h = self.save("Shorter adding"); ai(json.dumps({"true": "yes", "why": "x", "changes": FIX["changes"]}), self); r = self.ask("Apply this review comment: app.py:12 `rows.append(title)` adds the same task twice", "no longer there", "Shorter adding", h, "I changed nothing"); self.assertTrue(r["stale"]); self.assertEqual([], store.find("trial"))
    def test_J417_normal(self): self.put("README.md", "# Garden site\n\n## Installation\n\nRun make.\n\n## Words\n\nKeep me.\n"); self.save("Readme"); self.good(); r = self.ask("Update project setup instructions.", "1 command, each one tried here", "the old part is replaced"); t = (pathlib.Path(store.get(r["trial"])["path"]) / "README.md").read_text(); self.assertIn("python3 -m unittest discover -s tests", t); self.assertNotIn("Run make", t); self.assertIn("Keep me.", t); self.go(self.ask("Take it over.")); self.assertIn("Tested on", (self.g / "README.md").read_text())
    def test_J417_edge(self): self.static(); self.put("api/app.py", APP); self.put("api/tests/test_app.py", TEST); self.save("Api folder"); self.allow(sub="api"); self.ask("What is already broken.", "2 tests pass"); r = self.ask("Update project setup instructions.", "works only inside api"); self.assertEqual(["(cd api && python3 -m unittest discover -s tests)"], r["commands"])
    def test_J418_normal(self): self.put("package.json", '{"version": "1.1.0"}'); self.put("CHANGELOG.md", "## 1.1.0\nBooking.\n"); self.save("1.1.0"); self.sh("git", "tag", "v1.0.0", "HEAD~1"); self.allow(); r = self.ask("Prepare this for release.", "Ready: all 6 points hold for version 1.1.0", "nothing went out"); self.assertTrue(r["ready"]); self.put("app.py", APP + "K = 'sk_live_" + "a1b2c3d4e5'\n"); r = self.ask("Prepare this for release.", "No key stands in the code: no, app.py:20" if False else "No key stands in the code"); self.assertFalse(r["ready"])
    def test_J418_edge(self): store.put("project", {"needs": ["Stripe"]}, id=self.w["project"]["id"]); self.put("package.json", '{"version": "1.1.0"}'); self.put("CHANGELOG.md", "## 1.1.0\n"); self.save("1.1.0"); self.allow(); r = self.ask("Prepare this for release.", "Not ready: 1 point of 6 open", "Everything it talks to is connected: no, Stripe missing"); self.assertEqual(["Stripe"], r["missing"])
    def test_J419_normal(self): a = self.good()["commit"]; self.put("app.py", APP.replace("return 2 *", "return 3 *")); self.save("Bad day"); r = self.ask("Go back to the tested version.", a, "2 tests pass there", "still on today's version"); self.assertTrue(r["good"]); self.assertIn("return 2 *", (pathlib.Path(r["path"]) / "app.py").read_text()); self.assertIn("return 3 *", (self.g / "app.py").read_text())
    def test_J419_edge(self): self.put("db.py", "SCHEMA = 4\n"); self.save("Schema 4"); self.good(); self.put("db.py", "SCHEMA = 5\n"); self.save("Schema 5"); r = self.ask("Go back to the tested version.", "the data has another shape since then (db.py)", "save the data first"); self.assertEqual(["db.py"], r["schema"])
    def test_J420_normal(self): self.put("app.py", APP.replace("return 2 *", "return 3 *")); self.good(); r = self.ask("Continue this tomorrow.", "Saved for tomorrow", "test_app.T.test_score"); q = subprocess.run(["sh", "-c", r["next"].replace("python3", pathlib.Path(sys.executable).as_posix(), 1)], capture_output=True, text=True); self.assertIn("4 != 3" if "4 != 3" in q.stderr else "3 != 4", q.stderr); self.assertTrue(store.find("task", due=(dt.date.today() + dt.timedelta(1)).isoformat(), title="Go on with Garden site"))
    def test_J420_edge(self): store.put("project", {"tracker": "GitHub Issues"}, id=self.w["project"]["id"]); self.good(); r = self.ask("Continue this tomorrow.", "GitHub Issues is not connected here", "waits as a draft"); self.assertEqual("waiting", r["tracker"]); d = store.find("draft", type="ticket")[0]; self.assertIn("Next command", d["body"]); self.assertFalse(d["sent"])
    def test_old_trials_go(self): r = self.ask("Try this feature safely."); d = pathlib.Path(r["path"]); store.put("trial", {"until": 1}, id=r["trial"]); self.ask("Try this feature safely."); self.assertFalse(d.exists()); self.assertTrue((self.g / "app.py").is_file())
    def test_the_walls(self):
        """his yes covers exactly the lines he saw; nothing outside the copy, no private file, nothing runs before"""
        ai(json.dumps({"script": DUP}), self); r = self.ask("Why does the task appear twice."); (pathlib.Path(store.get(r["trial"])["path"]) / "repro_bug.py").write_text("print('other')"); q = yes(r); self.assertEqual("denied", q["kind"])
        self.seen()
        for f in ("../../x.py", ".env", ".git/config", "/etc/x.py", "notes.exe"): ai(json.dumps({"why": "x", "changes": [{"file": f, "old": "", "new": "x"}]}), self); self.assertEqual("denied", say("Fix the duplicate task.")["kind"], f)
        self.assertEqual("ask", tools.TOOLS["code_run"]["level"]); self.assertEqual("ask", tools.TOOLS["code_take"]["level"])
