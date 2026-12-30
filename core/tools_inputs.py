"""The inputs of a routine he showed once (X10): other names for them, a rule for each, a look before it runs, and the same steps for another client without anything of the first one in it.
What says who the first client is (names, address, phone, page, projects, records, files) is replaced by the new client's own; where the new client has none, the input is left empty and asked for. build() is the one
place that does this: "use this routine for ..." (tools_learn.py) and "run ... for ..." (tools_missions.py) both go through it, and leaks() looks over the result once more before anything starts."""
import datetime as dt, json, pathlib, re
from . import context, missions, planner, plans, store, tools
from .context import one
from .tools import Refused, tool

T = {"type": "string"}; ME = "Missions and memory"; HOLE = re.compile(r"\{(\w+)\}"); n_ = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
OWN = ("email", "phone", "website", "site", "domain", "address", "handle", "instagram"); PUBLIC = re.compile(r"@?(?:gmail|outlook|hotmail|yahoo|icloud|me|aol|proton\w*)\.\w+$", re.I); FILES = ("path", "file", "asset", "files", "attach", "folder")
ANYNAME = {"The", "And", "Company", "Studio", "Group", "Services", "Service", "Shop", "Store", "Dental", "Design", "Bikes", "Repair", "Repairs"}


# ------------------------------------------------------------------ who a routine was shown with, and what says so
def walk(v, f): return f(v) if isinstance(v, str) else [walk(x, f) for x in v] if isinstance(v, list) else {k: walk(x, f) for k, x in v.items()} if isinstance(v, dict) else v
def texts(v): out = []; walk(v, out.append); return out
def rec(v): return store.get(v) if isinstance(v, str) and missions.ID.fullmatch(v) else None
def clients_in(v):
    """the clients some values speak of: by the records in them, by a full name or a company"""
    L = texts(v); ids = [r["client"] for x in L if (r := rec(x)) and r["client"]]; t = " \n".join(x for x in L if not rec(x))
    return ids + [c["client"] for c in store.find("contact", scope="real", limit=5000) if c["client"] and any(w and len(str(w)) > 2 and re.search(rf"(?<!\w){re.escape(str(w))}(?!\w)", t, re.I) for w in (c.get("name"), c.get("company")))]
def origin(src):
    """the client a routine or a plan was made with, "" when there is none in it"""
    p = store.get(src.get("project") or ""); L = src.get("client") or src.get("shown") or next(iter(clients_in([[s["args"] for s in src["steps"]], src.get("params") or {}])), "")
    return L or (p["client"] if p else "")
def marks(client, more=()):
    """{what says who this client is: which field it is}, the longest first"""
    if not client: return {}
    M = {}; people = store.find("contact", client=client, limit=50)
    for x in [*people, *store.find("company", client=client, limit=5)]:
        for k in ("name", "company", *OWN):
            if isinstance(x.get(k), str) and len(x[k].strip()) > 2: M.setdefault(x[k].strip(), "company" if k == "name" and x["kind"] == "company" else k)
        if "@" in str(x.get("email")) and not PUBLIC.search(x["email"]): M.setdefault(x["email"].split("@")[1], "website")
    for x in people:
        if len(f := str(x.get("name") or "").split(" ")[0]) > 2 and f != x.get("name"): M.setdefault(f, "first")
    for f in store.find("file", client=client, limit=500, indexed=True): M.setdefault(str(f.get("title") or "") or "-", "file")
    for p in store.find("project", client=client, limit=20):
        M.setdefault(p["title"], "project")
        if p.get("folder") and (d := pathlib.Path(p["folder"])).is_dir(): [M.setdefault(f.name, "file") for f in sorted(d.iterdir())[:500] if f.is_file()]
    for f in more: M.setdefault(f, "file")
    M.pop("-", None); M = {w: k for w, k in M.items() if k != "file" or "." in w}; return dict(sorted(M.items(), key=lambda x: -len(x[0])))
