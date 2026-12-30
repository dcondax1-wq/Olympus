"""When something hangs, breaks or costs: a service that never answers, a computer that stops in the middle, a sign-in that ran out, two workers at one budget, and a search in ten thousand notes (J665-J670, J673).
    python -X utf8 -m tests.catalog.test_speed"""
import json, threading, time, types, unittest
from unittest import mock
from core import connections as C, context, missions, planner, search as S, store, tools
from core.tools import Refused, tool
from tests.catalog import kit
from tests.catalog.kit import get, run, say

TX = {"type": "string"}; GATE, CALLS, STEP = {}, [], missions.step
@tool("sp_hang", "Ask a service that may never answer", "Missions and memory", "read", {"n": TX})
def sp_hang(ctx, n=""): e = GATE.setdefault(n, threading.Event()); CALLS.append(n); k = CALLS.count(n); e.wait(20) if k == 1 else None; return {"say": f"Answer {k} for {n}."}
@tool("sp_quick", "Do something quick", "Missions and memory", "read", {"n": TX})
def sp_quick(ctx, n=""): return {"say": f"Quick {n}."}
@tool("sp_write", "Write two notes", "Missions and memory", "write", {"n": TX, "stop": {"type": "boolean"}})
def sp_write(ctx, n="", stop=False):
    CALLS.append(n); store.put("note", {"title": f"{n}, first half", "text": "x"}, by=ctx["agent"])
    if stop: raise KeyboardInterrupt                      # the computer goes off here
    store.put("note", {"title": f"{n}, second half", "text": "y"}, by=ctx["agent"]); return {"say": f"Both halves of {n} are written."}
@tool("sp_mail", "Read the agency mailbox", "Planning", "read", {})
def sp_mail(ctx): C._work("gmail:agency", lambda p: {"read": time.time()}); return {"say": "Mail read."}


