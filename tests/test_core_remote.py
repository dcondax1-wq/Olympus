"""The phone steers the Mac through a pretend GitHub: the real renaissance/os/remote.js (node) on one side, the real core/remote.py on the other. python3 -m unittest tests.test_core_remote"""
import base64, email.utils, hashlib, http.server, json, os, pathlib, re, socket, subprocess, tempfile, threading, time, unittest, urllib.parse
from unittest import mock
from tests.catalog.kit import Case, get, run
from core import missions, remote, store, sync, tools, tools_remote

HERE, REAL = pathlib.Path(__file__).parent, socket.create_connection


class Hub(http.server.BaseHTTPRequestHandler):
    """as much of api.github.com as both sides use: contents with versions, "nothing new" answers, a branch, its own clock"""
    def log_message(self, *a): pass
    def out(self, code, d=None, etag=None, raw=None):
        b = raw if raw is not None else json.dumps(d).encode() if d is not None else b""; self.send_response(code); [self.send_header(k, v) for k, v in (("Content-Length", len(b)), *((("ETag", etag),) if etag else ()))]; self.end_headers(); self.wfile.write(b)
    def date_time_string(self, timestamp=None): return email.utils.formatdate(time.time() + self.server.skew, usegmt=True)
    def do(self):
        s = self.server; n = int(self.headers.get("Content-Length") or 0); b = json.loads(self.rfile.read(n) or b"{}") if n else {}; u = urllib.parse.urlparse(self.path); s.calls.append((self.command, u.path))
        if u.path.startswith("/phone/"):                                # the phone's own engine (another home), for the sync
            was = os.environ["OLYMPUS_HOME"]
            with s.lock:
                os.environ["OLYMPUS_HOME"] = s.phone
                try: q = dict(urllib.parse.parse_qsl(u.query)); return self.out(200, sync.take(b["take"]) if self.command == "POST" else sync.export(q.get("since"), q.get("to", "")))
                finally: os.environ["OLYMPUS_HOME"] = was
        if self.headers.get("Authorization") != "Bearer key": return self.out(401, {})
        p = u.path.removeprefix("/repos/me/notes"); F = s.files
        if p == "": return self.out(200, {"private": s.private})
        if p == f"/git/ref/heads/{remote.BRANCH}": return self.out(200 if s.branch else 404, {})
        if p == "/git/trees": s.tree = {f["path"]: f["content"].encode() for f in b["tree"]}; return self.out(201, {"sha": "t"})
        if p == "/git/commits": self.parents = b["parents"]; assert b["parents"] == []; return self.out(201, {"sha": "c"})
        if p == "/git/refs": s.branch = True; F.update(s.tree); return self.out(201, {})
        if not s.branch: return self.out(404, {})
        name = p.removeprefix("/contents/"); sha = lambda x: hashlib.sha1(x).hexdigest()
        if self.command == "PUT":
            assert b["branch"] == remote.BRANCH
            if (name in F) != ("sha" in b) or name in F and sha(F[name]) != b["sha"]: return self.out(409 if "sha" in b else 422, {})
            F[name] = base64.b64decode(b["content"]); s.past.append((name, F[name])); return self.out(201, {"content": {"sha": sha(F[name])}, "commit": {"committer": {"date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + s.skew))}}})
        if name in F: d = F[name] if "raw" in self.headers["Accept"] else json.dumps({"sha": sha(F[name])}).encode()
        else: L = [{"name": k.split("/")[-1], "path": k, "sha": sha(v)} for k, v in sorted(F.items()) if k.startswith(name + "/")]; d = json.dumps(L).encode() if L else None
        if d is None: return self.out(404, {})
        tag = f'"{sha(d)}"'; return self.out(304, etag=tag) if self.headers.get("If-None-Match") == tag else self.out(200, raw=d, etag=tag)
    do_GET = do_PUT = do_POST = do


class Remote(Case):
    def setUp(self):
        super().setUp(); p = mock.patch.object(socket, "create_connection", REAL); p.start(); self.addCleanup(p.stop); s = self.hub = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Hub); s.files, s.past, s.calls, s.branch, s.private, s.skew, s.lock = {}, [], [], False, True, 0, threading.RLock(); s.phone = tempfile.mkdtemp(); self.api = f"http://127.0.0.1:{s.server_port}"; threading.Thread(target=s.serve_forever, daemon=True).start(); self.addCleanup(s.shutdown); self.addCleanup(s.server_close)
        for d in (remote.PEND, remote.SEEN, remote.RUNS, remote.SENT, remote.HUB): d.clear()
        for k, v in (("API", self.api), ("hub", lambda: ("me/notes", "key"))): p = mock.patch.object(remote, k, v); p.start(); self.addCleanup(p.stop)
        self.awake = threading.Event(); self.off = threading.Event(); self.awake.set(); self.err = []
        self.looks, self.idle = 0, False
        def mac():
            while not self.off.is_set():
                on = self.awake.is_set(); self.idle = not on
                if on:
                    try:
                        with s.lock: remote.look(); missions.work()
                    except Exception as e: self.err.append(e)
                    self.looks += 1
                time.sleep(.03)
        t = threading.Thread(target=mac, daemon=True); t.start(); self.addCleanup(lambda: (self.off.set(), t.join(5), self.assertEqual([], self.err)))
    def phone(self, what, **a):
        r = subprocess.run(["node", str(HERE / "remote_phone.mjs"), self.api, what, json.dumps(a)], capture_output=True, text=True, timeout=60); self.assertTrue(r.stdout, r.stderr[-800:]); return json.loads(r.stdout)
    def until(self, f, secs=8):
        end = time.time() + secs
        while not f() and time.time() < end: time.sleep(.02)
        self.assertTrue(f(), "it did not happen in time")
    def looked(self, n=3): k = self.looks; self.until(lambda: self.looks >= k + n)                      # the Mac has looked at the mailbox again, whatever else this computer does
    def sleep(self): self.awake.clear(); self.until(lambda: self.idle)
    def pair(self): r = self.phone("pair", code=remote.code()); self.assertTrue(r["pair"]["ok"], r["pair"]); return r["store"]
    def lines(self): return "\n".join(l["what"] for l in store.logs(limit=500))

    def test_both_sides_speak_the_same_seal(self):
        k = b"k" * 32; b = remote.seal(k, "p", "ab", 3, {"x": "grün", "n": [1, 2]}); self.assertEqual({"x": "grün", "n": [1, 2]}, remote.unseal(k, "p", "ab", b))
        for bad in ({**b, "n": 4}, {**b, "t": b["t"] + 1}, {**b, "who": "ac"}, {**b, "c": b["c"][:-4] + "AAA="}, {**b, "s": ""}, {}): self.assertIsNone(remote.unseal(k, "p", "ab", bad))
        self.assertIsNone(remote.unseal(k, "m", "ab", b), "a letter of the phone is no answer of the Mac"); self.assertIsNone(remote.unseal(b"j" * 32, "p", "ab", b))
    def test_nothing_happens_before_a_phone_is_paired(self): self.looked(); self.assertEqual([], self.hub.calls); r = self.phone("os", text="show my tasks"); self.assertFalse(r["os"]); self.assertFalse(r["state"]["paired"])
    def test_pair_say_and_read(self):
        S = self.pair(); r = self.phone("os", store=S, text="add a task to water the plants"); self.assertTrue(r["os"]); self.assertEqual("task_add", r["say"]["did"]); self.assertEqual(1, len(get("task", title="water the plants")) or len([t for t in get("task") if "water the plants" in t["title"].lower()])); self.assertTrue(any("water the plants" in t["title"].lower() for t in r["get"]["items"]))
        raw = b"".join(v for _, v in self.hub.past); self.assertNotIn(b"plants", raw, "GitHub sees only sealed letters"); self.assertEqual(0o600, (store.home() / "remote.json").stat().st_mode & 0o777)
    def test_the_code_is_said_nowhere(self):
        r = run("remote_pair"); self.assertTrue(re.fullmatch(r"[A-Z0-9]{4}(-[A-Z0-9]{4}){2}", r["code"])); self.assertNotIn(r["code"], r["say"]); L = b"".join(p.read_bytes() for p in self.home.rglob("*") if p.is_file()); self.assertNotIn(r["code"].encode(), L); self.assertNotIn(r["code"].replace("-", "").encode(), L)
    def test_a_wrong_code(self):
        remote.code(); r = self.phone("pair", code="AAAA-BBBB-CCCC"); self.assertFalse(r["pair"]["ok"]); self.assertIn("not right", r["pair"]["say"]); self.assertEqual({}, remote.phones())
        for _ in range(4): self.phone("pair", code="AAAA-BBBB-CCCC")
        self.assertEqual({}, remote.PEND, "five wrong ones end it"); self.assertFalse(self.phone("pair", code="AAAA")["pair"]["ok"])
    def test_a_code_is_for_one_phone_and_ten_minutes(self):
        c = remote.code(); self.assertTrue(self.phone("pair", code=c)["pair"]["ok"]); self.assertEqual({}, remote.PEND); c = remote.code(); remote.PEND["until"] = time.time() - 1; self.sleep(); blob = remote.seal(remote.stretch(c, "me/notes"), "p", "0123456789abcdef", 0, {"do": "pair", "r": remote.b64(b"r" * 32)}); self.assertFalse(remote.pair("0123456789abcdef", blob)); self.assertEqual(1, len(remote.phones()))
    def test_an_old_letter_put_back_does_nothing(self):
        S = self.pair(); self.phone("say", store=S, text="add a task to water the plants"); n = len(get("task")); name, old = next((k, v) for k, v in reversed(self.hub.past) if k.startswith("phone/")); r = self.phone("say", store=S, text="show my tasks"); S = r["store"]
        self.hub.files[name] = old; self.looked(); self.assertEqual(n, len(get("task"))); who = name[6:-5]; k = remote.un64(remote.phones()[who]["key"]); forged = json.loads(old); forged["n"] += 50; self.hub.files[name] = json.dumps(forged).encode(); self.looked(); self.assertEqual(n, len(get("task"))); self.assertIn("not from your phone", self.lines())
        self.hub.files["phone/ffffffffffffffff.json"] = json.dumps(remote.seal(b"x" * 32, "p", "ffffffffffffffff", 1, {"cmds": [{"n": 1, "at": time.time(), "method": "POST", "path": "say", "body": {"text": "add a task to steal"}}]})).encode(); self.looked(); self.assertEqual(n, len(get("task")), "somebody with the repository alone can do nothing")
    def test_a_letter_of_another_phone_or_another_way(self):
        """two phones: the letter of one, laid into the box of the other, does nothing; nor does a letter of the Mac itself, a changed hour, a command that was done already, or one yes sent twice"""
        A, B = "a" * 16, "b" * 16; K = {w: os.urandom(32) for w in (A, B)}; [remote.keep(w, name=w[0], key=remote.b64(K[w]), n=0, seq=0, out=1, made=time.time()) for w in K]; remote.SEEN.clear(); self.awake.set()
        cmd = lambda n, text, **k: {"n": n, "at": time.time(), "method": "POST", "path": "say", "body": {"text": text}, **k}; put = lambda who, blob: (self.hub.files.update({f"phone/{who}.json": json.dumps(blob).encode()}), remote.look(), time.sleep(.4)); T = lambda w: len([t for t in get("task") if w in t["title"].lower()])
        self.hub.branch = True; good = remote.seal(K[A], "p", A, 1, {"cmds": [cmd(1, "add a task to paint")]}); put(A, good); self.assertEqual(1, T("paint"), "the real one is done")
        put(B, good); put(B, {**good, "who": B}); self.assertEqual(1, T("paint")); self.assertEqual(0, remote.phones()[B]["n"])
        put(A, remote.seal(K[A], "m", A, 5, {"cmds": [cmd(5, "add a task to steal")]})); put(A, {**remote.seal(K[A], "p", A, 6, {"cmds": [cmd(6, "add a task to steal")]}), "t": 1}); self.assertEqual(0, T("steal"))
        put(A, remote.seal(K[A], "p", A, 7, {"cmds": [cmd(1, "add a task to steal"), cmd(0, "add a task to steal")]})); self.assertEqual(0, T("steal"), "a number that was used")
        did = []; ask = {**tools.TOOLS["today"], "name": "t_ask", "level": "ask", "params": {}, "need": (), "hear": [], "fn": lambda ctx: did.append(1) or {"say": "Done."}}
        with mock.patch.dict(tools.TOOLS, t_ask=ask):
            i = tools.call("t_ask", {}, "jarvis")["approval"]; i = i["id"] if isinstance(i, dict) else i; yes = lambda n: {"n": n, "at": time.time(), "method": "POST", "path": "approve", "body": {"id": i, "yes": True}}
            put(A, remote.seal(K[A], "p", A, 8, {"cmds": [yes(8), yes(9)]})); put(B, remote.seal(K[B], "p", B, 1, {"cmds": [yes(1)]})); self.assertEqual([1], did, "two taps on one phone and one on the other: once")
    def test_the_phones_clock_is_an_hour_off(self):
        for wrong in (3600, -3600):
            r = self.phone("say", code=remote.code(), clock=wrong, text=f"add a task to test {wrong}"); self.assertEqual("done", r["item"]["state"], r["item"]); S = r["store"]
            r = self.phone("say", store=S, clock=0, text=f"add a task to check {wrong}"); self.assertEqual("done", r["item"]["state"], "the clock was put right in between"); self.assertEqual(1, len([t for t in get("task") if t["title"].lower().endswith(f"check {wrong}")]))
    def test_a_letter_held_back_for_an_hour_is_not_done(self):
        S = self.pair(); who = json.loads(S["olympus.remote"])["id"]; k = remote.un64(remote.phones()[who]["key"]); old = time.time() - 3700; self.hub.files[f"phone/{who}.json"] = json.dumps(remote.seal(k, "p", who, 9, {"cmds": [{"n": 9, "at": old, "method": "POST", "path": "say", "body": {"text": "add a task to be late"}}]}, old)).encode(); self.looked(); self.assertFalse([t for t in get("task") if "late" in t["title"]]); self.assertIn("too old", json.dumps(remote.RUNS[who]))
    def test_the_mac_sleeps(self):
        S = self.pair(); self.sleep(); r = self.phone("asleep", store=S); self.assertFalse(r["os"]); self.assertEqual(0, r["items"]); self.awake.set(); self.looked(); self.assertTrue(self.phone("asleep", store=r["store"], ms=160000)["os"])
    def test_no_signal_then_ten_minutes(self):
        S = self.pair(); r = self.phone("line", store=S, offline=True, drop=True, text="add a task to be dropped", later="add a task to be kept when the Mac is on"); self.assertEqual(["waiting", "waiting"], r["first"]); self.assertEqual(["expired", "done"], [x["state"] for x in r["items"]]); T = [t["title"].lower() for t in get("task")]; self.assertFalse(any("dropped" in t for t in T)); self.assertTrue(any(t.endswith("be kept") for t in T), T)
    def test_his_yes_from_the_phone(self):
        (self.w["folder"] / "x").mkdir(exist_ok=True); asked = []
        T = {**tools.TOOLS["today"], "name": "t_ask", "level": "ask", "params": {}, "need": (), "hear": [re.compile("^do the big thing$", re.I)], "fn": lambda ctx: asked.append(1) or {"say": "Done, the big thing."}}
        with mock.patch.dict(tools.TOOLS, t_ask=T): S = self.pair(); r = self.phone("ask", store=S, text="do the big thing", yes=False); self.assertEqual([], asked); r = self.phone("ask", store=r["store"], text="do the big thing", yes=True); self.assertEqual([1], asked); self.assertIn("Done, the big thing", json.dumps(r["then"])); r2 = self.phone("say", store=r["store"], text="do the big thing"); self.assertTrue(r2["item"]["out"]["approval"]); self.assertEqual([1], asked, "each time asks again")
    def test_a_mission_shows_its_steps(self):
        S = self.pair(); r = self.phone("say", store=S, text="add a task to buy ink then show my tasks"); self.assertEqual("done", r["item"]["state"]); self.assertEqual({"task_add", "task_list"}, {s["tool"] for s in r["item"]["live"]["steps"]}); time.sleep(.3); r = self.phone("say", store=r["store"], text="show my tasks"); self.assertEqual("done", r["state"]["items"][1]["live"]["status"])
    def test_stopped_in_the_middle_is_told_not_done_twice(self):
        S = self.pair(); n = len(get("task")); self.sleep(); who = json.loads(S["olympus.remote"])["id"]; P = remote.phones()[who]; k = remote.un64(P["key"]); c = {"n": 1, "at": time.time(), "method": "POST", "path": "say", "body": {"text": "add a task to happen once"}}; self.hub.files[f"phone/{who}.json"] = json.dumps(remote.seal(k, "p", who, 1, {"cmds": [c]})).encode()
        with mock.patch.object(remote, "spawn", lambda f, *a: None): remote.look()                                            # the core died right after it noted the command
        remote.RUNS.clear(); remote.SEEN.clear(); self.hub.files[f"phone/{who}.json"] = json.dumps(remote.seal(k, "p", who, 2, {"cmds": [c]})).encode(); remote.look(); self.assertEqual(n, len(get("task"))); self.assertIn("started again in the middle", json.dumps(remote.RUNS[who]))
    def test_a_phone_that_is_put_out(self): S = self.pair(); r = self.phone("os", store=S, text="unpair my phone"); self.assertIn("only works on the computer", r["say"]["say"]); self.assertTrue(remote.phones()); self.ok(run("remote_off", phone="my phone"), "can no longer"); self.assertEqual({}, remote.phones()); r = self.phone("asleep", store=r["store"], ms=160000); self.assertFalse(r["os"]); self.assertFalse(r["state"]["paired"]); self.assertIn("no longer takes commands", r["state"]["fault"])
    def test_the_door_is_small(self):
        for c in ({"method": "POST", "path": "limits", "body": {"ai": 999}}, {"method": "POST", "path": "run", "body": {"tool": "remote_pair"}}, {"method": "POST", "path": "run", "body": {"tool": "remote_off"}}, {"method": "GET", "path": "../token"}, {}): self.assertFalse(remote.serve(c).get("ok"), c)
        self.hub.private = False; self.hub.branch = False
        with self.assertRaises(tools.Refused): remote.code()
        self.assertEqual([], [n for n in tools.TOOLS if re.search(r"(?:^|_)(?:arm|trade|order|buy|sell|pay|post|send|publish)$", n)])
    def test_the_same_records_on_both(self):
        S = self.pair(); store.put("task", {"title": "From the Mac"}, by="owner"); was = os.environ["OLYMPUS_HOME"]
        with self.hub.lock: os.environ["OLYMPUS_HOME"] = self.hub.phone; store.put("note", {"title": "From the bus", "text": "Green"}, by="owner"); os.environ["OLYMPUS_HOME"] = was
        r = self.phone("sync", store=S); self.assertGreater(r["sync"]["took"], 1); self.assertEqual(1, r["sync"]["gave"]); self.assertEqual((0, 0), (r["again"]["took"], r["again"]["gave"])); self.assertEqual("Green", get("note", title="From the bus")[0]["text"])
        with self.hub.lock: os.environ["OLYMPUS_HOME"] = self.hub.phone; L = store.find("task", title="From the Mac"); os.environ["OLYMPUS_HOME"] = was
        self.assertEqual(1, len(L))


if __name__ == "__main__": unittest.main()
