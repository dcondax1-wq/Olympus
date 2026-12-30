"""A mission = a goal, its steps, and what came out: one record that survives a restart. A step is one tool call.

{"title", "goal", "agent", "status": queued|running|waiting|paused|done|partly|failed|cancelled, "steps": [...], "night": only between 22:00 and 06:00}
step: {"id", "tool", "args", "need": [step ids], "any": run even if a needed step failed, "status": todo|running|waiting|done|failed|skipped, "out", "why"}
An input written "$find.items.0.link" is filled with that part of step "find"'s result."""
import datetime as dt, json, re, secrets, threading, time
from . import store, tools

LIMITS = {"calls": 600, "ai": 40, "usd": 0, "minutes": 15}           # a day: tool calls, AI questions, dollars; minutes for one step
ID, OPEN, DAYS = re.compile(r"[a-z]+_[0-9a-f]{12,}"), ("queued", "running", "waiting"), ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def limits(): return {**LIMITS, **(store.meta("limits") or {})}
def spent(now=None): return {"calls": 0, "ai": 0, "usd": 0, **(store.meta(f"spent:{dt.date.fromtimestamp(now or time.time())}") or {})}
def step(id, tool, args=None, need=(), any=False, say="", by=""): return {"id": id, "by": by, "tool": tool, "args": args or {}, "need": list(need), "any": any, "say": say, "status": "todo", "tries": 0}
def _save(m, **d): return store.put("mission", d, id=m["id"], by=m["agent"], keep=False)


def start(title, steps, agent="jarvis", goal="", key=None, scope="real", night=False, source=""):
    """a second start with the same key returns the first mission: nothing runs twice"""
    ids = [s["id"] for s in steps]
    if not steps or len(set(ids)) != len(ids) or any(n not in ids[:i] for i, s in enumerate(steps) for n in s["need"]): raise ValueError("steps need their own names and may only wait for earlier ones")
    with store.db():
        if key and (old := store.find("mission", scope=scope, limit=1, asked=key)): return old[0]
        m = store.put("mission", {"title": title, "goal": goal or title, "agent": agent, "status": "queued", "steps": steps, "night": night, "asked": key, "why": ""}, scope=scope, by=agent, source=source)
        store.log(agent, f"Mission started: {title}", ref=m["id"]); return m


def fill(v, outs):
    if isinstance(v, dict): return {k: fill(x, outs) for k, x in v.items()}
    if isinstance(v, list): return [fill(x, outs) for x in v]
    if not (isinstance(v, str) and v.startswith("$") and v[1:].split(".")[0] in outs): return v
    first, *path = v[1:].split("."); x = outs[first]
    for p in path:
        try: x = x[int(p)] if isinstance(x, list) else x[p]
        except (KeyError, IndexError, ValueError, TypeError): return None
    return x


def outs(id): return {s["id"]: s["out"] for s in (store.get(id) or {}).get("steps", []) if s.get("out")}
def at_night(now): h = dt.datetime.fromtimestamp(now).hour; return h >= 22 or h < 6


def claim(now):
    """the next step that may run, marked as running; settles missions that have nothing left"""
    if store.meta("stop"): return None
    lim, used = limits(), spent(now)
    with store.db():
        for m in reversed([x for x in store.find("mission", limit=500) if x["status"] in OPEN]):
            if m["night"] and not at_night(now): continue
            S = {s["id"]: s for s in m["steps"]}; why = ""
            for s in m["steps"]:
                if s["status"] == "running" and now - s["since"] > lim["minutes"] * 60: _fail(s, "It took too long.", now)
                if s["status"] == "waiting" and (store.get(s.get("approval") or "") or {}).get("status") != "waiting": s["status"] = "todo"
                if s["status"] != "todo": why = why or (s["status"] == "waiting" and s["why"]) or ""; continue
                need = [S[n]["status"] for n in s["need"]]
                if any(x in ("todo", "running", "waiting") for x in need): continue
                if not s["any"] and any(x != "done" for x in need): s.update(status="skipped", why="A step before it did not work."); continue
                if s.get("next", 0) > now: why = why or "Trying again soon."; continue
                ai = (tools.TOOLS.get(s["tool"]) or {}).get("group") == "AI collaboration"
                if used["calls"] >= lim["calls"] or (ai and used["ai"] >= lim["ai"]) or (lim["usd"] and used["usd"] >= lim["usd"]): why = "Today's limit is reached. It goes on tomorrow, or after you raise the limit."; continue
                s.update(status="running", by=s.get("by") or m["agent"], since=now, run=secrets.token_hex(4), tries=s["tries"] + 1); _save(m, steps=m["steps"], status="running", why=""); return m, s
            left = [s["status"] for s in m["steps"] if s["status"] in ("todo", "running", "waiting")]
            if not left:
                good = [s["status"] == "done" for s in m["steps"]]; st = "done" if all(good) else "partly" if any(good) else "failed"
                _save(m, steps=m["steps"], status=st, why="", ended=now); store.log(m["agent"], f"Mission {'finished' if st == 'done' else 'finished with gaps' if st == 'partly' else 'failed'}: {m['title']}", ref=m["id"], level="info" if st == "done" else "warn")
            elif "running" not in left: _save(m, steps=m["steps"], status="waiting", why=why)
            else: _save(m, steps=m["steps"], why=why)


