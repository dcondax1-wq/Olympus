"""Real talk: a short sentence that only makes sense after the one before. "and tomorrow?", "no, the other one", "do that again but for Maya", "when is it due?", "shorter", "why".

meant(agent, text) says what it means, without asking an AI: ("say", the whole sentence he would have said) | ("run", tool, args) | ("ai", a question that carries its own context) | None (it is a sentence of its own).
What was said before is kept in the talk memory (core/context.py): "turns" = the last sentences as they were meant, with what each did, said and held. After half an hour a short sentence starts afresh."""
import datetime as dt, re, time
from . import aloud, context, missions, search, store, tools, when as clock
from .tools import Refused, tool

ME, T = "Missions and memory", {"type": "string", "maxLength": 1500}
WD = "monday tuesday wednesday thursday friday saturday sunday".split()
DAY = rf"(?:the )?day after tomorrow|(?:the )?(?:day after|next day|day before)(?: that)?|today|tonight|tomorrow(?: morning| afternoon| evening| night)?|yesterday|(?:on )?(?:this |next |last )?(?:{'|'.join(WD)})(?: morning| afternoon| evening)?|(?:this|next|last) (?:weekend|week|month|quarter|year)"
CLOCK = r"(?:at )?(?:noon|midnight|\d{1,2}(?::\d\d)? ?(?:am|pm|o'clock)|\d{1,2}:\d\d)"
LEAD = r"(?:(?:ok(?:ay)?|so|well|hmm|oh|now)[, ]+)*"
AND = re.compile(rf"^{LEAD}(?:and|what about|how about|and what about|and how about|same (?:thing )?(?:for|with|but)|(?:do |now )?the same (?:for|with|but)(?: for| with)?|(?:do|say|try|show) (?:that|it|this)(?: one)?(?: again)?,? (?:but )?(?:for|with|to)|(?:(?:do|say) (?:that|it) )?again,? (?:but )?(?:for|with)|back to|now|also|again|and again)[, ]+(?:again )?(?P<p>for |of |with |at |on |in |into |from |to |until |by |about )?(?P<x>.+?)(?: then| again| instead| too| as well)?$", re.I)
NO = re.compile(rf"^{LEAD}(?:(?:no|nope|not that(?: one)?|sorry|wait|actually|wrong)[,. ]+)+(?:i (?:mean|meant|said)[, ]+|make (?:it|that) |use |take )?(?P<x>.+?)(?: instead)?$|^i (?:mean|meant|said)[, ]+(?P<y>.+)$|^not (?P<not>[\w' -]{2,30}?), (?:but )?(?P<z>.+)$", re.I)
OTHER = re.compile(r"^(?:the )?other(?: one| two| person| maya)?$|^the other \w+$", re.I)
AGAIN = re.compile(r"^(?:(?:show|tell|give|read)(?: me)? )?(?:them |it |that |all of them |all of it |the whole list |the list |everything )?(?:again|once more|one more time)$|^(?:show(?: me)? )?(?:all of them|them all|the whole list|the list)(?: again)?$", re.I)
ONLY = re.compile(r"^(?:only|just|and only|and just|show only|show(?: me)? just)(?: show(?: me)?)?(?: the| those| my)?(?: ones?)?(?: (?:for|from|with|about|of|in|on))? (?P<x>(?!(?:tell|give|remind|call|write) ).+?)(?: ones?| tasks?| meetings?| files?)?$", re.I)
COUNT = re.compile(r"^(?:and )?how many(?: (?:is|are) (?:that|there|it|they|those|left)| \w+ (?:is|are) (?:that|there))?(?: in all| altogether)?$", re.I)
ONE = re.compile(rf"^{LEAD}(?:and )?(?:(?P<do>(?:show|tell|give|open|read|play|take)(?: me)?) (?:about )?|which (?:one |of them )?(?:is|was) )?(?:the )?(?P<nth>{'|'.join(context.NTH)}|last|next|newer|newest|latest|older|oldest)(?: one| two)?$", re.I)
ADD = re.compile(r"^(?:(?:and|also|plus|oh)[, ]+)+(?:(?:add |put )?(?:another|one)(?: more| one)?(?: task| note)? (?:to |for |about )|to )?(?P<x>.+?)(?: too| as well| also)?$|^another(?: one)? (?:to|for|about) (?P<y>.+)$", re.I)
SUM = re.compile(r"^(?:and |now |then )*(?P<op>plus|minus|times|divided by|add|subtract|take away|take off|multiply (?:that|it|this) by|multiplied by|divide (?:that|it|this) by|double(?: (?:that|it))?|half(?: of)?(?: (?:that|it))?|halve (?:that|it))(?: (?P<n>[$€£]?[\d.,]+ ?%?)(?: (?:to|from) (?:that|it))?)?$", re.I)
FIELD = [("with", r"who(?:'s| is| else is|'s all)? (?:in|on|at|coming to|part of) (?:it|that|there)|who(?:'s| is) (?:it with|coming|there)|with who(?:m)?"), ("where", r"where(?:'s| is| was) (?:it|that)(?: at)?|where|which (?:folder|place|room)"), ("long", r"(?:for )?how long(?: (?:is|does|will|was) (?:it|that)(?: take| last| go| be)?)?"), ("end", r"(?:when|what time) (?:does|will|is) (?:it|that) (?:end|over|finish|done)|until when"),
         ("when", r"(?!what day is it$)(?:when|what day)(?: (?:is|does|was|will) (?:it|that)(?: (?:due|start|begin|be|on|happening|changed|made))?)?|what time(?: (?:does|will|is) (?:it|that) (?:start|begin|be|due|on))?"), ("due", r"(?:what(?:'s| is) )?the (?:due date|deadline)"), ("phone", r"(?:what(?:'s| is) )?(?:his|her|their|the) (?:(?:phone|cell|mobile)(?: number)?|number)"), ("email", r"(?:what(?:'s| is) )?(?:his|her|their|the) (?:e-?mail(?: address)?|address)"),
         ("company", r"(?:what(?:'s| is) )?(?:his|her|their|the) (?:company|business|firm)|(?:where|who) (?:does|do) (?:he|she|they) work(?: for)?"), ("client", r"(?:who|which client|what client)(?:'s| is) (?:it|that) for|whose is (?:it|that)|for who(?:m)?|which client"), ("why", r"why is (?:it|that) (?:there|on (?:the|my) list)|what(?:'s| is) (?:it|that) for"), ("status", r"is (?:it|that) (?:done|finished|open|ready|approved)(?: yet)?|(?:what(?:'s| is) )?(?:its|the) status"), ("what", r"what(?:'s| is) (?:it|that)(?: about)?|tell me (?:more )?about (?:it|that)")]
