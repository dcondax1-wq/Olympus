"""One day, one inbox, one task, one search, one project. A task is one record; Home, Planner and Agency only show it.

The site's Planner keeps its list in the browser: tasks_sync ties each of its tasks to one record (key "planner:<its id>"), both ways.
A lead, call, invoice or any other record shows up here by itself when it has `follow` or `due` (a time) and is not finished."""
import concurrent.futures as cf, datetime as dt, hashlib, json, pathlib, re, time
from . import clean_mac, store, tools, tools_mac
from .tools import Refused, tool
from .tools_core import iso, one, plain, turn, when

TEXT, G = {"type": "string"}, "Projects and coding"; DAY = 86400
ROOMS = json.loads((pathlib.Path(__file__).parent / "rooms.json").read_text("utf-8")); PAGE = {r["id"]: r["file"] for r in ROOMS if r["id"] == r["room"]}
OVER = {"done", "paid", "void", "won", "lost", "cancelled", "closed", "sent", "archived", "no", "yes", "resolved", "expired"}
WATCH = {"task": ("planner", "Do it, or give it a new date"), "lead": ("agency", "Follow up"), "inquiry": ("agency", "Answer them"), "call": ("agency", "Call back"), "contact": ("agency", "Follow up"), "deal": ("agency", "Follow up"), "invoice": ("money", "Check the payment"),
         "bill": ("money", "Pay it yourself"), "draft": ("agency", "Read it and OK it"), "incident": ("trading", "Look at it"), "event": ("planner", "Be there")}


# ---- the site's own files
def site(path):
    """a data file of the Olympus pages, or None"""
    try:
        from .server import page
        code, _, b = page(path, 600); return json.loads(b) if code == 200 else None
    except (ImportError, ValueError, OSError): return None


def _end(day):
    """a day without an hour = the end of that day; anything else = no date"""
    try: return iso(dt.datetime.fromisoformat(f"{dt.date.fromisoformat(day)}T23:59"))
    except (ValueError, TypeError): return ""
def _t(s):
    try: return dt.datetime.fromisoformat(s).timestamp() if s else None
    except (ValueError, TypeError): return None
def _ago(t): h = (time.time() - t) / 3600; return "just now" if h < 1 else f"{h:.0f} h ago" if h < 48 else f"{h / 24:.0f} days ago"


def ahead():
    """the four files the day needs, asked for at the same time: opening waits once, not four times"""
    with cf.ThreadPoolExecutor(4) as x: list(x.map(site, ("business/decisions.json", "renaissance/trading_state.json", "board/board.json", "nq/data_health.json")))
def site_tasks():
    """the site's own to-do list (business/decisions.json, the one Home shows) as task records; what he ticked here stays ticked, what left the list is done"""
    d = site("business/decisions.json")
    if not d or not isinstance(d.get("todo"), list): return
    today, on, have = f"{dt.date.today()}", set(), {t["key"]: t for t in store.find("task", limit=5000, gone=True) if str(t["key"]).startswith("site:")}
    for x in d["todo"]:
        if not isinstance(x, dict) or not x.get("id") or (x.get("until") or today) < today: continue
        on.add(k := f"site:{x['id']}")
        if have.get(k, {}).get("gone"): continue
        store.put("task", {"title": x.get("what", ""), "due": _end(x.get("until")), "next": x.get("do", ""), "why": x.get("why", ""), "room": "trading", "by_when": x.get("by", ""), **({} if k in have else {"status": "open"})}, key=k, source="business/decisions.json", by="site")
    for k, t in have.items():
        if k not in on and t["status"] != "done" and not t["gone"]: store.put("task", {"status": "done"}, id=t["id"], by="site")


