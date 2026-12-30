"""What JARVIS keeps an eye on, and how he is told. A lookout is one condition with its project ("Maya approves the preview"); when it comes true there is one alert with what was seen and where,
once, however often it comes true again. Muting, pausing, "only in Olympus" and "at five" change how news reaches him, never what is kept. An urgent thing always comes through.
LOOK[type](w, now) -> [{"key", "say", "ref", "saw", "urgent", "about"}] is all a new kind of lookout needs."""
import contextlib, datetime as dt, json, pathlib, re, time
from . import connections as C, context, missions, search as S, store, tools, tools_accounts as A, tools_day as D, web, when as clock
from .context import one
from .tools import Refused, tool
from .tools_mail import MIGHT, SAID, own
from .tools_missions import person_threads, real_replies
from .tools_work import open_, size, stuck

T = {"type": "string"}; PLAN, ME = "Planning", "Missions and memory"; DAY = 86400
n_ = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"; cap = lambda s: s[:1].upper() + s[1:]; stems = lambda s: {S.stem(w) for w in context.words(s)}
on_ = lambda w, now=None: w["on"] and (w.get("until") or 0) <= (now or time.time()) and not (w["for"] and set(w["for"]) <= set(w.get("off_for") or [])); at_ = lambda t, clock_=True: clock.say(t, clock_)
YES = re.compile(r"\b(?:approve[ds]?|approval|looks? (?:good|great|perfect)|go ahead|i love it|we love it|perfect|sign(?:ed)? off|that(?:'s| is) (?:great|perfect|fine)|yes,? (?:go|that|please|do))\b", re.I); NO = re.compile(r"\b(?:not|n't|cannot|before (?:i|we)|until|unless|once you|if you|after you|but|except|almost)\b", re.I)


# ------------------------------------------------------------------ the lookout and its alert
def keep(type, title, project=None, every=20, client="", **state):
    """one lookout for one condition; a second project that asks for the same shares it"""
    k = f"{type}:{state.pop('key', title.lower())}"; old = next((w for w in store.find("lookout", limit=2000) if w["key"] == k), None); F = [*((old or {}).get("for") or []), *([project["id"]] if project and project["id"] not in ((old or {}).get("for") or []) else [])]
    return store.put("lookout", {"type": type, "title": title, "on": True, "for": F, "off_for": [x for x in (old or {}).get("off_for") or [] if not project or x != project["id"]], "until": None, "every": every, "since": (old or {}).get("since") or time.time(), "seen": (old or {}).get("seen") or [], "ran": 0, "ended": None, **state}, **({"id": old["id"]} if old else {"key": k}), client=(old or {}).get("client") or client or (project or {}).get("client", ""), by="owner")
def raise_(w, h, now=None):
    """one alert per lookout and cause. The same thing again counts up quietly; after it was closed it is news again"""
    now = now or time.time(); k = f"{w['id']}:{h['key']}"; a = next((x for x in store.find("alert", limit=3000) if x["key"] == k), None); r = store.get(h.get("ref") or ""); e = {"at": now, "saw": str(h["saw"])[:400], "ref": h.get("ref"), "rev": r and r["rev"]}
    if a and a["status"] == "open": return store.put("alert", {"count": a["count"] + 1, "last": now, "evidence": [*a["evidence"], e][-20:]}, id=a["id"], keep=False)
    again = bool(a); a = store.put("alert", {"title": h["say"], "status": "open", "lookout": w["id"], "condition": w["title"], "about": h.get("about") or w.get("about") or w["id"], "type": w["type"], "ref": h.get("ref"), "count": (a or {}).get("count", 0) + 1, "again": (a or {}).get("again", 0) + again, "first": (a or {}).get("first") or now, "last": now, "urgent": bool(h.get("urgent")), "evidence": [*((a or {}).get("evidence") or []), e][-20:], "for": w["for"]}, key=k, client=w["client"], by="jarvis", source=w["id"])
    r and store.link(a["id"], r["id"], "about"); missions.tell(("It is back. " if again else "") + h["say"], a["id"], urgent=bool(h.get("urgent"))); return a
def look(w, now=None):
    """look once. If he paused it while it was looking, what came out is kept in the lookout, and nobody is told"""
    now = now or time.time(); H = LOOK[w["type"]](w, now); w = store.get(w["id"]); new = [h for h in H if h["key"] not in w["seen"]]; quiet = w["gone"] or not on_({**w, "on": w["on"] or bool(w.get("ended"))}, now)
    store.put("lookout", {"ran": now, "seen": w["seen"] if quiet else [*w["seen"], *(h["key"] for h in new if not h.get("again"))][-500:], **({"missed": [h["say"] for h in new][-20:]} if quiet and new else {})}, id=w["id"], keep=False) if not w["gone"] else None
    return [] if quiet else [raise_(w, h, now) for h in new]
def looks(now=None):
    """every 20 seconds: each lookout whose turn it is. One that breaks never stops the others"""
    now = now or time.time()
    for w in store.find("lookout", on=True, limit=1000):
        if w.get("until") and w["until"] <= now: w = store.put("lookout", {"until": None, "off_for": []}, id=w["id"], keep=False)
        if not on_(w, now) or now - (w.get("ran") or 0) < w["every"]: continue
        try: look(w, now)
        except Exception as e: store.put("lookout", {"ran": now, "trouble": str(e)[:200]}, id=w["id"], keep=False)


# ------------------------------------------------------------------ what it can look at
def approve(w, now):
    c = store.get(w["who"]); out = []
    for t in person_threads(c) if c else []:
        for x in real_replies(t, w["since"]):
            s = own(x["text"]); L = [y for y in re.split(r"(?<=[.!?])\s+|\n+", s) if YES.search(y) and not y.rstrip().endswith("?")]
            if L and not any(NO.search(y) for y in L) and (not w["words"] or set(w["words"]) & stems(f"{t.get('title', '')} {s}")): out.append({"key": x["mid"], "say": f"{c['name']} approved {w['what']}: \"{L[0].strip()[:140]}\"", "ref": t["id"], "saw": L[0].strip()})
    return out
def usage():
    """what is used against what is allowed: the AI questions of today, and every budget of this month -> [{id, name, used, of, waits, till, unit}]"""
    from . import tools_money as M
    out, s, l = [], missions.spent(), missions.limits(); out += [{"id": f"{k}:{dt.date.today()}", "name": n, "used": s[k], "of": l[k], "waits": 0, "till": "now", "ref": None, "show": lambda v: f"{v:g}"} for k, n in (("ai", "AI questions today"), ("calls", "tool runs today"), ("usd", "AI money today")) if l.get(k)]
    for b in store.find("budget", scope="real", limit=100):
        r = tools.TOOLS["budget_left"]["fn"]({"agent": "jarvis"}, b["title"]); P = [p for p in M.pays(M.this()) if p["cents"] < 0]; till = max((str(p.get("day") or p.get("date") or "")[:10] for p in P), default=""); out.append({"id": f"{b['id']}:{dt.date.today():%Y-%m}", "name": f"the {b['title']} budget", "used": r["spent"], "waits": r["pending"], "of": r["budget"], "till": till, "ref": b["id"], "show": M.usd})
    return out
