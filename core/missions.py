"""A mission = a goal, its steps, and what came out: one record that survives a restart. A step is one tool call.

{"title", "goal", "agent", "status": preview|queued|running|waiting|paused|done|partly|failed|cancelled, "steps": [...], "night": only between 22:00 and 06:00, "front": he moved it to the front}
step: {"id", "tool", "args", "need": [step ids], "any": run even if a needed step failed, "may": the mission is fine without it, "when": "$check.yes" = only if that is true ("!$check.yes" = only if not),
       "status": todo|running|waiting|done|failed|skipped, "out", "why"}
An input written "$find.items.0.link" is filled with that part of step "find"'s result; "Call {{find.name}}" puts it into a sentence. Changing a plan while it runs: core/plans.py."""
import calendar, contextlib, datetime as dt, json, pathlib, re, secrets, threading, time
from . import aloud, store, tools

LIMITS = {"calls": 600, "ai": 40, "usd": 0, "minutes": 15}           # a day: tool calls, AI questions, dollars; minutes for one step
ID, OPEN, DAYS = re.compile(r"[a-z]+_[0-9a-f]{12,}"), ("queued", "running", "waiting"), ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


HELD, MOST = "On hold until you are back.", lambda name: 0             # MOST(tool) = the highest price of one call in dollars (core/tools_review.py)
def limits(): return {**LIMITS, **(store.meta("limits") or {})}
def spent(now=None): return {"calls": 0, "ai": 0, "usd": 0, **(store.meta(f"spent:{dt.date.fromtimestamp(now or time.time())}") or {})}
def step(id, tool, args=None, need=(), any=False, say="", by="", may=False, when=""): return {"id": id, "by": by, "tool": tool, "args": args or {}, "need": list(need), "any": any, "say": say, "status": "todo", "tries": 0, **({"may": True} if may else {}), **({"when": when} if when else {})}
def _save(m, **d): return store.put("mission", d, id=m["id"], by=m["agent"], keep=False)


def start(title, steps, agent="jarvis", goal="", key=None, scope="real", night=False, source="", client="", **more):
    """a second start with the same key returns the first mission: nothing runs twice. status="preview" = a plan to look at: nothing runs until he says go"""
    ids = [s["id"] for s in steps]
    if not steps or len(set(ids)) != len(ids) or any(n not in ids[:i] for i, s in enumerate(steps) for n in s["need"]): raise ValueError("steps need their own names and may only wait for earlier ones")
    with store.db():
        if key and (old := store.find("mission", scope=scope, limit=1, asked=key)): return old[0]
        m = store.put("mission", {"title": title, "goal": goal or title, "agent": agent, "status": "queued", "steps": steps, "night": night, "asked": key, "why": "", **more}, scope=scope, client=client, by=agent, source=source)
        store.log(agent, f"{'Plan made, not started' if m['status'] == 'preview' else 'Mission started'}: {title}", ref=m["id"]); return m


def fill(v, outs):
    if isinstance(v, dict): return {k: fill(x, outs) for k, x in v.items()}
    if isinstance(v, list): return [fill(x, outs) for x in v]
    if isinstance(v, str) and "{{" in v: return re.sub(r"\{\{(\w+(?:\.\w+)*)\}\}", lambda m: str(fill("$" + m[1], outs) or "") if m[1].split(".")[0] in outs else m[0], v)
    if not (isinstance(v, str) and v.startswith("$") and v[1:].split(".")[0] in outs): return v
    first, *path = v[1:].split("."); x = outs[first]
    for p in path:
        try: x = x[int(p)] if isinstance(x, list) else x[p]
        except (KeyError, IndexError, ValueError, TypeError): return None
    return x


def outs(id): return {s["id"]: s["out"] for s in (store.get(id) or {}).get("steps", []) if s.get("out")}
def true(when, o): no = when.startswith("!"); return bool(fill(when.lstrip("!"), o)) != no if when.lstrip("!")[1:].split(".")[0] in o else no
def spot(t, args):
    """what a step holds while it changes it: two steps never write to the same file, folder, website or record at once"""
    return {str(v) for k, v in args.items() if k in ("path", "folder", "file", "site", "task", "project", "to_folder") and v} if (tools.TOOLS.get(t) or {}).get("level") in ("write", "ask") else set()
QUICK = lambda s: (tools.TOOLS.get(s["tool"]) or {}).get("group") != "AI collaboration" and not (tools.TOOLS.get(s["tool"]) or {}).get("slow")
def at_night(now): h = dt.datetime.fromtimestamp(now).hour; return h >= 22 or h < 6


