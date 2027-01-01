"""python3 -m unittest tests.test_p0101_machands_door   (the door for one website on the Mac itself, core/mac/door.py: real sockets, real HTTP, a PRETEND Mac. Its page's side: test_p0101_machands_door.mjs)"""
import concurrent.futures, hashlib, hmac, http.client, json, os, pathlib, re, secrets, shutil, socket, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock
os.environ.setdefault("OLYMPUS_HOME", tempfile.mkdtemp())
from core import brain, missions, remote, server, store, tools, tools_macdoor
from core.mac import door, hands
from tests.pretend_mac import Pretend
tools.load(); SITE = "https://dcondax1-wq.github.io"; ROOT = pathlib.Path(__file__).resolve().parent.parent


class Browser:
    """the page's side by hand, so that it can also do everything wrong"""
    def __init__(self, t, name="Chrome"): self.t, self.id, self.key, self.n, self.name = t, secrets.token_hex(8), b"", 0, name
    def pair(self, code):
        first = remote.stretch(code, door.SALT); r = secrets.token_bytes(32); s, d, _ = self.t.post("/pair", remote.seal(first, "b", self.id, 0, {"do": "pair", "r": remote.b64(r), "name": self.name}, time.time()))
        if s != 200: return s, d
        h = remote.unseal(first, "d", self.id, d["hello"]); self.key = hmac.new(first, b"olympus door" + r + remote.un64(h["r"]), hashlib.sha256).digest(); return s, h
    def letter(self, method="GET", path="stamp", body=None, n=None, t=None, way="b"): self.n = n or self.n + 1; return remote.seal(self.key, way, self.id, self.n, {"method": method, "path": path, **({"body": body} if body else {})}, t or time.time())
    def ask(self, method="GET", path="stamp", body=None, **k):
        s, d, _ = self.t.post("/box", self.letter(method, path, body, **k)); return remote.unseal(self.key, "d", self.id, d["box"]) if s == 200 else (s, d)
    def say(self, text): return self.ask("POST", "say", {"text": text})


class Base(unittest.TestCase):
    def setUp(self):
        self.h = pathlib.Path(tempfile.mkdtemp()).resolve(); self.addCleanup(shutil.rmtree, self.h, True); self.answers = []
        for p in (mock.patch.dict(os.environ, {"HOME": str(self.h), "USERPROFILE": str(self.h), "OLYMPUS_HOME": str(self.h / ".olympus"), "OLYMPUS_DOOR": "0"}), mock.patch.object(hands, "H", Pretend()), mock.patch.object(brain, "claude_ready", lambda *a, **k: "No brain in this test."), mock.patch.object(brain, "ask", side_effect=tools.Refused("No brain in this test."))): p.start(); self.addCleanup(p.stop)
        self.forget(); self.addCleanup(self.forget)
    def forget(self): door.close(); door.PEND.clear(); door.TIMES.clear(); door.KNOCK[0] = 0.0
    def code(self): r = tools.call("mac_browser_pair"); self.assertTrue(r["ok"], r); return r["code"]
    def paired(self, name="Chrome"): b = Browser(self, name); s, h = b.pair(self.code()); self.assertEqual((200, "Mac"), (s, h["name"])); return b
    def talk(self, method, path, body=None, origin=SITE, host=None, kind="application/json", **more):
        """-> (status, body bytes, headers)"""
        c = http.client.HTTPConnection("127.0.0.1", door.DOOR["port"], timeout=20); H = {k: v for k, v in {"Host": host or f"127.0.0.1:{door.DOOR['port']}", "Origin": origin, "Content-Type": kind, **more}.items() if v is not None}
        try: c.request(method, path, body, H); r = c.getresponse(); b = r.read(); self.answers.append(b + str(r.getheaders()).encode()); return r.status, b, dict(r.getheaders())
        finally: c.close()
    def post(self, path, d, **k): s, b, H = self.talk("POST", path, d if isinstance(d, (bytes, str)) else json.dumps(d), **k); return s, json.loads(b), H
    def raw(self, data, wait=5):
        with socket.create_connection(("127.0.0.1", door.DOOR["port"]), wait) as s:
            s.sendall(data); out = b""
            try:
                while b := s.recv(65536): out += b
            except ConnectionResetError: pass
            return out
    def no(self, r, status=403): self.assertEqual((status, {"ok": False, "say": door.NO}), tuple(r[:2])); return r
    def tasks(self, w): return len([t for t in store.find("task", limit=500) if w in t["title"].lower()])
    def lines(self): return "\n".join(l["what"] for l in store.logs(limit=500))
    def shut(self):
        self.assertEqual({}, door.DOOR)