def spend(w, now):
    out = []
    for u in usage():
        p = (u["used"] + u["waits"]) / u["of"]; lvl = 100 if p >= 1 else w["percent"] if p >= w["percent"] / 100 else 0
        if lvl: saw = f"{u['show'](u['used'])} of {u['show'](u['of'])} used" + (f", {u['show'](u['waits'])} still pending" if u["waits"] else "") + (f". Charges known until {u['till']}; one that is reported later is not in it" if u["ref"] and u["till"] else ""); out.append({"key": f"{u['id']}:{lvl}", "say": f"{cap(u['name'])}: {p:.0%}. {saw}.", "ref": u["ref"], "saw": saw})
    return out
def reach(url):
    """one public page, once -> (ok, words). Replaced in tests; the reader itself refuses anything that is not public"""
    r = web.get(url); return (r["status"] < 400, f"answered with {r['status']}")
def site(w, now):
    try: ok, how = reach(w["url"])
    except Refused as e: ok, how = False, str(e)
    n = 0 if ok else (w.get("fails") or 0) + 1; c = store.put("check", {"title": f"{w['name']}: {'works' if ok else 'failed'}", "ok": ok, "how": how, "at_time": dt.datetime.fromtimestamp(now).astimezone().isoformat(timespec="seconds"), "lookout": w["id"]}, client=w["client"], source=w["id"]); a = next((x for x in store.find("alert", limit=3000, lookout=w["id"], status="open")), None)
    w = store.put("lookout", {"fails": n, "every": 60 if 0 < n < 3 else 600, "last": how}, id=w["id"], keep=False)
    if ok and a: close(a, "checked", how); missions.tell(f"{w['name']} works again.", a["id"])
    return [{"key": "down", "again": True, "say": f"{w['name']} fails: {n} checks in a row, the last one {how}.", "ref": c["id"], "saw": how, "urgent": True, "about": w["url"]}] if n >= 3 or n == 2 and "did not answer" not in how else []
def form(w, now):
    """fill in our own test page once, look for it, take it out again. The page online is never touched: this goes straight into the test inbox"""
    from agency.os import studio
    s = store.get(w["site"]); k = f"olympus-check-{int(now)}"; f = lambda **x: studio.inquiry(s["id"], k, x.pop("name", "Olympus Check"), email="check@olympus.example", message=f"Automatic check {k}", **x); bad = []; made = []
    try:
        a, b = f(), f(); made = [a["id"]]; mine = [i for i in store.find("inquiry", limit=2000) if i["key"] == k]
        if len(mine) != 1: bad.append(f"one request arrived {len(mine)} times")
        if not b.get("again"): bad.append("the same request twice was counted twice")
        if any(i["scope"] == "real" or not i.get("test") for i in mine): bad.append("a check got into the real requests")
        try: f(name=""); bad.append("a request without a name was taken")
        except Refused: pass
    except Refused as e: bad.append(str(e))
    for i in made: [store.drop(r["id"]) for r in store.linked(i) if r["kind"] in ("task", "draft") and r["scope"] == "test"]; store.drop(i)
    c = store.put("check", {"title": f"Test form of {s['title']}: {'works' if not bad else 'failed'}", "ok": not bad, "how": "; ".join(bad) or "one request arrived once, a second copy was caught, an empty name was refused", "lookout": w["id"]}, client=s["client"], source=w["id"])
    a = next((x for x in store.find("alert", limit=3000, lookout=w["id"], status="open")), None); not bad and a and close(a, "checked", c["how"]); return [{"key": "form", "again": True, "say": f"The test form of {s['title']} fails: {c['how']}.", "ref": c["id"], "saw": c["how"], "about": s["id"]}] if bad else []
VER = re.compile(r"[ _-]*(?:\bv(?:ersion)?[ _.]?(\d+)|\((\d+)\)|\b(old|alt|draft|backup)\b)", re.I)
def rev(name): m = VER.search(pathlib.PurePath(name).stem.replace("_", " ")); return -1 if m and m[3] else int(m[1] or m[2]) if m else 0
def files_in(p):
    """the files of a project: its folder (never a hidden one, no links out) and the records that hold a file"""
    out = [{"name": pathlib.PurePath(str(r.get("path") or r["title"])).name, "at": r["made"], "ref": r["id"], "path": r.get("path")} for r in store.find("file", scope="real", limit=2000) if not p or r["client"] == p["client"] or r.get("project") == p["id"]]; f = pathlib.Path(p["folder"]) if p and p.get("folder") else None
    if f and f.is_dir():
        for x in list(f.rglob("*"))[:3000]:
            with contextlib.suppress(OSError):
                if x.is_file() and not x.is_symlink() and not any(y.startswith(".") for y in x.relative_to(f).parts): out.append({"name": x.name, "at": x.stat().st_mtime, "came": max(x.stat().st_mtime, x.stat().st_ctime), "ref": None, "path": str(x)})
    return out
def file(w, now):
    p = store.get((w["for"] or [""])[0]); t = store.get(w.get("task") or ""); L = [x for x in files_in(p) if set(w["words"]) & stems(re.sub(r"[_.-]+", " ", x["name"]))]; new = [x for x in L if x["name"] not in w["had"]]; out = []
    for x in new:
        best = max([y for y in L if y is not x], key=lambda y: (rev(y["name"]), y["at"]), default=None)
        if rev(x["name"]) < 0 or best and (rev(best["name"]), best["at"]) > (rev(x["name"]), x["at"]) and rev(best["name"]) != rev(x["name"]): out.append({"key": x["name"], "say": f"{x['name']} came in, but it is an older version" + (f" than {best['name']}" if best else "") + f". I still wait for {w['what']}.", "ref": x["ref"], "saw": x["name"]}); continue
        f = store.get(x["ref"] or "") or store.put("file", {"title": x["name"], "path": x["path"], "project": p and p["id"]}, key=x["path"], client=(p or {}).get("client", ""), source=w["id"])
        if t: store.link(t["id"], f["id"], "uses"); store.put("task", {"needs": "", "proof": [*(t.get("proof") or []), f["id"]]}, id=t["id"], by="jarvis")
        store.put("lookout", {"on": False, "ended": f"found: {x['name']}"}, id=w["id"], keep=False); out.append({"key": x["name"], "say": f"{x['name']} is here." + (f" I linked it to \"{t['title']}\"; nothing holds that up any more." if t else ""), "ref": f["id"], "saw": x["name"]})
    return out