FIELDS = [(f, re.compile(rf"^{LEAD}(?:and )?(?:{p})$", re.I)) for f, p in FIELD]
STYLE = re.compile(rf"^{LEAD}(?:(?:make|say|write|put|do) (?:it|that|this)(?: again)? )?(?:(?:a )?(?:bit|little|lot)|much|even|still)? ?(?P<how>shorter|longer|friendlier|warmer|nicer|softer|firmer|clearer|simpler|kinder|more \w+|less \w+)(?: please| still)?$", re.I)
MORE = re.compile(r"^(?:and |ok(?:ay)? )?(?:(?:tell|give|show) me )?(?:more(?: (?:details?|about (?:it|that)))?|(?:the )?details|(?:all|the rest) of it|the whole (?:thing|answer)|everything|go on|what else|anything else|read (?:me )?(?:all|the rest) of it)$", re.I)
PLAIN = re.compile(r"^(?:(?:say (?:it|that) |explain (?:it|that) )?(?:in|with) (?:simple|plain|simpler|easy|easier|other|fewer|normal) (?:words|terms|english)|what do you mean(?: by (?:that|it))?|i (?:don'?t|do not) (?:get|understand)(?: (?:it|that|you))?|explain(?: (?:it|that))?(?: (?:simply|better|again))?|huh|like i(?:'m| am) (?:five|5|ten|10))$", re.I)
EXAMPLE = re.compile(r"^(?:(?:give|show|tell) me |like |and )?(?:an? |another |one more |a real )*example(?: (?:of|for) (?:it|that))?$|^(?:like|such as) what$|^for example$", re.I)
LANG = re.compile(r"^(?:(?:say|write|put) (?:it|that) |and |now )?in (?P<l>german|spanish|french|italian|portuguese|polish|dutch|greek|turkish|english|chinese|japanese|korean|arabic|russian|ukrainian|swedish|vietnamese|tagalog|hindi)$", re.I)
BACK = re.compile(r"^(?:no,? )?(?:go |let'?s go )?(?:back to |use |take |i (?:want|liked|like|prefer) )(?:the )?(?P<which>first|original|old|older|previous|last|earlier|longer|shorter|other) (?:one|version|draft|text)(?: (?:again|better|more))?$|^the (?P<which2>first|original|old|previous|earlier|longer|shorter) (?:one|version) was better$", re.I)
KEEP = re.compile(r"^(?:no|wait|oh)?[, ]*(?:(?:do )?keep (?:it|that|them)|(?:bring|put|get) (?:it|that|them) back|don'?t (?:delete|remove|cancel|do) (?:it|that|them)|leave (?:it|that) (?:there|in|on))(?: please)?$", re.I)
DROP = re.compile(r"^(?:please )?(?:(?P<c>cancel|scrap|forget)|delete|remove|drop|throw away|get rid of) (?:that|it|this|them)(?: (?:one|again|please|reminder|task))?$", re.I)
DID = re.compile(r"^what did you (?:just )?(?:do|change|add|save|make)(?: just now| right now| there)?$", re.I); FIRST = re.compile(r"^what (?:did i (?:ask|say|want)(?: (?:you|from you))? (?:first|at the (?:start|beginning)|before that|earlier)|was (?:my|the) (?:first|earlier) (?:question|one))$", re.I)
WHY = re.compile(r"^(?:and |but )?(?:why(?: (?:that|this|so|is that|did you (?:write|say|do|pick|choose|suggest) (?:that|it|this)(?: one)?))?|how come|who (?:told you|says)(?: (?:that|so))?|says who|where did you (?:get|read|see) (?:that|it)(?: from)?|are you sure(?: about (?:that|it))?|how sure are you|is that (?:true|right|sure))$", re.I)
PRONOUN = re.compile(r"\b(with|to|for|from|about|call|text|email|e-mail|message|tell|ask|see|meet) (him|her|them)\b(?! \w+'?s?\b(?<=mail|call|task|name|site|bill|card))", re.I)
n_ = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"; bare = lambda t: re.sub(r"[.!?,\s]+$", "", " ".join(str(t).replace("’", "'").split()))


# ---- what was said before
def turns(): return [t for t in context.talk().get("turns") or [] if time.time() - t["at"] < context.KEEP]
def note(text, out, did, things, turn=None):
    """after every answer: the sentence as it was meant, and what came out"""
    context.keep(turns=[{"q": store.clean(text)[:600], "did": did or ({"tool": out["did"], "args": {}} if out.get("did") else None), "say": store.clean(str(out.get("say") or ""))[:3000], "ok": bool(out.get("ok")), "ai": out.get("route") in ("claude", "gpt", "local"), "things": things[:12], "at": time.time(), **(turn or {})}, *turns()][:8])