class Open(Base):
    def test_shut_while_nobody_may_come(self):
        self.assertFalse(door.open_()); self.assertFalse(door.tend()); self.shut(); self.code(); p = door.DOOR["port"]; self.assertEqual("127.0.0.1", door.DOOR["server"].server_address[0]); socket.create_connection(("127.0.0.1", p), 2).close()
        door.PEND["until"] = time.time() - 1; self.assertFalse(door.tend()); self.shut(); self.assertEqual({}, door.PEND)
        with self.assertRaises(OSError): socket.create_connection(("127.0.0.1", p), 2)
    def test_not_on_the_network(self):
        self.code(); s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try: s.connect(("192.0.2.1", 9)); own = s.getsockname()[0]          # nothing is sent: it only names the address this computer has in its network
        except OSError: own = ""
        finally: s.close()
        if not own or own.startswith("127."): self.skipTest("this computer has no other address")
        with self.assertRaises(OSError): socket.create_connection((own, door.DOOR["port"]), 2)
    def test_it_opens_again_after_a_restart(self): b = self.paired(); self.forget(); self.assertTrue(door.tend()); self.assertIn("at", b.ask()); self.assertTrue(door.tend()); self.assertTrue(door.open_())
    def test_the_place_is_taken(self):
        with socket.socket() as s, mock.patch.object(tools_macdoor.door, "Server", side_effect=OSError("in use")): r = tools.call("mac_browser_pair")
        self.assertEqual("not_ready", r["kind"]); self.assertNotIn("code", r); self.assertEqual({}, door.PEND); self.shut()
    def test_the_keeper_goes_on_after_a_fault(self):
        b = self.paired(); self.forget(); stop = threading.Event(); real, n = door.Server, []
        def once(*a): n.append(1); return real(*a) if len(n) > 3 else (_ for _ in ()).throw(OSError("busy"))
        with mock.patch.object(door, "Server", once):
            t = threading.Thread(target=tools_macdoor.tend, args=(stop, .02)); t.start(); end = time.time() + 5
            while not door.DOOR and time.time() < end: time.sleep(.02)
            self.assertIn("at", b.ask()); stop.set(); t.join(5)
        self.shut(); self.assertEqual(1, self.lines().count("does not open")); self.assertFalse(t.is_alive())
    def test_nothing_starts_at_import_or_off_the_mac(self):
        r = subprocess.run([sys.executable, "-c", "import threading; from core import tools_macdoor as T; from core.mac import door; T.start(threading.Event()); print(threading.active_count(), door.DOOR)"], cwd=ROOT, capture_output=True, text=True, timeout=60, env={**os.environ, "OLYMPUS_DOOR": "0"}); self.assertEqual("1 {}", r.stdout.strip() if sys.platform != "darwin" else "1 {}", r.stderr)
    def test_one_address_in_both_files(self):
        js = (ROOT / "tools/web_public/jarvis/mac/door.js").read_text("utf-8"); self.assertEqual(server.SITE, door.SITE); self.assertIn(f"SITE = '{door.SITE}'", js); self.assertIn(f"olympus remote|{door.SALT}'", js); self.assertIn("http://127.0.0.1:4871", js)