def event(w, now):
    e = store.get(w["event"]); was = w["was"]; is_ = {k: e.get(k) for k in ("start", "end", "status", "place")} if e else {}
    if not e or e["gone"] or e["status"] == "cancelled": return [{"key": "gone", "say": f"{w['name']} was cancelled. It was {at_(C.epoch(was['start']))}.", "ref": w["event"], "saw": f"cancelled, was {was['start']}"}] if was["status"] != "cancelled" else []
    if (is_["start"], is_["end"]) == (was["start"], was["end"]): return []
    seen = sorted((e.get("seen") or {}).values(), key=lambda x: -(x.get("read") or 0)); src = (seen[0].get("calendar") if seen else e.get("calendar")) or "your calendar"; store.put("lookout", {"was": is_}, id=w["id"], keep=False)
    return [{"key": is_["start"] + is_["end"], "say": f"{w['name']} moved: from {at_(C.epoch(was['start']))} to {at_(C.epoch(is_['start']))}" + ("" if was["start"] != is_["start"] else f", it now ends {at_(C.epoch(is_['end']))}") + f". That is from the calendar {src}.", "ref": e["id"], "saw": f"{was['start']} -> {is_['start']} ({src})"}]
def at_risk():
    """projects against their own date -> ([{project, day, left, why}], [projects without a date])"""
    from .tools_next import deadlines
    bad, blind = [], []
    for p in store.find("project", scope="real", limit=300):
        if p.get("status", "active") != "active": continue
        L = [t for t in open_() if t.get("project") == p["id"] or p["client"] and t["client"] == p["client"]]; day = str(p.get("launch") or p.get("due") or "")[:10] or next((x["day"] for x in deadlines(p)), "")
        if not day: blind.append(p) if L else None; continue
        end = C.epoch(day) + DAY; left = (end - time.time()) / DAY; mins = sum(size(t) or 0 for t in L); hold = [t for t in L if stuck(t)]; late = [t for t in L if D._due(t) and D._due(t) < time.time()]
        why = [x for x in (left < 0 and L and f"the day is over and {n_(len(L), 'task')} {'is' if len(L) == 1 else 'are'} open", left >= 0 and mins / 60 > max(left, .2) * 4 and f"{mins / 60:.0f} hours of work in {n_(max(1, round(left)), 'day')}", late and f"{n_(len(late), 'task')} late", hold and left < 7 and f"{hold[0]['title']} {hold[0]and stuck(hold[0])[1]}", 0 <= left < 2 and len(L) > 3 and f"{len(L)} open tasks and {left:.0f} days") if x]
        if why: bad.append({"project": p, "day": day, "left": round(left, 1), "why": why, "tasks": [t["id"] for t in L]})
    return sorted(bad, key=lambda x: x["left"]), blind
def risk(w, now): return [{"key": f"{x['project']['id']}:{x['day']}:{len(x['why'])}", "say": f"{x['project']['title']} is at risk for {at_(C.epoch(x['day']), False)}: {'; '.join(x['why'])}.", "ref": x["project"]["id"], "saw": "; ".join(x["why"]), "about": x["project"]["id"]} for x in at_risk()[0]]
def decision(w, now):
    F = [p for i in w["for"] if (p := store.get(i))]; cl = {p["client"] for p in F if p["client"]}; ok = lambda r: not F or r["client"] in cl or r.get("project") in w["for"]; k = lambda s: frozenset(stems(s)); had = {k(missions.name(d)) for d in store.find("decision", limit=2000) if d["made"] <= w["since"]}
    out = [{"key": d["id"], "say": f"New decision{' in ' + F[0]['title'] if F else ''}: {missions.name(d)}.", "ref": d["id"], "saw": missions.name(d)} for d in store.find("decision", scope="real", limit=500) if d["made"] > w["since"] and d["by"] != "owner" and ok(d) and k(missions.name(d)) not in had]
    for t in store.find("thread", scope="real", limit=2000):
        if not ok(t): continue
        for x in real_replies(t, w["since"]):
            s = next((y.strip() for y in re.split(r"(?<=[.!?])\s+|\n+", own(x["text"])) if SAID.search(y) and not MIGHT.search(y) and not y.strip().endswith("?") and len(y) > 8), None)
            if s and k(s) not in had: out.append({"key": x["mid"], "say": f"{x.get('name') or 'Somebody'} decided something in \"{t['title']}\": \"{s[:160]}\"", "ref": t["id"], "saw": s})
    return out
PARTS = {"mail": r"mail|inbox|repl|thread", "calendar": r"event|calend|meeting|day_plan|week_fit"}
def touched(part):
    """what runs by itself and needs this part"""
    P = re.compile(PARTS.get(part, re.escape(part or "-"))); every = r"connection_sync|morning_brief|day_brief"; return [s["title"] for s in store.find("schedule", on=True, limit=300) if any(P.search(x["tool"]) or re.search(every, x["tool"]) for x in s["steps"])] + [w["title"] for k in ("lookout", "watch") for w in store.find(k, on=True, limit=300) if part == ("calendar" if w.get("type") == "event" else "mail" if w.get("type") in ("approve", "decision", None) else "-")]
def connection(w, now):
    out = []
    for i in w["slugs"]:
        p, d = C.provider(i), C.pulse(i); st, why = C.state(i)
        if st in ("expired", "error", "needs sign-in") and (d.get("ok") or d.get("trouble")): T_ = touched(p.get("part")); others = [C.provider(j)["name"] for j in w["slugs"] if j != i and C.state(j)[0] == "verified"]; out.append({"key": f"{i}:{(d.get('trouble') or {}).get('at', 0) if st != 'needs sign-in' else 'sign'}", "say": f"{p['name']} is not connected any more: {why} " + (f"Without it: {', '.join(T_[:4])}. " if T_ else "") + (f"{', '.join(others)} still works. " if others else "") + f"To fix it: {p['step'] or 'open Connections and tap Sign in'}", "ref": C.record(i).get("id"), "saw": why, "about": i})
    return out
def escalate(w, now):
    if now < w["then"]: return []
    r = store.get(w["target"]); store.put("lookout", {"on": False, "ended": "still open" if r and not r["gone"] and (r.get("status") or "open") not in context.OVER else "solved in time"}, id=w["id"], keep=False)
    return [{"key": "still", "say": f"{missions.name(r)} is still open since {at_(r['made'])}.", "ref": r["id"], "saw": r.get("status") or "open", "urgent": True, "about": r["id"]}] if r and not r["gone"] and (r.get("status") or "open") not in context.OVER else []
LOOK = {"approve": approve, "usage": spend, "site": site, "form": form, "file": file, "event": event, "risk": risk, "decision": decision, "connection": connection, "escalate": escalate}
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ != "looks"] + [looks]


