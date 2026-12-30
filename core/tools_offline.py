"""When the internet or a provider drops (X28): tasks, notes, approved files and drafts go on; what came from outside carries the time it was read; what only reads something in goes on a list.
Back online the list is looked through first: what was read in the meantime is not read twice, what changed since is asked about, only then the rest runs. Anything that sends, pays or needs his yes never goes on the list."""
import json, re, time
from . import connections as C, context, missions, planner, store, tools, tools_accounts as A, tools_flag as F
from .tools import Refused, tool

T = {"type": "string"}; ME, n_ = "Missions and memory", A._n
WAIT = re.compile(r"^(?:connection_(?:sync|check|test|renew)|refresh_continue|research\w*|lead_recheck|site_look|page_read|web_\w+|mail_work)$")          # these only bring something in; run an hour later they are still right
DROP = re.compile(r"working offline|\bno network\b|no internet|URLError|timed? ?out|did not answer|unreachable|connection (?:was )?(?:lost|refused|reset)|name or service not known|ConnectionError|OSError|Reading failed: (?:TimeoutError|ConnectionResetError|gaierror)", re.I)
PARTS = [(re.compile(r"^(?:agenda_show|day_free|free_find|clash_find|today|next_call|meeting_\w+|call_start)$"), "calendar", "your calendar"), (re.compile(r"^(?:mail_\w+|inbox|replies_ready|thread_line|today)$"), "mail", "your mail")]
def waiting(): return sorted(store.find("waiting", scope="real", limit=200, status="waiting"), key=lambda r: r["made"])
def off():
    """since when nothing comes in: his own "go offline", or None"""
    return store.meta("offline")
def as_of(part):
    """when this part was last really read; None = never"""
    return max((C.pulse(p["id"]).get("read") or C.pulse(p["id"]).get("ok") or 0 for p in C.TABLE if p.get("part") == part), default=0) or None
def dropped(part): return [p["name"] for p in C.TABLE if p.get("part") == part and C.pulse(p["id"]).get("read") and (C.pulse(p["id"]).get("trouble") or {}).get("kind") in ("failed", "limit")]
def put(tool_, args, words, why=""):
    t = tools.TOOLS.get(tool_)
    if not t or t["level"] == "ask" or not WAIT.match(tool_): return None
    return store.put("waiting", {"title": words[:160] or t["say"], "tool": tool_, "args": args or {}, "status": "waiting", "asked": time.time(), "why": why[:200]}, key=f"{tool_}:{json.dumps(args or {}, sort_keys=True)}", source="said", by="jarvis")
def no_net(agent, text, out, did):
    """after every answer: a request that only failed for want of a connection goes on the list, and what is shown from outside says how old it is"""
    if not did or did["tool"] in ("offline_on", "offline_off", "offline_can", "wait_for_net"): return
    if out.get("ok") is False and DROP.search(str(out.get("say"))):
        r = None if context.temporary() else put(did["tool"], did.get("args"), text, out["say"]); lv = (tools.TOOLS.get(did["tool"]) or {}).get("level")
        out["say"] += " It is on the list: I do it when you are online again." if r else " This does not go on a list: it needs your yes at that moment, so ask me again then." if lv == "ask" else " Ask me again when you are online."; out["queued"] = r and r["id"]
    elif out.get("ok"):
        for rx, part, name in PARTS:
            if rx.match(did["tool"]) and (off() or dropped(part)) and (t := as_of(part)): out["say"] += f" {'Offline' if off() else 'Not reachable now'}: {name} is as of {C.clock_(t)}."; out["stale"] = {**(out.get("stale") or {}), part: t}
planner.AFTER[:] = [f for f in planner.AFTER if f.__name__ != "no_net"] + [no_net]


@tool("offline_can", "What goes on without the internet, how old the rest is, and what waits for it", ME, "read", {}, hear=[r"^what (?:still )?(?:works|goes on|can (?:i|you|we) (?:still )?do)(?: still)? (?:offline|without (?:the |an? )?(?:internet|wi-?fi|network|connection))$", r"^(?:what|which things) (?:is|are) (?:still )?waiting for (?:the )?(?:internet|network|connection)$", r"^(?:i have|there is|we have) no (?:internet|wi-?fi|network|connection)(?: now| here)?$", r"^show(?: me)? (?:the |my )?(?:offline|waiting) list$"])
def offline_can(ctx):
    n = {k: len(store.find(k, scope="real", limit=100000)) for k in ("task", "note", "draft")}; files = len(store.find("file", limit=20000, indexed=True)); old = [(p["name"], C.pulse(p["id"]).get("read") or C.pulse(p["id"]).get("ok")) for p in C.TABLE if C.kept(p["id"])]; W = waiting()
    return {"say": f"Here and yours to change: {n_(n['task'], 'task')}, {n_(n['note'], 'note')}, {n_(n['draft'], 'draft')}" + (f" and {n_(files, 'file')} in your folders" if files else "") + ". " + ("From outside, only as old as the last reading: " + "; ".join(f"{a}, {C.clock_(t) if t else 'no day known'}" for a, t in old[:4]) + ". " if old else "Nothing from outside is here. ") + (f"Waiting for the internet: {'; '.join(w['title'] for w in W[:4])}. " if W else "Nothing waits for the internet. ") + "Sending, paying and web pages do not work and do not go on the list.",
            "items": W, "old": [{"name": a, "at": t} for a, t in old], "waiting": [w["id"] for w in W], "offline": bool(off())}


