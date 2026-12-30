"""One search in his own words, and what he does with the results: only this client, watch for new ones, keep on top, where does that number come from, export. The search itself: core/search.py"""
import datetime as dt, pathlib, re, time
from . import context, missions, search as S, store, tools, tools_mac, tools_org
from .context import one
from .tools import Refused, tool

T = {"type": "string"}; G, R = "Missions and memory", "Research"
FIELDS = {"q": T, "kind": T, "who": T, "client": T, "project": T, "room": T, "since": {"type": "number"}, "until": {"type": "number"}, "exact": {"type": "boolean"}, "image": T}
_n = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"


def scope():
    """what the search is limited to until he says otherwise -> (filters, words)"""
    s = store.meta("search.only") or {}; return ({k: v for k, v in s.items() if k in ("client", "room", "project")}, s.get("say", "")) if s else ({}, "")
def past(new=None):
    """his last 20 searches; in a temporary conversation only in memory"""
    if new is not None: context.keep(searches=new) if context.temporary() else store.meta("searches", new)
    return new if new is not None else (context.talk().get("searches") or []) if context.temporary() else store.meta("searches") or []
AKA = {"mail": "thread", "mails": "thread", "email": "thread", "message": "thread", "conversation": "thread", "person": "contact", "people": "contact", "meeting": "event", "appointment": "event", "document": "file", "files": "file", "fact": "memory", "tasks": "task", "calls": "call", "notes": "note"}
def run(f, limit=30, note=True):
    """one search with its filters, remembered so he can open it again"""
    g = dict(f); only, words = scope(); g = {**only, **g}
    if g.get("who") and not isinstance(g["who"], dict): g["who"] = one("contact", g["who"], "who")
    k = g.get("kind"); k = [AKA.get(x.strip().lower(), x.strip()) for x in k.split(",")] if isinstance(k, str) else k; g["kind"] = (tuple(k) if len(k) > 1 else k[0]) if isinstance(k, list) else k
    H, notes = S.search(limit=limit, **g)
    if not H and g.get("who"): H, notes = S.search(limit=limit, **{**g, "who": None, "q": f"{g['who']['name']} {g.get('q') or ''}".strip()}); notes = [*notes, f"Nothing {g['who']['name']} wrote; this is what names them."] if H else notes
    if note: past(([{"f": {**f, **({"who": g["who"]["id"]} if g.get("who") else {})}, "only": only, "say": context.talk().get("words") or f.get("q", ""), "at": time.time(), "ids": [h["id"] for h in H]}] + past())[:20])
    return H, notes + ([f"Only {words}."] if words else []), g


ONE = {"people": "person", "things you told me": "thing you told me", "companies": "company", "replies": "reply", "inquiries": "request"}
def told(H, notes, q=""):
    top = H[0] if H else None; kinds = {}; [kinds.setdefault({"file": "files", "thread": "mails", "task": "tasks", "call": "calls", "contact": "people", "decision": "decisions", "memory": "things you told me", "event": "appointments", "note": "notes"}.get(h["kind"], h["kind"] + "s"), []).append(h) for h in H]
    near = top and top["score"] and len(H) > 1 and H[1]["score"] < 0; other = [h for h in H[1:4] if top and top["signed"] and h["draft"] and h["text"]]
    say = f"{_n(len(H), 'result')}{': ' + ', '.join(f'{len(v)} {k if len(v) != 1 else ONE.get(k, k[:-1])}' for k, v in kinds.items()) if len(kinds) > 1 else ''}. Best: {top['title']} ({top['day']})" + (f": \"{top['text'][:160]}\"" if top["text"] and top["text"] != top["title"] else "") + "." if H else f"Nothing found{' for ' + q if q else ''}."
    return {"say": " ".join([say] + ([f"A draft says something else: \"{other[0]['text'][:120]}\"."] if other and other[0]["text"] != top["text"] else []) + ([f"{len(top['copies'])} more cop{'y' if len(top['copies']) == 1 else 'ies'} of the same file."] if top and top["copies"] else []) + notes), "items": H, "groups": {k: [h["id"] for h in v] for k, v in kinds.items()}, "notes": notes}


