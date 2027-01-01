"""The small things people say all day that had no tool yet: the weather, is my site up, who needs me, whom to call, a new client, what I did today, hurry up, print this. One question to the net where the answer is there
(the weather, his own pages), else only what is on file. Each says what it does not know."""
import datetime as dt, json, re, time
from . import connections as C, context, missions, plans, store, tools, tools_everyday as E, tools_personal as PE, web, when as clock
from .mac import hands
from .tools import Refused, call, tool

ME, PLAN, AG, M = "Missions and memory", "Planning", "Agency", "Mac and Olympus"; T = {"type": "string", "maxLength": 300}; DAY = 86400; n_ = E.n_
def join(L): L = [str(x) for x in L]; return L[0] if len(L) == 1 else ", ".join(L[:-1]) + f" and {L[-1]}" if L else ""
def usd(v): return f"${v:,.0f}" if v == int(v) else f"${v:,.2f}"


# ------------------------------------------------------------------ the weather: one free question to Open-Meteo, his place rounded to a few miles
SKY = ((0, 1, "clear"), (1, 3, "partly cloudy"), (3, 45, "cloudy"), (45, 51, "foggy"), (51, 60, "drizzle"), (60, 70, "rain"), (70, 80, "snow"), (80, 85, "rain showers"), (85, 95, "snow showers"), (95, 100, "thunderstorms"))
sky = lambda c: next((w for a, b, w in SKY if a <= (c or 0) < b), "mixed")
def ask_sky(place):
    """{now, days: [{day, high, low, rain, code}]}; kept for half an hour. Replaced in tests"""
    from agency import osm
    k = "sky:" + place.lower(); old = store.meta(k)
    if old and time.time() - old["at"] < 1800: return old
    try:
        g = osm.geocode(place); r = json.loads(web.get(f"https://api.open-meteo.com/v1/forecast?latitude={g['lat']:.1f}&longitude={g['lon']:.1f}&current=temperature_2m,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=auto&forecast_days=8")["body"]); d = r["daily"]
        out = {"at": time.time(), "place": g.get("city") or place, "now": {"t": r["current"]["temperature_2m"], "code": r["current"]["weather_code"], "wind": r["current"]["wind_speed_10m"]}, "days": [{"day": x, "high": h, "low": l, "rain": p, "code": c} for x, h, l, p, c in zip(d["time"], d["temperature_2m_max"], d["temperature_2m_min"], d["precipitation_probability_max"], d["weather_code"])]}
        for x, up, down in zip(out["days"], d.get("sunrise") or [], d.get("sunset") or []): x.update(up=up, down=down)
    except osm.SourceError as e:
        if "no place called" in str(e): raise Refused(f"I found no place called {place}.", "bad_input") from None
        raise Refused(f"I cannot reach the weather for {place} right now: no signal, or the map service is busy. Ask again in a minute.", "no_connection") from None
    except (OSError, KeyError, ValueError, TypeError): raise Refused("The weather service did not answer. Try again in a minute.", "no_connection") from None
    store.meta(k, out); return out
@tool("weather", "The weather now and on a day, for your town or another place", ME, "read", {"place": T, "day": T, "umbrella": {"type": "boolean"}, "keep": {"type": "boolean"}})
def weather(ctx, place="", day="", umbrella=False, keep=False):
    home = store.meta("home_town") or ""; place = place.strip() or home
    if not place: raise Refused("For which town? Say it once, like Austin, Texas, and I know it from then on.", "which", slot="place", want="text", args={"keep": True, **{k: v for k, v in (("day", day), ("umbrella", umbrella)) if v}})
    w = clock.at(day if day.lower() != "this weekend" else "saturday") if day and not re.fullmatch(r"(?:today|tonight|now|outside|right now)", day, re.I) else None; d = (w.start.date() if w else dt.date.today()).isoformat(); S = ask_sky(place); x = (keep and store.meta("home_town", place), None)[1] or next((x for x in S["days"] if x["day"] == d), None)
    if not x: raise Refused(f"The forecast reaches to {dt.date.fromisoformat(S['days'][-1]['day']):%A}, not further.", "bad_input")
    when_ = "Today" if d == dt.date.today().isoformat() else f"{dt.date.fromisoformat(d):%A}"; rain = x["rain"]; wet = rain is not None and rain >= 40; tail = "" if rain is None else f" Rain: {rain}% likely."
    say = ("Yes, take one. " if wet else "Not today. " if when_ == "Today" else "No. ") if umbrella and rain is not None else ""
    return {"say": say + (f"{S['place']} now: {S['now']['t']:.0f} degrees, {sky(S['now']['code'])}. " if when_ == "Today" else "") + f"{when_}{'' if when_ == 'Today' else ' in ' + S['place']}: {sky(x['code'])}, {x['low']:.0f} to {x['high']:.0f} degrees.{tail}", "place": S["place"], "day": x, "now": S["now"], "rows": [[f"{dt.date.fromisoformat(y['day']):%a}", sky(y["code"]), f"{y['low']:.0f} to {y['high']:.0f}", "" if y["rain"] is None else f"{y['rain']}% rain"] for y in S["days"]]}
