"""http://127.0.0.1:4870 : the Olympus pages and the core on one address, on this computer only. API: docs/os/CONTRACT.md

Pages come from the public site (kept in ~/.olympus/site for when the internet is away) or, inside the repo, from tools/web_public. Every page gets one line added,
os/os.js, which draws the JARVIS / FRIDAY / EDITH bar; the site itself is never changed. Another website can neither read nor steer the core: the Host name is
checked, nothing is shared cross-site, and every POST needs the token of this start."""
import contextlib, hmac, http.server, json, mimetypes, os, pathlib, re, secrets, sys, threading, time, urllib.error, urllib.parse, urllib.request
from . import context, hello, missions, planner, store, sync, tools, tools_core, views

SITE, PORT = "https://dcondax1-wq.github.io", int(os.environ.get("OLYMPUS_PORT", 4870)); AGENTS = ("jarvis", "friday", "edith")
LOCAL = pathlib.Path(os.environ.get("OLYMPUS_SITE") or pathlib.Path(__file__).resolve().parent.parent / "tools/web_public"); TOKEN, FRESH = secrets.token_urlsafe(24), 60


commands, say = planner.commands, planner.say                    # a sentence in, an answer out: core/planner.py


def approve(id, yes):
    a = tools.answer(id, yes)
    if a["mission"] or not yes: return {"ok": True, "say": "OK, going on." if yes else "OK, it stays undone."}
    return tools.call(a["tool"], a["args"], a["agent"])


def status():
    M = store.find("mission", limit=200); w = store.find("approval", status="waiting"); L = tools.listing()
    return {"ok": True, "stopped": bool(store.meta("stop")), "started": START, "missions": {s: sum(m["status"] == s for m in M) for s in ("running", "queued", "waiting", "paused")}, "waiting": w, "tools": {s: sum(t["state"] == s for t in L) for s in ("ready", "needs setup")}, "broken": tools.BROKEN,
            "limits": missions.limits(), "spent": missions.spent(), "agents": {a: {"open": sum(m["agent"] == a and m["status"] in missions.OPEN for m in M), "last": next((l["what"] for l in reversed(store.logs(limit=300)) if l["agent"] == a), "")} for a in AGENTS}}


def stats():
    try: from .tools_mac import stats as s; return s()
    except ImportError: return {}


def live(q):
    """one mission the way a screen draws it: ?id= (none = the newest one he started), ?rev= the one you have: then only {"same": true} while nothing changed"""
    m = store.get(q["id"]) if q.get("id") else next((m for m in store.find("mission", limit=30) if m["source"] != "schedule"), None)
    if not m or m["kind"] != "mission": return None
    return {"same": True, "id": m["id"], "rev": m["rev"], "status": m["status"]} if str(m["rev"]) == q.get("rev") and not any(s["status"] == "running" for s in m["steps"]) else missions.live(m)


GET = {"sync": lambda q: sync.export(q.get("since"), q.get("to", "")), "can": lambda q: planner.can(q.get("q", ""), q.get("last", "")), "own": lambda q: own(q.get("q", "")), "status": lambda q: status(), "tools": lambda q: {"items": tools.listing(q.get("q", ""))}, "stats": lambda q: stats(), "missions": lambda q: {"items": store.find("mission", limit=60)}, "live": lambda q: live(q), "watch": lambda q: views.close(q.get("view", "")) if q.get("close") else views.see(q.get("view", "page"), q.get("what", "")), "chat": lambda q: {"items": store.find("chat", agent=q.get("agent", "jarvis"), limit=40)[::-1]},
       "news": lambda q: news(q), "hello": lambda q: hello.first(q), "today": lambda q: tools.call("today" if "today" in tools.TOOLS else "task_list"), "find": lambda q: {"items": store.find(q.get("kind"), q.get("q"), limit=100)}, "stamp": lambda q: {"at": stamp()}, "log": lambda q: {"items": store.logs(int(q.get("after", 0)), q.get("ref") or None, min(20000, int(q.get("limit", 200))))}}
def own(q):
    """is this about something of his? The page asks before it looks anything up on the internet"""
    from . import tools_quick
    return {"own": tools_quick.private(q) or tools_quick.scrap(q)}
def stamp():
    """when anything here changed last: an open view asks this every few seconds and only then reads again"""
    with store.db() as c: return c.execute("SELECT MAX(at) FROM records WHERE kind NOT IN ('chat','talk','mission')").fetchone()[0] or 0