def claim(now, quick=False):
    """the next step that may run, marked as running; settles missions that have nothing left. quick = this hand keeps away from long AI work, so a short job never waits behind three long ones"""
    if store.meta("stop"): return None
    lim, used, hold = limits(), spent(now), store.meta("hold")
    with store.db():
        all_, held = [x for x in store.find("mission", limit=500) if x["status"] in OPEN], {}
        for m in all_: [held.setdefault(k, m["title"]) for s in m["steps"] if s["status"] == "running" for k in s.get("holds", [])]
        for m in sorted(reversed(all_), key=lambda m: (-(m.get("front") or 0), m["made"])):                       # what he moved to the front, then the oldest
            if m["night"] and not at_night(now): continue
            if hold and not (m.get("own") and m["made"] > hold["at"]): m["why"] == HELD or _save(m, why=HELD); continue
            S = {s["id"]: s for s in m["steps"]}; why, other = "", False
            for s in m["steps"]:
                if s["status"] == "running" and now - s["since"] > lim["minutes"] * 60: _late(m, s, now)
                if s["status"] == "waiting" and s.get("signin") and signed(s["signin"]): s.update(status="todo", signin=None, why="")
                if s["status"] == "waiting" and not s.get("ask") and not s.get("yours") and not s.get("signin") and (store.get(s.get("approval") or "") or {}).get("status") != "waiting": s["status"] = "todo"
                if s["status"] != "todo": why = why or (s["status"] == "waiting" and s["why"]) or ""; continue
                need = [S[n]["status"] for n in s["need"]]
                if any(x in ("todo", "running", "waiting") for x in need): continue
                if not s["any"] and any(x != "done" and not S[n].get("may") for n, x in zip(s["need"], need)): s.update(status="skipped", ended=now, **({"why": S[bad]["why"], "fine": True} if (bad := next((n for n in s["need"] if S[n].get("fine")), None)) else {"why": "A step before it did not work."})); continue
                if s.get("when") and not true(s["when"], outs(m["id"])): s.update(status="skipped", fine=True, ended=now, why=((S.get(s["when"].lstrip("!$").split(".")[0]) or {}).get("out") or {}).get("say") or "Not needed."); continue
                if s.get("next", 0) > now: why = why or "Trying again soon."; continue
                ai = (tools.TOOLS.get(s["tool"]) or {}).get("group") == "AI collaboration"
                if quick and not QUICK(s): other = True; continue                                              # it may run, only not by this hand: the job is not waiting
                mine = spot(s["tool"], fill(s["args"], outs(m["id"])) if s["args"] else {}); busy = next((k for k in mine if k in held), None)
                if busy: why = why or f"Waiting until \"{held[busy]}\" lets go of {busy.replace(chr(92), '/').rsplit('/', 1)[-1]}."; continue
                if used["calls"] >= lim["calls"] or (ai and used["ai"] >= lim["ai"]) or (lim["usd"] and ai and used["usd"] + sum(MOST(x["tool"]) for y in all_ for x in y["steps"] if x["status"] == "running") + max(MOST(s["tool"]), 1e-6) > lim["usd"] + 1e-7): why = "Today's limit is reached. It goes on tomorrow, or after you raise the limit."; continue
                s.update(status="running", by=s.get("by") or m["agent"], since=now, run=secrets.token_hex(4), tries=s["tries"] + 1, holds=sorted(mine)); _save(m, steps=m["steps"], status="running", why=""); return m, s
            left = [s["status"] for s in m["steps"] if s["status"] in ("todo", "running", "waiting")]
            if not left:
                good = [s["status"] == "done" or bool(s.get("fine")) for s in m["steps"] if not s.get("may") or s["status"] == "done"]; st = "done" if all(good) and good else "partly" if any(good) else "failed"
                if m.get("plain") and not m.get("answer"): m["answer"] = wrap(m)
                _save(m, steps=m["steps"], status=st, answer=m.get("answer") or "", why="", ended=now, sure=sure(m) if st != "failed" else "failed"); [_over(m, st) for _over in ENDED]; store.log(m["agent"], f"Mission {'finished' if st == 'done' else 'finished with gaps' if st == 'partly' else 'failed'}: {m['title']}", ref=m["id"], level="info" if st == "done" else "warn")
            elif other: _save(m, steps=m["steps"])
            elif "running" not in left: _save(m, steps=m["steps"], status="waiting", why=why)
            else: _save(m, steps=m["steps"], why=why)


def signed(id):
    """does this account answer again? A step that waits for a new sign-in goes on by itself then"""
    from . import connections as C
    return C.state(id)[0] not in ("expired", "needs sign-in", "disconnected")


