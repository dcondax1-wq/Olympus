"""The three agents as one team: a job changes hands with its brief and its proof, reports come home, opinions are laid side by side, a second opinion is checked before it touches a paper,
nobody passes a job on for ever, and a failed hand-over can be read back. Tests: tests/catalog/test_team.py"""
import datetime as dt, difflib, re, time
from . import brain, context, missions, planner, search as S, store, tools, tools_docs as D
from .tools import Refused, also, tool
from .tools_core import one
from .tools_missions import mine

T = {"type": "string"}; LONG = {"type": "string", "maxLength": 40000}; ME, TEAM = "Missions and memory", "AI collaboration"; WHO = ("jarvis", "friday", "edith"); ANY = (*missions.OPEN, "paused", "done", "partly", "failed", "cancelled")
A_ = r"(?P<who>edith|friday|jarvis)"; n_ = lambda n, w, p="": f"{n:,} {w if n == 1 else p or w + 's'}"; names = lambda L: L[0] if len(L) == 1 else f"{', '.join(L[:-1])} and {L[-1]}" if L else ""
low = lambda s: s[:1].lower() + s[1:] if s[1:2].islower() else s
clock_ = lambda t: store.nice(dt.datetime.fromtimestamp(t), "%a %b %d, %I:%M %p"); words_of = lambda s: s["say"] or (tools.TOOLS.get(s["tool"]) or {}).get("say") or s["tool"]
def newest(who, states=ANY, other=True): return next((m for m in store.find("mission", scope="real", limit=300) if m["agent"] == who and m["status"] in states and (other or m.get("from"))), None)


# ------------------------------------------------------------------ a job goes over, with the paper and the proof chosen for it
def old(r):
    """may this still be used? A permission with a last day that is over is no permission"""
    u = r.get("until"); return bool(u) and (u if isinstance(u, (int, float)) else dt.datetime.fromisoformat(u).timestamp()) < time.time() or r.get("allowed") is False
def proof(d, project):
    """what belongs to this paper: decisions, promises and calls of the same client or project; (what may go along, what may not, and why)"""
    c = d["client"] or (project or {}).get("client") or ""; L = [r for k in ("decision", "call", "note", "permission") for r in store.find(k, scope="real", limit=100) if (c and r["client"] == c) or project and r.get("project") == project["id"]]
    P = [r for r in L if r["kind"] == "permission"]; ended = [r for r in P if old(r)]; go, stay = [], []
    for r in L:
        if r["kind"] == "permission": continue
        why = "it is private" if S.hidden(r) or r.get("private") else "the permission for it is over" if old(r) or any(r["id"] in (p.get("covers") or []) for p in ended) else ""; (stay if why else go).append((r, why))
    return [r for r, _ in go][:8], stay, [p for p in ended if not p.get("covers")]


@tool("agent_give", "Let another agent finish a paper: it gets the paper and the proof chosen for it, nothing private", TEAM, "write", {"who": {**T, "enum": list(WHO)}, "what": T}, need=["who", "what"], hear=[rf"^(?:have|let|get|ask|tell|make) {A_} (?:to )?(?:finish|complete|take over|continue|go on with|work on) (?P<what>(?:this|that|the|my|our) .+)$", rf"^(?:give|hand|pass)(?: over)? (?P<what>(?:this|that|the|my|our) .+?) (?:over )?to {A_}(?: to finish)?$"])
def agent_give(ctx, who, what):
    d = D.doc(what); p = context.project(); go, stay, ended = proof(d, p)
    m = missions.start(f"{who.upper()} finishes {d['title']}"[:80], [missions.step("pack", "team_pack", {"doc": d["id"], "proof": [r["id"] for r in go]}, say=f"Hand {d['title']} over with its proof"), missions.step("gaps", "doc_gaps", {"what": d["id"]}, ["pack"], say="Look for what is still missing", may=True), missions.step("rest", "team_rest", {"doc": d["id"]}, ["pack", "gaps"], say="Say what is finished and what is not")],
                       who, goal=f"Finish {d['title']}", source="said", own=True, client=d["client"], **{"from": ctx["agent"], "handed": f"{d['title']} and {n_(len(go), 'piece')} of proof"}, **({"project": p["id"]} if p else {}))
    store.log(ctx["agent"], f"{ctx['agent'].upper()} handed over: {d['title']} to {who.upper()}", ref=m["id"]); store.link(m["id"], d["id"], "about"); r = planner.follow(m["id"], 3); out = f" Left out: {names([missions.name(x)[:60] + ', because ' + w for x, w in stay[:3]])}." if stay else ""
    return {**r, "say": r["say"] + out, "who": who, "went": [x["id"] for x in go], "stayed": [{"id": x["id"], "why": w} for x, w in stay], "mission": m["id"]}