# ------------------------------------------------------------------ setting them up
TELL = r"^(?:tell|notify|alert|warn|inform|ping) me (?:when|if|as soon as|once)"
@tool("watch_approval", "Tell him when somebody approves something", PLAN, "write", {"who": T, "what": T}, need=["who", "what"], hear=[TELL + r" (?P<who>.+?) (?:approves|agrees to|accepts|says yes to|signs off(?: on)?|likes) (?:the |my |our )?(?P<what>.+?)$"])
def watch_approval(ctx, who, what):
    p = context.project(); c = None
    if p and p["client"] and not missions.ID.fullmatch(who): c = next((x for x in store.find("contact", client=p["client"], limit=20) if who.lower() in x["name"].lower()), None)
    c = c or one("contact", who, "who"); p = p if p and p["client"] == c["client"] else next((x for x in store.find("project", client=c["client"], limit=5) if x.get("status", "active") == "active"), None) if c["client"] else None
    w = keep("approve", f"{c['name']} approves the {what}", p, client=c["client"], who=c["id"], what=f"the {what}", words=sorted(stems(what)), key=f"{c['id']}:{what.lower()}"); twin = [x for x in store.find("contact", limit=5000) if x["id"] != c["id"] and x["name"].split(" ")[0].lower() == c["name"].split(" ")[0].lower()]
    return {"say": f"I tell you when {c['name']} ({c.get('company') or c.get('email') or 'no company'}) writes a clear yes to the {what}" + (f", for {p['title']}" if p else "") + ". A yes with an if does not count." + (f" Not {twin[0]['name']}." if twin else ""), "lookout": w, "who": c["id"]}
@tool("watch_usage", "Tell him when usage comes close to what he allows", PLAN, "write", {"percent": {"type": "integer", "minimum": 10, "maximum": 100}}, hear=[TELL + r" (?:my |the |our )?(?:usage|spending|costs?|use) (?:approaches|gets close to|nears|reaches|comes close to|goes over|hits) (?:(?P<percent>\d+) ?(?:%|percent)(?: of (?:my |the )?(?:budget|limit))?|(?:my |the )?(?:budget|limit)s?)$"])
def watch_usage(ctx, percent=80): U = usage(); w = keep("usage", f"usage reaches {percent}% of what you allow", every=300, percent=percent, key="all"); return {"say": f"I tell you at {percent}% and again at the limit. Now: " + "; ".join(f"{u['name']} {u['show'](u['used'] + u['waits'])} of {u['show'](u['of'])}" for u in U if u["id"][:5] != "calls") + ". A charge the provider reports late shows up late, so I always say until which day I know them." + ("" if any(u["ref"] for u in U) else " No money budget is set yet; say, for example: my software budget is $50."), "lookout": w, "usage": [{k: v for k, v in u.items() if k != "show"} for u in U]}
def address(what):
    """the public address he means: one he said, or the one in a record -> (url, name, project)"""
    if u := web.url_of(what): 
        if "?" in u: raise Refused("Give me the plain address of the page.", "bad_input")
        return web.public(u), web.host(u), None
    P = context.project(); W = stems(re.sub(r"\b(?:page|site|website)\b", " ", what)); L = [(r, web.url_of(r.get(k))) for kind in ("project", "site", "page") for r in store.find(kind, scope="real", limit=300) for k in ("live", "url") if web.url_of(r.get(k))]; L += [(r, web.url_of(l.get("url") if isinstance(l, dict) else l)) for r in store.find("project", scope="real", limit=300) for l in r.get("links") or [] if web.url_of(l.get("url") if isinstance(l, dict) else l)]
    H = [x for x in L if W & stems(f"{missions.name(x[0])} {re.sub(r'[^a-z]+', ' ', x[1].lower())}")] or [x for x in L if P and x[0]["id"] == P["id"]] or (L if len({u for _, u in L}) == 1 else []); U = list(dict.fromkeys(u for _, u in H))
    if not U: raise Refused(f"I have no address for {what}. Say it with the address, for example: alert me if garden.example fails.", "which", slot="what", want="text")
    if len(U) > 1: raise Refused("Which one?", "which", slot="what", choices=[{"id": u, "kind": "page", "title": u} for u in U[:5]])
    r = H[0][0]; return U[0], what if not W else cap(what), r if r["kind"] == "project" else next((p for p in store.find("project", client=r["client"], limit=3) if r["client"]), None)
@tool("watch_site", "Check a public page every ten minutes and tell him when it really fails", PLAN, "write", {"what": T}, need=["what"], hear=[TELL + r" (?:the |my |our )?(?P<what>.+?(?: (?:page|site|website))|\S+\.[a-z]{2,}\S*) (?:fails|breaks|is down|goes down|stops working|does not load|is offline|goes offline)$"])
def watch_site(ctx, what):
    u, name, p = address(what); w = keep("site", f"{name} fails", p, every=600, key=u, url=u, name=name, about=u, fails=0); H = look(w); w = store.get(w["id"])
    return {"say": f"I look at {web.host(u)} every ten minutes. Now: it {w.get('last')}. " + ("I look again in a minute before I call it broken." if w.get("fails") else "One hiccup is not an alert: only when it fails again a minute later."), "lookout": w, "check": store.find("check", limit=1, lookout=w["id"])[0]["id"], "alerts": H}
@tool("watch_form", "Check the form of our own test page every day", PLAN, "write", {"site": T}, hear=[r"^(?:check|test|try) (?:our |my |the )?(?P<site>.*?) ?(?:test )?form (?:daily|every day|once a day|each day)$"])
def watch_form(ctx, site=""):
    L = [s for s in store.find("site", scope="real", limit=100) if s.get("client")] or store.find("site", limit=100); s = one("site", site, "site") if site and site.lower() not in ("test", "our", "") else L[0] if len(L) == 1 else None
    if not L: raise Refused("There is no page of ours with a form yet.", "not_ready")
    if not s: context.which("page", L[:6], "site")
    w = keep("form", f"the test form of {s['title']} fails", next(iter(store.find("project", client=s["client"], limit=1)), None) if s["client"] else None, every=DAY, client=s["client"], site=s["id"], about=s["id"], key=s["id"]); H = look(w); c = store.find("check", limit=1, lookout=w["id"])[0]; live = web.url_of(s.get("live"))
    return {"say": f"Every day I fill in the form of {s['title']} once, in our test inbox. Now: {c['how']}." + (f" The page is also online at {web.host(live)}; I never fill in that one, real people write there." if live else ""), "lookout": store.get(w["id"]), "check": c, "alerts": H}
@tool("watch_file", "Wait for a file that is missing and give it to the task that needs it", PLAN, "write", {"what": T}, need=["what"], hear=[r"^(?:watch|look out|wait|keep an eye out) for (?:the |a |my )?missing (?P<what>.+?)$", TELL + r" (?:the |a )?missing (?P<what>.+?) (?:arrives|comes|is there|shows up|is here)$"])
def watch_file(ctx, what):
    what = re.sub(r"^(?:(?:the|a|an|my|our|missing) )+", "", what.strip(), flags=re.I)
    W = stems(re.sub(r"\b(?:file|files|document|asset|brand)\b", " ", what)); L = [t for t in open_() if t.get("needs")]; t = next((t for t in L if W & stems(t["needs"])), None) or (L[0] if len(L) == 1 and not W else next((t for t in L if stems(what) & stems(t["needs"])), None)); W = W or (stems(t["needs"]) if t else set()) or {"brand", "logo"}
    p = (store.get(t.get("project") or "") if t else None) or (next(iter(store.find("project", client=t["client"], limit=1)), None) if t and t["client"] else None) or context.project(); had = [x["name"] for x in files_in(p) if W & stems(re.sub(r"[_.-]+", " ", x["name"]))]
    w = keep("file", f"the missing {what} arrives", p, every=60, what=f"the {what}", words=sorted(W), task=t and t["id"], had=had); return {"say": f"I wait for the {what}" + (f" in {p['title']}" if p else "") + (f" and give it to \"{t['title']}\", which needs it" if t else ". No task says that it needs it") + "." + (f" {had[0]} is already there; an older version does not count." if had else ""), "lookout": w, "task": t}
