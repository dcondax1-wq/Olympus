"""What stands in the way and what comes next: the blockers of a launch, a free hour for something, moving a meeting, a recap, the exact day of "next Friday at nine", back to an earlier talk."""
import datetime as dt, re, time, zoneinfo
from . import context, missions, search as S, store, tools, tools_accounts as A, tools_org as O, when as clock
from .context import one
from .tools import Refused, tool
from .tools_flag import LATER, nice
from .tools_ready import ME, PLAN, PROJ, T, line, papers, ts

n_ = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"; sents = lambda t: [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", t) if s.strip()]
LAUNCH = re.compile(r"\b(?:launch|go(?:es)?[- ]live|deadline|online)\b", re.I)
MIGHT = re.compile(r"\b(?:might|may|maybe|perhaps|could|possibly|later)\b", re.I)


# ------------------------------------------------------------------ what blocks the launch
def deadlines(p):
    """every place that says when it has to be live -> [{"day", "text", "id", "kind", "title"}]; the same day twice is one"""
    out = []; add = lambda r, d, t: out.append({"day": d.date().isoformat(), "text": t.strip()[:200], "id": r["id"], "kind": r["kind"], "title": missions.name(r)})
    if p.get("launch"): add(p, dt.datetime.fromisoformat(p["launch"]), f"{p['title']}: launch {p['launch'][:10]}"); return out           # he decided
    if p.get("due"): add(p, dt.datetime.fromisoformat(p["due"]), f"{p['title']}: due {p['due'][:10]}")
    for r in [*store.find("memory", limit=3000), *(store.find(None, client=p["client"], scope="real", limit=2000) if p["client"] else [])]:
        if r["kind"] not in ("memory", "call", "thread", "decision", "note", "event") or r["kind"] == "memory" and (r.get("state") == "old" or r.get("project") not in (p["id"], "", None)): continue
        if r["kind"] == "event":
            if LAUNCH.search(r["title"]) and (r.get("end") or r["start"]) > dt.datetime.now().astimezone().isoformat(): add(r, dt.datetime.fromisoformat(r["start"]).astimezone(), f"{r['title']}, in your calendar")
            continue
        base = dt.datetime.fromisoformat(str(r["at_time"])).astimezone() if r.get("at_time") else dt.datetime.fromtimestamp((r.get("last") or {}).get("at") or r["made"]).astimezone()
        for s in sents(S.body(r) + (f"\n{r['title']}" if r["kind"] == "decision" else "")):
            if LAUNCH.search(s) and (w := clock.at(s, base)) and w.start.timestamp() > base.timestamp() - 86400: add(r, w.start, s)
    seen = {}; [seen.setdefault(x["day"], x) for x in out]; return list(seen.values())


