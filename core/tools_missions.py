"""Missions by voice: change the plan while it runs, pause until something arrives, use it again, set times, watch for a reply, quiet hours. The work is in core/plans.py and core/missions.py."""
import datetime as dt, pathlib, re, time
from . import brain, context, missions, plans, planner, store, tools, when as clock
from .context import one
from .tools import Refused, also, tool
from .tools_core import iso, plain, when

T = {"type": "string"}; G, PLAN = "Missions and memory", "Planning"
also("mission_do", r"^(?P<do>cancel) (?:the |my )?(?P<mission>(?!(?:the|my|this|that|a|it)\b).+?) mission[.!]?$")
def _day(t):
    """today at 8:00 AM / tomorrow, Thursday, at 8:00 AM / Friday, January 8, 8:00 AM"""
    n = (dt.date.fromtimestamp(t) - dt.date.today()).days; return ("today" if n == 0 else f"tomorrow, {dt.date.fromtimestamp(t):%A},") + store.nice(dt.datetime.fromtimestamp(t), " at %I:%M %p") if n in (0, 1) else clock.say(t)


def own(m): p = store.get(m.get("project") or "") or {}; return f"{p.get('title', '')} {p.get('alias', '')}"
def mine(words="", states=missions.OPEN + ("paused",), what="mission"):
    """the mission his words mean: by name, or the newest one in one of these states"""
    states = ("paused",) if re.search(r"\bpaused\b", words or "", re.I) else states; w = re.sub(r"\b(?:the|my|this|that|plan|mission|interrupted|running|stopped|paused|unfinished|last|it)\b", " ", words or "", flags=re.I).strip(" .!?"); L = [m for m in store.find("mission", limit=300) if m["status"] in states and m["source"] != "schedule"]; W = context.words(w)
    if W: L = [m for m in L if all(any(x.startswith(y[:6]) for x in context.words(f"{m['title']} {m['goal']} {own(m)} " + " ".join(s["say"] for s in m["steps"]))) for y in W)]
    if not L: raise Refused(f"I found no {what} like \"{w}\"." if w else f"There is no {what} for that right now.", "bad_input")
    return L[0]


# ------------------------------------------------------------------ while it runs
@tool("mission_edit", "Change a plan while it runs: add, take out or change a step, or move it to the front", G, "write", {"mission": T, "do": {**T, "enum": ["add", "remove", "change", "front", "undo"]}, "step": T, "what": T, "args": {"type": "object"}, "after": T, "before": T}, need=["do"],
      hear=[r"^(?P<do>add) (?:a |another )?(?P<what>.+?) step(?: (?:while|during) .*|(?: to (?:the )?(?P<mission>.+?)(?: plan| mission)?))?[.!]?$", r"^(?P<do>remove|take out|skip|drop) (?:the )?(?P<step>.+?) step(?: (?:from|in|of) (?P<mission>.+))?[.!]?$", r"^move (?:the )?(?P<mission>.+?) to the (?P<do>front)(?: of the (?:queue|line))?[.!]?$", r"^(?P<do>undo) (?:my |the )?last change to (?:the |my )?(?:plan|mission)(?: (?:of|for) (?P<mission>.+))?[.!]?$"])
def mission_edit(ctx, do, mission="", step="", what="", args=None, after="", before=""):
    m = store.get(mission) if (store.get(mission) or {}).get("kind") == "mission" else mine(mission, missions.OPEN + ("paused", "preview") + (("done", "partly", "failed") if do == "undo" else ())); S = m["steps"]
    def find(w):
        W = context.words(w); s = next((s for s in S if s["id"] == w), None) or next((s for s in S if W and all(x in context.words(f"{s['say']} {s['tool'].replace('_', ' ')}") for x in W)), None) or (S[context.NTH.index(w.split()[0])] if w.split() and w.split()[0] in context.NTH and context.NTH.index(w.split()[0]) < len(S) else None)
        if not s: raise Refused(f"There is no step \"{w}\" in {m['title']}.", "bad_input")
        return s
    if do == "front":
        store.put("mission", {"front": time.time()}, id=m["id"], by="owner", keep=False); hold = next((x["title"] for x in store.find("mission", limit=200) if x["id"] != m["id"] for s in x["steps"] if s["status"] == "running" and set(s.get("holds") or []) & {v for y in S if y["status"] == "todo" for v in missions.spot(y["tool"], y["args"])}), None)
        return {"say": f"{m['title']} is next." + (f" It waits a moment: \"{hold}\" is still writing to the same file." if hold else ""), "mission": m}
    if do == "undo":
        m, why, stay = plans.undo(m["id"]); return {"say": f"The plan is as it was before: {why}." + (f" {', '.join(stay)} had already run, so that stays." if stay else ""), "mission": m}
    if do == "remove": s = find(step or what); return {"say": f"Taken out: {s['say'] or s['tool']}.", "mission": plans.drop(m["id"], s["id"])}
    if do == "change":
        s = find(step); need = [find(after)["id"]] if after else None; m = plans.change(m["id"], s["id"], args, [*s["need"], *need] if need else None); return {"say": f"Changed: {s['say'] or s['tool']}. What came from it runs again.", "mission": m}
    P = {"do": "plan", "steps": [missions.step("research", "search", {"q": m["goal"][:200]}, say="Look for more about it in your records")]} if re.fullmatch(r"(?:more )?research|search", what.strip(), re.I) else planner.plan_of(ctx["agent"], what)
    if not P or P["do"] != "plan": raise Refused(f"What should the \"{what}\" step do? Say it like a command.", "bad_input")
    new = P["steps"]
    if after: new[0]["need"] = [*new[0]["need"], find(after)["id"]]
    m = plans.add(m["id"], new, find(before)["id"] if before else None); return {"say": f"Added to {m['title']}: {', '.join(s['say'] for s in new)}. What is done stays done.", "mission": m}


@tool("mission_answer", "Answer the question a mission waits for", G, "write", {"mission": T, "step": T, "pick": T}, need=["mission", "step", "pick"])
def mission_answer(ctx, mission, step, pick):
    with store.db():
        m = plans.get(mission); s = next((s for s in m["steps"] if s["id"] == step), None)
        if not s or s["status"] != "waiting" or not s.get("ask"): raise Refused("That question is already answered.", "bad_input")
        if s["ask"]["slot"] == "half":                    # the computer stopped while it was written (core/missions.py, recover)
            keep = pick == "keep"; sent = s.pop("unsure", False); s.update(status="done" if keep else "todo", ask=None, why="", **({"ended": time.time(), "out": {"ok": True, "say": "It went through, as you saw yourself." if sent else "Kept what was already written.", "items": [r for i in s.get("left", []) if (r := store.get(i))]}} if keep else {}))
        else: s["args"] = {**s["args"], s["ask"]["slot"]: pick}; s.update(status="todo", ask=None, why="")
        store.put("mission", {"steps": m["steps"], "status": "queued"}, id=mission, by="owner", keep=False)
    return planner.follow(mission, len(m["steps"]))


