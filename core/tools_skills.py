"""Work he does by hand again and again, turned into one command, and a routine that proved itself, turned into a skill.
  repeated()   the same commands in the same order, in three sittings or more: how many commands and how many minutes that really was (measured, never guessed from done tasks)
  a skill      = a "routine" record with `skill`: what it does, an example, the words that start it, the only tools it may use, its tests. Every change is a version; a skill whose
                 tools or whose providers changed under it says "needs repair" and does not run until it is repaired or put back."""
import datetime as dt, difflib, re, statistics, time
from . import context, missions, planner, plans, store, tools, tools_learn as LE, when as clock
from .context import one
from .tools import Refused, tool

ME = "Missions and memory"; T, B, I = {"type": "string"}, {"type": "boolean"}, {"type": "integer", "minimum": 1, "maximum": 100000}
n_ = LE.n_; long = LE.long; mid = lambda L: statistics.median(L) if L else 0; cap = lambda s: s[:1].upper() + s[1:]
SKIP = {"answer_rate", "thing_open", "undo_last", "say_again", "stop_now", "auto_audit", "auto_make", "skill_list", "skill_check", "repeats_show", "command_history", "project_open", "room_open"}; REST = 1200


# ------------------------------------------------------------------ X31: what he does by hand, measured
def sittings():
    """his own single commands that worked, in order, one list per project and sitting. A command that already ran a whole routine is not work by hand"""
    G = {}
    for c in reversed(store.find("chat", limit=3000, scope="real")):
        m = store.get(c["mission"]) if c.get("mission") else None
        if not c.get("ok") or not c.get("did") or c["did"] in SKIP or c["did"] not in tools.TOOLS or m and m.get("routine"): continue
        L = G.setdefault(c.get("project") or c["client"] or "", [[]]); L[-1] and c["made"] - L[-1][-1]["made"] > REST and L.append([]); L[-1].append(c)
    return [(p, s) for p, L in G.items() for s in L if s]
def repeated(least=3):
    """[{tools, runs: [{commands, asked, seconds, project, at, chats}]}], the longest sequences first; one that is only a part of a longer one is not told twice"""
    H = {}
    for p, S in sittings():
        for n in (6, 5, 4, 3, 2):
            i = 0
            while i + n <= len(S):
                w = S[i:i + n]; k = tuple(c["did"] for c in w)
                if len(set(k)) == n: H.setdefault(k, []).append({"commands": n, "asked": sum(tools.TOOLS[t]["level"] == "ask" for t in k), "seconds": w[-1]["made"] - w[0]["made"] + (w[-1].get("seconds") or 0), "project": p, "at": w[0]["made"], "chats": w}); i += n
                else: i += 1
    out = []
    for k, R in sorted(H.items(), key=lambda x: (-len(x[0]) * len(x[1]), -len(x[0]))):
        if len(R) >= least and not any(set(k) <= set(o["tools"]) for o in out): out.append({"tools": k, "runs": R})
    return out
def by_hand(k):
    """his own number for this work, if he ever gave one: an estimate, kept apart from what was measured"""
    U = store.meta("by_hand") or {}; W = {x[:5] for t in k for x in context.words(f"{tools.TOOLS[t]['say']} {t.replace('_', ' ')}")} - {"write", "add", "make", "set", "show"}; return next(((w, n) for w, n in U.items() if {x[:5] for x in context.words(w)} & W), None)
def steps_of(o):
    """the steps of the last time, read again from his own sentences: what was the same every time stays, what changed is an input"""
    S = []; P = {}
    for i, c in enumerate(o["runs"][-1]["chats"]):
        t, a = tools.match(planner.plain(c["text"])) or (c["did"], {}); a = a if t == c["did"] else {}; seen = [(tools.match(planner.plain(r["chats"][i]["text"])) or ("", {}))[1] for r in o["runs"]]
        for k in a:
            if len({str(x.get(k)) for x in seen}) > 1: n = k if k not in P else f"{k}_{i + 1}"; P[n] = a[k]; a = {**a, k: "{" + n + "}"}
        S.append(missions.step(f"s{i}", c["did"], a, [f"s{i - 1}"] if i else [], True, tools.TOOLS[c["did"]]["say"]))
    return S, P
