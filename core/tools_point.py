"""Point at something and say what you want: marked words, a part of a picture, a file, the window in front or the record on the screen (X01). Pins: what he showed JARVIS, with its project and day,
found again by how it looked, what it meant and when (X05). A light round the control JARVIS talks about (X06). Only what he pointed at is read, and the answer says exactly what that was."""
import datetime as dt, pathlib, re, threading, time
from . import context as X, missions, search as S, store, tools_desk as D, tools_mac, when as clock
from .mac import hands
from .tools import Refused, tool

ME, M, T = "Missions and memory", "Mac and Olympus", {"type": "string", "maxLength": 500}
n_, names, name = D.n_, D.names, missions.name
def cut(t, n=160): t = " ".join(str(t).split()); return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " ..."
def looks(r): return f" ({', '.join(r['look'])})" if r.get("look") else ""
flat = lambda t: f" {' '.join(re.findall(r'[a-z0-9&]+', str(t).lower()))} "
PHONE, MAIL = re.compile(r"(?<![\w-])(?:\+?1[ .-]?)?(?:\(?\d{3}\)?[ .-]?)?\d{3}[ .-]\d{4}(?!\d)"), re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


# ------------------------------------------------------------------ what he points at
def pointed(window="", allow="", args=None):
    """what he points at, exactly: {"sort": words | part | files | window | record, "say": what I got, ...}"""
    g = X.given()
    if window:
        if hands.H.on is not True: raise Refused("I see windows only on your Mac, not here. Mark the words on this page, or open the record.", "not_ready")
        W = [w for w in D.shown() if not w["min"] and not D.OWN.search(w["title"])]
        if not W: raise Refused("No other window is open.", "bad_input")
        w = next((w for w in W if w["front"]), W[0]); D.may(w["app"], f"look at the window of {w['app']}? Only its name and the file in it.", allow, args); p = re.sub(r"^file://", "", w["doc"] or "")
        return {"sort": "window", "say": f"the window {D.call_it(w)} in {w['app']}" + (f", with the file {pathlib.PurePath(p).name}" if p else ""), "text": D.call_it(w), "path": p, "window": {k: w[k] for k in ("app", "title")}}
    if r := g.get("region"): f = file_of(r["file"]); L = r["look"] or look(f, r["box"]); return {"sort": "part", "say": f"the part you marked in {f['title']} ({', '.join(L) or 'no colour I can read'})", "file": f, "box": r["box"], "look": L}
    s = g.get("selection") or {}; t, w = s.get("text", "").strip(), s.get("app") or "this page"
    if not t and hands.H.on is True and not g.get("files") and (hands.H.marked().get("text") or "").strip(): t, w = D.marks(allow, args)
    if not t and (g.get("paste") or {}).get("text", "").strip(): t, w = g["paste"]["text"].strip(), "what you pasted"
    if t: return {"sort": "words", "say": f"\"{cut(t)}\", {n_(len(t), 'letter')} from {w}", "text": t, "where": w}
    if g.get("files"): F = [file_of(f) for f in g["files"][:10]]; return {"sort": "files", "say": n_(len(F), "file") + ": " + names([f["title"] for f in F[:4]]), "files": F}
    r = next((r for x in X.talk()["things"] if (r := X.record(x)) and r["kind"] != "chat"), None) or X.project()
    return r and {"sort": "record", "say": X.label(r), "record": r}
def file_of(f):
    r = store.get(f) if missions.ID.fullmatch(f) else None; p = tools_mac.inside((r or {}).get("path") or f)
    if not p.exists(): raise Refused(f"{p.name} is not there any more.", "bad_input")
    return r or X.record({"title": p.name, "path": str(p)})
def look(f, box):
    p = pathlib.Path(f.get("path") or ""); return S.look(p.read_bytes(), box) if p.is_file() and p.stat().st_size < 3_000_000 else []