@tool("team_pack", "The hand-over itself: look at every permission once more, then pack the paper and its proof", TEAM, "write", {"doc": T, "proof": {"type": "array", "items": T}}, need=["doc"])
def team_pack(ctx, doc, proof=()):
    d = store.get(doc); L = [r for i in proof if (r := store.get(i)) and not r["gone"]]; now = [r for r in L if not old(r)]; P = [x for x in store.find("permission", scope="real", limit=100) if d["client"] and x["client"] == d["client"] and old(x)]
    now = [r for r in now if not any(r["id"] in (x.get("covers") or []) for x in P)]; lost = [r for r in L if r not in now]
    if P and any(not x.get("covers") for x in P): x = next(x for x in P if not x.get("covers")); raise Refused(f"Stopped before anything went over: the permission \"{x['title']}\" of this client ended {clock_(dt.datetime.fromisoformat(x['until']).timestamp()) if isinstance(x.get('until'), str) else 'already'}. Ask them again, then say try again.", "denied")
    m = store.get(ctx["mission"] or "") or {}; k = store.put("handoff", {"title": d["title"], "doc": d["id"], "of_rev": d["rev"], "from": m.get("from", ctx["agent"]), "to": ctx["agent"], "proof": [r["id"] for r in now], "left": [r["id"] for r in lost], "mission": ctx["mission"]}, key=f"handoff:{ctx['mission'] or d['id']}", client=d["client"], by=ctx["agent"])
    return {"say": f"{ctx['agent'].upper()} has {d['title']} and {n_(len(now), 'piece')} of proof" + (f"; {names([missions.name(r)[:50] for r in lost])} stayed behind, its permission ended before the hand-over" if lost else "") + ".", "handoff": k["id"], "items": [{"id": r["id"], "kind": r["kind"], "title": missions.name(r)[:120]} for r in now], "lost": [r["id"] for r in lost]}
@tool("team_rest", "What of a handed-over paper is finished, and what only he can add", TEAM, "read", {"doc": T}, need=["doc"])
def team_rest(ctx, doc):
    d = store.get(doc); o = next((s.get("out") for s in reversed((store.get(ctx["mission"] or "") or {}).get("steps", [])) if s["tool"] == "doc_gaps" and s["status"] == "done"), None) or {}; G = o.get("gaps") or o.get("missing") or []; tell = lambda g: g if isinstance(g, str) else g.get("say") or g.get("title") or g.get("what") or str(g)
    return {"say": f"{d['title']} is with {ctx['agent'].upper()}. " + (f"Still missing: {'; '.join(tell(g).rstrip('.') for g in G[:4])}." if G else (o.get("say") or "I found nothing missing in it.").split("\n")[0]) + " Nothing was sent to the client.", "items": [{"id": d["id"], "kind": "doc", "title": d["title"]}], "gaps": G}


# ------------------------------------------------------------------ the report comes home
@tool("report_back", "Bring the finished work of another agent to the mission or project it was for; half a report is called half", TEAM, "write", {"who": {**T, "enum": list(WHO)}, "to": T}, need=["who"], hear=[rf"^(?:bring|get|fetch|show|give)(?: me)? {A_}(?:'s)? (?:last |latest |finished )?(?:report|result|results|answer|work|findings)(?: back)?(?: (?:here|to me|to this (?:mission|project)))?$", rf"^what did {A_} (?:find|find out|come back with|report)$"])
def report_back(ctx, who, to=""):
    m = newest(who, ("done", "partly", "running", "waiting", "queued", "paused", "failed"))
    if not m: raise Refused(f"{who.upper()} has no work here to bring back.", "bad_input")
    S_ = m["steps"]; got = [s for s in S_ if s["status"] == "done"]; miss = [s for s in S_ if s["status"] != "done"]; whole = not miss
    if not got: raise Refused(f"{who.upper()} has nothing to show yet: {m['title']} is {m['status']}" + (f", {low(words_of(miss[0]))}: {miss[0].get('why') or 'not done yet'}" if miss else "") + ".", "not_ready")
    home = store.get(to) if to else next((x for x in (store.get(m.get("origin") or ""), *(store.get(t["id"]) for t in context.talk()["things"] if t.get("id")), context.project()) if x and x["id"] != m["id"] and x["kind"] in ("mission", "project")), None)
    text = m.get("answer") or "\n".join((s["out"].get("say") or "").split("\n")[0] for s in got); items = list({x.get("id") or x.get("path"): x for s in got for x in missions.things(s.get("out"), 12)}.values())
    r = store.put("report", {"title": f"{who.upper()}: {m['title']}"[:120], "text": text, "from": m["id"], "agent": who, "whole": whole, "missing": [{"say": words_of(s), "why": s.get("why") or s["status"]} for s in miss], "when": m.get("ended") or m["at"]}, key=f"report:{m['id']}", client=m["client"], by=who); store.link(r["id"], m["id"], "from")
    if home: store.link(r["id"], home["id"], "in"); home["kind"] == "mission" and store.put("mission", {"reports": sorted({*(home.get("reports") or []), r["id"]})}, id=home["id"], by=ctx["agent"], keep=False)
    return {"say": f"{who.upper()}'s {'report' if whole else 'report so far, not finished'} on {m['title']}" + (f", now with {home['title']}" if home else "") + f": {text[:600]}" + ("" if whole else f"\nStill missing, {len(miss)} of {n_(len(S_), 'part')}: " + "; ".join(f"{words_of(s)} ({(s.get('why') or s['status']).rstrip('.')})" for s in miss[:4]) + "."), "whole": whole, "report": r["id"], "home": home and home["id"], "items": [{"id": r["id"], "kind": "report", "title": r["title"]}, *items[:10]]}