@tool("auto_audit", "What you do by hand again and again: how often, how many commands, how long; and what one command would change", ME, "read", {}, hear=[r"^what (?:should|could|can) (?:i|we|you) automate(?: (?:next|first|for me))?$", r"^(?:do |run |show )?(?:me )?(?:an |the |my )?(?:audit (?:of )?(?:my |the )?(?:repeated |manual |routine )?(?:work|jobs|automations?)|automation audit)$", r"^where do i (?:lose|waste|spend) (?:the most |too much )?time(?: by hand)?$", r"^what (?:work )?do i (?:still )?do by hand(?: (?:again and again|every time|all the time))?$"])
def auto_audit(ctx):
    L = repeated(); done = sum(t.get("status") == "done" for t in store.find("task", limit=5000, scope="real")); out = []
    for o in L[:5]:
        k, R = o["tools"], o["runs"]; q = [t for t in k if tools.TOOLS[t]["level"] == "ask"]; g = by_hand(k); used = {r["project"] for r in R if r["project"]}
        out.append({"title": ", then ".join(tools.TOOLS[t]["say"] for t in k), "tools": list(k), "runs": len(R), "projects": len(used), "before": {"commands": len(k), "yes": len(q)}, "after": {"commands": 1, "yes": len(q)}, "measured_seconds": round(mid([r["seconds"] for r in R])), "estimate_minutes": g and g[1], "estimate_of": g and g[0], "days": sorted({dt.date.fromtimestamp(r["at"]).isoformat() for r in R})})
    if not out: return {"say": "I see nothing you do by hand in the same order three times, so I propose nothing." + (f" You marked {n_(done, 'task')} as done; that says nothing about time saved, so I do not count it." if done else ""), "found": [], "items": []}
    a = out[0]; say = f"First: {a['title']}. Measured: {n_(a['runs'], 'time')}, {n_(a['before']['commands'], 'command')} each time, {long(a['measured_seconds'])} from the first to the last. As one routine: 1 command" + (f" and {n_(a['after']['yes'], 'yes', 'yeses')}, that stays" if a["after"]["yes"] else "") + "."
    say += f" Estimated, your own number: {a['estimate_of']} takes {clock.length(a['estimate_minutes'])} by hand." if a["estimate_minutes"] else " How much time that saves I can only say after it has run three times."
    return {"say": say + (f" {n_(len(out) - 1, 'other sequence')} after that." if out[1:] else "") + " Make it one command?", "found": out, "items": [], "ask": {"tool": "auto_make", "args": {"tools": a["tools"]}, "slot": "name", "yes": {}, "want": "text", "choices": []}}
@tool("auto_make", "Turn what you do by hand into one routine and try it on two projects, without changing anything", ME, "write", {"tools": {"type": "array"}, "name": T}, need=[], hear=[r"^(?:automate|make one command (?:of|from)) (?:that|this|it|the first(?: one)?)(?: (?:as|and call it) (?P<name>.+?))?$"])
def auto_make(ctx, tools=None, name=""):
    L = repeated(); o = next((x for x in L if tools and list(x["tools"]) == list(tools)), None) or (L[0] if L and not tools else None)
    if not o: raise Refused("I see no sequence you did three times. Say: what should I automate.", "bad_input")
    S, P = steps_of(o); from_ = [r["chats"][0]["text"] for r in o["runs"][-3:]]; title = cap(re.sub(r"^(?:as|call it) ", "", name.strip(" \"'."))) or "Routine: " + " and ".join(context.words(S[0]["say"])[:3]); before = {"commands": len(S), "asked": o["runs"][-1]["asked"], "seconds": round(mid([r["seconds"] for r in o["runs"]])), "runs": len(o["runs"])}
    r = store.put("routine", {"title": title, "steps": S, "params": P, "needs": [], "project": None, "from": None, "goal": title, "before": before, "seen": from_}, key=title.lower(), by="owner"); T_ = prove(r)
    ok = [t for t in T_ if t["ready"]]; bad = [t for t in T_ if not t["ready"]]
    return {"say": f"Kept as \"{title}\": {n_(before['commands'], 'command')} before, 1 now" + (f", and still {n_(before['asked'], 'yes', 'yeses')} of yours" if before["asked"] else "") + "." + (f" You can change: {', '.join(P)}." if P else "") + (f" Tried without changing anything on {' and '.join(t['title'] for t in ok)}: ready." if ok else "") + (f" Not ready for {bad[0]['title']}: {bad[0]['why']}." if bad else "") + ("" if len(T_) > 1 else " I could try it on one project only, so it is not proven for others.") + f" Say: run {title}. After three runs I compare the time; until then I claim none.", "routine": store.put("routine", {"proof": T_}, id=r["id"], keep=False), "proof": T_, "before": before}