@tool("search", "Search everything here: files, notes, mail, calls, tasks, people", R, "read", FIELDS, hear=[r"^(?:find|search(?: for)?|look (?:for|up)) (?:me )?(?P<q>(?!me\b|.+ (?:near me|nearby|near here|around here|in my area)[.?!]?$|(?:an?|one|two|half an|\d+)[ -](?:hours?|min(?:ute)?s?)\b|the web\b|online\b|the internet\b|google\b|work\b|more\b|paid\b|leads\b|clients\b|customers\b|prospects\b).+)", r"^show (?:me )?(?P<q>(?:things|mails?|messages|files|everything) .+? (?:sent|wrote|mailed)\b.*)"])
def search(ctx, q="", **f):
    """from a sentence the filters are read out of the words; a plan or a page may give them one by one"""
    t0 = time.perf_counter(); raw = q; g = {**(S.parse(q) if q and not f else {"q": q}), **{k: v for k, v in f.items() if v not in (None, "")}}
    if isinstance(g.get("kind"), tuple): g["kind"] = ",".join(g["kind"])
    if not any(v not in (None, "") for k, v in g.items()): raise Refused("Search for what?", "which", slot="q", want="text")
    if g.get("image") is not None and g["kind"] == "file": g["q"] = ""
    try: H, notes, _ = run(g)
    except Refused as e: e.more.setdefault("args", {k: v for k, v in g.items() if k != "who"} | {"q": g.get("q") or ""}); raise                    # "which Maya": the other filters stay for his answer
    p = context.project(); aside = [h for h in H if p and p["client"] and h["client"] and h["client"] != p["client"]] if not any(g.get(k) for k in ("client", "who", "project")) and not store.meta("search.only") else []       # inside one client's project another client's things are counted and folded, never said
    ms = {"ms": round((time.perf_counter() - t0) * 1000)}
    if not aside: return {**told(H, notes, g.get("q") or raw), **ms}
    r = told([h for h in H if h not in aside], notes, g.get("q") or raw); return {**told(H, notes), "say": r["say"] + f" {_n(len(aside), 'result')} from other clients {'is' if len(aside) == 1 else 'are'} folded.", "aside": [h["id"] for h in aside], "inside": p["title"], **ms}


@tool("search_only", "Search only one client, one project or one room from now on", R, "write", {"what": T}, need=["what"], hear=[r"^(?:only search|search only)(?: in| for)? (?P<what>.+?)[.!]?$", r"^search (?P<what>everything) again[.!]?$"])
def search_only(ctx, what):
    w = what.lower().strip(" .!"); p = context.project()
    if w in ("everything", "everywhere", "all"): store.meta("search.only", None); only = {}; say = "I search everything again."
    elif "client" in w or "project" in w:
        if not p: raise Refused("Which one?", "which", slot="what", want="text", choices=[{"id": x["id"], "kind": "project", "title": context.label(x)} for x in store.find("project", limit=6)])
        only = {"client": p["client"], "say": f"{p['title']}"} if "client" in w and p["client"] else {"project": p["id"], "say": p["title"]}
    elif "agency" in w: only = {"room": "agency", "say": "agency work"}
    else: p = one("project", what, "what"); only = {"client": p["client"], "say": p["title"]} if p["client"] else {"project": p["id"], "say": p["title"]}
    if only: store.meta("search.only", only); say = f"From now on I search only {only['say']}. Say search everything again to end it."
    last = next(iter(past()), None)
    if last: H, notes, _ = run({k: v for k, v in last["f"].items() if k not in ("client", "room", "project")}); return {**told(H, notes), "say": say + " " + told(H, notes)["say"], "only": only}
    return {"say": say, "items": [], "only": only}


