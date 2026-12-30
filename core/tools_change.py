"""Change things with a plain sentence: take a task away, give something another name, put a project on hold, what is late, the drafts, hours by voice, quiet until noon, say that again, stop. Each change can be undone."""
import datetime as dt, re, time
from . import context, missions, store, tools, when as clock
from . import connections as C, tools_everyday as E
from .tools import Refused, call, tool
from .tools_everyday import ME, PLAN, T, cap, n_

PROJ = "Projects and coding"


# ------------------------------------------------------------------ tasks and projects
def tasks(): return [t for t in store.find("task", scope="real", limit=5000) if (t.get("status") or "open") not in context.OVER]
@tool("task_drop", "Take a task off your list; undo brings it back", PLAN, "write", {"what": T}, need=["what"], hear=[r"^(?:delete|remove|drop|scratch) (?:the |my |that )?task(?:s)? (?:about |called |named |for )?(?P<what>.+)$", r"^(?:delete|remove|take|cross|scratch) (?P<what>.+?) (?:off|from) my (?:to-?do|task)s?(?: list)?$"])
def task_drop(ctx, what): t = context.one("task", re.sub(r"^(?:to|the) ", "", what), "what"); store.drop(t["id"]); return {"say": f"Off your list: {t['title']}. Say undo to bring it back.", "task": t}
@tool("rename", "Give a project, task, list or plan another name", ME, "write", {"what": T, "to": T, "kind": T}, need=["what", "to"], hear=[r"^(?:rename|call) (?:the |my )?(?P<kind>project|task|list|goal|routine|draft) (?P<what>.+?) (?:to|into|as) (?P<to>.+)$", r"^rename (?:the |my )?(?P<what>.+?) (?P<kind>project|task|list|goal|routine|draft) (?:to|into|as) (?P<to>.+)$"])
def rename(ctx, what, to, kind=""):
    r = context.one(kind.lower() or ("project", "task", "list", "goal"), what, "what"); new = to.strip(" \"'."); new = new if r["kind"] == "list" else cap(new); was = missions.name(r)
    store.put(r["kind"], {"title": new, **({"aliases": [*dict.fromkeys([*(r.get("aliases") or []), was])]} if r["kind"] == "project" else {})}, id=r["id"], by="owner"); return {"say": f"{was} is called {new} now." + (" I still understand the old name." if r["kind"] == "project" else ""), "record": store.get(r["id"])}
STATE = {"on hold": "paused", "hold": "paused", "paused": "paused", "pause": "paused", "waiting": "paused", "active": "active", "open": "active", "running": "active", "resume": "active", "unpause": "active", "reopen": "active", "reactivate": "active", "stopped": "cancelled", "cancelled": "cancelled", "archived": "archived", "archive": "archived"}
@tool("project_state", "Put a project on hold, on again, or away", PROJ, "write", {"project": T, "to": T}, need=["project", "to"], hear=[rf"^(?:put|set|change|mark|move) (?:the |my )?(?P<project>.+?)(?: project)? (?:to|on|as|into) (?P<to>hold|on hold|paused|active|waiting|archived)$", r"^(?P<to>pause|unpause|reopen|reactivate) (?:the |my )?project (?P<project>.+)$", r"^(?P<to>pause|unpause|reopen|reactivate) (?:the |my )?(?P<project>.+?) project$", r"^(?:the |my )?(?P<project>.+?) project is (?P<to>on hold|paused|active(?: again)?|stopped|cancelled|waiting)$"])
def project_state(ctx, project, to):
    s = STATE.get(re.sub(r" again$", "", to.lower().strip())); p = context.one("project", project, "project", closed=True); was = p.get("status") or "active"
    if not s: raise Refused("On hold, active, or archived?", "which", slot="to", choices=[{"id": x, "title": x} for x in ("on hold", "active", "archived")], args={"project": p["id"]})
    if was == s: return {"say": f"{p['title']} is {'on hold' if s == 'paused' else s} already.", "project": p}
    store.put("project", {"status": s, "since": dt.datetime.now().isoformat(timespec="minutes")}, id=p["id"], by="owner"); L = [t for t in tasks() if p["client"] and t["client"] == p["client"] or t.get("project") == p["id"]]
    return {"say": f"{p['title']} is {'on hold' if s == 'paused' else s} now." + (f" Its {n_(len(L), 'open task')} stay{'s' if len(L) == 1 else ''} as {'it is' if len(L) == 1 else 'they are'}." if L and s != "active" else f" Next: {L[0]['title']}." if L else ""), "project": store.get(p["id"])}


