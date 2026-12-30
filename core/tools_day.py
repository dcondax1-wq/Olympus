"""The calendar as an assistant uses it: free time with his rules, preparation, moved meetings, time zones, a week that fits. Nothing here invites anybody or writes into a calendar:
an appointment is a draft with a file he adds with one tap; a plan is a proposal until he says "do the plan"."""
import datetime as dt, re, time, zoneinfo
from . import connections as C, store, tools_accounts as A, when as clock
from .tools import Refused, tool

PLAN, TEXT, DAY = "Planning", {"type": "string", "maxLength": 300}, 86400
CLOCK = lambda t: clock.say(t).split(", ")[-1]
_words = lambda s: {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) > 2 and w not in ("the", "for", "and", "with", "this", "that", "client", "meeting", "call", "appointment", "next", "today", "tomorrow", "project", "check")}
which = lambda what, L: {"ok": False, "kind": "which", "say": f"Which {what}: " + ", or ".join(x[1] for x in L[:4]) + "?", "options": [{"id": i, "title": t} for i, t in L], "choices": [{"id": i, "title": t} for i, t in L]}


def person(name):
    """(contact, None) or (None, a question). Two people with one name: the one he had a call, a meeting or a mail with in the last or next two weeks, if that is only one of them; the answer always says the full name"""
    if str(name).startswith("contact_") and (r := store.get(name)): return r, None                     # picked from a question
    n = (name or "").strip().lower(); L = [c for c in store.find("contact", scope="real", limit=10000) if re.search(rf"\b{re.escape(n)}\b", f"{c.get('name', '')} {c.get('company', '')}".lower())] if n else []
    if len(L) > 1: L = [c for c in L if near(c)] or L
    if not L: raise Refused(f"I know nobody called {name}.", "bad_input")
    return (L[0], None) if len({c.get("name") for c in L}) == 1 else (None, {**which("one", [(c["id"], full(c)) for c in L]), "of": name})
full = lambda c: c.get("name", "") + (f" ({c['company']})" if c.get("company") else "")
def near(c):
    now = A._now(); mails = {*c.get("emails", []), c.get("email")} - {None}
    return any(about(e, c) for e in A.between(now - dt.timedelta(14), now + dt.timedelta(14))) or any(mails & set(t["who"]) and t["last"]["at"] > now.timestamp() - 14 * DAY for t in store.find("thread", scope="real", limit=2000)) or any(c.get("name", "\0").lower() in f"{r.get('title', '')} {r.get('text', '')}".lower() for r in store.find("call", scope="real", limit=300) if r["at"] > time.time() - 14 * DAY)
def about(e, c): t = e["title"].lower(); return c.get("name") in (e.get("with") or []) or any(x and x.lower() in t for x in (c.get("name"), c.get("company")))


def event(words="", days=60, back=0):
    """the appointment he means: the next one that shares the most words; "my next call" = the next with a person in it"""
    now = A._now(); L = [e for e in A.between(now - dt.timedelta(back), now + dt.timedelta(days)) if not e["timer"] and (back or C.epoch(e["end"]) > now.timestamp())]; W = _words(words)
    if not W: L = [e for e in L if not e["day"]]; C_ = store.find("contact", scope="real", limit=10000); return next((e for e in L if e.get("with") or re.search(r"\b(call|meeting|with)\b", e["title"], re.I) or any(about(e, c) for c in C_)), L[0] if L else None)
    n = [(len(W & _words(f"{e['title']} {e.get('place') or ''} {' '.join(e.get('with') or [])}")), e) for e in L]; best = max((k for k, _ in n), default=0); return next((e for k, e in n if k == best), None) if best else None
def need(words, **k):
    if e := event(words, **k): return e
    raise Refused(f"I see no appointment about {words}." if words else "I see no appointment ahead.", "bad_input")


# ------------------------------------------------------------------ free time
@tool("time_find", "Find a free time for a length and a part of a day, or three times to offer somebody", PLAN, "read", {"length": TEXT, "when": TEXT, "who": TEXT},
      hear=[r"^(?:find|show|give)(?: me)? (?P<length>(?:an? |half |\d|quarter|ninety|[a-z]+[- ](?:min|hour))[\w\s.-]*?(?:min\w*|hours?)(?: and a half)?)(?: free)? (?P<when>(?:this|tomorrow|on|next|today|tonight)\b.+)", r"(?:find|offer|give)(?: me)? (?:three|some|a few) (?:options|times|slots) (?:for|to) (?P<who>[A-Z][\w' ]+)"])
