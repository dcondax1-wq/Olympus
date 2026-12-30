"""What hangs together in his work, and what was promised to whom.
  threads(p)     every tie of a project or client that a record proves: [{a, b, how, proof: {id, words, day}}]. No proof on file = no tie.
  chain(p)       the shortest way from a project to what really holds it up, over those ties only: take one away and the answer changes
  promised_all() both sides: what he promised and what others promised him, with the day, the owner, what was made for it and what is missing"""
import collections, datetime as dt, re, time
from . import connections as C, context, missions, search as S, store, tools_memory as M, tools_watch as L_, tools_work as W, when as clock
from .context import one
from .tools import Refused, tool

G, PROJ = "Missions and memory", "Projects and coding"; T = {"type": "string"}
name = missions.name; n_ = lambda n, one_, more="": f"{n} {one_ if n == 1 else more or one_ + 's'}"; cap = lambda s: s[:1].upper() + s[1:]
day = lambda t: clock.say(t, False) if t else "no day"
stems = lambda s: {S.stem(w) for w in context.words(s)} - {"by", "tomorrow", "send", "you", "she", "they", "her", "him", "new", "get"}


# ------------------------------------------------------------------ promises, both ways
THEY = re.compile(r"\b(?:she|he|they|(?-i:[A-Z][\w']+(?: [A-Z][\w']+)?)|the (?:client|owner|customer))(?:'ll| will| promised(?: me| us)?(?: to)?| agreed to| is going to| has to| needs to) (?:me |us )?(?P<what>[^.!?\n]+)", re.I); IWILL = re.compile(r"\b(?:i'll|i will|we'll|we will|i promise to|you(?:'ll| will) (?:have|get))\b (?P<what>[^.!?\n]+)", re.I); VERB = re.compile(r"^(?:send|give|bring|get|have|share|write|call|pay|sign|check|confirm|deliver|upload|provide|decide|choose|pick|approve|let|email|mail|text|tell|come back|look)\b", re.I)
KEPT = ("draft", "document", "file", "site", "version", "invoice", "brief", "report", "sheet")          # what can be the promised thing itself
TAIL = re.compile(r"[, ]+(?:by|until|before|on|for)? ?(?:the end of )?(?:today|tonight|tomorrow|(?:this |next |on )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:this|next|the) (?:week|month|end of (?:the )?week))(?: (?:morning|noon|afternoon|evening|night))?\W*$", re.I)          # the day is told on its own
def short(p): return TAIL.sub("", p["title"]).rstrip(" .") if p["due"] else p["title"].rstrip(" .")
def split(s): return re.split(r"(?<=[.!?])\s+|\n", s or "")
def approved(r): return r.get("status") not in ("draft", "unconfirmed", "to check") and r.get("confirmed") is not False and r.get("approved") is not False
def theirs(who=None, client=""):
    """what others said they would do: in his call notes, and in their own mails"""
    out = []; client = client or (who or {}).get("client") or ""; fit = lambda r: not client or r["client"] == client; mail = {str((who or {}).get("email") or "").lower()} - {""}
    L = [(r, s, S.day(r), THEY, approved(r)) for k in ("call", "note") for r in store.find(k, limit=3000, scope="real") if fit(r) for s in split(S.body(r))] + [(r, s, m["at"], IWILL, True) for r in store.find("thread", limit=3000, scope="real") if fit(r) or mail & {str(x).lower() for x in r.get("who") or []} for m in r["msgs"] if not m.get("mine") for s in split(m["text"])]
    for r, s, t, rx, ok in L:
        m = rx.search(s)
        if not m or not VERB.match(m["what"]) or M.OFF.search(s) or re.match(r"(?:i|we|you|it|this|that)\b", m[0], re.I) and rx is THEY: continue
        w = stems(m["what"]); gone = next((c for _, c, at, _, _ in L if at > t and M.OFF.search(c) and w and len(w & stems(c)) >= min(2, len(w))), None); x = M.when(m["what"], dt.datetime.fromtimestamp(t)) if re.search(r"\b(?:tomorrow|today|tonight|by|on|monday|tuesday|wednesday|thursday|friday|next)\b", m["what"], re.I) else None
        c = who or next(iter(store.find("contact", client=r["client"], limit=1)), None) if r["client"] or who else None
        got = next((n for k in ("thread", "file") for n in store.find(k, limit=2000, scope="real") if (n["client"] == r["client"] and r["client"] or mail & {str(x).lower() for x in n.get("who") or []}) and any(q.get("files") and q["at"] > t and not q.get("mine") for q in (n.get("msgs") or [])) and w & stems(" ".join(str(f) for q in n["msgs"] for f in q.get("files") or []) + " " + " ".join(q["text"] for q in n["msgs"] if q["at"] > t))), None)
        out.append({"id": r["id"], "kind": r["kind"], "title": cap(m["what"].strip()), "text": s.strip(), "owner": (c or {}).get("name") or r["client"] or "somebody", "mine": False, "client": r["client"], "at": t, "due": M.iso(x) if x else "", "status": "cancelled" if gone else "done" if got else "open", "sure": ok and not M.SOFT.search(s), "source": context.label(r), "task": None, "why": gone or "", "made": [got["id"]] if got else []})
    return out
