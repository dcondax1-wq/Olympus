"""Changing a plan while it runs, without touching what is done: add, take out, change, move to the front, hand a step to him, undo the last change; and using a plan again:
a routine with inputs he can change, yesterday's morning with today's dates, the same steps for another client. The mission itself: core/missions.py."""
import copy, datetime as dt, pathlib, re, statistics, time
from . import missions, store, tools
from .tools import Refused

SHAPE = ("id", "tool", "args", "need", "any", "may", "when", "say", "by")
GONE = "A step before it changed, so it runs again."
ISO = re.compile(r"^\d{4}-\d\d-\d\d(?:T\d\d:\d\d.*)?$")


def get(id):
    m = store.get(id)
    if not m or m["kind"] != "mission": raise Refused("There is no such mission.", "bad_input")
    return m


def loop(steps):
    """the steps that wait for each other in a circle, or []"""
    N, state = {s["id"]: s["need"] for s in steps}, {}
    def go(n, way):
        if state.get(n) == 2: return []
        if n in way: return way[way.index(n):] + [n]
        for x in N.get(n, []):
            if c := go(x, way + [n]): return c
        state[n] = 2; return []
    return next((c for n in N if (c := go(n, []))), [])


def after(steps, id):
    """every step that needs this one, directly or not"""
    out, more = set(), {id}
    while more: more = {s["id"] for s in steps if set(s["need"]) & more} - out; out |= more
    return out


def save(m, steps, why):
    """a new version of the plan; the one before stays in "was" (the shape only: what ran, ran)"""
    if c := loop(steps): raise Refused(f"That does not work: {' waits for '.join(next((s['say'] or s['id'] for s in steps if s['id'] == i), i) for i in c)}. They would wait for each other forever.", "bad_input")
    was = [*(m.get("was") or []), {"why": why, "at": time.time(), "steps": [{k: s.get(k) for k in SHAPE if s.get(k) is not None} for s in m["steps"]]}][-10:]; st = m["status"] if m["status"] in ("paused", "preview", "cancelled") else "queued"
    m = store.put("mission", {"steps": steps, "was": was, "status": st, **({"ended": None, "answer": ""} if st == "queued" else {})}, id=m["id"], by="owner", keep=False); store.log(m["agent"], f"Plan changed: {why}", ref=m["id"]); return m


def add(id, new, before=None):
    """put checked steps into the plan; the last step that has not started (as a rule the one that puts it all together) waits for them, unless before says which"""
    with store.db():
        m = get(id); S, used = copy.deepcopy(m["steps"]), {s["id"] for s in m["steps"]}
        for n in new:
            while n["id"] in used: n["id"] += "x"
            used.add(n["id"])
        end = next((s for s in S if s["id"] == before), None) if before else next((s for s in reversed(S) if s["status"] == "todo" and s["need"]), None)
        if end and end["status"] == "todo": end["need"] = [*end["need"], *(n["id"] for n in new)]; i = S.index(end); S[i:i] = new
        else: S += new
        return save(m, S, f"added {', '.join(n['say'] or n['tool'] for n in new)}")


def change(id, step, args=None, need=None, say=None, tool=None):
    """another input or another order. A step that ran already, and all that came from it, runs again only when its input really changed"""
    with store.db():
        m = get(id); S = copy.deepcopy(m["steps"]); s = next((s for s in S if s["id"] == step), None)
        if not s: raise Refused("That step is not in the plan.", "bad_input")
        if need is not None: s["need"] = list(need)
        old = (s["tool"], s["args"]); s["tool"], s["args"] = tool or s["tool"], {**s["args"], **(args or {})}; s["say"] = say or s["say"]; tools.check(tools.TOOLS[s["tool"]], {k: v for k, v in s["args"].items() if not str(v).startswith("$")}) if args or tool else None
        if (s["tool"], s["args"]) != old:
            for x in S:
                if x["id"] == step or x["id"] in after(S, step):
                    if x["status"] in ("done", "failed", "skipped"): x.update(status="todo", out=None, tries=0, next=0, why=GONE, run=None, fine=False)
        return save(m, S, f"changed {s['say'] or s['tool']}")


