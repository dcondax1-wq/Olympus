"""Jobs: "research the ten best desks while I sleep", "every Monday make me my week", "when the Mac is on, tidy my downloads", "what did you do while I was gone", "show me the result", "cancel that job".
Reading, rules and record: core/jobs.py. The page asks job_hear first (jarvis/extra/jobs.js); on the computer the sentence comes here by itself (EARLY)."""
import datetime as dt, re, sys, time
from . import brain, context, jobs as J, missions, store, tools
from .tools import Refused, tool

T, O, L_, B = {"type": "string"}, {"type": "object"}, {"type": "array"}, {"type": "boolean"}; G = "Missions and memory"
TRY = 'Say: research the ten best desks while I sleep.'
n_ = lambda n, w: f"{n} {w}{'s' * (n != 1)}"


def reply(say, j=None, more="", **k):
    """one short sentence first; the rest stands behind More"""
    v = {"kind": "steps", "title": j["title"], "data": {"items": [{"t": p["h"], "done": p["state"] == "done"} for p in j["pieces"]]}, "from": J.cap(J.HERE())} if j and j["pieces"] and j["state"] in J.OPEN else None
    return {"say": say + (f" {more}" if more else ""), "short": say, "mine": True, "private": True, **({"job": J.slim(j), "items": [j]} if j else {}), **({"visual": v} if v else {}), **k}


# ------------------------------------------------------------------ what the other sentences mean
GONE = r"(?:while i was (?:gone|away|asleep|sleeping|out|at work|driving|busy)|over ?night|last night|while i slept|since i (?:left|was here))"
JOBS = r"(?:my |the |your |open |all )*jobs?(?: list)?"
LIST = re.compile(rf"(?:(?:show|list|open|see)(?: me)? {JOBS}|{JOBS}|(?:what|which) jobs? (?:are|is|do i have|have i got|do you have|have you got|did i give you)(?: (?:still )?(?:waiting|open|running|done|left|there|going|on|set up|right now|now))*|(?:any|are there(?: any)?|is there an?y?|do you have(?: any)?) (?:jobs?|open jobs?)(?: (?:waiting|open|running|left|done))?|what(?:['’]?s| is| are)? (?:you )?(?:working on|waiting for|on your plate)(?: (?:right )?now)?|what are you (?:working on|waiting for|up to)(?: (?:right )?now)?|(?:what(?:['’]?s| is) the )?status (?:of|on) {JOBS}|how are {JOBS} (?:going|doing|coming along))", re.I)
RUNS = re.compile(r"what(?:['’]?s| is) (?:still )?running(?: (?:right )?now)?|what(?:['’]?s| is) (?:still )?waiting", re.I)          # also said about the bots: only when a job is open
NEWS = re.compile(rf"(?:so,? )?(?:what(?:['’]?d| did| have|['’]?ve)? (?:you|u) (?:do|did|done|get done|got done|finish(?:ed)?|find(?: out)?|found|make|made|work on|worked on)|what (?:got|was|is|did you get) (?:done|finished|ready)|what happened|what(?:['’]?s| is) (?:done|finished|ready|new)|any(?:thing)? (?:news|done|new|ready|finished)) {GONE}|(?:is|are) (?:any|all|my|the) (?:of )?(?:my |the )?jobs? (?:done|ready|finished)(?: yet)?", re.I)
DONE = re.compile(r"(?:is|are) (?:it|that|you|the (?:page|result|report|research|job)|my (?:page|result|report|research|job)|(?:the|my|that) (?P<x>.+?) (?:page|report|research|job|comparison|list|one))(?: all)? (?:done|ready|finished|through)(?: (?:yet|now|already))?|(?:did|have) you (?:finish(?:ed)?|done|get)(?: (?:it|that|the (?:page|report|research|job)|(?:the|my) (?P<x2>.+?) (?:page|report|research|job|one)))?(?: (?:yet|already|done))?|how (?:far|long)(?: are you| is it)?(?: (?:along|now|yet|still))?|how(?:['’]?s| is) (?:it|that|the (?P<x3>.+?)(?: job| research| page)?) (?:going|coming(?: along)?)", re.I)
SHOW = re.compile(r"(?:show|open|read|give|bring up|pull up|let me see|see)(?: me)?(?: back)? (?:the |that |my |your )?(?:(?P<x>.+?) )?(?:results?|page|report|research|write-?up|comparison|findings|job)(?: (?:on|about|for|from) (?P<y>.+))?|what (?:did|have) you (?:find|found|learn|learned|figure|figured)(?: out)?(?: (?:on|about|for) (?P<z>.+))?", re.I)
NEAR = re.compile(r"(?:show|open|read|see)(?: me| it| that| this| them)*(?: to me| out loud| again| once more)*|(?:the )?(?:result|page|answer)|let(?:['’]?s| me) (?:see|hear)(?: it)?|what did it say|what(?:['’]?s| is) (?:the answer|in it)", re.I)
STOP = re.compile(r"(?:please |no,? |ok |actually,? )*(?:cancel|stop|drop|kill|forget|take back|scrap|end|turn off|call off|never ?mind)(?: about)?(?: (?P<all>all|every(?:thing)?))?(?: of)?(?: (?:the|my|that|this|those|your)(?! one$))?(?: (?P<x>.+?))??(?: (?P<w>jobs?|research|page|report|one|mission))?", re.I)
MORE = re.compile(r"(?:please )?(?:(?:do|run|try|make|start) (?:it|that|this|(?:the |that |my )?(?P<x>.+?)(?: job| research| page| report| one)?) (?:again|once more|over)|redo (?:it|that|(?:the |my )?(?P<x2>.+?)(?: job| research| page| report)?)|try again)", re.I)
IT = re.compile(r"(?:it|that|this|that one|this one|the last one|them|one)?", re.I)


