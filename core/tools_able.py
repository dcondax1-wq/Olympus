"""What works here and how to reach it: every ability with its state, the right tool for a job, a date that does not exist, a file and the app that reads it, the folder of the right account,
a paper read back after it was saved, a summary without any AI, and a drive that does not answer. Tests: tests/catalog/test_team.py"""
import calendar, collections, datetime as dt, hashlib, pathlib, re, threading, time
try: from re import _parser as sre
except ImportError: import sre_parse as sre
from . import connections as C, context, docs, missions, planner, search as S, store, tools, tools_access as A, tools_desk, tools_docs as D, tools_files as F, tools_mac, when as clock
from .mac import hands
from .tools import Refused, also, tool
from .tools_core import one, when

T = {"type": "string"}; LONG = {"type": "string", "maxLength": 400000}; ME, MAC, PLAN = "Missions and memory", "Mac and Olympus", "Planning"
n_ = lambda n, w, p="": f"{n:,} {w if n == 1 else p or w + 's'}"; names = lambda L: L[0] if len(L) == 1 else f"{', '.join(L[:-1])} and {L[-1]}" if L else ""
MACHINE = r"(?:this|my|the) (?:mac|macbook|computer|laptop|pc|phone|iphone|ipad|machine)"; AGENT = r"(?P<who>edith|friday|jarvis)"


# ------------------------------------------------------------------ what works
def able():
    """[(tool, "ready" | "needs setup", why)], each check asked once"""
    seen, out = {}, []
    for t in tools.TOOLS.values():
        if t["ready"] not in seen: seen[t["ready"]] = tools.state(t)
        out.append((t, *seen[t["ready"]]))
    return out


def up(r): return r["state"] in ("verified", "authorized", "limited") and bool(r["last_ok"] or r["account"])       # an account that really answers here


def example(t):
    """one sentence that really calls this tool, made from its own patterns; what he fills in stands in <>"""
    def go(seq):
        out = ""
        for op, a in seq:
            k = str(op)
            if k == "LITERAL": out += chr(a)
            elif k == "BRANCH": out += go(a[1][0])
            elif k == "SUBPATTERN": x = go(a[3]) if a[0] in who else ""; out += (x if re.fullmatch(r"[a-z][a-z ]+", x, re.I) else f"<{who[a[0]].strip('_')}>") if a[0] in who else go(a[3])
            elif k.endswith("REPEAT"): x = go(a[2]); out += x * a[0] or (x if x == " " else "")
            elif k == "IN": out += next((chr(v) for o, v in a if str(o) == "LITERAL"), "1")
        return out
    for h in t["hear"]:
        p = sre.parse(h.pattern, re.I); who = {v: k for k, v in p.state.groupdict.items()}; x = re.sub(r"\s+", " ", go(p)).strip(" ,:"); m = tools.match(re.sub(r"<(\w+)>", lambda g: {"minutes": "25", "n": "3", "due": "friday", "day": "friday"}.get(g[1], g[1]), x))
        if len(x) > 5 and m and m[0] == t["name"]: return x[0].upper() + x[1:]
    return ""