def writes(t): return bool(t["did"]) and (tools.TOOLS.get(t["did"]["tool"]) or {}).get("level") in ("write", "ask")
def names():
    """people, companies and projects he may put in place of each other, longest name first: {words: what it is}"""
    N = {}
    for c in store.find("contact", limit=500):
        for x in (c.get("name"), c.get("company"), str(c.get("name") or "").split(" ")[0]): x and len(str(x)) > 2 and N.setdefault(str(x).lower(), c["id"])
    for p in store.find("project", limit=200):
        for x in (p.get("title"), p.get("alias")): x and len(str(x)) > 2 and N.setdefault(str(x).lower(), p["id"])
    return dict(sorted(N.items(), key=lambda x: -len(x[0])))
def spot(q, N): return next((m for x in N if (m := re.search(rf"(?<!\w){re.escape(x)}(?!\w)", q, re.I))), None)
def inside(a, name, b=""):
    """his sentence with the name of a thing in it. The name can be a stranger's words (an invitation, the sender of a mail), so it stays a name: what it says never adds or changes an order"""
    from . import planner
    way = lambda s: [h and h[0] for h in (tools.match(p) for p, _ in planner.commands(planner.plain(s)))]; want, W = way(f"{a}Zorvex{b}"), re.findall(r"[\w&'.-]+", name)
    return next((f"{a}{n}{b}" for n in (name, " ".join(W), " ".join(W[:3]), " ".join(W[:1])) if n and way(f"{a}{n}{b}") == want), None)
def ahead(old, x):
    """"the day after" that day, as words a tool reads"""
    if not re.search(r"day (?:after|before)|next day", x, re.I) or re.search("tomorrow", x, re.I) and "after" not in x.lower(): return x
    from .tools_core import when
    d = {"today": 0, "tonight": 0, "yesterday": -1}.get(old.lower()); a = dt.date.today() + dt.timedelta(d) if d is not None else (w.date() if (w := when("tomorrow" if "after" in old.lower() and "tomorrow" in old.lower() else old or "today")) else dt.date.today())
    if "tomorrow" in x.lower(): a = dt.date.today() + dt.timedelta(1)
    a += dt.timedelta(-1 if "before" in x.lower() else 1); n = (a - dt.date.today()).days
    return {0: "today", 1: "tomorrow", -1: "yesterday"}.get(n) or (WD[a.weekday()] if 1 < n < 7 else a.isoformat())


def swapped(q, x):
    """the sentence before with one thing changed: a day for a day, a time for a time, a name for a name, a number for a number; None when x is nothing of that kind"""
    x = bare(re.sub(r"^(?:for|of|with|at|on|in|to|from) (?=\S)", "", x, flags=re.I)); q = bare(q)
    if re.fullmatch(DAY, x, re.I):
        m = re.search(rf"\b(?:{DAY}|20\d\d-\d\d-\d\d)\b", q, re.I); new = ahead(m[0] if m else "today", x); new = re.sub(r"^on ", "", new, flags=re.I)
        return q[:m.start()] + ("on " if m[0].lower().startswith("on ") and new.lower().split()[0] in WD else "") + new + q[m.end():] if m else f"{q[:c.start()]}{new} {q[c.start():]}" if (c := re.search(rf"\bat (?:{CLOCK[8:]}|\d{{1,2}}\b)", q, re.I)) else f"{q} {'on ' if new.lower().split()[0] in WD else ''}{new}"
    if re.fullmatch(CLOCK, x, re.I): m = re.search(rf"\b{CLOCK}\b", q, re.I); return (q[:m.start()] + ("" if x.lower().startswith("at ") else "at ") + x + q[m.end():] if m else f"{q} at {re.sub('^at ', '', x)}")
    if m := re.fullmatch(r"([$€£]?)\d[\d,.]*( ?%)?", x): L = [o for o in re.finditer(r"[$€£]?\d[\d,.]*(?: ?%)?", q) if ("%" in o[0]) == bool(m[2])]; return q[:L[-1].start()] + x + q[L[-1].end():] if L else None
    N = names(); hit = next((n for n in N if n == re.sub(r"^the ", "", x.lower())), None)
    if hit: m = spot(q, N); return q[:m.start()] + x + q[m.end():] if m else f"{q} for {x}"
    return None


def filled(did, q, x, p=""):
    """the sentence before with x where the tool found its own word: "What time is it in Lisbon?" and "Tokyo"; only when the same tool still reads it that way"""
    if not did or len(x.split()) > 9 or re.match(r"(?:i|we|you|he|she|they|it|that|there|please|do|don't|let|never|not)\b(?! [\w' -]+'s\b)", x, re.I) and did["tool"] != "note_write": return None
    q = bare(q); V = [v for v in did["args"].values() if isinstance(v, str) and len(v) > 1 and re.search(rf"(?<!\w){re.escape(v)}(?!\w)", q, re.I)]; p = (p or "").strip().lower(); near = {"to": "(?:to|into|in|until)", "in": "(?:in|into|to)", "until": "(?:until|to|till)"}.get(p, p)
    if p: V = sorted(V, key=lambda v: not re.search(rf"\b{near} (?:my |the )?{re.escape(v)}(?!\w)", q, re.I))
    for v in V:
        s = re.sub(rf"(?<!\w){re.escape(v)}(?!\w)", lambda m: x, q, count=1, flags=re.I); h = tools.match(s)
        if h and h[0] == did["tool"] and h[1] != did["args"] and any(isinstance(y, str) and x.lower() in y.lower() for y in h[1].values()): return s
    return None


