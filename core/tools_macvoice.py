"""The Mac by voice, the parts tools_desk.py does not have: two apps side by side, one on a half, put down, type what I say, a desk for trading or work, the house, "Hey JARVIS".
Windows are moved and put down, never closed. Typing goes only into a text field of the app in front, only his own words, never into a password field, a terminal or a money app, and never with Return.
The house runs shortcuts he made himself, under the same names as the phone (tools/web_public/jarvis/anywhere-house.js)."""
import re, time
from . import store, tools, tools_desk as desk, tools_mac
from .mac import hands, word
from .tools import Refused, tool

M, T = "Mac and Olympus", {"type": "string", "maxLength": 500}
BOX = {"left": (0, 0, .5, 1), "right": (.5, 0, .5, 1), "top": (0, 0, 1, .5), "bottom": (0, .5, 1, .5), "full": (0, 0, 1, 1)}
THIS = re.compile(r"(?:this|the|that|my|it|current|front)?\s*(?:window|app|one)?", re.I)
def usable(W): return [x for x in W if not desk.OWN.search(x["title"])]
def front(W):
    """the window he looks at; the JARVIS page itself does not count"""
    L = [x for x in usable(W) if x["front"] and not x["min"]]
    if not L: raise Refused("Which app? Say its name: JARVIS is in front now.", "bad_input")
    return L[0]
def window(what):
    """an open window; an app that is not open is started first -> (window, all windows)"""
    W = desk.shown()
    if THIS.fullmatch(what.strip()): return front(W), W
    exact = [x for x in W if x["app"].lower() == what.lower().strip()]
    if exact: return next((x for x in exact if not x["min"]), exact[0]), W
    try: return desk.one(what, W), W
    except Refused as e:
        if e.kind == "which": raise
    app = desk.launch(what)["app"]
    for _ in range(14):
        W = desk.shown(); hit = next((x for x in W if x["app"] == app), None)
        if hit: return hit, W
        time.sleep(.3)
    raise Refused(f"{app} is open, but it shows no window yet. Say it once more.", "failed")
def lay(L):
    """[(window, box)] on the display of the first one"""
    W, D = desk.shown(), hands.H.displays(); desk.keep("before", W); d = desk.on(L[0][0], D) or next(x for x in D if x["main"])
    R = hands.H.place([desk.at(x, W, min=False, front=True, **desk.fit(x, d, b)) for x, b in L]); return bool(R) and all(R)


# ------------------------------------------------------------------ windows
@tool("windows_side", "Put two apps side by side", M, "write", {"a": T, "b": T}, ready=hands.ready, need=["a", "b"], hear=[
    r"^(?:put|place|show|open|lay|set) (?P<a>.+?) (?:and|next to|beside) (?P<b>.+?) (?:side by side|next to each other|beside each other)$", r"^(?:put |place |show )?(?P<a>.+?) on the left(?: side| half)?,?(?: and| with)? (?P<b>.+?) on the right(?: side| half)?$"])
def windows_side(ctx, a, b):
    x, _ = window(a); y, _ = window(b)
    if (x["app"], x["title"], x["x"]) == (y["app"], y["title"], y["x"]): raise Refused("Both names mean the same window. Say two different apps.", "bad_input")
    ok = lay([(x, BOX["left"]), (y, BOX["right"])]); return {"say": f"{x['app']} on the left, {y['app']} on the right." + ("" if ok else " One of them would not move.")}


@tool("windows_two", "Put the last two windows side by side", M, "write", {}, ready=hands.ready, hear=[r"^(?:put |show )?(?:these|them|those|both|these two|the two|two)(?: windows| apps)? (?:side by side|next to each other)$", r"^side by side$"])
def windows_two(ctx):
    L = [x for x in usable(desk.shown()) if not x["min"]]; L.sort(key=lambda x: not x["front"])
    if len(L) < 2: raise Refused("Only one window is open. Say which app goes next to it.", "bad_input")
    lay([(L[0], BOX["left"]), (L[1], BOX["right"])]); return {"say": f"{desk.call_it(L[0])} on the left, {desk.call_it(L[1])} on the right."}


