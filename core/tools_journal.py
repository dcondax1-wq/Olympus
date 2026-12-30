"""The notes as tools: on / off, pause, "don't write that down", what the dashboards did, a whole note, and the work he mentioned and nobody finished.
The writing itself is core/journal.py. start(stop) is called once by server.serve()."""
import datetime as dt, json, re, time
from . import journal as J, missions, store, tools
from .tools import Refused, tool

G, T = "Missions and memory", lambda n: {"type": "string", "maxLength": n}
def _ago(t): s = time.time() - t; return "just now" if s < 90 else f"{s // 60:.0f} minutes ago" if s < 5400 else f"{s // 3600:.0f} hours ago" if s < 172800 else f"{s // 86400:.0f} days ago"


@tool("journal_status", "Is everything going into your Obsidian notes?", G, hear=[r"(?:is|are) .{0,30}(?:going|written|saved) (?:in)?to (?:my )?(?:obsidian|notes|vault)", r"^(?:obsidian|journal|notes) status$"])
def journal_status(ctx):
    J.gather(); J.flush(); s = J.status(); w = f"{s['waiting']} {'line waits' if s['waiting'] == 1 else 'lines wait'}"
    say = "Writing into your notes is off." if not s["on"] else f"Paused until {store.nice(J.when(s['until']), '%I:%M %p')}." if s["until"] else f"There is no notes folder on this computer yet, so {w} here. They are written once it is there." if not s["vault"] else f"{s['why']} {w}." if s["why"] else f"Everything goes into \"{s['vault']}\"." + (f" Last: {_ago(s['last'])}." if s["last"] else "") + (f" {w}." if s["waiting"] else "")
    return {"say": say, **s}


@tool("journal_set", "Choose what goes into your Obsidian notes, or switch it off", G, "write", {"on": {"type": "boolean"}, "kind": {"type": "string", "enum": list(J.KINDS)}, "minutes": {"type": "integer", "minimum": 0, "maximum": 1440}},
      hear=[r"^pause (?:the |my )?(?:notes|journal|obsidian)(?: for (?:an hour|(?P<minutes>\d+) minutes?))?[.!]?$", r"^stop writing (?:things |everything )?(?:down|to obsidian|into my notes)(?: for (?:an hour|(?P<minutes>\d+) minutes?))[.!]?$"])
def journal_set(ctx, on=None, kind=None, minutes=None):
    """kind with on = that kind only; on alone = everything; minutes = a pause (0 ends it). What happens while it is off or paused is never written later"""
    J.gather(); s = J.settings()
    if kind and on is not None: J.settings(**{"not": sorted(set(s["not"]) - {kind} | (set() if on else {kind}))}); say = f"{J.KINDS[kind]}: {'written down again' if on else 'not written down any more'}."
    elif on is not None: J.settings(on=on, until=0); say = "Everything goes into your notes again." if on else "Nothing is written into your notes until you switch it on again."
    else: m = 60 if minutes is None else minutes; J.settings(until=time.time() + m * 60 if m else 0); say = f"Nothing is written down for {'an hour' if m == 60 else f'{m} minutes'}. After that it goes on by itself." if m else "The pause is over."
    J.flush(); return {"say": say, **J.status()}


@tool("journal_forget", "Take the last thing out of your notes again", G, "write", hear=[r"^(?:please )?(?:don'?t|do not) (?:write|note|put|log|save) (?:that|this|it)(?: down| in(?:to)? (?:my )?(?:notes|obsidian|the journal))?[.!]?$", r"^(?:take|remove|delete) (?:that|the last (?:one|line|entry|note)) (?:out of|from) (?:my )?(?:notes|obsidian|the journal)[.!]?$"])
def journal_forget(ctx):
    x = J.forget_last(); return {"say": f"Taken out of your notes: {x}" if x else "There is nothing in your notes to take out."}


