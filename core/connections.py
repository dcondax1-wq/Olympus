"""Every outside service in one table, its state from evidence, and one way to save what it brings: one event, one mail thread, one person, one payment, however often and from
however many places it arrives. What a connection is (name, on / off) is a "connection" record; its pulse (last read, bookmark, next read) is a small setting, so it keeps no history of itself.

    rows()              every connection with its state and next step          check(id)   one harmless read
    sync(id)            read what is new and save it                          sync_due()  every connection whose turn it is (one call, any time: a missed run is caught up once)
    off(id) / on(id)    pause it and everything that needs it                 paused(id)  for a job that depends on one"""
import datetime as dt, json, re, threading, time, urllib.error
from . import missions, store
from .adapters import Refused, Revoked, apple, google, probes, vault

EVERY, FRESH, _busy, _gate = 50 * 60, 48 * 3600, {}, threading.Lock()
_G = "Tap Connect. The first time, Google makes you a free private client: open console.cloud.google.com/auth/overview/personal, choose Desktop app, download the file."


def _p(id, name, group, use, may, works="Olympus", check=None, read=None, ready=None, unlock=0, step="", url="", claude="", **more): return dict(id=id, name=name, group=group, use=use, may=may, works=works, check=check, read=read, ready=ready, unlock=unlock, step=step, url=url, claude=claude, **more)
def _apple(id, name, part, use, may, unlock): return _p(id, name, "Every day", use, may, check=apple.check, read=apple.read, ready=apple.ready, part=part, unlock=unlock, sign="mac", step="On your Mac tap Check and press Allow when macOS asks.")
def _google(id, name, part, use, may, read, unlock, who, works="Olympus", claude=""):
    return _p(f"{id}:{who}", f"{name} ({who})", "Every day", use, may, works, google.check, read, google.ready, unlock, _G, "https://myaccount.google.com/connections", claude, part=part, who=who, sign=f"google:{who}")
def _social(id, name, limit, why): return _p(id, name, "Social", f"Drafts, a content calendar and an export pack. {why}", "Write drafts here. It cannot post.", unlock=1, step="Add the account's name in Connections, then I write for it. You post the export pack.", social=True, limit=limit)