def news(q):
    """what an agent says by itself, for the page to read out: ?after= the last line it has. Without it only where the list stands now, so nothing old is read aloud"""
    n = q.get("after"); L = [l for l in store.logs(int(n), limit=400) if l["level"] == "tell"] if n else []; last = store.logs(limit=1)
    return {"n": max([l["n"] for l in last] or [0]), "quiet": missions.quiet(), "items": [{"n": l["n"], "at": l["at"], "who": l["agent"], "say": l["what"], "urgent": bool(l["data"].get("urgent")), "ref": l["ref"], "kind": (r := store.get(l["ref"] or "") or {}).get("kind", ""), "asks": missions.asks(r) if r else None} for l in L[-5:]]}
def record(id): r = store.get(id); return r and {**r, "links": store.linked(id), "history": store.history(id), "log": store.logs(ref=id)}
def post(path, b):
    agent = b.get("agent", "jarvis")
    if agent not in AGENTS: raise tools.Refused("There is no such agent.", "bad_input")
    if path == "say":
        if isinstance(b.get("tab"), dict): store.meta("tab", {k: str(b["tab"].get(k) or "")[:200] for k in ("title", "path")})     # the page he looks at: only its name
        if isinstance(b.get("given"), dict): context.given(b["given"])                       # what he marked, pasted or dropped with it; never saved
        return say(agent, str(b.get("text", "")))
    if path == "run": tools.asked(b.get("tool"), b.get("args")); return tools.call(b.get("tool"), b.get("args"), agent)
    if path == "sync": return sync.take(b.get("take"))
    if path == "heard": return missions.heard(b.get("n") or 0)
    if path == "fresh": context.keep(ask=None, things=[], lists=[], words=""); return {"ok": True}          # a new talk: no open question and no "that one" from the talk before
    if path == "approve": return approve(b.get("id"), b.get("yes") is True)
    if path.startswith("mission/"): return {"ok": True, "mission": missions.do(path[8:], b.get("do"), b.get("to", ""), b.get("note", ""))}
    if path == "stop": store.meta("stop", True if b.get("on") else None); store.log("jarvis", "Everything stopped by the owner." if b.get("on") else "The stop was released.", level="warn"); return {"ok": True, "stopped": bool(b.get("on"))}
    if path == "limits": store.meta("limits", {k: max(0, float(b[k])) for k in missions.LIMITS if k in b}); return {"ok": True, "limits": missions.limits()}
    return None