@tool("search_again", "Open an earlier search again, with what is true now", R, "read", {"which": T}, hear=[r"^(?:reopen|open|repeat|redo|show) (?:me )?my (?P<which>previous|last|earlier) (?:query|search)[.!]?$"])
def search_again(ctx, which=""):
    L = past()
    if not L: raise Refused("You have not searched for anything yet.", "bad_input")
    s = L[0]; f = {**s["f"], **s["only"]}; H, notes, _ = run(f, note=False); new = [h for h in H if h["id"] not in s["ids"]]; lost = [i for i in s["ids"] if i not in [h["id"] for h in H]]; r = told(H, notes, f.get("q", ""))
    return {**r, "say": f"\"{s['say'].rstrip('.')}\" again. " + r["say"] + (f" {len(new)} new since then." if new else "") + (f" {_n(len(lost), 'earlier result')} can no longer be shown." if lost else ""), "filters": f, "gone": lost}


@tool("search_watch", "Watch for new things that fit a search, and tell him once", R, "write", {"q": T}, need=["q"], hear=[r"^(?:watch|look out|keep an eye out) for (?:new |any new )?(?P<q>(?!(?:the |a |my )?missing\b).+?)[.!]?$", r"^(?:save|keep) (?:this|that|the) search[.!]?$"])
def search_watch(ctx, q=""):
    p = context.project(); f = S.parse(q); f.pop("since", None); f.pop("until", None); H, _, _ = run(f, note=False, limit=200); w = store.put("saved_search", {"title": f"New: {q}", "f": {k: v if k != "kind" or isinstance(v, str) else ",".join(v) for k, v in f.items()}, "only": scope()[0], "seen": [h["id"] for h in H], "on": True, "project": p and p["id"]}, key=f"watch:{q.lower()}", by="owner")
    return {"say": f"I tell you when something new fits \"{q}\". {_n(len(H), 'thing')} fit{'s' * (len(H) == 1)} now.", "saved": w, "items": H}


def watch(now=None):
    """every 20 seconds: a thing is new once, whatever its title is later"""
    if (now or time.time()) - (store.meta("watch.at") or 0) < 60 and now is None: return
    store.meta("watch.at", now or time.time())
    for w in store.find("saved_search", on=True, limit=100):
        H, _ = S.search(limit=200, **{**w["only"], **w["f"]}); new = [h for h in H if h["id"] not in w["seen"]]
        if new: store.put("saved_search", {"seen": [*w["seen"], *(h["id"] for h in new)][-3000:]}, id=w["id"], keep=False); missions.tell(f"New for \"{w['title'][5:]}\": " + "; ".join(h["title"] for h in new[:3]) + ("." if len(new) < 4 else f" and {len(new) - 3} more."), new[0]["id"])
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ != "watch"] + [watch]


@tool("pin", "Keep something at the top of the project", G, "write", {"what": T, "off": {"type": "boolean"}}, need=["what"], hear=[rf"^(?:keep|pin|put) (?P<what>.+?) (?:at|to|on) (?:the )?top[.!]?$", r"^pin (?P<what>.+?)[.!]?$"])
def pin(ctx, what, off=False):
    r, p = one(None, what, "what"), context.project()
    if not p: raise Refused("In which project? Open the project first.", "bad_input")
    pins = [x for x in p.get("pins") or [] if x != r["id"]]; p = store.put("project", {"pins": pins if off else [r["id"], *pins][:20]}, id=p["id"], by="owner"); return {"say": f"{missions.name(r)} {'is no longer' if off else 'stays'} at the top of {p['title']}.", "record": r, "project": p}


