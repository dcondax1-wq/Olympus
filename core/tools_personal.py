"""His own projects: a trip day by day, what to pack, the things at home and their warranties, a gift, learning something, habits, a family dinner, a party, a renewal, the year in review.
Everything stands on what he said, his calendar, his mail and his folder. A price, an opening time or a forecast is never made up: when it is missing, the answer says so. Nothing is booked, bought or sent."""
import collections, datetime as dt, json, re, time, zoneinfo
from . import connections as C, context, missions, search as S, store, tools, tools_accounts as A, tools_docs as T_, tools_life as L_, web, when as clock
from .tools import Refused, tool
from .tools_life import cap, day_, iso9, join, n_, put_task

T, I = {"type": "string"}, lambda a, b: {"type": "integer", "minimum": a, "maximum": b}
PLAN, ME = "Planning", "Missions and memory"; DAY = 86400; NUMS = "one|two|three|four|five|six|seven|eight|nine|ten|\\d+"
num = lambda s: clock.NUM.get(str(s).lower(), 0) or int(re.sub(r"\D", "", str(s)) or 0)
ask = lambda say, slot, want="text", **args: Refused(say, "which", slot=slot, want=want, args={k: v for k, v in args.items() if v not in (None, "")})
usd = lambda x: f"${x:,.0f}" if x == int(x) else f"${x:,.2f}"
day = lambda d: day_(C.epoch(str(d)[:10]))
W = lambda s: {L_.sing(w) for w in context.words(str(s)) if len(w) > 2}
lines = lambda s: [x for l in (s or "").split("\n") for x in re.split(r"(?<=[.!?])\s+(?=[A-Z])", l.strip()) if x.strip()]
def split(s): return [x.strip(" .") for x in re.split(r";|\n|,(?! ?(?:bought|for \$|serial|in the))| and (?=[a-z]+ )", s or "") if x.strip(" .")]
def words_of(r):
    """the words in a record or in the file it stands for"""
    if r["kind"] == "file" and r.get("path") and not r.get("text"):
        try: return T_.text(T_.take(r))
        except (Refused, OSError): return ""
    return S.body(r) or (T_.text(r) if r["kind"] == "doc" else "")
def files(): return store.find("file", scope="real", limit=5000)
PIC = re.compile(r"\.(?:jpe?g|png|heic|webp)$", re.I)
def pointed(q, kinds, noun=""):
    """what "these notes" are: what the last answer held, or the newest whose words fit"""
    w = W(q) - W(noun); L = [r for t in context.talk()["things"] if (r := store.get(t.get("id") or "")) and not r["gone"] and r["kind"] in kinds]
    if L and not w: return L
    return [r for k in kinds for r in store.find(k, scope="real", limit=3000) if not (w or W(noun)) or (w or W(noun)) <= W(f"{missions.name(r)} {r.get('about') or ''}")]


# ------------------------------------------------------------------ a trip, day by day
AIR, HOME = 90, 180                                         # minutes: out of the airport and to the bed; at the airport before a flight
def trip(q=""):
    """the trip he means: named, or the next one"""
    w = W(q) - {"trip", "travel", "this", "next"}; L = sorted([t for t in store.find("trip", limit=100) if not t.get("over") and t["go"] + (t.get("nights") or 0) * DAY > A._now().timestamp() - DAY and (not w or w <= W(t["title"]))], key=lambda t: t["go"])
    if not L: raise Refused("I know no trip yet. Say, for example: plan a three-day trip to Lisbon.", "bad_input")
    return L[0]
def zone(place): return zoneinfo.ZoneInfo(L_.zone_of(place)) if place and L_.zone_of(place) else dt.datetime.now().astimezone().tzinfo
def days_make(t):
    """the itinerary: what stands in his calendar with half an hour of way around it, and in the free halves of a day something that is surely open"""
    z = zone(t["place"]); first = dt.date.fromisoformat(t["first"]); n = t["nights"] + 1; came = dt.datetime.fromisoformat(t["arrive"]) if t.get("arrive") else None; back = dt.datetime.fromisoformat(t["leave"]) if t.get("leave") else None; out, seen = [], set()
    try: P = L_.places(t["place"])
    except (Refused, OSError): P = None
    for i in range(n):
        d = first + dt.timedelta(i); at = lambda h, m=0: dt.datetime.combine(d, dt.time(h, m), z); X = []
        lo, hi = at(9), at(21)
        if i == 0 and came: X += [{"at": came.isoformat(), "to": (came + dt.timedelta(minutes=AIR)).isoformat(), "what": "Arrive, and time to reach the place you stay", "type": "buffer"}]; lo = max(lo, came + dt.timedelta(minutes=AIR))
        if i == n - 1 and back: X += [{"at": (back - dt.timedelta(minutes=HOME)).isoformat(), "to": back.isoformat(), "what": "Leave for the way back", "type": "buffer"}]; hi = min(hi, back - dt.timedelta(minutes=HOME))
        E = [e for e in A.between(at(0), at(0) + dt.timedelta(1)) if e["busy"] and not e["day"] and e["id"] not in (t.get("event"), t.get("event_back"))]
        X += [{"at": e["start"], "to": e["end"], "what": e["title"], "type": "fixed", "id": e["id"], "buffer": 30} for e in E]
        if i == 0 and not came: out.append({"day": str(d), "items": X, "open": "When you arrive is not known, so I planned nothing for this day."}); continue
        for a, b in ((at(10), at(13)), (at(14), at(18))):
            a, b = max(a, lo), min(b, hi)
            if (b - a).total_seconds() < 5400 or any(e["at"] - 1800 < b.timestamp() and C.epoch(e["end"]) + 1800 > a.timestamp() for e in E): continue
            p = next((p for p in P or [] if p["name"] not in seen and any(x <= f"{a:%H:%M}" and y >= f"{a + dt.timedelta(minutes=90):%H:%M}" for x, y in L_.hours(p["hours"], d) or [])), None); p and seen.add(p["name"])
            X.append({"at": a.isoformat(), "to": b.isoformat(), "what": p["name"] if p else "Free", "type": "idea" if p else "free", **({"hours": p["hours"], "checked": p["checked"]} if p else {})})
        out.append({"day": str(d), "items": sorted(X, key=lambda x: C.epoch(x["at"])), "open": "I do not know when you go back, so check this day." if i == n - 1 and not back else ""})
    return out, P is None
def trip_say(t, more=""):
    z = zone(t["place"]); hm = lambda s: store.nice(dt.datetime.fromtimestamp(C.epoch(s), z), "%I:%M %p")
    return f"{t['title']}, {day(t['days'][0]['day'])} to {day(t['days'][-1]['day'])}, hours of {t['place']}. " + " ".join(f"{day(d['day']).split(',')[0]}: " + ("; ".join(f"{hm(x['at'])} {x['what']}" for x in d["items"]) + ". " if d["items"] else "") + d["open"] for d in t["days"]).strip() + more
@tool("trip_days", "Plan a trip day by day: when you arrive, what is fixed, time for the way, and what is surely open", PLAN, "write", {"days": T, "place": T, "when": T}, need=["days"],
      hear=[rf"^plan (?:me )?(?:a|an|my|the|our) (?P<days>{NUMS})[- ]days? trip(?: to (?P<place>[A-Z][\w .'-]*?))?(?:,? (?P<when>(?:on|from|starting|next|this|in|arriving) .+?))?$"])
def trip_days(ctx, days, place="", when=""):
    n = num(days); now = A._now()
    if not 1 <= n <= 30: raise Refused("I plan trips of one to thirty days.", "bad_input")
    if not place: raise ask(f"Where do the {n_(n, 'day')} go?", "place", days=days, when=when)
    place = place.strip().title(); near = re.compile(rf"\b{re.escape(place.lower())}\b"); F = [e for e in A.between(now, now + dt.timedelta(180)) if near.search(f"{e['title']} {e.get('place') or ''}".lower()) and re.search(r"flight|fly|train|\b[A-Z]{2} ?\d{2,4}\b", e["title"])]; w = clock.at(re.sub(r"^(?:on|from|starting|arriving(?: on)?|in) ", "", when)) if when else None
    if not w and not F: raise ask(f"When do you arrive in {place}? A day is enough; with the hour I can plan the first day too.", "when", "time", days=days, place=place)
    z = zone(place); e = F[0] if F else None; came = dt.datetime.fromtimestamp(C.epoch(e["end"]), z) if e and not e["day"] else None if w.day else w.start.replace(tzinfo=z) if w.start.tzinfo is None or place else w.start; first = came.date() if came else w.start.date() if w else dt.date.fromtimestamp(e["at"]); home = next((x for x in F[1:] if dt.date.fromtimestamp(x["at"]) >= first), None)
    t = store.put("trip", {"title": f"Trip to {place}", "place": place, "event": e and e["id"], "event_back": home and home["id"], "go": e["at"] if e else dt.datetime.combine(first, dt.time(9)).timestamp(), "first": str(first), "arrive": came.isoformat() if came else "", "leave": dt.datetime.fromtimestamp(home["at"], z).isoformat() if home and not home["day"] else "", "nights": n - 1, "guess": False, "status": "proposed"}, key=f"trip:{place.lower()}:{first}", by="owner", source=e["id"] if e else "said")
    D, blind = days_make(t); t = store.put("trip", {"days": D}, id=t["id"], by=ctx["agent"])
    return {"say": trip_say(t, (" The map did not answer, so the free halves are still free." if blind else " Opening times are from OpenStreetMap; look at the place's own page.") + " It is a proposal: nothing is booked."), "trip": t, "days": D, "sure": bool(came), "items": [t]}