# ------------------------------------------------------------------ every agent on its own, at most once each
DELEGATE = {"agents_each", "agent_give", "agent_take", "mission_do", "routine_run"}
def ceiling(name, args, mission=None):
    m = store.get(mission or "")
    if m and m.get("ceiling") and name in DELEGATE: raise Refused("This job was given out once and stays where it is: an agent that got it cannot give it on.", "denied")
tools.GUARDS.append(ceiling)
@tool("agents_each", "Ask each agent on its own, without them seeing each other's answer, within today's AI budget", TEAM, "write", {"what": LONG}, need=["what"], hear=[r"^(?:ask|have|let|get) (?:each|every|all)(?: (?:of|the|my|three))* agents? (?:to )?(?:investigate|look into|look at|check|research|answer|think about|work on)(?: independently| alone| separately)?(?: |: ?|, ?)(?P<what>.+?)(?: independently| separately)?$", r"^(?:ask|have|let|get) (?:each|every|all)(?: (?:of|the|my|three))* agents? (?:to )?(?:investigate|look into it|look|check|answer)(?: independently| alone| separately)?$"])
def agents_each(ctx, what):
    left = missions.limits()["ai"] - missions.spent()["ai"]; L = list(WHO)[:max(0, left)]
    if not L: raise Refused(f"Today's {missions.limits()['ai']} questions to an AI are used up, so I ask nobody. It starts again at midnight.", "limit")
    m = missions.start(f"Each agent alone: {what}"[:80], [*[missions.step(w, "agent_look", {"who": w, "what": what}, by=w, say=f"{w.upper()} looks at it alone", may=True) for w in L], missions.step("join", "agents_compare", {"about": what}, L, any=True, say="Lay the answers side by side")], ctx["agent"], goal=what, source="said", own=True, ceiling=1); r = planner.follow(m["id"], len(L) + 1)
    return {**r, "say": r["say"] + (f"\nThe budget for today allows only {n_(len(L), 'question')} more, so {names([w.upper() for w in WHO if w not in L])} {'was' if len(WHO) - len(L) == 1 else 'were'} not asked." if len(L) < len(WHO) else ""), "mission": m["id"], "asked": L}
@tool("agent_look", "One agent's own answer, kept with its date and what it is based on", TEAM, "write", {"who": {**T, "enum": list(WHO)}, "what": LONG}, need=["who", "what"])
def agent_look(ctx, who, what):
    a = brain.ask(what, who, {"kind": "quick"})
    if a["route"] in ("none", "kept", "refused", "page"): raise Refused(a.get("say") or "No AI answered.", "not_ready" if a["route"] != "refused" else "denied")
    r = store.put("advice", {"title": f"{who.upper()}: {what}"[:120], "agent": who, "about": what, "text": a["say"], "based": [s.get("title") or s.get("url") for s in a.get("sources") or []] or [a.get("from") or a["route"]], "as_of": dt.date.today().isoformat()}, key=f"advice:{who}:{what.lower()[:80]}", by=who)
    return {"say": a["say"], "advice": r["id"], "route": a["route"]}


