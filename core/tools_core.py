"""Tasks, notes, memory, missions, schedules and the morning brief: the tools all three agents share."""
import datetime as dt, os, re, sys
from . import context, missions, store, tools, when as clock
from .tools import Refused, tool

TEXT = {"type": "string"}; ID = {"id": TEXT}
SPOT = {"morning": 9, "noon": 12, "afternoon": 15, "evening": 18, "tonight": 20, "night": 20}
SHORT = re.compile(r"\b(?:thurs|thur|tues|weds)\b", re.I)          # "thurs at 3" was heard as "at 3"
BOTH = re.compile(r"\b(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*,? (?:the )?(?=(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d)", re.I)          # "sunday january 10": the date counts, not the next Sunday


def when(text, now=None):
    """words -> a local datetime (core/when.py reads them); a day without a time is nine in the morning"""
    text = SHORT.sub(lambda m: {"th": "thursday", "tu": "tuesday", "we": "wednesday"}[m[0][:2].lower()], BOTH.sub("", text)) if text else text
    z, said = clock.zone(text)
    if said and z is None: raise Refused(f"I do not know the time zone \"{said}\", so I took no time from it. Say it like: Friday at 5 PM Pacific time.", "bad_input")
    if re.match(r"\s*\d{4}-\d\d-\d\d", text or "") and not z:
        try: x = dt.datetime.fromisoformat(text.strip()); x = x.astimezone().replace(tzinfo=None) if x.tzinfo else x; return x.replace(hour=9) if len(text.strip()) == 10 else x
        except ValueError: return None
    w = clock.at(text, now and now.astimezone()) if text and (re.search(r"\b(?:at|by|around) \d|\d ?[ap]\.?m\b|\d:\d\d", text, re.I) or not re.search(r"\b(?:tonight|morning|afternoon|evening|night|noon)\b", text, re.I)) else None          # "tonight at 8" is the evening
    return (w.start.replace(tzinfo=None, hour=9) if w.day else w.start.replace(tzinfo=None)) if w else _when(text, now)
def _when(text, now=None):
    """words -> datetime, or None: "tomorrow 10am", "friday at 6", "in 2 hours", "tonight", "2027-01-05 14:00"."""
    t, now = " ".join((text or "").lower().split()), now or dt.datetime.now(); 
    if m := re.search(r"in (\d+|an?) (minute|hour|day|week)s?", t): return now + dt.timedelta(**{m[2] + "s": 1 if m[1][0] == "a" else int(m[1])})
    if m := re.search(r"(\d{4})-(\d\d)-(\d\d)(?:[ t](\d\d):(\d\d))?", t): return dt.datetime(*map(int, [x or 0 for x in m.groups()]))
    day = None
    if "tomorrow" in t: day = 1
    elif "today" in t or "tonight" in t: day = 0
    elif m := re.search(r"\b(mon|tue|wed|thu|fri|sat|sun)(?:day|s|sday|nesday|rs|rsday|urday)?\b", t): day = (missions.DAYS.index(m[1]) - now.weekday()) % 7 or 7
    c = re.search(r"\b(?:at )?(\d{1,2})(?::(\d\d))?\s*(am|pm)\b|\bat (\d{1,2})(?::(\d\d))?\b|\b(\d{1,2}):(\d\d)\b", t); w = next((h for k, h in SPOT.items() if k in t), None)
    if day is None and not c and w is None: return None
    h, mi = (int(c[1] or c[4] or c[6]), int(c[2] or c[5] or c[7] or 0)) if c else (w if w is not None else 9, 0)
    if c and c[3]: h = h % 12 + 12 * (c[3] == "pm")
    elif c and 1 <= h <= 6 and not c[6]: h += 12                                                   # "at 3" is the afternoon
    if h > 23 or mi > 59: return None
    x = dt.datetime(now.year, now.month, now.day, h, mi) + dt.timedelta(days=day or 0); return x + dt.timedelta(days=1) if day is None and x <= now else x


def iso(x): return x.astimezone().isoformat(timespec="minutes") if x else ""
def plain(s): x = dt.datetime.fromisoformat(s) if s else None; return store.nice(x, "%a %b %d, %I:%M %p").replace(":00", "") if x else ""
def one(kind, q):
    """by id, "that", or the best match for a few words; two that fit equally = one question back"""
    return context.one(kind, q)