TABLE = [
    _apple("apple-calendar", "Apple Calendar", "calendar", "Your day, free times and clashes. It also brings every Google calendar you added to the Mac.", "Read events. New ones are drafts you add yourself.", 10),
    *[r for who in ("personal", "agency") for r in (
        _google("google-calendar", "Google Calendar", "calendar", "Your day, free times and clashes.", "Read events.", google.read_calendar, 5, who),
        _google("gmail", "Gmail", "mail", "Who is waiting for an answer, follow-ups and reply drafts.", "Read headers and short previews. Drafts stay here; it cannot send.", google.read_mail, 9 if who == "agency" else 7, who, "both", "One Gmail account answered Claude on 2026-12-29 (labels only)."),
        _google("drive", "Google Drive", "drive", "Find Docs, Sheets, Slides and files and open the newest version.", "Read names, dates and links, not the contents.", google.read_drive, 4, who),
        _google("google-contacts", "Google Contacts", "contacts", "Know who a mail or a call is from.", "Read names, emails and phone numbers.", google.read_contacts, 3, who))],
    _apple("reminders", "Apple Reminders", "reminders", "Your open reminders in the same task list.", "Read open reminders. Ticking one off in Olympus does not tick it on the phone.", 5),
    _apple("contacts", "Apple Contacts", "contacts", "Know who a mail or a call is from.", "Read names, emails and phone numbers.", 4),
    _apple("notes", "Apple Notes", "notes", "Find a note by its title.", "Read titles only, never the text.", 2),
    _p("files", "Files and iCloud Drive", "Every day", "Your folders for search and clean-up.", "Look at names, sizes and dates. Moving files asks you first.", check=probes.folders, unlock=6, step="On your Mac tap Check and press Allow when macOS asks.", sign="mac"),
    _social("instagram", "Instagram", 2200, "Posting from an app needs a business or creator account and Meta's app."),
    _social("facebook", "Facebook Pages", 63206, "Posting from an app needs Meta's app and your Page."),
    _social("linkedin", "LinkedIn", 3000, "Posting from an app needs LinkedIn's approval."),
    _social("x", "X", 280, "Its app access is paid per post, so it stays off."),
    _social("tiktok", "TikTok", 2200, "Posts from a new app stay private until TikTok has checked it."),
    _social("youtube", "YouTube", 5000, "Uploading from an app would need write access to the channel; not built."),
    _p("calls", "Phone and meetings", "Agency", "Missed calls, outcomes and follow-ups.", "Keep what you or EDITH write down. Nothing is recorded.", check=probes.calls),
    _p("crm", "Leads and clients", "Agency", "EDITH's lead list and client history.", "Read and write Olympus's own list.", check=probes.leads),
    _p("github", "GitHub", "Web", "The home of Olympus and the client sites.", "Read here. Claude pushes only when a build is finished.", "both", probes.github, claude="Read and pushed on 2026-12-29."),
    _p("hosting", "Hosting and domains", "Web", "Which site runs where, and renewal dates.", "Nothing yet.", unlock=2, step="Tell EDITH the name of your hosting company when the first client site goes live."),
    _p("analytics", "Google Analytics and Search Console", "Web", "Visitors and search results per client site.", "Nothing yet.", unlock=2, step="Nothing to do until a client site is live."),
    _p("money", "Bank, card, Stripe and PayPal", "Money", "What came in, what went out, what is still pending.", "Read the CSV files you export. No bank sign-in, no payments.", files="money", unlock=6, step="Export a CSV from the bank, Stripe or PayPal to Downloads, then tap Look in Downloads."),
    _p("trading-pc", "NinjaTrader on the PC", "Trading", "Is the bot's PC on, and what did it last report.", "Read the PC's status. No orders, no switches.", check=probes.trading_pc),
    _p("kalshi", "Kalshi", "Trading", "Is the exchange open, and market data.", "Read public data. No orders.", check=probes.kalshi),
    _p("prop-accounts", "Prop accounts", "Trading", "Balances and limits from the board.", "Read the board.", check=probes.props),
    _p("claude-code", "Claude Code", "AI and tools", "Answers and building on your own plan.", "Work inside the project folder.", "both", probes.claude_code, step="Install Claude Code on this computer: claude.com/claude-code.", unlock=8),
    _p("gpt", "GPT link", "AI and tools", "A second opinion from GPT.", "Send what you ask it to send.", "both", probes.gpt, step="See the GPT link in JARVIS.", unlock=3),
    _p("obsidian", "Obsidian vault", "AI and tools", "Your notes and Claude's log.", "Read the vault. It writes only its own folders.", "both", probes.obsidian, step="Open Obsidian once on this computer.", unlock=2),
    _p("spotify", "Spotify", "AI and tools", "Music in the desk.", "Play, pause and skip in the app.", check=probes.spotify, step="Install the Spotify app.", unlock=1),
    _p("weather", "Weather", "AI and tools", "Weather in the desk (Open-Meteo, free for private use).", "Read the forecast.", check=probes.weather)]
BY = {p["id"]: p for p in TABLE}


def provider(id):
    if id not in BY: raise Refused("There is no connection with that name.", "bad_input")
    return BY[id]


def named(text):
    """the connection he means: its id, or its name as he says it; two that fit are asked about, never guessed"""
    if text in BY: return text
    w = set(re.findall(r"\w+", text.lower())) - {"my", "the", "connection", "account"}; hit = [p for p in TABLE if w and w <= set(re.findall(r"\w+", p["name"].lower()))]
    if len(hit) > 1: raise Refused(f"Which one: {', '.join(p['name'] for p in hit[:6])}?", "bad_input")
    return provider(hit[0]["id"] if hit else text)["id"]


def record(id): return (store.find("connection", limit=1, slug=id, scope="real") or [{}])[0]
def pulse(id, **new):
    with store.db():
        d = store.meta(f"pulse:{id}") or {}
        if new: d.update(new); store.meta(f"pulse:{id}", d)
        return d


def _set(id, data, by="olympus"): p = provider(id); return store.put("connection", {"slug": id, "title": p["name"], **data}, key=id, source=p["url"], by=by)
def paused(id): return bool(record(id).get("off"))
def conn(id): p = provider(id); return {**{k: p[k] for k in ("id", "part", "who") if k in p}, "skip": record(id).get("skip", [])}


def ago(t):
    s = time.time() - (t or 0); return "never" if not t else "just now" if s < 90 else f"{s / 60:.0f} minutes ago" if s < 5400 else f"{s / 3600:.0f} hours ago" if s < 129600 else f"{s / 86400:.0f} days ago"
def clock_(t): x = dt.datetime.fromtimestamp(t); return store.nice(x, "%I:%M %p" if x.date() == dt.date.today() else "%a %b %d, %I:%M %p")
def limit(p):
    """the pause a provider asked for: it counts for every part of the same sign-in, whoever of the three agents asks. {until, say} or {}"""
    d = store.meta(f"limit:{p.get('sign') or p['id']}") or {}; return d if (d.get("until") or 0) > time.time() else {}


