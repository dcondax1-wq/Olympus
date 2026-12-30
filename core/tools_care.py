"""How JARVIS looks after itself: the queue, its memory, the search index, small pictures of big ones, and a brief ready before each meeting without being asked."""
import datetime as dt, gc, hashlib, os, pathlib, re, subprocess, sys, time
from . import connections as C, context, missions, search as S, store, tools, tools_accounts as A, tools_mac, tools_ready as R, views, when as clock
from .context import one
from .tools import Refused, tool

T = {"type": "string"}; ME, MAC, PLAN = "Missions and memory", "Mac and Olympus", "Planning"; n_ = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"; HANDS = 3


# ------------------------------------------------------------------ the queue
@tool("queue_show", "What runs now, what waits, and the limits of the day", ME, "read", {}, hear=[r"^(?:what(?:'s| is)|show(?: me)?)(?: in| waiting in)? (?:the |my )?(?:queue|line)(?: now)?$", r"^how (?:long|full) is the (?:queue|line)$", r"^what is waiting(?: to run)?$"])
def queue_show(ctx):
    M = sorted((m for m in store.find("mission", limit=500) if m["status"] in missions.OPEN), key=lambda m: (-(m.get("front") or 0), m["made"])); run = [m for m in M if any(s["status"] == "running" for s in m["steps"])]; you = [m for m in M if m not in run and any(s["status"] == "waiting" and (s.get("approval") or s.get("ask") or s.get("yours")) for s in m["steps"])]; q = [m for m in M if m not in run and m not in you]; lim, u = missions.limits(), missions.spent(); full = u["calls"] >= lim["calls"] or u["ai"] >= lim["ai"]
    return {"say": (f"{n_(len(run), 'mission')} running: {', '.join(m['title'] for m in run[:3])}. " if run else "Nothing runs right now. ") + (f"{len(q)} waiting, next: {q[0]['title']}. " if q else "Nothing is waiting in line. ") + (f"{len(you)} {'waits' if len(you) == 1 else 'wait'} for you: {you[0]['title']}. " if you else "") + f"At most {HANDS} jobs run at once, one place is kept free for short ones. Today: {u['calls']} of {lim['calls']} steps, {u['ai']} of {lim['ai']} AI questions" + (", so the rest goes on tomorrow." if full else "."), "running": len(run), "queued": len(q), "yours": len(you), "limits": {"hands": HANDS, **lim}, "items": [*run, *you, *q][:12]}


# ------------------------------------------------------------------ its memory
def rss():
    """megabytes this program holds now, or None where nobody can say. Replaced in tests"""
    if os.environ.get("OLYMPUS_PHONE") or os.name == "nt": return None
    try: return int(subprocess.run(["/bin/ps", "-o", "rss=", "-p", str(os.getpid())], capture_output=True, text=True, timeout=5).stdout) / 1024
    except (OSError, ValueError, subprocess.SubprocessError): return None
@tool("memory_show", "How much of the computer's memory JARVIS uses, and how many pages listen", MAC, "read", {}, hear=[r"^how much memory (?:are you|do you|is jarvis|does jarvis|is olympus) (?:using|use|take|taking)(?: up)?$", r"^(?:check|show) (?:your|jarvis'?s?) memory (?:use|usage)$"])
def memory_show(ctx):
    views.tidy(); gc.collect(); now, was = rss(), store.meta("rss") or {}; day = str(dt.date.today()); grew = now - was["mb"] if now and was.get("pid") == os.getpid() else None
    if now and was.get("pid") != os.getpid(): store.meta("rss", {"pid": os.getpid(), "mb": round(now), "day": day})
    size = sum((store.home() / f).stat().st_size for f in ("core.db", "core.db-wal") if (store.home() / f).is_file()) / 1e6; return {"say": (f"I use {now:.0f} MB of memory" + (f", {abs(grew):.0f} MB {'more' if grew > 0 else 'less'} than at the first look since I started" if grew is not None and abs(grew) >= 1 else "") + ". " if now else "This system does not tell me how much memory I use. ") + f"{n_(len(views.OPEN), 'open page')} {'listens' if len(views.OPEN) == 1 else 'listen'}. My records take {size:.1f} MB on the disk." + (" That is a lot; a restart of Olympus frees it." if now and now > 800 else ""), "mb": now, "views": len(views.OPEN), "disk": size}


