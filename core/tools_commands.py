"""What he says to steer JARVIS itself: open the second one, show me how you would do it, undo that, stop and save, actually 40 minutes, back to the website conversation.
The sentence itself is read in core/planner.py; what "that" means is in core/context.py."""
import datetime as dt, re, time
from . import brain, context, missions, planner, plans, store, tools, tools_mac, tools_org
from .context import one
from .tools import Refused, also, tool
from .tools_core import iso, plain, when

T = {"type": "string"}; ME, PLAN, PROJ = "Missions and memory", "Planning", "Projects and coding"
NTH = "|".join(context.NTH) + r"|last|other|\d{1,2}(?:st|nd|rd|th)"
SPOT = rf"(?:(?:the|that|this|my) )?(?:(?:{NTH}) (?:one|result|{context.NOUN})|(?:one|it|that|this)\b(?: (?:one|{context.NOUN}))?|number \d+)"

# other ways to say it, for tools of other files
also("agenda_show", r"^(?:check|look at|go through) (?:my |the )?(?:meetings|calendar|appointments)(?: (?:for )?(?P<day>today|tomorrow))?")
also("inbox", r"^(?:summari[sz]e|sum up|go through|check) (?:my |the )?inbox")
also("focus_start", r"^(?:set|start|give me|begin)(?: up)? (?:a |an )?(?P<minutes>\d+)[- ]?min(?:ute)?s? (?:focus|work|quiet)(?: block| session| time)?(?: (?:on|for) (?P<title>.+?))?[.!]?$")
also("activity", r"^what happened (?:while|when|since) i was (?:away|asleep|out)")
also("mail_answer", r"^(?:prepare|draft|write)(?: me)? (?:a |an |the )?(?:response|reply|answer)$")


# ------------------------------------------------------------------ opening what he points at
def opened(r):
    """a record or a file, the way the page can open it; a file also opens in its own app on his computer"""
    path = r.get("path") or ""
    if path:
        p = tools_mac.inside(path)
        if tools_mac.OS: tools_mac.run(["/usr/bin/open", str(p)] if tools_mac.MAC else ["explorer.exe", str(p)])
    return {"open": r.get("link") or r.get("url") or "/" + tools_org.PAGE.get(r.get("room") or tools_org.WATCH.get(r["kind"], ("home",))[0], tools_org.PAGE["home"]), "record": r}


@tool("thing_open", "Open what you point at: a result, a file, a task, a draft, a brief", ME, "read", {"what": T}, need=["what"], hear=[rf"^(?:open|show|bring up)(?: me)? (?P<what>{SPOT})[.!?]?$"])
def thing_open(ctx, what):
    k = next((k for w, k in context.KIND.items() if re.search(rf"\b{w}s?$", what.strip(" .!?"), re.I)), None); k = (k,) if isinstance(k, str) else k or ()
    if k and not any(store.find(x, scope="real", limit=1) for x in k): raise Refused(f"There is no {what.split()[-1].strip(' .!?').lower()} yet.", "bad_input")
    r = one(None, what, "what"); return {"say": f"Open: {context.label(r)}.", **opened(r), "text": r.get("text") or r.get("body") or ""}


@tool("project_go", "Go to a project: its folder, last draft, next step and what you last saw there", PROJ, "write", {"project": T}, need=["project"], hear=[r"^(?:open|go to|switch to|resume|show me) (?:the |my )?project (?P<project>.+?)[.!]?$", r"^(?:open|go to|switch to|resume|show me) (?:the |my )?(?P<project>(?!(?:last|whole)\b)[^,]+?)(?:'s)? (?:project|workspace)[.!]?$"])
def project_go(ctx, project):
    from . import tools_desk
    p = one("project", project); r = tools_org.project_ready(ctx, p["id"]); D = [d for d in store.linked(p["id"], kind="draft")]
    if tools_desk.hands.H.on is True and store.find("layout", limit=1, title=f"workspace: {p['title']}"):                 # a saved workspace comes back whole, each window once
        try: t = tools_desk.workspace_open(ctx, p["title"])["say"].split(": ", 1)[1]; r["say"] += f" {t[0].upper()}{t[1:]}"
        except Refused: pass
    elif tools_mac.OS and p.get("folder"):
        try: tools_mac.project_open(ctx, p["id"])
        except Refused: pass
    return {**r, "draft": D[-1] if D else None, "items": [p, *([D[-1]] if D else []), *r["files"][:4]]}