@tool("pins", "What is pinned in this project", G, "read", {}, hear=[r"^(?:show|what is|what's)(?: me)?(?: my| the)? (?:pins|pinned)(?: (?!.*\b(?:about|with|of) ).*)?[.?]?$"])
def pins(ctx):
    p = context.project(); L = [r for i in (p or {}).get("pins") or [] if (r := store.get(i))]; out = [{"id": r["id"], "kind": r["kind"], "title": missions.name(r) if not (why := S.hidden(r)) else "A pinned thing you can no longer open", "locked": why} for r in L]
    return {"say": f"{len(out)} pinned" + (": " + "; ".join(x["title"] for x in out[:4]) if out else "") + "." + (f" {sum(bool(x['locked']) for x in out)} locked: {next(x['locked'] for x in out if x['locked'])}" if any(x["locked"] for x in out) else ""), "items": out}


# ------------------------------------------------------------------ the original, its versions, and where a number comes from
def target(what=""):
    """the file or record he means now: what he names, else the last thing shown"""
    if what: return one(None, what, "what")
    L = [r for x in context.talk()["things"] if (r := context.record(x))]
    if not L: raise Refused("Of what? Say its name, or open it first.", "bad_input")
    return L[0]
_copies = lambda r: sorted((x for x in store.find("file", limit=20000, same=r.get("same"))), key=lambda x: (x.get("changed") or 0, x["made"])) if r.get("same") else [r]


@tool("original", "Where the original is, and its copies", R, "read", {"what": T}, hear=[r"^where is the original(?: (?:of|for) (?P<what>.+?))?[.?]?$", r"^show me the original(?: (?:of|for) (?P<what>.+?))?[.?]?$"])
def original(ctx, what=""):
    S.index(True); r = target(what); r = store.get(r["id"]) if r.get("id") else r
    if r.get("shortcut"):                                               # a shortcut whose file moved: look for the same name
        t = pathlib.Path(r["path"]).parent / r["shortcut"]; was = next(iter(store.find("file", limit=1, gone=True, path=str(t))), None); same_ = was and was.get("same") and next((x for x in store.find("file", limit=20000, same=was["same"]) if not x["gone"] and not x.get("shortcut")), None); hit = same_ or next((x for x in store.find("file", limit=20000, indexed=True) if x.get("path") == str(t)), None) or next((x for x in store.find("file", limit=20000, indexed=True) if x["title"] == t.name and not x.get("shortcut")), None)
        if not hit: raise Refused(f"The shortcut points to {t.name}, and that file is not in your approved folders any more.", "failed")
        return {"say": f"{r['title']} is only a shortcut. The file moved: it is now {hit['path']}." if hit["path"] != str(t) else f"{r['title']} is a shortcut to {hit['path']}.", "items": [hit], "record": hit, "moved": hit["path"] != str(t)}
    if r["kind"] != "file": o = store.get(r["source"]) if missions.ID.fullmatch(r["source"] or "") else next((x for x in store.linked(r["id"]) if x["kind"] in ("file", "call", "thread")), None); return {"say": f"It came from {context.label(o)}." if o else f"It was written here, by {r['by']}; its source is \"{r['source'] or 'not noted'}\".", "items": [o] if o else [r]}
    C = _copies(r); return {"say": f"The original is {C[0]['path']}." + (f" {_n(len(C) - 1, 'identical copy', 'identical copies')}: " + "; ".join(x["path"] for x in C[1:4]) + "." if len(C) > 1 else " There is no copy of it."), "items": C, "record": C[0], "copies": [x["path"] for x in C[1:]]}


