"""A Discord call, a hang-up and a message that waits for his Enter, on the Windows PC.

Discord has no door for a program to start a friend's call, and bans software that logs in as a person. So JARVIS does what his own hands would: opens the chat in HIS Discord, looks at whose chat
it is, and presses the call key. Keys, button names and waiting times come from the CALLS team (tools/web_public/jarvis/calls/steps.json), only those out of it, never a command; without the file the
ones below stand. hand() takes the same question and gives the same answer as their script discord.win.ps1, without starting a PowerShell (100 MB and a second less, next to NinjaTrader).
  Never the wrong person: the key is pressed only while Discord is in front AND its title bar names the person he said, or the name he said yes to before. Anything else = one question.
  Never late: if it is not ready in time nothing rings afterwards; he says it again. Never twice: the button is pressed only when the key did nothing and the button still offers a call.
  Did it ring? Windows writes down which program holds the microphone. That is looked at after the key."""
import json, pathlib, re, time
from .. import store
from ..tools import Refused
from . import box, hands

EXE = re.compile(r"^discord(?:ptb|canary)?\.exe$", re.I); KEYS = ("ctrl+'", "ctrl+[", "ctrl+]"); READY = 13
STEPS = {"call": "ctrl+'", "answer": "ctrl+enter", "decline": "esc", "mute": "ctrl+shift+m", "deafen": "ctrl+shift+d", "start": ["Start Voice Call"], "startvideo": ["Start Video Call"], "end": ["Disconnect", "Leave Call", "End Call"], "chat": 5.0, "still": .4, "rings": 4.0}
FILE = pathlib.Path(__file__).resolve().parents[2] / "tools/web_public/jarvis/calls/steps.json"
NOTHIS = re.compile(r"^(?:friends|direct messages|discord|home|nitro|shop|quests|message requests|family center|discord updater|updater|)$", re.I)


def combo(x):
    """"Control+'" , "Ctrl + [" or ["ctrl", "'"] -> "ctrl+'" when it is one of the three call keys Discord has printed"""
    s = re.sub(r"\s", "", "+".join(map(str, x)) if isinstance(x, list) else str(x or "")).lower().replace("control", "ctrl").replace("quote", "'").replace("apostrophe", "'").replace("’", "'").replace("bracketleft", "[").replace("bracketright", "]"); return s if s in KEYS else ""