@tool("home_town", "Keep the town you live in, for the weather", ME, "write", {"town": T}, need=["town"], hear=[r"^(?:my (?:home ?)?town is|i live in) (?P<town>[A-Z][\w .'-]+(?:, ?[A-Za-z ]+)?)$"])
def home_town(ctx, town): store.meta("home_town", town.strip(" .")); return {"say": f"Kept: {town.strip(' .')}. I use it for the weather."}


# ------------------------------------------------------------------ is it up
def pages(what=""):
    """his own sites that are online: a client's live address, a company's page -> [(name, url, client)]"""
    W = context.words(what); L = []
    for k in ("site", "project", "company"):
        for r in store.find(k, scope="real", limit=2000):
            u = r.get("live") or r.get("url") or (r.get("site") if k == "company" and r.get("stage") == "client" else "")
            if isinstance(u, str) and (u := web.url_of(u)) and all(u != y for _, y, _ in L): L.append((r.get("title") or r.get("name"), u, r["client"] or r.get("slug") or ""))
    return [x for x in L if not W or set(W) & set(context.words(f"{x[0]} {x[2]}"))]
@tool("sites_up", "Ask your websites if they answer, and how fast", AG, "read", {"what": T}, hear=[r"^(?:is|are) (?P<what>(?!.*\btrading\b|.*\bbots?\b).*?\b(?:web ?sites?|sites?|pages?)) (?:online|live|up|down|offline|working|reachable|still up)$", r"^(?:check|test) (?:if )?(?:all )?(?:my|our) (?:web ?sites|sites)(?: are (?:up|online))?$"])
def sites_up(ctx, what=""):
    w = re.sub(r"\b(?:the|my|our|all|web ?sites?|sites?|pages?|client'?s?)\b", " ", what, flags=re.I).strip(); L = pages(w)
    if not L: raise Refused(f"I have no online address{' for ' + w if w else ' of yours'} yet. Say: read, and the address; or give the site its address when it goes live.", "not_ready")
    R = []
    for name, u, c in L[:12]:
        t = time.time()
        try: a = web.get(u, wait=12); up = a["status"] < 400 and len(a["body"]) > 200; R.append({"name": name, "url": u, "up": up, "status": a["status"], "seconds": round(time.time() - t, 1), "why": "" if up else f"error {a['status']}" if a["status"] >= 400 else "it answers with an empty page"})
        except Refused as e: R.append({"name": name, "url": u, "up": False, "status": None, "seconds": None, "why": str(e)})
    bad = [r for r in R if not r["up"]]; slow = [r for r in R if r["up"] and r["seconds"] > 3]
    return {"say": (f"{'Yes, ' if len(R) == 1 else 'All '}{R[0]['name'] + ' is' if len(R) == 1 else str(len(R)) + ' are'} online" + (f", in {R[0]['seconds']} seconds" if len(R) == 1 else "") + "." if not bad else f"{len(bad)} of {len(R)} did not answer properly: " + "; ".join(f"{r['name']} ({r['why'].rstrip('.')})" for r in bad) + ". That is from this computer's line; look yourself before you call anybody.") + (f" Slow: {join([r['name'] + ' (' + str(r['seconds']) + ' s)' for r in slow])}." if slow else ""), "sites": R, "rows": [[r["name"], "online" if r["up"] else r["why"], f"{r['seconds']} s" if r["seconds"] is not None else ""] for r in R]}


# ------------------------------------------------------------------ who needs him
def firms():
    """{client: the name he uses for them}"""
    out = {}
    for r in [*store.find("company", scope="real", limit=5000), *store.find("contact", scope="real", limit=5000), *store.find("project", scope="real", limit=1000)]:
        c = r["client"] or (r.get("slug") if r["kind"] == "company" and r.get("stage") == "client" else "")
        if c and c not in out: out[c] = r.get("company") if r["kind"] == "contact" and r.get("company") else r.get("name") or r["title"]
    return out