@tool("trip_shift", "A flight moved: put the itinerary right and say what it now runs into", PLAN, "write", {"by": T, "way": T, "at": T}, hear=[rf"^(?:my |the )?(?:flight|train) (?:(?:was |got |has been |is )?(?:moved|delayed|shifted|postponed|changed|late)|leaves|moves)(?: by)? (?P<by>(?:an?|half an|{NUMS})(?: and a half)?[ -]?(?:hours?|minutes?|min|h))(?: (?P<way>later|earlier|forward|back|late))?$"])
def trip_shift(ctx, by, way=""):
    n = clock.minutes(by)
    if not n: raise ask("By how much did it move?", "by")
    t = trip(); early = way == "earlier"; k = dt.timedelta(minutes=-n if early else n); z = zone(t.get("place") or ""); e = store.get(t.get("event") or "")
    if not t.get("arrive"): raise ask(f"I do not know when you arrive for {t['title'].lower()}. What is the new time?", "when", "time", days=t["nights"] + 1, place=t.get("place") or "")
    came = dt.datetime.fromisoformat(t["arrive"]) + k; go = t["go"] + k.total_seconds() if e else t["go"]; t = store.put("trip", {"arrive": came.isoformat(), "first": str(came.date()), "moved": round(k.total_seconds() / 60)}, id=t["id"], by=ctx["agent"]); D, _ = days_make(t); t = store.put("trip", {"days": D}, id=t["id"], by=ctx["agent"])
    here = dt.datetime.now().astimezone().tzinfo; X = [x for x in A.between(dt.datetime.fromtimestamp(go - 7200, here), came + dt.timedelta(minutes=AIR)) if x["busy"] and not x["day"] and x["id"] != t.get("event")]
    def hour(x):
        s = {f"{store.nice(dt.datetime.fromtimestamp(x['at'], q), '%I:%M %p')} in {p}" for p, q in ((t["place"], z), (x["tz"].split("/")[-1].replace("_", " "), zoneinfo.ZoneInfo(x["tz"])) if x.get("tz") else (t["place"], z))}; return " = ".join(sorted(s))
    return {"say": f"{t['title']}: you now arrive {store.nice(came, '%I:%M %p')} on {day(came.date())}." + ("" if way else " I took it as later; say \"my flight moved two hours earlier\" if not.") + (" That runs into " + "; ".join(f"{x['title']}, {hour(x)}" for x in X) + ". Nothing is moved there: say if you want a message about it." if X else " It runs into nothing in your calendar.") + (f" Your calendar still has the old flight time." if e and abs(C.epoch(e["end"]) - came.timestamp()) > 60 else ""), "trip": t, "days": D, "conflicts": [{"id": x["id"], "title": x["title"], "hour": hour(x)} for x in X], "items": [t]}
RES = re.compile(r"\b(?:reservation|booking|booked|confirmation|confirmed|ticket|itinerary|hotel|check-?in|boarding|rental)\b", re.I); GONE = re.compile(r"\b(?:cancel(?:l?ed|l?ation)|refunded|no longer valid)\b", re.I)
@tool("trip_info", "Everything about a trip in one place: when you leave, reservations, tickets, and what was canceled", PLAN, "write", {"place": T}, hear=[r"^(?:gather|collect|get|show)(?: me)? (?:all )?(?:my |the )?(?:trip|travel) (?:information|info|documents|details|papers)(?: for (?P<place>[\w .'-]+?))?$"])
def trip_info(ctx, place=""):
    t = trip(place); p = W(t.get("place") or t["title"]) - {"trip"}; lo, hi = t["go"] - DAY, t["go"] + (t["nights"] + 1) * DAY; ok, off = [], []
    for r in [*store.find("event", scope="real", limit=5000), *store.find("thread", scope="real", limit=3000), *files()]:
        text = f"{missions.name(r)} {r.get('subject') or ''} {r.get('place') or ''}\n{words_of(r)}"
        if r["id"] == t.get("event") or not (p & W(text) and (r["kind"] == "event" and lo <= C.epoch(r.get("start") or "1970-01-01") <= hi or RES.search(text))): continue
        last = (r.get("msgs") or [{}])[-1].get("text", "") if r["kind"] == "thread" else text; (off if r.get("status") == "cancelled" or GONE.search(last) else ok).append(r)
    dead = {w for r in off for w in W(missions.name(r)) - p}; late = [r for r in ok if dead and len(dead & W(missions.name(r))) >= 2]; ok = [r for r in ok if r not in late]; [store.link(t["id"], r["id"], "booking") for r in ok]; f = store.get(t.get("event") or "")
    if f and (f.get("status") == "cancelled" or f["gone"]): off.append(f); f = None
    t = store.put("trip", {"bookings": [r["id"] for r in ok], "canceled": [r["id"] for r in off]}, id=t["id"], by=ctx["agent"]); name = lambda r: f"{missions.name(r)} ({ {'event': 'calendar', 'thread': 'mail', 'file': 'file'}[r['kind']]})"
    return {"say": f"{t['title']}: " + (f"you leave {clock.say(C.epoch(f['start']))} ({f['title']}). " if f else "no departure on file. ") + (f"{n_(len(ok), 'reservation')}: {join([name(r) for r in ok])}." if ok else "I found no reservation for it.") + (f" Canceled, so not in the list: {join([name(r) for r in off])}." if off else "") + (f" Check {join([name(r) for r in late])}: it may belong to what was canceled." if late else ""), "trip": t, "items": ok, "canceled": [r["id"] for r in off], "check": [r["id"] for r in late]}
def forecast(place, first, n):
    """rain and degrees for the days of a trip, or None when they are too far away or nobody answers. One question to Open-Meteo with the place's coordinates. Replaced in tests"""
    from agency import osm
    if (first - dt.date.today()).days + n > 15: return None
    try: g = osm.geocode(place); r = json.loads(web.get(f"https://api.open-meteo.com/v1/forecast?latitude={g['lat']:.2f}&longitude={g['lon']:.2f}&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max&temperature_unit=fahrenheit&timezone=auto&start_date={first}&end_date={first + dt.timedelta(n - 1)}")["body"])["daily"]; return {"high": max(r["temperature_2m_max"]), "low": min(r["temperature_2m_min"]), "rain": max(r["precipitation_probability_max"])}
    except (osm.SourceError, Refused, OSError, KeyError, ValueError, TypeError): return None
FOR = [(r"\bmeeting|client|conference|interview|call\b", "clothes for the meeting, laptop and its charger"), (r"\bbeach|swim|pool|surf\b", "swimwear and sunscreen"), (r"\bhik|trail|walk|mountain", "walking shoes"), (r"\bdinner|theat|opera|wedding", "one good outfit"), (r"\bgym|run|yoga|match|game\b", "sports clothes")]
@tool("trip_pack", "A packing list from the itinerary, the weather and what you always take", PLAN, "write", {"place": T}, hear=[r"^what (?:should|do) i (?:need to )?(?:pack|take|bring)(?: (?:for|on|to) (?:this|the|my) (?:next )?trip)?(?: (?:to|for) (?P<place>[\w .'-]+?))?$", r"^(?:make|write) (?:me )?(?:a |the |my )?packing list for (?:this|the|my) trip$"])
def trip_pack(ctx, place=""):
    t = trip(place); n = t["nights"] + 1; first = dt.date.fromisoformat(t.get("first") or str(dt.date.fromtimestamp(t["go"]))); R = [{"what": x, "why": "every trip"} for x in L_.PACK] + [{"what": f"clothes for {n_(n, 'day')}", "why": f"{n_(n, 'day')}"}]
    for e in {x["what"] for d in t.get("days") or [] for x in d["items"] if x["type"] in ("fixed", "idea")}: R += [{"what": g, "why": e} for p, g in FOR if re.search(p, e, re.I)]
    if (z := L_.zone_of(t.get("place") or "")) and not z.startswith("America"): R.append({"what": "plug adapter", "why": "other sockets there"})
    for m in store.find("memory", scope="real", limit=3000):
        if m.get("state", "now") == "now" and (x := re.search(r"\b(?:i )?(?:always |never forget to )?(?:pack|take|bring|travel with) (?:my |a |an |the )?(.+?)(?: (?:on|for|when) .+)?[.!]?$", m.get("text") or m.get("title") or "", re.I)): R.append({"what": x[1], "why": "you told me"})
    f = forecast(t.get("place") or "", first, n)
    if f: R += [{"what": w, "why": f"{f['low']:.0f} to {f['high']:.0f} °F, rain {f['rain']:.0f}%"} for c, w in ((f["rain"] >= 40, "rain jacket"), (f["low"] < 45, "warm coat"), (f["high"] >= 80, "light clothes and a hat")) if c]
    else: R.append({"what": "one warm layer and a light rain jacket", "why": "no forecast yet"})
    R = [{**x, "done": False} for x in {x["what"].lower(): x for x in R}.values()]; r = store.put("list", {"title": f"Packing: {t['title'][8:]}", "rows": R, "status": "open", "of": t["id"], "forecast": bool(f)}, key=f"pack:{t['id']}", by=ctx["agent"], source=t["id"]); store.link(r["id"], t["id"], "about")
    if not f: put_task(f"Look at the weather in {t.get('place') or 'the place'} again and finish packing", iso9(max(dt.date.today(), first - dt.timedelta(3))), t["title"], f"weather:{t['id']}", of=t["id"])
    return {"say": f"For {t['title'][:1].lower() + t['title'][1:]}, {n_(n, 'day')}: {', '.join(x['what'] for x in R)}." + (f" The forecast says {f['low']:.0f} to {f['high']:.0f} °F and up to {f['rain']:.0f}% rain." if f else f" I have no forecast for those days, so I packed for both; it is on your list to look again three days before."), "rows": R, "forecast": f, "list": r["id"], "items": [r]}


