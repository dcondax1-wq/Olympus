"""Connections, calendar, mail, contacts, social drafts and money as tools for all three agents. Nothing here sends, posts, invites or pays:
a reply, an event and a post end as a draft or a file the owner uses himself."""
import csv, datetime as dt, hashlib, io, pathlib, re, threading, time
from . import connections as C, missions, store, when
from .adapters import files, google
from .tools import Refused, tool

WHO = {"type": "string", "enum": ["personal", "agency"]}
MAC, PLAN, AGENCY, MONEY = "Mac and Olympus", "Planning", "Agency", "Markets and money"
NAME = r"(?P<connection>(?:my |the )?(?:apple|google|gmail|drive|instagram|facebook|linkedin|tiktok|youtube|x|kalshi|github|spotify|weather|obsidian|claude code|gpt|ninjatrader|prop accounts|notes|reminders)\b[\w ]*)"
SAMPLES = pathlib.Path(__file__).parent / "adapters" / "samples"
_n = lambda n, one, many=None: f"{n} {one if n == 1 else many or one + 's'}"


# ------------------------------------------------------------------ connections
@tool("connection_list", "Show every connected account, its state and the sign-ins still to do", MAC, hear=[r"\b(show|list|check|what are)\b.*\b(connections|connected (accounts|services))\b", r"what (is|am i) (connected|signed in)"])
def connection_list(ctx):
    r = C.rows(); n = {k: sum(x["live"] == k for x in r) for k in ("live", "limited", "tested", "off")}
    seen = lambda x: f"{x['name']}{' as ' + x['account'] if x['account'] else ''}, read {C.ago(x['last_ok'])}"; ok, half = [x for x in r if x["state"] == "verified"], [x for x in r if x["state"] in ("limited", "authorized", "expired", "error") and (x["last_ok"] or x["last_try"] or x["state"] != "limited")]
    return {"say": f"{n['live']} live, {n['limited']} limited, {n['tested']} only tested, {n['off']} not connected." + (" Proven: " + "; ".join(map(seen, ok[:6])) + "." if ok else " Nothing is proven by a real read yet.") + (" Set up but not proven: " + "; ".join(f"{x['name']}, {x['why'].rstrip('.')}" for x in half[:4]) + "." if half else ""), "rows": r, "count": n, "todo": C.to_do(r)}


@tool("connection_check", "Test one connection with a harmless read", MAC, "read", {"connection": {}}, need=["connection"], hear=[r"(?:check|test) (?:the )?connection (?:to|with|of) " + NAME])
def connection_check(ctx, connection):
    connection = C.named(connection); r = C.check(connection); return {"say": f"{C.BY[connection]['name']} answered. {r['missing']}".strip()}


@tool("connection_sync", "Read what is new from one connection, or from every one whose turn it is", MAC, "write", {"connection": {}}, hear=[r"(?:sync|refresh|read) (?:everything|all my accounts|my accounts)", r"\bsync " + NAME])
def connection_sync(ctx, connection=None):
    if connection: connection = C.named(connection); C.sync(connection); return {"say": f"{C.BY[connection]['name']}: {C.pulse(connection)['runs'][-1]['say']}"}
    if store.meta("offline"): raise Refused("You are working offline, so I ask no outside service. Say go online again.", "stopped")
    out = C.sync_due(); bad = [C.BY[i]["name"] for i, ok in out if not ok]; return {"say": f"Read {_n(len(out) - len(bad), 'connection')}." + (f" No luck with {', '.join(bad)}." if bad else ""), "done": out}


@tool("connection_stop", "Turn one connection off: its jobs pause, everything else keeps working", MAC, "write", {"connection": {}}, need=["connection"], hear=[r"(?:disconnect|turn off the connection to) " + NAME])
def connection_stop(ctx, connection):
    connection = C.named(connection); end = C.off(connection); p = C.BY[connection]; more = {True: " Google was told to end the access.", False: " Google could not be reached to end the access: remove Olympus at myaccount.google.com/connections."}.get(end, "")
    return {"say": f"{p['name']} is off. What it brought stays, with its date.{more}"}


@tool("connection_resume", "Turn one connection on again", MAC, "write", {"connection": {}}, need=["connection"], hear=[r"(?:reconnect|turn on the connection to) " + NAME])
def connection_resume(ctx, connection): connection = C.named(connection); C.on(connection); s, why = C.state(connection); return {"say": f"{C.BY[connection]['name']} is on again. {why}".strip(), "state": s}