def ready(p):
    if h := pulse(p["id"]).get("hold"): return f"You signed in as {h}, but this connection was {pulse(p['id']).get('account')}. Sign in again with the right one, or say: use the new account."
    try: return p["ready"](conn(p["id"])) if p["ready"] else True
    except Exception as e: return str(e) if isinstance(e, Refused) else f"The check failed: {type(e).__name__}."


def state(id):
    """(state, why) from evidence only: a sign-in alone is 'authorized', only a read that worked makes it 'verified', and an old read is no proof any more"""
    p, d = provider(id), pulse(id); trouble, file = d.get("trouble"), d.get("file")
    if paused(id): return "disconnected", "You turned it off. Its jobs are paused; what it brought stays."
    if trouble and trouble["kind"] == "expired": return "expired", trouble["say"]
    if p.get("social"):
        n = len(store.find("account", scope="real", platform=id)); return ("limited", f"{n} account{'s' * (n > 1)} for drafts. You post them.") if n else ("available", p["step"])
    if not p["check"]: return ("limited", f"From your file of {file['day']}; not live.") if file else ("available", p["step"])
    if (r := ready(p)) is not True: return ("limited", f"From your file of {file['day']}; not live. {r}") if file else ("needs sign-in", r)
    if trouble: return ("error" if trouble["kind"] != "not_ready" else "needs sign-in" if p.get("sign") else "available"), trouble["say"]
    if d.get("ok") and time.time() - d["ok"] < FRESH: return ("limited", d["missing"]) if d.get("missing") else ("verified", "")
    if d.get("ok"): return "authorized", "Worked before, but the last real read is over two days old."
    return ("authorized", "Signed in, not read yet.") if p.get("who") else ("available", "Not checked yet. Tap Check.")


def rows():
    out, tried = [], store.meta("sampled") or []
    for p in TABLE:
        s, why = state(p["id"]); d = pulse(p["id"]); r = record(p["id"]); group = "live" if s == "verified" else "limited" if s in ("limited", "authorized") else "tested" if (p["read"] or p["id"] in tried) and not d.get("ok") and s in ("available", "needs sign-in") else "off"
        if group == "tested" and p["id"] in tried: s, why = "sample", f"Only tried with samples. {why}"
        out.append({**{k: p.get(k, "") for k in ("id", "name", "group", "use", "may", "works", "url", "claude", "sign")}, "state": s, "why": why, "live": group, "account": d.get("account", ""), "last_ok": d.get("ok"), "last_try": d.get("tried"), "next": d.get("next") if s in ("verified", "limited", "error") else None, "kept": d.get("kept", 0), "runs": d.get("runs", [])[-7:],
            "can": {"check": bool(p["check"]), "sync": bool(p["read"]), "connect": bool(p.get("who")) and (s == "expired" or ready(p) is not True), "off": not r.get("off"), "social": bool(p.get("social"))}, "calendars": d.get("calendars", {}) if p.get("part") == "calendar" else {}, "skip": r.get("skip", []),
            "step": (d["trouble"]["say"] if d.get("trouble") else p["step"]) if s in ("available", "needs sign-in", "expired", "sample", "error") and (p["unlock"] or d.get("trouble")) else "", "unlock": p["unlock"], "login": google.LOGIN.get(p["who"]) if p.get("who") else None})
    return out


def to_do(all=None):
    """one line per sign-in, not per service, the one that opens the most first"""
    out = {}
    for r in all or rows():
        if (r["state"] in ("available", "needs sign-in", "expired", "sample") or r["can"]["connect"] and r["state"] != "disconnected") and r["unlock"]:
            g = out.setdefault(r["sign"] or r["id"], {"id": r["id"], "title": {"mac": "Say Allow on your Mac", "google:personal": "Sign in to your personal Google", "google:agency": "Sign in to the agency's Google"}.get(r["sign"], r["name"]), "do": r["step"] or BY[r["id"]]["step"], "opens": [], "unlock": 0, "connect": r["can"]["connect"]})
            g["opens"].append(r["name"]); g["unlock"] += r["unlock"]
    return sorted(out.values(), key=lambda g: -g["unlock"])


# ------------------------------------------------------------------ reading
def _note(id, ok, say, n=0): return (pulse(id).get("runs", []) + [{"at": time.time(), "ok": ok, "say": say, "n": n}])[-20:]


