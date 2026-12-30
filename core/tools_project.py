"""Where a project stands and how it got there: what was decided last, what changed between two sessions, who changed what, where a sentence comes from, what a date hangs on, what was forgotten,
what a new brief touches, the story in order, and handing work to another agent. Everything is read from the records; a gap is said, never filled."""
import datetime as dt, re, time
from . import connections as C, context, missions, search as S, store, when as clock
from .context import one
from .tools import Refused, tool
from .tools_mail import MIGHT, SAID as AGREED, lines, own
from .tools_memory import promises
from .tools_missions import mine
from .tools_next import deadlines, talks
from .tools_org import _near
from .tools_work import loop, open_, rank, stuck

T = {"type": "string"}; ME, PROJ, PLAN = "Missions and memory", "Projects and coding", "Planning"; DAY = 86400
n_ = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"; cap = lambda s: s[:1].upper() + s[1:]; day_ = lambda t: clock.say(t, False); name = missions.name
stems = lambda s: {S.stem(w) for w in context.words(s)} - {"what", "was", "did", "we", "last", "choice", "decid", "decision", "is", "are", "be", "will", "now"}
def proj(words=""): return one("project", words or "this project") if words or context.project() else next(iter(L)) if len(L := [p for p in store.find("project", scope="real", limit=300) if p.get("status", "active") == "active"]) == 1 else one("project", "this project")
HELD = ("task", "note", "file", "decision", "draft")
def around(p, pool=None): return list({r["id"]: r for r in [*_near(p)[0], *(store.find(None, client=p["client"], scope="real", limit=3000) if p["client"] else []), *(pool.get(p["id"], ()) if pool is not None else (r for k in HELD for r in store.find(k, scope="real", limit=2000, project=p["id"])))] if not r["gone"] and r["id"] != p["id"]}.values())


# ------------------------------------------------------------------ decisions, promises, claims
@tool("decision_last", "The last decision about something, and the ones before it", ME, "read", {"what": T}, need=["what"], hear=[r"^what (?:was|is) (?:our|my|the) (?:last|latest|final|current|newest) (?:choice|decision|pick)(?: (?:of|for|on|about) (?:the |our |a )?(?P<what>.+?))?$", r"^what did (?:we|i) (?:decide|choose|pick|settle on)(?: (?:about|for|on|as) (?:the |our |a )?(?P<what>.+?))$", r"^which (?P<what>.+?) did (?:we|i) (?:choose|pick|decide on|take|settle on)$"])
def decision_last(ctx, what):
    W, p = stems(what), context.project(); fit = lambda s: len(W & stems(s)) >= max(1, len(W) - (len(W) > 2)); ok = lambda r: not p or not r["client"] or r["client"] == p["client"]
    L = [{"r": d, "at": S.day(d), "text": name(d)} for d in store.find("decision", scope="real", limit=3000) if not d.get("guess") and ok(d) and fit(f"{name(d)} {d.get('why') or ''}")]
    near = store.some(store.ids([[w] for w in W] if len(W) < 3 else [sorted(W)], "real", limit=4000, kinds=("call", "thread"))) if W else []                                  # only the calls and mails that hold his words are read
    L += [{"r": r, "at": t, "text": s, "who": w} for r, t, w, s in [(r, S.day(r), "", s) for r in near if r["kind"] == "call" and ok(r) for s in lines(S.body(r))] + [(r, m["at"], m.get("name"), s) for r in near if r["kind"] == "thread" and ok(r) for m in r["msgs"] for s in lines(own(m["text"]))] if AGREED.search(s) and not MIGHT.search(s) and "?" not in s and fit(s) and r["id"] not in [x["r"].get("source") for x in L]]
    if not L: raise Refused(f"Nothing about {what} was decided in what I have here.", "bad_input")
    L.sort(key=lambda x: x["at"]); d, old = L[-1], [x for x in L[:-1] if stems(x["text"]) != stems(L[-1]["text"])]; r = d["r"]; src = store.get(str(r["source"])) or next((x for x in store.linked(r["id"]) if x["kind"] in ("call", "thread", "event", "file")), None) or next((c for k in ("call", "thread") for c in store.find(k, limit=500) if r["source"] and c["source"] == r["source"]), None)
    return {"say": f"{cap(d['text'].rstrip('.'))}. That was {day_(d['at'])}" + (f", said by {d['who']}" if d.get("who") else "") + (f", from {context.label(src)}" if src and src["id"] != r["id"] else f", from {context.label(r)}" if r["kind"] != "decision" else ", noted by you" if r["by"] == "owner" else ", without a source") + "." + (f" It replaced: {old[-1]['text'].rstrip('.')} ({day_(old[-1]['at'])})." if old else "") + (f" {n_(len(old) - 1, 'older decision')} before that." if len(old) > 1 else ""), "items": [r, *([src] if src else []), *(x["r"] for x in old[::-1])][:6], "record": r, "day": d["at"], "earlier": [x["r"]["id"] for x in old[::-1]]}