WORDS = r"(?: (?:by|due|for|on)? ?(?P<due>(?:today|tomorrow|tonight|next week|in \d+ \w+|(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?)\b.*))?$"
DAY = r"(?:today|tomorrow|tonight|next week|this (?:morning|afternoon|evening|weekend)|(?:next |this )?(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?|(?:january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}(?:st|nd|rd|th)?)"
NO_DAY = re.compile(r"\b(?:about|of|until|till|from|between|before|after|and|or|the|a|my|last|next|this|every|each|black|good|is|to|in|with|plan|call it|not)$", re.I)          # "write about Friday", "Black Friday": the day belongs to the task
def day_off(title, due=""):
    """"call the printer friday at 3" -> the task and its day: the last words are a day (and a time), and the rest still reads as a task"""
    t = "" if due else r"(?:,? (?:(?:at|by|around) )?(?:\d{1,2}(?::\d\d)?(?: ?[ap]\.?m\.?)?|noon))?"; m = re.fullmatch(rf"(?P<t>.+?)(?: (?:by|due|for|on))? (?P<d>{DAY}{t})", title.strip(" ."), re.I)
    if not m or NO_DAY.search(m["t"]) or (len(m["t"].split()) < 2 and not re.search(r"\d", m["d"])): return title, due
    d = f"{m['d']} {due}".strip(); return (m["t"].strip(" ,"), d) if when(d) else (title, due)


@tool("task_add", "Add a task", "Planning", "write", {"title": TEXT, "due": TEXT, "why": TEXT, "room": TEXT, "ring": TEXT, "another": {"type": "boolean"}}, need=["title"], hear=[r"add (?:a |one )(?P<title>verification|follow-up) task", r"^(?:(?:please )?(?:do not|don't) (?:let me )?forget to |(?:please )?remember to )(?P<title>(?!go\b|leave\b|run\b|think\b|know\b|sleep\b|eat\b|talk\b|see\b|ask you\b).+?)(?: (?P<due>(?:at|in|on|by|tomorrow|tonight|today|this (?:morning|afternoon|evening)|next)\b[^,]*))?$", r"^(?P<ring>remind me|set a reminder|(?:give|send) me a reminder)(?: (?:for )?(?P<due>(?:at|in|on|tomorrow|tonight|today|this|next|mon|tues?|wed|thu|fri|sat|sun)[^,]*?),?)? (?:to|that|about) (?P<title>(?:(?! (?:at|in|on|by|tomorrow|tonight|today|next|this) ).)+)$", r"^(?P<ring>remind me|set a reminder) (?:to|that|about) (?P<title>.+?) (?P<due>(?:at|in|on|by|tomorrow|tonight|today|this (?:morning|afternoon|evening)|next)\b[^,]*)$", r"^(?P<due>in (?:an?|\d+) (?:min\w*|hours?)|(?:tomorrow |today |tonight )?at [\d:]+(?: ?[ap]m)?(?: tomorrow| today)?|tomorrow),? (?P<ring>remind me) (?:to|that|about) (?P<title>.+)$", r"^(?P<due>(?:(?:tomorrow |today |tonight )?at [\d:]+(?: ?[ap]m)?(?: tomorrow| today)?|tomorrow|in (?:an?|\d+) (?:min\w*|hours?))),? (?P<title>(?P<ring>call|phone|pay|pick up|buy|take|bring) .+)$", r"^(?:remind me to|add (?:a )?task(?: to|:)?|i (?:need|have) to(?! (?:go|leave|run|think|know|sleep|eat|talk|see)\b)|don't let me forget to|put on my list:?) (?P<title>.+?)" + WORDS, r"^put (?P<title>.+?) on my (?:list|to-?do list)$"])
def task_add(ctx, title, due="", why="", room="", ring="", another=False):
    p = context.named(m[2], ("project",)) if (m := re.fullmatch(r"(.+?) (?:to|for|in|into) (?:the |my )?(.+?) project", title, re.I)) else []; p = p[0] if len(p) == 1 else None; title = m[1] if p else title                       # "... to the garden project": the place, not a part of the name
    if title.lower() in ("verification", "follow-up"):                      # what to check comes from the step before
        o = next((s["out"] for s in reversed((store.get(ctx["mission"] or "") or {}).get("steps", [])) if (s.get("out") or {}).get("verify")), None)
        if not o: raise Refused("What should the task be about? Say: add a task to ...", "bad_input")
        title, why = o["verify"], why or o["say"]
    if due and re.fullmatch(r"(?:turn|switch) (?:the |my )?(?:[\w']+ )?(?:pc|computer|mac|macbook|lights?|lamp|heat|heating|heater|ac|tv|oven|bot|router|wi-?fi|phone|machine|printer|fan|boiler|water|power|alarm)", title, re.I): title += " on"      # "turn the PC on Thursday": the word belongs to both
    if not ctx["mission"] and due and NO_DAY.search(title) and re.match(DAY, due, re.I): title, due = f"{title} {due}", ""
    elif not ctx["mission"] and not re.match(DAY, due or "", re.I): title, due = day_off(title, due)
    x = when(due)
    if ring and due and not x: title, due = f"{title} {due}", ""                                           # "... about the garden at the shop": a place, no time
    d = (x.astimezone().isoformat(timespec="seconds") if ring else iso(x)) if x else ""; same = [t for t in store.find("task", status="open", title=title) if t["due"][:10] == d[:10] or not another and not (ring and d and t["due"])]                             # another: "and again tomorrow" stands beside the one for today
    t = same[0] if same else store.put("task", {"title": title, "status": "open", "due": d, "why": why, "room": room, **({"project": p["id"]} if p else {}), **({"ring": True} if ring else {})}, by=ctx["agent"], source=ctx["mission"] or "said", client=p["client"] if p else "")
    if same and ring and d: t = store.put("task", {"due": d, "ring": True}, id=t["id"], by="owner")
    if ctx["mission"]: store.link(t["id"], ctx["mission"], "from")
    return {"say": f"{'Already on your list' if same else 'Task added'}: {title}" + (f", in {p['title']}" if p else "") + (f", {plain(t['due'])}." if t["due"] else ".") + ((" I say it then." if t["due"] else " Say when, and I remind you then.") if ring else ""), "task": t}


