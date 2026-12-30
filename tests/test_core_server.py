"""python3 -m unittest tests.test_core_server   (the address, the token, the pages, a sentence in and out)"""
import json, os, pathlib, tempfile, threading, time, unittest, urllib.error, urllib.request
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp(); T = pathlib.Path(tempfile.mkdtemp()); os.environ["OLYMPUS_SITE"] = str(T)
(T / "renaissance/os").mkdir(parents=True); (T / "renaissance/os/index.html").write_text("<html><head><title>x</title></head><body>hi</body></html>"); (T / "renaissance/sw.js").write_text("x"); (T.parent / "secret.txt").write_text("no")
from core import missions, server, store, tools
MOVED = []
@tools.tool("y_move", "Move a file", "Mac and Olympus", "ask", hear=[r"move the test file"])
def y_move(ctx): MOVED.append(1); return {"say": "moved"}


class Web(unittest.TestCase):
    @classmethod
    def setUpClass(c): [store.purge(a["id"]) for a in store.find("approval", limit=500)]; c.s = server.serve(0); c.u = f"http://127.0.0.1:{c.s.server_address[1]}"; threading.Thread(target=c.s.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(c): c.s.halt.set(); c.s.shutdown(); c.s.server_close()
    def ask(self, path, body=None, raw=False, **h):
        r = urllib.request.Request(self.u + path, json.dumps(body).encode() if body is not None else None, {"X-Olympus": server.TOKEN, **{k.replace("_", "-"): v for k, v in h.items()}})
        try: x = urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=10); code = x.status
        except urllib.error.HTTPError as e: x, code = e, e.code
        b = x.read(); return code, b if raw else json.loads(b)
    def say(self, text, agent="jarvis"): return self.ask("/api/say", {"text": text, "agent": agent})[1]
    def test_pages_get_the_bar_and_nothing_else_leaks(self):
        c, b = self.ask("/", raw=True); self.assertEqual(200, c); self.assertIn(b'os/os.js" defer></script></head>', b); self.assertIn(server.TOKEN.encode(), b)
        for p in ("/../secret.txt", "/%2e%2e/secret.txt", "/renaissance/sw.js", "/renaissance/..%2f..%2fsecret.txt"): self.assertNotIn(b"no", self.ask(p, raw=True)[1], p)
    def test_other_sites_and_old_pages_are_refused(self):
        self.assertEqual(403, self.ask("/api/status", Host="evil.example")[0]); self.assertEqual(403, self.ask("/api/status", Sec_Fetch_Site="cross-site")[0]); self.assertEqual(403, self.ask("/api/say", {"text": "x"}, X_Olympus="old")[0]); self.assertEqual(403, self.ask("/api/stop", {"on": True}, Sec_Fetch_Site="cross-site")[0])
        self.assertEqual(404, self.ask("/api/nothing")[0]); self.assertEqual(400, self.ask("/api/say", {"text": "x", "agent": "zeus"})[0]); self.too_long()
    def too_long(self):
        try: self.assertEqual(413, self.ask("/api/say", {"text": "x" * 300000})[0])
        except (BrokenPipeError, ConnectionResetError, __import__("urllib.error").error.URLError): pass      # refused before the whole of it was read: fine too
    def test_a_sentence_becomes_a_task_a_mission_or_an_honest_no(self):
        self.assertIn("Task added", self.say("remind me to call the bank tomorrow at 10am", "edith")["say"]); r = self.say("remember that red is off, then add a task to paint the door"); end = time.time() + 8
        while store.get(r["mission"])["status"] != "done" and time.time() < end: time.sleep(.1)
        self.assertEqual("done", store.get(r["mission"])["status"]); self.assertEqual(1, len(store.find("task", "paint door"))); self.assertEqual("edith", self.ask("/api/chat?agent=edith")[1]["items"][0]["agent"]); self.assertEqual(1, len(self.ask("/api/find?q=paint&kind=task")[1]["items"]))
    def test_ask_waits_for_the_tap_and_the_stop_holds(self):
        r = self.say("move the test file"); self.assertEqual(("waiting", []), (r["kind"], MOVED)); self.assertEqual(1, len(self.ask("/api/status")[1]["waiting"])); self.assertEqual("moved", self.ask("/api/approve", {"id": r["approval"], "yes": True})[1]["say"]); self.assertEqual(400, self.ask("/api/approve", {"id": r["approval"], "yes": True})[0]); self.assertEqual([1], MOVED)
        self.ask("/api/stop", {"on": True}); self.assertIn("stopped", self.say("add a task to sleep")["say"]); self.ask("/api/stop", {"on": False}); self.assertIn("added", self.say("add a task to sleep")["say"])
    def test_a_second_core_cannot_start(self):
        with self.assertRaises(OSError): server.serve(self.s.server_address[1])


if __name__ == "__main__": unittest.main()