def trading():
    """what the site's files say about trading, each line with its age; nothing here is live unless the trading computer posted it"""
    out, p, b = [], (site("renaissance/trading_state.json") or {}).get("pause") or {}, site("board/board.json") or {}; today = f"{dt.date.today()}"
    if p.get("until", "") >= today: out.append({"title": f"Trading is off until {store.nice(dt.date.fromisoformat(p['until']), '%a %b %d, %Y')}, your decision" + (". Only the small keep-alive trades run" if p.get("keepalive") else ""), "state": "ok", "source": "renaissance/trading_state.json"})
    A = [a for a in b.get("accounts") or [] if a.get("status") == "live"]; seen = max((a.get("src_t") or 0 for a in A), default=0)
    if A: out.append({"title": f"{len(A)} accounts. The trading computer last reported {_ago(seen)}" if seen else f"{len(A)} accounts. No report from the trading computer yet", "state": "ok" if time.time() - seen < 7200 else "old", "at": seen or None, "source": "board/board.json"})
    if h := site("nq/data_health.json"): out.append({"title": "The price files are complete" if h.get("status") == "green" else f"Some price files are behind or have holes. Checked {h.get('built', 'some time ago')}", "why": h.get("say", ""), "state": {"green": "ok"}.get(h.get("status"), "look"), "at": h.get("built_t"), "source": "nq/data_health.json"})
    return out


# ---- one inbox
def _item(r, room=None, next=None, due=None, **more):
    rm, nx = WATCH.get(r["kind"], ("home", "Open it")); room = room or r.get("room") or rm; when_ = due if due is not None else r.get("follow") or r.get("due") or (r.get("start") if r["kind"] == "event" else "") or ""
    return {"id": r["id"], "kind": r["kind"], "title": r.get("title") or r.get("name") or r.get("subject") or r["kind"], "next": next or r.get("next") or nx, "why": r.get("why", ""), "owner": r.get("owner") or "you", "due": when_, "when": plain(when_).replace(", 11:59 PM", "") if _t(when_) else "", "status": r.get("status") or "open",
            "room": room, "open": "/" + PAGE.get(room, PAGE["home"]), "source": r["source"] or r["by"], "client": r["client"], "scope": r["scope"], **more}


def inbox(scope="real", room="", days=None):
    """every open thing once, the most urgent first. A follow-up that already has its own open task is shown as that task."""
    now, end = time.time(), dt.datetime.now().replace(hour=23, minute=59, second=59).timestamp(); out = []; has = set()
    for a in store.find("approval", status="waiting", limit=100): out.append((0, 0, _item(a, "jarvis", "Say yes or no", "", title=a["say"], tool=a["tool"], owner="you", scope="real")))
    for k in WATCH:
        L = store.find(k, scope=scope, limit=2000); tied = store.ties(r["id"] for r in L if (r.get("status") or "open") not in OVER) if k == "task" else {}
        for r in L:
            if (r.get("status") or "open") in OVER or r["id"] in has or k == "event" and r.get("status") == "stopped": continue
            i = _item(r); t = _t(i["due"]); ready = k == "draft" and r.get("status") in ("ready", "waiting")
            if k == "task": has |= tied.get(r["id"], set())
            elif k == "event":
                if not t or not (_t(r.get("end")) or t + 3600) > now or t > (end if days is None else now + days * DAY): continue
            elif not t and not ready and not (k == "incident") and not (k == "inquiry"): continue
            if days is not None and t and t > now + days * DAY: continue
            late = bool(t and t < now and k != "event"); today = bool(t and t <= end); i["late"] = late; o = turn(r) if k == "task" else 1; i["order"] = ("first", "", "later")[o]
            out.append((.5 if o == 0 else 7 if o == 2 else 1 if late else 2 if k in ("incident", "inquiry") else 3 if today else 4 if ready or i["status"] == "doing" else 5 if t else 6, t or 9e12, i))
    out = [(a, b, i) for a, b, i in out if i["scope"] == scope and (not room or i["room"] == room)]; return [{**i, "today": rank <= 4} for rank, _, i in sorted(out, key=lambda x: (x[0], x[1], x[2]["title"]))]