@tool("task_done", "Mark a task done", "Planning", "write", {"task": TEXT}, need=["task"], hear=[r"^(?:mark|set|check off|tick off) (?P<task>.+?) (?:as )?(?:done|finished|complete)$", r"^(?:check|tick) off (?P<task>.+?)$", r"^i(?: have|'ve)?(?: just)? (?:finished|did|done) (?P<task>(?!not\b|the step|this step|my step).+?)$", r"^(?P<task>(?!.*\b(?:when|once|if|until|what|which|who|how)\b|(?:this|that|the|my) (?:client|project|mission)\b(?! \w+ is)).+?) is (?:done|finished)$"])
def task_done(ctx, task): t = one("task", task); store.put("task", {"status": "done", "ended": iso(dt.datetime.now())}, id=t["id"], by=ctx["agent"]); return {"say": f"Done: {t['title']}.", "task": t["id"]}


def turn(t):
    """his own order for a task: 0 first, 1 normal, 2 can wait. What is due today or late does not wait, whatever he said before"""
    o = t.get("order") or ("first" if t.get("high") else ""); return 0 if o == "first" else 2 if o == "later" and not "" < (t.get("due") or "")[:10] <= str(dt.date.today()) else 1
@tool("task_rank", "Give a task its place: first, normal, or it can wait", "Planning", "write", {"task": TEXT, "to": {**TEXT, "enum": ["first", "normal", "later"]}}, need=["task", "to"])
def task_rank(ctx, task, to):
    t = one("task", task); t = store.put("task", {"order": "" if to == "normal" else to, "high": False}, id=t["id"], by="owner"); d = plain(t["due"]).replace(", 11:59 PM", "") if t.get("due") else ""
    return {"say": f"{t['title'][:1].upper()}{t['title'][1:]} " + ("comes first now." if to == "first" else "has its normal place again." if to == "normal" else "can wait. It goes to the end of your list." if turn(t) == 2 else f"was due {d}, so it stays on today's list. Say: move it to Friday." if t["due"] < iso(dt.datetime.now()) else f"is due {d}, so it stays on today's list. Say: move it to Friday."), "task": t}