def time_find(ctx, length="", when="", who=""):
    n = clock.minutes(length) or 30; now = A._now(); note = A._need_calendar()
    if who:
        c, ask = person(who)
        if ask: return ask
        days, out = set(), []
        for a, b in A.free(n, 10, gap=10):
            d = dt.date.fromtimestamp(a)
            if d not in days and a > now.timestamp() + 3 * 3600: days.add(d); out.append(a)
            if len(out) == 3: break
        body = f"Hi {c['name'].split()[0]},\n\nWould one of these work for you?\n" + "\n".join(f"- {clock.say(a)}" for a in out) + f"\n\nIt takes about {clock.length(n)}.\n"
        d = store.put("draft", {"type": "mail", **A.sender(), "title": f"Times for {c['name']}", "to": c.get("email") or next(iter(c.get("emails", [])), ""), "body": body, "status": "draft", "times": [A._iso(a) for a in out]}, key=f"times:{c['id']}", client=c.get("client", ""), by=ctx["agent"]); store.link(d["id"], c["id"], "about")
        return {"say": f"{len(out)} times for {full(c)}: " + "; ".join(clock.say(a) for a in out) + f". I cannot see their calendar, so they are only free on your side. The draft is ready; nothing is sent.{note}", "draft": d["id"], "times": d["times"], "body": body}
    w = clock.at(when, now) or clock.at("today", now); lo, hi = max(w.start, now).timestamp(), (w.end or w.start + dt.timedelta(1)).timestamp()
    days = (dt.datetime.fromtimestamp(hi).date() - now.date()).days + 1; F = [(max(a, lo), min(b, hi)) for a, b in A.free(n, days, "07:00", "22:00", True) if min(b, hi) - max(a, lo) >= n * 60]; F = [f for f in F if 8 <= dt.datetime.fromtimestamp(f[0]).hour < 21]
    if not F: after = next((a for a, _ in A.free(n, 10) if a >= hi), None); return {"say": f"No free {clock.length(n)} {when.strip(' .?')}." + (f" The next one is {clock.say(after)}." if after else "") + note, "free": [], "next": after and A._iso(after)}
    return {"say": f"{clock.length(n)} free {when.strip(' .?')}: " + ", or ".join(f"{CLOCK(a)} to {CLOCK(b)}" for a, b in F[:3]) + "." + note, "free": [{"start": A._iso(a), "end": A._iso(b)} for a, b in F]}


@tool("time_keep", "Keep a part of the day clear in every plan and free time I propose", PLAN, "write", {"part": {**TEXT, "enum": ["morning", "afternoon", "evening", "lunch"]}, "why": TEXT, "on": {"type": "boolean"}}, need=["part"],
      hear=[r"keep (?:the |my |every )?(?P<part>morning|afternoon|evening|lunch)s? (?:clear|free)(?: for (?P<why>.+))?"])
def time_keep(ctx, part, why="", on=True):
    a, b = clock._PART[part]; r = store.put("rule", {"about": "calendar", "part": part, "from": f"{a:02}:00", "to": f"{b:02}:00", "why": why, "on": on, "title": f"Keep the {part} clear" + (f" for {why}" if why else "")}, key=f"calendar:{part}", by=ctx["agent"])
    if not on: return {"say": f"The {part} is open again.", "rule": r["id"]}
    now = A._now(); hit = [e for e in A.between(now, now + dt.timedelta(14)) if e["busy"] and not e["day"] and C.epoch(e["end"]) > A.clock_(dt.date.fromtimestamp(e["at"]), r["from"]) and e["at"] < A.clock_(dt.date.fromtimestamp(e["at"]), r["to"])]
    return {"say": f"From now on I propose nothing in the {part}." + (f" {hit[0]['title']} on {clock.say(hit[0]['at'])} is already there" + (f", and {len(hit) - 1} more" if len(hit) > 1 else "") + ". I left it alone." if hit else ""), "rule": r["id"], "already": hit}


# ------------------------------------------------------------------ one appointment
@tool("prep_add", "Plan minutes of preparation before an appointment, linked to it", PLAN, "write", {"length": TEXT, "event": TEXT}, hear=[r"(?:give|get|save|plan) me (?P<length>[\w -]+?(?:minutes?|hour|min)) (?:to prepare )?before (?:my |the )?(?P<event>.+)"])
def prep_add(ctx, length="", event=""):
    e = need(event); n = clock.minutes(length) or 15; end = e["at"]; F = A.free(n, max(1, (dt.date.fromtimestamp(end) - A._now().date()).days + 1), "06:00", "23:00", True, rules=False); L = [b for a, b in F if a < end and min(b, end) - a >= n * 60]
    if not L: raise Refused(f"There are no free {n} minutes left before {e['title']}.", "bad_input")
    b = min(L[-1], end); a = b - n * 60; t = store.put("task", {"title": f"Prepare: {e['title']}", "status": "open", "due": A._iso(a), "minutes": n, "event": e["id"], "before": round((end - a) / 60), "remind": A._iso(a), "why": f"{n} minutes before it starts" if b == end else f"Something else ends right at the start, so this is earlier"}, key=f"prep:{e['id']}", by=ctx["agent"]); store.link(t["id"], e["id"], "prep")
    out = A.event_plan(ctx, f"Prepare: {e['title']}", A._iso(a), n); return {**out, "say": f"{n} minutes for {e['title']}: {clock.say(a)} to {CLOCK(b)}." + ("" if b == end else " Another appointment ends right when it starts, so I took the last free time before that."), "task": t["id"], "start": A._iso(a)}