ORDER = re.compile(r"first|second|third|fourth|last", re.I)
def pick(words, L, near):
    """the job he means -> [jobs]"""
    w = (words or "").strip()
    if w and not IT.fullmatch(w):
        if m := re.fullmatch(r"(?:the )?(first|second|third|fourth|last) (?:one|job)?", w + " ", re.I): i = {"first": 0, "second": 1, "third": 2, "fourth": 3, "last": -1}[m[1].lower()]; return L[i:][:1] if L and (i < 0 or i < len(L)) else []
        return J.find(w, L)
    last = J.get(store.meta("job_last") or ""); return [last] if near and last and last["id"] in [x["id"] for x in L] else L[:1]


def follow(text, near):
    """a sentence about the jobs that are there -> (what, words) or None"""
    t = tools.POLITE.sub("", J.flat(text, 400)).strip(" .?!"); t = re.sub(r"(?:,? (?:please|pls|sir|jarvis|bro|man))+$", "", t, flags=re.I)
    if not t: return None
    if LIST.fullmatch(t): return "list", ""
    A = J.all_()
    if NEWS.fullmatch(t) and A and (near or re.search(r"\b(?:you|u|jobs?)\b", t, re.I) or any(j["state"] in ("done", "failed") and not j.get("seen") for j in A)): return "news", ""          # "what happened overnight" is about the market, unless a page waits for him
    if not A: return None
    if RUNS.fullmatch(t): return ("list", "") if any(j["state"] in J.OPEN for j in A) else None
    if (m := DONE.fullmatch(t)) and (near or re.search(r"\b(?:page|report|research|job|result)\b", t, re.I) or m["x"] or m["x2"] or m["x3"]) and (not (x := m["x"] or m["x2"] or m["x3"]) or IT.fullmatch(x) or J.find(x, A)): return "state", m["x"] or m["x2"] or m["x3"] or ""
    if near and re.fullmatch(r"(?:is )?any(?:thing|thin| of (?:it|them)) (?:is )?(?:ready|done|finished|new)(?: yet)?", t, re.I): return "news", ""
    if near and NEAR.fullmatch(t): return "show", ""
    if m := SHOW.fullmatch(t):
        x = m["x"] or m["y"] or m["z"] or ""; ok = J.find(x, A) if x else near or re.search(r"\b(?:results?|research|findings)\b|what (?:did|have) you find", t, re.I) and any(j["state"] == "done" for j in A)
        if ok: return "show", x
    if m := MORE.fullmatch(t):
        x = m["x"] or m["x2"] or ""
        if near and (not x or IT.fullmatch(x)) or x and not IT.fullmatch(x) and J.find(x, A) and re.search(r"\b(?:job|research|page|report)\b", t, re.I): return "again", x
    if (m := STOP.fullmatch(t)) and not (m["x"] and brain.trade(m["x"])):
        x = m["x"] or ""; O_ = [j for j in A if j["state"] in (*J.OPEN, "every", "set")]
        if m["all"] and (m["w"] or "").startswith("job"): return "cancel", "*"
        if not m["w"] and not x and re.search(r"\b(?:stop|end|drop|kill)$", t, re.I): return None          # a bare "stop" stops his voice, never the work
        if x and not IT.fullmatch(x) and not (ORDER.fullmatch(x) or J.find(x, O_)): return None          # a job he gave Claude has its own list
        if m["all"]: return None                                         # "stop everything" is the big stop, not mine
        if O_ and (near and (not x or IT.fullmatch(x)) or m["w"] and m["w"].lower().startswith("job") or x and not IT.fullmatch(x) and J.find(x, O_) and (near or m["w"])): return "cancel", x
    return None