def matches(text):
    """records behind words: a number, an address, a name -> [(what, value, [records])]. Two people with one number stay two"""
    out, seen, low = [], set(), flat(text); C_ = [c for c in store.find("contact", scope="real", limit=20000) if not S.hidden(c)]; ten = lambda p: re.sub(r"\D", "", str(p or ""))[-10:]
    for rx, what, fits in ((PHONE, "number", lambda c, v: ten(c.get("phone")) == ten(v)), (MAIL, "address", lambda c, v: v.lower() in (str(c.get("email")).lower(), *map(str.lower, c.get("emails") or [])))):
        for v in dict.fromkeys(m[0].strip() for m in rx.finditer(text)): L = [c for c in C_ if fits(c, v)]; out.append((what, v, L)); seen |= {c["id"] for c in L}
    for r in [*C_, *store.find("project", scope="real", limit=2000)]:
        if r["id"] not in seen and not S.hidden(r) and any(len(w) > 3 and flat(w) in low for w in (r.get("name"), r.get("title"), r.get("company")) if w): out.append(("name", r.get("name") or r["title"], [r])); seen.add(r["id"])
    return out


DO = {"contact": ["open the call history", "prepare a follow-up"], "project": ["open the project"], "words": ["explain what I marked", "pin this"], "part": ["pin this part"], "files": ["what can you do with these files", "pin this"], "window": [], "record": ["pin this"]}
@tool("point_look", "Say exactly what he points at (marked words, a part of a picture, a file, a window, a record), what it belongs to and what can be done with it", ME, "read", {"window": T, "who": T, "allow": T}, hear=[
    r"^what (?:did i (?:mark|select|highlight|point at|give you)|did you (?:get|receive)|am i pointing at|is (?:this|that)(?: here)?)$", r"^(?:look at|use|take|look up|check) (?:this|that|what i (?:marked|selected|highlighted|pointed at)|(?:this|that|the) (?:marked |selected |highlighted )?(?:words|text|number|address|name|part))(?: here)?$",
    r"^(?:who(?:'s| is| has)|whose) (?:this|that)(?: phone)?(?: number| address| name)?(?: is (?:this|that))?$", r"^whose (?:phone )?(?:number|address) is (?:this|that)$", r"^what (?:can|could) (?:you|i|we) do (?:with|about) (?:this|that|it|what i (?:marked|selected|highlighted))(?: number| name| part| text)?$", r"^(?:look at|use|take) (?:this|the|my) (?P<window>window)(?: in front)?$"])
def point_look(ctx, window="", who="", allow=""):
    p = pointed(window, allow, {"window": window} if window else {})
    if not p: raise Refused("You point at nothing yet. Mark words on the page, draw a box in a picture, or open a record, then ask again.", "bad_input")
    pr = X.project(); L = matches(p["text"]) if p.get("text") else []; R = [p["record"]] if p.get("record") else [p["file"]] if p.get("file") else p.get("files") or []
    if p.get("path"): R = [r for r in [next(iter(store.find("file", path=p["path"], limit=1)), None), next((q for q in store.find("project", scope="real", limit=500) if q.get("folder") and p["path"].startswith(q["folder"] + "/")), None)] if r and not S.hidden(r)]
    two = next(((w, v, c) for w, v, c in L if len(c) > 1), None)
    if two and not who: X.which("one", two[2], "who", f"{len(two[2])} people have the {two[0]} {two[1]}: {' or '.join(X.label(c) for c in two[2][:4])}. Which one?")
    R = [store.get(who)] if who else R + [r for _, _, c in L for r in c]; none = [f"{w} {v}" for w, v, c in L if not c]; k = R[0]["kind"] if R and R[0]["kind"] in DO else p["sort"]
    todo = list(dict.fromkeys([*DO[k], *DO[p["sort"]]]))[:4]; mine = f" It belongs to {names([X.label(r) for r in R[:3]])}." if R and p["sort"] in ("words", "window") else ""
    return {"say": f"I got {p['say']}." + (f" You are in {pr['title']}." if pr and R[:1] != [pr] else "") + mine + (f" I know nobody with the {names(none[:3])}." if none else "") + (f" You can say: {'; '.join(todo)}." if todo else ""), "got": {k: v for k, v in p.items() if k in ("sort", "text", "where", "box", "look", "window", "path")}, "items": R, "try": todo, "project": pr and pr["id"]}