def drop(id, step):
    with store.db():
        m = get(id); S = copy.deepcopy(m["steps"]); s = next((s for s in S if s["id"] == step), None)
        if not s: raise Refused("That step is not in the plan.", "bad_input")
        if s["status"] in ("done", "running"): raise Refused(f"\"{s['say'] or s['tool']}\" {'is done' if s['status'] == 'done' else 'is running now'}: it stays in the plan.", "bad_input")
        for x in S: x["need"] = list(dict.fromkeys(y for n in x["need"] for y in (s["need"] if n == step else [n])))
        return save(m, [x for x in S if x["id"] != step], f"took out {s['say'] or s['tool']}")


def undo(id):
    """the plan before the last change. What already ran stays, also a step the change had added"""
    with store.db():
        m = get(id); was = list(m.get("was") or [])
        if not was: raise Refused("This plan has not been changed yet.", "bad_input")
        old, now = was.pop(), {s["id"]: s for s in m["steps"]}; ran = lambda s: s["status"] in ("done", "running"); S, stay = [], []
        for o in old["steps"]: n = now.pop(o["id"], None); S.append(n if n and ran(n) else {**(n or {"status": "todo", "tries": 0}), **o})
        for n in now.values():
            if ran(n): S.append(n); stay.append(n["say"] or n["tool"])
        m = store.put("mission", {"steps": S, "was": was, "status": m["status"] if m["status"] in ("paused", "preview", "cancelled") else "queued"}, id=id, by="owner", keep=False); store.log(m["agent"], "The last change to the plan was taken back.", ref=id); return m, old["why"], stay


def halt(id, why="", until=None):
    """pause now: what is done stays, a step in the middle goes back in the queue, and its late answer finds its run gone"""
    with store.db():
        m = get(id); S = [{**s, "status": "todo", "run": None, "tries": max(0, s["tries"] - 1), "holds": []} if s["status"] == "running" else s for s in m["steps"]]
        m = store.put("mission", {"status": "paused", "steps": S, "why": why, "until": until}, id=id, by="owner", keep=False); store.log(m["agent"], f"Mission pause: {m['title']}" + (f" ({why})" if why else ""), ref=id); return m


def whole(s):
    """is a finished step really finished? Its result is there, and so is the file it made, as long as it was"""
    o = s.get("out")
    if not o or o.get("ok") is not True: return False
    p = o.get("path"); lvl = (tools.TOOLS.get(s["tool"]) or {}).get("level")
    return not p or lvl == "read" or pathlib.Path(p).is_file() and (o.get("bytes") is None or pathlib.Path(p).stat().st_size == o["bytes"])


def resume(id):
    """go on from the last step that really finished; one that was only half saved runs again"""
    with store.db():
        m = get(id); again = []
        if m["status"] not in ("paused", "failed", "partly", "waiting", "queued", "running"): raise Refused(f"This mission is {m['status']}.", "bad_input")
        for s in m["steps"]:
            if s["status"] == "done" and not whole(s): s.update(status="todo", out=None, tries=0, next=0, why="It was only half saved, so it runs again."); again.append(s)
            elif s["status"] in ("failed", "skipped") and not s.get("fine"): s.update(status="todo", tries=0, next=0, why="")
        m = store.put("mission", {"status": "queued", "steps": m["steps"], "why": "", "until": None, "ended": None, "answer": ""}, id=id, by="owner", keep=False); store.log(m["agent"], f"Mission resume: {m['title']}", ref=id); return m, again


