"""The Mac's workspace: apps, windows, displays, what he marked or pasted, a project's workspace put away and brought back, screen sharing, sound, start items, a program that hangs.
All of it goes through core/mac/hands.py. Windows are only moved, put down and brought back: never closed, so nothing unsaved is lost. A layout is a record (kind "layout"), so "put it back" works after a restart."""
import datetime as dt, json, os, pathlib, re, time
from . import brain, context, missions, search as S, store, tools_mac
from .mac import hands
from .tools import Refused, call, tool

M, ME, PROJ, PLAN = "Mac and Olympus", "Missions and memory", "Projects and coding", "Planning"
T, L_ = {"type": "string", "maxLength": 500}, {"type": "array"}
n_ = lambda n, w, p=None: f"{n} {w if n == 1 else p or w + 's'}"
names = lambda L: ", ".join(L[:-1]) + " and " + L[-1] if len(L) > 1 else "".join(L)
OWN, EDITED = re.compile(r"\b(?:olympus|jarvis)\b", re.I), re.compile(r"\s*(?:[-—–]\s*edited|\*)\s*$", re.I)
bare = lambda t: EDITED.sub("", t)
def shown(): return [w for w in hands.H.windows() if (w["title"] or w["doc"]) and not CLOSED.search(w["app"])]
def call_it(w): return bare(w["title"]) or w["app"]


# ------------------------------------------------------------------ apps
ROLES = {"writing": "Pages, Microsoft Word, iA Writer, Ulysses, Scrivener, TextEdit", "browser": "Safari, Google Chrome, Arc, Firefox, Brave Browser", "mail": "Mail, Microsoft Outlook, Spark, Airmail", "music": "Spotify, Music", "calendar": "Calendar, Fantastical, Notion Calendar", "notes": "Notes, Obsidian, Notion, Bear", "code": "Visual Studio Code, Cursor, Xcode, Sublime Text", "spreadsheet": "Numbers, Microsoft Excel", "design": "Figma, Sketch, Affinity Designer 2, Adobe Photoshop 2026", "chat": "Slack, Messages, WhatsApp, Discord", "video call": "zoom.us, FaceTime, Microsoft Teams"}
ROLE = re.compile(r"^(?:the |my )?(?P<r>writing|text|browser|web|mail|email|music|calendar|notes?|code|coding|programming|spreadsheet|design|drawing|chat|messag\w+|video call)(?: app| program| editor)?$", re.I)
SAME = {"text": "writing", "web": "browser", "email": "mail", "note": "notes", "coding": "code", "programming": "code", "drawing": "design"}
def role(app, have):
    """ "my writing app" -> the app he chose for it; the first time there are several he is asked, and it is remembered"""
    m = ROLE.match(app.strip()); r = m and SAME.get(m["r"].lower(), m["r"].lower())
    if not r or app.strip().title() in have: return app, ""
    r = "chat" if r.startswith("messag") else r; mine = (store.meta("apps.mine") or {}).get(r)
    if mine in have: return mine, r
    C = [a for a in ROLES[r].split(", ") if a in have]
    if not C: raise Refused(f"I found no {r} app on this computer.", "bad_input")
    if len(C) == 1: return C[0], r
    raise Refused(f"Which one do you use for {'writing' if r == 'writing' else r}: {', '.join(C[:-1])} or {C[-1]}? I will remember it.", "which", slot="app", choices=[{"id": a, "kind": "app", "title": a} for a in C], args={"role": r})


CLOSED = re.compile(r"ninja ?trader|tradovate|rithmic|metatrader", re.I)          # programs that place orders
def launch(app, r=""):
    """open an app or bring it forward (the tool app_open, core/tools_mac.py)"""
    L = hands.H.apps(); app, m = role(app, L); name = tools_mac.pick(app, L, "app"); r = r or m
    if CLOSED.search(f"{app} {name}"): raise Refused(f"{name} stays closed for me. You open that one yourself.", "denied")
    if r: store.meta("apps.mine", {**(store.meta("apps.mine") or {}), r: name})
    was = any(p["path"].startswith(L[name].rstrip("/") + "/") for p in hands.H.programs()); hands.H.launch(L[name]); return {"say": f"{name} was open already; it is in front." if was else f"Opening {name}.", "app": name, "open": was}


def target(what="", kinds=("file",)):
    """the file he points at: named, just given to the page, or last talked about"""
    if what and not context.THAT.match(what): return context.one("file", what, "what")
    G = context.given().get("files") or []; r = context.record({"id": G[0]}) if G else next((r for x in context.talk()["things"] if (r := context.record(x)) and r["kind"] in kinds), None)
    if not r: raise Refused("Which file? Say its name, or open it first.", "bad_input")
    return r
def living(r):
    """a file's path now; one that was renamed or moved is found again by what is in it"""
    if r.get("path") and pathlib.Path(r["path"]).exists(): return pathlib.Path(r["path"]), ""
    S.index(True); hit = next((x for x in store.find("file", limit=20000, same=r["same"]) if x["id"] != r["id"] and pathlib.Path(x.get("path", "")).exists()), None) if r.get("same") else None
    if not hit: raise Refused(f"{missions.name(r)} is not where it was, and I found no file with the same content in your approved folders.", "failed")
    return pathlib.Path(hit["path"]), f" It has a new name now: {hit['title']}." if hit["title"] != r["title"] else f" It lies in {pathlib.Path(hit['path']).parent.name} now."


@tool("openers", "Which of your apps can open a file", M, "read", {"what": T}, ready=hands.ready, hear=[r"^(?:which|what) (?:apps?|editors?|programs?) (?:can|could|will|do) (?:i )?(?:open|edit|use for|use to open)(?: with)? (?P<what>.+)$"])
def openers(ctx, what=""):
    p, moved = living(target(what)); o = hands.H.openers(str(p)); have = set(hands.H.apps()); stem = lambda x: pathlib.Path(x).stem; A = [stem(x) for x in o["all"] if stem(x) in have]
    if A: return {"say": f"{p.name}: {names(A[:6])}. {stem(o['first'])} opens it when you click it." + moved, "items": A, "first": stem(o["first"]), "path": str(p)}
    with open(p, "rb") as f: b = f.read(4000)
    if b"\0" in b: return {"say": f"{p.name} has no ending and is not plain text, so macOS cannot tell what opens it. I would ask where it came from before opening it.", "items": [], "path": str(p)}
    A = [a for r in ("writing", "code") for a in ROLES[r].split(", ") if a in have and a not in ("Ulysses", "Scrivener")]; return {"say": f"{p.name} has no ending, so macOS does not know its kind. Inside it is plain text: {names(A[:4]) or 'any text editor'} can open it.", "items": A, "path": str(p)}