def person(who=""):
    """whom he means: the name, the person of the last answer, or the number he marked"""
    if who and not re.fullmatch(r"(?:them|him|her|this|that|this (?:number|person|client|one))", who.strip(), re.I): return X.one("contact", who, "who")
    c = next((r for x in X.talk()["things"] if (r := X.record(x)) and r["kind"] == "contact"), None); t = (X.given().get("selection") or {}).get("text", "")
    if t and not c:
        L = [r for _, _, Q in matches(t) for r in Q if r["kind"] == "contact"]
        if len(L) > 1: X.which("one", L, "who")
        c = L[0] if L else None
    if not c and (p := X.project()) and p["client"]: L = store.find("contact", scope="real", client=p["client"], limit=5); c = L[0] if len(L) == 1 else None
    if not c: raise Refused("With whom? Say the name, or mark the number first.", "which", slot="who", want="name", choices=[])
    return c
def calls_of(c): return sorted((r for r in store.find("call", scope="real", limit=5000) if r.get("contact") == c["id"] or not r.get("contact") and (c["client"] and r["client"] == c["client"] or flat(c["name"]) in flat(f"{name(r)} {S.body(r)}"))), key=S.day, reverse=True)
@tool("call_history", "Every call with one person, newest first, and what is still open from them", ME, "read", {"who": T}, hear=[r"^(?:open|show|find|get)(?: me)? (?:the |their |matching |our )*(?:call|phone|talk) history(?: (?:with|of|for|from) (?P<who>.+?))?$", r"^(?:open|show)(?: me)? (?:the |their |our |my )?(?:earlier |past |old |last )?calls (?:with|from|of) (?P<who>them|this (?:number|person|client))$"])
def call_history(ctx, who=""):
    c = person(who); L = calls_of(c); O = [t for t in store.find("task", scope="real", limit=5000) if t.get("status") == "open" and (t.get("contact") == c["id"] or c["client"] and t["client"] == c["client"])]
    if not L: return {"say": f"No call with {X.label(c)} is written down here.", "items": [c], "calls": 0}
    return {"say": f"{n_(len(L), 'call')} with {X.label(c)}. The last one, {clock.say(S.day(L[0]), False)}: {cut(S.body(L[0]), 220)}" + (f" Still open: {'; '.join(t['title'] for t in O[:3])}." if O else "") + " Say: prepare a follow-up.", "items": [c, *L[:10], *O[:3]], "calls": len(L)}
@tool("followup_make", "Prepare a follow-up to a person from the last call: what they asked for, what was promised, what is open. A draft; he sends it", "Agency", "write", {"who": T}, hear=[r"^(?:prepare|write|make|draft)(?: me)? (?:a |the |my )?follow[- ]?up(?: (?:mail|message))?(?: (?:for|to|with) (?P<who>.+?))?$"])
def followup_make(ctx, who=""):
    from agency.os import leads; from .tools_next import recap_write
    c = person(who); no = leads.suppressed(c.get("email") or "", "", c.get("phone") or "", c.get("company") or c["name"])
    if no: raise Refused(f"No follow-up: {c['name']} wants no more messages. {no}", "denied")
    if not calls_of(c): raise Refused(f"There is no call with {c['name']} to follow up on. Say: write to {c['name']}, and what it should say.", "bad_input")
    r = recap_write(ctx, c["id"]); return {**r, "say": f"The follow-up to {X.label(c)} is a draft, from your last call. Not sent: you send it.", "items": [r["draft"], c]}


