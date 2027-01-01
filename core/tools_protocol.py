"""Protocols and what runs by itself, by voice: make one in a sentence, say its name to run it, change it, see it, end it. Every version stays; nothing here gets a right it did not have.
A protocol is a "routine" record (core/tools_missions.py runs it); what runs at set times is a "schedule"."""
import datetime as dt, re, time
from . import context, missions, store, tools
from .tools import Refused, call, tool
from .tools_missions import steps_for, when

G, PLAN, T = "Missions and memory", "Planning", {"type": "string", "maxLength": 1500}
n_ = lambda n, w, p=None: f"{n} {w if n == 1 else p or w + 's'}"
END = re.compile(r"^(?:the |my )|(?: protocol| routine| macro)$", re.I)
def plain(n): return " ".join(END.sub("", END.sub("", n.strip(" \"'.!?"))).split())
def saved(n): n = plain(n).lower(); return next((r for r in store.find("routine", limit=500) if plain(r["title"]).lower() == n), None)
def steps_of(r): return [s["say"].rstrip(".") for s in r["steps"]]


@tool("protocol_make", "Keep several steps under a name; from then on the name alone runs them", G, "write", {"name": T, "what": T, "replace": {"type": "boolean"}}, need=["name", "what"], hear=[
    r"^(?:make|create|save|add|set up|build|define) (?:me )?(?:a |an |the )?(?:new )?(?:protocol|routine|macro) (?:called |named |for )?(?P<name>[^:,]+?)(?:: ?| that | which |, )(?:it )?(?P<what>.+)$",
    r"^(?:when(?:ever)?|if|every time) i say (?P<name>\"[^\"]+\"|'[^']+'|[\w' -]{2,40}?), (?:then |you )?(?P<what>(?!i mean|it means|that means|call ).+)$", r"^(?P<name>[\w' -]{2,40}?) protocol(?: means|:) ?(?P<what>.+)$"])
def protocol_make(ctx, name, what, replace=False):
    name = plain(name); old = saved(name)
    if not name: raise Refused("How should it be called?", "which", slot="name", want="text")
    if re.fullmatch(r"(?:yes|yeah|yep|yup|no|nope|nah|ok|okay|sure|go ahead|do it|send it|never ?mind|not now|later|thanks|thank you)(?: (?:please|sir|jarvis))?", name, re.I): raise Refused(f"\"{name}\" is how you answer me. Give it another name.", "which", slot="name", want="text", args={"what": what})          # else every "no" of his would do it (GUARD, 2027-01-01)
    if h := tools.match(name, True): raise Refused(f"\"{name}\" is a command already ({tools.TOOLS[h[0]]['say'][0].lower()}{tools.TOOLS[h[0]]['say'][1:]}). Give it another name.", "which", slot="name", want="text", args={"what": what})
    S = steps_for(ctx, spoken(what))
    if old and not replace: raise Refused(f"There is a {old['title']} already, with {n_(len(old['steps']), 'step')}: {'; '.join(steps_of(old))}. Replace it? The old one stays in its history.", "which", slot="name", want="text", yes={"replace": True}, args={"what": what})
    r = store.put("routine", {"title": old["title"] if old else name, "steps": S, "params": {}, "needs": [], "project": None, "from": None, "goal": what, "said": True}, id=old and old["id"], key=None if old else name.lower(), by="owner"); ask = [s for s in S if tools.TOOLS[s["tool"]]["level"] == "ask"]
    return {"say": f"Say \"{r['title']}\" and I do {n_(len(S), 'thing')}: " + "; ".join(f"{i}. {x}" for i, x in enumerate(steps_of(r), 1)) + "." + (f" {n_(len(ask), 'step')} still ask{'s' if len(ask) == 1 else ''} for your yes every time." if ask else ""), "routine": r, "items": [r]}
def spoken(what):
    """the steps as he says them: "opens Spotify and starts ..." -> "open Spotify and start ..." """
    fix = lambda m: m[1] + {"does": "do", "goes": "go"}.get(m[2].lower(), m[2][:-1]); VERB = r"(?:opens|starts|plays|shows|adds|reads|tells|sets|closes|checks|writes|makes|pauses|stops|turns|sends|gives|runs|puts|arranges|reminds|does|goes)"
    return re.sub(rf"(^|, |\band |\bthen )({VERB})\b", fix, what.strip(" ."), flags=re.I)