@tool("versions", "The different versions of a document, copies counted once", R, "read", {"q": T}, hear=[r"^(?:show|list)(?: me)? (?:the |all )?(?:unique |different |all )*(?P<q>.+?) versions[.?]?$", r"^(?:show|list)(?: me)? all (?:the )?versions of (?:the |my )?(?P<q>.+?)[.?]?$"])
def versions(ctx, q=""):
    H, _, _ = run({"q": " ".join(S.terms(q)) or q, "kind": "file"}, note=False, limit=100); W = S.terms(q); H = [h for h in H if all(S.stem(w) in h["title"].lower() for w in W)] or H
    if not H: raise Refused(f"No file like \"{q}\" is in your approved folders.", "bad_input")
    names = [h["title"] for h in H]; H.sort(key=lambda h: -h["at"]); L = [{**h, "title": h["title"] + (f" (in {pathlib.Path(h['path']).parent.name})" if names.count(h["title"]) > 1 else ""), "backup": bool(re.search(r"\b(?:backup|back-up|copy|bak|old)\b", h["path"].rsplit("/", 1)[-1].rsplit("\\", 1)[-1] + " " + pathlib.Path(h["path"]).parent.name, re.I)), "earlier": len([x for x in store.history(h["id"]) if x["data"].get("same") != h["same"]])} for h in H]
    return {"say": f"{_n(len(L), 'different version')} of {q}: " + "; ".join(f"{h['title']}, {h['day']}" + (f", {_n(len(h['copies']), 'copy', 'copies')}" if h["copies"] else "") for h in L[:5]) + "." + (f" The newest by date is a backup; the working copy is {w['title']}, {w['day']}." if L[0]["backup"] and (w := next((h for h in L if not h["backup"]), None)) else ""), "items": L}


@tool("version_before", "The version before the last change", R, "read", {"what": T}, hear=[r"^(?:find|show|open)(?: me)? the version before (?:the |my )?last change(?: (?:of|to|in) (?P<what>.+?))?[.?]?$"])
def version_before(ctx, what=""):
    S.index(True); r = target(what); r = store.get(r["id"]); now = S.body(r); old = next((h for h in reversed(store.history(r["id"])) if S.body(h["data"]) != now), None)
    if not old: return {"say": f"{missions.name(r)} has no earlier version here: I know it as it is since {dt.date.fromtimestamp(r['made'])}." + (" Files keep their history here only from the day I first read them." if r["kind"] == "file" else ""), "found": False, "record": r}
    text = S.body(old["data"]); a, b = set(text.split("\n")), set(now.split("\n")); return {"say": f"{missions.name(r)} before the last change, from {store.nice(dt.datetime.fromtimestamp(old['data'].get('changed') or old['at']), '%b %d, %I:%M %p')}. " + (f"It said: \"{next((l for l in text.split(chr(10)) if l not in b and l.strip()), '')[:160]}\"" if a - b else ""), "found": True, "text": text, "day": dt.date.fromtimestamp(old["data"].get("changed") or old["at"]).isoformat(), "rev": old["rev"], "record": r, "was": [l for l in text.split("\n") if l not in b], "is": [l for l in now.split("\n") if l not in a]}


WORDS = dict(zip("two three four five six seven eight nine ten eleven twelve".split(), range(2, 13)))
def nums(text):
    """the numbers of a sentence, also the ones written as words"""
    return {val(x) for x in NUM.findall(text)} | {float(WORDS[w]) for w in re.findall(r"[a-z]+", text.lower()) if w in WORDS}
NUM = re.compile(r"(?<![\w.])\$?\d[\d,]*(?:\.\d+)?%?(?![\w])")
val = lambda s: float(re.sub(r"[$,%]", "", s))
def cells(text):
    """a CSV as {"B2": "1500"}"""
    import csv, io
    return {f"{chr(65 + j)}{i}": c.strip() for i, row in enumerate(csv.reader(io.StringIO(text)), 1) for j, c in enumerate(row[:26])}
def worked(formula, C):
    """=SUM(B2:B4) or =B2*C2 -> (value, the cells it uses); only + - * / and SUM"""
    f = formula.lstrip("=").replace(" ", "").upper(); m = re.fullmatch(r"SUM\(([A-Z])(\d+):([A-Z])(\d+)\)", f); num = lambda k: val(C[k]) if NUM.fullmatch(C.get(k, "")) else 0.0
    if m: K = [f"{chr(c)}{r}" for c in range(ord(m[1]), ord(m[3]) + 1) for r in range(int(m[2]), int(m[4]) + 1)]; return sum(map(num, K)), K
    m = re.fullmatch(r"([A-Z]\d+)([-+*/])([A-Z]\d+)", f)
    if not m: return None, re.findall(r"[A-Z]\d+", f)
    a, b = num(m[1]), num(m[3]); return {"+": a + b, "-": a - b, "*": a * b, "/": a / b if b else None}[m[2]], [m[1], m[3]]


