"""python3 -m unittest tests.test_core_missions   (missions, restart, limits, schedule)"""
import datetime as dt, os, tempfile, time, unittest
from unittest import mock
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp(); os.environ["TZ"] = "America/New_York"; getattr(time, "tzset", lambda: None)()
from core import missions as M, store, tools

N = {}
def count(k): N[k] = N.get(k, 0) + 1; return N[k]
@tools.tool("x_find", "Find", "Research", "read")
def x_find(ctx): count("find"); return {"say": "2 found", "items": [{"link": "a.example"}, {"link": "b.example"}]}
@tools.tool("x_use", "Use", "Research", "write", {"link": {"type": "string"}}, need=["link"])
def x_use(ctx, link): count("use"); return {"say": f"used {link}"}
@tools.tool("x_move", "Move a file", "Mac and Olympus", "ask", {"n": {"type": "integer"}})
def x_move(ctx, n=1): count("move"); return {"say": "moved"}
@tools.tool("x_flaky", "Fails twice", "Research")
def x_flaky(ctx):
    if count("flaky") < 3: raise OSError("network")
    return {"say": "third time"}
@tools.tool("x_dead", "Always fails", "Research")
def x_dead(ctx): raise tools.Refused("The site says no.")
@tools.tool("x_ai", "Ask", "AI collaboration")
def x_ai(ctx): count("ai"); return {"say": "ok"}

def run(t=None):
    c = [t or time.time()]
    while M.work(lambda: c[0]): pass
def later(s): run(time.time() + s)
def st(m): m = store.get(m["id"]); return m["status"], [s["status"] for s in m["steps"]]


class Missions(unittest.TestCase):
    def setUp(self): N.clear(); [store.purge(m["id"]) for k in ("mission", "schedule", "approval") for m in store.find(k, limit=500)]; store.meta("limits", None); store.meta("stop", None); store.meta(f"spent:{dt.date.today()}", None)
    def test_steps_pass_results_on(self):
        m = M.start("Leads", [M.step("find", "x_find"), M.step("use", "x_use", {"link": "$find.items.1.link"}, ["find"])], key="a"); self.assertEqual(m["id"], M.start("Leads", [M.step("find", "x_find")], key="a")["id"]); run()
        self.assertEqual(("done", ["done", "done"]), st(m)); self.assertEqual("used b.example", M.outs(m["id"])["use"]["say"]); run(); self.assertEqual({"find": 1, "use": 1}, N)
    def test_the_short_hand_does_not_call_a_job_waiting(self):
        """the hand for short steps finds a long one next: another hand takes it at once, so the job says running, not waiting"""
        with mock.patch.object(M, "QUICK", lambda s: s["id"] == "a"):
            m = M.start("Long", [M.step("a", "x_find"), M.step("b", "x_find", need=["a"])]); self.assertTrue(M.work(quick=True)); self.assertIsNone(M.claim(time.time(), quick=True)); self.assertEqual("running", st(m)[0]); run(); self.assertEqual("done", st(m)[0])
    def test_restart_in_the_middle(self):
        m = M.start("Long", [M.step("a", "x_find"), M.step("b", "x_move", {"n": 1}, ["a"]), M.step("c", "x_use", {"link": "x"}, ["b"])]); M.work(); run(); self.assertEqual(("waiting", ["done", "waiting", "todo"]), st(m))
        tools.answer(store.get(m["id"])["steps"][1]["approval"], True); got = M.claim(time.time()); self.assertEqual("b", got[1]["id"])       # power cut here
        store._local.path = None; self.assertEqual(1, M.recover()); run(); self.assertEqual("done", st(m)[0]); self.assertEqual({"find": 1, "move": 1, "use": 1}, N)
    def test_a_no_skips_only_what_needs_it(self):
        m = M.start("No", [M.step("b", "x_move", {"n": 2}), M.step("c", "x_use", {"link": "x"}, ["b"]), M.step("d", "x_find", need=["b"], any=True)]); run(); tools.answer(store.get(m["id"])["steps"][0]["approval"], False); run(); self.assertEqual(("partly", ["skipped", "skipped", "done"]), st(m)); self.assertNotIn("move", N)
    def test_tries_again_then_gives_up(self):
        m = M.start("Flaky", [M.step("a", "x_flaky")]); run(); self.assertEqual("waiting", st(m)[0]); later(200); later(2000); self.assertEqual("done", st(m)[0]); d = M.start("Dead", [M.step("a", "x_dead")]); [later(x) for x in (0, 200, 2000, 9000)]
        self.assertEqual("failed", st(d)[0]); self.assertEqual("The site says no.", store.get(d["id"])["steps"][0]["why"]); M.do(d["id"], "retry"); self.assertEqual("queued", st(d)[0])
    def test_pause_cancel_stop_handoff(self):
        m = M.start("P", [M.step("a", "x_find"), M.step("b", "x_use", {"link": "x"}, ["a"])]); M.work(); M.do(m["id"], "pause"); run(); self.assertEqual("todo", st(m)[1][1]); M.do(m["id"], "handoff", "edith", "yours now"); self.assertEqual("edith", store.get(m["id"])["agent"]); M.do(m["id"], "resume")
        store.meta("stop", True); run(); self.assertEqual("todo", st(m)[1][1]); store.meta("stop", None); run(); self.assertEqual("done", st(m)[0])
        c = M.start("C", [M.step("a", "x_find")]); M.do(c["id"], "cancel"); run(); self.assertEqual("todo", st(c)[1][0])
        with self.assertRaises(tools.Refused): M.do(c["id"], "resume")
    def test_limits_and_late_answers(self):
        store.meta("limits", {"ai": 1}); m = M.start("AI", [M.step("a", "x_ai"), M.step("b", "x_ai")]); run(); self.assertEqual(1, N["ai"]); self.assertIn("limit", store.get(m["id"])["why"]); run(time.time() + 86400); self.assertEqual("done", st(m)[0])
        h = M.start("Hang", [M.step("a", "x_find")]); m2, s = M.claim(time.time()); later(3600); later(9000); self.assertEqual("done", st(h)[0])
    def test_schedule_once_per_time_even_after_sleep(self):
        T = lambda *a: dt.datetime(*a).timestamp(); s = M.schedule("Brief", [M.step("a", "x_find")], {"every": "day", "at": "06:00"}, key="brief"); self.assertEqual(s["id"], M.schedule("Brief", [M.step("a", "x_find")], {"every": "day", "at": "06:00"}, key="brief")["id"]); store.put("schedule", {"last": T(2027, 3, 12, 6)}, id=s["id"])
        self.assertEqual([], M.tick(T(2027, 3, 13, 5, 59))); self.assertEqual(1, len(M.tick(T(2027, 3, 13, 6, 0)))); self.assertEqual([], M.tick(T(2027, 3, 13, 6, 1)))
        self.assertEqual(1, len(M.tick(T(2027, 3, 17, 15, 0)))); self.assertEqual([], M.tick(T(2027, 3, 18, 5, 0)))         # clocks changed on 03-14 and the lid was shut for four days
        self.assertEqual(T(2027, 3, 14, 18), M.slot({"every": "sun", "at": "18:00"}, T(2027, 3, 17, 12))); self.assertIsNone(M.slot({"once": T(2027, 3, 18)}, T(2027, 3, 17)))
        n = M.start("Night", [M.step("a", "x_find")], night=True); run(T(2027, 3, 20, 14)); self.assertEqual("queued", st(n)[0]); run(T(2027, 3, 20, 23)); self.assertEqual("done", st(n)[0])


if __name__ == "__main__": unittest.main()