@tool("protocol_list", "The protocols he can say, with their steps", G, "read", {"name": T}, hear=[r"^(?:what|which) (?:protocols|macros|saved routines) (?:do (?:you|i|we) have|are there|can i (?:say|run))$", r"^(?:show|list)(?: me)? (?:all )?(?:the |my |your )?(?:protocols|macros|saved routines)$", r"^what (?:does|do|is in|happens in|happens when i say) (?:the |my )?(?P<name>[\w' -]+? protocol)(?: do)?$"])
def protocol_list(ctx, name=""):
    from .tools_missions import protocol
    if name:
        r = saved(name) or protocol(plain(name))
        if not r: raise Refused(f"I have no protocol called {plain(name)}.", "bad_input")
        return {"say": f"{r['title']}: " + "; ".join(f"{i}. {x}" for i, x in enumerate(steps_of(r), 1)) + ".", "items": [r] if r["id"] else []}
    L = store.find("routine", limit=200); built = [p for n in ("house party", "clean slate") if not saved(n) and (p := protocol(n))]
    return {"say": f"{n_(len(L) + len(built), 'protocol')}. " + " ".join(f"{r['title']}: {', '.join(steps_of(r)[:4]).lower()}{' and more' if len(r['steps']) > 4 else ''}." for r in [*L[:8], *built]) + " Say the name and it runs.", "items": L, "built_in": [p["title"] for p in built]}


@tool("protocol_change", "Change the steps of a protocol: all of them, one more, or one less", G, "write", {"name": T, "what": T, "add": T, "drop": {"type": "integer", "minimum": 1, "maximum": 40}}, need=["name"], hear=[
    r"^(?:change|update|rewrite|make) (?:the |my )?(?P<name>[^:]+?): (?P<what>.+)$", r"^add (?P<add>.+?) to (?:the |my )?(?P<name>[\w' -]+? (?:protocol|routine|macro))$", r"^(?:take|remove|drop|delete) (?:out )?step (?P<drop>\d+) (?:out of|from|of|in) (?:the |my )?(?P<name>.+)$"])
def protocol_change(ctx, name, what="", add="", drop=0):
    r = saved(name) or context.one("routine", plain(name), "name"); S = r["steps"]
    if what: S = steps_for(ctx, spoken(what))
    if add: add = re.sub(r"^(?:a |the )?step(?: to|:)? ", "", add); new = steps_for(ctx, spoken(re.sub(r"^(?=(?:a|an|another|one) )", "add ", add))); ids = {s["id"] for s in S}; [s.update(id=f"n{len(ids) + i}", need=[]) for i, s in enumerate(new)]; S = [*S, *new]
    if drop:
        if drop > len(S): raise Refused(f"{r['title']} has {n_(len(S), 'step')}.", "bad_input")
        if len(S) == 1: raise Refused(f"That is its only step. Say delete the {r['title']} protocol to end it.", "bad_input")
        x = S[drop - 1]; S = [{**s, "need": [i for i in s["need"] if i != x["id"]] + ([i for i in x["need"] if i not in s["need"]] if x["id"] in s["need"] else [])} for s in S if s is not x]
    r = store.put("routine", {"steps": S, **({"goal": what} if what else {})}, id=r["id"], by="owner"); on = [s for s in store.find("schedule", on=True, limit=200) if s.get("routine") == r["id"]]; return {"say": f"{r['title']} is {n_(len(S), 'step')} now: " + "; ".join(f"{i}. {x}" for i, x in enumerate(steps_of(r), 1)) + ". The one before stays; say bring back the last version to have it again.", "routine": r, "items": [r, *on]}
@tool("protocol_drop", "Forget a protocol; it can be brought back", G, "write", {"name": T}, need=["name"], hear=[r"^(?:delete|remove|forget|drop) (?:the |my )?(?P<name>[\w' -]+? (?:protocol|routine|macro))$"])
def protocol_drop(ctx, name):
    r = saved(name) or context.one("routine", plain(name), "name"); store.drop(r["id"]); return {"say": f"{r['title']} is gone. Say undo that to have it back.", "dropped": r["id"]}