@tool("blockers", "What blocks a project: the last call, tasks, the website, its checks, the calendar; and safe next steps", PROJ, "write", {"project": T}, hear=[r"^what(?:'s| is| still)? (?:blocking|holding up|in the way of|stopping|missing for) (?:the |my )?(?P<project>.+?)$", r"^why (?:is|can't|can) (?:the |my )?(?P<project>.+?) not (?:live|ready|launch(?:ed)?|done)(?: yet)?$"])
def blockers(ctx, project=""):
    w = re.sub(r"\b(?:agency|launch|go-?live|release|website|start)\b", " ", project, flags=re.I).strip(); L = [p for p in store.find("project", scope="real", limit=300) if p.get("status", "active") == "active"]
    p = store.get(project) if missions.ID.fullmatch(project) else one("project", w) if w else context.project() or next((p for p in L if p["client"] or p.get("room") == "agency"), None) or next(iter(L), None)
    if not p: raise Refused("There is no active project.", "bad_input")
    c = next((x for x in store.find("contact", limit=5000) if p["client"] and x["client"] == p["client"]), None); g = papers(c); B, src = [], []; call = g["call"][0] if g["call"] else None; src += [call] if call else []; add = lambda what, why, r, late=False: B.append({"what": str(what).rstrip("."), "why": why, "id": r["id"], "kind": r["kind"], "late": bool(late), "source": r["source"] or r["id"]})
    for t in sorted({t["id"]: t for t in [*g["task"], *(r for r in O._near(p)[0] if r["kind"] == "task" and r["status"] != "done")]}.values(), key=lambda t: t.get("due") or "9"): late = t.get("due") and ts(t["due"]) < time.time(); add(t["title"], ("late since " if late else "due ") + O.plain(t["due"]) if t.get("due") else "open, without a date", t, late)
    if site := next(iter(store.find("site", client=p["client"], limit=1)), None) if p["client"] else None:
        k = tools.call("site_check", {"site": site["id"]}, "edith"); src.append(site); word = lambda f: (next((f[x] for x in ("say", "title", "what", "text", "field") if f.get(x)), str(f)) if isinstance(f, dict) else str(f))
        if k["ok"]: [add(f"Website: {word(f)}", "found by the website check", site) for f in (k.get("faults") or [])[:4]]; [add(f"The client has to confirm: {word(f)}", "missing on the page", site) for f in (k.get("missing") or [])[:3]]
        else: add("The website could not be checked", k["say"], site)
    if test := next((r for k in ("check", "test") for r in store.find(k, scope="real", limit=50) if r.get("project") == p["id"] or p["client"] and r["client"] == p["client"]), None):
        src.append(test); add(f"A test failed: {missions.name(test)}", line(S.body(test))[:160], test, True) if test.get("status") in ("failed", "red") or test.get("ok") is False else None
    [add(f"No answer yet: {t['title']}", f"waiting since {dt.date.fromtimestamp(t['last']['at']):%b %d}", t) for t in [t for t in g["thread"] if t.get("state") == "waiting for them"][:2]]; DL = deadlines(p); src += [store.get(d["id"]) for d in DL]
    try: note = A._need_calendar(); F = A.free(60, 7); free = F[0] if F else None
    except Refused: note, free = " The calendar is not connected, so I cannot say when you have time.", None
    safe = [missions.step(f"s{i}", "task_add", {"title": b["what"][:160], "why": b["why"], "room": p.get("room") or "agency"}, say=f"Put it on your list: {b['what']}"[:110]) for i, b in enumerate(b for b in B if b["kind"] != "task")][:4]
    if B and free: safe.append(missions.step("time", "event_plan", {"title": f"{p['title']}: {B[0]['what']}"[:120], "start": A._iso(free[0]), "minutes": 60}, say=f"Prepare an hour for \"{B[0]['what']}\": {clock.say(free[0])}"))
    m = missions.start(f"Unblock {p['title']}", safe, ctx["agent"], goal=f"What blocks {p['title']}", source="said", client=p["client"], status="preview") if safe else None; items = {x["id"]: x for x in [p, *map(store.get, (b["id"] for b in B)), *src] if x}
    say = f"{p['title']}: {n_(len(B), 'thing')} in the way. " + "; ".join(f"{b['what']} ({b['why']})" for b in B[:4]) + "." if B else f"I see nothing that blocks {p['title']}."; say += f" From the last call: {line(S.body(call))[:180]}" if call else ""; base = {"project": p, "blockers": B, "deadlines": DL, "items": list(items.values()), "next": [s["say"] for s in safe], **({"mission": m} if m else {})}
    if len(DL) > 1: q = [{"id": d["day"], "kind": d["kind"], "title": f"{dt.date.fromisoformat(d['day']):%A, %b %d} ({d['kind']} \"{d['title']}\": {d['text'][:90].rstrip('.')})"} for d in DL]; return {**base, "say": f"{say} The sources disagree on the date: " + " or ".join(x["title"] for x in q) + ". Which one counts?", "ask": {"tool": "launch_day", "args": {"project": p["id"]}, "slot": "day", "choices": q, "want": "time"}}
    return {**base, "say": say + (f" It has to be live {dt.date.fromisoformat(DL[0]['day']):%A, %b %d}." if DL else " No date is set.") + (f" I can prepare: {'; '.join(s['say'] for s in safe[:3])}. Say go." if safe else "") + note}


