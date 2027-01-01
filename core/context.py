"""What "that", "the second one", "Maya" and "the garden project" mean: one small memory of the conversation, kept in the store, so a restart loses nothing.

meta "talk" = {"things": what the last answer held, "lists": the last answers that held more than one thing, "did": the last tools he used (newest first),
"ask": the question that waits for his next sentence, "words": his last sentence}. In a temporary conversation it lives in memory only and is gone with it.

one(kind, words)   the one record a few words mean; two that fit equally = one short question back (Refused, kind "which")
heard(...)         after every answer: what it held                       reply(text)   his next sentence, when a question is open"""
import datetime as dt, re, time
from . import missions, store
from .tools import Refused

NTH = "first second third fourth fifth sixth seventh eighth ninth tenth".split()
KIND = {"file": "file", "document": "file", "doc": "file", "screenshot": "file", "picture": "file", "attachment": "file", "task": "task", "to-do": "task", "project": "project", "workspace": "project", "meeting": "event", "appointment": "event", "event": "event", "call": ("event", "call"), "draft": "draft", "recap": "draft",
        "reply": "draft", "decision": "decision", "plan": "mission", "mission": "mission", "report": ("brief", "mission", "draft"), "brief": "brief", "briefing": "brief", "note": "note", "contact": "contact", "person": "contact", "lead": "lead", "email": "thread", "thread": "thread", "conversation": "thread", "message": "thread", "routine": "routine", "memory": "memory"}
NOUN = "|".join(sorted(KIND, key=len, reverse=True))
THAT = re.compile(rf"^(?:(?:the|that|this|these|those|my|our|current|same|selected|whole) )*(?:number )?(?:(?P<nth>{'|'.join(NTH)}|last|other|next|\d{{1,2}}(?:st|nd|rd|th)?)(?: |$))?(?:(?P<noun>{NOUN}|one|it|that|this|them|these|those|result|thing)s?)?$", re.I)
SKIP = set("the a an my our your that this its of for to with from about in on at and or please one ones project task mission plan file document".split())
OVER, KEEP, _temp = ("done", "cancelled", "archived", "closed", "void"), 1800, {}
words = lambda s: [w for w in re.findall(r"[a-z0-9&]+", re.sub(r"'s\b", "", s.lower().replace("’", "'"))) if w not in SKIP]


# ---- the memory itself
def talk(): return {"things": [], "lists": [], "did": [], "ask": None, "words": "", **(_temp.get("talk") or {} if _temp else store.meta("talk") or {})}
def keep(**d):
    t = {**talk(), **d}
    if _temp: _temp["talk"] = t
    else: store.meta("talk", t)
def forget(*ids): t = talk(); rest = lambda L: [x for x in L if x.get("id") not in ids]; keep(things=rest(t["things"]), lists=[rest(L) for L in t["lists"]], turns=[x for x in t.get("turns") or [] if len(rest(x["things"])) == len(x["things"])])      # what was said about it goes with it
def temporary(on=None):
    """a conversation that leaves nothing behind. It is only a mark in memory: a crash ends it, and there is nothing to clean up"""
    if on is True: _temp.update(on=time.time(), talk={}); store.hush = True
    if on is False: _temp.clear(); store.hush = False
    return bool(_temp)


_given = {}
def given(new=None):
    """what he marked, pasted or dropped on the page with his sentence: {"selection": {"text", "app"}, "paste": {"text"} | {"image": True}, "files": [ids or paths], "region": {"file", "box": [left, top, width, height] as parts of 1, "look": [colours]}}. In memory only, for ten minutes: it is his clipboard, not a record"""
    if new is not None:
        g = {}; s, p, f, r = new.get("selection"), new.get("paste"), new.get("files"), new.get("region")
        if isinstance(s, dict) and isinstance(s.get("text"), str): g["selection"] = {"text": s["text"][:40000], "app": str(s.get("app") or "")[:80]}
        if isinstance(p, dict): g["paste"] = {"text": str(p.get("text") or "")[:100000], "image": bool(p.get("image"))}
        if isinstance(r, dict) and isinstance(r.get("box"), list) and len(r["box"]) == 4 and all(isinstance(x, (int, float)) and 0 <= x <= 1 for x in r["box"]): g["region"] = {"file": str(r.get("file") or "")[:1000], "box": [round(x, 4) for x in r["box"]], "look": [str(x)[:12] for x in r.get("look") or []][:3]}
        if isinstance(f, list): g["files"] = [str(x)[:1000] for x in f[:50]]
        _given.clear(); _given.update(at=time.time(), **g)
    return _given if _given and time.time() - _given["at"] < 600 else {}