@tool("clients_attention", "Which clients need you: an answer, a late task or promise, unpaid money, or long silence; each with its reason", AG, "read", {})
def clients_attention(ctx):
    from . import tools_map, tools_money as MO
    F, now, why = firms(), time.time(), {}; add = lambda c, p, s, i: why.setdefault(c, []).append((p, s, i)) if c in F else None
    for t in store.find("thread", scope="real", limit=5000, state="needs you"): add(t["client"], 3, f"waits for your answer: {t['title']}", t["id"])
    for t in store.find("task", scope="real", limit=5000, status="open"):
        d = C.epoch(t["due"]) if t.get("due") else None
        if d and d < now + DAY: add(t["client"], 3 if d < now else 2, f"{t['title']} {'was due' if d < now else 'is due'} {clock.say(d, False)}", t["id"])
    for p in tools_map.promised_all():
        if p["mine"] and p["late"] and not any(i == p.get("task") or i == p["id"] for _, _, i in why.get(p["client"], [])): add(p["client"], 3, f"you promised: {p['title']}", p["id"])
    names = {v.lower(): k for k, v in F.items()}
    for b in MO.bills():
        i = store.get(b["id"]); d = i.get("due") and C.epoch(i["due"])
        if b["got"] < b["total"] and d and d < now: add(i["client"] or names.get(str(b["client"]).lower(), ""), 2, f"{usd((b['total'] - b['got']) / 100)} unpaid since {clock.say(d, False)}", b["id"])
    from . import search as S
    for c in F:
        L = [S.day(r) for k in ("call", "thread", "event", "note") for r in store.find(k, client=c, scope="real", limit=300) if S.day(r) < now]
        if c not in why and L and now - max(L) > 30 * DAY and store.find("project", client=c, status="active", limit=1): add(c, 1, f"no contact for {n_(int((now - max(L)) / DAY), 'day')} and the project is open", next(iter(store.find("project", client=c, limit=1)))["id"])
    L = sorted(why.items(), key=lambda x: (-max(p for p, _, _ in x[1]), -len(x[1])))
    if not L: return {"say": f"None of your {n_(len(F), 'client')} is waiting for something I know of." if F else "There is no client on file yet. Say: add, the name, as a client.", "items": []}
    return {"say": f"{n_(len(L), 'client needs', 'clients need')} you. " + " ".join(f"{i}. {F[c]}: {'; '.join(s for _, s, _ in sorted(V, key=lambda x: -x[0])[:2])}." for i, (c, V) in enumerate(L[:4], 1)), "items": [r for _, V in L for _, _, i in V[:2] if (r := store.get(i))][:8], "rows": [[F[c], V[0][1]] for c, V in L], "clients": [c for c, _ in L]}
@tool("leads_call", "Which leads to call: a proven fault, a number, not called yet, and open at this hour when their hours are known", AG, "read", {"next": {"type": "boolean"}})
def leads_call(ctx, next=False):
    done = {l["lead"] if l.get("lead") else "" for l in store.find("call", scope="real", limit=5000)}; R = []
    for l in store.find("lead", scope="real", limit=5000):
        if l.get("stage") not in ("new", "ready", "contacted", None) or l["id"] in done or l.get("stopped") or l.get("paused"): continue
        c = store.get(l["company"]) if l.get("company") else None; ph = l.get("phone") or (c or {}).get("phone"); e = [x for x in store.find("evidence", scope="real", lead=l["id"], limit=5)]
        if ph and e: R.append((l, ph, e))
    R.sort(key=lambda x: (-(x[0].get("score") or 0), -len(x[2]), x[0]["made"]))
    if not R: raise Refused("There is no lead with a number and a proven fault that was not called yet. Say: find new leads.", "not_ready")
    line = lambda x: f"{x[0]['name']}, {x[1]}: {x[2][0]['fact']}"; note = " Check the do-not-call list first when it is a mobile number. You ring; I write down how it went."
    return {"say": (f"Next: {line(R[0])}." if next else f"{n_(len(R), 'lead')} to call. " + " ".join(f"{i}. {line(x)}." for i, x in enumerate(R[:3], 1))) + note, "items": [x[0] for x in (R[:1] if next else R[:8])]}
@tool("client_add", "Add a client: the company on file, with a person when you name one", AG, "write", {"name": T, "person": T}, need=["name"], hear=[r"^(?:add|create|make|save|set up) (?P<name>(?!(?:a|an|the|this|that|it|them|new)\b).+?)(?:,? with (?P<person>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?),?)? as (?:a |my |our )?(?:new )?client$", r"^(?:add|create) (?:a )?new client:? (?:called |named )?(?P<name>.+?)(?:,? with (?P<person>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?))?$", r"^(?P<name>[A-Z][\w&' .-]+?) is (?:now )?(?:a |my |our )(?:new )?client(?: now)?$"])
def client_add(ctx, name, person=""):
    from agency import osm
    from . import earn_stop
    if no := earn_stop.said(name.strip(" .\"'")): raise Refused(f"{no} So that name is not filed as a client. If that changed, say: take {name.strip()} off the never-contact list.", "not_ready")
    name = name.strip(" .\"'"); same = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower()); old = next((r for r in store.find("company", scope="real", limit=5000) if same(r.get("name")) == same(name)), None); p = next((x for x in store.find("contact", scope="real", limit=5000) if same(x.get("company")) == same(name) or person and same(x["name"]) == same(person)), None)
    if old and old.get("stage") == "client": return {"say": f"{old['name']} is already your client.", "items": [old]}
    slug = (old or {}).get("slug") or (p or {}).get("client") or osm.slug(name, 30); r = store.put("company", {"name": name, "title": name, "slug": slug, "stage": "client"}, **({"id": old["id"]} if old else {"key": slug}), client=slug, by="owner", source="said")
    for l in store.find("lead", scope="real", company=r["id"], limit=1): store.put("lead", {"stage": "won"}, id=l["id"], by="owner")
    if person or p: p = store.put("contact", {"name": person or p["name"], "company": name}, **({"id": p["id"]} if p else {"key": person.lower()}), client=slug, by="owner"); store.link(p["id"], r["id"], "works at")
    j = store.put("project", {"title": name, "alias": name.lower(), "status": "active"}, key=f"client:{slug}", client=slug, by="owner") if not store.find("project", client=slug, limit=1) else None
    return {"say": f"{name} is your client now" + (f", with {p['name']}" if p else "") + (", and has a project" if j else "") + "." + ("" if p else f" Who do you talk to there? Say: add, the name, from {name} to my contacts."), "items": [x for x in (r, p, j) if x], "company": r}