@tool("promise_keep", "Put what was promised in a call on the list, with its day and its source", PLAN, "write", {"what": T, "day": T}, hear=[r"^(?:track|keep|note|save) (?:the |my |every )?promises? (?:from|in|of) (?P<what>.+?)$", r"^(?:make|create|add) (?:a )?tasks? (?:from|for|of|out of) (?:what i promised|the promises?|my promises?)(?: (?:in|on|from|to) (?P<what>.+?))?$"])
def promise_keep(ctx, what="", day=""):
    c = next(iter(sorted(store.find("call", scope="real", limit=500), key=lambda r: -S.day(r))), None) if re.fullmatch(r"(?:the |my |this )?(?:last |latest )?(?:call|call note|note)?", what.strip(), re.I) else one(("call", "note", "thread"), what, "what")
    if not c: raise Refused("There is no call on file.", "bad_input")
    P = [q for q in promises() if q["id"] == c["id"] and q["status"] == "open"]; sure = [q for q in P if q["sure"]]
    if not sure: return {"say": f"I see no clear promise of yours in {name(c)}." + (f" Only a maybe: \"{P[0]['text']}\"" if P else ""), "items": [c], "tasks": []}
    out, ask = [], None
    for q in sure:
        w = clock.at(day) if day and not q["due"] else None; t = store.get(q["task"] or "") or store.put("task", {"title": q["title"][:160], "status": "open", "due": q["due"] or (w.start.replace(hour=9).astimezone().isoformat(timespec="minutes") if w else ""), "why": f"Promised: \"{q['text'][:200]}\"", "room": "agency" if c["client"] else ""}, key=f"promise:{c['id']}:{q['title'].lower()[:80]}", client=c["client"], by=ctx["agent"], source=c["id"]); w and not t.get("due") and (t := store.put("task", {"due": w.start.replace(hour=9).astimezone().isoformat(timespec="minutes")}, id=t["id"], by="owner")); store.link(t["id"], c["id"], "from"); out.append(t); ask = ask or (t if not t.get("due") else None)
    return {"say": "On your list: " + "; ".join(t["title"] + (f", {day_(C.epoch(t['due']))}" if t.get("due") else "") for t in out) + f". It comes from {name(c)}." + (f" No day was named for \"{ask['title']}\". Until when?" if ask else ""), "tasks": [t["id"] for t in out], "items": [*out, c], **({"ask": {"tool": "promise_keep", "args": {"what": c["id"]}, "slot": "day", "choices": [], "want": "time"}} if ask else {})}


@tool("claim_trace", "Where a sentence in a proposal comes from: the record behind it, or that there is none", ME, "read", {"text": T}, hear=[r"^(?:where does|where did) (?:this|that|the) (?:sentence|claim|line|number|statement)(?: in (?:the|this|my) \w+)? come from(?::? \"?(?P<text>.+?)\"?)?$", r"^what (?:backs(?: up)?|supports|proves|is behind) (?:this|that|the) (?:sentence|claim|line|statement)(?::? \"?(?P<text>.+?)\"?)?$", r"^(?:trace|back up) (?:this|that|the) (?:sentence|claim|line)(?::? \"?(?P<text>.+?)\"?)?$"])
def claim_trace(ctx, text=""):
    top = next((r for x in context.talk()["things"] if (r := context.record(x)) and r["kind"] in ("draft", "brief", "file", "note")), None)
    if not text: raise Refused("Which sentence? Read it to me or paste it.", "which", slot="text", want="text")
    if not top: top = next((d for d in store.find("draft", scope="real", limit=300) if text.strip(" .\"").lower() in S.body(d).lower()), None)
    N = set(re.findall(r"\$?\d[\d,.]*\d|\d", text)); W = stems(text) - N; tied = {i for i in [*((top or {}).get("evidence") or []), (top or {}).get("source") or "", *(x["id"] for x in (store.linked(top["id"]) if top else []))] if missions.ID.fullmatch(str(i))}; S.index()
    def score(r): b = f"{name(r)}\n{S.body(r)}"; return len(W & stems(b)) / max(1, len(W)) + (N <= set(re.findall(r"\$?\d[\d,.]*\d|\d", b)) and .5 if N else 0) + .3 * (r["id"] in tied) + {"decision": .1, "call": .05, "thread": .05}.get(r["kind"], 0) * bool(W & stems(b))
    ok = lambda r: r["id"] != (top or {}).get("id") and (not top or not top["client"] or not r["client"] or r["client"] == top["client"]); pool = [r for k in ("decision", "call", "thread", "memory", "event", "contact", "file", "payment", "note") for r in store.find(k, scope="real", limit=3000, gone=True) if ok(r)] + [r for i in tied if (r := store.get(i)) and r["kind"] == "draft"]
    H = sorted([(s, r) for r in {r["id"]: r for r in pool}.values() if (s := score(r)) >= (.75 if N else .6) and (not N or N & set(re.findall(r"\$?\d[\d,.]*\d|\d", f"{name(r)}\n{S.body(r)}")))], key=lambda x: (-x[0], -x[1]["at"])); dead = lambda r: r["gone"] or r.get("state") in ("old", "withdrawn") or r.get("status") in ("void", "withdrawn", "cancelled"); good, bad = [r for _, r in H if not dead(r)], [r for _, r in H if dead(r)]
    if good: r = good[0]; q = S.passage(r, [[w] for w in W | {x.strip("$") for x in N}])[0] or name(r); return {"say": f"It stands on {context.label(r)} from {day_(S.day(r))}: \"{q[:200]}\"", "items": [r, *good[1:4]], "record": r, "backed": True, "passage": q}
    if bad: r = bad[0]; return {"say": f"It stood on {context.label(r)}, but that was taken back {day_(r['at'])}. Nothing else here says it, so the sentence has no support now. Change it or find a new source before it goes out.", "items": [r, *([top] if top else [])], "record": r, "backed": False, "withdrawn": True}
    return {"say": "Nothing here supports that sentence. I would not send it like this.", "items": [top] if top else [], "backed": False, "withdrawn": False}