@tool("number_from", "Show where a number comes from", R, "read", {"number": T}, hear=[r"^(?:show|tell)(?: me)? where (?:that|this|the) (?:number|figure|amount|price)(?: (?P<number>[$\d.,%]+))? (?:came|comes) from[.?]?$", r"^where (?:does|did) (?P<number>\$?[\d.,]+%?|that number|this number|that figure) come from[.?]?$"])
def number_from(ctx, number=""):
    last = next(iter(store.find("chat", limit=1)), None); top = next((r for x in context.talk()["things"][:1] if (r := context.record(x))), None); mine = S.body(top) if top and top["id"] not in [x.get("id") for x in (last or {}).get("things") or []][:1] else ""
    n = next(iter(NUM.findall(number)), None) or next((x for x in NUM.findall(mine) if "$" in x), None) or next((x for x in NUM.findall((last or {}).get("say", "")) if "$" in x), None) or next(iter(NUM.findall((last or {}).get("say", ""))), None) or next(iter(NUM.findall(S.body(top) if top else "")), None)
    if not n: raise Refused("Which number? The last answer has none.", "bad_input")
    things = [r for x in [*context.talk()["things"], *((last or {}).get("things") or [])] if (r := context.record(x))]; things = list({r["id"]: r for r in things}.values()); near, v = [], val(n); S.index(); files = [r for r in store.find("file", limit=5000, indexed=True) if str(r.get("path", "")).endswith(".csv") and not S.hidden(r)]
    for r in things + files + [store.get(h["id"]) for h in S.search(re.sub(r"[$,%]", "", n), limit=8)[0]]:
        for i, l in enumerate(S.body(r).split("\n"), 1):
            if v in [val(x) for x in NUM.findall(l)] and not any(x["id"] == r["id"] for x in near): near.append({"id": r["id"], "kind": r["kind"], "title": missions.name(r), "path": r.get("path"), "line": i, "text": l.strip()[:200], "client": r["client"]})
        if str(r.get("path", "")).endswith(".csv"):
            C = cells(r["text"])
            for k, c in C.items():
                if c.startswith("=") and (w := worked(c, C))[0] is not None and abs(w[0] - v) < .005: return {"say": f"{n} is worked out in {r['title']}, cell {k}: {c[1:]} = " + " and ".join(f"{x} ({C.get(x, '')})" for x in w[1][:6]) + ".", "items": [{"id": r["id"], "kind": "file", "title": r["title"], "path": r["path"], "cell": k, "text": c}], "formula": c, "inputs": {x: C.get(x) for x in w[1]}}
    near.sort(key=lambda x: (x["kind"] != "file", x["kind"] in ("brief", "draft", "chat")))             # a file or a call is a source; a text made here only repeats it
    if near: x = near[0]; return {"say": f"{n} is in {x['title']}, line {x['line']}: \"{x['text']}\".", "items": near[:6], "line": x["line"], "text": x["text"]}
    from itertools import combinations
    pool = [(val(x), x, r) for r in things for x in NUM.findall(S.body(r)) if "$" in x][:14]; c = next((c for k in (2, 3, 4) for c in combinations(pool, k) if abs(sum(a for a, _, _ in c) - v) < .005), None)
    if c: return {"say": f"{n} is not written anywhere as it is; it is the sum of {' and '.join(x for _, x, _ in c)}.", "items": [c[0][2]], "formula": " + ".join(x for _, x, _ in c)}
    return {"say": f"I cannot find {n} in the records behind that answer. Do not rely on it until it has a source.", "items": [], "found": False}


