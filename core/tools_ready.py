"""Get me ready: for work, for a meeting, where I left off, the last proposal and what changed. Each looks in his own records, says where it is from, prepares, and leaves the last word to him.
What blocks a launch, free hours, recaps and going back to a talk: core/tools_next.py."""
import datetime as dt, difflib, pathlib, re, time
from . import context, missions, planner, search as S, store, tools, tools_accounts as A, tools_day as D, tools_mac, tools_org as O, when as clock
from .context import one
from .tools import Refused, tool

T = {"type": "string"}; PLAN, PROJ, ME = "Planning", "Projects and coding", "Missions and memory"
ts = lambda s: dt.datetime.fromisoformat(s).timestamp() if s else 0
line = lambda s: str(s or "").split("\n")[0]
def opened(r): from .tools_commands import opened as f; return {k: v for k, v in f(r).items() if k == "open"}


# ------------------------------------------------------------------ ready for work
@tool("ready_work", "Get ready for work: your day, FRIDAY and EDITH, the next thing, its room and a timer", ME, "write", {"minutes": {"type": "integer", "minimum": 5, "maximum": 240}}, hear=[r"^get me ready(?: for (?:work|the day|today|my day))?(?: with (?P<minutes>\d+) minutes?)?$", r"^(?:let's|lets) (?:start|begin)(?: work| the day)?$", r"^(?:start|begin) (?:my|the) (?:work ?)?day$"])
def ready_work(ctx, minutes=None):
    n = minutes or store.meta("focus.minutes") or 25; st = missions.step
    m = missions.start("Ready for work", [st("day", "today", say="Read your calendar and your tasks", may=True), st("friday", "friday_brief", say="Ask FRIDAY how trading is", by="friday", may=True), st("edith", "edith_brief", say="Ask EDITH how the agency is", by="edith", may=True), st("next", "ready_next", {}, ["day", "friday", "edith"], any=True, say="Choose what comes first and open its room"), st("timer", "focus_start", {"minutes": n, "title": "$next.title"}, ["next"], any=True, say=f"Start {n} minutes", may=True)], ctx["agent"], goal="Get me ready for work", source="said", plain=True)
    return planner.follow(m["id"], 5, 12)


@tool("ready_next", "Choose the one thing to do first, from the day and what the others said", ME, "read")
def ready_next(ctx):
    m = store.get(ctx["mission"] or "") or {"steps": []}; out = {s["id"]: s for s in m["steps"]}; day = (out.get("day") or {}).get("out") or tools.call("today", {}, ctx["agent"]); I = [i for i in day.get("items") or [] if i["kind"] != "event"] or day.get("later") or []; now = time.time()
    try: note = A._need_calendar()
    except Refused: note = " Your calendar is not connected, so I cannot see meetings."
    E = [e for e in A.between(A._now(), A._now() + dt.timedelta(hours=14)) if not e["day"] and e["at"] > now]; meet = E[0] if E else None; soon = meet and meet["at"] - now < 3600
    bad = next(iter(store.find("incident", scope="real", status="open", severity="critical", limit=1)), None); T_ = sorted(I, key=lambda i: (not i.get("late"), ts(i["due"]) if i.get("due") else 9e12))
    top = O._item(bad) if bad else {"title": f"Get ready for {meet['title']}", "room": "planner", "id": meet["id"], "kind": "event"} if soon else T_[0] if T_ else None; room = (top or {}).get("room") or "home"
    who = [f"{s.upper()}: {line(out[s]['out']['say'])}" if out[s]["status"] == "done" else f"{s.upper()} gave no answer: {line(out[s].get('why'))}" for s in ("friday", "edith") if s in out and out[s]["status"] in ("done", "failed", "skipped")]
    why = "it is urgent" if bad else "it is in less than an hour" if soon else "it is late" if top and top.get("late") else f"it is due {top['when']}" if top and top.get("when") else "it is the oldest open thing"
    say = (f"First: {top['title']}, because {why}." if top else "Nothing is open. A good moment for something new.") + (f" Next appointment: {meet['title']}, {clock.say(meet['at']).split(', ')[1]}." if meet and not soon else "") + (" " + " ".join(who) if who else "") + note
    return {"say": say, "answer": say, "title": (top or {}).get("title", "First thing"), "first": top, "open": "/" + O.PAGE.get(room, O.PAGE["home"]), "room": room, "items": [x for x in (store.get((top or {}).get("id") or ""), store.get(meet["id"]) if meet else None) if x], "calendar": "not connected" not in note}