def has(w, k, t): return re.search(rf"(?<!\w){re.escape(w)}(?!\w)", t, 0 if k == "first" else re.I)
def leaks(v, old, new="", extra=(), M=None):
    """what in these values still belongs to the first client -> [words]"""
    if not old: return []
    M, mine = M or marks(old), {w.lower() for w in marks(new)} if new else set(); mine |= {str(x).lower() for x in extra if x}; own = " ".join(mine); out = []
    for t in texts(v):
        if (r := rec(t)): out += [missions.name(r)] if r["client"] == old and old != new else []; continue
        t = re.sub("|".join(re.escape(x) for x in sorted(mine, key=len, reverse=True)) or r"(?!)", " ", t, flags=re.I); out += [w for w, k in M.items() if w.lower() not in mine and has(w, k, t)]
        out += [w for c, k in M.items() if k == "company" for w in re.findall(r"\b[A-Z][\w']{3,}", c) if w not in ANYNAME and w.lower() not in own and re.search(rf"\b{re.escape(w)}\b", t)]
    return list(dict.fromkeys(out))


def of(c, k):
    """the new client's own word for a field of the first one"""
    n = str(c.get("name") or ""); p = next((p["title"] for p in store.find("project", client=c["client"], limit=20) if p.get("status", "active") == "active"), "") if c["client"] else ""
    return {"name": n, "first": n.split(" ")[0], "company": c.get("company") or n, "project": p, "website": c.get("website") or c.get("site") or c.get("domain") or (c["email"].split("@")[1] if "@" in str(c.get("email")) and not PUBLIC.search(c["email"]) else "")}.get(k) if k in ("name", "first", "company", "project", "website") else str(c.get(k) or "")
def swap(t, M, c):
    """a text with the first client's words replaced -> (text, [fields the new client has nothing for])"""
    miss, put = [], []
    for w, k in M.items():
        if not has(w, k, t): continue
        n = of(c, k) if k != "file" else ""
        if not n: miss.append(k); continue
        put.append(n); t = re.sub(rf"(?<!\w){re.escape(w)}(?!\w)", f"\x00{len(put) - 1}\x00", t, flags=0 if k == "first" else re.I)                       # behind a mark, so a new name is never replaced a second time
    return re.sub(r"\x00(\d+)\x00", lambda m: put[int(m[1])], t), miss