ENDED = []                                               # who wants to know when a mission is over: f(mission, status)
def sure(m):
    """was it only done, or done and looked at again? Everything it wrote is read back: "checked", "not checked" (a thing here cannot see, like an opened app), or "missing" """
    L = [(t["level"], x) for s in m["steps"] if s["status"] == "done" and (t := tools.TOOLS.get(s["tool"])) and t["level"] != "read" for x in things(s.get("out")) or [None]]
    there = [None if x is None else pathlib.Path(x["path"]).is_file() if x.get("path") else bool((r := store.get(x["id"])) and not r["gone"]) for _, x in L]
    return "missing" if False in there else "not checked" if None in there else "checked"


def wrap(m):
    """what came out, in one or two sentences: the last results, and what is missing"""
    say = list(dict.fromkeys(s["out"]["say"].split("\n")[0] for s in m["steps"] if s["status"] == "done" and s["out"].get("say")))[-2:]; bad = [f"{(s.get('say') or s['tool'])[:80]}: {s['why']}" for s in m["steps"] if s["status"] == "failed"][:2]
    return " ".join(say + (["Not done: " + " ".join(bad)] if bad else []))


def _fail(s, why, now, again=True):
    more = again and s["tries"] < 3
    s.update(status="todo" if more else "failed", why=why, next=now + 30 * 4 ** s["tries"] if more else 0, run=None, **({} if more else {"ended": now}))


def _open(m, s):
    """his yes for this step was used, and nobody saw how it ended"""
    return any(a.get("spent") and not a.get("over") for a in store.find("approval", limit=20, mission=m["id"], step=s["id"]))
def _late(m, s, now): s.update(unknown(s["say"] or tools.TOOLS[s["tool"]]["say"])) if _open(m, s) else _fail(s, "It took too long.", now)


def work(clock=time.time, quick=False):
    """one step from start to finish; False when nothing can run now"""
    got = claim(clock(), quick)
    if not got: return False
    m, s = got; me = threading.get_ident(); HANDS[me] = (m["id"], s["id"], s["run"], s["since"])
    try: out = tools.call(s["tool"], fill(s["args"], outs(m["id"])), s["by"], m["id"], s["id"]); now = clock()
    finally: HANDS.pop(me, None)
    with store.db():
        m = store.get(m["id"])
        if not m: return True
        x = next(x for x in m["steps"] if x["id"] == s["id"]); day = f"spent:{dt.date.fromtimestamp(now)}"; u = spent(now); ai = (tools.TOOLS.get(s["tool"]) or {}).get("group") == "AI collaboration" and out.get("kind") not in ("not_ready", "waiting")
        store.meta(day, {"calls": u["calls"] + 1, "ai": u["ai"] + ai, "usd": round(u["usd"] + (out.get("cost") or 0), 4)})
        if x.get("run") != s["run"]: return True                       # it was given up in the meantime: a late answer changes nothing
        if out["ok"]: x.update(status="done", out=out if len(json.dumps(out, default=str)) < 60000 else {"ok": True, "say": out["say"], "cut": True}, why="", ended=now)
        elif out["kind"] == "waiting": x.update(status="waiting", approval=out["approval"], why=out["say"], tries=x["tries"] - 1)
        elif out["kind"] == "which": x.update(status="waiting", ask={"slot": out.get("slot"), "choices": out.get("choices") or [], "want": out.get("want")}, why=out["say"], tries=x["tries"] - 1)
        elif out.get("account"): x.update(status="waiting", signin=out["account"], why=out["say"], tries=x["tries"] - 1)                    # the sign-in ran out: what needs this account waits, everything else goes on
        elif out["kind"] == "stopped": x.update(status="todo", tries=x["tries"] - 1)
        elif out["kind"] == "unsure": x.update(unknown(x["say"] or tools.TOOLS[x["tool"]]["say"]))
        elif out["kind"] == "denied": x.update(status="skipped", why=out["say"])
        else: _fail(x, out["say"], now, again=out["kind"] == "failed")
        if out["ok"] and out.get("add"): add = out.pop("add"); m["steps"] += [{**a, "by": s["by"]} for a in add]             # a look at the results asked for more: checked in core/planner.py
        elif out["ok"] and (s["tool"] == "plan_look" or m.get("plain") and out.get("answer")): _save(m, answer=out.get("answer") or out["say"])          # this step sums it up
        _save(m, steps=m["steps"])
    if x["status"] == "waiting" and not x.get("signin"): _needs(m, x)
    return True