def made_for(p, all_):
    """the thing itself, if it was made after the promise: a draft, a file, a site version with the same words"""
    w = stems(p["title"]); return [r["id"] for r in all_ if r["made"] >= p["at"] - 60 and w and len(w & stems(f"{name(r)} {r.get('type') or ''} {r['kind']} {r.get('path') or ''}")) >= min(2, len(w)) and r["id"] != p["id"]] if not p.get("made") else p["made"]
def promised_all(who=None, client=""):
    client = client or (who or {}).get("client") or ""; now = time.time(); all_ = [r for k in KEPT for r in store.find(k, scope="real", limit=2000) if not client or r["client"] in (client, "")]
    first = lambda k, c: next(iter(store.find(k, client=c, limit=1)), None) if c else None; L = []
    for p in M.promises(who): r = store.get(p["id"]) or {}; c = client or r.get("client") or ""; L.append({**p, "owner": "you", "mine": True, "client": c, "sure": p["sure"] and approved(r), "to": p["to"] if who else (first("contact", c) or {}).get("name") or p["to"]})
    L = [p for p in L if not client or p["client"] in (client, "")] + theirs(who, client)
    for p in L:
        p["made"] = made_for(p, all_); d = C.epoch(p["due"]) if p["due"] else None; p["late"] = bool(p["status"] == "open" and d and d < now); p["soon"] = bool(p["status"] == "open" and d and now <= d < now + 2 * 86400)
        p["missing"] = p["sure"] and p["status"] == "open" and not p["made"] and (p["late"] or p["soon"]); p["state"] = "a maybe, not a promise" if not p["sure"] else "cancelled later" if p["status"] == "cancelled" else "done" if p["status"] == "done" else "late, and nothing is there" if p["late"] and not p["made"] else "late" if p["late"] else "made, not marked as done" if p["made"] else "open"
    return sorted(L, key=lambda p: p["at"])


def about(what):
    """the client behind his words: a person, a project or a client's name -> (contact or None, client, name)"""
    what = re.sub(r"^(?:the |my )?(?:client |project )?", "", what.strip(" .?!"), flags=re.I)
    if not what or re.fullmatch(r"(?:this|it|that|here|this project)", what, re.I): p = context.project(); return None, (p or {}).get("client") or "", (p or {}).get("title") or ""
    r = one(("contact", "project"), what, "who"); return (r, r["client"], r["name"]) if r["kind"] == "contact" else (None, r["client"], r["title"])