@tool("wait_for_net", "Do something as soon as he is online again; only things that bring something in", ME, "write", {"what": {"type": "string", "maxLength": 300}, "drop": {"type": "boolean"}}, hear=[r"^(?:when|once|as soon as) (?:i am|i'm|we are|we're|the internet is) (?:back )?(?:online|on)(?: again)?,? (?P<what>.+)$", r"^(?P<what>(?:do|try) (?:that|this|it)(?: again)?|.+?) (?:when|once|as soon as) (?:i am|i'm|we are|we're) (?:back )?online(?: again)?$"])
def wait_for_net(ctx, what="", drop=False):
    if re.fullmatch(r"(?:do|try) (?:that|this|it)(?: again)?", what.strip(), re.I) or not what:
        c = next((c for c in store.find("chat", limit=5) if c.get("ok") is False and c.get("did")), None)
        if W := [w for w in waiting() if c and w["tool"] == c["did"]]: return {"say": f"It is on the list already: {W[-1]['title']}.", "waiting": W[-1]["id"], "items": W[-1:]}
        what = c["text"] if c else ""
    hit = tools.match(what) if what else None
    if not hit: raise Refused("I cannot put that on the list: only reading my accounts and pages goes there. Ask me when you are online.", "bad_input")
    t = tools.TOOLS[hit[0]]
    if t["level"] == "ask": raise Refused(f"That one needs your yes at that moment ({t['say'][0].lower() + t['say'][1:]}), so I do not put it on a list. Ask me when you are online.", "denied")
    r = put(*hit, what)
    if not r: raise Refused("Only reading your accounts and pages goes on that list. This one I can do now: say it without the \"when I am online\".", "bad_input")
    return {"say": f"On the list: {r['title']}. I do it when you are online again." + ("" if off() else " You are online now: say go online, and I start it."), "waiting": r["id"], "items": [r]}


def look_first(w):
    """is this still the right thing to do? "" = yes; else why not"""
    a = w["args"]; p = next((p for p in C.TABLE if a.get("connection") and a["connection"].lower() in (p["id"], p["name"].lower())), None) if w["tool"] == "connection_sync" else None
    if p and (C.pulse(p["id"]).get("ok") or 0) > w["asked"]: return "done"
    if time.time() - w["asked"] > 3 * 86400: return f"{w['title']}: from {C.clock_(w['asked'])}, over three days old"
    for v in a.values():
        r = store.get(v) if isinstance(v, str) and re.fullmatch(r"[a-z]+_[0-9a-f]{8,}", v) else None
        if r and (r["gone"] or r["at"] > w["asked"]): return f"{w['title']}: {missions.name(r)} {'is gone' if r['gone'] else 'was changed'} since"
    return ""
def catch_up(ctx):
    """the list, one after the other, each looked at first -> {"done", "ask", "still", "say"}"""
    done, ask, still = [], [], []
    for w in waiting():
        why = look_first(w)
        if why == "done": store.put("waiting", {"status": "done", "out": "It was read in the meantime."}, id=w["id"]); done.append(f"{w['title']} (read in the meantime)"); continue
        if why: ask.append(why); continue
        r = tools.call(w["tool"], w["args"], ctx["agent"])
        if r.get("ok") is False and DROP.search(str(r.get("say"))): still.append(w["title"]); break                          # still no way out: the rest waits too
        store.put("waiting", {"status": "done" if r.get("ok") else "failed", "out": str(r.get("say"))[:300]}, id=w["id"]); (done if r.get("ok") else ask).append(w["title"] if r.get("ok") else f"{w['title']}: {r.get('say')}")
    return {"done": done, "ask": ask, "still": [w["title"] for w in waiting()] if still else [], "say": (f"Done now: {F.join(done[:4])}. " if done else "") + (f"I ask first: {'; '.join(ask[:3])}. " if ask else "") + (f"Still no connection, so it waits: {F.join([w['title'] for w in waiting()][:4])}. " if still else "")}
def twice(): return [r for r in store.find("review", status="open", limit=50) if r.get("of")]
def again(ctx, was):
    """what "online again" does after the switch: writes that were cut off are looked up first, then the list, then what two devices changed"""
    cut = [m for m in store.find("mission", limit=200) if m["status"] in ("partly", "failed") and was and m["at"] >= was - 60]; b = tools.TOOLS["back_online"]["fn"](ctx) if cut else {}; c = catch_up(ctx); two = twice()
    return {**c, "missions": b.get("say", ""), "two": [r["id"] for r in two], "say": (f"{b['say'].strip()} " if b else "") + c["say"] + (f"{n_(len(two), 'thing')} {'was' if len(two) == 1 else 'were'} changed in two places: {F.join([r['title'].split(': ', 1)[-1] for r in two[:3]])}. Both versions are kept; say \"show both versions\"." if two else "")}
def tick(now=None):
    """a provider dropped and came back by itself: as soon as any account was read again, the list goes on"""
    if off() or not (W := waiting()): return
    last = max((C.pulse(p["id"]).get("ok") or 0 for p in C.TABLE), default=0)
    if last > max(w["asked"] for w in W) and time.time() - (store.meta("waiting.tried") or 0) > 300: store.meta("waiting.tried", time.time()); catch_up({"agent": "jarvis"})
tick.__name__ = "list_go"; missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ != "list_go"] + [tick]