@tool("prep_cancel", "Take away the preparation reminder of an appointment; notes stay", PLAN, "write", {"event": TEXT}, hear=[r"(?:cancel|remove|stop|delete) (?:the |my )?prep(?:aration)? (?:reminder|block|time)(?: (?:for|before) (?P<event>.+))?"])
def prep_cancel(ctx, event=""):
    T = [t for t in store.find("task", scope="real", limit=1000) if t.get("remind") and t.get("event") and t["status"] != "done"]; E = {t["id"]: store.get(t["event"]) for t in T}; W = _words(event); T = sorted([t for t in T if E[t["id"]] and (not W or W & _words(E[t["id"]]["title"]))], key=lambda t: C.epoch(E[t["id"]]["start"]))
    if not T: raise Refused("There is no preparation reminder.", "bad_input")
    t = T[0]; store.put("task", {"remind": "", "status": "done", "closed": "Reminder taken away"}, id=t["id"], by="owner"); e = E[t["id"]]; more = len(T) - 1
    return {"say": f"The reminder for {e['title']} on {clock.say(C.epoch(e['start']))} is gone. Its notes are still there." + (f" {more} other reminder{'s' * (more > 1)} stay{'s' * (more == 1)}." if more else ""), "task": t["id"]}


def follow(e):
    """an appointment moved: what is tied to it by "so many minutes before" moves along. Called after every read of a calendar"""
    out = []
    for t in store.find("task", scope="real", event=e["id"], limit=100):
        if t.get("before") is None or t["status"] == "done": continue
        if e.get("status") == "cancelled": store.put("task", {"status": "done", "remind": "", "closed": "The appointment was cancelled"}, id=t["id"], by="import"); out.append(t["id"]); continue
        at = A._iso(C.epoch(e["start"]) - t["before"] * 60)
        if t["due"] != at: store.put("task", {"due": at, **({"remind": at} if t.get("remind") else {})}, id=t["id"], by="import"); out.append(t["id"])
    return out


@tool("event_moved", "Check a moved appointment and move its preparation along", PLAN, "write", {"event": TEXT}, hear=[r"(?:my |the )?(?P<event>[\w &]*?)(?:meeting|call|appointment) (?:was|got|has been|is) (?:moved|rescheduled)"])
def event_moved(ctx, event=""):
    L = [e for e in store.find("event", scope="real", limit=2000) if e.get("start") and C.epoch(e["start"]) > A._now().timestamp() - DAY]; W = _words(event); L = [e for e in L if not W or W & _words(e["title"])]
    moved = [(e, old) for e in L for old in [next((h["data"]["start"] for h in reversed(store.history(e["id"])) if h["data"].get("start") and h["data"]["start"] != e["start"]), None)] if old]
    if not moved: x = next(iter(sorted(L, key=lambda e: C.epoch(e["start"]))), None); return {"say": f"The calendar still says {x['title']} is on {clock.say(C.epoch(x['start']))}. Tell me the new time, or read the calendar again." if x else "I see no appointment that moved.", "moved": []}
    e, old = max(moved, key=lambda p: p[0]["at"]); follow(e); T = [t for t in store.find("task", scope="real", event=e["id"], limit=50) if t["status"] != "done"]; late = [s for s in e.get("seen", {}).values() if s["start"] != e["start"]]
    return {"say": f"{e['title']} moved from {clock.say(C.epoch(old))} to {clock.say(C.epoch(e['start']))}." + (f" Moved along: " + ", ".join(f"{t['title']} ({clock.say(C.epoch(t['due']))})" for t in T if t.get("before") is not None) + "." if any(t.get("before") is not None for t in T) else "") + (" Another calendar still shows an older time; the newest one counts." if late else ""), "event": e["id"], "from": old, "to": e["start"], "tasks": [t["id"] for t in T]}


@tool("event_zone", "Say when an appointment in another time zone is, there and here", PLAN, "read", {"event": TEXT}, hear=[r"when is (?:this|the|my) (?P<event>.+?)(?: meeting| call| appointment)?(?: for me| here| my time)$", r"when is (?:this|the|my) (?P<event>.+?) in my time"])
def event_zone(ctx, event):
    W = _words(event); now = A._now(); L = [e for e in A.between(now, now + dt.timedelta(180)) if not e["day"] and W & _words(f"{e['title']} {e.get('place') or ''} {(e.get('tz') or '').replace('/', ' ').replace('_', ' ')}")]
    if not L: raise Refused(f"I see no {event} appointment.", "bad_input")
    e = L[0]; here = dt.datetime.fromtimestamp(e["at"]).astimezone()
    try: there = here.astimezone(zoneinfo.ZoneInfo(e["tz"])) if e.get("tz") else None
    except (zoneinfo.ZoneInfoNotFoundError, ValueError): there = None
    if not there: return {"say": f"{e['title']}: {clock.say(here)} here. The invitation does not say its own time zone.", "here": here.isoformat(), "there": None}
    gap = (there.utcoffset() - here.utcoffset()).total_seconds() / 3600; usual = (now.astimezone(there.tzinfo).utcoffset() - now.utcoffset()).total_seconds() / 3600; city = e["tz"].split("/")[-1].replace("_", " ")
    return {"say": f"{e['title']}: {clock.say(here)} here, {clock.say(there)} in {city}." + (f" The clocks change between now and then: {city} is {abs(gap):g} hours {'ahead' if gap > 0 else 'behind'} that day, not {abs(usual):g}." if gap != usual else ""), "here": here.isoformat(), "there": there.isoformat(), "tz": e["tz"]}