@tool("promise_line", "Every promise on both sides as a timeline: who, what, until when, and what is missing", G, "read", {"who": T, "side": {"type": "string", "enum": ["both", "theirs"]}}, hear=[r"^(?:show |open )?(?:me )?(?:the |a |my )?(?:promise|promises|commitments?|obligations?) time ?line(?: (?:for|with|of) (?P<who>.+?))?$", r"^(?:show |open )?(?:me )?(?:the |a )?time ?line of (?:the |my |our |all )?(?:promises|commitments|obligations)(?: (?:for|with|to) (?P<who>.+?))?$", r"^who (?:promised|owes) what(?: (?:in|on|for|with) (?P<who>.+?))?$", r"^(?:is|are) (?:there )?(?:any |a |an )?(?:promises? |promised (?:thing|item)s? )(?:missing|late|overdue|open|not kept)(?: (?:for|with|to) (?P<who>.+?))?$", r"^(?:did|have) (?:i|we) (?:keep|kept) (?:all )?(?:my|our|every) promises?(?: (?:to|for|with) (?P<who>.+?))?$"])
def promise_line(ctx, who="", side="both"):
    c, client, title = about(who) if who else (None, "", ""); L = [p for p in promised_all(c, client) if side == "both" or not p["mine"]]; sure = [p for p in L if p["sure"]]; bad = [p for p in sure if p["missing"]]; late = [p for p in sure if p["late"] and p not in bad]; soft = [p for p in L if not p["sure"]]
    until = lambda p: f"until {day(C.epoch(p['due']))}" if p["due"] else "no day named"; who_ = lambda p: "you" if p["mine"] else p["owner"]
    rows = [{"day": day(p["at"]), "who": who_(p), "to": (p.get("to") or "") if p["mine"] else "you", "what": short(p), "until": day(C.epoch(p["due"])) if p["due"] else "", "state": p["state"], "words": p["text"], "source": p["source"], "id": p["id"], "task": p["task"], "made": p["made"]} for p in L]
    if not L: return {"say": f"I found no promise{' about ' + title if title else ''} in your call notes and mails.", "rows": [], "items": [], "missing": []}
    if side == "theirs" and sure: p = sure[-1]; return {"say": f"{p['owner']} promised: " + "; ".join(f"{short(p)}, {until(p)}" + (f" ({p['state']})" if p["state"] != "open" else "") + f". Source: {p['source']}" for p in sure[::-1][:4]) + "." + (f" Only a maybe: {'; '.join(map(short, soft[:2]))}." if soft else ""), "rows": rows, "items": [store.get(p["id"]) for p in sure[:6]], "missing": [short(p) for p in bad]}
    say = f"{n_(len(sure), 'promise')}{' about ' + title if title else ''}: {n_(sum(p['mine'] for p in sure), 'yours', 'yours')}, {sum(not p['mine'] for p in sure)} from others." if sure else f"No firm promise{' about ' + title if title else ''}."
    if bad: say += " Careful: " + "; ".join(f"{who_(p)} promised \"{short(p)}\", {until(p)}, and I find {'nothing made for it' if p['mine'] else 'no sign of it'}" for p in bad[:3]) + "."
    if late: say += " Late, but the thing exists: " + "; ".join(map(short, late[:2])) + "."
    if not bad and not late and sure: say += " Nothing is missing."
    if off := [p for p in sure if p["status"] == "cancelled"]: say += f" Cancelled later: {'; '.join(map(short, off[:2]))}."
    return {"say": say + (f" Only a maybe: {'; '.join(map(short, soft[:2]))}." if soft else ""), "rows": rows, "items": [r for i in dict.fromkeys([i for p in bad + sure for i in (p["task"], p["id"], *p["made"]) if i]) if (r := store.get(i))][:12], "missing": [{"id": p["id"], "what": short(p), "who": who_(p), "due": p["due"]} for p in bad]}