def _work(id, job, what="read"):
    """one at a time per connection; every ending is written down. Who asks while it runs waits for that one and gets its result: two pages, one reading"""
    p = provider(id)
    if paused(id): raise Refused(f"{p['name']} is turned off. Turn it on first.", "stopped")
    if store.meta("offline"): raise Refused("You are working offline, so I ask no outside service. Say go online again.", "stopped")
    if x := limit(p): raise Refused(f"{x['say']} I ask again at {clock_(x['until'])}; until then nobody of us does.", "limit")
    while True:
        with _gate:
            run = _busy.get(id); mine = run is None
            if mine: run = _busy[id] = {"what": what, "over": threading.Event(), "out": None, "why": ""}
        if mine: break
        if not run["over"].wait(90): raise Refused(f"{p['name']} is being read right now. It did not answer yet.", "limit")
        if run["what"] == what:
            if run["out"] is None: raise Refused(run["why"] or f"Reading {p['name']} failed.", "failed")
            return run["out"]
    try:
        if (r := ready(p)) is not True: raise Refused(r, "not_ready")
        out = job(p); store.meta(f"limit:{p.get('sign') or p['id']}", None); pulse(id, ok=time.time(), tried=time.time(), trouble=None, fails=0, next=time.time() + EVERY, **out); run["out"] = out; return out
    except Exception as e:
        if isinstance(e, Refused) and e.kind in ("stopped", "limit"): raise
        say = str(e) if isinstance(e, Refused) else f"The service answered with an error ({e.code})." if isinstance(e, urllib.error.HTTPError) else f"Reading failed: {type(e).__name__}."
        if isinstance(e, urllib.error.HTTPError) and (e.code == 429 or e.code == 403 and re.search("imitExceeded|uotaExceeded", getattr(e, "body", ""))): say, stop = _limit(p, e); pulse(id, tried=time.time(), trouble={"kind": "limit", "say": say, "at": time.time(), "until": stop}, runs=_note(id, False, say), next=stop); run["why"] = say; raise Refused(say + (f" I ask again at {clock_(stop)}." if stop else ""), "limit") from None
        fails = pulse(id).get("fails", 0) + 1; kind = "expired" if isinstance(e, Revoked) else e.kind if isinstance(e, Refused) else "failed"
        pulse(id, tried=time.time(), trouble={"kind": kind, "say": say, "at": time.time(), "kept": pulse(id).get("got", 0)}, fails=fails, runs=_note(id, False, say), next=None if kind in ("expired", "not_ready", "denied") else time.time() + min(6 * 3600, 300 * 2 ** min(fails, 7)))
        run["why"] = say; raise Refused(say, e.kind if isinstance(e, Refused) else "failed", **({"account": id} if kind == "expired" else {})) from None
    finally: _busy.pop(id, None); run["over"].set()


TIRED = 5                                                # so many refusals in a row and it stops asking by itself
def _limit(p, e):
    """what the provider itself says about its limit, and when it may be asked again"""
    key = f"limit:{p.get('sign') or p['id']}"; n = (store.meta(key) or {}).get("n", 0) + 1
    try: m = json.loads(e.body)["error"]; m = m if isinstance(m, dict) else {"message": m if isinstance(m, str) else ""}
    except (ValueError, KeyError, TypeError, AttributeError): m = {}
    after = str(e.headers.get("Retry-After") or ""); q = next((x["metadata"] for x in m.get("details") or [] if isinstance(x, dict) and (x.get("metadata") or {}).get("quota_limit_value")), {}); stop = time.time() + (int(after) if after.isdigit() else 900)
    say = f"{p['name']} is at its limit" + (f" of {q['quota_limit_value']} requests{' a minute' if 'inute' in q.get('quota_limit', '') + q.get('quota_unit', '') else ' a day' if 'ay' in q.get('quota_limit', '') + q.get('quota_unit', '') else ''}" if q else "") + (f" ({store.clean(str(m['message']))[:160].rstrip('.')})." if m.get("message") else ".")
    if n >= TIRED: stop = None; say += f" It said so {n} times in a row, so I am paused and no longer ask by myself. Say: test the {p['name']} connection, when I should try once more."
    store.meta(key, {"until": stop, "say": say, "from": p["id"], "n": n}); return say, stop


def check(id):
    p = provider(id)
    if not p["check"]: raise Refused(p["step"] or "There is nothing to check here yet.", "not_ready")
    def job(p): r = p["check"](conn(id)); return {"account": r["account"], "missing": r["missing"], **({"name": r["name"]} if r.get("name") else {}), "runs": _note(id, True, "Checked.")}
    return _work(id, job, "check")