@tool("claim_check", "Check a claim against the original", R, "read", {"claim": T, "source": T}, hear=[r"^check (?:this|that|the) (?:claim|statement|sentence) against (?:the |its )?(?P<source>.+?)[.?]?$", r"^(?:check|is it true)(?: this| that)?:? (?P<claim>.+?) against (?P<source>.+?)[.?]?$"])
def claim_check(ctx, claim="", source=""):
    top = next((r for x in context.talk()["things"][:1] if (r := context.record(x))), None) if not claim else None; top = top if top and top["kind"] in ("draft", "brief", "note", "message") else None
    claim = claim or (S.body(top).strip()[:600] if top else "") or next((c["say"] for c in store.find("chat", limit=5) if c["say"]), "")
    if not claim: raise Refused("Which claim? Paste it.", "which", slot="claim", want="text")
    S.index(True); plain_ = re.fullmatch(r"originals?|source|document|file|record|", source.strip(), re.I)
    if top and plain_:                                                  # the claim is a text of ours: its original is what it was made from, else the best real source about it
        o = [x for x in [store.get(top["source"] or ""), *store.linked(top["id"])] if x and x["kind"] in ("file", "call", "thread", "decision")] or [store.get(h["id"]) for h in S.search(re.sub(r"[$\d.,%]+", " ", claim)[:200], kind=("file", "call", "thread", "decision"), client=top["client"] or None, limit=3)[0]]
        if not o: return {"say": "I found no original that speaks about that. The claim has no support here.", "verdict": "no evidence", "items": [top]}
        r = o[0]
    else: r = target("" if plain_ else source)
    r = store.get(r["id"]); P = lambda t, c=claim: S.passage({"text": t}, [[w, *(S.group(w) - {w})] for w in S.terms(re.sub(r"[$\d.,%]+", " ", c))]); now = P(S.body(r)); N = nums(claim); there = nums(now[0]); words_ = max(1, len(S.terms(re.sub(r"[$\d.,%]+", " ", claim)))); base = {"id": r["id"], "kind": r["kind"], "title": missions.name(r), "line": now[1], "text": now[0]}
    if now[2] < .4 * words_ and not (N and N & there): return {"say": f"{missions.name(r)} says nothing about that. The claim has no support there.", "verdict": "no evidence", "items": [base]}
    if not N or N <= there: return {"say": f"It holds: {missions.name(r)}, line {now[1]}, says \"{now[0]}\".", "verdict": "supported", "items": [base]}
    for h in reversed(store.history(r["id"])):
        o = P(S.body(h["data"]))
        if N <= nums(o[0]): return {"say": f"It was true until the original changed. Before: \"{o[0]}\". Now: \"{now[0]}\".", "verdict": "outdated", "items": [base], "before": o[0], "rev": h["rev"]}
    return {"say": f"It does not hold: {missions.name(r)}, line {now[1]}, says \"{now[0]}\".", "verdict": "conflict", "items": [base]}


@tool("search_fresh", "Why a file is missing from the search, and read the folders again", R, "write", {"what": T}, hear=[r"^(?:check |tell me )?why (?:is )?(?:a|the|my) (?:new )?(?P<what>file|document|.+?) (?:is )?(?:missing|not (?:there|found|in the search))(?: .*)?[.?]?$", r"^(?:refresh|update|rebuild) the (?:search|index)[.!]?$"])
def search_fresh(ctx, what=""):
    was = store.meta("indexed"); R_ = tools_mac.roots()
    if not R_: raise Refused("No folder is approved yet, so I read no files. Say: approve the folder, and its name.", "not_ready")
    more = [r.name for r in R_ if was and str(r) not in was["folders"]]; c = S.index(True); new = [r for r in store.find("file", limit=c["new"] + 1, indexed=True)][:c["new"]] if c["new"] else []; when_ = store.nice(dt.datetime.fromtimestamp(was["at"]), "%b %d, %I:%M %p") if was else "never"
    return {"say": f"I last read the folders {when_}" + (f", before {', '.join(more)} was approved" if more else "") + f". I just read them again: {_n(c['files'], 'file')}, {c['new']} new or changed" + (f": {', '.join(r['title'] for r in new[:4])}" if new else "") + "." + ("" if c["whole"] else f" There are more than {S.CAP} files, so some are left out: approve a smaller folder."), "items": new, "last": was and was["at"], "now": c["at"], "folders": [str(r) for r in R_]}