@tool("window_half", "Put a window on one half of the screen, or let it fill the screen", M, "write", {"what": T, "side": {"type": "string", "enum": list(BOX)}}, ready=hands.ready, need=["what", "side"], hear=[
    r"^(?:put|move|place|snap) (?P<what>.+?) (?:on|to|onto) (?:the )?(?P<side>left|right|top|bottom)(?: half| side)?(?: of (?:the |my )?screen)?$", r"^(?:make|put) (?P<what>.+?) (?P<side>full)(?: ?screen| size)?$"])
def window_half(ctx, what, side):
    x, _ = window(what); ok = lay([(x, BOX[side])])
    if not ok: raise Refused(f"{desk.call_it(x)} would not move. Is it in full screen mode? Press Escape there first.", "failed")
    return {"say": f"{desk.call_it(x)} fills the screen." if side == "full" else f"{desk.call_it(x)} is on the {side} half."}
@tool("window_full", "Let the window in front fill the screen", M, "write", {}, ready=hands.ready, hear=[r"^(?:maximi[sz]e|full ?screen|fill the screen)(?: (?:this|the|it)(?: window)?)?$"])
def window_full(ctx): return window_half(ctx, "this", "full")


@tool("windows_down", "Put windows down: one app, the one in front, or all", M, "write", {"what": T}, ready=hands.ready, need=["what"], hear=[
    r"^(?:minimi[sz]e|hide|put down) (?P<what>(?!.*\b(?:task|lead|card|answer|chart|number|balance|file|folder|risk|loss|cost|word|name|price)s?\b)(?:all (?:the |my )?windows|all of (?:them|it)|(?!my )[\w.&'-]+(?: [\w.&'-]+){0,2}))$", r"^(?:show|clear)(?: me)? (?P<what>(?:the |my )desktop)$"])
def windows_down(ctx, what):
    W = desk.shown(); all_ = re.fullmatch(r"(?:everything|all|all (?:the |my )?windows|all of (?:them|it)|(?:the |my )desktop)", what.strip(), re.I)
    L = [x for x in W if not x["min"]] if all_ else [front(W)] if THIS.fullmatch(what.strip()) else [x for x in W if x["app"].lower() == what.lower().strip() and not x["min"]] or [desk.one(what, W)]
    if not L: return {"say": "Everything is down already."}
    desk.keep("before", W); hands.H.place([desk.at(x, W, min=True) for x in L]); return {"say": (f"{desk.n_(len(L), 'window')} down." if all_ else f"{desk.call_it(L[0])} is down.") + " Say put my windows back to get " + ("them" if len(L) > 1 else "it") + " back."}


@tool("screen_dim", "Make the screen a little darker", M, "write", {}, ready=hands.ready, hear=[r"^dim (?:the |my )?(?:screen|display|mac)$", r"^(?:the |my )?screen is too bright$"])
def screen_dim(ctx): hands.H.brightness(None, -3); return {"say": "Darker."}


# ------------------------------------------------------------------ type what I say
NOT_THERE = re.compile(r"terminal|iterm|warp|console|keychain|password|1password|bitwarden|wallet|ninja|tradingview|tradovate|rithmic|thinkorswim|robinhood|coinbase|kraken|kalshi|paypal|venmo|\bbank\b|sign ?in|log ?in|check ?out|payment", re.I)
_his = {"text": "", "at": 0.0}
def early_type(text):
    """his own sentence, before anything else reads it. While "type what I say" is on, every sentence is text until he says stop typing, or two minutes pass"""
    if not hands.H.on: return None
    s = store.meta("typing") or {}
    if m := re.match(r"(?:stop|end|finish|done) (?:typing|dictating|dictation)$", text, re.I): return "type_stop", {}
    if s.get("app") and re.fullmatch(r"(?:stop|cancel|never ?mind|quiet|enough)", text, re.I): return "type_stop", {}
    if m := re.match(r"(?:type|write down|dictate) (?:everything |exactly )?what i(?:'m going to)? say(?: (?:in|into|to) (?:the |my )?(?P<app>[\w .&'-]+))?$", text, re.I): return "type_mode", {"app": m["app"] or ""}
    if m := re.match(r"type (?!of\b|up\b|a\b.*\bfor me$)(?:this:? |out |the words? )?(?P<text>.+)$", text, re.I | re.S): t = m["text"]
    elif s.get("app") and time.time() - s.get("at", 0) < 120: t = text + " "
    else: return None
    _his.update(text=t, at=time.time()); return "type_text", {"text": t}