@tool("dates_clash", "Every place that names the launch day, and whether they agree", PROJ, "read", {"project": T}, hear=[r"^(?:do|are) (?:we have|there) (?:two|2|different|several) (?:launch |go-?live |due )?dates(?: (?:for|in) (?:the |my )?(?P<project>.+?))?$", r"^when (?:does|do|will|is) (?:the |my |our )?(?P<project>.+?) (?:launch|go(?:ing)? live|due|go online)$", r"^(?:check|compare) (?:the |my )?(?:launch )?(?:dates|notes)(?: (?:for|of|in) (?:the |my )?(?P<project>.+?))?$"])
def dates_clash(ctx, project=""):
    p = proj(project); D = deadlines(p); at = {}                             # the same moment written in two zones is one date
    for x in D: r = store.get(x["id"]); s = str(r.get("start") or r.get("due") or r.get("launch") or ""); at.setdefault(C.epoch(s) if len(s) > 10 and r["kind"] != "project" else x["day"], []).append(x)
    exact = [store.get(x["id"]) for x in D if len(str(store.get(x["id"]).get("start") or "")) > 10]; zone_ = next((e for e in exact if len(D) == 2 and abs((C.epoch(D[0]["day"]) - C.epoch(D[1]["day"])) / DAY) <= 1.05 and dt.datetime.fromisoformat(e["start"]).date().isoformat() in {x["day"] for x in D if x["id"] != e["id"]}), None)
    if not D: raise Refused(f"No day is written down for {p['title']}. Say: {p['title']} goes live on, and the day.", "bad_input")
    if len(D) == 1 or zone_: x = next((x for x in D if zone_ and x["id"] == zone_["id"]), D[0]); return {"say": f"{p['title']}: {day_(C.epoch(x['day']))}, from the {x['kind']} \"{x['title']}\"." + (f" The other date is the same moment, written in another time zone ({zone_['start'][:16].replace('T', ' ')} there, {clock.say(C.epoch(zone_['start']))} here)." if zone_ else ""), "dates": D, "clash": False, "items": [p, *(store.get(y["id"]) for y in D if y["id"] != p["id"])]}
    q = [{"id": x["day"], "kind": x["kind"], "title": f"{dt.date.fromisoformat(x['day']):%A, %b %d} ({x['kind']} \"{x['title']}\")"} for x in D]
    return {"say": f"{p['title']} has {len(D)} different dates: " + "; ".join(f"{day_(C.epoch(x['day']))} in the {x['kind']} \"{x['title']}\": \"{x['text'][:120].rstrip('.')}\"" for x in D) + ". Which one counts?", "dates": D, "clash": True, "items": [store.get(x["id"]) for x in D], "ask": {"tool": "launch_day", "args": {"project": p["id"]}, "slot": "day", "choices": q, "want": "time"}}


# ------------------------------------------------------------------ sessions, where he is, conversations
def moved(p, a, b):
    """what changed in a project between two moments -> [(record, "new"|"changed"|"done")]"""
    out = []
    for r in around(p):
        if r["kind"] in ("chat", "mission", "approval", "alert", "lookout", "check"): continue
        if a < r["made"] <= b: out.append((r, "new")); continue
        V = [h for h in [*store.history(r["id"]), {"at": r["at"], "data": r}] if h["at"] <= b]
        if len(V) > 1 and V[-1]["at"] > a: out.append((r, "done" if V[-1]["data"].get("status") == "done" else "changed"))
    return out