@tool("mission_stop", "Cancel a mission by its name", G, "write", {"mission": T}, need=["mission"], hear=[r"^(?:stop|cancel|abort) (?:the |my )?(?P<mission>(?!(?:[\w' ]+ )?(?:meeting|appointment)\b|talking|speaking|focus|watching|monitoring|(?:the |all )?checks?\b|checking|listening|contact|email|writ|remind|all\b|everything|the videos?|videos?|agency|edith|outreach)[^,]+?)[.!]?$"])
def mission_stop(ctx, mission):
    m = missions.do(mine(mission)["id"], "cancel"); air = [s["say"] or s["tool"] for s in m["steps"] if s["status"] == "cancelled" and s.get("since")]
    return {"say": f"Stopped: {m['title']}." + (f" {air[0]} was still in the air; its answer will be thrown away." if air else ""), "mission": m}


@tool("mission_pause", "Hold the mission you are on; it goes on when you say so", G, "write", {"mission": T}, hear=[r"^(?:pause|hold|suspend|put on hold|freeze)(?: (?:it|this|that|(?:the|my|this|that|your)(?: current| running| whole)? (?:mission|job|plan|work)))(?: (?:for (?:now|a (?:moment|minute|while))|for me|now|on hold))*$", r"^pause$"])
def mission_pause(ctx, mission=""):
    m = missions.do(mine(mission, missions.OPEN)["id"], "pause"); d = sum(s["status"] == "done" for s in m["steps"]); return {"say": f"On hold: {m['title']}, {d} of {len(m['steps'])} steps done. Nothing more starts until you say resume the mission.", "mission": m}


@tool("mission_resume", "Go on with a mission that was interrupted, from its last good step", G, "write", {"mission": T}, hear=[r"^(?:resume|continue|go on with|carry on with) (?:my |the )?(?P<mission>(?:interrupted|stopped|paused|unfinished) .+?)[.!]?$", r"^(?:resume|continue)(?: (?:this|that|it|the|my)(?: mission)?)?[.!]?$"])
def mission_resume(ctx, mission=""):
    m, again = plans.resume(mine(mission, ("paused", "partly", "failed", "waiting", "queued"))["id"]); d = [s for s in m["steps"] if s["status"] == "done"]; return {"say": f"Going on with {m['title']}: {len(d)} of {len(m['steps'])} steps were done" + (f", the last one: {(d[-1]['say'] or d[-1]['tool'])}" if d else "") + "." + (f" {', '.join(s['say'] or s['tool'] for s in again)} was only half saved, so it runs again." if again else ""), "mission": m}


@tool("mission_hold", "Pause until something is there: a new logo, a file, an answer", G, "write", {"until": T, "mission": T}, need=["until"], hear=[r"^(?:pause|wait|hold)(?: (?:the |my )?(?P<mission>.+?))? until i (?:attach|add|send|give you|upload|have) (?:you )?(?:the |a |an |my )?(?P<until>.+?)[.!]?$"])
def mission_hold(ctx, until, mission=""):
    m = mine(mission); W = context.words(re.sub(r"\bnew\b", "", until)); used = [s for s in m["steps"] if any(w in str(s["args"]).lower() + s["say"].lower() for w in W)]; m = plans.halt(m["id"], f"Waiting for the {until}.", {"what": until, "steps": [s["id"] for s in used], "at": time.time()})
    ran = [s for s in used if s["status"] == "done"]; return {"say": f"{m['title']} waits for the {until}. What is done stays." + (f" {ran[0]['say'] or ran[0]['tool']} already used the old one: it runs again with the new one." if ran else ""), "mission": m}


@tool("mission_attach", "Give a waiting mission the file it waits for, and go on", G, "write", {"file": T, "mission": T}, need=["file"], hear=[rf"^(?:here is|use|attach|take) (?P<file>(?!.* only\b).+?) (?:for|to|in) (?:the |my )?(?P<mission>.+?)(?: mission)?[.!]?$"])
def mission_attach(ctx, file, mission=""):
    f = one("file", file, "file"); m = store.get(mission) if (store.get(mission) or {}).get("kind") == "mission" else next((m for m in store.find("mission", limit=200) if m["status"] == "paused" and m.get("until")), None) or mine(mission, ("paused",)); u = m.get("until") or {"steps": [], "what": ""}; n = 0
    for id in u["steps"]:
        s = next(s for s in store.get(m["id"])["steps"] if s["id"] == id); k = next((k for k in s["args"] if k in ("path", "file", "asset", "picture", "logo")), None)
        if k and s["args"][k] != f.get("path", f["id"]): plans.change(m["id"], id, {k: f.get("path") or f["id"]}); n += 1
    store.link(f["id"], m["id"], "used in"); m, _ = plans.resume(m["id"]); return {"say": f"{m['title']} goes on with {missions.name(f)}." + (f" {n} step{'s' * (n != 1)} use it." if n else ""), "mission": m}


@tool("step_mine", "Let him finish a step himself, and take his result", G, "write", {"step": T, "mission": T, "result": T}, hear=[r"^let me (?:finish|do|handle|take) (?:this|that|the (?P<step>.+?)) ?step(?: myself)?[.!]?$", r"^(?:i finished|i did|i am done with|done with) (?:the |this |my )?step:? ?(?P<result>.+)?[.!]?$"])
def step_mine(ctx, step="", mission="", result=None):
    """he takes it: the machine lets go. He brings a result: it counts, whoever was first wins, and nothing runs twice"""
    with store.db():
        M = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN + ("paused",)]; m = plans.get(mission) if mission else next((m for m in M if any(s.get("yours") for s in m["steps"])) if result is not None else (m for m in M), None)
        if not m: raise Refused("No step is waiting for you.", "bad_input")
        W = context.words(step); s = next((s for s in m["steps"] if s.get("yours")), None) if result is not None else next((s for s in m["steps"] if W and s["status"] != "done" and all(w in context.words(s["say"] + " " + s["tool"].replace("_", " ")) for w in W)), None) or next((s for s in m["steps"] if s["status"] in ("running", "waiting", "todo")), None)
        if not s or s["status"] == "done": raise Refused("That step was finished a moment ago. Its result is saved; nothing ran twice.", "bad_input")
        if result is None and "result" not in ctx: s.update(status="waiting", yours=True, run=None, holds=[], why="You are doing this step yourself. Say: I finished the step, and what came out.")
        else: s.update(status="done", yours=False, by="owner", out={"ok": True, "say": (result or "Done by hand.").strip(), "by_hand": True}, why="", ended=time.time())
        m = store.put("mission", {"steps": m["steps"], "status": "queued"}, id=m["id"], by="owner", keep=False)
    return {"say": f"It is yours: {s['say'] or s['tool']}. Everything after it waits for you." if s.get("yours") else f"Taken: {s['say'] or s['tool']}. The rest goes on.", "mission": m}