@tool("promise_theirs", "What somebody promised you, with the day and the source", G, "read", {"who": T}, need=["who"], hear=[r"^what (?:did|has|does) (?P<who>(?!i\b|we\b|you\b|it\b).+?) (?:promised?|agreed? to (?:send|give|do))(?: (?:me|us|to me|to us|to send(?: us| me)?))?$", r"^what (?:does|do) (?P<who>(?!i\b|we\b|you\b|it\b).+?) still (?:have to|need to) (?:send|give|do)(?: (?:me|us))?$"])
def promise_theirs(ctx, who): return promise_line(ctx, who, "theirs")
def missed(w, now):
    """for the lookout: a promise, his or theirs, whose day is near or over while nothing is there; each once per day it slips"""
    return [{"key": f"{p['id']}:{short(p).lower()[:60]}:{'late' if p['late'] else 'soon'}", "say": f"{'You' if p['mine'] else p['owner']} promised \"{short(p)}\"" + (f", until {day(C.epoch(p['due']))}" if p["due"] else "") + (". That day is over" if p["late"] else ". That is close") + f", and I find {'nothing made for it' if p['mine'] else 'no sign of it'}.", "ref": p["task"] or p["id"], "saw": p["text"], "urgent": p["late"] and p["mine"]} for p in promised_all(None, w.get("client") or "") if p["missing"]]
L_.LOOK["promise"] = missed
@tool("watch_promises", "Tell him before a promise is missed, his own or somebody else's", G, "write", {}, hear=[L_.TELL + r" (?:a|any|my|one of my) promises? (?:is|are|gets?|goes) (?:about to be )?(?:missed|late|missing|overdue|broken|close|due)$", r"^(?:watch|keep an eye on|look after) (?:my|our|the|all) promises$", r"^warn me before i (?:miss|break|forget) (?:a|any) promise$"])
def watch_promises(ctx): p = context.project(); w = L_.keep("promise", "a promise is close and nothing is there" + (f" for {p['title']}" if p else ""), p, every=600, key=p["id"] if p else "all"); n = len(missed(w, time.time())); return {"say": f"I tell you two days before a promise is due, yours or theirs, when I find nothing made for it{', for ' + p['title'] if p else ''}. A maybe or a cancelled one does not count. " + (f"Right now {n} {'is' if n == 1 else 'are'} close or late." if n else "Right now none is close."), "lookout": w}


# ------------------------------------------------------------------ the map: ties with their proof
HOW = {"about": "tied by you", "from": "comes from", "for": "was made for", "next": "comes next"}; MAP = ("project", "contact", "call", "thread", "decision", "draft", "site", "invoice", "task", "event", "document", "proposal", "note", "check", "opportunity", "brief")
def proof(r, words, at=None): return {"id": r["id"], "title": name(r), "words": words, "day": dt.date.fromtimestamp(at or r["made"]).isoformat()}
def near(p):
    """everything of this project or client"""
    c = p["client"]; tied = {r["id"] for r in store.linked(p["id"])}; return {r["id"]: r for r in [p, *(r for k in MAP for r in store.find(k, scope="real", limit=2000) if r.get("project") == p["id"] or c and r["client"] == c or r["id"] in tied)]}