# ------------------------------------------------------------------ two opinions, side by side; what they do not agree on stays open
MON = "january february march april may june july august september october november december".split(); WD = "monday tuesday wednesday thursday friday saturday sunday".split()
DAYS_ = re.compile(rf"\b(\d{{4}}-\d\d-\d\d)\b|\b((?:{'|'.join(m[:3] for m in MON)})[a-z]*\.? \d{{1,2}})(?:st|nd|rd|th)?\b|\b({'|'.join(WD)})\b", re.I); NUM_ = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?[km]?\b|\b\d+(?:[.,]\d+)?\s?(?:%|percent|hours?|days?|weeks?|clients?|pages?|euros?|dollars?)", re.I); NO_ = re.compile(r"\b(?:wait|not yet|do not|don't|later|postpone|hold|too early|no launch|against)\b", re.I); YES_ = re.compile(r"\b(?:launch|go|ready|start|publish|ship|yes)\b", re.I)
def day_of(s):
    if re.match(r"\d{4}-", s): return s
    if m := re.match(r"([A-Za-z]{3})[a-z]*\.? (\d+)", s):
        k = next((i for i, x in enumerate(MON) if x.startswith(m[1].lower())), None)
        return f"{MON[k].title()} {int(m[2])}" if k is not None else s
    return s.title()
def facts_of(t): return {"days": sorted({day_of(next(g for g in m.groups() if g)) for m in DAYS_.finditer(t)}), "numbers": sorted({re.sub(r"\s+", " ", m[0].lower()) for m in NUM_.finditer(t)}), "stand": "no" if NO_.search(t) else "yes" if YES_.search(t) else ""}
@tool("agents_compare", "Lay the opinions of the agents side by side: what each is based on, what they agree on, and what stays open", TEAM, "read", {"about": LONG}, need=["about"], hear=[r"^compare (?:the |my |both |all )*(?:two |three |both )?(?:of the )?agents?'?s? (?P<about>.+?)(?: recommendations?| advice| opinions?| answers?| views?)?$", r"^(?:where|what) do (?:the|my) agents (?:disagree|not agree)(?: (?:on|about) (?P<about>.+))?$"])
def agents_compare(ctx, about):
    W = [w[:5] for w in context.words(re.sub(r"\b(?:recommendations?|advice|opinions?|answers?)\b", "", about))]; L = {}
    for r in store.find("advice", scope="real", limit=200):
        if all(w in f"{r['about']} {r['text']}".lower() for w in W): L.setdefault(r["agent"], r)
    if len(L) < 2: raise Refused((f"Only {next(iter(L)).upper()} has said something about {about}." if L else f"No agent has said anything about {about} yet.") + f" Say: ask each agent to investigate {about}.", "bad_input")
    X = [{"agent": w, "say": L[w]["text"], "based": L[w].get("based") or [], "as_of": L[w].get("as_of") or "", "id": L[w]["id"], **facts_of(L[w]["text"])} for w in WHO if w in L]; open_ = []; cap = lambda x: x["agent"].upper()
    same = lambda k: len({tuple(x[k]) if isinstance(x[k], list) else x[k] for x in X if x[k]}) < 2
    if not same("stand"): open_.append("whether to go ahead: " + ", ".join(f"{cap(x)} says {'wait' if x['stand'] == 'no' else 'go'}" for x in X if x["stand"]))
    if not same("days"): open_.append("the date: " + ", ".join(f"{cap(x)} says {names(x['days'])}" for x in X if x["days"]))
    if not same("numbers"): open_.append("the numbers: " + ", ".join(f"{cap(x)} has {names(x['numbers'][:3])}" for x in X if x["numbers"]))
    ages = {x["as_of"] for x in X if x["as_of"]}; stale = len(ages) > 1; nd = lambda d: store.nice(dt.date.fromisoformat(d), "%b %d")
    who_when = [f"{cap(x)} {nd(x['as_of'])}" for x in X if x["as_of"]]
    return {"say": "\n".join(f"{cap(x)}{', from ' + nd(x['as_of']) if x['as_of'] else ''}: {x['say'][:260]}" + (f" Based on: {names([str(b)[:50] for b in x['based'][:3]])}." if x["based"] else " It names no proof.") for x in X) + ("\nStill open, I do not decide it: " + "; ".join(open_) + "." if open_ else "\nThey say the same on the date, the numbers and whether to go ahead.")
            + (f"\nCareful: they did not look on the same day ({names(who_when)}). The older one may only be out of date; ask it again before you choose." if stale else ""), "views": X, "open": open_, "other_days": stale, "items": [{"id": x["id"], "kind": "advice", "title": f"{cap(x)}: {about}"} for x in X]}


# ------------------------------------------------------------------ a second opinion is checked before it touches the paper
FIG = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)?\s?%|\b\d{2,}[\d,]*(?:\.\d+)?\b"); figs = lambda t: {re.sub(r"[\s,]", "", x).rstrip(".") for x in FIG.findall(t or "")}
def last_review(what=""):
    """(mission, what GPT said, the text it was given, the facts, the paper as it is now)"""
    for m in store.find("mission", scope="real", limit=200):
        if s := next((s for s in m["steps"] if s["tool"] == "review_work" and s["status"] == "done"), None):
            d = next((r for r in store.linked(m["id"], kind="doc") if not r["gone"]), None)
            if not what or d and all(w in d["title"].lower() for w in context.words(what)): return m, s["out"], s["args"].get("draft") or "", s["args"].get("facts") or [], d
    raise Refused("GPT has not reviewed a paper of yours yet. Say: ask GPT to review the proposal.", "bad_input")