@tool("file_under", "File something under a project", PROJ, "write", {"what": T, "project": T}, need=["what", "project"], hear=[rf"^(?:file|put|save|move|add) (?P<what>{SPOT}) (?:under|to|in|into|with) (?:the |my )?(?P<project>(?!.* folder[.!]?$).+?)(?:'s)?(?: project| workspace)?[.!]?$"])
def file_under(ctx, what, project):
    r = one(None, what, "what"); p = one("project", project)
    if r["client"] and r["client"] != p["client"]: raise Refused(f"{missions.name(r)} belongs to another client. I keep them apart.", "denied")
    store.link(r["id"], p["id"], "in"); now = store.put(r["kind"], {"project": p["id"]}, id=r["id"], by=ctx["agent"]); return {"say": f"{missions.name(r)} is filed under {p['title']}." + (" The file itself did not move." if r.get("path") else ""), "record": now, "project": p}


# ------------------------------------------------------------------ corrections and undo
@tool("change_last", "Correct the last thing you asked for", ME, "write", {"tool": T, "args": {"type": "object"}, "open": {"type": "boolean"}}, need=["tool", "args"])
def change_last(ctx, tool, args, open=False):
    if tool == "focus_start" and (f := tools_mac.focus()) and not open:                                    # the running timer keeps its start; only its end moves
        n = args["minutes"]; ends = f["ends"] - f["minutes"] * 60 + n * 60
        if ends <= time.time(): raise Refused(f"{n} minutes are already over in this session. Say stop focus, or a longer time.", "bad_input")
        f = store.put("event", {"minutes": n, "ends": ends, "end": dt.datetime.fromtimestamp(ends).astimezone().isoformat(timespec="seconds"), "title": args.get("title") or f["title"]}, id=f["id"], by="owner"); return {"say": f"Changed: {f['title']} is {n} minutes now, until {tools_mac.clock(ends)}.", "focus": f}
    if not open:
        r = next((r for x in context.talk()["things"] if (r := context.record(x)) and r.get("status") in context.OVER), None) if args.get("due") or args.get("start") or args.get("when") else None
        if r: return tools.TOOLS["done_already"]["fn"](ctx, args.get("due") or args.get("start") or args["when"])                                  # finished in the meantime: it is offered again, never quietly redone (core/tools_voice.py)
        back(None, only=tool)
        if tool == "task_add" and args.get("due") and args.get("title"):                                       # the lists were joined in between (pid): the task got a new revision, so nothing was taken back. The same task moves
            from . import tools_core as K
            x = K.when(args["due"]); t = next((t for t in store.find("task", status="open", title=args["title"]) if t.get("pid") and time.time() - t["made"] < 3600), None)
            if x and t: t = store.put("task", {"due": x.astimezone().isoformat(timespec="seconds") if t.get("ring") else K.iso(x)}, id=t["id"], by="owner"); return {"say": f"Changed. {t['title']}: {K.plain(t['due'])}.", "task": t}
    with store.touching() as new: out = tools.call(tool, args, ctx["agent"], ctx["mission"], ctx["step"])
    store.meta("fixed", {"tool": tool, "ids": list({x[0] for x in new})})                                  # corrected twice ("no, Maya", "no, the other one"): only what this one made goes, the first stays away
    if not out["ok"]: raise Refused(out["say"], out["kind"], **{k: v for k, v in out.items() if k not in ("ok", "say", "kind")})
    return {**out, "say": f"Changed. {out['say']}"}


