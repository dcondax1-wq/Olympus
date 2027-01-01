"""A small door on this Mac for one website: http://127.0.0.1:4871, answering only https://dcondax1-wq.github.io in a browser he let in once. Without it that page reaches this Mac only
through the mailbox on GitHub (core/remote.py). The page's side: tools/web_public/jarvis/mac/door.js. His words for it: core/tools_macdoor.py.

Shut by default: it listens only while a browser is paired or a code is open. Before one byte of a letter is read: the Host is this computer by number or name (a foreign name that was
pointed here is refused), the Origin is that one site letter for letter, the kind is JSON, the size is small, the whole question has to arrive in seconds.
  POST /pair   the letter of a browser that has the code from this screen        POST /box   one sealed command {method, path, body}, run by remote.serve like one from his phone
Every letter is sealed and signed the way the phone's are (remote.seal), with names of its own for the two directions: "b" from the browser, "d" from the door. Its number only goes up
and is written down before anything runs, so the same letter never counts twice, also after a restart. Whatever is wrong with a letter, the answer is the same.

Browsers, as of January 2027. Chrome (142 and up, Edge too) asks him once whether the site may reach programs on this device, and the page then sends targetAddressSpace "loopback":
https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access . The older question in the preflight (Access-Control-Request-Private-Network) is given up there
and was never enforced; it is still answered here, for a browser that asks it. Safari refuses any http address, this computer's own too, on an https page, so it never gets here:
https://bugs.webkit.org/show_bug.cgi?id=171934 (open). 127.0.0.1 and not "localhost": that name can also mean ::1, where nobody listens."""
import collections, hashlib, hmac, http.server, io, json, os, re, secrets, socketserver, threading, time
from .. import remote, store
from ..remote import b64, un64

SITE, SALT, MOST, AGE, AHEAD, WAIT, LONG = "https://dcondax1-wq.github.io", "mac door", 200_000, 90, 10, 8, 4_000_000           # LONG: an answer bigger than this stays here
RATE, SEATS, LOCK = (60, 10), 24, threading.RLock()                     # so many letters in so many seconds; so many talks at once
PEND, DOOR, TIMES, KNOCK, BLIND = {}, {}, collections.deque(maxlen=RATE[0]), [0.0], secrets.token_bytes(32)           # the open code; the listener; when letters came; when a stranger was last written down
NO = "This Mac does not know you."                                      # one sentence for a stranger, a wrong seal, an old number and a wrong code


# ------------------------------------------------------------------ who may come in: readable by him alone, never in core.db, the log or an answer
def _file(): return store.home() / "door.json"
def browsers():
    try: P = json.loads(_file().read_text("utf-8")); return {k: v for k, v in P.items() if isinstance(v, dict) and isinstance(v.get("key"), str) and type(v.get("n")) is int}
    except (OSError, ValueError, AttributeError): return {}
def keep(who, **d):
    """his list with this browser changed; without anything to keep, it is out"""
    with LOCK:
        P = browsers(); P[who] = {**P.get(who, {}), **d} if d else None; P = {k: v for k, v in P.items() if v}; t = _file().with_suffix(".new"); t.unlink(missing_ok=True); fd = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with open(fd, "w", encoding="utf-8") as f: json.dump(P, f); f.flush(); os.fsync(f.fileno())
        os.replace(t, _file())


# ------------------------------------------------------------------ letters
def read(key, b):
    """what a letter from a browser says, or None. Same Mac, same clock: one from the past or from tomorrow is none"""
    try: fine = type(b["n"]) is int and type(b["t"]) is int and 0 <= b["n"] < 2 ** 53 and isinstance(b["who"], str) and re.fullmatch(r"[0-9a-f]{16}", b["who"]) and len(un64(b["nonce"])) == 16
    except (KeyError, TypeError, ValueError): return None
    d = remote.unseal(key, "b", b["who"], b) if fine else None; return d if isinstance(d, dict) and -AHEAD <= time.time() - b["t"] <= AGE else None


def code():
    """a new code for ten minutes, for one browser. The door opens for it; OSError when something else has the place"""
    c = "".join(secrets.choice(remote.CODE) for _ in range(12)); k = remote.stretch(c, SALT)
    with LOCK: PEND.clear(); PEND.update(key=k, until=time.time() + remote.LIFE, wrong=0)
    try: open_()
    except OSError: PEND.clear(); raise
    return f"{c[:4]}-{c[4:8]}-{c[8:]}"


