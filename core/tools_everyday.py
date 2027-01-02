"""The plain sentences of a day. Two halves:
1. small tools nobody else had: a person's card, lists, what happened on a day, what is next, sums, units, days until, the reminders that are set, what was spent on something.
2. SAY: how people really say things that other tools can do. It is only asked when no tool's own words fit (tools.LATE), so it takes nothing away from anybody."""
import ast, datetime as dt, math, random, re, time
from . import context, missions, store, tools, when as clock
from . import tools_accounts as A, connections as C, tools_money as MO
from .mac import hands
from .tools import Refused, tool
from .tools_core import when

PLAN, ME, T = "Planning", "Missions and memory", {"type": "string", "maxLength": 1500}
n_ = lambda n, w, p=None: f"{n} {w if n == 1 else p or w + 's'}"
cap = lambda s: s[:1].upper() + s[1:]


# ------------------------------------------------------------------ people
def card(c): return "; ".join(x for x in (c.get("company"), c.get("role"), c.get("phone"), c.get("email")) if x)
@tool("person", "Everything on one card: who somebody is, how to reach them, what is open with them", ME, "read", {"who": T}, need=["who"], hear=[r"^who(?:'s| is) (?P<who>(?!the |a |an |my |your |this|that|in |on |at |there|first|next|here|winning|waiting)[A-Z][\w'-]+(?: [A-Z][\w'-]+){0,2})$", r"^(?:show|open)(?: me)? (?P<who>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?)(?:'s)? (?:card|contact|details)$", r"^what(?:'s| is) (?P<who>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?)'s (?:number|phone(?: number)?|e-?mail(?: address)?|address)$"])
def person(ctx, who):
    c = context.one("contact", who, "who"); near = lambda k, **q: [r for r in store.find(k, scope="real", limit=2000, **q) if c["client"] and r["client"] == c["client"] or c["name"].lower() in store._words(r).lower()]
    T_ = [t for t in near("task") if (t.get("status") or "open") != "done"]; L = sorted(near("call") + near("thread"), key=lambda r: r["at"], reverse=True); E = [e for e in near("event") if e.get("start") and C.epoch(e["start"]) > time.time() and e.get("status") != "cancelled"]; E.sort(key=lambda e: C.epoch(e["start"]))
    return {"say": f"{c['name']}: {card(c) or 'nothing else is written down'}." + (f" Next: {E[0]['title']}, {clock.say(C.epoch(E[0]['start']))}." if E else "") + (f" Open: {'; '.join(t['title'] for t in T_[:3])}." if T_ else "") + (f" Last contact: {L[0].get('title') or 'a mail'}, {clock.say(L[0]['at'], False)}." if L else ""), "contact": c, "phone": c.get("phone") or "", **({"sources": [{"title": f"Call {c['name'].split()[0]}", "url": "tel:" + re.sub(r"[^\d+]", "", c["phone"])}]} if c.get("phone") else {}), "items": [c, *E[:1], *T_[:5], *L[:3]]}
@tool("person_add", "Add a person to your contacts, or a number to one who is there", ME, "write", {"who": T, "phone": T, "email": T, "company": T}, need=["who"], hear=[r"^(?:add|save|put) (?P<who>[A-Z][\w'-]+(?: [A-Z][\w'-]+){0,2})(?: from (?P<company>[^,]+?))? (?:to|in) (?:my )?contacts(?:[,:]? (?P<phone>\+?[\d][\d ().-]{5,}))?(?:,? ?(?P<email>\S+@\S+))?$", r"^(?:save|add|note) (?P<who>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?)'s (?:number|phone(?: number)?)(?: is|:|,)? (?P<phone>\+?[\d][\d ().-]{5,})$", r"^(?:save|add|note) (?P<who>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?)'s e-?mail(?: is|:|,)? (?P<email>\S+@\S+)$", r"^(?P<who>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?)'s (?:number|phone(?: number)?) is (?P<phone>\+?[\d][\d ().-]{5,})$"])
def person_add(ctx, who, phone="", email="", company=""):
    L = [c for c in store.find("contact", scope="real", limit=5000) if c["name"].lower() == who.lower() or " " not in who.strip() and c["name"].lower().split()[0] == who.lower()]
    if len(L) > 1: context.which("contact", L, "who")
    d = {k: v.strip(" .,") for k, v in (("phone", phone), ("email", email), ("company", company)) if v}; old = L[0] if L else None; was = {k: old.get(k) for k in d if old and old.get(k) and old[k] != d[k]}
    c = store.put("contact", {**({} if old else {"name": who.strip()}), **d}, id=old and old["id"], key=None if old else who.strip().lower(), by="owner"); return {"say": f"{c['name']}: {card(c) or 'saved'}." + (f" Before: {', '.join(was.values())}." if was else ""), "contact": c}


# ------------------------------------------------------------------ lists: shopping, packing, ideas ... one record each
def the(list_):
    n = re.sub(r"^(?:my|the|our|a)\s+|\s+list$", "", (list_ or "shopping").strip().lower()) or "shopping"; find = lambda n: next(({**r, "items": lines(r)} for r in store.find("list", limit=300) if r["title"].lower() == n), None); r = find(n)
    if not r and re.fullmatch(r"(?:the )?(?:grocer(?:y|ies)|food|supermarket|grocery shopping|food shopping)", n): n = "shopping"; r = find(n)          # one list, two names: "add milk to my grocery list" went on it, "what is on my grocery list" said it was empty (GUARD, 2027-01-01)
    return n, r
def lines(r):
    """what stands on a list: his own lines, and what the meal plan put there (core/tools_life.py keeps that as rows)"""
    from .tools_life import show_
    L = list(r.get("items") or []); return L + [{"text": x.get("what") or f"{show_(x['qty'], x['unit'])}{x['food']}", "done": bool(x.get("done"))} for x in r.get("rows") or [] if not any(str(x.get("what") or x.get("food")).lower() in i["text"].lower() for i in L)]
NOT = r"(?!to-?do|task|do\b|do-?not|price|lead|call|mail|client|contact|stop)"
@tool("list_put", "Put things on one of your lists: shopping, packing, books, any name", ME, "write", {"items": T, "list": T}, need=["items"], hear=[rf"^(?:put|add|write) (?P<items>(?!a task).+?) (?:on|to|onto) (?:my |the |our )(?P<list>{NOT}[\w ]+?) list$", rf"^(?:start|make|create) (?:a |my )?(?:new )?(?P<list>{NOT}[\w ]+?) list(?: with|:) ?(?P<items>.+)$", r"^(?:we|i) need (?:more |to buy )?(?P<items>(?:milk|bread|eggs|butter|cheese|coffee|water|paper|soap|fruit|rice|pasta|chicken|sugar|salt|oil|batteries|toilet paper)\b.*)$"])
def list_put(ctx, items, list=""):
    if m := re.match(r"(.+?) list,? (?:and then|and|then) (.+?) (?:on|to|onto|in) (?:my |the |our )?(.+)$", list or "", re.I):          # "tape on the hardware list and soap on the grocery list": two lists, both
        a, b = list_put(ctx, items, m[1]), list_put(ctx, m[2], m[3]); return {"say": f"{a['say']} {b['say']}", "list": a["list"], "items": [*a["items"], *b["items"]]}
    n, r = the(list); have = r["items"] if r else []; new = [x.strip(" .") for x in re.split(r",\s*(?:and )?| and |;", items) if x.strip(" .")]; add = [x for x in new if x.lower() not in {i["text"].lower() for i in have if not i["done"]}]
    r = store.put("list", {**({} if r else {"title": n}), "items": [*[i for i in have if i["text"].lower() not in {a.lower() for a in add}], *[{"text": x, "done": False} for x in add]]}, id=r and r["id"], key=None if r else n, by="owner"); L = [i["text"] for i in r["items"] if not i["done"]]
    return {"say": (f"On your {n} list: {', '.join(add)}." if add else f"That was on your {n} list already.") + f" {n_(len(L), 'thing')} on it.", "list": r, "items": [r]}