@tool("works_here", "What works here right now, by kind and by what it may do, and what is installed but not connected", ME, "read", {"kind": T}, hear=[rf"^what (?:all )?(?:can|could) you do(?: for me)? (?:(?:on|with) {MACHINE}(?: right now| today)?|right now)$", r"^what works(?: here)?(?: right now)?$", rf"^(?:show|list)(?: me)? (?:all )?(?:your|the) (?:tools|abilities|skills|actions)(?: (?:on|for) {MACHINE})?$"])
def works_here(ctx, kind=""):
    L = [x for x in able() if not kind or kind.lower() in x[0]["group"].lower()]; on = [t for t, s, w in L if s == "ready"]; off = collections.defaultdict(list); [off[w].append(t) for t, s, w in L if s != "ready"]; lv = collections.Counter(t["level"] for t in on)
    rows = [{"kind": "group", "title": g, "works": sum(t["group"] == g for t in on), "read": sum(t["group"] == g and t["level"] == "read" for t in on), "write": sum(t["group"] == g and t["level"] == "write" for t in on), "ask": sum(t["group"] == g and t["level"] == "ask" for t in on), "say": [t["say"] for t in on if t["group"] == g and t["hear"]][:6]} for g in tools.GROUPS if any(t["group"] == g for t, *_ in L)]
    R = C.rows(); acc = [r for r in R if up(r)]; ended = [r for r in R if r["state"] == "expired"]
    say = f"{n_(len(on), 'thing')} work here right now: {lv['read']} only look, {lv['write']} change something here that I can take back, and {lv['ask']} wait for your yes every time. Most are for " + names([f"{r['title'].lower()} ({r['works']})" for r in sorted(rows, key=lambda r: -r["works"])[:3]]) + "."
    say += (f" Connected: {names([r['name'] for r in acc[:6]])}." if acc else " No outside account is connected.") + (f" {names([r['name'] for r in ended[:3]])} {'was' if len(ended) == 1 else 'were'} connected, but the sign-in has ended." if ended else "")
    say += "".join(f" Not ready, {n_(len(v), 'thing')} ({v[0]['say'].split(':')[0][:60].lower()}{', ...' if len(v) > 1 else ''}): {w}" for w, v in sorted(off.items(), key=lambda x: -len(x[1]))[:3]) + (f" And {n_(sum(map(len, off.values())) - sum(sorted(map(len, off.values()))[-3:]), 'more thing')} not ready." if len(off) > 3 else "")
    return {"say": say, "rows": rows, "ready": len(on), "levels": dict(lv), "missing": [{"why": w, "tools": [t["name"] for t in v], "say": [t["say"] for t in v][:8]} for w, v in off.items()], "accounts": [{"name": r["name"], "state": r["state"]} for r in [*acc, *ended]]}


FORM = re.compile(r"\b(pdf|word|excel|powerpoint|csv|spreadsheet|table|slides?|markdown|text|web ?page|picture|image|video|map|chart|list)s?\b", re.I)
@tool("tool_find", "Find the right tool for a job, with a sentence that calls it", ME, "read", {"what": T}, need=["what"], hear=[r"^(?:find|show|give|get|is there|do you have|have you got|what is|what's|which is)(?: me)? (?:a |an |the |any )?(?:right |best |good )?(?:tool|ability|command|function)s? (?:for|to|that (?:can |could )?|which (?:can )?)(?P<what>.+)$", r"^(?:which|what) (?:tool|ability|command) (?:can |could |do i use (?:to|for) |is for )(?P<what>.+)$"])
def tool_find(ctx, what):
    K = planner._known(); W = {w[:5] for w in re.findall(r"[a-z]{4,}", what.lower())} - {"with", "that", "this", "from", "some", "tool", "into", "thing"}; first = next((w[:5] for w in re.findall(r"[a-z]{4,}", what.lower()) if w[:5] in W), ""); near = {x for g in (*planner.LIKE, "report document proposal contract version paper file") for x in g.split() if any(y[:5] in W - {first} for y in g.split())}; close = re.compile(rf"\b(?:{'|'.join(near) or 'x^'})s?\b", re.I); hits = lambda t: len(W & K[t["name"]][0]) + .4 * len(W & K[t["name"]][1]) + 1.5 * (first in K[t["name"]][0]) + .6 * bool(close.search(t["say"])) + .3 * bool(close.search(t["name"].replace("_", " "))) + (.5 if example(t) else 0)          # what it does says more than what it does it to
    L = sorted((t for t in planner.shortlist(what) if t["name"] in K and W & K[t["name"]][0] and t["name"] != "tool_find"), key=lambda t: (-hits(t), tools.state(t)[0] != "ready"))[:3]
    if not L: raise Refused(f"I have no tool for {what.strip(' .?!')}. Say it as a job and I try to put it together from what I have.", "bad_input")
    out = [{"kind": "tool", "title": t["say"], "tool": t["name"], "example": example(t), "needs": t["need"], "level": t["level"], "state": tools.state(t)[0], "why": tools.state(t)[1], "forms": sorted({m.lower() for m in FORM.findall(t["say"])})} for t in L]; a = out[0]; b = next((x for x in out[1:] if hits(tools.TOOLS[x["tool"]]) >= hits(L[0]) and x["forms"] != a["forms"]), None)
    tell = lambda x: x["title"] + (f". Say: \"{x['example']}\"" if x["example"] else "") + (f". Not ready: {x['why']}" if x["state"] != "ready" else "")
    say = f"This one: {tell(a)}." if not b else f"Two fit, and they give different things. {names(a['forms']) or 'This one'}: {tell(a)}. {names(b['forms']) or 'The other'}: {tell(b)}. Which one do you want?"
    return {"say": say.replace("..", "."), "tools": out, "best": a["tool"], "two": bool(b)}