@tool("sessions_compare", "What changed between your last two sessions on a project, and what is still open", ME, "read", {"project": T}, hear=[r"^compare (?:my |the )?(?:last |saved )*(?:two )?(?:sessions|work sessions)(?: (?:on|in|of|for) (?:the |my )?(?P<project>.+?))?$", r"^what (?:has )?changed in (?:the |my )?(?P<project>.+?) since (?:my |the )?last (?:session|time)$", r"^what (?:has )?changed since (?:my |the )?last (?:work )?session$"])
def sessions_compare(ctx, project=""):
    p = proj(project); L = [t for t in talks() if t["project"] == p["id"] and any(c["text"] for c in t["chats"])]; L = [t for t in L if len(t["chats"]) > 1 or t is not L[0]]
    if not L: raise Refused(f"No session on {p['title']} is saved yet.", "bad_input")
    b = L[0]; asked = lambda t: [c["text"] for c in t["chats"] if c["text"]]
    if len(L) == 1: return {"say": f"Only one session on {p['title']} is saved ({clock.say(b['chats'][0]['made'])}), so there is nothing to compare it with. In it you asked: {'; '.join(asked(b)[:3])}.", "compared": False, "items": [p]}
    a = L[1]; M = moved(p, a["at"], b["at"]); W = lambda k: [name(r) for r, x in M if x == k]; todo = rank([t for t in around(p) if t["kind"] == "task" and (t.get("status") or "open") != "done"]); Q = [c for c in b["chats"] if c.get("kind") == "which" or str(c.get("say") or "").endswith("?")]
    return {"say": f"{p['title']}, {clock.say(a['chats'][0]['made'])} and {clock.say(b['chats'][0]['made'])}. " + ("Between them: " + "; ".join(x for x in (W("new") and f"new: {', '.join(W('new')[:4])}", W("changed") and f"changed: {', '.join(W('changed')[:4])}", W("done") and f"done: {', '.join(W('done')[:4])}") if x) + ". " if M else "Nothing was changed between them. ") + (f"Still open: {', '.join(t['title'] for t in todo[:3])}. " if todo else "") + (f"A question of mine has no answer yet: {Q[-1]['say']}" if Q else ""), "compared": True, "changes": [{"id": r["id"], "kind": r["kind"], "title": name(r), "how": x} for r, x in M], "open": [t["id"] for t in todo], "items": [r for r, _ in M][:10]}


@tool("where_now", "What you are in right now: the project, its goal and the next step", ME, "read", {"tab": T}, hear=[r"^(?:where am i|what am i (?:working on|doing|in)|what(?:'s| is) (?:my |the )?(?:current )?(?:context|focus))(?: (?:right )?now)?$", r"^explain (?:the |my )?(?:current )?context$"])
def where_now(ctx, tab=""):
    p = context.project(); tab = tab or (store.meta("tab") or {}).get("title") or ""; m = next((m for m in store.find("mission", limit=50) if m["status"] in missions.OPEN and m["source"] != "schedule"), None)
    if not p: return {"say": (f"Your town is {store.meta('home_town')}, as you told me; where you stand I cannot see. " if store.meta("home_town") else "") + "No project is open." + (f" {m['title']} is running." if m else "") + (f" You have \"{tab}\" open." if tab else "") + " Say: open project, and its name.", "project": None, "items": [m] if m else []}
    L = rank([t for t in around(p) if t["kind"] == "task" and (t.get("status") or "open") != "done"]); t = next((t for t in L if not t["stuck"]), None); mine_ = bool(tab) and bool(stems(tab) & stems(f"{p['title']} {p.get('alias') or ''} {p['client']} " + " ".join(name(x) for x in around(p)[:40]))); D = deadlines(p); goal = p.get("about") or p.get("goal")
    return {"say": f"You are in {p['title']}." + (f" The goal: {goal.rstrip('.')}." if goal else "") + (f" Due {day_(C.epoch(D[0]['day']))}." if len(D) == 1 else "") + (f" Next: {t['title']}." if t else f" Next: {p['next']}." if p.get("next") else f" Everything open waits: {L[0]['title']}, {L[0]['stuck'][1]}." if L else " Nothing is open in it.") + (f" {m['title']} is running." if m else "") + (f" You have \"{tab}\" open" + (", which belongs to it." if mine_ else "; that has nothing to do with it, so I left it out.") if tab else ""), "project": p, "next": t and t["id"], "tab": tab, "related": mine_, "items": [x for x in (t, p, m) if x]}


