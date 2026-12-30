"""Small commands, answered at once without any AI: the time, timers, a focus session (longer, paused, on again), music, volume, the battery, hello and thank you.
What touches another program of the Mac goes through core/mac/hands.py. On the phone there is no Mac to reach, and the tool says so."""
import datetime as dt, random, re, time, zoneinfo
from . import context, missions, store, tools_mac, when
from .mac import hands
from .tools import Refused, call, tool

P, M, ME = "Planning", "Mac and Olympus", "Missions and memory"
T, N = {"type": "string", "maxLength": 200}, {"type": "integer", "minimum": 1, "maximum": 1440}
clock, n_ = tools_mac.clock, lambda n, w: f"{n} {w}{'s' * (n != 1)}"
iso = lambda t: dt.datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds")
def long(s): s = max(0, round(s)); h, m, x = s // 3600, s % 3600 // 60, s % 60; return " and ".join(p for p in (n_(h, "hour") if h else "", n_(m, "minute") if m else "", n_(x, "second") if x and not h and (not m or s < 600) else "") if p) or "0 seconds"
NUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())} | {"a": 1, "an": 1, "half": .5, "thirty": 30, "forty": 40, "forty-five": 45, "fifty": 50, "sixty": 60, "ninety": 90}
PART = r"(?:\d+(?:\.\d+)?|" + "|".join(sorted(NUM, key=len, reverse=True)) + r")[ -]?(?:(?:and )?a half )?(?:an? )?(?:hours?|hrs?|minutes?|mins?|seconds?|secs?)(?: and a half)?"
SPAN = rf"{PART}(?:,? (?:and )?{PART})*"
def secs(text):
    """ "an hour and a half" -> 5400, "2 minutes 30 seconds" -> 150 """
    s = 0
    for n, u, more in re.findall(r"(\d+(?:\.\d+)?|[a-z]+(?:-five)?)[ -]?(?:an? )?(hour|hr|minute|min|second|sec)s?( and a half)?", text.lower()): s += ((float(n) if n[0].isdigit() else NUM.get(n, 1)) + (.5 if more else 0)) * {"h": 3600, "m": 60, "s": 1}[u[0]]
    return round(s)


# ------------------------------------------------------------------ the time
@tool("time_now", "Say the time and the day, here or in another city", P, "read", {"where": T}, hear=[r"^(?:what time is it|what's the time|what is the time|(?:tell|give) me the time|time)(?: (?:right )?now)?(?: in (?P<where>[\w .]+?))?(?: (?:right )?now)?$", r"^what(?:'s| is) (?:the date|the day|today's date|today)(?: today)?$", r"^what (?:day|date) is (?:it|today)(?: today)?$"])
def time_now(ctx, where=""):
    z, home = context.zone(); now = dt.datetime.now(zoneinfo.ZoneInfo(z)) if z else dt.datetime.now().astimezone()
    if where:
        w = where.strip().lower().replace(" ", "_"); L = sorted((n for n in zoneinfo.available_timezones() if n.lower().rsplit("/", 1)[-1] == w or n.lower() == w), key=lambda n: ("/" not in n, len(n))) or sorted(n for n in zoneinfo.available_timezones() if w in n.lower())
        if not L: raise Refused(f"I do not know the time zone of {where}. Say a bigger city near it.", "bad_input")
        x = dt.datetime.now(zoneinfo.ZoneInfo(L[0])); return {"say": f"{store.nice(x, '%I:%M %p, %A')} in {L[0].rsplit('/', 1)[-1].replace('_', ' ')}.", "at": x.isoformat(), "zone": L[0]}
    return {"say": f"{store.nice(now, '%I:%M %p')}. {store.nice(now, '%A, %B %d')}.", "at": now.isoformat()}