@tool("google_open", "Open Google's own sign-in in the browser for the personal or the agency account (read only)", MAC, "write", {"who": WHO, "parts": {"type": "array"}}, need=["who"], hear=[r"(connect|sign in to|link) (my |the )?(?P<who>personal|agency)( google| gmail)"])
def google_open(ctx, who, parts=None):
    parts = parts or list(google.SCOPES)
    if not all(isinstance(p, str) for p in parts) or set(parts) - set(google.SCOPES): raise Refused(f"The parts are: {', '.join(google.SCOPES)}.", "bad_input")
    if not C.vault.usable(): raise Refused("Start this on your Mac or PC: the sign-in is kept in its own safe place.", "not_ready")
    def done(got, mail):
        ids = [p["id"] for p in C.TABLE if p.get("who") == who and p["part"] in got]
        other = next((a for i in ids if (a := C.pulse(i).get("account")) and mail and a != mail), "")
        for i in ids: C.on(i); C.pulse(i, **({"hold": mail, "next": None} if other else {"account": mail, "hold": None, **({"since": None} if C.pulse(i).get("account") != mail else {})}))
        if other: missions.tell(f"You signed in as {mail}, but this connection was {other}. I read nothing. Sign in again with {other}, or say: use the new account."); return
        def first():
            for i in ids:
                try: C.sync(i)
                except Refused: pass                                 # the row shows why
        threading.Thread(target=first, daemon=True).start()
    google.sign_in(who, parts, done); return {"say": f"Google is open in your browser. Pick your {who} account and tick every box."}


@tool("calendar_hide", "Leave one calendar out of Olympus, or take it back in", PLAN, "write", {"connection": {}, "calendar": {}, "hide": {"type": "boolean"}}, need=["connection", "calendar", "hide"])
def calendar_hide(ctx, connection, calendar, hide): C.skip(connection, calendar, hide); return {"say": "That calendar is left out now." if hide else "That calendar is back with the next read."}


# ------------------------------------------------------------------ files he exported
def sender():
    """who a new mail draft is from: the mailbox he chose, as long as it is still that mailbox"""
    r = next(iter(store.find("rule", limit=1, about="mailbox")), None); at = r and C.pulse(f"gmail:{r['name']}").get("account"); return {"from": at, "box": r["name"]} if at else {}
def _exports():
    out = []
    for d in (pathlib.Path.home() / "Downloads", store.home() / "import"):
        try: out += [p for p in d.iterdir() if (p.suffix.lower() in files.KINDS or p.suffix.lower() == ".zip" and re.match(r"(?i)takeout|.*(calendar|ical|contacts|mail)", p.name)) and not p.is_symlink()]
        except OSError: pass
    return sorted(out, key=lambda p: -p.stat().st_mtime)


@tool("export_list", "Show the exported files in Downloads that Olympus can read", MAC, hear=[r"(?:look|what can you read) in (?:my )?downloads"])
def export_list(ctx): f = [{"name": p.name, "kind": files.KINDS.get(p.suffix.lower(), "zip"), "day": dt.date.fromtimestamp(p.stat().st_mtime).isoformat()} for p in _exports()[:40]]; return {"say": f"{_n(len(f), 'file')} I can read." if f else "No calendar, mail, contact or money file in Downloads.", "files": f}


def take(path, who, account="", scope="real", lo=None, hi=None):
    """one exported file -> records; returns {kind: new or changed}, notes"""
    now = dt.datetime.now(dt.UTC); lo, hi = lo or now - dt.timedelta(365), hi or now + dt.timedelta(730); got, notes = {}, []
    ids = {"calendar": f"google-calendar:{who}", "mail": f"gmail:{who}", "contacts": f"google-contacts:{who}", "money": "money"}; me = [m for m in (C.pulse(ids["mail"]).get("account"),) if m]
    for kind, name, f in files.open_all(path):
        if kind == "calendar": items, odd = files.calendar(f, name, lo, hi)
        elif kind == "mail": items, odd = files.mail(f, name, lo.timestamp(), me)
        elif kind == "contacts": items, odd = files.contacts(f, name), []
        else:
            if not account: raise Refused("Which account is this file from? Give it a short name, like Checking or Stripe.", "bad_input")
            items, odd = files.money(f, name); items = [(k, {**m, "account": account.strip().lower()}) for k, m in items]
        with store.db(): got[kind] = got.get(kind, 0) + C.save(ids[kind], items, scope=scope, file=True, me=me)
        notes += odd
        if scope == "real": C.pulse(ids[kind], file={"day": dt.date.today().isoformat(), "at": time.time(), "name": pathlib.Path(path).name}, kept=C.kept(ids[kind]))
    if not got: raise Refused("There is no calendar, mail, contact or money file in there.", "bad_input")
    return got, sorted(set(notes)), [ids[k] for k in got]