@tool("sheet_open", "Open the spreadsheet or document that belongs to what you are working on", M, "write", {"kind": T, "what": T}, hear=[r"^open (?:the |my )?(?:relevant|right|linked|matching|attached) (?P<kind>spreadsheet|document|file|picture|pdf|presentation)(?: (?:for|of) (?P<what>.+))?$", r"^open the (?P<kind>spreadsheet)(?: (?:for|of) (?P<what>.+))?$"], ready=hands.ready)
def sheet_open(ctx, kind="file", what=""):
    END = {"spreadsheet": (".numbers", ".xlsx", ".xls", ".csv", ".tsv", ".ods"), "pdf": (".pdf",), "picture": S.IMAGES, "presentation": (".key", ".pptx"), "document": (".pages", ".docx", ".md", ".txt", ".pdf", ".rtf")}.get(kind.lower()); ok = lambda r: r["kind"] == "file" and (not END or pathlib.Path(r.get("path") or r["title"]).suffix.lower() in END)
    about = context.one(("task", "project"), what, "what") if what else next((r for x in context.talk()["things"] if (r := context.record(x)) and r["kind"] in ("task", "project", "event", "mission")), None) or context.project()
    if not about: raise Refused("For what? Open a task or a project first, or say its name.", "bad_input")
    L = [r for r in store.linked(about["id"]) if ok(r)]; p = store.get(about.get("project") or "") if about["kind"] != "project" else about; L = L or [r for r in (store.linked(p["id"]) if p else []) if ok(r)]
    if not L: raise Refused(f"No {kind} is linked to {missions.name(about)}.", "bad_input")
    if len(L) > 1 and about["kind"] == "task": context.which(kind, L[:4], "what")
    r = max(L, key=lambda r: r.get("changed") or r["made"]); f, moved = living(r); hands.H.open(tools_mac.inside(str(f)))
    if moved and (now := next(iter(store.find("file", limit=1, path=str(f))), None)): store.link(now["id"], about["id"], "in"); r = now
    return {"say": f"Opening {f.name}, for {missions.name(about)}." + moved, "record": r, "path": str(f)}


# ------------------------------------------------------------------ windows
def find(words, W):
    """the window a few words mean -> it, with "nth" among those with the same name"""
    w = [x for x in context.words(words) if x not in ("client", "window", "app", "customer")] or context.words(words); score = lambda x: sum(any(k.startswith(q[:6]) for k in context.words(f"{x['title']} {pathlib.PurePath(x['doc']).name}")) * 2 + (q in x["app"].lower()) for q in w); best = max(map(score, W), default=0); L = [x for x in W if score(x) == best] if best else []
    if not L: raise Refused(f"No window like \"{words}\" is open. Open: {names([call_it(x) for x in W][:6]) or 'none'}.", "bad_input")
    if len(L) > 1 and len({x["app"] for x in L}) == 1 and len({x["title"] for x in L}) == len(L): F = [x for x in L if x["front"] and not x["min"]]; L = F[:1] or L
    return L
def nth(x, W): return [y for y in W if (y["app"], y["title"]) == (x["app"], x["title"])].index(x)
def key(x, W): return f"{x['app']}|{x['title']}|{nth(x, W)}"
def one(words, W, slot="what"):
    L = [x for x in W if key(x, W) == words] or find(words, W)
    if len(L) == 1: return L[0]
    lab = lambda x: f"{call_it(x)} in {x['app']}" + (f", from {pathlib.PurePath(x['doc']).parent.name}" if x["doc"] else f", {'put down' if x['min'] else 'on the ' + ('left' if x['x'] < min(y['x'] for y in L if y is not x) + 1 else 'right')}")
    raise Refused(f"Two windows fit: {'; '.join(lab(x) for x in L[:4])}. Which one?", "which", slot=slot, choices=[{"id": key(x, W), "kind": "window", "title": lab(x)} for x in L[:4]])
def at(win, W, /, **more): return {"app": win["app"], "title": win["title"], "nth": nth(win, W), **more}
def fit(x, d, box=None):
    """a window inside a display's free space: its own size when that fits, else smaller"""
    if box: return dict(x=round(d["x"] + d["w"] * box[0]), y=round(d["y"] + d["h"] * box[1]), w=round(d["w"] * box[2]), h=round(d["h"] * box[3]))
    w, h = min(x["w"], d["w"]), min(x["h"], d["h"]); return dict(x=round(d["x"] + (d["w"] - w) / 2), y=round(d["y"] + (d["h"] - h) / 2), w=round(w), h=round(h))
def on(x, D): cx, cy = x["x"] + x["w"] / 2, x["y"] + x["h"] / 2; return next((d for d in D if d["x"] <= cx < d["x"] + d["w"] and d["y"] - 40 <= cy < d["y"] + d["h"] + 40), None)
def keep(title, W, **more): return store.put("layout", {"title": title, "windows": [{k: x[k] for k in ("app", "title", "x", "y", "w", "h", "min", "doc")} | {"title": bare(x["title"])} for x in W], **more}, key=title.lower(), by="owner")
def put(L, W, D):
    """bring windows to where a layout says -> (the ones placed, the ones that are not open)"""
    todo, gone = [], []
    for g in L:
        x = next((x for x in W if x["app"] == g["app"] and bare(x["title"]) == g["title"]), None) or next((x for x in W if x["app"] == g["app"] and g["doc"] and x["doc"] == g["doc"]), None)
        if not x: gone.append(g); continue
        d = on(g, D) or next(d for d in D if d["main"]); box = {k: g[k] for k in "xywh"} if on(g, D) else fit(g, d); todo.append(at(x, W, min=g["min"], **box))                # also one that is put down: it comes up where it was
    R = hands.H.place(todo) if todo else []; return [t for t, r in zip(todo, R) if r], gone + [t for t, r in zip(todo, R) if not r]


@tool("windows_list", "Show the open windows and displays", M, "read", {}, ready=hands.ready, hear=[r"^(?:show|list|what|which)(?: me)?(?: are)? (?:the |my |all )?(?:open )?windows(?: are)?(?: open)?$", r"^(?:show|list|which|what)(?: me)? (?:my |the )?(?:displays?|monitors?|screens)(?: .*)?$"])
def windows_list(ctx): W, D = shown(), hands.H.displays(); return {"say": f"{n_(len(W), 'window')} on {n_(len(D), 'display')}: " + ", ".join(f"{call_it(x)} ({x['app']}{', put down' if x['min'] else ''})" for x in W[:8]) + ".", "windows": W, "displays": D}