@tool("list_read", "What is on one of your lists", ME, "read", {"list": T}, hear=[rf"^(?:what(?:'s| is)|show(?: me)?|read(?: me)?|open)(?: on)? (?:my |the |our )(?P<list>{NOT}[\w ]+?) list$", r"^(?:what|which) lists do i have$"])
def list_read(ctx, list=""):
    if not list: L = store.find("list", limit=100); return {"say": f"{n_(len(L), 'list')}: " + ", ".join(f"{r['title'].lower()} ({sum(not i['done'] for i in lines(r))})" for r in L) + "." if L else "You have no list yet. Say: put milk on my shopping list.", "items": L}
    n, r = the(list); L = [i["text"] for i in (r or {"items": []})["items"] if not i["done"]]
    todo = [] if L or n != "shopping" else [t["title"] for s in ("doing", "open") for t in store.find("task", scope="real", status=s, limit=50)]          # "add call the bank to my list", then "what is on my list": the shopping list is empty, the to-do list is not (2027-01-02)
    return {"say": f"Your {n} list: {', '.join(L)}." if L else f"Your {n} list is empty." + (f" To do: {'; '.join(todo[:6])}{f' and {len(todo) - 6} more' if len(todo) > 6 else ''}." if todo else ""), "list": r, "items": [r] if r else []}
@tool("list_cross", "Take something off a list, or clear it", ME, "write", {"item": T, "list": T}, need=["item"], hear=[rf"^(?:cross|take|remove|check|tick|delete) (?:off )?(?P<item>.+?) (?:off|from) (?:my |the |our )(?P<list>{NOT}[\w ]+?) list$", rf"^(?P<item>clear|empty) (?:my |the |our )(?P<list>{NOT}[\w ]+?) list$", r"^i (?:got|bought) the (?P<item>[\w ,]+)$"])
def list_cross(ctx, item, list=""):
    flat = lambda x: re.sub(r"[\s-]+", " ", x.lower())          # heard, "gluten-free bread" has no dash
    n, r = the(list); every = item.lower() in ("clear", "empty"); W = [x.strip().lower() for x in re.split(r",\s*(?:and )?| and ", re.sub(r"^the ", "", item, flags=re.I))]; hit = [i for i in (r or {"items": []})["items"] if not i["done"] and (every or any(w and (flat(w) in flat(i["text"]) or flat(i["text"]) in flat(w)) for w in W))]
    if not hit: raise Refused(f"I see no {item} on your {n} list." if not every else f"Your {n} list is empty already.", "bad_input")
    r = store.put("list", {"items": [{**i, "done": i["done"] or i in hit} for i in r["items"]]}, id=r["id"], by="owner"); L = [i["text"] for i in r["items"] if not i["done"]]; return {"say": f"Off your {n} list: {', '.join(i['text'] for i in hit)}." + (f" Still on it: {', '.join(L)}." if L else " Nothing left on it."), "list": r}


# ------------------------------------------------------------------ what happened, what is next
@tool("day_recap", "What happened on a day: done, appointments, calls, money, what I did for you", ME, "read", {"day": T}, hear=[r"^(?:give me |show me |write )?(?:a |the )?(?:recap|summary|review|overview) (?:of|for) (?:my |the )?(?P<day>yesterday|today|day|last week|this week|week|(?:last |this )?(?:mon|tues|wednes|thurs|fri|satur|sun)day)$", r"^what (?:did i|have i|did we) (?:do|get done|finish|done|finished|accomplish)(?: on)? ?(?P<day>yesterday|today|last week|this week|(?:last |on )?(?:mon|tues|wednes|thurs|fri|satur|sun)day)?$", r"^how (?:did|was) (?:my )?(?P<day>yesterday|today|last week|this week)(?: go)?$"])
def day_recap(ctx, day=""):
    d = (day or "today").lower().replace("on ", ""); d = {"day": "today", "week": "this week"}.get(d, d); w = clock.at("last " + d if d.endswith("day") and " " not in d and d not in ("today", "yesterday") else d)
    if not w: raise Refused("Which day?", "which", slot="day", want="time")
    a = w.start.timestamp(); b = min(w.end.timestamp() if w.end else a + 86400, time.time()); end = lambda t: C.epoch(t["ended"]) if isinstance(t.get("ended"), str) and t["ended"] else t["ended"] if t.get("ended") else t["at"]
    D = [t for t in store.find("task", scope="real", status="done", limit=5000) if a <= end(t) < b]; M = [m for m in store.find("mission", limit=2000) if m["source"] != "schedule" and m["status"] in ("done", "partly") and a <= (m.get("ended") or m["at"]) < b]; E = [e for e in A.between(w.start, dt.datetime.fromtimestamp(b).astimezone()) if not e["day"]] if b > a else []
    K = [c for c in store.find("call", scope="real", limit=2000) if a <= (C.epoch(c["at"]) if isinstance(c["at"], str) else c["at"]) < b]; P = [p for p in store.find("payment", limit=5000) if a <= C.epoch(p["date"]) + 43200 < b and p.get("currency", "USD") == "USD"]; i, o = sum(p["cents"] for p in P if p["cents"] > 0), -sum(p["cents"] for p in P if p["cents"] < 0)
    X = [f"{n_(len(D), 'task')} done: {', '.join(t['title'] for t in D[:4])}" if D else "", f"{n_(len(E), 'appointment')}: {', '.join(e['title'] for e in E[:3])}" if E else "", f"{n_(len(K), 'call')}" if K else "", f"{MO.usd(i)} in, {MO.usd(o)} out" if P else "", f"I did {n_(len(M), 'job')} for you: {', '.join(m['title'] for m in M[:3])}" if M else ""]
    X = [cap(x) for x in X if x]; return {"say": f"{cap(d)}: " + ". ".join(X) + "." if X else f"Nothing is written down for {cap(d) if d.endswith('day') and d not in ('today', 'yesterday') else d}.", "items": [*D[:10], *K[:5], *M[:5]], "tasks": len(D), "missions": len(M)}
