"""What he told JARVIS, with its day, its source, where it counts and until when: preferences, facts, prices, decisions, names, promises. An older fact is never lost: it is marked old.

A memory: {"text", "about": preference|fact|price|style|alias|note, "subject", "value", "project": id or "", "state": now|old, "from", "until", "said": his own words}.
know(...) is the one reader: only what counts now, here, in this project."""
import datetime as dt, pathlib, re, time
from . import context, missions, search as S, store, tools
from .context import one
from .tools import Refused, tool
from .tools_core import iso, plain, when

T = {"type": "string"}; G = "Missions and memory"
now = lambda: dt.datetime.now().astimezone(); _d = lambda t: store.nice(dt.datetime.fromtimestamp(t), "%b %d, %Y")
MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?(?: (?:a|per) (?:month|year|hour))?")


def split(text):
    """"mornings are for trading" -> (subject, value); ("", text) when it is not of that form"""
    m = re.match(r"^(?:that )?(?:the |my |our )?(?P<a>[\w' &-]{2,50}?) (?:is|are|costs?|will be|moved to|(?:is|are) now)(?: for| on| at| in)? (?P<b>.+?)[.!]?$", text.strip(), re.I) or re.match(r"^i (?:prefer|like|want|hate)(?P<a>) (?P<b>.+?)[.!]?$", text.strip(), re.I); return (m["a"].lower().strip(), m["b"].strip()) if m else ("", text.strip())
same = lambda a, b: bool(a) and {S.stem(w) for w in context.words(a)} == {S.stem(w) for w in context.words(b)}
def alive(m): return m.get("state", "now") == "now" and (not m.get("until") or dt.datetime.fromisoformat(m["until"]) > now())
def know(about=None, subject=None, project=...):
    """what counts now. project: its own rule beats the general one; a rule of another project never counts (... = the project he is in)"""
    p = context.project() if project is ... else project; pid = p["id"] if p else ""; L = [m for m in store.find("memory", limit=5000) if (about is None or m.get("about") == about) and not m.get("card") and alive(m) and (not m.get("project") or m["project"] == pid) and (subject is None or same(m.get("subject"), subject))]
    own = [m for m in L if m.get("project")]; return own + [m for m in L if not m.get("project") and not any(same(m.get("subject"), o.get("subject")) for o in own)]


def about(c):
    """what he told me about one person: the lines that name them. A first name two people share is said as such, never guessed"""
    first = c["name"].split()[0]; two = sum((o.get("name") or "").split()[:1] == [first] for o in store.find("contact", limit=3000)) > 1; R = []
    for m in know():
        if m.get("about") in ("alias", "style", "format") or not re.search(rf"\b{re.escape(first)}\b", m["text"], re.I): continue
        sure = not two or c["name"].lower() in m["text"].lower() or m["client"] and m["client"] == c["client"]
        if not sure and any(o["name"].lower() in m["text"].lower() for o in store.find("contact", limit=3000) if o["id"] != c["id"] and o.get("name")): continue
        R.append({**m, "sure": bool(sure)})
    return R


def save(ctx, text, about="note", subject="", value="", project="", until="", client="", replace=True):
    """one memory; an older one about the same thing, in the same place, is kept as old"""
    if context.temporary(): raise Refused("This conversation is temporary, so I keep nothing from it.", "denied")
    if store.clean(text) != text: raise Refused("That looks like a password or a key. I do not keep those: use your password app.", "denied")
    was = [m for m in store.find("memory", limit=5000) if alive(m) and not m.get("card") and subject and same(m.get("subject"), subject) and (m.get("project") or "") == project and str(m.get("value")).lower() != str(value).lower()] if replace else []
    m = store.put("memory", {"text": text, "about": about, "subject": subject, "value": value, "project": project, "state": "now", "from": now().isoformat(timespec="minutes"), "until": until, "said": context.talk().get("words") or text, "confirmed": time.time()}, key=f"{project}|{text.lower().strip(' .')}", client=client, by=ctx["agent"], source=ctx["mission"] or "said")
    for o in was: store.put("memory", {"state": "old", "to": now().isoformat(timespec="minutes"), "replaced_by": m["id"]}, id=o["id"], by=ctx["agent"]); store.link(m["id"], o["id"], "replaces")
    return m, was