@tool("talk_find", "Find a conversation with somebody by name and a rough date: mail, calls and here", ME, "read", {"who": T, "when": T}, need=["who"], hear=[r"^(?:find|show|open|recover|get back|bring back)(?: me)? (?:the |my |our )?(?:conversation|talk|chat|exchange|call|mails?|thread)s? with (?P<who>.+?)(?: (?:from|of|around|in|on|about) (?P<when>(?:last |this |early |late |the )?(?:week|month|yesterday|today|(?:mon|tues|wednes|thurs|fri|satur|sun)day|jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*|\d|two|three|a few).*?))?$"])
def talk_find(ctx, who, when=""):
    from .tools_missions import person_threads
    c = one("contact", who, "who"); x = when.strip().lower(); w = clock.at(x if x.startswith(("last", "this", "yes", "today")) or re.search(r"\d", x) else f"last {x}") if x else None; lo, hi = (w.start.timestamp(), (w.end or w.start + dt.timedelta(1)).timestamp()) if w else (0, 9e15)
    if m := re.fullmatch(r"(?:early |late |last |this )?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*", x): i = [x[:3] for x in clock.MONTHS].index(m[1]) + 1; y = dt.date.today().year - (i > dt.date.today().month); lo, hi = dt.datetime(y, i, 1).timestamp(), dt.datetime(y + (i == 12), i % 12 + 1, 1).timestamp()
    L = [(t, m["at"], (lines(own(m["text"])) or [""])[0]) for t in person_threads(c) if t["scope"] == "real" for m in t["msgs"]] + [(r, S.day(r), name(r)) for r in store.find("call", scope="real", limit=2000) if r["client"] == c["client"] and c["client"] or c["name"].lower() in f"{name(r)} {S.body(r)}".lower()] + [(e, C.epoch(e["start"]), name(e)) for e in store.find("event", scope="real", limit=5000) if c["name"] in (e.get("with") or []) and C.epoch(e["start"]) < time.time()]
    inside = [x for x in L if lo <= x[1] < hi]; near = sorted(L, key=lambda x: min(abs(x[1] - lo), abs(x[1] - hi)))[:3] if w and not inside else []; H = sorted(inside, key=lambda x: -x[1]); R = list({x[0]["id"]: x for x in H[::-1]}.values())[::-1]
    if not R: return {"say": f"I found nothing with {context.label(c)}" + (f" from {when}" if when else "") + "." + (f" The nearest is {name(near[0][0])}, {day_(near[0][1])}." if near else " No conversation with them has been read here."), "items": [x[0] for x in near], "who": c["id"], "found": False}
    r, t, s = R[0]; return {"say": f"With {context.label(c)}, {day_(t)}: {name(r)}." + (f" It ends with: \"{s[:140]}\"" if r["kind"] == "thread" else f" {S.body(r).split(chr(10))[0][:160]}" if S.body(r) else "") + (f" {n_(len(R) - 1, 'other')} in that time." if len(R) > 1 else ""), "items": [x[0] for x in R[:8]], "who": c["id"], "found": True}


# ------------------------------------------------------------------ who changed what
LEFT = {"rev", "at", "made", "by", "seen", "key", "id", "kind", "scope", "source", "client", "uid", "gone", "updated", "read", "asked", "told"}; WORD = {"start": "it starts", "end": "it ends", "due": "the date", "title": "the name", "status": "it is", "place": "the place", "text": "the words", "owner": "who does it", "body": "the words"}
WHO = lambda b: {"owner": "You", "olympus": "Olympus, from your calendar or mail"}.get(b, str(b).upper() if b in ("jarvis", "friday", "edith") else str(b) or "Nobody wrote down who")
@tool("change_show", "Who changed something, and what it was before", ME, "read", {"what": T}, hear=[r"^who (?:changed|moved|edited|touched|cancelled) (?:the |my |this |that )?(?P<what>.+?)$", r"^what (?:did (?:you|jarvis|friday|edith)|was) change[d]? (?:in|on|about|with) (?:the |my )?(?P<what>.+?)$", r"^(?:explain|show) (?:the |this |that |your )?(?:last )?(?:change|action)(?: (?:to|of|in|on) (?:the |my )?(?P<what>.+?))?$"])
def change_show(ctx, what=""):
    if re.fullmatch(r"(?:my )?calendar", what.strip(), re.I): r = max((e for e in store.find("event", scope="real", limit=5000) if e["rev"] > 1), key=lambda e: e["at"], default=None)
    else: r = one(None, what, "what") if what else next((x for y in context.talk()["things"] if (x := context.record(y))), None)
    if not r: raise Refused("I see no change there.", "bad_input")
    V = [*store.history(r["id"]), {"rev": r["rev"], "by": r["by"], "at": r["at"], "data": r}]; L = []
    for a, b in zip(V, V[1:]):
        d = [k for k in {*a["data"], *b["data"]} - LEFT if (a["data"].get(k) or "") != (b["data"].get(k) or "")]
        if d: L.append((a, b, d))
    show = lambda v: clock.say(C.epoch(v)) if isinstance(v, str) and re.match(r"\d{4}-\d\d-\d\dT", v) else str(v)[:80] or "nothing"
    if not L: return {"say": f"{name(r)}: I have it as it is since {clock.say(r['made'])}, by {WHO(r['by'])}. " + ("It was changed, but I did not keep what it was before." if r["rev"] > len(V) else "No earlier version was ever seen here, so I cannot show what it was before."), "items": [r], "changes": [], "before": None}
    a, b, d = L[-1]; main = sorted(d, key=lambda k: list(WORD).index(k) if k in WORD else 99)
    return {"say": f"{WHO(b['by'])} changed {name(r)} {clock.say(b['at'])}: " + "; ".join(f"{WORD.get(k, k)}: {show(a['data'].get(k) or '')} before, {show(b['data'].get(k) or '')} now" for k in main[:3]) + "." + (f" {n_(len(L) - 1, 'earlier change')}." if len(L) > 1 else "") + " Say undo to go back." * (b["by"] != "olympus"), "items": [r], "by": b["by"], "changes": [{"what": k, "before": a["data"].get(k), "now": b["data"].get(k)} for k in main], "before": {k: a["data"].get(k) for k in main}}


