"""python3 -m unittest tests.test_core_mac   (the bridge to the computer: stats, folders, focus, projects, screen, claps, installer)"""
import json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp()
from core import store, tools, tools_mac as m
tools.load(); ROOT = pathlib.Path(__file__).resolve().parent.parent


def yes(name, args):
    """the owner's tap on exactly this call"""
    r = tools.call(name, args); tools.answer(r["approval"], True); return tools.call(name, args)


class Base(unittest.TestCase):
    def setUp(self):
        self.h = pathlib.Path(tempfile.mkdtemp()).resolve(); e = mock.patch.dict(os.environ, {"HOME": str(self.h), "USERPROFILE": str(self.h), "OLYMPUS_HOME": str(self.h / ".olympus")}); e.start(); self.addCleanup(e.stop); self.addCleanup(shutil.rmtree, self.h, True)
        self.told = []; n = mock.patch.object(m, "notify", lambda *a: self.told.append(a)); n.start(); self.addCleanup(n.stop)
        self.w = self.h / "Work"; self.w.mkdir()
    def open(self): self.assertTrue(yes("folder_approve", {"folder": "Work"})["ok"])


class Stats(Base):
    def test_real_numbers_and_cheap(self):
        s = m.stats(); self.assertTrue(all(0 <= s[k] <= 100 for k in ("cpu", "ram", "disk"))); self.assertTrue(s["name"] and s["up"] > 0); time.sleep(1.1); t = time.process_time(); m.stats(); self.assertLess(time.process_time() - t, .05)
    def test_mac_output_is_read_right(self):
        vm = "Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free:      1000.\nPages wired down:       200000.\nPages purgeable:      10000.\nAnonymous pages:       300000.\nPages occupied by compressor:       50000.\n\"Translation faults\":      99.\n"
        out = {"vm_stat": vm, "sysctl": "17179869184\n", "pmset": "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t87%; discharging; 5:10 remaining present: true\n"}
        with mock.patch.multiple(m, MAC=True, _kept={}, run=lambda c, *a, **k: next(v for n, v in out.items() if c[0].endswith(n))): self.assertEqual((540000 * 16384, 17179869184), m.memory()); self.assertEqual((87, False), m.battery())
    def test_unreadable_is_none_not_a_guess(self):
        with mock.patch.object(m, "memory", side_effect=TypeError): self.assertIsNone(m.stats()["ram"])


class Folders(Base):
    def test_nothing_before_the_yes_and_nothing_after_the_revoke(self):
        (self.w / "a.txt").write_text("hello"); f = {"path": str(self.w / "a.txt")}; self.assertFalse(tools.call("file_read", f)["ok"]); self.assertEqual("waiting", tools.call("folder_approve", {"folder": "Work"})["kind"]); self.assertFalse(tools.call("file_read", f)["ok"])
        self.open(); self.assertEqual("hello", tools.call("file_read", f)["text"]); self.assertEqual("hello", tools.call("file_read", {"path": "a.txt"})["text"]); tools.call("folder_revoke", {"folder": "Work"}); self.assertFalse(tools.call("file_read", f)["ok"])
    def test_no_way_out_of_the_folder(self):
        self.open(); (self.h / "out.txt").write_text("private"); (self.h / "Workshop").mkdir(); (self.h / "Workshop/x.txt").write_text("private"); (self.w / "link.txt").symlink_to(self.h / "out.txt"); (self.w / "dir").symlink_to(self.h); (self.w / "loop").symlink_to(self.w / "loop")
        for p in ("../out.txt", "link.txt", "dir/out.txt", "loop", str(self.h / "out.txt"), str(self.h / "Workshop/x.txt"), "/etc/passwd", "~/out.txt", "a\0b", "missing.txt"): self.assertFalse(tools.call("file_read", {"path": p})["ok"], p)
        self.assertEqual([], tools.call("file_search", {"words": "private"})["items"]); self.assertFalse(tools.call("doc_create", {"name": "x", "text": "x", "folder": "dir"})["ok"]); self.assertFalse(tools.call("doc_create", {"name": "x", "text": "x", "folder": ".."})["ok"])
    def test_never_keys_or_passwords(self):
        bad = [".env", ".env.local", "prod.env", ".ssh/id_rsa", ".SSH/config", ".git/config", "credentials.json", "aws credentials.txt", "my-passwords.txt", "id_ed25519", "server.pem", "login.keychain-db", "Login Data", "cookies.sqlite", "Chrome/x.txt", "Library/x.txt", "key4.db", "token.json"]
        for b in bad: p = self.w / b; p.parent.mkdir(exist_ok=True); p.write_text("needle")
        (self.w / "tokens.css").write_text("needle"); self.open()
        for b in bad: self.assertEqual("denied", tools.call("file_read", {"path": b})["kind"], b)
        self.assertEqual(["tokens.css"], [i["name"] for i in tools.call("file_search", {"words": "needle"})["items"]])
        (self.w / "n.md").write_text("api_key=abcdefgh12345"); self.assertNotIn("abcdefgh", tools.call("file_read", {"path": "n.md"})["text"])
    def test_folders_that_are_never_approved(self):
        for d in (".ssh", "Library/Keychains", ".olympus/x"): (self.h / d).mkdir(parents=True, exist_ok=True)
        (self.h / "nice").symlink_to(self.h / ".ssh")
        for d in ("~", "/", str(self.h.parent), ".ssh", "nice", "Library", "Library/Keychains", ".olympus", "/etc", "nowhere"): self.assertFalse(yes("folder_approve", {"folder": d})["ok"], d)
        self.assertEqual([], m.roots())
    def test_an_approved_folder_swapped_for_a_link_is_closed(self):
        self.open(); (self.h / "other").mkdir(); (self.h / "other/a.txt").write_text("x"); self.w.rmdir(); self.w.symlink_to(self.h / "other"); self.assertFalse(tools.call("file_read", {"path": "a.txt"})["ok"]); self.assertEqual([], tools.call("file_search", {"words": "x"})["items"])
    def test_document_never_overwrites_and_twice_is_once(self):
        self.open(); a = tools.call("doc_create", {"name": "../../Plan: Q1", "text": "one"}); b = tools.call("doc_create", {"name": "../../Plan: Q1", "text": "one"}); c = tools.call("doc_create", {"name": "../../Plan: Q1", "text": "two"})
        self.assertEqual((a["path"], self.w), (b["path"], pathlib.Path(a["path"]).parent)); self.assertNotEqual(a["path"], c["path"]); self.assertEqual(2, len(list(self.w.iterdir()))); self.assertEqual("one", pathlib.Path(a["path"]).read_text())
    def test_not_text_and_a_pipe_do_not_hang(self):
        self.open(); (self.w / "p.pdf").write_bytes(b"%PDF"); (self.w / "b.txt").write_bytes(b"\0\1"); os.mkfifo(self.w / "f.txt"); [self.assertFalse(tools.call("file_read", {"path": p})["ok"]) for p in ("p.pdf", "b.txt", "f.txt")]