@tool("today", "Show what matters today", "Planning", "read", {}, hear=[r"what(?:'s| is| matters| do i have)(?! (?:the )?(?:weather|forecast|date|day|news|temperature|time)\b).{0,12} today", r"my day\b"])
def today(ctx):
    ahead(); site_tasks(); I = inbox(); T = [i for i in I if i["today"] and i["kind"] != "event"]; E = [i for i in I if i["kind"] == "event"]; P = [_card(p) for p in store.find("project", scope="real", limit=50) if p.get("status", "active") == "active"]
    late = sum(bool(i.get("late")) for i in T); say = f"{len(T)} thing{'s' * (len(T) != 1)} for today" + (f", {late} late" if late else "") + "." if T else "Nothing is due today."; L = [i["title"] for i in I if i["kind"] == "task" and not i["today"]]
    if L and not T: say = f"{len(L)} open, none with a date for today: {'; '.join(L[:4])}{f' and {len(L) - 4} more' if len(L) > 4 else ''}."
    return {"say": (say[:-1] + f", first: {T[0]['title']}." if T and L else say) + ((f" First: {T[0]['title']}." if not L else "") + (f" Also open, no date for today: {'; '.join(L[:3])}{f' and {len(L) - 3} more' if len(L) > 3 else ''}." if L else "") if T else f" Next: {I[0]['title']}." if I and not L else ""), "items": T, "events": E, "later": [i for i in I if not i["today"] and i["kind"] != "event"][:12], "trading": trading(), "projects": P[:6], "open": len(I)}


@tool("inbox", "Show everything that waits for you", "Planning", "read", {"room": TEXT, "days": {"type": "integer", "minimum": 1, "maximum": 365}}, hear=[r"my inbox", r"what(?:'s| is) waiting(?! (?:for|on) me)"])
def inbox_(ctx, room="", days=None): I = inbox(room=room, days=days); return {"say": f"{len(I)} open." + (f" First: {I[0]['title']}." if I else ""), "items": I}


@tool("task_set", "Change a task: date, next step, room or status", "Planning", "write", {"task": TEXT, "title": TEXT, "due": TEXT, "next": TEXT, "why": TEXT, "room": {**TEXT, "enum": list(PAGE)}, "status": {**TEXT, "enum": ["open", "doing", "done"]}}, need=["task"], hear=[r"move (?P<task>.+?) to (?P<due>(?:today|tomorrow|next|in |on |mon|tue|wed|thu|fri|sat|sun|\d).*)"])
def task_set(ctx, task, due=None, **f):
    r = one("task", task); d = {k: v for k, v in f.items() if v is not None}
    if due is not None:
        x = when(due)
        if due and not x: raise Refused("I did not understand the time.", "bad_input")
        if x and r.get("ring") and r.get("due") and not re.search(r"\d ?(am|pm)|\d:\d\d|\bat \d|o'?clock|morning|noon|evening|night|\bin \d+ (min|hour)", due.lower()): old = dt.datetime.fromisoformat(r["due"]); x = x.replace(hour=old.hour, minute=old.minute); due = f"{x:%Y-%m-%d %H:%M}"                    # a reminder that moves to another day keeps its hour
        d["due"] = _end(f"{x:%Y-%m-%d}") if x and not re.search(r"\d ?(am|pm)|\d:\d\d|\bat \d|morning|noon|evening|night|\bin \d+ (min|hour)", due.lower()) else iso(x)
    r = store.put("task", d, id=r["id"], by="owner"); return {"say": f"Saved: {r['title']}" + (f", {plain(r['due']).replace(', 11:59 PM', '')}." if r.get("due") else "."), "task": r}


# ---- the Planner's list and the records are one list
DEPT = {"trading": "trading", "mercury": "agency", "business": "agency", "money": "money", "personal": "personal", "fitness": "personal"}; BACK = {"trading": "trading", "agency": "business", "money": "money", "personal": "personal"}
def _planner(r):
    """a record the way the Planner writes it"""
    m = re.match(r"(\d{4}-\d\d-\d\d)(?:T(\d\d:\d\d))?", r.get("due") or ""); return {"text": r.get("title", "")[:200], "done": r.get("status") == "done", "due": m[1] if m else "", "time": m[2] if m and m[2] and m[2] != "23:59" else ""}