def coming_up(): return sorted((e for e in store.find("event", scope="real", limit=20000) if e.get("start") and len(str(e["start"])) > 10 and e.get("status") != "cancelled" and C.epoch(e["start"]) > time.time()), key=lambda e: C.epoch(e["start"]))
@tool("next_up", "Your next appointment and how long until then", PLAN, "read", {"what": T}, hear=[r"^(?:how (?:long|much time)(?: do i have)?|when)(?: is it)? (?:until|till|before|is|to) my next (?P<what>meeting|call|appointment|event)$", r"^what(?:'s| is) (?:my )?next (?:on|in) my (?:calendar|agenda|schedule)$", r"^(?:what|when) (?:is|'s) (?:my )?next (?P<what>appointment|event)$", r"^do i have (?:anything|something) (?:next|coming up|later)$"])
def next_up(ctx, what=""):
    L = coming_up(); L = [e for e in L if (what or "").lower() != "call" or re.search(r"\bcall\b", e["title"], re.I)] or L
    if not L: raise Refused("Nothing is coming up in your calendar.", "bad_input") if A.C.pulse("apple-calendar") or store.find("event", limit=1) else Refused("I do not see a calendar yet. Connect one on the Connect page.", "not_ready")
    e = L[0]; m = round((C.epoch(e["start"]) - time.time()) / 60); return {"say": f"{e['title']} {'in ' + clock.length(m) if m < 24 * 60 else ''}{', ' if m < 24 * 60 else ''}{clock.say(C.epoch(e['start']))}" + (f", with {', '.join(e['with'])}" if e.get("with") else "") + (f", at {e['place']}" if e.get("place") else "") + ".", "event": e, "minutes": m, "items": L[:3]}


@tool("appointment", "Prepare an appointment: what, with whom, when", PLAN, "write", {"title": T, "when": T, "who": T, "length": T, "on": T}, need=["title", "when"])
def appointment(ctx, title, when, who="", length="", on=""):
    if not who and (m := re.search(r"\s*\bwith (.+)$", title, re.I)): title, who = title[:m.start()], m[1]
    try: W = context.one("contact", who, "who") if who else None
    except Refused as e:
        if e.kind == "which": e.more["args"] = {"title": title, "when": when, "length": length}; raise
        W = None                                          # somebody he has not written down yet
    w = clock.hour(on, when); n = clock.minutes(length) or (30 if "call" in title.lower() else 60); name = cap(title) + (f" with {W['name'] if W else who}" if who else "")
    if not w or w.day: raise Refused("At what hour?" if w else "When?", "which", slot="when", want="time", args={"title": title, "who": who, "length": length, **({"on": f"{w.start:%Y-%m-%d}"} if w else {})})
    r = A.event_plan(ctx, name, A._iso(w.start.timestamp()), n)
    if W: store.put("draft", {"people": [{"name": W["name"], "email": W.get("email", "")}], "client": W["client"]}, id=r["draft"], by=ctx["agent"])
    return {**r, "say": r["say"].replace(". Open the file", f", {clock.length(n)}. Open the file", 1).replace(" to add it. No calendar has been read, so", " to add it; no calendar has been read, so", 1) + (" I invite nobody." if who else "")}


# ------------------------------------------------------------------ reminders that are set, a job he wants to hear about
at_ = lambda t: C.epoch(t["due"]) if t.get("due") else t["ends"]
def rings(): return sorted([*(t for t in store.find("task", ring=True, status="open", limit=1000) if t.get("due") and t.get("rang") != t["due"]), *store.find("timer", alarm=True, status="running", limit=50)], key=at_)
@tool("rings_show", "The reminders and alarms that are set", PLAN, "read", {}, hear=[r"^(?:what|which|show(?: me)?|list)(?: are)?(?: all)? (?:my |the )?(?:open |set )?(?:reminders|alarms)(?: do i have| are set)?$", r"^do i have (?:any )?(?:reminders|alarms)(?: set)?$"])
def rings_show(ctx): L = rings(); R = [s for s in store.find("schedule", on=True, limit=300) if str(s.get("title")).lower().startswith("remind me")]; return {"say": (f"{n_(len(L), 'reminder')}: " + "; ".join(f"{t['title']}, {clock.say(at_(t))}" for t in L[:6]) + "." if L else "No reminder is set." if not R else "") + (" " if L and R else "") + ("Again and again: " + "; ".join(re.sub(r"^remind me (?:to )?", "", s["title"], flags=re.I) for s in R[:6]) + "." if R else ""), "items": L + R}
@tool("ring_drop", "Take a reminder back", PLAN, "write", {"what": T}, hear=[r"^(?:cancel|delete|remove|forget|turn off|stop) (?:my |the |that |this )?(?:reminder|alarm)(?: (?:to|for|about|at) (?P<what>.+))?$", r"^(?:cancel|delete|remove|clear) (?P<what>all) (?:my |the )?(?:reminders|alarms)$"])
def ring_drop(ctx, what=""):
    L = rings(); w = what.lower().strip(); hit = L if w == "all" else [t for t in L if w and (w in t["title"].lower() or (x := when(w if re.search("[a-z]{3}", w) else "at " + w)) and abs(at_(t) - x.timestamp()) < 90)] if w else L
    if not hit: raise Refused(f"No reminder {'like that ' if w else ''}is set.", "bad_input")
    if len(hit) > 1 and w != "all": context.which("reminder", hit, "what")
    [store.drop(t["id"]) for t in hit]; return {"say": f"Taken back: {', '.join(t['title'] for t in hit)}.", "items": [t["id"] for t in hit]}
@tool("alarm", "An alarm at a time", PLAN, "write", {"at": T}, need=["at"], hear=[r"^(?:wake me(?: up)?|get me up|(?:set|make) (?:an |my |the )?alarm)(?: (?:for|at|to))? (?P<at>(?:tomorrow |today )?(?:at )?\d{1,2}(?::\d\d)?(?: ?[ap]\.?m\.?)?(?: tomorrow| in the morning)?)$"])
def alarm(ctx, at):
    x = when(at if re.search(r"^at |[ap]\.?m|tomorrow|today", at) else f"at {at}"); h = re.search(r"\d+", at); wake = re.match(r"\W*(?:please )?(?:wake|get|i (?:need|have|want) to (?:be|get|wake) up) ", context.talk().get("words") or "", re.I)
    if x and not re.search(r"p\.?m|today", at, re.I) and h and int(h[0]) < 12 and (":" not in at or wake or "tomorrow" in at.lower() and int(h[0]) > 3): x = x.replace(hour=int(h[0])); x += dt.timedelta(days=x <= dt.datetime.now())                                   # "wake me at 7" is a morning
    if not x: raise Refused("At what time?", "which", slot="at", want="time")
    r = store.put("timer", {"title": "Alarm", "alarm": True, "seconds": round(x.timestamp() - time.time()), "ends": x.timestamp(), "status": "running"}, by="owner", source="said"); return {"say": f"Set for {clock.say(x.timestamp())}, and it rings where Olympus is open. For getting up, set your phone's own clock too.", "timer": r}