def steps():
    """what the CALLS team found out, laid over mine: known fields, checked kinds, sane times"""
    S = dict(STEPS)
    try: d = json.loads(FILE.read_text("utf-8"))["discord"]["win"]; K, B, W = (d.get(k) if isinstance(d.get(k), dict) else {} for k in ("keys", "buttons", "wait"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError): K = B = W = {}
    S["call"] = combo(K.get("call")) or S["call"]
    for k, mine in (("call", "start"), ("video", "startvideo"), ("hangup", "end")):
        if isinstance(B.get(k), list): S[mine] = list(dict.fromkeys([x for x in B[k][:4] if isinstance(x, str) and re.fullmatch(r"[A-Za-z][A-Za-z ]{2,30}", x)] + S[mine]))
    for k, top in (("chat", 9), ("still", 1), ("rings", 6)):
        if isinstance(W.get(k), (int, float)) and not isinstance(W[k], bool): S[k] = min(top, max(.2, W[k] / 1000))
    S["call"] = combo(store.meta("pc_call_key")) or S["call"]; return S


def plain(s): return re.sub(r"[\W_]+", "", str(s).casefold())                                                          # letters of every alphabet count: two names in Greek letters are two names
def fits(title, name):
    """is this the name he said? A dot or a line he typed in it has to be there: nova.7 is not Nova_7"""
    return bool(plain(name)) and plain(title) == plain(name) and (not re.search(r"[._]", name) or str(title).casefold().strip() == name.casefold().strip().lstrip("@"))
def at(w): return bool(re.search(r"(?:^|[\s|)])@", w["title"]))                                                          # one person's chat carries an @ in the title bar, a group or a voice channel does not
def who_(title):
    """whose chat the title bar names: "(3) Discord | @Nova_7", "@Nova_7 - Discord" -> "Nova_7"; "" for a server, the friends list, the start screen"""
    t = re.sub(r"^\s*(?:\(\d+\+?\)|•|●)\s*", "", title); P = [p.strip() for p in re.split(r"\s+[|\-–]\s+", t) if p.strip() and p.strip().lower() not in ("discord", "discord ptb", "discord canary")]
    if not P or any(p.startswith("#") for p in P): return ""
    n = re.sub(r"^\s*(?:\(\d+\+?\)|•|●)\s*", "", P[0]).lstrip("@").strip(); return "" if NOTHIS.match(n) else n
def window():
    L = [w for w in hands.now.windows() if EXE.match(w["exe"]) and not re.search("updater", w["title"], re.I) and w["w"] > 200 or EXE.match(w["exe"]) and w["min"]]; return L[0] if L else None
def same(w): return next((x for x in hands.now.windows() if x["id"] == w["id"]), None)
def until(f, seconds, every=.15):
    end = time.monotonic() + seconds
    while True:
        if (x := f()): return x
        if time.monotonic() > end: return None
        time.sleep(every)


def book(): return store.meta("pc_call_names") or {}
def known(who, id="", names=()):
    """every name this person's chat may carry: as he said it, the other names of his people book, and the one he said yes to"""
    b = book(); return {plain(x) for x in (who, *names, *(b.get(k) for k in (plain(who), f"id{id}" if id else "") if k and b.get(k))) if plain(x)}
def learn(who, id, title): b = book(); b.update({plain(who): title, f"={who.casefold()}": title, **({f"id{id}": title} if id else {})}); store.meta("pc_call_names", dict(list(b.items())[-200:]))
def sure(w, title, who, id="", names=()):
    """may this chat ring without a question: the name as he said it in one person's chat, or the chat he said yes to for exactly these words or this link"""
    b = book(); return title in (b.get(f"={who.casefold()}"), b.get(f"id{id}") if id else None) or (at(w) or bool(id)) and any(fits(title, x) for x in (who, *names)) or at(w) and not re.search(r"[._]", who) and bool(title) and title == b.get(plain(who))


def no(why, say, kind="failed", **more): return Refused(say, kind, why=why, **more)


def chat(who, id="", names=(), limit=READY, blank=False):
    """open his chat with this person -> (window, the name in its title bar). Nothing is rung or sent"""
    H, S, t0 = hands.now, steps(), time.monotonic(); left = lambda: max(.3, limit - (time.monotonic() - t0)); was = window(); want = known(who, id, names)
    if not was and not H.knows("discord"): raise no("app", "Discord is not installed on the PC. Install it from discord.com and sign in there once.", "not_ready")
    if id or not was: box.now.link(f"discord://-/channels/@me/{id}" if id else "discord://-/channels/@me")
    w = was or until(window, left())
    if not w: raise no("app", "Discord is still starting on the PC. Nothing rings. Say it again in a moment.", "not_ready")
    if not H.focus(w): raise no("front", "Windows did not let me bring Discord to the front. Click on it once, then say it again.")
    old = who_(w["title"]); time.sleep(.5 if was else 2.5)
    if not id and (plain(old) not in want or not at(w)):                                                                                # no link saved: Discord's own "find or start a conversation"
        gone = lambda: no("front", "Another window came to the front, so I stopped. Nothing rings.")
        if not H.press(w, "ctrl+k"): raise gone()
        if H.field("search", 3) != "search": H.press(w, "esc"); raise no("search", f"I could not see that Discord's search opened, so I typed nothing. Give me the link of your chat with {who} once: right-click the chat in Discord, Copy Link.", "bad_input")          # else the name would stand in the open chat, and Enter would send it
        if H.type(w, "@" + re.sub(r"[^\w .'-]+", " ", who)[:40].strip()) != "ok": raise gone()
        time.sleep(.6)
        if H.field("search", 1) != "search" or not H.press(w, "enter"): raise gone()
    elif id and was and plain(old) in want: time.sleep(1.5)                                                              # somebody of the same name was open before: give the right chat time to come
    seen = {"n": "", "at": 0}
    def there():
        """the title names him and has stood still for a moment"""
        x = same(w); n = who_(x["title"]) if x else ""
        if n != seen["n"]: seen.update(n=n, at=time.monotonic())
        return x and plain(n) in want and time.monotonic() - seen["at"] >= S["still"] and x
    x = until(there, min(S["chat"], left())) or same(w)
    if not x: raise no("app", "Discord closed while I was looking. Nothing rings.")
    n = who_(x["title"])
    if plain(n) not in want and not id and plain(n) == plain(old): H.press(x, "esc"); raise no("who", f"I did not find {who} in your Discord. Say the name as Discord shows it, or give me the link of the chat once.", "bad_input", title=n)
    if not n and not blank: raise no("who", f"Discord did not open a chat with {who}. Nothing rings." + (" Is the saved link still right?" if id else ""), title="")
    return x, n


def ring(w, name, video=False, key=""):
    """press call in this chat; before every press it is looked at again that it is still this chat and in front. name = the title as it was checked"""
    H, S = hands.now, steps(); x = same(w); first = H.mic("discord"); on = (lambda: H.button(w, S["end"], "", 1, look=True) or None) if first is None else (lambda: H.mic("discord"))          # no note about the microphone: the red button tells
    def right():
        """still his chat, and Discord is the window in front"""
        y, f = same(w), H.front(); return y if y and f and f["id"] == y["id"] and who_(y["title"]) == name else None
    if not x or who_(x["title"]) != name or not H.focus(x): raise no("front", f"Discord moved away from {name}, so I did not press call.")
    if on(): raise no("busy", "You are in a call or a voice channel on Discord already. Say hang up first.", "bad_input")
    if not (x := right()): raise no("front", f"Discord moved away from {name}, so I did not press call.")
    done = not video and H.press(x, combo(key) or S["call"])
    if not video and not done: raise no("front", "Another window came to the front, or a key was held down. Nothing rings.")
    if done and until(on, S["rings"], .3): return {"say": f"Calling {name} on Discord.", "rings": True}
    y = right()                                                                                                          # the key did nothing that can be seen: the button itself, only if it is still offered (in a call it is not)
    if y and H.button(y, S["startvideo"] if video else S["start"], "", 3, title=y["title"]):
        r = bool(until(on, S["rings"], .3)); return {"say": f"Calling {name} on Discord{', with video' if video else ''}." if r else f"I pressed call for {name} on Discord, but I cannot see that it rings. Look there once.", "rings": r}
    if not y: raise no("front", f"I pressed call for {name}, then Discord moved away. Look there once whether it rings." if done else f"Discord moved away from {name}. Nothing rings.")
    if done and first is None: return {"say": f"I pressed call for {name} on Discord. I cannot see from here whether it rings.", "rings": None}
    raise no("nobutton", f"The chat with {name} is open, but I see no call starting. Press the {'camera' if video else 'phone'} sign at the top once.")


def over():
    """hang up -> what is true now"""
    H = hands.now; w = window()
    if not w: raise no("app", "Discord is not open on the PC.", "bad_input")
    if H.mic("discord") is False: return {"say": "There is no call on Discord right now.", "over": True}
    if not H.button(w, steps()["end"]): raise no("nobutton", "I did not find the red button in Discord. It is at the bottom left: press it once.")
    quiet = H.mic("discord") is None or until(lambda: H.mic("discord") is False, 2.5); return {"say": "Hung up." if quiet else "I pressed hang up, but Discord still holds the microphone. Look there once.", "over": bool(quiet)}


def hand(g):
    """the question of the CALLS team's script -> its answer: {job, url, find, expect, anyway, keys: {call}} -> {ok, state, why, title}"""
    job, S = str(g.get("job") or ""), steps(); m = re.fullmatch(r"discord://-/channels/@me/([0-9]{15,22})", str(g.get("url") or "")); find = str(g.get("find") or ""); E = [str(x)[:60] for x in (g.get("expect") or []) if x][:4]; bad = {"ok": False, "why": "address", "title": ""}
    if job not in ("call", "video", "open", "hangup", "answer", "decline", "mute", "deafen") or g.get("url") and not m or find and not re.fullmatch(r"[\w.# -]{2,40}", find, re.ASCII): return bad
    title = ""
    try:
        if job == "hangup": over(); return {"ok": True, "state": "over", "title": ""}
        if job in ("answer", "decline", "mute", "deafen"):
            w = window()
            if not w: return {**bad, "why": "app"}
            if job in ("answer", "decline") and hands.now.focus(w) and hands.now.field("", 1) in ("draft", "?"): return {**bad, "why": "draft"}          # Ctrl+Enter would send a half written message, Esc would drop it
            if not hands.now.focus(w) or not hands.now.press(w, S[job]): return {**bad, "why": "front"}
            return {"ok": True, "state": "pressed", "title": ""}
        if not m and not find: return bad
        w, title = chat(find or (E[0] if E else ""), m[1] if m else "", E, 25 if not window() else 15, g.get("anyway") is True and bool(m)); right = any(fits(title, x) for x in (*E, find) if x)
        if job == "open": return {"ok": True, "state": "open", "title": title}
        if not right and not (g.get("anyway") is True and m and not title): return {**bad, "why": "who", "title": title}
        if not m and not at(w): return {**bad, "why": "search", "title": title}                                          # a group or a voice channel of the same name: only his link can tell
        r = ring(w, title, job == "video", (g.get("keys") or {}).get("call")); return {"ok": True, "state": "rings" if r["rings"] else "pressed", "title": title}
    except Refused as e: return {"ok": False, "why": e.more.get("why") or "failed", "title": str(e.more.get("title", title))}
