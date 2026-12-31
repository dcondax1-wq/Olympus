"""The same engine that runs on the Mac (core/), inside this page. What a phone cannot do is said plainly: no programs, no folders, no background threads; the internet only where a site lets a web page read it.
worker.js calls: up(home), call(method, path, body) -> json text, work() -> json text of the missions that moved."""
import concurrent.futures as cf, email.message, io, json, os, shutil, sqlite3, sys, threading, time, urllib.error, urllib.parse, urllib.request

threading.Thread.start = lambda self: None                          # there is one thread. What a helper thread did on the computer is done by work() here, or not at all
class Inline(cf.Executor):
    def __init__(self, *a, **k): pass
    def submit(self, fn, /, *a, **k):
        f = cf.Future()
        try: f.set_result(fn(*a, **k))
        except BaseException as e: f.set_exception(e)
        return f
cf.ThreadPoolExecutor = Inline


class Answer(io.BytesIO):
    def __init__(self, body, url, code, head): super().__init__(body); self.url, self.status, self.code, self.headers = url, code, code, head
    def geturl(self): return self.url
    def info(self): return self.headers
    def getcode(self): return self.code
SKIP = {"user-agent", "host", "content-length", "accept-encoding", "connection", "referer", "origin", "cookie"}
def urlopen(url, data=None, timeout=None, **k):
    """urllib over the browser's own request; the browser decides which sites may be read"""
    import js
    r = url if isinstance(url, urllib.request.Request) else urllib.request.Request(url, data); x = js.XMLHttpRequest.new(); x.open(r.get_method(), r.full_url, False); x.responseType = "arraybuffer"; x.timeout = int(min(timeout or 15, 60) * 1000)       # one thread: while this waits, nothing else is answered
    if not js.navigator.onLine: raise urllib.error.URLError("there is no internet right now")
    for h, v in r.header_items():
        if h.lower() not in SKIP: x.setRequestHeader(h, v)
    body = r.data if data is None else data
    try: x.send(None if body is None else js.Uint8Array.new(body) if isinstance(body, (bytes, bytearray)) else body)
    except Exception: raise urllib.error.URLError(f"{r.host} does not let a phone page read it, or there is no internet. On the Mac it works") from None
    head = email.message.Message()
    for l in str(x.getAllResponseHeaders() or "").splitlines():
        if ":" in l: n, v = l.split(":", 1); head[n.strip()] = v.strip()
    out = bytes(x.response.to_py()) if x.response else b""
    if x.status >= 400 or not x.status: raise urllib.error.HTTPError(r.full_url, x.status, str(x.statusText), head, io.BytesIO(out))
    return Answer(out, str(x.responseURL or r.full_url), x.status, head)
urllib.request.urlopen = urlopen

os.environ.update(OLYMPUS_PHONE="1", PYTHONTZPATH="/olympus/tzdata/zoneinfo"); sys.path.insert(0, "/olympus")
import zoneinfo; zoneinfo.reset_tzpath(["/olympus/tzdata/zoneinfo"])
AI, NO_KEY = {}, "Add your free key once in JARVIS (tap Smart mode), then I can write and think for you on this phone too."