# ------------------------------------------------------------------ what is late, what is due; the drafts
@tool("due_show", "What is late, or due in a day or a week", PLAN, "read", {"when": T}, hear=[r"^(?:what(?:'s| is)|show(?: me)?|anything|is anything|do i have anything|what do i have) (?P<when>overdue|late|due (?:today|tomorrow|this week|next week|this month))$", r"^(?:what|which) (?:tasks |things )?(?:are|is) (?P<when>overdue|late|due (?:today|tomorrow|this week|next week|this month))$"])
def due_show(ctx, when=""):
    now = time.time(); late = when.lower() in ("overdue", "late", ""); w = None if late else clock.at(when.lower().removeprefix("due ")); lo, hi = (0, now) if late else (w.start.timestamp(), (w.end or w.start + dt.timedelta(1)).timestamp())
    at = lambda r: C.epoch(r["due"]) + (86399 if len(str(r["due"])) < 11 else 0); L = sorted((r for r in [*tasks(), *store.find("bill", scope="real", limit=500)] if r.get("due") and r.get("status") not in ("paid", "done") and lo <= at(r) < hi), key=at); word = "late" if late else when.lower() if when.lower().startswith("due") else f"due {when}"
    return {"say": f"{n_(len(L), 'thing')} {'is' if len(L) == 1 else 'are'} {word}: " + "; ".join(f"{r['title']} ({clock.say(at(r), False)})" for r in L[:6]) + "." if L else "Nothing is late." if late else f"Nothing is {word}.", "items": L}
@tool("drafts_show", "Every draft that waits for you: mails, messages, appointments, papers", ME, "read", {}, hear=[r"^(?:show|list|open|read)(?: me)? (?:all )?my (?:open |unsent )?drafts$", r"^(?:what|which) drafts (?:do i have|are (?:there|open|waiting))$", r"^do i have (?:any )?(?:open |unsent )?drafts$"])
def drafts_show(ctx):
    L = sorted((d for d in store.find("draft", scope="real", limit=1000) if d.get("status") not in ("sent", "stopped", "posted", "used", "done")), key=lambda d: -d["at"]); return {"say": f"{n_(len(L), 'draft')}: " + "; ".join(str(d.get("title") or "a draft") for d in L[:6]) + (" and more" if len(L) > 6 else "") + ". Say open, and the name." if L else "No draft waits for you.", "items": L[:40]}


# ------------------------------------------------------------------ hours by voice
@tool("track_on", "Start counting the time you work on something", PROJ, "write", {"what": T}, hear=[r"^(?:start )?(?:tracking|track|clock(?:ing)?|log(?:ging)?) (?:my )?(?:time|hours)(?: (?:on|for) (?:the |my )?(?P<what>.+))?$", r"^(?:clock in|i(?:'m| am) (?:starting|working))(?: (?:on|with|for) (?:the |my )?(?P<what>.+))?$"])
def track_on(ctx, what=""):
    was = store.meta("tracking"); done = call("track_off", {}, ctx["agent"])["say"] + " " if was else ""; L = context.named(what, ("project",)) if what else [p] if (p := context.project()) else []; name = L[0]["title"] if len(L) == 1 else cap(what) or "work"
    store.meta("tracking", {"at": time.time(), "what": name, "project": L[0]["id"] if len(L) == 1 else ""}); return {"say": f"{done}Counting your time on {name}. Say stop tracking when you are done."}