# ------------------------------------------------------------------ errands
def shop(name, town):
    """one shop from the open map: {name, area, hours, checked} or None. Replaced in tests"""
    from agency import osm
    try: g = osm.geocode(town); q = re.sub(r"[^\w' &-]", "", name).replace("'", ".")[:60]; r = osm.overpass(f"[out:json][timeout:40];nwr(around:15000,{g['lat']},{g['lon']})[name~\"{q}\",i];out center tags 5;", osm.endpoint_for(g.get("country", "us")))
    except (osm.SourceError, OSError, KeyError) as e: raise Refused(f"The map did not answer: {e}", "no_connection") from None
    x = next((t for x in r.get("elements", []) if (t := x.get("tags") or {}).get("addr:street")), None); return x and {"name": x["name"], "area": x.get("addr:suburb") or x["addr:street"], "hours": x.get("opening_hours", ""), "checked": x.get("check_date:opening_hours") or x.get("check_date") or ""}
@tool("errands_sort", "Put errands together by where they are, with opening times that are on file", PLAN, "write", {"what": T, "town": T, "when": T}, hear=[r"^(?:organi[sz]e|group|sort|plan) (?:these |my |the )?errands(?: by (?:location|place|area))?(?: (?:for|on) (?P<when>[^:]+?))?(?: in (?P<town>[A-Z][^:]*?))?(?: ?: ?(?P<what>.+?))?$"])
def errands_sort(ctx, what="", town="", when=""):
    X = split(what) if what else [r["title"] for t in context.talk()["things"] if (r := store.get(t.get("id") or "")) and r["kind"] == "task"] or [t["title"] for t in L_.open_() if t.get("room") == "errands"]
    if not X: raise ask("Which errands? Name them with the place, for example: stamps at the post office, bread at Corner Bakery.", "what", town=town, when=when)
    town = town or store.meta("town") or ""
    if not town: raise ask("In which town?", "town", what="; ".join(X), when=when)
    store.meta("town", town); w = clock.at(when) if when else None; d = w.start.date() if w else dt.date.today(); h = L_.holiday(d); G, blind = collections.defaultdict(list), []
    for x in X:
        p = shop(re.split(r"\b(?:at|from|to|in) (?:the )?", x)[-1], town)
        if not p: blind.append(x); continue
        H = L_.hours(p["hours"], d); sure = H is not None and not (h and "PH" not in p["hours"]); G[p["area"]].append({"what": x, "place": p["name"], "area": p["area"], "open": H if sure else None, "sure": sure, "checked": p["checked"]})
    one = lambda s: s["what"] + (" (closed that day)" if s["open"] == [] else f" ({s['place']}, open {s['open'][0][0]} to {s['open'][-1][1]})" if s["open"] else f" ({s['place']}, hours not sure: call first)"); L = sorted(G.items(), key=lambda g: -len(g[1])); r = store.put("list", {"title": f"Errands, {day(d)}", "rows": [{**s, "done": False} for _, g in L for s in g] + [{"what": x, "place": "", "area": "", "done": False} for x in blind], "status": "open"}, key=f"errands:{d}", by=ctx["agent"])
    return {"say": (f"It is {h}: only hours that name the holiday count. " if h else "") + " ".join(f"{a}: {'; '.join(one(s) for s in g)}." for a, g in L) + (f" I could not find {join(blind)} in {town}. Tell me the shop's name." if blind else "") + (" Hours are from OpenStreetMap." if L else ""), "groups": dict(L), "not_found": blind, "holiday": h, "items": [r]}


@tool("kitchen_use", "Meals from what is in the kitchen, and the list of what is missing", PLAN, "write", {"have": T}, hear=[r"^use (?:up )?what (?:i|we)(?: have|'ve got| got)(?: left)?(?: (?:in|at) (?:the |my |our )?(?:kitchen|fridge|pantry|house|home))?(?::? (?P<have>.+?))?$"])
def kitchen_use(ctx, have=""):
    m = L_.meals_find(ctx, have); s = L_.shopping_make(ctx) if any(m["missing"].values()) else None; H = {f for f, q, _ in (L_.amounts(have) if have else [(p["title"], p["qty"], 0) for p in store.find("pantry", limit=500)]) if q is None}; need = {f for x in (store.find("meals", limit=1) or [{}])[0].get("meals", []) for f, _, _ in x["needs"]}; blind = sorted(H & need)
    return {**m, "say": m["say"].replace(" Say: make a shopping list.", "") + (f" To buy, if you make them all: {', '.join(L_.show_(x['qty'], x['unit']) + x['food'] for x in s['rows'])}." if s and s["rows"] else "") + (f" You did not say how much {join(blind)} there is, so look before you cook." if blind else ""), "rows": (s or {}).get("rows", []), "not_sure": blind, "items": [*m["items"], *((s or {}).get("items") or [])]}


# ------------------------------------------------------------------ things at home, their papers
MODEL = re.compile(r"\b(?=[\w-]*\d)(?=[\w-]*[A-Z])[A-Z0-9][A-Z0-9-]{2,}\w*\b")
def papers(title, model=""):
    """photos and receipts of a thing in his folder: its model number, or two of its words"""
    w = W(title); fit = lambda t: model and model.lower() in t.lower() or len(w & W(re.sub(r"[_.-]+", " ", t))) >= min(2, len(w)); F = [f for f in files() if fit(f"{f['title']} {f.get('text') or ''}" if PIC.search(f["title"]) else f"{f['title']} {words_of(f)[:3000]}")]
    return [f for f in F if PIC.search(f["title"])], [f for f in F if not PIC.search(f["title"]) and re.search(r"receipt|invoice|order|paid", f"{f['title']} {words_of(f)[:600]}", re.I)]
@tool("home_add", "Keep household things in a list you can change, with their photos and receipts", ME, "write", {"what": T}, hear=[r"^(?:catalog(?:ue)?|list|write down|inventory) (?:these |this |my |the )?(?:household|home) (?:items?|things|stuff)(?: ?: ?(?P<what>.+))?$", r"^(?:add|put) (?P<what>.+?) (?:to|in|into|on) (?:my |the )?(?:home|household) (?:inventory|list)$"])
def home_add(ctx, what=""):
    X = [re.sub(r"[_-]+", " ", f["title"].rsplit(".", 1)[0]) for f in pointed("", ("file",)) if PIC.search(f["title"])] if not what and context.talk()["things"] else split(what)
    if not X: raise ask("Which things? For example: Bosch drill GSR12 in the garage, bought 2026-03-01 for $89.", "what")
    out, n = [], collections.Counter()
    for x in X:
        m = MODEL.search(x); ser = re.search(r",? ?serial (?:number |no\.? )?([\w-]+)", x, re.I); room = re.search(r"\b(?:in|on|from) the ([a-z]+(?: room)?)", x); pay = re.search(r"(?:for )?\$([\d,.]+)", x); got = web.day(x)
        t = re.split(r",? (?:in the|on the|from the|bought|serial|for \$)", x)[0].strip(" ,"); t = cap(re.sub(r"^(?:my|the|a|an) ", "", t)); k = f"item:{t}:{room[1] if room else ''}:{ser[1] if ser else ''}".lower(); n[k] += 1; P, R = papers(t, m[0] if m else "")
        r = store.put("item", {"title": t, "model": m[0] if m else "", "serial": ser[1] if ser else "", "room": room[1] if room else "", "bought": got, "price": float(pay[1].replace(",", "")) if pay else None, "photos": [f["id"] for f in P], "receipts": [f["id"] for f in R], "status": "there"}, key=k + (f":{n[k]}" if n[k] > 1 else ""), by="owner", source="said"); [store.link(r["id"], f["id"], "photo") for f in P]; [store.link(r["id"], f["id"], "receipt") for f in R]; out.append(r)
    same = collections.defaultdict(list); [same[r["model"].lower()].append(r) for r in store.find("item", limit=5000) if r["model"]]; two = [g for m, g in same.items() if len(g) > 1 and any(r["id"] in {x["id"] for x in g} for r in out)]; bare = [r["title"] for r in out if not r["receipts"]]
    return {"say": f"{n_(len(out), 'thing')} in your home list: " + "; ".join(r["title"] + (f", {r['room']}" if r["room"] else "") + (f", {n_(len(r['photos']), 'photo')}" if r["photos"] else "") + (", receipt" if r["receipts"] else "") for r in out) + "." + "".join(f" {n_(len(g), 'thing')} carry the model number {g[0]['model']}: " + join([r["title"] + (f" in the {r['room']}" if r["room"] else "") + (f" (serial {r['serial']})" if r["serial"] else "") for r in g]) + ". I keep them apart" + ("" if all(r["serial"] for r in g) else "; their serial numbers would make it sure") + "." for g in two) + (f" No receipt found for {join(bare[:3])}." if bare else ""), "items": out, "same_model": [[r["id"] for r in g] for g in two]}