def threads(p):
    N = near(p); out = []; add = lambda a, b, how, pr: a != b and out.append({"a": a, "b": b, "how": how, "proof": pr}); by = collections.defaultdict(list); [by[str(r["source"])].append(r) for r in N.values() if r["source"]]
    who = [r for r in N.values() if r["kind"] == "contact"]; talk = {str(r["source"]): r for r in N.values() if r["kind"] in ("call", "thread", "event", "note") and r["source"]}
    for r in list(N.values()):
        if r.get("project") == p["id"]: add(p["id"], r["id"], "belongs to it", proof(r, f"{name(r)} is filed under {name(p)}"))
        src = store.get(str(r["source"])) if str(r["source"]).count("_") == 1 else None; src = src or talk.get(str(r["source"]))
        if src and src["id"] != r["id"] and (src["id"] in N or not src["gone"]): N.setdefault(src["id"], src); said = next((s.strip() for s in split(S.body(src)) if len(stems(s) & stems(name(r))) >= 2), ""); add(r["id"], src["id"], "comes from", proof(src, f"\"{said}\"" if said else f"noted from {name(src)}"))
        for i in r.get("after") or []:
            if (x := store.get(i)) and not x["gone"]: N.setdefault(i, x); add(r["id"], i, "waits for", proof(r, f"\"{name(x)}\" comes first", r["at"]))
        if r["kind"] == "event" and r.get("with"): [add(c["id"], r["id"], "takes part in", proof(r, "with " + ", ".join(r["with"]))) for c in who if c["name"] in r["with"]]
        if p["client"] and r["client"] == p["client"] and r["id"] != p["id"] and r.get("project") in (None, "", p["id"]): add(p["id"], r["id"], {"contact": "is for", "invoice": "is billed with", "site": "is the website of", "draft": "is written for", "decision": "was decided for"}.get(r["kind"], "is about"), proof(r, f"both are filed under the client {p['client']}"))
    with store.db() as c:
        for a, b, rel, at in c.execute("SELECT a, b, rel, at FROM links").fetchall():
            if a in N and b in N: add(a, b, HOW.get(rel, rel), {"id": a, "title": name(N[a]), "words": f"tied on {day(at)}", "day": dt.date.fromtimestamp(at).isoformat(), "link": rel})
    seen, L = set(), []
    for e in sorted(out, key=lambda e: e["how"].startswith(("is about", "is filed"))):
        k = frozenset((e["a"], e["b"])); (k in seen and e["how"] != "waits for") or (seen.add(k), L.append(e))
    return N, L


def end(t):
    """what stops this one by itself -> (words, whose turn) or None: a task that nobody can start, a day that is over, a paused project, a red check"""
    if t["kind"] == "task" and t.get("status") != "done":
        k = W.stuck(t)
        if k and k[0] != "after": return k[1], turn(k[2], t)
        d = W.due(t)
        if not k and d and d < time.time(): return f"should have been done {day(d)}", t.get("owner") or "you"
    if t["kind"] == "check" and (t.get("status") in ("failed", "red") or t.get("ok") is False): return "is red", "you"
    if t["kind"] == "invoice" and t.get("due") and t.get("status") == "late": return "is not paid", t["client"]
def turn(who, r):
    """"the photos from Maya" -> Maya Cole: whose turn it is, by name when the words hold one we know"""
    if who == "you": return who
    L = store.find("contact", client=r["client"], limit=20) if r["client"] else []; return next((c["name"] for c in [*L, *store.find("contact", scope="real", limit=2000)] if c["name"].split(" ")[0].lower() in who.lower().split()), who if re.fullmatch(r"(?:[A-Z][\w.&'-]*)(?: [A-Z&][\w.&'-]*)*", who) else "somebody else")
def chain(p):
    """[(record, tie that led here)], from the project to the nearest thing that really stops it; [] = nothing proven"""
    N, E = threads(p); step = collections.defaultdict(list)
    for e in E:
        if e["how"] == "waits for": step[e["a"]].append((e["b"], e))
        elif N[e["b"] if e["a"] == p["id"] else e["a"]]["kind"] in ("task", "check", "invoice") and p["id"] in (e["a"], e["b"]): step[p["id"]].append((e["b"] if e["a"] == p["id"] else e["a"], e))
    goal = lambda i: end(N[i]); Q, seen = collections.deque([[(p["id"], None)]]), {p["id"]}; found = []
    while Q:
        path = Q.popleft(); i = path[-1][0]
        if i != p["id"] and goal(i): found.append(path); continue
        [(seen.add(j), Q.append([*path, (j, e)])) for j, e in step[i] if j not in seen and N[j].get("status") != "done"]
    best = min(found, key=lambda q: (len(q), W.due(N[q[-1][0]]) or 9e15, -len(E)), default=[]); return N, E, [(N[i], e) for i, e in best], found