# ------------------------------------------------------------------ a date that does not exist is corrected before anything is written
MON = "|".join(calendar.month_name[1:]) + "|" + "|".join(calendar.month_abbr[1:]); YEARS = 10
DATE = rf"(?:\d{{4}}-\d{{1,2}}-\d{{1,2}}|\d{{1,2}}/\d{{1,2}}/\d{{2,4}}|(?:{MON})\.? \d{{1,2}}(?:st|nd|rd|th)?(?:,? \d{{4}})?|\d{{1,2}}(?:st|nd|rd|th)? (?:of )?(?:{MON})(?: \d{{4}})?)"
def read_day(s):
    """(date or None, near dates, his own year) of a day written with numbers"""
    now = dt.date.today(); d = [int(x) for x in re.findall(r"\d+", s)]; m = re.search(rf"\b({MON})", s, re.I)
    if m: k = next(i for i, x in enumerate(calendar.month_abbr) if x and m[1][:3].title() == x); day = d[0]; y = d[1] if len(d) > 1 else None
    elif "-" in s: y, k, day = d
    else: k, day, y = d; y += 2000 if y < 100 else 0
    Y = y or now.year
    try: x = dt.date(Y, k, day); return x if y or x >= now else x.replace(year=Y + 1), [], y
    except ValueError: pass
    near = []
    if 1 <= k <= 12 and 1 <= Y <= 9998: last = dt.date(Y, k, calendar.monthrange(Y, k)[1]); near = [last, last + dt.timedelta(1)]; near = near if y or last >= now else [dt.date(Y + 1, k, calendar.monthrange(Y + 1, k)[1])]; near = near if len(near) > 1 else [near[0], near[0] + dt.timedelta(1)]
    elif 1 <= day <= 12 and 1 <= k <= 31: near = [dt.date(Y, day, k)] if k <= calendar.monthrange(Y, day)[1] else []                                 # day and month the other way round
    return None, near, y
@tool("task_dated", "Add a task for a day written as a date; a day that does not exist is corrected with you first", PLAN, "write", {"title": T, "due": T}, need=["title", "due"], hear=[rf"^(?:create|make|add|set up|new) (?:me )?(?:a |an |another )?(?:new )?task(?: called| named| to|:)? (?P<title>.+?),? (?:(?:that is |which is )?due(?: on| by)?|on|by|for|before|until) (?P<due>{DATE})$"])
def task_dated(ctx, title, due):
    x, near, y = read_day(due); now = dt.date.today(); say = lambda d: store.nice(d, "%a %b %d" + ("" if d.year == now.year else ", %Y"))
    if not x: raise Refused(f"There is no {due.strip()}{'' if y else ' in ' + str(near[0].year) if near else ''}, so I wrote nothing yet. " + (f"Did you mean {' or '.join(map(say, near))}?" if near else "Which day do you mean?"), "which", slot="due", args={"title": title}, want="time", choices=[{"id": d.isoformat(), "kind": "choice", "title": say(d)} for d in near])
    if x < now: raise Refused(f"{say(x)} is over already, so I wrote nothing. Which day do you mean?", "which", slot="due", args={"title": title}, want="time", choices=[])
    if x > now + dt.timedelta(366 * YEARS): raise Refused(f"{x.year} is further away than I plan: I keep tasks for the next {YEARS} years, up to {store.nice(now.replace(year=now.year + YEARS, day=1), '%b %Y')}. Nothing was written. Which day do you mean?", "which", slot="due", args={"title": title}, want="time", choices=[])
    r = tools.call("task_add", {"title": title, "due": x.isoformat()}, ctx["agent"], ctx["mission"], ctx["step"])
    if not r["ok"]: raise Refused(r["say"], r.get("kind", "failed"))
    return r