@tool("window_front", "Bring a window to the front", M, "write", {"what": T}, ready=hands.ready, need=["what"], hear=[r"^bring (?:up )?(?:the |my )?(?P<what>.+?)(?: window)? (?:forward|to the front|up front|up)$", r"^(?:focus|show|switch to|go to) (?:the |my )?(?P<what>[\w .&'-]+?) window$"])
def window_front(ctx, what):
    W = shown(); x = one(what, W); R = hands.H.place([at(x, W, front=True, **({"min": False} if x["min"] else {}))])
    if not R or not R[0]: raise Refused(f"{call_it(x)} was closed a moment ago.", "failed")
    return {"say": f"{call_it(x)} is in front.", "window": x}


HALVES = {1: [(0, 0, 1, 1)], 2: [(0, 0, .5, 1), (.5, 0, .5, 1)], 3: [(0, 0, .5, 1), (.5, 0, .5, .5), (.5, .5, .5, .5)], 4: [(0, 0, .5, .5), (.5, 0, .5, .5), (0, .5, .5, .5), (.5, .5, .5, .5)]}
@tool("windows_group", "Lay windows side by side and keep that arrangement under a name", M, "write", {"name": T, "windows": L_}, ready=hands.ready, need=["name"], hear=[r"^(?:group|arrange|set up|lay out|tile) (?:these|my|the|all) windows (?:for|as) (?:a |an |my |the )?(?P<name>.+)$"])
def windows_group(ctx, name, windows=None):
    W, D = shown(), hands.H.displays(); old = store.find("layout", limit=1, title=name.strip()); keep("before", W)
    if old and not windows:
        ok, gone = put([{**g, "min": False} for g in old[0]["windows"]], W, D); return {"say": f"{name}: {n_(len(ok), 'window')} where you keep them." + (f" Not open: {names([g['title'] or g['app'] for g in gone])}." if gone else ""), "layout": old[0], "missing": gone}
    L = [one(w, W, "windows") for w in windows] if windows else [x for x in W if not OWN.search(x["title"])]; L.sort(key=lambda x: (x["min"], not x["front"])); L = L[:4]
    if not L: raise Refused("No window is open to arrange.", "bad_input")
    d = on(L[0], D) or D[0]; up = [x for x in L if x["min"]]; R = hands.H.place([at(x, W, min=False, **fit(x, d, b)) for x, b in zip(L, HALVES[len(L)])]); now = [x for x in shown() if any((x["app"], x["title"]) == (y["app"], y["title"]) for y in L)]; r = keep(name.strip(), now, project=(context.project() or {}).get("id"))
    return {"say": f"{names([call_it(x) for x in L])} {'stand' if len(L) > 1 else 'stands'} side by side, kept as {name}." + (f" {names([call_it(x) for x in up])} was put down, so I brought it up." if up else "") + (" Say put my workspace back when you are done.") + ("" if all(R) else " One of them would not move."), "layout": r}


ORD = {"first": 0, "main": 0, "built-in": 0, "laptop": 0, "second": 1, "other": 1, "external": 1, "big": 1, "third": 2, "left": "l", "right": "r"}
def display(word, D):
    """ "second", "left", "Studio" -> the display, or None when it is not connected"""
    w = word.lower().strip(); o = ORD.get(w); L = sorted(D, key=lambda d: (not d["main"], d["x"])); X = sorted(D, key=lambda d: d["x"])
    if o in ("l", "r"): return X[0 if o == "l" else -1] if len(X) > 1 else None
    if o is not None: return L[o] if o < len(L) else None
    return next((d for d in D if w and w in d["name"].lower()), None)
DISP = r"(?:display|monitor|screen)"
@tool("window_display", "Move a window to another display", M, "write", {"what": T, "display": T}, ready=hands.ready, need=["what", "display"], hear=[rf"^(?:move|put|send|show) (?:the |my )?(?P<what>(?!.*\b{DISP}\b.*\b{DISP}$).+?) (?:to|on|onto) (?:the |my )?(?P<display>[\w-]+(?: [\w-]+)?) {DISP}$"])
def window_display(ctx, what, display):
    W, D = shown(), hands.H.displays(); x = one(what, W); d = globals()["display"](display, D)
    if not d: raise Refused(f"No {display} display is connected: I see {names([y['name'] for y in D])}. {call_it(x)} stays where it is.", "not_ready")
    keep("before", W); hands.H.place([at(x, W, min=False, **fit(x, d))]); D2 = hands.H.displays()
    if not any(y["name"] == d["name"] for y in D2): hands.H.place([at(x, W, **fit(x, D2[0]))]); return {"say": f"{d['name']} was unplugged just now, so {call_it(x)} is back on {D2[0]['name']}.", "window": x, "display": D2[0]["name"], "back": True}
    return {"say": f"{call_it(x)} is on {d['name']}.", "window": x, "display": d["name"]}


@tool("windows_arrange", "Put several apps on the displays you choose", M, "write", {"plan": T}, ready=hands.ready, need=["plan"], hear=[rf"^(?:put|place|arrange|move) (?P<plan>.+? on (?:the |my )?[\w -]+? {DISP}(?:,? (?:and |then )?.+? on (?:the |my )?[\w -]+? {DISP})+)$"])
def windows_arrange(ctx, plan):
    W, D = shown(), hands.H.displays(); keep("before", W); main, say, lost, none = next(d for d in D if d["main"]), [], [], []
    for apps, word in re.findall(rf"(.+?) on (?:the |my )?([\w -]+?) {DISP}(?:,? (?:and |then )?|$)", plan, re.I):
        d = display(word, D); L = []
        for a in re.split(r",\s*(?:and )?|\s+and\s+", apps):
            try: L.append(next((x for x in W if x["app"].lower() == a.lower().strip()), None) or one(a, W, "plan"))
            except Refused as e:
                if e.kind == "which": raise
                none.append(a.strip())
        if not d: lost.append(word)
        hands.H.place([at(x, W, min=False, **fit(x, d or main, b)) for x, b in zip(L[:4], HALVES.get(min(4, len(L)), []))]); say += [f"{names([call_it(x) for x in L])} on {(d or main)['name']}"] if L else []
    if not say: raise Refused(f"None of these is open: {names(none)}.", "bad_input")
    return {"say": "; ".join(say) + "." + (f" The {names(lost)} display is not connected, so those went to {main['name']}." if lost else "") + (f" Not open: {names(none)}." if none else ""), "lost": lost, "missing": none}