# ------------------------------------------------------------------ pins: what he showed me
SORT = {"words": "quote", "part": "part of a picture", "files": "file", "window": "window", "record": "record"}; WHEN = r"(?:on )?(?P<when>last \w+|yesterday|today|this \w+|(?:mon|tues|wednes|thurs|fri|satur|sun)day)"
def version(p, at):
    """the saved website version that was current at that moment: (site, version row) or (None, None)"""
    from agency.os import studio
    s = next(iter(store.find("site", scope="real", client=p["client"], limit=1)), None) if p and p["client"] else None
    if not s: return None, None
    V = studio.versions(s["id"]); return s, next((v for v in V if v["at"] <= at + 1), V[-1])
@tool("pin_put", "Pin what he points at (a quote, a part of a picture, a file, a record) to a project, with the day and his note", ME, "write", {"project": T, "note": T, "allow": T}, hear=[
    r"^(?:pin|keep) (?:this|that|it)(?: (?:quote|part|region|screenshot|picture|version|file|page|text|sentence|paragraph))?(?: here)?(?: (?:to|for|in|with) (?:the |my )?(?P<project>[^:]+?)(?: project)?)?(?:(?: as |: ?)(?P<note>.+))?$", r"^remember (?:this|that) (?:quote|part|region|screenshot|picture|version|sentence|paragraph)(?: (?:for|in|with) (?:the |my )?(?P<project>[^:]+?)(?: project)?)?(?:(?: as |: ?)(?P<note>.+))?$"])
def pin_put(ctx, project="", note="", allow=""):
    p = pointed("", allow, {"project": project, "note": note}); pr = X.one("project", project, "project") if project else X.project() or p and p.get("file") and store.get(p["file"].get("project") or "")
    if not p: raise Refused("Pin what? Mark words, draw a box in a picture, or open the thing first.", "bad_input")
    if not pr: raise Refused("To which project?", "which", slot="project", want="text", args={"note": note}, choices=[{"id": r["id"], "kind": "project", "title": name(r)} for r in store.find("project", scope="real", limit=5) if r.get("status", "active") == "active"])
    f = p.get("file") or (p.get("files") or [None])[0]; r = p.get("record"); s, v = None, None
    if f and pathlib.Path(f["title"]).suffix.lower() in S.IMAGES: s, v = version(pr, f.get("changed") or pathlib.Path(f["path"]).stat().st_mtime)
    if r and r["kind"] == "site": s, v = version({"client": r["client"]}, time.time())
    title = note or (f"Quote from {p['where']}" if p["sort"] == "words" else f"Part of {f['title']}" if p["sort"] == "part" else name(f or r))
    x = store.put("pin", {"title": title[:140], "note": note, "sort": SORT[p["sort"]], "text": p.get("text", "")[:4000], "where": p.get("where", ""), "file": f and f["id"], "path": (f or {}).get("path", ""), "box": p.get("box"), "look": p.get("look") or [], "of": r and r["id"], "project": pr["id"], "day": f"{dt.date.today()}", "site": s and s["id"], "version": v and v["rev"]}, client=pr["client"], by="owner")
    for y, w in ((pr, "in"), (f, "shows"), (r, "shows"), (s, "shows")):
        if y and y["id"] != x["id"]: store.link(x["id"], y["id"], w)
    if r and r["id"] != pr["id"]: store.put("project", {"pins": [r["id"], *(i for i in pr.get("pins") or [] if i != r["id"])][:20]}, id=pr["id"], by="owner")
    return {"say": f"Pinned to {pr['title']}, {clock.say(time.time(), False)}: {title}{looks(x)}" + (f", next to version {v['rev']} of the website" if v else "") + "." + ("" if note or p["sort"] != "part" else " Say what it is and you find it by those words, for example: name the pin booking button."), "pin": x, "items": [x]}