@tool("launch_day", "Set the one day that counts for a project", PROJ, "write", {"project": T, "day": T}, need=["project", "day"])
def launch_day(ctx, project, day):
    p = one("project", project); w = None if re.fullmatch(r"\d{4}-\d\d-\d\d", day) else clock.at(day); x = w.start.date() if w else dt.date.fromisoformat(day) if re.fullmatch(r"\d{4}-\d\d-\d\d", day) else None
    if not x: raise Refused("Which day?", "which", slot="day", want="time")
    r = store.put("project", {"launch": x.isoformat()}, id=p["id"], by="owner"); d = store.put("decision", {"title": f"{p['title']} goes live {x:%A, %b %d}", "why": "Your decision between the dates."}, key=f"launch:{p['id']}", client=p["client"], by="owner", source="said"); store.link(d["id"], p["id"], "about"); return {"say": f"Decided: {p['title']} goes live {x:%A, %b %d %Y}. The other date stays in its source, but it no longer counts.", "record": d, "project": r}


@tool("site_look", "Check the website of the project you are in, or of a client", "Agency", "read", {"client": T}, hear=[r"^(?:check|test|look over) (?:the |my )?(?:web ?)?site(?: (?:of|for) (?P<client>.+?))?$", r"^(?:check|test|look over) (?P<client>[A-Z][\w &]+?)'s (?:web ?)?site$"])
def site_look(ctx, client=""):
    own = (one("contact", client, "client") if client else context.project() or {}).get("client"); L = store.find("site", scope="real", client=own or None, limit=20)
    if not L: raise Refused("There is no website" + (" for this client" if own else "") + " in the studio yet.", "bad_input")
    if len(L) > 1 and not own: context.which("website", L, "client")
    r = tools.call("site_check", {"site": L[0]["id"]}, ctx["agent"], ctx["mission"])
    if not r["ok"]: raise Refused(r["say"], r["kind"])
    return {**r, "say": f"{missions.name(L[0])}: {r['say']}", "site": L[0]["id"]}


# ------------------------------------------------------------------ time
@tool("time_block", "Keep a free hour for something: find it, prepare it, you add it with one tap", PLAN, "write", {"title": T, "minutes": {"type": "integer", "minimum": 10, "maximum": 480}, "day": T}, need=["title"], hear=[r"^block (?:off )?(?:some |a )?(?:time|(?P<minutes>\d+)[- ]min(?:ute)?s?)(?: off)? (?:for|to work on|on|to) (?P<title>.+?)(?: (?P<day>today|tomorrow|this week|next week|on \w+day|\w+day))?$"])
def time_block(ctx, title, minutes=60, day=""):
    if not A._seen(): raise Refused("No calendar is read here, so I do not know when you are free. Say the time yourself, like: schedule the gym tomorrow at 7 am.", "not_ready")
    A._need_calendar(); title = re.sub(r"^(?:the|my) ", "", title); title = title[0].upper() + title[1:]; w = clock.at(day, A._now()) if day else None; lo, hi = (w.start.timestamp(), (w.end or w.start + dt.timedelta(1)).timestamp()) if w else (0, 9e15); n = max(7, round((hi - time.time()) / 86400) + 2) if w else 7; cut = lambda m: [(max(a, lo), min(b, hi)) for a, b in A.free(m, n) if min(b, hi) - max(a, lo) >= m * 60]; F = cut(minutes)
    if not F: G = max(((b - a) / 60, a) for a, b in cut(15)) if cut(15) else None; return {"say": f"There is no free {clock.length(minutes)} {day or 'in the next 7 days'}, so I prepared nothing." + (f" The longest gap is {clock.length(G[0])}, {clock.say(G[1])}." if G else ""), "free": [], "none": True}
    from .tools_prefer import pick
    t, why = pick(F, minutes, title); out = tools.TOOLS["event_plan"]["fn"](ctx, title, A._iso(t), minutes); return {**out, "say": f"{title}: {clock.say(t)}, {clock.length(minutes)}. That time is free{', ' + why if why else ''}. Add it with one tap.", "why": why, "start": A._iso(t), "record": store.get(out["draft"])}


@tool("time_say", "Say which exact day and hour that is, here and at home", PLAN, "read", {"at": T}, need=["at"])
def time_say(ctx, at):
    w = clock.at(at)
    if not w: raise Refused("I do not know that time.", "bad_input")
    here, home = context.zone(); t, city, more = w.start, lambda z: z.split("/")[-1].replace("_", " "), ""
    if here: t = t.replace(tzinfo=zoneinfo.ZoneInfo(here))
    if home and home != here and not w.day: more = f" At home in {city(home)} that is {clock.say(t.astimezone(zoneinfo.ZoneInfo(home)))}."
    return {"say": f"{clock.say(t, not w.day)}, {'the time in ' + city(here) if here else t.tzname()}.{more} What is it for?", "at": t.isoformat(timespec="minutes"), "zone": here or t.tzname(), "ask": {"tool": "task_add", "args": {"due": t.isoformat(timespec="minutes")}, "slot": "title", "want": "text", "choices": []}}