# ------------------------------------------------------------------ handing one over
PERSON = re.compile(r"\b(?:for|about|of) (?:me|us|myself)\b", re.I)
def outside(t):
    """the topic as a stranger may read it, or "" when something of his is in it: names, people, notes, bills never go out"""
    from . import tools_quick as Q
    x = re.sub(r"\s+", " ", PERSON.sub("for one person", re.sub(r"\b(?:my|our) (?=(?:\w+ ){0,2}(?:business|agency|company|clients?|customers?|site|website|budget|car|kitchen|room|desk|home|house|garage|garden|dog|cat|back|feet|phone|iphone|laptop|computer|macbook|first)\b)", "a ", t, flags=re.I))).strip()
    return "" if brain.PRIVATE.search(t) or Q.private(x) else x


def wait_words(j, can):
    """why it does not run this second, in one honest sentence -> (short, more)"""
    mac = str(can.get("mac") or ""); is_pc = bool(re.search("pc|windows", mac, re.I)); t = j["title"]
    if j["where"] == "here":
        if j["do"] == "look" and J.phone() and not can.get("key"): return f"Kept: {t}. It needs your free Google key, or your Mac.", "It starts by itself as soon as the key is in. The key is free: open Settings here and tap Smart mode."
        if J.phone() and j["do"] in ("look", "leads"): return f"On it: {t}. Keep me open about two minutes.", "A phone stops me when this page is closed, so I do it now instead of later. If you close it, I go on where I was when you open me again."
        return f"On it: {t}.", "" if J.phone() else "The page is ready when you are back. This computer has to stay on."
    near = is_pc == (j["where"] == "pc") and mac
    if near: return f"Kept: {t}. It starts when {J.DEVICE[j['where']]} is on.", "I send it there now, sealed. It waits up to seven days, and the result comes back to this page."
    if j["where"] == "pc": return f"Kept: {t}. But I have no line to your PC yet.", "So it cannot start by itself. Say \"show my jobs\" to see it, or say \"cancel that job\"."
    return f"Kept: {t}. This phone is not paired with your Mac yet.", "On the Mac, open Olympus and say \"pair my phone\". Once is enough; then this starts by itself."