@tool("wish_note", "Write down what a client asked for: a task with who wants it", AG, "write", {"who": T, "what": T}, need=["who", "what"])
def wish_note(ctx, who, what):
    c = context.one("contact", who, "who"); t = store.put("task", {"title": f"{c['name']}: {what.strip(' .')}", "status": "open", "due": "", "why": f"{c['name']} asked for it", "room": "agency"}, key=f"wish:{c['id']}:{what.lower()[:80]}", client=c["client"], by="owner", source="said"); store.link(t["id"], c["id"], "asked by"); P = store.find("project", client=c["client"], limit=1) if c["client"] else []
    return {"say": f"On your list: {c['name']} wants {what.strip(' .')}." + (f" Filed with {P[0]['title']}." if P else "") + " Is it inside what was agreed? Say: is that in the scope.", "task": t, "items": [t]}


# ------------------------------------------------------------------ him
@tool("done_log", "Write down something you did, with its number, and what it adds up to this week", ME, "write", {"n": {"type": "number", "minimum": 0}, "unit": T, "verb": T}, need=["n", "verb"])
def done_log(ctx, n, verb, unit=""):
    k = {"ran": "run", "walked": "walk", "swam": "swim", "biked": "bike", "cycled": "bike", "read": "read", "slept": "sleep", "drank": "drink", "wrote": "write", "did": unit or "do", "made": unit or "make"}.get(verb.lower(), verb.lower()); unit = {"mile": "miles", "page": "pages", "hour": "hours", "minute": "minutes", "kilometer": "km", "kilometers": "km", "glass": "glasses", "call": "calls", "push-up": "push-ups", "pushups": "push-ups"}.get(unit.lower(), unit.lower())
    r = store.put("measure", {"title": f"{k}: {n:g} {unit}".strip(), "what": k, "n": n, "unit": unit, "day": dt.date.today().isoformat()}, by="owner", source="said"); mon = (dt.date.today() - dt.timedelta(dt.date.today().weekday())).isoformat(); L = [x for x in store.find("measure", what=k, unit=unit, limit=3000) if x["day"] >= mon]; h = next((h for h in store.find("habit", limit=200, status="on") if PE.W(h["title"]) & PE.W(f"{k} {verb} {unit}")), None)
    extra = " " + call("habit_log", {"habit": h["title"], "did": "did"}, ctx["agent"]).get("say", "") if h else ""
    return {"say": (f"Kept: {n:g} {unit}." if k == unit else f"Kept: {n:g} {unit}, {k}.").replace(" ,", ",") + (f" This week: {sum(x['n'] for x in L):g} {unit} in {n_(len(L), 'time')}." if len(L) > 1 else "") + extra, "items": [r], "total": sum(x["n"] for x in L)}
@tool("how_am_i", "How your week goes: what got done, your goals and habits, what is late", ME, "read", {})
def how_am_i(ctx):
    mon = time.mktime((dt.date.today() - dt.timedelta(dt.date.today().weekday())).timetuple()); now = time.time(); T_ = store.find("task", scope="real", limit=5000); done = [t for t in T_ if t.get("status") == "done" and t["at"] >= mon]; late = [t for t in T_ if (t.get("status") or "open") == "open" and t.get("due") and C.epoch(t["due"]) < now]; G = store.find("goal", limit=20, status="active"); Me = {}
    [Me.setdefault((x["what"], x["unit"]), []).append(x["n"]) for x in store.find("measure", limit=3000) if x["made"] >= mon]; H = store.find("habit", limit=20, status="on"); ms = [m for m in store.find("mission", limit=300, status="done") if (m.get("ended") or 0) >= mon]
    say = f"This week: {n_(len(done), 'task')} done" + (f", {n_(len(ms), 'job')} finished by me" if ms else "") + (f", {n_(len(late), 'thing')} late ({join([t['title'] for t in late[:2]])})" if late else ", nothing late") + "." + ("".join(f" {g['title']}: " + (f"{g['done']:g} of {g['number']:g}" if g.get("number") else "running") + "." for g in G[:3]))
    say += (" You logged " + join([f"{sum(v):g} {u} ({w})" for (w, u), v in list(Me.items())[:3]]) + "." if Me else "") + (" " + call("habit_show", {}, ctx["agent"]).get("say", "") if H else "")
    return {"say": say, "items": [*late[:4], *G[:3]], "done": len(done), "late": len(late)}