@tool("remember", "Remember something for good, or until a day", G, "write", {"text": T, "about": T, "until": T}, need=["text"], hear=[r"^(?:please )?remember (?:that |to )?(?P<text>.+?)(?: (?:until|till) (?P<until>(?:next )?(?:mon|tue|wed|thu|fri|sat|sun|tomorrow|tonight|the end|in |\d|january|february|march|april|may|june|july|august|september|october|november|december).*?))?[.!]?$", r"^note(?: down|:) (?P<text>.+)", r"^(?:make a )?note that (?P<text>.+)"])
def remember(ctx, text, about="", until=""):
    from . import tools_call
    if not about and not until and re.match(r"(?:\w+,? )?note(?: down|:) ", context.talk().get("words") or "", re.I) and tools_call.live(): return tools_call.call_line(ctx, text)          # "note: ..." while he is on a call is about that call
    end = ""
    if until:
        x = when(until)
        if not x: raise Refused("Until when?", "which", slot="until", want="time")
        end = (x if re.search(r"\d ?(?:am|pm)|\d:\d\d|\bat \w|noon|morning|night", until, re.I) else x.replace(hour=23, minute=59)).astimezone().isoformat(timespec="minutes")
    if re.fullmatch(r"(?:this|that|the) (?:price|number|amount|offer)", text.strip(" ."), re.I):
        about = "price"; near = [r for x in context.talk()["things"][:5] if (r := context.record(x))]; src = [(MONEY.findall(t), r) for t, r in [*((c["text"] + " " + c["say"], None) for c in store.find("chat", limit=3)), *((S.body(r), r) for r in near)]]; hit = next(((p[0], r) for p, r in src if p), None)
        if not hit: raise Refused("Which price?", "which", slot="text", want="text")
        text, value, subject, src = f"The price is {hit[0]}" + (f" ({missions.name(hit[1])})" if hit[1] else ""), hit[0], "price", hit[1]
    else: subject, value = split(text); src = None
    about = about or ("price" if MONEY.search(value) and re.search(r"\bprice|cost|fee|rate\b", text, re.I) else "preference" if re.search(r"\b(?:prefer|for|always|never|like|want)\b", text, re.I) else "fact" if subject else "note"); p = context.project() if about == "price" else None
    m, was = save(ctx, text, about, subject, value, p["id"] if p else "", end, p["client"] if p else ""); store.link(m["id"], src["id"], "from") if src else None
    return {"say": "I will remember that" + (f" until {plain(end)} ({context.zone()[0] or time.strftime('%Z')})" if end else "") + "." + (f" It replaces: \"{was[0]['text']}\" from {_d(was[0]['made'])}, which I keep as old." if was else ""), "memory": m, "replaced": [o["id"] for o in was]}


@tool("project_rule", "Use something for this project only", G, "write", {"what": T, "project": T}, need=["what"], hear=[r"^use (?P<what>.+?) (?:for|in|on) (?P<project>this project|this one|.+? project)(?: only)?[.!]?$", r"^only (?:for|in) (?P<project>this project),? use (?P<what>.+?)[.!]?$"])
def project_rule(ctx, what, project="this project"):
    p = one("project", project); kind = "time" if re.search(r"\b(?:morning|afternoon|evening|night|weekend|monday|tuesday|wednesday|thursday|friday)s?\b", what, re.I) else "style" if re.search(r"\b(?:short|long|formal|warm|tone|style)\w*", what, re.I) else what.lower()
    m, was = save(ctx, f"{p['title']}: use {what}", "preference", f"{kind} to use", what, p["id"], "", p["client"]); usual = next((x for x in know("preference", None, None) if kind == "time" and re.search(r"morning|afternoon|evening", x["text"], re.I)), None)
    return {"say": f"In {p['title']} I use {what}, only there." + (f" Everywhere else it stays: {usual['text']}." if usual else ""), "memory": m, "project": p["id"]}