# ------------------------------------------------------------------ what hangs on what, what was forgotten
@tool("depends_on", "What a launch or project hangs on: the tasks in their order, and who does them", PROJ, "read", {"project": T}, hear=[r"^what does (?:the |my |our |this )?(?P<project>.+?) (?:depend|hang|hinge|rely) on$", r"^(?:show|list|find) (?:the |all )?(?:dependencies|blockers)(?: (?:of|for) (?:the |my )?(?P<project>.+?))?$"])
def depends_on(ctx, project=""):
    p = proj(re.sub(r"\b(?:launch|milestone|project|go-?live)\b", "", project).strip()); L = [t for t in around(p) if t["kind"] == "task" and (t.get("status") or "open") != "done"]; ids = {t["id"] for t in L}; c = next((r for t in L if (r := loop(t))), None)
    if c: return {"say": f"{' and '.join(t['title'] for t in c)} wait for each other in a circle, so nothing can start. Say which one comes first, for example: {c[0]['title']} comes after {c[-1]['title']}.", "items": c, "circle": [t["id"] for t in c], "order": []}
    out = []
    while L: ready = [t for t in L if not {i for i in t.get("after") or [] if i in ids} - {x["id"] for x in out}]; t = rank(ready)[0]; out.append(t); L = [x for x in L if x["id"] != t["id"]]
    D = deadlines(p); return {"say": (f"{p['title']}" + (f", due {day_(C.epoch(D[0]['day']))}," if len(D) == 1 else "") + f" hangs on {n_(len(out), 'task')}: " + "; ".join(f"{i}. {t['title']} ({t.get('owner') or t.get('waits') or 'you'}" + (f", {s[1]}" if (s := stuck(t)) and s[0] != "after" else "") + ")" for i, t in enumerate(out[:7], 1)) + "." if out else f"Nothing is open for {p['title']}."), "items": out, "order": [t["id"] for t in out], "circle": None}


@tool("forgotten", "Projects that lie still, the most important first", PROJ, "read", {}, hear=[r"^(?:which|what) projects? (?:have i forgotten|did i forget|lie still|are (?:asleep|inactive|forgotten|neglected|quiet)|need attention)$", r"^(?:show|review|find) (?:me )?(?:my |the )?(?:forgotten|inactive|neglected|sleeping) (?:work|projects?)$", r"^what (?:have i forgotten|did i forget)$"])
def forgotten(ctx, days=7):
    L, over, pool, talks = [], 0, {}, {}
    for r in (r for k in HELD for r in store.find(k, scope="real", limit=20000) if r.get("project")): pool.setdefault(r["project"], []).append(r)
    for c in store.find("chat", limit=1500): talks[c.get("project")] = max(talks.get(c.get("project"), 0), c["made"])
    for p in store.find("project", scope="real", limit=300):
        if p.get("status", "active") != "active": over += 1; continue
        A = around(p, pool); T_ = [t for t in A if t["kind"] == "task" and (t.get("status") or "open") != "done"]; last = max([p["at"], *(r["at"] for r in A if r["kind"] != "event"), talks.get(p["id"], 0)]); still = (time.time() - last) / DAY; late = [t for t in T_ if t.get("due") and C.epoch(t["due"]) < time.time()]
        if still >= days: L.append({"project": p, "days": round(still), "open": len(T_), "late": len(late), "points": still + 15 * len(late) + 5 * len(T_) + 20 * bool(p["client"]), "first": T_ and rank(T_)[0]})
    L.sort(key=lambda x: -x["points"])
    return {"say": ("; ".join(f"{x['project']['title']}: {x['days']} days still" + (f", {n_(x['open'], 'open task')}" if x["open"] else ", nothing open") + (f", {x['late']} late" if x["late"] else "") + (f". Next: {x['first']['title']}" if x["first"] else "") for x in L[:5]) + "." if L else f"No project has been still for more than {days} days.") + (f" {n_(over, 'finished or paused project')} left out." if over else ""), "items": [x["project"] for x in L], "rank": [{**x, "project": x["project"]["id"], "first": x["first"] and x["first"]["id"]} for x in L], "left_out": over}