@tool("event_twice", "Explain why an appointment is listed twice", PLAN, "read", {"event": TEXT}, hear=[r"why (?:is|are|do i see) (?:my |the )?(?P<event>.+?) (?:listed |there |shown |on my calendar )?(?:twice|double|two times)$"])
def event_twice(ctx, event):
    now = A._now(); L = A.between(now - dt.timedelta(1), now + dt.timedelta(60)); W = _words(event); hit = [e for e in L if W & _words(e["title"])] if W else L; hit = hit or L
    if t := next((e for e in hit if e.get("twin")), None): return {"say": f"{t['title']} is one appointment that two calendars show: {' and '.join(t['from'])}. Olympus counts it once.", "event": t["id"], "same": True, "ids": [t["id"], *t["twin"]]}
    for i, x in enumerate(hit):
        for y in L:
            if y is not x and y["at"] == x["at"] and not x["day"]: same = _words(x["title"]) == _words(y["title"]); return {"say": f"{x['title']} is in {' and '.join(x['from'])} two times, so it was saved twice there. Delete one of them in the calendar." if same else f"Those are two different appointments that start together, {clock.say(x['at'])}: {x['title']}, and {y['title']}. They stay apart.", "same": same, "ids": [x["id"], y["id"]]}
    return {"say": "I see it only once.", "same": None, "ids": []}


@tool("series_show", "Show every date of a repeating appointment, with the ones that were cancelled or moved", PLAN, "read", {"event": TEXT, "when": TEXT}, hear=[r"show(?: me)? (?:every|all)(?: the| my)? (?:(?:week|month|dai)ly )?(?P<event>.+?)s? (?P<when>(?:next|this) (?:month|week))"])
def series_show(ctx, event, when="next month"):
    w = clock.at(when, A._now()); W = {x.rstrip("s") for x in re.findall(r"[a-z]+", event.lower())}; L = [e for x in store.find("event", scope="real", limit=100000) for e in [{**x, "start": x.get("start") or x.get("origin")}] if e["start"] and w.start.timestamp() <= C.epoch(e["start"]) < w.end.timestamp() and W <= {x.rstrip("s") for x in re.findall(r"[a-z]+", e["title"].lower())}]
    L.sort(key=lambda e: C.epoch(e["start"])); on = [e for e in L if e.get("status") != "cancelled"]; off = [e for e in L if e.get("status") == "cancelled"]; moved = [e for e in on if e.get("origin") and C.epoch(e["origin"]) != C.epoch(e["start"])]
    return {"say": (f"{len(on)} dates: " + ", ".join(clock.say(C.epoch(e["start"])) for e in on) + "." if on else f"No {event} {when}.") + (" Cancelled: " + ", ".join(clock.say(C.epoch(e["start"]), False) for e in off) + "." if off else "") + (" Moved: " + ", ".join(clock.say(C.epoch(e["start"]), False) for e in moved) + "." if moved else ""), "dates": [{"id": e["id"], "start": e["start"], "title": e["title"]} for e in on], "cancelled": [{"id": e["id"], "start": e["start"]} for e in off]}


@tool("event_prepare", "Prepare an appointment to look over: title, calendar, time, people and agenda", PLAN, "write", {"title": TEXT, "project": TEXT, "when": TEXT, "length": TEXT}, need=["title"], hear=[r"prepare (?:a |the |my )?(?P<title>(?:project )?(?:kick-?off|review|handover|demo)(?: meeting| call)?)(?: for (?P<project>.+?))?$"])
def event_prepare(ctx, title, project="", when="", length=""):
    from . import tools_org as O
    P = [p for p in store.find("project", scope="real", limit=200) if p.get("status", "active") == "active" and (not project or _words(project) & _words(f"{p['title']} {p.get('alias', '')}"))]
    if not P: raise Refused(f"I know no project called {project}." if project else "Say which project it is for.", "bad_input")
    p = max(P, key=lambda p: p["at"]); W = clock; n = W.minutes(length) or 45; w = W.at(when, A._now()) if when else None; a = w.start.timestamp() if w and not w.day else next((x for x, _ in A.free(n, 14, gap=10) if x > A._now().timestamp() + DAY / 2), None)
    team = p.get("team") or []; known = [c for c in store.find("contact", scope="real", client=p["client"], limit=20)] if p["client"] else []; who, odd = [{"name": c["name"], "email": c.get("email") or next(iter(c.get("emails", [])), "")} for c in known], []
    for t in team:
        c = next((c for c in store.find("contact", t["name"], scope="real", limit=5) if c.get("name", "").lower() == t["name"].lower()), None); right = {c.get("email"), *c.get("emails", [])} - {None, ""} if c else set()
        if right and t["email"].lower() not in {x.lower() for x in right}: odd.append(f"{t['name']}: the project says {t['email']}, the address book says {sorted(right)[0]}")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", t["email"], re.I): odd.append(f"{t['name']}: {t['email']} is not a mail address")
        else: who.append({"name": t["name"], "email": t["email"]})
    T = [t for t in store.find("task", scope="real", limit=300) if t["status"] != "done" and p["client"] and t["client"] == p["client"]]; D = [d for d in store.find("decision", scope="real", client=p["client"], limit=5)] if p["client"] else []
    agenda = ["Goal and what done looks like", *(f"Agreed: {d['title']}" for d in D[:3]), *(f"Open: {t['title']}" for t in T[:4]), "Next step and who does it"]; name = f"{p['title']}: {title}"; cal = next((r["name"] for r in store.find("rule", scope="real", about="default calendar", limit=1)), "") or next(iter(sorted(C.pulse("apple-calendar").get("calendars", {}).values(), key=lambda x: x != "Work")), "")
    out = A.event_plan(ctx, name, A._iso(a), n, "Agenda\n" + "\n".join(f"- {x}" for x in agenda) + "\n\nPeople\n" + "\n".join(f"- {x['name']} {x['email']}" for x in who)) if a else {}
    if out: store.put("draft", {"calendar": cal, "people": who, "agenda": agenda, "check": odd}, id=out["draft"], by=ctx["agent"])
    return {**out, "say": f"{name}, {W.say(a)}, {n} minutes" + (f", in {cal}" if cal else "") + f". People: {', '.join(x['name'] for x in who) or 'nobody yet'}. " + (f"Not added, please check: {'; '.join(odd)}. " if odd else "") + "Look it over; I invite nobody.", "title": name, "calendar": cal, "people": who, "agenda": agenda, "check": odd, "start": A._iso(a) if a else None}