IFS = re.compile(r"\b(?:only if|only when|unless|provided|as long as|except|exclud\w+|not cover\w*|does not include|must be regist\w+|if (?:you |the product is )?regist\w+)\b", re.I)
@tool("warranty_show", "Which warranties end soon, with the proof of purchase and their conditions", ME, "write", {"days": I(1, 2000)}, hear=[r"^(?:which|what) (?:of my )?warrant(?:y|ies) (?:is |are )?(?:expir\w+|ends?|ending|runs? out|running out)(?: (?:soon|next|this (?:month|year)))?$", r"^(?:show|check|list)(?: me)? (?:my |the )?warranties$"])
def warranty_show(ctx, days=90):
    out, blind, now = [], [], dt.date.today()
    for f in files():
        t = words_of(f)
        if not re.search(r"\bwarrant(?:y|ies)|\bguarantee\b", t, re.I): continue
        s = next((x for x in lines(t) if re.search(r"warrant|guarantee", x, re.I) and re.search(r"\d|year", x)), ""); m = re.search(rf"\b({NUMS})[- ]?(year|month)s?\b", s, re.I); name = cap(re.sub(r"\b(?:warranty|guarantee|card|receipt|pdf|txt|md)\b|[_.-]+", " ", f["title"], flags=re.I).strip()); name = re.sub(r"\s+", " ", name); P, R = papers(name); it = next((x for x in store.find("item", limit=5000) if W(name) <= W(x["title"]) or W(x["title"]) <= W(name)), None)
        end = web.day(x[1]) if (x := re.search(r"(?:until|through|expires?(?: on)?|ends?(?: on)?|valid to) (.{6,30})", t, re.I)) else ""; got = next((d for x in [t, *[words_of(r) for r in R if r["id"] != f["id"]], (it or {}).get("bought") or ""] if (d := web.day((re.search(r"(?:bought|purchased?|paid|date|order(?:ed)?)\b.{0,40}", x, re.I) or [x])[0]))), "")
        if not end and m and got: end = str(L_.add(dt.date.fromisoformat(got), m[2].lower(), num(m[1])))
        cond = [x.strip() for x in lines(t) if IFS.search(x)]; r = store.put("warranty", {"title": name, "until": end, "bought": got, "says": s.strip(), "only": cond, "proof": [x["id"] for x in R]}, key=f"warranty:{f['id']}", by=ctx["agent"], source=f["id"]); [store.link(r["id"], x["id"], "receipt") for x in R]; (out if end else blind).append(r)
    out.sort(key=lambda r: r["until"]); soon = [r for r in out if str(now) <= r["until"] <= str(now + dt.timedelta(days))]; over = [r for r in out if r["until"] < str(now)]; tell = lambda r: f"{r['title']} until {day(r['until'])}" + (f" (proof: {join([store.get(x)['title'] for x in r['proof']][:2])})" if r["proof"] else " (no proof of purchase found)") + (f". It has a condition: \"{r['only'][0][:160].rstrip('.')}\"" if r["only"] else "")
    if not out and not blind: raise Refused("I find no warranty in your folder. Put the warranty card or the receipt in it.", "bad_input")
    return {"say": (". ".join(tell(r) for r in soon) + "." if soon else f"No warranty ends in the next {days} days." + (f" Next: {tell(x)}." if (x := next((r for r in out if r not in over), None)) else "")) + (f" Over already: {join([r['title'] for r in over])}." if over else "") + (f" No day of purchase on file for {join([r['title'] for r in blind])}, so I cannot say when it ends." if blind else ""), "items": soon or out[:5], "soon": [r["id"] for r in soon], "over": [r["id"] for r in over], "no_date": [r["id"] for r in blind]}


# ------------------------------------------------------------------ a gift, something to buy
SOLD = re.compile(r"\b(?:sold out|out of stock|currently unavailable|no longer available|discontinued)\b", re.I)
def page(u):
    """the words of a page, or "" when it does not answer"""
    try: r = web.read(u); return r["text"] + "\n" + " ".join(r["prices"]) if r["ok"] else ""
    except Refused: return ""
@tool("gift_note", "Keep a gift idea for somebody", ME, "write", {"who": T, "what": T, "price": {"type": "number"}, "url": T}, need=["who", "what"], hear=[r"^gift idea for (?P<who>[A-Z][\w' -]*?): ?(?P<what>.+?)(?:,? (?:for |about )?\$(?P<price>\d[\d,.]*))?(?:,? (?:see |at )?(?P<url>https?://\S+|(?:[\w-]+\.)+[a-z]{2,}/\S*))?$"])
def gift_note(ctx, who, what, price=None, url=""): r = store.put("gift", {"title": what.strip(), "who": who.strip(), "price": price, "url": web.url_of(url), "out": ""}, key=f"gift:{who.strip()}:{what.strip()}".lower(), by="owner", source="said"); return {"say": f"Kept for {who.strip()}: {what.strip()}" + (f", {usd(price)}" if price else ", price not known") + ".", "items": [r]}
@tool("gift_pick", "Choose a gift from your ideas: what the person likes, your budget, and if it can still be bought", PLAN, "write", {"who": T, "budget": {"type": "number"}}, hear=[r"^help me (?:choose|pick|find) (?:a |an )?(?:\w+ )?(?:gift|present)(?: for (?P<who>[\w' -]+?))?(?:,? (?:under|up to|for|within|budget(?: of)?) \$(?P<budget>\d+))?$"])
def gift_pick(ctx, who="", budget=None):
    G = store.find("gift", scope="real", limit=1000); N = sorted({g["who"] for g in G})
    if not who and len(N) != 1: raise ask("For whom is it?", "who", budget=budget)
    who = who or N[0]; G = [g for g in G if g["who"].lower() == re.sub(r"^my ", "", who.lower())]
    if not G: raise Refused(f"I have no gift ideas for {who} yet. Say, for example: gift idea for {cap(who)}: a ceramic teapot, $45.", "bad_input")
    M = [m.get("text") or m.get("title") or "" for m in store.find("memory", scope="real", limit=3000) if m.get("state", "now") == "now" and who.lower() in (m.get("text") or m.get("title") or "").lower()]; no = {w for t in M if (m := re.search(r"\b(?:hates?|does(?: not|n't) (?:like|want|drink|eat)|allergic to|has (?:enough|already)) (.+)", t, re.I)) for w in W(m[1])}; yes = {w for t in M if (m := re.search(r"\b(?:likes?|loves?|enjoys?|wants?|wishes for|collects?|drinks?) (.+)", t, re.I)) and not re.search(r"n't|not ", t[:m.start()]) for w in W(m[1])}; out = []
    for g in G:
        t = page(g["url"]) if g.get("url") else ""; x = W(g["title"]); gone = g.get("out") or (SOLD.search(t) or [""])[0]; why = [f"fits what {who} likes" if x & yes else "", f"goes against: {join(sorted(x & no))}" if x & no else "", f"{usd(g['price'])} is over your {usd(budget)}" if budget and g["price"] and g["price"] > budget else "", "price not known" if g["price"] is None else "", f"cannot be bought now ({gone.lower()})" if gone else ""]
        out.append({"id": g["id"], "title": g["title"], "price": g["price"], "gone": bool(gone), "over": bool(why[2]), "against": bool(x & no), "fits": bool(x & yes), "why": [y for y in why if y], "checked": bool(t)}); store.put("gift", {"out": gone.lower() if gone else ""}, id=g["id"], by=ctx["agent"], keep=False)
    out.sort(key=lambda g: (g["gone"], g["against"], g["over"], not g["fits"], g["price"] is None, g["price"] or 0)); b = next((g for g in out if not (g["gone"] or g["against"] or g["over"])), None); rest = [g for g in out if g is not b]
    return {"say": (f"For {who}: {b['title']}" + (f", {usd(b['price'])}" if b["price"] else "") + (f" ({'; '.join(b['why'])})" if b["why"] else "") + "." if b else f"None of the ideas for {who} works right now.") + (" The others: " + "; ".join(g["title"] + (f", {usd(g['price'])}" if g["price"] else "") + (f": {', '.join(g['why'])}" if g["why"] else "") for g in rest) + "." if rest else "") + (f" I know nothing about what {who} likes. Say: remember that {who} likes tea." if not yes else "") + ("" if budget else " You gave no budget."), "pick": b, "options": out, "items": [{"id": g["id"], "kind": "gift", "title": g["title"]} for g in out]}