class Focus(Base):
    def test_start_twice_is_one_and_stop(self):
        a = tools.call("focus_start", {"minutes": 25}); b = tools.call("focus_start", {"minutes": 25}, "edith"); self.assertEqual(a["focus"]["id"], b["focus"]["id"]); self.assertFalse(tools.call("focus_start", {"minutes": 50})["ok"]); self.assertEqual("Focus: 25 minutes left.", tools.call("focus_status")["say"])
        self.assertIn("Stopped", tools.call("focus_stop")["say"]); self.assertIn("No focus", tools.call("focus_stop")["say"]); self.assertEqual([], self.told)
    def test_survives_a_restart_and_tells_once(self):
        run = lambda code: subprocess.run([sys.executable, "-c", "from core import tools, tools_mac as m; m.notify=lambda *a: print('TOLD'); " + code + "; import time; time.sleep(.1)"], cwd=ROOT, capture_output=True, text=True).stdout
        run("tools.call('focus_start', {'minutes': 5, 'title': 'Letters'})"); self.assertEqual("Letters: 5 minutes left.", run("print(m.focus_status({})['say'])").strip())
        r = m.focus(); store.put("event", {"ends": time.time() - 1}, id=r["id"]); T = [threading.Thread(target=m.focus) for _ in range(8)]; [t.start() for t in T]; [t.join() for t in T]; time.sleep(.1); self.assertEqual([("Focus done", "Letters: 5 minutes.")], self.told); self.assertEqual("", run("m.focus()")); self.assertEqual("done", store.get(r["id"])["status"])
    def test_the_thread_ends_it(self):
        r = tools.call("focus_start", {"minutes": 1})["focus"]; store.put("event", {"ends": time.time() + .5}, id=r["id"]); s = threading.Event(); t = m.start(s); time.sleep(2.4); s.set(); t.join(3); self.assertEqual(1, len(self.told))


class AppsAndProjects(Base):
    def test_apps_only_from_the_list(self):
        self.assertEqual("Music", m.pick("music", ["Music", "Musicbox"], "app")); self.assertEqual("Google Chrome", m.pick("chrome", ["Google Chrome", "Notes"], "app"))
        for w in ("nope", "../../bin/sh", "note"): self.assertRaises(tools.Refused, m.pick, w, ["Notes", "Notebook"], "app")
        for w in ("START_BOT", "LE_START", "Uninstall X", "Trading Bot"): self.assertTrue(m.BOTS.search(w), w)
        self.assertFalse(m.BOTS.search("NinjaTrader 8") or m.BOTS.search("Alarm") or m.BOTS.search("Robotics Notes"))
        if not m.OS: self.assertEqual("not_ready", tools.call("app_open", {"app": "Notes"})["kind"])
    def test_words_reach_the_tools(self):
        for s, n in {"open trading": "room_open", "open Spotify": "app_open", "focus for 25 minutes": "focus_start", "stop focus": "focus_stop", "find files about cedar": "file_search", "open the Cedar project": "project_open", "approve my Documents folder": "folder_approve", "how is my mac": "computer_stats"}.items(): self.assertEqual(n, (tools.match(s) or [None])[0], s)
    def test_a_check_runs_only_after_the_yes_and_without_keys(self):
        self.open(); (self.w / "tests").mkdir(); (self.w / "tests/test_a.py").write_text("import os,unittest\nclass A(unittest.TestCase):\n  def test_a(self): self.assertNotIn('MY_API_KEY', os.environ)\n"); tools.call("project_save", {"project": "Cedar", "folder": "."}); a = {"project": "Cedar", "check": "python tests"}
        with mock.patch.dict(os.environ, {"MY_API_KEY": "x"}):
            self.assertEqual("denied", tools.call("check_run", a)["kind"]); self.assertTrue(yes("check_allow", a)["ok"]); r = tools.call("check_run", a); self.assertTrue(r["ok"] and r["passed"], r)
        self.assertEqual("bad_input", tools.call("check_run", {"project": "Cedar", "check": "rm -rf ."})["kind"]); (self.w / "b").mkdir(); tools.call("project_save", {"project": "Cedar", "folder": "b"}); self.assertEqual("denied", tools.call("check_run", a)["kind"])
        self.assertFalse(tools.call("project_save", {"project": "Cedar", "links": ["file:///etc/passwd"]})["ok"])


if __name__ == "__main__": unittest.main()