@tool("windows_back", "Put the windows back as they were", M, "write", {}, ready=hands.ready, hear=[r"^(?:put|bring|set) (?:my |the )?(?:workspace|windows|desktop) back(?: (?:as|how|like|where) (?:it was|they were|before))?$", r"^restore (?:my |the )?(?:windows|desktop|workspace)$"])
def windows_back(ctx):
    r = next(iter(store.find("layout", limit=1, title="before")), None)
    if not r: raise Refused("I have not moved any windows yet, so there is nothing to put back.", "bad_input")
    ok, gone = put(r["windows"], shown(), hands.H.displays()); return {"say": f"{n_(len(ok), 'window')} back in place." + (f" Not open any more, so I left {'it' if len(gone) == 1 else 'them'} closed: {names(sorted({g['app'] for g in gone}))}. Say open and the name if you want {'it' if len(gone) == 1 else 'them'}." if gone else ""), "missing": gone, "layout": r}


# ------------------------------------------------------------------ a project's whole workspace
def place(words):
    """ "agency", "the garden project" -> (name, project or None)"""
    try: p = context.one("project", re.sub(r"\b(?:the|my|project|workspace|session)\b", " ", words).strip(), "to"); return p["title"], p
    except Refused as e:
        if e.kind == "which": raise
        return words.strip().lower(), None
def away(name, p, W):
    """remember a workspace: its windows, its folder, the draft and task he had there"""
    return keep(f"workspace: {name}", [x for x in W if not OWN.search(x["title"])], project=p and p["id"], things=context.talk()["things"][:8], folder=(p or {}).get("folder", ""), saved=time.time())
def bring(name, p, W, D):
    r = next(iter(store.find("layout", limit=1, title=f"workspace: {name}")), None); told, opened = [], []
    if r:
        ok, gone = put(r["windows"], W, D)
        for g in gone:                                                     # its documents are opened again, each once; an app without a document is not started by itself
            f = re.sub(r"^file://", "", g.get("doc") or "")
            try: q = tools_mac.inside(f) if f else None
            except Refused: q = None
            if q and q.exists(): hands.H.open(q); opened.append(q.name)
        told = [f"{n_(len(ok), 'window')} back" if ok else "", f"opened {names(opened)}" if opened else ""]; context.keep(things=[x for x in r.get("things") or [] if context.record(x)])
    f = (p or {}).get("folder") or (r or {}).get("folder")
    if f and pathlib.Path(f).is_dir() and not any(x["app"] == "Finder" and bare(x["title"]) == pathlib.Path(f).name for x in shown()): hands.H.open(tools_mac.inside(f)); told.append(f"folder {pathlib.Path(f).name} open")
    if p: store.meta("project_now", p["id"])
    store.meta("workspace", {"name": name, "project": p and p["id"]}); return r, [t for t in told if t]


@tool("workspace_save", "Remember this workspace: windows, folder and project, under a name", M, "write", {"name": T}, ready=hands.ready, hear=[r"^(?:save|remember|keep) (?:this|my|the) (?:workspace|desktop|window layout|windows|session)(?: as (?:the |my )?(?P<name>.+?)(?: workspace| session)?)?$"])
def workspace_save(ctx, name=""): p = context.project(); name, q = place(name) if name else (p["title"] if p else "my workspace", p); r = away(name, q or p, shown()); return {"say": f"Kept as {name}: {n_(len(r['windows']), 'window')}" + (f" and the project {(q or p)['title']}" if q or p else "") + f". Say open my {name} workspace to get it back.", "layout": r}


@tool("workspace_open", "Bring a saved workspace back: its windows, folder and project", M, "write", {"name": T}, ready=hands.ready, need=["name"], hear=[r"^(?:open|restore|reopen|bring back|load|get back to) (?:the |my )?(?:saved )?(?P<name>.+?) (?:workspace|session|desktop)$"])
def workspace_open(ctx, name):
    title, p = place(name); r, told = bring(title, p, shown(), hands.H.displays())
    if not r and not p: raise Refused(f"I have no workspace called {name}. Saved: {names([x['title'].split(': ', 1)[1] for x in store.find('layout', limit=50) if x['title'].startswith('workspace: ')]) or 'none yet'}.", "bad_input")
    return {"say": f"{title}: " + (", ".join(told) or "everything was open already") + ".", "project": p, "layout": r}


@tool("workspace_switch", "Put this workspace away and bring another one back", M, "write", {"to": T, "was": T}, ready=hands.ready, need=["to"], hear=[r"^switch (?:from (?:the |my )?(?P<was>.+?) )?(?:over )?to (?:the |my )?(?P<to>.+?)(?: (?:workspace|project|desktop))?$"])
def workspace_switch(ctx, to, was=""):
    new, q = place(to); now = store.meta("workspace") or {}; p = context.project(); old, p = place(was) if was else (now.get("name") or (p or {}).get("title") or "my workspace", p); W = shown()
    if old == new: return {"say": f"You are in {new} already."}
    away(old, p, W); open_ = [x for x in W if EDITED.search(x["title"])]; keep_ = {(g["app"], g["title"]) for r in store.find("layout", limit=1, title=f"workspace: {new}") for g in r["windows"]}
    down = [at(x, W, min=True) for x in W if not x["min"] and not OWN.search(x["title"]) and x not in open_ and (x["app"], bare(x["title"])) not in keep_]; hands.H.place(down) if down else None
    if not q: store.meta("project_now", None)
    r, told = bring(new, q, shown(), hands.H.displays())
    return {"say": f"{old} is put away, {new} is here" + (f": {', '.join(told)}" if told else ": it had no windows saved yet") + "." + (f" {names([call_it(x) for x in open_])} {'has' if len(open_) == 1 else 'have'} changes you did not save, so I left {'it' if len(open_) == 1 else 'them'} open in front of you." if open_ else ""), "unsaved": [call_it(x) for x in open_], "project": q, "was": old}


# ------------------------------------------------------------------ what he marked, pasted or dropped in
def marks(allow="", args=None):
    """(the words he marked, where): on this page, else in the app in front, after his yes to that app"""
    g = context.given().get("selection")
    if g and g["text"].strip(): return g["text"], g.get("app") or "the page"
    if hands.H.on is not True: raise Refused("Nothing is marked on this page. Mark the words first, then ask again.", "bad_input")
    x = hands.H.marked()
    if not (x.get("text") or "").strip(): raise Refused(f"Nothing is marked in {x.get('app') or 'the app in front'}. Mark the words first, then ask again.", "bad_input")
    may(x["app"], f"read what you mark in {x['app']}? Only the marked words, only when you ask.", allow, args); return x["text"], x["app"]