class Strangers(Base):
    """what is refused before a letter is even looked at"""
    def setUp(self): super().setUp(); self.b = self.paired(); self.p = door.DOOR["port"]
    def fine(self): self.assertIn("at", self.b.ask(), "the real one still works")
    def test_other_origins(self):
        for o in ("http://dcondax1-wq.github.io", "https://evil.dcondax1-wq.github.io", "https://dcondax1-wq.github.io.evil.example", "https://evildcondax1-wq.github.io", "https://dcondax1-wq.github.io:443", "https://dcondax1-wq.github.io/", "https://DCONDAX1-WQ.github.io", "https://github.io", "null", "", "*", f"http://127.0.0.1:{self.p}", "http://127.0.0.1:4870", f"{SITE}, {SITE}", f"{SITE} ", None):
            for m, path in (("POST", "/box"), ("POST", "/pair"), ("OPTIONS", "/box")):
                if o == f"{SITE} ": continue                                # http strips it; the same origin then
                s, b, H = self.talk(m, path, json.dumps(self.b.letter(n=10 ** 6)), origin=o); self.assertEqual(403, s, (m, o)); self.assertNotIn("Access-Control-Allow-Origin", H); self.assertEqual(door.NO, json.loads(b)["say"]); self.assertEqual("Origin", H["Vary"])
        self.b.n = 1; self.fine()
    def test_another_host_name(self):
        for h in ("evil.example", f"evil.example:{self.p}", "127.0.0.1", "localhost", f"127.0.0.1:{self.p + 1}", "127.0.0.1:4870", f"[::1]:{self.p}", f"0.0.0.0:{self.p}", f"127.0.0.1.evil.example:{self.p}", f"localhost:{self.p}.evil.example", f"x@127.0.0.1:{self.p}"):
            for m in ("POST", "OPTIONS"): self.assertEqual(403, self.talk(m, "/box", json.dumps(self.b.letter(n=10 ** 6)), host=h)[0], h)
        self.b.n = 1; self.assertEqual(200, self.post("/box", self.b.letter(), host=f"localhost:{self.p}")[0])
    def test_names_twice_or_missing(self):
        L = json.dumps(self.b.letter()); H = f"Host: 127.0.0.1:{self.p}\r\n"; O = f"Origin: {SITE}\r\n"; rest = f"Content-Type: application/json\r\nContent-Length: {len(L)}\r\n\r\n{L}"
        for head in (H + O + "Origin: https://evil.example\r\n", H + O + O, H + "Host: evil.example\r\n" + O, O, H, ""): self.assertIn(b" 403 ", self.raw(f"POST /box HTTP/1.1\r\n{head}{rest}".encode()).split(b"\r\n")[0], head)
        self.assertIn(b" 200 ", self.raw(f"POST /box HTTP/1.1\r\n{H}{O}{rest}".encode()).split(b"\r\n")[0])
    def test_only_post(self):
        for m in ("GET", "HEAD", "PUT", "DELETE", "PATCH", "TRACE", "CONNECT"): self.assertEqual(405, self.talk(m, "/box")[0], m)
        s, b, _ = self.talk("BREW", "/<script>"); self.assertEqual(501, s); self.assertNotIn(b"script", b); self.assertNotIn(b"BREW", b)
        for p in ("/", "/box/", "/box?x=1", "/api/run", "/Box", f"http://127.0.0.1:{self.p}/box", "/../box"): self.assertEqual(404, self.post(p, self.b.letter(n=10 ** 6))[0], p)
        for junk in (b"GET /box\r\n\r\n", b"\x00\x01\r\n\r\n", b"POST /box HTTP/9.9\r\n\r\n", b"A" * 70000 + b"\r\n\r\n", b"POST /box HTTP/1.1\r\n" + b"X: y\r\n" * 300 + b"\r\n"): self.assertNotIn(b" 200 ", self.raw(junk))
        self.b.n = 1; self.fine()
    def test_preflight(self):
        s, b, H = self.talk("OPTIONS", "/box", kind=None, **{"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type", "Access-Control-Request-Private-Network": "true"}); self.assertEqual((204, b""), (s, b)); self.assertEqual((SITE, "POST", "content-type", "true", "Origin"), tuple(H[k] for k in ("Access-Control-Allow-Origin", "Access-Control-Allow-Methods", "Access-Control-Allow-Headers", "Access-Control-Allow-Private-Network", "Vary"))); self.assertNotIn("Access-Control-Allow-Credentials", H)
        self.assertNotIn("Access-Control-Allow-Private-Network", self.talk("OPTIONS", "/pair", kind=None)[2])
    def test_kind_and_size(self):
        L = json.dumps(self.b.letter(n=10 ** 6))
        for k in ("application/x-www-form-urlencoded", "text/plain", "multipart/form-data; boundary=x", "application/json5", "text/plain; application/json", None): self.assertEqual(415, self.post("/box", L, kind=k)[0], k)
        H = f"POST /box HTTP/1.1\r\nHost: 127.0.0.1:{self.p}\r\nOrigin: {SITE}\r\nContent-Type: application/json\r\n"
        for more, code in ((f"Transfer-Encoding: chunked\r\n\r\n{len(L):x}\r\n{L}\r\n0\r\n\r\n", b"411"), (f"Transfer-Encoding: chunked\r\nContent-Length: {len(L)}\r\n\r\n{L}", b"411"), (f"\r\n{L}", b"411"), ("Content-Length: -5\r\n\r\n", b"411"), ("Content-Length: 1e3\r\n\r\n", b"411"), ("Content-Length: 5\r\nContent-Length: 900\r\n\r\n", b"411"), ("Content-Length: 200001\r\n\r\n", b"413"), ("Content-Length: 99999999\r\n\r\n", b"413"), ("Content-Length: 99999999999\r\n\r\n", b"411")): self.assertIn(b" " + code + b" ", self.raw((H + more).encode()).split(b"\r\n")[0], more[:60])
        for junk in ("", "{}", "[]", "null", "7", '"x"', "{" * 90000, "[" * 190000, b"\xff\xfe" * 50, "x" * 200000, json.dumps({"who": [1], "n": 1, "t": 1}), json.dumps({"who": {"a": 1}})): door.TIMES.clear(); self.no(self.post("/box", junk))
        self.b.n = 1; self.fine()
    def test_a_slow_one_holds_nobody_up(self):
        with mock.patch.object(door, "WAIT", 1):
            t0 = time.time(); S = [socket.create_connection(("127.0.0.1", self.p), 5) for _ in range(5)]; S[0].sendall(b"POST /box HT"); S[1].sendall(f"POST /box HTTP/1.1\r\nHost: 127.0.0.1:{self.p}\r\nOrigin: {SITE}\r\nContent-Type: application/json\r\nContent-Length: 500\r\n\r\n{{".encode()); self.fine(); self.assertLess(time.time() - t0, 1)
            for _ in range(8):                                              # a byte now and then does not win it more time
                time.sleep(.2)
                for s in S[:2]:
                    try: s.sendall(b" ")
                    except OSError: pass
            for s in S:
                s.settimeout(1)
                try: self.assertEqual(b"", s.recv(100))
                except ConnectionResetError: pass
                s.close()
            self.assertLess(time.time() - t0, 5)
        self.fine()
    def test_too_many_talks_and_letters(self):
        S = [socket.create_connection(("127.0.0.1", self.p), 5) for _ in range(door.SEATS + 6)]; time.sleep(.3); S[-1].settimeout(3)
        try: self.assertEqual(b"", S[-1].recv(10), "no seat is left: the line is cut, nothing waits")
        except ConnectionResetError: pass
        [s.close() for s in S]; time.sleep(.3); self.fine()
        R = [self.post("/box", {})[0] for _ in range(door.RATE[0] + 5)]; self.assertIn(429, R); self.assertEqual(429, self.b.ask()[0]); door.TIMES.clear(); self.b.n += 1; self.fine()