@tool("task_list", "Show open tasks", "Planning", "read", {}, hear=[r"(?:my|open|show|list).{0,12}tasks", r"how many (?:open )?tasks(?: are (?:there|open|left)| do i have| have i got)?(?: open| left| now| still)*", r"to.?do list"])
def task_list(ctx):
    T = sorted((t for s in ("open", "doing") for t in store.find("task", scope="real", status=s, limit=20000)), key=lambda t: (turn(t), t.get("due") or "9")); return {"say": f"{len(T)} open task{'s' * (len(T) != 1)}." + (f" Next: {T[0]['title']}." if T else ""), "items": [{**t, "order": ("first", "", "later")[turn(t)]} for t in T]}


YOU = {"my": "your", "i": "you", "i'm": "you are", "i’m": "you are", "me": "you", "mine": "yours", "am": "are", "myself": "yourself"}
def to_him(s):
    """his own words said back to him: "my car is a honda" -> "Your car is a honda" """
    s = re.sub(r"\b(?:my|mine|myself|me|i['’]m|i(?!['’.])|am)\b", lambda m: YOU[m[0].lower()], s, flags=re.I); return s[:1].upper() + s[1:]
@tool("recall", "Search everything saved here", "Missions and memory", "read", {"q": TEXT, "kind": TEXT}, need=["q"], hear=[r"^(?:what do you (?:know|remember) about|do you remember) (?P<q>.+?)$"])
def recall(ctx, q, kind=None):
    """what he told him first, then the papers; the answer says it, it does not count it"""
    R = [r for r in [*(store.find("memory", q, limit=60) if kind in (None, "memory") else []), *store.find(kind, q, limit=60, but=("chat", "approval", "mission", "talk", "memory"))] if not (r["kind"] == "memory" and (r.get("state") == "old" or (r.get("until") or "9") < iso(dt.datetime.now())))][:30]; M = [r for r in R if r["kind"] == "memory"]; X = [r for r in R if r["kind"] != "memory"]
    say = " ".join(to_him(m["text"].rstrip(".")) + "." for m in M[:3]) + (f" {len(M) - 3} more in my memory." if len(M) > 3 else "")
    if X: many = f"thing{'s' * (len(X) != 1)}"; say += f" And {len(X)} other {many} about {q}." if M else f"I have {len(X)} {many} about {'you' if q.lower() in ('me', 'myself') else q}, newest first."
    words = lambda r: str(r.get("text") or r.get("body") or r.get("title") or "").strip().rstrip(".")
    if X and not M and len(X) < 4 and all(r["kind"] == "note" and 0 < len(words(r)) < 161 for r in X): say = " ".join(to_him(words(r)) + "." for r in X)          # "when does the gym close" after "write down that the gym closes at 9": the line itself, not "I have 1 thing about it" (2027-01-02)
    return {"say": say or f"Nothing saved about {q}.", "items": R}


@tool("record_edit", "Change a saved record", "Missions and memory", "write", {**ID, "fields": {"type": "object"}, "rev": {"type": "integer"}}, need=["id", "fields"])
def record_edit(ctx, id, fields, rev=None):
    """rev = the version his window showed. Was it saved in another window since? Then what both changed is not written over: both versions stay and he chooses (note_review)"""
    r = store.get(id)
    if not r or r["kind"] in ("approval", "mission", "schedule"): raise Refused("That record cannot be changed by hand.", "bad_input")
    late = rev is not None and rev < r["rev"]; was = next((v["data"] for v in store.history(id) if v["rev"] == rev), {}) if late else {}; both = [k for k, v in fields.items() if late and v != r.get(k) and was.get(k) != r.get(k)]; rest = {k: v for k, v in fields.items() if k not in both}
    L = [store.put("review", {"title": f"Two versions: {missions.name(r)[:80]}", "of": id, "field": k, "kept": r.get(k), "other": fields[k], "status": "open"}, key=f"{id}:{k}", client=r["client"], by="owner", source="another window") for k in both]; r = store.put(r["kind"], rest, id=id, by="owner") if rest else r
    return {"say": "This was changed in another window after you opened it. Nothing is lost: the newer version stands and yours is kept beside it. Say: show the two versions." if both else "Saved.", "record": r, "reviews": [x["id"] for x in L]}


@tool("record_undo", "Bring back the version before", "Missions and memory", "write", ID, need=["id"])
def record_undo(ctx, id):
    r = store.get(id)
    if not r or r["kind"] in ("approval", "mission", "schedule"): raise Refused("There is nothing to undo there.", "bad_input")
    r = store.put(r["kind"], {}, id=id, by="owner") if r["gone"] else store.undo(id)
    if not r: raise Refused("There is no older version.", "bad_input")
    return {"say": "Back to the version before.", "record": r}