def may(app, what, allow="", args=None, key="apps.read"):
    """his yes for one app, asked once"""
    ok = store.meta(key) or []
    if app not in ok and allow != app: raise Refused(f"May I {what}", "which", args=args or {}, yes={"allow": app})
    if app not in ok: store.meta(key, sorted({*ok, app}))
@tool("marked_explain", "Explain the text you marked, and only that", ME, "write", {"ask": T, "allow": T}, hear=[r"^(?P<ask>explain|summari[sz]e|translate|simplify|shorten|rewrite|check|fix) (?:me )?(?:this|the|that|my) (?:highlighted|marked|selected)(?: (?:paragraph|text|part|sentence|passage|words|section|bit))?(?: (?P<allow>zzz))?$", r"^(?:what does (?:this|the) (?:highlighted|marked|selected) .+? mean)$"])
def marked_explain(ctx, ask="explain", allow=""):
    text, src = marks(allow, {"ask": ask})
    a = brain.ask(f"{ask.capitalize()} the marked text in plain words. Use only the text in the data.", ctx["agent"], {"data": text[:20000], "kind": "quick"})
    if a.get("route") in ("none", "kept"): raise Refused(a["say"], "not_ready")
    return {"say": a["say"], "marked": text[:300], "from": src, "sources": a.get("sources") or []}


DOES = re.compile(r"^(?:please |then |also |and )*(?P<v>call|send|write|pay|buy|book|check|fix|make|finish|order|email|mail|ask|review|update|add|remove|prepare|get|print|upload|post|schedule|clean|pick|return|renew|test|publish|design|draft|confirm|cancel|move|plan|create|set|find|follow|reply|invoice|collect|bring|install)\b", re.I)
def todos(text):
    """the things to do in a pasted text: ticked lines are done, headings and chatter are left out"""
    out, done = [], 0
    for l in re.split(r"\n+", text):
        m = re.match(r"^\s*(?:[-*•‣▪o]|\d{1,2}[.)]|\[(?P<x>[ xX✓]?)\]|☐|☑|✅)*\s*(?:\[(?P<y>[ xX✓])\]\s*)?(?P<t>.+?)\s*$", l); mark = bool(re.match(r"^\s*(?:[-*•‣▪]|\d{1,2}[.)]|\[[ xX✓]?\]|☐|☑|✅)", l))
        if not m or not m["t"]: continue
        if (m["x"] or m["y"] or "").strip() or re.match(r"^\s*(?:☑|✅)", l): done += 1; continue
        for s in ([m["t"]] if mark else re.split(r"(?<=[.!?;])\s+", m["t"])):
            s = s.strip(" .;"); s = re.sub(r"^(?:we|you|i) (?:need|have|must|should)(?: to)? ", "", s, flags=re.I)
            if (mark or DOES.match(s)) and len(s) > 3 and not s.endswith(":") and s.lower() not in map(str.lower, out): out.append(s[0].upper() + s[1:200])
    return out[:40], done