@tool("calendar_use", "Choose the calendar new appointments are prepared for", PLAN, "write", {"calendar": TEXT}, need=["calendar"], hear=[r"use (?:my |the )?(?P<calendar>[\w ]+?) calendar\b"])
def calendar_use(ctx, calendar):
    W = {"business": ("business", "work", "agency", "office"), "work": ("work", "business", "office"), "private": ("private", "personal", "home"), "personal": ("personal", "private", "home")}.get(calendar.lower(), (calendar.lower(),))
    L = [(f"{p['id']}/{k}", n, p["name"]) for p in C.TABLE if p.get("part") == "calendar" for k, n in C.pulse(p["id"]).get("calendars", {}).items()]; hit = next((H for w in W for H in [[x for x in L if w == x[1].lower()] or [x for x in L if w in f"{x[1]} {x[2]}".lower()]] if H), [])
    if not hit: raise Refused(f"I see no {calendar} calendar." + (f" There is: {', '.join(sorted({x[1] for x in L}))}." if L else " No calendar has been read yet."), "bad_input")
    if len(hit) > 1: return which("calendar", [(i, f"{n} in {p}") for i, n, p in hit])
    store.put("rule", {"about": "default calendar", "name": hit[0][1], "calendar": hit[0][0], "title": f"New appointments go in {hit[0][1]}"}, key="default calendar", by="owner"); return {"say": f"New appointments are prepared for {hit[0][1]} ({hit[0][2]}).", "calendar": hit[0][0]}


CITY = {"california": "America/Los_Angeles", "la": "America/Los_Angeles", "san francisco": "America/Los_Angeles", "seattle": "America/Los_Angeles", "las vegas": "America/Los_Angeles", "texas": "America/Chicago", "dallas": "America/Chicago", "houston": "America/Chicago", "miami": "America/New_York", "florida": "America/New_York", "boston": "America/New_York", "washington": "America/New_York", "new york": "America/New_York", "india": "Asia/Kolkata", "mumbai": "Asia/Kolkata", "delhi": "Asia/Kolkata", "china": "Asia/Shanghai", "beijing": "Asia/Shanghai", "japan": "Asia/Tokyo", "germany": "Europe/Berlin", "france": "Europe/Paris", "spain": "Europe/Madrid", "italy": "Europe/Rome", "uk": "Europe/London", "england": "Europe/London", "australia": "Australia/Sydney", "brazil": "America/Sao_Paulo", "korea": "Asia/Seoul", "philippines": "Asia/Manila", "hawaii": "Pacific/Honolulu", "utc": "UTC", "gmt": "UTC"}
@tool("time_in", "The time and day somewhere else, and how far that is from here", PLAN, "read", {"place": TEXT}, need=["place"], hear=[r"what(?:'s| is)? ?(?:the )?time (?:is it )?(?:now )?in (?P<place>[\w .'-]+)", r"what time is it (?:now )?in (?P<place>[\w .'-]+)", r"^what time is it (?:now )?(?:for|at) (?P<place>[\w .'&-]+)"])
def time_in(ctx, place):
    import zoneinfo; zone = lambda k: CITY.get(k) or next((n for n in sorted(zoneinfo.available_timezones()) if n.split("/")[-1].lower().replace("_", " ") == k and "/" in n), None); k = re.sub(r"\s+(?:right )?now$", "", place.strip().lower()); z = zone(k)
    if not z:                                             # a person he knows: the zone or the city on their card
        w = next((c for c in store.find("contact", scope="real", limit=3000) if k in f"{c.get('name', '')} {c.get('company') or ''}".lower() and (c.get("zone") or c.get("city"))), None); z = w and (w.get("zone") or zone(w["city"].lower())); place = (w.get("name") or place) if z else place
    if not z: raise Refused(f"I do not know the time zone of {place}. Say a bigger city near it.", "bad_input")
    now = A._now(); there = now.astimezone(zoneinfo.ZoneInfo(z)); d = (there.utcoffset() - now.utcoffset()).total_seconds() / 3600; return {"say": f"It is {clock.say(there)} {'in ' + place.strip().title() if k in CITY or z.split('/')[-1].lower().replace('_', ' ') == k else 'for ' + place}" + (f", {abs(d):g} hour{'s' * (abs(d) != 1)} {'ahead of' if d > 0 else 'behind'} you." if d else ", the same as here."), "zone": z, "time": there.isoformat(timespec="minutes")}