@tool("tell_when", "Tell you when a job is done", ME, "write", {"what": T}, need=["what"], hear=[r"^(?:tell me|let me know|text me|ping me|notify me|say so|call me) (?:when|once|as soon as|if) (?P<what>.+?) (?:is|are|has|have) (?:done|finished|ready|over|complete[d]?)$"])
def tell_when(ctx, what):
    W = context.words(what); L = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN and (not W or what.lower() in ("it", "that", "this") or all(w[:5] in f"{m['title']} {m['goal']}".lower() for w in W))]
    if not L: raise Refused(f"Nothing like {what} is running now." + (f" Running: {', '.join(m['title'] for m in R[:3])}." if (R := [m for m in store.find('mission', limit=50) if m['status'] in missions.OPEN]) else ""), "bad_input")
    m = L[0]; store.put("mission", {"loud": True}, id=m["id"], by="owner", keep=False); return {"say": f"I tell you as soon as {m['title']} is done, or when it needs you.", "mission": m["id"]}


# ------------------------------------------------------------------ money in one word
@tool("spent_on", "What you spent on something, or in all, in a month", "Markets and money", "read", {"what": T, "month": T}, hear=[r"^how much (?:money )?(?:did|have) (?:i|we) (?:spend|spent|pay|paid)(?: (?:on|for) (?P<what>(?!this month|last month|this week|last week).+?))?(?: (?:in |during )?(?P<month>this week|last week|this month|last month|this year|(?:january|february|march|april|may|june|july|august|september|october|november|december)(?: \d{4})?))?$"])
def spent_on(ctx, what="", month=""):
    if "week" in month.lower(): lo = dt.date.today() - dt.timedelta(dt.date.today().weekday() + 7 * ("last" in month.lower())); hi = lo + dt.timedelta(6); w = context.words(what); L = [p for m in dict.fromkeys((f"{lo:%Y-%m}", f"{hi:%Y-%m}")) for p in MO.done(MO.pays(m)) if p["cents"] < 0 and p["currency"] == "USD" and p["is"] != "move" and lo.isoformat() <= p["date"] <= hi.isoformat() and all(x in p["text"].lower() for x in w)]; return {"say": f"{MO.usd(-sum(p['cents'] for p in L))}{' on ' + what if what else ''}, {month.lower()}" + (f": {'; '.join(p['text'] + ' ' + MO.usd(-p['cents']) for p in sorted(L, key=lambda p: p['cents'])[:4])}." if L else ". Nothing is written down for it. Say, for example: I spent 12 dollars on lunch."), "cents": -sum(p["cents"] for p in L), "items": L[:20]}
    W = [w.rstrip("s") for w in re.findall(r"[a-z0-9]+", what.lower()) if w not in ("the", "my", "all")]; year = "year" in month.lower(); m = f"{dt.date.today():%Y}" if year else MO.month_of(month); P = [p for p in MO.done(MO.pays(m) if not year else [p for x in range(1, 13) for p in MO.pays(f"{m}-{x:02d}")]) if p["cents"] < 0 and p["currency"] == "USD" and p["is"] != "move"]; L = [p for p in P if not W or all(w in f"{p['text']} {MO.side(p)[2]}".lower() for w in W)]
    if not P: raise Refused(f"No payment is on file for {month or 'this month'}. Put a file from your bank in Olympus, or say: I paid $15 for Figma.", "not_ready")
    L.sort(key=lambda p: p["cents"]); return {"say": f"{MO.usd(-sum(p['cents'] for p in L))}{' on ' + what if what else ''}, {month or 'this month'}" + (f": {'; '.join(p['text'] + ' ' + MO.usd(-p['cents']) for p in L[:4])}." if L else ". Nothing on file fits that."), "cents": -sum(p["cents"] for p in L), "items": L[:20]}
@tool("made_in", "What came in during a month", "Markets and money", "read", {"month": T}, hear=[r"^how much (?:money )?(?:did|have) (?:i|we) (?:make|made|earn(?:ed)?|bring in|take in)(?: (?:in |during )?(?P<month>this month|last month|(?:january|february|march|april|may|june|july|august|september|october|november|december)(?: \d{4})?))?$"])
def made_in(ctx, month=""):
    m = MO.month_of(month); P = [p for p in MO.done(MO.pays(m)) if p["cents"] > 0 and p["currency"] == "USD" and p["is"] != "move"]
    if not MO.pays(m): raise Refused(f"No payment is on file for {MO.mname(m)}. Say: Cedar paid me $500.", "not_ready")
    return {"say": f"{MO.usd(sum(p['cents'] for p in P))} came in during {MO.mname(m)}" + (": " + "; ".join(f"{p['text']} {MO.usd(p['cents'])}" for p in sorted(P, key=lambda p: -p["cents"])[:4]) if P else "") + ". Trading accounts are not counted here.", "cents": sum(p["cents"] for p in P), "items": P}


# ------------------------------------------------------------------ sums, units, days: exact, here, without any AI
OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: a ** b if abs(a) < 1e6 and abs(b) < 64 else math.nan, ast.Mod: lambda a, b: a % b}
def work(n):
    if isinstance(n, ast.Expression): return work(n.body)
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)): return -work(n.operand) if isinstance(n.op, ast.USub) else work(n.operand)
    if isinstance(n, ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](work(n.left), work(n.right))
    raise ValueError
def num(x): x = round(x, 6); return f"{x:,.0f}" if abs(x - round(x)) < 1e-9 else f"{x:,.4f}".rstrip("0").rstrip(".") if abs(x) < 100 else f"{x:,.2f}"
def formula(q):
    """the words of a sum -> its formula, or None when it is not one"""
    t = " " + q.lower().replace("×", "*").replace("÷", "/").replace("−", "-").replace(",", "") + " "; t = re.sub(r"[$€£]", "", t); t = re.sub(r"(\d+(?:\.\d+)?) ?(?:%|percent)(?: off| discount on) (\d+(?:\.\d+)?)", r"(\2*(1-\1/100))", t)
    t = re.sub(r"(\d+(?:\.\d+)?) ?(?:plus|and|\+|minus|less|-) ?(\d+(?:\.\d+)?) ?(?:%|percent)", lambda m: f"({m[1]}*(1{'-' if re.search('minus|less|-', m[0]) else '+'}{m[2]}/100))", t)
    for a, b in ((r"(\d+(?:\.\d+)?) ?(?:%|percent) (?:of|tip on|from|on) (\d+(?:\.\d+)?)", r"(\1/100*\2)"), (r"square root of (\d+(?:\.\d+)?)", r"(\1**0.5)"), (r"(\d+(?:\.\d+)?) squared", r"(\1**2)"), (r"\bhalf of (\d+(?:\.\d+)?)", r"(\1/2)"), (r"(\d+(?:\.\d+)?) ?k\b", r"(\1*1000)"), (r"\b(?:plus|and add)\b", "+"), (r"\bminus|less\b", "-"), (r"\b(?:times|multiplied by|x)\b", "*"), (r"\bsplit (\d+(?:\.\d+)?) (?:by|between|into|with)\b", r"\1 /"), (r"\b(?:divided by|over)\b", "/"), (r"\bto the power of\b|\^", "**"), (r"\b(?:dollars?|bucks|people|ways)\b", " ")): t = re.sub(a, b, t)
    t = re.sub(r"^the ", "", t.strip(" ?.=")); return t if re.fullmatch(r"[\d\s.+*/()-]+", t) and re.search(r"\d\s*[)]?\s*[-+*/]", t) else None