def _fail(s, why, now, again=True):
    more = again and s["tries"] < 3
    s.update(status="todo" if more else "failed", why=why, next=now + 30 * 4 ** s["tries"] if more else 0, run=None, **({} if more else {"ended": now}))


def work(clock=time.time):
    """one step from start to finish; False when nothing can run now"""
    got = claim(clock())
    if not got: return False
    m, s = got; out = tools.call(s["tool"], fill(s["args"], outs(m["id"])), s["by"], m["id"], s["id"]); now = clock()
    with store.db():
        m = store.get(m["id"])
        if not m: return True
        x = next(x for x in m["steps"] if x["id"] == s["id"]); day = f"spent:{dt.date.fromtimestamp(now)}"; u = spent(now); ai = (tools.TOOLS.get(s["tool"]) or {}).get("group") == "AI collaboration" and out.get("kind") not in ("not_ready", "waiting")
        store.meta(day, {"calls": u["calls"] + 1, "ai": u["ai"] + ai, "usd": round(u["usd"] + (out.get("cost") or 0), 4)})
        if x.get("run") != s["run"]: return True                       # it was given up in the meantime: a late answer changes nothing
        if out["ok"]: x.update(status="done", out=out if len(json.dumps(out, default=str)) < 60000 else {"ok": True, "say": out["say"], "cut": True}, why="", ended=now)
        elif out["kind"] == "waiting": x.update(status="waiting", approval=out["approval"], why=out["say"], tries=x["tries"] - 1)
        elif out["kind"] == "stopped": x.update(status="todo", tries=x["tries"] - 1)
        elif out["kind"] == "denied": x.update(status="skipped", why=out["say"])
        else: _fail(x, out["say"], now, again=out["kind"] == "failed")
        _save(m, steps=m["steps"])
    return True


def recover():
    """after a start: steps that were running when the computer stopped go back in the queue. An "ask" step asks again, so nothing moves twice on one yes."""
    n = 0
    with store.db():
        for m in store.find("mission", limit=500):
            hit = [s for s in m["steps"] if s["status"] == "running"]
            for s in hit: s.update(status="todo", run=None, next=0, tries=s["tries"] - 1, why="The computer stopped in the middle; going on from here."); n += 1
            if hit: _save(m, steps=m["steps"])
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
        elif what == "cancel" and st in OPEN + ("paused",): new = {"status": "cancelled", "ended": time.time()}
        elif what == "retry" and st in ("partly", "failed"):
            for s in m["steps"]:
                if s["status"] in ("failed", "skipped"): s.update(status="todo", tries=0, next=0, why="")
            new = {"status": "queued", "steps": m["steps"]}
        elif what == "handoff" and to in ("jarvis", "friday", "edith") and to != m["agent"]: new = {"agent": to, "from": m["agent"], "handed": note}
        else: raise tools.Refused(f"This mission is {st}: it cannot {what}.", "bad_input")
        m = store.put("mission", new, id=id, by="owner"); store.log(m["agent"], {"handoff": f"{m.get('from', '').upper()} handed over: {m['title']}" + (f" ({note})" if note else "")}.get(what, f"Mission {what}: {m['title']}"), ref=id); return m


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


def story(m):
    """what happened, one line per step: who, what came out, and how it stands now"""
    L = []
    for s in m["steps"]:
        o, who = s.get("out") or {}, (s.get("by") or m["agent"]).upper(); t, f = (store.get((o.get(k) or {}).get("id") or "") for k in ("task", "focus")); now = ""
        if t: now = " It is done." if t["status"] == "done" else " It is still open."
        if f: left = f["ends"] - time.time(); now = f" {-(-left // 60):.0f} minutes left." if f["status"] == "running" and left > 0 else " It is over."
        L.append(f"{who}: {o['say'].splitlines()[0]}{now}" if s["status"] == "done" else f"{who}: {(tools.TOOLS.get(s['tool']) or s)['say']}. " + (s.get("why") or {"todo": "Not started yet.", "running": "Running now."}.get(s["status"], "")))
    return L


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