PLANNER = set("id text done doneAt created due time prio dept tags ctx est actual project goal deps recur checklist status stage energy note waitFor block top prev history unknown".split())
@tool("tasks_sync", "Make the Planner's list and Olympus' list one list", "Planning", "write", {"tasks": {"type": "array"}, "had": {"type": "array"}}, need=["tasks"])
def tasks_sync(ctx, tasks, had=()):
    """tasks: the Planner's own list; had: the ids this browser held after the last sync (one of those missing now = he deleted it there).
    Per field: whoever changed it since the last sync wins, the Planner on a tie. Returns only what the browser has to change."""
    out, gone, ids, named = [], [], [], {}; site_tasks()
    with store.db():
        R = {r["pid"]: r for r in store.find("task", scope="real", limit=5000, gone=True) if r.get("pid")}; seen = set()
        for n, t in enumerate(tasks[:2000]):
            pid = str(t.get("id") or "")[:40] if isinstance(t, dict) else ""
            if not pid and isinstance(t, dict) and t.get("text"):                                            # a list from an older Planner: the same task gets the same id every time, and the browser writes it down
                pid = "old" + hashlib.sha256(f"{t['text']}|{t.get('created') or ''}".encode()).hexdigest()[:12]
                while pid in seen: pid += "b"
                named[str(n)] = pid
            if not pid or not t.get("text") or pid in seen: continue
            seen.add(pid); p = {"text": str(t["text"])[:200], "done": t.get("done") is True, "due": t["due"] if _end(t.get("due")) else "", "time": t["time"] if re.fullmatch(r"[0-2]\d:[0-5]\d", str(t.get("time") or "")) else ""}; r = R.get(pid)
            if r and r["gone"]: gone.append(pid); continue
            was = (r or {}).get("synced") or {}; c = _planner(r) if r else p; new = {k: p[k] if p[k] != was.get(k, p[k]) else c[k] for k in p}
            if not r and p["done"]: continue                    # his finished history stays in the Planner
            d = {"title": new["text"], "status": "done" if new["done"] else r["status"] if r and r["status"] != "done" else "doing" if t.get("stage") == "doing" else "open", "due": iso(dt.datetime.fromisoformat(f"{new['due']}T{new['time'] or '23:59'}")) if new["due"] else "", "pid": pid, "synced": new}
            if x := {str(k)[:40]: v[:300] if isinstance(v, str) else v for k, v in t.items() if k not in PLANNER and isinstance(v, (str, int, float, bool)) and v != ""}: d["unknown"] = dict(list(x.items())[:12])           # fields nobody here knows (any more) are kept, not dropped
            if not r: d.update(why=str(t.get("note") or "")[:300], room=DEPT.get(t.get("dept"), "planner"))
            store.put("task", d, id=r and r["id"], key=None if r else f"planner:{pid}", source="Planner", by="owner" if new != c or not r else r["by"], keep=new != c); ids.append(pid)
            if new != p: out.append({"id": pid, **new})
        for r in store.find("task", scope="real", limit=5000):
            pid = r.get("pid")
            if pid in seen: continue
            if pid and pid in had and not r["status"] == "done": store.drop(r["id"]); continue
            if r.get("status") == "done": continue
            pid = pid or re.sub(r"[^\w-]", "", r["id"])[:40]; new = _planner(r); store.put("task", {"pid": pid, "synced": new}, id=r["id"], by=r["by"], keep=False); out.append({"id": pid, **new, "note": r.get("next") or r.get("why") or "", "dept": BACK.get(r.get("room"), ""), "new": True}); ids.append(pid)
    return {"say": f"{len(ids)} open tasks, one list." if ids else "No open tasks.", "change": out, "remove": gone, "have": ids, "named": named}