also("task_add", r"^(?:create|make) (?:me )?(?:a |another )?(?:new )?task(?: called| named| to|:) (?P<title>(?!.*\b(?:due|on|by|before|until) \S*\d).+?)(?: (?:by|on|for)? ?(?P<due>(?:today|tomorrow|tonight|next week|(?:mon|tues|wednes|thurs|fri|satur|sun)day)))?$")


# ------------------------------------------------------------------ a kind of file, and an app here that reads it
KIND = {"pages": (".pages",), "numbers": (".numbers",), "keynote": (".key",), "word": (".docx", ".doc"), "excel": (".xlsx", ".xls"), "powerpoint": (".pptx", ".ppt"), "pdf": (".pdf",), "photoshop": (".psd",), "sketch": (".sketch",), "figma": (".fig",), "markdown": (".md",), "text": (".txt",), "csv": (".csv",)}
OWN = {".pages": "Pages", ".numbers": "Numbers", ".key": "Keynote", ".docx": "Microsoft Word", ".xlsx": "Microsoft Excel", ".pptx": "Microsoft PowerPoint", ".psd": "Photoshop", ".sketch": "Sketch", ".fig": "Figma", ".pdf": "Preview"}
@tool("kind_open", "Open a kind of file in a project with an app here that can really read it", MAC, "write", {"kind": {**T, "enum": list(KIND)}, "project": T, "file": T}, ready=hands.ready, need=["kind"],
      hear=[rf"^open (?:a |an |the |my |the (?:last|newest|latest) )(?P<kind>{'|'.join(KIND)}) (?:file|document|sheet|presentation|deck)(?: (?:in|of|from) (?P<project>.+?))?$"])
def kind_open(ctx, kind, project="", file=""):
    p = one("project", re.sub(r"\b(?:current|open|active)\b ?", "", project).strip()) if project and not re.fullmatch(r"(?:the |this |my )?(?:current |open |active )?project", project) else context.project(); f = pathlib.Path(p["folder"]) if p and p.get("folder") else None
    if project and not p: raise Refused("You are in no project right now. Which one?", "which", slot="project", choices=[{"id": x["id"], "kind": "project", "title": x["title"]} for x in F.projects()[:6]], args={"kind": kind})
    roots = [f] if f else tools_mac.roots()
    if f: tools_mac.inside(str(f))
    if not roots: raise Refused("No folder is approved yet, so I see no files. Approve one in Connections.", "not_ready")
    L = sorted((x for r in roots if r.is_dir() for x in r.rglob("*") if x.suffix.lower() in KIND[kind] and not tools_mac.hidden(x, r)), key=lambda x: -x.stat().st_mtime); L = [x for x in L if str(x) == file] if file else L; where = p["title"] if p else "your folders"
    if not L: raise Refused(f"There is no {kind.title()} file in {where}.", "bad_input")
    if len(L) > 1 and re.match(r"open (?:a|an)\b", context.talk()["words"] or "", re.I) and not file: raise Refused(f"{where} has {len(L)} of them. Which one?", "which", slot="file", choices=[{"id": str(x), "kind": "file", "title": x.name} for x in L[:8]], args={"kind": kind, **({"project": p["id"]} if p else {})})
    x = L[0]; o = hands.H.openers(str(x)); have = {str(a).lower() for a in hands.H.apps()}; stem = lambda a: pathlib.Path(a).stem; A_ = [stem(a) for a in o["all"] if stem(a).lower() in have]; best = stem(o["first"]) if o.get("first") else ""; own = OWN.get(x.suffix.lower(), "")
    if not A_: raise Refused(f"No app on this computer can read {x.name}. It belongs to {own or 'an app that is not here'}. Nothing was opened.", "not_ready")
    app = best if best in A_ else next((a for a in A_ if a == own), A_[0]); hands.H.open(str(x), app)
    return {"say": f"{x.name} is open in {app}." + (f" {best} is set for this kind, but it {'is not here' if best.lower() not in have else 'cannot read it'}, so I took {app}." if best and app != best else ""), "path": str(x), "app": app, "could": A_}