# ------------------------------------------------------------------ the whole day and week
def _open_tasks(): return [t for t in store.find("task", scope="real", limit=2000) if t.get("status", "open") != "done"]
def _size(t): return t.get("minutes") or clock.minutes(t["title"])
def _due(t):
    try: return C.epoch(t["due"]) + (DAY - 1 if len(t["due"]) == 10 else 0) if t.get("due") else None
    except ValueError: return None


def _fit(T, F, stay=()):
    """tasks into free pieces: the nearest deadline first, hard ones before soft ones, never after their deadline -> (blocks, the ones that do not fit)"""
    F, out, no = [list(f) for f in F], [], []
    for t in sorted(T, key=lambda t: (not t.get("hard"), _due(t) or 9e15, t["made"])):
        n = (_size(t) or 30) * 60; f = next((f for f in F if f[1] - f[0] >= n and (not _due(t) or f[0] + n <= _due(t))), None)
        if f: out.append({"task": t["id"], "title": t["title"], "start": A._iso(f[0]), "end": A._iso(f[0] + n), "guess": not _size(t)}); f[0] += n
        else: no.append(t)
    return sorted(out, key=lambda b: b["start"]), no


@tool("week_fit", "Fit the open tasks into the free time of the week, as a proposal", PLAN, "write", {"when": TEXT}, hear=[r"fit (?:these|my|the|all)?(?: open)? ?tasks into (?P<when>(?:the|this|next) week|today|tomorrow)", r"plan my week"])
def week_fit(ctx, when="this week"):
    if not A._seen():                                                          # no calendar here: his tasks by their days are still worth something
        L = sorted(_open_tasks(), key=lambda t: _due(t) or 9e12); by = {}; [by.setdefault(f"{dt.date.fromtimestamp(_due(t)):%A}" if _due(t) and _due(t) < time.time() + 7 * 86400 else "later" if _due(t) else "", []).append(t["title"]) for t in L]
        if not L: raise Refused("There is no open task, and no calendar is read here, so I have nothing to plan with. Say, for example: remind me on Friday to send the invoice.", "not_ready")
        return {"say": "No calendar is read here, so this is only your tasks: " + "; ".join(f"{d}: {', '.join(x[:4])}" for d, x in by.items() if d) + ("; " if len(by) > 1 and "" in by else "") + (f"without a day: {', '.join(by[''][:5])}. Say a day for one of them, like: move {by[''][0]} to Thursday" if "" in by else "") + ".", "items": L[:20]}
    note = A._need_calendar(); now = A._now(); w = clock.at("next week" if "next" in when else "today" if when == "today" else "tomorrow" if when == "tomorrow" else "rest of the week", now); hi = w.end.timestamp()
    F = [(max(a, w.start.timestamp()), min(b, hi)) for a, b in A.free(15, (w.end.date() - now.date()).days + 1, gap=10) if a < hi]; T = _open_tasks(); B, no = _fit(T, F); have, want = sum(b - a for a, b in F if b > a) / 60, sum(_size(t) or 30 for t in T); L = clock.length
    p = store.put("plan", {"title": f"Week plan {now.date()}", "status": "proposed", "blocks": B, "left": [t["id"] for t in no], "of": "week"}, key=f"week:{w.start.date()}", by=ctx["agent"]); g = sum(b["guess"] for b in B)
    return {"say": f"{len(B)} of {len(T)} tasks fit." + (f" That is {L(want)} of work for {L(have)} of free time; " + ("these do not fit: " + ", ".join(t["title"] for t in no[:5]) + "." if no else "") if want > have or no else f" {L(max(0, have - want))} stay free.") + (f" For {g} I guessed 30 minutes." if g else "") + ' Say "do the plan" to keep it.' + note, "plan": p["id"], "blocks": B, "left": [{"id": t["id"], "title": t["title"]} for t in no], "work": want, "free": round(have)}


@tool("plan_check", "Say what is unrealistic about the coming days", PLAN, "read", {}, hear=[r"what(?:'s| is) (?:unrealistic|wrong|too much) (?:about|with|in) (?:this|my|the) (?:plan|week|day)", r"is (?:this|my) (?:plan|week) realistic"])
def plan_check(ctx):
    now = A._now(); T = _open_tasks(); bad, days = [], []
    for i in range(7):
        d = now.date() + dt.timedelta(i); a, b = max(A.clock_(d, "09:00"), now.timestamp()), A.clock_(d, "18:00"); busy = union([(e["at"], C.epoch(e["end"])) for e in A.between(dt.datetime.fromtimestamp(a).astimezone(), dt.datetime.fromtimestamp(max(a + 1, b)).astimezone()) if e["busy"] and not e["day"]], a, b)
        due = [t for t in T if _due(t) and (dt.date.fromtimestamp(_due(t)) == d or i == 0 and _due(t) < now.timestamp())]; work = sum(_size(t) or 0 for t in due); room = max(0, (b - a - busy) / 60); days.append({"day": str(d), "work": work, "free": round(room), "tasks": [t["title"] for t in due]})
        if work > room: bad.append(f"{clock.say(dt.datetime.combine(d, dt.time(9)).astimezone(), False)} has {clock.length(work)} of work and {clock.length(room)} free")
    blind = [t for t in T if not _size(t)]; none = [t for t in T if not t.get("due")]
    return {"say": ("Too full: " + "; ".join(bad) + "." if bad else "The days hold what is due on them.") + (f" No length yet, so I cannot count them: {', '.join(t['title'] for t in blind[:4])}." if blind else "") + (f" {len(none)} without a date." if none else ""), "days": days, "over": bad, "no_length": [t["id"] for t in blind], "no_date": [t["id"] for t in none]}