def pair(b):
    """a browser nobody knows: does it have the code from this screen? -> the sealed answer, or None"""
    with LOCK:
        if PEND.get("until", 0) < time.time(): PEND.clear(); return None
        first = PEND["key"]; d = read(first, b); r = b""
        if d and d.get("do") == "pair" and b["n"] == 0 and b["who"] not in browsers():
            try: r = un64(d["r"])
            except (KeyError, ValueError): pass
        good = len(r) == 32; PEND["wrong"] += not good; over = PEND["wrong"] >= 5
        if over: PEND.clear()
        if good:
            mine = secrets.token_bytes(32); name = re.sub(r"[^\w .'-]", "", str(d.get("name") or ""))[:30].strip() or "Browser"
            keep(b["who"], name=name, key=b64(hmac.new(first, b"olympus door" + r + mine, hashlib.sha256).digest()), n=0, made=time.time()); PEND.clear()
    if over: store.log("jarvis", "Five wrong codes from a browser, so the code no longer works. Ask for a new one.", level="warn")
    if not good: return None
    store.log("jarvis", f"{name} on this Mac is paired: the Olympus site may ask this Mac from there.", level="warn")
    return remote.seal(first, "d", b["who"], 0, {"r": b64(mine), "name": os.environ.get("OLYMPUS_DEVICE") or "Mac"}, time.time())


def take(b):
    """a letter for the box -> (key, who, n, command) with its number written down, or None"""
    who = b.get("who") if isinstance(b, dict) else None; p = browsers().get(who) if isinstance(who, str) else None; key = un64(p["key"]) if p else BLIND; c = read(key, b)
    if not p or c is None:
        if time.time() - KNOCK[0] > 600: KNOCK[0] = time.time(); store.log("jarvis", "A browser that is not paired asked at the door of this Mac. Nothing was done.", level="warn")
        return None
    with LOCK:
        now = browsers().get(who)                                       # he may have put it out, or another question with this number may have come, since the line above
        if not now or now["key"] != p["key"] or b["n"] <= now["n"]: return None
        keep(who, n=b["n"], seen=time.time())                           # before anything runs; a full disk stops it here
    return key, who, b["n"], c