@tool("track_off", "Stop counting and write the hours down", PROJ, "write", {}, hear=[r"^(?:stop|end|finish) (?:tracking|track|the clock|clocking|counting)(?: (?:my )?(?:time|hours))?$", r"^clock out$"])
def track_off(ctx):
    t = store.meta("tracking")
    if not t: raise Refused("No time is being counted. Say: track my time on, and the project.", "bad_input")
    s = time.time() - t["at"]; store.meta("tracking", None)
    if s < 60: return {"say": "That was under a minute, so I wrote nothing down."}
    h = max(.02, round(s / 3600, 2)); p = store.get(t["project"]) if t["project"] else None; r = store.put("hours", {"title": f"{clock.length(s / 60)} on {t['what']}", "hours": h, "services": ["work"], "project": t["what"], "day": dt.date.today().isoformat()}, client=(p or {}).get("client", ""), by="owner", source="said"); return {"say": f"{clock.length(s / 60)} on {t['what']}, written down.", "id": r["id"], "hours": h}
@tool("hours_sum", "How many hours you worked, by project", PROJ, "read", {"when": T, "what": T}, hear=[r"^how (?:many hours|much time|long) (?:did i|have i|did we|have we) (?:work|worked|spent|spend|put in)(?: (?:on|for|in) (?:the |my )?(?P<what>(?!this|last|today|yesterday).+?))?(?: (?P<when>today|yesterday|this week|last week|this month|last month))?$", r"^(?:show )?(?:me )?my hours(?: (?:for )?(?P<when>today|yesterday|this week|last week|this month|last month))?$"])
def hours_sum(ctx, when="", what=""):
    w = clock.at(when or "this week"); a, b = w.start.date().isoformat(), (w.end or w.start + dt.timedelta(1)).date().isoformat(); W = context.words(what); L = [h for h in store.find("hours", scope="real", limit=5000) if (what and not when or a <= h["day"] < b) and all(x in f"{h['project']} {' '.join(h['services'])}".lower() for x in W)]; by = {}; [by.__setitem__(h["project"] or "other", by.get(h["project"] or "other", 0) + h["hours"]) for h in L]
    on = store.meta("tracking"); add = f" The clock runs on {on['what']}: {clock.length((time.time() - on['at']) / 60)} so far." if on else ""
    return {"say": (f"{sum(by.values()):.2f}".rstrip("0").rstrip(".") + " hours" + (f" on {what}" if what else "") + ("" if what and not when else f" {when or 'this week'}") + ": " + ", ".join(f"{k} {v:.2f}".rstrip("0").rstrip(".") for k, v in sorted(by.items(), key=lambda x: -x[1])[:5]) + "." if L else f"No hours are written down{' for ' + what if what else ''} {when or 'this week'}. Say: track my time on the garden site.") + add, "hours": round(sum(by.values()), 2), "by": by, "items": L[:30]}


# ------------------------------------------------------------------ quiet until a time, say that again, stop
def hushed(now=None): u = store.meta("quiet_until"); return bool(u and (now or time.time()) < u)
missions.HUSH[:] = [f for f in missions.HUSH if f.__name__ != "hushed"] + [hushed]
@tool("quiet_until", "Keep small news quiet until a time; reminders you set and real alarms still come", PLAN, "write", {"until": T, "length": T, "on": T}, hear=[r"^(?:turn off|mute|silence|pause|stop|no)(?: my| the| all)* (?:notifications|alerts|news|messages)(?: (?:until|till) (?P<until>.+)| for (?P<length>.+))?$", r"^(?:do not|don't) (?:disturb|bother|interrupt)(?: me)?(?: (?:until|till) (?P<until>.+)| for (?P<length>.+))$", r"^(?:turn|switch) (?P<on>on|back on)(?: my| the| all)* (?:notifications|alerts|news|messages)$", r"^(?:turn|switch)(?: my| the| all)* (?:notifications|alerts|news|messages) (?P<on>on|back on)(?: again)?$"])
def quiet_until(ctx, until="", length="", on=""):
    if on: was = hushed(); store.meta("quiet_until", None); return {"say": "I speak up again." if was else "They are on."}
    w = clock.at(until) if until else None; m = clock.minutes(length) if length else None
    if until and not w or length and not m: raise Refused("Until when?", "which", slot="until", want="time")
    t = w.start.timestamp() if w else time.time() + (m or 60) * 60; store.meta("quiet_until", t); return {"say": f"Quiet until {clock.say(t).split(', ')[-1] if t - time.time() < 86400 else clock.say(t)}. What you miss is kept for then; a reminder you set yourself still rings."}