@tool("sum", "Work out a sum", ME, "read", {"q": T}, need=["q"])
def sum_(ctx, q):
    f = formula(q)
    try: x = work(ast.parse((f or "x").strip(), mode="eval"))
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError) as e: raise Refused("Nothing can be divided by zero." if isinstance(e, ZeroDivisionError) else "I cannot read that sum.", "bad_input") from None
    if isinstance(x, complex) or x != x or abs(x) > 1e15: raise Refused("That number is too big for me to say.", "bad_input")
    usd = re.search(r"[$]|\b(?:tip|split|dollars?|bucks|bill)\b", q, re.I); tip = re.search(r"tip on \$?(\d[\d.,]*)", q, re.I); return {"say": (f"${x:,.2f}".removesuffix(".00") if usd else num(x)) + (f", so ${x + float(tip[1].replace(',', '').rstrip('.')):,.2f} in all" if tip else "") + ".", "value": x, "formula": " ".join(f.split())}
U = {k: v for names, v in (("mm millimeter millimeters millimetre millimetres", ("m", .001)), ("cm centimeter centimeters centimetre centimetres", ("m", .01)), ("m meter meters metre metres", ("m", 1)), ("km kilometer kilometers kilometre kilometres", ("m", 1000)), ("in inch inches", ("m", .0254)), ("ft foot feet", ("m", .3048)), ("yd yard yards", ("m", .9144)), ("mi mile miles", ("m", 1609.344)), ("g gram grams", ("g", 1)), ("kg kilo kilos kilogram kilograms", ("g", 1000)), ("oz ounce ounces", ("g", 28.349523125)), ("lb lbs pound pounds", ("g", 453.59237)), ("ml milliliter milliliters", ("l", .001)), ("l liter liters litre litres", ("l", 1)), ("tsp teaspoon teaspoons", ("l", .00492892159375)), ("tbsp tablespoon tablespoons", ("l", .01478676478125)), ("cup cups", ("l", .2365882365)), ("pint pints", ("l", .473176473)), ("quart quarts", ("l", .946352946)), ("gal gallon gallons", ("l", 3.785411784)), ("mb megabyte megabytes", ("b", 1e6)), ("gb gigabyte gigabytes", ("b", 1e9)), ("tb terabyte terabytes", ("b", 1e12)), ("s second seconds", ("t", 1)), ("min minute minutes", ("t", 60)), ("h hr hour hours", ("t", 3600)), ("day days", ("t", 86400)), ("week weeks", ("t", 604800)), ("mph", ("v", 1.609344)), ("km/h kmh kph", ("v", 1)), ("acre acres", ("a", 4046.8564224)), ("sqft", ("a", .09290304)), ("sqm", ("a", 1)), ("hectare hectares", ("a", 1e4))) for k in names.split()}
HOT = {"f": "f", "fahrenheit": "f", "c": "c", "celsius": "c", "centigrade": "c"}; UN = r"[a-z/]+(?: (?:feet|foot|meters?))?"
def unit(u): u = u.lower().replace("square feet", "sqft").replace("square foot", "sqft").replace("square meters", "sqm").replace("square meter", "sqm").strip(". "); return u
@tool("convert", "Change a length, weight, volume, temperature, speed or size into another unit", ME, "read", {"n": {"type": "number"}, "a": T, "b": T}, need=["n", "a", "b"])
def convert(ctx, n, a, b):
    a, b = unit(a), unit(b); h = HOT.get(a), HOT.get(b)
    if all(h): x = n if h[0] == h[1] else (n - 32) / 1.8 if h[0] == "f" else n * 1.8 + 32; N = {"f": "degrees Fahrenheit", "c": "degrees Celsius"}; return {"say": f"{num(n)} {N[h[0]]} is {num(round(x, 1))} {N[h[1]]}.", "value": x}
    OZ = ("oz", "ounce", "ounces"); fluid = lambda x, y: ("l", .0295735295625) if x in OZ and U.get(y, ("",))[0] == "l" else U.get(x)          # ounces beside a cup are fluid ounces
    u, v = fluid(a, b), fluid(b, a)
    if not u or not v or u[0] != v[0]: raise Refused(f"I cannot turn {a} into {b}.", "bad_input")
    x = n * u[1] / v[1]; return {"say": f"{num(n)} {a} is {num(round(x, 3 if abs(x) < 100 else 1))} {b}.", "value": x}
HOLY = {"spring": (3, 20), "summer": (6, 21), "fall": (9, 22), "autumn": (9, 22), "winter": (12, 21), "christmas": (12, 25), "christmas eve": (12, 24), "new year": (1, 1), "new years": (1, 1), "new years day": (1, 1), "new years eve": (12, 31), "new year's": (1, 1), "new year's day": (1, 1), "new year's eve": (12, 31), "halloween": (10, 31), "valentine's day": (2, 14), "valentines day": (2, 14), "independence day": (7, 4), "the fourth of july": (7, 4)}
@tool("days_to", "How many days until a day, and which weekday it is", ME, "read", {"day": T}, need=["day"])
def days_to(ctx, day):
    t, d = dt.date.today(), day.lower().strip(" ?."); w = None
    if d == "thanksgiving": f = lambda y: dt.date(y, 11, 1 + (3 - dt.date(y, 11, 1).weekday()) % 7 + 21); x = f(t.year); x = x if x >= t else f(t.year + 1)
    elif d in HOLY: x = dt.date(t.year, *HOLY[d]); x = x if x >= t else dt.date(t.year + 1, *HOLY[d])
    elif w := clock.at(day): x = w.start.date()
    else: e = next((e for e in store.find("event", scope="real", limit=20000) if d in str(e.get("title", "")).lower() and e.get("start") and C.epoch(e["start"]) > time.time()), None) or next((r for r in store.find("task", scope="real", status="open", limit=5000) if d in r["title"].lower() and r.get("due")), None); x = dt.datetime.fromtimestamp(C.epoch(e.get("start") or e["due"])).date() if e else None
    if not x: raise Refused("Which day?", "which", slot="day", want="time")
    n = (x - t).days; far = "Today" if not n else "Tomorrow" if n == 1 else n_(abs(n), "day") + (" ago" if n < 0 else ""); return {"say": f"{x:%A, %B} {x.day}, {x.year}: {far.lower() if n in (0, 1) or n < 0 else 'in ' + far}.", "days": n, "date": x.isoformat()}


LINES = ("I would tell you a joke about time travel, but you did not like it.", "Your calendar and I have an understanding: it makes promises, I keep count.", "There are ten kinds of people: those who read binary, and those who have me.", "I asked the printer for its feelings. It said it was jammed.", "A client wants it simple, fast and by yesterday. Two of those I can do.", "I never sleep. I only wait with style.", "I counted to infinity once. The second time was easier.")
@tool("joke", "A dry line", ME, "read", {}, hear=[r"^(?:tell me|say|do you know)(?: me)? (?:a |another |any )?(?:jokes?|something funny)$", r"^make me (?:laugh|smile)$"])
def joke(ctx): was = store.meta("joke") or []; L = [i for i in range(len(LINES)) if i not in was] or list(range(len(LINES))); i = random.choice(L); store.meta("joke", [*was, i][-(len(LINES) - 1):]); return {"say": LINES[i]}