REV = re.compile(r"\b(?:rev(?:ision)?\.? ?[A-Z0-9](?:\.\d)?|v(?:ersion)? ?\d(?:\.\d)?|gen(?:eration)? ?\d|mk ?(?:\d|I{1,3}))\b", re.I)
@tool("gear_compare", "Compare things to buy: do they fit, price and return terms, each from its own page", "Research", "write", {"what": T, "for_": T}, hear=[r"^compare (?:these|the|those|my) (?P<what>(?:laptop |phone |computer |camera |desk |home )?(?:accessor(?:y|ies)|products|gadgets|chargers?|docks?|hubs?|cables?|adapters?|headphones|monitors?|keyboards?|mice|printers?))(?: for (?:my |the )?(?P<for_>.+?))?$"])
def gear_compare(ctx, what="", for_=""):
    L = pointed("", ("source", "file", "note", "doc")) if context.talk()["things"] else []; L = L or [s for s in store.find("source", scope="real", limit=300) if W(what) & W(f"{s['title']} {s.get('about') or ''}")]
    if len(L) < 2: raise Refused("I need the pages of at least two of them. Say for each: keep, its address, and \"as a source\"; or put the product sheets in your folder and find them.", "bad_input")
    own = for_ or next((m[1] for r in [*store.find("memory", scope="real", limit=3000)] if (m := re.search(r"\bmy (?:laptop|computer|phone|camera) is (?:a |an |the )?(.+?)[.]?$", r.get("text") or r.get("title") or "", re.I))), "") or next((r["title"] for r in store.find("item", limit=2000) if re.search(r"laptop|macbook|thinkpad|notebook", r["title"], re.I)), ""); G = set(re.findall(r"[a-z]*\d+[a-z]*|[a-z]{4,}", own.lower())); out = []
    for r in L[:8]:
        t = words_of(r); X = lines(t); pick = lambda k: next((x.strip()[:220] for x in X if re.search(k, x, re.I)), ""); fit = [x for x in X if re.search(r"\b(?:compatib|works? with|fits?|supports?|requires?)\b|compatib", x, re.I)]; hit = [x for x in fit if G and len(G & set(re.findall(r"[a-z0-9]+", x.lower()))) >= max(1, len(G) - 1)]; bad = [x for x in hit if re.search(r"\b(?:not|incompatible|except|does ?n.t)\b", x, re.I)]; V = list(dict.fromkeys(m[0].strip() for m in REV.finditer(" ".join([r["title"], *X])))); V = V if len({v.lower() for v in V}) > 1 else []; p = re.search(r"\$ ?(\d[\d,]*(?:\.\d\d)?)", t)
        out.append({"id": r["id"], "title": missions.name(r), "price": float(p[1].replace(",", "")) if p else None, "fits": "depends on the version" if V and (hit or not G) and any(REV.search(x) for x in fit) else "no" if bad else "yes" if hit else "not said", "fit_says": (bad or hit or fit or [""])[0].strip()[:220], "returns": pick(r"\b(?:return|refund)"), "versions": V, "from": r.get("url") or r["title"], "checked": r.get("retrieved") or ""})
    out.sort(key=lambda x: (["yes", "depends on the version", "not said", "no"].index(x["fits"]), x["price"] is None, x["price"] or 0)); text = "| | Fits | Price | Returns | From |\n|---|---|---|---|---|\n" + "\n".join(f"| {x['title']} | {x['fits']}{': ' + x['fit_says'] if x['fit_says'] else ''} | {usd(x['price']) if x['price'] is not None else 'not said'} | {x['returns'] or 'not said'} | {x['from']} |" for x in out); b = store.put("brief", {"title": f"Comparison: {what or 'things to buy'}", "text": text, "type": "table"}, key="gear:" + ",".join(sorted(x["id"] for x in out)), by=ctx["agent"]); [store.link(b["id"], x["id"], "source") for x in out]
    return {"say": (f"For your {own}: " if own else "I do not know which device it is for; say: my laptop is a, and its name. ") + " ".join(f"{x['title']}: fits: {x['fits']}, " + (usd(x["price"]) if x["price"] is not None else "price not said") + (f", returns: {x['returns'].rstrip('.')}" if x["returns"] else ", return terms not said") + "." + (f" It exists as {join(x['versions'])}, and they differ: check the number on the box." if x["versions"] else "") for x in out), "rows": out, "table": text, "device": own, "items": [b]}


# ------------------------------------------------------------------ learning: a skill, highlights, questions
STAGES = ["the smallest version of it, slowly, until it works three times in a row", "the same thing without looking anything up", "one new part added to it", "a whole small piece from start to end", "the piece again, faster or cleaner", "show it to somebody, and note what comes next"]
def habit_put(name, d, done=True, minutes=None): return store.put("habitlog", {"title": f"{name}, {d}", "habit": name.lower(), "day": str(d), "done": done, "minutes": minutes}, key=f"habit:{name.lower()}:{d}", by="owner", source="said")
def learned(r):
    """where he is: a step is done when its week had enough practices; a week without any moves the plan, it is never doubled"""
    st = dt.date.fromisoformat(r["start"]); D = [dt.date.fromisoformat(x["day"]) for x in store.find("habitlog", limit=5000, habit=r["title"].lower()) if x["done"]]; now = dt.date.today(); n = (now - st).days // 7; per = [sum(st + dt.timedelta(7 * i) <= d < st + dt.timedelta(7 * i + 7) for d in D) for i in range(n + 1)]; done = min(len(r["steps"]), sum(k >= r["per"] for k in per)); past = per[:-1]
    return {"step": done, "week": per[-1], "missed": [str(st + dt.timedelta(7 * i)) for i, k in enumerate(past) if not k], "end": str(st + dt.timedelta(7 * (n + len(r["steps"]) - done + (per[-1] >= r["per"])))), "times": len(D)}
@tool("learn_plan", "Learn something new: practice days, steps you can check, and a day it is done", ME, "write", {"skill": T, "weeks": I(2, 6), "per": I(1, 7), "minutes": I(5, 240)}, hear=[r"^help me (?:to )?learn (?P<skill>.+?)(?: in (?P<weeks>\d) weeks)?(?:,? (?P<per>\d) times a week)?(?:,? (?P<minutes>\d+) minutes(?: (?:a day|each|at a time))?)?$"])
def learn_plan(ctx, skill="", weeks=6, per=3, minutes=20):
    skill = re.sub(r"^(?:how to|to) ", "", skill.strip())
    if not skill or re.fullmatch(r"(?:an? |some )?(?:new )?(?:skill|thing|something)(?: new)?", skill, re.I): raise ask("What do you want to learn?", "skill", weeks=weeks, per=per, minutes=minutes)
    now = dt.date.today(); r = store.put("learning", {"title": skill, "start": str(now), "per": per, "minutes": minutes, "steps": STAGES[:weeks - 1] + STAGES[-1:], "status": "on"}, key=f"learn:{skill.lower()}", by="owner", source="said"); K = [put_task(f"Practice {skill}, {minutes} minutes", iso9(now + dt.timedelta(round(7 * i / per))), f"Step 1: {r['steps'][0]}", f"{r['id']}:{i}", of=r["id"], minutes=minutes) for i in range(per)]
    return {"say": f"{cap(skill)}: {n_(per, 'time')} a week, {minutes} minutes, {weeks} weeks, done around {day(learned(r)['end'])}. " + " ".join(f"Week {i}: {s}." for i, s in enumerate(r["steps"], 1)) + f" The steps are general; change any of them. The first {n_(per, 'practice')} are on your list. After each one say: I practiced {skill}.", "plan": r, "items": [r, *K]}
def learning(q):
    L = store.find("learning", limit=100, status="on"); w = W(q); L = [r for r in L if not w or w & W(r["title"])]
    if not L: raise Refused(f"You have no plan for {q or 'learning something'} yet. Say: help me learn {q or 'chess'}.", "bad_input")
    return L[0]
def learn_tell(r):
    p = learned(r); i = p["step"]; s = r["steps"][i] if i < len(r["steps"]) else ""; now = dt.date.today()
    if p["missed"]: [store.put("task", {"due": iso9(now + dt.timedelta(k * 2)), "why": f"Step {i + 1}: {s}"}, id=t["id"], by="jarvis") for k, t in enumerate(sorted((t for t in store.find("task", limit=3000, of=r["id"]) if t["status"] == "open" and t["due"][:10] < str(now)), key=lambda t: t["due"]))]
    return {"say": (f"{cap(r['title'])}: step {i + 1} of {len(r['steps'])}, {s}. " if s else f"{cap(r['title'])}: all {len(r['steps'])} steps are done. ") + f"{p['week']} of {r['per']} practices this week, {n_(p['times'], 'time')} in all." + (f" No practice on file for the week of {join([day(d) for d in p['missed'][-3:]])}. That moves the end, now {day(p['end'])}; nothing is doubled, go on where you were." if p["missed"] else f" Done around {day(p['end'])}." if s else ""), "progress": p, "plan": r, "items": [r]}