@tool("journal_add", "Write down what you did on a dashboard", G, "write", {"items": {"type": "array"}}, need=["items"])
def journal_add(ctx, items):
    """from renaissance/os/journal.js: [{id, at (ms), app, say, answer?}]. Returns the ids that are safe here, so the page can let go of them"""
    ok, said, tasks = [], {c.get("text") for c in store.find("chat", limit=40) if c["made"] > time.time() - 900}, None
    for x in items[:300]:
        if not isinstance(x, dict) or not re.fullmatch(r"[a-z0-9]{6,12}", str(x.get("id"))) or not str(x.get("say") or "").strip(): continue
        a, at = str(x.get("answer") or ""), float(x["at"]) / 1000 if isinstance(x.get("at"), (int, float)) and 1.6e12 < x["at"] < time.time() * 1000 + 6e5 else time.time()
        ok.append(x["id"]); say, app = str(x["say"]), str(x.get("app") or "Olympus")
        if app == "You to JARVIS":
            if store.clean(say) in said: continue                                                                                          # it went through this core: it is written from there
            if tools.match(say) == ("journal_forget", {}): J.flush(); J.forget_last(); continue
        if app == "Planner" and (t := re.match(r"(?:Done|Open again|New task|Task changed|Removed task): ([^,]+)", say)):                   # what JARVIS did to a task is written from its record; the page only copied it
            tasks = tasks if tasks is not None else {str(d.get("title")).split(",")[0] for d in store.find("task", limit=500) if d["by"] != "owner" and d["at"] > time.time() - 900}
            if t[1] in tasks: continue
        J.line(say[:4000], str(x.get("app") or "Olympus")[:40], "talk" if app == "You to JARVIS" else "pages", at, x["id"], a[:20000], f"> {x['say']}\n\n{a}" if len(a) > 600 else "", say[:90])
    J.flush(); return {"say": f"{len(ok)} written down.", "ids": ok}


@tool("journal_note", "Put a whole note into your Obsidian vault", G, "write", {"path": T(300), "text": T(150000), "tags": {"type": "array"}, "source": T(500)}, need=["path", "text"])
def journal_note(ctx, path, text, tags=(), source=""):
    r = J.note(path, text, [str(t) for t in tags or ()][:20], source or "")
    if not r["ok"]: raise Refused(r["say"], "denied")
    return {"say": "The note waits here until there is a notes folder." if r["waiting"] else f"Written: {r['path']}", **r, "ok": True}


# ---- the work he mentioned and nobody finished
LATER = re.compile(r"\b(?:remind me|don'?t forget|not now|later|some ?day|one day|at some point|next (?:week|month|year)|when (?:i|we) have time|idea:?|what if|we (?:should|could|need to)|i (?:should|could|still need to|have to|need to|want to|wish)|eventually|figure out|find a way|look into)\b", re.I)
BROKEN = re.compile(r"\b(?:(?:does|do|did|is|are|was|has|have|can|will|wo|ca)(?:n'?t| not) (?:work|open|load|show|start|update|connect|send|save)\w*|not working|broken|still (?:not|isn'?t|doesn'?t|wrong|missing|slow|broken)|keeps? \w+ing|stuck|crash\w*|wrong again|again (?:broken|wrong)|too slow|fails? again)\b", re.I)
EARN = re.compile(r"\b(?:money|earn\w*|sell\w*|sales?|clients?|customers?|paid|income|revenue|profit\w*|agency|freelanc\w*|invoice\w*|pric(?:e|ing)|side (?:job|hustle)|monetiz\w*|affiliate|subscriptions?)\b", re.I)
OVER = re.compile(r"\b(?:done|finished|fixed|solved|works now|is live|shipped|added|built|cancel\w*|never mind|removed|came true)\b", re.I)
OPEN = re.compile(r"\b(?:not (?:done|built|tested|proven|finished|fixed) yet|still open|not yet|left to do|waits? for you|waiting (?:on|for) you|you need to|could not)\b", re.I)
SKIP = set("this that with have from your about there their what when where which would could should because into just like some make want need them then they been were also very really going thing things every please jarvis friday edith claude olympus will dont cant know think still again later someday next week idea remind forget figure look find something everything".split())
def words(s): return {re.sub(r"(?:ing|ed|es|s)$", "", w) for w in re.findall(r"[a-z][a-z0-9']{2,}", s.lower().replace("’", "'")) if w not in SKIP and len(w) > 2}
def alike(a, b): return len(a & b) / max(1, min(len(a), len(b)))