# ------------------------------------------------------------------ how people say what other tools can do. (?i) everywhere; the first that fits the whole sentence wins
DAY = r"(?:today|tonight|tomorrow|(?:next |this |on )?(?:mon|tues|wednes|thurs|fri|satur|sun)day)"; PART = r"(?: (?:morning|afternoon|evening|night))?"; ME_ = r"(?:please |can you |i want you to )?"
SAY = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (r"what(?:'s| is|s) (?P<q>[-\d$(].*[\d)%].*)|(?:how much is|calculate|work out|compute) (?P<q2>.+)|(?P<q3>[\d$(](?:[\d\s.,+*/()x×÷^%$-]|plus|minus|times|divided by|over|percent)*[\d)%])|(?:what(?:'s| is) )?(?P<q4>(?:half of|the square root of|square root of) .+)|(?P<q5>split \$?[\d.,]+ (?:by|between|into) .+)|(?:what(?:'s| is) )?(?:a )?(?P<q6>\d+ ?(?:%|percent) .+)", "sum", {}),
    (rf"(?:convert |change |what(?:'s| is) |how much is |turn )?(?P<n>-?\d[\d.,]*) ?(?:degrees )?(?P<a>{UN}|square feet|square meters?) (?:to|in|into|as) (?:degrees )?(?P<b>{UN}|square feet|square meters?)", "convert", {}),
    (rf"how many (?P<b>{UN}) (?:are |is |make )?(?:in|per) (?:a |an |one )?(?P<n>\d[\d.,]*)? ?(?P<a>{UN})", "convert", {"n": 1}),
    (r"how (?:many days|long)(?: is it| are (?:there|left))? (?:until|till|to|before) (?P<day>.+)|(?:what|which) (?:day|weekday|date) (?:is|was) (?P<day2>.+)|when is (?P<day3>christmas|thanksgiving|halloween|new year'?s?(?: day| eve)?|valentine'?s day)", "days_to", {}),
    (r"(?:a |how about a |some )?good morning|morning|rise and shine|start (?:of )?the day", "day_brief", {}),
    (r"(?:i'?m|i am) (?:off|leaving|heading out|going home|finished|done)(?: now| for (?:today|the day))?|that'?s (?:it|all) for (?:today|now)|(?:i'?m|i am) (?:going|off) to (?:bed|sleep)|time to sleep|wrap (?:it )?up", "day_close", {}),
    (r"i'?m bored|what now|now what|what can i do (?:now|next)|give me something to do|i have (?:some|a bit of|a little) (?:free )?time", "first_what", {}),
    (rf"(?:am i|are we) (?:free|busy|available|open|booked)(?: on| at)? ?(?P<day>{DAY})?{PART}|(?:do i have|have i got) (?:time|a gap|space|room|anything|something)(?: on| for)? ?(?P<day2>{DAY})?{PART}|what does my (?P<day3>{DAY}|day) look like|how busy (?:am i|is) (?P<day4>{DAY})", "day_free", {}),
    (rf"(?:(?:put|add|schedule|set up|book|make|create|plan|i have)(?: me)? )?(?:a |an |my )?(?P<title>(?:(?:quick |short )?(?:meeting|call|appointment|lunch|coffee|breakfast|dinner|drinks|session)(?: with [\w .&'-]+?)?)|(?:dentist|doctor|haircut|gym)(?: appointment)?)(?: (?:in|on|to|into) (?:my |the )calendar)? (?:for |on )?(?P<when>{DAY}{PART}(?:,? (?:at |from )?[\d:]+(?: ?[ap]m)?)?|at [\d:]+(?: ?[ap]m)?(?: {DAY})?)", "appointment", {}),
    (r"(?:read|show|check|open)(?: me)? (?:my |the )?(?:new |unread )?(?:e-?mails?|inbox|messages)|(?:do i have|any|is there|did i get)(?: any)? (?:new |unread )?(?:e-?mails?|messages)|what(?:'s| is) (?:new )?in my inbox|(?:did|has) any(?:one|body) (?:repl(?:y|ied)|answer(?:ed)?|write|written|wrote)(?: (?:to )?me| back)?(?: yet)?", "mail_today", {}),
    (r"compare (?:the |my |both )?(?:two |both )?proposals?|(?:what|how) (?:changed|is different|are the differences) (?:in|between) (?:the |both |the two )?proposals?", "contract_compare", {"what": "two proposals"}),
    (rf"(?:are|is) (?:my |the |any |all )*(?:bots?|robots?|trading) (?:running|working|on|ok|okay|alive|fine|up|down|healthy|trading)|(?:check|how(?:'s| is| are)) (?:on )?(?:my |the )?(?:bots?|trading|robots?)(?: doing)?|did (?:my |the )?(?:bots?|trading) (?:trade|take (?:a |any )?trades?|make (?:any )?money)(?: today)?", "friday_health", {}),
    (r"(?:build|make|create|start|design|do)(?: me| us)? (?:a |the |another )?(?:new |quick )?(?:web ?site|site|web ?page|landing page|home ?page) (?:for|about) (?:a |an |the )?(?P<client>.+)", "site_start", {}),
    (r"(?:find|get|look for|search(?: for)?|bring)(?: me| us)? (?:\d+ |some |new |more |a few )*(?:new )?(?:leads|clients|customers|prospects|businesses)(?: .+)?", "agency_day", {}),
    (r"(?:turn|put|make) (?:my |the )?(?:volume|sound|music|it) (?P<way>up|down|louder|quieter)(?: .*)?|turn (?P<way4>up|down) (?:the |my )?(?:volume|sound|music)(?: .*)?|(?:a (?:bit|little) )?(?P<way2>louder|quieter)(?: please)?|(?:volume|sound) (?P<way3>up|down)", "volume", {}),
    (r"(?:write|draft|prepare|make)(?: me)? (?:a |an |the )?follow[- ]?up(?: e?-?mail| message| note| text)? (?:to|for|with) (?P<about>.+)", "recap_write", {}),
    (r"what(?:'s| is|s) (?:new|up|happening|going on)(?: today| here| now)?|(?:any|give me the) (?:news|updates?)(?: today| for me)?|bring me up to (?:date|speed)|catch me up|fill me in", "what_changed", {}),
    (r"(?:what(?:'s| is)|show(?: me)?|read(?: me)?) (?:on )?my (?:to-?dos?|list)|what do i (?:have|need) to do(?: today| now)?|what(?:'s| is) (?:due|left to do)(?: today)?", "today", {}),
    (r"(?:show|open|read)(?: me)? (?:the |my )?(?:latest |last |newest |recent )?(?:notes?)(?: (?:from|of) .+)?|what (?:notes|did i (?:note|write down))(?: do i have)?(?: today| yesterday)?", "notes_show", {}),
    (r"(?:who|what)(?: do i)? (?:have to |need to |should i |must i )?(?:call back|call|ring)(?: today)?|who should i call(?: today)?", "calls_open", {}),
    (r"(?:how are|check|show(?: me)?|what are) (?:my |the )?(?:account )?balances|how much money do i have", "balances_show", {}),
    (r"(?:do not|don'?t) disturb(?: me)?(?: .+)?|leave me alone|(?:i need|give me) (?:some )?(?:quiet|peace)(?: .*)?", "focus_start", {"minutes": 60}),
    (r"(?:show|what are|list)(?: me)? (?:my |the )?(?:clients?|contacts|people)", "people_show", {}),
    (r"what did (?P<q>[\w ]+? (?:say|write|tell (?:me|us)|promise(?: me| us)?|want|ask(?: for)?)(?: (?:about|for) .+)?)", "search", {}),
    (r"(?:what(?:'s| is) the status of|how is(?! (?:my |the )?(?:account|bots?|trading|week|day)\b| (?:edith|friday|jarvis)\b| it\b)|what(?:'s| is) up with|where (?:are we|do we stand) (?:with|on)|status of) (?:the |my )?(?P<project>.+?)(?: project)?(?: going| doing| coming along)?", "project_status", {}),
    (r"(?:call|phone|ring|dial) (?P<who>(?!me\b|it\b|this\b|that\b|the\b|a\b|my\b|back\b|for\b)[a-z][\w'-]+(?: [a-z][\w'-]+)?)", "person", {}),
    (r"(?P<way>e-?mail|text|message|write(?: to)?|tell|let|send (?:a |an )?(?:message|text|e-?mail|mail) to) (?P<who>(?!me\b|us\b|him\b|them\b|her\b|the |my |a |an |one |two |three |four |five |six |ten |some |something |anything |this|that|it\b)[a-z][\w'-]+)(?: know)?(?P<text>[,:]? .{3,})", "message_write", {}),
    (r"(?P<what>(?:pay|transfer|wire|buy|order|purchase|send|share|forward|e?-?mail|post|publish|sign|submit) (?!me\b|money$).+|(?:delete|erase|wipe) (?:everything|all(?: .+)?)|call (?:the |my )?[a-z].+)", "not_mine", {}),
    (r"(?:show|what are|list)(?: me)? (?:my |the |all )*(?:open )?projects", "projects_show", {}),
)]
@tool("notes_show", "Your newest notes", ME, "read", {})
def notes_show(ctx): L = sorted([*store.find("note", scope="real", limit=8), *(m for m in store.find("memory", scope="real", limit=30) if m.get("state") != "old" and m.get("text"))], key=lambda x: -x["made"])[:8]; return {"say": f"{n_(len(L), 'note')}: " + "; ".join((r.get("title") or r.get("text") or "")[:70] for r in L[:5]) + "." if L else "No note yet. Say: make a note, and the words.", "items": L}
@tool("people_show", "The people you know, by client", ME, "read", {})
def people_show(ctx): L = sorted(store.find("contact", scope="real", limit=500), key=lambda c: str(c.get("name", ""))); return {"say": f"{n_(len(L), 'person', 'people')}: " + ", ".join(f"{c.get('name') or c.get('company')}" + (f" ({c['company']})" if c.get("company") and c.get("name") else "") for c in L[:8]) + (" and more" if len(L) > 8 else "") + "." if L else "Nobody is written down yet. Say: add Sam Reed to my contacts.", "items": L}
@tool("projects_show", "Your projects and where each stands", ME, "read", {})
def projects_show(ctx): L = [p for p in store.find("project", scope="real", limit=200) if p.get("status", "active") not in context.OVER]; return {"say": f"{n_(len(L), 'project')}: " + ", ".join(p["title"] + ("" if p.get("status", "active") == "active" else f" ({p['status']})") for p in L[:8]) + "." if L else "No project yet. Say: start a project called ...", "items": L}
@tool("mac_lock", "Turn the screen off, so the Mac asks for your password", "Mac and Olympus", "write", {}, ready=hands.ready, hear=[r"^lock (?:my |the |this )?(?:mac|computer|screen|macbook)$", r"^(?:turn|switch) (?:off )?(?:my |the )?(?:screen|display) off$|^(?:turn|switch) off (?:my |the )?(?:screen|display)$"])
def mac_lock(ctx): hands.H.lock(); return {"say": "The screen is off. It asks for your password if System Settings, Lock Screen says at once."}
@tool("folder_go", "Open a folder on this computer", "Mac and Olympus", "write", {"what": T}, ready=hands.ready, need=["what"], hear=[r"^(?:open|show|go to)(?: me)? (?:the |my )?(?P<what>[\w &'.-]+?) folder$", r"^open (?:my |the )?(?P<what>downloads|desktop|documents|pictures|movies)$"])
def folder_go(ctx, what):
    import pathlib
    from . import tools_files
    home = {d.lower(): pathlib.Path.home() / d for d in ("Downloads", "Desktop", "Documents", "Pictures", "Movies", "Music")}; d = home.get(what.lower().strip()) or tools_files.folder_of(what)
    if not d or not pathlib.Path(d).is_dir(): raise Refused(f"There is no {what} folder here.", "bad_input")
    hands.H.open(d); return {"say": f"{pathlib.Path(d).name} is open.", "path": str(d)}