@tool("fact_moved", "Correct a date or a fact: it moved, it changed", G, "write", {"what": T, "to": T}, need=["what", "to"], hear=[r"^(?:we|i|they)(?: have|'ve)? moved (?:the |our |my )?(?P<what>.+?) to (?P<to>.+?)[.!]?$", r"^(?:the |our |my )?(?P<what>[\w ]+?) (?:has |was |is )?(?:now )?(?:moved|changed) to (?P<to>.+?)[.!]?$"])
def fact_moved(ctx, what, to):
    p = context.project(); pid = p["id"] if p else ""; old = next((m for m in store.find("memory", limit=5000) if same(m.get("subject"), what) and m.get("state", "now") == "now" and (m.get("project") or "") in (pid, "")), None); was = (old or {}).get("value", ""); text = f"The {what} is in {to}" if re.match(r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", to, re.I) else f"The {what} is {to}"
    if old: m = store.put("memory", {"text": text, "value": to, "about": "fact", "confirmed": time.time(), "said": context.talk().get("words")}, id=old["id"], by="owner")
    else: m, _ = save(ctx, text, "fact", what.lower(), to, pid, "", p["client"] if p else "")
    stale = []
    if was:                                                            # what still tells the old date is marked, not rewritten behind his back
        for k in ("brief", "draft", "decision", "task", "event"):
            for r in store.find(k, limit=400):
                t = f"{missions.name(r)} {S.body(r)}"
                if any(S.stem(w) in t.lower() for w in context.words(what)) and re.search(rf"\b{re.escape(was)}\b", t, re.I) and not r.get("stale"): stale.append(store.put(k, {"stale": f"It still says {was}: the {what} moved to {to}."}, id=r["id"], by=ctx["agent"]))
    return {"say": f"Noted: the {what} is {to} now" + (f", it was {was}. The old one stays in its history" if was else "") + "." + (f" {len(stale)} older text{'s' * (len(stale) != 1)} still say{'s' * (len(stale) == 1)} {was}, marked as out of date: {', '.join(missions.name(r) for r in stale[:3])}." if stale else ""), "memory": m, "stale": [r["id"] for r in stale]}


@tool("forget", "Forget something he told you (undo stays possible for a day)", G, "write", {"id": T}, need=["id"], hear=[r"^(?:please )?forget (?:that |about )?(?P<id>(?!it\b|that\b).+?)[.!]?$"])
def forget(ctx, id):
    r = store.get(id)
    if not r or r["kind"] != "memory":
        W = context.words(id); L = [m for m in store.find("memory", limit=5000) if not m.get("card") and W and all(any(x.startswith(w[:6]) for x in context.words(m["text"])) for w in W)]
        if not L and (k := next((x for x in store.find("rule", scope="real", on=True, limit=500) if any(w[:6] == str(x.get("part") or "").lower()[:6] for w in W)), None)): store.put("rule", {"on": False}, id=k["id"], by="owner"); return {"say": f"Forgotten: {k['title']}. That time is open again.", "rule": k["id"]}
        if not L: raise Refused(f"I have nothing saved about {id}.", "bad_input")
        if len({m["text"] for m in L}) > 1: context.which("one should I forget", L, "id")
        r = L[0]
    tight = lambda t: len(str(r["value"])) > 3 and str(r["value"]).lower() in t.lower() if r.get("value") else r["text"].lower() in t.lower(); store.drop(r["id"]); hit = []
    store.unlist(r["id"])
    for x in store.find("chat", limit=3000):                          # his sentence, and every answer that repeated it
        if tight(x["text"] + " " + x["say"]): store.purge(x["id"])
    for m in store.find("mission", limit=300):                        # a plan that was going to use it stops and says so
        if m["status"] in missions.OPEN + ("paused", "preview") and any(s["status"] in ("todo", "waiting") and tight(str(s["args"])) for s in m["steps"]):
            for s in m["steps"]:
                if s["status"] in ("todo", "waiting") and tight(str(s["args"])): s.update(status="waiting", yours=True, why="This step was going to use something you asked me to forget. Say what to use instead.", args={k: v for k, v in s["args"].items() if not tight(str(v))})
            store.put("mission", {"steps": m["steps"], "was": []}, id=m["id"], keep=False); hit.append(m)
    t = context.talk(); context.keep(things=[x for x in t["things"] if x.get("id") != r["id"]], did=[d for d in t["did"] if not tight(str(d["args"]))]); return {"say": "Forgotten, also in the search and in our old talks. Say undo to bring it back." + (f" {hit[0]['title']} was going to use it, so that step waits for you." if hit else ""), "id": r["id"], "plans": [m["id"] for m in hit]}


# ------------------------------------------------------------------ decisions
@tool("approve_as", "Keep a version as the approved one: scope, price, text", G, "write", {"as_": T, "what": T}, need=["as_"], hear=[r"^(?:keep|use|take|mark) (?P<what>this|that|it|the .+?|this .+?) as the approved (?P<as_>.+?)[.!]?$"])
def approve_as(ctx, as_, what="this"):
    r = one(None, what, "what"); p = context.project() or store.get(r.get("project") or "") or next((x for x in store.find("project", limit=100) if r["client"] and x["client"] == r["client"]), None)
    if not p: raise Refused("For which project? Open the project first.", "bad_input")
    a = {**(p.get("approved") or {}), as_.lower(): {"id": r["id"], "rev": r["rev"], "same": r.get("same") or "", "title": missions.name(r), "text": S.body(r)[:20000], "at": time.time()}}; p = store.put("project", {"approved": a}, id=p["id"], by="owner"); store.link(r["id"], p["id"], "approved")
    return {"say": f"{missions.name(r)} is the approved {as_} of {p['title']} now. A newer draft does not change that until you say so.", "record": r, "project": p}


@tool("approved_show", "What is approved in this project", G, "read", {"as_": T}, need=["as_"], hear=[r"^(?:what is|what's|show(?: me)?|open) the approved (?P<as_>.+?)[.?]?$"])
def approved_show(ctx, as_):
    p = context.project() or next((x for x in store.find("project", limit=100) if as_.lower() in (x.get("approved") or {})), None); a = ((p or {}).get("approved") or {}).get(as_.lower())
    if not a: raise Refused(f"No {as_} is approved" + (f" in {p['title']}" if p else "") + " yet.", "bad_input")
    S.index(); r = store.get(a["id"]); moved = r and (a["same"] and r.get("same") != a["same"] or not a["same"] and r["rev"] != a["rev"]); new = [d for k in ("draft", "file") for d in store.find(k, limit=300) if d["id"] != a["id"] and d["client"] == p["client"] and max(d.get("changed") or 0, d["made"]) > a["at"] and as_.lower() in f"{missions.name(d)} {S.body(d)}".lower()]
    return {"say": f"Approved on {_d(a['at'])}: {a['title']}." + (" The file changed after that; I keep the approved text." if moved else "") + (f" A newer draft exists ({missions.name(new[0])}), not approved." if new else ""), "record": r, "text": a["text"], "newer": [d["id"] for d in new], "changed": bool(moved)}


@tool("decision_why", "Why something was decided, with its source", G, "read", {"what": T}, need=["what"], hear=[r"^why did (?:we|i|you) (?:choose|pick|decide(?: on)?|go with|take|use|agree (?:to|on)) (?P<what>.+?)[.?]?$"])
def decision_why(ctx, what):
    S.index(); p = context.project(); L = [d for d in store.find("decision", limit=2000) if not d.get("guess")]; W = [w for w in context.words(what) if w not in ("vendor", "supplier", "one", "tool")]; hit = [d for d in L if W and any(S.stem(w) in f"{missions.name(d)} {S.body(d)} {d['client']}".lower() for w in W)] if W else [d for d in L if any(w in f"{missions.name(d)} {S.body(d)} {d.get('type', '')}".lower() for w in context.words(what))] or [d for d in L if p and d["client"] == p["client"]]
    if not hit: raise Refused(f"No decision about {what} is written down here, so I will not guess the reason.", "bad_input")
    d = hit[0]; src = store.get(d["source"]) or next((c for k in ("call", "thread", "event") for c in store.find(k, limit=500) if c["source"] == d["source"] and d["source"]), None); E = [x for x in store.linked(d["id"]) if x["kind"] not in ("mission", "project")] + ([src] if src else []); note = ""
    if d.get("path") and not pathlib.Path(d["path"]).exists():
        S.index(True); f = next((x for x in store.find("file", limit=20000, indexed=True) if x.get("same") and x["same"] == d.get("same") or x["title"] == pathlib.Path(d["path"]).name), None); note = f" Its file moved: it is now {f['path']}." if f else f" Its file ({pathlib.Path(d['path']).name}) is no longer in your folders."
        if f: store.put("decision", {"path": f["path"]}, id=d["id"], by=ctx["agent"]); E.append(f)
    elif d.get("path"): E += [x for x in store.find("file", limit=20000, path=d["path"])]
    say = f"{missions.name(d)}, decided {_d(dt.datetime.fromisoformat(str(d['at_time'])).timestamp() if d.get('at_time') else d['made'])}. " + (f"Reason: {str(d['why']).rstrip('.')}." if d.get("why") else "No reason was written down."); return {"say": say + (f" Source: {', '.join(context.label(e) for e in E[:3])}." if E else " There is no source with it.") + note, "items": [d, *E], "record": d}


@tool("fact_dates", "Keep an old and a new price side by side, each with its dates", G, "write", {"what": T}, need=["what"], hear=[r"^keep both (?:the )?(?:old and new|new and old)? ?(?P<what>.+?)(?: records?)?[.!]?$"])
def fact_dates(ctx, what):
    k = S.stem(context.words(what)[0]) if context.words(what) else what; k = {"pric": "price"}.get(k, k); L = sorted((m for m in store.find("memory", limit=5000) if m.get("subject") and k in f"{m.get('subject')} {m.get('about')}"), key=lambda m: m.get("from") or iso(dt.datetime.fromtimestamp(m["made"])))
    if len(L) < 2: raise Refused(f"I know only {len(L)} {what} here. Tell me the other one first.", "bad_input")
    fixed = 0
    for a, b in zip(L, L[1:]):
        end = b.get("from") or iso(dt.datetime.fromtimestamp(b["made"])); over = a.get("to") and a["to"] > end; fixed += bool(over)
        if a.get("to") != end or a.get("state") != "old": store.put("memory", {"to": end, "state": "old", "kept": True}, id=a["id"], by=ctx["agent"])
    store.put("memory", {"state": "now", "to": "", "kept": True}, id=L[-1]["id"], by=ctx["agent"]); L = [store.get(m["id"]) for m in L]; say = "; ".join(f"{m.get('value') or m['text']} from {plain(m.get('from') or iso(dt.datetime.fromtimestamp(m['made'])))}" + (f" to {plain(m['to'])}" if m.get("to") else ", the one that counts now") for m in L)
    return {"say": f"Both stay: {say}." + (" Their dates overlapped, so the older one now ends when the newer one starts." if fixed else ""), "items": L, "now": L[-1]["id"], "fixed": fixed}


# ------------------------------------------------------------------ people, names, promises
@tool("contact_fresh", "Is what I know about somebody still right?", G, "read", {"who": T}, hear=[r"^(?:is|are) (?:this|that|the|these|those) (?:contact (?:information|info|details?|data)|(?:phone|e-?mail|number|address))(?: (?:of|for) (?P<who>.+?))? (?:still )?(?:current|right|correct|up to date)[.?]?$"])
def contact_fresh(ctx, who=""):
    c = one("contact", who or "that person", "who"); name = c.get("name", "").lower(); L = [x for x in store.find("contact", limit=5000) if x["id"] == c["id"] or x.get("name", "").lower() == name]; E = {k: {} for k in ("email", "phone")}
    for x in L:
        for k, v in (("email", [x.get("email"), *(x.get("emails") or [])]), ("phone", [x.get("phone"), *(x.get("phones") or [])])):
            for y in filter(None, v): E[k].setdefault(re.sub(r"\D", "", y)[-10:] if k == "phone" else y.lower(), (y, x.get("confirmed") or x["made"], x["source"] or x["by"]))
    last = max([x["last"]["at"] for x in store.find("thread", limit=3000) if set(map(str.lower, x.get("who") or [])) & set(E["email"])] + [x["made"] for x in store.find("call", client=c["client"], limit=50) if name and name in f"{x['title']} {x.get('text', '')}".lower()], default=0); bad = {k: list(v.values()) for k, v in E.items() if len(v) > 1}; ok = max(last, c.get("confirmed") or 0)
    say = f"{c.get('name')}: " + (f"last confirmed {_d(ok)}, by a message or a call." if ok else f"saved {_d(c['made'])} and never confirmed since."); return {"say": say + "".join(f" Two sources disagree on the {k}: " + " or ".join(f"{y} (from {s}, {_d(t)})" for y, t, s in v[:3]) + ". Which one is right?" for k, v in bad.items()), "record": c, "items": L, "conflict": bad, "confirmed": ok or None}


@tool("name_means", "When I say a name, I mean this", G, "write", {"name": T, "what": T}, need=["name", "what"], hear=[r"^(?:when i say|by) (?P<name>.+?),? i mean (?P<what>.+?)[.!]?$", r"^call (?P<what>.+?) (?P<name>[\w-]+) from now on[.!]?$"])
def name_means(ctx, name, what):
    r = one(None, what, "what"); p = context.project(); name = name.strip(" \"'"); m = store.put("memory", {"text": f"\"{name}\" means {missions.name(r)}", "about": "alias", "subject": name.lower(), "value": r["id"], "room": "agency" if ctx["agent"] == "edith" or r["client"] else "trading" if r["kind"] in ("bot", "incident") or ctx["agent"] == "friday" else "", "project": p["id"] if p and r["client"] else "", "state": "now", "from": now().isoformat(timespec="minutes"), "until": "", "said": context.talk().get("words")}, key=f"alias:{name.lower()}:{r['id']}", by="owner")
    other = [c for c in store.find("contact", limit=3000) if c["id"] != r["id"] and name.lower() in (str(c.get("company")).lower(), str(c.get("name")).lower())]; return {"say": f"\"{name}\" means {missions.name(r)} from now on." + (f" {context.label(other[0])} has the same name: in that client's project it stays the client." if other else ""), "memory": m, "record": r}


@tool("introduced", "Who introduced me to somebody", G, "read", {"who": T}, need=["who"], hear=[r"^who (?:introduced me to|did i meet through|connected me (?:to|with)) (?P<who>.+?)[.?]?$", r"^how do i know (?P<who>.+?)[.?]?$"])
def introduced(ctx, who):
    c = one("contact", who, "who"); first = c["name"].split()[0]; N = rf"(?:{re.escape(c['name'])}|{re.escape(first)}\b)"; P = re.compile(rf"(?P<a>[A-Z]\w+(?: [A-Z]\w+)?) (?:introduced|connected|referred) (?:me|us) (?:to|with) {N}|{N},? (?:was )?(?:introduced|referred|recommended) (?:to (?:me|us) )?by (?P<b>[A-Z]\w+(?: [A-Z]\w+)?)|met {N} (?:through|via) (?P<c>[A-Z]\w+(?: [A-Z]\w+)?)"); hit, near = [], []
    for k in ("note", "call", "thread", "memory", "event", "file"):
        for r in store.find(k, first, scope="real", limit=300):
            if S.hidden(r): continue
            t = f"{missions.name(r)}\n{S.body(r)}"
            if m := P.search(t): hit.append((m["a"] or m["b"] or m["c"], m[0], r))
            else: near += [(p_, r) for p_ in r.get("with") or [] if first not in p_]
    if hit: a, s, r = hit[0]; return {"say": f"{a}. It says \"{s}\" in {context.label(r)}, {_d(r['made'])}.", "items": [r, c], "sure": True, "by": a}
    return {"say": f"It is not written down who introduced you to {c['name']}." + (f" {near[0][0]} was in {missions.name(near[0][1])} with {first}, but that is only a guess." if near else ""), "items": [near[0][1]] if near else [], "sure": False}


SAID = re.compile(r"(?:(?<=\s)|^)(?:i(?:'ll| will| have to| promised| agreed| said i(?:'d| would))|we(?:'ll| will| promised| agreed)|(?:i|we) (?:can|am going to) (?:send|deliver|have|get|give))\b[^.!?\n]*", re.I); SOFT = re.compile(r"\b(?:might|may|maybe|perhaps|could|possibly|probably|if you want|would like|thinking about)\b", re.I); OFF = re.compile(r"\b(?:cancel(?:led|ed)?|no longer|don'?t need|not needed|never ?mind|skip|leave out|drop)\b", re.I)
def promises(who=None, since=None, until=None):
    """[{"text", "to", "at", "due", "status": open|done|cancelled, "sure", "source", "id"}]: from calls, his own mails, notes and tasks; a draft or a "maybe" is kept apart (sure = False)"""
    out = []; T_ = store.find("task", limit=5000, scope="real"); mail = {str(e).lower() for e in [(who or {}).get("email"), *((who or {}).get("emails") or [])] if e}; first = (who or {}).get("name", "").split(" ")[0].lower()
    def fits(r): return not who or (r["client"] == who["client"] and bool(who["client"])) or bool(mail & {str(x).lower() for x in r.get("who") or []}) or (not who["client"] or not r["client"]) and first in f"{missions.name(r)} {S.body(r)}".lower()
    L = [(r, S.body(r), dt.datetime.fromisoformat(str(r["at_time"])).timestamp() if r.get("at_time") else r["made"], True) for k in ("call", "note") for r in store.find(k, limit=3000, scope="real") if fits(r)] + [(r, x["text"], x["at"], True) for r in store.find("thread", limit=3000, scope="real") if fits(r) for x in r["msgs"] if x.get("mine")] + [(r, S.body(r), r["made"], False) for r in store.find("draft", limit=1000, scope="real") if fits(r)]
    later = [(t, s) for r, b, t, _ in L for s in re.split(r"(?<=[.!?])\s+|\n", b) if OFF.search(s)] + [(x["at"], x["text"]) for r in store.find("thread", limit=3000, scope="real") if fits(r) for x in r["msgs"] if OFF.search(x["text"])]
    for r, b, t, sure in L:
        for s in re.split(r"(?<=[.!?])\s+|\n", b):
            m = SAID.search(s)
            if not m or OFF.search(s): continue
            text = re.sub(r"^(?:i promised|we promised|i agreed to|we agreed (?:to|on)|i'll|i will|we'll|we will|i have to|we agreed)\s*", "", m[0].strip(), flags=re.I); w = {S.stem(x) for x in context.words(text)} - {"by", "tomorrow", "send", "you", "she", "they"}; x = when(text, dt.datetime.fromtimestamp(t)) if re.search(r"\b(?:tomorrow|today|tonight|by |on |monday|tuesday|wednesday|thursday|friday|next)\b", text, re.I) else None
            task = next((k for k in T_ if fits(k) and len(w & {S.stem(y) for y in context.words(k["title"])}) >= min(2, len(w)) and w), None); gone = next((c for at, c in later if at > t and len(w & {S.stem(y) for y in context.words(c)}) >= min(2, len(w)) and w), None)
            out.append({"id": r["id"], "kind": r["kind"], "title": text[:1].upper() + text[1:], "text": s.strip(), "to": (who or {}).get("name") or r["client"], "at": t, "due": (task or {}).get("due") or (iso(x) if x else ""), "status": "cancelled" if gone else "done" if task and task["status"] == "done" else "open", "sure": sure and not SOFT.search(s), "source": context.label(r), "task": task and task["id"], "why": gone or ""})
    for k in T_:                                                       # a task that says it was promised, and no sentence for it was found
        if fits(k) and re.search(r"\bpromis|\bagreed\b", str(k.get("why")), re.I) and not any(p["task"] == k["id"] for p in out): out.append({"id": k["id"], "kind": "task", "title": k["title"], "text": k["why"], "to": (who or {}).get("name") or k["client"], "at": k["made"], "due": k.get("due") or "", "status": "done" if k["status"] == "done" else "open", "sure": True, "source": k["source"], "task": k["id"], "why": ""})
    seen, L = set(), []
    for p in sorted(out, key=lambda p: (not p["sure"], -p["at"])):
        key = p["task"] or " ".join(sorted(context.words(p["title"])))
        if key not in seen and (since is None or p["at"] >= since) and (until is None or p["at"] < until): seen.add(key); L.append(p)
    return L


_WHEN = "last week|this week|this month|last month|yesterday|today"
@tool("promised", "What I promised, to whom, and what became of it", G, "read", {"who": T, "time": T}, hear=[rf"^what (?:did|have) i promised? (?:to )?(?P<who>.+?)(?: (?P<time>{_WHEN}))?[.?]?$", rf"^what (?:did|have) (?:i|we) (?:agreed? (?:to|on)|commit(?:ted)? to|promised?)(?: (?:with|to) (?P<who>.+?))?(?: (?P<time>{_WHEN}))?[.?]?$", r"^(?:show |list )?my promises(?: to (?P<who>.+?))?[.?]?$"])
def promised(ctx, who="", time=""):
    if re.fullmatch(_WHEN, who, re.I): who, time = "", who
    c = one("contact", who, "who") if who and who.lower() not in ("anyone", "anybody", "people", "everyone") else None; w = S.window(time.lower()) if time else None; L = promises(c, *(w or (None, None))); sure = [p for p in L if p["sure"]]; soft = [p for p in L if not p["sure"]]; to = f" {c['name']}" if c else ""
    line = lambda p: p["title"].rstrip(".") + (f", due {plain(p['due'])}" if p["due"] and p["status"] == "open" else "") + {"open": "", "done": " (done)", "cancelled": " (cancelled later)"}[p["status"]] + f". Source: {p['source']}"
    return {"say": (f"You promised{to or ' ' + str(len(sure)) + ' thing' + 's' * (len(sure) != 1)}: " + "; ".join(map(line, sure[:5])) + "." if sure else f"I found no promise{' to' + to if to else ''}{' ' + time if time else ''}.") + (f" Not confirmed, only in a draft or a maybe: {'; '.join(p['title'].rstrip('.') for p in soft[:2])}." if soft else ""), "items": sure, "maybe": soft}


# ------------------------------------------------------------------ style, everything about a project, export
@tool("style_set", "Keep how he likes an answer or a text", G, "write", {"style": T, "for_": T}, need=["style"], hear=[r"^i (?:prefer|like|want) (?:the |a )?(?P<style>shorter|short|brief|longer|more detailed|detailed|formal|warmer|friendlier|simpler|plainer) (?:style|version|one|answers?|texts?|drafts?|reports?)(?: (?:for|in) (?P<for_>.+?))?[.!]?$"])
def style_set(ctx, style, for_=""):
    last = next((r for x in context.talk()["things"] if (r := context.record(x))), None); kind = for_ or {"draft": "drafts", "brief": "reports", "file": "documents"}.get((last or {}).get("kind"), "answers"); m, was = save(ctx, f"{kind}: {style}", "style", f"style of {kind}", style.lower()); return {"say": f"From now on {kind} are {style}, unless you ask for something else.", "memory": m, "for": kind}
def style(kind="answers", asked=""):
    """how long and in which manner; what he asks for in the sentence itself wins"""
    if re.search(r"\b(?:long|detailed|in detail|full|technical|complete|thorough|deep)\b", asked, re.I): return ""
    return next((m["value"] for m in know("style") if same(m["subject"], f"style of {kind}")), "")


@tool("project_all", "Everything known about a project, by source, checked and unchecked apart", G, "read", {"project": T}, hear=[r"^(?:show|tell|list)(?: me)? everything (?:you know |we have |we know )?(?:about|on) (?P<project>(?:this|the|my) (?:.+? )?project|this)[.?]?$"])
def project_all(ctx, project=""):
    p = one("project", project or "this project"); S.index(); near = {r["id"]: r for r in [*store.linked(p["id"]), *(store.find(None, client=p["client"], limit=2000) if p["client"] else []), *store.find("memory", limit=3000, project=p["id"])] if r["kind"] not in ("chat", "approval", "mission", "talk")}; out = [r for r in near.values() if (not r["client"] or r["client"] == p["client"]) and not S.hidden(r) and r["id"] != p["id"]]; apart = len(near) - len(out) - (p["id"] in near)
    def sure(r): return "draft" if r["kind"] == "draft" else "checked" if r["kind"] in ("call", "thread", "event", "file", "decision", "contact") or r.get("said") or missions.ID.fullmatch(r["source"] or "") or r["source"].startswith("call:") else "not checked"
    g = {}; [g.setdefault({"call": "From calls", "thread": "From mail", "file": "From files", "event": "From the calendar", "memory": "What you told me", "decision": "Decisions"}.get(r["kind"], "Written here"), []).append({"id": r["id"], "kind": r["kind"], "title": missions.name(r), "state": sure(r), "source": r.get("path") or r["source"] or r["by"], "day": dt.date.fromtimestamp(r["made"]).isoformat()}) for r in sorted(out, key=lambda r: -r["at"])]
    return {"say": f"{p['title']}: {len(out)} things. " + "; ".join(f"{k}: {len(v)}" for k, v in g.items()) + f". {sum(x['state'] == 'checked' for v in g.values() for x in v)} have a source, {sum(x['state'] != 'checked' for v in g.values() for x in v)} are drafts or unchecked." + (f" {apart} of another client or a closed place left out." if apart else ""), "groups": g, "items": out[:40], "project": p, "left_out": apart}


@tool("project_export", "Save everything about a project as one readable file", G, "write", {"project": T}, hear=[r"^export (?:my |the |this )?(?P<project>.*?) ?project(?:'s)? (?:knowledge|memory|notes|facts)[.!]?$"])
def project_export(ctx, project=""):
    r = project_all(ctx, project or "this project"); p = r["project"]; no = []; L = [f"# {p['title']}: what is known", f"Saved {_d(time.time())}. Client: {p['client'] or 'none'}. Next step: {p.get('next') or 'not set'}.", ""]
    for k, v in r["groups"].items():
        L += [f"## {k}"]
        for x in v:
            q = store.get(x["id"])
            if q.get("cloud") or q.get("unread") or q.get("image") or q.get("scanned"): no.append((x["title"], "only in the cloud" if q.get("cloud") else "a picture, no words in it" if q.get("image") else "it could not be read")); continue
            L += [f"### {x['title']}", f"- {x['state']}, {x['day']}, source: {x['source']}", *([S.body(q)[:1500]] if S.body(q) else []), ""]
    L += ["## Not in this file", *[f"- {a}: {b}" for a, b in no], *([f"- {r['left_out']} things of another client or a closed place"] if r["left_out"] else [])] if no or r["left_out"] else []; f = store.home() / "exports"; f.mkdir(exist_ok=True); q = f / f"{re.sub(r'[^a-z0-9]+', '-', p['title'].lower()).strip('-')} {now():%Y-%m-%d %H%M}.md"; q.write_text("\n".join(L), encoding="utf-8")
    d = store.put("file", {"title": q.name, "path": str(q), "made_here": True}, key=str(q), client=p["client"], by=ctx["agent"], source="export"); return {"say": f"Saved: {q.name}." + (f" {len(no)} left out: {', '.join(a for a, _ in no[:3])} ({no[0][1]})." if no else ""), "path": str(q), "record": d, "text": "\n".join(L), "left_out": no}


# ------------------------------------------------------------------ private talk, how long things stay, links, what an answer stood on
@tool("private_talk", "Keep this conversation temporary: nothing of it is saved", G, "read", {"on": {"type": "boolean"}}, hear=[r"^(?:keep|make) (?:this|our) (?:conversation|chat|talk) (?:temporary|private|off the record)[.!]?$", r"^off the record[.!]?$"])
def private_talk(ctx, on=True): context.temporary(on); return {"say": "This conversation is temporary now. I save nothing of it, and it is gone when you say end the private talk, or when the computer stops. What you ask me to do is still really done." if on else "The private talk is over and forgotten."}
@tool("private_end", "End the temporary conversation and forget it", G, "read", {}, hear=[r"^(?:end|stop|leave|finish) (?:the |this )?(?:private|temporary) (?:talk|conversation|chat|session)[.!]?$"])
def private_end(ctx):
    from . import brain; brain.PAST.clear(); return private_talk(ctx, False)


@tool("keep_for", "How long finished missions stay", G, "write", {"days": {"type": "integer", "minimum": 1, "maximum": 3650}, "what": T}, need=["days"], hear=[r"^keep (?:the |my )?(?P<what>(?:completed|finished|done|old) .+?) for (?P<days>\d+) days[.!]?$"])
def keep_for(ctx, days, what="missions"):
    store.meta("keep", {"missions": days}); L = [m for m in store.find("mission", limit=3000) if m["status"] in ("done", "partly", "failed", "cancelled")]; pin = [m for m in L if pinned(m)]; first = min((m.get("ended") or m["at"] for m in L if m not in pin), default=None)
    return {"say": f"Finished missions stay {days} days, then they go; what they made always stays." + (f" The first one goes on {_d(first + days * 86400)}." if first else "") + (f" {len(pin)} pinned stay until you unpin them." if pin else ""), "due": [{"id": m["id"], "title": m["title"], "goes": None if m in pin else (m.get("ended") or m["at"]) + days * 86400} for m in L[:50]], "days": days}
def pinned(m): return bool(m.get("pinned") or m.get("keep_until", 0) > time.time() or any(m["id"] in (p.get("pins") or []) for p in store.find("project", limit=500)))
def tidy(t=None):
    """once an hour: finished missions past their time go"""
    t = t or time.time(); k = store.meta("keep") or {}
    if t - (store.meta("tidied") or 0) < 3600: return 0
    store.meta("tidied", t); L = [m for m in store.find("mission", limit=5000) if m["status"] in ("done", "partly", "failed", "cancelled") and (m.get("ended") or m["at"]) + k["missions"] * 86400 < t and not pinned(m)] if k.get("missions") else []; [store.purge(m["id"]) for m in L]; return len(L)
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ != "tidy"] + [tidy]