@tool("pin_name", "Say in his words what a pinned thing is", ME, "write", {"note": T}, need=["note"], hear=[r"^(?:name|call) (?:the|this|that|my) pin (?P<note>.+)$"])
def pin_name(ctx, note):
    r = next((r for x in X.talk()["things"] if (r := X.record(x)) and r["kind"] == "pin"), None) or next(iter(store.find("pin", scope="real", limit=1)), None)
    if not r: raise Refused("Nothing is pinned yet.", "bad_input")
    r = store.put("pin", {"title": note[:140], "note": note}, id=r["id"], by="owner"); return {"say": f"It is {note} now.", "pin": r, "items": [r]}


HUE, SAME_HUE = {n for _, n in S.HUES} | {"black", "white", "grey", "gray", "violet"}, {"violet": "purple", "gray": "grey"}
stems = lambda t: {S.stem(x) for x in re.findall(r"[a-z0-9]+", str(t).lower())}
def pins(q="", when="", project=None):
    """(the pins that fit every word, the nearest that do not). A colour is compared with how the part looks; a word with his note, the quote and what it shows, also by meaning"""
    W = [w for w in S.terms(q) if w not in ("pin", "pinned", "pins", "thing", "version", "screenshot", "picture", "part")]; w = clock.at(when) if when else None; lo, hi = (w.start.timestamp(), (w.end or w.start + dt.timedelta(1)).timestamp()) if w else (0, 9e15); out = []
    for r in store.find("pin", scope="real", limit=5000):
        o = store.get(r.get("file") or r.get("of") or "")
        if project and r["project"] != project["id"] or not lo <= r["made"] < hi or o and S.hidden(o): continue
        own = stems(f"{r['title']} {r['text']} {name(o) if o else ''}"); has = lambda x: SAME_HUE.get(x, x) in r["look"] if x in HUE and r["look"] else any(S.stem(g) in own for g in S.group(x))
        out.append((sum(map(has, W)), r["made"], r))
    out.sort(key=lambda x: (-x[0], -x[1])); return [r for n, _, r in out if n == len(W)], [r for n, _, r in out if 0 < n < len(W)]
@tool("pin_find", "Find what he pinned or showed: by how it looked, what it was about, the project or the day; with the saved version it belongs to", ME, "read", {"q": T, "when": T, "project": T}, hear=[
    r"^which (?:version|screenshot|picture|page)(?: of (?:the |my )?(?P<project>.+?))? (?:had|has|showed|shows|used|with) (?:the |a |an )?(?P<q>.+)$", rf"^(?:show|find|open)(?: me)? (?:the |my |all )?(?:pins?|pinned (?:things?|quotes?|pictures?|parts?)|things i (?:pinned|showed you)) (?:about|with|of|on) (?:the |a )?(?P<q>.+?)(?: (?:from |of )?{WHEN})?$",
    rf"^what did i (?:pin|show you)(?: (?:in|for|on) (?:the |my )?(?P<project>(?!last|this|mon|tue|wed|thu|fri|sat|sun).+?)(?: project)?)?(?: {WHEN})?$"])
def pin_find(ctx, q="", when="", project=""):
    from agency.os import studio
    pr = X.one("project", project, "project") if project else None; L, near = pins(q, when, pr); W = S.terms(q)
    if not L and W:                                                                    # nothing pinned: the notes of the saved versions themselves
        for s in store.find("site", scope="real", limit=200):
            if pr and s["client"] != pr["client"]: continue
            for v in studio.versions(s["id"]):
                if all(any(S.stem(g) in stems(v["note"]) for g in S.group(w)) for w in W): return {"say": f"You pinned nothing like that, but the note of version {v['rev']} of {s['title']} says it: {cut(v['note'])}.", "version": {"site": s["id"], "title": s["title"], **v}, "items": [s], "found": True}
    if not L: return {"say": f"You pinned nothing{f' with {q}' if q else ''}{f' {when}' if when else ''}." + (f" The nearest is {near[0]['title']}{looks(near[0])}, {clock.say(near[0]['made'], False)}." if near else ""), "items": near[:3], "found": False}
    r = L[0]; f = store.get(r["file"]) if r.get("file") else None; s = store.get(r["site"]) if r.get("site") else None; v = next((v for v in studio.versions(s["id"]) if v["rev"] == r["version"]), None) if s and not s["gone"] else None; pj = store.get(r["project"]); there = bool(f and pathlib.Path(f.get("path") or "").is_file())
    return {"say": (f"Version {v['rev']} of {s['title']}, saved {clock.say(v['at'], False)}. " if v else "") + f"{r['title']}{looks(r)}, pinned {clock.say(r['made'], False)} in {name(pj) if pj else 'a project'}." + (f" It says: \"{cut(r['text'], 200)}\"" if r["text"] else "") + ("" if there or not f else f" The picture {f['title']} is not on this computer any more.") + (f" {n_(len(L) - 1, 'other')} fit{'s' * (len(L) == 2)} too." if len(L) > 1 else ""),
        "pin": r, "picture": {"path": f["path"], "title": f["title"], "box": r["box"]} if there else None, "version": v and {"site": s["id"], "title": s["title"], **v}, "items": L[:8], "found": True}
