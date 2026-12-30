"""What stands behind the work: a mission for one project with its deadline, where a mission stands and what moved it, its report to take away, and the second opinions of GPT:
only the parts he chose, counted as they are sent, and later what came back, what failed and what nobody can know. Tests: tests/catalog/test_architecture.py"""
import datetime as dt, json, re, secrets, time, unicodedata
from . import context, missions, planner, search as S, store, tools, tools_docs as T_, when as clock
from .tools import Refused, tool
from .tools_core import one, when
from .tools_missions import mine

T = {"type": "string"}; ME, GPT = "Missions and memory", r"(?:chat ?)?gpt"; ANY = (*missions.OPEN, "paused", "done", "partly", "failed", "cancelled")
n_ = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"; words_of = lambda s: s["say"] or tools.TOOLS[s["tool"]]["say"]
at_ = lambda t: store.nice(dt.datetime.fromtimestamp(t), "%a %b %d, %I:%M %p")


# ------------------------------------------------------------------ one mission: its project, its deadline, where it stands
_GO = r"^(?:start|make|open|begin|create|new) (?:a |an |the )?(?:new )?mission (?:for|in|on) (?:the |my )?(?P<project>[^:,]+?)(?: project)?"
@tool("mission_for", "Start a mission for one project, with the day it has to be done", ME, "write", {"project": T, "what": T, "by": T}, need=["project", "what"], hear=[_GO + r",? (?:due|by|until|before|done by|finished by) (?P<by>.+?): (?P<what>.+)$", _GO + r": (?P<what>.+)$"])
def mission_for(ctx, project, what, by=""):
    p = one("project", project); d = when(by) if by else None                                    # a time zone nobody knows is refused in when(): never a deadline that is hours off
    if by and not d: raise Refused(f"I do not understand the deadline \"{by}\". Which day, and what time?", "which", slot="by", want="time")
    if d and d.timestamp() <= time.time(): raise Refused(f"{clock.say(d.astimezone())} is over already, so I started nothing. Give me a later deadline.", "bad_input")
    P = planner.plan_of(ctx["agent"], what)
    if not P or P["do"] != "plan": raise Refused((P or {}).get("say") or f"I cannot make steps out of \"{what[:80]}\". Say it in smaller parts.", "bad_input")
    m = planner.make(ctx["agent"], what, P["steps"], P["title"], P["look"], P["later"], project=p["id"], client=p["client"], **({"due": d.timestamp(), "watch_late": True} if d else {})); store.link(m["id"], p["id"], "in"); r = planner.follow(m["id"], len(P["steps"]))
    return {**r, "say": f"For {p['title']}{', due ' + clock.say(d.astimezone()) if d else ''}: {r['say']}", "mission": store.get(m["id"])}


def moves(m):
    """every change of state with its time, from the log"""
    return [{"when": l["at"], "what": re.sub(r"^Mission (\w+(?: with gaps)?):.*", r"\1", l["what"]) if l["what"].startswith("Mission ") else l["what"]} for l in store.logs(ref=m["id"]) if re.match(r"Mission |Plan made|Goes on|.* handed over", l["what"])]
@tool("mission_where", "Where a mission stands: what is done, what comes next, and when it was started, paused or stopped", ME, "read", {"mission": T}, hear=[r"^(?:how is|how's|where is|where's|how far is|what is the status of|what's the status of) (?:the |my |this |that )?(?:(?P<mission>.+?) )?mission(?: going| doing| now| standing)?$", r"^(?:show|open)(?: me)? the history of (?:the |my |this |that )?(?:(?P<mission>.+?) )?mission$"])
def mission_where(ctx, mission=""):
    m = mine(mission, ANY); S_ = m["steps"]; done = [s for s in S_ if s["status"] == "done"]; nxt = next((s for s in S_ if s["status"] in ("running", "waiting", "todo")), None); M = moves(m); last = M[-1] if M else {"when": m["at"], "what": m["status"]}; over = m["status"] in ("done", "partly", "failed", "cancelled")
    say = f"{m['title']} is {m['status'].replace('partly', 'finished with gaps')} since {at_(last['when'])}. {len(done)} of {n_(len(S_), 'step')} done" + (f", the last one \"{words_of(done[-1])}\" at {at_(done[-1].get('ended') or m['at'])}" if done else "") + "."
    return {"say": say + (f" {'It goes on with' if m['status'] == 'paused' else 'Now'}: {words_of(nxt)}." if nxt and not over else "") + (f" It has to be done by {at_(m['due'])}." if m.get("due") and not over else ""), "mission": m, "moves": M, "next": nxt and not over and {"step": nxt["id"], "words": words_of(nxt)} or None}