def fresh(d):
    """the paper as it is this minute: a file is read again"""
    return D.take(f) if d and d.get("path") and (f := next((r for r in store.find("file", scope="real", limit=5000) if r.get("path") == d["path"]), None)) else store.get(d["id"]) if d else None
def judge(o, draft, facts, now):
    """[{what, new, old, ok, why}]: each change GPT proposes, held against the paper, the facts it was given, and the paper as it is now"""
    known = figs(draft + "\n" + "\n".join(facts)); out = []; new = (o.get("rewrite") or "").strip()
    if new:
        def pairs():                                                                        # lines that were changed one for one are judged one by one, so a bad line does not take a good one with it
            for tag, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes(): yield from ([(tag, i + n, i + n + 1, k + n, k + n + 1) for n in range(j - i)] if tag == "replace" and j - i == l - k else [(tag, i, j, k, l)])
        a, b = [x.rstrip() for x in draft.splitlines()], [x.rstrip() for x in new.splitlines()]
        for tag, i, j, k, l in pairs():
            if tag == "equal" or not "".join(a[i:j] + b[k:l]).strip(): continue
            was, to = "\n".join(a[i:j]), "\n".join(b[k:l]); wild = sorted(figs(to) - known); why = f"{names(wild)} {'stands' if len(wild) == 1 else 'stand'} in none of your papers" if wild else "you changed this part since the review" if was.strip() and was not in now else "" if was.strip() or not i or a[i - 1] in now else "the place it belongs to is gone"
            out.append({"old": was, "new": to, "after": a[i - 1] if i else "", "ok": not why, "why": why or "every figure in it is in your papers"})
    for p in o.get("problems") or []:
        wild = sorted(figs(f"{p['what']} {p['fix']}") - known)
        if wild and not any(set(wild) & figs(x["new"]) for x in out): out.append({"old": p["what"], "new": p["fix"], "after": "", "ok": False, "why": f"{names(wild)} {'stands' if len(wild) == 1 else 'stand'} in none of your papers", "note": True})
    return out
@tool("opinion_check", "Hold the last second opinion against your papers: which corrections stand, which cite something you never wrote", TEAM, "read", {"what": T}, hear=[r"^(?:check|verify|test|judge) (?:the |that |this |gpt'?s? )*(?:review|second opinion|suggestions|corrections)(?: (?:of|on|about) (?P<what>.+))?$", r"^(?:is|are) (?:the |gpt'?s? )*(?:review|suggestions|corrections) (?:right|true|correct|supported)$"])
def opinion_check(ctx, what=""):
    m, out, draft, facts, d = last_review(what); o = out.get("opinion") or {}; now = fresh(d); L = judge(o, draft, facts, D.text(now) if now else draft); good, bad = [x for x in L if x["ok"]], [x for x in L if not x["ok"]]; P = o.get("problems") or []
    say = f"GPT says {out.get('verdict')} on {d['title'] if d else 'your text'}: {n_(len(P), 'point')}. " + "; ".join(f"{p['what'].rstrip('.')}: {p['fix'].rstrip('.')}" for p in P[:3]) + ("." if P else "")
    return {"say": say + (f" I held every change against your papers. {n_(len(good), 'change')} {'stands' if len(good) == 1 else 'stand'}" + (f", {len(bad)} {'does' if len(bad) == 1 else 'do'} not: " + "; ".join(x["why"] for x in bad[:3]) + "." if bad else ".") if L else " It proposes no change of words.") + (" Say: apply the verified suggestions." if good else ""), "good": good, "bad": bad, "doc": d and d["id"], "review": m["id"], "verdict": out.get("verdict"), "problems": P}