# ------------------------------------------------------------------ timers: records, so they survive a restart and ring late rather than never
def timers(): return sorted(store.find("timer", limit=50, status="running"), key=lambda r: r["ends"])
@tool("timer_set", "Set a timer that rings", P, "write", {"length": T, "title": T}, hear=[r"^(?:set|start|make)(?: me)? (?:a |the |another )?timer$", rf"^(?:set|start|make)(?: me)? (?:a |an |one )?(?:(?P<title>[\w ]+?) )?timer (?:for |of |to )?(?P<length>{SPAN})$", rf"^(?:set|start|make)(?: me)? (?:a |an )?(?P<length>{SPAN}) timer(?: (?:for|called|named) (?P<title>.+))?$", rf"^timer(?: for)? (?P<length>{SPAN})$", rf"^(?:set|start) (?:a |an )?timer (?:for )?(?P<length>{SPAN}) (?:for|called|named) (?P<title>.+)$", rf"^(?:wake|call|ring|ping) me in (?P<length>{SPAN})$"])
def timer_set(ctx, length="", title=""):
    if not length: raise Refused("For how long?", "which", slot="length", want="text")
    s = secs(length)
    if not 5 <= s <= 86400: raise Refused("A timer runs from 5 seconds to 24 hours. For later days say: remind me ...", "bad_input")
    r = store.put("timer", {"title": title.strip() or "Timer", "seconds": s, "ends": time.time() + s, "end": iso(time.time() + s), "status": "running"}, by=ctx["agent"], source=ctx["mission"] or "said"); return {"say": f"{'Timer' if not title else title.strip().capitalize()}: {long(s)}, until {clock(r['ends'])}.", "timer": r, "ends": r["ends"]}


@tool("timer_left", "How long the timers still run", P, "read", {}, hear=[r"^(?:how (?:much|long)(?: time)? (?:is |are )?(?:left|still)?.{0,12}\btimers?\b.*|(?:show|list|check)(?: me)? (?:my |the )?timers?|what timers.*)$"])
def timer_left(ctx): L = timers(); return {"say": "; ".join(f"{r['title']}: {long(r['ends'] - time.time())} left" for r in L[:5]) + "." if L else "No timer is running.", "items": L}


@tool("timer_stop", "Stop a timer", P, "write", {"what": T}, hear=[r"^(?:stop|cancel|end|turn off|kill) (?:the |my |all (?:the |my )?)?(?:(?P<what>(?!focus)[\w ]+?) )?timers?$"])
def timer_stop(ctx, what=""):
    L = [r for r in timers() if not what or what.lower() in r["title"].lower() or secs(what) == r["seconds"]]
    if not L: return {"say": "No timer is running." if not timers() else f"No timer is called {what}. Running: {', '.join(r['title'] for r in timers())}."}
    [store.put("timer", {"status": "stopped"}, id=r["id"], by="owner") for r in L]; return {"say": f"{n_(len(L), 'timer')} stopped.", "items": L}


def ring(now=None):
    """the timers that are over, each told once, also after a restart"""
    now = now or time.time()
    for r in timers():
        if r["ends"] > now: break
        if store.put("timer", {"status": "done"}, id=r["id"], by=r["by"]): late = now - r["ends"]; missions.tell(f"It is {clock(r['ends'])}." + (" I was not running then." if late > 120 else "") if r.get("alarm") else f"{'Your timer' if r['title'] == 'Timer' else r['title']} is over" + (f", since {clock(r['ends'])}. I was not running then." if late > 120 else f": {long(r['seconds'])}."), r["id"], r["by"], urgent=True, now=now)
def due_():
    """the open tasks he wants to be reminded of, the next one first: (when, the task)"""
    return sorted(((dt.datetime.fromisoformat(t["due"]).timestamp(), t) for t in store.find("task", ring=True, status="open", limit=2000) if t.get("due") and t.get("rang") != t["due"]), key=lambda x: x[0])
