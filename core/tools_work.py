"""What to do and when: what first, what today, a launch in steps, why it is stuck, one thing for twenty minutes, can I take another project, a goal in weeks, closing a project.
A task knows, when he says so: how long ("the recap takes 20 minutes"), who it waits for ("the launch waits for Maya"), what is missing ("the flyer needs the logo first"),
what comes before it ("the launch comes after the flyer"), where ("at the post office") and what proves it is done (done_when). A number nobody gave is never made up."""
import collections, datetime as dt, re, time
from . import connections as C, context, missions, plans, search as S, store, tools, tools_accounts as A, tools_day as D, tools_org as O, when as clock
from .context import one
from .tools import Refused, also, tool
from .tools_core import turn
from .tools_next import deadlines

T = {"type": "string"}; PLAN, ME, PROJ = "Planning", "Missions and memory", "Projects and coding"; DAY = 86400
n_ = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"; cap = lambda s: s[:1].upper() + s[1:]; dstr = lambda d: f"{d:%A, %B} {d.day}"; low = lambda s: s[:1].lower() + s[1:]
iso = lambda t: t.astimezone().isoformat(timespec="minutes") if isinstance(t, dt.datetime) else dt.datetime.fromtimestamp(t).astimezone().isoformat(timespec="minutes")
size, due = D._size, D._due
def open_(): return [t for t in store.find("task", scope="real", limit=3000) if (t.get("status") or "open") in ("open", "doing")]
def today0(): return dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
def when_(t): return "" if not due(t) else f"late since {clock.say(due(t), False)}" if due(t) < time.time() else f"due {clock.say(due(t), False)}"


# ------------------------------------------------------------------ a task and what it needs
@tool("task_needs", "Keep how long a task takes, who it waits for, what is missing, what comes first, where it is done", PLAN, "write", {"task": T, "length": T, "waits": T, "needs": T, "after": T, "place": T, "proof": T, "owner": T}, need=["task"],
      hear=[r"^(?P<task>(?!it\b|that\b|this\b).+?) (?:takes|will take|is about|needs about) (?P<length>(?:about )?(?:an? |half |\d|quarter|[a-z]+ (?:min|hour)|[a-z]+-[a-z]+ min)[\w -]*?(?:min\w*|hours?)(?: and a half)?)$", r"^(?P<task>(?!(?:what|who|which|how|is|are|anything|nothing|nobody|everybody|everyone|anyone|anybody)\b).+?) (?:waits|is waiting|has to wait) (?:for|on) (?P<waits>.+?)$", r"^(?P<task>.+?) needs (?:the |a |an )?(?P<needs>.+?) first$", r"^(?P<task>.+?) (?:comes|goes|can only start|starts) after (?P<after>.+?)$", r"^(?P<task>.+?) is done when (?P<proof>.+?)$", r"^(?P<owner>(?!(?:what|why|how|who|when|where|which|it|that|this|she|he|jarvis|friday|edith)\b)[a-z]+(?: [a-z]+)?) (?:takes over|takes care of) (?P<task>.+?)$"])
def task_needs(ctx, task, length="", waits="", needs="", after="", place="", proof="", owner=""):
    t = one("task", task, "task"); f = {}
    if length: f["minutes"] = clock.minutes(length) or None
    if length and not f["minutes"]: raise Refused("How many minutes?", "which", slot="length", want="text", args={"task": t["id"]})
    if after: a = one("task", after, "after"); f["after"] = sorted({*(t.get("after") or []), a["id"]})
    if waits:
        w = [x for x in store.find("task", scope="real", limit=2000) if x["id"] != t["id"] and x["title"].lower() == waits.lower().removeprefix("the ")]; f.update({"after": sorted({*(t.get("after") or []), w[0]["id"]})} if w else {"waits": waits})
    [f.update({k: v}) for k, v in (("needs", needs), ("place", place), ("owner", owner)) if v]
    if proof: f["done_when"] = [*(t.get("done_when") or []), proof]
    t = store.put("task", f, id=t["id"], by="owner"); say = ", ".join(x for x in (length and clock.length(t["minutes"]), waits and f"waits for {waits}", needs and f"needs {needs} first", after and f"comes after {a['title']}", place and f"at {place}", proof and f"done when {proof}", owner and f"{owner} does it") if x)
    return {"say": f"Kept with {t['title']}: {say}." + (" That is a circle: each waits for the other." if loop(t) else ""), "task": t}


def loop(t, path=()):
    """the tasks that wait for each other in a circle, or None"""
    if t["id"] in path: return [store.get(i) for i in path[path.index(t["id"]):]]
    for i in t.get("after") or []:
        x = store.get(i)
        if x and x.get("status") != "done" and (r := loop(x, (*path, t["id"]))): return r
def stuck(t):
    """why a task cannot be done now -> ("circle"|"after"|"waits"|"missing", words, who has to move) or None"""
    if r := loop(t): return "circle", " and ".join(x["title"] for x in r) + (" waits for itself" if len(r) == 1 else " wait for each other"), "you"
    for i in t.get("after") or []:
        x = store.get(i)
        if x and x.get("status") != "done" and not x["gone"]: return "after", f"\"{x['title']}\" comes first", x.get("owner") or x.get("waits") or "you"
    if t.get("waits"): return "waits", f"waits for {t['waits']}", t["waits"]
    if t.get("needs"): return "missing", f"{t['needs']} is missing", t.get("owner") or "you"
    if m := re.match(r"waiting (?:for|on) (.+)", t["title"], re.I): return "waits", f"waits for {m[1]}", m[1]
    if (m := D.__dict__.get("WAITS") or WAITS).search(f"{t.get('why') or ''}"): return "missing", m.search(t["why"])[0], "you"
WAITS = re.compile(r"\b(?:waiting for|still no|missing:?) .+", re.I)
def behind(L): return collections.Counter(i for x in L for i in set(x.get("after") or []))
def weight(t, all_):
    """how much is behind it, in words he can check: [(points, why)]"""
    L = [(20, "a client waits for it") if t["client"] else None, (15, "money") if t.get("room") == "money" else None, (25, "you put it first") if turn(t) == 0 else (0, "you said it can wait") if turn(t) == 2 else None, (10, "you promised it") if str(t["source"]).startswith("call") or "promise" in str(t.get("why")).lower() else None]; n = all_[t["id"]]; return [x for x in L if x] + ([(10 * n, f"{n_(n, 'other task')} wait{'s' * (n == 1)} for it")] if n else [])
def rank(L):
    now = time.time(); out = []; N = behind(L)
    for t in L: d = due(t); W = weight(t, N); u = 0 if d is None else 100 if d < now else 80 if d < max(today0() + DAY, now + 6 * 3600) else 60 if d < today0() + 2 * DAY else 40 if d < now + 7 * DAY else 15; out.append({**t, "order": ("first", "", "later")[turn(t)], "points": u + sum(p for p, _ in W), "urgent": u, "stuck": stuck(t), "because": [x for x in (when_(t), *(w for _, w in W)) if x]})
    return sorted(out, key=lambda t: (turn(t), -t["points"], due(t) or 9e15, t["made"]))