STATE = {"todo": "not started", "running": "running", "waiting": "waits", "done": "done", "failed": "did not work", "skipped": "left out", "cancelled": "stopped"}
@tool("mission_report", "Save a mission as a PDF to take away: steps, results, notes and the AI it used, without inputs, keys, addresses or private things", ME, "write", {"mission": T}, hear=[r"^(?:export|save|download) (?:the |my |this |that )?(?:(?P<mission>.+?) )?mission(?: (?:as|to|into) (?:a |one )?(?:file|report|page|pdf))?(?: with .+)?$", r"^(?:make|write|export|save)(?: me)? (?:a |the )?report (?:of|on|about|for) (?:the |my |this |that )?(?:(?P<mission>.+?) )?mission$"])
def mission_report(ctx, mission=""):
    from connector import link
    from .tools_view import cost_lines
    m = mine(mission, ANY); N = {r["id"]: r for r in [*store.linked(m["id"], kind="note"), *(store.get(x.get("id") or "") for s in m["steps"] for x in missions.things(s.get("out")))] if r and r["kind"] == "note" and not r["gone"]}
    keep = [r for r in N.values() if not S.hidden(r) and not r.get("private") and r["scope"] == m["scope"] and r["client"] in ("", m["client"])]; out = len(N) - len(keep); U = next(iter(cost_lines(ctx, m["id"])["missions"]), {}).get("uses", [])
    ok = lambda s: link.hide(str(s or ""))                                                       # keys, mail addresses, phone and account numbers, his home folder: blacked out wherever they stand, in an error too
    res = lambda s: ((s.get("out") or {}).get("say") or "").split("\n")[0][:300] if s["status"] == "done" else (s.get("why") or "")[:300]
    L = [{"head": "Goal", "text": ok(m["goal"])}, {"head": "Where it stands", "text": ok(mission_where(ctx, m["title"])["say"]) if mine(m["title"], ANY)["id"] == m["id"] else STATE.get(m["status"], m["status"])},
         {"head": "Steps", "rows": [["Step", "State", "What came out"], *[[ok(words_of(s)), STATE.get(s["status"], s["status"]), ok(res(s))] for s in m["steps"]]]},
         *([{"head": "Notes", "text": "\n".join(f"- {ok(missions.name(r))}: {ok(S.body(r))[:1500]}" for r in keep)}] if keep else []),
         {"head": "AI used", "rows": [["For", "Model", "Words in and out", "Cost"], *[[ok(u["step"]), ok(u["model"]), f"{u['in'] or 'not told'} / {u['out'] or 'not told'}", f"${u['cost']:.4f}" if u["cost"] is not None else "part of your plan" if u["how"] == "nothing" else "not known"] for u in U]]} if U else {"head": "AI used", "text": "None."},
         {"head": "Not in this file", "text": "The inputs of the steps, file places and record numbers. Keys, mail addresses, phone and account numbers are blacked out." + (f" {n_(out, 'note')} left out: private, or of another client." if out else "")}]
    d = T_.save(ctx, ok(f"Report: {m['title']}")[:90], "report", [{"id": re.sub(r"\W+", "-", x["head"].lower()), **x} for x in L], key=f"report:{m['id']}", client=m["client"], sub=store.nice(dt.datetime.now(), "%B %d, %Y")); store.link(d["id"], m["id"], "about"); path = T_.write(d, "pdf", T_.D.pdf(d)[0])
    return T_.answer(d, f"The report on {m['title']} is saved as a PDF: {n_(len(m['steps']), 'step')}, {n_(len(keep), 'note')}, {n_(len(U), 'use')} of an AI. Inputs, keys and contact details are not in it." + (f" {n_(out, 'note')} left out: private, or of another client." if out else ""), path=path, text=T_.text(d), left_out=out)


# ------------------------------------------------------------------ a second opinion: only what he chose, and what became of it
ROOM, FACT, MOST = 24000, 2000, 6                                                                # how much of the document, of one note, and how many notes go out in one question
def cut(text, room):
    """the longest beginning that fits, counted as it is sent (a letter with an accent takes six places), at the end of a sentence. A character is never split, also not one made of several parts: a flag, a family, an accent put on afterwards"""
    n, end = 0, len(text)
    for i, c in enumerate(text):
        n += len(json.dumps(c)) - 2
        if n > room: end = i; break
    if end == len(text): return text
    flag = lambda i: 0 <= i < len(text) and "\U0001F1E6" <= text[i] <= "\U0001F1FF"; run = next(k for k in range(end + 1) if not flag(end - 1 - k)); end -= flag(end) and run % 2
    while end and (unicodedata.combining(text[end]) or text[end] in "\u200d\ufe0e\ufe0f" or text[end - 1] == "\u200d" or "\U0001F3FB" <= text[end] <= "\U0001F3FF"): end -= 1
    s = max((m.end() for m in re.finditer(r"[.!?](?=\s)|\n", text[:end])), default=0); return text[:s if s > end * .8 else end].rstrip()