def back(mission=None, only=None, record=None):
    """take back what the last tool call (or a whole mission) changed. What he changed since then stays. record = the last change to that one thing, whatever was done after it"""
    done, L = set(store.meta("undone") or []), [l for l in reversed(store.logs(ref=mission, limit=3000)) if l["data"].get("undo")]; L = [l for l in L if l["n"] not in done]
    F = (store.meta("fixed") or {}) if only and L and L[0]["data"].get("tool") == "change_last" else None
    if only: L = [l for l in L[:1] if l["data"].get("tool") == only or F and F["tool"] == only]
    if record: L = [l for l in L if any(id == record for id, *_ in l["data"]["undo"])]
    L = L if mission else L[:1]; took, kept = [], []
    with store.db():
        for l in L:
            first, last = {}, {}
            for id, a, b in l["data"]["undo"]: first.setdefault(id, a); last[id] = b
            for id in reversed(first):
                r = store.get(id) if not F or id in F["ids"] else None
                if not r: continue
                if first[id] == -1:
                    if r["gone"]: store.put(r["kind"], {}, id=id, by="owner"); took.append(r)
                elif r["gone"]: continue
                elif store.touched(r, last[id]): kept.append(r)
                elif first[id] == 0: store.drop(id); took.append(r)
                else:
                    store.undo(id, first[id]); took.append(r)
                    if r["kind"] == "task" and r.get("pid"): store.put("task", {k: r[k] for k in ("pid", "synced") if r.get(k)}, id=id, keep=False)          # what the Planner holds is still what it held: otherwise its old hour comes back
        store.meta("undone", [*done, *(l["n"] for l in L)][-500:])
    return L, took, kept


def files_too(ctx):
    """was the last change a move of real files? Then the files go back, not only what is written here about them"""
    done = set(store.meta("undone") or []); logs = [l for l in store.logs(limit=3000) if l["data"].get("undo") and l["n"] not in done]; last = max(logs, key=lambda l: l["n"], default=None)
    b = next((r for id, *_ in (last or {"data": {"undo": []}})["data"]["undo"] if (r := store.get(id)) and r["kind"] == "batch" and r["status"] in ("done", "undone")), None)
    if not b: return None
    out = tools.call("files_back", {"batch": b["id"]}, ctx["agent"]) if b["status"] == "done" else None; mine = [l["n"] for l in store.logs(limit=3000) if any(id == b["id"] for id, *_ in l["data"].get("undo") or [])]; store.meta("undone", [*done, *mine][-500:])
    if out and not out["ok"]: raise Refused(out["say"], out["kind"])
    return out and {**out, "undid": True}


@tool("undo_last", "Undo the last thing, or everything one mission did", ME, "write", {"mission": T, "record": T}, hear=[r"^(?:undo|take back|reverse) (?:that|it|this|the last (?:thing|one|step|action))?[.!]?$", r"^undo[.!]?$", r"^undo (?:the )?mission (?P<mission>.+)"])
def undo_last(ctx, mission="", record=""):
    if not mission and not record and (f := files_too(ctx)): return f
    m = one("mission", mission, closed=True) if mission else None; L, took, kept = back(m and m["id"], record=record)
    if not L: raise Refused("There is nothing here I can take back.", "bad_input")
    paths = [r["path"] for r in took if r.get("path")]; say = f"Taken back: {', '.join(missions.name(r) for r in took[:4])}." if took else "Nothing was taken back."
    return {"undid": True, "say": say + (f" {', '.join(missions.name(r) for r in kept[:3])} changed since then, so that stays." if kept else "") + (" The file itself is still in its folder." if paths else ""), "items": took, "kept": kept}


# ------------------------------------------------------------------ plans: look first, then go
@tool("plan_show", "Show how you would do something, without doing it", ME, "write", {"what": T}, hear=[r"^(?:show|tell) me (?:how you would|how you'?d) (?:do|handle|approach) (?:it|that|this)[.!?]?$", r"^(?:show|tell) me (?:how you would|how you'?d) (?P<what>.+)", r"^(?:what|how) would you do(?: about (?P<what>.+?))?[.!?]?$", r"^(?:make|show)(?: me)? (?:a |the )?plan (?:for|to) (?P<what>.+)", r"^(?:preview|dry run)[: ]+(?P<what>.+)"])
def plan_show(ctx, what=""):
    text = what or next((c["text"] for c in store.find("chat", limit=10) if not re.search(r"how you|would you|^(?:yes|no|go)\b", c["text"], re.I)), "")
    if not text: raise Refused("A plan for what?", "which", slot="what", want="text")
    P = planner.plan_of(ctx["agent"], text)
    if not P or P["do"] != "plan": raise Refused((P or {}).get("say") or f"I cannot make a plan for \"{text[:80]}\" with my tools" + (" and no AI is connected here. I can keep it as a goal and count with you: say my goal is, and what you want." if brain.claude_ready() is not True else ". Say it in smaller parts."), "bad_input")
    m = planner.make(ctx["agent"], text, P["steps"], P["title"], P["look"], P["later"], preview=True); return {"say": plans.words(m) + "\nNothing has been done. Say go, or tell me what to change.", "mission": m, "steps": plans.effects(m)}