# ---- a plan in words
KINDS = {"read": "only looks", "write": "changes something here, can be undone", "ask": "asks you first"}
def effects(m): return [{"id": s["id"], "words": s["say"] or tools.TOOLS[s["tool"]]["say"], "tool": s["tool"], "args": s["args"], "need": s["need"], "level": tools.TOOLS[s["tool"]]["level"], "effect": KINDS[tools.TOOLS[s["tool"]]["level"]]} for s in m["steps"]]
def words(m):
    n = {s["id"]: i for i, s in enumerate(m["steps"], 1)}; return "\n".join([f"{m['title']}:"] + [f"{n[e['id']]}. {e['words']} ({e['effect']}{', after step ' + ' and '.join(str(n[x]) for x in e['need']) if e['need'] and e['need'] != [m['steps'][n[e['id']] - 2]['id']] else ''})" for e in effects(m)])


def left(m):
    """seconds still needed, from how long the same tools really took before -> (seconds or None, the steps nobody has measured)"""
    took = {}
    for x in store.find("mission", limit=300):
        for s in x["steps"]:
            if s["status"] == "done" and s.get("since") and s.get("ended"): took.setdefault(s["tool"], []).append(s["ended"] - s["since"])
    now = time.time(); todo = [s for s in m["steps"] if s["status"] in ("todo", "running", "waiting")]; new = [s for s in todo if s["tool"] not in took or s["status"] == "waiting"]
    return (None if new else sum(max(0, statistics.median(took[s["tool"]]) - (now - s["since"] if s["status"] == "running" else 0)) for s in todo)), new


# ---- the same steps again
def shift(v, days):
    """dates inside the inputs move along"""
    if isinstance(v, dict): return {k: shift(x, days) for k, x in v.items()}
    if isinstance(v, list): return [shift(x, days) for x in v]
    if not (isinstance(v, str) and ISO.match(v)): return v
    d = dt.datetime.fromisoformat(v) + dt.timedelta(days=days); return d.date().isoformat() if len(v) == 10 else d.isoformat(timespec="minutes")


def fresh(steps, days=0):
    """a clean copy to run again: dates moved, results empty, and without the steps whose file is no longer there -> (steps, [what is left out])"""
    out, lost = [], []
    for s in steps:
        if s["tool"] == "plan_look" or s["id"].startswith("r1"): continue
        a = shift(copy.deepcopy(s["args"]), days); f = next((v for k, v in a.items() if k in ("path", "file") and isinstance(v, str) and pathlib.Path(v).is_absolute() and not pathlib.Path(v).exists()), None)
        if f and tools.TOOLS.get(s["tool"], {}).get("level") == "read": lost.append({"id": s["id"], "say": s["say"] or s["tool"], "file": f}); continue
        out.append({**missions.step(s["id"], s["tool"], a, [n for n in s["need"]], s["any"], s["say"], "", bool(s.get("may")), s.get("when") or "")})
    gone = {x["id"] for x in lost}
    for s in out: s["need"] = [n for n in s["need"] if n not in gone]
    return out, lost


PARAMS = ("project", "client", "minutes", "who", "title", "day", "about", "count")
def template(steps):
    """(steps with {names} in them, the inputs he can change with their values now, the tools that need a connection)"""
    S, P = fresh(steps)[0], {}
    for s in S:
        for k, v in s["args"].items():
            if k in PARAMS and isinstance(v, (str, int)) and not isinstance(v, bool) and not str(v).startswith("$") and (k not in P or P[k] == v): P[k] = v; s["args"][k] = "{" + k + "}"
    return S, P, sorted({s["tool"] for s in S if tools.TOOLS.get(s["tool"], {}).get("ready")})
def filled(steps, P):
    def f(v): return P.get(v[1:-1], v) if isinstance(v, str) and re.fullmatch(r"\{\w+\}", v) else [f(x) for x in v] if isinstance(v, list) else {k: f(x) for k, x in v.items()} if isinstance(v, dict) else v
    return [{**s, "args": {k: x for k, v in s["args"].items() if (x := f(v)) not in (None, "")}} for s in copy.deepcopy(steps)]