@tool("message_write", "Write a short message or email to a person as a draft; you send it", PLAN, "write", {"who": T, "text": T, "way": T}, need=["who", "text"])
def message_write(ctx, who, text, way=""):
    from .tools_quick import tap, words
    text = words(text); c = context.one("contact", who, "who"); mail = bool(re.search("mail", way, re.I)) or bool(c.get("email") and not c.get("phone")); t = re.sub(r"^(?:that|to say(?: that)?)\s+", "", text.strip(" .")); t = re.sub(r"\bi\b", "I", cap(t)); t += "" if t[-1] in "?!" else "."; to = c.get("email") if mail else c.get("phone")
    body = f"Hi {c['name'].split()[0]},\n\n{t}\n" if mail else t; d = store.put("draft", {"type": "mail" if mail else "text", **(A.sender() if mail else {}), "title": f"{'Mail' if mail else 'Message'} to {c['name']}", "to": to or "", "body": body, "status": "draft", "sent": False}, client=c["client"], by=ctx["agent"]); store.link(d["id"], c["id"], "about")
    return {"say": f"Ready for {c['name']}{', ' + to if to else ''}: \"{t}\" You send it." + ("" if to else f" I have no {'address' if mail else 'number'} for them."), "draft": d["id"], "body": body, "items": [d, c], "sources": tap(c, t if not mail else body, "mail" if mail else way)}