@tool("learn_log", "Write down that you practiced", ME, "write", {"skill": T, "minutes": I(1, 900), "when": T}, need=["skill"], hear=[r"^i (?:practi[sc]ed|trained|rehearsed)(?: (?:my|the))? (?P<skill>.+?)(?: (?:for )?(?P<minutes>\d+) min\w*)?(?: (?P<when>today|yesterday))?$"])
def learn_log(ctx, skill, minutes=None, when=""): r = learning(skill); habit_put(r["title"], dt.date.today() - dt.timedelta(when == "yesterday"), True, minutes or r["minutes"]); return learn_tell(r)
@tool("learn_show", "How your practice goes", ME, "write", {"skill": T}, hear=[r"^how (?:is|goes) (?:my |the )?(?P<skill>.+?) practice(?: going)?$", r"^how am i doing with (?:my )?(?P<skill>.+?) practice$"])
def learn_show(ctx, skill=""): return learn_tell(learning(skill))
PAGE = re.compile(r"[\s(\[,–-]*\b(?:pp?\.?|page|pages|location|loc\.?) ?(\d+(?:[-–]\d+)?)[)\].:]*", re.I)
def highlights(t):
    """lines of highlights -> [(idea, page, chapter)]; knows "...(p. 12)", "p. 12: ..." and the Kindle form where the page stands on the line above"""
    out, head, above = [], "", ""
    for l in t.split("\n"):
        l = l.strip().lstrip("*•-> ").strip(); m = PAGE.search(l)
        if not l or set(l) <= set("=-_"): above = ""; continue
        if re.match(r"#|chapter \w+", l, re.I): head = l.strip("# "); continue
        if re.match(r"your (?:highlight|note|bookmark)", l, re.I): above = m[1] if m else ""; continue
        s = (l[:m.start()] + " " + l[m.end():]).strip(" \"“”':–-") if m else l.strip(" \"“”"); 
        if len(s.split()) >= 3: out.append((s, m[1] if m else above, head))
        above = ""
    return out
@tool("guide_make", "Make a study guide out of highlights, each idea with its page", ME, "write", {"what": T}, hear=[r"^(?:turn|make|build) (?:my |these |the )?highlights(?: (?:from|of|in) (?P<what>.+?))? (?:into )?(?:a |my )?study guide$"])
def guide_make(ctx, what=""):
    src = next(iter(pointed(what, ("note", "file"), "highlights")), None) or next(iter(pointed(what, ("note", "file"), "clippings")), None); H = highlights(words_of(src)) if src else []
    if not H: raise Refused("I find no highlights. Put the file in your folder or keep them as a note called highlights, one on each line.", "bad_input")
    com = collections.Counter(w for s, _, _ in H for w in W(s) if len(w) > 4); G = collections.defaultdict(list)
    for s, p, h in H:
        k = h or next((cap(w) for w, c in com.most_common() if c > 1 and w in W(s)), "Other ideas"); G[k].append((s, p))
    no = [s for s, p, _ in H if not p]; d = T_.save(ctx, f"Study guide: {re.sub(r'(?i)[ _-]*(?:my )?highlights(?: (?:from|of|in))?[ _-]*|[.](?:txt|md)$', ' ', missions.name(src)).strip() or 'highlights'}", "guide", [{"head": k, "text": "\n".join(f"- {s} ({'p. ' + p if p else 'no page in your highlights'})" for s, p in g)} for k, g in sorted(G.items(), key=lambda g: g[0] == "Other ideas")], key=f"guide:{src['id']}", source_id=src["id"]); store.link(d["id"], src["id"], "from")
    return T_.answer(d, f"{d['title']}: {n_(len(H), 'idea')} in {n_(len(G), 'group')}: {join(list(G)[:5])}. Every idea keeps your words" + (" and its page." if not no else f" and its page, but {n_(len(no), 'one', 'ones').replace('1 one', 'one')} had none: \"{no[0][:90]}\". Look that up before you quote it.") + " Say: quiz me on these notes.", groups={k: g for k, g in G.items()}, no_page=no)
def facts(t):
    """[(question, answer, the sentence itself)] from "X is Y", "X: Y" and sentences with a number"""
    out = []
    for s in lines(t):
        s = PAGE.sub("", s.lstrip("-*•# ").strip()).strip(" .()"); s = re.sub(r" ?\(no page.*$", "", s)
        if m := re.fullmatch(r"((?:The |A |An )?[A-Z][\w' -]{1,50}?) (is|are|was|were|means) (.{3,160})", s): out.append((f"What {m[2] if m[2] != 'means' else 'does'} {m[1][0].lower() + m[1][1:] if m[1].startswith(('The ', 'A ', 'An ')) else m[1]}{' mean' if m[2] == 'means' else ''}?", m[3], s))
        elif m := re.fullmatch(r"([A-Z][\w' -]{1,40}): (.{3,160})", s): out.append((f"{m[1]}?", m[2], s))
        elif (m := re.search(r"\b\d[\d,.]*%?", s)) and len(s.split()) > 4: out.append((f"Fill the gap: {s[:m.start()]}___{s[m.end():]}", m[0], s))
    return out
frame = lambda s: frozenset(W(re.sub(r"\b\d[\d,.]*%?|\b(?:not|never|no)\b", " ", s)))
@tool("quiz_notes", "Quiz you on your notes: every question and answer comes from them", ME, "write", {"what": T}, hear=[r"^quiz me (?:on|about|from) (?:these|this|my|the) (?P<what>.*?)(?:notes?|study guide)(?: (?:on|about) .+)?$"])
def quiz_notes(ctx, what=""):
    from .tools_mind import _card
    L = pointed(what, ("note", "doc", "file"), "" if context.talk()["things"] else "note") or ([store.get(store.meta("doc_now"))] if store.meta("doc_now") else [])
    F = [(q, a, s, r) for r in L[:6] if r for q, a, s in facts(words_of(r))]; out, bad = [], []
    for i, (q, a, s, r) in enumerate(F):
        x = next((y for y in F if y[2] != s and frame(y[2]) == frame(s) and len(frame(s)) > 1 and (set(re.findall(r"\d[\d,.]*", y[2])) != set(re.findall(r"\d[\d,.]*", s)) or bool(re.search(r"\b(?:not|never|no)\b", y[2])) != bool(re.search(r"\b(?:not|never|no)\b", s)))), None)
        if x: bad.append(tuple(sorted((s, x[2])))); continue
        out.append({"q": q, "a": a, "why": s, "from": missions.name(r), "id": _card(q, f"{a}. Your note says: \"{s}\"", ctx["agent"], r["id"])["id"]})
    bad = list(dict.fromkeys(bad))
    if not out and not bad: raise Refused("I find nothing to ask in these notes. Sentences like \"Osmosis is ...\" or with a number work best.", "bad_input")
    return {"say": (f"{n_(len(out), 'question')} from your own notes. First: {out[0]['q']} Say \"next card\" to go through them; each answer shows the sentence it comes from." if out else "") + "".join(f" Your notes disagree, so I ask nothing about it: \"{a}\" and \"{b}\". Which one is right?" for a, b in bad[:3]), "questions": out, "disagree": bad, "items": [{"id": x["id"], "kind": "memory", "title": x["q"]} for x in out]}


# ------------------------------------------------------------------ habits
@tool("habit_new", "Keep track of a habit", ME, "write", {"habit": T}, need=["habit"], hear=[r"^(?:track|keep track of|start tracking) (?:my |the )?(?P<habit>[\w' -]+?) (?:as a |)habit$"])
def habit_new(ctx, habit): r = store.put("habit", {"title": cap(habit), "since": str(dt.date.today()), "status": "on"}, key=f"habit:{habit.lower()}", by="owner", source="said"); return {"say": f"I keep track of {habit}. Say \"I did my {habit}\" or \"I skipped my {habit}\"; a day you say nothing stays \"not written down\".", "items": [r]}
@tool("habit_log", "Write down that you did or skipped a habit", ME, "write", {"habit": T, "did": T, "when": T}, need=["habit"], hear=[r"^i (?P<did>did|skipped|missed|didn'?t do|did not do) my (?P<habit>[\w' -]+?)(?: (?P<when>today|yesterday|on .+))?$"])
def habit_log(ctx, habit, did="did", when=""):
    h = next((x for x in store.find("habit", limit=200, status="on") if W(x["title"]) & W(habit)), None)
    if not h: raise Refused(f"I do not track {habit} yet. Say: track my {habit} as a habit.", "bad_input")
    w = clock.at(re.sub("^on ", "", when)) if when else None; d = w.start.date() if w else dt.date.today(); habit_put(h["title"], d, did == "did"); return {"say": f"Written down: {h['title'].lower()} {'done' if did == 'did' else 'not done'}, {day(d)}.", "items": [h]}