@tool("job_hear", "Hand over a job to do while you are gone, or ask about the jobs that are there", G, "write", {"text": {"type": "string", "maxLength": 6000}, "uid": T, "can": O, "near": B}, need=["text"])
def job_hear(ctx, text, uid="", can=None, near=False):
    """"mine": False = this sentence is not about a job. near: the sentence before was"""
    if ctx["mission"]: raise Refused("Only you hand over a job.", "denied")          # a page, a mail or a plan never starts one
    can = can or ({} if J.phone() else {"key": True}); text = brain.store.clean(text); f = follow(text, near)
    if f: return DO[f[0]](f[1], near)
    d = J.parse(text)
    if not d: return {"say": "", "mine": False}
    if d.get("no"): return reply(d["no"], bad=d.get("bad", ""), private=True)
    if d["where"] != "here" and not J.phone() and (d["where"] == "pc") == (sys.platform == "win32"): d["where"] = "here"          # he says it on the very computer it is for
    if not d["do"]:
        if d["where"] == "here": return reply("I have no way to do that one alone.", more="I can research, compare, and make a page of your week, your money or your clients. For building something, say \"have Claude\" and what it is.", bad="unknown")
        d["do"] = "tool"; d["what"] = ""; return reply(f"I have no tool on {J.DEVICE[d['where']]} for that one.", more="There I can tidy Downloads (you see the plan first), look for files and say how the machine is.", bad="unknown")
    if d["do"] in ("look", "leads") and J.phone() and d["where"] == "here" and not d["when"] and can.get("vault") and not can.get("key") and not can.get("mac"): return {"say": "", "mine": False}          # nobody here can look it up, but Claude reads his box tonight (jarvis/jobs.js)
    if d["do"] == "look":
        x = outside(d["what"])
        if not x: return reply("That one has something of yours in it, so I ask nobody outside.", more="Say it again without the name or the private part, and I look it up.", bad="private")
        d["what"] = x
        if d["where"] != "here" and not can.get("mac") and can.get("key") and not d["when"]: d["where"] = "here"          # the phone can do it itself: no need to wait for a machine it cannot reach
    j, new = J.add(d, uid, text); store.meta("job_last", j["id"])
    if not new: return reply(f"I have that one already: {j['title']}.", j)
    if j["state"] in ("every", "set"):
        s = J.slim(j); n = store.nice(dt.datetime.fromtimestamp(s["next"]), "%A, %B %d, %I:%M %p") if s["next"] else ""; w = f"{J.cap(s['every'])}: {j['title']}." if j["state"] == "every" else f"{j['title']}: {n}."
        return reply(w, j, (f"The next one is {n}. " if j["state"] == "every" else "") + ("On this phone it runs when you open me after that time, once." if J.phone() else "If this computer sleeps then, it runs once when it wakes."))
    a, b = wait_words(j, can)
    if j["state"] == "waiting" and "It needs your free" in a: j = J.save(j, why="It needs your free Google key, or your Mac.")
    return reply(a, j, b)


# ------------------------------------------------------------------ what is there
def line(j):
    s = J.slim(j)
    if j["state"] == "every": return f"{J.cap(s['every'])}: {j['title']}."
    if j["state"] == "set": return f"{j['title']}: {store.nice(dt.datetime.fromtimestamp(s['next'] or j['made']), '%a %I:%M %p')}."
    return f"{j['title']}: {n_(s['done'], 'part')} of {s['all']} done." if j["state"] == "running" and s["all"] else f"{j['title']}. {j['why']}" if j["why"] else f"{j['title']}."
def listing(words="", near=False):
    J.settle(); A = J.all_(); R, W, E = ([j for j in A if j["state"] in s] for s in (("running",), ("waiting",), ("every", "set"))); D = [j for j in A if j["state"] == "done" and j.get("result")]; F = [j for j in A if j["state"] == "failed"]; count = ", ".join(f"{len(x)} {w}" for x, w in ((R, "running"), (W, "waiting"), (E, "set for later"), (D, "done"), (F[:5], "not done")) if x)
    if not A or not count: return reply("No jobs yet.", more=TRY, jobs=[])
    P = [f"{h}: " + " ".join(line(j) for j in x[:6]) for h, x in (("Running", R), ("Waiting", W), ("Set", E), ("Done", D[:5]), ("Not done", F[:3])) if x]; return reply(f"{count[:1].upper()}{count[1:]}" + (f": {A[0]['title']}." if len(A) == 1 else "."), more="\n" + "\n".join(P), jobs=[J.slim(j) for j in A[:30]], page="")