def other(t, L):
    """"the other one": of two things shown the one he does not mean yet; or the other person of the same first name -> (words for the sentence, record)"""
    N, now = names(), {x.get("id") for x in t["things"]} if len(t["things"]) == 1 else set(); m = spot(t["q"], N)
    if m and (c := store.get(N[m[0].lower()])) and c["kind"] == "contact":
        same = [x for x in store.find("contact", limit=500) if x["id"] != c["id"] and str(x.get("name")).split(" ")[0].lower() == str(c.get("name")).split(" ")[0].lower()]
        if " " in m[0] and len(same) == 1: return same[0]["name"], same[0]
        if len(same) > 1: context.which(str(c["name"]).split(" ")[0], same, "what")
    for x in L:
        rest = [y for y in x if y.get("id") not in now]
        if now and len(rest) < len(x) and rest:
            if len(rest) > 1: raise Refused(f"There are {len(rest)} others: {', '.join(y['title'] for y in rest[:-1])} or {rest[-1]['title']}?", "which", slot="what", choices=[{"id": y["id"], "kind": y["kind"], "title": y["title"]} for y in rest[:6] if y.get("id")])
            return rest[0]["title"], context.record(rest[0])
    return None


# ---- one thing, told in a sentence
def day(x, clock=True):
    try: a = dt.datetime.fromisoformat(str(x)); a = a.astimezone() if a.tzinfo or len(str(x)) > 10 else a
    except ValueError: return ""
    n = (a.date() - dt.date.today()).days; d = {0: "today", 1: "tomorrow", -1: "yesterday"}.get(n) or store.nice(a, "%A, %B %d"); return d + (store.nice(a, ", %I:%M %p") if clock and len(str(x)) > 10 else "")
def span(r):
    try: n = round((dt.datetime.fromisoformat(r["end"]) - dt.datetime.fromisoformat(r["start"])).total_seconds() / 60)
    except (KeyError, TypeError, ValueError): return ""
    return "the whole day" if n >= 1440 and len(r["start"]) == 10 else n_(n, "minute") if n < 60 or n % 30 else f"{n / 60:g} hour{'s' * (n != 60)}"
def facts(r):
    """what I know about one thing, field by field; a field that is not there is not made up"""
    k = r["kind"]; w = ", ".join(map(str, r.get("with") or [])); p = store.get(r.get("project") or ""); folder = str(r.get("path") or r.get("folder") or "").replace("\\", "/").split("/"); c = next((x for x in store.find("contact", client=r["client"], limit=5)), None) if r.get("client") else None
    return {"with": w, "where": r.get("place") or r.get("link") and "online" or (f"in {folder[-2]}" if len(folder) > 1 and k == "file" else ""), "long": span(r) if k == "event" else str(r.get("length") or ""), "end": day(r.get("end")) if k == "event" else "", "when": day(r.get("start") or r.get("due") or (dt.date.fromtimestamp(search.day(r)).isoformat() if k in ("call", "decision") else "") or ""), "due": day(r.get("due") or ""), "phone": r.get("phone") or "", "email": r.get("email") or "",
            "company": r.get("company") if k == "contact" else c and c.get("company") or "", "client": c and (c.get("company") or c.get("name")) or p and p["title"] or "", "why": r.get("why") or "", "status": str(r.get("status") or "")}
NOT = {"with": "Nobody else is written on it.", "where": "No place is written on it.", "long": "How long it takes is not written down.", "end": "No end is written on it.", "when": "No day is set for it yet.", "due": "It has no day yet.", "phone": "I have no phone number for them.", "email": "I have no address for them.", "company": "No company is written down.", "client": "It belongs to no client.", "why": "Nobody wrote down why.", "status": "It has no status."}
@tool("thing_tell", "Tell one thing out of the last answer: when it is, how long, where, with whom, a phone number", ME, "read", {"what": T, "field": {"type": "string", "enum": ["what", *NOT]}}, need=["what"])
def thing_tell(ctx, what, field="what"):
    r = context.one(None, what, "what", closed=True); F, name = facts(r), missions.name(r); v = F.get(field, "")
    if field == "what":
        if r["kind"] == "contact": say = "; ".join(x for x in (f"{name}: {F['company']}" if F["company"] else name, F["phone"], F["email"]) if x)
        else: say = f"{name}: " + (", ".join(x for x in (F["when"] if r["kind"] != "task" else f"due {F['due']}" if F["due"] else "no day set", F["long"], f"with {F['with']}" if F["with"] else "", F["where"], f"for {F['client']}" if F["client"] and r["kind"] != "event" else "", F["status"] if r["kind"] not in ("event", "file") and F["status"] not in ("", "open") else "") if x) or f"a {r['kind']}")
        say += "." + (f" {F['why'].rstrip('.')}." if F["why"] else "")
    elif not v: say = f"{name}: {NOT[field][0].lower() + NOT[field][1:]}" if field != "status" else f"{name} is open."
    else: say = {"with": f"With {v}.", "where": f"{v[0].upper() + v[1:]}.", "long": f"{v[0].upper() + v[1:]}.", "end": f"It ends {v}.", "when": f"{v[0].upper() + v[1:]}.", "due": f"{v[0].upper() + v[1:]}.", "status": f"{name} is {v}.", "client": f"For {v}."}.get(field, f"{v}.")
    return {"say": say, "field": field, "value": v, "record": {"id": r["id"], "kind": r["kind"], "title": name}}


def last_list(only=False):
    """the last answer that held more than one thing; only = the whole list, not the part of it he asked for last"""
    t, listed = context.talk(), next((x for x in turns() if len(x["things"]) > 1 or x["things"] and x["did"] and re.search(r"_(?:show|list)$", x["did"]["tool"])), None)
    if not only and listed: return listed["things"]
    if only and (x := next((x for x in turns() if len(x["things"]) > 1 and not x.get("only")), None)): return x["things"]
    return t["things"] if len(t["things"]) > 1 else next(iter(t["lists"]), [])