@tool("paste_list", "Make a checklist from what you pasted; the pasted text itself is not kept", PLAN, "write", {"add": {"type": "boolean"}, "tasks": L_}, hear=[r"^(?:make|create|build|write)(?: me)? (?:a )?(?:checklist|check list|to-?do list|task list|tasks|list) (?:from|out of|of|with) (?:what i (?:just )?(?:pasted|copied)|(?:the|my) (?:clipboard|paste|pasted text)|this)$", r"^turn (?:what i (?:pasted|copied)|(?:the|my) clipboard) into (?:a )?(?:checklist|tasks?|list|to-?do list)$"])
def paste_list(ctx, add=False, tasks=None):
    if add and tasks: out = [call("task_add", {"title": t}, ctx["agent"], ctx["mission"], ctx["step"]) for t in tasks]; return {"say": f"{n_(sum(o['ok'] for o in out), 'task')} added.", "items": [r for o in out if (r := o.get("task") or o.get("record"))]}
    c = context.given().get("paste") or (hands.H.clipboard() if hands.H.on is True else {})
    if c.get("image"): raise Refused("What you copied is a picture, not text. Save it into an approved folder and say: read this screenshot. I will not guess what stands in it.", "bad_input")
    if not (c.get("text") or "").strip(): raise Refused("Nothing is pasted. Copy the text first, then ask again.", "bad_input")
    L, done = todos(store.clean(c["text"]))
    if not L: return {"say": "I read it and found nothing to do in it.", "tasks": []}
    return {"say": f"{n_(len(L), 'thing')} to do:\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(L, 1)) + (f"\n{done} were ticked off already, so I left them out." if done else "") + "\nShall I add them to your tasks?", "tasks": L, "ask": {"tool": "paste_list", "args": {"tasks": L}, "slot": "add", "yes": {"add": True}, "choices": []}, "yes": {"add": True}}


CAN = [((".md", ".txt", ".docx", ".pages", ".rtf"), "text", ["read it to you", "make a short version", "find what to do in it", "compare it with another version"]), ((".pdf",), "PDF", ["read it and find a page", "take the tasks out", "compare it with another version"]), (S.IMAGES, "picture", ["say what is on it", "read a receipt or chart", "file it with a project", "check it before it goes on a website"]), ((".csv", ".xlsx", ".tsv", ".numbers"), "table", ["check it for gaps and doubles", "add it up and chart it", "compare it with an older one"]), ((".zip",), "ZIP", ["list what is inside, without opening anything"]), ((".mp3", ".m4a", ".wav", ".mp4", ".mov"), "recording", ["write notes from it, with times"]), ((".html", ".css", ".js", ".py"), "code", ["explain it", "list what it needs"])]
@tool("files_can", "What JARVIS can do with the files you point at", M, "read", {"files": L_}, hear=[r"^what (?:can|could) (?:you|i|we) do with (?:these|this|those|the|my) (?:selected |dropped )?(?:files?|documents?|things|folders?|selection)$"])
def files_can(ctx, files=None):
    G = files or context.given().get("files") or [x["id"] for x in context.talk()["things"] if x.get("kind") == "file"]; P = []
    for g in G[:30]:
        r = store.get(g) if missions.ID.fullmatch(str(g)) else None
        try: P.append(tools_mac.inside((r or {}).get("path") or str(g)))
        except Refused: P.append(None)
    if not P: raise Refused("Which files? Drop them on this page, or say their names.", "bad_input")
    out, no = [], P.count(None)
    for p in filter(None, P): k = ("folder", ["show what is in it and how big", "find doubles in it", "sort it by project", "watch it for new files"]) if p.is_dir() else next(((n, a) for e, n, a in CAN if p.suffix.lower() in e), ("other file", ["file it with a project", "say when it changed"])); out.append({"path": str(p), "title": p.name, "kind": k[0], "can": k[1]})
    B = {}; [B.setdefault(x["kind"], []).append(x) for x in out]; return {"say": " ".join(f"{names([x['title'] for x in L][:3])}{f' and {len(L) - 3} more' if len(L) > 3 else ''} ({k}): I can {', '.join(L[0]['can'])}." for k, L in B.items()) + (f" {n_(no, 'one')} {'is' if no == 1 else 'are'} outside your approved folders: approve the folder first." if no else ""), "items": out, "outside": no}


# ------------------------------------------------------------------ what works here
FEATURES = {"windows": ("move and find windows", lambda h: h.windows()), "displays": ("see your displays", lambda h: h.displays()), "marked": ("read the text you mark", lambda h: h.marked()), "clipboard": ("read what you copied", lambda h: h.clipboard()), "player": ("steer the music", lambda h: h.players()), "volume": ("set the volume", lambda h: h.volume()), "sound out": ("switch headphones and speakers", lambda h: h.outputs()), "battery": ("read the battery", lambda h: h.battery()), "apps": ("open your apps", lambda h: h.apps()), "start items": ("see what starts by itself", lambda h: h.logins())}
@tool("desk_status", "Which desktop abilities really work on this computer now", M, "read", {}, hear=[r"^(?:which|what|show)(?: me)?(?: my)? (?:desktop|mac|desk|native) (?:features|abilities|functions|tools|capabilities)(?: (?:are available|work|can you use|do i have|are there).*)?$", r"^(?:check|test) (?:the |my )?(?:desktop|mac|desk) (?:features|bridge|abilities)$"])
def desk_status(ctx):
    if hands.H.on is not True: return {"say": "None here: this is not your Mac, so I see no windows, no battery and no music, and I show you no made-up ones. On the Mac itself, or from the phone once it is paired, they work.", "items": [{"name": k, "what": w, "works": False, "why": "not on the Mac"} for k, (w, _) in FEATURES.items()], "mac": False}
    out = []
    for k, (w, f) in FEATURES.items():
        try: v = f(hands.H); out.append({"name": k, "what": w, "works": v is not None, "why": "" if v is not None else "this Mac has none"})
        except Refused as e: out.append({"name": k, "what": w, "works": False, "why": str(e)})
        except Exception as e: out.append({"name": k, "what": w, "works": False, "why": f"it failed: {type(e).__name__}"})
    bad = [x for x in out if not x["works"]]; return {"say": f"{len(out) - len(bad)} of {len(out)} work: " + ", ".join(x["what"] for x in out if x["works"]) + "." + ("".join(f" Not: {x['what']}. {x['why'][0].upper() + x['why'][1:]}" + ("" if x["why"].endswith(".") else ".") for x in bad)), "items": out, "mac": True}


# ------------------------------------------------------------------ sound out, sharing the screen, keys
EAR = re.compile(r"airpods|headphone|headset|earbud|buds|beats|wh-|wf-", re.I)
@tool("sound_out", "Switch where the sound comes out", M, "write", {"to": T}, ready=hands.ready, need=["to"], hear=[r"^(?:switch|change|set|send|put|move) (?:the |my )?(?:audio|sound|music|output|audio output|sound output)(?: output)? (?:to|on|over to|through) (?:the |my )?(?P<to>.+)$", r"^(?:use|switch to) (?:the |my )?(?P<to>headphones|airpods|headset|earbuds|speakers?)$"])
def sound_out(ctx, to):
    L = hands.H.outputs(); w = to.lower().strip(); hit = [o for o in L if w in o["name"].lower()] or ([o for o in L if EAR.search(o["name"])] if re.search(r"head|ear|buds|airpod", w) else [o for o in L if "speaker" in o["name"].lower()] if "speaker" in w else [])
    if not hit: raise Refused(f"No {to} connected. I can use: {names([o['name'] for o in L]) or 'nothing'}. The sound stays on {next((o['name'] for o in L if o['on']), 'the Mac')}.", "not_ready")
    if len(hit) > 1: raise Refused(f"Which one: {names([o['name'] for o in hit])}?", "which", slot="to", choices=[{"id": o["name"], "kind": "output", "title": o["name"]} for o in hit])
    if hit[0]["on"]: return {"say": f"The sound is on {hit[0]['name']} already."}
    now = next((o for o in hands.H.outputs(hit[0]["id"]) if o["on"]), None)
    if not now or now["id"] != hit[0]["id"]: raise Refused(f"{hit[0]['name']} did not take the sound; it is still on {now['name'] if now else 'the Mac'}.", "failed")
    return {"say": f"The sound comes from {now['name']} now.", "output": now}


@tool("share_ready", "Get the screen ready to show others: only the windows you name, no alerts", M, "write", {"windows": T}, ready=hands.ready, hear=[r"^(?:get|make|prepare|set up)(?: me| my| the)? (?:screen )?(?:ready )?(?:for |to )?(?:screen ?sharing|share (?:my|the) screen|presenting|the presentation)(?:,? (?:with|show|only) (?:only )?(?:the |my )?(?P<windows>.+))?$", r"^i(?:'m| am) (?:about to share|sharing) my screen(?:,? (?:with|show|only) (?:only )?(?:the |my )?(?P<windows>.+))?$"])
def share_ready(ctx, windows=""):
    W = shown(); L = [one(w, W, "windows") for w in re.split(r",\s*(?:and )?|\s+and\s+", windows)] if windows else None
    if not L:
        r = next(iter(store.find("layout", limit=1, title="presentation")), None); L = [x for x in W if r and any((g["app"], g["title"]) == (x["app"], bare(x["title"])) for g in r["windows"])]
    if not L: raise Refused(f"Which windows may they see? Open: {names([call_it(x) for x in W if not x['min']][:6])}.", "which", slot="windows", want="text", choices=[])
    keep("before", W); keep("presentation", L); hide = [at(x, W, min=True) for x in W if x not in L and not x["min"] and not OWN.search(x["title"])]; hands.H.place(hide + [at(x, W, min=False) for x in L if x["min"]]); quiet = hands.H.shortcut("Olympus quiet on")
    store.meta("sharing", {"show": [[x["app"], bare(x["title"])] for x in L], "at": time.time()}); context.keep(ask=None)
    return {"say": f"Only {names([call_it(x) for x in L])} {'is' if len(L) == 1 else 'are'} open to see; {n_(len(hide), 'window')} put down. I say nothing out loud and show no alerts until you say: done sharing." + (" The Mac's own alerts are off too." if quiet else " The Mac's own alerts I cannot switch off: click the clock and choose Do Not Disturb."), "show": [call_it(x) for x in L], "quiet": quiet}
@tool("share_over", "The screen is yours again: windows and alerts come back", M, "write", {}, hear=[r"^(?:i(?:'m| am) )?(?:done|finished|stop|stopped) (?:with )?(?:screen ?)?(?:sharing|presenting)(?: (?:my|the) screen)?$"])
def share_over(ctx):
    if not store.meta("sharing"): return {"say": "You are not sharing."}
    store.meta("sharing", None); hands.H.on is True and hands.H.shortcut("Olympus quiet off"); held = [l for l in store.logs(limit=200) if l["level"] == "held"]; back = windows_back(ctx) if hands.H.on is True and store.find("layout", limit=1, title="before") else {"say": ""}; return {"say": f"Done sharing. {back['say']}" + (f" {n_(len(held), 'message')} waited; say what happened to hear them." if held else "")}
def guard(now=None):
    """while he shares: a window he did not name that comes up again is put down at once"""
    s = store.meta("sharing")
    if not s or hands.H.on is not True: return
    if time.time() - s["at"] > 4 * 3600: store.meta("sharing", None); return
    W = shown(); bad = [x for x in W if not x["min"] and not OWN.search(x["title"]) and [x["app"], bare(x["title"])] not in s["show"]]
    if bad: hands.H.place([at(x, W, min=True) for x in bad]); store.log("jarvis", f"While you shared your screen {names([x['app'] for x in bad])} came up; I put {'it' if len(bad) == 1 else 'them'} down.", level="held")
sharing = lambda now=None: bool(store.meta("sharing"))
missions.HUSH[:] = [f for f in missions.HUSH if getattr(f, "tag", "") != "sharing"] + [sharing]; sharing.tag = "sharing"
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ != "guard"] + [guard]
def watching(): return 2 if store.meta("sharing") else 20
missions.SOON[:] = [f for f in missions.SOON if f.__name__ != "watching"] + [watching]