# ------------------------------------------------------------------ a new brief, the story, a long thread
flat = lambda s: re.sub(r"[^\w$%]+", " ", s.lower()).strip()
def two(what=""):
    """the newest two versions of a brief: files side by side, or one record's own history -> (old, new, name) texts"""
    from .tools_watch import rev
    p = context.project(); S.index(True); W = stems(re.sub(r"\b(?:client|clients|brief|briefing|the|requirements?|scope)\b", " ", what)); key = re.compile(r"brief|proposal|scope|requirement", re.I); F = [f for f in store.find("file", scope="real", limit=20000, indexed=True) if key.search(f["title"]) and (not p or f["client"] == p["client"]) and (not W or W & stems(f["title"]))]; F.sort(key=lambda f: (rev(f["title"]), S.day(f)))
    base = lambda f: re.sub(r"\W*\bv?\d+\b|\W+", "", f["title"].rsplit(".", 1)[0].lower()); G = [f for f in F if F and base(f) == base(F[-1])]
    if len(G) > 1: return S.body(G[-2]), S.body(G[-1]), G[-1], f"{G[-2]['title']} and {G[-1]['title']}"
    for r in [*G, *(r for k in ("brief", "note", "draft", "approved") for r in store.find(k, scope="real", limit=300) if key.search(name(r)) and (not p or r["client"] in ("", p["client"])))]:
        if H := [h for h in store.history(r["id"]) if S.body({**h["data"], "kind": r["kind"]}) != S.body(r)]: return S.body(H[-1]["data"]), S.body(r), r, name(r)
    if G: raise Refused(f"I know only one version of {G[-1]['title']}, so I cannot say what changed.", "not_ready")
    raise Refused("I found no brief of a client here.", "bad_input")
@tool("brief_changed", "What a new version of the brief changes, and which tasks and drafts it touches", "Agency", "write", {"what": T}, hear=[r"^what (?:has )?changed in (?:the |my |this )?(?P<what>(?:client'?s? |new )?(?:brief|briefing|requirements?|proposal|scope)(?: .+?)?)$", r"^(?:compare|check) (?:the |both |this )?(?:new |old )?(?P<what>(?:client'?s? )?(?:briefs?|requirements?)) (?:versions?|with the old one)$"])
def brief_changed(ctx, what=""):
    a, b, r, title = two(what); X, Y = ({flat(l): l.strip() for l in s.split("\n") if flat(l)} for s in (a, b)); new, gone = [Y[k] for k in Y if k not in X], [X[k] for k in X if k not in Y]
    if not new and not gone: return {"say": f"{title}: only the look changed (spacing, capitals, punctuation). No requirement is different, so nothing else is touched.", "changed": [], "touched": [], "cosmetic": True, "items": [r]}
    P = []                                                                  # an old line and the new one about the same thing
    for l in new: o = max(gone, key=lambda g: len(stems(g) & stems(l)), default=None); o = o if o and stems(o) & stems(l) else None; P.append({"before": o or "", "now": l}); o and gone.remove(o)
    P += [{"before": g, "now": ""} for g in gone]; hot = [(stems(f"{x['before']} {x['now']}") - (stems(x["before"]) & stems(x["now"]) if x["before"] and x["now"] else set())) | (stems((x["now"] or x["before"]).split(":")[0]) if ":" in (x["now"] or x["before"]) else set()) for x in P]; T_ = []
    for k in ("task", "draft"):
        for t in store.find(k, scope="real", limit=2000):
            if t["id"] == r["id"] or t.get("status") in ("done", "sent", *context.OVER) or r["client"] and t["client"] != r["client"]: continue
            b_ = stems(f"{name(t)} {S.body(t)} {t.get('next') or ''}"); h = next((x for x, w in zip(P, hot) if len(w & b_) >= min(2, len(w)) and w), None) or next((x for x in P if x["before"] and (n := set(re.findall(r"\$[\d,]+", x["before"])) - set(re.findall(r"\$[\d,]+", x["now"]))) and n & set(re.findall(r"\$[\d,]+", S.body(t)))), None)
            if h: T_.append(store.put(k, {"stale": f"The brief changed: {h['before'] or 'new'} -> {h['now'] or 'taken out'}"[:300]}, id=t["id"], by=ctx["agent"]))
    return {"say": f"{title}: " + "; ".join(f"\"{x['before']}\" is now \"{x['now']}\"" if x["before"] and x["now"] else f"new: \"{x['now']}\"" if x["now"] else f"taken out: \"{x['before']}\"" for x in P[:5]) + "." + (f" It touches {', '.join(name(t) for t in T_[:5])}. I marked {'it' if len(T_) == 1 else 'them'}; I did not rewrite anything." if T_ else " No open task or draft speaks about that."), "changed": P, "touched": [t["id"] for t in T_], "cosmetic": False, "items": [r, *T_[:8]]}