class Pairing(Base):
    def test_a_code_lets_one_browser_in(self):
        c = self.code(); self.assertRegex(c, r"^[A-HJ-NP-Z2-9]{4}(-[A-HJ-NP-Z2-9]{4}){2}$"); a, b = Browser(self), Browser(self); self.assertEqual(200, a.pair(c)[0]); self.assertEqual({}, door.PEND); self.no(b.pair(c)); self.assertEqual([a.id], list(door.browsers())); self.assertIn("at", a.ask())
        self.assertEqual(32, len(a.key)); self.assertNotEqual(remote.stretch(c, door.SALT), a.key); f = self.h / ".olympus/door.json"; self.assertEqual(0o600, f.stat().st_mode & 0o777)
    def test_five_wrong_ones_end_it(self):
        c = self.code(); b = Browser(self)
        for i in range(4): self.no(b.pair("AAAA-BBBB-CCCC"))
        self.assertTrue(door.PEND); self.no(b.pair("AAAA-BBBB-CCCC")); self.assertEqual({}, door.PEND); self.assertFalse(door.tend()); self.shut(); self.assertIn("Five wrong codes", self.lines()); c = self.code(); self.assertEqual(200, b.pair(c)[0])
    def test_wrong_ones_while_a_browser_is_in(self):
        a = self.paired(); c = self.code()
        for _ in range(5): self.no(Browser(self).pair("AAAA-BBBB-CCCC"))
        self.no(Browser(self).pair(c)); self.assertIn("at", a.ask())
    def test_too_late_and_odd_letters(self):
        c = self.code(); k = remote.stretch(c, door.SALT); L = lambda n=0, t=None, way="b", key=k, who="a" * 16, **d: remote.seal(key, way, who, n, {"do": "pair", "r": remote.b64(b"r" * 32), **d}, t or time.time())
        for bad in (L(t=time.time() - 120), L(t=time.time() + 60), L(way="p"), L(way="d"), L(n=1), L(do="steal"), L(r="AAAA"), L(r=5), L(who="../../etc"), L(who="A" * 16), {**L(), "who": "b" * 16}, {**L(), "v": 2}): self.no(self.post("/pair", bad)); door.PEND["wrong"] = 0
        self.assertEqual({}, door.browsers()); good = L(); self.assertEqual(200, self.post("/pair", good)[0]); self.no(self.post("/pair", good)); self.assertEqual(1, len(door.browsers()))
        b = Browser(self); c = self.code(); door.PEND["until"] = time.time() - 1; self.no(b.pair(c)); self.assertEqual(1, len(door.browsers()))
        self.code(); k2 = door.PEND["key"]; self.no(self.post("/pair", L(key=k2))); self.assertEqual(1, len(door.browsers()), "a name that is in already is not taken over")
    def test_two_at_once_with_one_code(self):
        c = self.code(); B = [Browser(self) for _ in range(6)]
        with concurrent.futures.ThreadPoolExecutor(6) as X: R = list(X.map(lambda b: b.pair(c)[0], B))
        self.assertEqual([200, 403, 403, 403, 403, 403], sorted(R)); self.assertEqual(1, len(door.browsers()))
    def test_the_code_and_the_key_are_told_nowhere(self):
        r = server.post("say", {"agent": "jarvis", "text": "pair this browser"}); c = r["code"]; self.assertNotIn(c, r["say"]); a = Browser(self, name="Chro\n<b>me"); Browser(self).pair("AAAA-BBBB-CCCC"); a.pair(c); a.say("add a task to paint"); self.post("/box", {**a.letter(), "s": "x"}); a.ask("GET", "log?limit=500"); a.ask("GET", "chat"); a.ask("GET", "status")
        files = b"".join(p.read_bytes() for p in self.h.rglob("*") if p.is_file() and p.name != "door.json"); told = json.dumps([store.logs(limit=500), a.ask("GET", "log?limit=500"), a.ask("GET", "chat")], default=str).encode() + b"".join(self.answers)
        for s in (c, c.replace("-", ""), remote.b64(a.key), a.key.hex()): self.assertNotIn(s.encode(), files); self.assertNotIn(s.encode(), told)
        self.assertNotIn(a.key, files); self.assertEqual("Chrobme", door.browsers()[a.id]["name"])
    def test_only_he_on_the_mac_lets_somebody_in(self):
        a = self.paired(); door.PEND.clear()
        for body in ({"tool": "mac_browser_pair"}, {"tool": "remote_pair"}): r = a.ask("POST", "run", body); self.assertFalse(r["ok"]); self.assertNotIn("code", r)
        for t in ("pair this browser", "add a task to paint then pair this browser", "pair my phone"): r = a.say(t); self.assertNotIn("code", r); [missions.work() for _ in range(6)]; self.assertEqual({}, door.PEND, t); self.assertEqual({}, remote.PEND, t)
        self.assertEqual("denied", tools.call("mac_browser_pair", mission="mission_x")["kind"]); self.assertEqual(1, len(door.browsers()))
    def test_away_from_the_mac(self):
        with mock.patch.object(hands.H, "on", False):
            for n in ("mac_browser_pair", "mac_browser_list", "mac_browser_off"): self.assertEqual("not_ready", tools.call(n)["kind"])
        self.shut()