WORDS = {"calendar": ("event", "events"), "mail": ("message", "messages"), "contacts": ("contact", "contacts"), "money": ("payment", "payments")}


@tool("export_read", "Read a calendar, mail, contact or money file from Downloads. The same file twice adds nothing twice", MAC, "write", {"file": {"maxLength": 255}, "who": WHO, "account": {"maxLength": 60}}, need=["file"])
def export_read(ctx, file, who="personal", account=""):
    p = next((p for p in _exports() if p.name == file), None)
    if not p: raise Refused("I do not see that file in Downloads.", "bad_input")
    got, notes, _ = take(p, who, account); return {"say": "New or changed: " + ", ".join(_n(n, *WORDS[k]) for k, n in got.items()) + "." + (f" Note: {'; '.join(notes[:3])}." if notes else ""), "got": got, "notes": notes}


@tool("samples_try", "Run the made-up sample files through the real import, twice, to prove nothing doubles. Kept apart from your real data", MAC, "write", hear=[r"(?:run|try) the samples"])
def samples_try(ctx):
    a, b = dt.datetime(2026, 12, 1, tzinfo=dt.UTC), dt.datetime(2027, 6, 1, tzinfo=dt.UTC); run = lambda: [take(p, "agency", "sample bank", "sample", a, b) for p in sorted(SAMPLES.iterdir())]
    one, two = run(), run(); store.meta("sampled", sorted({i for _, _, ids in one for i in ids})); again = sum(sum(g.values()) for g, _, _ in two)
    return {"say": f"Samples only: {sum(sum(g.values()) for g, _, _ in one)} things read, {again} added the second time.", "first": [g for g, _, _ in one], "second": again, "scope": "sample"}


# ------------------------------------------------------------------ the day
def _now(): return dt.datetime.now().astimezone()
def _day(s=None):
    w = when.at(s or "today", _now())
    if not w: raise Refused("I do not know that day. Say tomorrow, Friday or 2026-12-30.", "bad_input")
    return dt.datetime.combine(w.start.date(), dt.time()).astimezone()


def between(lo, hi, scope="real"):
    """living events that touch lo..hi, in order, each once, with every source that shows it: the same title and hours in two calendars is one appointment with a "twin" """
    a, b = lo.timestamp(), hi.timestamp(); out, same = [], {}
    for e in store.find("event", scope=scope, limit=100000):
        if e.get("status") == "cancelled" or not e.get("start") or not (C.epoch(e["start"]) < b and max(C.epoch(e["end"]), C.epoch(e["start"]) + 1) > a): continue
        src = {k.removeprefix("file/").split("/")[0] for k, s in e.get("seen", {}).items() if s["status"] != "cancelled"}; names = sorted({C.BY[i]["name"] for i in src if i in C.BY}); key = (re.sub(r"\W+", " ", e["title"].lower()).strip(), C.epoch(e["start"]), C.epoch(e["end"])); x = same.get(key)
        if x and src and x["src"] and not src & x["src"]: x["src"] |= src; x["from"] = sorted({*x["from"], *names}); x["twin"] = [*x.get("twin", []), e["id"]]; continue
        x = same[key] = {**{k: e.get(k) for k in ("id", "title", "start", "end", "day", "place", "link", "status", "scope", "tz", "with")}, "busy": e.get("busy", True), "timer": bool(e.get("what")), "day": bool(e.get("day")), "from": names, "at": key[1], "src": src}; out.append(x)
    for x in out: del x["src"]
    return sorted(out, key=lambda e: (e["at"], not e["day"], e["title"]))