def sync(id):
    p = provider(id)
    if not p["read"]: return check(id)
    def job(p):
        c, since, n, cals, note = conn(id), pulse(id).get("since"), 0, pulse(id).get("calendars", {}), ""; pulse(id, got=0)
        if not pulse(id).get("account"): pulse(id, account=p["check"](c)["account"])
        for page in p["read"](c, since):
            if store.meta("stop") or paused(id): raise Refused("Stopped. What was read so far is kept.", "stopped")
            with store.db(): n += save(id, page["items"], page.get("whole"), me=(pulse(id)["account"],)); pulse(id, got=n)
            note = page.get("note") or note; cals |= {x["cal"]: x["calendar"] for k, x in page["items"] if k == "event"}; since = page.get("next") or since                          # the bookmark moves only after everything before it is saved
        missions.schedule("Read calendars, mail and lists", [missions.step("do", "connection_sync")], {"every": "hour", "at": "00:07"}, key="connection_sync:hour")          # made with the first connection; he can switch it off
        return {"since": since, "read": time.time(), "missing": "", "kept": kept(id), "calendars": cals, "note": note, "runs": _note(id, True, f"Read {n} new or changed.{' ' + note if note else ''}", n)}
    return _work(id, job)


def sync_due(now=None):
    """for the scheduler: reads each connection whose turn it is, and looks at the ones that need nobody's permission. One that fails never stops the others"""
    out = []
    for p in TABLE:
        d = pulse(p["id"])
        easy = p["check"] and not p["read"] and not p.get("sign"); due = d["next"] <= (now or time.time()) if d.get("next") else easy and (d.get("tried") or 0) < (now or time.time()) - 6 * 3600
        if due and (easy or p["read"] and d.get("ok")) and not paused(p["id"]):
            try: sync(p["id"]); out.append((p["id"], True))
            except Refused as e:
                out.append((p["id"], False))
                if store.meta("stop"): break
    return out


def on(id): r = _set(id, {"off": None}, "owner"); pulse(id, trouble=None); return r


def off(id):
    """this one pauses at once; a Google sign-in ends when its last part is off. What it brought stays, with its time"""
    p = provider(id); _set(id, {"off": time.time()}, "owner"); pulse(id, next=None); ended = None
    if p.get("who") and all(paused(q["id"]) for q in TABLE if q.get("who") == p["who"]) and vault.get(f"google:{p['who']}"): ended = google.sign_out(p["who"])
    return ended


def skip(id, cal, hide):
    """leave one calendar out (its events go), or take it back in (everything is read again)"""
    if BY.get(id, {}).get("part") != "calendar" or cal not in pulse(id).get("calendars", {}): raise Refused("I do not know that calendar.", "bad_input")
    _set(id, {"skip": sorted(set(record(id).get("skip", [])) - {cal} | ({cal} if hide else set()))}, "owner"); pulse(id, since=None, next=time.time())
    if hide:
        for ev in store.find("event", scope="real", limit=100000):
            if f"{id}/{cal}" in ev.get("seen", {}): ev["seen"].pop(f"{id}/{cal}"); _settle(ev, "real")


# ------------------------------------------------------------------ saving: the same thing is one record, wherever it comes from
def _utc(s):
    d = dt.datetime.fromisoformat(s); return s if len(s) == 10 else (d if d.tzinfo else d.astimezone()).astimezone(dt.UTC).strftime("%Y%m%dT%H%M%SZ")


def epoch(s): d = dt.datetime.fromisoformat(s); return (d if d.tzinfo else d.astimezone()).timestamp()


def _settle(ev, scope):
    """an event is what its newest living source says; with none left it is cancelled. A Mac copies Google's calendars with a delay, so right after Google cancels, the Mac's old copy does not count"""
    seen = ev["seen"]; dead = max((s["read"] for s in seen.values() if s["status"] == "cancelled"), default=0)
    alive = [s for k, s in seen.items() if s["status"] != "cancelled" and not (k.startswith("apple-calendar/") and s["read"] < dead + 1800)]
    best = max(alive, key=lambda s: (s["updated"], not s["file"]), default=None); data = {"seen": seen, "status": "cancelled" if not best else best["status"]}
    if best: data |= {k: best[k] for k in ("title", "start", "end", "tz", "busy", "place", "link")}; data["day"] = len(best["start"]) == 10
    new = store.put("event", data, id=ev["id"], scope=scope, by="import")
    if (ev.get("start"), ev.get("status")) != (new.get("start"), new["status"]) and store.find("task", scope=scope, event=ev["id"], limit=1): from .tools_day import follow; follow(new)
    return new


