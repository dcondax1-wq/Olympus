"""python3 -m unittest tests.test_core_powercut   a real core, killed again and again in the middle of a mission: every step ends up done once"""
import json, os, pathlib, random, signal, sqlite3, subprocess, sys, tempfile, time, unittest, urllib.request

ROOT, PORT = pathlib.Path(__file__).resolve().parent.parent, 5900 + os.getpid() % 900
class PowerCut(unittest.TestCase):
    def test_plug_pulled(self):
        """a fast machine is done after one cut: then the same with a longer mission"""
        cuts = self.pulled(500) or 0
        if cuts < 2: cuts = self.pulled(4000)
        self.assertGreater(cuts, 1)

    def pulled(self, N):
        H = tempfile.mkdtemp(); env = {**os.environ, "OLYMPUS_HOME": H, "OLYMPUS_PORT": str(PORT)}; web = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        def up():
            p = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "core"], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(100):
                try: return p, json.load(web.open(f"http://127.0.0.1:{PORT}/api/status", timeout=2))
                except OSError: time.sleep(.05)
            self.fail("the core did not start")
        p, _ = up(); steps = [{"id": f"s{i}", "tool": "task_add", "args": {"title": f"item {i}"}, "need": [f"s{i - 1}"] if i % 3 else []} for i in range(N)]
        r = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/run", json.dumps({"tool": "mission_start", "args": {"title": "Long one", "steps": steps}}).encode(), {"X-Olympus": pathlib.Path(H, "token").read_text()}); self.assertTrue(json.load(web.open(r))["ok"])
        cuts = 0; end = time.time() + 150
        while time.time() < end:
            time.sleep(random.uniform(.01, .06) if cuts < 4 else random.uniform(.02, .12)); c = sqlite3.connect(f"{H}/core.db", timeout=10); m = json.loads(c.execute("SELECT data FROM records WHERE kind='mission'").fetchone()[0]); c.close()
            if m["status"] == "done": break
            if cuts < 12: p.kill(); p.wait(); cuts += 1; p, _ = up()
        p.kill(); p.wait(); time.sleep(.5); c = sqlite3.connect(f"{H}/core.db", timeout=10); T = [json.loads(x[0])["title"] for x in c.execute("SELECT data FROM records WHERE kind='task'")]
        self.assertEqual("done", m["status"]); self.assertEqual(sorted(f"item {i}" for i in range(N)), sorted(T)); self.assertEqual("ok", c.execute("PRAGMA integrity_check").fetchone()[0]); print(f"{cuts} power cuts, {N} steps, each done once"); return cuts


if __name__ == "__main__": unittest.main()