# ---- one search
@tool("find_all", "Search people, projects, tasks, files, missions and pages", "Missions and memory", "read", {"q": TEXT, "kind": TEXT, "client": TEXT, "scope": {**TEXT, "enum": list(store.SCOPES)}}, need=["q"], hear=[r"^where is (?P<q>.+?)$", r"search everything for (?P<q>.+)"])
def find_all(ctx, q, kind=None, client=None, scope="real"):
    """client: only what belongs to that client (and no page of the site)"""
    W = re.findall(r"\w+", q.lower()); hit = lambda s: all(any(x.startswith(w) for x in re.findall(r"\w+", s.lower())) for w in W); out = []
    if not W: raise Refused("Type a word to look for.", "bad_input")
    for r in store.find(kind, q, scope=scope, client=client, limit=200):
        if r["kind"] in ("chat", "approval"): continue
        i = _item(r); out.append((0 if hit(i["title"]) else 2, -r["at"], {k: i[k] for k in ("id", "kind", "title", "source", "client", "room", "status")} | {"date": time.strftime("%Y-%m-%d", time.localtime(r["at"])), "open": r.get("link") or r.get("url") or i["open"], "record": f"/api/record/{r['id']}"}))
    if client is None and kind in (None, "page"):
        out += [(1 if hit(p["name"]) else 3, 0, {"id": p["id"], "kind": "page", "title": p["name"], "say": p["purpose"], "source": "Olympus", "client": "", "room": p["room"], "date": "", "open": "/" + p["file"]}) for p in ROOMS if not p.get("hidden") and hit(f"{p['name']} {p['purpose']} {p['room']}")]
    R = [x for *_, x in sorted(out, key=lambda x: x[:2])][:60]; return {"say": f"{len(R)} found." if R else f"Nothing found for {q}.", "items": R}


# ---- one project
def _slug(s): return re.sub(r"\W+", "-", s.lower()).strip("-")
def _near(p):
    """what is tied to a project; a record of another client never comes along"""
    L = store.linked(p["id"]); return [r for r in L if r["scope"] == p["scope"] and (not r["client"] or r["client"] == p["client"])], len(L)
def _card(p): N = _near(p)[0]; T = [t for t in N if t["kind"] == "task" and t["status"] != "done"]; return {"id": p["id"], "title": p["title"], "next": p.get("next") or (T[0]["title"] if T else ""), "room": p.get("room", "home"), "client": p["client"], "status": p.get("status", "active"), "open_tasks": len(T), "at": max([p["at"], *(r["at"] for r in N)])}


@tool("project_save", "Save a project: folder, code, links and the next step", G, "write", {"title": TEXT, "about": TEXT, "owner": TEXT, "folder": TEXT, "code": TEXT, "links": {"type": "array"}, "next": TEXT, "room": {**TEXT, "enum": list(PAGE)}, "client": TEXT, "status": {**TEXT, "enum": ["active", "paused", "done", "archived"]}}, need=["title"], hear=[r"^(?:please )?(?:start|new|create) (?:a )?(?:new )?project(?: called|:)? (?P<title>.+)"])
def project_save(ctx, title, client="", links=None, **f):
    for l in links or []:
        if not isinstance(l, dict) or not re.match(r"(https?://|/)\S+$", str(l.get("url"))): raise Refused("A link needs a name and an address that starts with https://", "bad_input")
    if f.get("folder"): f["folder"] = str(pathlib.Path(f["folder"]).expanduser())
    old = next(iter(x for x in store.find("project", client=client, scope="real", limit=500) if x["key"] == _slug(title)), None)
    if links is not None: f["links"] = [*[l for l in (old or {}).get("links", []) if l["url"] not in [x["url"] for x in links]], *[{"name": l.get("name") or l["url"], "url": l["url"]} for l in links]]
    p = store.put("project", {"title": title, **({} if old else {"status": "active"}), **{k: v for k, v in f.items() if v is not None}}, key=_slug(title), client=client, by="owner"); return {"say": f"Saved: {title}.", "project": p}