def remind(now=None):
    """a reminder is said once at its minute, also when the computer slept; a new time rings again"""
    now = now or time.time()
    for at, t in due_():
        if at > now: break
        store.put("task", {"rang": t["due"]}, id=t["id"], by=t["by"], keep=False); missions.tell(f"Reminder: {t['title']}." + (f" It was for {clock(at)}; I was not running then." if now - at > 300 else ""), t["id"], t["by"], urgent=True, now=now)
@tool("snooze", "Remind you again a little later", P, "write", {"until": T}, hear=[r"^(?:snooze|(?:remind|tell) me (?:about (?:it|that) )?again)(?: (?:that|it|this))?(?: (?:for |until |till )?(?P<until>.+?))?$", r"^not now,? (?P<until>in .+|later.*)$"])
def snooze(ctx, until=""):
    from .tools_core import when
    L = sorted((t for t in store.find("task", status="open", limit=500) if t.get("ring")), key=lambda t: t["at"], reverse=True); t = next((t for t in L if t.get("rang")), None) or next(iter(L), None)
    if not t: raise Refused("There is no reminder to move.", "bad_input")
    u = re.sub(r"^later\b\s*", "", until.strip(), flags=re.I) or "in 10 minutes"; x = when(u if not re.match(r"\d", u) else f"in {u}" if secs(u) else f"at {u}")
    if not x: raise Refused("Until when?", "which", slot="until", want="time")
    t = store.put("task", {"due": x.astimezone().isoformat(timespec="seconds")}, id=t["id"], by="owner"); return {"say": f"{t['title']}: I remind you {when_(x.timestamp())}.", "task": t}
@tool("remind_now", "Say a reminder aloud", P, "write", {"text": T}, need=["text"])
def remind_now(ctx, text):
    if missions.quiet(): return {"say": f"It is a quiet time, so I left this one out: {text}."}
    missions.tell(f"Reminder: {text.rstrip('.')}.", ctx["mission"], ctx["agent"]); return {"say": f"Said: {text}."}
def when_(at): d = (dt.datetime.fromtimestamp(at).date() - dt.date.today()).days; return f"{'at' if not d else 'tomorrow at' if d == 1 else store.nice(dt.datetime.fromtimestamp(at), '%a %b %d') + ' at'} {clock(at)}"


def soon():
    L = [r["ends"] for r in timers()[:1]] + [a for a, _ in due_()[:1]] + [r["ends"] for r in store.find("event", limit=1, what="focus", status="running")]; return min(L) - time.time() if L else 20
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ not in ("ring", "remind")] + [ring, remind]; missions.SOON[:] = [f for f in missions.SOON if f.__name__ != "soon"] + [soon]


# ------------------------------------------------------------------ a focus session: made longer, paused, on again (it starts and stops in core/tools_mac.py)
def held(): return next(iter(store.find("event", limit=1, what="focus", status="paused")), None)
@tool("sprint_start", "Start a focus session for a project or a room, with its next task", P, "write", {"minutes": N, "title": T, "replace": {"type": "boolean"}}, need=["minutes"], hear=[r"^(?:start|begin|do|run)(?: me)? (?:a |an |my |one )?(?P<minutes>\d+)[ -]?min(?:ute)?s? (?P<title>(?!focus\b|timer)[\w &]+?)(?: (?:sprint|session|block|run))$"])
def sprint_start(ctx, minutes, title="", replace=False):
    now = tools_mac.focus(); W = context.words(title)
    if now and not replace: raise Refused(f"{now['title']} is still running until {clock(now['ends'])}. Stop it and start the {title} sprint instead?", "which", args={"minutes": minutes, "title": title}, yes={"replace": True})
    if now: call("focus_stop", {}, ctx["agent"])
    p = next((x for x in store.find("project", limit=300, status="active") if W and any(w in f"{x['title']} {x.get('alias', '')} {x.get('purpose', '')}".lower() for w in W)), None) or (context.project() if not W else None)
    L = [t for t in store.find("task", limit=1000, status="open", scope="real") if p and (t.get("project") == p["id"] or p["client"] and t["client"] == p["client"]) or any(w in (t.get("room") or "").lower() for w in W)]; L.sort(key=lambda t: t.get("due") or "9"); r = tools_mac.focus_start(ctx, minutes, f"{title.strip().capitalize()} sprint" if title else "Sprint")
    if L: store.link(r["focus"]["id"], L[0]["id"], "for")
    return {**r, "say": r["say"] + (f" First: {L[0]['title']}." if L else ""), "task": L[0] if L else None, "items": L[:1]}