@tool("say_again", "Say the last answer again, or your last question", ME, "read", {"what": T}, hear=[r"^(?:(?:say|repeat|tell me) (?:that|it)(?: again| once more)?|repeat(?: please)?|(?:sorry )?what did you (?:just )?say|(?:say|come) again|once more please|pardon(?: me)?)$", r"^what (?:was|did) (?:my|i) (?:last |just )?(?P<what>question|ask|say)(?: last| just now)?$"])
def say_again(ctx, what=""):
    c = next((c for c in sorted(store.find("chat", limit=30), key=lambda c: -c["at"]) if c.get("did") != "say_again" and (c.get("say") or what)), None)
    if not c: raise Refused("We have not talked yet.", "bad_input")
    return {"say": f"You said: \"{c['text']}\"" if what else c["say"], "again": c["id"]}
@tool("stop_now", "Stop what is running for you right now", ME, "write", {}, hear=[r"^(?:stop|cancel|abort|halt)(?: (?:it|that|this|please|now))*$"])
def stop_now(ctx):
    L = [m for m in store.find("mission", limit=50) if m["status"] in missions.OPEN and m.get("source") != "schedule" and time.time() - m["made"] < 3600]
    if not L: return {"say": "Nothing is running. To hold every job, say stop everything."}
    m = missions.do(max(L, key=lambda m: m["made"])["id"], "cancel"); return {"say": f"Stopped: {m['title']}. Say go on with it, and it continues where it was.", "mission": m}


# ------------------------------------------------------------------ an appointment that is off; what he knows about somebody
@tool("event_off", "Call off an appointment: which one, and a message to the people in it, ready for you", PLAN, "write", {"event": T}, need=["event"], hear=[r"^(?:cancel|call off|drop) (?:my |the )?(?P<event>(?:.+? )?(?:meeting|appointment|call)(?: (?:with|at|on) .+?)?)$"])
def event_off(ctx, event):
    e = context.one("event", event, "event"); W = e.get("with") or []; at = clock.say(C.epoch(e["start"])); d = None
    if W and (c := next(iter(store.find("contact", W[0], scope="real", limit=1)), None)): d = call("message_write", {"who": c["id"], "way": "email", "text": f"I have to cancel {e['title']} on {at}. Can we find another time?"}, ctx["agent"])
    return {"say": f"{e['title']}, {at}{', with ' + ', '.join(W) if W else ''}. I do not touch other people's invitations: delete it in your calendar." + (f" A message to {W[0]} is ready for you." if d and d.get("ok") else ""), "event": e, "draft": (d or {}).get("draft"), "items": [e, *([x] if d and d.get("draft") and (x := store.get(d["draft"])) else [])]}
@tool("about", "What is known here about a person, a client or anything else", ME, "read", {"what": T, "world": {"type": "boolean"}}, need=["what"])
def about(ctx, what, world=False):
    what = re.sub(r"^(?:the|my|our) | (?:project|client)$", "", what.strip(), flags=re.I)
    what = what.replace(" and ", " & ") if context.named(what.replace(" and ", " & "), ("project", "contact", "company")) else what
    P = context.named(what, ("contact",)); J = context.named(what, ("project",))
    if len({p["id"] for p in P}) == 1 and what.lower().split()[0] in P[0]["name"].lower(): return call("person", {"who": P[0]["id"]}, ctx["agent"])
    if len(J) == 1: return call("project_status", {"project": J[0]["id"]}, ctx["agent"])
    r = call("recall", {"q": what}, ctx["agent"]); x = call("ask_anything", {"question": f"Tell me about {what}"}, ctx["agent"]) if world and not r.get("items") else {}
    return x if x.get("ok") and x.get("route") not in ("none", "page", None) else r