@tool("break_at", "Remind you to take a break", PLAN, "write", {"when": T}, need=["when"])
def break_at(ctx, when): return call("task_add", {"title": "Take a break", "due": when, "ring": when}, ctx["agent"])


# ------------------------------------------------------------------ the running job, the last answer, the last thing
def last_thing():
    """the newest thing of his that he and JARVIS just talked about or made"""
    for i in context.talk()["things"]:
        r = context.record(i)
        if r and not r["gone"] and r["kind"] not in ("project", "company", "contact", "mission", "chat"): return r
    return None
@tool("how_long", "How long the running job still needs, from how long its steps took before", ME, "read", {})
def how_long(ctx):
    L = [m for m in store.find("mission", limit=200) if m["status"] in ("queued", "running", "waiting")]
    if not L: return {"say": "Nothing is running right now, so there is nothing to wait for.", "items": []}
    m = L[0]; n, new = plans.left(m); todo = [s for s in m["steps"] if s["status"] in ("todo", "running", "waiting")]; wait = next((s for s in todo if s["status"] == "waiting"), None)
    return {"say": f"{m['title']}: " + (f"it waits for you at \"{wait['say'] or wait['tool']}\"." if wait else f"about {clock.length(max(1, round(n / 60)))} more." if n is not None else f"{n_(len(todo), 'step')} to go. I have not done \"{new[0]['say'] or new[0]['tool']}\" before, so I cannot say how long."), "items": [m]}
@tool("hurry", "Put the job you mean before the others", ME, "write", {})
def hurry(ctx):
    L = [m for m in store.find("mission", limit=200) if m["status"] in ("queued", "running", "waiting")]
    if not L: return {"say": "Nothing is running that I could speed up. Tell me what you want first."}
    m = L[0]; wait = next((s for s in m["steps"] if s["status"] == "waiting"), None); store.put("mission", {"urgent": True}, id=m["id"], by="owner", keep=False)
    return {"say": f"{m['title']} waits for you, not for me: \"{wait['say'] or wait['tool']}\"." if wait else f"{m['title']} goes first now. " + how_long(ctx)["say"].split(": ", 1)[-1], "items": [m]}
@tool("read_out", "Read the last answer or the thing in front of you aloud", ME, "read", {})
def read_out(ctx):
    from . import search as S
    r = last_thing(); C_ = [c for c in store.find("chat", limit=10) if c.get("say")]; t = S.body(r).strip() if r and S.body(r).strip() else C_[0]["say"] if C_ else ""
    if not t: raise Refused("There is nothing to read yet.", "bad_input")
    return {"say": (f"{missions.name(r)}. " if r and t == S.body(r).strip() and not t.startswith(missions.name(r)[:30]) else "") + t[:4000] + (" That is the first part." if len(t) > 4000 else ""), "aloud": True, "items": [r] if r else []}
@tool("put_that_away", "Put the last note, task or draft away; it can come back", ME, "write", {"kind": T})
def put_that_away(ctx, kind=""):
    k = {"reminder": "task", "appointment": "event", "meeting": "event", "email": "draft", "mail": "draft", "message": "draft", "one": "", "thing": ""}.get(kind.lower(), kind.lower()); r = next((x for i in context.talk()["things"] if (x := context.record(i)) and not x["gone"] and (x["kind"] == k if k else x["kind"] in ("note", "task", "draft", "event", "memory", "brief", "list"))), None)
    if not r: raise Refused(f"Which {kind or 'one'}? Say its name.", "bad_input")
    if r["kind"] == "event" and r.get("source") and "calendar" in str(r["source"]): raise Refused(f"{r['title']} is in your calendar. Taking it out there stays with you.", "bad_input")
    store.drop(r["id"]); return {"say": f"Put away: {missions.name(r)}. Say undo and it is back.", "id": r["id"]}
