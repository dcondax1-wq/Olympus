"""What happens when something breaks (J677-J688): one reading for two pages, fifty jobs, memory, big pictures, the clocks change, doubles, a killed runner, sleep, a timer, offline edits, a full disk,
a damaged index. python3 -m unittest tests.catalog.test_recovery"""
import datetime as dt, json, os, pathlib, sqlite3, tempfile, threading, time, tracemalloc
from unittest import mock
from core import connections as C, context, missions, planner, server, store, sync, tools, tools_accounts as A, tools_care as K, tools_mac, views
from core.tools import Refused, tool
from tests.catalog.kit import NOW, Case, cal, get, run, say

DAY = 86400; T_ = lambda **k: dt.datetime.fromisoformat(NOW(**k))
class Recovery(Case):
    def setUp(self): super().setUp(); views.OPEN.clear(); self.addCleanup(views.OPEN.clear)
    def tz(self, z):
        old = os.environ.get("TZ"); os.environ["TZ"] = z; time.tzset(); self.addCleanup(lambda: (os.environ.pop("TZ", None) if old is None else os.environ.__setitem__("TZ", old), time.tzset()))
    def account(self, slow=0):
        """a pretend calendar account; .reads counts how often it was really read"""
        self.reads = 0; id = "google-calendar:personal"; p = C.BY[id]; start = T_(hours=3)
        def read(c, since): self.reads += 1; time.sleep(slow); yield {"items": [("event", {"uid": "a@x", "origin": "", "cal": "main", "calendar": "Main", "ref": "a", "title": "Call with Sam", "start": start.isoformat(), "end": (start + dt.timedelta(minutes=30)).isoformat(), "tz": "", "status": "confirmed", "busy": True, "place": "", "link": "", "updated": self.reads})], "next": str(self.reads)}
        q = mock.patch.dict(p, {"check": lambda c: {"account": "me@x.example", "missing": ""}, "read": read, "ready": lambda *a: True}); q.start(); self.addCleanup(q.stop); r = mock.patch.object(C, "ready", lambda p: True); r.start(); self.addCleanup(r.stop); return id
    def tools(self, **T):
        """tools that exist only in this test"""
        for n, f in T.items(): self.addCleanup(tools.TOOLS.pop, n, None); tool(n, f"Test {n}", "Research", "write", {})(f)
        return T

    def test_J677_normal(self):
        id = self.account(.15); out = []; T = [threading.Thread(target=lambda: out.append(C.sync(id))) for _ in range(2)]; [t.start() for t in T]; [t.join() for t in T]; self.assertEqual((1, 2), (self.reads, len(out))); self.assertEqual(out[0]["read"], out[1]["read"])
        t = time.time() + views.EVERY + 5; views.see("home", "calendar", t); views.see("jarvis", "calendar", t); self.assertEqual([id], views.tick(t)); self.assertEqual(2, self.reads, "two pages, one more reading"); self.assertEqual(views.see("home", "calendar")["stamp"], views.see("jarvis", "calendar")["stamp"])
    def test_J677_edge(self): id = self.account(); C.sync(id); self.reads = 0; views.see("home", "calendar"); views.see("jarvis", "calendar"); server.GET["watch"]({"view": "home", "close": "1"}); [v.update(at=time.time() + views.EVERY) for v in views.OPEN.values()]; self.assertEqual([id], views.tick(time.time() + views.EVERY + 5)); self.assertTrue(server.GET["watch"]({"view": "jarvis", "what": "calendar"})["open"]); views.close("jarvis"); self.assertEqual([], views.tick(time.time() + 2 * views.EVERY + 9)); self.assertEqual(1, self.reads)

    def many(self, f, n=50): self.tools(slow_look=f); return [missions.start(f"Research {i}", [missions.step("a", "slow_look")], source="said") for i in range(n)]
    def hands(self, until, secs=20):
        stop = threading.Event(); missions.forever(stop); end = time.time() + secs
        while time.time() < end and not until(): time.sleep(.02)
        stop.set(); missions.ON.clear(); time.sleep(.1)
    def test_J678_normal(self):
        now, most, lock = [0], [0], threading.Lock()
        def f(ctx):
            with lock: now[0] += 1; most[0] = max(most[0], now[0])
            time.sleep(.02)
            with lock: now[0] -= 1
            return {"say": "ok"}
        self.many(f); r = self.ok(say("What is in the queue?"), "50 waiting", "At most 3 jobs"); self.assertEqual(50, r["queued"]); self.hands(lambda: all(m["status"] == "done" for m in get("mission"))); self.assertEqual(50, sum(m["status"] == "done" for m in get("mission"))); self.assertLessEqual(most[0], 3); self.assertGreater(most[0], 1)
    def test_J678_edge(self):
        go = threading.Event(); self.addCleanup(go.set); L = self.many(lambda ctx: (go.wait(15), {"say": "ok"})[1], 6); tools.TOOLS["slow_look"]["slow"] = True; self.tools(tiny=lambda ctx: {"say": "quick"}); u = missions.start("Urgent call", [missions.step("a", "tiny")], source="said")
        self.hands(lambda: store.get(u["id"])["status"] == "done", 8); self.assertEqual("done", store.get(u["id"])["status"], "two long jobs hold their places, the short one goes through the third"); self.assertEqual(0, sum(store.get(m["id"])["status"] == "done" for m in L)); go.set()
    def test_J678_front(self): self.many(lambda ctx: {"say": "ok"}, 5); self.ok(run("mission_edit", do="front", mission=get("mission")[0]["id"])); self.assertEqual("Research 4", missions.claim(time.time())[0]["title"])

    def test_J679_normal(self):
        m = missions.start("Big one", [missions.step("a", "today")]); [store.log("jarvis", f"step {i} " + "x" * 200, ref=m["id"]) for i in range(400)]; views.see("w", m["id"]); views.close("w"); tracemalloc.start(); self.addCleanup(tracemalloc.stop); a = tracemalloc.get_traced_memory()[0]
        for i in range(120): views.see(f"v{i}", m["id"]); missions.live(store.get(m["id"])); views.close(f"v{i}")
        self.assertLess(tracemalloc.get_traced_memory()[0] - a, 300_000); self.assertEqual({}, views.OPEN); views.see("page", m["id"])
        with mock.patch.object(K, "rss", lambda: 120.0): r = self.ok(say("How much memory are you using?"), "120 MB", "1 open page"); self.assertEqual(1, r["views"])
        self.assertTrue(K.rss() is None or K.rss() > 5)
    def test_J679_edge(self):
        m = missions.start("Big one", [missions.step("a", "today")]); o = missions.start("Other", [missions.step("a", "today")]); views.see("a", m["id"]); views.see("b", m["id"]); views.close("a"); store.log("jarvis", "news", ref=m["id"]); store.log("jarvis", "not mine", ref=o["id"])
        self.assertEqual((False, []), (views.news("a")["open"], views.news("a")["items"])); self.assertEqual(["news"], [l["what"] for l in views.see("b", m["id"])["items"]]); self.assertEqual([], views.see("b", m["id"])["items"], "each line once"); views.tidy(time.time() + views.KEEP + 1); self.assertEqual({}, views.OPEN, "a page that went silent is forgotten")

    def shots(self):
        f = self.w["folder"] / "shots"; f.mkdir(exist_ok=True); store.meta("folders", [str(self.w["folder"])]); p = store.put("project", {"title": "Orchard site", "status": "active", "folder": str(f)}, key="orchard"); [(f / f"screen {i}.png").write_bytes(b"\x89PNG\r\n\x1a\n" + bytes([i]) * 200_000) for i in range(4)]; return f, p
    def test_J680_normal(self):
        f, p = self.shots(); made = []
        def small(src, to, size=480): made.append(src); to.write_bytes(b"small"); return True
        with mock.patch.object(K, "shrink", small):
            r = self.ok(say("Show me the screenshots of Orchard site"), "4 pictures", "a tap opens the original"); self.assertEqual([], made, "nothing big is read for the list"); id = r["pictures"][0]["id"]; self.assertEqual(("image/jpeg", b"small"), K.picture(id)); K.picture(id); self.assertEqual(1, len(made), "made once"); self.assertEqual(("image/png", 200_008), (lambda k, b: (k, len(b)))(*K.picture(id, True)))
    def test_J680_edge(self):
        f, p = self.shots(); say("Show me the screenshots of Orchard site"); (f / "screen 2.png").unlink(); r = self.ok(say("Show me the screenshots of Orchard site"), "screen 2.png is no longer in the folder", "the others are fine"); bad = [x for x in r["pictures"] if x["missing"]]; self.assertEqual((4, 1), (len(r["pictures"]), len(bad)))
        with self.assertRaises(Refused): K.picture(bad[0]["id"])
        self.assertEqual(200_008, len(K.picture(next(x["id"] for x in r["pictures"] if not x["missing"]), True)[1])); secret = store.put("file", {"title": "k.png", "path": str(self.home / "k.png")}); (self.home / "k.png").write_bytes(b"x")
        with self.assertRaises(Refused): K.picture(secret["id"], True)

    def test_J681_normal(self):
        self.tz("America/New_York"); at = lambda *a: dt.datetime(*a).timestamp(); w = {"every": "day", "at": "07:00"}; t = at(2027, 3, 13, 12); s = missions.schedule("Briefing", [missions.step("a", "today")], w, key="b"); store.put("schedule", {"last": at(2027, 3, 13, 7)}, id=s["id"]); n = missions.coming(w, t); self.assertEqual("07:00 EDT", dt.datetime.fromtimestamp(n).astimezone().strftime("%H:%M %Z")); self.assertEqual(23, round((n - at(2027, 3, 13, 7)) / 3600))
        self.assertEqual([], [m for m in missions.tick(n - 60) if m["title"] == "Briefing"]); self.assertEqual(1, sum(m["title"] == "Briefing" for m in missions.tick(n + 5))); self.ok(say("Every morning at 7 show my tasks"), "7:00 AM", "next time")
    def test_J681_edge(self):
        self.tz("America/New_York"); at = lambda *a: dt.datetime(*a).timestamp(); w = {"every": "day", "at": "01:30"}; s = missions.schedule("Night check", [missions.step("a", "today")], w, key="n"); store.put("schedule", {"last": at(2027, 11, 6, 1, 30)}, id=s["id"]); t, ran = at(2027, 11, 7, 0, 30), []
        while t < at(2027, 11, 7, 6): ran += [t for m in missions.tick(t) if m["title"] == "Night check"]; t += 300
        self.assertEqual(["01:30 EDT"], [dt.datetime.fromtimestamp(x).astimezone().strftime("%H:%M %Z") for x in ran], "the time that comes twice counts once, the first time"); h = missions.coming({"every": "hour", "at": "00:07"}, at(2027, 11, 7, 1, 10)); self.assertEqual("01:07 EST", dt.datetime.fromtimestamp(h).astimezone().strftime("%H:%M %Z"), "an hourly check runs in both hours")

    def ready(self): return [m for m in get("mission") if m["title"].startswith("Ready for")]
    def test_J682_normal(self):
        self.ok(say("Prepare me before every meeting"), "3 hours before"); [store.drop(e["id"]) for e in get("event")]; t = T_(hours=2); cal("Call with Maya Cole", t, 30, uid="shared@google.com"); K.prep(); K.prep(); self.assertEqual(1, len(self.ready())); cal("Call with Maya Cole", t, 30, source="google-calendar:personal", uid="shared@google.com"); K.prep(); self.assertEqual(1, len(self.ready()))
        cal("Call with Maya Cole", t, 30, source="google-calendar:agency", uid="another-id"); K.prep(); K.prep(); self.assertEqual(1, len(self.ready()), "the same meeting under a second id"); self.work(); self.assertEqual("done", self.ready()[0]["status"]); self.assertEqual(1, len(get("brief")))
    def test_J682_edge(self): self.ok(say("Prepare me before every meeting")); [store.drop(e["id"]) for e in get("event")]; cal("Review call", T_(hours=1), 30); cal("Review call", T_(hours=2), 30); cal("Dentist", T_(hours=2, minutes=10), 30); K.prep(); K.prep(); self.assertEqual(2, len(self.ready())); self.assertEqual(2, len({m["asked"] for m in self.ready()})); self.ok(say("Stop preparing meetings")); cal("Demo call", T_(hours=1, minutes=30), 30); K.prep(); self.assertEqual(2, len(self.ready()))

    def killed(self):
        """the task is written, then the power goes before the mission hears of it"""
        m = missions.start("Follow up", [missions.step("a", "task_add", {"title": "Ring the printer"}), missions.step("b", "task_add", {"title": "Then the binder"}, ["a"])], source="said"); g, s = missions.claim(time.time()); self.assertTrue(tools.call(s["tool"], s["args"], s["by"], g["id"], s["id"])["ok"]); self.assertEqual("running", store.get(m["id"])["steps"][0]["status"]); return m
    def titles(self): return sorted(t["title"] for t in get("task") if t["title"] in ("Ring the printer", "Then the binder"))
    def test_J683_normal(self): m = self.killed(); self.assertEqual(1, self.boot()); self.work(); self.assertEqual(["Ring the printer", "Then the binder"], self.titles()); self.assertEqual("done", store.get(m["id"])["status"])
    def test_J683_edge(self): m = self.killed(); self.boot(); g, s = missions.claim(time.time()); tools.call(s["tool"], s["args"], s["by"], g["id"], s["id"]); self.boot(); self.boot(); self.work(); self.assertEqual(["Ring the printer", "Then the binder"], self.titles()); self.assertEqual("done", store.get(m["id"])["status"])

    def asleep(self): s = missions.schedule("Refresh", [missions.step("a", "today")], {"every": "hour", "at": "00:07"}, key="r"); now = missions.slot(s["when"], time.time()) + 600; store.put("schedule", {"last": now - 600 - 3 * 3600}, id=s["id"]); return s, now
    def test_J684_normal(self): s, now = self.asleep(); L = [m for m in missions.tick(now) if m["title"] == "Refresh"]; self.assertEqual(1, len(L)); x = store.get(s["id"]); self.assertEqual(now - 600, x["last"]); n = missions.coming(x["when"], now); self.assertEqual(3600, round(n - x["last"])); self.assertTrue(any("missed" in l["what"] for l in store.logs(limit=50)) or L[0].get("late"))
    def test_J684_edge(self): s, now = self.asleep(); [missions.tick(now + i) for i in range(6)]; self.assertEqual(1, sum(m["title"] == "Refresh" for m in get("mission"))); missions.tick(now - 600 + 3601); self.assertEqual(2, sum(m["title"] == "Refresh" for m in get("mission")))

    def test_J685_normal(self): self.ok(say("Start a focus session for 40 minutes.")); f = tools_mac.focus(); store.put("event", {"ends": f["ends"] - 900}, id=f["id"]); self.boot(); store._local.path = None; r = self.ok(say("how long is my focus")); self.assertAlmostEqual(25 * 60, r["left"], delta=5)
    def test_J685_edge(self):
        say("Start a focus session for 40 minutes."); f = tools_mac.focus(); store.put("event", {"ends": time.time() - 600}, id=f["id"]); store._local.path = None; told = []
        with mock.patch.object(tools_mac, "notify", lambda a, b: told.append(b)): self.boot(); [tools_mac.focus() for _ in range(4)]; time.sleep(.1)
        self.assertEqual(1, len(told)); self.assertIn("ended at", told[0]); self.assertEqual(1, sum(l["what"].startswith("Focus done") for l in store.logs(limit=200))); self.assertIsNone(tools_mac.focus())

    def two(self, there, here):
        """the note is on both devices; `there` = what the other one wrote while this one had no network"""
        m = missions.start("Orchard launch", [missions.step("a", "today")]); n = store.put("note", {"title": "Launch notes", "text": "First version"}, by="owner"); store.link(n["id"], m["id"], "about"); d = json.loads(json.dumps(sync.export(0, "ab12"))); mine = os.environ["OLYMPUS_HOME"]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as other:
            os.environ["OLYMPUS_HOME"] = other; sync.take(d); theirs = there and store.put("note", {"text": there}, id=n["id"], by="owner"); back = json.loads(json.dumps(sync.export(theirs["at"] - .001 if theirs else time.time(), sync.me()[:0]))); os.environ["OLYMPUS_HOME"] = mine; store.meta("sync.with", {back["who"]: n["at"] + .0001}); time.sleep(.01); here and store.put("note", {"text": here}, id=n["id"], by="owner"); r = sync.take(back); d2 = json.loads(json.dumps(sync.export(0, ""))); os.environ["OLYMPUS_HOME"] = other; sync.take(d2); far = store.get(n["id"])["text"]; os.environ["OLYMPUS_HOME"] = mine; store._local.path = None
        return n, r, far
    def test_J686_normal(self): n, r, far = self.two("", "Edited on the train"); self.assertEqual("Edited on the train", store.get(n["id"])["text"]); self.assertEqual("Edited on the train", far, "the other device has it after the network is back"); self.assertEqual([], r["clash"]); self.assertEqual("First version", store.history(n["id"])[0]["data"]["text"])
    def test_J686_edge(self): n, r, far = self.two("Edited at the desk", "Edited on the train"); self.assertEqual(1, len(r["clash"])); a = self.ok(say("Show both versions"), "Edited at the desk", "Edited on the train"); self.assertEqual({"Edited at the desk", "Edited on the train"}, set(a["versions"])); self.ok(say("keep both")); self.assertIn("Edited at the desk", store.get(n["id"])["text"]); self.assertIn("Edited on the train", store.get(n["id"])["text"])

    def full(self, more=2):
        with store.db() as c: n = c.execute("PRAGMA page_count").fetchone()[0]
        store._local.c.execute(f"PRAGMA max_page_count={n + more}")
    def room(self): store._local.c.execute("PRAGMA max_page_count=1000000")
    def test_J687_normal(self):
        self.tools(write_big=lambda ctx: {"say": "Written.", "note": store.put("note", {"title": "Big", "text": "x" * 400_000})["id"]}); m = missions.start("Report", [missions.step("a", "task_add", {"title": "First part"}), missions.step("b", "write_big", need=["a"]), missions.step("c", "task_add", {"title": "Last part"}, ["b"])], source="said"); self.assertTrue(missions.work()); self.full()
        for _ in range(3):
            try: missions.work()
            except sqlite3.OperationalError as e: self.assertIn("full", str(e))
        self.room(); x = store.get(m["id"]); self.assertEqual("done", x["steps"][0]["status"]); self.assertNotIn(x["steps"][1]["status"], ("done",)); self.assertEqual("todo", x["steps"][2]["status"]); self.boot(); x = store.get(m["id"]); x["steps"][1].update(next=0); store.put("mission", {"steps": x["steps"]}, id=m["id"], keep=False); self.work(); self.assertEqual("done", store.get(m["id"])["status"]); self.assertEqual(1, len([n for n in get("note") if n["title"] == "Big"]))
    def test_J687_edge(self):
        self.tools(write_big=lambda ctx: {"say": "Written.", "note": store.put("note", {"title": "Big", "text": "x" * 400_000})["id"]}); m = missions.start("Report", [missions.step("b", "write_big")], source="said"); self.full()
        try: missions.work()
        except sqlite3.OperationalError: pass
        L = missions.live(store.get(m["id"])); self.assertNotEqual("done", L["status"]); self.assertEqual((0, []), (L["count"]["done"], L["result"]["items"])); self.assertEqual("", L["sure"]); self.assertEqual([], get("note")[:0] + [n for n in get("note") if n["title"] == "Big"])
        with self.assertRaises(sqlite3.OperationalError): store.put("note", {"text": "y" * 400_000})
        self.room(); self.assertTrue(store.put("note", {"text": "after"})["id"], "and it goes on when there is room")

    def hurt(self, sql="DELETE FROM words_data"):
        n = store.put("note", {"title": "Orchard", "text": "The marmalade recipe"}); [store.put("note", {"text": f"filler {i}"}) for i in range(20)]
        with store.db() as c: c.execute(sql)
        return n
    def test_J688_normal(self):
        for sql in ("DELETE FROM words_data", "UPDATE words_data SET block=x'00ff00ff'"): n = self.hurt(sql); self.assertFalse(store.index_ok()); self.ok(say("Rebuild the search index"), "made it again", "checked"); self.assertTrue(store.index_ok()); self.assertIn(n["id"], [x["id"] for x in store.find("note", "marmalade")])
        n = self.hurt(); self.assertTrue(store.find("note", "marmalade"), "a search mends it by itself"); self.hurt("UPDATE words_data SET block=x'00ff00ff'"); store.meta("index.look", None); K.index_look(); self.assertTrue(store.index_ok()); self.ok(say("remember that the gate code is seven")); m = get("memory")[0]; run("forget", id=m["id"]); store.index_make(); self.assertEqual([], store.find("memory", "gate", gone=True), "what he had forgotten does not come back into the search")
    def test_J688_edge(self):
        n = self.hurt(); before = {r["id"]: r["text"] for r in get("note") if r.get("text")}; real, k = store._words, [0]
        def cut(d):
            k[0] += 1
            if k[0] > 5: raise KeyboardInterrupt
            return real(d)
        with mock.patch.object(store, "_words", cut), self.assertRaises(KeyboardInterrupt): store.index_make()
        self.assertEqual(before, {r["id"]: r["text"] for r in get("note") if r.get("text")}); self.assertFalse(store.index_ok()); store.index_make(); self.assertIn(n["id"], [x["id"] for x in store.find("note", "marmalade")])


if __name__ == "__main__": import unittest; unittest.main()
