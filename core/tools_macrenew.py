"""Which version of Olympus his Mac runs, and how it gets the next one by itself. The work: core/mac/renew.py. Only an installed copy (docs/mac/olympus.sh) can do this; any other says the one line to paste.
By itself it looks three minutes after the start and then every six hours, and it changes nothing while something runs or he is talking. macOS itself is another matter: tools_macjobs.py."""
import contextlib, datetime as dt, os, re, threading, time
from . import context, missions, store, tools, tools_mac as M
from .mac import hands, renew
from .tools import Refused, tool

G, EVERY, AGAIN, FIRST, GOOD, CALM = "Mac and Olympus", 6 * 3600, 900, 180, 60, 600
S = {"stop": None, "run": None, "job": None, "now": False}         # the stop of this program, the version that runs (the one on disk can be newer), his own update while it goes on, he wants it now
ONCE = "This Olympus cannot update itself. Paste the line on the screen once in Terminal on your Mac, then it can."
def mine():
    if not (h := renew.here()): raise Refused(ONCE, "not_ready", line=renew.LINE, detail=f"{ONCE}\n\n{renew.LINE}")
    return h
def waits(h): return bool(S["run"]) and S["run"]["sha"] != h["sha"]          # the new one is loaded, the old one still runs
def working(): return next((missions.name(m) for m in store.find("mission", status="running", limit=1)), "")


@tool("mac_version", "Which version of Olympus this Mac has, and whether a newer one is there", G, "read", {}, ready=hands.ready)
def mac_version(ctx):
    if not renew.here(): return {"say": ONCE, "newer": None, "detail": f"{ONCE}\n\n{renew.LINE}"}          # an answer, not a refusal: on a refusal the planner asks an AI, and that one knows nothing of this Mac
    h = mine(); run = S["run"] or h; say = f"You have the version that came on {store.nice(dt.datetime.fromtimestamp(run['at']), '%a, %b %d')}."
    if waits(h): return {"say": f"{say} A newer one is loaded and runs from the next start.", "version": run["sha"], "newer": True}
    try: v = renew.look(h); say += " A newer one is there. Say: update Olympus." if v["new"] else " The newest one did not run well here, so I wait for the next." if v["bad"] else " It is the newest."
    except Refused as e: v = {"new": None}; say += f" {e}"
    return {"say": say + (" I do not update by myself." if store.meta("renew.off") else ""), "version": h["sha"], "newer": v["new"], "detail": f"{say}\n\nVersion {h['sha'][:8]}, branch {h['ref']}."}


def job():
    """his own "update": what comes out is said, because he waits for it"""
    try:
        r = renew.renew(asked=True)
        if not r["ok"]: r.get("why") and store.log("jarvis", f"The update did not work: {r['why']}", level="warn"); missions.say_now(r["say"])
        elif not renew.leave(S["stop"]): missions.say_now("The new version is here. Close Olympus and open it again, then it runs.")
    except Exception as e: store.log("jarvis", f"The update hit a fault: {type(e).__name__}: {e}", level="error"); missions.say_now("The update did not work. The version you have stays as it is.")
@tool("mac_update", "Update Olympus on this Mac to the newest version", G, "write", {}, ready=hands.ready)
def mac_update(ctx):
    if ctx["mission"]: raise Refused("I update only when you say it yourself.", "denied")
    h = mine(); kept = renew.launched()
    if renew.going() or S["job"] and S["job"].is_alive(): S["now"] = True; return {"say": "I am already updating. I am back in about a minute."}
    if waits(h):
        if not kept: return {"say": "The new version is here already. Close Olympus and open it again, then it runs."}
        threading.Thread(target=renew.leave, args=(S["stop"],), daemon=True).start(); return {"say": "The new version is here already. I start it now; I am back in about a minute."}
    v = renew.look(h)
    if v["bad"]: return {"say": "The newest version did not run well on this Mac. I stay with the one you have until the next one comes."}
    if not v["new"]: return {"say": "You have the newest version."}
    if t := working(): raise Refused(f"A newer version is there, but this is still running: {t}. Say it again when that is done.", "not_ready")
    S["job"] = threading.Thread(target=job, daemon=True); S["job"].start(); return {"say": "A newer version is there. I am updating; I am back in about a minute." if kept else "A newer version is there. I am loading it, and I tell you when it is ready."}


@tool("mac_update_auto", "Let Olympus update itself on this Mac when nothing is running, or not", G, "write", {"on": {"type": "boolean"}}, ready=hands.ready, need=["on"])
def mac_update_auto(ctx, on):
    if ctx["mission"]: raise Refused("Only you switch that.", "denied")
    store.meta("renew.off", None if on else True); return {"say": "I update myself from now on, when nothing is running." if on else "I no longer update myself. Say: update Olympus, when you want the newest version."}