# ------------------------------------------------------------------ one folder, of the right account
@tool("folder_search", "Look in one folder: of this computer or of a connected Drive, the one that belongs to the project first", MAC, "read", {"folder": T, "q": T, "take": T}, need=["folder"], hear=[r"^(?:search|look (?:in|through)|go through) (?:the |my |our )?(?P<folder>(?!approved\b|all\b)[\w&' .-]+?) folder(?: for (?P<q>.+))?$"])
def folder_search(ctx, folder, q="", take=""):
    W = [w for w in context.words(folder) if w not in ("google", "drive")]; L = A.drive(); D_ = [r for r in L if r.get("type") == "folder" and all(w in r["title"].lower() for w in W)]; p = context.project(); mine = (p or {}).get("drive") or {}
    here = [d for r in tools_mac.roots() if r.is_dir() for d in [r, *(x for x in r.rglob("*") if x.is_dir() and not tools_mac.hidden(x, r))] if all(w in d.name.lower() for w in W)]
    H = [{"id": r["id"], "title": f"{r['title']} ({A.address(r['via']) or r['via'].split(':')[1] + ' Drive'}, in {A.place(r, L)})", "drive": r} for r in D_] + [{"id": str(d), "title": f"{d.name} (this computer)", "path": d} for d in here[:4]]
    if not H: raise Refused(f"I know no folder called {folder}." + ("" if L else " No Google Drive is connected; I only looked at the folders you approved here."), "bad_input")
    pick = next((h for h in H if h["id"] == take), None) or next((h for h in H if h.get("drive") and h["drive"].get("ref") == mine.get("ref")), None) or next((h for h in H if h.get("path") and p and p.get("folder") and str(h["path"]) == p["folder"]), None) or (H[0] if len(H) == 1 else None)
    if not pick: raise Refused(f"{len(H)} folders are called {folder}: {'; '.join(h['title'] for h in H[:4])}. Which one?", "which", slot="take", choices=[{"id": h["id"], "kind": "file", "title": h["title"]} for h in H[:6]], args={"folder": folder, **({"q": q} if q else {})})
    if d := pick.get("drive"):
        ids, more = {d["ref"].split("drive:")[-1]}, True
        while more: new = {x["ref"].split("drive:")[-1] for x in L if x["via"] == d["via"] and x.get("type") == "folder" and x.get("up") in ids} - ids; ids |= new; more = bool(new)
        R = [r for r in L if r["via"] == d["via"] and r.get("up") in ids and r.get("type") != "folder"]
    else: S.index(True); R = [r for r in store.find("file", scope="real", limit=100000) if r.get("path") and pathlib.Path(r["path"]).is_relative_to(pick["path"]) and not S.hidden(r)]
    Q = context.words(q); R = [r for r in R if all(w in f"{r['title']} {r.get('text', '')}".lower() for w in Q)]; R.sort(key=lambda r: -(C.epoch(r["changed"]) if isinstance(r.get("changed"), str) and r["changed"] else r.get("changed") or r["made"]))
    return {"say": f"In {pick['title']}: " + (f"{n_(len(R), 'file')}{' with ' + q if q else ''}. " + "; ".join(r["title"] for r in R[:5]) + ("." if len(R) < 6 else f" and {len(R) - 5} more.") if R else f"nothing{' with ' + q if q else ''}."), "folder": pick["title"], "place": pick["id"], "items": R[:30]}


