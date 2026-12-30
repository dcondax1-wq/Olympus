"""http://127.0.0.1:4870 : the Olympus pages and the core on one address, on this computer only. API: docs/os/CONTRACT.md

Pages come from the public site (kept in ~/.olympus/site for when the internet is away) or, inside the repo, from tools/web_public. Every page gets one line added,
os/os.js, which draws the JARVIS / FRIDAY / EDITH bar; the site itself is never changed. Another website can neither read nor steer the core: the Host name is
checked, nothing is shared cross-site, and every POST needs the token of this start."""
import hmac, http.server, json, mimetypes, os, pathlib, re, secrets, sys, threading, time, urllib.error, urllib.parse, urllib.request
from . import missions, store, tools, tools_core

SITE, PORT = "https://dcondax1-wq.github.io", int(os.environ.get("OLYMPUS_PORT", 4870)); AGENTS = ("jarvis", "friday", "edith")
LOCAL = pathlib.Path(os.environ.get("OLYMPUS_SITE") or pathlib.Path(__file__).resolve().parent.parent / "tools/web_public"); TOKEN, FRESH = secrets.token_urlsafe(24), 60


GO_ON = re.compile(r"^(?:continue|go on with|carry on with|pick up)(?: (?:that|the|this|my|last|friday'?s?|edith'?s?|jarvis'?s?))* mission(?: (?:about|called) (?P<name>.+?))?(?:(?:[,:]| and(?: then)?| then) ?(?P<rest>.+))?[.!]?$", re.I)


def commands(text):
    """the commands in one sentence: split at "then", and at "and" or a comma only where both sides start with a command of their own"""
    def split(p):
        for m in re.finditer(r",? and |, ", p):
            if tools.match(p[:m.start()], True) and tools.match(p[m.end():], True): return [p[:m.start()], *split(p[m.end():])]
        return [p]
    P = [q for p in re.split(r"(?:,? and then |,? then |; ?)", text) if p.strip() for q in split(p)]
    return P[:1] + [p for p in P[1:] if not re.search(r"gpt|jarvis|morning", p, re.I)] if (tools.match(P[0]) or [""])[0] == "proposal_mission" else P       # that mission already asks GPT and tells JARVIS


def follow(id, n, wait=5):
    """short missions are done before he looks up: then the answer is what came out, not "on it\""""
    end = time.time() + wait
    while missions.ON.is_set() and time.time() < end and any(s["status"] in ("todo", "running") for s in store.get(id)["steps"]): time.sleep(.1)
    m = store.get(id); L = missions.story(m)[-n:]; return {"ok": True, "mission": id, "say": "\n".join(L) if m["status"] not in ("queued", "running") else f"On it: {n} step{'s' * (n > 1)}."}


def go_on(agent, name, parts, plan):
    M = [m for m in store.find("mission", name, limit=50) if m["status"] != "cancelled" and m.get("source") != "schedule"]
    if not M: return {"ok": False, "say": "There is no mission to go on with yet."}
    if parts and not all(plan): return {"ok": False, "say": f"I have no tool for \"{parts[plan.index(None)]}\" yet. Nothing was changed.", "mission": M[0]["id"]}
    m = missions.go_on(M[0]["id"], [(n, a, p) for (n, a), p in zip(plan, parts)], agent); return follow(m["id"], len(parts)) if parts else {"ok": True, "mission": m["id"], "say": "\n".join([f"{m['title']}. So far:", *missions.story(m), "What should I do next?"])}


def say(agent, text):
    """a sentence in, an answer out: a tool, a mission of several tools, or the brain"""
    text = " ".join(text.split())[:4000]; go = GO_ON.match(tools.POLITE.sub("", text)); parts = commands(go["rest"] or "" if go else text); plan = [tools.match(p) for p in parts]
    if go: out = go_on(agent, go["name"], parts, plan)
    elif len(parts) > 1 and all(plan): m = missions.start(text[:80], [missions.step(f"s{i}", n, a, [f"s{i - 1}"] if i else [], say=p) for i, ((n, a), p) in enumerate(zip(plan, parts))], agent, goal=text); out = follow(m["id"], len(parts))
    elif hit := tools.match(text): out = {**tools.call(hit[0], hit[1], agent), "did": hit[0]}
    else:
        try: from . import brain
        except ImportError: brain = None
        t0 = time.time(); out = {"ok": False, "say": "I have no tool for that yet, and no AI is connected on this computer."}
        if store.meta("stop"): out["say"] = "Everything is stopped. Release the stop first."
        elif brain:
            try: out = {"ok": True, **brain.ask(text, agent, {"last": [{"you": c["text"], "me": c["say"]} for c in store.find("chat", agent=agent, limit=6)][::-1]})}
            except tools.Refused as e: out = {"ok": False, "say": str(e), "kind": e.kind}
            except Exception as e: out = {"ok": False, "say": f"The answer did not come through ({type(e).__name__}). Try again."}
            store.log(agent, f"Answered a question ({out.get('route', 'none')})", ms=round((time.time() - t0) * 1000))
    store.put("chat", {"agent": agent, "text": store.clean(text), "say": store.clean(out.get("say", "")), "did": out.get("did"), "ok": out.get("ok")}, by=agent); return out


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