# ------------------------------------------------------------------ ready for a meeting
def meeting(words="", who=""):
    """the appointment he means and the person in it -> (event, contact or None). Two people with one name = one question"""
    e = store.get(words) if missions.ID.fullmatch(words or "") else D.event(re.sub(r"\b(?:next|client|sales|call|meeting|appointment|my|the)\b", " ", words or "").strip())
    if not e and words and (x := next((x for x in sorted(store.find("event", scope="real", limit=2000), key=lambda x: str(x.get("start"))) if x.get("status") == "cancelled" and str(x.get("start")) > A._iso(time.time()) and set(context.words(words)) & set(context.words(f"{x['title']} {' '.join(x.get('with') or [])}"))), None)): raise Refused(f"{x['title']} was cancelled, so there is nothing to prepare. It was planned for {clock.say(dt.datetime.fromisoformat(x['start']))}.", "denied")
    if not e: raise Refused(f"I see no appointment ahead{' about ' + words if words else ''}.", "bad_input")
    r = store.get(e["id"]); C_ = store.find("contact", scope="real", limit=10000)
    if who: return r, store.get(who)
    first = lambda c: c.get("name", "-").split(" ")[0]; L = [c for c in C_ if D.about(r, c)] or [c for c in C_ if any(w.lower() == first(c).lower() for w in r.get("with") or [])] or [c for c in C_ if re.search(rf"\b{re.escape(first(c))}\b", r["title"], re.I)] or [c for c in C_ if r["client"] and c["client"] == r["client"]]
    if r["client"]: L = [c for c in L if c["client"] == r["client"]] or L
    if len({c["client"] for c in L}) > 1: context.which(f"{first(L[0])} is that with", L, "who")
    return r, (L[0] if L else None)


def papers(c, e=None):
    """what there is about this client, newest first, by kind; another client's things never come along"""
    K = ("brief", "call", "thread", "task", "draft", "file", "decision", "note")
    if not c or not c["client"]: return {k: [] for k in K}
    S.index(); L = [r for r in store.find(None, client=c["client"], scope="real", limit=3000) if not S.hidden(r)]; g = {k: sorted((r for r in L if r["kind"] == k), key=S.day, reverse=True) for k in K}
    g["task"] = [t for t in g["task"] if t["status"] != "done"]; g["brief"] = [b for b in g["brief"] if not e or b["source"] == e["id"]]; return g


@tool("next_call", "Find your next call and the paper for it, and show both before opening", PLAN, "read", {"what": T, "who": T}, hear=[r"^(?:find|show|what is|what's|when is)(?: me)? my next (?P<what>(?:client |sales )?(?:call|meeting|appointment))(?:,? and (?:open|show|get|find)(?: me)? (?:the|its|my) (?:brief(?:ing)?|notes|file|paper|document))?$"])
def next_call(ctx, what="", who=""):
    e, c = meeting("", who); g = papers(c, e); doc = next((x for k in ("brief", "file", "draft") for x in g[k] if not x.get("cloud") and not x.get("image")), None); head = context.label(e) + (f", with {D.full(c)}" if c and c["name"] not in (e.get("with") or []) else "")
    if not doc: return {"say": f"{head}. There is no paper for it yet. Shall I write a brief?", "items": [e], "event": e, "document": None, "ask": {"tool": "meeting_ready", "args": {"event": e["id"], **({"who": c["id"]} if c else {})}, "yes": {}}}
    return {"say": f"{head}. The paper for it: {missions.name(doc)}, {dt.date.fromtimestamp(S.day(doc)):%b %d}. Shall I open it?", "items": [e, doc], "event": e, "document": doc, "ask": {"tool": "thing_open", "args": {"what": doc["id"]}, "yes": {}}}