def called(t):
    """his whole sentence is the name of a protocol, or it changes something that runs by itself -> (tool, args) or None. Only his own records decide, so no other sentence is taken"""
    s = " ".join(t.strip(" .!?").split()); from . import tools_skills
    if h := tools_skills.called(s): return h
    if (m := re.match(r"add (.+) to (?:the |my )?([\w' -]+?)(?: protocol| routine| macro)?$", s, re.I)) and saved(m[2]): return "protocol_change", {"name": m[2], "add": m[1]}
    if m := re.match(r"((?:start|run|open|play|close|turn|pause|stop|lock|quit|launch) (?:(?!\b(?:i|that|which|from|was|for|on)\b).)+?) ((?:tomorrow |tonight )?at \d[\d:]*(?: ?[ap]m)?(?: tomorrow| tonight)?|in (?:an|half an|\d+) (?:min\w*|hours?))$", s, re.I): return "run_at", {"what": m[1], "at": m[2]}
    if m := re.match(r"remind me (every (?:day|morning|evening|night|weekday|hour|(?:mon|tues|wednes|thurs|fri|satur|sun)day))(?: at ([\d:]+ ?(?:[ap]m)?))? (?:to|that|about) (.+?)(?: at ([\d:]+ ?(?:[ap]m)?))?$|remind me (?:to|that|about) (.+?) (every (?:day|morning|evening|night|weekday|hour|(?:mon|tues|wednes|thurs|fri|satur|sun)day))(?: at ([\d:]+ ?(?:[ap]m)?))?$", s, re.I):
        g = m.groups(); hour = (g[1] or g[3] or g[6] or "").strip(); return "routine_every", {"every": g[0] or g[5], "what": f"remind me to {g[2] or g[4]}", **({"at": hour} if hour else {})}
    if m := re.match(r"(?:remind me )?every (?P<n>\d+|other|couple of|few) (?P<u>minute|min|hour)s?,? (?:to|that|about|remind me (?:to|that|about)) (?P<w>.+)$|remind me (?:to|that|about) (?P<w2>.+?) every (?P<n2>\d+|other|couple of|few) (?P<u2>minute|min|hour)s?$", s, re.I): k = (m["n"] or m["n2"]).lower(); return "routine_every", {"every": f"every {k if k.isdigit() else 3 if k == 'few' else 2} {(m['u'] or m['u2']).lower()}s", "what": f"remind me to {m['w'] or m['w2']}"}
    x = re.sub(r"^(?:run|start|do|execute|activate|initiate) ", "", s, flags=re.I)
    if re.fullmatch(r"clean slate(?: protocol)?", x, re.I) and not saved("clean slate"): return "clean_slate", {}                       # at once, not behind the very jobs it puts away
    if len(x) < 60 and (r := saved(x)) and (r.get("said") or x.lower() != s.lower() or not tools.match(s, True)): return "routine_run", {"name": r["title"]}
    m = re.match(r"(?:(?P<off>stop|turn off|switch off|cancel|pause|end)|(?P<on>turn on|switch on|start|resume|restart)) (?:the |my |doing )?(?P<a>.+?)(?: again)?$|(?:turn|switch) (?:the |my )?(?P<b>.+?) (?P<way>(?:back )?on|off)(?: again)?$|(?:skip) (?:the |my )?(?P<c>.+?) (?P<day>tomorrow|today|this time|next time|once)$|(?:change|move|shift|set|do|run) (?:the |my )?(?P<d>.+?) (?:to|at|from now on at) (?P<at>[^,]{1,24}?)(?: instead| from now on)?$", s, re.I)
    if not m: return None
    if ALL.fullmatch(q := m["a"] or m["b"] or m["c"] or m["d"]) or re.fullmatch(r"(?:work ?)?day", q, re.I) or re.fullmatch(r"(?:all )?(?:trading|(?:trading )?bots?|strategies)", q, re.I): return None             # "stop trading" means the bots, never a job of mine that only looks at them
    way = None if m["at"] or m["c"] else bool(m["on"] or m["way"] and "on" in m["way"].lower()); L = [s for s in jobs(q) if way is None or s["on"] is not way]
    if not L: return None
    if m["at"] and not when(f"at {m['at']}" if re.match(r"\d", m["at"]) else m["at"]): return None
    return "job_change", {**({"what": q} if len(L) > 1 else {"id": L[0]["id"]}), **({"at": m["at"]} if m["at"] else {"skip": m["day"].lower()} if m["c"] else {"on": way})}