def ai(prompt, kind="quick", image=None, system=None):
    """one question to the free key he saved in JARVIS on this phone; it goes only to that provider and is never written down here"""
    from core import brain, store
    from core.tools import Refused
    keys = AI.get("keys") or {}; tried = NO_KEY
    for p in [p for p in (AI.get("order") or ["groq", "gemini", "openrouter", "anthropic"]) if keys.get(p)]:
        for model in AI["models"].get(p, [])[:2]:
            system = system or brain.SYSTEM; h = {"Content-Type": "application/json"}
            if p == "gemini": url, b = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent", {"contents": [{"role": "user", "parts": [{"inline_data": {"mime_type": i["mime"], "data": i["data"]}} for i in (image if isinstance(image, list) else [image] if image else [])] + [{"text": prompt}]}], "systemInstruction": {"parts": [{"text": system}]}}; h["x-goog-api-key"] = keys[p]
            elif p == "anthropic": url, b = "https://api.anthropic.com/v1/messages", {"model": model, "max_tokens": 1500, "system": system, "messages": [{"role": "user", "content": prompt}]}; h.update({"x-api-key": keys[p], "anthropic-version": "2023-06-01", "anthropic-dangerous-direct-browser-access": "true"})
            else: url, b = AI["urls"][p], {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}], "max_tokens": 1500}; h["Authorization"] = f"Bearer {keys[p]}"
            if image and p != "gemini": continue
            try: d = json.loads(urlopen(urllib.request.Request(url, json.dumps(b).encode(), h, method="POST")).read())
            except urllib.error.HTTPError as e: tried = f"{p.capitalize()} did not take the key. Check it in JARVIS." if e.code in (401, 403) else f"{p.capitalize()} says wait a moment (its free limit)." if e.code == 429 else f"{p.capitalize()} did not answer ({e.code})."; continue
            except (urllib.error.URLError, ValueError): tried = "There is no internet right now."; continue
            say = "".join(x.get("text", "") for x in ((d.get("candidates") or [{}])[0].get("content") or {}).get("parts", []) if not x.get("thought")) if p == "gemini" else "".join(x.get("text", "") for x in d.get("content", []) if x.get("type") == "text") if p == "anthropic" else ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            if say.strip(): return {"say": say.strip(), "sources": [], "route": "claude", "model": model, "cost": None, "searched": False, "cited": False}
    raise Refused(tried, "not_ready")


class Rest:
    """Python's library comes in two parts. The first holds what the engine loads; the second (a megabyte) is fetched the first time something asks for a module that is not there"""
    url = ""; tried = False; names = None
    def find_spec(self, name, path=None, target=None):
        if self.names is None and os.path.exists("/olympus/rest.txt"): self.names = set(open("/olympus/rest.txt").read().split())
        if self.tried or not self.url or name not in (self.names or ()): return None
        self.tried = True; import importlib.util, js
        x = js.XMLHttpRequest.new(); x.open("GET", self.url, False); x.responseType = "arraybuffer"
        try: x.send(None)
        except Exception: self.tried = False; return None                        # no signal: the next time
        if x.status != 200: self.tried = False; return None
        with open("/lib/rest.zip", "wb") as f: f.write(x.response.to_py())
        sys.path.append("/lib/rest.zip")
        for n, m in list(sys.modules.items()):                                    # a package whose other half lies in the second part
            if hasattr(m, "__path__") and str(getattr(m, "__file__", "")).startswith("/lib/python") and isinstance(m.__path__, list): m.__path__.append("/lib/rest.zip/" + n.replace(".", "/"))
        return importlib.util.find_spec(name) if "." not in name else next((s for f in sys.meta_path if f is not self and (s := f.find_spec(name, sys.modules[name.rpartition(".")[0]].__path__))), None)
REST = Rest(); sys.meta_path.append(REST)


def unpack(f, made=None):
    """the engine's files out of core.zip; made = what Python worked out of the files of the last version (kept()): a file that did not change is not worked out again"""
    import zipfile
    with zipfile.ZipFile(f) as z: b = io.BytesIO(z.read("all.zip")) if z.namelist() == ["all.zip"] else f
    with zipfile.ZipFile(b) as z:
        z.extractall("/olympus"); C = {i.filename: i.CRC for i in z.infolist()}
    for n in C:
        if n.endswith(".py"): os.utime("/olympus/" + n, (1e9, 1e9))
    json.dump(C, open("/olympus/.crc", "w")); os.makedirs("/made", exist_ok=True); sys.pycache_prefix, sys.dont_write_bytecode = "/made", False      # the folder must be there: Python makes the missing ones beside itself
    if not made or not os.path.exists(made): return
    try:
        with zipfile.ZipFile(made) as z:
            was = json.loads(z.read("crc"))
            if was.pop("python", "") != sys.version: return
            for n in z.namelist():
                src = n.removeprefix("olympus/").rsplit(".", 2)[0] + ".py"
                if n != "crc" and C.get(src) == was.get(src): z.extract(n, "/made")
    except (OSError, ValueError, KeyError, zipfile.BadZipFile): pass                 # it only starts slower
    finally: os.remove(made)