@tool("client_update", "What EDITH knows about one client: work, website, money, open promises", "Agency", "read", {"client": T}, need=["client"], hear=[r"^(?:how is|how's|status of|update on) (?:the |my )?client (?P<client>.+?)$"])
def client_update(ctx, client):
    c = one("contact", client, "client"); g = papers(c); L = store.find(None, client=c["client"], scope="real", limit=2000) if c["client"] else [c]; pick = lambda *k: next((r for r in L if r["kind"] in k), None); site, deal = pick("site"), pick("deal", "lead"); bill = [r for r in L if r["kind"] == "invoice" and r.get("status") not in ("paid", "void")]; n = lambda k, w: f"{k} {w}{'s' * (k != 1)}"
    bits = [f"Website: {site.get('state') or site.get('status') or 'started'}" if site else "", f"Deal: {deal.get('status')}" if deal and deal.get("status") else "", f"{n(len(g['task']), 'open task')}: {g['task'][0]['title']}" if g["task"] else "", n(len(bill), "open invoice") if bill else "", f"Decided: {g['decision'][0]['title']}" if g["decision"] else ""]
    return {"say": f"{D.full(c)}. {'. '.join(b for b in bits if b) or 'Nothing is open'}.", "items": [x for x in (c, site, deal, *g["task"][:3], *bill[:2]) if x]}


@tool("meeting_brief", "Write the one-page brief for a meeting, each line with its source", PLAN, "write", {"event": T, "who": T, "edith": T}, need=["event"])
def meeting_brief(ctx, event, who="", edith=""):
    from .tools_memory import about, promises
    e, c = meeting(event, who); g = papers(c); P = [p for p in promises(c) if p["sure"] and p["status"] == "open"] if c else []; src = lambda r: f"[{r['kind']}: {missions.name(r)[:60]}]"; doc = max((x for x in g["file"] + g["draft"] if re.search(r"proposal|scope|quote|offer", missions.name(x), re.I)), key=lambda x: (_ver(x), S.day(x)), default=None)
    L = [f"# {e['title']}", f"{context.label(e)}. With {D.full(c) if c else ', '.join(e.get('with') or []) or 'nobody named'}.", "", "## Last talks", *([f"- {line(S.body(x))[:240]} {src(x)}" for x in g["call"][:3] + g["thread"][:2]] or ["- No earlier talk is written down."]),
         *(["", "## What you told me", *[f"- {m['text'].rstrip('.')}.{'' if m['sure'] else ' (There are two people named ' + c['name'].split()[0] + ': you did not say which.)'} [memory]" for m in M[:4]]] if (M := about(c) if c else []) else []),
         "", "## What you promised", *([f"- {p['title'].rstrip('.')}{' (due ' + O.plain(p['due']) + ')' if p['due'] else ''} [{p['source']}]" for p in P[:5]] or ["- Nothing open."]), "", "## Decided", *([f"- {d['title']}: {d.get('why', '')} {src(d)}" for d in g["decision"][:4]] or ["- Nothing yet."]),
         "", "## Notes and files", *([f"- {line(S.body(x))[:160] or missions.name(x)} {src(x)}" for x in g["note"][:3] + g["file"][:4]] or ["- None."]), *([f"- The newest offer: {missions.name(doc)}"] if doc else []), "", "## EDITH", f"- {edith or 'No update.'}", "", "## Ask", "- What has to be true for this to be a good result?", *([f"- Is \"{P[0]['title'].rstrip('.')}\" still what they want first?"] if P else [])]
    b = store.put("brief", {"title": f"Brief: {e['title']}", "text": "\n".join(L), "event": e["id"], "type": "meeting"}, key=f"meeting:{e['id']}", client=(c or e)["client"], by=ctx["agent"], source=e["id"]); store.link(b["id"], e["id"], "about")
    say = f"{context.label(e)}. " + (f"Last time: {line(S.body(g['call'][0]))[:160]} " if g["call"] else "") + (f"You promised: {P[0]['title'].rstrip('.')}. " if P else "") + "The brief is open."; return {"say": say, "answer": say, "record": b, "text": b["text"], "open": "/" + O.PAGE["planner"], "items": [b, e, *([doc] if doc else [])]}


