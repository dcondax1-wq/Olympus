"""The rest of the day: tomorrow in blocks, a time that suits everybody, a late appointment, renewals, a trip, meals and the shopping, chores, things to give back, service dates, how a goal goes, the end of the
day, a free afternoon. Food, chores and dates come from what he said or from a file; what is missing is asked, an amount or an opening time is never made up."""
import datetime as dt, json, re, time, zoneinfo
from . import connections as C, context, missions, search as S, store, tools, tools_accounts as A, tools_day as D, when as clock
from .context import one
from .tools import Refused, tool
from .tools_work import first_tomorrow, holiday, open_, rank, today0

T = {"type": "string"}; PLAN, ME, MONEY = "Planning", "Missions and memory", "Markets and money"; DAY = 86400
n_ = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"; cap = lambda s: s[:1].upper() + s[1:]; day_ = lambda t: clock.say(t, False); hm = lambda t: store.nice(dt.datetime.fromtimestamp(t), "%I:%M %p")
iso9 = lambda d: dt.datetime.combine(d, dt.time(9)).astimezone().isoformat(timespec="minutes"); join = lambda L: ", ".join(L[:-1]) + " and " + L[-1] if len(L) > 1 else "".join(L)
def put_task(title, due, why, key, **d): return store.put("task", {"title": title[:160], "status": "open", "due": due, "why": why, "room": "", **d}, key=key, by="jarvis", source=d.get("of") or "said")


# ------------------------------------------------------------------ the day
@tool("day_make", "Put the important tasks of a day into real free time", PLAN, "write", {"when": T}, need=["when"], hear=[r"^(?:plan|build|make) (?:me )?(?:my |a plan for )?(?P<when>tomorrow|today|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?:'s (?:plan|day))?$"])
def day_make(ctx, when):
    note, now = A._need_calendar() if A._seen() or not open_() else " No calendar is read here, so I took the hours from nine to six as free.", A._now(); w = clock.at(when, now); d = w.start.date(); lo, hi = max(A.clock_(d, "09:00"), now.timestamp()), A.clock_(d, "18:00"); E = [e for e in A.between(w.start, w.start + dt.timedelta(1)) if e["busy"] and not e["day"] and dt.date.fromtimestamp(e["at"]) == d]
    over = [(a, b) for a, b in zip(E, E[1:]) if C.epoch(a["end"]) > b["at"]]; F = [[max(a, lo), min(b, hi)] for a, b in A.free(25, (d - now.date()).days + 1, weekend=True, gap=10) if b > lo and a < hi]; T_ = [t for t in rank(open_()) if not t["stuck"]]; out, left, most = [], [], 270
    for t in T_:
        n = min(D._size(t) or 45, 90); f = next((f for f in F if f[1] - f[0] >= n * 60), None)
        if not f or sum(b["minutes"] for b in out) + n > most: left.append(t); continue
        out.append({"task": t["id"], "title": t["title"] + (" (first part)" if (D._size(t) or 0) > 90 else ""), "start": A._iso(f[0]), "end": A._iso(f[0] + n * 60), "minutes": n, "guess": not D._size(t)}); f[0] += (n + 10) * 60
    out.sort(key=lambda b: b["start"]); p = store.put("plan", {"title": f"Plan for {d}", "status": "proposed", "blocks": out, "left": [t["id"] for t in left], "of": "day"}, key=f"day:{d}", by=ctx["agent"]); g = sum(b["guess"] for b in out)
    return {"say": f"{cap(day_(w.start.timestamp()))}: " + ("; ".join(f"{hm(C.epoch(b['start']))} {b['title']}, {clock.length(b['minutes'])}" for b in out) + "." if out else "no free time is left for a task." if T_ else "nothing on your list can be done yet.") + (f" {len(E)} appointments stay as they are." if len(E) > 1 else f" {E[0]['title']} stays as it is." if E else "") + (f" Careful: {over[0][0]['title']} and {over[0][1]['title']} overlap at {hm(over[0][1]['at'])}; one of them has to move." if over else "") + (f" For {n_(g, 'task')} I guessed 45 minutes." if g else "") + (f" Not in the plan: {join([t['title'] for t in left[:3]])}." if left else "") + (' Say "do the plan" to keep it.' if out else "") + note, "plan": p["id"], "blocks": out, "overlap": [[a["id"], b["id"]] for a, b in over], "items": [store.get(b["task"]) for b in out], "left": [t["id"] for t in left]}


@tool("day_brief", "The day in one look: what comes first and why, each with the record it is from; what could not be read is said", PLAN, "read", {}, hear=[r"^(?:brief me|give me a brief(?:ing)?) (?:on|about|for) (?:today|my day|the day)$", r"^what matters(?: most)? today$", r"^(?:what does|how does) my day look(?: like)?$"])
def day_brief(ctx):
    from .tools_quick import birthdays_soon
    rows, gaps, E = [], [], []; now = A._now()
    try: note = A._need_calendar(); E = [e for e in A.between(now, max(now.replace(hour=23, minute=59), now + dt.timedelta(hours=8))) if e["busy"]]; gaps += [note.strip()] if note else []
    except Refused: gaps.append("The calendar is not connected, so I do not know your appointments.")
    T_ = [t for t in rank(open_()) if t["urgent"] >= 40 or t["because"]][:5]; mail = [t for t in store.find("thread", scope="real", limit=2000) if t.get("state") == "needs you"][:3]; now_ = time.time(); bad = [r["name"] for r in C.rows() if r["state"] in ("expired", "error")]
    rows += [{"title": e["title"], "when": e["at"], "why": f"at {hm(e['at'])}" if not e["day"] else "all day", "from": e["id"], "kind": "event", "points": 90 if 0 <= e["at"] - now_ < 2 * 3600 else 30} for e in E] + [{"title": t["title"], "why": ", ".join(t["because"]) + (f"; {t['stuck'][1]}" if t["stuck"] else ""), "from": t["id"], "source": t["source"], "kind": "task", "points": t["points"]} for t in T_] + [{"title": t["title"], "why": f"{t['msgs'][-1].get('name') or 'somebody'} waits for an answer", "from": t["id"], "kind": "thread", "points": 45} for t in mail]
    rows.sort(key=lambda r: -r["points"]); first = next((t for t in T_ if not t["stuck"]), None); gaps += [f"{join(bad)} could not be read."] if bad else []
    return {"say": (f"First: {first['title']}" + (f" ({', '.join(first['because'])})" if first["because"] else "") + ". " if first else "") + (f"Appointments: {'; '.join(e['title'] + ('' if e['day'] else ' at ' + hm(e['at'])) for e in E[:5])}. " if E else "" if gaps else "No appointments today. ") + (f"Also: {'; '.join(t['title'] for t in T_ if t is not first)}. " if len(T_) > 1 else "") + (f"{n_(len(mail), 'mail')} waits for you. " if mail else "") + " ".join([*birthdays_soon(), *gaps]), "rows": rows, "first": first, "gaps": gaps, "items": [x for r in rows[:8] if (x := store.get(r["from"]))]}