def project():
    """the project he is in, or None"""
    p = store.get(store.meta("project_now") or ""); return p if p and p["kind"] == "project" and not p["gone"] else None
def zone():
    """(the zone he is in now, his home zone or None): names like Europe/London"""
    z = store.meta("tz") or {}; return z.get("now") or "", z.get("home") or ""


# ---- words -> a record
def label(r):
    """a name with what tells it apart from another with the same name"""
    start = r.get("start"); x = dt.datetime.fromisoformat(start).astimezone() if start and len(start) > 10 else None
    more = [store.nice(x, "%a %b %d, %I:%M %p") if x else "", "with " + ", ".join(r["with"]) if r.get("with") else "", "" if str(r.get("company")).startswith("company_") else r.get("company") or r.get("town") or "", r["client"] if r.get("client") and r["kind"] not in ("contact", "event") else "", r.get("path", "").replace("\\", "/").rsplit("/", 2)[-2:-1][0] if r["kind"] == "file" and r.get("path", "").count("/") > 1 else ""]
    return f"{missions.name(r)}" + (f" ({'; '.join(m for m in more if m)})" if any(more) else "")


def which(what, L, slot, say=""):
    C = [{"id": r["id"], "kind": r["kind"], "title": label(r)} for r in L[:6]]; T = [c["title"] for c in C]
    raise Refused(say or f"Which {what}: {', '.join(T[:-1])} or {T[-1]}?", "which", slot=slot, choices=C)


def record(t):
    """a thing of an answer -> its record; a file seen on the disk gets one"""
    if t.get("id"): r = store.get(t["id"]); return r if r and not r["gone"] else None
    return store.put("file", {"title": t["title"], "path": t["path"]}, key=t["path"])


def fits(t, kinds): return not kinds or t["kind"] in kinds
def pointed(q, kinds=()):
    """the things "that", "the second one", "this file" point at; None when the words are a name"""
    m = THAT.match(re.sub(r"[.!?,]+$", "", " ".join(q.lower().split())))
    if not m or not q.strip(): return None
    noun = KIND.get(m["noun"] or ""); kinds = tuple(kinds) or ((noun,) if isinstance(noun, str) else noun or ()); t = talk(); nth = m["nth"]; loose = m["noun"] in ("one", "result", "thing", None)
    if kinds == ("project",) and nth is None and project(): return [project()]
    if nth and nth != "next":
        L = next((x for x in t["lists"] if any(fits(y, kinds) for y in x) and (len(x) > 1 or nth in ("first", "last", "1st"))), []); L = [x for x in L if fits(x, kinds) or loose]; i = NTH.index(nth) if nth in NTH else -1 if nth == "last" else 1 if nth == "other" else int(re.match(r"\d+", nth)[0]) - 1
        if not L: return None if m["noun"] and not loose else []
        if not -1 <= i < len(L): raise Refused(f"The last list has {len(L)}.", "bad_input")
        r = record(L[i])
        if not r: raise Refused(f"{L[i]['title']} is gone since I showed it to you.", "bad_input")
        return [r]
    L = [r for x in t["things"] if fits(x, kinds) if (r := record(x))]
    if L and not m["noun"] or m["noun"] in ("it", "that", "this") and L and not kinds: L = [r for r in L if r["kind"] == L[0]["kind"]]                    # "that" after an answer with a draft and its project is the draft; two files are a question
    if not L and m["noun"] in KIND: L = [r for k in kinds for r in store.find(k, scope="real", limit=60) if r.get("status") not in OVER and (k != "event" or (r.get("end") or "") > dt.datetime.now().astimezone().isoformat())]; L.sort(key=lambda r: r.get("start") or "")
    return L