def kept(f):
    import zipfile
    C = json.load(open("/olympus/.crc"))
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        z.writestr("crc", json.dumps({**C, "python": sys.version}))
        for d, _, F in os.walk("/made/olympus"):
            for x in F: p = os.path.join(d, x); z.write(p, os.path.relpath(p, "/made"))
def loose(f, to):
    """core.zip as the plain zip inside it: the next starts need not press it open again"""
    import zipfile
    with open(to, "wb") as o, zipfile.ZipFile(f) as z: o.write(z.read("all.zip"))


def library():
    """the parts of Python's own library that the engine's files ask for (lib.txt, written by the packer): known before the engine itself, so an update of the engine does not wait for them"""
    import importlib
    for n in open("/olympus/lib.txt").read().split():
        try: importlib.import_module(n)
        except ImportError: pass
def load(home):
    """every part and every tool, but nothing of his: no records, no keys. What Python looks like after this is what the phone keeps as a picture (worker.js) and wakes up from"""
    os.environ["OLYMPUS_HOME"] = home
    from core import brain, missions, server, store, tools, tools_core
    from engine import cme_calendar, instruments; from friday import book, checks, journal, learn, replay, sources, strategies, venues       # what the first look at his records needs
    tools.load(); brain.phone = brain.claude = ai; brain.claude_ready = lambda: True if any((AI.get("keys") or {}).values()) else NO_KEY
def wake():
    """after a picture: whatever must not be the same at every start"""
    import random, secrets
    from core import server
    random.seed(); server.TOKEN = secrets.token_urlsafe(24); sys.path_importer_cache.clear()
def up(home):
    """opens the records on this phone and every tool that can work here"""
    os.makedirs(home, exist_ok=True); shutil.rmtree(os.path.join(home, ".made"), ignore_errors=True)
    from core import missions, server, store, tools, tools_core
    server.START = time.time(); missions.recover(); store.meta("first") or tools_core.first_run()
    return json.dumps({"tools": sum(tools.state(t)[0] == "ready" for t in tools.TOOLS.values()), "broken": tools.BROKEN})


def keys(text): AI.clear(); AI.update(json.loads(text))
def call(method, path, body):
    from core import server, store, tools
    p, _, q = path.partition("?")
    try:
        if method == "GET": q = dict(urllib.parse.parse_qsl(q)); d = server.record(p[7:]) if p.startswith("record/") else server.GET[p](q) if p in server.GET else None
        else: d = server.post(p, json.loads(body or "{}"))
        return json.dumps(mark(d) if d is not None else {"ok": False, "say": "Nothing there."}, default=str)
    except tools.Refused as e: return json.dumps({"ok": False, "say": str(e), "kind": e.kind, **(getattr(e, "more", None) or {})}, default=str)
    except Exception as e: store.log("jarvis", f"{p} failed: {type(e).__name__}: {e}", level="error"); return json.dumps({"ok": False, "say": "That did not work. It is in the activity log."})


FAR = ("Mac and Olympus", "Projects and coding")                    # what a phone never can and his Mac can: os/phone.js sends it there
def mark(d):
    """an answer that says "not on this device": the page may ask the Mac instead"""
    from core import tools
    if isinstance(d, dict) and d.get("ok") is False and d.get("kind") == "not_ready" and ((tools.TOOLS.get(d.get("did") or d.get("tool") or "") or {}).get("group") in FAR or "your Mac or your Windows PC" in str(d.get("say"))): d["mac"] = True
    return d
def work(clock=False):
    """one step of one waiting mission; now and then the schedule -> true while there is more"""
    from core import missions, store
    try:
        if clock: missions.tick()
        return bool(missions.work())
    except Exception as e: store.log("jarvis", f"The mission runner hit a fault: {type(e).__name__}: {e}", level="error"); return False
def tidy():
    """everything into the one file, before it is written to the phone's own storage"""
    from core import store
    c = getattr(store._local, "c", None)
    if c and not store._local.deep: c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