@tool("opinion_apply", "Put the corrections that stand into a new version of the paper; the others are listed with the reason", TEAM, "write", {"what": T}, hear=[r"^(?:apply|use|take|accept|put in) (?:only )?(?:the |gpt'?s? )*(?:verified|checked|good|supported|right|proven) (?:suggestions|corrections|changes|fixes|points)(?: (?:to|in|into) (?P<what>.+))?$"])
def opinion_apply(ctx, what=""):
    m, out, draft, facts, d = last_review(what); now = fresh(d); text = D.text(now) if now else draft; L = judge(out.get("opinion") or {}, draft, facts, text); good, bad = [x for x in L if x["ok"]], [x for x in L if not x["ok"]]; new = text; moved = text.strip() != draft.strip()
    for x in good:
        if x["old"].strip(): new = new.replace(x["old"], x["new"], 1)
        elif x["after"]: new = new.replace(x["after"], x["after"] + "\n" + x["new"], 1)
        else: new = x["new"] + "\n" + new
    if not good: raise Refused(f"No suggestion of that review stands, so {d['title'] if d else 'your text'} stays as it is." + (f" {'; '.join(x['why'] for x in bad[:3])}." if bad else ""), "bad_input")
    v = D.save(ctx, f"{re.sub(r' ?[(]reviewed[)]$', '', d['title']) if d else 'Text'} (reviewed)", (d or {}).get("form", "memo"), [{"id": "all", "head": "", "text": new}], client=(d or {}).get("client", ""), review=m["id"], changes=L); d and store.link(v["id"], d["id"], "version of"); store.link(v["id"], m["id"], "about")
    return {"say": f"{n_(len(good), 'suggestion')} went into a new version, {v['title']}; {d['title'] if d else 'the first one'} stays as it was." + (" It changed since the review, so I worked on your newest text." if moved else "") + "".join(f"\nIn: {(x['old'] or 'new line').strip()[:90]} -> {x['new'].strip()[:90] or 'taken out'}" for x in good[:5]) + "".join(f"\nNot in: {x['new'].strip()[:90]}, because {x['why']}." for x in bad[:5]), "doc": v["id"], "text": new, "accepted": good, "rejected": bad, "changed_since": moved, "items": [{"id": v["id"], "kind": "doc", "title": v["title"]}]}


# ------------------------------------------------------------------ who has what, and is still there
SILENT = 300
@tool("team_now", "Who works on what right now, and when each was last heard", ME, "read", {}, hear=[r"^who(?:'s| is) (?:working on|doing|busy with) what(?: right now| now)?$", r"^what (?:is|are) (?:everybody|everyone|the agents|my agents|all agents|the team|my team) (?:doing|working on|up to)(?: right now| now)?$"])
def team_now(ctx):
    now, out = time.time(), []
    for w in WHO:
        J = []
        for m in store.find("mission", limit=300):
            if m["status"] not in missions.OPEN: continue
            for s in m["steps"]:
                if s["status"] in ("running", "waiting") and (s.get("by") or m["agent"]) == w or m["agent"] == w and m["status"] == "queued" and s is m["steps"][0]:
                    seen = max([s.get("beat") or 0, s.get("since") or 0, *(l["at"] for l in store.logs(ref=m["id"], limit=20) if l["agent"] == w)] or [0]); J.append({"mission": m["id"], "title": m["title"], "step": words_of(s), "state": s["status"] if m["status"] != "queued" or s["status"] != "todo" else "next in line", "seen": seen, "silent": s["status"] == "running" and now - seen > SILENT, "why": s.get("why") or ""})
        last = next((l for l in store.logs(limit=400) if l["agent"] == w), None); out.append({"agent": w, "jobs": J, "last": {"at": last["at"], "what": last["what"]} if last else None})
    ago = lambda t: "just now" if now - t < 60 else f"{int((now - t) // 60)} minutes ago" if now - t < 5400 else clock_(t)
    def tell(x):
        if not x["jobs"]: return f"{x['agent'].upper()}: free" + (f"; last heard {ago(x['last']['at'])}: {x['last']['what'].split(chr(10))[0][:70]}" if x["last"] else "") + "."
        return f"{x['agent'].upper()}: " + "; ".join(f"{j['title']}, {'waits for you: ' + j['why'][:80] if j['state'] == 'waiting' else low(j['step'])}" + (f". No sign of life since {ago(j['seen'])}: I give that step up at {missions.limits()['minutes']} minutes and try again" if j["silent"] else f" (last sign {ago(j['seen'])})" if j["state"] == "running" and j["seen"] else "") for j in x["jobs"][:3]) + "."
    return {"say": "\n".join(tell(x) for x in out), "team": out, "busy": sum(bool(x["jobs"]) for x in out), "silent": [j["title"] for x in out for j in x["jobs"] if j["silent"]]}