def news(words="", near=False):
    J.settle(); A = J.all_("done", "failed"); N = [j for j in A if not j.get("seen") and (j.get("result") or j["state"] == "failed")]; D = [j for j in N if j["state"] == "done"]; F = [j for j in N if j["state"] == "failed"]; O_ = J.all_(*J.OPEN)
    if D: store.meta("job_last", D[0]["id"])
    for j in N: J.save(j, seen=True)
    if not N and O_: return reply(f"Nothing finished yet: {n_(len([j for j in O_ if j['state'] == 'running']) or len(O_), 'job')} {'running' if any(j['state'] == 'running' for j in O_) else 'waiting'}.", more=" ".join(line(j) for j in O_[:3]))
    if not N: return reply("Nothing new since you last looked." if A else "You left me nothing to do.", more="" if A else TRY)
    say = f"{D[0]['title']} is ready." if len(D) == 1 and not F else f"{n_(len(D), 'page')} ready." if D else f"{F[0]['title']}: that did not work."
    return reply(say, more="\n".join([j["result"]["say"] if len(D) == 1 else f"{j['title']}: {j['result']['say']}" for j in D[:6]] + [f"Not done: {j['title']}. {j['why']}" for j in F[:4]]), page=D[0]["id"] if D else "", jobs=[J.slim(j) for j in N[:12]])
def state(words="", near=False):
    J.settle(); L = pick(words, J.all_(), near)
    if not L: return reply("I have no job like that.", more=TRY)
    j = L[0]; s = J.slim(j); store.meta("job_last", j["id"])
    if j["state"] == "done" and j.get("result"): return reply(f"Yes, {j['title']} is ready.", j, more=j["result"]["say"], page=j["id"])
    if j["state"] in ("every", "set"): return reply(line(j), j)
    return reply(f"Not yet: {s['done']} of {s['all']} parts." if j["state"] == "running" and s["all"] else "Not yet, it is running." if j["state"] == "running" else f"It did not work. {j['why']}" if j["state"] == "failed" else "It is stopped: you took it back." if j["state"] == "cancelled" else f"Not yet. {j['why'] or 'It starts in a moment.'}", j)
def show(words="", near=False):
    J.settle(); A = [j for j in J.all_("done") if j.get("result")]; L = pick(words, A, near)
    if not L: O_ = pick(words, J.all_(*J.OPEN), near); return state(words, near) if O_ else reply("No page is ready yet.", more=TRY)
    j = J.save(L[0], seen=True); store.meta("job_last", j["id"]); r = j["result"]; own = j["do"] == "own" or r.get("own")
    note = "" if own else "From web pages, linked on the page." if r["web"] else "From what the AI knows, not checked on a web page."
    return {**reply(r["say"], j, page=j["id"]), "say": "\n\n".join([r["say"], *[f"{p['h']}\n{p['text']}" for p in r["parts"]], *([f"Left open: {', '.join(r['missing'])}."] if r.get("missing") else []), *([note] if note else [])]), "short": r["say"], "private": own, "sources": r["sources"]}
def cancel(words="", near=False):
    O_ = J.all_(*J.OPEN, "every", "set"); L = O_ if words == "*" else pick(words, O_, near)
    if not L: return reply("There is no open job like that.")
    if len(L) > 1 and words != "*": return reply("Which one: " + ", or ".join(j["title"] for j in L[:3]) + "?", jobs=[J.slim(j) for j in L[:3]])
    for j in L: J.cancel(j)
    return reply(f"Stopped: {L[0]['title']}." if len(L) == 1 else f"Stopped all {len(L)}.", far=[j["uid"] for j in L if j.get("sent")])
def again(words="", near=False):
    L = pick(words, J.all_("done", "failed", "cancelled"), near)
    if not L: return reply("I have no finished job like that.")
    return reply(f"Once more: {L[0]['title']}.", J.again(L[0]))