def heard(v, days=30):
    """[{day, time, you, text, link}] from the day files of every device: his own words, and what was answered"""
    first, out = J.day_of(time.time() - days * 86400), []
    for f in [*v.glob("Journal/*/parts/*.md"), *v.glob("Claude/Chats/parts/*.md")]:
        if f.name[:10] < first or not J.ours(f): continue
        rel = f.relative_to(v).as_posix()[:-3]
        for x in J.split(J.read(f))[1]:
            id, t = next(iter(re.findall(r"\^([a-z0-9]{6,12})\s*$", x, re.M)), ""), re.search(r"\d\d:\d\d", x)[0]; at = {"day": f.name[:10], "time": t, "link": f"[[{rel}#^{id}|{dt.date.fromisoformat(f.name[:10]):%a %b} {int(f.name[8:10])}, {t}]]"}
            head, _, rest = x.partition("\n"); plain = lambda s: re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", re.sub(r"(?m)\s*\^[a-z0-9]+\s*$|^(?:>\s?)+|^\s*- ", "", s)).strip()
            if head.startswith(">"): out.append({**at, "you": head.endswith("You"), "text": plain(rest)})
            else:
                m = re.match(r"- \S+ \*\*(.*?):\*\* (.*)", head)
                if m: out.append({**at, "you": m[1].startswith("You"), "text": plain(m[2])}); out += [{**at, "you": False, "text": plain(rest)}] if rest.strip() else []
    return sorted(out, key=lambda x: (x["day"], x["time"]))


def loose(H, done=(), now=None):
    """[{title, why, step, links, score, key}] best first, at most 10. Rules only: it says why it picked each one, and it can be wrong"""
    today = J.day_of(now or time.time()); C = []
    for i, h in enumerate(H):
        for s in re.split(r"(?<=[.!?])\s+|\n+", h["text"]):
            s = s.strip(" -*#>\t"); w = words(s)
            if len(w) < 2 or not 12 < len(s) < 400 or s.startswith(("|", "`", "http")): continue
            kind = ("problem" if BROKEN.search(s) else "idea" if EARN.search(s) and LATER.search(s) else "loose" if LATER.search(s) else "") if h["you"] else "open" if OPEN.search(s) and not OVER.search(re.sub(OPEN, "", s)) else ""
            C.append({"i": i, "s": s, "w": w, "kind": kind, "h": h})
    out = []
    for c in sorted(C, key=lambda c: c["kind"] == "open"):
        if not c["kind"] or any(alike(c["w"], o["w"]) >= .6 for o in out): continue
        same = [d for d in C if d["h"]["you"] and alike(c["w"], d["w"]) >= .6 and len(d["w"]) >= 2] or [c]; last = max(same + [c], key=lambda d: d["i"]); D = sorted({d["h"]["day"] for d in same + [c]})
        if any(d["i"] >= last["i"] and OVER.search(d["s"]) and not OPEN.search(d["s"]) and len(c["w"] & d["w"]) >= max(2, .6 * len(c["w"])) for d in C): continue            # finished, or he let it go
        if any(alike(c["w"], words(t)) >= .6 for t in done): continue
        if c["kind"] == "open" and any(c["h"]["link"] in o["links"] for o in out): continue                       # the answer to something already on the list
        if c["kind"] == "open" and D[-1] < J.day_of((now or time.time()) - 7 * 86400): continue
        old = (dt.date.fromisoformat(today) - dt.date.fromisoformat(D[-1])).days; score = {"idea": 4, "problem": 3, "loose": 2, "open": 1}[c["kind"]] + 2 * min(3, len(D) - 1) + (2 if EARN.search(c["s"]) and c["kind"] != "idea" else 0) - old / 10
        why = {"idea": "An idea that could earn", "problem": "Something that did not work", "loose": "You mentioned it", "open": "Left open"}[c["kind"]] + (f", {len(D)} days in all" if len(D) > 1 else "") + ". I found no sign that it was finished."
        step = {"idea": f"say to JARVIS: poke holes in {J.text.oneline(c['s'], 60)} (it answers with the cheapest test)", "problem": "try it once more now; if it is still wrong, tell Claude what you see", "loose": f"say to JARVIS: add a task to {J.text.oneline(c['s'], 60)}", "open": "open the link and decide: do it, or let it go"}[c["kind"]]
        out.append({"title": J.text.oneline(c["s"], 140), "why": why, "step": step, "links": [d["h"]["link"] for d in {d["h"]["day"]: d for d in same + [c]}.values()][-3:], "score": round(score, 1), "kind": c["kind"], "w": c["w"], "key": J.key(*sorted(c["w"]))})
    return [{k: x[k] for k in x if k != "w"} for x in sorted(out, key=lambda x: -x["score"])[:10]]