@tool("event_move", "Move a meeting: which one, who is in it, and a message to them, ready for you", PLAN, "write", {"event": T, "to": T}, hear=[r"^(?:move|reschedule|postpone|push|shift) (?:my |the )?(?P<event>(?:next |.+? )?(?:meeting|call|appointment)(?: with .+?)?)(?: to (?P<to>.+?))?$"])
def event_move(ctx, event="", to=""):
    e = one("event", event or "meeting", "event"); W = ", ".join(e.get("with") or []); w = clock.hour(e.get("start") and f"{clock.dt.datetime.fromtimestamp(ts(e['start'])):%Y-%m-%d}", re.sub(r"^(?=\d{1,2}(?::\d\d)?(?: ?[ap]m)?$)", "at ", to)) if to else None              # "to 4" = the same day, at 4
    if w and w.day and len(str(e.get("start"))) > 11 and re.search(r"day\b|tomorrow|\d", to): w = clock.hour(f"{w.start:%Y-%m-%d}", f"at {clock.dt.datetime.fromtimestamp(ts(e['start'])):%H:%M}", A._now())           # "to Thursday" = that day, at its own hour
    if e.get("what") == "focus": raise Refused("That is your timer, not a meeting.", "bad_input")
    if not w or w.day: raise Refused(f"{context.label(e)}. Move it to when?", "which", slot="to", want="time", args={"event": e["id"]})
    mins = max(5, round((ts(e["end"]) - ts(e["start"])) / 60)); out = tools.TOOLS["event_plan"]["fn"](ctx, e["title"], A._iso(w.start.timestamp()), mins); K = [c for c in store.find("contact", limit=5000) if c.get("name") in (e.get("with") or [])]; d = None; clash = [x for x in out["clash"] if x != e["title"]]
    if W: d = store.put("draft", {"type": "mail", **A.sender(), "title": f"New time for {e['title']}", "to": ", ".join(c["email"] for c in K if c.get("email")), "body": f"Hi {(K[0]['name'] if K else W).split()[0]},\n\nCan we move {e['title']} from {clock.say(ts(e['start']))} to {clock.say(w.start)}?\n", "status": "draft", "sent": False}, key=f"move:{e['id']}", client=e["client"], by=ctx["agent"], source=e["id"])
    return {**out, "say": f"{e['title']}{' with ' + W if W else ''}: from {clock.say(ts(e['start']))} to {clock.say(w.start)}." + (f" It overlaps {', '.join(clash)}." if clash else "") + (f" {W} has to agree: the message is ready, nothing is sent." if W else "") + " Your calendar is unchanged until you add the new one.", "event": e, "record": d or store.get(out["draft"]), "with": e.get("with") or []}