# ------------------------------------------------------------------ the search index
@tool("index_mend", "Check the search index and make it again from the records when it is damaged", ME, "write", {}, hear=[r"^(?:rebuild|repair|fix|check|remake) (?:the |your |my )?(?:search )?index$", r"^(?:the )?search (?:is broken|does not find anything|finds nothing)$"])
def index_mend(ctx):
    if store.index_ok(): return {"say": "The search index is fine. Every record can be found.", "made": 0}
    n = store.index_make(); return {"say": f"The search index was damaged. I made it again from your {n} records and checked it: everything can be found again." if store.index_ok() else "I made the search index again, but it is still not right. Your records are safe.", "made": n}
def index_look(now=None):
    """once a day, and after a start: a damaged index is mended before he searches and finds nothing"""
    k = f"{os.getpid()}:{dt.date.fromtimestamp(now or time.time())}"
    if store.meta("index.look") != k: store.meta("index.look", k); store.index_ok() or store.index_make()


# ------------------------------------------------------------------ small pictures first, the big one when he taps
def shrink(src, to, size=480):
    """write a small copy of a picture; True when it worked. The computer's own tool does it. Replaced in tests"""
    if sys.platform == "darwin": return subprocess.run(["/usr/bin/sips", "-Z", str(size), "-s", "format", "jpeg", str(src), "--out", str(to)], capture_output=True, timeout=30).returncode == 0 and to.is_file()
    if os.name == "nt": tools_mac.powershell("""Add-Type -AssemblyName System.Drawing; $i = [System.Drawing.Image]::FromFile($env:OLY_A); $k = [Math]::Min(1, [int]$env:OLY_C / [Math]::Max($i.Width, $i.Height)); $b = New-Object System.Drawing.Bitmap $i, ([int]($i.Width * $k)), ([int]($i.Height * $k)); $b.Save($env:OLY_B, [System.Drawing.Imaging.ImageFormat]::Jpeg)""", OLY_A=str(src), OLY_B=str(to), OLY_C=str(size)); return to.is_file()
    return False
def picture(id, full=False):
    """(type, bytes) of a picture he may see: the small one, made once and kept, or the original. Only pictures from his approved folders and the ones JARVIS made"""
    r = store.get(id); p = pathlib.Path((r or {}).get("path") or "-"); kind = {".png": "image/png", ".gif": "image/gif", ".webp": "image/webp", ".heic": "image/heic"}.get(p.suffix.lower(), "image/jpeg")
    if not r or r["kind"] != "file" or r["gone"] or p.suffix.lower() not in S.IMAGES or S.hidden(r): raise Refused("There is no such picture.", "bad_input")
    own = (store.home() / "sites" / "visits").resolve(); p = p.resolve(strict=True) if p.is_absolute() and p.resolve().is_relative_to(own) else tools_mac.inside(str(p))       # what a test visit saw was made here
    if full or p.stat().st_size < 60_000: return kind, p.read_bytes()
    s = p.stat(); d = store.home() / "small"; d.mkdir(exist_ok=True); to = d / (hashlib.sha256(f"{p}:{s.st_mtime_ns}:{s.st_size}".encode()).hexdigest()[:24] + ".jpg")
    if not to.is_file():
        tmp = to.with_suffix(f".{os.getpid()}.jpg")
        try: ok = shrink(p, tmp)
        except (OSError, subprocess.SubprocessError, Refused): ok = False
        if not ok: raise Refused("I cannot make a small copy of this one. Open the original.", "not_ready")
        os.replace(tmp, to)
    return "image/jpeg", to.read_bytes()