HANDS = {}                                               # who is busy with what: {thread: (mission, step, run, since)}
def hung(now):
    """the hands that wait for an answer that does not come (or that nobody wants any more). Their step is given up at its deadline; a late answer finds its run gone and changes nothing"""
    out, most = [], limits()["minutes"] * 60
    for t, (mid, sid, run, since) in list(HANDS.items()):
        with store.db():
            m = store.get(mid); s = next((x for x in (m or {}).get("steps", []) if x["id"] == sid), None)
            if s and s.get("run") == run and now - since > most: _late(m, s, now); _save(m, steps=m["steps"]); s = None
        if not s or s.get("run") != run: out.append(t)
    return out


TWICE = {"task_add"}                                     # these find what they wrote before: running them again changes nothing
ONCE = {"focus_start", "timer_set", "alarm", "appointment"}          # these write one record and nothing after it: when it is there, the step is done
def half(s, alone=True):
    """what a step that was cut off had already written and would write a second time, the newest first. A record with a key is found again, never doubled; it is this step's own when it holds the step's words"""
    if s["tool"] in TWICE: return []
    W = [a.lower() for a in s["args"].values() if isinstance(a, str) and len(a) > 2 and not a.startswith("$")]; own = lambda r: any(w in store._words({k: v for k, v in r.items() if k not in ("id", "by", "kind")}).lower() for w in W) if W else alone
    return [r for r in store.find(None, limit=60) if r["made"] >= s.get("since", 0) and not r["key"] and r["by"] == s["by"] and r["kind"] not in ("mission", "approval", "chat", "talk", "schedule") and own(r)]


def unknown(words):
    """a step that was sent on its way and whose end nobody saw: not done, not free to run again, until he has looked"""
    return {"status": "waiting", "run": None, "unsure": True, "left": [], "why": f"I cannot tell whether this went through: {words}. Please look, then say it.", "ask": {"slot": "half", "choices": [{"id": "keep", "title": "It went through"}, {"id": "again", "title": "It did not, do it again"}], "want": ""}}


def recover():
    """after a start: steps that were running when the computer stopped go back in the queue under the same id. An "ask" step asks again, so nothing moves twice on one yes; one that writes and
    had already written something waits for his word: keep that, or do it again"""
    n = 0
    with store.db():
        for m in store.find("mission", limit=500):
            hit = [s for s in m["steps"] if s["status"] == "running"]
            for s in hit:
                n += 1; s.update(status="todo", run=None, next=0, tries=s["tries"] - 1, why="The computer stopped in the middle; going on from here.")
                t = tools.TOOLS.get(s["tool"]) or {}
                if t.get("level") == "ask" and _open(m, s): s.update(unknown(s["say"] or t["say"])); continue          # his yes was used and the end was never seen
                if t.get("level") != "write" or not (W := half(s, len(hit) == 1)): continue
                if s["tool"] in ONCE and len(W) == 1: s.update(status="done", why="", ended=time.time(), out={"ok": True, "say": f"{name(W[0])[:80]}: already there when the computer stopped.", "items": W}); continue
                s.update(status="waiting", left=[r["id"] for r in W[:12]], why=f"The computer stopped while this was being written. Already here: {name(W[0])[:80]}" + (f" and {len(W) - 1} more" if len(W) > 1 else "") + ". Keep it, or do it again?", ask={"slot": "half", "choices": [{"id": "keep", "title": "Keep it, it is done"}, {"id": "again", "title": "Do it again"}], "want": ""})
            if hit: _save(m, steps=m["steps"])
        for a in store.find("approval", limit=200, status="yes", mission=None):                                   # the same for one he said yes to outside a mission
            if a.get("spent") and a.get("over") == 0: store.put("approval", {"over": time.time(), "status": "unsure"}, id=a["id"]); tell(f"I cannot tell whether this went through before the computer stopped: {a['say']}. Please look before you ask for it again.", a["id"], a["agent"])
    if n: store.log("jarvis", f"Back after a restart: {n} step{'s' if n > 1 else ''} picked up where it stopped.")
    return n


def do(id, what, to="", note=""):
    """pause | resume | cancel | retry | handoff"""
    with store.db():
        m = store.get(id)
        if not m or m["kind"] != "mission": raise tools.Refused("There is no such mission.", "bad_input")
        st = m["status"]
        if what == "pause" and st in OPEN: new = {"status": "paused"}
        elif what == "resume" and st == "paused": new = {"status": "queued"}
        elif what == "cancel" and st in OPEN + ("paused", "preview"): new = {"status": "cancelled", "ended": time.time(), "steps": [{**s, "status": "cancelled", "run": None} if s["status"] == "running" else s for s in m["steps"]]}      # an answer that still comes in finds its run gone
        elif what == "retry" and st in ("partly", "failed"):
            for s in m["steps"]:
                if s["status"] in ("failed", "skipped"): s.update(status="todo", tries=0, next=0, why="")
            new = {"status": "queued", "steps": m["steps"]}
        elif what == "handoff" and to in ("jarvis", "friday", "edith") and to != m["agent"]: new = {"agent": to, "from": m["agent"], "handed": note, "steps": [{**s, "by": s.get("by") or m["agent"]} if s["status"] in ("running", "done", "failed") else {**s, "by": "" if s.get("by") == m["agent"] else s.get("by", "")} for s in m["steps"]]}      # what is done or being written stays with who did it
        else: raise tools.Refused(f"This mission is {st}: it cannot {what}.", "bad_input")
        m = store.put("mission", new, id=id, by="owner", keep=False); store.log(m["agent"], {"handoff": f"{m.get('from', '').upper()} handed over: {m['title']}" + (f" ({note})" if note else "")}.get(what, f"Mission {what}: {m['title']}"), ref=id); return m