@tool("connect", "Tie two things together: a decision to a task, a file to a project", G, "write", {"a": T, "b": T}, need=["a", "b"], hear=[r"^(?:connect|link|tie) (?P<a>.+?) (?:to|with) (?P<b>.+?)[.!]?$"])
def connect(ctx, a, b):
    def get(w, slot):
        k = next((k for n, k in context.KIND.items() if re.search(rf"\b{n}s?\b", w, re.I)), None); k = k if isinstance(k, str) else None
        try: return one(k, re.sub(r"\b(?:the|my|this|that)\b ", "", w) if not context.THAT.match(w.lower()) else w, slot)
        except Refused as e:
            W = context.words(w); old = next((r for r in store.find(k, limit=3000, gone=True) if r["gone"] and W and all(x in context.words(missions.name(r)) for x in W)), None)
            if old: raise Refused(f"The {old['kind']} \"{missions.name(old)}\" was deleted, so I linked nothing. Say undo if you want it back.", "bad_input") from e
            raise
    x, y = get(a, "a"), get(b, "b"); store.link(x["id"], y["id"], "about"); return {"say": f"Linked: {missions.name(x)} and {missions.name(y)}. Each shows the other now.", "items": [x, y]}


@tool("answer_why", "What the last answer stood on", G, "read", {}, hear=[r"^what (?:information|facts?|records?|sources?|data) (?:influenced|is behind|was behind|did you use (?:for|in)|went into) (?:that|this|the last|your last)(?: answer)?[.?]?$", r"^(?:how|where) do you know that(?: from)?[.?]?$", r"^why do you (?:say|think) (?:that|so)[.?]?$", r"^where (?:does|did|do) (?:that|this|it|these|those) come from[.?]?$", r"^what (?:is|was) (?:that|this|the last answer) based on[.?]?$"])
def answer_why(ctx):
    c = next(iter(store.find("chat", limit=1)), None)
    if not c: raise Refused("There is no answer yet.", "bad_input")
    L = []
    for x in [*(c.get("used") or []), *(c.get("things") or [])]:
        r = store.get(x.get("id") or "") or next(iter(store.find("file", limit=1, path=x.get("path"))), None) if isinstance(x, dict) else store.get(x)
        if not r or any(y["id"] == r["id"] for y in L): continue
        old = "has expired since" if r["kind"] == "memory" and not alive(r) else "was deleted since" if r["gone"] else "changed since" if r["at"] > c["made"] + 1 else ""; q = store.get(r.get("project") or ""); L.append({"id": r["id"], "kind": r["kind"], "title": missions.name(r), "scope": q["title"] if q else r["client"] or "general", "day": dt.date.fromtimestamp(r["made"]).isoformat(), "source": r.get("path") or r["source"] or r["by"], "read": max((x.get("read") or 0 for x in (r.get("seen") or {}).values()), default=0) or min(r["at"], c["made"]), "old": old})
    bad = [x for x in L if x["old"]]; return {"say": f"That answer stood on {len(L)} thing{'s' * (len(L) != 1)}: " + "; ".join(f"{x['title']} ({x['scope']}, {x['day']}, {'not there any more' if 'deleted' in x['old'] else 'read ' + store.nice(dt.datetime.fromtimestamp(x['read']), '%b %d %I:%M %p')})" for x in L[:5]) + "." + (f" Careful: {bad[0]['title']} {bad[0]['old']}, so ask again." if bad else "") if L else "Only on your question" + (f"; the words came from {c['did']}" if c.get("did") else "") + ". No saved record was used.", "items": L, "about": c["text"]}