SPAN = r"(?:(?:\d+|an?|one|two|three|four|half an?)(?: and a half)? ?(?:h|hours?|m|min(?:ute)?s?))"
E.SAY[:0] = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (r"what(?:'s| is|s) (?:the |my )?plan(?: for)?(?: today)?|what does today look like|run me through (?:my|the) day", "today", {}),
    (r"what should i (?:focus|work|concentrate) on(?: (?:today|now|next|first|this week))?|what(?:'s| is) (?:the )?most important(?: (?:today|now|this week))?", "first_what", {}),
    (rf"block (?:off )?(?P<length>{SPAN})(?: off)?(?: (?P<day>today|tomorrow|this week|next week|(?:on )?\w+day))? (?:for|to work on|to) (?P<title>.+)", "time_block", {}),
    (r"who (?:am i|do i|are we) (?:meeting|see|seeing|meet|talking to)(?: next)?|where do i (?:have to |need to )?be(?: next)?", "next_up", {}),
    (r"what do (?:i|we) (?:know|have) (?:about|on) (?P<what>.+)|tell me (?:everything )?about (?:the |my )?(?P<what2>(?:client |project )?[A-Z].+)|brief me on (?P<what3>.+)", "about", {}),
    (r"tell me about (?P<what>.+)", "about", {"world": True}),
    (rf"(?:set|start|make)(?: me)? (?:a |the )?timer for (?:the |my )?(?P<title>.+)", "timer_set", {}),
    (r"(?:how sure are you|are you sure|why did you (?:do|say) (?:that|it|this))(?: about (?:that|it))?", "answer_why", {}),
    (r"(?:how much|what) (?:disk )?(?:space|storage|room)(?: do i have)?(?: is)?(?: left| free)(?: on (?:my|the|this) (?:mac|disk|computer))?|(?:is|how is|how's|check) my (?:mac|computer|macbook)(?: ok(?:ay)?| doing| healthy| fine| health)*", "mac_health", {}),
    (r"(?:what|which) version (?:are you|is this)|are you (?:up to date|ok(?:ay)?|working|online|connected)|(?:check|test) yourself", "self_state", {}),
    (r"(?:make|write|create|draft|prepare)(?: me)? (?:an? )?(?:invoice|bill) (?:for|to) (?P<who>.+?)(?: (?:for|of|over) (?P<amount>\$?[\d.,]+k?(?: ?(?:dollars|usd|euros?|eur))?))?(?: for (?P<what>.+))?", "invoice_make", {}),
    (r"how much time (?:is|do i have) left(?: on (?:the|my) timer)?|when does (?:the|my) timer (?:go off|ring|end)", "timer_left", {}),
    (r"what are (?:my|our) goals(?: for .+)?|(?:show|list)(?: me)? (?:my |our )?goals", "goals_show", {}),
    (r"search (?:the web|online|the internet|google) (?:for |about )?(?P<q>.+)|google (?P<q2>.+)", "web_ask", {}),
    (r"(?:back ?up my (?:files|mac|computer)|is my (?:mac|computer) backed up)", "backup_fresh", {}),
    (r"what(?:'s| is|s| are) my (?P<q>[\w ]{3,60})", "recall", {}),
)]
@tool("goals_show", "Your goals and how far each is", PLAN, "read", {})
def goals_show(ctx):
    L = [g for g in store.find("goal", scope="real", limit=100) if (g.get("status") or "open") not in context.OVER]
    return {"say": f"{n_(len(L), 'goal')}: " + "; ".join(g["title"] + (f" ({g['done']} of {g['number']})" if g.get("number") else "") for g in L[:6]) + "." if L else "No goal is written down yet. Say: my goal is, and what you want.", "items": L}