def go_on(id, plan, agent):
    """more steps for a mission that is already there: [(tool, args, words)]. The goal, what came out and what is done stay; a finished mission opens again"""
    with store.db():
        m = store.get(id)
        if not m or m["kind"] != "mission": raise tools.Refused("There is no such mission.", "bad_input")
        if m["status"] == "cancelled": raise tools.Refused("That mission was cancelled. Start a new one.", "bad_input")
        if agent != m["agent"]: m = do(id, "handoff", agent)
        n, S = len(m["steps"]), list(m["steps"])
        for i, (tool, args, words) in enumerate(plan): S.append({**step(f"more{n + i}", tool, args, [S[-1]["id"]], any=not i, say=words), "by": agent})
        store.log(agent, f"Goes on with: {m['title']}", ref=id); return store.put("mission", {"steps": S, "ended": None, **({} if m["status"] == "paused" else {"status": "queued"})}, id=id, by=agent)


def story(m, fresh=False):
    """what happened, one line per step: who, what came out, and how it stands now. fresh: he hears it the moment it is done, so a name stands there only when more than one of them worked, and "still open" goes without saying"""
    L = []; one = fresh and len({s.get("by") or m["agent"] for s in m["steps"]}) == 1
    for s in m["steps"]:
        o, who = s.get("out") or {}, (s.get("by") or m["agent"]).upper(); t, f = (store.get((o.get(k) or {}).get("id") or "") for k in ("task", "focus")); now = ""
        if t and not fresh: now = " It is done." if t["status"] == "done" else " It is still open."
        if f: left = f["ends"] - time.time(); now = f" {-(-left // 60):.0f} minutes left." if f["status"] == "running" and left > 0 else " It is over."
        L.append(("" if one else f"{who}: ") + f"{o['say'].splitlines()[0]}{now}" if s["status"] == "done" else ("" if one else f"{who}: ") + f"{(tools.TOOLS.get(s['tool']) or s)['say']}. " + (s.get("why") or {"todo": "Not started yet.", "running": "Running now."}.get(s["status"], "")))
    return L


# ---- speaking up by itself
FAR, HUSH, WAYS = [], [], []                                                    # FAR: other ways to reach him (his phone, a pop-up): f(text, urgent, ref). HUSH: other reasons to stay quiet: f(now). WAYS: his rules for news (tools_watch.way): f(text, ref, agent, urgent, now) -> "held", "inside" or ""
def quiet(now=None):
    """is it a time for real alarms only? His quiet hours, a focus session, or a meeting (core/tools_voice.py)"""
    q, t = store.meta("quiet"), f"{dt.datetime.fromtimestamp(now or time.time()):%H:%M}"
    return bool(q and (q["from"] <= t or t < q["to"] if q["from"] > q["to"] else q["from"] <= t < q["to"])) or bool(store.find("event", limit=1, what="focus", status="running")) or any(f(now) for f in HUSH)
def tell(text, ref=None, agent="jarvis", urgent=False, now=None):
    """say something nobody asked for: the page reads it aloud (log lines of level "tell"), the computer shows a notice. In quiet times it waits for the morning report, unless it is urgent"""
    way = ""
    for f in WAYS:
        with contextlib.suppress(Exception): way = way or f(text, ref, agent, urgent, now)
    if not urgent and (way == "held" or quiet(now)): return {"n": store.log(agent, text, ref=ref, level="held", urgent=False), "held": True, "way": "held"}
    return say_now(text, ref, agent, urgent, inside=way == "inside")
def say_now(text, ref=None, agent="jarvis", urgent=False, inside=False):
    n = store.log(agent, text, ref=ref, level="tell", urgent=urgent, inside=inside)
    for f in FAR if not inside else ():
        with contextlib.suppress(Exception): f(text, urgent, ref)
    return {"n": n, "held": False, "way": "inside" if inside else ""}