ZONES = lambda: getattr(zoneinfo, "available_timezones")()
def zone_of(place): k = place.strip().lower(); z = D.CITY.get(k) or next((n for n in sorted(ZONES()) if "/" in n and n.split("/")[-1].lower().replace("_", " ") == k), None); return z
@tool("person_zone", "Keep where somebody lives or works, and their hours", PLAN, "write", {"who": T, "place": T, "from_": T, "to": T}, need=["who"], hear=[r"^(?P<who>[\w' .-]+?) (?:lives|works|sits|is based) in (?P<place>[\w .'-]+?)(?: from (?P<from_>[\w: ]+?) to (?P<to>[\w: ]+?))?$", r"^(?P<who>[\w' .-]+?) works from (?P<from_>[\w: ]+?) to (?P<to>[\w: ]+?)$"])
def person_zone(ctx, who, place="", from_="", to=""):
    c = one("contact", who, "who"); z = zone_of(place) if place else c.get("zone")
    if place and not z: raise Refused(f"I do not know the time zone of {place}. Say a bigger city near it.", "bad_input")
    def h(s, pm): m = re.match(r"(\d{1,2})(?::(\d\d))? ?([ap]m)?", s.strip().lower()); k = int(m[1]) if m else None; return None if k is None else f"{(k % 12 + 12) if (m[3] == 'pm' or not m[3] and pm and k < 9) else k % 24 if m[3] != 'am' else k % 12:02d}:{m[2] or '00'}"
    H = [h(from_, False), h(to, True)] if from_ and to else c.get("hours"); c = store.put("contact", {"zone": z, **({"hours": H} if H else {})}, id=c["id"], by="owner"); return {"say": f"Noted: {c['name']}" + (f" is in {place.strip().title()}" if place else "") + (f", {H[0]} to {H[1]} their time" if H else "") + ".", "record": c}