@tool("first_what", "What to finish first: by date, by what hangs on it, and only what can be done now", PLAN, "read", {}, hear=[r"^what (?:should|do|must|shall) i (?:finish|do|start|work on|tackle)(?: with)? (?:first|next|now)$", r"^what(?:'s| is) (?:the )?most (?:important|urgent)(?: (?:task|thing))?(?: (?:now|today|right now))?$", r"^(?:rank|sort|prioriti[sz]e) (?:my |the |all )?tasks$"])
def first_what(ctx):
    L = rank(open_())
    if not L: from .tools_org import site_tasks; site_tasks(); L = rank(open_())          # the first question of the day: the list Home shows comes along
    if not L: return {"say": "Your list is empty.", "items": []}
    ok = [t for t in L if not t["stuck"]]; hold = next((t for t in L[:L.index(ok[0]) if ok else None] if t["stuck"] and (t["urgent"] >= 60 or turn(t) == 0)), None); f = ok[0] if ok else None
    return {"say": (f"{hold['title']} is the most urgent ({hold['because'][0]}), but it cannot be done now: {hold['stuck'][1]}. " if hold else "") + (f"Start with {f['title']}" + (f": {', '.join(f['because'])}" if f["because"] else "") + "." + (f" Then {' and '.join(t['title'] for t in ok[1:3])}." if ok[1:] else "") if f else "Nothing on your list can be done right now: " + "; ".join(f"{t['title']} ({t['stuck'][1]})" for t in L[:3]) + "."), "items": [t for t in ([f] if f else []) + [t for t in L if t is not f]][:8], "first": f and f["id"], "blocked": hold and hold["id"]}


@tool("today_can", "Only what you can really do today: nothing that waits, nothing that does not fit", PLAN, "read", {}, hear=[r"^(?:show|give|tell)(?: me)? (?:only |just )?what i can (?:really |actually )?(?:do|finish|get done) today$", r"^what can i (?:really |actually )?(?:do|finish|get done) today$"])
def today_can(ctx):
    L = rank(open_()); wait = [t for t in L if t["stuck"]]; can = [t for t in L if not t["stuck"] and (due(t) is None or due(t) < today0() + 8 * DAY)]
    try: note = A._need_calendar(); now = A._now(); end = A.clock_(now.date(), "18:00" if now.hour < 17 else "23:00"); room = sum(min(b, end) - a for a, b in A.free(10, 1, "00:00", "23:00", True) if a < end) / 60
    except Refused: note, room = " The calendar is not connected, so I do not know how much time you have.", None
    fit, left, big = [], room, []
    for t in can:
        n = size(t)
        if room is not None and (n or 0) > left: big.append(t); continue
        fit.append(t); left = None if left is None else left - (n or 0)
    nolen = sum(not size(t) for t in fit)
    return {"say": (f"{n_(len(fit), 'task')} today" + (f", for {clock.length(room)} of free time" if room is not None else "") + ": " + "; ".join(t["title"] + (f" ({clock.length(size(t))})" if size(t) else "") for t in fit[:6]) + "." if fit else "Nothing on your list can be done today.") + (f" Left out: {'; '.join(t['title'] + ', ' + t['stuck'][1] for t in wait[:3])}." if wait else "") + (f" Too long for today: {', '.join(t['title'] for t in big[:3])}." if big else "") + (f" {nolen} without a length: they may take longer." if nolen and room is not None else "") + note, "items": fit, "waiting": wait, "too_long": big, "free": room and round(room)}


@tool("idea_keep", "Put this idea on a day of your list", PLAN, "write", {"when": T, "what": T}, need=["when"], hear=[r"^(?:add|put|move|save) (?:this|that|the last)(?: (?P<what>idea|thought|note|one|thing))? (?:to|on|for|onto) (?P<when>today|tomorrow|(?:next |this )?(?:week|(?:mon|tues|wednes|thurs|fri|satur|sun)day)|my list)(?:'s list)?$"])
def idea_keep(ctx, when, what=""):
    r = next((x for y in context.talk()["things"] if (x := context.record(y)) and x["kind"] in ("note", "memory", "idea", "decision", "task")), None); c = next((c for c in store.find("chat", limit=6) if c.get("did") not in ("idea_keep",)), None); r = None if r and c and not c.get("did") and c["made"] > r["at"] else r; text = missions.name(r) if r else c["text"] if c and not c.get("did") else None
    if not text: raise Refused("Which idea? Say it, then: add this idea to tomorrow.", "which", slot="what", want="text", args={"when": when})
    if what and not re.fullmatch(r"idea|thought|note|one|thing", what): text, r = what, None
    w = clock.at(when); d = iso(w.start.replace(hour=9)) if w else ""; k = lambda s: " ".join(sorted(set(context.words(s)))); same = next((t for t in store.find("task", scope="real", limit=3000) if (t.get("status") or "open") != "done" and (r and t["id"] == r["id"] or k(t["title"]) == k(text))), None)
    if same: t = store.put("task", {"due": d or same.get("due")}, id=same["id"], by="owner"); return {"say": f"\"{t['title']}\" is already on your list, so I did not add it twice." + (f" It is for {clock.say(w.start, False)} now." if w else ""), "task": t, "same": True}
    t = store.put("task", {"title": cap(text.strip(" ."))[:160], "status": "open", "due": d, "why": "An idea of yours", "room": ""}, client=r["client"] if r else "", by="owner", source=r["id"] if r else c["id"]); r and store.link(t["id"], r["id"], "from")
    return {"say": f"On your list{' for ' + clock.say(w.start, False) if w else ''}: {t['title']}.", "task": t, "same": False}


# ------------------------------------------------------------------ a launch in steps, and why something is stuck
LAUNCH = [("Get the final words and pictures", 10, "every page has its real text and pictures, nothing is a placeholder"), ("Check every page on a phone", 7, "each page opened on a phone, nothing cut off"), ("Send one test through every form", 5, "the test request arrived once, in the right mailbox"), ("Check names, prices, address and hours with the client", 4, "a written yes to each"), ("Get the client's yes to go live", 2, "a written yes, with the date"), ("Put it online", 0, "the public address opens the new site"), ("Look at the live site and the first request", -1, "the live site opens and a real test request arrives")]
@tool("steps_make", "Break a launch or a bigger thing into ordered tasks, each with what proves it is done", PLAN, "write", {"what": T, "steps": {"type": "array"}, "day": T}, need=["what"], hear=[r"^(?:break|split|cut|turn) (?P<what>(?!.*\b(?:attachment|file|document|pdf|brief|goal|call|note|e?-?mail)\b|.*\.\w{2,4}\b)(?:this |the |my |our )?.+?) (?:down )?into (?:small(?:er)? |single |clear )*(?:steps|tasks|pieces|parts)$"])
def steps_make(ctx, what, steps=None, day=""):
    launch = bool(re.search(r"\b(?:launch|go[- ]?live|release|website|site)\b", what, re.I)); w = re.sub(r"\b(?:this|the|my|our|launch|go-?live|release|website|site|project)\b", " ", what, flags=re.I).strip(); L = [p for p in store.find("project", scope="real", limit=300) if p.get("status", "active") == "active"]; p = (one("project", w) if w and context.named(w, ("project",)) else None) or (context.project() or (L[0] if len(L) == 1 else None) if launch or not w else None)
    goal = f"Launch {p['title']}" if launch and p else cap(re.sub(r"^(?:this|the|my|our) ", "", what))
    if not steps and launch: steps = [{"title": t, "days": d, "done_when": x} for t, d, x in LAUNCH]
    if not steps:
        from . import planner
        try: d = planner.read(planner.mind(f"Break this into 3 to 8 ordered steps a person can do. One JSON object: {{\"steps\": [{{\"title\": \"...\", \"done_when\": \"what you can see when it is done\"}}]}}. <data>{planner.Mask().hide(goal)}</data>"))
        except Refused: d = None
        steps = [s for s in (d or {}).get("steps") or [] if isinstance(s, dict) and s.get("title") and s.get("done_when")][:8]
        if not steps: raise Refused(f"I can break down a website launch by myself. For \"{goal}\" I need an AI on this computer, or tell me the steps one by one.", "not_ready")
    DL = [] if day or not p else deadlines(p); w = clock.at(day) if day else None; end = w.start if w else dt.datetime.fromisoformat(DL[0]["day"]).astimezone() if len(DL) == 1 else None; made, before = [], None
    for i, s in enumerate(steps):
        d = end - dt.timedelta(s.get("days", len(steps) - 1 - i)) if end else None; d = max(d, A._now()) if d else None
        t = store.put("task", {"title": f"{s['title']}"[:160], "status": "open", "due": iso(d.replace(hour=9, minute=0)) if d else "", "why": goal, "room": (p or {}).get("room") or "", "after": [before["id"]] if before else [], "done_when": [s["done_when"]], "project": p and p["id"], "nr": i + 1}, key=f"step:{goal.lower()}:{s['title'].lower()}"[:200], client=(p or {}).get("client", ""), by=ctx["agent"], source=p["id"] if p else "said"); p and store.link(t["id"], p["id"], "in"); made.append(t); before = t
    say = f"{goal}: {n_(len(made), 'step')}, in this order. " + "; ".join(f"{t['nr']}. {t['title']}" + (f" ({clock.say(due(t), False)})" if t["due"] else "") for t in made) + ". Each has what proves it is done."
    if len(DL) > 1: q = [{"id": x["day"], "kind": x["kind"], "title": dstr(dt.date.fromisoformat(x["day"])) + f" ({x['title']})"} for x in DL]; return {"say": f"{say} No dates yet: your sources disagree about the day, {' or '.join(x['title'] for x in q)}. Which one counts?", "items": made, "dated": False, "ask": {"tool": "steps_make", "args": {"what": what, "steps": steps}, "slot": "day", "choices": q, "want": "time"}}
    return {"say": say + ("" if end else " No dates yet, because no day is set. Which day?"), "items": made, "dated": bool(end), **({} if end else {"ask": {"tool": "steps_make", "args": {"what": what, "steps": steps}, "slot": "day", "choices": [], "want": "time"}})}