DO = {"list": listing, "news": news, "state": state, "show": show, "cancel": cancel, "again": again}


@tool("job_list", "The jobs: what runs, what waits and for what, what is done", G, "read", {"full": B})
def job_list(ctx, full=False): r = listing(); return {**r, "jobs": [J.slim(j, full) for j in J.all_(limit=40)]} if full else r
@tool("job_open", "One job, by its id: seen, cancelled, or once more", G, "write", {"id": T, "what": {"type": "string", "enum": ["see", "cancel", "again"]}}, need=["id"])
def job_open(ctx, id, what="see"):
    j = J.get(id) or next(iter(store.find("job", scope="real", limit=1, uid=id)), None)
    if not j: raise Refused("There is no such job.", "bad_input")
    if what == "cancel": J.cancel(j); return reply(f"Stopped: {j['title']}.")
    if what == "again": return reply(f"Once more: {j['title']}.", J.again(j))
    return {**reply(j["title"], J.save(j, seen=True)), "job": J.slim(j, True)}


# ------------------------------------------------------------------ doing them
@tool("job_due", "A job with a set time starts", G, "write", {"job": T}, need=["job"])
def job_due(ctx, job):
    j = J.get(job); n = j and J.due(j); return {"say": f"{n['title']} started." if n else "That one is switched off."}
@tool("job_look", "Ask the world one question of a job and keep the answer with its sources", "AI collaboration", "read", {"job": T, "piece": T}, need=["job", "piece"])
def job_look(ctx, job, piece):
    j = J.get(job); p = next((p for p in (j or {}).get("pieces", []) if p["id"] == piece), None)
    if not p or not ctx["mission"] or j.get("mission") != ctx["mission"]: raise Refused("There is no such job.", "bad_input")
    if j["state"] not in J.OPEN: raise Refused("This job was stopped.", "denied")
    if p["state"] == "done": return {"say": p["h"]}                       # done before the computer stopped: not asked twice
    r = brain.ask(p["q"], "jarvis", {"kind": "web"})
    if r.get("route") not in ("claude", "gpt", "local", "phone", "facts", "here") or not str(r.get("say") or "").strip(): raise Refused(str(r.get("say") or "Nobody could answer it.")[:200], "not_ready")
    with store.db():
        j = J.get(job); P = j["pieces"]
        next(p for p in P if p["id"] == piece).update(state="done", text=J.text_of(r["say"]), sources=J.sources_of(r.get("sources")), by=str(r.get("model") or r["route"])[:60]); J.save(j, pieces=P)
    return {"say": p["h"]}
@tool("job_sum", "Put the answers of a job on one page", G, "write", {"job": T}, need=["job"])
def job_sum(ctx, job):
    with store.db():
        j = J.get(job)
        if not j or not ctx["mission"] or j.get("mission") != ctx["mission"]: raise Refused("There is no such job.", "bad_input")
        m = store.get(ctx["mission"]); why = {s["args"].get("piece"): s.get("why") for s in m["steps"]}; j = J.compile_(J.save(j, pieces=[p if p["state"] == "done" else {**p, "state": "failed", "why": why.get(p["id"]) or ""} for p in j["pieces"]]))
    if j["state"] == "failed": raise Refused(j["why"], "not_ready")
    return {"say": j["result"]["say"]}


EMPTY = re.compile(r"^(?:no |nothing|nobody|there (?:is|are) no|you have no|i have no|i cannot say|tell me|say\b|\$0 )", re.I)
PARTS = {"week": [("Appointments", "agenda_show"), ("Bills", "bills_next"), ("Your goal", "goal_show")], "money": [("Bills coming up", "bills_next"), ("Who owes you", "who_owes"), ("Came in this month", "made_in"), ("Went out this month", "spent_on"), ("Charges that repeat", "recurring_show"), ("How long it lasts", "runway")],
         "clients": [("Who needs an answer", "clients_attention"), ("No next step planned", "no_next_step"), ("The strongest first", "lead_board"), ("Who owes you", "who_owes")], "day": [("Today", "today"), ("Next appointment", "next_up"), ("Bills", "bills_next")]}