# ------------------------------------------------------------------ recap, and back to a talk
@tool("recap_write", "Write a recap of the last call or meeting as a draft; it is not sent", "Agency", "write", {"about": T, "call": T}, hear=[r"^(?:prepare|write|draft|make|do)(?: me)? (?:a |the |my )?(?:short |quick |client )?recap(?: (?:of|for|about) (?P<about>.+?))?$"])
def recap_write(ctx, about="", call=""):
    from .tools_memory import promises
    c = one("contact", about, "about") if about and not re.search(r"\b(?:call|meeting|project)\b", about, re.I) else None; own = (c or context.project() or {}).get("client"); L = [x for x in store.find("call", scope="real", limit=2000) if not own or x["client"] == own]
    if not L: raise Refused("There is no call or meeting here to recap.", "bad_input")
    k = store.get(call) or max(L, key=S.day); c = c or next((x for x in store.find("contact", limit=5000) if k["client"] and x["client"] == k["client"]), None); P = [q for q in promises(c) if q["id"] == k["id"] and q["sure"]] if c else []; soft = [s for s in sents(S.body(k)) if MIGHT.search(s) or LATER.search(s) and not any(q["text"] == s for q in P)]; day = lambda q: f" ({nice(dt.date.fromisoformat(d))})" if (d := (k.get("settled") or {}).get(q["text"])) else ""; facts = [s for s in sents(S.body(k)) if s not in soft and not any(q["text"] == s for q in P)]; L_ = lambda head, X: f"\n\n{head}:\n" + "\n".join(f"- {x}" for x in X) if X else ""
    body = f"Hi{' ' + c['name'].split()[0] if c else ''},\n\nThank you for the call." + L_("Here is what I noted", facts) + L_("What I do next", [q["title"].rstrip(".") + day(q) for q in P]) + L_("Still open", soft) + "\n\nDid I get anything wrong?\n"; d = store.put("draft", {"type": "mail", **A.sender(), "title": f"Recap: {missions.name(k)}", "to": (c or {}).get("email", ""), "body": body, "status": "draft", "sent": False}, key=f"recap:{k['id']}", client=k["client"], by=ctx["agent"], source=k["id"]); store.link(d["id"], k["id"], "about")
    return {"say": f"The recap of {missions.name(k)} is a draft: not sent. {'To ' + c['name'] + '. ' if c else ''}Only you can send it.", "draft": d, "text": body, "sent": False, "state": "not sent", "items": [d, k]}


def talks():
    """his earlier conversations: sentences that belong together (the same project, no longer break than an hour) -> [{"chats", "project", "at", "text"}], newest first"""
    out = []
    for c in reversed(store.find("chat", limit=1500)):
        if out and c["made"] - out[-1]["at"] < 3600 and c.get("project") == out[-1]["project"]: out[-1]["chats"].append(c); out[-1]["at"] = c["made"]
        else: out.append({"chats": [c], "project": c.get("project"), "at": c["made"]})
    for t in out: p = store.get(t["project"] or ""); t["text"] = " ".join([*(f"{c['text']} {c['say']} " + " ".join(x["title"] for x in c.get("things") or []) for c in t["chats"]), p["title"] if p else ""]).lower()
    return out[::-1]


@tool("talk_back", "Go back to an earlier conversation: its project, its draft and the last thing you saw", ME, "write", {"about": T}, need=["about"], hear=[r"^(?:go |take me )?back to (?:the |our |my )?(?P<about>.+?) (?:conversation|talk|chat|topic|discussion|thread)$", r"^let's go on with (?:the |our )?(?P<about>.+?)$"])
def talk_back(ctx, about):
    W = [rf"\b{re.escape(S.stem(w))}" for w in context.words(about)]; L = [t for t in talks() if any(x.get("things") for x in t["chats"])]; has = lambda text: all(re.search(w, text.lower()) for w in W); hit = [t for t in L if W and has(t["text"])]
    if not hit: raise Refused(f"I found no conversation about {about}.", "bad_input")
    t = next((t for t in hit if any(has(f"{c['text']} {' '.join(x['title'] for x in c.get('things') or [])}") for c in t["chats"])), hit[0]); last = next(c for c in reversed(t["chats"]) if c.get("things")); things = [x for x in last["things"] if x.get("path") or not (store.get(x.get("id") or "") or {"gone": True})["gone"]]; draft = next((r for c in reversed(t["chats"]) for x in reversed(c.get("things") or []) if x["kind"] == "draft" and (r := store.get(x.get("id") or "")) and not r["gone"]), None)
    if t["project"]: store.meta("project_now", t["project"])
    context.keep(things=things, lists=[things, *context.talk()["lists"]][:5] if len(things) > 1 else context.talk()["lists"]); p = store.get(t["project"] or ""); newer = [x for x in L if x["at"] > t["at"] and x is not t]
    return {"say": f"Back to {dt.datetime.fromtimestamp(t['at']):%A}" + (f" in {p['title']}" if p else "") + f". You asked: \"{last['text']}\". {line(last['say'])}" + (f" The draft: {missions.name(draft)}." if draft else "") + (" There is a newer talk, about something else." if newer else ""), "draft": draft, "items": [*([draft] if draft else []), *[r for x in things if (r := context.record(x)) and r["id"] != (draft or {}).get("id")]], "project": p, "last": last["say"]}