@tool("day_rescue", "Plan the day again after time was lost, and say what has to move", PLAN, "write", {"lost": TEXT}, hear=[r"i(?:'ve| have)? (?:lost|wasted) (?P<lost>.+?)(?: today| this (?:morning|afternoon))?$", r"replan (?:my|the) (?:day|rest of the day)"])
def day_rescue(ctx, lost=""):
    now = A._now(); end = A.clock_(now.date(), "18:00") if now.hour < 17 else A.clock_(now.date(), "22:00"); F = [(a, min(b, end)) for a, b in A.free(15, 1, "00:00", "22:00", True, rules=False) if a < end]; today = [t for t in _open_tasks() if _due(t) and dt.date.fromtimestamp(_due(t)) <= now.date()]
    T = [{**t, "due": ""} for t in today if not t.get("hard")] + [t for t in today if t.get("hard")]; B, no = _fit(T, F); hard = [t for t in no if t.get("hard")]; G = A.free(30, 7); nxt = next((a for a, _ in G if dt.date.fromtimestamp(a) > now.date()), None); moves = [{"task": t["id"], "title": t["title"], "to": str(dt.date.fromtimestamp(nxt))} for t in no if not t.get("hard")] if nxt else []
    p = store.put("plan", {"title": f"Rest of {now.date()}", "status": "proposed", "blocks": B, "moves": moves, "of": "day"}, key=f"day:{now.date()}", by=ctx["agent"])
    return {"say": ("Today still: " + ", ".join(f"{b['title']} at {CLOCK(C.epoch(b['start']))}" for b in B) + "." if B else "Nothing more fits today.") + (f" Has to move to {clock.say(nxt, False)}: " + ", ".join(m["title"] for m in moves) + "." if moves else "") + (" Cannot move and does not fit: " + ", ".join(t["title"] for t in hard) + ". Something in the calendar has to give." if hard else "") + (' Say "do the plan" to change the dates.' if moves else ""), "plan": p["id"], "blocks": B, "moves": moves, "stuck": [t["id"] for t in hard]}


@tool("plan_do", "Keep the plan you just proposed", PLAN, "write", {}, hear=[r"^(?:do|keep|use|apply) (?:the|that|this) plan$"])
def plan_do(ctx):
    p = next(iter(sorted(store.find("plan", scope="real", status="proposed", limit=20), key=lambda p: -p["at"])), None)
    if not p: raise Refused("There is no plan waiting.", "bad_input")
    for b in p.get("blocks", []): store.put("task", {"planned": b["start"], "minutes": round((C.epoch(b["end"]) - C.epoch(b["start"])) / 60)}, id=b["task"], by=ctx["agent"])
    for m in p.get("moves", []): store.put("task", {"due": m["to"]}, id=m["task"], by=ctx["agent"])
    store.put("plan", {"status": "kept"}, id=p["id"], by="owner"); uid = lambda b: f"{b['task']}@olympus.local"; return {"say": f"Kept: {len(p.get('blocks', []))} planned, {len(p.get('moves', []))} moved. Open the file to see them in your calendar.", "plan": p["id"], "files": [{"name": "plan.ics", "text": A._ics([{"uid": uid(b), "start": C.epoch(b["start"]), "end": C.epoch(b["end"]), "title": b["title"]} for b in p.get("blocks", [])])}]}


@tool("gap_check", "Leave time between appointments that follow each other", PLAN, "read", {"when": TEXT}, hear=[r"leave (?:some |enough )?time between (?:these|my|the)(?: two)? (?:appointments|meetings|calls)(?: (?P<when>today|tomorrow|this week))?", r"(?:add|suggest) buffers?"])
def gap_check(ctx, when="this week"):
    now = A._now(); E = [e for e in A.between(now, now + dt.timedelta(7)) if e["busy"] and not e["day"]]; out = []; web = re.compile(r"zoom|meet|teams|https?:|phone|online", re.I)
    for x, y in zip(E, E[1:]):
        if dt.date.fromtimestamp(x["at"]) != dt.date.fromtimestamp(y["at"]): continue
        gap = (y["at"] - C.epoch(x["end"])) / 60; a, b = (x.get("place") or "").strip(), (y.get("place") or "").strip(); far = bool(a and b and a.lower() != b.lower() and not web.search(a + " " + b)); blank = [e["title"] for e in (x, y) if not (e.get("place") or "").strip()]; want = 30 if far else 10
        if gap < want: out.append({"after": x["title"], "before": y["title"], "gap": round(gap), "want": want, "why": f"{a} and {b} are two places" if far else f"I do not know where {' and '.join(blank)} is" if blank else "Same place or online", "unknown": blank})
    return {"say": " ".join(f"Between {o['after']} and {o['before']} there are {max(0, o['gap'])} minutes; {o['want']} would be better. {o['why']}." for o in out[:4]) + " The travel time is a rule of thumb, not a route." * any(o["want"] == 30 for o in out) if out else "There is enough time between all of them.", "pairs": out}