REL = "Claude/Work found.md"
@tool("work_find", "Look through your notes for work that was mentioned and never finished", G, "write", ready=lambda: bool(J.vault()) or "There is no notes folder on this computer yet.", hear=[r"^(?:find|look for) (?:more|loose|unfinished) (?:work|ends)\b"])
def work_find(ctx):
    v = J.vault(); old = J.read(v / REL)
    ticked = [re.sub(r"\[\[.*?\]\]", "", m).strip() for m in re.findall(r"(?m)^- \[[xX]\] \*\*(.+?)\*\*", old)]; gone = list(dict.fromkeys([*(store.meta("work.done") or []), *ticked]))[-300:]; store.meta("work.done", gone)
    over = [t["title"] for s in ("done", "open", "doing") for t in store.find("task", scope="real", status=s, limit=300) if t.get("title")]           # already done, or already on his list
    L = loose(heard(v), gone + over); body = ["# Work found", "", "What you mentioned and nobody finished, found by itself in your chats and your day. Best first, 10 at most. **Tick one and it never comes back.**", ""]
    for x in L: body += [f"- [ ] **{x['title'].replace('**', '')}**", f"\t- {x['why']} Where: {' · '.join(x['links'])}", f"\t- First step: {x['step']}"]
    if not L: body.append("Nothing open found.")
    r = J.note(REL, "\n".join(body), ["claude/work"]); store.meta("work.found", {"at": time.time(), "items": L})
    if not r["ok"]: raise Refused(r["say"], "denied")
    return {"say": f"{len(L)} thing{'s' * (len(L) != 1)} found that nobody finished." + (f" First: {L[0]['title'].rstrip('.!?')}." if L else ""), "items": L}


@tool("work_found", "What work did you find?", G, hear=[r"what (?:work|loose ends|open work|unfinished work) (?:did|have) you (?:find|found)", r"^(?:show )?(?:my )?(?:work found|loose ends|unfinished work)[?.]?$"])
def work_found(ctx):
    w = store.meta("work.found")
    if not w: return {"say": "I have not looked yet. Say: find more work.", "items": []}
    L = w["items"]; return {"say": "\n".join([f"{len(L)} open, looked {_ago(w['at'])}:"] + [f"{i}. {x['title'].rstrip('.!?')}. First step: {x['step']}." for i, x in enumerate(L[:3], 1)]) if L else f"Nothing open. I looked {_ago(w['at'])}.", "items": L}


def start(stop):
    if not store.find("schedule", asked="work_find:day"): missions.schedule("Work found", [missions.step("do", "work_find")], {"every": "day", "at": "04:30"}, "jarvis", key="work_find:day")
    return J.forever(stop)