def into(text):
    """ "hello there in Notes" -> (words, app or "") when that app is really open"""
    m = re.match(r"(?P<t>.+) (?:in|into) (?:the |my )?(?P<a>[\w .&'-]{2,40})$", text.strip(), re.S); apps = {x["app"].lower(): x["app"] for x in desk.shown()}
    return (m["t"], apps[m["a"].lower().removesuffix(" app")]) if m and m["a"].lower().removesuffix(" app") in apps else (text, "")
def goal(app):
    W = desk.shown(); x = next((w for w in usable(W) if w["app"] == app and not w["min"]), None) if app else front(W)
    if not x: raise Refused(f"{app} has no open window.", "bad_input")
    if NOT_THERE.search(f"{x['app']} {x['title']}"): raise Refused(f"I do not type into {x['app']} there. That one stays with your hands.", "denied")
    return x["app"]


@tool("type_text", "Type the words you say where the cursor stands, without Return", M, "write", {"text": {"type": "string", "maxLength": 1000}}, ready=hands.ready, need=["text"])
def type_text(ctx, text):
    if ctx["mission"] or text != _his["text"] or time.time() - _his["at"] > 60: raise Refused("I type only the words you say yourself, at that moment.", "denied")
    _his["text"] = ""; on = store.meta("typing") or {}; live = bool(on.get("app")) and time.time() - on.get("at", 0) < 120
    words, app = (text, on["app"]) if live else into(text); words = " ".join(words.split()) + (" " if live else "")
    words = words.translate({0x2018: "'", 0x2019: "'", 0x201c: '"', 0x201d: '"', 0x2013: "-", 0x2014: "-", 0x2026: "..."})
    if not words.isascii(): raise Refused("I can type plain English letters and numbers only.", "bad_input")
    app = goal(app); r = hands.H.type(app, words)
    if r != "ok": raise Refused({"secure": "That is a password field. I do not type there.", "nofield": f"Click into the text in {app} first, then say it again.", "moved": "Another program came to the front, so I stopped."}.get(r, "The Mac did not take the words."), "denied" if r == "secure" else "failed")
    if live: store.meta("typing", {"app": app, "at": time.time()})
    return {"say": "Typed." if live else f"Typed in {app}. Return is yours to press."}
@tool("type_mode", "Type everything I say until I say stop typing", M, "write", {"app": T}, ready=hands.ready)
def type_mode(ctx, app=""):
    if ctx["mission"]: raise Refused("I type only when you ask me yourself.", "denied")
    a = goal(next((x["app"] for x in desk.shown() if x["app"].lower() == app.lower().strip()), app) if app else ""); store.meta("typing", {"app": a, "at": time.time()}); return {"say": f"Go on. I type what you say in {a} until you say stop typing."}
@tool("type_stop", "Stop typing what I say", M, "write", {}, hear=[r"^(?:stop|end) typing$"])
def type_stop(ctx): was = store.meta("typing"); store.meta("typing", None); return {"say": "I stopped typing." if was else "I was not typing."}
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_type"]; tools.EARLY.insert(0, early_type)