@tool("habit_show", "How regular you were: what you did, what you skipped, and the days nothing was written down", ME, "read", {"habit": T, "when": T}, hear=[r"^how (?:consistent|regular) (?:was|am|were|have) (?:i|we)(?: been)?(?: with (?:my )?(?P<habit>.+?))?(?: (?P<when>this month|last month|this week|last week))?$"])
def habit_show(ctx, habit="", when="this month"):
    now = dt.date.today(); w = when or "this month"; lo = now - dt.timedelta(now.weekday() + 7 * w.startswith("last")) if "week" in w else L_.add(now.replace(day=1), "month", -w.startswith("last")); hi = min(now, (lo + dt.timedelta(6)) if "week" in w else L_.add(lo, "month") - dt.timedelta(1)); H = {r["title"]: r.get("since") or r.get("start") for k in ("habit", "learning") for r in store.find(k, limit=200, status="on") if not habit or W(habit) & W(r["title"])}
    if not H: raise Refused("I track no habit yet. Say, for example: track my reading as a habit.", "bad_input")
    out = []
    for t, since in H.items():
        X = {x["day"]: x["done"] for x in store.find("habitlog", limit=5000, habit=t.lower())}; a = max(lo, min(dt.date.fromisoformat(since), min((dt.date.fromisoformat(x) for x in X), default=now))); D = [str(a + dt.timedelta(i)) for i in range(max(0, (hi - a).days + 1))]; D = [d for d in D if d in X or d != str(now)]; yes = [d for d in D if X.get(d)]; no = [d for d in D if X.get(d) is False]; out.append({"habit": t, "from": str(a), "done": yes, "skipped": no, "not_written": [d for d in D if d not in X]})
    return {"say": " ".join(f"{x['habit']}: done on {n_(len(x['done']), 'day')}, skipped on {len(x['skipped'])}" + (f", and nothing written down for {n_(len(x['not_written']), 'day')}" if x["not_written"] else "") + "." + (f" Of the {len(x['done']) + len(x['skipped'])} days you wrote down that is {100 * len(x['done']) / (len(x['done']) + len(x['skipped'])):.0f}%." if x["done"] or x["skipped"] else " So I cannot say how regular you were.") + (f" Counted from {day(x['from'])}." if x["from"] != str(lo) else "") for x in out) + (" A day without a word is not a day you skipped." if any(x["not_written"] for x in out) else ""), "habits": out}


# ------------------------------------------------------------------ people: a dinner, an appointment, a party
@tool("family_time", "Find an evening for the family and write the message about it", PLAN, "write", {"what": T, "who": T, "when": T}, hear=[r"^find (?:a |an |some )?(?:time|evening|day|date) for (?:a |an |our |the )?(?:family )(?P<what>dinner|lunch|brunch|gathering|meal|call|visit)(?: with (?P<who>.+?))?(?: (?P<when>this week|next week|this weekend|next weekend))?$"])
def family_time(ctx, what="dinner", who="", when=""):
    note, now = A._need_calendar(), A._now(); home = next(iter(store.find("home", limit=1)), None); P = [p for p in ([x.strip().title() for x in re.split(r",|\band\b", who) if x.strip()] or (home or {}).get("people") or []) if p not in ("Me", "You")]
    if not P: raise ask("Who is coming? Name them with a comma.", "who", what=what, when=when)
    cals = {c: (b, c in C.record(b).get("skip", [])) for b in C.BY if C.BY[b].get("part") == "calendar" for c in C.pulse(b).get("calendars") or {}}; see = {p: next((c for c in cals if p.lower() in c.lower()), None) for p in P}; hid = [p for p, c in see.items() if c and cals[c][1]]; none = [p for p, c in see.items() if not c]
    a, b = ((12, 30), (14, 0)) if what in ("lunch", "brunch") else ((18, 30), (20, 30)); w = clock.at(when.replace("weekend", "saturday")) if when else None; first = w.start.date() if w else now.date(); n = 2 if "weekend" in when else 7 if when else 12; out, busy = [], []
    for i in range(n):
        d = first + dt.timedelta(i); lo, hi = (dt.datetime.combine(d, dt.time(*x)).astimezone() for x in (a, b))
        if lo <= now: continue
        E = [e for e in A.between(lo, hi) if e["busy"]]; (busy if E else out).append(lo)
        if len(out) == 3: break
    X = [clock.say(t.timestamp()) for t in out]
    if not X: return {"say": f"No evening in that time suits everybody I can see.{note}", "times": [], "private": hid, "unseen": none}
    m = store.put("draft", {"type": "message", "title": f"Family {what}", "to": join(P), "body": f"Hi, shall we have {'lunch' if a[0] == 12 else what} together? These would work for me: {'; '.join(X)}. Which one suits you?", "status": "draft", "sent": False}, key=f"family:{what}", by=ctx["agent"])
    return {"say": f"Free for a family {what}: {'; '.join(X)}." + (f" {join(hid)} {'keeps' if len(hid) == 1 else 'keep'} the calendar private, so I did not look in it and cannot promise those hours." if hid else "") + (f" I see no calendar of {join(none)}; ask them." if none else "") + f" The message to {join(P)} is a draft; you send it.{note}", "times": [t.isoformat(timespec="minutes") for t in out], "private": hid, "unseen": none, "draft": m, "items": [m]}
BRING = {"doctor": ["ID and insurance card", "a list of the medicine you take", "since when, how often, what makes it better or worse"], "dentist": ["ID and insurance card", "which tooth, and since when"], "vet": ["the vaccination card", "what the animal ate and when"], "lawyer": ["the letters and contracts, in the order of their dates", "what you want to come out of it"], "accountant": ["last year's return", "receipts and statements"], "mechanic": ["registration", "when the noise comes: cold, warm, braking"]}
@tool("visit_ask", "Keep a question for your next appointment", ME, "write", {"who": T, "q": T}, need=["who", "q"], hear=[rf"^(?:ask|question for) (?:the |my )(?P<who>{'|'.join(BRING)}|therapist|optician|teacher|physio\w*|landlord|bank)(?: about |: ?| if | whether )(?P<q>.+)$"])
def visit_ask(ctx, who, q): r = store.put("note", {"title": f"For the {who}: {q[:80]}", "text": q.strip(), "visit": who.lower()}, key=f"visit:{who.lower()}:{q.lower()[:80]}", by="owner", source="said"); return {"say": f"Kept for the {who.lower()}. Say \"prepare my questions for the {who.lower()} appointment\" before you go.", "items": [r]}
@tool("visit_prep", "Your questions and what to bring for an appointment", PLAN, "write", {"what": T}, hear=[r"^prepare (?:my |the )?questions for (?:the |my |an )?(?:next )?(?P<what>.*?) ?(?:appointment|visit|consultation|check-?up)$"])
def visit_prep(ctx, what=""):
    from . import tools_day as D
    N = [n for n in store.find("note", scope="real", limit=3000) if n.get("visit")]; e = D.event(what) if what else next((x for x in A.between(A._now(), A._now() + dt.timedelta(90)) if any(W(n["visit"]) & W(x["title"]) for n in N) or W(x["title"]) & {*BRING}), None)
    if not e: raise Refused(f"I see no {what + ' ' if what else ''}appointment ahead in your calendar.", "bad_input")
    k = next((x for x in [*BRING, *{n["visit"] for n in N}] if x in e["title"].lower() or x in what.lower()), what.lower() or e["title"].lower()); mine = [n for n in N if n["visit"] in (k, what.lower())]; more = [l.strip("-•* ") for n in store.find("note", scope="real", limit=3000) if not n.get("visit") and W(k) & W(n["title"]) for l in (n.get("text") or "").split("\n") if l.strip().endswith("?")]; Q = list(dict.fromkeys([cap(n["text"]).rstrip("?.") + "?" for n in mine] + more)); B = BRING.get(k, ["ID", "the papers about it"])
    b = store.put("brief", {"title": f"Questions: {e['title']}", "text": f"{e['title']}, {clock.say(e['at'])}\n\nQuestions\n" + "\n".join(f"- {q}" for q in Q or ["(none written down yet)"]) + "\n\nBring\n" + "\n".join(f"- [ ] {x}" for x in B), "type": "visit", "event": e["id"]}, key=f"visit:{e['id']}", by=ctx["agent"], source=e["id"]); [store.link(b["id"], n["id"], "from") for n in mine]
    t = store.put("task", {"title": f"Read your questions: {e['title']}", "status": "open", "due": A._iso(max(e["at"] - DAY, time.time())), "why": "One day before", "event": e["id"], "before": 1440, "brief": b["id"]}, key=f"visitprep:{e['id']}", by=ctx["agent"]); store.link(t["id"], e["id"], "prep")
    return {"say": f"{e['title']}, {clock.say(e['at'])}. " + (f"{n_(len(Q), 'question')}: {' '.join(Q)}" if Q else f"You wrote down no question yet. Say: ask the {k} about, and what it is.") + f" Bring: {join(B)}. I remind you the day before; if the appointment moves, that moves with it.", "questions": Q, "bring": B, "brief": b, "task": t, "items": [b, t]}