class Letters(Base):
    def setUp(self): super().setUp(); self.b = self.paired()
    def test_it_does_what_the_phone_may(self):
        b = self.b; r = b.say("add a task to water the plants"); self.assertTrue(r["ok"], r); self.assertEqual(1, self.tasks("water the plants")); self.assertTrue(any("water the plants" in t["title"].lower() for t in b.ask("GET", "find?kind=task")["items"]))
        for m, p, body in (("POST", "limits", {"ai": 999}), ("GET", "../token", None), ("POST", "fresh", {}), ("GET", "picture?id=x", None), ("PUT", "say", {"text": "add a task to steal"}), ("POST", "page", None)): self.assertIs(False, b.ask(m, p, body).get("ok"), p)
        self.assertFalse(getattr(remote.FAR, "on", False)); self.assertEqual(0, self.tasks("steal")); self.assertTrue(door.browsers()[b.id]["seen"])
    def test_his_yes(self):
        did = []; ask = {**tools.TOOLS["today"], "name": "t_ask", "level": "ask", "params": {}, "need": (), "hear": [], "fn": lambda ctx: did.append(1) or {"say": "Done."}}
        with mock.patch.dict(tools.TOOLS, t_ask=ask): r = self.b.ask("POST", "run", {"tool": "t_ask"}); self.assertEqual("waiting", r["kind"]); self.assertEqual([], did); L = self.b.letter("POST", "approve", {"id": r["approval"], "yes": True}); self.assertEqual(200, self.post("/box", L)[0]); self.no(self.post("/box", L)); self.assertEqual([1], did)
    def test_the_same_letter_again(self):
        L = self.b.letter("POST", "say", {"text": "add a task to paint"}); self.assertEqual(200, self.post("/box", L)[0]); self.no(self.post("/box", L)); self.forget(); self.assertTrue(door.tend()); self.no(self.post("/box", L)); self.assertEqual(1, self.tasks("paint"), "not after a restart either")
        self.b.ask(n=50); self.no(self.post("/box", self.b.letter("POST", "say", {"text": "add a task to steal"}, n=49))); self.no(self.post("/box", self.b.letter(n=50))); self.assertEqual(0, self.tasks("steal"))
    def test_old_turned_round_or_changed(self):
        b = self.b; C = ("POST", "say", {"text": "add a task to steal"}); other = self.paired("Firefox"); now = time.time()
        bad = [b.letter(*C, n=9, t=now - 91), b.letter(*C, n=9, t=now + 30), b.letter(*C, n=9, way="d"), b.letter(*C, n=9, way="p"), b.letter(*C, n=9, way="m"), {**b.letter(*C, n=9), "n": 10}, {**b.letter(*C, n=9), "t": int(now) + 1}, {**b.letter(*C, n=9), "who": other.id}, {**b.letter(*C, n=9), "who": "f" * 16}, {**b.letter(*C, n=9), "who": None}, {**b.letter(*C, n=9), "n": "9"}, {**b.letter(*C, n=9), "n": True}, {**b.letter(*C, n=9), "n": -9}, {**b.letter(*C, n=9), "v": 1.5}, {**b.letter(*C, n=9), "s": ""}, {**b.letter(*C, n=9), "s": "A" * 43 + "="}, {**b.letter(*C, n=9), "nonce": ""}]
        L = b.letter(*C, n=9); raw = remote.un64(L["nonce"]) + remote.un64(L["c"]); bad += [{**L, "nonce": remote.b64(raw[:8]), "c": remote.b64(raw[8:])}, {**L, "c": L["c"][:-8] + "AAAAAAA="}, {k: v for k, v in L.items() if k != "s"}]
        said = {json.dumps(self.no(self.post("/box", x))[1]) for x in bad}; self.assertEqual(1, len(said), "one answer for everything that is wrong"); self.assertEqual(0, self.tasks("steal")); self.assertEqual(0, door.browsers()[b.id]["n"]); self.assertEqual(1, self.lines().count("not paired asked at the door")); self.assertEqual(200, self.post("/box", L)[0])
    def test_an_answer_is_no_question(self):
        s, d, _ = self.post("/box", self.b.letter(n=5)); self.no(self.post("/box", d["box"])); self.no(self.post("/box", {**d["box"], "n": 6})); self.assertIsNone(remote.unseal(self.b.key, "b", self.b.id, d["box"])); self.assertEqual(5, d["box"]["n"], "the answer carries the number of its question")
    def test_the_same_number_at_the_same_moment(self):
        for i in range(1, 6):
            L = [self.b.letter("POST", "say", {"text": f"add a task to paint {i}"}, n=i) for _ in range(8)]
            with concurrent.futures.ThreadPoolExecutor(8) as X: R = [r[0] for r in X.map(lambda x: self.post("/box", x), L)]
            self.assertEqual([200] + [403] * 7, sorted(R)); door.TIMES.clear()
        self.assertEqual(5, self.tasks("paint"))
    def test_two_browsers_do_not_mix(self):
        a, b = self.b, self.paired("Firefox"); self.assertNotEqual(a.key, b.key); self.assertIn("at", a.ask(n=100)); self.assertIn("at", b.ask(n=1)); s, d, _ = self.post("/box", a.letter()); self.assertIsNone(remote.unseal(b.key, "d", a.id, d["box"]))
        b.key = a.key; self.no(b.ask(n=200)); b.id = a.id; self.assertIn("at", b.ask(n=200))
    def test_a_full_disk_stops_it_before_it_runs(self):
        with mock.patch.object(door.os, "replace", side_effect=OSError("disk is full")): s, d = self.b.say("add a task to steal")
        self.assertEqual((500, "That did not work on your Mac."), (s, d["say"])); self.assertEqual(0, self.tasks("steal")); self.assertIn("at", self.b.ask())
    def test_a_fault_or_a_long_answer(self):
        with mock.patch.dict(server.GET, stamp=lambda q: 1 / 0): self.assertIs(False, self.b.ask()["ok"])
        with mock.patch.dict(server.GET, stamp=lambda q: {"ok": True, "t": "ä" * door.LONG}): self.assertIn("too long", self.b.ask()["say"])
        with mock.patch.dict(server.GET, stamp=lambda q: {"ok": True, "code": "AB", "t": "ä" * 300_000}): r = self.b.ask(); self.assertEqual(300_000, len(r["t"])); self.assertNotIn("code", r)
    def test_a_long_job_holds_nobody_up(self):
        go = threading.Event()
        with mock.patch.dict(server.GET, today=lambda q: go.wait(10) and {"ok": True}), concurrent.futures.ThreadPoolExecutor(1) as X: f = X.submit(self.b.ask, "GET", "today"); time.sleep(.3); self.assertIn("at", self.b.ask(n=7)); go.set(); self.assertEqual({"ok": True}, f.result())
    def test_a_broken_list_lets_nobody_in(self):
        for junk in ("", "[]", "{", '{"x": 1}', json.dumps({self.b.id: {"n": 0}}), json.dumps({self.b.id: {"key": "AAAA", "n": "0"}})): (self.h / ".olympus/door.json").write_text(junk); self.assertEqual({}, door.browsers())
        self.no(self.b.ask()); self.assertFalse(door.tend()); self.shut()