def _seen():
    """when a calendar was last really read; None = never"""
    return max((max(d.get("read") or 0, (d.get("file") or {}).get("at", 0)) for p in C.TABLE if p.get("part") == "calendar" for d in [C.pulse(p["id"])]), default=0) or None


def _need_calendar():
    at = _seen()
    if not at: raise Refused("I have not read a calendar yet, so I cannot say when you are free. Connect Apple Calendar first.", "not_ready")
    old = time.time() - at; return "" if old < 6 * 3600 else f" Your calendar was last read {_n(round(old / 3600), 'hour')} ago." if old < C.FRESH else f" Careful: your calendar was last read {_n(round(old / 86400), 'day')} ago."


@tool("agenda_show", "Show the appointments of a day or the next days, each once even when two calendars have it", PLAN, "read", {"day": {}, "days": {"type": "integer", "minimum": 1, "maximum": 62}},
      hear=[r"(what'?s|what is|what do i have|show|read)( me)?( on)?( my)? (calendar|agenda|appointments|meetings|schedule)(?:( for| on)? (?P<day>(?:next |this )?(?:today|tomorrow|\w+day|week)|\d{4}-\d\d-\d\d))?", r"(appointments|meetings) (?P<day>today|tomorrow)", r"(?:show|read|what(?:'s| is))(?: me)? (?P<day>today|tomorrow|\w+day)'?s (?:schedule|calendar|agenda|meetings|appointments)"])
def agenda_show(ctx, day=None, days=1):
    a = _day(day); days = 7 if "week" in (day or "") else days; ev = between(a, _day((a.date() + dt.timedelta(days)).isoformat())); at = _seen(); gone = missing()
    return {"say": (f"{_n(len(ev), 'appointment')}. " + ". ".join(f"{'All day' if e['day'] else _say(e['at']).split(', ')[-1]}: {e['title']}" for e in ev[:4]) + "." if ev else "Nothing on the calendar." if at else "No calendar is read here yet, so I do not know.") + (" No calendar has been read yet; this is only what is written down here." if ev and not at else "") + (f" {' and '.join(gone)} cannot be read right now, so something may be missing." if gone else ""), "events": ev, "read": at, "missing": gone}


def missing():
    """calendars that were read before and cannot be read now"""
    return [p["name"] for p in C.TABLE if p.get("part") == "calendar" and C.pulse(p["id"]).get("read") and (C.pulse(p["id"]).get("trouble") or C.paused(p["id"]))]