@tool("print_it", "Make the thing in front of you a page and open it, ready for you to print", M, "write", {}, ready=hands.ready)
def print_it(ctx):
    import html
    from . import search as S
    r = last_thing()
    if not r or not S.body(r).strip(): raise Refused("What should I print? Open it first.", "bad_input")
    d = store.home() / "print"; d.mkdir(exist_ok=True); f = d / (re.sub(r"[^\w-]+", "-", missions.name(r).lower())[:50].strip("-") + ".html")
    f.write_text(f"<!doctype html><meta charset=utf-8><title>{html.escape(missions.name(r))}</title><style>body{{font:16px/1.5 -apple-system,Helvetica,Arial,sans-serif;max-width:42em;margin:3em auto;color:#111}}pre{{white-space:pre-wrap;font:inherit}}</style><h1>{html.escape(missions.name(r))}</h1><pre>{html.escape(S.body(r))}</pre>", encoding="utf-8"); hands.H.open(f)
    return {"say": f"{missions.name(r)} is open as a page. Press Command and P to print it.", "file": str(f), "items": [r]}
@tool("wifi", "Turn the Mac's Wi-Fi on or off", M, "write", {"on": {"type": "string", "enum": ["on", "off"]}}, need=["on"], ready=hands.ready)
def wifi(ctx, on):
    now = hands.H.wifi(on == "on")
    if now is None: raise Refused("I found no Wi-Fi on this Mac.", "not_ready")
    return {"say": f"Wi-Fi is {'on' if now else 'off'}." + ("" if now else " Your phone cannot reach me until it is on again."), "on": now}
@tool("brightness", "Make the screen brighter or darker", M, "write", {"to": T}, need=["to"], ready=hands.ready)
def brightness(ctx, to):
    t = to.lower(); n = {"half": 8, "max": 16, "full": 16, "maximum": 16, "min": 1, "minimum": 1, "low": 4, "high": 13}.get(t) or (max(1, min(16, round(int(re.sub(r"\D", "", t)[:4]) / 100 * 16))) if re.search(r"\d", t) else None); by = {"up": 3, "brighter": 3, "down": -3, "darker": -3, "dimmer": -3}.get(t)
    if n is None and by is None: raise Refused("How bright? Say half, 80 percent, brighter or darker.", "bad_input")
    hands.H.brightness(n, by); return {"say": f"Screen at about {round(n / 16 * 100)} percent." if n else "Brighter." if by > 0 else "Darker."}
@tool("music_find", "Play a playlist, an artist, a song or a kind of music from your own library", M, "write", {"what": T}, need=["what"], ready=hands.ready)
def music_find(ctx, what):
    r = hands.H.play(what)
    if not r: raise Refused(f"I found no {what} in the Music app's library on this Mac. Open Music or Spotify and start it there; then I can pause, skip and change the volume.", "not_ready")
    return {"say": f"Playing {r}.", "playing": r}