def alias(q):
    """what he said a name means ("when I say Atlas I mean this bot"), or None. In a client's own project the client's name stays the client"""
    ql, p = " ".join(q.lower().split()).strip(" .!?\"'"), project()
    if p and p["client"] and any(ql in (str(c.get("company")).lower(), str(c.get("name")).lower()) for c in store.find("contact", client=p["client"], limit=50)): return None
    return next((r for m in store.find("memory", limit=500, about="alias", subject=ql) if m.get("state", "now") == "now" and (not m.get("project") or p and m["project"] == p["id"]) and (r := store.get(m["value"])) and not r["gone"]), None)


def thing(q):
    """"open the costs brief": a record he names, not an app. None when nothing here has that name"""
    kinds = [KIND[w] for w in re.findall(r"[a-z]+", q.lower()) if KIND.get(w)]; kinds = tuple(k for x in kinds for k in ((x,) if isinstance(x, str) else x)); rest = " ".join(w for w in words(q) if w not in KIND)
    if a := alias(q): return a
    L = [r for r in named(rest or q, kinds) if r["kind"] not in ("chat", "approval", "memory", "schedule", "watch", "saved_search", "connection")] if kinds or re.match(r"(?:the|my|this|that) ", q, re.I) else []
    n = lambda r: words(missions.name(r)); return next((r for r in L if all(w in n(r) for w in words(rest))), None)


def named(q, kinds):
    """records whose name, alias or other words fit, the best fit only"""
    W, ql, best = words(q), " ".join(q.lower().split()).strip(" .!?"), {}
    if not W: return []
    if (a := alias(q)) and fits(a, kinds or ()): return [a]
    people = lambda c: words(" ".join(x.get("name", "") for x in store.find("contact", client=c, limit=20))) if c else []
    for k in kinds or (None,):
        hits = store.find(k, " ".join(W), scope="real", limit=50); found = {r["id"] for r in hits}
        for r in {r["id"]: r for r in [*hits, *(store.find(k, scope="real", limit=2000) if k in ("project", "contact", "task", "routine", "event", "decision") else [])]}.values():
            if r["kind"] in ("chat", "approval", "talk"): continue
            n = [str(x).lower() for x in (r.get("title"), r.get("name"), r.get("alias"), *(r.get("aliases") or ())) if x]; t = words(" ".join(n + [str(r.get("company") or "")]))
            if r["kind"] == "event": t = [*t, *words(" ".join(map(str, r.get("with") or []))), "meeting", "call", "appointment"]                  # "my meeting with Maya": by who is in it
            s = 4 if ql in n or " ".join(W) in n else 3 if all(w in t for w in W) else 2 if all(any(x.startswith(w) for x in t) for w in W) else 1 if r["id"] in found or r["kind"] == "project" and all(w in t + people(r["client"]) for w in W) else 0
            if s: best.setdefault(s, []).append(r)
    return best[max(best)] if best else []