@tool("mission_list", "Show missions", "Missions and memory", "read", {}, hear=[r"(?:my|open|show|list|running).{0,12}missions", r"what are you (?:doing|working on)"])
def mission_list(ctx): M = [m for m in store.find("mission", limit=100) if not m.get("away")][:50]; O = [m for m in M if m["status"] in missions.OPEN]; n = len(O); return {"say": f"{n} mission{'s' * (n != 1)} open: " + "; ".join(m["title"] for m in O[:3]) + (f"; and {n - 3} more" if n > 3 else "") + "." if n else "No mission is open right now.", "items": M}


@tool("mission_do", "Pause, resume, cancel, retry or hand over a mission", "Missions and memory", "write", {"mission": TEXT, "do": {"type": "string", "enum": ["pause", "resume", "cancel", "retry", "handoff"]}, "to": {"type": "string", "enum": ["jarvis", "friday", "edith"]}, "note": TEXT}, need=["mission", "do"],
      hear=[r"^(?P<do>pause|resume|cancel|retry) (?:the |my )?mission (?P<mission>.+?)$", r"^(?P<do>pause|resume|cancel|retry) (?:the |my )?(?P<mission>(?!(?:the |my )?(?:paused|interrupted|stopped|unfinished|last|this|that|the|my|a|it)\b).+?) mission$"])
def mission_do(ctx, mission, do, to="", note=""): m = missions.do(one("mission", mission)["id"], do, to, note); return {"say": f"{m['title']}: {'handed to ' + to.upper() if do == 'handoff' else m['status']}.", "mission": m}


@tool("mission_start", "Start a mission from steps", "Missions and memory", "write", {"title": TEXT, "steps": {"type": "array"}, "night": {"type": "boolean"}, "key": TEXT}, need=["title", "steps"])
def mission_start(ctx, title, steps, night=False, key=None):
    try: S = [missions.step(s["id"], s["tool"], s.get("args"), s.get("need", ()), s.get("any", False), s.get("say", "")) for s in steps]; bad = [s["tool"] for s in S if s["tool"] not in tools.TOOLS]
    except (KeyError, TypeError): raise Refused("Each step needs an id and a tool.", "bad_input")
    if bad: raise Refused(f"There is no tool called {bad[0]}.", "bad_input")
    m = missions.start(title, S, ctx["agent"], key=key, night=night, source=ctx["mission"] or "said"); return {"say": f"Started: {title}.", "mission": m}


@tool("income_mission", "Find paid online work, with proof, and draft the best proposal", "Research", "write", {"night": {"type": "boolean"}}, hear=[r"^(?:please )?(?:find|look for|get|search).{0,20}(?:paid work|online work|freelance|gigs|income|ways to (?:make|earn))", r"^(?:go )?(?:make|earn) (?:me |us )?(?:some |more )?money", r"^(?:how|where|what) can (?:i|we) (?:make|earn) (?:some |more )?money"])
def income_mission(ctx, night=False):
    st = missions.step; m = missions.start("Find paid online work", [st("search", "income_search", say="Read the job sources"), st("best", "income_list", need=["search"], say="Keep only funded, fixed-price work that allows AI"), st("terms", "paid_check", need=["best"], say="Check the best one again: open, funded, rules, deadline"), st("draft", "proposal_draft", {"which": "$terms.id"}, need=["terms"], say="Draft the best proposal"), st("preview", "paid_preview", {"which": "$terms.id"}, need=["draft"], say="Make a private first picture for it", may=True),
        st("edith", "task_add", {"title": "Read and OK the proposal draft", "why": "Nothing is sent until you do it yourself.", "room": "agency"}, ["draft", "preview"], any=True, say="Put the draft on your list"), st("brief", "morning_brief", need=["edith"], any=True, say="Put it in the morning report")],
        ctx["agent"], goal="Paid, remote, fixed-price work Claude can do most of", key=f"income:{dt.date.today()}", night=night); return {"say": "Mission started. The findings, the draft and the proof will be in your morning report.", "mission": m}