@tool("previews", "The pictures of a project: small ones first, the original only when he opens it", "Projects and coding", "read", {"project": T}, hear=[r"^(?:show|open|look at)(?: me)? (?:the |my |all )?(?:screenshots|pictures|images|photos|previews)(?: (?:of|from|in|for) (?:the |my )?(?P<project>.+?))?$"])
def previews(ctx, project=""):
    p = one("project", project) if project else context.project(); S.index(); L = [r for r in store.find("file", limit=20000, image=True, gone=True) if (not p or r.get("project") == p["id"]) and (not r["gone"] or p)][:60]
    if not L: raise Refused(f"There are no pictures in {p['title'] if p else 'your folders'}.", "not_ready")
    rows = [{"id": r["id"], "title": r["title"], "missing": not pathlib.Path(r["path"]).is_file() and not r.get("cloud"), "cloud": bool(r.get("cloud")), "mb": round((r.get("bytes") or 0) / 1e6, 1), "small": f"/api/picture?id={r['id']}", "full": f"/api/picture?id={r['id']}&full=1"} for r in L]; bad = [r for r in rows if r["missing"]]
    return {"say": f"{n_(len(rows), 'picture')}{' of ' + p['title'] if p else ''}. The small ones load first, a tap opens the original." + (f" {bad[0]['title']}{f' and {len(bad) - 1} more are' if len(bad) > 1 else ' is'} no longer in the folder; the others are fine." if bad else ""), "pictures": rows, "items": L[:12]}


# ------------------------------------------------------------------ a brief before each meeting
@tool("prep_every", "Get a brief ready before every meeting with other people, without being asked", PLAN, "write", {"hours": {"type": "integer", "minimum": 1, "maximum": 48}, "on": {"type": "boolean"}}, hear=[r"^(?:always )?(?:prepare|prep|brief|get)(?: me)?(?: ready)? before (?:every|each|all(?: my)?) (?:meetings?|appointments?|client calls?)$"])
def prep_every(ctx, hours=3, on=True): store.meta("prep", {"hours": hours, "since": time.time()} if on else None); return {"say": f"From now on a brief is ready {n_(hours, 'hour')} before every meeting with somebody in it. Say: stop preparing meetings, to end that." if on else "I no longer prepare meetings by myself."}
@tool("prep_stop", "Stop getting briefs ready by itself", PLAN, "write", {}, hear=[r"^stop (?:preparing|prepping|the briefs (?:for|before)) (?:my |the |every |all )?(?:meetings?|appointments?)$"])
def prep_stop(ctx): return prep_every(ctx, on=False)
def prep(now=None):
    """one mission for one meeting, also when two calendars bring it or bring it later; another meeting with the same title gets its own"""
    P, now = store.meta("prep"), dt.datetime.fromtimestamp(now or time.time()).astimezone(); out = []
    if not P: return out
    for e in A.between(now, now + dt.timedelta(hours=P["hours"])):
        if e["day"] or e["at"] <= now.timestamp(): continue
        ids = [e["id"], *e.get("twin", [])]; r = store.get(e["id"]); who = r.get("with") or r["client"] or re.search(r"\b(?:call|meeting|demo|kick-?off|review|interview|with)\b", e["title"], re.I)
        if who and not any(store.find("mission", limit=1, asked=f"ready:{i}:{store.get(i)['start']}") for i in ids):
            try: out.append(R.begin(e["id"], "", {"agent": "jarvis"}, "prep"))
            except Refused: continue
    return out
missions.TICKS[:] = [f for f in missions.TICKS if (f.__module__, f.__name__) not in ((__name__, "prep"), (__name__, "index_look"), (views.__name__, "tick"))] + [prep, index_look, views.tick]