@tool("watch_event", "Tell him when a meeting moves or is cancelled", PLAN, "write", {"what": T}, need=["what"], hear=[TELL + r" (?:the |my |our )?(?P<what>.+?) (?:moves|is moved|changes(?: time)?|gets moved|is rescheduled|is cancelled|shifts)$"])
def watch_event(ctx, what):
    if re.fullmatch(r"(?:next )?(?:call|meeting|appointment)", what.strip(), re.I): e = next((e for e in A.between(A._now(), A._now() + dt.timedelta(30)) if not e["day"] and (what.lower().endswith("appointment") or re.search(r"call|meet|zoom|with", e["title"], re.I))), None)
    else: e = one("event", what, "what")
    if not e: raise Refused("I see no call in your calendar.", "bad_input")
    e = store.get(e["id"])
    w = keep("event", f"{e['title']} moves", context.project() if context.project() and context.project()["client"] == e["client"] else None, client=e["client"], event=e["id"], name=e["title"], was={k: e.get(k) for k in ("start", "end", "status", "place")}, key=e["id"]); return {"say": f"I tell you when {e['title']} moves. It is {at_(C.epoch(e['start']))} now. A new color or note is not news.", "lookout": w, "event": e["id"]}
@tool("watch_risk", "Projects that will not make their date, and tell him when one more gets there", PLAN, "write", {}, hear=[r"^(?:flag|show|find|list|watch|warn me about) (?:the |my |all )?projects (?:at|in|that are at) risk$", r"^(?:which|what) projects are (?:at risk|in danger|going to be late)$"])
def watch_risk(ctx):
    bad, blind = at_risk(); w = keep("risk", "a project is at risk", every=3600, key="all"); store.put("lookout", {"seen": [h["key"] for h in risk(w, 0)]}, id=w["id"], keep=False)
    return {"say": ("; ".join(f"{x['project']['title']}, due {at_(C.epoch(x['day']), False)}: {', '.join(x['why'])}" for x in bad) + "." if bad else "No project is at risk.") + (f" {', '.join(p['title'] for p in blind[:4])} {'has' if len(blind) == 1 else 'have'} no date, so I cannot tell; give me one." if blind else "") + " From now on I tell you when one gets there.", "items": [x["project"] for x in bad], "risk": [{**x, "project": x["project"]["id"]} for x in bad], "no_date": [p["id"] for p in blind], "lookout": w}
@tool("watch_decisions", "Tell him about new decisions in a project", PLAN, "write", {"project": T}, hear=[r"^(?:tell|notify|alert|inform) me (?:about|of|when there (?:is|are)) (?:a )?new (?:(?P<project>.+?) )?decisions?$"])
def watch_decisions(ctx, project=""):
    p = one("project", project) if project and project.lower() not in ("project", "projects", "client") else context.project(); w = keep("decision", f"there is a new decision{' in ' + p['title'] if p else ' in a project'}", p, every=60, key=p["id"] if p else "all"); return {"say": f"I tell you when something new is decided{' in ' + p['title'] if p else ' in any project'}, with the sentence it stands in. An old decision that is only quoted is not new.", "lookout": w}
@tool("watch_connection", "Tell him when an account loses its connection, and what stops with it", PLAN, "write", {"what": T}, need=["what"], hear=[TELL + r" (?:my |the )?(?P<what>.+?) (?:disconnects?|is disconnected|gets disconnected|loses (?:its |the )?(?:access|connection)|signs? out|needs a new sign-in|expires)$"])
def watch_connection(ctx, what):
    k = what.lower().removesuffix(" account"); L = [p for p in C.TABLE if k in p["name"].lower() or k in p["id"]]
    if not L: raise Refused(f"I know no account called {what}.", "bad_input")
    M = [p["name"] for p in L if C.pulse(p["id"]).get("ok")]; w = keep("connection", f"{what} disconnects", every=60, slugs=[p["id"] for p in L], key=k); return {"say": f"I tell you when {' or '.join(p['name'] for p in L)} loses its connection, what stops with it, and how to sign in again." + ("" if M else " None of them is connected right now."), "lookout": w}
@tool("escalate_if", "Bring something up again if it is still open then", PLAN, "write", {"what": T, "when": T}, need=["when"], hear=[r"^(?:raise|escalate|bring up|flag|remind me of) (?P<what>.+?) (?:again )?if (?:it(?:'s| is) )?still (?:open|not done|unsolved|unresolved|there|broken) (?P<when>.+?)$"])
def escalate_if(ctx, when, what=""):
    x = clock.at(when)
    if not x: raise Refused("When should I look again?", "which", slot="when", want="time", args={"what": what})
    r = thing(what); t = (x.start.replace(hour=9) if x.day else x.start).timestamp(); w = keep("escalate", f"{missions.name(r)} is still open {at_(t)}", every=20, client=r["client"], target=r["id"], then=t, key=r["id"], about=r["id"], seen=[]); return {"say": f"If {missions.name(r)} is still open {at_(t)}, I bring it up as urgent. If it is solved before that, you hear nothing.", "lookout": w, "record": r}
def thing(what, kinds=("alert", "incident", "task")):
    """the issue he means: the one just shown, else the newest open one"""
    if what and missions.ID.fullmatch(what): return store.get(what)
    if what and not re.fullmatch(r"(?:this|that|the|it|these)?(?: (?:last|same))? ?(?:issue|problem|alert|notice|one|thing|notification)?s?", what.strip(), re.I): return one(kinds, what, "what")
    r = next((r for x in context.talk()["things"] if x["kind"] in kinds and (r := context.record(x))), None) or next((r for k in kinds[:2] for r in sorted(store.find(k, limit=50), key=lambda r: -r["at"]) if (r.get("status") or "open") == "open"), None)
    if not r: raise Refused("Which issue? I see none that is open.", "bad_input")
    return r
@tool("watches_show", "Everything JARVIS keeps an eye on", PLAN, "read", {}, hear=[r"^(?:what|which things) (?:are you|do you) (?:watch(?:ing)?|monitor(?:ing)?|check(?:ing)?|keep(?:ing)? an eye on)(?: for me)?$", r"^show (?:my |all |the )?(?:watches|lookouts|monitoring)$"])
def watches_show(ctx): L = store.find("lookout", on=True, limit=300); return {"say": (f"{n_(len(L), 'thing')}: " + "; ".join(w["title"] + ("" if on_(w) else " (paused)") for w in L[:8]) + "." if L else "I watch nothing at the moment. Say, for example: tell me if the call moves."), "items": L}