# ------------------------------------------------------------------ the listener
class Patient(io.RawIOBase):
    """reads a question that has to be here as a whole by a certain second: one that drips in byte by byte holds nobody up"""
    def __init__(self, sock, end): self.sock, self.end = sock, end
    def readable(self): return True
    def readinto(self, b):
        if (left := self.end - time.monotonic()) <= 0: raise TimeoutError
        self.sock.settimeout(left); return self.sock.recv_into(b)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def setup(self): super().setup(); self.rfile.close(); self.rfile = io.BufferedReader(Patient(self.connection, time.monotonic() + WAIT))
    def log_message(self, *a): pass
    def handle_expect_100(self): return True                            # no "go on" before the question was looked at
    def one(self, k): L = getattr(getattr(self, "headers", None), "get_all", lambda k: None)(k) or []; return L[0] if len(L) == 1 else None          # named twice counts as not named
    def head(self, status, **more):
        """one question, one answer, then the line is cut: nothing left over is ever read as a new question"""
        self.close_connection = True; self.connection.settimeout(WAIT); self.send_response_only(status); mine = self.one("Origin") == SITE
        for k, v in {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Cross-Origin-Resource-Policy": "same-origin", "Vary": "Origin", "Connection": "close", **({"Access-Control-Allow-Origin": SITE} if mine else {}), **more}.items(): self.send_header(k, str(v))
        self.end_headers()
    def out(self, status, d): b = json.dumps(d).encode(); self.head(status, **{"Content-Type": "application/json", "Content-Length": len(b)}); self.wfile.write(b)
    def no(self, status=403, say=NO): self.out(status, {"ok": False, "say": say})
    def send_error(self, code, message=None, explain=None): self.no(int(code), "I could not read that.")           # never the words of the question
    def gate(self):
        port = self.server.server_address[1]
        if self.one("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}") or self.one("Origin") != SITE: self.no(); return False
        if self.path not in ("/pair", "/box"): self.no(404, "Nothing there."); return False
        return True
    def do_OPTIONS(self):
        if self.gate(): self.head(204, **{"Access-Control-Allow-Methods": "POST", "Access-Control-Allow-Headers": "content-type", "Access-Control-Max-Age": 600, **({"Access-Control-Allow-Private-Network": "true"} if self.one("Access-Control-Request-Private-Network") == "true" else {})})
    def do_GET(self): self.no(405, "Nothing there.")
    do_HEAD = do_PUT = do_PATCH = do_DELETE = do_TRACE = do_CONNECT = do_GET
    def do_POST(self):
        if not self.gate(): return
        n = self.one("Content-Length") or ""
        if self.headers.get_all("Transfer-Encoding") or not re.fullmatch(r"[0-9]{1,8}", n): return self.no(411, "I could not read that.")
        if (self.one("Content-Type") or "").split(";")[0].strip().lower() != "application/json": return self.no(415, "I could not read that.")
        if int(n) > MOST: return self.no(413, "That is too long.")
        with LOCK: now = time.monotonic(); busy = len(TIMES) == RATE[0] and now - TIMES[0] < RATE[1]; busy or TIMES.append(now)
        if busy: return self.no(429, "Too much at once. Wait a moment.")
        raw = self.rfile.read(int(n))
        try: b = json.loads(raw) if len(raw) == int(n) else None
        except (ValueError, RecursionError): b = None
        try:
            if self.path == "/pair": hello = pair(b); return self.out(200, {"v": 1, "hello": hello}) if hello else self.no()
            got = take(b)
        except Exception as e: store.log("jarvis", f"The door of this Mac could not take a letter: {type(e).__name__}.", level="error"); return self.no(500, "That did not work on your Mac.")
        if not got: return self.no()
        key, who, n, c = got; self.head(200, **{"Content-Type": "application/json"})           # the page hears at once that it was taken; the answer follows when it is there
        r = remote.serve(c); r = {k: v for k, v in r.items() if k != "code"} if isinstance(r, dict) else r          # a code never leaves through here, as in remote.py
        if len(json.dumps(r, default=str)) > LONG: r = {"ok": False, "say": "The answer is too long for this page. It is on your Mac."}
        self.connection.settimeout(3 * WAIT); self.wfile.write(json.dumps({"v": 1, "box": remote.seal(key, "d", who, n, r, time.time())}).encode())


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True; allow_reuse_address = os.name != "nt"; allow_reuse_port = False           # nobody else may listen beside it
    def __init__(self, *a): self.seats = threading.BoundedSemaphore(SEATS); super().__init__(*a)
    def server_bind(self): socketserver.TCPServer.server_bind(self); self.server_name, self.server_port = "localhost", self.server_address[1]          # without asking the network for this computer's name
    def process_request(self, request, address):
        if not self.seats.acquire(blocking=False): return self.shutdown_request(request)
        try: super().process_request(request, address)
        except BaseException: self.seats.release(); raise
    def process_request_thread(self, request, address):
        try: super().process_request_thread(request, address)
        finally: self.seats.release()
    def handle_error(self, request, address): pass                      # a page that was closed in the middle; no traceback with a letter in it


# ------------------------------------------------------------------ open and shut
def wanted(): return PEND.get("until", 0) > time.time() or bool(browsers())
def open_():
    """-> True when it listens. It does not open while nobody may come in"""
    with LOCK:
        if not wanted(): return False
        if DOOR and DOOR["thread"].is_alive(): return True
        s = Server(("127.0.0.1", int(os.environ.get("OLYMPUS_DOOR", 4871))), Handler); t = threading.Thread(target=s.serve_forever, daemon=True, name="door"); DOOR.update(server=s, thread=t, port=s.server_address[1]); t.start(); return True
def close():
    with LOCK: s = DOOR.get("server"); DOOR.clear()
    if s: s.shutdown(); s.server_close()
def tend():
    """every few seconds: open while somebody may come in, shut when nobody may -> True when it is open"""
    with LOCK:
        if PEND.get("until", 0) <= time.time(): PEND.clear()
    if wanted(): return open_()
    close(); return False