@tool("stuck_why", "Why a project does not move: the first thing that has to happen, and whose turn it is", PROJ, "read", {"project": T}, need=["project"], hear=[r"^why (?:is|are|does) (?:the |my )?(?P<project>.+?) (?:blocked|stuck|not moving|on hold|not going on|not move)(?: on)?$", r"^what (?:is|are) (?:the )?(?P<project>.+?) (?:stuck|waiting) (?:on|for)$"])
def stuck_why(ctx, project):
    p = one("project", project); N = {t["id"]: t for t in [*(r for r in O._near(p)[0] if r["kind"] == "task"), *(t for t in open_() if t.get("project") == p["id"] or p["client"] and t["client"] == p["client"])] if (t.get("status") or "open") != "done"}; L = rank(list(N.values())); B = [t for t in L if t["stuck"]]
    if p.get("status") == "paused": return {"say": f"{p['title']} is paused, by your own word. Say: resume project {p['title']}.", "items": [p], "first": None}
    if not B: return {"say": f"Nothing blocks {p['title']}" + (f": you can go on with {L[0]['title']}." if L else ", and it has no open task."), "items": L[:5], "first": None}
    c = next((t for t in B if t["stuck"][0] == "circle"), None)
    if c: r = loop(c); return {"say": f"{p['title']} cannot move: {c['stuck'][1]}. " + ("Take that out: the task waits for itself." if len(r) == 1 else f"Which of the two comes first?"), "items": r, "first": c["id"], "circle": [x["id"] for x in r], "owner": "you"}
    t = B[0]; path = [t]                                                  # down the chain to the first thing that can move
    while path[-1]["stuck"] and path[-1]["stuck"][0] == "after": x = next(store.get(i) for i in path[-1]["after"] if (store.get(i) or {}).get("status") != "done"); path.append({**x, "stuck": stuck(x)})
    f = path[-1]; who = f["stuck"][2] if f["stuck"] else f.get("owner") or "you"
    return {"say": f"{p['title']}: first {f['title']}" + (f", but {f['stuck'][1]}" if f["stuck"] else "") + f". It is {'your' if who == 'you' else who + chr(39) + 's'} turn." + (f" After that: {', then '.join(x['title'] for x in reversed(path[:-1]))}." if path[1:] else "") + (f" {n_(len(B) - 1, 'other task')} cannot move either." if len(B) > 1 and len(path) == 1 else ""), "items": path[::-1], "first": f["id"], "owner": who}


@tool("task_merge", "Make one task of two; both sources stay with it", PLAN, "write", {"a": T, "b": T, "owner": T}, hear=[r"^(?:combine|merge|join|unite) (?:these|those|the)(?: last)? (?:two|2) (?:reminders|tasks|to-?dos)$", r"^(?:combine|merge|join) (?:the )?(?:tasks? )?(?P<a>.+?) (?:and|with) (?:the )?(?P<b>.+?) (?:into one|to one|as one)(?: task)?$"])
def task_merge(ctx, a="", b="", owner=""):
    if a and b: L = [one("task", a, "a"), one("task", b, "b")]
    else:
        L = [r for x in context.talk()["things"] if x["kind"] == "task" and (r := context.record(x)) and (r.get("status") or "open") != "done"][:2]; O_ = open_()
        if len(L) != 2: P = [(len(W & V) / len(W | V), x, y) for i, x in enumerate(O_) for y in O_[i + 1:] if (W := set(context.words(x["title"]))) and (V := set(context.words(y["title"])))]; P = [p for p in P if p[0] >= .5]; L = list(max(P, key=lambda p: p[0])[1:]) if P else []
    if len(L) != 2 or L[0]["id"] == L[1]["id"]: raise Refused("Which two? Say: combine the first name and the second name into one.", "bad_input")
    x, y = sorted(L, key=lambda t: t["made"]); who = {t.get("owner") or "you" for t in L}
    if len(who) == 2 and not owner: raise Refused(f"They belong to different people: {x['title']} is {(x.get('owner') or 'you') + chr(39) + 's' if x.get('owner') else 'yours'}, {y['title']} is {y['owner'] + chr(39) + 's' if y.get('owner') else 'yours'}. Who does it?", "which", slot="owner", args={"a": x["id"], "b": y["id"]}, choices=[{"id": w, "kind": "person", "title": w} for w in sorted(who)], want="text")
    if x["client"] and y["client"] and x["client"] != y["client"]: raise Refused("They belong to two different clients. I keep them apart.", "denied")
    dd = sorted([d for d in (x.get("due"), y.get("due")) if d], key=lambda s: C.epoch(s)); src = list(dict.fromkeys([*(x.get("sources") or [x["source"]]), *(y.get("sources") or [y["source"]])])); ti = max((x["title"], y["title"]), key=len)
    t = store.put("task", {"title": ti, "due": dd[0] if dd else "", "why": "; ".join(dict.fromkeys(z["why"] for z in (x, y) if z.get("why"))), "sources": src, "merged": [y["id"]], "owner": "" if owner in ("", "you") else owner, "after": sorted({*(x.get("after") or []), *(y.get("after") or [])} - {x["id"], y["id"]}), "minutes": max(x.get("minutes") or 0, y.get("minutes") or 0) or None}, id=x["id"], client=x["client"] or y["client"], by="owner")
    [store.link(t["id"], r["id"], "from") for z in (x, y) for r in store.linked(z["id"])]; [store.link(t["id"], s, "from") for s in src if missions.ID.fullmatch(str(s))]; store.put("task", {"merged_into": t["id"]}, id=y["id"], by="owner"); store.drop(y["id"])
    return {"say": f"One task now: {t['title']}" + (f", {when_(t)}" if t["due"] else "") + "." + (f" The other date was {clock.say(C.epoch(dd[1]), False)}; I kept the earlier one." if len(dd) == 2 and dd[0][:10] != dd[1][:10] else "") + " Where both came from stays with it.", "task": t, "sources": src}