@tool("booked_twice", "Explain a double booking and what could move", PLAN, "read", {}, hear=[r"(?:explain )?why (?:am i|i'?m|i am) double[- ]?booked", r"(?:am i|where am i) double[- ]?booked"])
def booked_twice(ctx):
    now = A._now(); E = [e for e in A.between(now, now + dt.timedelta(14)) if not e["day"]]; real, soft = [], []
    for i, x in enumerate(E):
        for y in E[i + 1:]:
            if y["at"] < C.epoch(x["end"]): (real if x["busy"] and y["busy"] else soft).append((x, y))
    if not real and not soft: return {"say": "Nothing overlaps in the next two weeks.", "real": [], "free": []}
    say = ""
    if real: x, y = real[0]; n = (C.epoch(y["end"]) - y["at"]) / 60; a = next((a for a, _ in A.free(round(n), 7) if a > now.timestamp()), None); say = f"{x['title']} ({CLOCK(x['at'])} to {CLOCK(C.epoch(x['end']))}) and {y['title']} ({CLOCK(y['at'])} to {CLOCK(C.epoch(y['end']))}) overlap on {clock.say(y['at'], False)}." + (f" {y['title']} would fit {clock.say(a)}." if a else "")
    if soft: f = next(e for e in soft[0] if not e["busy"]); say += f" {f['title']} also lies on top of {next(e for e in soft[0] if e is not f)['title']}, but it is marked free, so that is no real clash."
    return {"say": say.strip(), "real": [[x["id"], y["id"]] for x, y in real], "free": [[x["id"], y["id"]] for x, y in soft]}


@tool("calendar_changes", "Show what changed in the calendar since yesterday", PLAN, "read", {"since": TEXT}, hear=[r"what(?:'s| has)?(?: is)? changed (?:in my calendar |on my calendar )?since (?P<since>yesterday|this morning|\w+day)", r"calendar changes"])
def calendar_changes(ctx, since="yesterday"):
    w = clock.at("last " + since if since.endswith("day") and since != "yesterday" else since, A._now()); t0 = (w.start if w else A._now() - dt.timedelta(1)).timestamp(); keys, out = ("title", "start", "end", "place", "status"), []
    for e in store.find("event", scope="real", limit=100000):
        if not e.get("start"): continue
        if e["made"] >= t0:
            if e.get("status") != "cancelled": out.append((e, "new", f"New: {e['title']}, {clock.say(C.epoch(e['start']))}"))
            continue
        H = store.history(e["id"]); old = next((h["data"] for h in reversed(H) if h["at"] < t0), H[0]["data"] if H else None)
        if e["at"] < t0 or not old: continue
        d = [k for k in keys if (old.get(k) or "") != (e.get(k) or "")]
        if "status" in d and e["status"] == "cancelled": out.append((e, "cancelled", f"Cancelled: {e['title']}, {clock.say(C.epoch(e['start']))}"))
        elif "start" in d or "end" in d: out.append((e, "moved", f"Moved: {e['title']} to {clock.say(C.epoch(e['start']))}"))
        elif "place" in d or "title" in d: out.append((e, "changed", f"Changed: {e['title']}" + (f", now at {e['place']}" if "place" in d and e.get("place") else "")))
    return {"say": ". ".join(x[2] for x in out[:6]) + "." if out else "Nothing in your calendar changed.", "changes": [{"id": e["id"], "what": k, "say": s} for e, k, s in out]}


def union(S, lo=0, hi=9e15):
    """seconds covered by any of the spans, each second once"""
    n, at = 0, lo
    for a, b in sorted(S): a, b = max(a, at), min(b, hi); n += max(0, b - a); at = max(at, b)
    return n


@tool("meeting_time", "Add up the time that went to meetings", PLAN, "read", {"when": TEXT}, hear=[r"how much time (?:went to|did i spend (?:in|on)|do i spend in) (?:my )?(?:meetings|calls)(?: (?P<when>last week|this week|last month|this month))?"])
def meeting_time(ctx, when="this week"):
    now = A._now(); w = clock.at(when or "this week", now); lo, hi = w.start, min(w.end, now); E = [e for e in A.between(lo, hi) if e["busy"] and not e["day"]] if hi > lo else []; a, b = lo.timestamp(), hi.timestamp(); by = {}; C_ = store.find("contact", scope="real", limit=10000)
    for e in E: r = store.get(e["id"]); c = r["client"] or next((c.get("company") or c.get("name") for c in C_ if about(e, c)), "") or "Other"; by.setdefault(c, []).append((e["at"], C.epoch(e["end"])))
    L = clock.length; T = {k: round(union(v, a, b) / 60) for k, v in by.items()}; n = round(union([s for v in by.values() for s in v], a, b) / 60)
    return {"say": f"{L(n)} in {A._n(len(E), 'meeting')} {when or 'this week'}, each hour counted once. " + ", ".join(f"{k}: {L(v)}" for k, v in sorted(T.items(), key=lambda x: -x[1])[:5]) + "." if E else f"No meetings {when or 'this week'}.", "minutes": n, "by": T, "count": len(E)}