# ------------------------------------------------------------------ what one agent can reach, as it is this second
PART = {"jarvis": ("Mac and Olympus", "Planning", "Missions and memory", "Research"), "friday": ("Markets and money",), "edith": ("Agency", "Documents")}
@tool("agent_sees", "What one of the three agents can use right now, source by source", ME, "read", {"who": {**T, "enum": list(PART)}}, need=["who"], hear=[rf"^(?:show|tell)(?: me)? what {AGENT} (?:can|could|may) (?:access|see|use|reach|open|do)$", rf"^what (?:can|may) {AGENT} (?:access|see|use|reach|open)$"])
def agent_sees(ctx, who):
    L = [x for x in able() if x[0]["group"] in PART[who]]; on = [t for t, s, w in L if s == "ready"]; R = C.rows(); on_ = [r for r in R if up(r)]; ended = [r for r in R if r["state"] in ("expired", "disconnected") and (r["last_ok"] or C.pulse(r["id"]).get("read") or r["state"] == "expired")]; roots = tools_mac.roots(); no = sum(t["level"] == "ask" for t in on)
    may = lambda r: re.sub(r"^\W+", "", (C.provider(r["id"])["may"] or "").split(". ")[0]).rstrip(".")
    say = f"{who.upper()} has {n_(len(on), 'action')} of {'their' if who == 'jarvis' else 'its'} own ({names([g.lower() for g in PART[who]])}), {no} of them only with your yes each time. All three share one list, so {who.upper()} can ask for the rest, with the same limits."
    say = say.replace("their own", "its own") + (" Sources right now: " + "; ".join(f"{r['name']}: {may(r)[0].lower() + may(r)[1:]}" for r in on_[:6]) + "." if on_ else " No outside account is connected.") + (f" Not any more: {names([r['name'] for r in ended[:4]])}, because the {'sign-in has ended' if any(r['state'] == 'expired' for r in ended) else 'connection is off'}; what was read before is still here, with its date." if ended else "")
    return {"say": say + (f" Files: {names([r.name for r in roots])}." if roots else " No folder is approved, so no files."), "who": who, "actions": [{"title": t["say"], "level": t["level"], "tool": t["name"]} for t in on], "sources": [{"name": r["name"], "state": r["state"], "may": may(r)} for r in [*on_, *ended]], "folders": [str(r) for r in roots]}


# ------------------------------------------------------------------ saved, and read back
def back(p): return p.read_bytes()
def keep_file(p, text):
    """write it, read it back -> ("ok" | "stale" | "lost"). The version that was there stays beside it"""
    b = text.encode("utf-8"); old = p.read_bytes() if p.exists() else None
    if old is not None and old != b: p.with_name(f"{p.stem} (before {store.nice(dt.datetime.fromtimestamp(p.stat().st_mtime), '%b %d %H.%M')}){p.suffix}").write_bytes(old)
    for i in range(2):
        p.write_bytes(b)
        try: got = back(p)
        except OSError: got = None
        if got == b: return "ok"
        time.sleep(.05)
    return "lost" if got is None else "stale"
def brief_text(p):
    """a project as a page: what it is, what was decided, what is promised and open"""
    c = p["client"]; G = lambda k, **w: [r for r in store.find(k, scope="real", limit=200, **w) if c and r["client"] == c or r.get("project") == p["id"]]; W = next((x for x in store.find("contact", client=c, limit=1)), {}) if c else {}
    P = [("Client", [f"{W.get('company') or ''}{', ' + W['name'] if W.get('name') else ''}".strip(", ")] if W else []), ("Decided", [r["title"] + (f" ({r['why']})" if r.get("why") else "") for r in G("decision")]), ("Open", [r["title"] + (f", due {store.nice(dt.datetime.fromisoformat(r['due']), '%a %b %d')}" if r.get("due") else "") for r in G("task", status="open")]), ("Next appointment", [f"{e['title']}, {clock.say(dt.datetime.fromisoformat(e['start']).astimezone())}" for e in G("event") if len(e["start"]) > 10 and C.epoch(e["start"]) > time.time()][:2])]
    return f"# {p['title']}: brief\n\n" + "\n\n".join(f"## {h}\n" + "\n".join(f"- {x}" for x in L) for h, L in P if L) + "\n"