@tool("agent_take", "Take a job over from another agent: what it did stays with its name, what it is writing now it finishes first", ME, "write", {"who": {**T, "enum": list(WHO)}, "mission": T, "to": {**T, "enum": list(WHO)}}, need=["who"], hear=[rf"^(?:take|pull|move) (?:this|that|it|(?:the |my )?(?P<mission>.+?))(?: mission| job| task)? (?:over|back|away) from {A_}$", rf"^take over (?:(?:the |my )?(?P<mission>.+?) )?from {A_}$"])
def agent_take(ctx, who, mission="", to=""):
    to = to or ("jarvis" if ctx["agent"] == who else ctx["agent"]); L = [m for m in store.find("mission", scope="real", limit=300) if m["agent"] == who and m["status"] in (*missions.OPEN, "paused", "partly", "failed")]; W = context.words(mission)
    L = [m for m in L if all(w[:6] in f"{m['title']} {m['goal']}".lower() for w in W)] if W else L
    if not L: raise Refused(f"{who.upper()} has no open job{' like ' + mission if mission else ''} to take over.", "bad_input")
    if to == who: raise Refused(f"{who.upper()} has it already.", "bad_input")
    m = missions.do(L[0]["id"], "handoff", to, note=n_(sum(s["status"] == "done" for s in L[0]["steps"]), "finished step")); run = [s for s in m["steps"] if s["status"] == "running"]; left = [s for s in m["steps"] if s["status"] in ("todo", "waiting")]; done = [s for s in m["steps"] if s["status"] == "done"]
    return {"say": f"{to.upper()} has {m['title']} now. {n_(len(done), 'step')} done by {who.upper()} stay{'s' if len(done) == 1 else ''} as {'it is' if len(done) == 1 else 'they are'}" + (f"; {who.upper()} is still writing \"{words_of(run[0])}\" and finishes that one, so nothing is written twice" if run else "") + (f". Next: {words_of(left[0])}." if left else "."), "mission": m, "from": who, "to": to, "writing": [s["id"] for s in run]}


# ------------------------------------------------------------------ one decision, not the whole notebook
@tool("agent_share", "Share one decision with an agent: only that decision, never the notes around it", ME, "write", {"what": T, "who": {**T, "enum": list(WHO)}}, need=["what", "who"], hear=[rf"^share (?P<what>(?:this|that|the|my|our) (?:.+? )?decisions?(?: .+?)?) with {A_}$", rf"^(?:let|tell) {A_} know (?:about )?(?P<what>(?:this|that|the|my|our) (?:.+? )?decision(?: .+)?)$"])
def agent_share(ctx, what, who):
    p = context.project(); L = [r for r in context.pointed(what, ("decision", "note", "doc")) or [] if r["kind"] in ("decision", "note", "doc")]; mine_ = [r for r in store.find("decision", scope="real", limit=300) if p and (r.get("project") == p["id"] or p["client"] and r["client"] == p["client"])]
    r = L[0] if L else mine_[0] if mine_ and re.search(r"\bproject\b", what) else one("decision", re.sub(r"\b(?:this|that|the|my|our|project|decisions?|about|on)\b", " ", what).strip() or what); left = 0
    if r["kind"] != "decision":
        X = [x.strip(" -*") for x in S.body(r).split("\n") if x.strip()]; D_ = [m[1].strip() for x in X if (m := re.match(r"(?:we (?:have )?decided|decision|decided)(?: is| was)?(?: to)?:? (.+)", x, re.I))]; left = len(X) - len(D_)
        if not D_: raise Refused(f"I see no decision written in {missions.name(r)}. Write it as: Decision: ...", "bad_input")
        text = D_[0]; left = len(X) - 1
    else: text = r["title"] + (f", because {r['why'][0].lower() + r['why'][1:]}" if r.get("why") and not r.get("private") else "")
    if S.hidden(r) and r["kind"] == "decision" or brain.CODE.search(text): raise Refused("That decision is marked private. Nothing was shared.", "denied")
    k = store.put("shared", {"title": text[:300], "to": who, "from": r["id"], "project": p and p["id"] or r.get("project"), "day": dt.date.today().isoformat()}, key=f"shared:{who}:{r['id']}", client=r["client"], by="owner"); store.link(k["id"], r["id"], "from")
    return {"say": f"{who.upper()} knows this now: {text.rstrip('.')}." + (f" The other {n_(left, 'line')} of {missions.name(r)} stayed with you." if left else "") + " Only this decision, not where it stood.", "shared": k["id"], "left": left, "items": [{"id": k["id"], "kind": "shared", "title": k["title"]}]}