def _events(id, items, whole, scope, file):
    """kept under the calendar id (uid) every service shares, plus the original start for one date of a series: a moved or renamed event stays the same record"""
    name = lambda e: e["uid"].lower() + ("|" + _utc(e["origin"]) if e["origin"] else ""); now, n, src = time.time(), 0, f"file/{id}" if file else id; here = {(name(e), f"{src}/{e['cal']}") for k, e in [*items, *(whole or {}).get("before", [])] if k == "event"}; old = {e["key"]: e for e in store.find("event", scope=scope, limit=100000) if "seen" in e}
    for kind, e in items:
        if kind == "gone":
            for ev in old.values():
                at = f"{src}/{e['cal']}"
                if ev["seen"].get(at, {}).get("ref") == e["ref"] and ev["seen"][at]["status"] != "cancelled": ev["seen"][at] |= {"status": "cancelled", "read": now}; old[ev["key"]] = _settle(ev, scope); n += 1
            continue
        key = name(e); at = f"{src}/{e['cal']}"; ev = old.get(key); was = ev["seen"].get(at) if ev else None
        new = {**{k: e[k] for k in ("ref", "calendar", "title", "start", "end", "tz", "status", "busy", "place", "link", "updated")}, "file": file, "read": now}
        if was and {**was, "read": 0} == {**new, "read": 0} and not (id == "apple-calendar" and any(s["status"] == "cancelled" for s in ev["seen"].values())): continue
        if not ev: ev = store.put("event", {"title": e["title"], "uid": e["uid"], "origin": e["origin"], "seen": {}}, key=key, scope=scope, source=e["link"] or id, by="import")
        ev["seen"] = {**ev["seen"], at: new}; old[key] = _settle(ev, scope); n += 1
    if whole:
        for ev in list(old.values()):
            for at in [a for a in ev["seen"] if (a == f"{src}/{whole['cal']}" if "cal" in whole else a.startswith(src + "/")) and (ev["key"], a) not in here and ev["seen"][a]["status"] != "cancelled" and epoch(ev["seen"][a]["start"]) < whole["hi"] and epoch(ev["seen"][a]["end"]) >= whole["lo"]]:
                ev["seen"] = {a: s for a, s in ev["seen"].items() if a != at}; _settle(ev, scope); n += 1
    return n


def phone(s): d = re.sub(r"\D", "", s or ""); return ("1" + d if len(d) == 10 else d) if len(d) >= 7 else ""


def book_of(book, scope):
    """who is already known, by email and by phone + name"""
    out = {}
    for r in store.find("contact", scope=scope, limit=100000, book=book): out |= {k: r for k in _marks(r.get("emails", []), r.get("phones", []), r.get("name"))}
    return out


def _marks(emails, phones, name): return [*emails, *(f"{p}|{name.lower()}" for p in phones if name)]


def person(c, book, scope, source="", known=None):
    """one record per person and address book (personal and agency never mix). The same email is the same person; the same phone only with the same name"""
    known = book_of(book, scope) if known is None else known; emails, phones = [e.lower() for e in c.get("emails", []) if "@" in e], [p for p in map(phone, c.get("phones", [])) if p]; name = (c.get("name") or "").strip()
    if not (emails or phones or name): return None
    r = next((known[k] for k in _marks(emails, phones, name) if k in known), {}); data = {"book": book, "emails": sorted({*r.get("emails", []), *emails}), "phones": sorted({*r.get("phones", []), *phones})}
    if name and "@" not in name: data["name"] = name if not r.get("name") or c.get("ref") else r["name"]          # an address book knows the name better than a mail
    if c.get("company"): data["company"] = c["company"]
    if c.get("optout"): data["optout"] = True
    new = store.put("contact", data, id=r.get("id"), key=None if r else f"{book}|{(emails or [*(f'{p}|{name.lower()}' for p in phones), name.lower()])[0]}", scope=scope, source=source, by="import"); known |= {k: new for k in _marks(new["emails"], new["phones"], new.get("name"))}; return new


ASKS = re.compile(r"\?|\b(please|could you|can you|would you|let me know|get back to|need (a|an|your|the)|quote|estimate|proposal|invoice|deadline|by (monday|tuesday|wednesday|thursday|friday|tomorrow|today)|asap|urgent|call me|interested in|book(ing)?|schedule)\b", re.I)
STOP = re.compile(r"\b(unsubscribe me|remove me|stop (emailing|contacting|writing)|do not (contact|email)|don't (contact|email)|take me off|not interested)\b|^\s*(stop|unsubscribe)\s*[.!]?\s*$", re.I)