@tool("schedule_add", "Do something at set times", "Planning", "write", {"tool": TEXT, "at": TEXT, "every": {"type": "string", "enum": ["day", "hour", *missions.DAYS]}, "args": {"type": "object"}, "title": TEXT}, need=["tool", "at"])
def schedule_add(ctx, tool, at, every="day", args=None, title=""):
    if tool not in tools.TOOLS: raise Refused(f"There is no tool called {tool}.", "bad_input")
    x = when(at)
    if not x: raise Refused("I did not understand the time.", "bad_input")
    s = missions.schedule(title or tools.TOOLS[tool]["say"], [missions.step("do", tool, args)], {"every": every, "at": f"{x:%H:%M}"}, ctx["agent"], key=f"{tool}:{every}"); return {"say": f"{s['title']}: every {every} at {store.nice(x, '%I:%M %p')}.", "schedule": s}


@tool("schedule_list", "Show what runs by itself", "Planning", "read", {}, hear=[r"(?:what|show|list).{0,20}(?:runs by itself|automations?|routines|scheduled jobs)", r"what(?:'s| is) scheduled"])
def schedule_list(ctx): from .tools_protocol import own_jobs; return own_jobs(ctx)


@tool("schedule_switch", "Turn a schedule on or off", "Planning", "write", {**ID, "on": {"type": "boolean"}}, need=["id", "on"])
def schedule_switch(ctx, id, on):
    if (store.get(id) or {}).get("kind") != "schedule": raise Refused("There is no such schedule.", "bad_input")
    s = store.put("schedule", {"on": on, "last": dt.datetime.now().timestamp()}, id=id); return {"say": f"{s['title']} is {'on' if on else 'off'}."}


@tool("activity", "Tell what happened", "Missions and memory", "read", {"hours": {"type": "integer", "minimum": 1, "maximum": 720}}, hear=[r"^what (?:happened(?: (?:today|last night|overnight|tonight|here))?$|did (?:you|friday|edith|jarvis) do)", r"^(?:show |my |the |recent )*activity(?: log)?$"])
def activity(ctx, hours=24):
    """what was done, not what was looked at: a page that asks for the timer every minute is no work"""
    from . import tools; since = dt.datetime.now().timestamp() - hours * 3600; M = [m for m in store.find("mission", limit=100) if m["at"] > since and m.get("source") != "schedule"]; look = {n for n, t in tools.TOOLS.items() if t["level"] == "read"}; L = [l for l in store.logs(limit=2000) if l["at"] > since and l["level"] != "warn" and not l["data"].get("look") and l["data"].get("tool") not in look]
    I = [{"id": l["ref"] or "", "kind": "note", "title": l["what"], "when": store.nice(dt.datetime.fromtimestamp(l["at"]), "%I:%M %p"), "agent": l["agent"]} for l in L[::-1][:40]]
    return {"say": "\n".join([f"{M[0]['goal']}", *missions.story(M[0])]) if M else f"{len(L)} thing{'s' * (len(L) != 1)} done in the last {hours} hours. Last: {L[-1]['what']}" if L else f"Nothing was done in the last {hours} hours. I only looked things up.", "mission": M[0]["id"] if M else None, "items": I}


@tool("update_write", "Write a short internal update", "Missions and memory", "write", {"about": TEXT}, hear=[r"(?:write|draft|make) (?:me )?(?:an? |one )?(?:(?:short|quick|internal|status) )*update(?: (?:about|on) (?P<about>.+))?"])
def update_write(ctx, about=None):
    """from the records only: what we know, what is open. No AI, so nothing in it can be made up"""
    m = store.get(ctx["mission"]) if ctx["mission"] and not about else one("mission", about) if about else next(iter(store.find("mission", limit=1)), None)
    if not m: raise Refused("There is no mission to write about yet.", "bad_input")
    T = [t for s in m["steps"] if (t := store.get(((s.get("out") or {}).get("task") or {}).get("id") or ""))]
    text = "\n".join([m["goal"], "", "What we know", *[f"- {x}" for x, s in zip(missions.story(m), m["steps"]) if s["status"] == "done"], "", "Open", *([f"- {t['title']}" for t in T if t["status"] != "done"] or ["- Nothing"])])
    d = store.put("draft", {"type": "internal", "title": f"Internal update: {m['title']}", "text": text, "status": "ready", "mission": m["id"]}, key=f"update:{m['id']}", by=ctx["agent"], source=m["id"]); return {"say": "The internal update is written. It stays here; nothing is sent.", "draft": d, "text": text}


