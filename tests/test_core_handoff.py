"""python3 -m unittest tests.test_core_handoff   the owner's two acceptance missions, through the real server, with the plug pulled in the middle (docs/os/brief/part3.md, part1.md)"""
import json, os, pathlib, subprocess, sys, tempfile, time, unittest, urllib.request

ROOT, PORT = pathlib.Path(__file__).resolve().parent.parent, 6900 + os.getpid() % 900
WEB = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class Handoff(unittest.TestCase):
    def setUp(self): self.home = tempfile.mkdtemp(); self.up(); self.addCleanup(self.down)
    def up(self):
        self.p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "core"], cwd=ROOT, env={**os.environ, "OLYMPUS_HOME": self.home, "OLYMPUS_PORT": str(PORT)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try: return self.get("status")
            except OSError: time.sleep(.05)
        self.fail("the core did not start")

    def down(self): self.p.kill(); self.p.wait()
    def get(self, p): return json.load(WEB.open(f"http://127.0.0.1:{PORT}/api/{p}", timeout=20))
    def post(self, p, **b): return json.load(WEB.open(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/{p}", json.dumps(b).encode(), {"X-Olympus": pathlib.Path(self.home, "token").read_text()}), timeout=60))
    def say(self, who, text): return self.post("say", agent=who, text=text)
    def tasks(self): return [t for t in self.post("run", tool="task_list")["items"] if "NQ price" in t["title"]]

    def test_friday_edith_jarvis(self):
        a = self.say("friday", "Inspect a sample stale futures quote and add one verification task."); self.assertTrue(a["ok"], a); mission = a["mission"]
        self.assertIn("47 minutes old", a["say"]); self.assertIn("Too old to use", a["say"]); self.assertEqual(1, len(self.tasks()))
        self.down(); self.up()                                                    # the plug, before EDITH starts
        b = self.say("edith", "Continue that mission, write a short internal update and start a focus session"); self.assertEqual(mission, b["mission"], b); self.assertIn("internal update is written", b["say"]); self.assertIn("Focus on for 25 minutes", b["say"])
        c = self.say("jarvis", "What happened?")["say"]; print("\n" + c)
        for x in ("FRIDAY: Sample: the NQ price 27,913.50", "FRIDAY: Task added", "still open", "EDITH: The internal update is written", "EDITH: Focus on", "minutes left"): self.assertIn(x, c)
        self.down(); self.up(); self.assertEqual(1, len(self.tasks())); self.assertEqual(c.splitlines()[:4], self.say("jarvis", "what happened")["say"].splitlines()[:4])
        m = next(m for m in self.get("missions")["items"] if m["id"] == mission); self.assertEqual(["friday", "friday", "edith", "edith"], [s["by"] for s in m["steps"]]); self.assertEqual("done", m["status"]); self.assertEqual([1] * 4, [s["tries"] for s in m["steps"]])
        d = m["steps"][2]["out"]["text"]; self.assertIn("What we know", d); self.assertIn("Compare the NQ price", d.split("Open")[1])
        e = self.say("jarvis", "continue the mission and add a task to call the data support"); self.assertTrue(e["ok"], e); self.assertEqual(mission, e["mission"]); self.assertEqual(1, len(self.tasks()))      # it can go on, and nothing ran twice
        f = self.say("friday", "continue that mission and juggle three oranges"); self.assertFalse(f["ok"]); self.assertIn("juggle", f["say"])

    def test_and_splits_only_two_commands(self):
        sys.path.insert(0, str(ROOT)); from core import server, tools; tools.load(); n = lambda t: len(server.commands(t))
        for t, k in (("add a task to buy milk and eggs", 1), ("remember that Tom and Ana like blue", 1), ("add a task to call Tom and start a focus session", 2), ("check trading, then find leads", 2), ("ask gpt whether bread and butter go together", 1), ("what is the difference between stocks and bonds", 1)): self.assertEqual(k, n(t), t)


if __name__ == "__main__": unittest.main()