@tool("mission_late", "Say if something may be late, from how long its steps really take", G, "write", {"what": T, "by": T}, hear=[r"^(?:tell|warn|let) me (?:know )?(?:if|when) (?:the |my )?(?P<what>.+?) (?:may|might|could|will|is going to) be late[.!]?$"])
def mission_late(ctx, what="", by=""):
    m = mine(what); d = by and when(by) or None; due = d.timestamp() if d else m.get("due") or next((dt.datetime.fromisoformat(t["due"]).timestamp() for t in store.find("task", " ".join(context.words(what)) or None, status="open", limit=5) if t.get("due")), None) if what else m.get("due")
    m = store.put("mission", {"due": due, "watch_late": True}, id=m["id"], by="owner", keep=False); n, new = plans.left(m)
    if n is None: return {"say": f"I cannot say yet how long {m['title']} needs: {', '.join(s['say'] or s['tool'] for s in new[:2])} {'has' if len(new) == 1 else 'have'} never been measured" + (" or waits for you" if any(s["status"] == "waiting" for s in new) else "") + ". I warn you when the set time gets close.", "mission": m, "known": False, "unknown": [s["id"] for s in new]}
    end = time.time() + n; late = bool(due and end > due); store.put("mission", {"late": late}, id=m["id"], keep=False)
    return {"say": f"{m['title']} should be done around {_day(end)}" + (f", that is after its time ({_day(due)}). It may be late." if late else f", in time for {_day(due)}." if due else ". It has no set time: say by when.") + " That is from how long the same steps took before.", "mission": m, "known": True, "late": late, "seconds": round(n)}


# ------------------------------------------------------------------ again, and by itself
@tool("mission_again", "Try only the parts that failed again", G, "write", {"what": T}, hear=[r"^(?:recheck|retry|try|repeat|redo) (?:the |that )?(?:failed|broken) (?P<what>.+?)(?: again)?[.!]?$", r"^(?:try|do) (?:that|it) again[.!]?$"])
def mission_again(ctx, what=""):
    L = [m for m in store.find("mission", limit=100) if m["status"] in missions.OPEN + ("partly", "failed") and any(s["status"] == "failed" for s in m["steps"])]
    if not L: raise Refused("Nothing has failed.", "bad_input")
    m = L[0]; bad = [s for s in m["steps"] if s["status"] == "failed"]; no = [s for s in bad if re.search(r"sign.?in|signed out|not allowed|permission|expired|revoked|401|403", s["why"], re.I)]; go = [s for s in bad if s not in no and s.get("again", 0) < 3]
    for s in m["steps"]:
        if s in go: s.update(status="todo", tries=2, next=0, why="", again=s.get("again", 0) + 1)
        elif s["status"] == "skipped" and not s.get("fine") and go: s.update(status="todo", next=0, why="")
    if go: m = store.put("mission", {"steps": m["steps"], "status": "queued", "ended": None}, id=m["id"], by="owner", keep=False)
    return {"say": (f"Trying again: {', '.join(s['say'] or s['tool'] for s in go)}." if go else "Trying again will not help.") + (f" {no[0]['say'] or no[0]['tool']} needs your sign-in first: {no[0]['why']}" if no else " I tried three times already; look at the reason first: " + bad[0]["why"] if not go else ""), "mission": m, "again": [s["id"] for s in go], "blocked": [s["id"] for s in no]}


@tool("write_check", "Check whether something was really written, before trying it again", G, "write", {"what": T}, hear=[r"^(?:check|see) (?:whether|if) (?:the |my )?(?P<what>.+?) (?:was|were|got|has been|is) (?:really )?(?:created|added|saved|made|written|done)[.!?]?$"])
def write_check(ctx, what="task"):
    """a step that broke off while it wrote: look for what it made. Found = the step is done, nothing is written a second time"""
    m = next((m for m in store.find("mission", limit=100) if any(s["status"] in ("failed", "todo") and s["tries"] and tools.TOOLS.get(s["tool"], {}).get("level") != "read" for s in m["steps"])), None); s = m and next(s for s in m["steps"] if s["status"] in ("failed", "todo") and s["tries"] and tools.TOOLS.get(s["tool"], {}).get("level") != "read"); kind = what.split()[-1].rstrip("s").lower(); kind = context.KIND.get(kind, kind)
    name = str(next((s["args"][k] for k in ("title", "name", "text", "about") if s["args"].get(k)), "") if s else ""); L = [r for r in store.find(kind if isinstance(kind, str) else None, scope="real", limit=300) if (name and missions.name(r).lower() == name.lower()) or m and r["source"] == m["id"] or m and any(x["id"] == m["id"] for x in store.linked(r["id"]))]
    if not s: r = next(iter(store.find(kind if isinstance(kind, str) else None, limit=1)), None); return {"say": f"Yes: the last {what} is {missions.name(r)}, saved {store.nice(dt.datetime.fromtimestamp(r['made']), '%b %d, %I:%M %p')}." if r else f"No {what} is saved here.", "found": bool(r), "items": [r] if r else []}
    if L:
        s.update(status="done", out={"ok": True, "say": f"It was written the first time: {missions.name(L[0])}.", "record": L[0]}, why="", ended=time.time()); store.put("mission", {"steps": m["steps"], "status": "queued"}, id=m["id"], by="owner", keep=False); return {"say": f"Yes, it is there: {missions.name(L[0])}. I do not write it a second time.", "found": True, "items": [L[0]], "mission": m}
    return {"say": f"No, {name or 'it'} is not there. It is safe to try again.", "found": False, "items": [], "mission": m}


@tool("mission_archive", "Put finished missions away; what they made stays", G, "write", {"what": T}, hear=[r"^(?:archive|put away|file away) (?:all )?(?:the |my )?(?:completed|finished|done|old) (?P<what>.+?)[.!]?$"])
def mission_archive(ctx, what=""):
    W = [w for w in context.words(what) if w not in ("missions", "mission", "work", "jobs")]; L = [m for m in store.find("mission", limit=500) if m["status"] in ("done", "partly", "cancelled") and not m.get("away") and (not W or any(w[:6] in f"{m['title']} {m['goal']} {' '.join(s['tool'] for s in m['steps'])}".lower() for w in W))]; used = {m["id"] for m in L for s in store.find("schedule", on=True) if m["id"] in str(s["steps"])}
    for m in L: store.put("mission", {"away": True}, id=m["id"], by="owner", keep=False)
    return {"say": f"{len(L)} put away. What they made stays, and you can still find them." + (f" {len(used)} of them {'is' if len(used) == 1 else 'are'} still used by something that runs by itself; that keeps working." if used else "") if L else "Nothing finished to put away.", "items": L, "used": sorted(used)}