@tool("project_add", "Add a decision, note, task, file or saved record to a project", G, "write", {"project": TEXT, "kind": {**TEXT, "enum": ["decision", "note", "task", "file"]}, "title": TEXT, "why": TEXT, "due": TEXT, "path": TEXT, "id": TEXT}, need=["project"], hear=[r"(?:we )?decided (?P<title>.+?) for (?P<project>.+)"])
def project_add(ctx, project, kind="decision", title="", why="", due="", path="", id=""):
    if kind == "decision": title = re.sub(r"^(?:to|on|that) (\w)", lambda m: m[1].upper(), title)
    try: p = one("project", project)
    except Refused:
        from . import context
        if kind != "decision" or not title or id: raise
        p, title = context.project(), f"{title} for {project}"                                                             # "we decided to use green for the button": the button is no project
        if not p: r = store.put("decision", {"title": title, "why": why}, by=ctx["agent"], source=ctx["mission"] or "said"); return {"say": f"Kept as decided: {title}.", "record": r}
    if id:
        r = store.get(id)
        if not r or r["gone"]: raise Refused("I cannot find that record.", "bad_input")
        if r["client"] and r["client"] != p["client"]: raise Refused("That belongs to another client. I keep them apart.", "denied")
    elif kind == "file":
        f = pathlib.Path(path).expanduser().resolve()
        if not f.is_file() or not any(clean_mac._inside(f, a) for a in _roots()): raise Refused("Pick a file inside a folder you approved.", "bad_input")
        r = store.put("file", {"title": title or f.name, "path": str(f)}, key=str(f), client=p["client"], by=ctx["agent"])
    elif not title: raise Refused("Say what to add.", "bad_input")
    else: r = store.put(kind, {"title": title, "why": why, **({"status": "open", "due": iso(when(due)), "room": p.get("room", "planner")} if kind == "task" else {})}, client=p["client"], by=ctx["agent"], source=ctx["mission"] or "said")
    store.link(r["id"], p["id"], "in"); return {"say": f"Added to {p['title']}: {r.get('title') or r.get('name') or r['kind']}.", "record": r}


def _roots(): return [a.resolve() for a in [*clean_mac.approved(), *tools_mac.roots()]]      # the clean-up's folders and the ones he opened to JARVIS (the only kind on a PC)
def _recent(p):
    """the 8 newest files of the project's folder, only inside a folder he approved"""
    f = pathlib.Path(p.get("folder") or "/nowhere")
    if not f.is_dir() or not any(clean_mac._inside(f.resolve(), a) for a in _roots()): return []
    return [{"title": q.name, "path": str(q), "at": s.st_mtime, "when": _ago(s.st_mtime)} for q, s in sorted(((q, s) for q, s, why, _ in clean_mac._walk(f.resolve(), cap=20_000) if not why), key=lambda x: -x[1].st_mtime)[:8]]


@tool("project_ready", "Get me ready for a project (no name = the last one)", G, "write", {"project": TEXT}, hear=[r"^get me ready for (?:the |this )?(?:project )?(?P<project>.+?)$", r"(?:resume|back to) (?:my |the )?(?:last )?project"])
def project_ready(ctx, project=""):
    project = "" if project.lower().strip() in ("this project", "project", "this") else project
    if not (q := project or store.meta("project_now")): raise Refused("Which project?", "bad_input")
    p = one("project", q); store.meta("project_now", p["id"]); N, total = _near(p); by = lambda *k: sorted((r for r in N if r["kind"] in k), key=lambda r: -r["at"]); T = [_item(t) for t in by("task") if t["status"] != "done"]; T.sort(key=lambda t: _t(t["due"]) or 9e12)
    D = by("decision")[:5]; first = p.get("next") or (T[0]["title"] if T else ""); files = _recent(p)
    say = f"{p['title']}: " + (f"next is {first}. " if first else "no next step yet. ") + f"{len(T)} open task{'s' * (len(T) != 1)}." + (f" Last decision: {D[0].get('title')}." if D else "") + (f" {total - len(N)} record{'s' * (total - len(N) != 1)} of another client left out." if total > len(N) else "")
    return {"say": say, "project": p, "next": first, "tasks": T, "decisions": D, "files": files, "saved_files": by("file"), "events": [_item(e) for e in by("event") if (_t(e.get("start")) or 0) > time.time() - DAY], "threads": by("inquiry", "call", "draft", "lead", "contact", "deal"), "money": by("invoice", "bill"), "notes": by("note", "memory")[:5], "focus": {"minutes": 50, "on": first or p["title"]}}