@tool("meeting_ready", "Get ready for a meeting: earlier talks, EDITH's update, one preparation task, a brief and a timer", PLAN, "write", {"event": T, "who": T, "project": T}, hear=[r"^get me ready for (?:the |my |a )?next (?:client |sales )?(?:meeting|appointment|client call)(?: with (?P<event>.+?))?$", r"^(?:prepare|prep)(?: me)?(?: for)? (?:the |my )(?:next )?(?:client )?(?:meeting|appointment)(?: with (?P<event>.+?))?$", r"^get me ready for (?:the |my )(?P<event>.+?) (?:meeting|appointment)$"])
def meeting_ready(ctx, event="", who="", project=""):
    if not project:
        try: meeting(event, who)
        except Refused as e:                               # no calendar, or nothing in it: then he says which project it is about, and the rest works the same
            L = [p for p in store.find("project", scope="real", limit=50) if p.get("status", "active") == "active"]
            if e.kind == "which" or event or not L: raise
            context.which("project", L, "project", "I have not read a calendar yet, so I cannot see your next meeting. Which project is it about?" if not A._seen() else "I see no appointment ahead. Which project is it about?")
    m = begin(one("project", project)["id"] if project else event, who, ctx); r = planner.follow(m["id"], len(m["steps"]), 10); return {**r, **({"open": "/" + O.PAGE["planner"]} if store.get(m["id"])["status"] == "done" else {})}
def begin(event, who, ctx, source="said"):
    e, c = meeting(event, who); st = missions.step; day = e.get("start") or f"{dt.date.today()}"; n = store.meta("focus.minutes") or 25; left = int((ts(e["start"]) - time.time()) / 60) - 5 if len(e.get("start") or "") > 10 else 999
    L = [*([st("edith", "client_update", {"client": c["id"]}, say=f"Ask EDITH about {D.full(c)}", by="edith", may=True)] if c else []), st("task", "task_add", {"title": f"Prepare for {e['title']}", "due": e.get("start") or "", "why": "From the brief for this meeting", "room": "planner"}, say="Put one preparation task on your list"), st("brief", "meeting_brief", {"event": e["id"], **({"who": c["id"], "edith": "$edith.say"} if c else {})}, ["edith", "task"] if c else ["task"], any=True, say="Write the brief and open it"),
         *([st("timer", "focus_start", {"minutes": min(n, left), "title": f"Prepare for {e['title']}"[:120]}, ["brief"], say=f"Start {min(n, left)} minutes to prepare", may=True)] if source == "said" and left >= 5 else [])]
    return missions.start(f"Ready for {e['title']}", L, ctx["agent"], goal=f"Get ready for {context.label(e)}", key=f"ready:{e['id']}:{day}", source=source, client=(c or e)["client"], plain=True)