def told(agent): return [r for r in store.find("shared", scope="real", limit=30) if r["to"] == agent]
@tool("agent_knows", "The decisions an agent was told", ME, "read", {"who": {**T, "enum": list(WHO)}}, need=["who"], hear=[rf"^what (?:does|did) {A_} (?:know|get told|hear) about (?:the|my|our|this) (?:project|decisions?)$", rf"^what (?:did|have) i shared? with {A_}$"])
def agent_knows(ctx, who): L = told(who); return {"say": f"{who.upper()} was told {n_(len(L), 'decision')}" + (": " + "; ".join(f"{r['title']} ({r['day']})" for r in L[:5]) if L else "") + ". More of your notes were not shared.", "items": L}


# ------------------------------------------------------------------ why a hand-over went wrong
@tool("handoff_why", "Read a failed hand-over back: what went in, what came out, and the step where it broke", ME, "read", {"mission": T}, hear=[r"^(?:show|tell)(?: me)? why (?:this|that|the|the last|my) (?:last )?(?:handoff|hand-off|handover|hand-over|transfer)(?: (?:of|to|for) (?P<mission>.+?))? (?:failed|did not work|didn't work|went wrong|stopped|broke)$", r"^why did (?:this|that|the|the last|my) (?:last )?(?:handoff|hand-off|handover|hand-over|transfer)(?: (?:of|to|for) (?P<mission>.+?))? (?:fail|not work|go wrong|stop|break)$"])
def handoff_why(ctx, mission=""):
    L = [m for m in store.find("mission", scope="real", limit=300) if m.get("from")]; W = context.words(mission); L = [m for m in L if all(w[:6] in f"{m['title']} {m['goal']}".lower() for w in W)] if W else L
    if not L: raise Refused("No job was handed from one agent to another yet.", "bad_input")
    m = next((x for x in L if x["status"] in ("failed", "partly")), L[0]); bad = next((s for s in m["steps"] if s["status"] in ("failed", "skipped") and not s.get("fine")), None); seen, E, twice = set(), [], 0
    for l in sorted(store.logs(ref=m["id"], limit=200), key=lambda l: (l["at"], l["n"])):
        k = (l["agent"], l["what"], l["data"].get("step"), l["data"].get("tool"), round(l["at"])); twice += k in seen
        if k not in seen: seen.add(k); E.append({"at": l["at"], "who": l["agent"], "what": l["what"].split("\n")[0][:200], "level": l["level"], "step": l["data"].get("step")})
    H = next(iter(store.find("handoff", limit=1, mission=m["id"])), None); went = [missions.name(x) for i in (H or {}).get("proof", []) if (x := store.get(i))]
    S_ = [{"step": words_of(s), "in": {k: (missions.name(x) if isinstance(v, str) and re.fullmatch(missions.ID, v) and (x := store.get(v)) else v) for k, v in s["args"].items()}, "out": ((s.get("out") or {}).get("say") or "").split("\n")[0][:200], "state": s["status"], "why": s.get("why") or ""} for s in m["steps"]]
    say = f"{m['from'].upper()} handed {low(m['goal'])} to {m['agent'].upper()} on {clock_(m['made'])}" + (f" with {m['handed']}" if m.get("handed") else "") + ". "
    say += (f"It broke at \"{words_of(bad)}\": {bad.get('why') or 'no reason was kept'}" if bad else f"It did not fail: it is {m['status'].replace('partly', 'finished with gaps')}.") + (f" Before that, {n_(sum(s['status'] == 'done' for s in m['steps']), 'step')} went through." if bad else ""); after = [s for s in m["steps"] if s["status"] == "skipped" and s is not bad]
    return {"say": say.replace("..", ".") + (f" {n_(len(after), 'step')} after it {'was' if len(after) == 1 else 'were'} left out." if after else "") + (f" One entry in the log was written twice; I count it once." if twice == 1 else f" {twice} entries in the log were written twice; I count them once." if twice else "") + (" Say try again when the cause is gone." if bad else ""), "mission": m, "steps": S_, "events": E, "twice": twice, "broke": bad and bad["id"], "went": went}