@tool("mac_health", "How this computer is: space, battery, backup and what works hardest", "Mac and Olympus", "read", {})
def mac_health(ctx):
    import os, shutil
    from .mac import hands
    if os.environ.get("OLYMPUS_PHONE"): raise Refused("I am inside the phone's page now, so I cannot see your Mac from here.", "not_ready")
    d = shutil.disk_usage("/"); g = lambda b: f"{b / 1e9:,.0f} GB"; X, H = [f"{g(d.free)} of {g(d.total)} is free" + (": that is little, say clean up my Mac" if d.free < d.total * .1 else "")], hands.H
    for f in (lambda: (b := H.battery()) and f"battery {b['percent']}%" + (", charging" if b["charging"] else f", {clock.length(b['left'])} left" if b.get("left") else ""), lambda: "last backup " + clock.say(b["at"], False) if (b := H.backup()) and b.get("at") else "no backup found: plug in the backup disk", lambda: f"hardest at work: {p['name'].split('/')[-1]}, {p['cpu']:.0f}% of one core" if (p := max(H.programs(), key=lambda p: p["cpu"], default=None)) and p["cpu"] > 60 else ""):
        try: X += [x] if H.on and (x := f()) else []
        except Exception: pass                             # a part the Mac does not show is left out
    return {"say": cap("; ".join(X)) + ".", "free": d.free, "total": d.total}
@tool("self_state", "Is JARVIS all right: how many tools, is Claude there, what waits, since when", ME, "read", {})
def self_state(ctx):
    from . import brain
    c = brain.claude_ready(); L = tools.listing(""); ok = sum(t["state"] == "ready" for t in L); R = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN]; f = max((p.stat().st_mtime for p in store.pathlib.Path(__file__).parent.glob("*.py")), default=0)
    return {"say": (f"My version is from {clock.say(f)}. " if f else "") + f"{ok} of my {len(L)} tools are ready here" + ("; Claude answers" if c is True else "; Claude is not connected on this computer, so I do what I know myself") + (f"; {n_(len(R), 'job')} running" if R else "; nothing is running") + "." + (f" Not working: {', '.join(tools.BROKEN)}." if tools.BROKEN else ""), "ready": ok, "tools": len(L), "claude": c is True}
@tool("invoice_make", "Write an invoice as a draft: number, day, due day, amount. You send it", "Markets and money", "write", {"who": T, "amount": T, "what": T}, need=["who"])
def invoice_make(ctx, who, amount="", what=""):
    from . import tools_money as MO
    P = context.named(who, ("contact",)); c = context.one("contact", who, "who") if P else None; name = (c or {}).get("company") or (c or {}).get("name") or cap(who)
    if not amount: raise Refused(f"How much is the invoice for {name}?", "which", slot="amount", want="text", args={"who": who, "what": what})
    n, cur = MO.cents(amount); d = dt.date.today(); due = d + dt.timedelta(14); no = f"{d:%Y}-{1 + sum(1 for x in store.find('draft', type='invoice', limit=2000) if str(x.get('number', '')).startswith(f'{d:%Y}-')):03d}"; day = lambda x: f"{x:%B} {x.day}, {x.year}"
    body = f"Invoice {no}\n{day(d)}\n\nFor: {name}" + (f"\n{c['name']}" if c and c.get("company") else "") + f"\n\n{cap(what) or 'Website work'}: {MO.usd(n, cur)}\n\nTotal: {MO.usd(n, cur)}\nPlease pay by {day(due)}.\n\n[your name, address and how to pay]\n"
    r = store.put("draft", {"type": "invoice", "title": f"Invoice {no} for {name}", "number": no, "cents": n, "currency": cur, "to": (c or {}).get("email", ""), "due": due.isoformat(), "body": body, "status": "draft", "sent": False}, client=(c or {}).get("client", ""), by=ctx["agent"])
    return {"say": f"Invoice {no} for {name} is a draft: {MO.usd(n, cur)}, due {day(due)}. Put your name and how to pay in the brackets, and send it yourself. Then say: I sent {name} an invoice for {MO.usd(n, cur)}.", "draft": r["id"], "body": body, "items": [r]}
@tool("web_ask", "Look something up on the web", "Research", "read", {"q": T}, need=["q"])
def web_ask(ctx, q): return call("ask_anything", {"question": f"Search the web for {q}", "kind": "web"}, ctx["agent"])