def _news(m, st):
    """a job he started is over, or broke: that is worth a word. One that ended while he was still looking at it is not"""
    if m.get("loud") and st != "failed":                                       # he asked for it at this hour: then the answer itself is the news
        a = next((s["out"]["say"] for s in reversed(m["steps"]) if (s.get("out") or {}).get("say") and s["status"] == "done"), "")
        if m["steps"][-1]["tool"] != "remind_now": tell(m.get("answer") or a or f"{m['title']} is done.", m["id"], m["agent"])
        return
    if m["source"] == "" or m["source"] == "schedule" and not m.get("loud") or m["source"] != "schedule" and time.time() - m["made"] < 20: return
    tell({"done": f"{m['title']} is done." + (" I checked it." if m.get("sure") == "checked" else ""), "partly": f"{m['title']} is done, with gaps: " + "; ".join(s["why"] for s in m["steps"] if s["status"] == "failed")[:200], "failed": f"{m['title']} did not work: " + next((s["why"] for s in m["steps"] if s["status"] == "failed"), "")[:200]}[st], m["id"], m["agent"])
ENDED.append(_news)
def _needs(m, s):
    """a job in the background stops for his word: said once. His yes only counts after the question was really shown to him (heard)"""
    if m["source"] == "schedule" or time.time() - m["made"] >= 20: tell(f"{m['title']} needs your {'yes' if s.get('approval') else 'answer'}. {s['why']}", m["id"], m["agent"])
def asks(m):
    """what a mission waits for, for a card with buttons: {"approval"} or {"step", "choices"}; None = nothing"""
    s = next((s for s in m["steps"] if s["status"] == "waiting" and not s.get("signin")), None) if m and m["kind"] == "mission" and m["status"] in OPEN else None; a = (s or {}).get("ask") or {}
    return s and {"mission": m["id"], "step": s["id"], "say": s["why"], "approval": s.get("approval") if (store.get(s.get("approval") or "") or {}).get("status") == "waiting" else None, "choices": a.get("choices") or []}
def heard(n):
    """the page has just shown or read out this line: from now on his plain yes, no or answer means its question. Ten minutes without one count as no answer"""
    from . import context
    l = next((l for l in store.logs(int(n) - 1, limit=20000) if l["n"] == int(n)), None); m = store.get((l or {}).get("ref") or ""); a = asks(m) if l and l["level"] == "tell" else None
    if a: s = next(s for s in m["steps"] if s["id"] == a["step"]); context.keep(ask={"approval": a["approval"], "slot": (s.get("ask") or {}).get("slot"), "choices": a["choices"], "mission": m["id"], "step": s["id"], "say": s["why"], "at": time.time()})
    return {"ok": True, "asks": a}


# ---- the live view: one shape for every screen (docs/os/CONTRACT.md, "Live view"; sample: tests/fixtures/mission_live.json)
def name(r): return str(next((r[k] for k in ("title", "name", "subject", "text", "say") if r.get(k)), r.get("kind") or "")).split("\n")[0][:140]
def things(out, most=12):
    """the records (and files) a tool's result holds, each once: {"id", "kind", "title"} or {"path", "kind": "file", "title"}"""
    L, seen = [], set()
    def add(x):
        if isinstance(x, str): x = store.get(x) if ID.fullmatch(x) else None
        if isinstance(x, dict) and x.get("id") and not x.get("kind") and ID.fullmatch(str(x["id"])): x = store.get(x["id"])
        if not isinstance(x, dict) or len(L) >= most: return
        if x.get("id") and x.get("kind") and x["kind"] not in ("chat", "approval"): t = {"id": x["id"], "kind": x["kind"], "title": name(x)}
        elif x.get("path"): t = {"path": str(x["path"]), "kind": "file", "title": x.get("title") or x.get("name") or str(x["path"]).replace("\\", "/").rsplit("/", 1)[-1]}
        else: return
        k = t.get("path") or t["id"]
        if k not in seen: seen.add(k); L.append(t)
    for k, v in (out or {}).items():
        if k != "approval": [add(x) for x in (v if isinstance(v, list) else [v])]
    add({"path": (out or {}).get("path")})
    return L


def logged(id):
    with store.db() as c: return c.execute("SELECT count(*) FROM log WHERE ref=?", (id,)).fetchone()[0]