D_ = r"(?P<day>today|tonight|tomorrow|right now|now|outside|(?:on |this |next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|this weekend)"; IN = r"(?: (?:in|for|at) (?P<place>(?!the\b)[a-z][\w .,'-]+?))?"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"(?:what(?:'s| is|s| will)|how(?:'s| is|s)|tell me|show me|check|give me)? ?(?:the )?(?:weather|forecast)(?: be)?(?: like)?(?: (?:going to be|look|looking))?(?: like)?{IN}(?: {D_})?(?: (?:in|for|at) (?P<place2>(?!the\b)[a-z][\w .,'-]+?))?", "weather", {}),
    (rf"(?:do|will|should) i (?:need|take|bring|want)(?: an?| my)? (?:umbrella|rain ?coat|rain jacket)(?: {D_})?{IN}", "weather", {"umbrella": True}),
    (rf"(?:is it|will it|is it going to|does it|will there be)(?: be)? ?(?:rain(?:ing|y)?|snow(?:ing|y)?|cold|hot|warm|sunny|windy|wet)(?: {D_})?{IN}(?: (?P<day2>today|tomorrow|tonight))?", "weather", {}),
    (rf"how (?:cold|warm|hot) (?:is it|will it be|is it going to be)(?: {D_})?{IN}", "weather", {}),
    (r"(?:so )?what (?:needs|wants|requires) (?:my|our) attention(?: (?:right now|now|today|first|most))?|(?:does |is there )?anything (?:that )?(?:needs? (?:me|my attention)|i (?:need|have) to (?:know|do|look at|decide))(?: (?:right now|now|today))?|what(?:'s| is) (?:waiting (?:for|on) me|urgent)(?: (?:right now|now|today))?|what do i (?:need|have) to (?:know|look at|decide)(?: (?:now|today))?", "attention", {}),
    (r"(?:which|what) clients? (?:need|needs|want|wants) (?:my |some )?(?:attention|me|help|something)(?: today| now| most)?|who needs (?:me|my attention)(?: today| now)?|(?:(?:is )?any(?:one|body)|who(?:'s| is)) waiting (?:for|on) me", "clients_attention", {}),
    (r"(?:which|what) (?:leads?|businesses|prospects) (?:should|do|can) i (?:have to |need to )?call(?: today| now| next| first)?|(?:who|show me who) to (?:cold ?)?call(?: today)?|(?:give|show) me (?:my |the |a |today'?s )?call list", "leads_call", {}),
    (r"(?:call|ring|dial) (?:the |my )?next (?:lead|prospect|business|one on the list)|(?:who is|who's) (?:the )?next (?:lead|to call)", "leads_call", {"next": True}),
    (r"(?:set|make|add|create)(?: me)? (?:a |the |my )?(?:new )?goal(?: (?:to|of|for))?:? (?P<goal>.+)|i want to (?P<goal2>(?:save|earn|make|lose|read|run|write|win|get) .*?\d.*)", "goal_set", {}),
    (r"i (?P<verb>ran|walked|swam|biked|cycled|read|slept|drank|wrote|did|made) (?:for )?(?P<n>\d+(?:\.\d+)?) (?P<unit>miles?|km|kilometers?|pages?|hours?|minutes?|steps?|glasses|glass|push-?ups?|sit-?ups?|calls?|words?|laps?)(?: (?:today|this morning|tonight|of \w+|last night|just now))*", "done_log", {}),
    (r"how am i doing(?: (?:this week|today|so far|overall))?|how(?:'s| is) my week(?: going)?|how did i do(?: (?:this week|today))?", "how_am_i", {}),
    (r"(?:give me|i (?:want|need)|remind me (?:to take|of)|take) (?:a |my )?break (?P<when>(?:in|at) .+)", "break_at", {}),
    (r"how (?:much )?long(?:er)?(?: (?:will|does|is) (?:it|that|this)(?: still)?(?: (?:take|need|going to take))?| to go)?|(?:are you|is it) (?:done|finished|ready)(?: yet)?|when (?:will|is) (?:it|that) (?:be )?(?:done|finished|ready)", "how_long", {}),
    (r"hurry(?: up)?(?: please)?|(?:go )?faster(?: please)?|speed (?:it )?up|this is urgent", "hurry", {}),
    (r"(?:read|say) (?:it|that|this|the answer|the (?:note|brief|draft|text))(?: (?:out loud|aloud|out|to me|again))+|read (?:it|that|this) ?(?:please)?", "read_out", {}),
    (r"(?:delete|remove|erase|get rid of|throw away|put away|trash) (?:that|this|it|the last)(?: (?P<kind>note|task|reminder|draft|mail|e?mail|message|appointment|meeting|one|thing|memory|brief))?", "put_that_away", {}),
    (r"print (?:it|that|this|this out|the (?:note|brief|draft|invoice|report|page))(?: out)?(?: please)?", "print_it", {}),
    (r"(?:turn|switch|put) (?P<on>on|off) (?:the |my )?wi-?fi|(?:turn|switch) (?:the |my )?wi-?fi (?P<on2>on|off)|wi-?fi (?P<on3>on|off)", "wifi", {}),
    (r"(?:set|turn|put|make) (?:the |my )?(?:screen )?brightness (?:to |at )?(?P<to>half|full|max(?:imum)?|min(?:imum)?|low|high|up|down|\d+ ?(?:%|percent)?)|(?:make )?(?:the |my )?screen (?P<to2>brighter|darker|dimmer)|(?:brightness) (?P<to3>up|down)|(?:make (?:the|my) screen |a bit )(?P<to4>brighter|darker|dimmer)", "brightness", {}),
    (r"(?:play|put on)(?: me)?(?: some| my)? (?P<what>(?!the video|video|back|it\b|that\b|this\b|every|all the)[\w '&-]+?)(?: (?:music|playlist|songs?))?(?: please)?", "music_find", {}),
    (r"what(?:'s| is|s) (?:new|up|happening|going on) (?:with|at) friday|what does friday say|ask friday(?: what'?s new)?", "friday_brief", {}),
    (r"what(?:'s| is|s) (?:new|up|happening|going on) (?:with|at) edith|what does edith say", "edith_today", {}),
)]
_new = [x for x in _new if not any(x[0].pattern == y[0].pattern for y in E.SAY)]; E.SAY[:0] = [x for x in _new if x[1] == "leads_call"]; E.SAY.extend(x for x in _new if x[1] != "leads_call")
def wanted(text):
    """"Maya Lund wants a new logo": only when the one who wants is on file"""
    m = re.fullmatch(r"(?P<who>[A-Z][\w'-]+(?: [A-Z][\w'-]+)?) (?:wants|needs|would like|asked for|asks for|is asking for) (?P<what>(?!to know\b|me\b|us\b).{4,200}?)[.!]?", " ".join(text.split()))
    if not m or not any(m["who"].lower() in (str(c.get("name")).lower(), str(c.get("name")).lower().split(" ")[0]) for c in store.find("contact", scope="real", limit=5000)): return None
    return "wish_note", {"who": m["who"], "what": m["what"]}