ERRAND = {"buy": r"\b(?:buy|get|pick up|order)\b", "post": r"\b(?:post office|parcel|package|ship|stamps)\b", "bank": r"\b(?:bank|deposit|cash)\b", "pharmacy": r"\b(?:pharmacy|prescription)\b", "phone": r"\b(?:call|phone|ring)\b", "office": r"\b(?:sign|notary|permit|licen[cs]e|register|passport)\b"}
@tool("errands_group", "Group errands that belong together, with an order that makes sense", PLAN, "read", {}, hear=[r"^(?:group|bundle|sort|batch) (?:my |the |all )?(?:similar )?(?:errands|tasks by place|trips|shopping)$", r"^plan my errands$"])
def errands_group(ctx):
    G, none = {}, []
    for t in open_():
        m = re.search(r"\b(?:at|in|from) (?:the )?([a-z][\w' ]+?)(?: (?:today|tomorrow|before|by|on)\b.*)?$", t["title"], re.I); kind = next((k for k, x in ERRAND.items() if re.search(x, t["title"], re.I)), None); spot = t.get("place") or (m[1] if m and kind else None)
        if spot: G.setdefault(re.sub(r"^the ", "", spot.lower()), []).append(t)
        elif kind == "phone": G.setdefault("by phone", []).append(t)
        elif kind: none.append(t)
    if not G and not none: return {"say": "I see no errands on your list.", "groups": [], "unknown": []}
    L = sorted([{"place": k, "tasks": rank(v)} for k, v in G.items()], key=lambda g: (g["place"] == "by phone", min(due(t) or 9e15 for t in g["tasks"]), -len(g["tasks"]))); mins = lambda g: sum(size(t) or 0 for t in g["tasks"])
    return {"say": (f"{n_(len(L), 'group')}, in this order: " + "; ".join(f"{i}. {cap(g['place'])}: {', '.join(t['title'] for t in g['tasks'])}" + (f" ({clock.length(mins(g))})" if mins(g) else "") for i, g in enumerate(L, 1)) + ". What is due first comes first; calls you can do anywhere." if L else "No errand has a place yet.") + (f" I do not know where: {', '.join(t['title'] for t in none)}. Tell me the place and I put {'it' if len(none) == 1 else 'them'} in." if none else ""), "groups": L, "unknown": none, "items": [t for g in L for t in g["tasks"]] + none}


@tool("one_thing", "One thing that fits into the time you have", PLAN, "read", {"length": T}, need=["length"], hear=[r"^(?:give|find|show|tell) me (?:one |a |some)?(?:thing|task|something)? ?(?:to do |i can do )?(?:for|in|that takes|within) (?P<length>.+?)$", r"^i have (?:only |just )?(?P<length>(?:\d+|half|an?|[a-z]+) ?(?:min\w*|an hour|hours?))(?: (?:now|free|left))?(?:,? what (?:can|should) i do)?$"])
def one_thing(ctx, length):
    n = clock.minutes(length)
    if not n: raise Refused("How many minutes do you have?", "which", slot="length", want="text")
    L = [t for t in rank(open_()) if not t["stuck"]]; fit = [t for t in L if size(t) and size(t) <= n]; blind = [t for t in L if not size(t)]
    if fit: t = fit[0]; return {"say": f"{t['title']}, {clock.length(size(t))}" + (f": {', '.join(t['because'])}" if t["because"] else "") + ". Say \"start\" and I set the timer.", "task": t, "items": [t], "ask": {"tool": "focus_start", "args": {"minutes": min(n, max(5, size(t))), "title": t["title"]}, "yes": {}, "slot": "title", "choices": []}}
    small = min((t for t in L if size(t)), key=size, default=None)
    return {"say": f"Nothing on your list is known to fit into {clock.length(n)}." + (f" The shortest is {small['title']} with {clock.length(size(small))}; you could start it." if small else "") + (f" {n_(len(blind), 'task')} {'has' if len(blind) == 1 else 'have'} no length: {', '.join(t['title'] for t in blind[:3])}. Tell me, for example: {low(blind[0]['title'])} takes 15 minutes." if blind else ""), "task": None, "items": [x for x in [small, *blind[:3]] if x]}


# ------------------------------------------------------------------ before the call, and room for more
@tool("before_that", "What you were doing before the call or meeting, and back to it", ME, "write", {"what": T}, hear=[r"^what was i (?:doing|working on|busy with) before (?:the |my |that )?(?P<what>(?:last )?(?:call|meeting|appointment|break|interruption).*?)$", r"^(?:take me |go )?back to (?:what i was doing|where i was) before (?:the |my |that )?(?P<what>.+?)$"])
def before_that(ctx, what=""):
    now = time.time(); L = [e for e in A.between(A._now() - dt.timedelta(1), A._now()) if not e["day"] and e["at"] <= now]; T0 = lambda k: C.epoch(k["at_time"]) if k.get("at_time") else k["made"]; K = sorted([k for k in store.find("call", scope="real", limit=50) if now - 12 * 3600 < T0(k) <= now], key=T0, reverse=True); at = max([e["at"] for e in L[-1:]] + [T0(k) for k in K[:1]], default=None); at = at or max((m["made"] for m in store.find("chat", limit=1)), default=now); name = L[-1]["title"] if L and L[-1]["at"] == at else missions.name(K[0]) if K else "that"
    H = [c for c in store.find("chat", limit=500) if c["made"] < at and (c.get("things") or c.get("project"))]; M = [m for m in store.find("mission", limit=200) if m["made"] < at and m["source"] != "schedule" and m["at"] > at - DAY]; c = H[0] if H else None
    if not c: raise Refused(f"I saw nothing you did before {name}.", "bad_input")
    p = store.get(c.get("project") or ""); things = [x for x in c.get("things") or [] if x.get("path") or not (store.get(x.get("id") or "") or {"gone": True})["gone"]]; t = next((r for x in things if x["kind"] == "task" and (r := store.get(x["id"]))), None); over = p and p.get("status") in context.OVER; m = next((m for m in M if m["id"] == c.get("mission") or m["status"] in (*missions.OPEN, "paused")), None)
    if p and not over: store.meta("project_now", p["id"])
    context.keep(things=things); return {"say": f"Before {name} ({clock.say(at)}) you asked: \"{c['text'][:120]}\"" + (f", in {p['title']}" if p else "") + "." + (f" You were at: {t['title']}." if t and t.get("status") != "done" else "") + (f" {m['title']} is still {m['status']}; say resume." if m else "") + (f" {p['title']} was closed since then, so I did not open it again." if over else ""), "items": [*([t] if t else []), *([m] if m else []), *([p] if p and not over else []), *[r for x in things if (r := context.record(x)) and r["id"] != (t or {}).get("id")]][:8], "project": None if over else p, "chat": c["id"], "at": at}


@tool("room_for", "Can you take another project: the work you promised against the free time", PLAN, "read", {"weeks": {"type": "integer", "minimum": 1, "maximum": 12}, "hours": {"type": "integer", "minimum": 1, "maximum": 400}}, hear=[r"^(?:can|could|should) (?:i|we) (?:take|accept|handle|fit)(?: in| on)? (?:another|a new|one more|more) (?:project|client|job|work)s?(?: (?:of|with|for) (?P<hours>\d+) hours?)?(?: (?:now|this month))?$", r"^do i have (?:time|room|capacity) for (?:another|a new|one more) (?:project|client|job)$"])
def room_for(ctx, weeks=4, hours=None):
    note = A._need_calendar(); free = sum(b - a for a, b in A.free(30, weeks * 7)) / 3600; L = [t for t in open_() if not t.get("owner") and (due(t) or 0) < time.time() + weeks * 7 * DAY]; known, blind = [t for t in L if size(t)], [t for t in L if not size(t)]; work = sum(size(t) for t in known) / 60; mean = work / len(known) if len(known) >= 3 else None; left = free - work
    say = f"The next {weeks} weeks have {free:.0f} free hours; {n_(len(known), 'task')} with a length take {work:.1f}."
    if len(blind) > len(known): say += f" But {n_(len(blind), 'task')} {'has' if len(blind) == 1 else 'have'} no length, so I cannot say yes: {', '.join(t['title'] for t in blind[:3])}. Tell me how long they take."; v = None
    else: rest = left - (len(blind) * mean if blind and mean else 0); v = rest >= (hours or 1) and rest > free * .15; say += (f" {n_(len(blind), 'task')} without a length counted like the others." if blind else "") + (f" {'Yes' if v else 'No'}: {rest:.0f} hours stay open" + (f", you need {hours}." if hours else ". How many hours does the new one need?"))
    return {"say": say + note, "free": round(free, 1), "work": round(work, 1), "answer": v, "no_length": [t["id"] for t in blind], "items": blind[:5], **({"ask": {"tool": "room_for", "args": {"weeks": weeks}, "slot": "hours", "want": "minutes", "choices": []}} if v is not None and not hours else {})}