def pick(what):
    if re.fullmatch(r"(?:this|it|that|this project|the project|)", what.strip(), re.I):
        p = context.project() or next((p for p in store.find("project", scope="real", limit=50) if p.get("status", "active") == "active"), None)
        if not p: raise Refused("Which project?", "which", slot="project", want="name", choices=[])
        return p
    r = one(("project", "contact"), what, "project"); return r if r["kind"] == "project" or not r["client"] else next((p for p in store.find("project", scope="real", client=r["client"], limit=5)), r)
@tool("work_map", "A map of one project or client: people, calls, decisions, tasks, website, invoices, and the proof for every tie", PROJ, "read", {"project": T}, hear=[r"^(?:show |open |draw )?(?:me )?(?:the |a |my )?(?:work )?map (?:of|for) (?:my work (?:for|on|with) )?(?:the |my )?(?P<project>.+?)$", r"^(?:show |open |draw )?(?:me )?(?:the |a |my )?(?:private )?map of my work$", r"^(?:what|how) (?:is|are|does|do) (?:everything|all|it all) (?:(?:tied|connected|linked) )?(?:to|in|with|around) (?:the |my )?(?P<project>.+?)(?: (?:connected|tied together|hang together|fit together))?$"])
def work_map(ctx, project=""):
    p = pick("" if re.fullmatch(r"my work", project or "", re.I) else project); N, E = threads(p); K = collections.Counter(r["kind"] for r in N.values() if r["id"] != p["id"]); word = {"contact": ("person", "people"), "event": ("appointment", ""), "thread": ("mail", ""), "draft": ("draft", ""), "site": ("website", "")}
    if not E: return {"say": f"Nothing on file is tied to {name(p)} yet.", "nodes": [{"id": p["id"], "kind": p["kind"], "title": name(p)}], "ties": [], "items": [p]}
    used = {i for e in E for i in (e["a"], e["b"])}; nodes = [{"id": r["id"], "kind": r["kind"], "title": name(r), "status": r.get("status") or "", "stop": (end(r) or [""])[0]} for r in N.values() if r["id"] in used]
    return {"say": f"{name(p)}: {n_(len(nodes) - 1, 'thing')} hang{'s' * (len(nodes) == 2)} on it: " + ", ".join(n_(n, *(word.get(k) or (k, ""))) for k, n in K.most_common(6)) + f". {n_(len(E), 'tie')}, each with its proof.", "center": p["id"], "nodes": nodes, "ties": E, "items": [p, *(N[n["id"]] for n in nodes if n["id"] != p["id"])][:12]}