GET = {"status": lambda q: status(), "tools": lambda q: {"items": tools.listing(q.get("q", ""))}, "stats": lambda q: stats(), "missions": lambda q: {"items": store.find("mission", limit=60)}, "live": lambda q: live(q), "chat": lambda q: {"items": store.find("chat", agent=q.get("agent", "jarvis"), limit=40)[::-1]},
       "today": lambda q: tools.call("today" if "today" in tools.TOOLS else "task_list"), "find": lambda q: {"items": store.find(q.get("kind"), q.get("q"), limit=100)}, "log": lambda q: {"items": store.logs(int(q.get("after", 0)))}}
def record(id): r = store.get(id); return r and {**r, "links": store.linked(id), "history": store.history(id), "log": store.logs(ref=id)}
def post(path, b):
    agent = b.get("agent", "jarvis")
    if agent not in AGENTS: raise tools.Refused("There is no such agent.", "bad_input")
    if path == "say": return say(agent, str(b.get("text", "")))
    if path == "run": return tools.call(b.get("tool"), b.get("args"), agent)
    if path == "approve": return approve(b.get("id"), b.get("yes") is True)
    if path.startswith("mission/"): return {"ok": True, "mission": missions.do(path[8:], b.get("do"), b.get("to", ""), b.get("note", ""))}
    if path == "stop": store.meta("stop", True if b.get("on") else None); store.log("jarvis", "Everything stopped by the owner." if b.get("on") else "The stop was released.", level="warn"); return {"ok": True, "stopped": bool(b.get("on"))}
    if path == "limits": store.meta("limits", {k: max(0, float(b[k])) for k in missions.LIMITS if k in b}); return {"ok": True, "limits": missions.limits()}
    return None


def page(path):
    """(status, type, bytes) of a page, picture or data file"""
    path = urllib.parse.unquote(path).lstrip("/"); path += "index.html" if not path or path.endswith("/") else ""
    if ".." in path.split("/") or "\\" in path or ":" in path or path.rsplit("/", 1)[-1] == "sw.js": return 404, "text/plain", b""      # the pages' own offline helper would keep old copies here
    kind = mimetypes.guess_type(path)[0] or "application/octet-stream"; f = LOCAL / path
    here = LOCAL.is_dir() and not (LOCAL.parent.parent / "VERSION").is_file()          # an installed copy (core/mac/fetch.py) holds only a few data files, as old as its last update: the site comes first there
    if here and f.is_file() and f.resolve().is_relative_to(LOCAL.resolve()): return 200, kind, f.read_bytes()
    if here and (LOCAL / path / "index.html").is_file(): return 302, "/" + path + "/", b""
    keep = store.home() / "site" / path
    try:
        if keep.is_file() and time.time() - keep.stat().st_mtime < FRESH: return 200, kind, keep.read_bytes()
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
        port = self.server.server_address[1]
        if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}") and self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin"): return True
        if self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}") and not self.path.startswith("/api/") and self.command == "GET": return True       # a link to a page from elsewhere is fine
        self.out(403, {"ok": False, "say": "Only this computer's own Olympus may ask."}); return False
    def do_GET(self):
        if not self.mine(): return
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        if u.path.startswith("/api/"):
            p = u.path[5:]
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
        n = int(self.headers.get("Content-Length") or 0); raw = self.rfile.read(n) if n <= 200000 else b""
        if n > 200000: self.close_connection = True; return self.out(413, {"ok": False, "say": "That is too long."})
        if not self.mine(): return
        if not hmac.compare_digest(self.headers.get("X-Olympus", ""), TOKEN): return self.out(403, {"ok": False, "say": "This page is from before the last start. Reload it."})
        try: b = json.loads(raw or b"{}"); d = post(urllib.parse.urlparse(self.path).path.removeprefix("/api/"), b if isinstance(b, dict) else {})
        except tools.Refused as e: return self.out(400, {"ok": False, "say": str(e), "kind": e.kind})
        except ValueError: return self.out(400, {"ok": False, "say": "I could not read that."})
        except Exception as e: store.log("jarvis", f"{self.path} failed: {type(e).__name__}: {e}", level="error"); return self.out(500, {"ok": False, "say": "That did not work. It is in the activity log."})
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