@tool("project_status", "Where a project stands: what is open, what is agreed, what is next", ME, "read", {"project": T}, need=["project"])
def project_status(ctx, project):
    p = context.one("project", project); L = [r for r in store.linked(p["id"]) if not r["gone"]] + (store.find("task", scope="real", client=p["client"], limit=300) if p["client"] else []); L = list({r["id"]: r for r in L}.values())
    O = sorted((t for t in L if t["kind"] == "task" and (t.get("status") or "open") != "done"), key=lambda t: t.get("due") or "9"); D = sorted((d for d in L if d["kind"] == "decision"), key=lambda d: -d["at"]); F = [d for d in L if d["kind"] == "draft"]; E = [e for e in coming_up() if p["client"] and e["client"] == p["client"]]; done = [t for t in L if t["kind"] == "task" and t.get("status") == "done"]
    return {"say": f"{p['title']} is {p.get('status') or 'active'}" + (f" ({p['why']})" if p.get("status") == "blocked" and p.get("why") else "") + f". {n_(len(O), 'task')} open, {len(done)} done." + (f" Next: {O[0]['title']}{', due ' + clock.say(C.epoch(O[0]['due']), False) if O[0].get('due') else ''}." if O else "") + (f" Agreed last: {D[0]['title']}." if D else "") + (f" {n_(len(F), 'draft')} to look at." if F else "") + (f" You meet {clock.say(C.epoch(E[0]['start']))}." if E else ""), "project": p, "items": [*O[:6], *D[:3], *F[:3]]}
def bill(w): return next((r for k in ("bill", "task") for r in store.find(k, scope="real", limit=500) if r.get("status") not in ("done", "paid") and w and all(x in f"{r['title']}".lower() for x in w)), None)
@tool("not_mine", "Say what stays with you: paying, sending, publishing, signing, deleting for good", ME, "read", {"what": T}, need=["what"])
def not_mine(ctx, what):
    from . import brain
    if brain.trade(what) or brain.ORDER.search(what) or re.match(r"(?:buy|sell|short|long|close|arm)\b.*\b(?:\d+|nq|es|contracts?|bots?)\b", what, re.I) and re.search(r"\b[mn]?(?:nq|es)\b|contract|\bbots?\b", what, re.I): return {"say": brain.NOT_MINE}
    v, rest = re.match(r"(\S+)\s*(.*)", what.lower()).groups(); W = [w for w in re.findall(r"[a-z]{3,}", rest) if w not in ("the", "bill", "for", "and", "this", "that", "everything", "all")]
    if v == "call":
        r = bill(W); return {"say": f"I cannot ring anybody. I have no number for {rest}." + (f" It is on your list: {r['title']}." if r else f" Say: remind me tomorrow at 9 to call {rest}."), "items": [r] if r else []}
    if v in ("pay", "transfer", "wire", "buy", "order", "purchase"):
        r = bill(W); return {"say": "I never pay or order anything: that stays with you." + (f" It is on your list: {r['title']}{', due ' + clock.say(C.epoch(r['due']), False) if r.get('due') else ''}{', ' + r['link'] if r.get('link') else ''}. Tell me when it is paid." if r else f" Say: add a task to {what}." if v == "pay" else " I can look for it and compare prices."), "items": [r] if r else []}
    if v in ("delete", "erase", "wipe"): return {"say": "I never delete everything. Name one thing, and I put it away so that you can bring it back."}
    D = sorted((d for d in store.find("draft", limit=300) if d.get("status") != "sent" and d.get("type") != "event" and (not W or any(w in store._words(d).lower() for w in W))), key=lambda d: -d["at"]); return {"say": f"Nothing leaves this computer by my hand: you press {'send' if v in ('send', 'email', 'e-mail', 'mail') else v}." + (f" The newest draft that fits is {D[0]['title']}. Say open it, and it is there." if D else " I can write it for you: say what it should say and to whom."), "items": D[:3]}
def everyday(text, say=None):
    """the sentence in everyday words -> (tool, args) or None"""
    t = " ".join(text.split()).strip(" .!?")
    for h, name, more in SAY if say is None else say:
        if not (m := h.fullmatch(t)) or name not in tools.TOOLS: continue
        args = {**more}
        for k, v in m.groupdict().items():
            k = re.sub(r"\d$", "", k)
            if v is not None and k in tools.TOOLS[name]["params"]: args[k] = float(v.replace(",", "").rstrip(".")) if tools.TOOLS[name]["params"][k].get("type") == "number" else v.strip().lower() if v.strip().lower() in (tools.TOOLS[name]["params"][k].get("enum") or ()) else v.strip()
        if name == "sum" and not formula(args.get("q", "")) or name == "convert" and not (unit(args["a"]) in U and unit(args["b"]) in U or unit(args["a"]) in HOT and unit(args["b"]) in HOT) or name == "days_to" and not (args["day"].lower() in HOLY or args["day"].lower() == "thanksgiving" or clock.at(args["day"])): continue
        if name == "project_status" and re.match("how", t, re.I) and not context.named(args.get("project", ""), ("project", "company", "site", "campaign")) and not context.pointed(args.get("project", ""), ("project",)): continue          # "how is bitcoin doing" is no project of his
        if (name == "task_rank" or name == "task_set") and not re.search("priorit", t, re.I) and not context.named(args["task"], ("task",)): continue                          # "the garden is important" is an order only when a task is called so
        if name == "text_tap" and (re.match(r"(?:me|us|you|them|him|her|it|this|that|these|those|all|every\w*|back|an?|to|for|about|from|(?:the|my)$|(?:the |my )?(?:\w+ing|invoices?|reports?|files?|drafts?|proposals?|quotes?|contracts?|pdfs?|summar\w+|lists?|posts?|address\w*|campaigns?|templates?|settings|leads?|clients?|customers?|accounts?|inbox|list|size|box|field)\b)(?:\b|$)", args.get("who", ""), re.I) or re.match(r"(?:to|from|about|for|is|are|was)\b|(?:tomorrow|today|tonight|later|next week|on \w+day|this \w+|at \d.*)$", args.get("text", ""), re.I)): continue
        if name == "message_write":                       # "tell maya cole i am late": the second word is a name or already the message
            x = re.match(r" ([\w'-]+)(?: know)?([,:]? .{3,})", m["text"]); full = x and f"{args['who']} {x[1]}"
            who, words = (full, x[2]) if x and any(full.lower() == str(c.get("name", "")).lower() for c in store.find("contact", scope="real", limit=5000)) else (args["who"], m["text"]); y = re.match(r"([,:]? (?:that |saying (?:that )?)|[,:] )?\s*(.+)", words)
            if not y[1] and re.match(r"(?:an?|the|my|some|about|to|for|if|whether)\b", y[2], re.I): continue                          # "write Maya a poem" is no message
            args.update(who=who, text=y[2])
        if name == "time_block": args["minutes"] = clock.minutes(m.groupdict().get("length") or "") or 60
        if name == "volume": args["way"] = {"louder": "up", "quieter": "down"}.get(args["way"].lower(), args["way"].lower())
        if name == "day_free" and args.get("day", "day").lower() == "day": args["day"] = "today"
        return name, args
    return None
tools.also("agency_day", r"^(?:find|look for|get|bring)(?: me| us)? (?:(?:\d+|some|new|more|a few|a dozen|good) )+(?:new )?(?:leads|clients|customers|prospects|businesses)$") if not tools.ALSO.get("agency_day") else None
tools.LATE[:] = [f for f in tools.LATE if f.__name__ != "everyday"] + [everyday]