WEAK = {"the", "my", "check", "job", "routine", "schedule", "automation", "every", "at", "a", "an", "to", "and", "me", "by", "itself"}
ALL = re.compile(r"(?:everything|all|anything)(?: (?:now|right now|please|at once|of it|jobs|missions|work))*", re.I)               # "stop everything" is the emergency stop, never a question which job
def every(w):
    """a set time in words: "every weekday at 8:00 AM" """
    if "once" in w: return f"once, {missions_day(w['once'])}"
    if g := w.get("gap"): return f"every {'hour' if g == 60 else n_(g // 60, 'hour') if g % 60 == 0 else n_(g, 'minute')}, from 8 AM to 10 PM"
    if w["every"] == "hour": return "every hour"
    h = store.nice(dt.datetime.combine(dt.date.today(), dt.time.fromisoformat(w["at"])), "%I:%M %p"); e = w["every"]; part = "morning" if e == "day" and "04:00" <= w["at"] < "12:00" else "evening" if e == "day" and w["at"] >= "17:00" else e
    return f"every {({'mon': 'Monday', 'tue': 'Tuesday', 'wed': 'Wednesday', 'thu': 'Thursday', 'fri': 'Friday', 'sat': 'Saturday', 'sun': 'Sunday'}).get(str(e)[:3], part) if e not in ('month', 'weekday', 'day') else part if e != 'month' else 'month on the ' + str(w.get('on', 'first weekday'))} at {h}"
def missions_day(t): return store.nice(dt.datetime.fromtimestamp(t), "%a %b %d at %I:%M %p")
def jobs(q):
    """the schedules his words mean: every word is in its name or in its time"""
    W = [w for w in re.findall(r"[a-z0-9]+", q.lower()) if w not in WEAK]; raw = re.findall(r"[a-z0-9]+", q.lower()); out = []
    for s in store.find("schedule", limit=300):
        t = f"{s['title']} {s.get('goal') or ''} {every(s['when'])}".lower(); has = lambda w: re.search(rf"\b{re.escape(w[:5])}", t)
        if (W and all(map(has, W)) or not W and any(w in ("check", "job") for w in raw) and all(has(w) for w in raw if w in ("check",))) and ("once" not in s["when"] or s["on"]): out.append(s)
    return out
@tool("job_change", "Change, skip, stop or restart something that runs by itself", PLAN, "write", {"id": T, "what": T, "at": T, "on": {"type": "boolean"}, "skip": T})
def job_change(ctx, id="", what="", at="", on=None, skip=""):
    L = [r] if (r := store.get(id)) and r["kind"] == "schedule" else jobs(what)
    if not L: raise Refused("I know nothing like that which runs by itself.", "bad_input")
    if len(L) > 1: raise Refused(f"{n_(len(L), 'job')} fit: {'; '.join(s['title'] for s in L[:4])}. Which one?", "which", slot="id", choices=[{"id": s["id"], "kind": "schedule", "title": f"{s['title']}, {every(s['when'])}"} for s in L[:6]], args={k: v for k, v in (("at", at), ("on", on), ("skip", skip)) if v not in ("", None, False) or k == "on" and v is False})
    s = L[0]; now = time.time()
    if at:
        x = when(f"at {at}" if re.match(r"\d", at) else at)
        if not x: raise Refused("At what time?", "which", slot="at", want="time", args={"id": s["id"]})
        h = x.hour - 12 if x.hour >= 12 and s["when"].get("at", "12") < "12:00" and not re.search(r"pm|:", at, re.I) else x.hour; w = {**s["when"], "at": f"{h:02d}:{x.minute:02d}"} if "once" not in s["when"] else {"once": x.timestamp()}; s = store.put("schedule", {"when": w, "on": True, "last": now}, id=s["id"], by="owner"); return {"say": f"{s['title']}: {every(w)} from now on. The next time is {missions_day(missions.coming(w))}.", "schedule": s, "items": [s]}
    if skip:
        n = missions.coming(s["when"], dt.datetime.combine(dt.date.today() + dt.timedelta(days=1), dt.time()).timestamp() - 1 if skip == "tomorrow" else None)
        if skip in ("today", "tomorrow") and dt.datetime.fromtimestamp(n).date() != dt.date.today() + dt.timedelta(days=skip == "tomorrow"): return {"say": f"{s['title']} does not run {skip}. It comes next {missions_day(n)}.", "schedule": s}
        s = store.put("schedule", {"skip": [*[x for x in s.get("skip") or [] if x > now - 86400], int(n)]}, id=s["id"], by="owner"); return {"say": f"I skip {s['title']} on {missions_day(n)}. After that it goes on as before.", "schedule": s, "items": [s]}
    s = store.put("schedule", {"on": bool(on), "last": now}, id=s["id"], by="owner"); return {"say": f"{s['title']} is {'on again: ' + every(s['when']) + ', next ' + missions_day(missions.coming(s['when'])) if on else 'off. It keeps its steps; say turn it back on when you want it'}.", "schedule": s, "items": [s]}