# ------------------------------------------------------------------ routines
def morning(p=None): return [missions.step("day", "today", say="Read your calendar and tasks"), missions.step("friday", "friday_brief", say="Ask FRIDAY how trading is", may=True), missions.step("edith", "edith_brief", say="Ask EDITH how the agency is", may=True), missions.step("focus", "focus_start", {"minutes": 25, "title": "First thing today"}, ["day"], any=True, say="Start your timer")]


@tool("routine_save", "Keep a set of steps under a name, to run again", G, "write", {"name": T, "mission": T, "replace": {"type": "boolean"}}, need=["name"], hear=[r"^call (?:this|that|it)(?: sequence| routine| plan| mission| set)? (?P<name>[^.!?]+)$", r"^(?:call|name) (?:the|these) (?:sequence|routine|plan|mission|steps) (?P<name>[^.!?]+)$", r"^save (?:this|that|it|the plan|these steps) as (?:a routine called |a routine |routine )?(?P<name>[^.!?]+)[.!]?$", r"^save my (?P<name>[\w ]*(?:setup|routine|start|sprint))[.!]?$"])
def routine_save(ctx, name, mission="", replace=False):
    name = name.strip(" \"'"); old = next((r for r in store.find("routine", limit=500) if r["title"].lower() == name.lower()), None); used = [m for m in store.find("mission", limit=60) if m["source"] != "schedule" and m["status"] != "cancelled"]
    m = plans.get(mission) if mission else next((m for m in used if context.words(name) and any(w in m["title"].lower() + m["goal"].lower() for w in context.words(name) if w not in ("setup", "routine"))), None) or (None if "morning" in name.lower() else next(iter(used), None)); base = m["steps"] if m else morning() if "morning" in name.lower() else None
    if not base: raise Refused("There are no steps to keep yet. Do them once, then say: call this sequence, and a name.", "bad_input")
    if old and not replace: raise Refused(f"You already have a routine called {old['title']} with {len(old['steps'])} steps. Replace it?", "which", slot="name", yes={"replace": True}, want="text")
    S, P, needs = plans.template(base); p = context.project(); r = store.put("routine", {"title": name, "steps": S, "params": {**P, **({"project": p["id"]} if p and "project" in P else {})}, "needs": needs, "project": p and p["id"], "from": m and m["id"], "goal": m["goal"] if m else name}, id=old and old["id"], key=None if old else name.lower(), by="owner")
    return {"say": f"Kept as \"{name}\": {len(S)} steps." + (f" You can change: {', '.join(P)}." if P else "") + f" Say: run {name}.", "routine": r}


@tool("routine_run", "Run a routine by its name, also for another client: then nothing of the first one stays in it", G, "write", {"name": T, "project": T, "set": {"type": "object"}, "minutes": {"type": "integer", "minimum": 1, "maximum": 240}, "values": T, "input": T}, need=["name"], hear=[r"^(?:run|start|do) (?:my |the )?(?P<name>[\w' -]*?(?:setup|routine|sprint|protocol|party|slate))(?: (?:for|with) (?:the )?(?P<project>[a-z][\w& ]*?)(?: project)?)?(?: (?:for|with) (?P<minutes>\d+) minutes?)?[.!]?$", r"^(?:run|start|do) (?:my |the )?(?P<name>[\w' -]*?(?:setup|routine|sprint))(?: for (?:the )?(?P<project>[a-z][\w& ]*?))? with (?P<values>[\w ]+ (?:=|is|as|set to) .+)$", r"^(?P<name>house party(?: protocol)?|clean slate(?: protocol)?)[.!]?$"])
def routine_run(ctx, name, project="", set=None, minutes=None, values="", input=""):
    from . import tools_inputs as I
    r = protocol(name) or one("routine", re.sub(r"\s+routine$", "", name, flags=re.I) if context.named(re.sub(r"\s+routine$", "", name, flags=re.I), ("routine",)) else name, "name"); p = store.get(r.get("project") or "") if r.get("project") and not project else None
    if p and p.get("status") in context.OVER: raise Refused(f"{r['title']} belongs to {p['title']}, and that is {p['status']}. For which project should I run it?", "which", slot="project", want="text", choices=[{"id": x["id"], "kind": "project", "title": context.label(x)} for x in store.find("project", limit=20) if x.get("status", "active") == "active"][:5])
    from . import tools_skills; tools_skills.may_run(r)
    given = {**(set or {}), **({"minutes": minutes} if minutes and "minutes" in r["params"] else {}), **({input: values} if input else I.heard(values, r["params"]))}; S, P, p, b, bad = I.ready(r, project, given); title = b["title"] if b else r["title"]
    if bad and ctx.get("mission"): raise Refused(f"{title} did not start: {bad[0]['input']} {bad[0]['why']}. Run it yourself once, then I ask you for it.", "bad_input")
    if bad: x = bad[0]; return {"say": f"Before I start {title}: {x['input']} {x['why']}. What should it be?", "started": False, "broken": bad, "ask": {"tool": "routine_run", "args": {"name": r["id"] or name, "project": project, "set": {k: v for k, v in given.items() if k != x["input"]}, "input": x["input"]}, "slot": "values", "want": "text", "choices": []}}
    S, lost = plans.fresh(plans.filled(S, P)); S = [s for s in S if s["tool"] in tools.TOOLS]
    if not S: raise Refused("None of its steps can run any more.", "bad_input")
    m = missions.start(title, S, ctx["agent"], goal=title, source="said", routine=r["id"], client=b["client"] if b else p["client"] if p else ""); f = planner.follow(m["id"], len(S)); return {**f, "say": f"{title}: " + f["say"] + (f" {I.missing(b)}" if b and b["gaps"] else "") + (f" Left out, the file is gone: {', '.join(x['say'] for x in lost)}." if lost else ""), "lost": lost}


def protocol(name):
    """the two named protocols that are always there; saving a routine under the same name replaces them"""
    n = re.sub(r"\s*protocol$", "", name.lower().strip())
    if n not in ("house party", "clean slate") or store.find("routine", limit=1, title=name) or any(r["title"].lower() == n for r in store.find("routine", limit=200)): return None
    st = missions.step; S = [st("friday", "friday_check", say="FRIDAY checks every bot", by="friday", may=True), st("edith", "agency_day", say="EDITH does the agency's day", by="edith", may=True), st("day", "today", say="JARVIS reads your day"), st("brief", "morning_brief", {}, ["friday", "edith", "day"], any=True, say="Put it all in one report")] if n == "house party" else [st("stop", "clean_slate", say="Put every window and every job away; nothing is deleted")]
    return {"id": None, "title": n.title(), "steps": S, "params": {}, "project": None}


@tool("clean_slate", "Put every job and window away; nothing is deleted", G, "write", {})
def clean_slate(ctx):
    L = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN and m["id"] != ctx["mission"]]; [plans.halt(m["id"], "Clean slate: say resume to go on.") for m in L]; context.keep(things=[], lists=[], turns=[], ask=None); return {"say": f"Clean slate. {len(L)} job{'s' * (len(L) != 1)} on hold, the windows are closed. Nothing was deleted; say resume and it goes on.", "close": True, "items": L}