def focus(field):
    """the one thing "it" is, for this question -> an id, or None; two that fit are a question back"""
    kinds = {"phone": ("contact",), "email": ("contact",), "company": ("contact",), "with": ("event",), "end": ("event",), "long": ("event", "task"), "due": ("task", "draft", "project"), "where": ("event", "file")}.get(field)
    for L in [context.talk()["things"], *[t["things"] for t in turns()[1:4]]]:
        R = [r for x in L if (not kinds or x["kind"] in kinds) and (r := context.record(x))]; R = [r for r in R if r["kind"] == R[0]["kind"]]             # a decision and the call it came from: the decision
        if len(R) == 1: return R[0]["id"]
        if R: context.which("one", R, "what")
    return None


def fitting(X, q):
    """the things of a list his words fit: by name, client, people, kind, state or day"""
    W = context.words(q); hay = lambda r: " ".join(map(str, (missions.name(r), r.get("client"), r.get("with"), r.get("company"), r["kind"], r.get("status"), r.get("room"), r.get("calendar"), day(r.get("due") or r.get("start") or ""), facts(r)["client"]))).lower()
    return [r for x in X if (r := context.record(x)) and W and all(re.search(rf"\b{re.escape(w)}", hay(r)) for w in W)]
def answered(ask, text, did):
    """he answered my question: the sentence stays the one he began with, with his time in it"""
    L = turns(); return {"q": f"{L[0]['q']} {bare(text)}" if ask.get("want") == "time" else L[0]["q"]} if ask and did and L and ask.get("tool") == did["tool"] else None
STOP = {"timer_set": "timer_stop", "timer_left": "timer_stop", "focus_start": "focus_stop"}