def one(kind, q, slot="", closed=False):
    """the record his words mean. kind: one kind, several, or None for anything. slot = the input of the tool his answer to "which one?" fills (as a rule the kind)"""
    kinds = (kind,) if isinstance(kind, str) else tuple(kind or ()); what = kinds[0] if len(kinds) == 1 else "one"; what = {"event": "meeting", "contact": q.strip(" .?!").title()}.get(what, what); slot = slot or (kinds[0] if kinds else "what")
    if kinds == ("contact",) and re.fullmatch(r"(?:him|her|them|he|she|they|somebody|someone)", (q or "").strip(" .?!"), re.I): raise Refused("Who do you mean? Say the name.", "which", slot=slot, want="name")
    r = store.get(q) if q else None
    if r and not r["gone"] and fits(r, kinds): return r
    L = pointed(q or "", kinds)
    if L is None: L = named(q, kinds)
    alive = [r for r in L if (r.get("status") or "open") not in OVER] if not closed else L
    if kinds == ("event",) and len(alive) > 1: from . import connections as C; alive = [r for r in alive if r.get("start") and C.epoch(r.get("end") or r["start"]) > time.time()] or alive                   # what is still to come goes before what was
    if not alive and L and kinds == ("project",): which("project", L[:1], slot, f"{missions.name(L[0])} is {L[0]['status']}. Open it anyway?")
    if not alive and kinds == ("contact",) and q and (c := next((r for r in store.find("company", scope="real", limit=5000) if words(str(r.get("name") or "")) == words(q) != []), None)): return c                        # a client he knows only by the name of the business
    if not alive and kinds == ("contact",) and q and not THAT.match(q.strip(" .?!").lower()): raise Refused(f"I do not know {'anybody called ' + what if len(what.split()) < 4 else 'that person'} yet. Say: add {what if len(what.split()) < 4 else 'Sam Reed'} to my contacts.", "bad_input")
    if not alive: raise Refused(f"I found no {what} like \"{q}\"." if q and not THAT.match(q.strip(" .?!").lower()) else "I do not know which one you mean. Say its name.", "bad_input")
    if len(alive) > 1 and (len(kinds) != 1 or kinds[0] not in ("mission", "brief", "file", "memory", "schedule")): which(what, alive, slot)
    return alive[0]


# ---- after an answer, and before the next one
def heard(agent, text, out, did=None):
    """remember what the answer held, and the question it ends with"""
    m = store.get(out["mission"]) if isinstance(out.get("mission"), str) else None; t = talk(); L = missions.things(out, 30)
    if m: L = [x for s in m["steps"] if s["status"] == "done" for x in missions.things(s.get("out"), 30)] or L
    L = list({x.get("id") or x["path"]: x for x in L if x["kind"] not in ("mission", "talk") or len(L) == 1}.values()); ask = None
    if out.get("kind") == "which" or out.get("ask"): a = {**(did or {}), "slot": out.get("slot"), "choices": out.get("choices") or [], "want": out.get("want"), "yes": out.get("yes"), **(out["ask"] if isinstance(out.get("ask"), dict) else {}), "say": out["say"], "at": time.time()}; a["args"] = {**(a.get("args") or {}), **(out.get("args") or {})}; a["slot"] = a["slot"] or next((k for k, v in a["args"].items() if v and v == out.get("of")), None); ask = a if a["slot"] or a["yes"] is not None or not a["choices"] else None
    elif out.get("approval"): ask = {"approval": out["approval"], "say": out["say"], "at": time.time()}
    if m and (w := next((s for s in m["steps"] if s["status"] == "waiting"), None)): ask = {"approval": w.get("approval"), "slot": (w.get("ask") or {}).get("slot"), "choices": (w.get("ask") or {}).get("choices") or [], "mission": m["id"], "step": w["id"], "say": w["why"], "at": time.time()}
    keep(words=text, ask=ask, **({"things": L, "lists": [L, *t["lists"]][:5] if len(L) > 1 or did and did["tool"] in ("search", "file_find", "task_list") else t["lists"]} if L else {}), **({"did": [{**did, "at": time.time(), "mission": m and m["id"]}, *t["did"]][:10]} if did and out.get("ok") else {}))