def tasks():
    """his open tasks by day: late, the next seven days, and without a day"""
    d0 = dt.date.today(); L = sorted((t for s in ("open", "doing") for t in store.find("task", scope="real", status=s, limit=2000)), key=lambda t: t.get("due") or "9"); out, rest = {}, []
    for t in L:
        x = (t.get("due") or "")[:10]
        if not x: rest.append(t["title"]); continue
        d = dt.date.fromisoformat(x); k = "Late" if d < d0 else store.nice(dt.datetime.combine(d, dt.time()), "%A, %b %d") if (d - d0).days < 7 else ""
        if k: out.setdefault(k, []).append(t["title"])
    lines = [f"{k}: {'; '.join(v[:8])}" for k, v in out.items()] + ([f"No day yet: {'; '.join(rest[:8])}" + (f"; and {len(rest) - 8} more" if len(rest) > 8 else "")] if rest else []); return sum(map(len, out.values())), len(L), "\n".join(lines)
@tool("job_own", "Make a page of his own records for a job", G, "write", {"job": T}, need=["job"])
def job_own(ctx, job):
    j = J.get(job)
    if not j or not ctx["mission"] or j.get("mission") != ctx["mission"]: raise Refused("There is no such job.", "bad_input")
    if j["state"] not in J.OPEN: raise Refused("This job was stopped.", "denied")
    P, none, k = [], [], j["what"]; head = ""
    if k == "week": a, b, t = tasks(); t and P.append({"h": "On your list", "text": t}); head = f"{n_(a, 'thing')} with a day this week, {b} open in all." if b else "Your list is empty."
    for h, name in PARTS[k]:
        if name not in tools.TOOLS or tools.TOOLS[name]["level"] != "read": continue
        r = tools.call(name, {}, "jarvis"); s = J.flat(r.get("say"), 1500); (P.append({"h": h, "text": s}) if r.get("ok") and not EMPTY.match(s) else none.append(h))
    head = head or (J.first(P[0]["text"]) if P else "Nothing is on file for this yet."); J.finish(j, {"say": head, "parts": P + ([{"h": "Nothing on file", "text": ", ".join(none) + "."}] if none else []), "sources": [], "web": False, "by": "Your own records", "own": True}); return {"say": head}


# ------------------------------------------------------------------ the open page's half (jarvis/extra/jobs.js)
@tool("job_next", "The next piece of a job for the open page", G, "write", {"who": T, "can": L_}, need=["who"])
def job_next(ctx, who, can=None):
    if ctx["mission"]: raise Refused("Only the open page does that.", "denied")
    J.settle(); x = J.claim(who, can or ()); return {"say": x[0]["title"], "job": x[0]["id"], "piece": x[1]["id"], "h": x[1]["h"], "q": x[1]["q"], "do": x[0]["do"], "title": x[0]["title"]} if x else {"say": "", "job": "", "open": len(J.all_(*J.OPEN))}
@tool("job_got", "The answer to a piece of a job, or why there is none", G, "write", {"job": T, "who": T, "piece": T, "text": {"type": "string", "maxLength": 60000}, "sources": L_, "by": T, "why": T, "wait": {"type": "integer"}}, need=["job", "who", "piece"])
def job_got(ctx, job, who, piece, text="", sources=None, by="", why="", wait=0):
    if ctx["mission"]: raise Refused("Only the open page does that.", "denied")
    j = J.got(job, who, piece, text, sources or [], by) if text else J.missed(job, who, piece, why, max(0, wait))
    return {"say": "", "job": J.slim(j, j["state"] == "done")} if j else {"say": "", "job": None}