def live(m, events=40):
    """what a screen draws while a mission runs. Times are seconds since 1970; "seconds" is how long a step really took. No made-up percentage: "count" is steps done of all"""
    now, over, S, W, R = time.time(), m["status"] in ("done", "partly", "failed", "cancelled"), [], [], []
    for s in m["steps"]:
        t, o = tools.TOOLS.get(s["tool"]) or {}, s.get("out") or {}; st = "cancelled" if s["status"] in ("todo", "waiting") and m["status"] == "cancelled" else s["status"]; L = things(o); a = None
        if st == "waiting": a = {"approval": s.get("approval"), "ask": (s.get("ask") or {}).get("choices"), "say": s.get("why", ""), "tool": s["tool"], "args": s["args"], **({"account": s["signin"]} if s.get("signin") else {})}; W.append({"step": s["id"], **a})
        S.append({"id": s["id"], "tool": s["tool"], "words": s.get("say") or t.get("say") or s["tool"], "level": t.get("level", ""), "status": st, "who": s.get("by") or m["agent"], "need": s["need"], "optional": bool(s.get("may")), "since": s.get("since"), "ended": s.get("ended"),
                  "seconds": round(max(0, (s.get("ended") or now) - s["since"]), 1) if s.get("since") and st in ("running", "done", "failed") else None, "tries": s["tries"], "why": s.get("why") or "", "say": (o.get("say") or "").split("\n")[0] if st == "done" else "", "links": L, "waits": a})
        R += [{**x, "step": s["id"], "made": t.get("level") in ("write", "ask")} for x in L if not any((x.get("id"), x.get("path")) == (y.get("id"), y.get("path")) for y in R)] if st == "done" else []
    end = m.get("answer") or (next((s["say"] for s in reversed(S) if s["say"]), "") if over else "")
    return {"id": m["id"], "title": m["title"], "goal": m["goal"], "agent": m["agent"], "status": m["status"], "why": m.get("why") or "", "made": m["made"], "ended": m.get("ended"), "rev": m["rev"], "source": m["source"], "count": {"done": sum(s["status"] == "done" for s in S), "all": len(S)}, "steps": S, "waiting": W,
            "sure": m.get("sure") or "", "result": {"say": end, "aloud": aloud.said(end), "items": R[-40:]}, "events": [{"n": l["n"], "at": l["at"], "who": l["agent"], "what": l["what"], "level": l["level"], "step": l["data"].get("step")} for l in store.logs(ref=m["id"], limit=events)], "logged": logged(m["id"]),
            "can": {"queued": ["pause", "cancel", "edit"], "running": ["pause", "cancel", "edit"], "waiting": ["pause", "cancel", "edit"], "paused": ["resume", "cancel", "edit"], "preview": ["go", "edit"], "partly": ["retry", "undo"], "failed": ["retry", "undo"], "done": ["undo"]}.get(m["status"], [])}


# ---- the clock: {"every": "day"|"weekday"|"mon".."sun"|"hour", "at": "06:00"}, {"every": "hour", "gap": minutes, "from": 480, "to": 1320} (minutes of the day), {"every": "month", "on": "first weekday"|"last weekday"|1..28, "at"} or {"once": epoch}. After a sleep only the latest missed time runs, once.
# Always the clock on his wall: 06:00 stays 06:00 across a time change; an hour that comes twice means the first one, an hour that does not exist runs right after the gap.
def _month(y, m, on, h, mi):
    n = calendar.monthrange(y, m)[1]; D = [dt.date(y, m, d) for d in range(1, n + 1)]; W = [d for d in D if d.weekday() < 5]
    d = W[0] if on == "first weekday" else W[-1] if on == "last weekday" else D[min(int(on), n) - 1]; return dt.datetime(d.year, d.month, d.day, h, mi)
def slot(when, now):
    """the latest set time that is not in the future. In the night the clocks change, a time that comes twice counts the first time, and one that is left out counts right after the jump: once either way"""
    if "once" in when: return when["once"] if when["once"] <= now else None
    if when["every"] == "month":
        h, mi = map(int, when.get("at", "00:00").split(":")); t = dt.datetime.fromtimestamp(now); x = _month(t.year, t.month, when["on"], h, mi)
        return (x if x.timestamp() <= now else _month(*((t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12)), when["on"], h, mi)).timestamp()
    h, mi = map(int, when.get("at", "00:00").split(":")); t = dt.datetime.fromtimestamp(now)
    if g := when.get("gap"):                                            # every 2 hours, every 30 minutes: only in the part of the day he is awake
        L = [x.timestamp() for d in (1, 0) for m in range(when["from"], when["to"] + 1, max(5, g)) for x in [dt.datetime(t.year, t.month, t.day) - dt.timedelta(d) + dt.timedelta(minutes=m)]]; return max((x for x in L if x <= now), default=L[0])
    if when["every"] == "hour": x = t.replace(minute=mi, second=0, microsecond=0).timestamp(); return x if x <= now else x - 3600
    x = dt.datetime(t.year, t.month, t.day, h, mi)
    while x.timestamp() > now or (when["every"] in DAYS and DAYS[x.weekday()] != when["every"]) or (when["every"] == "weekday" and x.weekday() > 4): x -= dt.timedelta(days=1)
    return x.timestamp()