def build(src, c):
    """the same steps for client c -> {"steps", "params", "gaps", "changed", "title", "goal", "project", "old"}"""
    old, new = origin(src), c["client"]; P0 = src.get("params") or {}; M = marks(old, [pathlib.PurePath(v).name for s in src["steps"] for k, v in s["args"].items() if k in FILES for v in texts(plans.filled([{**s, "args": {k: v}}], P0)[0]["args"])]) if old and old != new else {}; S, P, gaps, changed = plans.fresh(src["steps"])[0], {}, [], []; proj = next((p for p in store.find("project", client=new, limit=20) if p.get("status", "active") == "active"), None) if new else None; mine = [c.get("name"), c.get("company"), proj and proj["title"]]
    def turn(k, v):
        """-> (the value for the new client, what is missing)"""
        r = rec(v)
        if r and r["kind"] == "contact" and r["client"] == old and old: return c["id"], ""
        if r and r["client"] and r["client"] != new and old:
            if r["kind"] in ("file", "asset", "draft"): return "", r["kind"]
            n = proj if r["kind"] == "project" else next(iter(store.find(r["kind"], client=new, scope="real", limit=1)), None); return (n["id"], "") if n else ("", {"site": "website", "thread": "conversation"}.get(r["kind"], r["kind"]))
        if isinstance(v, list): L = [turn(k, x) for x in v]; bad = next((m for _, m in L if m), ""); return [x for x, m in L if not m], bad
        if isinstance(v, dict): L = {q: turn(q, x) for q, x in v.items()}; return {q: x for q, (x, m) in L.items() if not m}, next((m for _, m in L.values() if m), "")
        if not isinstance(v, str) or not old or r: return v, ""
        if k in FILES or re.match(r"(?:/|~/|[A-Za-z]:[\\/])", v): return "", "file"
        if v == old: return new, ""
        t, miss = swap(v, M, c)
        if miss: return "", {"file": "file", "email": "address", "first": "name"}.get(miss[0], miss[0])
        return ("", "words") if leaks(t, old, new, mine, M) else (t, "")
    for i, s in enumerate(S):
        for k, v in list(s["args"].items()):
            h = HOLE.fullmatch(v) if isinstance(v, str) else None; name = h[1] if h and h[1] in P0 else ""
            if h and not name or isinstance(v, str) and v.startswith("$"): continue
            val = P0[name] if name else v
            if name in P: continue
            n, miss = turn(k, val)
            if not name and n == val and not miss: continue
            key = name or (k if k not in P and k not in P0 else f"{k}_{i + 1}"); s["args"][k] = "{" + key + "}"; P[key] = n
            if miss: gaps.append({"input": key, "step": s["say"] or s["tool"], "what": miss, "need": k in (tools.TOOLS.get(s["tool"]) or {"need": []})["need"]})
            elif n != val: changed.append(key)
        t, miss = swap(s["say"], M, c); s["say"] = (tools.TOOLS.get(s["tool"]) or {"say": s["tool"]})["say"] if miss or leaks(t, old, new, mine, M) else t
    for g in gaps:
        t = swap(g["step"], M, c); g["step"] = t[0] if not t[1] and not leaks(t[0], old, new, mine, M) else "that step"
    who = c.get("company") or c["name"]; t, miss = swap(src["title"], M, c); t = "Routine" if miss or leaks(t, old, new, mine, M) else t; P |= {k: v for k, v in P0.items() if k not in P and not leaks(v, old, new, mine, M)}
    return {"steps": S, "params": P, "gaps": gaps, "changed": changed, "title": t if who.lower() in t.lower() else f"{t} ({who})", "goal": t, "project": proj and proj["id"], "old": old, "who": who, "client": new, "mine": mine, "marks": M}
def clean(b):
    """the last look before it is kept or started: nothing of the first client in it, or it does not go on"""
    if L := leaks([b["title"], b["goal"], b["params"], [[s["args"], s["say"]] for s in b["steps"]]], b["old"], b["client"], b["mine"], b["marks"]): raise Refused(f"I stopped: something of the first client is still in it ({', '.join(L[:3])}). Say what should be there instead.", "denied")
    return b
def missing(b): return " ".join(f"{b['who']} has no {g['what']} here, so \"{g['step']}\" has no {g['input']}." if g["what"] != "words" else f"\"{g['step']}\" spoke of the first client in {g['input']}, so I left that empty." for g in b["gaps"][:3])


def target(text):
    """who or what he means after "for": (project, contact)"""
    p = [x for x in context.named(text, ("project",)) if (x.get("status") or "active") not in context.OVER]; c = context.named(text, ("contact",)); full = text.lower().strip(" .?!")
    if r := rec(text): return (r, None) if r["kind"] == "project" else (None, r)
    if len({x["client"] or x["id"] for x in c}) > 1 and not any(full in (str(x.get("name")).lower(), str(x.get("company")).lower()) for x in c) and not p: return None, one("contact", text, "project")
    c = next((x for x in c if full in (str(x.get("name")).lower(), str(x.get("company")).lower())), c[0] if c else None)
    if c and (not p or full in (str(c.get("name")).lower(), str(c.get("company")).lower())): return None, c
    return one("project", text), None
def person(p): return next(iter(store.find("contact", client=p["client"], limit=1)), None) if p["client"] else None


# ------------------------------------------------------------------ rules for what goes in
def number(v): m = re.fullmatch(r"\$?\s*(-?[\d,]*\.?\d+)\s*(?:dollars|percent|%|hours?|minutes?)?", str(v).strip()); return float(m[1].replace(",", "")) if m else None
def day(v):
    try: return dt.date.fromisoformat(str(v)[:10])
    except ValueError: return None