@tool("project_story", "The story of a project in the order it happened", PROJ, "read", {"project": T}, hear=[r"^(?:make|show|build|give|draw|rebuild|write)(?: me)? (?:a |the )?(?:timeline|history|story) (?:of|for) (?:the |my |this )?(?P<project>.+?)$", r"^what happened (?:in|with|on) (?:the |my )?(?P<project>.+?)(?: so far)?$"])
def project_story(ctx, project=""):
    p = proj(project if project not in ("project", "this") else ""); L = []
    for r in around(p):
        if r["kind"] not in ("call", "decision", "thread", "event", "file", "payment", "draft", "note", "task", "site") or r["kind"] == "event" and C.epoch(r["start"]) > time.time() or r["kind"] == "file" and r.get("indexed"): continue
        for t, s in [(m["at"], f"{m.get('name') or 'You'}: {(lines(own(m['text'])) or [''])[0][:100]}") for m in r["msgs"]] if r["kind"] == "thread" else [(C.epoch(r["ended"]) if r.get("ended") and r.get("status") == "done" else S.day(r), name(r) + (" (done)" if r.get("status") == "done" else ""))]: L.append({"at": t, "say": s, "id": r["id"], "kind": r["kind"], "late": r["kind"] in ("call", "decision", "note", "event") and r["made"] - t > 2 * DAY})
    L.sort(key=lambda x: x["at"]); late = [x for x in L if x["late"]]
    return {"say": f"{p['title']}, {n_(len(L), 'thing')} in order. " + "; ".join(f"{dt.datetime.fromtimestamp(x['at']):%b %d}, {x['kind']}: {x['say']}" for x in L[-8:]) + "." + (f" {late[0]['say']} was written down later, but stands where it happened." if late else ""), "story": L, "items": [store.get(x["id"]) for x in L[-12:]], "late": [x["id"] for x in late]} if L else {"say": f"Nothing about {p['title']} is on file yet.", "story": [], "items": [p], "late": []}


# ------------------------------------------------------------------ handing over
@tool("hand_over", "Hand a mission to another agent with what was found and the next step; private things stay here", ME, "write", {"mission": T, "to": {**T, "enum": ["jarvis", "friday", "edith"]}, "note": T}, need=["to"], hear=[r"^(?:(?:hand|give|pass|transfer) (?:this |the |my )?(?P<mission>.*?) ?(?:mission|plan|job)?|move (?:this|the .+|my .+) (?:mission|plan|job))(?: over)? to (?P<to>jarvis|friday|edith)(?:[,:]? (?:with|and say|note) (?P<note>.+?))?$", r"^prepare (?:a |the )?(?:handoff|handover) (?:of (?P<mission>.+?) )?to (?P<to>jarvis|friday|edith)$"])
def hand_over(ctx, to, mission="", note=""):
    m = mine(mission, (*missions.OPEN, "paused", "partly", "failed")); done = [s for s in m["steps"] if s["status"] == "done"]; nxt = next((s for s in m["steps"] if s["status"] not in ("done", "cancelled", "skipped")), None); E = list({x.get("id") or x["path"]: x for s in done for x in missions.things(s.get("out"), 30)}.values()); keep_, out = [], []
    for x in E: r = store.get(x.get("id") or ""); (keep_ if r and (r.get("private") or r["scope"] != "real" or r["kind"] in ("payment", "balance", "invoice", "bill") and to == "friday" or m["client"] and r["client"] and r["client"] != m["client"]) else out).append(x)
    if to == m["agent"]: raise Refused(f"{to.upper()} has it already.", "bad_input")
    step_ = nxt and (nxt["say"] or nxt["tool"]); h = store.put("handoff", {"title": f"{m['title']}: to {to.upper()}", "mission": m["id"], "from": m["agent"], "to": to, "goal": m["goal"], "done": [{"what": s["say"] or s["tool"], "by": s.get("by") or m["agent"], "found": (s.get("out") or {}).get("say", "")[:300]} for s in done if not any(x.get("id") in [k.get("id") for k in keep_] for x in missions.things(s.get("out")))], "evidence": out, "left_out": len(keep_), "next": step_, "note": note}, key=f"handoff:{m['id']}:{to}:{len(done)}", client=m["client"], by=ctx["agent"], source=m["id"])
    m = missions.do(m["id"], "handoff", to, note or f"next: {step_}"); return {"say": f"{to.upper()} has {m['title']} now, with {n_(len(done), 'finished step')}" + (f" and {n_(len(out), 'finding')}" if out else "") + "." + (f" Next: {step_}." if step_ else " No step is left.") + (f" {n_(len(keep_), 'private thing')} stayed here: {', '.join(x['title'] for x in keep_[:3])}." if keep_ else ""), "mission": m, "handoff": h, "left_out": [x.get("id") for x in keep_]}