@tool("party_plan", "Plan a small party: budget, what to do by when, and the invitation as a draft", PLAN, "write", {"what": T, "when": T, "guests": T, "budget": {"type": "number"}}, hear=[r"^plan (?:a |an |my |our |the )?(?:small |little |big |nice )?(?P<what>(?:birthday|anniversary|graduation|farewell|dinner|garden|house|holiday)?(?: ?(?:party|gathering|barbecue|bbq|get-together|celebration))|birthday)(?: for (?P<guests>(?:about )?\d+(?:(?: to | or |-)\d+)?)(?: people| guests)?)?(?:,? (?P<when>(?:on|next|this|tomorrow) [^,$]+?))?(?:,? (?:with )?(?:a )?(?:budget(?: of)?|under|up to|for) \$(?P<budget>\d+))?$"])
def party_plan(ctx, what="party", when="", guests="", budget=None):
    a = {"what": what, "when": when, "guests": guests, "budget": budget}; w = clock.at(re.sub("^on ", "", when)) if when else None
    if not w: raise ask("Which day is it?", "when", "time", **{k: v for k, v in a.items() if k != "when"})
    G = sorted(int(x) for x in re.findall(r"\d+", guests))
    if not G: raise ask("How many people? A guess is fine, for example: 8 to 12.", "guests", **{k: v for k, v in a.items() if k != "guests"})
    lo, hi = G[0], G[-1]; sure = lo == hi and not re.search(r"about", guests); hi = max(hi, round(lo * 1.25)) if not sure and lo == hi else hi; d = w.start.date(); now = dt.date.today()
    if d <= now: raise Refused("That day is over or today. Which day is it?", "which", slot="when", want="time", args={k: v for k, v in a.items() if v and k != "when"})
    share = [("Food", .5), ("Drinks", .2), ("Cake", .1), ("Decoration and the rest", .2)]; B = [{"what": n, "usd": round(budget * s) if budget else None} for n, s in share]; r = store.put("party", {"title": cap(what), "day": str(d), "low": lo, "high": hi, "sure": sure, "budget": budget, "split": B, "status": "planned"}, key=f"party:{what.lower()}:{d}", by="owner", source="said"); K = []
    for t, k in (("Send the invitations", 14), ("Count who is coming", 5), ("Buy food and drinks", 2), ("Order or bake the cake", 3), ("Prepare the room and the music", 1)): K.append(put_task(f"{t} ({r['title']})", iso9(max(now, d - dt.timedelta(k))), f"{r['title']} on {day(d)}", f"{r['id']}:{t}", of=r["id"]))
    by = max(now, d - dt.timedelta(5)); m = store.put("draft", {"type": "message", "title": f"Invitation: {r['title']}", "to": "", "body": f"Hi! We are having a {what.lower()} on {day(d)}{'' if w.day else ', ' + store.nice(w.start, '%I:%M %p')}, at [your place]. Will you come? Please tell me by {day(by)}, and if there is something you do not eat.", "status": "draft", "sent": False}, key=f"invite:{r['id']}", by=ctx["agent"]); store.link(m["id"], r["id"], "about")
    return {"say": f"{r['title']} on {day(d)} for {lo if sure else f'{lo} to {hi}'} people. " + (f"{usd(budget)}: {', '.join(x['what'].lower() + ' ' + usd(x['usd']) for x in B)} (my split, change it). That is {usd(round(budget / hi, 2))} a person" + ("" if sure else f" if {hi} come, {usd(round(budget / lo, 2))} if {lo} do") + "." if budget else "You gave no budget, so the amounts are empty.") + ("" if sure else f" The number is not sure: seats for {hi}, and you buy food only after the count on {day(by)}.") + f" {n_(len(K), 'step')} are on your list. The invitation is a draft; you send it.", "party": r, "budget": B, "tasks": K, "draft": m, "items": [r, m, *K]}


# ------------------------------------------------------------------ goals, renewals, the year
@tool("goal_steps", "Break a goal into milestones, each with a day to look at it again", PLAN, "write", {"goal": T}, hear=[r"^(?:break|split|cut|turn) (?P<goal>(?:this|that|the|my) goal(?: .+?)?) (?:down )?(?:into|to) (?:(?:manageable|small|smaller|clear|easy) )*(?:steps|pieces|parts)$"])
def goal_steps(ctx, goal=""):
    w = re.sub(r"\b(?:this|that|the|my|goal|of|to)\b", " ", goal, flags=re.I).strip(); g = next(iter([r for r in store.find("goal", limit=50, status="active") if not w or W(w) & W(r["title"])]), None); now = dt.date.today()
    if not g: raise Refused("Which goal? Say: my goal is to, and what you want.", "bad_input")
    n, end = g.get("number"), g.get("by_day"); firm = bool(end and end > str(now)); gap = max(2, (dt.date.fromisoformat(end) - now).days // 4) if firm else 14
    M = [f"{round(n * k / 4):,} of {n:,}" for k in (1, 2, 3, 4)] if n and n >= 4 else ["Write down how you will see that it is done", "The smallest first part, finished", "Halfway: what works, what to drop", "The rest, and show it to somebody"]; out = []
    for i, m in enumerate(M, 1): d = min(now + dt.timedelta(gap * i), dt.date.fromisoformat(end)) if firm else now + dt.timedelta(gap * i); out.append(store.put("milestone_goal", {"title": f"{g['title'][:70]}: {m}", "goal": g["id"], "nr": i, "review": str(d), "firm": firm, "status": "open"}, key=f"{g['id']}:m{i}", by=ctx["agent"], source=g["id"])); put_task(f"Look at your goal: {m}", iso9(d), g["title"], f"{g['id']}:review{i}", of=g["id"], review=True)
    return {"say": f"{g['title']}, in four steps. " + " ".join(f"{i}. {m}, {'by' if firm else 'look at it'} {day(x['review'])}." for i, (m, x) in enumerate(zip(M, out), 1)) + ("" if firm else " It has no last day, so these are days to look at it again, not deadlines; move them as you like."), "goal": g, "firm": firm, "items": out}
@tool("sub_end", "Write down that you canceled a subscription; its reminders stop", "Markets and money", "write", {"what": T, "when": T}, need=["what"], hear=[r"^i (?:have )?(?:canceled|cancelled|ended|stopped) (?:my |the )?(?P<what>.+?) (?:subscription|plan|membership|contract)(?: (?P<when>today|yesterday|on .+))?$"])
def sub_end(ctx, what, when=""):
    r = next((x for x in store.find("subscription", scope="real", limit=1000) if W(what) & W(x["title"])), None)
    if not r: raise Refused(f"I have no subscription called {what} on file.", "bad_input")
    w = clock.at(re.sub("^on ", "", when)) if when else None; r = store.put("subscription", {"status": "cancelled", "ended": str(w.start.date() if w else dt.date.today())}, id=r["id"], by="owner"); X = [store.put("reminder", {"on": False}, id=x["id"], by="owner") for x in store.find("reminder", limit=500, on=True) if x["of"] == r["id"]]
    return {"say": f"Noted: {r['title']} is canceled since {day(r['ended'])}." + (" Its reminder is off." if X else "") + " If it still charges you, I will show it under your renewals.", "items": [r]}
@tool("year_review", "Your year as a private timeline: events, goals, trips and photos, month by month", ME, "write", {"year": T, "drop": T}, hear=[r"^(?:(?:organi[sz]e|make|build|write|show)(?: me)? )?(?:my |the )?(?:(?P<year>20\d\d) )?year in review(?:,? without (?P<drop>.+))?$", r"^(?:(?:organi[sz]e|make|build|write|show)(?: me)? )?(?:my |the )?year in review (?:for|of) (?P<year>20\d\d)(?:,? without (?P<drop>.+))?$"])
def year_review(ctx, year="", drop=""):
    y = int(year or (dt.date.today().year if dt.date.today().month > 1 else dt.date.today().year - 1)); no = W(drop); own, theirs, G = [], 0, collections.defaultdict(list); P = {p["id"]: p for p in store.find("project", limit=2000)}; names = {w for c in store.find("contact", limit=5000) if c["client"] for w in W(f"{c.get('name')} {c.get('company') or ''}")}
    when = lambda r: r.get("start") or r.get("day") or r.get("closed_at") or (str(dt.date.fromtimestamp(r["at"])) if r["kind"] in ("goal", "file") else "")
    for r in [*store.find("event", scope="real", limit=20000), *[g for g in store.find("goal", limit=500) if g["status"] == "done"], *store.find("trip", limit=200), *store.find("party", limit=200), *[f for f in files() if PIC.search(f["title"])]]:
        d = r["first"] if r["kind"] == "trip" and r.get("first") else when(r); t = missions.name(r)
        if not d.startswith(str(y)) or d[:10] > str(dt.date.today()) or r.get("status") == "cancelled" or r["gone"] or no and no & W(t): continue
        if r["client"] or (P.get(r.get("project")) or {}).get("client") or names & W(t): theirs += 1; continue
        own.append(r); G[d[:7]].append((d[:10], t, r["kind"]))
    if not own: raise Refused(f"I find nothing of your own in {y} yet.", "bad_input")
    S_ = [{"head": f"{dt.date.fromisoformat(m + '-01'):%B}", "text": "\n".join(f"- {day(d).split(', ')[1] if ', ' in day(d) else day(d)}: {t}{' (photo)' if k == 'file' else ''}" for d, t, k in sorted(g))} for m, g in sorted(G.items())]; d = T_.save(ctx, f"My {y}", "private", S_, key=f"year:{y}", private=True, of=[r["id"] for r in own])
    return T_.answer(d, f"My {y}: {n_(len(own), 'thing')} in {n_(len(G), 'month')}. It is private and stays on this computer." + (f" {n_(theirs, 'thing')} from client work left out, names and all." if theirs else "") + (f" Left out as you said: {drop}." if drop else "") + " Take out anything else with: my year in review without, and the word.", months={m: [t for _, t, _ in g] for m, g in G.items()}, left_out=theirs)