def page(path, old=FRESH):
    """(status, type, bytes) of a page, picture or data file; old = how many seconds the kept copy may stand in"""
    path = urllib.parse.unquote(path).lstrip("/"); path += "index.html" if not path or path.endswith("/") else ""
    if ".." in path.split("/") or "\\" in path or ":" in path or path.rsplit("/", 1)[-1] == "sw.js": return 404, "text/plain", b""      # the pages' own offline helper would keep old copies here
    kind = mimetypes.guess_type(path)[0] or "application/octet-stream"; f = LOCAL / path
    here = LOCAL.is_dir() and not (LOCAL.parent.parent / "VERSION").is_file()          # an installed copy (core/mac/fetch.py) holds only a few data files, as old as its last update: the site comes first there
    if here and f.is_file() and f.resolve().is_relative_to(LOCAL.resolve()): return 200, kind, f.read_bytes()
    if here and (LOCAL / path / "index.html").is_file(): return 302, "/" + path + "/", b""
    keep = store.home() / "site" / path
    try:
        if keep.is_file() and time.time() - keep.stat().st_mtime < old: return 200, kind, keep.read_bytes()
        with urllib.request.urlopen(urllib.request.Request(f"{SITE}/{urllib.parse.quote(path)}", headers={"User-Agent": "olympus-core"}), timeout=15) as r:
            if urllib.parse.urlparse(r.url).path.endswith("/") and not path.endswith("index.html"): return 302, "/" + path + "/", b""
            body = r.read()
        keep.parent.mkdir(parents=True, exist_ok=True); tmp = keep.with_name(keep.name + secrets.token_hex(3)); tmp.write_bytes(body); os.replace(tmp, keep); return 200, kind, body
    except urllib.error.HTTPError as e: return e.code, "text/plain", b""
    except (OSError, ValueError): f = keep if keep.is_file() else f; return (200, kind, f.read_bytes()) if f.is_file() else (503, "text/plain", b"This page needs the internet the first time.")


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def out(self, code, body, kind="application/json; charset=utf-8", **h):
        body = body if isinstance(body, bytes) else json.dumps(body, default=str).encode(); self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": len(body), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "SAMEORIGIN", "Cross-Origin-Resource-Policy": "same-origin", **h}.items(): self.send_header(k, str(v))
        self.end_headers(); self.wfile.write(body) if self.command != "HEAD" else None
    def mine(self):
        host = self.headers.get("Host"); own = host in {f"{h}:{self.server.server_address[1]}" for h in ("127.0.0.1", "localhost")}
        if own and self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin") and self.headers.get("Origin", f"http://{host}") == f"http://{host}": return True          # an older browser sends no Sec-Fetch-Site, but it names the page that asks
        if own and urllib.parse.unquote(urllib.parse.urlsplit(self.path).path).lstrip("/")[:4] != "api/" and self.command == "GET": return True       # a link to a page from elsewhere is fine
        self.out(403, {"ok": False, "say": "Only this computer's own Olympus may ask."}); return False
    def do_GET(self):
        if not self.mine(): return
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        if u.path.startswith("/api/"):
            p = u.path[5:]
            if p == "picture":                                                              # small first, ?full=1 for the original
                try: k, b = sys.modules[f"{__package__}.tools_care"].picture(q.get("id", ""), q.get("full") == "1"); return self.out(200, b, k)
                except (tools.Refused, OSError) as e: return self.out(404, {"ok": False, "say": str(e) if isinstance(e, tools.Refused) else "That picture is not there any more."})
            try: d = record(p[7:]) if p.startswith("record/") else GET[p](q) if p in GET else None
            except Exception as e: store.log("jarvis", f"{p} failed: {type(e).__name__}: {e}", level="error"); return self.out(500, {"ok": False, "say": "That did not load."})
            return self.out(200 if d is not None else 404, d if d is not None else {"ok": False, "say": "Nothing there."})
        if u.path == "/": return self.out(302, b"", "text/plain", Location="/renaissance/os/")
        code, kind, body = page(u.path)
        if code == 302: return self.out(302, b"", "text/plain", Location=kind + (f"?{u.query}" if u.query else ""))
        if code == 200 and kind == "text/html": tag = f'<script>window.OLYMPUS_KEY="{TOKEN}"</script><script src="/renaissance/os/os.js" defer></script>'.encode(); i = body.lower().find(b"</head>"); body = body[:max(i, 0)] + tag + body[max(i, 0):]
        self.out(code, body, kind + ("; charset=utf-8" if kind.startswith("text/") or kind.endswith(("javascript", "json")) else ""))
    do_HEAD = do_GET
    def do_POST(self):
        n = self.headers.get("Content-Length") or "0"; n = int(n) if n.isdecimal() and len(n) < 9 and not self.headers.get("Transfer-Encoding") else 1e9; raw = self.rfile.read(n) if n <= 200000 else b""
        if n > 200000: self.close_connection = True; return self.out(413, {"ok": False, "say": "That is too long."})             # what is left of it is never read as a new question
        if not self.mine(): return
        if not hmac.compare_digest(self.headers.get("X-Olympus", "").encode(), TOKEN.encode()): return self.out(403, {"ok": False, "say": "This page is from before the last start. Reload it."})
        try: b = json.loads(raw or b"{}"); d = post(urllib.parse.urlparse(self.path).path.removeprefix("/api/"), b if isinstance(b, dict) else {})
        except tools.Refused as e: return self.out(400, {"ok": False, "say": str(e), "kind": e.kind})
        except ValueError: return self.out(400, {"ok": False, "say": "I could not read that."})
        except Exception as e:
            full = "disk is full" in str(e)
            with contextlib.suppress(Exception): store.log("jarvis", f"{self.path} failed: {type(e).__name__}: {e}", level="error")
            return self.out(500, {"ok": False, "kind": "full" if full else "failed", "say": "This computer's disk is full, so nothing of that was saved. Make some room and say it again." if full else "That did not work. It is in the activity log."})
        self.out(200 if d is not None else 404, d if d is not None else {"ok": False, "say": "Nothing there."})


START = time.time()
class Server(http.server.ThreadingHTTPServer): daemon_threads = True; allow_reuse_address = os.name != "nt"
def serve(port=PORT, workers=True):
    tools.load(); s = Server(("127.0.0.1", port), Handler)                          # the port is the lock: a second core cannot start, so no job runs twice
    f = store.home() / "token"; f.touch(mode=0o600); f.write_text(TOKEN); stop = threading.Event()
    if workers:
        tools_core.first_run(); missions.forever(stop)
        for n in [n for n in sorted(sys.modules) if n.startswith(f"{__package__}.tools_")]:                     # a part with work of its own: focus sessions and the clap microphone (mac), the notes (journal)
            try: getattr(sys.modules[n], "start", lambda s: None)(stop)
            except Exception as e: store.log("jarvis", f"{n} did not start its own work: {type(e).__name__}: {e}", level="error")
    s.halt = stop; return s