clock_ = lambda d, s: dt.datetime.combine(d, dt.time.fromisoformat(s)).astimezone().timestamp()
def free(minutes, days=7, start="09:00", end="18:00", weekend=False, gap=0, rules=True):
    now, out = _now(), []; ev = [(C.epoch(e["start"]) - gap * 60, C.epoch(e["end"]) + gap * 60) for e in between(now - dt.timedelta(1), now + dt.timedelta(days + 1)) if e["busy"] and not e["day"]]
    if rules: ev += [(clock_(now.date() + dt.timedelta(i), r["from"]), clock_(now.date() + dt.timedelta(i), r["to"])) for r in store.find("rule", scope="real", about="calendar", on=True) for i in range(days) if r.get("dow") in (None, (now.date() + dt.timedelta(i)).weekday())]       # "keep the morning clear"
    clock = clock_
    for i in range(days):
        d = now.date() + dt.timedelta(i)
        if d.weekday() > 4 and not weekend: continue
        at, last = max(clock(d, start), -(-now.timestamp() // 900) * 900), clock(d, end)
        for s, t in sorted((s, t) for s, t in ev if t > at and s < last) + [(last, last)]:
            if s - at >= minutes * 60: out.append((at, min(s, last)))
            at = max(at, -(-t // 900) * 900)
    return out


_iso = lambda t: dt.datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds")
_say = lambda t: f"{(d := dt.datetime.fromtimestamp(t)):%A, %B} {d.day}, {d.hour % 12 or 12}{d:%M}".replace(f"{d.hour % 12 or 12}{d:%M}", f"{d.hour % 12 or 12}:{d:%M} {'AM' if d.hour < 12 else 'PM'}")


@tool("free_find", "Find free times in the calendar", PLAN, "read", {"minutes": {"type": "integer", "minimum": 5, "maximum": 600}, "days": {"type": "integer", "minimum": 1, "maximum": 60}, "start": {}, "end": {}, "weekend": {"type": "boolean"}, "gap": {"type": "integer", "minimum": 0, "maximum": 120}}, need=["minutes"],
      hear=[r"when am i free(?: for)? (?P<minutes>\d+)", r"(?:find|show)(?: me)?(?: a)?(?: free)? (?P<minutes>\d+)[ -]min\w* (?:slot|gap|free)"])
def free_find(ctx, minutes, days=7, start="09:00", end="18:00", weekend=False, gap=0):
    note = _need_calendar()
    try: f = free(minutes, days, start, end, weekend, gap)
    except ValueError: raise Refused("Write the hours like 09:00.", "bad_input") from None
    return {"say": (f"{_n(len(f), 'free time')}, the first on {_say(f[0][0])}." if f else "No free time that long.") + note, "free": [{"start": _iso(a), "end": _iso(b)} for a, b in f]}


@tool("clash_find", "Find appointments that overlap", PLAN, "read", {"days": {"type": "integer", "minimum": 1, "maximum": 180}}, hear=[r"(calendar|appointment|meeting)s? (clash|conflict|overlap)", r"(clashes|conflicts|overlaps) in my calendar"])
def clash_find(ctx, days=14):
    note = _need_calendar(); a = _now(); ev = [e for e in between(a, a + dt.timedelta(days)) if e["busy"] and not e["day"]]
    hit = [[x, y] for i, x in enumerate(ev) for y in ev[i + 1:] if y["at"] < C.epoch(x["end"])]; return {"say": (f"{_n(len(hit), 'clash', 'clashes')}. First: {hit[0][0]['title']} and {hit[0][1]['title']}." if hit else "Nothing overlaps.") + note, "clashes": hit}


def _ics(events):
    esc = lambda s: re.sub(r"([\\;,])", r"\\\1", str(s)).replace("\r", "").replace("\n", "\\n"); utc = lambda t: dt.datetime.fromtimestamp(t, dt.UTC).strftime("%Y%m%dT%H%M%SZ"); out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Olympus//EN"]
    for e in events: out += ["BEGIN:VEVENT", f"UID:{e['uid']}", f"DTSTAMP:{utc(time.time())}", f"DTSTART:{utc(e['start'])}", f"DTEND:{utc(e['end'])}", f"SUMMARY:{esc(e['title'])}", *([f"DESCRIPTION:{esc(e['text'])}"] if e.get("text") else []), "END:VEVENT"]
    fold = lambda s: "\r\n ".join(s[i:i + 60] for i in range(0, len(s), 60)); return "\r\n".join(map(fold, [*out, "END:VCALENDAR", ""]))


@tool("event_plan", "Prepare an appointment or a focus block as a file you add to your calendar with one tap", PLAN, "write", {"title": {"maxLength": 200}, "start": {}, "minutes": {"type": "integer", "minimum": 5, "maximum": 1440}, "text": {"maxLength": 2000}, "on": {}}, need=["title", "start", "minutes"])
def event_plan(ctx, title, start, minutes, text="", on=""):                                  # on = the day he said before I asked for the hour
    try: a = C.epoch(start); day = len(start) < 13
    except ValueError:                                                                      # his own words: "tomorrow at 9:40"
        w = when.hour(on, start, _now())
        if not w: raise Refused(f"When does {title} start?", "which", slot="start", want="time", args={"title": title, "minutes": minutes}) from None
        a, day = w.start.timestamp(), w.day
    if day: raise Refused("At what hour?", "which", slot="start", want="time", args={"title": title, "minutes": minutes, "on": f"{dt.datetime.fromtimestamp(a):%Y-%m-%d}", **({"text": text} if text else {})})
    hit = [e["title"] for e in between(dt.datetime.fromtimestamp(a).astimezone(), dt.datetime.fromtimestamp(a + minutes * 60).astimezone()) if e["busy"] and not e["day"]]; uid = hashlib.sha256(f"{title}|{a}".encode()).hexdigest()[:20] + "@olympus.local"
    d = store.put("draft", {"type": "event", "title": title, "start": _iso(a), "end": _iso(a + minutes * 60), "text": text, "status": "draft"}, key=uid, by=ctx["agent"])
    return {"say": f"Ready: {title}, {_say(a)}. Add it to your calendar with one tap." + (f" It overlaps {', '.join(hit)}." if hit else "" if _seen() else " No calendar has been read, so I could not check for clashes."), "draft": d["id"], "clash": hit, "files": [{"name": "event.ics", "text": _ics([{"uid": uid, "start": a, "end": a + minutes * 60, "title": title, "text": text}])}]}


# ------------------------------------------------------------------ mail and people
@tool("mail_find", "Search the conversations Olympus knows, or show who waits for an answer", PLAN, "read", {"words": {"maxLength": 200}, "state": {"type": "string", "enum": ["needs you", "waiting for them", "for reading", "leave alone"]}, "who": WHO}, hear=[r"(search|find|look for)( in)? (my )?(mail|emails?|conversations?)( for| about| from)? (?P<words>.+)"])
def mail_find(ctx, words=None, state=None, who=None):
    who = who or store.meta("space"); t = store.find("thread", words, scope="real", limit=1000, **({"state": state} if state else {}), **({"box": who} if who else {})); t.sort(key=lambda t: -t["last"]["at"])
    return {"say": f"{_n(len(t), 'conversation')}." if t else "No conversation like that has been read yet.", "threads": [{**{k: x.get(k) for k in ("id", "title", "box", "state", "link", "who")}, "at": x["last"]["at"], "from": x["last"]["name"] or x["last"]["from"], "text": x["last"]["text"][:200]} for x in t[:50]]}


@tool("reply_write", "Write a reply as a draft on this computer. Nothing is sent", PLAN, "write", {"thread": {}, "text": {"maxLength": 8000}, "times": {"type": "boolean"}}, need=["thread"])
def reply_write(ctx, thread, text=None, times=False):
    t = store.get(thread)
    if not t or t["kind"] != "thread" or t["gone"]: raise Refused("I do not know that conversation.", "bad_input")
    if t["state"] == "leave alone": raise Refused("They asked not to be contacted, so I write nothing.", "denied")
    them = next((m for m in reversed(t["msgs"]) if not m["mine"]), None)
    if not them: raise Refused("Nobody has written to you in this conversation yet.", "bad_input")
    slots = [_say(a) for a, _ in free(30, 10)[:3]] if times and _seen() else []; first = (them["name"].split() or [""])[0]; note = _need_calendar() if times else ""
    body = text or f"Hi{' ' + first if first else ''},\n\nThank you for your message about \"{t['title']}\".\n\n[your answer]\n"
    if slots: body += "\n\nI am free:\n" + "\n".join(f"- {s}" for s in slots) + "\n"
    client = next((r["client"] or r.get("name", "") for r in store.linked(t["id"], "about") if r["kind"] in ("lead", "company", "project")), ""); mine = C.pulse(f"gmail:{t['box']}").get("account", "")
    d = store.put("draft", {"type": "mail", "title": f"Re: {t['title']}", "to": them["from"], "box": t["box"], "from": mine, "body": body, "thread": t["id"], "answers": them["mid"], "for": client, "status": "needs your answer" if "[your answer]" in body else "draft"}, key=f"reply:{t['id']}", scope=t["scope"], by=ctx["agent"]); store.link(d["id"], t["id"], "about")
    return {"say": (f"Draft ready from your {t['box']} mailbox" + (" with three free times" if len(slots) == 3 else "") + ". Copy it into your mail to send it." if d["body"] == body else "You changed this draft yourself, so your words stay.") + note, "draft": d["id"], "body": d["body"], "to": d["to"], "from": mine or f"your {t['box']} mailbox", "open": t.get("link", "")}


@tool("contact_compare", "Find contacts that may be the same person. It only shows them", PLAN, hear=[r"(double|duplicate) contacts"])
def contact_compare(ctx):
    by, out = {}, []
    for c in store.find("contact", scope="real", limit=100000):
        for k in [*c.get("emails", []), *c.get("phones", []), *([c["name"].lower()] if c.get("name") else [])]: by.setdefault(k, []).append(c)
    for k, cs in by.items():
        ids = sorted(c["id"] for c in cs)
        if len(ids) > 1 and ids not in [o["ids"] for o in out]: out.append({"ids": ids, "same": "email" if "@" in k else "phone" if k.isdigit() else "name", "people": [{"name": c.get("name", ""), "book": c["book"], "emails": c["emails"]} for c in cs]})
    return {"say": f"{_n(len(out), 'possible double')}. Nothing was changed." if out else "No doubles.", "pairs": out}


# ------------------------------------------------------------------ social: a draft belongs to one account, and is checked again before it leaves
@tool("social_add", "Add a social account Olympus may write drafts for", AGENCY, "write", {"platform": {"type": "string", "enum": [p["id"] for p in C.TABLE if p.get("social")]}, "handle": {"maxLength": 100}, "use": {"type": "string", "enum": ["personal", "business", "client"]}, "client": {"maxLength": 120}}, need=["platform", "handle", "use"])
def social_add(ctx, platform, handle, use, client="", scope="real"):
    handle, client = "@" + handle.strip().lstrip("@"), client.strip()
    if (use == "client") != bool(client): raise Refused("Say which client it belongs to." if use == "client" else "Only a client's account has a client name.", "bad_input")
    if any(a["use"] != use or a["client"] != client for a in store.find("account", scope=scope, platform=platform, handle=handle.lower())): raise Refused(f"{handle} is already listed for someone else.", "denied")
    a = store.put("account", {"platform": platform, "handle": handle.lower(), "title": f"{C.BY[platform]['name']} {handle}", "use": use}, key=f"{platform}:{handle.lower()}", client=client, scope=scope, by=ctx["agent"]); return {"say": f"{a['title']} added for {client or 'your ' + use + ' use'}.", "account": a["id"]}


def _wrong(d):
    """why this draft may not go out for the account it names, or "" """
    a = store.get(d.get("account", ""))
    if not a or a["gone"] or a["kind"] != "account": return "its account is no longer listed"
    if (a["client"], a["platform"], a["handle"], a["scope"]) != (d["client"], d["platform"], d["handle"], d["scope"]): return "its account changed since it was written"
    n = len(re.sub(r"https?://\S+", "x" * 23, d["text"]) if a["platform"] == "x" else d["text"]); return f"{n} characters, {C.BY[a['platform']]['name']} takes {C.BY[a['platform']]['limit']}" if n > C.BY[a["platform"]]["limit"] else ""


@tool("post_write", "Write one post as a draft per account. All accounts must belong to the same owner or client", AGENCY, "write", {"accounts": {"type": "array"}, "text": {"maxLength": 20000}, "campaign": {"maxLength": 80}, "when": {}}, need=["accounts", "text", "campaign"])
def post_write(ctx, accounts, text, campaign, when=""):
    acc = [store.get(a) if isinstance(a, str) else None for a in accounts]
    if not acc or any(not a or a["kind"] != "account" or a["gone"] for a in acc): raise Refused("One of those accounts is not listed.", "bad_input")
    if len({(a["client"], a["use"], a["scope"]) for a in acc}) > 1: raise Refused("Those accounts belong to different owners. Write one post per owner.", "denied")
    try: when = _iso(C.epoch(when)) if when else ""
    except ValueError: raise Refused("Write the time like 2026-12-30T14:00.", "bad_input") from None
    out = []
    with store.db():
        for a in acc:
            d = {"type": "post", "title": f"{a['title']}: {campaign}", "text": text, "campaign": campaign, "when": when, "account": a["id"], "platform": a["platform"], "handle": a["handle"], "status": "draft"}
            if (y := _wrong({**d, "client": a["client"], "scope": a["scope"]})): raise Refused(f"{a['title']}: {y}.", "bad_input")
            out.append(store.put("draft", d, key=f"post:{a['id']}:{campaign.lower()}", client=a["client"], scope=a["scope"], by=ctx["agent"])["id"])
    return {"say": f"{_n(len(out), 'draft')} ready for {', '.join(a['title'] for a in acc)}. Nothing is posted.", "drafts": out}


@tool("post_list", "Show the content calendar of one owner or client: drafts, planned, exported and posted apart", AGENCY, "read", {"client": {"maxLength": 120}})
def post_list(ctx, client=""):
    d = sorted(store.find("draft", scope="real", client=client, type="post", limit=2000), key=lambda d: d["when"] or "9"); return {"say": f"{_n(len(d), 'post')}.", "posts": [{**{k: x[k] for k in ("id", "title", "text", "when", "platform", "handle")}, "status": "planned" if x["status"] == "draft" and x["when"] else x["status"], "problem": _wrong(x)} for x in d]}


@tool("post_export", "Pack the drafts of one owner or client into files to post by hand", AGENCY, "write", {"client": {"maxLength": 120}, "campaign": {"maxLength": 80}})
def post_export(ctx, client="", campaign=None, scope="real"):
    all_ = [d for d in store.find("draft", scope=scope, client=client, type="post", limit=2000) if d["status"] != "posted" and campaign in (None, d["campaign"])]; bad = {d["id"]: w for d in all_ if (w := _wrong(d))}; good = sorted((d for d in all_ if d["id"] not in bad), key=lambda d: d["when"] or "9")
    if not good: raise Refused("Nothing is ready to export." + (f" Left out: {next(iter(bad.values()))}." if bad else ""), "bad_input")
    cell = lambda s: "'" + s if s[:1] in "=+-@\t" and s else s; f = io.StringIO(); w = csv.writer(f); w.writerow(["when", "platform", "account", "campaign", "text"]); w.writerows([[d["when"], C.BY[d["platform"]]["name"], cell(d["handle"]), cell(d["campaign"]), cell(d["text"])] for d in good])
    slug = lambda s: re.sub(r"[^\w-]+", "-", s).strip("-").lower()[:50] or "own"; out = [{"name": "posts.csv", "text": f.getvalue()}, *({"name": f"{i:02d}-{d['platform']}-{slug(d['handle'])}.txt", "text": f"POST AS: {d['title'].split(':')[0]}\nWHEN: {d['when'] or 'any time'}\n\n{d['text']}\n"} for i, d in enumerate(good, 1))]
    if planned := [d for d in good if d["when"]]: out.append({"name": "calendar.ics", "text": _ics([{"uid": f"{d['id']}@olympus.local", "start": C.epoch(d["when"]), "end": C.epoch(d["when"]) + 900, "title": f"Post: {d['title']}", "text": d["text"]} for d in planned])})
    to = store.home() / "exports" / slug(client) / f"{dt.date.today()}-{slug(campaign or 'all')}"; to.mkdir(parents=True, exist_ok=True)
    for x in out: (to / x["name"]).write_text(x["text"], encoding="utf-8", newline="")
    for d in good: store.put("draft", {"status": "exported"}, id=d["id"], by=ctx["agent"])
    return {"say": f"{_n(len(good), 'post')} packed." + (f" {_n(len(bad), 'draft')} left out: {next(iter(bad.values()))}." if bad else ""), "files": out, "folder": str(to), "left_out": bad}


@tool("post_mark", "Write down that you posted a draft yourself", AGENCY, "write", {"draft": {}, "link": {"maxLength": 500}}, need=["draft"])
def post_mark(ctx, draft, link=""):
    d = store.get(draft)
    if not d or d.get("type") != "post": raise Refused("I do not know that post.", "bad_input")
    store.put("draft", {"status": "posted", "posted": time.time(), "link": link}, id=draft, by=ctx["agent"]); return {"say": f"Noted as posted: {d['title']}."}


# ------------------------------------------------------------------ money
@tool("payments_sum", "Add up the imported payments of a month, settled and pending apart", MONEY, "read", {"month": {"maxLength": 7}}, hear=[r"(add up|sum|total)( up)?( of)?( my| the)? payments( (for|of|in) (?P<month>\d{4}-\d\d))?"])
def payments_sum(ctx, month=None):
    month = month or _now().strftime("%Y-%m"); got = [p for p in store.find("payment", scope="real", limit=100000) if p["date"].startswith(month)]; out = {}
    for p in got:
        o = out.setdefault(p["currency"], {"in": 0, "out": 0, "fees": 0, "pending": 0, "not counted": 0})
        if p["status"] == "settled": o["in" if p["cents"] > 0 else "out"] += p["cents"]; o["fees"] += p["fee"]
        else: o["pending" if p["status"] == "pending" else "not counted"] += p["cents"]
    d = lambda c, u: f"{'-' if c < 0 else ''}{'$' if u == 'USD' else u + ' '}{abs(c) / 100:,.2f}"
    return {"say": " ".join(f"{month}: {d(o['in'], u)} in, {d(-o['out'], u)} out, {d(o['pending'], u)} pending." for u, o in out.items()) or f"No payments read for {month}.", "sums": out, "count": len(got), "source": "your CSV files"}