@tool("brief_save", "Save the brief of a project as a file, and read it back before saying it is saved", "Projects and coding", "write", {"project": T}, hear=[r"^(?:save|keep|store) (?:this|the|my) project(?:'s)? brief$", r"^(?:save|keep|store) (?:this|the|that) brief(?: (?:in|to|with) (?P<project>.+?))?$", r"^(?:save|keep|store) (?:the |a )?brief (?:of|for) (?P<project>.+)$"])
def brief_save(ctx, project=""):
    p = one("project", project) if project else context.project() or (F.projects() if len(F.projects()) == 1 else [None])[0]
    if not p: raise Refused("The brief of which project?", "which", slot="project", choices=[{"id": x["id"], "kind": "project", "title": x["title"]} for x in F.projects()[:6]])
    made = brief_text(p); d = D.save(ctx, f"{p['title']}: brief", "brief", [{"id": "b", "head": "", "text": made}], key=f"brief:{p['id']}", client=p["client"]); store.link(d["id"], p["id"], "in"); f = None
    if p.get("folder"):
        try: f = tools_mac.inside(p["folder"])
        except Refused: f = None                                                                 # the folder is not approved (any more): it stays with me
    to = (f or D.folder(d)) / "Brief.md"; r = keep_file(to, made); sha = hashlib.sha256(made.encode()).hexdigest()[:12]; store.put("doc", {"path_out": str(to), "sha": sha, "confirmed": r == "ok"}, id=d["id"], by=ctx["agent"], keep=False)
    if r != "ok": return {"say": f"Not confirmed. I wrote the brief of {p['title']} to {to.parent.name}, but " + ("that place still gives me back an older version" if r == "stale" else "I cannot read it there") + ". Nothing is lost: the right version is here with me. Say save this brief again when the folder is in step.", "confirmed": False, "doc": d["id"], "path": str(to), "sha": sha, "items": [{"id": d["id"], "kind": "doc", "title": d["title"]}]}
    return {"say": f"Saved and read back: Brief.md in {to.parent.name}, {n_(len(made.split()), 'word')}, exactly what I wrote." + ("" if f else " The project has no approved folder, so it lies with my documents."), "confirmed": True, "doc": d["id"], "path": str(to), "sha": sha, "items": [{"id": d["id"], "kind": "doc", "title": d["title"]}]}