@tool("remind_before", "Remind you before a deadline; when the deadline moves, the reminder moves along", PLAN, "write", {"what": T, "before": T}, hear=[r"^remind me (?:(?P<before>(?:an? |one |two |three |\d+ |half an )(?:min\w*|hours?|days?|weeks?)) )?before (?:the |my |our )?(?P<what>.+?)$"])
def remind_before(ctx, what="", before=""):
    W = re.sub(r"\b(?:deadline|due date|client|date|is due|starts?|begins?)\b", " ", what, flags=re.I).strip(); L = []
    if W: L = [r for r in context.named(W, ("task", "event", "subscription", "agreement", "milestone", "bill", "invoice")) if moment(r)] or [t for r in context.named(W, ("project", "contact")) for t in open_() if t.get("due") and (t.get("project") == r["id"] or r["client"] and t["client"] == r["client"])]
    else: L = [t for t in open_() if t.get("due") and ("client" not in what.lower() or t["client"])]
    L = sorted([r for r in L if moment(r) > time.time()], key=moment)
    if not L and re.search(r"\brenew", what, re.I):
        L = sorted([r for k in ("agreement", "subscription") for r in store.find(k, scope="real", limit=1000) if r.get("status", "active") not in context.OVER and moment(r) > time.time()], key=moment); V = set(context.words(re.sub(r"\b(?:annual|yearly|monthly|contract|renewal|renews?)\b", " ", what, flags=re.I))); L = [r for r in L if V & set(context.words(missions.name(r)))] or L
        if len(L) > 1 and not V: context.which("renewal", L, "what")
    if not L and (o := next((r for k in ("subscription", "agreement") for r in store.find(k, scope="real", limit=1000) if r.get("status") in context.OVER and ("renew" in what.lower() and not V or V & set(context.words(missions.name(r))))), None) if re.search(r"\brenew", what, re.I) else None): raise Refused(f"{missions.name(o)} is canceled already" + (f", since {clock.say(C.epoch(o['ended']), False)}" if o.get("ended") else "") + ", so there is no renewal to remind you of.", "bad_input")
    if not L: raise Refused(f"I know no date for {what}. Tell me the day.", "bad_input")
    if not before and L[0]["kind"] in ("agreement", "subscription"): before = f"{max(7, int(L[0].get('notice_days') or 0) + 3)} days"
    r, m = L[0], re.search(r"week|day", before or "day"); num = clock.minutes(before) or (lambda k: k * (10080 if "week" in before else 1440))(int(re.match(r"\d+", before)[0]) if re.match(r"\d", before) else {"two": 2, "three": 3}.get(before.split()[0] if before else "", 1)); at = moment(r) - num * 60
    x = store.put("reminder", {"title": f"Before: {missions.name(r)}", "of": r["id"], "before": num, "on": True, "told": None}, key=f"before:{r['id']}", client=r["client"], by=ctx["agent"], source=r["id"]); store.link(x["id"], r["id"], "about")
    return {"say": f"I remind you {clock.say(max(at, time.time()))}, before {missions.name(r)} ({clock.say(moment(r), len(str(r.get('due') or r.get('start') or '')) > 10)}). {terms(r)}If that day moves, the reminder moves too.", "reminder": x, "at": at, "record": r}
def terms(r):
    """what was agreed, for a contract or a subscription, and what to do about it"""
    if r["kind"] not in ("agreement", "subscription"): return ""
    c = r.get("cents"); return "The terms: " + ", ".join(x for x in (c and f"${c / 100:,.2f}", r.get("every") and f"every {r['every']}", r.get("terms"), r.get("notice_days") and f"{r['notice_days']} days' notice") if x) + ". " + ("It renews by itself: if you do not want it, cancel it before that day. " if r.get("auto") or r["kind"] == "subscription" and r.get("auto") is not False else "Next step: decide if you keep it, and ask for new terms if you do. ")
def moment(r):
    s = next((r[k] for k in ("due", "start", "renews", "next", "until", "launch") if isinstance(r.get(k), str) and re.match(r"\d{4}-\d\d-\d\d", r[k])), None); return (C.epoch(s) + (9 * 3600 if len(s) == 10 else 0)) if s else 0
def reminders(now=None):
    now = now or time.time()
    for x in store.find("reminder", limit=1000, on=True):
        r = store.get(x["of"])
        if not r or r["gone"] or r.get("status") in context.OVER: store.put("reminder", {"on": False}, id=x["id"], keep=False); continue
        m = moment(r)
        if m and now >= m - x["before"] * 60 and x.get("told") != m: store.put("reminder", {"told": m}, id=x["id"], keep=False); missions.tell((f"{missions.name(r)} is {'due' if r['kind'] == 'task' else 'on'} {clock.say(m)}. " + terms(r)).strip() if now < m else f"{missions.name(r)} was due {clock.say(m)}.", r["id"])
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ != "reminders"] + [reminders]


# ------------------------------------------------------------------ goals, what was put off, what proves it
@tool("goal_set", "Keep a goal", PLAN, "write", {"goal": T}, need=["goal"], hear=[r"^(?:my|our|the) goal is(?: to)? (?P<goal>.+?)$", r"^i want to (?:reach|achieve) (?P<goal>.+?)$"])
def goal_set(ctx, goal):
    w = clock.at(goal); m = re.search(r"\$?\b(\d[\d,]*)\b(?!:|\s*(?:am|pm))|\b(two|three|four|five|six|seven|eight|nine|ten|twelve|twenty)\b", re.sub(re.escape(w.words), " ", goal.lower()) if w else goal.lower()); n = int((m[1] or "0").replace(",", "") or 0) or clock.NUM.get(m[2] or "", 0) if m else None
    g = store.put("goal", {"title": cap(goal), "by_day": iso(w.start)[:10] if w else "", "number": n or None, "done": 0, "status": "active"}, key=f"goal:{goal.lower()[:120]}", by="owner", source="said"); return {"say": f"Your goal: {goal}." + (f" By {clock.say(w.start, False)}." if w else " It has no day yet.") + " Say: turn this goal into a weekly plan.", "goal": g}