def meant(agent, text):
    L = turns(); t = bare(text)
    from . import planner, tools_memory
    if deep[0] < 2 and not context.talk()["ask"]:
        try:
            if x := tools_memory.next_(L, t): return x                      # a list, a fact he told, "that": the thing said last
        except Refused as e: return ("no", e, "what") if L else None
    if not L or len(t) > 160 or deep[0] > 1: return None
    a, did = L[0], L[0]["did"]; asked = context.talk()["ask"]; low = t.lower(); held = a["things"]                      # only what the last answer held: "delete it" never reaches for something older
    try:
        if m := SUM.match(t):
            n = re.findall(r"-?\d[\d,]*(?:\.\d+)?", a["say"]) if did and did["tool"] == "sum" else []; op = m["op"].lower()
            if n and (m["n"] or re.match("double|hal", op)): v = n[-1].replace(",", ""); return "run", "sum", {"q": f"{v} " + ("* 2" if op.startswith("double") else "/ 2" if op.startswith("hal") else f"{'+' if re.match('plus|add', op) else '-' if re.match('minus|sub|take', op) else '*' if re.match('times|multi', op) else '/'} {m['n']}")}
        if KEEP.match(t) and did and re.search(r"drop|delete|remove|undo|done$", did["tool"]): return "run", "undo_last", {}
        if did and writes(a) and a["ok"] and not asked and did["tool"] != "undo_last" and re.fullmatch(r"(?:(?:no|nope|wait|stop|sorry|oh)[, ]+)*(?:not (?:that|this)(?: one)?|(?:that(?:'s| is| was) )?(?:the )?wrong(?: one)?)", low): return "run", "undo_last", {}
        if (m := re.fullmatch(rf"(?:please )?(?:delete|remove|drop|scratch) (?:the )?(?P<n>{'|'.join(context.NTH)}|last)(?: one| task)?", low)) and not asked and (X := last_list()):
            i = len(X) - 1 if m["n"] == "last" else context.NTH.index(m["n"])
            if i >= len(X): raise Refused(f"There {'is' if len(X) == 1 else 'are'} only {len(X)}.", "bad_input")
            return ("run", "task_drop", {"what": X[i]["id"]}) if X[i]["kind"] == "task" else None
        if (m := DROP.match(t)) and not m["c"] and not asked and len(held) == 1 and held[0]["kind"] == "task" and not writes(a): return "run", "task_drop", {"what": held[0]["id"]}
        if (m := DROP.match(t)) and not any(x["status"] in ("running", "queued") for x in store.find("mission", limit=20)) and writes(a) and a["ok"] and len(held) == 1:
            if m["c"] or held[0]["kind"] != "task": return "run", "undo_last", {}
            return "run", "task_drop", {"what": held[0]["id"]}
        if re.fullmatch(r"(?:ok(?:ay)?,? )?(?:stop|cancel|end|kill|turn off) (?:it|that)", t, re.I) and did and STOP.get(did["tool"]) in tools.TOOLS: return "run", STOP[did["tool"]], {}
        if re.fullmatch(r"(?:and )?how (?:long|much)(?: time)? (?:is |do i have )?(?:left|still)", t, re.I) and any(z["did"] and z["did"]["tool"] == "timer_set" for z in L[:3]): return "run", "timer_left", {}
        if DID.match(t): w = next((x for x in L if writes(x) and x["ok"]), None) or next(({"say": c["say"]} for c in store.find("chat", agent=agent, limit=80) if c.get("ok") and time.time() - c["made"] < 7200 and (tools.TOOLS.get(c.get("did") or "") or {}).get("level") in ("write", "ask")), None); return "tell", f"The last thing I did: {w['say'] if w else 'nothing yet, I only looked things up.'}" + (" After that I only looked things up." if w and w is not L[0] else "")
        if FIRST.match(t): C = store.find("chat", agent=agent, limit=200)[::-1]; k = max((i for i in range(1, len(C)) if C[i]["made"] - C[i - 1]["made"] > 7200), default=0); return "tell", f"You asked: \"{C[k]['text'] if 'before' not in low else L[1]['q'] if len(L) > 1 else L[0]['q']}\"." if C else "Nothing yet."
        if m := BACK.match(t):
            d = next((r for x in [*held, *[y for z in L for y in z["things"]]] if x["kind"] == "draft" and (r := context.record(x))), None)
            if d and (H := [(h["rev"], str(h["data"].get("body") or h["data"].get("text") or "")) for h in store.history(d["id"])]):
                now, k = str(d.get("body") or d.get("text") or ""), (m["which"] or m["which2"]).lower(); H = [h for h in H if h[1] and h[1] != now]
                if H: return "run", "draft_back", {"id": d["id"], "rev": (max if k == "longer" else min)(H, key=lambda h: len(h[1]))[0] if k in ("longer", "shorter") else H[0][0] if k in ("first", "original") else H[-1][0]}
        if re.match(r"^read (?:it|that|this|them)(?: (?:all|out|aloud|out loud|to me|again|please))*$", t, re.I) and a["say"]: d = next((x for x in held if x["kind"] == "draft"), None); return ("run", "draft_read", {"draft": d["id"]}) if d and "draft_read" in tools.TOOLS else ("all", a["say"])
        if m := re.fullmatch(r"(?:that(?:'s| is) |it(?:'s| is) )?(?:still )?(?:much |way |a bit |a little )?too (long|short|formal|stiff|cold|complicated|much)", t, re.I): t = {"long": "shorter", "much": "shorter", "short": "longer", "formal": "less formal", "stiff": "warmer", "cold": "warmer", "complicated": "simpler"}[m[1].lower()]
        if (m := STYLE.match(t)) and (a["ok"] or a["ai"]):
            how = m["how"].lower(); d = next((x for x in held if x["kind"] == "draft"), None)
            if d: return "run", "mail_rewrite", {"draft": d["id"], "how": how}
            if how in ("shorter", "simpler") and not a["ai"]: return "tell", aloud.said(a["say"], 110) if how == "shorter" else a["say"]
            if how.startswith(("longer", "more det")) and not a["ai"]: return "all", a["say"]
            return "ai", f"Say this answer again, {how}, with nothing new in it. The question was: \"{a['q']}\". The answer was: \"{a['say']}\"", aloud.said(a["say"], 110) if how == "shorter" else ""
        if MORE.match(t) and a["ai"] and not asked and not low.startswith("read"): return "ai", f"Go on from this answer: say what else matters, without repeating it. The question was: \"{a['q']}\". The answer was: \"{a['say']}\"", a["say"]
        if MORE.match(t) and not asked and (b := next((x for x in L if x["ok"] and x["did"]), None)): return ("all", b["say"]) if len(aloud.said(b["say"])) < len(b["say"]) - 20 else ("tell", "That is all I have on it.")
        if re.fullmatch(r"(?:sorry,? )?what (?:was|is) that(?: again)?|(?:sorry|pardon|excuse me)(?:,? what)?|what did you (?:just )?say", t, re.I) and a["say"]: return "all", a["say"]
        if m := LANG.match(t): return "ai", f"Say this in {m['l'].title()}, nothing else: \"{a['say']}\"", ""
        if PLAIN.match(t) and (did or a["ai"]): return "ai", f"Explain this answer in plain, simple words, in two or three sentences. The question was: \"{a['q']}\". The answer was: \"{a['say']}\"", a["say"]
        if EXAMPLE.match(t): return "ai", f"Give one concrete example for this. The question was: \"{a['q']}\". The answer was: \"{a['say']}\"", ""
        if WHY.match(t) and not a["ok"] and not a["ai"]: return "tell", a["say"]
        if WHY.match(t) and not asked and a["ai"] and re.match(r"^(?:and |but )?(?:why(?: (?:that|this|so|is that))?|how come)$", t, re.I): return "ai", f"Why is that? Say the reason in one or two sentences. The question was: \"{a['q']}\". The answer was: \"{a['say']}\"", ""
        if WHY.match(t) and not asked: return "run", "answer_why", {}
        if COUNT.match(t) and did and a["ok"] and len(a["things"]) < 2 and re.search(r"\b\d+ (?:things?|items?|records?|rows?|pages?|results?)\b", a["say"]): return "tell", a["say"]
        if COUNT.match(t) and (X := last_list() or held): return "tell", f"{len(X)}: {aloud.said('; '.join(x['title'] for x in X) + '.')}"
        if AGAIN.match(t) and (x := next((x for x in L if x["did"] and not writes(x) and (len(x["things"]) > 1 or re.match("again|once|one more", low)) and not x.get("only")), None)): return "say", x["q"]
        if not asked and (f := next((f for f, p in FIELDS if p.match(t)), None)) and (r := focus(f)): return "run", "thing_tell", {"what": r, "field": f}
        if (m := re.fullmatch(r"(?:sort|order|put) (?:them|it|that|those)(?: in order)?(?: by (?:the )?(date|day|due date|name|title|time))?", t, re.I)) and not a["ai"] and len(X := last_list()) > 1:
            R = [r for x in X if (r := context.record(x))]; R.sort(key=lambda r: missions.name(r).lower() if re.match("name|title", m[1] or "", re.I) else str(r.get("start") or r.get("due") or "9")); return "list", f"{len(R)}: " + "; ".join(missions.name(r) + (f", {day(w, False)}" if (w := r.get("start") or r.get("due")) else "") for r in R) + ".", R
        if (m := re.fullmatch(r"(?:the|that) (.{2,40}?) one|the one (?:for|with|about|from|in) (.{2,40})", t, re.I)) and not ONE.match(t) and not OTHER.match(low) and not a["ai"] and not asked and (X := last_list(True)) and (R := fitting(X, m[1] or m[2])): return "run", "thing_tell", {"what": R[0]["id"] if len(R) == 1 else context.which("one", R, "what")}
        if re.fullmatch(r"(?:and )?(?:what else|who else|what) (?:is|do i have)(?: there| happening| planned)?(?: on)? (?:that day|then|the same day)", t, re.I) and (r := next((r for z in L[:3] for x in z["things"] if (r := context.record(x)) and (r.get("start") or r.get("due"))), None)): return "run", "agenda_show", {"day": str(r.get("start") or r["due"])[:10]}
        if (m := ONE.match(t) or re.fullmatch(r"and (?:after (?:that|this|it)|then)(?: what)?", t, re.I)) and not asked and not a["ai"] and (X := last_list()):
            m = m.groupdict() or {"nth": "next", "do": ""}; k, R = m["nth"].lower(), [r for x in X if (r := context.record(x))]; i = None; at = next((i for i, r in enumerate(R) if len(held) == 1 and r["id"] == held[0].get("id")), 0 if k == "next" else -1); age = lambda r: str(r.get("changed") or r.get("mtime") or r.get("start") or r["at"])
            if k in ("newer", "newest", "latest", "older", "oldest"): return ("run", "thing_open" if re.match("open", m["do"] or "", re.I) else "thing_tell", {"what": sorted(R, key=age)[-1 if k[0] in "nl" else 0]["id"]}) if R else None
            if re.match("open", m["do"] or "", re.I): return None
            i = at + 1 if k == "next" else len(X) - 1 if k == "last" else context.NTH.index(k)
            if i >= len(X): raise Refused(f"There {'is' if len(X) == 1 else 'are'} only {len(X)}.", "bad_input")
            if not (r := context.record(X[i])): raise Refused(f"{X[i]['title']} is gone since I showed it to you.", "bad_input")
            return "run", "thing_tell", {"what": r["id"]}
        if (m := ONLY.match(t)) and not a["ai"] and not re.fullmatch(r"one|two|three|four|five|ten|\d+", m["x"], re.I) and (X := last_list(True)) and not tools.match(t, True):
            if context.words(m["x"]): R, hit = X, fitting(X, m["x"]); return "list", (f"{len(hit)} of {len(R)}: {'; '.join(missions.name(r) for r in hit)}." if hit else f"None of the {len(R)} fits {m['x']}."), hit
        if did and did["tool"] == "remind_before" and a["ok"] and (m := re.fullmatch(r"(?:no|actually|sorry|make (?:it|that))?,? ?(?P<x>(?:an? |half an |one |two |three |four |five |\d+ )(?:min\w*|hours?|days?|weeks?))(?: (?:before|earlier|ahead))?(?: (?:it|that))?", t, re.I)): return "run", "change_last", {"tool": "remind_before", "args": {**did["args"], "before": m["x"]}}
        if (m := NO.match(t)) and not (did and writes(a) and planner.fix(t)):
            x = bare(m["x"] or m["y"] or m["z"])
            if re.match(r"(?:i|we) (?:prefer|like|love|hate|want|always|never|don'?t|do not)\b", x, re.I): return "say", x          # "No, I prefer calls in the morning" is about him, not a new name for the last thing
            if OTHER.match(x):
                o = other(a, context.talk()["lists"])
                if o and did and writes(a) and spot(a["q"], names()): return right(a, o[0])
                if o and o[1]: return "run", "thing_tell", {"what": o[1]["id"]}
            elif s := swapped(a["q"], x):
                if r := right(a, x) if writes(a) and not re.fullmatch(rf"{DAY}|{CLOCK}", x, re.I) else ("say", s) if did and not writes(a) else None: return r
            if did and a["ok"] and not tools.match(x, True) and not re.fullmatch(rf"(?:on )?(?:{DAY}|{CLOCK}|\d+)", x, re.I) and (s := filled(did, a["q"], x)): return ("run", "change_last", {"tool": did["tool"], "args": tools.match(s)[1]}, s) if writes(a) else ("say", s)
        if (m := re.fullmatch(rf"(?:and|also|plus)(?: also)?(?: another)? one (?:for |on |at )?(?P<x>{DAY}|{CLOCK})", t, re.I)) and did and re.search("remind|task_add", did["tool"]) and (s := swapped(a["q"], m["x"])): 
            h = (tools.match(s) or ("", {}))[1]; w = h.get("when") or getattr(clock.at(h.get("what") or ""), "words", "") or ""
            return "run", "task_add", {**({"title": re.sub(r"\s+(?:at|on|in|by)$", "", re.sub(re.escape(w), "", h["what"], flags=re.I).strip(" ,.")), "due": w or m["x"], "ring": "yes"} if "what" in h else h), "another": True}, s
        if (m := re.match(r"^(?:and )?remind me (?:about (?:it|that) )?(?P<x>.{1,20}?) (?:before|earlier|ahead)(?: (?:it|that|then))?(?: starts| begins)?$", t, re.I)) and len(held) == 1 and (r := context.record(held[0])) and (r.get("start") or r.get("due")) and (s := inside(f"remind me {m['x']} before the ", missions.name(r))): return "say", s, t
        if (m := re.fullmatch(rf"(?:(?:and |also )?(?:it(?:'s| is)|that(?:'s| is)) )?(?:due|for|by|until|on)(?: on| by)? (?P<x>{DAY}|{CLOCK})", t, re.I)) and did and a["ok"] and not asked and len(T := [x for x in held if x["kind"] == "task"]) == 1: return "run", "task_set", {"task": T[0]["id"], "due": m["x"]}
        if (m := re.fullmatch(r"(?:(?:and |also )?(?:it(?:'s| is)|that(?:'s| is)) )?(?:for|under|part of) (?:the |my )?(?P<x>[\w&.' -]{2,40}?)(?: project)?", t, re.I)) and did and did["tool"] in ("task_add", "task_set", "note_add", "note_write") and a["ok"] and len(held) == 1 and len(P := context.named(m["x"], ("project",))) == 1: return "run", "file_under", {"what": held[0]["id"], "project": P[0]["id"]}
        if (m := AND.match(t)) and not (did and writes(a) and re.search(r" (?:one|another)\b", low[:16])) or OTHER.match(low):
            x = bare(m["x"]) if m else low
            if m and re.match(r"(?:how|what|who|when|where|why|which|is|are|was|do|does|did|can|will|should)\b(?:\W+\w+){2}", x, re.I): return ("say", x) if tools.match(x, True) else None      # "and how many are open now?" is a question of its own
            if OTHER.match(x) and (o := other(a, context.talk()["lists"])): return ("say", inside(a["q"][:n.start()], o[0], a["q"][n.end():]) or a["q"]) if o[1] and o[1]["kind"] == "contact" and (n := spot(a["q"], names())) and did and did["tool"] != "person" else ("run", "thing_tell", {"what": o[1]["id"]})
            if (did or a["ai"]) and (s := swapped(a["q"], x)) and (did or not re.search(r"\b(?:it|that|this)\b", a["q"], re.I)):
                if did and did["tool"] == "task_add" and re.search(r"\bagain\b|same|\btoo$|as well$", low) and (h := tools.match(s)) and h[0] == "task_add": return "run", "task_add", {**h[1], "another": True}, s
                return "say", s
            if did and did["tool"] == "thing_tell" and (old := store.get(did["args"].get("what") or "")) and (R := context.named(re.sub(r"'s$", "", re.sub(r"^(?:the|my) ", "", x, flags=re.I)), (old["kind"],))) and len(R) < 4: return "run", "thing_tell", {**did["args"], "what": context.one(old["kind"], R[0]["id"] if len(R) == 1 else x, "what")["id"]}
            if x.lower() == "here" and did and did["tool"] == "time_in": return "say", "What time is it?"
            if m and did and a["ok"] and not asked and not tools.match(x, True) and (s := filled(did, a["q"], x, m["p"])): return "say", s, t
        if (m := PRONOUN.search(t)) and (P := next((c for z in L[:3] if (c := [x for x in z["things"] if x["kind"] == "contact"] or [{"id": y["id"]} for x in z["things"][:1] if (r := context.record(x)) and r.get("client") for y in store.find("contact", client=r["client"], limit=5)]) or z["things"]), [])) and len(P) == 1 and (m[2].lower() != "them" or len(held) == 1) and (c := store.get(P[0]["id"])) and (s := inside(t[:m.start(2)], c["name"], t[m.end(2):])): return "say", s
        if (m := ADD.match(t)) and did and a["ok"] and did["tool"] in ("task_add", "task_dated", "note_add", "list_add", "shopping_add") and not tools.match(m["x"] or m["y"], True):
            x = m["x"] or m["y"]; old = next((v for v in did["args"].values() if isinstance(v, str) and v and v.lower() in a["q"].lower()), None)
            if old: return "say", a["q"][:a["q"].lower().index(old.lower())] + x
        if (m := re.match(r"^(?:make|move|set|put|change) (?:it|that|this) (?:to |for |on )?(?P<x>.+)$", t, re.I) or NO.match(t)) and len(held) == 1 and held[0]["kind"] == "task" and (not writes(a) or did["tool"] == "task_set") and re.fullmatch(rf"(?:on )?(?:{DAY}|{CLOCK})", x := bare(m.groupdict().get("x") or ""), re.I): return "run", "task_set", {"task": held[0]["id"], "due": x}
    except Refused as e: return "no", e, next((f for f, p in FIELDS if p.match(t)), "what")
    return None