@tool("pin_drop", "Take a pin away: it, its words and its colours are found by no search any more. His own file stays", ME, "write", {"what": T}, hear=[r"^(?:remove|drop|take away|unpin|forget|delete) (?:the |this |that |my )?(?:(?P<what>.+?) )?pin$", r"^unpin (?:the |this |that )?(?P<what>.+?)$", r"^(?:remove|drop|forget) the pin (?:about|of|with|called) (?:the )?(?P<what>.+)$"])
def pin_drop(ctx, what=""):
    r = store.get(what) if missions.ID.fullmatch(what) else next((r for x in X.talk()["things"] if (r := X.record(x)) and r["kind"] == "pin"), None) if not what or re.fullmatch("this|that|it", what) else None
    if not r:
        L = pins(what)[0] if what else store.find("pin", scope="real", limit=6)
        if len(L) > 1: X.which("pin", L, "what")
        r = L[0] if L else None
    if not r or r["kind"] != "pin": raise Refused("There is no such pin.", "bad_input")
    f = next((x for x in store.linked(r["id"]) if x["kind"] == "file"), None); store.drop(r["id"]); rest = lambda L: [t for t in L or [] if t.get("id") != r["id"]]
    for c in store.find("chat", limit=3000):                                             # the talk stays, but what I said about the pin does not lead to it any more
        if len(rest(c.get("things"))) < len(c.get("things") or []): store.put("chat", {"things": rest(c["things"]), "say": "(About a pin that was taken away.)"}, id=c["id"], by="owner", keep=False)
    X.keep(things=rest(X.talk()["things"]), lists=[rest(l) for l in X.talk()["lists"]])
    if any(x["id"] == r["id"] for x in [*store.find("pin", limit=5000), *pins(r["title"])[0]]): raise Refused("The pin is still found, so it is not gone.", "failed")
    return {"say": "The pin is gone, with its words and colours. I looked again: no search finds it." + (f" Your picture {f['title']} stays where it is." if f else "")}


# ------------------------------------------------------------------ a light round the control I talk about
KIND = {"button": "Button", "field": "Text|Combo", "box": "Check|Text|Combo", "checkbox": "Check", "menu": "Menu|PopUp", "link": "Link", "tab": "Tab|Radio", "switch": "Check|Button", "slider": "Slider", "control": ""}
LIT = {}                                                  # the one light that is on: {"app", "title", "part", "box", "until"}
def best(what, kind, P):
    W = set(X.words(what)) or {what.lower()}; score = lambda p: len(W & {*X.words(p["name"]), *X.words(re.sub(r"(?<=[a-z])(?=[A-Z])|[_-]", " ", p["id"]))}) / len(W) + (p["name"].lower().strip(" .…") == what.lower())
    L = sorted((p for p in P if re.search(KIND[kind], p["role"]) and p["w"] > 2 and p["h"] > 2 and score(p) > .49), key=score, reverse=True); return [p for p in L if score(p) == score(L[0])]