# ------------------------------------------------------------------ an alert, closed, joined, explained
def close(a, how, saw=""): return store.put("alert", {"status": "closed", "closed": time.time(), "closed_by": how, "proof": saw}, id=a["id"], by="jarvis" if how == "checked" else "owner")
@tool("issue_fixed", "Close an alert after checking that it is really over", PLAN, "write", {"what": T}, hear=[r"^(?:mark|set|close) (?:the |this |that )?(?P<what>issue|problem|alert|incident|.+? (?:issue|problem|alert)) (?:as )?(?:fixed|solved|resolved|over|closed)$", r"^(?:the |this |that )(?P<what>issue|problem|alert) is (?:fixed|solved|resolved)$"])
def issue_fixed(ctx, what=""):
    a = thing(what, ("alert", "incident")); w = store.get(a.get("lookout") or "")
    if a["kind"] == "incident" or not w or w["type"] in ("approve", "decision", "event", "file", "usage"):
        store.put(a["kind"], {"status": "closed", "closed": time.time(), "closed_by": "owner"}, id=a["id"], by="owner"); return {"say": f"Closed on your word: {missions.name(a)}. I cannot check this one myself; if it comes again, I tell you.", "alert": store.get(a["id"]), "checked": False}
    H = LOOK[w["type"]]({**w, "fails": 1} if w["type"] == "site" else w, time.time()); bad = [h for h in H if h["key"] == a["key"].split(":", 1)[1].split(":", 1)[-1] or h["key"] in a["key"]] or w["type"] == "site" and (store.get(w["id"]).get("fails") or 0) > 0
    if bad: return {"say": f"It is not over yet. I looked again just now: {H[0]['saw'] if H else store.get(w['id']).get('last')}. The alert stays open.", "alert": store.get(a["id"]), "checked": True}
    p = next((c["how"] for c in store.find("check", limit=1, lookout=w["id"])), "the reason for it is gone"); store.put("lookout", {"seen": [k for k in store.get(w["id"])["seen"] if k not in a["key"]]}, id=w["id"], keep=False); return {"say": f"Closed. I looked again just now: {p}. If it comes back, you hear it as the same issue.", "alert": close(store.get(a["id"]), "checked", p), "checked": True}
@tool("alerts_join", "Make one alert of several about the same thing", PLAN, "write", {}, hear=[r"^(?:combine|merge|join|group|collapse) (?:these|the|my|all)(?: open)? (?:alerts|notices|notifications)(?: (?:about|on|for) (?:one|the same|this) (?:issue|problem|thing))?$"])
def alerts_join(ctx):
    L = [r for x in context.talk()["things"] if x["kind"] == "alert" and (r := context.record(x)) and r["status"] == "open"]; L = L if len(L) > 1 else store.find("alert", status="open", limit=200); G = {}; [G.setdefault(a["about"], []).append(a) for a in L]; one_ = [g for g in G.values() if len(g) > 1]; apart = [a for g in G.values() for a in g if len(g) == 1]; out = []
    for g in one_:
        g.sort(key=lambda a: a["first"]); a = g[0]; E = sorted([e for x in g for e in x["evidence"]], key=lambda e: e["at"]); out.append(store.put("alert", {"evidence": E[-30:], "count": sum(x["count"] for x in g), "last": max(x["last"] for x in g), "urgent": any(x["urgent"] for x in g), "joined": [x["id"] for x in g[1:]], "also": [x["title"] for x in g[1:]]}, id=a["id"], by="owner")); [(store.put("alert", {"status": "merged", "merged_into": a["id"]}, id=x["id"], by="owner"), store.link(a["id"], x["id"], "holds")) for x in g[1:]]
    same = [a for a in apart if any(b is not a and stems(b["title"]) & stems(a["title"]) for b in apart)]
    if not out: return {"say": "Nothing to combine: " + (f"{' and '.join(a['title'].rstrip('.') for a in same[:2])} look alike but come from two different things, so they stay apart." if same else "there are no two alerts about the same thing."), "items": L, "joined": []}
    return {"say": " ".join(f"One alert now: {a['title'].rstrip('.')}. {n_(len(a['joined']) + 1, 'alert')} and {n_(len(a['evidence']), 'finding')} are in it." for a in out) + (f" Left apart: {'; '.join(a['title'].rstrip('.') for a in apart[:3])}." if apart else ""), "items": [*out, *apart], "joined": [a["id"] for a in out]}
@tool("why_told", "Why he got a notice: the condition, what set it off, and where it stands", PLAN, "read", {"what": T}, hear=[r"^why (?:did|do|am) (?:i|you) (?:get|getting|see|receive|got|tell me|send me|show me) (?:this|that|the)(?: last)? ?(?:notification|notice|alert|message|warning)?$", r"^what (?:caused|triggered) (?:this|that|the last) (?:notification|notice|alert|warning)$"])
def why_told(ctx, what=""):
    l = next((l for l in reversed(store.logs(limit=3000)) if l["level"] in ("tell", "held")), None)
    if not l: return {"say": "I have not told you anything by myself yet.", "items": []}
    a = store.get(l["ref"] or ""); at = at_(l["at"])
    if not a or a["kind"] != "alert":
        why = {"mission": "a job you started ended", "reminder": "you asked to be reminded", "saved_search": "it fits a search you keep"}.get((a or {}).get("kind"), "") or (next((f"you asked to be reminded before {missions.name(a)}" for x in store.find("reminder", limit=500) if a and x["of"] == a["id"]), "") or next((f"it fits a search you keep: {x['title'][5:]}" for x in store.find("saved_search", limit=200) if a and a["id"] in x["seen"]), "")) or "it was marked as worth telling"
        return {"say": f"{at}: \"{l['what'][:160]}\" You got it because {why}." + (f" It comes from {missions.name(a)}." if a else ""), "items": [a] if a else [], "condition": why}
    e = a["evidence"][-1]; r = store.get(e["ref"] or ""); say = f"You asked me to tell you when {a['condition']}. {cap(at)} I saw: {e['saw'].rstrip('.')}." + (f" The source is {missions.name(r)}." if r else "")
    now = r and r["rev"] != e["rev"]; return {"say": say + (" The source has changed since then" + (f"; it is {at_(C.epoch(r['start']))} now" if r["kind"] == "event" else "") + ". What I saw at the time is kept here." if now else "") + (" The alert is closed." if a["status"] != "open" else ""), "items": [x for x in (a, r) if x], "condition": a["condition"], "saw": e["saw"], "changed": bool(now)}