def _due(at):
    d = dt.datetime.fromtimestamp(at).astimezone() + dt.timedelta(1)
    while d.weekday() > 4: d += dt.timedelta(1)
    return d.replace(hour=17, minute=0, second=0, microsecond=0, tzinfo=None).astimezone().isoformat()


def step_for(t, scope):
    """one open next step per conversation: made when someone waits for him, gone when he answered or they asked to be left alone"""
    last = t["last"]; mine = store.find("task", scope=scope, thread=t["id"], limit=100); open_ = [x for x in mine if x.get("status") != "done"]
    if t["state"] != "needs you": return [store.put("task", {"status": "done", "why": "Answered." if last["mine"] else "Nothing to answer."}, id=x["id"], by="import") for x in open_]
    data = {"title": f"Answer {last['name'] or last['from']}: {t['title']}"[:200], "due": _due(last["at"]), "next": "Read the draft, then send it from your own mail.", "why": last["text"][:200], "room": "Agency" if t["box"] == "agency" else "Personal", "thread": t["id"], "mid": last["mid"]}
    if any(x.get("mid") == last["mid"] and x.get("status") == "done" for x in mine): return []                # he already ticked this very message off
    k = store.put("task", data if open_ else {**data, "status": "open"}, id=open_[0]["id"] if open_ else None, key=None if open_ else f"answer:{t['id']}:{last['mid']}", scope=scope, source=t["source"], by="import"); store.link(k["id"], t["id"], "about"); return [k]


def _mail(id, items, scope, me):
    """one conversation per mailbox, found by the message ids every mail program keeps (and Google's own thread number), so an export and the live mailbox meet in the same record"""
    box = id.split(":")[-1]; index = {}; touched = {}; n = 0
    for t in store.find("thread", scope=scope, box=box, limit=100000): index.update({k: t["id"] for k in t["ids"]})
    for _, m in items:
        keys = [m["mid"], *m["refs"], *([f"gm:{m['gm']}"] if m["gm"] else [])]; ids = list(dict.fromkeys(index[k] for k in keys if k in index)); found = sorted((touched.get(i) or store.get(i) for i in ids), key=lambda t: t["made"])
        if len(found) == 1 and m["mid"] in {x["mid"] for x in found[0]["msgs"]} and set(keys) <= set(found[0]["ids"]): continue
        n += 1; mine = m["mine"] or m["from"][1] in me; msg = {"mid": m["mid"], "at": m["at"], "from": m["from"][1], "name": m["from"][0], "mine": mine, "bulk": m["bulk"], "text": store.clean(m["text"]), "files": m["files"]}
        msgs = sorted(({msg["mid"]: msg} | {x["mid"]: x for t in found for x in t["msgs"]}).values(), key=lambda x: x["at"])[-30:]
        last = msgs[-1]; theirs = [x for x in msgs if not x["mine"]]; optout = any(t.get("optout") for t in found) or any(STOP.search(x["text"]) for x in theirs if not x["bulk"])
        status = "leave alone" if optout else "waiting for them" if last["mine"] else "for reading" if last["bulk"] or re.search(r"no-?reply|do-?not-?reply|notification|mailer-daemon", last["from"]) or not ASKS.search(f"{found[0]['title'] if found else m['subject']} {last['text']}") else "needs you"
        data = {"title": re.sub(r"^((re|fwd?|aw|wg)\s*:\s*)+", "", (found[0]["title"] if found else m["subject"]), flags=re.I) or "(no subject)", "box": box, "ids": sorted({*keys, *(k for t in found for k in t["ids"])}), "msgs": msgs, "last": last, "state": status, "optout": optout or None,
            "who": sorted({x["from"] for x in msgs if not x["mine"]} | {a for _, a in m["to"] if a not in me and mine} | {a for t in found for a in t["who"]})}
        if m["gm"]: data["link"] = f"https://mail.google.com/mail/u/?authuser={me[0] if me else ''}#all/{m['gm']}"
        t = store.put("thread", data, id=found[0]["id"] if found else None, key=None if found else f"{box}|{(m['refs'] or [m['mid']])[0]}", scope=scope, source=data.get("link", id), by="import")
        for other in found[1:]:                                      # a late message joins two halves of one conversation
            for r in store.linked(other["id"]): store.link(r["id"], t["id"], "about")
            for x in store.find("task", scope=scope, thread=other["id"]): store.drop(x["id"])
            store.drop(other["id"]); touched.pop(other["id"], None)
        index.update({k: t["id"] for k in t["ids"]}); touched[t["id"]] = t
    known = book_of(box, scope) if touched else {}
    for t in touched.values():
        first = next((x for x in t["msgs"] if not x["mine"] and not x["bulk"]), None)
        if first and t["state"] != "for reading":
            c = person({"name": first["name"], "emails": [first["from"]], "optout": t.get("optout")}, box, scope, t["source"], known); store.link(t["id"], c["id"], "with")
            for r in [r for k in ("lead", "company", "project") for r in store.find(k, scope=scope, email=first["from"])]: store.link(t["id"], r["id"], "about")
        for f in {f for x in t["msgs"] for f in x["files"]}: store.link(t["id"], store.put("file", {"title": f, "where": "attached to the mail", "box": box, "link": t.get("link", "")}, key=f"mail:{t['id']}:{f}", scope=scope, source=t["source"], by="import")["id"], "file")
        step_for(t, scope); from .tools_mail import quiet; quiet(t)
    return n