def prove(r):
    """the routine on two different projects, only looked at: reads really run, what would write is checked"""
    out = []; was = store.meta("project_now"); L = [p for p in store.find("project", limit=50, scope="real") if p.get("status", "active") == "active"]; L.sort(key=lambda p: p["client"] == "")
    try:
        for p in L[:2]:
            store.meta("project_now", p["id"]); q = {**r, "params": {**r["params"], **({"project": p["id"]} if "project" in r["params"] else {}), **({"client": p["client"]} if "client" in r["params"] else {})}}; X = look(q); bad = [x for x in X if x["state"] not in ("ran", "only checked")]
            out.append({"id": p["id"], "title": p["title"], "ready": not bad, "why": f"\"{bad[0]['say']}\": {bad[0]['note']}" if bad else "", "steps": len(X), "wrote": 0})
    finally: store.meta("project_now", was)
    return out
def look(r):
    """each step without changing anything -> [{say, tool, state, note, gives}]; `gives` = the fields a read really brought, for the steps after it"""
    out, done = [], {}; S = plans.filled(r["steps"], r.get("params") or {})
    for s in S:
        t = tools.TOOLS.get(s["tool"]); a = missions.fill(s["args"], done); ids = [x["id"] for x in S]; hole = sorted({m for v in a.values() for m in re.findall(r"\{(\w+)\}", str(v)) if m not in ids}); x = {"id": s["id"], "say": s["say"] or (t or {}).get("say") or s["tool"], "tool": s["tool"], "gives": None}
        lack = [f"{m[0]}.{m[1]}" for v in s["args"].values() for m in re.findall(r"\$?(\w+)\.(\w+)", str(v)) if m[0] in done and m[1] not in done[m[0]]]
        if not t: x.update(state="gone", note="this tool is not there any more")
        elif new := set(a) - set(t["params"]): x.update(state="changed", note=f"it no longer takes {', '.join(sorted(new))}")
        elif lack: x.update(state="changed", note=f"the step before no longer gives {', '.join(sorted({m.split('.')[1] for m in lack}))}")
        elif hole: x.update(state="input missing", note=f"needs {', '.join(hole)}")
        elif tools.state(t)[0] != "ready": x.update(state="not ready", note=tools.state(t)[1])
        elif t["level"] == "read": q = tools.call(s["tool"], a, "jarvis"); x.update(state="ran" if q["ok"] else "would fail", note=q["say"].split("\n")[0][:160]); q["ok"] and x.update(gives=sorted(k for k in q if k not in ("ok", "say"))); done[s["id"]] = q if q["ok"] else {}
        else:
            try: tools.check(t, {k: v for k, v in a.items() if not (isinstance(v, str) and v.startswith("$"))} | {k: "x" for k, v in a.items() if isinstance(v, str) and v.startswith("$") and t["params"][k].get("type") == "string"}); x.update(state="only checked", note="it writes, so it was not done")
            except Refused as e: x.update(state="would fail", note=str(e))
        out.append(x)
    return out


# ------------------------------------------------------------------ X11: skills
def skills(): return [r for r in store.find("routine", limit=500, scope="real") if r.get("skill")]
def versions(r):
    """[(number, day, data)]: every time its steps or inputs really changed; the newest is the one that counts"""
    out = []
    for h in [*store.history(r["id"]), {"at": r["at"], "data": r}]:
        d = h["data"]
        if d.get("skill") and (not out or (d["steps"], d.get("params")) != (out[-1][2]["steps"], out[-1][2].get("params"))): out.append((len(out) + 1, h["at"], d))
    return out