@tool("meet_find", "Find a time that suits everybody: his calendar and their working hours where they are", PLAN, "read", {"who": T, "when": T, "length": T}, need=["who"], hear=[r"^(?:find|suggest|look for)(?: me)? (?:a |some |the best )?(?:time|slot|slots|times|hour)(?: to (?:meet|talk|speak))? (?:for (?:me and )?|with )(?P<who>(?!an? |the |my |our ).+?)(?: (?P<when>(?:next|this) week|tomorrow|(?:on |next )?(?:mon|tues|wednes|thurs|fri)day))?(?: for (?P<length>.+?))?$"])
def meet_find(ctx, who, when="this week", length=""):
    note, now, n = A._need_calendar(), A._now(), clock.minutes(length) or 30; P = [one("contact", x.strip(), "who") for x in re.split(r",| and ", who) if x.strip() and x.strip().lower() not in ("me", "myself")]; w = clock.at("rest of the week" if when == "this week" else re.sub(r"^on ", "", when), now); lo = max(w.start.timestamp(), now.timestamp() + 3600) if w else now.timestamp(); hi = (w.end or w.start + dt.timedelta(1)).timestamp() if w else lo + 7 * DAY
    def local(c, t): return dt.datetime.fromtimestamp(t, zoneinfo.ZoneInfo(c["zone"])) if c.get("zone") else dt.datetime.fromtimestamp(t)
    def fits(c, t): a, b = local(c, t), local(c, t + n * 60 - 1); h = c.get("hours") or ["09:00", "17:00"]; return a.weekday() < 5 and a.date() == b.date() and h[0] <= f"{a:%H:%M}" and f"{b:%H:%M}" < h[1]
    out, days = [], set()
    for a, b in A.free(n, int((hi - now.timestamp()) // DAY) + 2, "07:00", "21:00", gap=10):
        t = max(a, -(-lo // 1800) * 1800)
        while t + n * 60 <= min(b, hi) and len(out) < 12:
            if all(fits(c, t) for c in P): out.append(t); break
            t += 1800
    best = [t for t in out if (d := dt.date.fromtimestamp(t)) not in days and not days.add(d)][:3]; there = lambda t: "; ".join(f"{hm_(local(c, t))} for {c['name'].split()[0]}" + (f" ({c['zone'].split('/')[-1].replace('_', ' ')})" if c.get("zone") else "") for c in P if c.get("zone")); blind = [c["name"] for c in P if not c.get("zone")]
    sh = [c for c in P if c.get("zone") and best and local(c, now.timestamp()).utcoffset() - dt.datetime.fromtimestamp(now.timestamp()).astimezone().utcoffset() != local(c, best[0]).utcoffset() - dt.datetime.fromtimestamp(best[0]).astimezone().utcoffset()]
    return {"say": (f"{n_(len(best), 'time')} for {clock.length(n)}: " + "; ".join(clock.say(t) + (f", {there(t)}" if there(t) else "") for t in best) + "." if best else f"No time in that week suits {join([c['name'] for c in P])} and you.") + (f" The clocks change in between, so the difference to {sh[0]['name'].split()[0]} is not the usual one; I counted with it." if sh else "") + (f" I do not know where {join(blind)} {'is' if len(blind) == 1 else 'are'}, so I took your time. Say, for example: {blind[0]} lives in Lisbon." if blind else "") + " I cannot see their calendars." + note, "times": [A._iso(t) for t in best], "there": [{c["name"]: local(c, t).isoformat(timespec="minutes") for c in P} for t in best], "clocks_change": bool(sh), "items": P}
hm_ = lambda x: store.nice(x, "%I:%M %p")


@tool("day_late", "An appointment runs late: plan the rest of the day around it", PLAN, "write", {"what": T, "late": T}, need=["what"], hear=[r"^(?!which\b|what\b|who\b|how\b|when\b|why\b|is\b|nothing\b)(?:my |the )?(?P<what>.+?) (?:is|runs|is running|starts) (?:about )?(?P<late>.*?) ?(?:late|behind|over)(?:[,.;]? (?:please )?(?:replan|fix|save) (?:my |the )?(?:rest of the )?day)?$"])
def day_late(ctx, what, late=""):
    note, now, n = A._need_calendar(), A._now(), clock.minutes(late) or 30; m = re.fullmatch(r"(\d{1,2})(?::(\d\d))?(?: ?o'?clock)?(?: ?([ap])m)?(?: (?:call|meeting|appointment))?", what.strip().lower()); E = [e for e in A.between(now - dt.timedelta(hours=12), now + dt.timedelta(1)) if not e["day"] and e["busy"] and dt.date.fromtimestamp(e["at"]) == now.date()]
    e = next((x for x in E if (h := dt.datetime.fromtimestamp(x["at"])).hour % 12 == int(m[1]) % 12 and h.minute == int(m[2] or 0)), None) if m else next((x for x in E if x["id"] == one("event", what, "what")["id"]), None)
    if not e: raise Refused(f"I see no appointment today for {what}.", "bad_input")
    end = C.epoch(e["end"]) + n * 60; hit = [x for x in E if x["id"] != e["id"] and x["at"] >= e["at"] and x["at"] < end]; stop = A.clock_(now.date(), "18:00" if now.hour < 17 else "22:00"); F = [(max(a, end), min(b, stop)) if a < end and b > e["at"] else (a, min(b, stop)) for a, b in A.free(15, 1, "00:00", "22:00", True, rules=False) if a < stop]; F = [f for f in F if f[1] - f[0] >= 900]
    today = [t for t in D._open_tasks() if (D._due(t) and dt.date.fromtimestamp(D._due(t)) <= now.date()) or t.get("planned", "")[:10] == str(now.date())]; B, no = D._fit([{**t, "due": t["due"] if t.get("hard") else ""} for t in today], F); hard = [t for t in no if t.get("hard")]; nxt = next((a for a, _ in A.free(30, 7) if dt.date.fromtimestamp(a) > now.date()), None); mv = [{"task": t["id"], "title": t["title"], "to": str(dt.date.fromtimestamp(nxt))} for t in no if not t.get("hard")] if nxt else []
    p = store.put("plan", {"title": f"Rest of {now.date()}", "status": "proposed", "blocks": B, "moves": mv, "of": "day"}, key=f"day:{now.date()}", by=ctx["agent"]); fixed = lambda x: bool(x.get("with") or x.get("client") or len(x.get("seen") or {}) and any(y.get("who") for y in x["seen"].values()))
    return {"say": f"{e['title']} then ends about {hm(end)}. " + (f"{hit[0]['title']} at {hm(hit[0]['at'])} is hit: " + ("other people are in it, so I do not move it; tell them, or leave earlier. " if fixed(store.get(hit[0]["id"])) else "you could move it. ") if hit else "No other appointment is hit. ") + ("After it: " + ", ".join(f"{b['title']} at {hm(C.epoch(b['start']))}" for b in B) + ". " if B else "") + (f"To {day_(nxt)}: {join([x['title'] for x in mv])}. " if mv else "") + (f"Cannot move and does not fit: {join([t['title'] for t in hard])}. " if hard else "") + ('Say "do the plan" to keep it.' if B or mv else "") + note, "plan": p["id"], "blocks": B, "moves": mv, "hit": [x["id"] for x in hit], "stuck": [t["id"] for t in hard], "ends": end}


@tool("goal_show", "How a goal goes, and what comes next", PLAN, "read", {"goal": T}, hear=[r"^(?:how is|how's|how are|show|review|check) (?:my |the )?(?P<goal>(?:.+ )?goals?)(?: (?:going|doing|coming along|to .+))?$", r"^am i on (?:track|the way)(?: with (?:my |the )?(?P<goal>.+?))?$"])
def goal_show(ctx, goal=""):
    w = re.sub(r"\b(?:goals?|personal|my|the|of|to)\b", " ", goal, flags=re.I).strip(); L = context.named(w, ("goal",)) if w else store.find("goal", status="active", limit=20)
    if not L: raise Refused("You have no goal yet. Say: my goal is to, and what you want.", "bad_input")
    out = []
    for g in L[:3]:
        M = sorted(store.find("target", goal=g["id"], limit=500), key=lambda x: x["week"]); H = [h["at"] for h in store.history(g["id"]) if h["data"].get("done")] + ([g["at"]] if g.get("done") else []); past = [x for x in M if x["due"] <= str(dt.date.today())]; want = past[-1]["total"] if past else 0; n = next((x for x in M if x["total"] > (g.get("done") or 0)), None); old = (time.time() - (max(H) if H else g["made"])) / DAY; miss = [x for x in past if x["status"] != "done"]
        out.append(f"{g['title']}: " + (f"{g.get('done') or 0} of {g['number']}" if g.get("number") else "no number to count yet") + (", " + ("on the way" if (g.get("done") or 0) >= want else f"{want - (g.get('done') or 0)} behind") if M else "") + "." + (f" You have never told me a number since {day_(g['made'])}, so this may be wrong: how many do you have?" if not H and past else f" Your last number is {old:.0f} days old: how many do you have now?" if H and old > 8 else "") + (f" Next: {n['total']} by {day_(C.epoch(n['due']))}." if n else " No weekly plan yet; say: turn this goal into a weekly plan." if not M else ""))
    return {"say": " ".join(out), "items": L[:3], "stale": old > 8, "missed": [x["id"] for x in miss]}


@tool("day_close", "End the workday: what is open, drafts that are not finished, and the first thing tomorrow", ME, "write", {}, hear=[r"^(?:close|end|finish|wrap up) (?:the |my )?(?:work ?day|day)$", r"^(?:i am|i'm) done for today$", r"^call it a day$"])
def day_close(ctx):
    bad, L = [], []
    for d in store.find("draft", scope="real", limit=500):
        if d.get("status") in ("draft", "editing", "unsaved") and d["at"] > time.time() - 3 * DAY: L.append(d)
    for d in L:
        if d.get("status") == "unsaved" or d.get("pending"):
            try: store.put("draft", {"text": d.get("pending") or d.get("text") or "", "pending": None, "status": "draft"}, id=d["id"], by=ctx["agent"])
            except Exception as e: bad.append((d, "the disk is full" if "full" in str(e) else type(e).__name__))
    T_ = [t for t in open_() if D._due(t) and D._due(t) < today0() + DAY]; r = first_tomorrow(ctx); ok = not bad and store.get(r["handoff"]["id"]) is not None
    return {**r, "say": ("The day is closed. " if ok else f"Not closed yet: {join([missions.name(d) for d, _ in bad])} could not be saved ({bad[0][1]}). It is still only on your screen, so keep that page open and copy it. ") + (f"Still open from today: {join([t['title'] for t in T_[:4]])}. " if T_ else "Nothing from today is open. ") + (f"Drafts to finish: {join([missions.name(d) for d in L[:3]])}. " if L else "") + r["say"], "closed": ok, "open": [t["id"] for t in T_], "drafts": [d["id"] for d in L], "not_saved": [d["id"] for d, _ in bad]}


# ------------------------------------------------------------------ things that come back
def add(d, every, k=1): y, m = d.year + (d.month - 1 + {"month": 1, "quarter": 3, "year": 12}.get(every, 0) * k) // 12, (d.month - 1 + {"month": 1, "quarter": 3, "year": 12}.get(every, 0) * k) % 12 + 1; return d + dt.timedelta(7 * k) if every == "week" else dt.date(y, m, min(d.day, [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]))
@tool("trial_note", "Keep a free trial: when it ends and what it costs then", MONEY, "write", {"what": T, "day": T, "amount": T, "every": T}, need=["what", "day"], hear=[r"^(?:my |the )?(?P<what>[\w .&'-]+?) trial (?:ends|runs out|is over|runs until)(?: on)? (?P<day>.+?)(?:,? (?:then|after that)(?: it(?:'s| is| costs))? (?P<amount>\$?[\d.,]+)(?: (?:a|per|every) (?P<every>week|month|year))?)?$"])
def trial_note(ctx, what, day, amount="", every="month"):
    from .tools_money import cents, usd
    w = clock.at(day)
    if not w: raise Refused("When does it end?", "which", slot="day", want="time", args={"what": what, "amount": amount, "every": every})
    c = cents(amount)[0] if amount else 0; r = store.put("subscription", {"title": what.strip(), "payee": what.lower().strip(), "cents": c, "currency": "USD", "every": every, "next": str(w.start.date()), "trial": str(w.start.date()), "since": str(dt.date.today()), "status": "on"}, key=what.lower().strip(), by="owner", source="you"); return {"say": f"Noted: the {what.strip()} trial ends {day_(w.start.timestamp())}" + (f", then {usd(c)} a {every}" if c else "; what it costs then is not on file") + ". I put it with your renewals.", "record": r}
@tool("renewals_show", "Which subscriptions and contracts renew next, and what they cost", MONEY, "read", {"days": {"type": "integer", "minimum": 1, "maximum": 400}}, hear=[r"^(?:which|what) (?:subscriptions?|contracts?|things?|services?|tools?)? ?(?:renews?|renew(?:al)?s?|charges? again)(?: (?:soon|next|this month|next month))?(?: and (?:what|when) .+)?$", r"^(?:show|list|track) (?:me )?(?:my |the |all )?(?:recurring |upcoming )?renewals$", r"^when do my subscriptions renew$"])
def renewals_show(ctx, days=60):
    from .tools_money import low, pays, usd
    now, P, out, early, blind = dt.date.today(), pays(), [], [], []
    for r in [*store.find("subscription", scope="real", limit=1000), *store.find("agreement", scope="real", limit=1000)]:
        if r.get("status", "on") not in ("on", "active") or r["kind"] == "agreement" and not (r.get("auto") or r.get("until")): continue
        d = r.get("next") or r.get("until"); hit = [p for p in P if p["cents"] < 0 and low(r.get("payee") or r["title"]) in low(p["text"])]
        if r.get("trial") and (x := next((p for p in sorted(hit, key=lambda p: p["date"]) if r.get("since", "") <= p["date"][:10] < r["trial"]), None)): early.append((r, x)); d = str(add(dt.date.fromisoformat(x["date"][:10]), r.get("every") or "month"))
        if not d: blind.append(r); continue
        x = dt.date.fromisoformat(d[:10]); k = 0
        while x < now and r.get("every") and k < 500: k += 1; x = add(dt.date.fromisoformat(d[:10]), r["every"], k)
        if now <= x <= now + dt.timedelta(days): out.append({"id": r["id"], "kind": r["kind"], "title": missions.name(r), "day": str(x), "cents": r.get("cents") or 0, "every": r.get("every"), "trial": bool(r.get("trial")) and not any(e[0]["id"] == r["id"] for e in early)})
    out.sort(key=lambda x: x["day"]); total = sum(x["cents"] for x in out)
    return {"say": (f"{n_(len(out), 'renewal')} in the next {days} days, {usd(total)} in all: " + "; ".join(f"{x['title']} {day_(C.epoch(x['day']))}, " + (usd(x["cents"]) if x["cents"] else "price not on file") + (" (the free trial ends)" if x["trial"] else "") for x in out[:6]) + "." if out else f"Nothing renews in the next {days} days.") + "".join(f" {r['title']} charged {usd(-p['cents'])} on {day_(C.epoch(p['date'][:10]))} already, though the trial ran until {day_(C.epoch(r['trial']))}: ask them for it back if you did not agree." for r, p in early) + (f" No renewal day on file: {join([missions.name(r) for r in blind[:3]])}." if blind else ""), "items": out, "early": [r["id"] for r, _ in early], "total": total}


@tool("return_track", "Keep until when something can go back, with its receipt", PLAN, "write", {"what": T, "days": {"type": "integer", "minimum": 1, "maximum": 400}, "bought": T, "receipt": T}, need=["what", "days"], hear=[r"^(?:track|note|keep) (?:the )?return (?:of|for) (?:the |my )?(?P<what>.+?)(?:,? bought (?:on )?(?P<bought>.+?))?,? (?:within |for |in )?(?P<days>\d+) days$", r"^i can return (?:the |my )?(?P<what>.+?) (?:within|for|in) (?P<days>\d+) days(?:,? (?:i )?bought (?:it )?(?:on )?(?P<bought>.+?))?$"])
def return_track(ctx, what, days, bought="", receipt=""):
    from .tools_money import pays
    W = set(context.words(what)); f = store.get(receipt) if receipt else next((x for x in store.find("file", scope="real", limit=5000) if re.search(r"receipt|invoice|order", x["title"], re.I) and W & set(context.words(re.sub(r"[_.-]+", " ", f"{x['title']} {S.body(x)[:2000]}")))), None); w = clock.at(re.sub(r"^on ", "", bought)) if bought else None; src = "you said so"
    if not w and f and (m := re.search(r"20\d\d-\d\d-\d\d", S.body(f))): w = clock.at(m[0]); src = f"it is on {f['title']}"
    if not w and (p := next((p for p in sorted(pays(), key=lambda p: p["date"], reverse=True) if p["cents"] < 0 and W & set(context.words(p["text"]))), None)): w = clock.at(p["date"][:10]); src = f"the payment to {p['text'][:40]}"
    if not w: raise Refused(f"When did you buy the {what}? Without that day I cannot say when the {days} days are over.", "which", slot="bought", want="time", args={"what": what, "days": days, **({"receipt": receipt} if receipt else {})})
    b = w.start.date(); b = b if b <= dt.date.today() else dt.date(b.year - 1, b.month, b.day); end = b + dt.timedelta(days); r = store.put("return", {"title": f"Return the {what}", "bought": str(b), "days": days, "until": str(end), "from": src}, key=f"return:{what.lower()}:{b}", by="owner", source=f["id"] if f else "said")
    if end < dt.date.today(): return {"say": f"The {days} days for the {what} were over {day_(C.epoch(str(end)))}. Bought {day_(C.epoch(str(b)))}, {src}.", "record": r, "until": str(end), "task": None}
    t = put_task(f"Send the {what} back, or keep it", iso9(max(dt.date.today(), end - dt.timedelta(3))), f"The return ends {end}", f"return:{what.lower()}:{b}", of=r["id"], hard=True); store.link(t["id"], r["id"], "about"); f and [store.link(x["id"], f["id"], "receipt") for x in (t, r)]
    return {"say": f"The {what} can go back until {day_(C.epoch(str(end)))}. Bought {day_(C.epoch(str(b)))}, {src}. It is on your list for {day_(C.epoch(t['due']))}, three days before." + (f" The receipt {f['title']} is with it." if f else " I have no receipt for it; drop it into your folder and I link it."), "record": r, "task": t, "until": str(end), "items": [t, *([f] if f else [])]}


@tool("service_next", "The next service of a thing, from its manual or from what he says", PLAN, "write", {"what": T, "every": T, "last": T}, need=["what"], hear=[r"^(?:remind me to |schedule the |plan the )?(?:service|maintain|check|clean|descale|maintenance (?:of|for)) (?:the |my )?(?P<what>.+?) every (?P<every>(?:\d+ |two |three |six |twelve )?(?:days?|weeks?|months?|years?))(?:,? (?:last|the last time was)(?: (?:on|in|done))? (?P<last>.+?))?$", r"^(?:when is|schedule|plan) (?:the )?(?:next )?(?:service|maintenance) (?:of|for) (?:the |my )?(?P<what>.+?)(?: due)?(?:,? last (?:on |done )?(?P<last>.+?))?$"])
def service_next(ctx, what, every="", last=""):
    k = re.compile(r"every (\d+|one|two|three|six|twelve)? ?(day|week|month|year)s?|(once a|annual|yearly|monthly)[ -]?(week|month|year)?", re.I); W = set(context.words(what)); f = src = None
    if not every:
        for x in sorted(store.find("file", scope="real", limit=5000), key=lambda x: not re.search(r"manual|guide|instruction", x["title"], re.I)):
            t = S.body(x)
            if W & set(context.words(re.sub(r"[_.-]+", " ", x["title"]))) and (s := next((s for s in re.split(r"(?<=[.!?])\s+|\n", t) if re.search(r"servic|maint|clean|descal|check|inspect|replac", s, re.I) and k.search(s)), None)): f, every, src = x, k.search(s)[0], s.strip(); break
    m = k.search(every if every.lower().startswith(("every", "once", "annual", "yearly", "monthly")) else f"every {every}") if every else None
    if not m: raise Refused(f"How often does the {what} need service? I found no manual that says it.", "which", slot="every", want="text", args={"what": what, **({"last": last} if last else {})})
    n = clock.NUM.get(m[1].lower(), 0) or int(m[1]) if m[1] else 1; unit = (m[2] or m[4] or {"annual": "year", "yearly": "year", "monthly": "month"}.get((m[3] or "").lower(), "year")).lower(); old = next((x for x in store.find("service", limit=500) if x["key"] == f"service:{what.lower()}"), None); w = clock.at(last) if last else None; b = w.start.date() if w else dt.date.fromisoformat(old["last"]) if old and old.get("last") else None
    if b and b > dt.date.today(): b = dt.date(b.year - 1, b.month, b.day)
    d = (b or dt.date.today()); nxt = d + dt.timedelta(n * {"day": 1, "week": 7}[unit]) if unit in ("day", "week") else add(d, unit, n); r = store.put("service", {"title": f"Service the {what}", "every": f"{n} {unit}", "last": str(b) if b else None, "next": str(nxt), "says": src}, key=f"service:{what.lower()}", by="owner", source=f["id"] if f else "said"); t = put_task(f"Service the {what}", iso9(nxt), f"Every {n_(n, unit)}" + (f", says {f['title']}: \"{src[:120]}\"" if f else ""), f"service:{what.lower()}:{nxt}", of=r["id"]); store.link(t["id"], r["id"], "about"); f and store.link(t["id"], f["id"], "from")
    return {"say": f"{cap(what)}: every {n_(n, unit)}" + (f", from {f['title']}" if f else "") + (f". Last {day_(C.epoch(str(b)))}, next {day_(C.epoch(str(nxt)))}" if b else f". I do not know the last time, so I count from today: {day_(C.epoch(str(nxt)))}") + ("; that is overdue." if nxt < dt.date.today() else ". It is on your list."), "record": r, "task": t, "next": str(nxt), "items": [t, *([f] if f else [])]}


# ------------------------------------------------------------------ a trip
PACK = ["ID or passport", "phone and charger", "wallet and one spare card", "keys", "medicine you take", "toothbrush and wash bag"]
STEPS = [("Check your documents and the booking", 72), ("Wash and lay out what you take", 36), ("Check in online", 24), ("Pack, and charge everything", 13), ("Leave for the airport", 3)]
@tool("trip_plan", "A packing list and the steps before a trip, each with its hour; when the flight moves, they move", PLAN, "write", {"place": T, "when": T, "nights": {"type": "integer", "minimum": 0, "maximum": 90}, "days": {"type": "integer", "minimum": 1, "maximum": 90}}, need=["place"], hear=[r"^(?:make|write|prepare|give me) (?:me )?(?:a |my |the )?(?:packing|travel|trip) (?:list|checklist|plan) for (?:(?:my|a|an|the|our) )?(?:(?P<days>\d+)[- ]days? )?(?:(?:trip|visit|journey|weekend) (?:to |in )?)?(?P<place>(?!\d|a\b)(?:(?!\band\b)[\w .'-])+?)(?:,? (?:for )?(?P<nights>\d+) nights?)?(?:,? (?P<when>(?:on |next |this |in )?(?:tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day|week|\d[^a]*|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*(?: \d[\w, ]*)?)))?$", r"^i (?:fly|travel|go|am going|am flying) to (?P<place>[\w .'-]+?) (?P<when>(?:on |next |this |in )?(?:tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day|\d.*|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w* \d.*?))(?: for (?P<nights>\d+) nights?)?,? (?:what do i need|help me pack|make (?:me )?a list)$"])
def trip_plan(ctx, place, when="", nights=None, days=None):
    nights = days - 1 if days and nights is None else nights
    now = A._now(); e = next((x for x in A.between(now, now + dt.timedelta(120)) if re.search(rf"\b{re.escape(place.strip().lower())}\b", f"{x['title']} {x.get('place') or ''}".lower())), None); w = clock.at(re.sub(r"^on ", "", when)) if when else None
    if not e and (not w or w.day and w.end and (w.end - w.start).days > 1): raise Refused((f"On which day do you leave for {place}?" if w else f"When do you leave for {place}? I see no flight in your calendar."), "which", slot="when", want="time", args={"place": place, **({"nights": nights} if nights is not None else {})})
    go = e["at"] if e and not e["day"] else (w.start.replace(hour=9) if w and w.day else w.start if w else dt.datetime.fromtimestamp(e["at"]).replace(hour=9)).timestamp(); fly = bool(e and re.search(r"flight|fly|\b[A-Z]{2} ?\d{2,4}\b", e["title"])); n = nights if nights is not None else 2; r = store.put("trip", {"title": f"Trip to {place.strip().title()}", "event": e and e["id"], "go": go, "nights": n, "pack": [*PACK, f"clothes for {n_(n + 1, 'day')}", *(["plug adapter, if the sockets are different there"] if zone_of(place) and not zone_of(place).startswith("America") else [])], "guess": nights is None}, key=f"trip:{place.lower().strip()}:{dt.date.fromtimestamp(go)}", by="owner", source=e["id"] if e else "said"); L = []
    for t, h in STEPS:
        if not fly and "airport" in t: t = "Leave"
        if not fly and "Check in" in t: continue
        L.append(put_task(f"{t} ({place.strip().title()})", dt.datetime.fromtimestamp(max(go - h * 3600, time.time())).astimezone().isoformat(timespec="minutes"), f"{r['title']}, you leave {clock.say(go)}", f"{r['id']}:{h}", of=r["id"], before=h, hard=h <= 3)); store.link(L[-1]["id"], r["id"], "about")
    return {"say": f"{r['title']}, you leave {clock.say(go)}" + (f" ({e['title']})" if e else "") + f". To pack: {', '.join(r['pack'])}." + (" I took two nights; tell me if it is longer." if nights is None else "") + f" On your list: " + "; ".join(f"{t['title'].split(' (')[0]}, {clock.say(D._due(t))}" for t in L) + "." + (" If the flight moves, these move with it." if e else ""), "trip": r, "items": L, "pack": r["pack"]}
def trips(now=None):
    """a flight moved in the calendar: what hangs on it moves too, once, and he hears it"""
    for r in store.find("trip", limit=100):
        e = store.get(r.get("event") or "")
        if not e or r.get("over"): continue
        at = C.epoch(e["start"]) if len(e["start"]) > 10 else r["go"]; L = [t for t in store.find("task", limit=3000) if t.get("of") == r["id"] and t.get("status") == "open"]
        if e["gone"] or e.get("status") == "cancelled": store.put("trip", {"over": True}, id=r["id"], keep=False); missions.tell(f"{e['title']} was cancelled. {n_(len(L), 'task')} for {r['title'].lower()} {'is' if len(L) == 1 else 'are'} still on your list; say if they should go.", r["id"], urgent=True); continue
        if abs(at - r["go"]) < 60: continue
        [store.put("task", {"due": dt.datetime.fromtimestamp(max(at - t["before"] * 3600, now or time.time())).astimezone().isoformat(timespec="minutes"), "why": f"{r['title']}, you leave {clock.say(at)}"}, id=t["id"], by="jarvis") for t in L]; store.put("trip", {"go": at}, id=r["id"], by="jarvis"); missions.tell(f"{e['title']} moved to {clock.say(at)}. I moved {n_(len(L), 'step')} for {r['title'].lower()} with it.", r["id"], urgent=True)


# ------------------------------------------------------------------ food and the house
UNIT = {"g": ("g", 1), "gram": ("g", 1), "kg": ("g", 1000), "ml": ("ml", 1), "l": ("ml", 1000), "liter": ("ml", 1000), "litre": ("ml", 1000), "oz": ("g", 28.35), "ounce": ("g", 28.35), "lb": ("g", 453.6), "pound": ("g", 453.6), "cup": ("cup", 1), "tbsp": ("tbsp", 1), "tsp": ("tsp", 1), "can": ("can", 1), "clove": ("clove", 1), "slice": ("slice", 1), "": ("", 1)}
MEALS = {"Fried rice with egg": "200 g rice, 3 egg, 1 onion, 1 carrot, 2 tbsp soy sauce", "Spinach omelette": "4 egg, 100 g spinach, 30 g cheese", "Pasta with tomato sauce": "250 g pasta, 1 can tomato, 1 onion, 2 clove garlic, 30 g cheese", "Chickpea curry": "1 can chickpea, 1 can tomato, 200 ml coconut milk, 200 g rice, 1 onion", "Chicken with rice and spinach": "300 g chicken, 200 g rice, 150 g spinach, 1 onion", "Bean chili": "2 can bean, 1 can tomato, 1 onion, 1 pepper, 200 g rice", "Potato and egg pan": "500 g potato, 3 egg, 1 onion", "Tuna pasta": "250 g pasta, 1 can tuna, 1 onion, 100 g spinach", "Lentil soup": "200 g lentil, 2 carrot, 1 onion, 1 can tomato", "Salmon with potatoes": "300 g salmon, 500 g potato, 1 lemon", "Grilled cheese and tomato soup": "4 slice bread, 80 g cheese, 2 can tomato, 1 onion", "Peanut noodles": "250 g noodle, 60 g peanut butter, 2 tbsp soy sauce, 1 carrot", "Tofu stir fry": "300 g tofu, 200 g rice, 1 pepper, 2 carrot, 2 tbsp soy sauce", "Chicken tacos": "300 g chicken, 6 tortilla, 1 pepper, 80 g cheese, 1 onion"}
FAMILY = {"meat": "chicken beef pork turkey ham bacon", "fish": "salmon tuna shrimp cod", "dairy": "cheese milk butter cream yogurt", "nuts": "peanut almond walnut cashew nut", "nut": "peanut almond walnut cashew nut", "gluten": "pasta bread noodle tortilla flour soy", "egg": "egg", "vegetarian": "chicken beef pork turkey ham bacon salmon tuna shrimp cod", "vegan": "chicken beef pork turkey ham bacon salmon tuna shrimp cod egg cheese milk butter cream yogurt"}
sing = lambda w: re.sub(r"(?<=[^aiou]o|sh|ch)es$|(?<=[^s])s$", "", w.lower().strip()) if not w.lower().endswith(("ss", "us")) else w.lower()
def amounts(s):
    """"2 cups rice, 300 g flour and eggs" -> [(food, number or None, unit)]"""
    out = []
    for x in re.split(r",|\band\b|;|\n", re.sub(r"\ba (?=(?:can|cup|kg|pound|bag))", "1 ", s)):
        m = re.match(r"\s*(\d+(?:[.,]\d+)?|half an?|\d/\d)?\s*(?:(" + "|".join(sorted((k for k in UNIT if k), key=len, reverse=True)) + r")(?:s|es)?\b\.?)?\s*(?:of )?(?:some |a |an |the )?(.+)", x.strip(), re.I)
        if not m or not m[3].strip(): continue
        q = None if not m[1] else .5 if m[1].startswith("half") else int(m[1][0]) / int(m[1][2]) if "/" in m[1] else float(m[1].replace(",", ".")); u, f = UNIT[(m[2] or "").lower()]; out.append((" ".join(sing(w) for w in m[3].strip().split()), q * f if q else None, u))
    return out
def never():
    """what he does not eat, from what he told me -> {food: his words}"""
    out = {}
    for r in store.find("memory", scope="real", limit=3000):
        t = r["text"].lower()
        if r.get("state", "now") != "now" or not (m := re.search(r"\b(?:allergic to|allergy to|without|don'?t (?:eat|like|want)|do not (?:eat|like)|never eat|hates?|avoid|am (?:a )?(?=vegetarian|vegan))\b ?(?:any )?([\w ,]+)", t) or re.search(r"\bno ((?:meat|fish|dairy|nuts?|gluten|eggs?|pork|beef|chicken|shrimp|cheese|milk|onions?|garlic)[\w ,]*)", t)): continue
        for w in re.findall(r"[a-z]+", m[1]): [out.setdefault(x, r["text"]) for x in [sing(w), *FAMILY.get(w, FAMILY.get(sing(w), "")).split()]]
    return out
@tool("pantry_set", "Keep what food is in the house", PLAN, "write", {"what": T}, need=["what"], hear=[r"^(?:i have|we have|there is|there are) (?P<what>.+?) (?:in (?:the |my )?(?:pantry|fridge|kitchen|house)|at home)$", r"^(?:my |the )?pantry(?: has|:)? (?P<what>.+?)$"])
def pantry_set(ctx, what): L = amounts(what); [store.put("pantry", {"title": f, "qty": q, "unit": u}, key=f"pantry:{f}:{u}", by="owner") for f, q, u in L]; return {"say": f"Noted: {join([f for f, _, _ in L])} in the house.", "items": L}
show_ = lambda q, u: "" if q is None else f"{q / 1000:g} {'kg' if u == 'g' else 'l'} " if u in ("g", "ml") and q >= 1000 else f"{q:.0f} {u} " if u in ("g", "ml") else f"{q:g} {u}{'s' * (q > 1 and u not in ('', 'tbsp', 'tsp'))} ".replace("  ", " ")
@tool("meals_find", "What to cook from what is there, and what is missing", PLAN, "write", {"have": T, "without": T}, hear=[r"^what (?:can|could|should) (?:i|we) (?:cook|make|eat)(?: (?:tonight|today|this week|for dinner))?(?: (?:with|from|out of) (?P<have>.+?))?(?:,? without (?P<without>.+?))?$", r"^(?:plan|suggest) (?:some |my |the )?meals(?: (?:with|from|for) (?P<have>.+?))?(?:,? without (?P<without>.+?))?$"])
def meals_find(ctx, have="", without=""):
    H = amounts(have) if have and not re.search(r"\b(?:pantry|fridge|house|groceries|week)\b", have) else [(p["title"], p["qty"], p["unit"]) for p in store.find("pantry", limit=500)]
    if not H: raise Refused("What do you have? Say, for example: what can I cook with eggs, rice and spinach.", "which", slot="have", want="text")
    no = {**never(), **{x: "you just said" for w in re.findall(r"[a-z]+", without.lower()) for x in [sing(w), *FAMILY.get(w, "").split()]}}; have_ = {f for f, _, _ in H}; out, cut = [], []
    for name, s in MEALS.items():
        I = amounts(s); bad = next((w for f, _, _ in I for w in f.split() if w in no), None)
        if bad: cut.append((name, bad)); continue
        miss = [(f, q, u) for f, q, u in I if f not in have_ and not any(f in h.split() or h in f.split() for h in have_)]; out.append((len(miss) / len(I), len(miss), name, miss, I))
    out = [x for x in sorted(out, key=lambda x: x[:2]) if x[0] <= .6][:3]; p = store.put("meals", {"title": "Meals", "meals": [{"name": n, "needs": I} for _, _, n, _, I in out], "status": "proposed"}, key="meals", by=ctx["agent"]) if out else None; used = [f"{no[b]}" for n, b in cut if set(MEALS[n].split()) and any(h in MEALS[n] for h in have_)]
    return {"say": ("; ".join(f"{n}: " + (f"you miss {join([f'{show_(q, u)}{f}' for f, q, u in m])}" if m else "you have everything") for _, _, n, m, _ in out) + "." if out else "None of the simple meals I know fits that. Tell me two or three more things you have.") + (f" Left out because of what you do not eat ({used[0].rstrip('.')})." if used else "") + (" Amounts are for two people. Say: make a shopping list." if any(x[3] for x in out) else ""), "meals": [n for _, _, n, _, _ in out], "missing": {n: [f for f, _, _ in m] for _, _, n, m, _ in out}, "left_out": [n for n, _ in cut], "items": [p] if p else []}
@tool("shopping_make", "A shopping list from the planned meals, without what is there", PLAN, "write", {"extra": T}, hear=[r"^(?:make|write|prepare|give me) (?:me )?(?:a |my |the )?shopping list(?: (?:from|for) (?:my |the |these )?(?:meals?|meal plan|week|recipes))?(?: (?:with|and add|plus) (?P<extra>.+?))?$", r"^what (?:do i|should i) (?:need to )?(?:buy|shop)(?: for (?:the |these |my )?meals)?$"])
def shopping_make(ctx, extra=""):
    p = next(iter(store.find("meals", limit=1)), None); L = [tuple(x) for m in (p or {}).get("meals", []) for x in m["needs"]] + (amounts(extra) if extra else [])
    if not L and next(iter(store.find("list", "shopping", limit=1)), None): return tools.TOOLS["list_read"]["fn"](ctx, "shopping")                 # no meal plan, but he keeps a list by hand
    if not L: raise Refused("There is no meal plan yet, and nothing on your shopping list. Say: plan my meals, or: put milk on my shopping list.", "bad_input")
    need = {}; [need.setdefault(f, {}).setdefault(u, []).append(q) for f, q, u in L]; home = {}; [home.setdefault(x["title"], {}).__setitem__(x["unit"], x["qty"]) for x in store.find("pantry", limit=500)]; out, odd, ask = [], [], []
    for f, U in sorted(need.items()):
        for u, Q in U.items():
            q = sum(x or 0 for x in Q) or None; at = home.get(f) or {}
            if u in at and at[u] is None: ask.append(f); continue
            left = (q - at[u]) if u in at and q else q
            if at and u not in at: ask.append(f)
            if left is None or left > 0: out.append({"food": f, "qty": left, "unit": u})
        if len([x for x in out if x["food"] == f]) > 1: odd.append(f)
    r = store.put("list", {"title": "Shopping", "rows": out, "status": "open"}, key="shopping", by=ctx["agent"], source=p["id"] if p else "said")
    return {"say": (f"{n_(len({x['food'] for x in out}), 'thing')} to buy: " + ", ".join(f"{show_(x['qty'], x['unit'])}{x['food']}" for x in out) + "." if out else "You have everything.") + (f" {cap(join(odd))} is in there twice, because one recipe counts it in {join([x['unit'] or 'pieces' for x in out if x['food'] == odd[0]])}: I do not add those up." if odd else "") + (f" You have some {join(sorted(set(ask)))} at home, but I do not know if it is enough." if ask else ""), "rows": out, "apart": odd, "items": [r]}


@tool("chore_note", "Keep a weekly chore and how long it takes", PLAN, "write", {"what": T, "length": T}, need=["what"], hear=[r"^(?:add |new )(?:the |a )?chore:? (?P<what>.+?)(?:,? (?P<length>\d+ min\w*|half an hour|an hour))?$"])
def chore_note(ctx, what, length=""): r = store.put("chore", {"title": cap(what), "minutes": clock.minutes(length) or 20, "guess": not length}, key=f"chore:{what.lower()}", by="owner"); return {"say": f"Kept: {r['title']}, {clock.length(r['minutes'])} a week" + (" (my guess)." if not length else "."), "record": r}
@tool("chores_split", "Split the week's chores fairly between the people at home", PLAN, "write", {"what": T, "people": T, "away": T}, hear=[r"^(?:split|share|divide|organi[sz]e|plan) (?:the |our |this week's )?(?:household )?(?:chores|housework|household tasks)(?::? (?P<what>(?!between|for|among).+?))?(?: (?:between|among|for) (?P<people>.+?))?(?:[,;]? (?P<away>[\w ,]+?) (?:is|are) (?:away|not here|out|travelling|sick|busy)(?: this week)?)?(?: this week| for this week)?$"])
def chores_split(ctx, what="", people="", away=""):
    names = lambda s: [x.strip().title() for x in re.split(r",|\band\b", s) if x.strip() and x.strip().lower() not in ("me", "myself")] + (["You"] if re.search(r"\b(?:me|myself)\b", s, re.I) else []); home = next(iter(store.find("home", limit=1)), None); P = names(people) if people and people.strip().lower() not in ("this week", "the week") else (home or {}).get("people") or []
    if not P: raise Refused("Who lives with you? Say, for example: split the chores between Sam, Alex and me.", "which", slot="people", want="text", args={k: v for k, v in (("what", what), ("away", away)) if v})
    if what: [chore_note(ctx, m[1].strip(), m[2] or "") for x in re.split(r",|\band\b", what) if (m := re.match(r"(.+?)(?: (\d+ min\w*|half an hour|an hour))?$", x.strip()))]
    L = store.find("chore", limit=200); off = names(away) if away else []; here = [p for p in P if p not in off]
    if not L: raise Refused("Which chores? Say: split the chores dishes 20 minutes, vacuum and trash between Sam and me.", "which", slot="what", want="text", args={"people": people})
    store.put("home", {"title": "Who lives here", "people": P}, key="home", by="owner")
    if not here: return {"say": "Nobody is there this week, so the chores wait.", "split": {}, "items": L}
    last = (next(iter(store.find("chores", limit=1)), None) or {}).get("split") or {}; G = {p: [] for p in here}; sum_ = lambda p: sum(c["minutes"] for c in G[p])
    for c in sorted(L, key=lambda c: -c["minutes"]): p = min(here, key=lambda p: (sum_(p), c["title"] in last.get(p, []), here.index(p))); G[p].append(c)          # the longest first, to who has least; nobody the same twice if it is even
    split = {p: [c["title"] for c in v] for p, v in G.items()}; r = store.put("chores", {"title": f"Chores, week of {dt.date.today() - dt.timedelta(dt.date.today().weekday())}", "split": split, "away": off}, key=f"chores:{dt.date.today().isocalendar()[:2]}", by=ctx["agent"]); [put_task(c["title"], "", r["title"], f"{r['id']}:{c['id']}", of=r["id"]) for c in G.get("You", [])]
    return {"say": " ".join(f"{p}: {join([c['title'].lower() for c in v]) or 'nothing'} ({clock.length(sum_(p)) if v else '0 minutes'})." for p, v in G.items()) + (f" {join([x for x in off])} {'is' if len(off) == 1 else 'are'} away and {'gets' if len(off) == 1 else 'get'} none." if off else "") + (f" {n_(sum(bool(c.get('guess')) for c in L), 'length')} guessed." if any(c.get("guess") for c in L) else ""), "split": split, "minutes": {p: sum_(p) for p in here}, "items": [r]}


# ------------------------------------------------------------------ a free afternoon
WEEK = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
def hours(s, d):
    """the opening hours of one day from an OpenStreetMap text -> [("10:00", "17:00")], [] = closed, None = I cannot tell"""
    if not s or not s.strip(): return None
    if s.strip() == "24/7": return [("00:00", "24:00")]
    out = None; h = holiday(d)
    for r in [x.strip() for x in s.split(";") if x.strip()]:
        m = re.match(r"((?:(?:Mo|Tu|We|Th|Fr|Sa|Su|PH)(?:-(?:Mo|Tu|We|Th|Fr|Sa|Su))?(?:,\s*)?)+)?\s*(.*)", r); days, rest = (m[1] or "").strip(" ,"), m[2].strip()
        if re.search(r"[A-Z][a-z]{2} \d|week|sunrise|sunset|\"", r) or not re.fullmatch(r"(?:\d\d:\d\d-\d\d:\d\d(?:,\s*)?)+|off|closed|open|", rest): return None          # seasons and special rules: say so, do not guess
        hit = not days or h and "PH" in days
        for x in re.split(r",\s*", days) if days else ():
            a, _, b = x.partition("-")
            if a in WEEK: i, j = WEEK.index(a), WEEK.index(b or a); hit = hit or (i <= d.weekday() <= j if i <= j else d.weekday() >= i or d.weekday() <= j)
        if hit: out = [] if rest in ("off", "closed") else [tuple(x.split("-")) for x in re.findall(r"\d\d:\d\d-\d\d:\d\d", rest)] or out
    return [] if out is None else out
def places(where):
    """museums, parks, markets, gardens around a place, from the open map (one question, kept for a week). Replaced in tests"""
    from agency import osm
    try: g = osm.geocode(where); q = f"[out:json][timeout:60];nwr(around:9000,{g['lat']},{g['lon']})[name][opening_hours][~\"^(tourism|leisure|amenity|shop)$\"~\"^(museum|gallery|zoo|aquarium|garden|marketplace|arts_centre|cinema|water_park|bowling_alley|planetarium|botanical_garden|books)$\"];out center tags 80;"; r = osm.overpass(q, osm.endpoint_for(g.get("country", "us")))
    except (osm.SourceError, OSError, KeyError) as e: raise Refused(f"The map did not answer: {e}", "no_connection") from None
    return [{"name": t["name"], "kind": t.get("tourism") or t.get("leisure") or t.get("amenity") or t.get("shop"), "hours": t.get("opening_hours", ""), "checked": t.get("check_date:opening_hours") or t.get("check_date") or "", "url": t.get("website") or t.get("contact:website") or ""} for x in r.get("elements", []) if (t := x.get("tags") or {}).get("name")]
@tool("outing_plan", "Ideas for a free afternoon or weekend, with opening times that are on file", PLAN, "read", {"place": T, "when": T}, need=["place"], hear=[r"^(?:plan|suggest|find)(?: me| us)? (?:an? |some )?(?:weekend )?(?:outing|day out|trip|things to do|something to do)s? (?:in|near|around) (?P<place>[\w .'-]+?)(?: (?P<when>(?:on |this |next )?(?:weekend|today|tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?: (?:morning|afternoon|evening))?.*?))?$"])
def outing_plan(ctx, place, when="this weekend"):
    w = clock.at("saturday" if "weekend" in when else re.sub(r"^on ", "", when)); d = w.start.date() if w else clock.at("saturday").start.date(); part = next((p for p in ("morning", "afternoon", "evening") if p in when), None); lo, hi = {"morning": ("09:00", "12:00"), "afternoon": ("13:00", "18:00"), "evening": ("18:00", "22:00")}.get(part, ("10:00", "18:00")); L = places(place); h = holiday(d); ok, shut, blind = [], [], []
    for p in L:
        H = hours(p["hours"], d); fit = [(max(a, lo), min(b, hi)) for a, b in H or [] if min(b, hi) > max(a, lo)]
        (blind if H is None or h and "PH" not in p["hours"] and H else ok if fit else shut).append({**p, "open": H, "stay": fit[0] if fit else None})
    seen = set(); ok = [p for p in sorted(ok, key=lambda p: (p["kind"] in seen or seen.add(p["kind"]) or False, -int((p["checked"] or "0")[:4]))) ][:4]; busy = [e for e in A.between(dt.datetime.combine(d, dt.time()).astimezone(), dt.datetime.combine(d, dt.time(23, 59)).astimezone()) if e["busy"] and not e["day"] and f"{dt.datetime.fromtimestamp(e['at']):%H:%M}" < hi and f"{dt.datetime.fromtimestamp(C.epoch(e['end'])):%H:%M}" > lo]
    return {"say": f"{place.strip().title()}, {day_(C.epoch(str(d)))}. " + (f"It is {h}: many places close, and the map says it for only some. " if h else "") + ("; ".join(f"{p['name']} ({p['kind'].replace('_', ' ')}), open {p['open'][0][0]} to {p['open'][0][1]}" + (f", checked {p['checked']}" if p["checked"] else "") for p in ok) + "." if ok else "I found nothing that is surely open then.") + (f" Hours not sure, call first: {join([p['name'] for p in blind[:3]])}." if blind else "") + (f" {busy[0]['title']} is in your calendar at {hm(busy[0]['at'])}." if busy else "") + " Hours are from OpenStreetMap; look at the place's own page before you go.", "options": ok, "unsure": [p["name"] for p in blind], "closed": [p["name"] for p in shut], "day": str(d), "holiday": h}


def breaks(now=None):
    """a focus session is over: what waited during it comes in one piece"""
    now = now or time.time(); f = next((e for e in store.find("event", what="focus", limit=1)), None)
    if not f or f["status"] == "running" or f["id"] == store.meta("focus.told") or now - f["at"] > DAY: return
    store.meta("focus.told", f["id"]); a = C.epoch(f["start"]); L = list(dict.fromkeys(l["what"] for l in store.logs(limit=1000) if l["level"] == "held" and a <= l["at"] <= f["at"] + 5)); n = store.meta("notices") or {}
    if L and not n.get("at") and not missions.quiet(now): missions.say_now(f"While you were focused, {n_(len(L), 'thing')}: " + "; ".join(x.rstrip(".") for x in L[:3]) + ("." if len(L) < 4 else f"; and {len(L) - 3} more."), f["id"])
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ not in ("trips", "breaks")] + [trips, breaks]