def _money(id, items, scope):
    """a payment that was pending and is settled in a newer file is the same payment"""
    n, old = 0, {r["ref"]: r for r in store.find("payment", scope=scope, limit=100000)}
    for _, m in items:
        ref = f"{m['account']}|{m['ref']}"; was = old.get(ref) or next((w for w in old.values() if w["status"] == "pending" != m["status"] and all(w[k] == m[k] for k in ("account", "cents", "currency", "text")) and 0 <= (dt.date.fromisoformat(m["date"]) - dt.date.fromisoformat(w["date"])).days <= 7), None)
        r = store.put("payment", {**m, "title": m["text"], "ref": ref}, id=was["id"] if was else None, key=None if was else ref, scope=scope, source=id, by="import"); n += not was or r["rev"] != was["rev"]; old.pop(was["ref"] if was else "", None); old[ref] = r
    return n


def _things(id, kind, items, whole, scope):
    """files, notes and reminders: one record per id of the service"""
    n, here, had = 0, set(), {r["ref"]: r for r in store.find(kind, scope=scope, via=id, gone=True, limit=100000)}
    for k, x in items:
        ref = f"{id}|{x['ref']}"; here.add(ref); old = had.get(ref)
        if k == "gone":
            if old and not old["gone"]: store.drop(old["id"]); n += 1
            continue
        if kind == "task" and old and old.get("status") == "done": continue                                   # done in Olympus stays done
        r = store.put(kind, {**x, "ref": ref, "via": id, **({"status": "open"} if kind == "task" else {})}, key=ref, scope=scope, source=x.get("link") or id, by="import"); n += not old or r["rev"] != old["rev"]
    for r in had.values() if whole is not None else ():
        if r["ref"] in here or r["gone"] or r.get("status") == "done": continue
        store.put(kind, {"status": "done", "why": "Ticked off on the phone or Mac."}, id=r["id"], by="import") if kind == "task" else store.drop(r["id"]); n += 1
    return n


def save(id, items, whole=None, scope="real", file=False, me=()):
    """one page from an adapter. whole = {"lo", "hi", "cal", "before"}: with the pages before it, this was everything there is in that window, so what is missing is gone. Returns how many were new or changed"""
    kind = items[0][1]["kind"] if items and items[0][0] == "gone" else items[0][0] if items else {"calendar": "event", "reminders": "task", "notes": "note"}.get(BY[id].get("part"))
    if kind == "event": return _events(id, items, whole, scope, file)
    if kind == "mail": return _mail(id, items, scope, [m for m in me if m])
    if kind == "money": return _money(id, items, scope)
    if kind == "contact":
        book = "agency" if id.endswith(":agency") else "personal"; known = book_of(book, scope); had = {r["id"]: r["rev"] for r in known.values()}; got = {r["id"]: r["rev"] for _, c in items if (r := person(c, book, scope, id, known))}
        return sum(had.get(i) != v for i, v in got.items())
    return _things(id, kind, items, whole, scope) if kind else 0


def kept(id):
    """how much of what is stored here came from this connection"""
    part = BY[id].get("part")
    if part == "calendar": return sum(any(a.split("/")[0 if not a.startswith("file/") else 1] == id for a in e.get("seen", {})) for e in store.find("event", scope="real", limit=100000))
    if part == "mail": return len(store.find("thread", scope="real", box=id.split(":")[-1], limit=100000))
    kind = {"contacts": "contact", "drive": "file", "reminders": "task", "notes": "note"}.get(part) or ("payment" if id == "money" else "")
    return len([r for r in store.find(kind, scope="real", limit=100000) if r.get("via") == id or r["source"] == id]) if kind else 0