@tool("day_again", "Do yesterday's routine again, with today's dates", G, "write", {"part": T}, hear=[r"^(?:repeat|redo|do|run) yesterday'?s (?P<part>morning|afternoon|evening|day)?(?:'?s)? ?(?:routine|steps|work|missions?)?(?: again)?[.!]?$"])
def day_again(ctx, part=""):
    y = dt.date.today() - dt.timedelta(days=1); lo, hi = {"morning": (4, 12), "afternoon": (12, 18), "evening": (18, 24)}.get((part or "").lower(), (0, 24)); L = [m for m in store.find("mission", limit=300) if m["source"] != "schedule" and m["status"] not in ("cancelled", "preview") and (x := dt.datetime.fromtimestamp(m["made"])).date() == y and lo <= x.hour < hi]
    if not L: raise Refused(f"I have no {part + ' ' if part else ''}steps from yesterday.", "bad_input")
    made, lost = [], []
    for m in reversed(L): S, gone = plans.fresh(m["steps"], 1); lost += gone; made += [missions.start(m["title"], S, ctx["agent"], goal=m["goal"], source="said")] if S else []
    return {"say": f"Again with today's dates: {', '.join(m['title'] for m in made)}." + (f" Left out, the file is gone: {', '.join(pathlib.Path(x['file']).name for x in lost)}. Give me the new one if you have it." if lost else ""), "items": made, "lost": lost, **({"mission": made[-1]["id"]} if made else {})}


@tool("mission_copy", "Use a plan again for another client", G, "write", {"client": T, "mission": T}, need=["client"], hear=[r"^(?:reuse|use|copy) (?:this|that|the|my) (?P<mission>.*?) ?plan (?:again )?for (?:the )?(?P<client>.+?)[.!]?$"])
def mission_copy(ctx, client, mission=""):
    if re.fullmatch(r"(?:a |another |the )?(?:new|next|other|different) client", client.strip(), re.I): raise Refused("For which client?", "which", slot="client", want="text", choices=[{"id": c["id"], "kind": "contact", "title": context.label(c)} for c in store.find("contact", limit=5)])
    c = one("contact", client, "client"); m = plans.get(mission) if missions.ID.fullmatch(mission) else mine(mission, ("done", "partly", "failed", "paused", "queued", "running", "waiting", "preview")); old = m["client"]; words = {w for x in store.find("contact", client=old, limit=20) for w in (x.get("name", ""), x.get("company", "")) if w} if old else set(); S, cut = plans.fresh(m["steps"])[0], []
    for s in S:
        for k, v in list(s["args"].items()):
            r = store.get(v) if isinstance(v, str) and missions.ID.fullmatch(v) else None
            if k in ("path", "file", "asset", "text", "facts") or r and r["client"] == old and old: del s["args"][k]; cut.append(k)
            elif k in ("who", "client", "company", "lead"): s["args"][k] = c.get("name")
            elif isinstance(v, str):
                for w in words: s["args"][k] = v = re.sub(re.escape(w), c.get("company") if w == next((x.get("company") for x in store.find("contact", client=old, limit=1)), "") and c.get("company") else c["name"], v, flags=re.I)
        for w in words: s["say"] = re.sub(re.escape(w), c.get("company") or c["name"], s["say"], flags=re.I)
    n = missions.start(f"{re.sub('|'.join(map(re.escape, words)) or '$^', c.get('company') or c['name'], m['title'], flags=re.I)}", S, ctx["agent"], goal=m["goal"] if not words else f"The same steps for {c.get('company') or c['name']}", source="said", status="preview", client=c["client"], copied=m["id"])
    return {"say": f"The same {len(S)} steps for {c.get('company') or c['name']}." + (f" Left out: {len(cut)} thing{'s' * (len(cut) != 1)} that belong{'s' * (len(cut) == 1)} to the other client." if cut else "") + " Say go to start.", "mission": n, "left_out": cut}


# ------------------------------------------------------------------ set times, triggers, quiet hours
def last_said(): return next((c["text"] for c in store.find("chat", limit=10) if not re.search(r"^(?:run|do|repeat|yes|no|go|every)\b", c["text"], re.I)), "")
def steps_for(ctx, what):
    if m := re.match(r"(?:please )?remind me (?:to|that|about) (.+)$", what or "", re.I): return [missions.step("say", "remind_now", {"text": m[1].strip(" .")}, say=what)]
    if any(brain.trade(p) for p, _ in planner.commands(what or "")): raise Refused(f"{brain.NOT_MINE} So nothing was set up.", "denied")
    P = planner.plan_of(ctx["agent"], what) if what else None
    if not P or P["do"] != "plan": raise Refused(f"I do not know how to do \"{what[:80]}\" by itself yet." if what else "What should run? Say it once, then say when.", "bad_input")
    return P["steps"] + ([missions.step("look1", "plan_look", {"request": what, "later": P["later"], "round": 1}, [s["id"] for s in P["steps"]], any=True, say="Read what came out")] if P["look"] else [])


@tool("run_at", "Run something once at a set time", PLAN, "write", {"at": T, "what": T}, need=["at"], hear=[r"^(?P<at>(?:(?:tomorrow|today|tonight|on \w+day|(?:next |this )?(?:mon|tues|wednes|thurs|fri|satur|sun)day),? )?at \d[\d:]*(?: ?[ap]\.?m\.?)?(?: (?:tomorrow|today|tonight))?|at noon|in (?:an?|half an|\d+|two|three|five|ten|twenty|thirty) (?:min\w*|hours?)|tomorrow (?:morning|evening|night)?),? (?P<what>(?:tell|show|read|give|start|run|open|play|close|check|turn|pause|set|make|stop|lock|quit|launch|find|sort|clean)\b.+?)[.!]?$", r"^(?:run|do|start) (?:this|that|it) (?P<at>(?:tomorrow|tonight|today|on |at |in |next |this |mon|tue|wed|thu|fri|sat|sun).*?)[.!]?$"])
def run_at(ctx, at, what=""):
    x = when(at)
    if not x: raise Refused("When should it run?", "which", slot="at", want="time")
    what = what or last_said(); S = steps_for(ctx, what); s = missions.schedule(what[:80], S, {"once": x.timestamp()}, ctx["agent"], key=f"once:{what}:{x:%Y%m%d%H%M}", goal=what, loud=True); z = context.zone()[0] or time.strftime("%Z"); return {"say": f"{what.rstrip('.')}: it runs {_day(x.timestamp())} ({z}). If the computer sleeps then, it runs once as soon as it wakes.", "schedule": s, "next": x.timestamp()}