def anew(t):
    """the sentence before with his correction in it: "make it 5" -> "Remind me at 5 pm to stretch" """
    from . import planner
    m, L = planner.FIX.match(t), turns(); x = m and (m["a"] or m["b"] or m["c"]); return (swapped(L[0]["q"], x) or L[0]["q"]) if m and L else t
def right(a, x):
    """he corrects the last thing: the same again with another name, in place of the first one"""
    N = names(); args = {k: v[:m.start()] + x + v[m.end():] if isinstance(v, str) and (m := spot(v, N)) else v for k, v in a["did"]["args"].items()}
    return ("run", "change_last", {"tool": a["did"]["tool"], "args": args}, swapped(a["q"], x) or a["q"]) if args != a["did"]["args"] else None


deep = [0]
def do(agent, x):
    """-> (the answer, what was done), like planner.route; "turn" in the answer = how the talk memory keeps it"""
    from . import planner
    k, v, a = x[0], x[1], next(iter(turns()), {"q": "", "did": None, "things": [], "ai": False, "say": ""}); here = lambda say, **m: {"ok": True, "say": say, "route": "this computer", **m}; same = {"q": a["q"], "did": a["did"], "things": a["things"], "ai": a["ai"]}
    if k == "say":
        deep[0] += 1
        try:
            out, did = planner.route(agent, v)
            if len(x) > 2 and not out.get("ok") and out.get("kind") == "bad_input": deep[0] += 1; v, (out, did) = x[2], planner.route(agent, x[2]); deep[0] -= 1             # "what about lunch?" after a time in Lisbon was something new after all
        finally: deep[0] -= 1
        return {"turn": {"q": v}, **out, "meant": v}, did
    if k == "run": out, did = planner.run(v, x[2], agent); return {**out, **({"turn": {"q": x[3]}} if len(x) > 3 else {})}, {"tool": x[2]["tool"], "args": x[2]["args"]} if v == "change_last" and out.get("ok") else did
    if k == "no": return {"ok": False, "say": str(v), "kind": v.kind, **v.more}, {"tool": "thing_tell", "args": {"field": x[2]}}
    if k == "list": L = [{"id": r["id"], "kind": r["kind"], "title": missions.name(r)} for r in x[2]]; return here(v, items=L, turn={"only": True, "did": a["did"]}), None
    if k == "tell": return here(v, turn=same), None
    if k == "all": return here(v[:1500], read=True, turn=same), None
    out = planner.answer(agent, v)
    if out.get("route") == "none": out = here(x[2]) if len(x) > 2 and x[2] else {**out, "say": "That one needs Claude, and it did not answer just now. The answer before stays as it is."}
    return {**out, "turn": {**same, "ai": True}}, None