@tool("search_clean", "Take results of disconnected mailboxes and closed folders out of every search", R, "write", {}, hear=[r"^remove (?:the )?(?:disconnected|closed|old) (?:mailbox|mail|folder|account) results?[.!]?$"])
def search_clean(ctx):
    gone = S.off(); bad = {r["id"] for r in [*store.find("thread", limit=20000), *store.find("file", limit=20000)] if S.hidden(r, gone)}; n = 0
    for w in store.find("saved_search", limit=200):
        if hit := set(w["seen"]) & bad: n += len(hit); store.put("saved_search", {"seen": [i for i in w["seen"] if i not in bad]}, id=w["id"], keep=False)
    past([{**s, "ids": [i for i in s["ids"] if i not in bad]} for s in past()]); t = context.talk(); context.keep(things=[x for x in t["things"] if x.get("id") not in bad], lists=[[x for x in L if x.get("id") not in bad] for L in t["lists"]])
    for i in bad: store.unlist(i)
    return {"say": f"{_n(len(bad), 'result')} of disconnected places no longer show{'s' * (len(bad) == 1)} up, also not in saved searches." if bad else "Nothing from a disconnected place is left in the search.", "removed": len(bad), "saved": n}


@tool("search_export", "Save the results as a research packet: links, excerpts, days", R, "write", {"title": T}, hear=[r"^(?:save|export|keep) (?:these|those|the|my) (?:results|findings|hits) as (?:a |an )?(?P<title>.+?)[.!]?$"])
def search_export(ctx, title="research packet"):
    s = next(iter(past()), None)
    if not s: raise Refused("Search for something first.", "bad_input")
    H, notes, g = run({**s["f"], **s["only"]}, note=False); all_ = [r for i in s["ids"] if (r := store.get(i))]; ok = [h for h in H if not (store.get(h["id"]) or {}).get("restricted")]; no = [r for r in all_ if S.hidden(r)]; now = dt.datetime.now()
    text = "\n".join([f"# {title[0].upper() + title[1:]}: {s['say'].rstrip('.')}", f"Saved {store.nice(now, '%A, %b %d %Y, %I:%M %p')}. {_n(len(ok), 'result')}." + (f" {_n(len(no), 'result')} left out because you may not share or open {'it' if len(no) == 1 else 'them'} here." if no else ""), ""] + [x for i, h in enumerate(ok, 1) for x in (f"## {i}. {h['title']}", f"- Where: {h['source']}" + (f", line {h['line']}" if h["line"] else ""), f"- From: {h['day']}" + (f" ({h['status']})" if h["status"] else ""), f"> {h['text']}" if h["text"] else "", "")] + notes)
    f = store.home() / "exports"; f.mkdir(exist_ok=True); p = store.free(f / f"{re.sub(r'[^a-z0-9]+', '-', (title + ' ' + s['say']).lower()).strip('-')[:60]} {now:%Y-%m-%d %H%M}.md"); p.write_text(text, encoding="utf-8")
    d = store.put("file", {"title": p.name, "path": str(p), "made_here": True}, key=str(p), by=ctx["agent"], source="search"); return {"say": f"Saved: {p.name}, {_n(len(ok), 'result')}" + (f", {len(no)} left out" if no else "") + "." + "".join(f" {x}" for x in notes if "private" in x), "path": str(p), "record": d, "text": text, "left_out": [missions.name(r) if not r.get("restricted") else "a private item" for r in no]}
