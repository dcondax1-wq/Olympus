"""The Olympus website in a browser on this Mac asks this Mac directly: let a browser in with a code, who is in, put them out. The door itself: core/mac/door.py, the page's side: jarvis/mac/door.js."""
import datetime as dt, re, threading, time
from . import remote, store, tools
from .mac import door, hands
from .tools import Refused, tool

G = "Mac and Olympus"
def start(stop):
    if hands.ready() is True: threading.Thread(target=tend, args=(stop,), daemon=True, name="door-keeper").start()
def tend(stop, every=3):
    """the door is open while a browser is paired or a code is open, else shut; a fault is said once, then it goes on trying"""
    said = ""
    while not stop.is_set():
        try: door.tend(); said = ""
        except Exception as e:
            if said != (said := type(e).__name__): store.log("jarvis", f"The door for the browser on this Mac does not open: {said}. I keep trying.", level="warn")
        stop.wait(every)
    door.close()


@tool("mac_browser_pair", "Let the Olympus website in a browser on this Mac ask this Mac directly: shows a code you type there once", G, "write", {}, ready=hands.ready)
def mac_browser_pair(ctx):
    if ctx["mission"] or getattr(remote.FAR, "on", False): raise Refused("Only you can start that, on the Mac itself.", "denied")
    try: c = door.code()
    except OSError: raise Refused("Another program on this Mac has the place the door needs. Restart the Mac, then say it again.", "not_ready") from None
    return {"say": "The code is on the screen. Type it on the website in Chrome or Firefox, once. It works for ten minutes. Safari does not allow this.", "code": c, "until": door.PEND.get("until", time.time())}          # never in "say": what is said goes into the notes


def used(t): return f"last used {store.nice(dt.datetime.fromtimestamp(t), '%b %d, %I:%M %p')}" if t else "not used yet"
@tool("mac_browser_list", "Which browsers on this Mac may ask this Mac directly", G, "read", {}, ready=hands.ready)
def mac_browser_list(ctx):
    P = [{"id": k, "title": v.get("name") or "Browser", "kind": "browser", "seen": v.get("seen"), "since": v.get("made")} for k, v in door.browsers().items()]; open_ = door.PEND.get("until", 0) > time.time()
    return {"say": (f"{len(P)} browser{'s' * (len(P) != 1)} may ask this Mac directly: " + "; ".join(f"{p['title']}, {used(p['seen'])}" for p in P) + "." if P else "No browser is paired with this Mac.") + (" A code is open right now." if open_ else ""), "browsers": P, "open_code": open_}


@tool("mac_browser_off", "Put a browser out, or all of them: the website can no longer ask this Mac directly", G, "write", {"browser": {"type": "string", "maxLength": 60}}, ready=hands.ready)
def mac_browser_off(ctx, browser=""):
    """shutting is allowed from everywhere, letting in is not"""
    P = door.browsers(); w = browser.strip().lower(); hit = [k for k, v in P.items() if not w or k == w or w in str(v.get("name") or "Browser").lower()]
    if w and not hit: raise Refused("That browser is not paired.", "bad_input")
    was = bool(hit or door.PEND); [door.keep(k) for k in hit]; door.PEND.clear(); door.tend(); left = len(door.browsers())
    return {"say": f"{' and '.join(str(P[k].get('name') or 'Browser') for k in hit)} can no longer ask this Mac. {left} other{'s' * (left != 1)} still may." if left else "The door is closed. No website can ask this Mac directly." if was else "The door is closed already. No browser is paired."}


SAYS = [(re.compile(rf"(?:{p})", re.I), n) for n, p in (
    ("mac_browser_pair", r"(?:pair|link) (?:this|the|my) browser(?: (?:with|to) (?:my|this|the) mac(?:book)?)?|pair the (?:web)?site(?: (?:with|to) (?:my|this) mac(?:book)?)?|let the (?:web)?site control (?:this|my) mac(?:book)?"),
    ("mac_browser_list", r"(?:which|what) browsers? (?:is|are) paired(?: with (?:my|this) mac(?:book)?)?"),
    ("mac_browser_off", r"unpair (?:the|this|my|all|all the|all my) browsers?(?: from (?:my|this) mac(?:book)?)?|(?:close|shut) the door to (?:my|this) mac(?:book)?"))]
def early_door(text):
    """whole sentences only: "close the door" alone is for the lights and locks of his house"""
    t = re.sub(r"\s+", " ", str(text)).strip(" .!?"); return next(((n, {}) for r, n in SAYS if r.fullmatch(t)), None)
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_door"]; tools.EARLY.insert(0, early_door)