YES, NO = re.compile(r"^(?:yes|yeah|yep|sure|ok(?:ay)?|do it|go(?: ahead| on)?|please do|correct|right|fine|open it)(?:,? (?:please|do it|go ahead|jarvis))?$", re.I), re.compile(r"^(?:no|nope|don'?t|do not|never ?mind|forget it|leave it|cancel(?: that| it)?|not now)(?:,? (?:thanks|thank you|jarvis))?$", re.I)
def reply(text):
    """his answer to the open question -> {"approve": id, "yes"} | {"tool", "args"} | {"mission", "step", "pick"} | {"drop": True} | None (he said something else)"""
    a, t = talk()["ask"], re.sub(r"[.!?,]+$", "", " ".join(text.split()))
    if not a or time.time() - a["at"] > KEEP / 3: return None                                   # no answer in ten minutes counts as no
    if a.get("approval") and (store.get(a["approval"]) or {}).get("status") != "waiting": return None      # answered already, with a button or on another screen
    if re.match(r"(?:and|what about|how about) \w", t, re.I): return None                          # "and tomorrow?" is the next question, no town and no name
    if re.fullmatch(r"hang ?up(?: .{0,30})?|end (?:the|this) call", t, re.I): return None          # the phone, not the open question
    if NO.match(t): return {"approve": a["approval"], "yes": False} if a.get("approval") else {"drop": True}
    if a.get("approval"): return {"approve": a["approval"], "yes": True} if YES.match(t) else None
    pick = choose(a["choices"], t)
    if not pick and a.get("yes") is not None and YES.match(t): return {"tool": a["tool"], "args": {**a["args"], **a["yes"]}}
    if not pick and a.get("want"): pick = fit(a["want"], t)
    if not pick: return None
    if a.get("mission"): return {"mission": a["mission"], "step": a["step"], "pick": pick}
    return {"tool": a["tool"], "args": {**a["args"], a["slot"]: pick}}


def choose(C, t):
    """which of the choices his words mean -> its id"""
    m = THAT.match(t.lower()); W = words(re.sub(r"\b(?:it'?s|i mean|take|use|open|the one)\b", " ", t, flags=re.I)); hit = [c for c in C if W and all(any(x.startswith(w) for x in words(c["title"])) for w in W)]
    if m and m["nth"] and not hit: i = NTH.index(m["nth"]) if m["nth"] in NTH else -1 if m["nth"] == "last" else int(re.match(r"\d+", m["nth"])[0]) - 1 if m["nth"][0].isdigit() else 99; return C[i]["id"] if C and -1 <= i < len(C) else None
    return C[0]["id"] if len(C) == 1 and YES.match(t) else hit[0]["id"] if len(hit) == 1 else None


def fit(want, t):
    """a free answer in the form the question asked for; None when it is not one"""
    from . import tools, tools_core
    if want == "time":
        if re.match(r"(?:remind|set|add|call|text|email|write|make|move|start|stop|show)\b.* ", t, re.I): return None                    # a new order that has a time in it is not the time I asked for
        t = f"at {t}" if re.fullmatch(r"\d{1,2}(?::\d\d)?(?: ?[ap]\.?m\.?)?", t, re.I) else t              # "4" is an hour here
        return t if (tools_core.clock.zone(t)[1] or tools_core.when(t)) and not tools.match(t, True) else None          # a zone nobody knows is a time too: the tool says so
    if want == "name": m = re.fullmatch(r"(?:(?:it|that)(?:'s| is) |this is )?((?:[^\W\d_][\w.'-]*)(?: [^\W\d_][\w.'-]*){0,3})", t, re.I); return m[1] if m and not tools.match(t, True) and (len(m[1].split()) < 3 or m[1].istitle()) else None
    if want in ("firm", "pack", "money", "percent"): from . import tools_deal; return tools_deal.fits(want, t)
    if want == "minutes": m = re.search(r"\d+", t); return int(m[0]) if m else None
    if want == "words": return None if re.match(r"(?:stop|cancel|never ?mind|forget it)\b", t, re.I) or (tools.match(t, True) or ("",))[0] in ("task_ask", "remind_ask", "what_name") else t             # the words of a message can be a question or an order themselves
    if re.match(r"(?:what|when|who|where|how|why|which|do|does|did|will it|is|are|was|were|am i|should|could|would|can|tell me|explain|describe)\b|i (?:just )?(?:got|made|paid|earned|spent|weigh|ran|walked|slept)\b.*\d", t, re.I): return None                # a new question, or a new thing he did, is not the answer to mine
    return None if tools.match(t, True) or re.match(r"(?:weather|play|translate|show|track|turn|connect|undo|list|flip|remind me|add an?|stop|open)\b", t, re.I) and tools.match(t) else t                # neither is a new order