# ------------------------------------------------------------------ a desk in one sentence
DESKS = {"trading": (), "work": ("mail", "calendar", "notes"), "writing": ("writing", "notes")}
@tool("desk_set", "Set up my desk for trading, work or writing", M, "write", {"name": {"type": "string", "enum": list(DESKS)}}, ready=hands.ready, need=["name"], hear=[
    r"^(?:set up|prepare|get|make|open|build)(?: me)?(?: my| the| a)? (?P<name>trading|work|writing) (?:desk|setup|set ?up|screens?|layout)(?: ready)?$", r"^(?:set (?:me |things |everything |the desk )?up|get (?:me |everything )?ready|prepare) (?:for |to )(?:my )?(?P<name>trading|work|writing)$", r"^(?:set up|prepare|get|make|open|build)(?: me)?(?: my| the| a)? (?:desk|setup|set ?up|screens?|layout)(?: ready)? for (?:my )?(?P<name>trading|work|writing)$", r"^open (?:all )?(?:my |the )?(?P<name>trading) (?:pages?|sites?|charts?)$"])
def desk_set(ctx, name):
    """his own saved arrangement when there is one; else a first one, to be moved and kept"""
    title = desk.place(name)[0]
    if store.find("layout", limit=1, title=f"workspace: {title}"): return desk.workspace_open(ctx, name)
    have, L, D = hands.H.apps(), [], hands.H.displays(); desk.keep("before", desk.shown())
    if name == "trading":
        hands.H.link(f"{tools_mac.BASE}/nq/"); time.sleep(0 if type(hands.H).__name__ == "Pretend" else 1.5); L = [x for x in desk.shown() if x["front"] and not x["min"]][:1]
        if "TradingView" in have: L.append(window("TradingView")[0])
    else:
        mine = store.meta("apps.mine") or {}
        for r in DESKS[name]:
            a = mine.get(r) if mine.get(r) in have else next((a for a in desk.ROLES[r].split(", ") if a in have), None)
            if a: L.append(window(a)[0])
    if not L: raise Refused(f"I found no app for {name} on this Mac. Open the ones you use, then say: save this workspace as {name}.", "not_ready")
    W = desk.shown(); d = desk.on(L[0], D) or next(x for x in D if x["main"]); hands.H.place([desk.at(x, W, min=False, front=True, **desk.fit(x, d, b)) for x, b in zip(L, desk.HALVES[len(L)])])
    return {"say": f"{desk.names([x['app'] for x in L])} {'are' if len(L) > 1 else 'is'} up for {name}. Move things as you like, then say: save this workspace as {name}. After that I open yours." + (" Trading stays off; this only opens screens." if name == "trading" else "")}


# ------------------------------------------------------------------ the house: shortcuts he made, the same names as on the phone
ROOM = r"(living room|bedroom|kitchen|office|bathroom|hallway|desk|hall|den|basement|porch|garage|dining room)"
MONEY = re.compile(r"\b(?:trade|trades|trading|bot|bots|arm|disarm|buy|sell|orders?|contracts?|position|accounts?|payout|pay|payment|delete|send|post|mnq|nq)\b|\b(?:unlock|door|garage|gate)\b", re.I)
SCENES = {"movie night": "Movie Night", "movie time": "Movie Night", "bedtime": "Bedtime", "time for bed": "Bedtime", "dinner time": "Dinner Time", "party time": "Party Time", "reading time": "Reading Time", "game night": "Game Night", "im home": "I Am Home", "i am home": "I Am Home", "im leaving": "I Am Leaving", "i am leaving": "I Am Leaving"}
def house(text):
    """a sentence -> (the shortcut's name, its input, what goes in it) or None"""
    t = re.sub(r"[^a-z0-9 ]+", "", text.lower()).strip(); H = 'the action "Control Home"'
    if m := re.fullmatch(rf"(?:turn |switch |shut |put )?(?:all )?(?:the |my )?(?:{ROOM} )?(?:lights?|lamps?)(?: (?:in|of) (?:the |my )?{ROOM})? (on|off|out)", t): r, on = m[1] or m[2], m[3] == "on"
    elif m := re.fullmatch(rf"(?:turn|switch|shut) (on|off|out) (?:all )?(?:the |my )?(?:{ROOM} )?(?:lights?|lamps?)(?: (?:in|of) (?:the |my )?{ROOM})?", t): r, on = m[2] or m[3], m[1] == "on"
    elif t == "lights out": r, on = None, False
    elif m := re.fullmatch(r"(?:set |turn |put |dim )?(?:the |my )?lights?(?: down| up)? (?:to|at) (\d{1,3})(?: percent)?", t): return ("Lights To", m[1], f'{H} and pick the lights, with the brightness set to "Shortcut Input"') if int(m[1]) <= 100 else None
    elif re.fullmatch(r"(?:dim|lower) (?:the |my )?lights?|(?:the )?lights? (?:down|lower)", t): return "Lights Dim", "", f"{H} and pick the lights at a low brightness"
    elif m := re.fullmatch(r"(?:set |turn |put )?(?:the |my )?(?:thermostat|temperature|heat|heating|ac|air conditioning)(?: (?:up|down))? (?:to|at) (\d{2})(?: degrees)?", t): return "Set Temperature", m[1], f'{H} and pick the thermostat, with the temperature set to "Shortcut Input"'
    elif m := re.fullmatch(r"(?:start |begin )?(.+?)(?: mode)?", t): return (SCENES[m[1]], "", f"{H} and pick the scene you want") if m[1] in SCENES else None
    else: return None
    return f"{r.title() + ' ' if r else ''}Lights {'On' if on else 'Off'}", "", f"{H} and pick the {r + ' ' if r else ''}lights, turned {'on' if on else 'off'}"