class Test(kit.Case):
    def setUp(self): super().setUp(); GATE.clear(); CALLS.clear(); missions.HANDS.clear()
    def go(self, title, *steps, **k): return missions.start(title, list(steps), source="said", **k)["id"]
    def until(self, f, s=8):
        t = time.time() + s
        while time.time() < t:
            if v := f(): return v
            time.sleep(.03)
        return f()
    def runner(self):
        stop = threading.Event(); T = missions.forever(stop, hands=3, look=.1)
        def end(): stop.set(); [e.set() for e in GATE.values()]; [t.join(12) for t in T]; missions.ON.clear()
        self.addCleanup(end)
    def test_J665_normal(self):
        store.meta("limits", {"minutes": .01}); self.runner(); H = [self.go(f"Review {i}", STEP("a", "sp_hang", {"n": f"h{i}"})) for i in range(3)]; self.assertTrue(self.until(lambda: len(CALLS) >= 2)); q = self.go("A quick look", STEP("a", "sp_quick", {"n": "one"}))
        self.assertTrue(self.until(lambda: store.get(q)["status"] == "done"), "three hung services must not keep the workers"); self.assertTrue(self.until(lambda: all(store.get(h)["steps"][0].get("why") == "It took too long." for h in H[:2])))
        self.assertFalse(any(e.is_set() for e in GATE.values()))
    def test_J665_edge(self):
        store.meta("limits", {"minutes": .01}); self.runner(); h = self.go("Review", STEP("a", "sp_hang", {"n": "late"})); self.assertTrue(self.until(lambda: store.get(h)["steps"][0].get("why") == "It took too long."))
        m = store.get(h); m["steps"][0]["next"] = 0; store.put("mission", {"steps": m["steps"]}, id=h, keep=False); self.assertTrue(self.until(lambda: store.get(h)["status"] == "done")); self.assertEqual("Answer 2 for late.", store.get(h)["steps"][0]["out"]["say"])
        GATE["late"].set(); time.sleep(.4); self.assertEqual("Answer 2 for late.", store.get(h)["steps"][0]["out"]["say"], "the late first answer must not replace the newer one"); self.assertEqual(2, CALLS.count("late"))
    def cut(self, id, tool="sp_quick"):
        """the line breaks while the first step runs, then the computer comes back"""
        m, s = missions.claim(time.time()); self.assertEqual((id, tool), (m["id"], s["tool"])); return s
    def test_J666_normal(self):
        h = self.go("Read the week", STEP("a", "sp_quick", {"n": "a"}), STEP("b", "sp_quick", {"n": "b"}, ["a"])); self.assertTrue(missions.work()); first = store.get(h)["steps"][0]["out"]; self.cut(h); self.assertEqual("running", store.get(h)["steps"][1]["status"])
        self.assertEqual(1, self.boot()); self.work(); m = store.get(h); self.assertEqual("done", m["status"]); self.assertEqual(["a", "b"], [s["id"] for s in m["steps"]]); self.assertEqual(first, m["steps"][0]["out"]); self.assertEqual(1, len([x for x in get("mission") if x["title"] == "Read the week"]))
    def test_J666_edge(self):
        def half(n):
            h = self.go(f"Write {n}", STEP("a", "sp_write", {"n": n, "stop": True}))
            with self.assertRaises(KeyboardInterrupt): missions.work()
            self.boot(); self.work(); m = store.get(h); s = m["steps"][0]; self.assertEqual(("waiting", "waiting"), (m["status"], s["status"])); self.assertIn(f"{n}, first half", s["why"]); self.assertEqual(1, CALLS.count(n), "it is never written twice without his word")
            w = missions.live(m)["waiting"][0]; self.assertEqual(["keep", "again"], [c["id"] for c in w["ask"]]); return h
        a = half("Alpha"); self.ok(run("mission_answer", mission=a, step="a", pick="keep")); self.work(); m = store.get(a); self.assertEqual("done", m["status"]); self.assertEqual(1, len(get("note", "Alpha"))); self.assertIn("Alpha, first half", json.dumps(m["steps"][0]["out"]))
        b = half("Beta"); m = store.get(b); m["steps"][0]["args"]["stop"] = False; store.put("mission", {"steps": m["steps"]}, id=b, keep=False); self.ok(run("mission_answer", mission=b, step="a", pick="again")); self.work(); self.assertEqual("done", store.get(b)["status"]); self.assertEqual(2, CALLS.count("Beta"))
    def grant(self, good):
        p = dict(C.provider("gmail:agency"), ready=lambda c: True); real = C.provider; q = mock.patch.object(C, "provider", lambda i: p if i == "gmail:agency" else real(i)); q.start(); self.addCleanup(q.stop)
        C.pulse("gmail:agency", ok=time.time() - 3600, account="hello@agency.example", trouble=None if good else {"kind": "expired", "say": "The sign-in of the agency Google account ended. Sign in again.", "at": time.time()})
    def test_J667_normal(self):
        from core.adapters import Revoked
        self.grant(True); bad = mock.patch.object(C, "_note", C._note); gone = {"on": True}
        def read(ctx=None):
            def job(p):
                if gone["on"]: raise Revoked("The sign-in of the agency Google account ended. Sign in again.")
                return {"read": time.time()}
            C._work("gmail:agency", job); return {"say": "Mail read."}
        with mock.patch.dict(tools.TOOLS["sp_mail"], {"fn": lambda ctx: read()}):
            h = self.go("Morning mail", STEP("mail", "sp_mail"), STEP("sum", "sp_quick", {"n": "summary"}, ["mail"])); self.work(); m = missions.live(store.get(h)); self.assertEqual("waiting", m["status"]); self.assertEqual("gmail:agency", m["waiting"][0]["account"]); self.assertIn("Sign in again", m["waiting"][0]["say"]); self.assertEqual("todo", store.get(h)["steps"][1]["status"])
            self.work(); self.assertEqual("waiting", store.get(h)["status"]); gone["on"] = False; C.pulse("gmail:agency", trouble=None, ok=time.time()); self.work(); m = store.get(h); self.assertEqual("done", m["status"]); self.assertEqual("Mail read.", m["steps"][0]["out"]["say"])
    def test_J667_edge(self):
        self.grant(False); self.ok(say("what's on my calendar today")); r = self.ok(say("add a task to call the bank tomorrow")); self.assertTrue(get("task", "call the bank")); t = self.go("Local things", STEP("a", "today"), STEP("b", "agenda_show")); self.work(); self.assertEqual("done", store.get(t)["status"]); self.assertEqual("expired", C.state("gmail:agency")[0]); self.assertNotEqual("expired", C.state("apple-calendar")[0])
    def link(self):
        from connector import link
        for k, v in (("OLYMPUS_LINK_ROUTE", "mock"),): q = mock.patch.dict("os.environ", {k: v}); q.start(); self.addCleanup(q.stop)
        return link
    def two(self):
        w = store.put("project", {"title": "Lund website", "alias": "lund", "status": "active"}, key="lund website", client="lund"); store.put("note", {"title": "Garden button", "text": "The booking button of Garden & Stone is green."}, key="garden button", client="garden"); store.put("note", {"title": "Lund button", "text": "The booking button of Lund Dental is blue."}, key="lund button", client="lund"); return w
    def test_J668_normal(self):
        link, lund = self.link(), self.two(); q = {"goal": "What colour is the booking button?"}; store.meta("project_now", self.w["project"]["id"]); a = link.run("ask_gpt", q); self.assertFalse(a["cached"]); self.assertTrue(link.run("ask_gpt", q)["cached"])
        store.meta("project_now", lund["id"]); b = link.run("ask_gpt", q); self.assertFalse(b["cached"], "the other client's saved answer must not come back"); J = get("gpt_job", scope="test"); self.assertEqual({"garden", "lund"}, {j["client"] for j in J}); self.assertEqual(2, len({j["key"] for j in J}))
    def test_J668_edge(self):
        lund = self.two(); store.meta("project_now", self.w["project"]["id"]); a = self.ok(say("search for the booking button")); self.assertIn("green", json.dumps(a["items"])); store.meta("project_now", lund["id"]); b = self.ok(say("search for the booking button")); off = set(b.get("aside") or []); mine = json.dumps([x for x in b["items"] if x["id"] not in off])
        self.assertIn("blue", mine); self.assertNotIn("green", mine); self.assertNotIn("green", b["say"])
    def api(self, usage, status="completed"):
        try: import openai                                # noqa: F401
        except ImportError: q = mock.patch.dict("sys.modules", {"openai": types.SimpleNamespace(OpenAI=None, APIStatusError=type("A", (Exception,), {}), APIConnectionError=type("B", (Exception,), {}))}); q.start(); self.addCleanup(q.stop)
        store.meta("gpt_cap", {"usd": 1.0, "spent": 0.0, "in": 2.0, "out": 10.0, "model": "m-1"}); r = types.SimpleNamespace(usage=usage, status=status, output_text="{}", model="m-1"); return types.SimpleNamespace(responses=types.SimpleNamespace(create=lambda **k: r), close=lambda: None)
    def test_J669_normal(self):
        from connector import link
        U = types.SimpleNamespace; _, model, u = link.via_api("hi", self.api(U(input_tokens=1000, output_tokens=100))); self.assertEqual({"input_tokens": 1000, "output_tokens": 100, "usd": .003}, u); self.assertAlmostEqual(.003, store.meta("gpt_cap")["spent"])
        _, model, u = link.via_api("hi", self.api(U(input_tokens=1000, output_tokens=None))); self.assertEqual({"input_tokens": 1000, "usd": "unknown"}, u); self.assertGreater(store.meta("gpt_cap")["spent"], .003)
        store.put("mission", {"title": "A review", "status": "done", "agent": "edith", "goal": "", "answer": "", "steps": [{**STEP("a", "ask_gpt"), "status": "done", "out": {"ok": True, "say": "x", "model": "m-1", "usage": {"input_tokens": 1000}, "cost": None, "route": "api"}}]}, key="rev"); r = self.ok(say("show the AI costs by mission")); self.assertIn("unknown", r["say"])
    def test_J669_edge(self):
        from connector import link
        c = self.api(types.SimpleNamespace(input_tokens=5000, output_tokens=2000), "incomplete")
        with self.assertRaises(link.Fail): link.via_api("hi", c)
        self.assertAlmostEqual(.03, store.meta("gpt_cap")["spent"], msg="an answer that was cut off was still paid"); store.meta("gpt_cap", {**store.meta("gpt_cap"), "usd": .031})
        with self.assertRaises(link.Fail) as e: link.via_api("hi", c)
        self.assertIn("cap is left", str(e.exception))
    def race(self, most, usd):
        store.meta("limits", {"usd": usd}); [self.go(f"Review {i}", STEP("a", "sp_paid", {"n": str(i)})) for i in range(2)]; go, got = threading.Barrier(2), []
        def one(): go.wait(); got.append(missions.claim(time.time()))
        with mock.patch.object(missions, "MOST", lambda n: most): T = [threading.Thread(target=one) for _ in range(2)]; [t.start() for t in T]; [t.join() for t in T]
        return [g for g in got if g]
    def test_J670_normal(self):
        t = {**tools.TOOLS["sp_quick"], "name": "sp_paid", "group": "AI collaboration", "ready": None}
        with mock.patch.dict(tools.TOOLS, {"sp_paid": t}):
            for _ in range(6): self.assertEqual(1, len(self.race(.06, .10)), "two workers must not spend the same rest"); [missions.do(m["id"], "cancel") for m in get("mission") if m["status"] in missions.OPEN]
    def test_J670_edge(self):
        t = {**tools.TOOLS["sp_quick"], "name": "sp_paid", "group": "AI collaboration", "ready": None}
        with mock.patch.dict(tools.TOOLS, {"sp_paid": t}), mock.patch.object(missions, "MOST", lambda n: .05 if n == "sp_paid" else 0): self.assertEqual(2, len(self.race(.05, .10))); self.assertIsNone(missions.claim(time.time())); M = get("mission", status="waiting") + get("mission", status="queued"); h = self.go("A third", STEP("a", "sp_paid", {"n": "3"})); self.assertIsNone(missions.claim(time.time())); self.assertIn("limit is reached", store.get(h)["why"])
    def notes(self, n=10000):
        W = "cedar oak table chair lamp stone garden window door kitchen counter paint frame shelf brick tile roof gutter lawn hedge".split(); X = ("garden", "lund", "cedar", "oak", "brook")
        with store.db():
            for i in range(n): store.put("note", {"title": f"Note {i} about the {W[i % 20]}", "text": f"The {W[(i * 7) % 20]} and the {W[(i * 3) % 20]} number {i}. {'Send the zebra catalogue. ' if i % 2500 == 0 else ''}{W[(i * 11) % 20].title()} first."}, key=f"n{i}", client=X[i % 5])
    def test_J673_normal(self):
        self.notes(); run("search", q="warm up"); T = []
        for _ in range(3): t = time.perf_counter(); r = self.ok(run("search", q="zebra catalogue")); T.append((time.perf_counter() - t) * 1000)
        self.assertEqual(4, len(r["items"])); self.assertTrue(all("zebra" in x["text"].lower() for x in r["items"])); r = self.ok(run("search", q="zebra catalogue", client="garden")); self.assertEqual({"garden"}, {x["client"] for x in r["items"]}); self.assertIn("ms", r); print(f"# search in 10,000 notes: {min(T):.0f} ms, it says {r['ms']} ms"); self.assertLess(min(T), 1500)
    def test_J673_edge(self):
        self.notes(1500); n = store.find("note", "zebra", limit=5)[0]; self.assertTrue(self.ok(run("search", q="zebra"))["items"]); store.put("note", {"text": "Send the walnut samples."}, id=n["id"], by="owner"); self.assertNotIn(n["id"], [x["id"] for x in run("search", q="zebra")["items"]]); self.assertIn(n["id"], [x["id"] for x in run("search", q="walnut samples")["items"]])


if __name__ == "__main__": unittest.main(verbosity=1)