def prints(steps): return {s["tool"]: {"takes": sorted(tools.TOOLS[s["tool"]]["params"]), "needs": sorted(tools.TOOLS[s["tool"]]["need"])} for s in steps if s["tool"] in tools.TOOLS}
def card(r): k = r["skill"]; return {"id": r["id"], "title": r["title"], "does": k["does"], "say": k["trigger"][0] if k["trigger"] else f"run {r['title']}", "example": k["example"], "inputs": sorted(r.get("params") or {}), "version": len(versions(r)), "state": k["state"]}          # what a list needs; the steps stay where they are until he opens one
def pick(what):
    L = skills(); w = re.sub(r"\b(?:the|my|this|that|skill|skills)\b", " ", what or "", flags=re.I).strip()
    if not L: raise Refused("There is no skill yet. Run something that works, then say: make a skill from that.", "bad_input")
    if not w: return L[0]
    r = one("routine", w, "what")
    if not r.get("skill"): raise Refused(f"{r['title']} is a routine, not a skill yet. Say: make a skill from {r['title']}.", "bad_input")
    return r
@tool("skill_make", "Turn a routine or a job that worked into a skill: example, words that start it, allowed tools, inputs, tests; every change is a version", ME, "write", {"what": T, "name": T, "trigger": T}, hear=[r"^(?:make|build|create|save|keep) (?:a |this as a |that as a |it as a )?skill(?: (?:from|out of|of) (?P<what>.+?))?(?: (?:called|named|as) (?P<name>.+?))?$", r"^turn (?P<what>.+?) into a skill(?: (?:called|named) (?P<name>.+?))?$"])
def skill_make(ctx, what="", name="", trigger=""):
    src = LE.recent("" if re.fullmatch(r"(?:this|that|it|the last (?:job|mission|routine))", (what or "").strip(), re.I) else what)
    if src["kind"] == "mission":
        if src["status"] != "done": raise Refused(f"{src['title']} did not end well ({src['status']}), so I do not make a skill of it.", "bad_input")
        S, P, need = plans.template(src["steps"]); said = src.get("goal") or src["title"]; title = cap(name.strip(" \"'.")) or src["title"][:60]; r = store.put("routine", {"title": title, "steps": S, "params": P, "needs": need, "project": None, "from": src["id"], "goal": said}, key=title.lower(), by="owner")
    else:
        r = src; said = (r.get("seen") or [r.get("goal") or r["title"]])[-1]; ran = LE.runs(r)
        if ran and not any(x["ok"] for x in ran): raise Refused(f"{r['title']} ran {n_(len(ran), 'time')} and never to its end. Repair it first.", "bad_input")
        if name: r = store.put("routine", {"title": cap(name.strip(" \"'."))}, id=r["id"], by="owner")
    X = look(r); bad = [x for x in X if x["state"] not in ("ran", "only checked")]
    if bad: raise Refused(f"Not yet: \"{bad[0]['say']}\": {bad[0]['note']}.", "bad_input")
    k = {"does": "; ".join(x["say"] for x in X)[:240], "example": said, "trigger": [t for t in (trigger.strip() or f"run {r['title'].lower()}",) if t], "tools": sorted({s["tool"] for s in r["steps"]}), "tests": [{"id": x["id"], "tool": x["tool"], "gives": x["gives"]} for x in X], "around": prints(r["steps"]), "state": "ready", "why": [], "checked": time.time()}
    r = store.put("routine", {"skill": k}, id=r["id"], by="owner"); w = [s for s in r["steps"] if tools.TOOLS[s["tool"]]["level"] == "ask"]
    return {"say": f"Skill \"{r['title']}\", version {len(versions(r))}: {n_(len(r['steps']), 'step')}, and it may use only {'this' if len(k['tools']) == 1 else 'these'} {n_(len(k['tools']), 'tool')}." + (f" You can change: {', '.join(r['params'])}." if r.get("params") else "") + (f" {n_(len(w), 'step')} still ask{'s' if len(w) == 1 else ''} for your yes." if w else "") + f" Its {n_(len(k['tests']), 'test')} passed. Say: {k['trigger'][0]}.", "skill": card(r), "items": [r]}