@tool("routine_every", "Do something by itself: every morning, every Friday, the first weekday of the month", PLAN, "write", {"every": T, "what": T, "at": T}, need=["every"],
      hear=[r"^(?P<every>every month on the \d{1,2}(?:st|nd|rd|th)|on the \d{1,2}(?:st|nd|rd|th) of (?:every|each) month)(?: at (?P<at>\d{1,2}(?::\d\d)? ?[ap]m\b|[\w: ]+?))?,? (?P<what>(?!at\b).+?)[.!]?$", r"^(?P<every>every (?:day|morning|evening|night|weekday|hour|mon|tue|wed|thu|fri|sat|sun)[a-z]*)(?: at (?P<at>\d{1,2}(?::\d\d)? ?[ap]m\b|[\w: ]+?))?,? (?P<what>(?!at\b).+?)[.!]?$", r"^repeat (?:this |that |it )?(?P<every>(?:on )?(?:the )?(?:first|last) weekday(?: of (?:the|every|each) month| monthly| each month| every month)|every (?:day|morning|weekday|month|mon|tue|wed|thu|fri|sat|sun)[a-z]*)(?: at (?P<at>.+?))?[.!]?$"])
def routine_every(ctx, every, what="", at=""):
    e = every.lower(); what = what or last_said(); x = when(at if not at or re.search(r"[ap]m|:", at) else f"at {at}") if at else None; hour = f"{x:%H:%M}" if x else "20:00" if "evening" in e or "night" in e else "08:00"
    if at and not x: raise Refused("At what time?", "which", slot="at", want="time")
    if "morning" in e and x and x.hour >= 12: hour = f"{x.hour - 12:02d}:{x:%M}"
    from .tools_protocol import every as every_
    d = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)\b|\bday (\d{1,2})\b", e); gap = re.search(r"every (\d+) (min|hour)", "every 1 hour" if e.strip() == "every hour" and what.lower().startswith("remind me") else e);          # nobody wants to stand up at 3 AM
    w = {"every": "hour", "at": "00:00", "gap": min(720, max(5, int(gap[1]) * (60 if gap[2] == "hour" else 1))), "from": 480, "to": 1320} if gap else {"every": "month", "on": int(d[1] or d[2]) if d and 1 <= int(d[1] or d[2]) <= 31 else "last weekday" if "last" in e else "first weekday", "at": hour} if "month" in e else {"every": "hour", "at": "00:00"} if "hour" in e else {"every": "weekday", "at": hour} if "weekday" in e else {"every": next((d for d in missions.DAYS if re.search(rf"\b{d}", e)), "day"), "at": hour}
    S = steps_for(ctx, what); s = missions.schedule(what[:80], S, w, ctx["agent"], key=f"every:{what.lower()[:120]}", goal=what, loud=True); n = missions.coming(w); it = re.sub(r"^remind me (?=to |about |that )", "I remind you ", what.rstrip("."), flags=re.I); return {"say": f"{it[:1].upper() + it[1:]}: {every_(w)}. The next time is {_day(n)}. Say what runs by itself to see or stop it.", "schedule": s, "next": n}


@tool("schedule_off", "Stop something that runs by itself", PLAN, "write", {"what": T, "on": {"type": "boolean"}}, need=["what"], hear=[r"^(?:stop|turn off|switch off|cancel) (?:the |my )?(?P<what>every .+|.+? (?:schedule|every (?:day|morning|week|month)))[.!]?$"])
def schedule_off(ctx, what, on=False):
    s = one("schedule", re.sub(r"\b(?:schedule|every|day|morning|week|month)\b", " ", what, flags=re.I).strip() or what, "what"); store.put("schedule", {"on": on, "last": time.time()}, id=s["id"], by="owner"); return {"say": f"{s['title']} is {'on again' if on else 'off'}.", "schedule": s["id"]}


@tool("watch_for", "When somebody replies, do something, once per message", PLAN, "write", {"who": T, "do": T}, need=["who", "do"], hear=[r"^(?:when|as soon as|whenever|once) (?P<who>.+?) (?:replies|answers|writes back|responds),? (?:then )?(?P<do>.+?)[.!]?$"])
def watch_for(ctx, who, do):
    c = one("contact", who, "who"); p = context.project() or next((p for p in store.find("project", client=c["client"], limit=5) if p.get("status", "active") == "active"), None); w = store.put("watch", {"title": f"When {c['name']} replies: {do}", "who": c["id"], "do": do, "project": p and p["id"], "on": True, "since": time.time(), "seen": []}, key=f"reply:{c['id']}:{do.lower()}", client=c["client"], by="owner")
    return {"say": f"When {c['name']} replies, I {do}{' (' + p['title'] + ')' if p else ''}, once per message.", "watch": w}


def person_threads(c):
    """the conversations with this person: by address, else by name"""
    E = {str(e).lower() for e in [c.get("email"), *(c.get("emails") or [])] if e}; return [t for t in store.find("thread", limit=2000) if E & {str(x).lower() for x in t.get("who") or []} or not E and any(x.get("name", "").lower() == c.get("name", "-").lower() for x in t.get("msgs") or [])]


AUTO = re.compile(r"mailer-daemon|postmaster|no-?reply|do-?not-?reply|delivery (?:status|receipt|notification|has failed)|read receipt|out of (?:the )?office|automatic(?:ally)? (?:reply|generated)|auto-?reply|undeliverable", re.I)
def real_replies(t, since=0):
    """their own words in a conversation: no delivery receipt, no automatic answer, no newsletter"""
    return [x for x in t.get("msgs") or [] if not x.get("mine") and not x.get("bulk") and x["at"] > since and not AUTO.search(f"{x.get('from', '')} {x.get('name', '')} {t.get('title', '')[:60]} {x.get('text', '')[:200]}")]


@tool("replied", "Has somebody really replied?", PLAN, "read", {"who": T}, need=["who"], hear=[r"^(?:did|has) (?P<who>(?!any|some).+?) (?:reply|replied|answer(?:ed)?|write back|wrote back|respond(?:ed)?)(?: (?:yet|to me))?[.!?]?$", r"^(?P<who>(?:the |my )?client|.+?) (?:has )?(?:replied|replies|answered|answers|wrote back)$"])
def replied(ctx, who):
    if re.fullmatch(r"(?:the |my |a )?(?:current )?client|they|he|she", who.strip(), re.I):
        p = context.project(); L = store.find("contact", client=p["client"], limit=5) if p and p["client"] else [r for m in store.find("thread", limit=1) for r in store.find("contact", limit=500) if set(m.get("who") or []) & {r.get("email"), *(r.get("emails") or [])}]
        if not L: raise Refused("Which client?", "which", slot="who", want="text", choices=[{"id": c["id"], "kind": "contact", "title": context.label(c)} for c in store.find("contact", limit=5)])
        c = L[0]
    else: c = one("contact", who, "who")
    mine_at = lambda t: max((x["at"] for x in t["msgs"] if x.get("mine")), default=0); T_ = person_threads(c); hit = [(t, R[-1]) for t in T_ if (R := real_replies(t, mine_at(t)))]; auto = [x for t in T_ for x in t["msgs"] if not x.get("mine") and x["at"] > mine_at(t) and AUTO.search(f"{x.get('from', '')} {x.get('text', '')[:200]} {t['title']}")]
    if hit: t, x = max(hit, key=lambda h: h[1]["at"]); return {"say": f"Yes, {c['name']} wrote {store.nice(dt.datetime.fromtimestamp(x['at']), '%b %d, %I:%M %p')}: {x['text'][:160]}", "yes": True, "thread": t["id"], "who": c["id"], "items": [t]}
    return {"say": f"{c['name']} has not answered yet." + (" Only an automatic message came in, that is not an answer." if auto else "") + (" No conversation with them has been read here." if not T_ else ""), "yes": False, "who": c["id"], "items": []}