# ------------------------------------------------------------------ between the phone and the computer it is paired with (os/remote.js carries it)
@tool("job_take", "A job the phone sends to this computer", G, "write", {"uid": T, "words": T, "do": T, "what": T, "title": T}, need=["uid", "words"])
def job_take(ctx, uid, words, do="", what="", title=""):
    """read again here, by the same rules: what the phone says it is, is not believed"""
    if ctx["mission"]: raise Refused("Only your phone does that.", "denied")
    if k := J.bad(words): return {"say": J.NO[k], "state": "failed", "uid": uid}
    d = J.what(words)
    if not d: return {"say": f"This computer has no tool for that: {words[:80]}.", "state": "failed", "uid": uid}
    if d["do"] == "look":
        if not (x := outside(d["what"])): return {"say": "That one has something of yours in it, so I ask nobody outside.", "state": "failed", "uid": uid}
        d["what"] = x
    j, _ = J.add({"words": words, "where": "here", "when": None, **d}, uid, words); return {"say": f"{j['title']}: started.", "uid": uid, "state": j["state"]}
@tool("job_far", "How the jobs from the phone are going, with their pages", G, "read", {"uids": L_}, need=["uids"])
def job_far(ctx, uids): J.settle(); L = [j for u in uids[:20] if isinstance(u, str) for j in store.find("job", scope="real", limit=1, uid=u)]; return {"say": f"{n_(len(L), 'job')}.", "jobs": [J.slim(j, True) for j in L]}
@tool("job_back", "What came back from the computer for the jobs of this phone", G, "write", {"jobs": L_, "sent": L_, "lost": L_})
def job_back(ctx, jobs=None, sent=None, lost=None):
    if ctx["mission"]: raise Refused("Only the open page does that.", "denied")
    n = 0
    for u in sent or []:
        for j in store.find("job", scope="real", limit=1, uid=str(u)):
            if j["state"] in J.OPEN and j["where"] != "here": J.save(j, sent=time.time(), why=f"Sent. It starts when {J.DEVICE[j['where']]} is on.")
    for x in lost or []:
        for j in store.find("job", scope="real", limit=1, uid=str((x or {}).get("uid"))) if isinstance(x, dict) else ():
            if j["state"] in J.OPEN and j["where"] != "here": J.fail(j, J.flat(x.get("why"), 200) or "It did not reach the computer in seven days.")
    for x in jobs or []:
        j = next(iter(store.find("job", scope="real", limit=1, uid=str(x.get("uid")))), None) if isinstance(x, dict) else None
        if not j or j["state"] not in J.OPEN or j["where"] == "here": continue
        r = x.get("result") if isinstance(x.get("result"), dict) else None; S = [{"id": f"p{i}", "h": J.flat(s.get("t"), 80), "q": "", "state": "done" if s.get("done") else "todo", "text": "", "sources": [], "tries": 0} for i, s in enumerate(x.get("steps") or []) if isinstance(s, dict)][:12]
        if x.get("state") == "done" and r: J.finish(J.save(j, pieces=S), {"say": J.text_of(r.get("say"))[:400], "parts": [{"h": J.flat(p.get("h"), 80), "text": J.text_of(p.get("text"))} for p in r.get("parts") or [] if isinstance(p, dict)][:12], "sources": J.sources_of(r.get("sources")), "web": bool(r.get("web")), "by": J.cap(J.DEVICE[j["where"]]), "own": bool(r.get("own"))}); n += 1
        elif x.get("state") in ("failed", "cancelled"): J.fail(j, J.flat(x.get("why"), 200) or "It did not work there."); n += 1
        else: J.save(j, state="running" if x.get("state") == "running" else "waiting", pieces=S, why=J.flat(x.get("why"), 200))
    return {"say": f"{n_(n, 'page')} came back." if n else "", "new": n}


def early_jobs(text):
    """on the computer, where no page asks first"""
    if J.phone() or context.talk().get("ask"): return None
    try: near = (context.talk().get("turns") or [{}])[-1].get("did") == "job_hear"; return ("job_hear", {"text": text}) if follow(text, near) or J.parse(text) else None
    except Exception as e: store.log("jarvis", f"tools_jobs could not read a sentence: {type(e).__name__}", level="warn"); return None          # a fault here never stops the rest of him
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_jobs"] + [early_jobs]