tools.LATE[:] = [f for f in tools.LATE if f.__name__ != "wanted"] + [wanted]


# ------------------------------------------------------------------ what needs him, from everywhere, and what could not be looked at
@tool("attention", "What needs your attention: calendar, tasks, FRIDAY's alerts and EDITH's work together, each with its source; what could not be read is named", PLAN, "read", {})
def attention(ctx):
    from . import tools_accounts as A, tools_org as O
    now = time.time(); I = O.inbox(); mark = lambda i: "FRIDAY" if i["kind"] == "incident" or i["room"] == "trading" else "EDITH" if i["room"] == "agency" and i["kind"] != "task" else "Yes or no" if i["kind"] == "approval" else "Calendar" if i["kind"] == "event" else "Tasks"; R, gaps = [], []
    for i in I:
        if i["kind"] == "event" or not i["today"] and not i["late"] and not (i["due"] and C.epoch(i["due"]) < now + 2 * DAY): continue
        late = i.get("late"); R.append((0 if i["kind"] == "approval" else 1 if late else 2 if i["kind"] == "incident" else 3 if i["today"] else 6, {"id": i["id"], "kind": i["kind"], "title": i["title"], "source": mark(i), "why": "waits for your yes" if i["kind"] == "approval" else f"was due {i['when']}" if late else "is still open" if i["kind"] == "incident" else "is ready for you" if i["kind"] == "draft" else f"due {i['when']}" if i["when"] else i["next"], "owner": i["owner"], "open": i["open"]}))
    tied = {x["id"]: store.get(x["id"]) or {} for _, x in R}; ofs = " ".join(f"{i} {r.get('source')}" for i, r in tied.items()); asks = " ".join(str(tied[x["id"]].get("mission")) for _, x in R if x["kind"] == "approval")
    for t in sorted(store.find("thread", scope="real", state="needs you", limit=5000), key=lambda t: t["last"]["at"])[:50]:
        if t["id"] not in ofs: R.append((2, {"id": t["id"], "kind": "thread", "title": t["title"], "source": "EDITH" if "agency" in str(t.get("box") or "agency") else "Mail", "why": f"{t['msgs'][-1].get('name') or t['msgs'][-1].get('from') or 'somebody'} waits for an answer", "owner": "you", "open": ""}))
    for m in store.find("mission", scope="real", status="waiting", limit=50): s = next((s for s in m["steps"] if s["status"] == "waiting"), {}); R.append((1, {"id": m["id"], "kind": "mission", "title": m["title"], "source": m["agent"].upper(), "why": f"stands still at \"{s.get('say') or s.get('tool') or 'a step'}\" until you answer", "owner": "you", "open": ""})) if m["id"] not in asks else None
    try: note = A._need_calendar(); E_ = [e for e in A.between(dt.datetime.now().astimezone(), dt.datetime.now().astimezone() + dt.timedelta(hours=12)) if not e["day"]]; gaps += [note.strip()] if note else []
    except Refused: E_ = []; gaps.append("No calendar is connected, so I do not know your appointments.")
    for a, b in zip(E_, E_[1:]):
        if b["at"] < (C.epoch(a["end"]) or a["at"]): R.append((1, {"id": b["id"], "kind": "event", "title": f"{a['title']} and {b['title']}", "source": "Calendar", "why": "are at the same time", "owner": "you", "open": ""}))
    for e in E_[:1]: R.append((2 if e["at"] < now + 2 * 3600 else 5, {"id": e["id"], "kind": "event", "title": e["title"], "source": "Calendar", "why": f"starts {clock.say(e['at'])}", "owner": "you", "open": ""}))
    if not store.find("thread", limit=1) and not any(r["id"].startswith("gmail") and r["state"] == "verified" for r in C.rows()): gaps.append("No mailbox is read here, so unanswered mail is not in this.")
    if not store.find("trade_event", limit=1) and not store.find("incident", limit=1): gaps.append("FRIDAY has no trading record yet.")
    gaps += [f"{r['name']} could not be read: {r['why'].rstrip('.')}." for r in C.rows() if r["state"] in ("expired", "error")][:2]
    L = [x for _, x in sorted(R, key=lambda y: y[0])]; by = {}; [by.setdefault(x["source"], []).append(x["title"]) for x in L]
    return {"say": (f"{n_(len(L), 'thing needs', 'things need')} you. " + " ".join(f"{i}. {x['title']}: {x['why']} ({x['source']})." for i, x in enumerate(L[:4], 1)) + (f" And {len(L) - 4} more." if len(L) > 4 else "") if L else "Nothing needs you right now, as far as I can see.") + "".join(f" {g}" for g in gaps), "needs": L, "from": by, "gaps": gaps, "items": [r for x in L[:12] if (r := store.get(x["id"]))], "rows": [[x["source"], x["title"], x["why"]] for x in L[:12]]}