N = r"\$?([\d,]*\.?\d+)(?: dollars| percent)?"
RULES = [(r"(?:not be empty|be (?:there|given|filled in|set))", lambda m: {"must": "there"}), (r"be asked(?: (?:every|each) time)?", lambda m: {"must": "ask"}), (rf"(?:be )?(?:under|below|less than) {N}", lambda m: {"must": "under", "n": number(m[1])}), (rf"(?:be )?(?:at most|no more than|up to) {N}", lambda m: {"must": "most", "n": number(m[1])}),
         (rf"(?:be )?(?:over|above|more than) {N}", lambda m: {"must": "over", "n": number(m[1])}), (rf"(?:be )?(?:at least|no less than) {N}", lambda m: {"must": "least", "n": number(m[1])}), (rf"be between {N} and {N}", lambda m: {"must": "between", "n": number(m[1]), "to": number(m[2])}), (r"be a number", lambda m: {"must": "number"}), (r"be a (?:date|day)", lambda m: {"must": "day"}),
         (r"be an? (?:(?:e-?)?mail(?: address)?|address)", lambda m: {"must": "mail"}), (r"be (?:a |somebody |someone )?(?:person|contact|in my contacts|i know)(?: i know| in my contacts)?", lambda m: {"must": "contact"}), (r"be (?:one of|either) (.+)", lambda m: {"must": "one", "of": [x.strip(" .\"'") for x in re.split(r",\s*(?:or )?| or ", m[1]) if x.strip()]}),
         (r"(?:be )?(?:have )?(?:shorter than|at most|under|no more than) (\d+) (words|letters|characters)", lambda m: {"must": "short", "n": int(m[1]), "unit": "words" if m[2] == "words" else "letters"}), (r"(not )?(?:contain|include|say|mention) [\"']?(.+?)[\"']?", lambda m: {"must": "without" if m[1] else "with", "word": m[2]})]
def rule_of(text):
    t = text.strip(" .!"); r = next((f(m) for p, f in sorted(RULES, key=lambda x: "words" not in x[0]) if (m := re.fullmatch(p, t, re.I))), None)
    if not r: raise Refused("I do not know that rule. I can check: not empty, a number, under or over an amount, between two amounts, a date, a mail address, somebody I know, one of a few words, how many words, contains a word, or ask me every time.", "bad_input")
    return {**r, "words": "be asked every time" if r["must"] == "ask" else t}