MODS, TAKEN = {"cmd": "cmd", "command": "cmd", "⌘": "cmd", "ctrl": "ctrl", "control": "ctrl", "alt": "alt", "option": "alt", "opt": "alt", "shift": "shift"}, {"cmd+q": "quits an app", "cmd+w": "closes a window", "cmd+c": "copies", "cmd+v": "pastes", "cmd+x": "cuts", "cmd+z": "takes back", "cmd+s": "saves", "cmd+t": "opens a tab", "cmd+n": "opens a window", "cmd+r": "loads the page again", "cmd+a": "marks everything", "cmd+f": "searches the page", "cmd+p": "prints", "cmd+l": "goes to the address", "cmd+tab": "changes the app", "cmd+space": "opens Spotlight", "cmd+h": "hides an app", "cmd+m": "puts a window down"}
def keys(text):
    P = [p for p in re.split(r"[\s+-]+", text.lower().strip()) if p]; mods = sorted({MODS[p] for p in P if p in MODS}); k = [p for p in P if p not in MODS]
    if not mods or len(k) != 1 or not re.fullmatch(r"[a-z0-9]|f\d{1,2}|space|enter", k[0]): raise Refused("Say it like: control option P.", "bad_input")
    return "+".join([*mods, k[0]])
@tool("key_make", "Give a set of steps a key combination on this page", M, "write", {"keys": T, "what": T, "replace": {"type": "boolean"}}, need=["keys", "what"], hear=[r"^(?:make|create|set up|add)(?: me)? (?:a |the )?(?:keyboard )?shortcut (?P<keys>(?:(?:cmd|command|ctrl|control|alt|option|opt|shift|⌘)[ +-]*)+(?:\w|f\d+|space)) (?:to|that|for|which) (?P<what>.+)$", r"^when i press (?P<keys>(?:(?:cmd|command|ctrl|control|alt|option|opt|shift|⌘)[ +-]*)+(?:\w|f\d+|space)),? (?P<what>.+)$"])
def key_make(ctx, keys, what, replace=False):
    from . import planner
    k = globals()["keys"](keys); ks = k.replace("+", " ")
    if k in TAKEN: raise Refused(f"{ks} already {TAKEN[k]} on every Mac, so I leave it. Take another, like ctrl alt P.", "bad_input")
    old = next((r for r in store.find("routine", limit=300) if r.get("keys") == k), None)
    if old and not replace: raise Refused(f"{ks} already starts \"{old['title']}\". Give it to the new one instead?", "which", args={"keys": k, "what": what}, yes={"replace": True})
    r = next((r for r in store.find("routine", limit=300) if r["title"].lower() == what.lower()), None)
    if not r:
        what = re.sub(r"\bstarts\b", "start", re.sub(r"\bopens\b", "open", what)); S_ = planner.shape(what)
        if not S_: h = next((h for w in (what, "open " + what) if (h := planner.tools.match(w))), None); S_ = [missions.step("a", h[0], h[1], say=what)] if h else None
        if not S_: raise Refused(f"I do not know how to do \"{what}\" as steps. Say it once without the shortcut, then: make a shortcut for it.", "bad_input")
        r = store.put("routine", {"title": what, "steps": S_, "params": {}, "project": None}, by="owner")
    if old: store.put("routine", {"keys": None}, id=old["id"], by="owner")
    r = store.put("routine", {"keys": k}, id=r["id"], by="owner"); return {"say": f"{ks} starts it, in the JARVIS window: {names([s['say'] or s['tool'] for s in r['steps']])}.", "routine": r, "keys": k}


# ------------------------------------------------------------------ what starts by itself, what hangs, what eats the battery, the backup
WHAT = {r"dropbox|onedrive|google ?drive|icloud|box\b": "keeps your files in step with the cloud", r"spotify|music": "opens the music player", r"zoom|teams|webex": "lets calls start faster", r"adobe|creative": "keeps Adobe programs up to date", r"update|updater|keystone": "looks for updates of its program", r"olympus|jarvis": "runs JARVIS", r"slack|discord|whatsapp|messag": "keeps you reachable in its chat", r"1password|bitwarden": "fills in your passwords", r"vpn|tunnel|warp": "protects or redirects your internet line", r"backup|time ?machine|backblaze": "makes backups", r"logi|razer|karabiner|bettertouch": "runs your mouse or keyboard"}
@tool("start_items", "What starts with this Mac: what it is for, who made it, whether it runs", M, "read", {}, ready=hands.ready, hear=[r"^(?:check|show|list|what are)(?: me)? (?:my |the )?(?:login|startup|start-?up|start) items$", r"^what (?:starts|opens|launches|runs) (?:by itself )?(?:with|when i start|at) (?:my |the )?(?:mac|computer|login|startup).*$"])
def start_items(ctx):
    L = []
    for x in hands.H.logins(): w = next((v for k, v in WHAT.items() if re.search(k, f"{x['name']} {x['path']}", re.I)), ""); L.append({**x, "for": w or "I do not know what it is for", "odd": not x["maker"]})
    if not L: return {"say": "Nothing starts by itself on this Mac.", "items": []}
    line = lambda x: f"{x['name']}: {x['for']}; {'from ' + x['maker'] if x['maker'] else 'nobody signed it, so I cannot say who made it'}; {'runs now' if x['on'] else 'not running now'}"; odd = [x for x in L if x["odd"]]
    return {"say": f"{n_(len(L), 'thing')} start{'s' * (len(L) == 1)} with this Mac. " + ". ".join(map(line, sorted(L, key=lambda x: not x["odd"])[:6])) + "." + (f" Look at {names([x['name'] for x in odd])} yourself: System Settings, General, Login Items. I change nothing there." if odd else ""), "items": L}