@tool("skill_list", "Which skills there are, or which one fits what you want", ME, "read", {"what": T}, hear=[r"^(?:which|what) skills (?:do (?:you|i|we) have|are there|can (?:you|i) use)(?: for (?P<what>.+?))?$", r"^(?:show|list)(?: me)? (?:all )?(?:the |my |your )?skills(?: for (?P<what>.+?))?$", r"^(?:do (?:you|i|we) have|is there|find(?: me)?) (?:a|any) skills? (?:for|that|to|which) (?P<what>.+?)$"])
def skill_list(ctx, what=""):
    L = skills()
    if not L: return {"say": "There is no skill yet. Run something that works, then say: make a skill from that.", "skills": []}
    if what:
        W = {w[:5] for w in context.words(what)}; score = lambda r: len(W & {w[:5] for w in context.words(f"{r['title']} {r['skill']['does']} {r['skill']['example']} {' '.join(r['skill']['trigger'])}")}) / max(1, len(W)); F = sorted([(score(r), r) for r in L if score(r) >= .4], key=lambda x: -x[0]); L = [r for _, r in F]
        if not L: return {"say": f"No skill fits \"{what}\". You have {n_(len(skills()), 'skill')}: {', '.join(r['title'] for r in skills()[:5])}.", "skills": []}
    C = [card(r) for r in L[:12]]; return {"say": f"{n_(len(L), 'skill')}{' for that' if what else ''}: " + "; ".join(f"{c['title']} (say \"{c['say']}\"" + (", needs repair" if c["state"] != "ready" else "") + ")" for c in C[:5]) + ".", "skills": C}
@tool("skill_open", "Open one skill: its steps, inputs, tests and versions", ME, "read", {"what": T}, need=["what"], hear=[r"^(?:open|show(?: me)?|explain) (?:the |my )?(?P<what>.+?) skill$", r"^how does (?:the |my )?(?P<what>.+?) skill work$"])
def skill_open(ctx, what):
    r = pick(what); k = r["skill"]; V = [{"version": n, "day": store.nice(dt.datetime.fromtimestamp(t), "%a %b %d"), "steps": len(d["steps"])} for n, t, d in versions(r)[:-1]]
    return {"say": f"{r['title']}, version {len(V) + 1}: " + "; ".join(f"{i}. {s['say'] or tools.TOOLS.get(s['tool'], {}).get('say', s['tool'])}" for i, s in enumerate(r["steps"], 1)) + f". Example: \"{k['example']}\"." + (f" It needs repair: {k['why'][0]}." if k["state"] != "ready" and k["why"] else "") + (f" {n_(len(V), 'older version')} kept." if V else ""), "skill": card(r), "steps": r["steps"], "tests": k["tests"], "versions": V, "items": [r]}


def fits(r):
    """does a skill still stand? -> [what is wrong, one line per step]. Its own tests again, against the tools and providers as they are now; nothing is changed by it"""
    k = r["skill"]; W, now, was = [], look(r), {t["id"]: t for t in k["tests"]}
    for x in now:
        t = was.get(x["id"]) or {}; lost = sorted(set(t.get("gives") or []) - set(x["gives"] or [])) if x["state"] == "ran" else []; use = [f for f in lost if any(re.search(rf"\$?{x['id']}\.{f}\b", str(s["args"])) for s in r["steps"])]
        if x["tool"] not in k["tools"]: W.append({"id": x["id"], "say": x["say"], "why": "this tool is not on the skill's list"})
        elif x["state"] not in ("ran", "only checked"): W.append({"id": x["id"], "say": x["say"], "why": x["note"], "hard": x["state"] in ("gone", "changed", "would fail", "input missing"), "wait": x["state"] == "not ready"})
        elif use: W.append({"id": x["id"], "say": x["say"], "why": f"its answer no longer has {', '.join(use)}", "hard": True})
    return W