@tool("focus_more", "Make the running session or timer longer or shorter", P, "write", {"length": T, "less": {"type": "boolean"}}, need=["length"], hear=[rf"^(?:add|give me|put)(?: another)? (?P<length>{SPAN})(?: more)?(?: (?:to|on|onto) (?:this|the|my|that)(?: focus)? (?:session|timer|focus|sprint|clock))?$", rf"^(?P<length>{SPAN}) (?:more|longer)$", rf"^make (?:it|the (?:session|timer)) (?P<length>{SPAN}) longer$"])
def focus_more(ctx, length, less=False):
    s = secs(length) * (-1 if less else 1); f = tools_mac.focus(); r = f or (timers() or [None])[0]
    if not s: raise Refused("How many minutes?", "which", slot="length", want="text")
    if not r:
        last = next(iter(store.find("event", limit=1, what="focus", status="done")), None)
        if last and time.time() - last["ends"] < 600: raise Refused(f"{last['title']} ended at {clock(last['ends'])}, just before you said it. Start {long(s)} more?", "which", ask={"tool": "focus_start", "args": {"minutes": max(1, s // 60), "title": last["title"]}, "yes": {}}, yes={})
        raise Refused("No session and no timer is running." + (" Your session is paused: say resume the session." if held() else ""), "bad_input")
    if r["ends"] + s <= time.time(): raise Refused("That would end it at once. Say stop instead.", "bad_input")
    d = {"ends": r["ends"] + s, "end": iso(r["ends"] + s)}; r = store.put(r["kind"], {**d, **({"minutes": r["minutes"] + round(s / 60)} if f else {"seconds": r["seconds"] + s})}, id=r["id"], by="owner"); return {"say": f"{r['title']} runs until {clock(r['ends'])} now, {long(r['ends'] - time.time())} left.", ("focus" if f else "timer"): r, "ends": r["ends"]}


@tool("focus_pause", "Pause the session; the time that is left stays", P, "write", {"why": T}, hear=[r"^pause(?: (?:the |my |this )?(?:session|focus|timer|sprint|clock))?(?:,? (?P<why>(?:while|because|for|i have|i need|i'm).+))?$", r"^(?:hold|freeze) (?:the |my )?(?:session|focus|timer|sprint)$"])
def focus_pause(ctx, why=""):
    f = tools_mac.focus()
    if not f: raise Refused(f"Your session is paused already, with {long(held()['left'])} left." if held() else "No session is running. For music say: pause the music. For a mission: pause and its name.", "bad_input")
    f = store.put("event", {"status": "paused", "left": f["ends"] - time.time(), "paused": iso(time.time()), "why": why, "project": f.get("project") or (context.project() or {}).get("id")}, id=f["id"], by="owner"); return {"say": f"{f['title']} is paused with {long(f['left'])} left. Say resume the session when you are back.", "focus": f}


@tool("focus_resume", "Go on with the paused session", P, "write", {}, hear=[r"^(?:resume|continue|unpause|restart|go on with|pick up) (?:the |my |this )?(?:session|focus|timer|sprint)(?: again)?$", r"^i(?:'m| am) back(?: from (?:the|my) call)?$"])
def focus_resume(ctx):
    f = held()
    if not f: raise Refused("Nothing is paused." + (" A session is running." if tools_mac.focus() else ""), "bad_input")
    if tools_mac.focus(): raise Refused("Another session is running. Stop it first.", "bad_input")
    if f.get("project") and store.get(f["project"]): store.meta("project_now", f["project"])
    f = store.put("event", {"status": "running", "ends": time.time() + f["left"], "end": iso(time.time() + f["left"])}, id=f["id"], by="owner"); return {"say": f"{f['title']} goes on: {long(f['left'])}, until {clock(f['ends'])}.", "focus": f, "ends": f["ends"]}


# ------------------------------------------------------------------ music and sound
HOLD = re.compile(r"^(?:|unknown.*|untitled|track \d+|connecting.*|loading.*|not playing|advertisement|-+)$", re.I)
def named(p): t = p.get("track") or {}; return f"{t['title']} by {t['artist']}" if t.get("title") and not HOLD.match(t["title"].strip()) and t.get("artist") and not HOLD.match(t["artist"].strip()) else ""
MUSIC = r"(?:the |my |this |some |current |that )*(?:music|songs?|tracks?|spotify|apple music|playback|playlist|tune)"
@tool("music", "Play, pause or skip the music", M, "write", {"do": {"type": "string", "enum": ["play", "pause", "next", "back"]}}, need=["do"], ready=hands.ready, hear=[])
def music(ctx, do):
    L = hands.H.players()
    if not L: raise Refused("No music app is open on this Mac, so there is nothing to " + ("start. Say: open Spotify." if do == "play" else "stop."), "not_ready")
    p = next((x for x in L if x["state"] == "playing"), None) or L[0]
    if do == "pause" and p["state"] != "playing": return {"say": f"{p['app']} is not playing.", "player": p}
    p = next((x for x in hands.H.players(do, p["app"]) if x["app"] == p["app"]), p); fine = {"play": "playing", "pause": "paused"}.get(do)
    if fine and p["state"] not in (fine, "stopped" if do == "pause" else fine): raise Refused(f"I told {p['app']} to {do}, but it says it is {p['state']}.", "failed")
    return {"say": {"play": "Playing", "pause": "Paused", "next": "Next", "back": "Back to"}[do] + (f": {named(p)}." if named(p) else f" in {p['app']}." if do in ("play", "pause") else "."), "player": p}
@tool("music_pause", "Pause the music", M, "write", {}, ready=hands.ready, hear=[rf"^(?:pause|stop|halt|turn off|silence) {MUSIC}$"])
def music_pause(ctx): return music(ctx, "pause")
@tool("music_play", "Play the music again", M, "write", {}, ready=hands.ready, hear=[rf"^(?:play|resume|continue|start|unpause) {MUSIC}(?: again)?$"])
def music_play(ctx): return music(ctx, "play")
@tool("music_skip", "Next song, or the one before", M, "write", {"back": {"type": "boolean"}, "word": T}, ready=hands.ready, hear=[rf"^(?P<word>next|skip|previous|last)(?: {MUSIC})?$", rf"^(?:skip|go to the next|play the (?P<word>next|previous|last)) {MUSIC}$"])
def music_skip(ctx, back=False, word=""): return music(ctx, "back" if back or word.lower() in ("previous", "last") else "next")
@tool("music_now", "Say what is playing", M, "read", {}, ready=hands.ready, hear=[r"^what(?:'s| is| am i)? (?:playing|listening to|this song|on)(?: (?:right )?now)?$", r"^what am i listening to.*$", r"^(?:what|which) (?:song|track|music) is (?:this|that|playing|on)(?: now)?$"])
def music_now(ctx):
    L = hands.H.players(); p = next((x for x in L if x["state"] == "playing"), None)
    if not p: return {"say": f"Nothing is playing. {L[0]['app']} is open." if L else "Nothing is playing: no music app is open.", "player": L[0] if L else None}
    if not named(p): return {"say": f"{p['app']} is playing, but it gives no real title for it, so I will not guess.", "player": p, "known": False}
    t = p["track"]; return {"say": f"{named(p)}" + (f", from {t['album']}" if t.get("album") and not HOLD.match(t["album"].strip()) else "") + f". In {p['app']}.", "player": p, "known": True}


@tool("volume", "Set the volume of this Mac", M, "write", {"to": {"type": "integer", "minimum": 0, "maximum": 100}, "way": T}, ready=hands.ready, hear=[r"^(?:set |turn |put )?(?:the |my )?(?:volume|sound)(?: (?:to|at|on))? (?P<to>\d{1,3})(?: ?%| percent)?$", r"^turn (?:it|the (?:volume|sound|music)) (?P<way>up|down)(?: a (?:bit|little))?$", r"^(?:make it |a bit |a little )?(?P<way>louder|quieter|softer)$", r"^(?P<way>mute|unmute)(?: (?:the |my )?(?:sound|volume|mac|computer|it|music))?$", r"^(?P<way>volume (?:up|down))$", r"^(?:what(?:'s| is) the|how loud is the) (?:volume|sound)$"])
def volume(ctx, to=None, way=""):
    w = way.lower(); v = hands.H.volume(mute=w == "mute") if "mute" in w else hands.H.volume()
    if v.get("level") is None: raise Refused("This sound output has no volume the Mac can set: use the buttons on the device.", "not_ready")
    if to is None and w and "mute" not in w: to = max(0, min(100, v["level"] + (12 if re.search("up|loud", w) else -12)))
    if to is not None: v = hands.H.volume(to); v = hands.H.volume(mute=False) if v.get("muted") and to else v
    return {"say": "The sound is off." if v.get("muted") else f"Volume {v['level']} percent.", "level": v["level"], "muted": bool(v.get("muted"))}


# ------------------------------------------------------------------ battery
@tool("battery", "How full the battery is, and whether it lasts for the session", M, "read", {"minutes": N}, ready=hands.ready, hear=[r"^(?:can|will) (?:i|it|this|the battery) (?:finish|get through|do|last|make it).{0,40}\b(?:battery|charge|charging|session|plug\w*)\b.*$", r"^(?:how(?:'s| is| much| full is)|what(?:'s| is)|check|show)(?: me)? (?:the |my )?battery(?: .*)?$", r"^battery$", r"^how long (?:does|will) (?:the |my )?battery last$"])
def battery(ctx, minutes=None):
    b = hands.H.battery()
    if not b: raise Refused("This computer has no battery I can read.", "not_ready")
    f = tools_mac.focus() or held(); need = minutes or f and max(1, round((f.get("left") or f["ends"] - time.time()) / 60)); head = f"{b['percent']} percent" + (", charging" if b["charging"] else "") + "."
    if b["charging"]: return {"say": head + (f" It is plugged in, so your session ({n_(need, 'minute')} left) is no question of battery." if need else ""), **b, "enough": True}
    if b["left"] is None: return {"say": head + " macOS has no estimate yet; it needs a few minutes on battery, so I cannot promise it.", **b, "enough": None}
    ok = need and b["left"] >= need * 1.15; return {"say": head + f" macOS thinks about {long(b['left'] * 60)} are left; that changes with what you do." + ((f" Enough for the {n_(need, 'minute')} of {f['title'] if f and not minutes else 'work'}." if ok else f" Not safely enough for {n_(need, 'minute')}: plug it in.") if need else ""), **b, "enough": bool(ok) if need else None}


# ------------------------------------------------------------------ hello, thank you, never mind: no AI, no fuss
def here(agent): return {"friday": "FRIDAY here. What do you want to know?", "edith": "EDITH here. What do you need?"}.get(agent, "Here. What do you need?")
def small(text):
    """a word of politeness gets one back at once; None = it is something else"""
    t = re.sub(r"[.!?,]+", " ", text.lower()); t = " ".join(re.sub(r"\b(?:jarvis|friday|edith)\b", " ", t).split()); h = dt.datetime.now().hour; day = "morning" if h < 12 else "afternoon" if h < 18 else "evening"
    if re.fullmatch(r"(?:hey|hi|hello|yo|good (?:morning|afternoon|evening|day))(?: there)?", t) and t != "good morning": n = len(store.find("approval", limit=20, status="waiting")); return f"Good {day}." + (f" {n_(n, 'thing')} wait{'s' * (n == 1)} for your yes." if n else " All quiet. What do you need?")
    if re.fullmatch(r"(?:(?:ok(?:ay)?|great|good|perfect|alright|all right),? )?(?:thanks|thank you|thx|cheers|nice|great|perfect|good job|well done|good work)(?: (?:a lot|so much|very much|man|again|bro|dude|buddy|jarvis))?|(?:ok(?:ay)? )?(?:cool|sounds good|got it)|ok(?:ay)?", t): return random.choice(("Any time.", "At your service.", "My pleasure."))
    if re.fullmatch(r"never ?mind(?: (?:that|it|then))?|forget it|leave it|nothing|no thanks|no thank you", t): return "All right."
    if re.fullmatch(r"good night|sleep well", t): return "Good night. I keep watch."
    if re.fullmatch(r"how are you(?: doing| today| feeling)?|how do you feel|(?:you|u) (?:ok(?:ay)?|good|alright)", t): return "Running, and at your service."
    if re.fullmatch(r"are you (?:there|awake|up|on)|you there", t): return "Always."
    if re.fullmatch(r"who are you|what are you|what is your name", t): return "I am JARVIS: I keep your day, your files and your missions in order, FRIDAY watches the trading, EDITH the agency. I ask you before anything leaves this computer."
    return None


SHOW = {"Your day": ("Three things today", "Remind me tomorrow at 9 to call the bank", "What am I forgetting"),
        "Money": ("How are my accounts", "I got paid 640 today", "How much tax should I set aside from 640"),
        "Agency": ("Who should I email first", "What should I charge for a website", "Show my leads"),
        "Look it up": ("What is in the news", "How much is 100 euros in dollars", "What time is it in Tokyo"),
        "Whole jobs": ("Prepare me for my next client meeting", "Plan my week", "What needs my attention"),
        "Memory": ("Remember that the landlord fixes the leak on Friday", "What did I tell you about the landlord", "What did you do last night")}          # each one is asked for real in tests/catalog/test_forward.py
@tool("can_do", "What JARVIS can do, with a sentence to try for each part", ME, "read", {"about": T}, hear=[r"^what (?:can|could) (?:you|i|jarvis)(?: (?:all|even))? (?:do|say|ask)(?: (?:for me|you|here|now|today))?$", r"^(?:show me |tell me )?what you can do$", r"^(?:help|show(?: me)? (?:the |your )?(?:commands|abilities|tools))$", r"^what can you do (?:about|with|for) (?P<about>(?!me$|these|this|that|my)[\w ]+)$"])
def can_do(ctx, about=""):
    from . import tools
    L = tools.listing(about); G = {}
    for t in L: G.setdefault(t["group"], []).append(t)
    if about: return {"say": f"{n_(len(L), 'thing')} about {about}: " + "; ".join(t["say"] for t in L[:5]) + "." if L else f"Nothing by the name {about}. Say it in your own words, I will find a way or tell you why not.", "tools": L[:40]}
    ready = sum(tools.state(t)[0] == "ready" for t in tools.TOOLS.values()); return {"say": "Say it the way you would to a person. For example: " + "; ".join(f"\"{x[0]}\"" for x in list(SHOW.values())[:3]) + ".", "detail": f"{ready} things work here right now, and several fit in one sentence. Before anything is sent, or changed outside Olympus, I ask you.", "tries": [{"title": g, "say": list(x)} for g, x in SHOW.items()], "groups": [{"group": g, "count": len(x)} for g, x in G.items()]}