@tool("app_stuck", "Why a program hangs: its process, memory and what macOS wrote down. It is not closed", M, "read", {"app": T}, ready=hands.ready, need=["app"], hear=[r"^why (?:is|does|has) (?:the |my )?(?P<app>.+?) (?:stuck|stalled|frozen|freeze|hang(?:ing)?|not respond(?:ing)?|unresponsive|stopped respond\w+|so slow|slow)(?: (?:now|again))?$", r"^(?:the |my )?(?P<app>[\w .&-]+?) (?:is (?:stuck|frozen|stalled|hanging|not responding|unresponsive)|hangs|froze)$", r"^(?:diagnose|check) (?:the |my )?(?:stalled|stuck|frozen|unresponsive|hanging) (?P<app>.+)$"])
def app_stuck(ctx, app):
    W = [w for w in hands.H.windows() if app.lower() in f"{w['app']} {w['title']}".lower()] or [w for w in hands.H.windows() if all(any(k.startswith(q) for k in context.words(w["title"])) for q in context.words(app))]; name = W[0]["app"] if W else next((a for a in hands.H.apps() if app.lower() in a.lower()), app)
    P = [p for p in hands.H.programs() if name.lower() in p["name"].lower()]; R = [r for r in hands.H.reports(name) if time.time() - r[1] < 86400]; rep = f" macOS wrote it down {store.nice(dt.datetime.fromtimestamp(R[0][1]), '%I:%M %p')}: {R[0][0]}" + (f" ({R[0][2]})" if R[0][2] else "") + "." if R else ""
    if not P: return {"say": f"{name} is not running any more: it has already ended, so there is nothing to stop.{rep}" + ("" if R else " macOS has no crash report of it from today.") + f" Say open {name} to start it again.", "running": False, "reports": R}
    top = max(P, key=lambda p: p["cpu"]); ok = hands.H.answers(name); mb = sum(p["mb"] for p in P); edited = [call_it(w) for w in W if EDITED.search(w["title"])]
    return {"say": f"{name} runs as process {top['pid']}, {n_(len(P), 'part')}, {mb:,} MB, processor {top['cpu']:.0f} percent, since {store.nice(dt.datetime.fromtimestamp(time.time() - top['since']), '%I:%M %p')}. " + ("It answers, so it is busy, not dead." if ok else "It does not answer." + (" It works hard, so give it a minute." if top["cpu"] > 50 else " It does nothing: it waits for something.")) + rep + (f" {names(edited)} {'has' if len(edited) == 1 else 'have'} unsaved changes: do not force it to quit yet." if edited else "") + ("" if ok else " To force it: Option, Command, Escape. I do not close programs."), "running": True, "answers": ok, "pid": top["pid"], "parts": P, "reports": R, "unsaved": edited}


@tool("battery_eaters", "Which programs use the most battery now", M, "read", {}, ready=hands.ready, hear=[r"^what(?:'s| is)? (?:draining|drains|eating|eats|using|uses|killing) (?:up )?(?:my |the )?battery(?: .*)?$", r"^(?:show|inspect|check)(?: me)? (?:my |the |recent )*battery (?:usage|drain|use)$", r"^why is (?:my |the )?battery (?:draining|empty|dying|so low|going down).*$"])
def battery_eaters(ctx):
    E, b = hands.H.energy(), hands.H.battery(); head = f"{b['percent']} percent{', charging' if b['charging'] else ''}. " if b else "No battery to read. "
    if E: L = sorted(E, key=lambda x: -x["power"]); return {"say": head + "Hungriest now: " + ", ".join(f"{x['name']} ({x['power']:.0f})" for x in L[:4]) + ". The number is Apple's energy value of this moment, not of the day.", "items": L, "measured": True}
    P = sorted(hands.H.programs(), key=lambda p: -p["cpu"])[:4]; return {"say": head + "macOS gives me no energy numbers now, so I cannot rank the battery use." + (" What works the processor hardest is only a hint: " + ", ".join(f"{p['name']} ({p['cpu']:.0f} percent)" for p in P if p["cpu"] >= 1) + "." if any(p["cpu"] >= 1 for p in P) else ""), "items": P, "measured": False}


@tool("backup_fresh", "When the last backup was really finished", M, "read", {}, ready=hands.ready, hear=[r"^(?:when|how old) (?:was|is) (?:my |the )?(?:last|latest) backup.*$", r"^(?:check|is|are)(?: that| if)? (?:my |the )?backups?(?: (?:is|are|up to date|fresh|ok|working|recent|current|freshness|drive))*$"])
def backup_fresh(ctx):
    b = hands.H.backup()
    if not b: return {"say": "No Time Machine backup is set up on this Mac. System Settings, General, Time Machine: a USB drive is enough. Without one, a broken disk takes everything.", "fresh": False, "set": False}
    age = b["at"] and (time.time() - b["at"]) / 86400; day = b["at"] and store.nice(dt.datetime.fromtimestamp(b["at"]), "%A, %b %d, %I:%M %p"); old = age is None or age > 7
    if not b["at"]: say = f"{b['name']} is " + ("connected, but no finished backup is on it that I can read." if b["online"] else "not connected, and I know no finished backup on it.")
    elif not b["online"]: say = f"{b['name']} is not connected now. The last finished backup I know of is from {day}, {n_(int(age), 'day')} ago; I cannot check it while the drive is away."
    else: say = f"The last finished backup is from {day}, on {b['name']}." + (f" That is {n_(int(age), 'day')} ago: time for a new one." if old else "")
    return {"say": say + (" One is running now; it does not count until it is finished." if b.get("running") else ""), "at": b["at"], "online": b["online"], "fresh": not old and b["online"], "set": True}