def step(now=None):
    """look once more at the lit control -> on | moved | gone. The light goes along with it; it goes out when the control is gone, outside its window, off every display, put down, or 10 seconds are over"""
    if not LIT: return "gone"
    x = hands.H.parts(LIT["app"], LIT["title"], LIT["part"]) if (now or time.time()) < LIT["until"] else None; p = next((p for p in (x or {}).get("parts") or [] if all(p[k] == LIT["part"][k] for k in ("role", "name", "id"))), None); w = x and x["window"]
    ok = p and any(v["app"] == LIT["app"] and v["title"] == LIT["title"] and not v["min"] for v in hands.H.windows()) and w["x"] - 2 <= p["x"] and p["x"] + p["w"] <= w["x"] + w["w"] + 2 and w["y"] - 2 <= p["y"] and p["y"] + p["h"] <= w["y"] + w["h"] + 2 and D.on(p, hands.H.displays())
    if not ok: LIT.clear(); hands.H.light(None); return "gone"
    box = {k: p[k] for k in "xywh"}
    if box == LIT["box"]: return "on"
    LIT["box"] = box; hands.H.light(box); return "moved"
def follow():
    try:
        while LIT: time.sleep(.35); step()
    except Refused: LIT.clear(); hands.H.light(None)
@tool("show_control", "Put a light round a button or field on this page or in an app's window, so he sees which one is meant. Nothing is pressed", M, "read", {"what": T, "kind": {**T, "enum": list(KIND)}, "app": T, "allow": T}, need=["what"], hear=[
    rf"^(?:show me|point (?:me )?(?:at|to)|highlight|light up|where is|where's|find)(?: where)? (?:the |my )?(?P<what>.+?) (?P<kind>{'|'.join(KIND)})(?: is)?(?: (?:in|on) (?:the )?(?:(?:this|my) (?:page|screen|window)|(?P<app>[A-Z][\w .]+?)(?: window)?))?$"])
def show_control(ctx, what, kind="control", app="", allow=""):
    if not app: return {"say": f"The {what} {kind} has the light round it.", "light": {"what": what, "kind": kind}}                                    # the page does it (os/hand.js), and says so when it is not there
    if hands.H.on is not True: raise Refused(f"I can put a light on something in {app} only on your Mac itself.", "not_ready")
    W = [w for w in D.shown() if w["app"].lower() == app.lower() and not w["min"]] or [w for w in D.find(app, D.shown()) if not w["min"]]
    if not W: raise Refused(f"{app} has no open window.", "bad_input")
    w = next((w for w in W if w["front"]), W[0]); D.may(w["app"], f"look at the buttons and fields of {w['app']}? I read their names and places, press nothing, and look only when you ask.", allow, {"what": what, "kind": kind, "app": app}, "apps.parts")
    P = (hands.H.parts(w["app"], w["title"]) or {}).get("parts") or []; L = best(what, kind, P); spot = lambda p: f"{p['name']} ({'left' if p['x'] + p['w'] / 2 < w['x'] + w['w'] / 2 else 'right'}, {'top' if p['y'] < w['y'] + w['h'] / 2 else 'bottom'})"
    if not L: raise Refused(f"I see no {what} {kind} in {D.call_it(w)}. I see: {names([p['name'] for p in P if p['name']][:6]) or 'nothing with a name'}.", "bad_input")
    if len(L) > 1: raise Refused(f"{len(L)} fit in {D.call_it(w)}: {'; '.join(map(spot, L[:4]))}. Say its name more exactly.", "bad_input")
    LIT.clear(); LIT.update(app=w["app"], title=w["title"], part=L[0], box=None, until=time.time() + 10)
    if step() == "gone": raise Refused(f"The {what} {kind} was gone when I looked again, so I light nothing.", "failed")
    if missions.ON.is_set(): threading.Thread(target=follow, daemon=True).start()
    return {"say": f"There: {L[0]['name'] or what}, in {D.call_it(w)}. The light goes along when you move the window, and is gone in ten seconds.", "part": L[0], "window": w["title"]}