def broken(v, r):
    """does this value break the rule? Then why, in words"""
    k = r["must"]; x = number(v); say = f"must {r['words']}"
    if v in (None, "", [], {}): return "is empty" if k != "ask" else "is asked every time"
    ok = {"there": True, "ask": True, "under": x is not None and x < r.get("n", 0), "most": x is not None and x <= r.get("n", 0), "over": x is not None and x > r.get("n", 0), "least": x is not None and x >= r.get("n", 0), "between": x is not None and r.get("n", 0) <= x <= r.get("to", 0), "number": x is not None, "day": bool(day(v)), "mail": bool(re.fullmatch(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", str(v).strip())),
          "one": str(v).strip().lower() in [o.lower() for o in r.get("of", [])], "short": len(str(v).split() if r.get("unit") == "words" else str(v)) <= r.get("n", 0) if k == "short" else True, "with": str(r.get("word")).lower() in str(v).lower(), "without": str(r.get("word")).lower() not in str(v).lower()}
    good = bool(context.named(str(v), ("contact",)) or rec(v)) if k == "contact" else ok[k]; return "" if good else f"{say}, and \"{str(v)[:60]}\" does not"
def check(r, P, given=()):
    """the inputs that break a rule -> [{"input", "why", "value"}]"""
    out = []
    for k, L in (r.get("rules") or {}).items():
        for x in L:
            v = "" if x["must"] == "ask" and k not in given else P.get(k)
            if w := broken(v, x): out.append({"input": k, "why": w, "value": P.get(k)}); break
    return out
def typed(S, P):
    """a spoken "300" for an input that a tool wants as a number"""
    P = dict(P)
    for s in S:
        for a, v in s["args"].items():
            if isinstance(v, str) and (h := HOLE.fullmatch(v)) and isinstance(P.get(h[1]), str) and (ty := (tools.TOOLS.get(s["tool"]) or {"params": {}})["params"].get(a, {}).get("type")) in ("integer", "number") and (x := number(P[h[1]])) is not None: P[h[1]] = int(x) if ty == "integer" else x
    return P
def heard(text, keys):
    """"guest = Noah and budget is 300" -> {"guest": "Noah", "budget": "300"}"""
    if not text: return {}
    K = "|".join(re.escape(k).replace("_", "[ _]") for k in sorted(keys, key=len, reverse=True)) or "(?!)"; out = {re.sub(r"\s", "_", m[1].lower()): m[2].strip(" \"'.") for m in re.finditer(rf"(?:^|,\s*|\band\s+|\bwith\s+)(?:the |a )?({K})\s*(?:=|:|\bis\b|\bas\b|\bset to\b)?\s*(.+?)(?=(?:,\s*(?:and )?|\s+and\s+)(?:the |a )?(?:{K})\b|$)", text.strip(), re.I)}
    if not out: raise Refused(f"I did not understand \"{text[:80]}\". It has these inputs: {', '.join(keys) or 'none'}. Say it like: {next(iter(keys), 'title')} = something.", "bad_input")
    return out
def ready(r, project="", given=None):
    """a routine with everything filled in for this run -> (steps, inputs, project, what was built for another client or None, broken rules)"""
    P0, given = r["params"], given or {}
    if bad := [k for k in given if k not in P0]: raise Refused(f"{r['title']} has no input called {bad[0]}. It has: {', '.join(P0) or 'none'}.", "bad_input")
    p, c = target(project) if project else (store.get(r.get("project") or "") if r.get("project") else None, None); c = c or (person(p) if p and project else None); b = None
    if c and project and (old := origin(r)) and c["client"] != old: b = build(r, c); p = p or store.get(b["project"] or "")
    elif c and project and not p: p = next((x for x in store.find("project", client=c["client"], limit=20) if c["client"] and x.get("status", "active") == "active"), None)
    P = {**(b["params"] if b else P0), **given}
    if p and "project" in P and "project" not in given: P["project"] = p["id"]
    if p and "client" in P and "client" not in given: P["client"] = p["client"]
    S = b["steps"] if b else r["steps"]
    if b: b["params"] = P; b["gaps"] = [g for g in b["gaps"] if g["input"] not in given]; clean({**b, "steps": S})
    return S, typed(S, P), p, b, check(r, P, given)


# ------------------------------------------------------------------ what he says about it
def the(what): return one("routine", re.sub(r"\s*\broutine$", "", what.strip(), flags=re.I), "what") if what and not re.fullmatch(r"(?:the |this |that |my |it\b)?\s*(?:routine)?", what.strip(), re.I) else last()
def last():
    r = next((x for y in context.talk()["things"] if (x := context.record(y)) and x["kind"] == "routine"), None) or next(iter(store.find("routine", limit=1)), None)
    if not r: raise Refused("There is no routine yet. Say: teach JARVIS my welcome routine.", "bad_input")
    return r
def the_input(r, name):
    k = re.sub(r"\W+", "_", name.strip().lower()).strip("_"); P = r.get("params") or {}
    if k in P: return k
    raise Refused(f"{r['title']} has no input called {name}. It has: {', '.join(P) or 'none'}.", "bad_input")
def show(r, k, v): x = rec(v); return f"{k}: " + ("asked each time" if k in (r.get("hidden") or []) or any(q["must"] == "ask" for q in (r.get("rules") or {}).get(k, [])) else missions.name(x) if x else str(v)[:80] if v not in (None, "", []) else "empty")
IN = r"(?:(?:in|of|for) (?:the |my )?(?P<what>[\w' -]+?)(?: routine)?)"


@tool("routine_inputs", "The inputs of a routine: what each is now, where it is used, and its rule", ME, "read", {"what": T}, hear=[r"^(?:show|list|what are)(?: me)? the inputs(?: of (?:the |my )?(?P<what>.+?)(?: routine)?)?$", r"^what can i change in (?:the |my |this )?(?P<what>.*?) ?routine$", r"^(?:what (?:did|have) you (?:record(?:ed)?|see|seen)|what did i show you)(?: so far)?$"])
def routine_inputs(ctx, what=""):
    if (t := store.meta("teach")) and not what: return {"say": f"I am watching {t['name']}{' (paused)' if t.get('paused') else ''}: " + ("; ".join(f"{i}. {s['say']}" for i, s in enumerate(t["steps"], 1)) or "nothing yet") + ". Only what you have me do is kept, nothing from your windows.", "steps": t["steps"], "watching": True}
    r = the(what); P = r.get("params") or {}; use = lambda k: [i for i, s in enumerate(r["steps"], 1) if any("{" + k + "}" in t for t in texts(s["args"]))]
    L = [{"input": k, "value": v, "steps": use(k), "rules": [x["words"] for x in (r.get("rules") or {}).get(k, [])]} for k, v in P.items()]
    return {"say": f"{r['title']}, {n_(len(r['steps']), 'step')}. " + ("; ".join(show(r, x["input"], x["value"]) + (f" (step {', '.join(map(str, x['steps']))})" if x["steps"] else "") + (f", must {' and '.join(x['rules'])}" if x["rules"] else "") for x in L) + "." if L else "It has no inputs: every run is the same."), "inputs": L, "routine": r, "items": [r]}


@tool("routine_input", "Give an input of a routine another name, or a rule that is checked before it runs", ME, "write", {"input": T, "what": T, "to": {"type": "string", "maxLength": 40}, "rule": T}, need=["input"], hear=[rf"^rename (?:the )?input (?P<input>[\w ]+?)(?: {IN})? to (?P<to>[\w ]+)$", r"^in (?:the |my )?(?P<what>[\w' -]+?) routine,? (?:please )?(?:rename|call) (?:the )?(?:input )?(?P<input>[\w ]+?) (?:to )?(?P<to>\w+)$",
      rf"^the input (?P<input>[\w ]+?)(?: {IN})? must (?P<rule>.+)$", r"^in (?:the |my )?(?P<what>[\w' -]+?) routine,? (?:the )?(?:input )?(?P<input>[\w ]+?) must (?P<rule>.+)$", rf"^ask me for (?:the )?(?P<input>[\w ]+?) (?P<rule>every time|each time)(?: {IN})?$"])
def routine_input(ctx, input, what="", to="", rule=""):
    r = the(what); k = the_input(r, input); P, R = dict(r["params"]), dict(r.get("rules") or {})
    if to:
        n = re.sub(r"\W+", "_", to.strip().lower()).strip("_")
        if not re.fullmatch(r"[a-z]\w{0,30}", n) or n in P or n in [s["id"] for s in r["steps"]]: raise Refused(f"{to} is taken already or cannot be a name. Say one other word.", "bad_input")
        S = [{**s, "args": walk(s["args"], lambda v: v.replace("{" + k + "}", "{" + n + "}"))} for s in r["steps"]]; r = store.put("routine", {"steps": S, "params": {n if q == k else q: v for q, v in P.items()}, "rules": {n if q == k else q: v for q, v in R.items()}, "hidden": [n if h == k else h for h in r.get("hidden") or []]}, id=r["id"], by="owner")
        return {"say": f"{k} is called {n} now in {r['title']}.", "routine": r}
    if not rule: return routine_inputs(ctx, r["id"])
    x = rule_of("be asked every time" if re.fullmatch(r"(?:every|each) time", rule.strip(), re.I) else rule); R[k] = [*[q for q in R.get(k, []) if q["must"] != x["must"]], x]; r = store.put("routine", {"rules": R}, id=r["id"], by="owner"); now = broken(P.get(k), x) if x["must"] != "ask" and P.get(k) not in (None, "") else ""
    return {"say": f"In {r['title']}, {k} must {x['words']}. I check it before the first step runs." + (f" What is in it now does not fit, so I ask at the next run." if now else ""), "routine": r}


@tool("routine_less", "Leave a step out of a routine; the version before stays", ME, "write", {"step": {"type": "integer", "minimum": 1}, "what": T}, need=["step"], hear=[r"^(?:leave out|remove|drop|take out) step (?P<step>\d+)(?: (?:of|from|in) (?:the |my )?(?P<what>.+?)(?: routine)?)?$"])
def routine_less(ctx, step, what=""):
    r = the(what); S = json.loads(json.dumps(r["steps"]))
    if step > len(S) or len(S) < 2: raise Refused(f"{r['title']} has {n_(len(S), 'step')}." if step > len(S) else "It has only that one step.", "bad_input")
    d = S.pop(step - 1); used = [s for s in S if any(f"${d['id']}" in t for t in texts(s["args"]))]
    if used: raise Refused(f"\"{used[0]['say']}\" needs what that step brings, so I cannot take it out alone.", "bad_input")
    for s in S: s["need"] = list(dict.fromkeys(x for n in s["need"] for x in (d["need"] if n == d["id"] else [n])))
    keep = {h for s in S for t in texts(s["args"]) for h in HOLE.findall(t)}; r = store.put("routine", {"steps": S, "params": {k: v for k, v in r["params"].items() if k in keep}, "hidden": [h for h in r.get("hidden") or [] if h in keep], "rules": {k: v for k, v in (r.get("rules") or {}).items() if k in keep}}, id=r["id"], by="owner")
    return {"say": f"Left out: {d['say']}. {r['title']} has {n_(len(S), 'step')} now.", "routine": r}


@tool("routine_preview", "Show a routine filled in for a client, step by step, without doing anything", ME, "read", {"what": T, "client": T, "values": T}, hear=[r"^(?:preview|show me|show) (?:the |my )?(?P<what>[\w' -]+?) routine(?: for (?:the )?(?P<client>(?!me\b)[\w&' ]+?))?(?: with (?P<values>\w.+))?$"])
def routine_preview(ctx, what="", client="", values=""):
    r = the(what); S, P, p, b, bad = ready(r, client, heard(values, r["params"])); F = plans.filled(S, P); L = []
    for i, s in enumerate(F, 1): t = tools.TOOLS.get(s["tool"]); A = {k: missions.name(x) if (x := rec(v)) else v for k, v in s["args"].items() if not str(v).startswith("$")}; L.append({"n": i, "say": s["say"] or (t or {}).get("say") or s["tool"], "tool": s["tool"], "with": A, "asks": bool(t and t["level"] == "ask"), "empty": [k for k, v in S[i - 1]["args"].items() if k not in s["args"]]})
    return {"say": f"{b['title'] if b else r['title']}: " + "; ".join(f"{x['n']}. {x['say']}" + (f" ({', '.join(f'{k}: {str(v)[:60]}' for k, v in x['with'].items())})" if x["with"] else "") + (", asks for your yes" if x["asks"] else "") for x in L) + "." + (f" {missing(b)}" if b and b["gaps"] else "") + (" " + " ".join(f"{x['input']} {x['why']}." for x in bad) if bad else "") + (f" Nothing of the first client is in it." if b else "") + " Nothing was done.", "plan": L, "params": P, "gaps": b["gaps"] if b else [], "broken": bad, "routine": r}


@tool("teach_pause", "Stop watching for a moment, or go on", ME, "write", {"on": {"type": "boolean"}}, hear=[r"^(?:pause (?:watching|the teaching)|do(?: not|n't) watch this|look away(?: for a moment)?)$"])
def teach_pause(ctx, on=True):
    t = store.meta("teach")
    if not t: raise Refused("I am not watching right now.", "bad_input")
    store.meta("teach", {**t, "paused": bool(on), "at": t["at"] if on else max(t["at"], 0)}); return {"say": "I am not watching now. Say: watch again." if on else f"I am watching again: {t['name']}, {n_(len(t['steps']), 'step')} so far.", "watching": not on}
@tool("teach_again", "Go on watching after a pause", ME, "write", {}, hear=[r"^(?:watch again|go on watching|continue (?:watching|the teaching))$"])
def teach_again(ctx): return teach_pause(ctx, False)
