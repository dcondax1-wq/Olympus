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
        b = self.say("edith", "Continue that mission, write a short internal update and start a focus session"); self.assertEqual(mission, b["mission"], b); self.assertIn("internal update is written", b["say"]); self.assertIn("Focus is on for 25 minutes", b["say"])
        c = self.say("jarvis", "What happened?"); c = c.get("detail") or c["say"]; print("\n" + c)
        for x in ("FRIDAY: Sample: the NQ price 27,913.50", "FRIDAY: Task added", "still open", "EDITH: The internal update is written", "EDITH: Focus is on", "minutes left"): self.assertIn(x, c)
        self.down(); self.up(); self.assertEqual(1, len(self.tasks())); d = self.say("jarvis", "what happened"); self.assertEqual(c.splitlines()[:4], (d.get("detail") or d["say"]).splitlines()[:4])
        m = next(m for m in self.get("missions")["items"] if m["id"] == mission); self.assertEqual(["friday", "friday", "edith", "edith"], [s["by"] for s in m["steps"]]); self.assertEqual("done", m["status"]); self.assertEqual([1] * 4, [s["tries"] for s in m["steps"]])
        d = m["steps"][2]["out"]["text"]; self.assertIn("What we know", d); self.assertIn("Compare the NQ price", d.split("Open")[1])
        e = self.say("jarvis", "continue the mission and add a task to call the data support"); self.assertTrue(e["ok"], e); self.assertEqual(mission, e["mission"]); self.assertEqual(1, len(self.tasks()))      # it can go on, and nothing ran twice
        f = self.say("friday", "continue that mission and juggle three oranges"); self.assertFalse(f["ok"]); self.assertIn("juggle", f["say"])

    def test_edith_proposal_gpt_jarvis(self):
        self.assertTrue(self.say("edith", "load the sample clients")["ok"]); a = self.say("edith", "Prepare an agency proposal for Cedar, ask GPT to review it and pass it to JARVIS for the morning report"); self.assertTrue(a["ok"], a); m = a["mission"]; m = m["id"] if isinstance(m, dict) else m                     # the whole mission or its id: the pages take both
        for _ in range(100):
            x = next(x for x in self.get("missions")["items"] if x["id"] == m)
            if x["status"] not in ("queued", "running"): break
            time.sleep(.1)
        S = {s["id"]: s for s in x["steps"]}; self.assertEqual(("done", "failed", "done"), tuple(S[k]["status"] for k in ("papers", "review", "brief"))); self.assertEqual(("edith", "edith", "jarvis"), tuple(S[k]["by"] for k in ("papers", "review", "brief"))); self.assertEqual("partly", x["status"])      # no GPT on this computer: said, not hidden
        t = S["brief"]["out"]["text"]; print("\n" + t); self.assertIn("(sample)", t); self.assertIn("Codex", t); self.assertIn("$1,500", t); self.down(); self.up()
        d = next(d for d in self.post("run", tool="project_papers", args={"client": "cedar", "scope": "sample"})["drafts"] if d["step"] == "proposal"); self.assertEqual("ready", d["status"]); self.assertEqual(S["papers"]["out"]["proposal"].split("\n\n", 1)[1], d["text"])
        self.assertFalse(self.say("edith", "prepare a proposal for Nobody Inc")["ok"])

    def test_income_objective_to_morning_report(self):
        """the first demo of the brief, on invented posts: goal, mission, search, proof, proposal draft, report, and the same after the plug was pulled in the middle"""
        import unittest.mock; from tests import test_core_income as T; from core import missions, store, tools
        with unittest.mock.patch.dict(os.environ, {"OLYMPUS_HOME": tempfile.mkdtemp()}), unittest.mock.patch.object(T.inc.Net, "read", lambda net, url: web(net, url)):
            web = T.Web(); tools.load(); m = tools.call("income_mission")["mission"]["id"]; missions.work(); c = missions.claim(time.time()); self.assertEqual("best", c[1]["id"]); self.assertEqual(1, missions.recover())
            while missions.work(): pass
            m = store.get(m); self.assertEqual("done", m["status"]); self.assertEqual(["done"] * 7, [s["status"] for s in m["steps"]]); o = store.find("opportunity"); self.assertEqual(1, len(o)); self.assertTrue(o[0]["link"].startswith("https://"))
            d = store.find("draft", type="proposal"); self.assertEqual((1, False), (len(d), d[0]["sent"])); t = store.find("brief")[0]["text"]; self.assertIn("Repair a WordPress site", t); self.assertIn("Read and OK the proposal draft", t); self.assertEqual(m["id"], tools.call("income_mission")["mission"]["id"])

    def test_and_splits_only_two_commands(self):
        sys.path.insert(0, str(ROOT)); from core import server, tools; tools.load(); n = lambda t: len(server.commands(t))
        for t, k in (("add a task to buy milk and eggs", 1), ("remember that Tom and Ana like blue", 1), ("add a task to call Tom and start a focus session", 2), ("check trading, then find leads", 2), ("ask gpt whether bread and butter go together", 1), ("what is the difference between stocks and bonds", 1)): self.assertEqual(k, n(t), t)


if __name__ == "__main__": unittest.main()