# ------------------------------------------------------------------ pausing and ending
def in_project(p): return [w for w in store.find("lookout", on=True, limit=1000) if p["id"] in w["for"] or not w["for"] and p["client"] and w["client"] == p["client"]]
def jobs_of(p): return [s for s in store.find("schedule", limit=300) if (x := json.dumps([s["title"], s["steps"], s.get("goal")], default=str)) and (p["id"] in x or p["title"].lower() in x.lower())]
@tool("watch_pause", "Stop watching a project for a while; everything stays set up", PLAN, "write", {"project": T, "until": T}, hear=[r"^(?:stop|pause|suspend) (?:monitoring|watching|checking|the checks (?:for|of|on)|monitoring of) (?:the |my )?(?P<project>.+?)(?: (?:temporarily|for now|for a while|until (?P<until>.+?)))$", r"^(?:pause|suspend) (?:monitoring|watching|checking|the checks (?:for|of|on)) (?:the |my )?(?P<project>.+?)$"])
def watch_pause(ctx, project="", until=""):
    p = one("project", project or "this project"); L = in_project(p); x = clock.at(until) if until else None; J = [s for s in jobs_of(p) if s["on"]]; t = (x.start.replace(hour=0) if x.day else x.start).timestamp() if x else None
    [store.put("lookout", {"off_for": sorted({*(w.get("off_for") or []), p["id"]}), **({"until": t} if t and set(w["for"]) <= {p["id"]} else {}), **({"off_for": [p["id"]], "for": [p["id"]]} if not w["for"] else {})}, id=w["id"], by="owner") for w in L]; [store.put("schedule", {"on": False, "paused_with": p["id"]}, id=s["id"], by="owner") for s in J]; run_ = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN and any(str(m.get("asked") or "").startswith(s["id"]) for s in J)]
    if not L and not J: return {"say": f"I was not watching anything in {p['title']}.", "items": []}
    return {"say": f"{p['title']}: {n_(len(L) + len(J), 'check')} paused" + (f" until {at_(t, False)}" if t else "") + ". They keep their settings; say: watch it again." + (f" {run_[0]['title']} is running right now; it ends, and then rests too." if run_ else ""), "items": [*L, *J], "until": t}
@tool("watch_on", "Go on watching a project", PLAN, "write", {"project": T}, hear=[r"^(?:start|resume|go on|continue) (?:monitoring|watching|checking) (?:the |my )?(?P<project>.+?)(?: again)?$", r"^watch (?P<project>it|this project|that project|.+? project) again$"])
def watch_on(ctx, project=""):
    p = one("project", project if project not in ("it", "") else "this project"); L = [w for w in store.find("lookout", on=True, limit=1000) if p["id"] in (w.get("off_for") or [])]; J = [s for s in store.find("schedule", limit=300) if s.get("paused_with") == p["id"]]; miss = [x for w in L for x in w.get("missed") or []]
    [store.put("lookout", {"off_for": [i for i in w["off_for"] if i != p["id"]], "until": None, "missed": []}, id=w["id"], by="owner") for w in L]; [store.put("schedule", {"on": True, "paused_with": None, "last": time.time()}, id=s["id"], by="owner") for s in J]
    return {"say": f"{p['title']}: {n_(len(L) + len(J), 'check')} on again." + (f" In between: {'; '.join(miss[:3])}" if miss else "") if L or J else f"Nothing was paused in {p['title']}.", "items": [*L, *J]}
@tool("watch_end", "End the checks of a site or project for good; what they found stays", PLAN, "write", {"what": T}, hear=[r"^(?:stop|remove|end|delete|drop) (?:the |all |my )?(?:checks?|monitoring|watches|jobs)(?: (?:for|of|on) (?P<what>.+?))$", r"^stop (?:monitoring|watching|checking) (?P<what>.+?) (?:for good|forever|completely)$"])
def watch_end(ctx, what=""):
    if re.fullmatch(r"(?:an?|the|my|every|all) (?:archived|old|closed|finished) (?:sites?|projects?|websites?|pages?)", what.strip(), re.I):
        L = [p for p in store.find("project", scope="real", limit=300) if p.get("status") in context.OVER and (in_project(p) or any(s["on"] for s in jobs_of(p)))]
        if not L: return {"say": "No archived site has checks that still run.", "items": []}
        if len(L) > 1: context.which("site", L, "what")
        p = L[0]
    else: p = one("project", what, "what", closed=True)
    W, J = in_project(p), [s for s in jobs_of(p) if s["on"]]; share = [w for w in W if set(w["for"]) - {p["id"]}]; mine = [w for w in W if w not in share]
    [store.put("lookout", {"for": [i for i in w["for"] if i != p["id"]], "off_for": [i for i in w.get("off_for") or [] if i != p["id"]]}, id=w["id"], by="owner") for w in share]; [store.drop(w["id"]) for w in mine]; [store.put("schedule", {"on": False, "ended_with": p["id"]}, id=s["id"], by="owner") for s in J]; n = sum(len(store.find("check", limit=2000, lookout=w["id"])) for w in mine)
    return {"say": f"{p['title']}: {n_(len(mine) + len(J), 'check')} ended." + (f" {n_(n, 'result')} from before stay readable." if n else " What they found before stays.") + (f" {share[0]['title']} goes on, because {store.get(next(i for i in share[0]['for'] if i != p['id']))['title']} uses it too." if share else ""), "ended": [w["id"] for w in mine], "shared": [w["id"] for w in share], "items": [p]}


# ------------------------------------------------------------------ how news reaches him
def rules(): return {"less": [], "inside": [], "at": None, "sent": 0, **(store.meta("notices") or {})}
def kinds_of(ref, agent):
    """the words a notice answers to: its agent, the kind of its record, "project" when it belongs to one, the name of its project, client and routine"""
    r = store.get(ref or "") or {}; out = {agent, r.get("kind", ""), r.get("type", "")}; m = r if r.get("kind") == "mission" else None; P = [p for i in [*(r.get("for") or []), r.get("project"), r.get("about")] if isinstance(i, str) and (p := store.get(i)) and p["kind"] == "project"]
    if r.get("client") or P or r.get("kind") == "project": out |= {"project", "client"} | {w for p in P or [r] for w in context.words(f"{missions.name(p)} {p.get('alias') or ''}")} | ({r["client"]} if r.get("client") else set())
    if m and (s := store.get(str(m.get("asked") or "").split(":")[0])): out |= set(context.words(s["title"]))
    return {x.lower() for x in out if x}
def way(text, ref, agent, urgent, now=None):
    """held (the morning report or his hour), inside (only in Olympus) or "" """
    n, now, r = rules(), now or time.time(), store.get(ref or "") or {}; s = store.get(str(r.get("asked") or "").split(":")[0]) if r.get("kind") == "mission" else r; w = store.get(r.get("lookout") or "") if r.get("kind") == "alert" else None
    if not urgent and any((x or {}).get("mute") and x["mute"] > now for x in (s, w)): return "held"
    K = kinds_of(ref, agent); hit = lambda L: any(x == "all" or x in K for x in L)
    if not urgent and (n["at"] or hit(n["less"])): return "held"
    return "inside" if hit(n["inside"]) else ""