def live(m, events=40):
    """what a screen draws while a mission runs. Times are seconds since 1970; "seconds" is how long a step really took. No made-up percentage: "count" is steps done of all"""
    now, over, S, W, R = time.time(), m["status"] in ("done", "partly", "failed", "cancelled"), [], [], []
    for s in m["steps"]:
        t, o = tools.TOOLS.get(s["tool"]) or {}, s.get("out") or {}; st = "cancelled" if s["status"] in ("todo", "waiting") and m["status"] == "cancelled" else s["status"]; L = things(o); a = None
        if st == "waiting": a = {"approval": s.get("approval"), "ask": (s.get("ask") or {}).get("choices"), "say": s.get("why", ""), "tool": s["tool"], "args": s["args"]}; W.append({"step": s["id"], **a})
        S.append({"id": s["id"], "tool": s["tool"], "words": s.get("say") or t.get("say") or s["tool"], "level": t.get("level", ""), "status": st, "who": s.get("by") or m["agent"], "need": s["need"], "optional": bool(s.get("may")), "since": s.get("since"), "ended": s.get("ended"),
                  "seconds": round((s.get("ended") or now) - s["since"], 1) if s.get("since") and st in ("running", "done", "failed") else None, "tries": s["tries"], "why": s.get("why") or "", "say": (o.get("say") or "").split("\n")[0] if st == "done" else "", "links": L, "waits": a})
        R += [{**x, "step": s["id"], "made": t.get("level") in ("write", "ask")} for x in L if not any((x.get("id"), x.get("path")) == (y.get("id"), y.get("path")) for y in R)] if st == "done" else []
    return {"id": m["id"], "title": m["title"], "goal": m["goal"], "agent": m["agent"], "status": m["status"], "why": m.get("why") or "", "made": m["made"], "ended": m.get("ended"), "rev": m["rev"], "source": m["source"], "count": {"done": sum(s["status"] == "done" for s in S), "all": len(S)}, "steps": S, "waiting": W,
            "result": {"say": m.get("answer") or (next((s["say"] for s in reversed(S) if s["say"]), "") if over else ""), "items": R[-40:]}, "events": [{"n": l["n"], "at": l["at"], "who": l["agent"], "what": l["what"], "level": l["level"], "step": l["data"].get("step")} for l in store.logs(ref=m["id"], limit=events)],
            "can": {"queued": ["pause", "cancel", "edit"], "running": ["pause", "cancel", "edit"], "waiting": ["pause", "cancel", "edit"], "paused": ["resume", "cancel", "edit"], "preview": ["go", "edit"], "partly": ["retry", "undo"], "failed": ["retry", "undo"], "done": ["undo"]}.get(m["status"], [])}


# ---- the clock: {"every": "day"|"mon".."sun"|"hour", "at": "06:00"} or {"once": epoch}. After a sleep only the latest missed time runs, once.
def slot(when, now):
    if "once" in when: return when["once"] if when["once"] <= now else None
    h, mi = map(int, when.get("at", "00:00").split(":")); t = dt.datetime.fromtimestamp(now)
    if when["every"] == "hour": x = t.replace(minute=mi, second=0, microsecond=0); return (x if x <= t else x - dt.timedelta(hours=1)).timestamp()
    x = dt.datetime(t.year, t.month, t.day, h, mi)
    while x > t or (when["every"] in DAYS and DAYS[x.weekday()] != when["every"]): x -= dt.timedelta(days=1)
    return x.timestamp()


def schedule(title, steps, when, agent="jarvis", key=None, night=False):
    slot(when, time.time())                                             # a bad time fails here, not at 3 AM
    with store.db():
        old = store.find("schedule", limit=1, asked=key) if key else []
        return store.put("schedule", {"title": title, "steps": steps, "when": when, "agent": agent, "asked": key, "night": night, **({} if old else {"on": True, "last": time.time()})}, id=old[0]["id"] if old else None, by=agent)


def tick(now=None):
    """start what is due"""
    now = now or time.time(); made = []
    if store.meta("stop"): return made
    for s in store.find("schedule", on=True):
        t = slot(s["when"], now)
        if t is None or t <= s["last"]: continue
        with store.db(): made.append(start(s["title"], s["steps"], s["agent"], key=f"{s['id']}:{int(t)}", night=s.get("night", False), source="schedule")); store.put("schedule", {"last": t, **({"on": False} if "once" in s["when"] else {})}, id=s["id"], keep=False)
        if now - t > 3600: store.log(s["agent"], f"{s['title']}: the computer was off at the set time, so it runs now, once.", ref=made[-1]["id"])
    return made


ON = threading.Event()                                               # the runner is on: short missions can be waited for
def forever(stop: threading.Event, hands=3):
    def hand():
        while not stop.is_set():
            try: busy = work()
            except Exception as e: busy = False; store.log("jarvis", f"The mission runner hit a fault: {type(e).__name__}: {e}", level="error")
            if not busy: stop.wait(1.5)
    def clock():
        while not stop.is_set():
            try: tick()
            except Exception as e: store.log("jarvis", f"The schedule hit a fault: {type(e).__name__}: {e}", level="error")
            stop.wait(20)
    recover(); ON.set(); T = [threading.Thread(target=f, daemon=True) for f in [hand] * hands + [clock]]; [t.start() for t in T]; return T