@tool("morning_brief", "Write the morning report", "Missions and memory", "write", {"hours": {"type": "integer", "minimum": 1, "maximum": 168}}, hear=[r"^(?:(?:give|show|write|read|make|get|run)(?: me)? )?(?:the |my |a )?(?:morning|daily) (?:report|brief(?:ing)?)\b", r"^brief me\b(?! on)"])
def morning_brief(ctx, hours=16):
    """only what is in the records: what needs him, what is not finished, finished, found, today, what each agent says, what runs next. `rows` is the same report line by line, each with the record it opens"""
    GOING = (*missions.OPEN, "paused"); now = dt.datetime.now(); since = now.timestamp() - hours * 3600; A_ = [m for m in store.find("mission", scope="real", limit=300) if m["id"] != ctx["mission"]]; M = [m for m in A_ if m["at"] > since or m["status"] in GOING]; out, rows = [], []
    def part(title, lines, state=""):
        L = [l if isinstance(l, tuple) else (l, None) for l in lines]
        if L: out.extend(["", f"## {title}", *[f"- {l}" for l, _ in L]]); rows.append({"title": title, "state": state, "lines": [{"text": l, **(r or {})} for l, r in L]})
    to = lambda r, **m: {"id": r["id"], "kind": r["kind"], **m}
    if own := store.get(ctx["mission"] or ""): part(own["title"], [(l, to(own)) for l in missions.story({**own, "steps": [s for s in own["steps"] if s["id"] != ctx["step"]]})])
    if own and own.get("late", 0) > 1: late = f"{own['late']} reports were missed while the computer was off or asleep. This is one report for all of them, with what is true now."; out.extend(["", late]); rows.append({"title": "", "state": "", "lines": [{"text": late}]})
    held = {l["what"]: l["ref"] for l in store.logs(limit=500) if l["level"] == "held" and l["at"] > max(since, (store.meta("notices") or {}).get("sent") or 0)}; part("While it was quiet", [(w, to(r)) if (r := store.get(ref or "")) else w for w, ref in list(held.items())[:12]])
    part("Needs you", [(a["say"], to(a)) for a in store.find("approval", status="waiting")], "you")
    said = lambda m: next((s["why"] for s in m["steps"] if s["status"] in ("failed", "waiting", "skipped") and s["why"]), ""); far = lambda m: f"{sum(s['status'] == 'done' for s in m['steps'])} of {len(m['steps'])} steps done"
    part("Stuck or missing", [(f"{m['title']}: {s['why']}", to(m, step=s["id"], state=s["status"])) for m in M if m["status"] in ("partly", "failed", "waiting") for s in m["steps"] if s["status"] in ("failed", "waiting", "skipped") and s["why"]], "bad")
    part("Not finished yet", [(f"{m['title']}: {far(m)}, {'paused' if m['status'] == 'paused' else 'it goes on by itself'}" + next((f". {s['why']}" for s in m["steps"] if s["status"] in ("todo", "running") and s.get("why")), ""), to(m)) for m in M if m["status"] in GOING and not (m["status"] == "waiting" and said(m))], "open")
    from .tools_quick import birthdays_soon
    part("Birthdays", birthdays_soon())
    part("Done", [(m["title"], to(m)) for m in M if m["status"] == "done"], "done")
    part("Found", [(f"{o['title']}: {o.get('pay', 'pay not stated')}. {o.get('link', '')}", to(o)) for o in store.find("opportunity", scope="real", limit=5) if o["at"] > since])
    part("Drafts to read", [(f"{d.get('title') or d.get('subject')}", to(d)) for d in store.find("draft", scope="real", limit=10) if d["at"] > since])
    day = tools.call("day_brief", {}, ctx["agent"], ctx["mission"]) if "day_brief" in tools.TOOLS else {}; gaps = day.get("gaps") or []; D = day.get("rows") or []; of = lambda r: {"id": r["from"], "kind": r["kind"]}
    part("Appointments today", [(f"{r['title']}, {r['why']}", of(r)) for r in sorted((r for r in D if r["kind"] == "event"), key=lambda r: r["when"])]); part("Mail that waits for you", [(f"{r['title']}: {r['why']}", of(r)) for r in D if r["kind"] == "thread"])
    who = [(n, tools.call(t, {}, ctx["agent"], ctx["mission"]), room) for n, t, room in (("FRIDAY, trading", "friday_brief", "trading"), ("EDITH, agency", "edith_brief", "agency")) if t in tools.TOOLS]; gaps = [*gaps, *[f"{n.split(',')[0]} could not answer: {'its own report broke on a record it did not expect.' if ' failed: ' in r['say'] else r['say']}" for n, r, _ in who if not r["ok"]]]
    part("Could not be read: this part of the report is missing, not empty", [(g, {"tool": "connection_list"}) for g in gaps], "bad")
    part("To do", [(f"{t['title']}{', ' + plain(t['due']) if t.get('due') else ''}", to(t)) for t in task_list(ctx)["items"][:8]])
    for n, r, room in who:
        if r["ok"]: part(n, [(r["say"], {"room": room}), *[(f"{i['title']}: {i.get('state', '')}", to(x) if (x := store.get(i.get("id") or "")) else {"ids": [{"id": x["id"], "kind": x["kind"], "title": missions.name(x)} for x in map(store.get, i["evidence"][:12]) if x]} if isinstance(i.get("evidence"), list) and i["evidence"] else {"room": room}) for i in r.get("items", [])[:5]]])
    S = sorted((x for x in ((missions.coming(s["when"]), s) for s in store.find("schedule", limit=300) if s["on"] and not s.get("hidden")) if x[0]), key=lambda x: x[0]); soon = lambda t: ("today" if (d := dt.datetime.fromtimestamp(t)).date() == now.date() else "tomorrow" if d.date() == now.date() + dt.timedelta(1) else store.nice(d, "%A")) + f" at {store.nice(d, '%I:%M %p')}"
    stay = stays(); part("What runs next by itself", [*[(f"{s['title'].rstrip('.')}, {soon(t)}", to(s)) for t, s in S[:3]], stay["say"]] if S else [f"Nothing is planned. {stay['say']}"])
    u = missions.spent(); part("Used today", [(f"{u['calls']} tool runs, {u['ai']} AI questions, ${u['usd']:.2f}", {"tool": "cost_lines"})])
    text = f"# Morning report, {store.nice(now, '%A %B %d')}\n" + ("\n".join(out) if out else "\nNothing ran and nothing is waiting."); b = store.put("brief", {"title": f"Morning report {now:%Y-%m-%d}", "text": text, "rows": rows}, key=f"{now:%Y-%m-%d}", by=ctx["agent"])
    f = store.home() / "reports"; f.mkdir(exist_ok=True); (f / f"{now:%Y-%m-%d}.md").write_text(text); n = len(store.find("approval", status="waiting")); open_ = sum(m["status"] in (*GOING, "partly", "failed") for m in M)
    return {"say": f"Your report is ready. " + (f"{n} thing{'s' * (n != 1)} need{'s' * (n == 1)} you." if n else "" if gaps or open_ else "Nothing waits for you.") + (f" {open_} job{'s' * (open_ != 1)} {'is' if open_ == 1 else 'are'} not finished." if open_ else "") + (f" Careful: {' '.join(gaps)}" if gaps else ""), "gaps": gaps, "brief": b["id"], "text": text, "rows": rows, "stays": stay["on"]}


def stays():
    """does it go on when the window is closed? {"on": True | False | None, "say"}: None = it runs, but nobody starts it again"""
    if sys.platform == "emscripten": return {"on": False, "say": "On this phone I work only while this page is open. What was missed runs once when you open it again."}
    if "olympus" in os.environ.get("XPC_SERVICE_NAME", "") or os.environ.get("OLYMPUS_KEPT"): return {"on": True, "say": "It runs with the window closed and starts by itself when you sign in. While the computer sleeps or is off nothing runs; what was missed runs once after that."}
    return {"on": None, "say": "Closing the window does not stop it. It was started by hand, so after a restart of the computer somebody has to start it again."}


DEFAULTS = [("Morning report", "morning_brief", {"every": "day", "at": "06:00"}, "jarvis"), ("Trading check", "friday_check", {"every": "day", "at": "05:30"}, "friday"), ("Agency day", "agency_day", {"every": "day", "at": "05:00"}, "edith")]
def first_run():
    """the three daily jobs, made once; he can switch each one off"""
    for title, name, at, who in DEFAULTS:
        if name in tools.TOOLS and not store.find("schedule", asked=f"{name}:day"): missions.schedule(title, [missions.step("do", name)], at, who, key=f"{name}:day")