@tool("skill_check", "Test the skills against the tools and services as they are today, and say what needs repair", ME, "write", {"what": T}, hear=[r"^(?:test|check|try) (?:all )?(?:the |my |our )?skills(?: again)?$", r"^(?:test|check|try) (?:the |my )?(?P<what>.+?) skill(?: again)?$", r"^(?:do|does) (?:the |my )?(?P<what>.+?)?(?: ?skills?) still work$", r"^which skills? (?:need|needs) repair$"])
def skill_check(ctx, what=""):
    L = [pick(what)] if what else skills()
    if not L: raise Refused("There is no skill yet.", "bad_input")
    out = []
    for r in L[:20]:
        W = fits(r); hard = [w for w in W if not w.get("wait")]; st = "repair" if hard else "waits" if W else "ready"; r["skill"]["state"] != st and store.put("routine", {"skill": {**r["skill"], "state": st, "why": [f"\"{w['say']}\": {w['why']}" for w in W], "checked": time.time()}}, id=r["id"], keep=False)
        out.append({"id": r["id"], "title": r["title"], "version": len(versions(r)), "state": st, "wrong": W})
    bad = [x for x in out if x["state"] != "ready"]; return {"say": f"{len(out) - len(bad)} of {n_(len(out), 'skill')} work as before." + "".join(f" {x['title']} {'needs repair' if x['state'] == 'repair' else 'has to wait'}: " + "; ".join(f"\"{w['say']}\", {w['why']}" for w in x["wrong"][:3]) + "." for x in bad[:3]) + (f" Say: repair the {next(x for x in bad if x['state'] == 'repair')['title']} skill. Until then it does not run; the version before is kept." if any(x["state"] == "repair" for x in bad) else ""), "skills": out, "items": [r for r in L if any(x["id"] == r["id"] for x in bad)][:5]}
def mended(r):
    """(new steps, [what was changed], [what I cannot do alone]): a renamed input is put right, a tool that is gone is replaced only by one with nearly the same name"""
    S = [{**s, "args": dict(s["args"])} for s in r["steps"]]; did, no = [], []
    for s in S:
        t = tools.TOOLS.get(s["tool"]); say = s["say"] or s["tool"]
        if not t:
            n = [x for x in difflib.get_close_matches(s["tool"], list(tools.TOOLS), 3, .85) if tools.TOOLS[x]["level"] == "read" and set(s["args"]) <= set(tools.TOOLS[x]["params"])]            # only another way to look; what writes is never swapped on a guess
            if not n: no.append(f"\"{say}\": the tool is gone and nothing here is close to it"); continue
            did.append(f"\"{say}\" uses {tools.TOOLS[n[0]]['say'].lower()} now"); s["tool"], t = n[0], tools.TOOLS[n[0]]
        for k in [k for k in s["args"] if k not in t["params"]]:
            free = [p for p in t["params"] if p not in s["args"]]; must = [p for p in free if p in t["need"]]; n = must if len(must) == 1 else difflib.get_close_matches(k, free, 1, .6)
            if n: s["args"][n[0]] = s["args"].pop(k); did.append(f"\"{say}\": {k} is called {n[0]} now")
            elif k in t.get("need", []) or free and must: no.append(f"\"{say}\": I do not know where {k} belongs")
            else: s["args"].pop(k); did.append(f"\"{say}\" no longer needs {k}")
    X = {x["id"]: x for x in look({**r, "steps": S})}
    for s in S:
        for k, v in list(s["args"].items()):
            for i, f in re.findall(r"\$?(\w+)\.(\w+)", str(v)):
                g = (X.get(i) or {}).get("gives")
                if g is not None and f not in g:
                    n = difflib.get_close_matches(f, g, 1, .6)
                    if n: s["args"][k] = re.sub(rf"\b{i}\.{f}\b", f"{i}.{n[0]}", s["args"][k]); did.append(f"\"{X[i]['say']}\" gives {n[0]} instead of {f}")
                    else: no.append(f"\"{X[i]['say']}\" no longer gives {f}")
    return S, did, no