def coming(when, now=None):
    """the next time it runs, or None"""
    now = now or time.time()
    if "once" in when: return when["once"] if when["once"] > now else None
    a, b = now, now + (90000 if when.get("gap") else 3700 if when["every"] == "hour" else 33 * 86400 if when["every"] == "month" else 8 * 86400); old = slot(when, now)
    while b - a > 1: mid = (a + b) / 2; a, b = (a, mid) if slot(when, mid) != old else (mid, b)                # the first moment at which the latest set time is a new one
    return slot(when, b)


def schedule(title, steps, when, agent="jarvis", key=None, night=False, **more):
    slot(when, time.time())                                             # a bad time fails here, not at 3 AM
    with store.db():
        old = store.find("schedule", limit=1, asked=key) if key else []
        return store.put("schedule", {"title": title, "steps": steps, "when": when, "agent": agent, "asked": key, "night": night, **more, **({} if old else {"on": True, "last": time.time()})}, id=old[0]["id"] if old else None, by=agent)


def tick(now=None):
    """start what is due"""
    now = now or time.time(); made = []
    if store.meta("stop") or store.meta("hold"): return made
    for s in store.find("schedule", on=True):
        t = slot(s["when"], now)
        if t is None or t <= s["last"]: continue
        if int(t) in (s.get("skip") or ()): store.put("schedule", {"last": t}, id=s["id"], keep=False); store.log(s["agent"], f"{s['title']}: left out this once, as you said."); continue
        lost, x = 0, t
        while "once" not in s["when"] and lost < 60 and (x := slot(s["when"], x - 61)) and x > s["last"]: lost += 1
        with store.db():
            if ((store.get(s["id"]) or {}).get("last") or 0) >= t: continue          # the other hand took it an instant ago
            made.append(start(s["title"], s["steps"], s["agent"], key=f"{s['id']}:{int(t)}", night=s.get("night", False), source="schedule", **({"loud": True} if s.get("loud") else {}), late=lost + (now - t > 3600), goal=s.get("goal") or "")); store.put("schedule", {"last": t, **({"on": False} if "once" in s["when"] else {})}, id=s["id"], keep=False)
        if lost or now - t > 3600: n = lost + (now - t > 3600); store.log(s["agent"], f"{s['title']}: the computer was off at the set time, so it runs now, once{f' ({n} set times were missed)' if n > 1 or lost else ''}.", ref=made[-1]["id"])
    for f in TICKS:
        try: f(now)
        except Exception as e: store.log("jarvis", f"A small check broke off ({f.__name__}): {type(e).__name__}: {e}", level="error")
    return made


SOON = []                                                            # seconds until the next thing that must be on time (a timer): f()
QUICK_ = {}                                              # which hands keep away from long AI work
TICKS = []                                                           # small checks of other parts, every 20 seconds: f(now)
ON = threading.Event()                                               # the runner is on: short missions can be waited for
def forever(stop: threading.Event, hands=3, look=3):
    gone = {}                                             # hands that hang on a service that never answers: another one took their place
    def hand(quick=False):
        me = threading.get_ident(); QUICK_[me] = quick; gone.pop(me, None)
        while not stop.is_set() and me not in gone:
            try: busy = work(quick=quick)
            except Exception as e:
                busy = False; stop.wait(5)                          # a full disk must not make a storm: what is not saved is not done, and stays in the queue
                with contextlib.suppress(Exception): store.log("jarvis", "This computer's disk is full. Nothing more is saved until there is room; what was saved is safe." if "full" in str(e).lower() else f"The mission runner hit a fault: {type(e).__name__}: {e}", level="error")
            if not busy: stop.wait(1.5)
    def clock():
        while not stop.is_set():
            try: tick()
            except Exception as e: store.log("jarvis", f"The schedule hit a fault: {type(e).__name__}: {e}", level="error")
            stop.wait(max(.3, min([20, *(f() for f in SOON)])))
    def watch():
        while not stop.wait(look):
            with contextlib.suppress(Exception):
                for t in hung(time.time()):
                    if t not in gone and t in QUICK_: gone[t] = 1; threading.Thread(target=hand, args=(QUICK_[t],), daemon=True).start()
    recover(); ON.set(); threading.Thread(target=watch, daemon=True).start(); T = [threading.Thread(target=f, args=a, daemon=True) for f, a in [(hand, ())] * (hands - 1) + [(hand, (True,)), (clock, ())]]; [t.start() for t in T]; return T