# ------------------------------------------------------------------ where I left off
@tool("pick_up", "Go back to where you left off: project, draft, files, timer, unfinished missions, and what changed since", PROJ, "read", {}, hear=[r"^(?:pick up|start|continue|go on|carry on|begin) (?:from )?where (?:i|we) (?:left off|stopped|were)$", r"^where (?:was i|were we|did i stop|did we stop)$", r"^(?:bring|take) me back(?: to where i was)?$"])
def pick_up(ctx):
    ask = re.compile(r"left off|where was i|where were we|take me back", re.I); H = [c for c in store.find("chat", limit=200) if not ask.search(c["text"])]; last = H[0] if H else None; since = max(last["made"] if last else 0, store.meta("seen.at") or 0) or time.time() - 86400
    p = context.project() or next((q for c in H if c.get("project") and (q := store.get(c["project"]))), None); near = O._near(p)[0] if p else []; S.index(); mine = lambda r: not p or not r["client"] or r["client"] == p["client"]; things = [r for x in (last or {}).get("things") or [] if (r := store.get(x.get("id") or ""))]
    gone = list({r["id"]: r for r in [*near, *things, *(store.find("file", client=p["client"], indexed=True, gone=True, limit=3000) if p and p["client"] else [])] if r.get("path") and not r.get("cloud") and not pathlib.Path(r["path"]).exists()}.values()); D_ = sorted((d for d in store.find("draft", scope="real", limit=300) if mine(d) and d.get("status") not in O.OVER), key=lambda d: -d["at"]); draft = D_[0] if D_ else None
    M = [m for m in store.find("mission", scope="real", limit=200) if m["status"] in missions.OPEN + ("paused", "preview") and m["source"] != "schedule"]; f = tools_mac.focus() or next((e for e in store.find("event", what="focus", limit=1) if e["status"] == "stopped" and time.time() - e["at"] < 43200), None); left = max(0, round((f["ends"] - time.time()) / 60)) if f and f["status"] == "running" else 0
    new = [r for r in store.find(None, scope="real", limit=400) if r["at"] > since + 1 and r["by"] != "owner" and r["kind"] not in ("chat", "approval", "schedule", "watch", "connection") and r.get("what") != "focus" and mine(r) and not (r["kind"] == "file" and r["rev"] == 1 and (r.get("changed") or 0) < since)]; store.meta("seen.at", time.time())
    bits = [f"You were in {p['title']}" + (f", next: {p['next']}" if p.get("next") else "") if p else "", f"The draft: {missions.name(draft)}" if draft else "", f"Unfinished: {M[0]['title']}, {sum(s['status'] == 'done' for s in M[0]['steps'])} of {len(M[0]['steps'])} steps done" if M else "", f"The timer still has {left} minutes" if left else f"You stopped the timer after {f.get('done_minutes', 0)} of {f['minutes']} minutes" if f and f["status"] == "stopped" else ""]
    say = ". ".join(b for b in bits if b) + "." if any(bits) else "Nothing was open."; say += (f" Changed since {store.nice(dt.datetime.fromtimestamp(since), '%a %I:%M %p')}: " + "; ".join(missions.name(r) for r in new[:4]) + (f" and {len(new) - 4} more" if len(new) > 4 else "") + ".") if new else " Nothing changed since then."
    say += f" {missions.name(gone[0])} is no longer in its folder; everything else is here." if gone else ""; room = (p or {}).get("room") or "home"
    return {"say": say, "project": p, "draft": draft, "files": O._recent(p)[:5] if p else [], "focus": f, "missions": M[:5], "changed": new[:12], "gone": [{"title": missions.name(r), "path": r["path"]} for r in gone], "since": since, "open": "/" + O.PAGE.get(room, O.PAGE["home"]), "items": [x for x in (draft, p, *M[:2]) if x]}


# ------------------------------------------------------------------ the last proposal and what changed
def _ver(r):
    """2 of "Proposal v2.md"; 0 without a number"""
    m = re.search(r"\b(?:v|ver|version|rev)[ ._-]?(\d+)\b", pathlib.Path(missions.name(r)).stem, re.I); return int(m[1]) if m else 0
def _family(r): return re.sub(r"[^a-z]+", " ", re.sub(r"\b(?:v|ver|version|rev)[ ._-]?\d+\b|\b(?:final|draft|copy|signed|approved|new|old|latest)\b|\(\d+\)", " ", pathlib.Path(missions.name(r)).stem.lower())).strip()