def early_house(text):
    if not hands.H.on: return None
    if h := house(text): return "house_run", {"name": h[0], **({"text": h[1]} if h[1] else {})}
    if m := re.match(r"(?:run|start) (?:the |my )?(?:shortcut (?P<a>[\w '&-]{2,40})|(?P<b>[\w '&-]{2,40}?) shortcut)$", text, re.I): return "house_run", {"name": (m["a"] or m["b"]).strip()}


@tool("house_run", "Lights, warmth and scenes: run a shortcut you made on this Mac", M, "write", {"name": {"type": "string", "maxLength": 60}, "text": {"type": "string", "maxLength": 60}}, ready=hands.ready, need=["name"])
def house_run(ctx, name, text=""):
    if ctx["mission"]: raise Refused("The house answers only when you ask me yourself.", "denied")
    if MONEY.search(name): raise Refused("Not that one. Trades, money and locks stay with your hands.", "denied")
    n = next((x for x in (name, name.title()) if hands.H.has(x)), None)
    if not n:
        how = next((h[2] for s in ("lights on", "lights off", "dim the lights", "lights to 30", "thermostat to 70", *SCENES) if (h := house(s)) and h[0] == name), 'the action you want')
        raise Refused(f"That needs one shortcut, made once. In the Shortcuts app press plus, add {how}, and name it exactly {name.title() if name.islower() else name}. After that the words are enough.", "not_ready")
    if not hands.H.shortcut(n, text): raise Refused(f"The shortcut {n} did not finish. Open Shortcuts and run it there once.", "failed")
    return {"say": f"{n}{', ' + text if text else ''}: the shortcut ran."}
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_house"]; tools.EARLY.insert(1, early_house)


# ------------------------------------------------------------------ "Hey JARVIS" in the room
@tool("word_on", "Listen for Hey JARVIS on this Mac", M, "ask", ready=word.ready, hear=[r"^(?:listen|wait|wake up) for (?:the words? )?(?:hey|hi|ok) ?jarvis$", r"^(?:turn on|switch on|start) (?:hey jarvis|the wake word)$", r"^hey jarvis on$"])
def word_on(ctx):
    from .mac import ears
    if tools_mac.MAC: ears.build(word.PART)
    store.meta("word", True); word.tend(); return {"say": "Listening for Hey JARVIS. A sound wave stands in the menu bar while I do. The first time, allow the microphone and speech recognition. This Mac understands you by itself: no sound leaves it, and only the words after Hey JARVIS are used."}
@tool("word_off", "Stop listening for Hey JARVIS", M, "write", hear=[r"^(?:turn off|switch off|stop) (?:hey jarvis|the wake word)$", r"^stop listening for (?:the words? )?(?:hey ?jarvis|the wake word)$", r"^hey jarvis off$"])
def word_off(ctx): store.meta("word", None); word.tend(); return {"say": "I no longer listen for Hey JARVIS."}