# ---- the weekly look
@tool("week_tidy", "Show what needs tidying this week", "Planning", "read", {}, hear=[r"(?:weekly|week).{0,10}(?:tidy|review|clean)"])
def week_tidy(ctx):
    now, out = time.time(), []; real = lambda k: store.find(k, scope="real", limit=2000)
    def add(what, items, fix, room="home"):
        if items: out.append({"title": what, "count": len(items), "items": items[:8], "fix": fix, "room": room, "open": "/" + PAGE[room]})
    name = lambda r: r.get("title") or r.get("name") or r.get("provider") or r["kind"]; opened = lambda r: (r.get("status") or "open") not in OVER
    add("Projects nobody touched for 3 weeks", [c["title"] for c in map(_card, (p for p in real("project") if p.get("status", "active") == "active")) if now - c["at"] > 21 * DAY], "Give each a next step, or pause it.")
    add("Tasks more than a week late", [name(t) for t in real("task") if opened(t) and now - (_t(t.get("due")) or now) > 7 * DAY], "Give each a new date, or drop it.", "planner")
    add("People still waiting for an answer", [name(r) for k in ("inquiry", "lead") for r in real(k) if r.get("status") in (("new", "open") if k == "inquiry" else ("replied",)) and now - r["at"] > 2 * DAY], "Answer the oldest first.", "agency")
    add("Things you have not said yes or no to for 2 days", [a["say"] for a in store.find("approval", status="waiting") if now - a["made"] > 2 * DAY], "Say yes or no.", "jarvis")
    add("Connections that need you", [name(c) for c in real("connection") if c.get("status") in ("needs sign-in", "expired", "error")], "Sign in again, or disconnect.", "jarvis")
    add("Renewals in the next 45 days", [f"{name(r)}: {str(r['renews'])[:10]}" for k in ("account", "site", "connection", "bill", "asset") for r in real(k) if r.get("renews") and 0 <= (_t(str(r["renews"])) or 0) - now + DAY < 46 * DAY], "Keep it or cancel it before that day.", "money")
    same = {}
    for c in real("contact"):
        for v in {str(c.get("email") or "").lower().strip(), re.sub(r"\D", "", str(c.get("phone") or ""))[-10:]} - {""}: same.setdefault((c["client"], v), set()).add(c["id"])
    add("People saved twice", sorted({" and ".join(sorted(name(store.get(i)) for i in s)) for s in same.values() if len(s) > 1}), "Open both and keep one.", "agency")
    L = [l for l in store.logs(limit=2000) if now - l["at"] < 7 * DAY]; bad, ran = {}, {}
    for l in L: n = l["data"].get("tool"); d = bad if l["level"] in ("warn", "error") and l["data"].get("kind") == "failed" else ran; d.update({n: d.get(n, 0) + 1}) if n else None
    add("Tools that failed this week", [f"{tools.TOOLS.get(n, {}).get('say', n)}: {c} time{'s' * (c > 1)}" for n, c in sorted(bad.items(), key=lambda x: -x[1])], "Open the activity log.", "jarvis")
    asked = {}
    for a in store.find("approval", limit=500):
        if now - a["made"] < 7 * DAY: asked[a["say"]] = asked.get(a["say"], 0) + 1
    add("What stopped to ask you most", [f"{s}: {c} times" for s, c in sorted(asked.items(), key=lambda x: -x[1]) if c > 2], "Do these in one go next time.", "jarvis")
    if clean_mac.approved():
        F = clean_mac.look(20)["folders"]; add("Loose files in your folders", [f"{pathlib.Path(f['folder']).name}: {f['loose']} loose, {f['screenshots']} screenshots, {f['installers']} installers, {clean_mac._mb(f['size'])}" for f in F if f["loose"] > 15], "Make a clean-up preview.")
        add("Clean-ups you can still undo", [f"{r['name']}: {r['moved']} files" for r in clean_mac.runs() if r["moved"] and now - r["made"] < 30 * DAY], "Nothing to do. Undo is one tap.")
    top = [f"{tools.TOOLS.get(n, {}).get('say', n)}: {c}" for n, c in sorted(ran.items(), key=lambda x: -x[1])[:5]]
    return {"say": f"{len(out)} thing{'s' * (len(out) != 1)} to tidy." + (f" First: {out[0]['title'].lower()}." if out else " All in order."), "items": out, "did_most": top}