class Words(Base):
    def test_sentences(self):
        for t, n in (("Pair this browser.", "mac_browser_pair"), ("pair the site", "mac_browser_pair"), ("Jarvis, pair the site with my Mac", "mac_browser_pair"), ("let the website control this mac", "mac_browser_pair"), ("which browsers are paired?", "mac_browser_list"), ("unpair the browser", "mac_browser_off"), ("unpair the browsers", "mac_browser_off"), ("close the door to my mac", "mac_browser_off")): self.assertEqual(n, (tools.match(t) or [""])[0], t)
        for t in ("close the door", "pair my phone", "unpair my phone", "open the browser", "add a task to pair this browser", "close the door to my mac store", "what is a paired browser", "let the website control this machine learning demo"): self.assertIsNone(tools_macdoor.early_door(t), t)
    def test_list_and_off(self):
        say = lambda t: server.post("say", {"agent": "jarvis", "text": t}); self.assertEqual("This Mac has no browser paired yet.", say("which browsers are paired")["say"]); self.assertIn("closed already", say("close the door to my mac")["say"])
        a, b = self.paired(), self.paired("Firefox"); a.ask(); r = say("which browsers are paired"); self.assertIn("2 browsers", r["say"]); self.assertIn("Firefox, not used yet", r["say"]); self.assertNotIn("key", json.dumps(r)); self.assertNotRegex(r["say"], "[\u2013\u2014!]")
        self.assertEqual("bad_input", tools.call("mac_browser_off", {"browser": "Opera"})["kind"]); r = tools.call("mac_browser_off", {"browser": "firefox"}); self.assertIn("1 other still may", r["say"]); self.no(b.ask()); self.assertIn("at", a.ask()); self.code(); r = say("unpair the browsers"); self.assertIn("The door is closed", r["say"]); self.assertEqual(({}, {}), (door.browsers(), door.PEND)); self.shut()
    def test_a_browser_takes_itself_out(self):
        a = self.paired(); r = a.ask("POST", "run", {"tool": "mac_browser_off", "args": {"browser": a.id}}); self.assertTrue(r["ok"], "it still hears the answer"); self.shut(); self.assertEqual({}, door.browsers())


if __name__ == "__main__": unittest.main()