@tool("why_late", "Why something is late: the shortest chain to what really holds it up, each step with its proof", PROJ, "read", {"project": T}, hear=[r"^why (?:is|are) (?:the |my |our )?(?P<project>.+?) (?:so )?(?:delayed|late|behind(?: schedule)?|taking (?:so|this) long|not (?:done|finished) (?:yet|already))$", r"^what(?:'s| is) (?:delaying|slowing down|holding) (?:the |my |our )?(?P<project>.+?)(?: (?:up|back))?$"])
def why_late(ctx, project=""):
    p = pick(project); N, E, L, found = chain(p)
    if p.get("status") == "paused": return {"say": f"{name(p)} is paused, by your own word.", "chain": [], "items": [p]}
    if not L: return {"say": f"I can prove nothing that holds up {name(p)}. No open task of it is late or waits for anybody.", "chain": [], "items": [p], "owner": None}
    last = L[-1][0]; words, who = end(last); steps = [{"id": r["id"], "kind": r["kind"], "title": name(r), "how": e and e["how"], "proof": e and e["proof"]} for r, e in L]
    said = next((q for q in theirs(None, p["client"]) if q["status"] == "open" and stems(q["title"]) & stems(last.get("waits") or "")), None) if last.get("waits") and p["client"] else None
    if steps[-1]["proof"] and last.get("waits"): steps[-1]["proof"] = proof(last, f"\"waits for {last['waits']}\" stands in it", last["at"]) if steps[-1]["how"] != "waits for" else steps[-1]["proof"]
    if said: src = store.get(said["id"]); steps.append({"id": src["id"], "kind": src["kind"], "title": name(src), "how": "was promised in", "proof": proof(src, f"\"{said['text']}\"", said["at"])}); L.append((src, None))
    say = f"{name(p)}: " + ", which waits for ".join(f"\"{name(r)}\"" for r, _ in (L[1:-1] if said else L[1:])) + f". The last one {words}. It is {'your' if who == 'you' else who + chr(39) + 's'} turn." if len(L) - bool(said) > 2 else f"{name(p)}: \"{name(last)}\" {words}. It is {'your' if who == 'you' else who + chr(39) + 's'} turn."
    return {"say": say + " Proof: " + "; ".join(f"{s['proof']['words']} ({s['proof']['title']}, {store.nice(dt.date.fromisoformat(s['proof']['day']), '%b %d')})" for s in steps[1:]) + "." + (f" {n_(len(found) - 1, 'other thing')} also holds it up." if len(found) == 2 else f" {len(found) - 1} other things also hold it up." if len(found) > 2 else ""), "chain": steps, "owner": who, "items": [r for r, _ in L[::-1]], "more": [name(N[q[-1][0]]) for q in found if q[-1][0] != last["id"]]}
@tool("untie", "Take one tie apart: a task that no longer waits, a decision that does not belong there; both things stay", G, "write", {"a": T, "b": T}, need=["a", "b"], hear=[r"^(?:un ?tie|un ?link|disconnect|separate) (?P<a>.+?) (?:from|and) (?P<b>.+?)$", r"^(?P<a>.+?) (?:no longer|does not|doesn't|do not|don't) (?:waits?|depends?|needs? to wait)(?: any ?more)? (?:for|on) (?P<b>.+?)(?: any ?more)?$", r"^(?P<a>.+?) (?:does not|doesn't|no longer) belongs? to (?P<b>.+?)(?: any ?more)?$"])
def untie(ctx, a, b):
    x = one("task", a, "a") if context.named(a, ("task",)) else one(None, a, "a"); cut = []
    if x.get("waits") and stems(x["waits"]) & stems(b) and not any(stems(b) <= stems(name(store.get(i) or {})) for i in x.get("after") or []): was = x["waits"]; x = store.put("task", {"waits": ""}, id=x["id"], by="owner"); return {"say": f"{name(x)} no longer waits for {was}.", "items": [x]}
    y = next((r for i in x.get("after") or [] if (r := store.get(i)) and stems(b) & stems(name(r))), None) or one(None, b, "b")
    for r, o in ((x, y), (y, x)):
        if o["id"] in (r.get("after") or []): r = store.put(r["kind"], {"after": [i for i in r["after"] if i != o["id"]]}, id=r["id"], by="owner"); cut.append(f"{name(r)} no longer waits for {name(o)}")
        if r.get("project") == o["id"]: r = store.put(r["kind"], {"project": ""}, id=r["id"], by="owner"); cut.append(f"{name(r)} is no longer filed under {name(o)}")
    with store.db() as c: n = c.execute("DELETE FROM links WHERE (a=? AND b=?) OR (a=? AND b=?)", (x["id"], y["id"], y["id"], x["id"])).rowcount
    if n and not cut: cut.append(f"{name(x)} and {name(y)} are no longer tied")
    if not cut: raise Refused(f"{name(x)} and {name(y)} are not tied to each other by hand" + (f"; they only share the client {x['client']}" if x["client"] and x["client"] == y["client"] else "") + ".", "bad_input")
    return {"say": "; ".join(cut) + ". Both stay as they are.", "items": [x, y]}