# ------------------------------------------------------------------ a summary without any AI
MOST = 60000; COMMON = set("the a an and or but if then so of to in on at for from with by as is are was were be been it its this that these those we you he she they i our your his her their not no do does did have has had will would can could should may might about into over than also there here what which who when where how all any some more most very just".split())
CUE = re.compile(r"\b(?:promis|agree|decid|must|need|deadline|due|by (?:mon|tue|wed|thu|fri|tomorrow)|price|cost|pay|cancel|problem|fail|risk|wants?|asked|because|result|total)\w*|\$\s?\d|\b\d+(?:[.,]\d+)?\s?%", re.I)
def gist(text, most=5):
    """its own most telling sentences, word for word, in their order"""
    X = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", text) if len(x.split()) > 2]; f = collections.Counter(w for x in X for w in re.findall(r"[a-z']{3,}", x.lower()) if w not in COMMON)
    def points(i, x): w = [y for y in re.findall(r"[a-z']{3,}", x.lower()) if y not in COMMON]; return sum(f[y] for y in w) / (len(w) + 4) + 1.2 * len(CUE.findall(x)) + (1 if i == 0 else 0)
    best = sorted(range(len(X)), key=lambda i: -points(i, X[i]))[:max(min(2, len(X)), min(most, round(len(X) * .4)))]; return [X[i] for i in sorted(best)]
@tool("summary_local", "Sum something up on this computer, without any AI, in its own words", ME, "read", {"text": LONG, "what": T}, hear=[r"^(?:summari[sz]e|sum up) (?:locally|offline|without (?:any |an |the )?ai)(?: (?:when|if|while|because) .+?)?(?:: ?(?P<text>.+))?$", r"^(?:summari[sz]e|sum up) (?P<what>(?:this|that|it|the|my) ?.*?|[\w -]+\.\w{2,5}) (?:locally|offline|without (?:any |an |the )?ai|on this (?:mac|computer|phone))$"])
def summary_local(ctx, text="", what=""):
    g = context.given(); src = "what you gave me"
    if not text and not what: text = (g.get("selection") or {}).get("text") or (g.get("paste") or {}).get("text") or ""
    P = (g.get("paste") or {}).get("text") or ""; text = P[P.find(text[:200]):] if text and len(P) > len(text) and text[:200] in P else text                 # typed longer than one sentence may be: the whole of it is here
    if not text: r = D.doc(what or "this document"); text, src = D.text(r), r["title"]
    if not text.strip(): raise Refused("There are no words in it that I can read here.", "bad_input")
    part = text[:MOST]; part = part if len(text) <= MOST else part[:max(part.rfind(". "), part.rfind("\n"), MOST // 2) + 1]; L = gist(part); n = len(text)
    return {"say": " ".join(x if x[-1] in ".!?" else x + "." for x in L) + f"\nMade here without an AI: these are the most telling sentences of {src}, word for word. I did not rewrite, judge or check them." + (f" It is too long for me at once: I read the first {len(part):,} of {n:,} letters, so the last {round(100 * (n - len(part)) / n)}% is not in this. Say it with a later part and I do that one." if n > len(part) else ""), "lines": L, "read": len(part), "of": n, "whole": n == len(part), "private": True}


# ------------------------------------------------------------------ a drive that is not there, or does not answer
WAIT = 6
def look_in(root, W): return [str(x) for x in pathlib.Path(root).rglob("*") if x.is_file() and all(w in x.name.lower() for w in W)][:200]
def volume(place):
    W = [w for w in context.words(place) if w not in ("drive", "disk", "stick", "volume", "external", "hard", "usb", "network")]; V = pathlib.Path("/Volumes"); L = [*([x for x in V.iterdir()] if V.is_dir() else []), *tools_mac.roots()]
    return next((x for x in L if W and all(w in x.name.lower() for w in W)), None)
@tool("drive_find", "Find a file on another drive without waiting for ever: it is not there or does not answer, and you choose what to do", MAC, "read", {"what": T, "place": T, "then": T}, need=["what", "place"], hear=[r"^(?:find|look for|search for|get) (?P<what>.+?) (?:on|in|from) (?P<place>(?:the |my |an? )?(?!google\b)(?:[\w-]+ ){0,3}(?:drive|disk|stick|volume|nas))$"])
def drive_find(ctx, what, place, then=""):
    w = re.sub(r"^(?:the|my|an?)\b ?(?:file(?: called| named)?)?", "", what).strip(); W = context.words(w); where = re.sub(r"^(?:the|my|an?) ", "", place); key = f"late:{where}:{' '.join(W)}"; ask = lambda say: Refused(say, "which", slot="then", choices=[{"id": "again", "kind": "choice", "title": "Try again"}, {"id": "here", "kind": "choice", "title": "Search this computer"}], args={"what": what, "place": place})
    if re.search(r"here|this computer|other", then, re.I): r = tools.call("search", {"q": w}, ctx["agent"]); return {**{k: v for k, v in r.items() if k != "ok"}, "say": f"On this computer instead: {r['say']}"}
    if late := store.meta(key): store.meta(key, None); return {"say": f"The answer of {where} came {round(late['after'])} seconds after I stopped waiting: {n_(len(late['files']), 'file')}. " + "; ".join(pathlib.Path(x).name for x in late["files"][:5]) + ". It may have changed since.", "late": True, "files": late["files"]}
    v = volume(where)
    if not v or not v.is_dir(): raise ask(f"{where[0].upper() + where[1:]} is not connected right now, so I did not look there. Plug it in and I try again, or shall I search this computer?")
    out, t0, gone = {}, time.time(), threading.Event(); home = store.home()
    def go():
        try: L = look_in(v, W)
        except OSError: L = None
        if not gone.is_set(): out["files"] = L
        elif L is not None and store.home() == home: store.meta(key, {"files": L, "after": time.time() - t0 - WAIT, "at": time.time()})                 # too late for that answer: kept apart, told when he asks again
    t = threading.Thread(target=go, daemon=True); t.start(); t.join(WAIT)
    if "files" not in out: gone.set(); raise ask(f"{where[0].upper() + where[1:]} did not answer within {WAIT} seconds, so I stopped waiting. Shall I try again, or search this computer?")
    if out["files"] is None: raise ask(f"{where[0].upper() + where[1:]} went away while I was looking. Shall I try again, or search this computer?")
    return {"say": f"On {where}: " + (f"{n_(len(out['files']), 'file')}. " + "; ".join(pathlib.Path(x).name for x in out["files"][:5]) + "." if out["files"] else f"nothing with {w} in its name."), "files": out["files"], "late": False}


# ------------------------------------------------------------------ what a routine will change
also("try_dry", r"^(?:show|tell)(?: me)? what (?P<what>(?:this|that|the|my) (?:.+? )?(?:routine|plan|mission)) (?:will|would|is going to|does) (?:change|do|touch)$", r"^what (?:will|would) (?P<what>(?:this|that|the|my) (?:.+? )?(?:routine|plan|mission)) (?:change|do|touch)$")