@tool("own_jobs", "What runs by itself: when, and when next", PLAN, "read", {"part": T}, hear=[r"^what (?:do you do|happens|runs|do you check) (?:by yourself|by itself|on its own|automatically)$", r"^what (?:runs|happens|do you do) every (?P<part>morning|evening|night|day|hour|week|month|weekday|monday|tuesday|wednesday|thursday|friday|saturday|sunday)$"])
def own_jobs(ctx, part=""):
    L = [s for s in store.find("schedule", limit=300) if not s.get("hidden") and (not part or part in every(s["when"]).lower() or part == "day" and s["when"].get("every") in ("day",))]; on, off = [s for s in L if s["on"]], [s for s in L if not s["on"] and "once" not in s["when"]]; nx = lambda s: missions.coming(s["when"]) if "once" not in s["when"] else s["when"]["once"]; on.sort(key=nx); looks = store.find("lookout", on=True, limit=200) if not part else []
    return {"say": (f"{n_(len(on), 'thing')} run{'s' if len(on) == 1 else ''} by {'itself' if len(on) == 1 else 'themselves'}{' every ' + part if part else ''}: " + "; ".join(f"{s['title'].rstrip('.')}, {every(s['when'])}" for s in on[:6]) + (f"; and {len(on) - 6} more" if len(on) > 6 else "") + "." if on else f"Nothing runs by itself{' every ' + part if part else ''}.") + (f" Switched off: {', '.join(s['title'] for s in off[:3])}." if off else "") + (f" I also keep {n_(len(looks), 'thing')} in sight and tell you when they change." if looks else ""), "items": [*on, *off]}


# ------------------------------------------------------------------ each agent about its own part, and how they talk
@tool("agent_open", "What is open right now, for the agent he asks", PLAN, "read", {}, hear=[r"^what(?:'s| is) (?:still )?(?:open|pending|left|up)(?: (?:today|right now|now|with you))?$", r"^(?:status|status report|sitrep|give me (?:a |the |your )?status(?: report)?|how (?:are|is) (?:things|everything)(?: going)?|how(?:'s| is) it going|where do we stand)$"])
def agent_open(ctx):
    a = ctx["agent"]; r = call({"friday": "friday_brief", "edith": "edith_brief"}.get(a, "today"), {}, a); M = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN and (a == "jarvis" or m["agent"] == a) and m["id"] != ctx["mission"]]; W = [w for w in store.find("approval", limit=50, status="waiting") if a == "jarvis" or w["agent"] == a]
    return {"say": r["say"] + (f" {n_(len(M), 'job')} running: {', '.join(m['title'] for m in M[:3])}." if M else "") + (f" {n_(len(W), 'thing')} wait{'s' if len(W) == 1 else ''} for your yes: {'; '.join(w['say'] for w in W[:3])}." if W else ""), "items": [*(r.get("items") or [])[:10], *M], "waiting": W}


@tool("manner", "How the agents talk: shorter, longer, or without a joke", G, "write", {"how": {"type": "string", "enum": ["brief", "short", "shorter", "longer", "more", "serious", "light", "normal"]}}, hear=[r"^(?:be|talk|answer|speak) (?:more |a bit |a little )?(?P<how>brief|short|shorter|longer|more|serious|light|normal)(?:ly|er)?(?: again| please)?$", r"^(?:keep it|make it) (?P<how>short|brief)$", r"^no (?:more )?(?:jokes|humou?r)$"])
def manner(ctx, how="serious"):
    from . import tools_memory
    if how in ("serious", "light", "normal"): store.meta("manner", None if how != "serious" else "serious"); return {"say": "Understood. Facts only." if how == "serious" else "As you like. I keep it dry."}
    long = how in ("longer", "more"); tools_memory.style_set(ctx, "more detailed" if long else "short", "answers"); return {"say": "I say more from now on." if long else "Short from now on."}