@tool("goal_plan", "Turn a goal into weeks, each with something you can count", PLAN, "write", {"goal": T, "by_day": T, "number": {"type": "integer", "minimum": 1}}, hear=[r"^(?:turn|make|break|split) (?P<goal>(?:this|that|the|my) goal(?: .+?)?) (?:down )?(?:into|to) (?:a )?(?:weekly plan|weeks|weekly steps|milestones)$"])
def goal_plan(ctx, goal="", by_day="", number=None):
    w = re.sub(r"\b(?:this|that|the|my|goal|of|to)\b", " ", goal, flags=re.I).strip(); L = context.named(w, ("goal",)) if w and not missions.ID.fullmatch(goal) else [store.get(goal)] if missions.ID.fullmatch(goal) else store.find("goal", limit=5, status="active")
    if not L: raise Refused("Which goal? Say: my goal is to, and what you want.", "bad_input")
    g = L[0]; d = clock.at(by_day) if by_day and not re.fullmatch(r"\d{4}-\d\d-\d\d", by_day) else None; day = by_day if re.fullmatch(r"\d{4}-\d\d-\d\d", by_day or "") else iso(d.start)[:10] if d else g.get("by_day"); n = number or g.get("number")
    if not day: raise Refused(f"\"{g['title']}\" has no day. Until when?", "which", slot="by_day", want="time", args={"goal": g["id"], **({"number": number} if number else {})})
    if not n: raise Refused(f"How will we count it? Give me a number for \"{g['title']}\", for example how many.", "which", slot="number", want="minutes", args={"goal": g["id"], "by_day": day})
    end, now = dt.date.fromisoformat(day), dt.date.today(); weeks = max(1, -(-(end - now).days // 7)); left = max(0, n - (g.get("done") or 0))
    if end <= now: raise Refused("That day is over. Until when?", "which", slot="by_day", want="time", args={"goal": g["id"]})
    out, at = [], 0
    for i in range(1, weeks + 1):
        to = -(-left * i // weeks); x = min(end, now + dt.timedelta(7 * i))
        out.append(store.put("target", {"title": f"{g['title'][:80]}: {to + (g.get('done') or 0)} of {n}", "due": x.isoformat(), "count": to - at, "total": to + (g.get("done") or 0), "goal": g["id"], "week": i, "status": "open"}, key=f"{g['id']}:week{i}", by=ctx["agent"], source=g["id"])); at = to
    for x in store.find("target", limit=500, goal=g["id"]):
        if x["week"] > weeks: store.drop(x["id"])
    g = store.put("goal", {"by_day": day, "number": n, "weeks": weeks}, id=g["id"], by="owner"); per = left / weeks
    return {"say": f"{g['title']}: {n_(weeks, 'week')} until {dstr(end)}. " + "; ".join(f"by {dt.date.fromisoformat(x['due']):%b} {dt.date.fromisoformat(x['due']).day}: {x['total']}" for x in out[:6]) + (" and so on" if weeks > 6 else "") + f". That is about {per:.1f} a week. Tell me how many you have, and I say if you are on the way.", "goal": g, "items": out}
@tool("goal_count", "Keep how far a goal is, and say if that is on the way", PLAN, "write", {"done": {"type": "integer", "minimum": 0}, "goal": T}, need=["done"], hear=[r"^(?:i have|i am at|i'm at|we have|we are at) (?P<done>\d+)(?: of (?:them|\d+))? (?:for|of|towards?) (?:the |my )?goal(?: (?P<goal>.+?))?$"])
def goal_count(ctx, done, goal=""):
    L = context.named(goal, ("goal",)) if goal else store.find("goal", limit=5, status="active")
    if not L: raise Refused("You have no goal yet.", "bad_input")
    g = store.put("goal", {"done": done, **({"status": "done"} if L[0].get("number") and done >= L[0]["number"] else {})}, id=L[0]["id"], by="owner"); M = sorted(store.find("target", limit=500, goal=g["id"]), key=lambda x: x["week"]); [store.put("target", {"status": "done"}, id=x["id"], by="owner") for x in M if x["total"] <= done and x["status"] != "done"]; past = [x for x in M if x["due"] <= dt.date.today().isoformat()]; want = past[-1]["total"] if past else 0; n = next((x for x in M if x["total"] > done), None)
    return {"say": "Reached. " * (g["status"] == "done") + f"{done} of {g.get('number') or '?'}: " + ("on the way" if done >= want else f"{want - done} behind the plan") + "." + (f" Next: {n['total']} by {dstr(dt.date.fromisoformat(n['due']))}." if n else ""), "goal": g, "behind": max(0, want - done)}


@tool("put_off", "What you keep putting off, and what is not yours to move", PLAN, "read", {}, hear=[r"^what (?:have|am|do|did) i (?:been )?(?:keep )?(?:avoid(?:ing|ed)?|putting off|put(?:ting)? off|postpon(?:ing|ed)|procrastinat\w+)(?: on)?$", r"^what do i keep (?:putting off|postponing|avoiding)$"])
def put_off(ctx):
    out = []
    for t in open_():
        V = [d for d in [*(h["data"].get("due") for h in store.history(t["id"])), t.get("due")] if d]; moved = sum(C.epoch(b) > C.epoch(a) for a, b in zip(V, V[1:])); old = (time.time() - due(t)) / DAY if due(t) and due(t) < time.time() else 0
        if moved >= 2 or old >= 5: out.append({**t, "moved": moved, "late_days": round(old), "stuck": stuck(t)})
    out.sort(key=lambda t: (-t["moved"], -t["late_days"])); own, wait = [t for t in out if not t["stuck"] or t["stuck"][0] == "missing"], [t for t in out if t["stuck"] and t["stuck"][0] != "missing"]; how = lambda t: f"{t['title']} (" + ", ".join(x for x in (t["moved"] and f"moved {t['moved']} times", t["late_days"] and f"{n_(t['late_days'], 'day')} late", t["stuck"] and t["stuck"][1]) if x) + ")"
    return {"say": ("You keep putting off: " + "; ".join(map(how, own[:4])) + ". Say the first ten minutes of it and I put them in your day." if own else "You are not putting anything off." if not wait else "Nothing of yours.") + (f" Not you: {'; '.join(map(how, wait[:3]))}." if wait else ""), "items": own, "waiting": wait}


@tool("done_proof", "What proves that something is done", PLAN, "read", {"task": T}, hear=[r"^(?:what|which) (?:proves|shows|is the (?:proof|evidence)) (?:that )?(?P<task>.+?) (?:is|was) (?:really )?(?:done|finished|ready|complete)$", r"^how do (?:i|we) know (?:that )?(?P<task>.+?) is (?:really )?done$"])
def done_proof(ctx, task=""):
    closed = [t for t in store.find("task", scope="real", limit=2000) if t.get("status") == "done"]; t = one("task", task, "task", closed=True) if task and not re.fullmatch(r"(?:this|that|it)", task, re.I) else next((r for x in context.talk()["things"] if x["kind"] == "task" and (r := context.record(x))), None) or (max(closed, key=lambda t: t["at"]) if closed else None)
    if not t: raise Refused("Which task?", "which", slot="task", want="text")
    P = [r for r in [*store.linked(t["id"]), *filter(None, map(store.get, t.get("proof") or []))] if r["kind"] in ("file", "draft", "brief", "mission", "site", "approval", "check", "payment")]; m = next((r for r in P if r["kind"] == "mission"), None) or (store.get(str(t["source"])) if str(t["source"]).startswith("mission") else None); P = [r for r in P if r["kind"] != "mission"] + [x for s in (m or {}).get("steps", []) if s["status"] == "done" for y in missions.things(s.get("out")) if (x := store.get(y.get("id") or "")) and x["kind"] in ("file", "draft", "brief", "site")]; hand = t["by"] == "owner" or not m
    crit = t.get("done_when") or []
    if t.get("status") != "done": return {"say": f"{t['title']} is not marked done." + (f" It is done when {'; '.join(crit)}." if crit else " Nobody wrote down what would prove it."), "items": [t], "proof": [], "criteria": crit}
    return {"say": (f"{t['title']}: done when {'; '.join(crit)}. " if crit else f"{t['title']} has no rule for when it is done. ") + (f"The proof: {', '.join(missions.name(r) for r in P[:4])}." if P else ("You marked it done yourself" if hand else "It was marked done by a mission") + ", and nothing is linked that proves it. Link a file to it if you want proof."), "items": [t, *P[:5]], "proof": [r["id"] for r in P], "criteria": crit, "by_hand": hand and not P}


@tool("project_close", "Close a finished project: done tasks go away, what is still owed is listed", PROJ, "write", {"project": T, "anyway": {"type": "boolean"}}, hear=[r"^(?:close|wrap up|archive) (?:this |the |my )?(?:finished |completed |old )?(?P<project>.*?) ?project$", r"^(?:this|the) project is (?:done|finished|complete)$"])
def project_close(ctx, project="", anyway=False):
    p = one("project", project if project.strip() and project not in ("this", "finished") else "this project") if project.strip() or context.project() or len([p for p in store.find("project", scope="real", limit=50) if p.get("status", "active") == "active"]) != 1 else next(p for p in store.find("project", scope="real", limit=50) if p.get("status", "active") == "active")
    from .tools_memory import promises
    N = {r["id"]: r for r in [*O._near(p)[0], *(store.find(None, client=p["client"], scope="real", limit=2000) if p["client"] else []), *(t for t in open_() if t.get("project") == p["id"])]}; own = lambda *k: [r for r in N.values() if r["kind"] in k]; T_ = own("task"); fin = [t for t in T_ if t.get("status") == "done"]; todo = [t for t in T_ if (t.get("status") or "open") != "done"]
    money = [r for r in own("invoice", "bill", "payment") if str(r.get("status")) not in ("paid", "void", "cancelled", "done")]; name = p["title"].lower(); again = [r for r in [*own("subscription", "agreement"), *(r for r in own("invoice") if r.get("every"))] if r.get("status", "active") not in context.OVER and (r.get("until") or "9") > dt.date.today().isoformat()] + [s for s in store.find("schedule", on=True, limit=300) if name in json_(s).lower() or p["client"] and f'"{p["client"]}"' in json_(s) or p["id"] in json_(s)]
    c = next((x for x in store.find("contact", limit=5000) if p["client"] and x["client"] == p["client"]), None); prom = [q for q in (promises(c) if c else []) if q.get("sure") and not q.get("done") and not any(set(context.words(q["title"])) & set(context.words(t["title"])) for t in T_)]; owed = [*todo, *[m for m in money if m not in again]]
    base = {"project": p, "items": [*owed, *again][:12], "owed": [r["id"] for r in owed], "running": [r["id"] for r in again]}; say = (f" Still open: {'; '.join(missions.name(r) for r in owed[:5])}." if owed else "") + (f" Promised and not on your list: {'; '.join(q['title'] for q in prom[:3])}." if prom else "") + (f" Still running by itself: {'; '.join(missions.name(r) for r in again[:3])}. I did not stop {'it' if len(again) == 1 else 'them'}; say so if I should." if again else "")
    [store.put("task", {"away": True}, id=t["id"], by=ctx["agent"]) for t in fin]
    if (owed or prom) and not anyway: return {**base, "say": f"{p['title']}: {n_(len(fin), 'done task')} put away. I left the project open." + say + " Close it anyway?", "closed": False, "ask": {"tool": "project_close", "args": {"project": p["id"]}, "yes": {"anyway": True}, "slot": "project", "choices": []}}
    p = store.put("project", {"status": "done", "closed": iso(time.time())}, id=p["id"], by="owner"); store.meta("project_now") == p["id"] and store.meta("project_now", None); return {**base, "project": p, "say": f"{p['title']} is closed. {n_(len(fin), 'done task')} put away; everything can still be found." + say, "closed": True}
def json_(s): import json; return json.dumps({k: s.get(k) for k in ("title", "goal", "steps")}, default=str)


# ------------------------------------------------------------------ the week, the month, the next morning
@tool("review_day", "Make a weekday your review day, with its steps and a time", PLAN, "write", {"day": T, "at": T, "on": {"type": "boolean"}}, need=["day"], hear=[r"^(?:make|use|keep) (?P<day>(?:mon|tues|wednes|thurs|fri|satur|sun)day)s? (?:a |my |as |the )*(?:review|reflection|planning) days?(?: at (?P<at>.+?))?$"])
def review_day(ctx, day, at="16:00", on=False):
    st = missions.step; S = [st("free", "review_skip", say="Is it a holiday?"), st("good", "week_good", {}, ["free"], say="What went well"), st("tidy", "week_tidy", {}, ["free"], say="What needs tidying"), st("off", "put_off", {}, ["free"], say="What was put off"), st("next", "dates_ahead", {}, ["free"], say="Which dates come")]; k = day.lower()[:3]; from .tools_core import when as w_; x = w_(at if re.search(r"[ap]m|:", at) else f"at {at}"); hour = f"{x:%H:%M}" if x else "16:00"
    r = store.put("routine", {"title": f"{cap(day.rstrip('s'))} review", "steps": S, "params": {}, "goal": "The weekly review"}, key="weekly review", by="owner"); s = missions.schedule(r["title"], S, {"every": k, "at": hour}, ctx["agent"], key="weekly review", goal=r["title"], routine=r["id"]); s = store.put("schedule", {"on": bool(on), "last": time.time()}, id=s["id"], by="owner"); n = missions.coming(s["when"])
    return {"say": f"{r['title']}: what went well, what needs tidying, what was put off, which dates come. " + (f"It runs every {cap(day.rstrip('s'))} at {store.nice(dt.datetime.fromtimestamp(n), '%I:%M %p')}, next on {clock.say(n, False)}; on a holiday it moves to the next working day." if on else f"I propose every {cap(day.rstrip('s'))} at {store.nice(dt.datetime.fromtimestamp(n), '%I:%M %p')}. Shall I turn it on?"), "routine": r, "schedule": s, **({} if on else {"ask": {"tool": "review_day", "args": {"day": day, "at": hour}, "yes": {"on": True}, "slot": "at", "want": "time", "choices": []}})}
def holiday(d):
    """the US holidays on which offices are closed -> the name or None"""
    nth = lambda m, w, k: (lambda f: f + dt.timedelta((w - f.weekday()) % 7 + 7 * (k - 1)))(dt.date(d.year, m, 1)); last = dt.date(d.year, 5, 31); H = {dt.date(d.year, 1, 1): "New Year's Day", nth(1, 0, 3): "Martin Luther King Day", nth(2, 0, 3): "Presidents' Day", last - dt.timedelta(last.weekday()): "Memorial Day", dt.date(d.year, 6, 19): "Juneteenth", dt.date(d.year, 7, 4): "Independence Day", nth(9, 0, 1): "Labor Day", nth(11, 3, 4): "Thanksgiving", dt.date(d.year, 12, 25): "Christmas Day"}; return H.get(d)
def off(d):
    """is that day free by his own calendar, his rules, or a holiday? -> why, or None"""
    if h := holiday(d): return h
    if any(r.get("dow") == d.weekday() for r in store.find("rule", scope="real", about="calendar", on=True)): return f"you keep {d:%A} free"
    a = dt.datetime.combine(d, dt.time()).astimezone(); e = next((e for e in A.between(a, a + dt.timedelta(1)) if e["day"] and re.search(r"\b(?:off|vacation|holiday|out of office|pto|day free)\b", e["title"], re.I)), None); return e["title"] if e else None
def workday(d):
    """the next day that is not off, from d on"""
    while d.weekday() > 4 or off(d): d += dt.timedelta(1)
    return d
@tool("review_skip", "On a holiday the review moves to the next working day", PLAN, "write", {})
def review_skip(ctx):
    h = off(dt.date.today())
    if not h: return {"say": "A normal day."}
    d = workday(dt.date.today() + dt.timedelta(1)); r = next(iter(store.find("routine", limit=1, key="weekly review")), None) or next((r for r in store.find("routine", limit=100) if r["key"] == "weekly review"), None); at = dt.datetime.combine(d, dt.time(9)).timestamp()
    if r: missions.schedule(r["title"], [s for s in r["steps"] if s["id"] != "free"] and [{**s, "need": []} for s in r["steps"] if s["id"] != "free"], {"once": at}, ctx["agent"], key=f"review:{d}", goal=r["title"])
    raise Refused(f"Today is off ({h}). The review moves to {clock.say(at)}.", "denied")


@tool("week_good", "What went well this week: only what is really done, and what is still open", ME, "read", {"days": {"type": "integer", "minimum": 1, "maximum": 62}}, hear=[r"^what (?:went|did go|has gone) well(?: (?:this|last) week)?$", r"^(?:my )?(?:weekly|week's) (?:wins|reflection)$"])
def week_good(ctx, days=7):
    since = time.time() - days * DAY; T_ = store.find("task", scope="real", limit=3000); done = [t for t in T_ if t.get("status") == "done" and (C.epoch(t["ended"]) if t.get("ended") else t["at"]) > since]; back = [t for t in T_ if (t.get("status") or "open") != "done" and any(h["data"].get("status") == "done" and h["at"] > since for h in store.history(t["id"]))]
    M = [m for m in store.find("mission", limit=500) if m["status"] == "done" and (m.get("ended") or 0) > since and m["source"] != "schedule"]; sure = [m for m in M if m.get("sure") == "checked"]; F = [p for p in store.find("payment", scope="real", limit=500) if p["at"] > since and p.get("status") == "paid"]; late = [t for t in open_() if due(t) and due(t) < time.time() and t not in back]
    return {"say": (f"{n_(len(done), 'task')} done: {'; '.join(t['title'] for t in done[:4])}. " if done else "No task was finished. ") + (f"{n_(len(M), 'mission')} finished, {len(sure)} of them checked. " if M else "") + (f"{n_(len(F), 'payment')} came in. " if F else "") + (f"Opened again after it was done, so it does not count: {'; '.join(t['title'] for t in back[:3])}. " if back else "") + (f"Still open and late: {'; '.join(t['title'] for t in late[:3])}." if late else "Nothing is late."), "items": [*done, *M][:12], "again": [t["id"] for t in back], "late": [t["id"] for t in late], "checked": [m["id"] for m in sure]}


@tool("dates_ahead", "Which deadlines come, by week and by who does it", PLAN, "read", {"days": {"type": "integer", "minimum": 7, "maximum": 120}}, hear=[r"^(?:which|what) (?:deadlines|milestones|due dates|dates) (?:are|is)? ?(?:approaching|coming(?: up)?|ahead|next)(?: (?:this|next) (?:month|week))?$", r"^(?:plan|show) (?:my |the )?(?:next |coming )?month(?:'s deadlines)?$"])
def dates_ahead(ctx, days=31):
    now, hi = time.time(), time.time() + days * DAY; L = [{"id": r["id"], "kind": r["kind"], "title": missions.name(r), "at": moment(r), "who": r.get("owner") or "you", "needs": (r.get("needs") or "").lower(), "client": r["client"]} for k in ("task", "milestone", "target") for r in store.find(k, scope="real", limit=2000) if (r.get("status") or "open") != "done" and now < moment(r) < hi] + [{"id": p["id"], "kind": "project", "title": f"{p['title']} goes live", "at": moment({"launch": p.get("launch") or p.get("due")}), "who": p.get("owner") or "you", "needs": "", "client": p["client"]} for p in store.find("project", scope="real", limit=300) if p.get("status", "active") == "active" and now < moment({"launch": p.get("launch") or p.get("due")}) < hi]; L.sort(key=lambda x: x["at"]); W = {}
    for x in L: d = dt.date.fromtimestamp(x["at"]); W.setdefault(d - dt.timedelta(d.weekday()), {}).setdefault(x["who"], []).append(x)
    clash = [(a, b) for i, a in enumerate(L) for b in L[i + 1:] if a["needs"] and a["needs"] == b["needs"]] + [(a, b) for i, a in enumerate(L) for b in L[i + 1:] if a["who"] == b["who"] != "you" and dt.date.fromtimestamp(a["at"]) == dt.date.fromtimestamp(b["at"])]
    return {"say": (f"{n_(len(L), 'date')} in the next {days} days. " + " ".join(f"Week of {w:%b} {w.day}: " + "; ".join(f"{'you' if o == 'you' else o}: {', '.join(x['title'] + f' ({dt.date.fromtimestamp(x[chr(97) + chr(116)]):%a})' for x in v[:4])}" for o, v in P.items()) + "." for w, P in list(W.items())[:5]) if L else f"No dates in the next {days} days.") + (f" Careful: {clash[0][0]['title']} and {clash[0][1]['title']} both need {clash[0][0]['needs'] or clash[0][0]['who'] + ' on the same day'}." if clash else ""), "items": L, "weeks": [{"from": str(w), "by": P} for w, P in W.items()], "clash": [[a["id"], b["id"]] for a, b in clash]}


@tool("day_keep", "Keep a whole weekday free: no plan and no proposal goes there", PLAN, "write", {"day": T, "on": {"type": "boolean"}}, need=["day"], hear=[r"^keep (?:my |every |all )?(?P<day>(?:mon|tues|wednes|thurs|fri|satur|sun)day)s? (?:free|clear|for myself|for my family|off)$", r"^no work on (?P<day>(?:mon|tues|wednes|thurs|fri|satur|sun)day)s?$"])
def day_keep(ctx, day, on=True):
    i = clock.DAYS.index(day.lower().rstrip("s") if day.lower().rstrip("s") in clock.DAYS else day.lower()); d = cap(clock.DAYS[i]); r = store.put("rule", {"about": "calendar", "dow": i, "part": d, "from": "00:00", "to": "23:59", "on": on, "title": f"Keep {d} free"}, key=f"calendar:day{i}", by=ctx["agent"])
    if not on: return {"say": f"{d} is open again.", "rule": r["id"]}
    now = A._now(); L = [e for e in A.between(now, now + dt.timedelta(42)) if dt.date.fromtimestamp(e["at"]).weekday() == i]; G = {}; [G.setdefault(e["title"], []).append(e) for e in L]; T_ = [t for t in open_() if due(t) and dt.date.fromtimestamp(due(t)).weekday() == i and due(t) > time.time()]
    return {"say": f"{d}s are yours: I propose nothing there." + (" Already there: " + "; ".join(f"{t}, {'every week' if len(v) > 2 else clock.say(v[0]['at'], not v[0]['day'])}" for t, v in list(G.items())[:3]) + ". I left it alone." if G else "") + (f" {T_[0]['title']} is due on a {d}; do you want it a day earlier?" if T_ else ""), "rule": r["id"], "already": L, "tasks": [t["id"] for t in T_]}


@tool("first_tomorrow", "Prepare the first thing for the next working day: where you are now and what comes next", ME, "write", {"what": T}, hear=[r"^(?:prepare|set up|choose|get ready) (?:tomorrow'?s |my )first (?:move|step|thing|task)(?: (?:for )?tomorrow)?(?::? (?P<what>.+?))?$"])
def first_tomorrow(ctx, what=""):
    d0 = dt.date.today() + dt.timedelta(1); d = workday(d0); why = (off(d0) or f"a {d0:%A}") if d != d0 else None; L = [t for t in rank(open_()) if not t["stuck"]]; t = one("task", what, "what") if what else L[0] if L else None; p = context.project(); c = context.talk(); at = dt.datetime.combine(d, dt.time(9)).astimezone()
    x = store.put("handoff", {"title": f"First on {dstr(d)}" + (f": {t['title']}" if t else ""), "for_day": d.isoformat(), "task": t and t["id"], "project": p and p["id"], "things": c["things"][:8], "words": c["words"], "drafts": [y["id"] for y in store.find("draft", scope="real", limit=30) if y.get("status") == "draft" and y["at"] > time.time() - DAY][:5]}, key="first move", by=ctx["agent"]); t and store.link(x["id"], t["id"], "first")
    return {"say": (f"Tomorrow is off ({why}), so this is for {dstr(d)}: " if why else "First thing tomorrow: ") + (f"{t['title']}" + (f" ({', '.join(t.get('because') or [])})" if t.get("because") else "") + "." if t else "nothing on your list can be done yet.") + (f" {p['title']} and what you had open are kept with it." if p else " What you had open is kept with it.") + " Say \"pick up where I left off\".", "handoff": x, "task": t, "day": d.isoformat(), "items": [y for y in (t, p) if y]}