@tool("review_ask", "Let GPT check a document against notes you choose. Only those words go out, after your yes", "AI collaboration", "write", {"what": T, "notes": T}, need=["what"],
      hear=[rf"^(?:please )?(?:ask|let|have) {GPT} (?:to )?(?:review|check|judge|proofread) (?P<what>(?:the|this|my|that|our) [^:]+?),? (?:with|against|using|and use) (?:only )?(?:the |my |our )?notes? (?:about |on |called )?(?P<notes>[^:]+)$", rf"^(?:please )?(?:ask|let|have) {GPT} (?:to )?(?:review|check|judge|proofread) (?P<what>(?:the|this|my|that|our) [^:]+)$"])
def review_ask(ctx, what, notes=""):
    from connector import link
    d = T_.doc(what); N = [one("note", x.strip()) for x in re.split(r",\s*(?:and )?| and (?:the (?:note )?(?:about |on )?)?", notes) if x.strip()] if notes else []; full = T_.text(d)
    if bad := next((r for r in N if S.hidden(r) or r.get("private")), None): raise Refused(f"The note {missions.name(bad)} is private: it does not leave this computer. Choose another one.", "denied")
    if len(N) > MOST: raise Refused(f"At most {MOST} notes go into one question. Which ones matter?", "bad_input")
    if not full.strip(): raise Refused(f"There are no words in {d['title']} that I can read.", "bad_input")
    part = cut(full, ROOM); F = [f"{missions.name(r)}: {cut(S.body(r), FACT)}" for r in N]; less = len(full) - len(part); ref = secrets.token_hex(5)
    if (go := link.ready()) is not True: raise Refused(f"{go} Nothing was sent.", "not_ready")
    m = missions.start(f"Second opinion on {d['title']}"[:80], [missions.step("review", "review_work", {"goal": "Check this document. Name every claim the facts do not support, what is missing, and what to change first." + (f" Only the first {len(part)} of {len(full)} characters are here: judge those." if less else ""), "draft": part, "facts": F, "reference": ref}, say=f"Ask GPT about {d['title']}")], ctx["agent"], goal=f"A second opinion on {d['title']}", source="said", own=True, client=d["client"]); store.link(m["id"], d["id"], "about"); r = planner.follow(m["id"], 1)
    return {**r, "say": (f"GPT would get the first {len(part):,} of {len(full):,} characters of {d['title']}" if less else f"GPT would get {d['title']}") + (f" and {n_(len(N), 'note')}: {', '.join(missions.name(x) for x in N)}" if N else ", no notes") + f". Nothing else goes out. {r['say']}", "sent": {"characters": len(part), "left": less, "notes": [x["id"] for x in N], "reference": ref}}


HOW = {"done": "answered", "failed": "failed", "unknown": "uncertain", "running": "is being answered"}
@tool("reviews_show", "The second opinions of GPT: verdict, problems and proof; failed and uncertain ones stay in the list", "AI collaboration", "read", {}, hear=[rf"^(?:show|list|open)(?: me)? (?:the |my |all |all the )?(?:{GPT}(?:'s)? (?:reviews?|answers?|opinions?)|second opinions?)$", rf"^what did {GPT} (?:say|find|answer)(?: last| about (?:it|that))?$", rf"^did (?:the |any |a )?(?:{GPT} )?(?:review|second opinion)s? (?:fail|work|get through)$"])
def reviews_show(ctx):
    from connector import link; link.sweep(); L = []
    for j in store.find("gpt_job", limit=30):
        r = j.get("result") or {}; o = r.get("opinion") or {}; good = j["state"] == "done" and bool(r.get("reference_ok"))
        L.append({"id": j["id"], "title": (r.get("say") or j.get("summary") or HOW[j["state"]])[:200], "state": HOW["failed"] if j["state"] == "done" and not good else HOW[j["state"]], "verdict": r.get("verdict") if good else None, "problems": o.get("problems", []) if good else [], "evidence": r.get("evidence", []) if good else [], "reference": r.get("reference"), "when": j["started"], "real": j["scope"] == "real"})
    if not L: return {"say": "GPT has not been asked anything yet.", "items": []}
    x, bad, dark = L[0], [y for y in L if y["state"] == "failed"], [y for y in L if y["state"] == "uncertain"]
    return {"say": f"{n_(len(L), 'second opinion')}. The newest, {at_(x['when'])}, " + (f"{x['title']}" + (f" First: {x['problems'][0]['what']}." if x["problems"] else "") if x["state"] == "answered" else f"{x['state']}: {x['title']}") + (f" {n_(len(bad), 'review')} failed; that is no verdict." if bad else "")
            + (f" {n_(len(dark), 'question')} went out and the answer got lost, so it may count against your plan. The sign-in keeps no list I could look it up in; I never send it again by myself, only when you say so." if dark else ""), "items": L}