def watches(now=None):
    """every 20 seconds: a real new reply starts its mission, one per message"""
    for w in store.find("watch", on=True, limit=200):
        c = store.get(w["who"])
        if not c: continue
        for t in person_threads(c):
            for x in real_replies(t, w["since"]):
                if x["mid"] in w["seen"]: continue
                p = store.get(w.get("project") or "") or None; S = [missions.step("note", "project_note", {"project": p["id"], "text": f"{c['name']} replied: {x['text'][:300]}", "source": t["id"]}, say=f"Put {c['name']}'s reply into {p['title']}")] if p and re.search(r"\bproject\b", w["do"], re.I) else None
                if S is None: P = planner.plan_of("jarvis", w["do"]); S = P["steps"] if P and P["do"] == "plan" else [missions.step("task", "task_add", {"title": f"{c['name']} replied: {w['do']}"}, say="Put it on your list")]
                m = missions.start(w["title"], S, "jarvis", goal=w["do"], key=f"{w['id']}:{x['mid']}", source=t["id"], client=c["client"]); store.link(m["id"], t["id"], "about"); w = store.put("watch", {"seen": [*w["seen"], x["mid"]][-200:]}, id=w["id"], keep=False)


@tool("project_note", "Write a note into a project", "Projects and coding", "write", {"project": T, "text": T, "source": T}, need=["project", "text"])
def project_note(ctx, project, text, source=""):
    p = one("project", project); n = store.put("note", {"title": text[:80], "text": text, "project": p["id"]}, key=f"{p['id']}:{source}:{text[:60]}" if source else None, client=p["client"], source=source or ctx["mission"] or "said", by=ctx["agent"]); store.link(n["id"], p["id"], "in"); [store.link(n["id"], source, "from")] if store.get(source) else None; return {"say": f"Noted in {p['title']}.", "record": n}


@tool("note_write", "Write a note: his own words, in a project or on their own", "Missions and memory", "write", {"text": T, "project": T, "title": T}, need=["text"],
      hear=[r"^(?:please )?(?:take|make|write|save|keep|add|new|start) ?(?:down )?(?:me )?(?:a |an |this |another )?(?:new )?(?:quick )?note(?: to self)?(?: (?:for|in|to) (?:the |my )?(?P<project>[^:,]+?)(?: project)?)?(?:: ?|,? (?:that |saying )(?!me\b))(?P<text>.+)$", r"^(?:write|jot) (?:this |that )?down(?:: ?| that )(?P<text>.+)$", r"^(?:write|jot) (?:this |that )?down (?P<text>(?!(?:the|all|every|each|what|which|who|how|where|my|his|her|their|our)\b).+)$"])
def note_write(ctx, text, project="", title=""):
    if not title and not ctx["mission"] and (m := re.match(r"([^:.!?\n]{2,40}): (?=\S)", text)): title, text = m[1][0].upper() + m[1][1:], text[m.end():]      # "client update: the page is ready" = a title and the note
    p = one("project", project) if project else context.project(); n = store.put("note", {"title": (title or re.split(r"(?<=[.!?])\s|\n", text.strip())[0])[:80], "text": text.strip(), **({"project": p["id"]} if p else {})}, client=(p or {}).get("client", ""), source=ctx["mission"] or "said", by="owner" if not ctx["mission"] else ctx["agent"]); p and store.link(n["id"], p["id"], "in")
    return {"say": f"Written down{' in ' + p['title'] if p else ''}: {n['title']}{'' if n['title'][-1:] in '.!?' else '.'}", "note": n}


@tool("quiet_hours", "Keep small news quiet at night; a real alarm still comes through", PLAN, "write", {"on": {"type": "boolean"}, "from_": T, "to": T}, hear=[r"^keep (?:the )?(?:non-?urgent|small|normal|unimportant) (?:jobs|news|things|messages|notifications) quiet (?:over ?night|at night|while i sleep)[.!]?$", r"^(?:quiet hours|do not disturb)(?: from (?P<from_>[\w: ]+?) (?:to|until) (?P<to>[\w: ]+?))?[.!]?$"])
def quiet_hours(ctx, on=True, from_="", to=""):
    a, b = (when(f"at {x}" if re.fullmatch(r"\d+", x) else x) if x else None for x in (from_, to)); q = {"from": f"{a:%H:%M}" if a else "22:00", "to": f"{b:%H:%M}" if b else "07:00"} if on else None; store.meta("quiet", q)
    return {"say": f"Quiet from {store.nice(dt.datetime.strptime(q['from'], '%H:%M'), '%I:%M %p')} to {store.nice(dt.datetime.strptime(q['to'], '%H:%M'), '%I:%M %p')}: small news waits for the morning, the work goes on and every result is kept. A real alarm still comes through." if on else "Quiet hours are off.", "quiet": q}


@tool("catch_up", "Run what was missed while the computer was off, once", PLAN, "write", {"what": T}, hear=[r"^catch up on (?:a |the |my )?(?:skipped|missed) (?P<what>.+?)[.!]?$"])
def catch_up(ctx, what=""):
    W = context.words(what); s = next((s for s in store.find("schedule", limit=200) if W and all(w[:5] in s["title"].lower() for w in W)), None)
    if not s: raise Refused(f"Nothing called \"{what}\" runs by itself.", "bad_input")
    now, n, t = time.time(), 0, missions.slot(s["when"], time.time())
    while t and t > s["last"] and n < 60: n += 1; t = missions.slot(s["when"], t - 61)
    m = missions.start(s["title"], s["steps"], s["agent"], key=f"{s['id']}:{int(missions.slot(s['when'], now) or now)}", source="said", late=n); store.put("schedule", {"last": now}, id=s["id"], keep=False); f = planner.follow(m["id"], len(m["steps"])); return {**f, "say": (f"{n} time{'s' * (n != 1)} {'were' if n != 1 else 'was'} missed. I run it once, with what is true now. " if n else "None was missed, but here is a fresh one. ") + f["say"], "missed": n}