@tool("version_diff", "Open the newest or approved version of a document and show what changed from the one before", PROJ, "write", {"what": T, "client": T}, need=["what"], hear=[r"^(?:find|open|get|show)(?: me)? (?:the )?(?:latest|newest|last|current|approved) (?P<what>[\w ]+?)(?: (?:for|of) (?P<client>.+?))? and (?:show|tell|say)(?: me)? what(?:'s| has| is)? (?:changed|different|new)$", r"^what (?:changed|is different|is new) in the (?:latest|newest|last|new) (?P<what>[\w ]+?)(?: (?:for|of) (?P<client>.+?))?$"])
def version_diff(ctx, what, client=""):
    S.index(True); c = one("contact", client, "client") if client else None; p = context.project(); own = c["client"] if c else p["client"] if p else ""; W = [S.stem(w) for w in context.words(what)]
    L = [r for k in ("file", "draft") for r in store.find(k, scope="real", limit=20000) if not S.hidden(r) and not r.get("shortcut") and not r["source"].startswith("file_") and all(w in missions.name(r).lower() or w in str(r.get("type", "")) for w in W) and S.body(r).strip() and (not own or r["client"] == own)]
    if not L: raise Refused(f"I found no {what}" + (" for this client" if own else "") + " in your records or approved folders.", "bad_input")
    if len(K := {r["client"] for r in L if r["client"]}) > 1: context.which(f"client's {what}", list({x["client"]: x for x in store.find("contact", limit=5000) if x["client"] in K}.values()), "client")
    p = p if p and p["client"] == L[0]["client"] else next((x for x in store.find("project", scope="real", limit=300) if L[0]["client"] and x["client"] == L[0]["client"]), None); ok = {a["id"] for a in ((p or {}).get("approved") or {}).values()}; key = lambda r: (_ver(r), S.day(r)); yes_ = [r for r in L if r["id"] in ok or r.get("status") == "approved"]
    new = max(yes_ or L, key=key); fam = sorted((r for r in L if _family(r) == _family(new) and r["id"] != new["id"] and not (r.get("same") and r["same"] == new.get("same"))), key=key); old = next((r for r in reversed(fam) if key(r) < key(new)), None); later = [r for r in fam if key(r) > key(new)]
    was = S.body(old) if old else next((S.body(h["data"]) for h in reversed(store.history(new["id"])) if S.body(h["data"]) != S.body(new)), None); head = f"{'The approved version' if yes_ else 'The newest'} is {context.label(new)}, {dt.date.fromtimestamp(S.day(new)):%b %d}."
    if was is None: return {"say": head + " There is no earlier version to compare it with.", "record": new, "items": [new], "changes": [], **opened(new)}
    a, b = ([l.strip() for l in t.split("\n") if l.strip()] for t in (was, S.body(new))); ch = []
    for tag, i, j, x, y in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes(): ch += [{"was": a[i + k] if i + k < j else "", "now": b[x + k] if x + k < y else ""} for k in range(max(j - i, y - x))] if tag != "equal" else []
    told = "; ".join(f"\"{q['was']}\" is now \"{q['now']}\"" if q["was"] and q["now"] else f"new: \"{q['now']}\"" if q["now"] else f"gone: \"{q['was']}\"" for q in ch[:5]); them = next((x for x in store.find("contact", limit=5000) if new["client"] and x["client"] == new["client"]), None); d = None
    if ch:
        d = store.put("draft", {"type": "mail", **A.sender(), "title": f"What changed in {missions.name(new)}", "to": (them or {}).get("email", ""), "body": f"Hi{' ' + them['name'].split()[0] if them else ''},\n\nHere is what changed since {missions.name(old) if old else 'the last version'}:\n" + "\n".join(f"- {q['was'] or 'Not in the last version'} -> {q['now'] or 'taken out'}" for q in ch) + "\n\nIs that right for you?\n", "status": "draft", "sent": False}, key=f"diff:{new['id']}:{new['rev']}", client=new["client"], by=ctx["agent"], source=new["id"]); [store.link(d["id"], x["id"], "evidence") for x in (new, old) if x]
    return {"say": f"{head} Compared with {missions.name(old) if old else 'the text before'}: {told or 'the words are the same'}." + (f" There is a newer one that is not approved: {missions.name(later[-1])}." if later and yes_ else "") + (" A draft to the client with these changes is ready; nothing is sent." if d else ""), "record": new, "before": old, "changes": ch, "draft": d, "items": [x for x in (new, old, d) if x], **opened(new)}