@tool("plan_go", "Start the plan I just showed", ME, "write", {"mission": T}, hear=[r"^(?:go|start|run it|do it|go ahead|yes,? do it|start (?:it|the plan)|run the plan)[.!]?$"])
def plan_go(ctx, mission=""):
    m = store.get(mission) if mission else next((m for m in store.find("mission", limit=20) if m["status"] == "preview" and time.time() - m["made"] < 86400), None)
    if not m or m["status"] != "preview": raise Refused("There is no plan waiting. Tell me what to do.", "bad_input")
    store.put("mission", {"status": "queued"}, id=m["id"], by="owner", keep=False); store.log(ctx["agent"], f"Mission started: {m['title']}", ref=m["id"]); r = planner.follow(m["id"], len(m["steps"])); return {**r, "mission": m["id"]}


@tool("plan_look", "Read what came out and answer", "AI collaboration", "read", {"request": T, "later": {"type": "array"}, "round": {"type": "integer", "minimum": 1, "maximum": planner.ROUNDS + 1}}, need=["request"])
def plan_look(ctx, request, later=(), round=1): return planner.look(ctx, request, later, round)


@tool("stop_and_save", "Stop what is running and keep what is done", ME, "write", {}, hear=[r"^stop(?: here| now)?(?:,)? and (?:save|keep) (?:what you (?:have|got|did)|it|everything)", r"^stop there[.!]?$"])
def stop_and_save(ctx):
    L = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN]; n = 0
    for m in L: plans.halt(m["id"]); n += sum(s["status"] == "done" for s in m["steps"])
    d = missions.do and [s["out"]["say"].split("\n")[0] for m in L for s in m["steps"] if s["status"] == "done"][-3:]
    return {"say": f"Stopped {len(L)} mission{'s' * (len(L) != 1)}. {n} finished step{'s' * (n != 1)} kept." + (f" Last: {d[-1]}" if d else "") + " Say resume to go on." if L else "Nothing is running.", "items": L}


@tool("stop_all", "Stop everything at once", ME, "write", {}, hear=[r"^(?:stop|halt|cancel|freeze) (?:all|everything|all (?:active )?(?:work|missions|jobs))(?: (?:work|now|right now))?[.!]?$", r"^emergency stop"])
def stop_all(ctx):
    M = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN]; W = store.find("approval", status="waiting"); R = [f"{m['title']}: {s['say'] or s['tool']}" for m in M for s in m["steps"] if s["status"] == "running"]; store.meta("stop", True); store.log(ctx["agent"], "Everything stopped by the owner.", level="warn")
    W_ = lambda s: s["say"] or tools.TOOLS.get(s["tool"], s)["say"]; done = [f"{m['title']}: {W_(s)}" for m in M for s in m["steps"] if s["status"] == "done"]; unsure = [f"{m['title']}: {W_(s)}" for m in M for s in m["steps"] if s.get("unsure") and s["status"] == "waiting"]
    left = [f"{m['title']}: {W_(s)}" for m in M for s in m["steps"] if s["status"] in ("todo", "waiting")]; late = [f"{s['title']}" for s in store.find("schedule", on=True)]
    return {"say": f"Everything is stopped. {len(M)} mission{'s' * (len(M) != 1)} on hold, {len(left)} step{'s' * (len(left) != 1)} not started" + (f", {len(R)} still in the air: {'; '.join(R[:3])}. I do not know yet how that ends." if R else ".") + (f" Finished before the stop: {'; '.join(done[-3:])}." if done else "") + (f" Still unknown whether it went through: {'; '.join(unsure[:3])}." if unsure else "") + (f" {len(W)} question{'s' * (len(W) != 1)} still open." if W else "") + " Say go again when I may work.", "items": M, "done": done, "unsure": unsure, "pending": left, "running": R, "waiting": W, "schedules": late}