@tool("brief_from", "Build one brief from your day, FRIDAY and EDITH, side by side; a source that does not answer is named", G, "write", {"about": T}, hear=[r"^(?:build|make|write|give me) (?:me )?(?:a|one) (?:short )?brief from (?:the |my |all )?(?:two|three|\d+|several|all)? ?(?:sources|agents|places)(?: (?:about|on|for) (?P<about>.+?))?$"])
def brief_from(ctx, about=""):
    st = missions.step; S = [st("day", "today", say="Read your calendar and tasks", may=True), st("friday", "friday_brief", say="Ask FRIDAY about trading", by="friday", may=True), st("edith", "edith_brief", say="Ask EDITH about the agency", by="edith", may=True), *([st("found", "search", {"q": about}, say=f"Search your records for {about}", may=True)] if about else [])]
    S.append(st("brief", "brief_join", {"title": f"Brief: {about}" if about else "Brief"}, [s["id"] for s in S], any=True, say="Put them together")); m = missions.start(f"Brief from {len(S) - 1} sources", S, ctx["agent"], goal="One brief from several sources", source="said", plain=True); return planner.follow(m["id"], len(S), 12)


_BOTH = r"(?:[,.;]? (?:and |then )?(?:bring|put|join|combine|merge) (?:both|them|it)(?: all)?(?: together)? (?:in|into) (?:one|a)(?: jarvis| single| short)? brief)?$"
@tool("brief_agents", "Give EDITH and FRIDAY each their part at the same time and put both into one brief; each part keeps who did it", G, "write", {"edith": T, "friday": T}, need=["edith", "friday"], hear=[rf"^(?:ask|have|get|let) edith (?:for|to) (?P<edith>.+?),? (?:and|while) (?:ask )?friday (?:for|to) (?P<friday>.+?){_BOTH}", rf"^(?:ask|have|get|let) friday (?:for|to) (?P<friday>.+?),? (?:and|while) (?:ask )?edith (?:for|to) (?P<edith>.+?){_BOTH}"])
def brief_agents(ctx, edith, friday):
    def part(words, own, usual, only):
        w = re.search(r"\b(?:for|to|with) (?P<who>(?!me\b|a\b|an\b|the\b|this\b|my\b)[A-Z][\w &'-]+)$", words); h = own.search(words) and (usual, {"about": w["who"]} if w and "about" in tools.TOOLS[usual]["params"] else {}) or tools.match(words, True) or tools.match(f"show {words}", True)
        if not h: raise Refused(f"I do not know what \"{words}\" is. Name one thing, like a client draft or a status check.", "bad_input")
        if only and tools.TOOLS[h[0]]["level"] != "read" and h[0] != "friday_check": raise Refused("FRIDAY only reads and explains. That would change something, so I did not start.", "not_allowed")
        if tools.TOOLS[h[0]]["level"] == "ask": raise Refused(f"\"{tools.TOOLS[h[0]]['say']}\" needs your yes on its own first.", "bad_input")
        return h
    a = part(edith, re.compile(r"\b(?:client|customer|follow[- ]?up|recap)\b.*\bdraft\b|\bdraft\b.*\b(?:client|follow[- ]?up|recap|call)\b|^a draft$", re.I), "recap_write", False); b = part(friday, re.compile(r"\b(?:status|health|read[- ]only)\b|\bcheck(?: on)? (?:the |my )?(?:bots?|trading|accounts?)\b", re.I), "friday_health", True); st = missions.step
    S = [st("edith", *a, say=edith[0].upper() + edith[1:], by="edith", may=True), st("friday", *b, say=friday[0].upper() + friday[1:], by="friday", may=True), st("brief", "brief_join", {"title": "Brief from EDITH and FRIDAY"}, ["edith", "friday"], any=True, say="Put both together")]; m = missions.start("Brief from EDITH and FRIDAY", S, ctx["agent"], goal="One brief, each part with who did it", source="said", plain=True); return planner.follow(m["id"], len(S), 12)


@tool("brief_join", "Write one brief from what the steps before found, each part with who said it", G, "write", {"title": T})
def brief_join(ctx, title="Brief"):
    m = store.get(ctx["mission"] or ""); s = next((s for s in (m or {}).get("steps", []) if s["id"] == ctx["step"]), None)
    if not s: raise Refused("There is nothing to put together.", "bad_input")
    B = [b for b in m["steps"] if b["id"] in s["need"]]; ok = [b for b in B if b["status"] == "done"]; no = [b for b in B if b not in ok]; what = lambda i: "- " + missions.name(i) + (f" ({i['when']})" if i.get("when") else "")
    L = [f"# {title}, {store.nice(dt.datetime.now(), '%A %B %d')}"] + [x for b in ok for x in ("", f"## {b['say']} ({b['by'].upper()})", b["out"].get("say", ""), *[what(i) for i in (b["out"].get("items") or [])[:6] if isinstance(i, dict)])] + (["", "## No answer", *[f"- {b['say']}: {b.get('why') or 'no answer'}" for b in no]] if no else [])
    r = store.put("brief", {"title": f"{title} {dt.date.today()}", "text": "\n".join(L), "type": "sources", "missing": [b["id"] for b in no]}, by=ctx["agent"], source=m["id"]); say = f"{title}, from {len(ok)} of {len(B)} sources. " + " ".join((b["out"].get("say") or "").split("\n")[0] for b in ok)[:500] + "".join(f" {b['say']} gave no answer: {b.get('why') or 'no reason'}" for b in no)
    return {"say": say, "answer": say, "record": r, "text": r["text"], "items": [r]}


@tool("exports_run", "Save the last results several times into the same folder, each under its own name", G, "write", {"count": {"type": "integer", "minimum": 2, "maximum": 5}}, hear=[r"^(?:run|make|do) (?:two|2|both) exports? (?:in|into|to) (?:the same|one) folder$"])
def exports_run(ctx, count=2):
    from .tools_search import past
    if not past(): raise Refused("Search for something first, then I can export it.", "bad_input")
    m = missions.start(f"{count} exports", [missions.step(f"e{i}", "search_export", {"title": "research packet"}, say=f"Export {i}") for i in range(1, count + 1)], ctx["agent"], goal="Exports into one folder", source="said"); return planner.follow(m["id"], count, 8)


def late(now=None):
    for m in store.find("mission", limit=100, watch_late=True):
        if m["status"] not in missions.OPEN or m.get("late") or not m.get("due"): continue
        n, new = plans.left(m)
        if (n is not None and time.time() + n > m["due"]) or time.time() > m["due"] - 1800: store.put("mission", {"late": True}, id=m["id"], keep=False); missions.tell(f"{m['title']} may be late: it is due {_day(m['due'])}" + (f" and needs about {n / 60:.0f} more minutes." if n is not None else "."), m["id"], m["agent"])


missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ not in ("watches", "late")] + [watches, late]