missions.WAYS[:] = [way]
def digest(now=None):
    """what waited, once a day at his hour, in one piece; if the computer slept then, as soon as it is awake"""
    n, now = rules(), now or time.time()
    if not n["at"]: return
    t = missions.slot({"every": "day", "at": n["at"]}, now)
    if t <= n["sent"]: return
    L = list({l["what"]: l for l in store.logs(limit=3000) if l["level"] == "held" and l["at"] > n["sent"] and l["at"] <= now}.values()); store.meta("notices", {**n, "sent": now})
    if not L: return
    b = store.put("brief", {"title": f"{n_(len(L), 'update')}, {at_(now, False)}", "type": "digest", "text": "\n".join(f"- {l['what']}" for l in L)}, by="jarvis"); missions.say_now(f"{n_(len(L), 'update')} from today: " + "; ".join(l["what"].rstrip(".") for l in L[:3]) + ("." if len(L) < 4 else f"; and {len(L) - 3} more."), b["id"]); return b
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ != "digest"] + [digest]


SORT = {"low-priority": "all", "low priority": "all", "unimportant": "all", "small": "all", "non-urgent": "all", "nonurgent": "all", "": "all", "all": "all"}
def sort_(what): w = re.sub(r"^(?:the|my|these|those) ", "", (what or "").lower().strip()); return SORT.get(w) or {"projects": "project", "clients": "client", "trading": "friday", "agency": "edith", "missions": "mission", "job": "mission", "jobs": "mission"}.get(w) or w
@tool("notices_less", "Fewer notices of a kind: they wait for the morning report; urgent ones still come", PLAN, "write", {"what": T, "less": {"type": "boolean"}}, hear=[r"^(?:reduce|cut(?: down)?(?: on)?|send fewer|show fewer|fewer|less) (?:the |my )?(?P<what>.*?) ?(?:notices|notifications|alerts|updates|messages)$"])
def notices_less(ctx, what="", less=True):
    n, k = rules(), sort_(what); L = [x for x in n["less"] if x != k] + ([k] if less else []); store.meta("notices", {**n, "less": L}); name = "everything that is not urgent" if k == "all" else f"{k} news"
    return {"say": f"{cap(name)} waits for the morning report from now on. An urgent one still comes at once, also about that." if less else f"{cap(name)} comes at once again.", "rules": rules()}
@tool("notices_more", "Show notices of a kind at once again", PLAN, "write", {"what": T}, hear=[r"^(?:show|give|send|tell) me (?:all )?(?:the |my )?(?P<what>.*?) ?(?:notices|notifications|alerts|updates) (?:at once |right away )?(?:again|at once|right away)$"])
def notices_more(ctx, what=""): n, k = rules(), sort_(what); store.meta("notices", {**n, "less": [] if k == "all" else [x for x in n["less"] if x != k], "inside": [] if k == "all" else [x for x in n["inside"] if x != k], "at": None if k == "all" else n["at"]}); return {"say": f"{'All' if k == 'all' else cap(k)} notices come at once again.", "rules": rules()}
@tool("notices_inside", "Keep notices of a kind inside Olympus: no pop-up from the computer", PLAN, "write", {"what": T, "inside": {"type": "boolean"}}, hear=[r"^keep (?:the |my |all )?(?P<what>.*?) ?(?:notices|notifications|alerts|messages|news|updates) (?:only )?(?:inside|in|within) (?:olympus|the app|here|the dashboard)$"])
def notices_inside(ctx, what="", inside=True): n, k = rules(), sort_(what); store.meta("notices", {**n, "inside": [x for x in n["inside"] if x != k] + ([k] if inside else [])}); off = store.meta("notices.blocked"); return {"say": f"{'All' if k == 'all' else cap(k)} notices stay inside Olympus now; the computer shows no pop-up for them. Nothing is lost." + (f" Your computer blocks my pop-ups anyway ({off}); everything is kept here." if off else ""), "rules": rules()}
@tool("notices_at", "Everything that is not urgent once a day, at his hour", PLAN, "write", {"at": T}, need=["at"], hear=[r"^(?:show|give|send|tell|keep)(?: me)? (?:the |my |all )?(?:non-?urgent|small|unimportant|normal|low[- ]priority) (?:updates|news|notices|things|notifications)(?: once(?: a day)?)?(?: every day)? (?:at|for|until) (?P<at>.+?)$"])
def notices_at(ctx, at):
    m = re.fullmatch(r"(\d{1,2}|[a-z]+)(?: ?(?::|h) ?(\d\d))? ?(a\.?m\.?|p\.?m\.?|o'?clock)?", at.strip().lower()); h = (int(m[1]) if m[1].isdigit() else clock.NUM.get(m[1])) if m else None; h = {"noon": 12}.get(at.strip().lower(), h)
    if h is None or not 0 <= h < 24: raise Refused("At which hour?", "which", slot="at", want="text")
    h = h + 12 if h < 12 and ((m and (m[3] or "").startswith("p")) or not (m and m[3] and m[3].startswith("a")) and 1 <= h <= 7) else h; t = f"{h:02d}:{(m and m[2]) or '00'}"; store.meta("notices", {**rules(), "at": t, "sent": time.time()}); return {"say": f"What is not urgent comes once a day at {store.nice(dt.datetime.strptime(t, '%H:%M'), '%I:%M %p')}, in one piece. If this computer sleeps then, right after it wakes. An urgent thing still comes at once.", "rules": rules()}
@tool("notices_mute", "No news from one routine until a day; it goes on working", PLAN, "write", {"what": T, "until": T}, need=["until"], hear=[r"^(?:mute|silence|snooze|hush) (?:the |my )?(?P<what>.+?) (?:until|till) (?P<until>.+?)$", r"^(?:mute|silence|snooze) (?:the |my )?(?P<what>.+?) for (?P<until>(?:an? |one |two |three |\d+ )(?:hours?|days?|weeks?))$"])
def notices_mute(ctx, until, what=""):
    x = clock.at(until) or clock.at(f"in {until}")
    if not x: raise Refused("Until when?", "which", slot="until", want="time", args={"what": what})
    K = ("schedule", "lookout"); w = what.strip().lower(); r = None if w not in ("this routine", "it", "this", "that routine", "") else next((r for y in context.talk()["things"] if y["kind"] in K and (r := context.record(y))), None) or next(iter(store.find("schedule", on=True, limit=2)), None) if w in ("this routine", "it", "this", "that routine", "") else one(K, what, "what")
    if not r: raise Refused("Which routine? Say its name.", "which", slot="what", want="text", args={"until": until})
    t = (x.start.replace(hour=0, minute=0) if x.day else x.start).timestamp(); store.put(r["kind"], {"mute": t}, id=r["id"], by="owner"); return {"say": f"{missions.name(r)} is quiet until {at_(t, False)}, then it speaks again by itself. It goes on working, and something urgent still comes through.", "record": store.get(r["id"]), "until": t}