# --- by itself ---------------------------------------------------------------------------------------------------------------------------------------------------
def busy(now=None):
    """why this is no moment to start again, or "". A question from days ago does not hold it up: it is still there afterwards"""
    now = now or time.time(); c = store.find("chat", limit=1); ago = now - c[0]["made"] if c else 9e9
    if store.meta("stop"): return "everything is stopped"
    if working(): return "a mission runs"
    if store.find("event", limit=1, what="focus", status="running"): return "a focus session"
    if context.temporary() or ago < CALM or context.talk().get("ask") and ago < 3600: return "he is talking"
    return "a question is open" if any(now - a["made"] < 86400 for a in store.find("approval", status="waiting", limit=30)) else ""
def turn(stop):
    """one look -> True: the next one in six hours, False: no good moment, soon again"""
    if store.meta("renew.off") or not renew.launched(): return True
    if busy(): return False
    h = renew.here(); v = renew.look(h) if h and not waits(h) else None
    if v:
        if not v["new"] or {v["sha"], v["code"]} & set(filter(None, store.meta("renew.tried") or [])): return True
        store.meta("renew.tried", [v["sha"], v["code"]]); r = renew.renew()          # noted first: one version is tried once, however it ends
        if not r["ok"]:
            if re.match("The download|GitHub", r["say"]): store.meta("renew.tried", [v["sha"]])          # only the line was bad: the next commit brings the same program again
            store.log("jarvis", f"The update did not work: {r.get('why') or r['say']}", level="warn"); S["now"] and missions.say_now(r["say"]); S["now"] = False; return True
        store.log("jarvis", "A newer version of Olympus is loaded. It starts when nothing is running.")
    while not S["now"] and busy():
        if stop.wait(30): return True
    if S["now"] and (l := store.meta("renew.last")): store.meta("renew.last", {**l, "asked": True})          # he asked while it was on its way: then he hears when it is back
    if h: renew.leave(stop)
    return True
def start(stop):
    """called once by server.serve()"""
    h = renew.here(); S.update(stop=stop, run=h)
    if not h or not M.MAC: return None
    def go():
        t0 = time.time(); then, good = t0 + FIRST, False
        with contextlib.suppress(Exception):
            l = store.meta("renew.last")
            if l and l.get("asked") and not l["fine"] and l["starts"] <= 1 and l["sha"] == h["sha"]: missions.say_now("I am back, with the newest version.")
        while not stop.wait(5):
            if not good and time.time() - t0 >= GOOD:
                with contextlib.suppress(Exception): good = renew.fine()
            if time.time() < then: continue
            try: then = time.time() + (EVERY if turn(stop) else AGAIN)
            except Exception as e:
                then = time.time() + EVERY
                with contextlib.suppress(Exception): store.log("jarvis", f"I could not look for a newer version: {e if isinstance(e, Refused) else type(e).__name__}", level="warn")
    t = threading.Thread(target=go, daemon=True); t.start(); return t


# --- his words: whole sentences only. "update my mac" and "update macos" are not about Olympus ---------------------------------------------------------------------
NAME = r"(?:the |my )?(?:olympus )?mac helper"; SELF = rf"(?:yourself|olympus|jarvis|{NAME})"; ALONE = r"(?:by yourself|automatically|on your own)"
SAYS = [(re.compile(rf"(?:{p})(?: on (?:my|the|this) mac(?:book)?)?(?: (?:now|please))*", re.I), t, a) for p, t, a in (
    (rf"(?:stop|quit) updating {SELF}(?: {ALONE})?|(?:don'?t|do not|never) update {SELF}(?: (?:{ALONE}|any ?more))*", "mac_update_auto", {"on": False}), (rf"(?:always )?update {SELF} {ALONE}|start updating {SELF}(?: {ALONE})?|keep {SELF} (?:up to date|updated)", "mac_update_auto", {"on": True}),
    (rf"(?:update|upgrade) {SELF}", "mac_update", {}),
    (rf"(?:is|are) there (?:an?|any) (?:new |newer )?(?:updates?|versions?) (?:for|of) (?:you|{SELF})|(?:which|what) version are you|(?:which|what) version of (?:olympus|jarvis|{NAME}) (?:is (?:this|that|it)|are you|do (?:i|you) have|am i on)", "mac_version", {}))]
def early_renew(text):
    t = " ".join(str(text).replace("’", "'").split()).strip(" .!?,"); x = next(((n, dict(a)) for rx, n, a in SAYS if rx.fullmatch(t)), None)
    return x if x and (hands.H.on is True or re.search(r"\bon (?:my|the|this) mac(?:book)?\b|\bmac helper\b", t, re.I)) else None          # away from the Mac "update yourself" stays the page's own reload
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_renew"]; tools.EARLY.insert(0, early_renew)


if M.MAC and not os.environ.get("OLYMPUS_TEST"):                   # before anything else of this program can fall over: a new version that stopped three times hands back to the one before
    with contextlib.suppress(Exception):
        if renew.launched() and renew.born(): os._exit(0)