@tool("skill_fix", "Repair a skill whose tools changed; the version before stays", ME, "write", {"what": T}, hear=[r"^(?:repair|fix|mend|update) (?:the |my )?(?P<what>.+?) skill$"])
def skill_fix(ctx, what=""):
    r = pick(what)
    if not [w for w in fits(r) if not w.get("wait")]: r["skill"]["state"] == "repair" and store.put("routine", {"skill": {**r["skill"], "state": "ready", "why": []}}, id=r["id"], keep=False); return {"say": f"{r['title']} works as it is. I changed nothing.", "skill": card(r), "changed": []}
    S, did, no = mended(r); q = {**r, "steps": S, "skill": {**r["skill"], "tools": sorted({s["tool"] for s in S}), "tests": []}}; left = [w for w in fits(q) if not w.get("wait")]
    if no or left: return {"say": f"I cannot repair {r['title']} alone: " + "; ".join(no or [f"\"{w['say']}\", {w['why']}" for w in left][:3]) + ". I left it as it was; it does not run until then.", "skill": card(r), "changed": [], "open": no or [w["why"] for w in left]}
    X = look(q); old = len(versions(r)); more = set(q["skill"]["tools"]) - set(r["skill"]["tools"]); r = store.put("routine", {"steps": S, "skill": {**q["skill"], "tests": [{"id": x["id"], "tool": x["tool"], "gives": x["gives"]} for x in X], "around": prints(S), "state": "ready", "why": [], "checked": time.time()}}, id=r["id"], by="owner")
    return {"say": f"Repaired: {'; '.join(did)}. {r['title']} is version {len(versions(r))} now, and its tests pass." + (f" It may use {n_(len(more), 'other tool')} for that." if more else "") + f" Version {old} is kept. Say: go back to version {old} of the {r['title']} skill.", "skill": card(r), "changed": did, "was": old}
@tool("skill_back", "Put a skill back to an earlier version", ME, "write", {"what": T, "version": I}, need=["what", "version"], hear=[r"^(?:go|roll|put it) back to version (?P<version>\d+) of (?:the |my )?(?P<what>.+?)(?: skill)?$", r"^(?:restore|bring back) version (?P<version>\d+) of (?:the |my )?(?P<what>.+?) skill$"])
def skill_back(ctx, what, version):
    r = pick(what); V = versions(r); h = next((d for n, _, d in V if n == version), None)
    if not h: raise Refused(f"{r['title']} has no version {version}. It has {n_(len(V), 'version')}.", "bad_input")
    n = store.put("routine", {k: h[k] for k in ("title", "steps", "params", "skill") if k in h}, id=r["id"], by="owner"); W = [w for w in fits(n) if not w.get("wait")]; W and store.put("routine", {"skill": {**n["skill"], "state": "repair", "why": [f"\"{w['say']}\": {w['why']}" for w in W]}}, id=n["id"], keep=False)
    return {"say": f"{n['title']} is as it was in version {version}; that is version {len(versions(n))} now, and version {len(V)} is kept." + (f" It does not work with today's tools: \"{W[0]['say']}\", {W[0]['why']}. So it does not run." if W else " Its tests pass."), "skill": card(store.get(n["id"]))}
def may_run(r):
    """asked before a routine runs: a skill runs only when it is whole, and only with the tools on its list"""
    k = r.get("skill")
    if not k: return
    if k["state"] == "repair" and [w for w in fits(r) if not w.get("wait")]: raise Refused(f"{r['title']} needs repair first: {k['why'][0]}. Say: repair the {r['title']} skill.", "not_ready")
    if x := [s for s in r["steps"] if s["tool"] not in k["tools"]]: raise Refused(f"{r['title']} may not use \"{tools.TOOLS.get(x[0]['tool'], {}).get('say', x[0]['tool'])}\": that tool is not on its list. Say: make a skill from {r['title']}, if you want it in.", "denied")
def called(text):
    """his whole sentence is what starts a skill"""
    t = " ".join(text.lower().strip(" .!?").split()); return next((("routine_run", {"name": r["title"]}) for r in skills() if t in {x.lower() for x in (*r["skill"]["trigger"], r["skill"]["example"] if len(r["skill"]["example"]) > 12 else "")}), None)
