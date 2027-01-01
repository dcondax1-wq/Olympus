"""What he says to the Windows PC that is not about a file: call somebody on Discord, hang up, music, sound, windows side by side, to the front, down, closed the normal way, type this, a picture of
the screen, lock it, his desk, what slows it, search a site, copy an answer over, and bring JARVIS there up to date. The calls of Windows: hands.py. Discord: dial.py.

Every job is a named tool with checked inputs. What could do harm in somebody else's hands (a call, letters, the clipboard, a closed window, the lock, an update) runs only on his own sentence, never
inside a plan an AI made (mine()). NinjaTrader, the bot, Python and every console are left where they are, by whatever name."""
import pathlib, re, time, urllib.parse
from .. import store, tools, tools_mac as M
from ..tools import Refused, call, tool
from . import box, dial, hands, off

G, T = "Mac and Olympus", {"type": "string", "maxLength": 200}; BOT = "NinjaTrader and the bot stay yours. I do not open, close, move or change them."
APP = {"chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox", "brave": "Brave", "opera": "Opera", "code": "VS Code", "explorer": "File Explorer", "ms-teams": "Teams", "discord": "Discord", "discordptb": "Discord", "discordcanary": "Discord", "spotify": "Spotify", "obs64": "OBS", "winword": "Word", "excel": "Excel", "powerpnt": "PowerPoint", "onenote": "OneNote", "outlook": "Outlook", "olk": "Outlook", "claude": "Claude", "obsidian": "Obsidian", "tradingview": "TradingView", "notepad": "Notepad", "whatsapp": "WhatsApp", "whatsapp.root": "WhatsApp", "telegram": "Telegram", "slack": "Slack", "zoom": "Zoom", "steam": "Steam", "steamwebhelper": "Steam", "vlc": "VLC", "mspaint": "Paint", "calculatorapp": "Calculator", "epicgameslauncher": "Epic Games"}
ALSO = {"browser": ("chrome", "msedge", "firefox", "brave", "opera"), "google chrome": ("chrome",), "google": ("chrome",), "edge": ("msedge",), "microsoft edge": ("msedge",), "explorer": ("explorer",), "files": ("explorer",), "my files": ("explorer",), "folder": ("explorer",), "vs code": ("code",), "vscode": ("code",), "powerpoint": ("powerpnt",), "teams": ("ms-teams",)}
WEB = ("chrome", "msedge", "firefox", "brave", "opera")
def here(): from ..tools_win import here as h; return h()
def mine(ctx):
    """his own sentence or his own tap, not a step an AI planned"""
    if ctx["mission"]: raise Refused("That one only when you ask me yourself.", "denied")
def stem(w): return re.sub(r"\.exe$", "", w["exe"], flags=re.I).lower()
def name(w): return w["title"] if stem(w) == "applicationframehost" else APP.get(stem(w)) or re.sub(r"\.exe$", "", w["exe"], flags=re.I).replace("_", " ").strip().capitalize()
def join(L): return ", ".join(L[:-1]) + " and " + L[-1] if len(L) > 1 else "".join(L)
def flat(s): return " ".join(re.findall(r"[a-z0-9]+", s.lower()))
def bare(w): return re.sub(r"^(?:my|the|that|this) | (?:window|app|program)$", "", " ".join(w.split()).strip(" .\"'"), flags=re.I).strip()
def bot(words):
    if off.PROGRAM.search(words) or hands.LEAVE.search(words): raise Refused(BOT, "denied")
def shown(): return [w for w in hands.now.windows() if not hands.leave(w)]
def find(words, L=None, titles=True):
    """his word for a window -> the window, the one he used last first, or None"""
    bot(words); L = shown() if L is None else L; w = flat(bare(words)); E = ALSO.get(bare(words).lower(), ())
    if not w: return None
    return next((x for x in L if stem(x) in E), None) or next((x for x in L if flat(name(x)) == w or flat(stem(x)) == w), None) or next((x for x in L if len(w) > 2 and re.search(rf"\b{re.escape(w)}\b", flat(name(x)))), None) or (next((x for x in L if len(w) > 2 and re.search(rf"\b{re.escape(w)}\b", flat(x["title"]))), None) if titles else None)
def need(words, L=None):
    x = find(words, L)
    if not x: raise Refused(f"{bare(words)[:1].upper() + bare(words)[1:]} has no open window on the PC.", "bad_input")
    return x
def last(L=None):
    """the window he worked in: the first one that is not the page he talks to me in"""
    L = shown() if L is None else L; return next((w for w in L if not w["min"] and not hands.jarvis(w)), None)


# ------------------------------------------------------------------ calls
WHO = {"type": "string", "maxLength": 60}; ID = {"type": "string", "maxLength": 24}; NAMES = {"type": "array"}
def number(id):
    n = (re.search(r"(?:channels/@me/|^)(\d{5,22})/?$", id.strip()) or [None, ""])[1]
    if id.strip() and not n: raise Refused("That is not the link of a Discord chat. In Discord: right-click the chat, Copy Link.", "bad_input")
    return n
ASKED = {"type": "integer"}          # when the question was put: every question is a new one (a no does not close it for good), and a yes counts for ten minutes
def stamp(): return int(time.time() * 1000)
def still(at):
    if not -60e3 < stamp() - at < 600e3: raise Refused("That question is too old. Say it again.", "failed")
def whom(who, id=""):
    """a name, not "him": that would be somebody else tomorrow"""
    if not id and re.fullmatch(r"him|her|them|he|she|they|me|us|you|it|(?:some|any|every)(?:body|one)|(?:the|a|an) [\w ]+|friend|buddy|client|customer|boss|", who, re.I): raise Refused("Who is that on Discord? Say the name.", "which", slot="who", choices=[])
def other(names): return [str(x)[:60] for x in names[:12] if isinstance(x, str)]
@tool("pc_call", "Call somebody on Discord from the Windows PC", G, "write", {"who": WHO, "id": {"type": "string", "maxLength": 120}, "names": NAMES, "video": {"type": "boolean"}}, ready=here, need=["who"])
def pc_call(ctx, who, id="", names=(), video=False):
    """he chooses once whether a key is pressed for him (pc_call_press); until then, and after a no, only the chat opens"""
    mine(ctx); who = re.sub(r"^@", "", bare(who)); n = number(id); whom(who, n); press = store.meta("pc_call_press")
    if press is None and (q := store.find("approval", limit=1, tool="pc_call_yes")) and q[0]["status"] == "no" and q[0]["args"].get("sure"): press = False; store.meta("pc_call_press", False)          # his no to the first question: from then on only the chat opens
    if hands.now.mic("discord") is True: raise Refused("You are in a call or a voice channel on Discord already. Say hang up first.", "bad_input")
    w, title = dial.chat(who, n, other(names)); sure = dial.sure(w, title, who, n, other(names))
    if press is False: return {"say": f"The chat with {title} is open. Press the phone at the top." if sure else f"Discord shows {title}. If that is {who}, press the phone at the top.", "rings": False}
    if sure and press: return dial.ring(w, title, video)
    r = call("pc_call_yes", {"who": who, "id": n, "title": title, "video": video, "sure": sure, "at": stamp()}, ctx["agent"]); q = f"The chat with {title} is open." if sure else f"Discord shows {title}. Is that {who}?"
    return {**r, "say": f"{q} Yes rings." if press else f"{q} Shall I press call for you, now and from then on, although Discord warns about automated accounts? No means I only open the chat."}
@tool("pc_call_yes", "Press call in the chat Discord shows now, and remember the name", G, "ask", {"who": WHO, "id": ID, "title": {"type": "string", "maxLength": 200}, "video": {"type": "boolean"}, "sure": {"type": "boolean"}, "at": ASKED}, ready=here, need=["who", "title", "at"])
def pc_call_yes(ctx, who, title, at, id="", video=False, sure=False):
    mine(ctx); still(at); store.meta("pc_call_press", True); w = dial.window()
    if not w or dial.who_(w["title"]) != title: raise Refused(f"Discord no longer shows {title}, so I did not ring. Say it again.", "failed")
    dial.learn(who, id, title); return dial.ring(w, title, video)
@tool("pc_call_press", "Discord on the Windows PC: press the call button for him, or only open the chat", G, "write", {"on": {"type": "boolean"}}, ready=here, need=["on"])
def pc_call_press(ctx, on): mine(ctx); store.meta("pc_call_press", on); return {"say": "I press call in Discord when you name somebody." if on else "I only open the chat. You press the phone."}
@tool("pc_hangup", "Hang up the Discord call on the Windows PC", G, "write", {}, ready=here)
def pc_hangup(ctx): mine(ctx); return dial.over()
@tool("pc_message", "Open somebody's Discord chat on the Windows PC and put his words in the box; Enter stays his", G, "write", {"who": WHO, "text": {"type": "string", "maxLength": 1500}, "id": {"type": "string", "maxLength": 120}, "names": NAMES}, ready=here, need=["who", "text"])
def pc_message(ctx, who, text, id="", names=()):
    mine(ctx); who = re.sub(r"^@", "", bare(who)); n = number(id); whom(who, n); w, title = dial.chat(who, n, other(names)); sure = dial.sure(w, title, who, n, other(names))
    if not sure: raise Refused(f"Discord shows {title}, and I am not sure that is {who}. I typed nothing.", "bad_input")
    if hands.now.type(w, text) != "ok": raise Refused("Another window came to the front, so I stopped typing.", "failed")
    return {"say": f"It stands in the chat with {title}. Press Enter to send it."}


# ------------------------------------------------------------------ sound and music
@tool("pc_volume", "Set the sound of the Windows PC: a number, louder, quieter, off or on", G, "write", {"to": {"type": "integer", "minimum": 0, "maximum": 100}, "way": {"type": "string", "enum": ["up", "down", "mute", "unmute", "now"]}}, ready=here)
def pc_volume(ctx, to=None, way="now"):
    H = hands.now; was = H.volume()
    if not was: raise Refused("Windows shows me no speaker that is on.", "failed")
    if to is None and way in ("up", "down"): to = max(0, min(100, was[0] + (12 if way == "up" else -12)))
    v = H.volume(to, False if way == "unmute" or to else True if way == "mute" else None) or was
    if to is not None and abs(v[0] - to) > 2 or way in ("mute", "unmute") and v[1] != (way == "mute"): raise Refused(f"The speaker did not take that. It is still at {v[0]} percent{', silent' if v[1] else ''}.", "failed")
    return {"say": "The PC is silent." if v[1] else f"The PC is at {v[0]} percent.", "level": v[0], "muted": v[1]}
def song():
    """what the open player says in its title bar: (program, title) or None"""
    for w in hands.now.windows():
        if stem(w) == "spotify" and not re.fullmatch(r"spotify(?: (?:free|premium|family|duo|student))?", w["title"], re.I): return "Spotify", w["title"]
        if stem(w) in WEB and (m := re.match(r"(?:\(\d+\) )?(.+?) - YouTube(?: Music)?\b", w["title"])): return "YouTube", m[1]
@tool("pc_music", "Steer the music or video on the Windows PC: play or pause, next, back, or play something by name", G, "write", {"do": {"type": "string", "enum": ["pause", "play", "next", "back", "now", "find"]}, "what": T}, ready=here, need=["do"])
def pc_music(ctx, do, what=""):
    H = hands.now; was = song()
    if do == "now": return {"say": f"{was[1]}, on {was[0]}." if was else "I see no song in Spotify or YouTube on the PC right now."}
    if do == "find": return play(bare(what))
    if do in ("pause", "play"):
        if do == "pause" and not was and any(stem(w) == "spotify" for w in H.windows()): return {"say": "Spotify is not playing anything."}
        if do == "play" and was and was[0] == "Spotify": return {"say": f"It is playing: {was[1]}."}
    if not H.media({"pause": "toggle", "play": "toggle"}.get(do, do)): raise Refused("Windows did not take the key. Is the screen locked?", "failed")
    if do in ("next", "back"): x = dial.until(lambda: (s := song()) and s != was and s, 2.5); return {"say": f"{x[1]}." if x else "Next song." if do == "next" else "The one before."}
    return {"say": "Paused." if do == "pause" else "Playing."}
def play(what):
    H = hands.now
    if not what: raise Refused("Play what?", "which", slot="what", choices=[])
    q = urllib.parse.quote(what[:100], safe="")
    if not H.knows("spotify"): M.browse(f"https://music.youtube.com/search?q={q}"); return {"say": f"Spotify is not on the PC, so YouTube Music shows {what} there. Press the first one."}
    was = song(); box.now.link(f"spotify:search:{q}"); w = dial.until(lambda: next((x for x in H.windows() if stem(x) == "spotify"), None), 9)
    if w and H.button(w, ["Play *"], what, 5): x = dial.until(lambda: (s := song()) and s != was and s, 3); return {"say": f"Playing {x[1]}." if x else f"I pressed play on {what}."}
    return {"say": f"Spotify shows {what} on the PC. Press play on the first one."}


# ------------------------------------------------------------------ windows
def remember(L): store.meta("pc_windows_were", {"at": time.time(), "L": [{k: w[k] for k in ("id", "exe", "title", "x", "y", "w", "h", "min", "max")} for w in L]})
def halves(n, s): k = s["w"] // n; return [(s["x"] + i * k, s["y"], k if i < n - 1 else s["w"] - k * (n - 1), s["h"]) for i in range(n)]
def screen(w):
    S = hands.now.screens(); cx, cy = w["x"] + w["w"] // 2, w["y"] + w["h"] // 2
    if not S: raise Refused("Windows showed me no screen. Is the PC locked?", "failed")
    return next((s for s in S if s["x"] <= cx < s["x"] + s["w"] and s["y"] <= cy < s["y"] + s["h"]), None) or next((s for s in S if s["main"]), S[0])
def opened(words, ctx):
    """its window, or the app is started and waited for a moment"""
    if x := find(words): return x
    from ..tools_win import pc_open
    pc_open(ctx, bare(words)); x = dial.until(lambda: find(words), 8, .4)
    if not x: raise Refused(f"{bare(words)} is starting. Say it again when it is open.", "not_ready")
    return x
@tool("pc_side", "Put two or three programs side by side on the Windows PC, the first one left", G, "write", {"a": T, "b": T, "c": T}, ready=here)
def pc_side(ctx, a="", b="", c=""):
    W = shown(); [bot(x) for x in (a, b, c)]; remember(W)
    if a and b: L = [opened(x, ctx) for x in (a, b, c) if x]
    else: L = [w for w in W if not w["min"] and not hands.jarvis(w)][:2]
    if len({w["id"] for w in L}) < 2: raise Refused("I need two open windows for that.", "bad_input")
    H = hands.now; s = screen(L[0]); ok = [H.place(w, *r) for w, r in zip(L, halves(len(L), s))]
    for w in reversed(L): H.focus(w, .6)
    if not all(ok): raise Refused(f"Windows would not move {name(L[ok.index(False)])}.", "failed")
    return {"say": f"{name(L[0])} left, {name(L[-1])} right" + (f", {name(L[1])} in the middle." if len(L) > 2 else "."), "windows": [name(w) for w in L]}
HOW = {"left": "left", "right": "right", "full": "full", "down": "down", "front": "front", "other": "other"}
@tool("pc_window", "One window on the Windows PC: to the front, left or right half, full, down, or on the other screen", G, "write", {"what": T, "how": {"type": "string", "enum": list(HOW)}}, ready=here, need=["how"])
def pc_window(ctx, how, what=""):
    H = hands.now; W = shown(); it = not what or re.fullmatch(r"it|this|that|that one|window", bare(what), re.I); w = last(W) if it else need(what, W) if how != "front" else find(what, W) or opened(what, ctx); remember(W)
    if not w: raise Refused("I see no open window on the PC.", "bad_input")
    n = name(w); bad = lambda ok: ok or (_ for _ in ()).throw(Refused(f"Windows would not do that with {n}.", "failed"))
    if how == "down": bad(H.show(w, "min")); return {"say": f"{n} is down."}
    if how == "front": bad(H.focus(w)); return {"say": f"{n} is in front."}
    if how == "full": bad(H.show(w, "max")); H.focus(w, .6); return {"say": f"{n} fills the screen."}
    if how == "other":
        S = H.screens()
        if len(S) < 2: raise Refused("This PC has one screen.", "bad_input")
        s = S[(S.index(screen(w)) + 1) % len(S)]; bad(H.place(w, s["x"] + s["w"] // 10, s["y"] + s["h"] // 10, s["w"] * 8 // 10, s["h"] * 8 // 10)); return {"say": f"{n} is on the other screen."}
    bad(H.place(w, *halves(2, screen(w))[how == "right"])); H.focus(w, .6); return {"say": f"{n} is on the {how}."}
@tool("pc_windows", "All windows on the Windows PC: what is open, all down, or back where they were", G, "write", {"do": {"type": "string", "enum": ["list", "down", "back"]}}, ready=here, need=["do"])
def pc_windows(ctx, do):
    H = hands.now; W = shown()
    if do == "list":
        A = H.windows(); N = list(dict.fromkeys(name(w) if not re.match("ninjatrader", w["exe"], re.I) else "NinjaTrader" for w in A if not hands.PROGRAMS.match(stem(w)) or re.match("ninjatrader", w["exe"], re.I)))
        return {"say": f"{join(N[:6])}{' and more' if len(N) > 6 else ''} {'are' if len(N) > 1 else 'is'} open on the PC." if N else "No window is open on the PC.", "detail": "\n".join(f"{name(w)}: {w['title'][:80]}" + (" (down)" if w["min"] else "") for w in W[:20]), "items": [{"kind": "program", "title": n} for n in N[:12]]}
    if do == "down": remember(W); n = sum(H.show(w, "min") for w in W if not w["min"]); return {"say": f"{'Everything is' if n else 'Nothing was up, all is'} down. NinjaTrader and the bot stay as they are." if any(hands.leave(w) for w in H.windows()) else "Everything is down."}
    x = store.meta("pc_windows_were") or {}; N = {w["id"]: w for w in W}; n = 0
    if not x or time.time() - x["at"] > 6 * 3600: raise Refused("I have not moved a window lately.", "bad_input")
    for o in reversed(x["L"]):
        w = N.get(o["id"])
        if not w or w["exe"] != o["exe"]: continue
        if o["min"]: n += H.show(w, "min"); continue
        if o["max"]: n += H.show(w, "max"); continue
        n += H.place(w, o["x"], o["y"], o["w"], o["h"], back=True)
    store.meta("pc_windows_were", None); return {"say": "The windows are back where they were." if n else "Those windows are closed by now.", "undid": True}
def kin(w): return [x for x in shown() if stem(x) == stem(w) and (stem(w) != "applicationframehost" or name(x) == name(w))]          # the apps of the Windows store all run under one program
IT = re.compile(r"(?:it|this|that|this one|that one)(?: window| app| program)?", re.I)
@tool("pc_close", "Close a program on the Windows PC the normal way: it still asks about unsaved work", G, "write", {"what": T}, ready=here, need=["what"])
def pc_close(ctx, what):
    mine(ctx); it = bool(IT.fullmatch(what.strip())); w = last() if it else find(what, titles=False)
    if not w: raise Refused("I see no open window on the PC." if it else f"{bare(what)[:1].upper() + bare(what)[1:]} has no open window on the PC.", "bad_input")
    L = kin(w); n = name(w)
    if stem(w) in WEB and any(hands.jarvis(x) for x in L): raise Refused(f"I live in {n} right now, so I leave it open.", "denied")
    if len(L) > 1 or it: r = call("pc_close_all", {"what": n, "count": len(L), "at": stamp()}, ctx["agent"]); return {**r, "say": f"{n} has {len(L)} windows open. Close them all?" if len(L) > 1 else f"Close {n}?"}          # "close it": he hears first what I take for "it"
    return shut(L, n)
@tool("pc_close_all", "Close every window of this program the normal way", G, "ask", {"what": T, "count": {"type": "integer", "minimum": 1, "maximum": 200}, "at": ASKED}, ready=here, need=["what", "count", "at"])
def pc_close_all(ctx, what, count, at):
    mine(ctx); still(at); w = find(what, titles=False)
    if not w: return {"say": f"{what} is closed already."}
    return shut(kin(w)[:count], name(w))
def shut(L, n):
    H = hands.now; [H.close(w) for w in L]; gone = dial.until(lambda: not [x for x in H.windows() if any(x["id"] == w["id"] for w in L)], 3)
    return {"say": f"{n} is closed." if gone else f"{n} is still open. It probably asks about unsaved work: that answer is yours."}


# ------------------------------------------------------------------ letters, the clipboard, a picture, the lock
@tool("pc_type", "Put his own words into the window he worked in on the Windows PC; he sees where first, Enter stays his", G, "write", {"text": {"type": "string", "maxLength": 1500}, "into": T}, ready=here, need=["text"])
def pc_type(ctx, text, into=""):
    mine(ctx); W = shown(); A = hands.now.windows(); w = need(into, W) if into else last(W); up = next((x for x in A if not x["min"] and not hands.jarvis(x)), None)
    if not w: raise Refused("I see no window to type into.", "bad_input")
    if not into and up and hands.leave(up): raise Refused(f"{name(up)} is in front, and I never type there. Say where: type that in Notepad.", "denied")
    if hands.shut(w): raise Refused(f"I do not type into {name(w)} there. That one stays with your hands.", "denied")
    words = " ".join(store.clean(text).split())
    if not words: raise Refused("Type what?", "which", slot="text", choices=[])
    r = call("pc_type_go", {"text": words, "window": w["id"], "exe": w["exe"], "title": w["title"][:200], "at": stamp()}, ctx["agent"]); t = w["title"][:50]
    return {**r, "say": f"Type \"{words[:120]}{'...' if len(words) > 120 else ''}\" into {name(w)}{f' ({t})' if flat(t) != flat(name(w)) else ''}?", "detail": words}
@tool("pc_type_go", "Type these words into this window, without Enter", G, "ask", {"text": {"type": "string", "maxLength": 1500}, "window": {"type": "integer"}, "exe": T, "title": T, "at": ASKED}, ready=here, need=["text", "window", "exe", "at"])
def pc_type_go(ctx, text, window, exe, at, title=""):
    mine(ctx); still(at); H = hands.now; w = next((x for x in shown() if x["id"] == window and x["exe"] == exe), None)
    if not w or hands.shut(w): raise Refused("That window is gone or shows something else now. I typed nothing.", "failed")
    if title and stem(w) in (*WEB, "discord", "discordptb", "discordcanary") and re.sub(r"^\W*\(\d+\+?\)\s*", "", w["title"])[:150] != re.sub(r"^\W*\(\d+\+?\)\s*", "", title)[:150]: raise Refused("Another page is open in that window now. I typed nothing.", "failed")          # a chat with somebody else
    if not H.focus(w): raise Refused(f"Windows did not let me bring {name(w)} to the front. Click into it once, then say it again.", "failed")
    time.sleep(.25); f = H.field("", 2)
    if f == "none" or f == "?" and stem(w) in WEB: raise Refused(f"I see no cursor in a text field of {name(w)}. Click where it should go, then say it again.", "bad_input")          # letters beside a field are commands to many pages
    r = H.type(w, text)
    if r != "ok": raise Refused("Another window came to the front, so I stopped typing." if r == "moved" else "Windows did not take the letters.", "failed")
    return {"say": f"Typed in {name(w)}. Enter is yours to press."}
@tool("pc_copy", "Put words on the clipboard of the Windows PC, ready to paste", G, "write", {"text": {"type": "string", "maxLength": 100_000}}, ready=here, need=["text"])
def pc_copy(ctx, text):
    mine(ctx)
    if not hands.now.copy(store.clean(text)): raise Refused("Another program holds the clipboard. Try again.", "failed")
    return {"say": "It is on the PC's clipboard. Ctrl and V puts it where you want."}
@tool("pc_shot", "Take a picture of the PC's screen and keep it there", G, "write", {}, ready=here)
def pc_shot(ctx):
    mine(ctx); import shutil
    from ..mac import ears
    f = ears.shoot(True); M.notify("JARVIS took a picture of your screen", "It stays on this PC."); to = f
    try:
        d = M.inside(str(box.now.place("pictures"))) / "Screenshots"; d.mkdir(exist_ok=True); to = M.inside(str(d / f"Screen {time.strftime('%Y-%m-%d %H.%M.%S')}.jpg"), new=True)
        if to.exists(): to = f
        else: shutil.copyfile(f, to); f.unlink()
    except (Refused, OSError): to = f                                                                                       # he has not opened Pictures to me: it stays in Olympus' own folder
    from ..tools_win import keep
    keep([to]); return {"say": f"Got it. {'It is in Pictures, Screenshots.' if to != f else 'It is saved on the PC.'}", "path": str(to), "items": [{"kind": "file", "title": to.name, "name": to.name, "path": str(to), "folder": to.parent.name}]}
@tool("pc_lock", "Lock the Windows PC; what runs goes on running", G, "write", {}, ready=here)
def pc_lock(ctx):
    mine(ctx)
    if not hands.now.lock(): raise Refused("Windows did not lock. Press the Windows key and L.", "failed")
    return {"say": "The PC is locked. The bot goes on."}


# ------------------------------------------------------------------ his desk, a search, what is slow
DESKS = {"trading": (("renaissance/trading.html", "nq/"), "TradingView"), "work": (("renaissance/agency.html", "renaissance/today.html"), ""), "planning": (("renaissance/planner.html", "renaissance/today.html"), "")}
@tool("pc_desk", "Set up his desk on the Windows PC: his own pages for trading, work or planning, and nothing else", G, "write", {"name": {"type": "string", "enum": list(DESKS)}}, ready=here, need=["name"])
def pc_desk(ctx, name):
    P, app = DESKS[name]; [M.browse(f"{M.BASE}/{p}") for p in P]; more = ""
    if app and (n := next((a for a in M.keep("apps", 300, M.apps) if a.lower() == app.lower()), None)): M.app_open(ctx, n); more = f" and {n}"
    return {"say": f"Your {name} pages{more} are open on the PC." + (" Trading itself stays as it is." if name == "trading" else "")}
SITES = {"youtube": ("YouTube", "https://www.youtube.com/results?search_query="), "google": ("Google", "https://www.google.com/search?q="), "google maps": ("Google Maps", "https://www.google.com/maps/search/"), "maps": ("Google Maps", "https://www.google.com/maps/search/"), "amazon": ("Amazon", "https://www.amazon.com/s?k="), "reddit": ("Reddit", "https://www.reddit.com/search/?q="), "wikipedia": ("Wikipedia", "https://en.wikipedia.org/w/index.php?search="), "tiktok": ("TikTok", "https://www.tiktok.com/search?q="), "github": ("GitHub", "https://github.com/search?q="), "ebay": ("eBay", "https://www.ebay.com/sch/i.html?_nkw=")}
@tool("pc_search", "Search a well-known site in the browser of the Windows PC", G, "write", {"q": T, "site": {"type": "string", "enum": list(SITES)}}, ready=here, need=["q"])
def pc_search(ctx, q, site="google"): mine(ctx); n, u = SITES[site]; M.browse(u + urllib.parse.quote(" ".join(q.split()), safe="")); return {"say": f"{n} shows {q} on the PC."}
@tool("pc_slow", "What slows the Windows PC down right now, and the one thing to do", G, "read", {}, ready=here)
def pc_slow(ctx):
    from .. import tools_win as W
    f = W.facts(); E = W.eaters(); B = [(W.APP.get(re.sub(r"\.exe$", "", n, flags=re.I).lower()) or ("NinjaTrader" if re.match("ninjatrader", n, re.I) else "Python (the bot or JARVIS)" if re.match("pythonw?", n, re.I) else re.sub(r"\.exe$", "", n, flags=re.I)), p) for n, p in hands.now.busiest()]; cpu = M.cpu() or 0; low = [d for d in f["disks"] if d[1] < max(10e9, .07 * d[2])]; L = []
    if cpu >= 70 and B: L.append(f"The processor is {cpu} percent busy, most of it {B[0][0]}")
    if f["used"] >= 80: top = next((e for e in E if e[2]), None); L.append(f"Memory is {f['used']} percent full" + (f". {top[0]} takes {W.size(top[1])}: close what you do not need there" if top else ""))
    if low: L.append(f"{low[0][0]} has only {W.size(low[0][1])} left")
    if f["restart"]: L.append("Windows waits for a restart. Do that after the market")
    elif f["up"] > 10 * 86400 and L: L.append(f"It has been on for {W.days(f['up'])}, a restart after the market helps")
    return {"say": ". ".join(L) + "." if L else f"Nothing slows it right now: processor {cpu} percent, memory {f['used']} percent.", "detail": "\n".join([f"Processor: {cpu} percent", *(f"  {n}: {p} percent" for n, p in B[:4] if p), f"Memory: {f['used']} percent", *(f"  {n}: {W.size(b)}" for n, b, _ in E[:5]), *(f"Disk {d.rstrip(':')}: {W.size(a)} free" for d, a, _ in f["disks"])]), "facts": f}


# ------------------------------------------------------------------ his words
X = r"(?P<{}>[\w][\w .&'+-]{{0,40}}?)"; a_, b_, c_ = X.format("a"), X.format("b"), X.format("c"); SND = r"(?:the |my )?(?:volume|sound|audio)"; MUS = r"(?:the |my |this )?(?:music|song|songs|track|tune|playlist|video|spotify|youtube|player)"; PUT = r"(?:put|have|place|move|snap|open|set|show)(?: me)?"
SAID = [(re.compile(rf"^(?:{p})$", re.I), t, k, home) for p, t, k, home in (          # home: understood at the PC itself without "on my PC". 2 = only when that window or app is really there
    (r"(?:voice ?|video ?)?call (?P<who>.+?) (?:on|in|over|via|with|through|using) discord|discord[ -]call (?P<who2>.+)|(?:start|make) (?:a |an )?(?P<video>video )?(?:discord )?call (?:with|to) (?P<who3>.+?)(?: (?:on|over|via) discord)|ring (?P<who4>.+?) on discord", "pc_call", {}, 1),
    (r"(?:(?P<video>video ?)|voice ?)?(?:call|ring|dial) (?P<who>(?!in\b|it\b|off\b|up\b|back\b|a\b|an\b|me\b|this\b|that\b|my (?:mom|dad|boss|bank|doctor)\b)[\w@][\w .'#-]{1,40})", "pc_call", {}, 0),
    (r"hang ?up(?: (?:the (?:call|phone)|on (?:him|her|them)|discord|now|it))?|(?:end|leave|drop|disconnect(?: from)?) (?:the |this |my )?discord(?: call)?|(?:end|leave|drop) (?:the |this |my )?call(?: on discord)", "pc_hangup", {}, 1),
    (r"(?:you (?:can|may) )?press (?:the )?call(?: key| button)?(?: (?:on|in) discord)?(?: for me| yourself)?", "pc_call_press", {"on": True}, 1), (r"(?:only|just) open (?:the |my )?(?:discord )?chats?(?: on discord)?|(?:do not|don'?t) press (?:the )?call(?: key| button)?(?: .*)?", "pc_call_press", {"on": False}, 1),
    (r"(?:message|text|write|dm|tell) (?P<who>[\w@][\w .#-]{1,40}?) on discord(?: that| saying|:|,)? (?P<text>.+)|(?:dm) (?P<who2>[\w@][\w.#-]{1,40}) (?P<text2>.+)", "pc_message", {}, 1),
    # sound
    (rf"(?:set |turn |put |make )?{SND}(?: (?:up|down))?(?: (?:to|at|on))? (?P<to>\d{{1,3}})(?: ?%| percent)?|(?:turn|put|set) it (?:(?:up |down )?to|at) (?P<to2>\d{{1,3}})(?: ?%| percent)", "pc_volume", {}, 1),
    (rf"(?:turn |put |crank |pump )?(?:{SND}|{MUS}|it|this|that) (?:up|louder|higher)(?: a (?:bit|little))?|(?:turn|crank|pump) up {SND.replace('|audio', '|audio|music')}|(?:turn|crank|pump) up (?:the )?music|(?:(?:a (?:bit|little)|make it|go) )?louder|(?:raise|increase) {SND}|i can'?t hear (?:it|anything|the (?:music|song|video))|(?:it's |that's )?too quiet", "pc_volume", {"way": "up"}, 1),
    (rf"(?:turn |put )?(?:{SND}|{MUS}|it|this|that) (?:down|lower|quieter|softer)(?: a (?:bit|little))?|turn down (?:{SND}|the music)|(?:(?:a (?:bit|little)|make it|go) )?quieter|(?:lower|decrease|reduce) {SND}|(?:it's |that's )?too loud", "pc_volume", {"way": "down"}, 1),
    (rf"mute(?: (?:it|this|that|everything|{SND}))?|{SND} off|turn (?:off {SND}|{SND} off)|silence(?: it)?", "pc_volume", {"way": "mute"}, 1), (rf"un ?mute(?: (?:it|this|that|everything|{SND}))?|{SND} (?:back )?on|turn (?:on {SND}|{SND} (?:back )?on)", "pc_volume", {"way": "unmute"}, 1),
    (rf"(?:what(?:'s| is)|how (?:loud|high) is) (?:{SND}|it)(?: (?:at|now|on))?", "pc_volume", {"way": "now"}, 0),
    # music
    (rf"(?:pause|stop|halt) (?:{MUS}|it playing)|stop playing(?: music)?", "pc_music", {"do": "pause"}, 1), (r"pause(?: it| that)?|stop it", "pc_music", {"do": "pause"}, 0),
    (rf"(?:resume|continue|unpause|play|start) {MUS}(?: again| back up)?|(?:unpause|resume)(?: it)?", "pc_music", {"do": "play"}, 1), (r"play(?: it)?(?: again)?|press play", "pc_music", {"do": "play"}, 0),
    (rf"(?:skip|next|play the next|go to the next) {MUS}(?: please)?|next (?:one )?(?:song|track)|skip (?:this|that)(?: one| song)?", "pc_music", {"do": "next"}, 1), (r"next(?: one)?|skip(?: it)?", "pc_music", {"do": "next"}, 0),
    (r"(?:previous|last|go back to the last|play the (?:previous|last)) (?:song|track|one)|(?:go )?back a (?:song|track)", "pc_music", {"do": "back"}, 1),
    (r"what(?:'s| is| are we| am i)? (?:playing|listening to)(?: (?:right )?now)?|(?:what|which) (?:song|track|music) is (?:this|that|playing|on)(?: now)?|what(?:'s| is) this song|name (?:this|that) song", "pc_music", {"do": "now"}, 1),
    (r"(?:play|put on|throw on)(?: me)?(?: some| a little| a bit of)? (?P<what>(?!(?:a |the |some |me |with )?(?:games?|chess|trivia|quiz|video|videos|sound|recording|file|(?:\w+ )?(?:briefing|brief|messages?|voicemails?|news|notes|calendar|emails?)|(?:my |the )?(?:to ?do(?: list)?|list|shopping list)|hold|reminders?|timers?|planner|around|out|(?:twenty|20) questions|therapist|(?:angry |difficult |annoyed )?(?:clients?|customers?|interviewer)|pretend|it|that|this|back|dead|along|again|next|previous|last|first|second|third|devil'?s advocate|[\w ]+ with me)\b)[\w$][\w '&$.,!-]{1,80}?)(?: (?:on|in|from|with) spotify)?(?: for me)?", "pc_music", {"do": "find"}, 1),
    # windows
    (rf"{PUT} {a_} (?:on |to |at )?(?:the )?left(?: side| half)? (?:and|with|,)+ (?:put )?{b_} (?:on |to |at )?(?:the )?right(?: side| half)?|{X.format('a2')} (?:on the )?left,? (?:and )?{X.format('b2')} (?:on the )?right", "pc_side", {}, 1),
    (rf"{PUT} {b_} (?:on |to |at )?(?:the )?right(?: side| half)? (?:and|with|,)+ (?:put )?{a_} (?:on |to |at )?(?:the )?left(?: side| half)?", "pc_side", {}, 1),
    (rf"(?:{PUT} )?{a_}(?:,| and| next to| beside) {b_}(?:,? and {c_})? (?:side by side|next to each other|beside each other)|{PUT} {X.format('a2')} (?:next to|beside) {X.format('b2')}|split (?:the |my )?screen (?:between |with )?{X.format('a3')} and {X.format('b3')}", "pc_side", {}, 1),
    (r"(?:put |show |have )?(?:these|them|both|the two|two|my)(?: two)?(?: windows| apps)? (?:side by side|next to each other)|side by side|split (?:the |my )?screen", "pc_side", {}, 1),
    (r"(?:put|move|bring|set) (?:my |the |all )*(?:windows|screens?) back(?: .*)?|undo the windows", "pc_windows", {"do": "back"}, 1),
    (r"(?:minimi[sz]e|hide|put down|put away|clear)(?: away)? (?:everything|all(?: (?:the |my |of )*windows)?|(?:the |my )?windows|(?:the |my )?(?:screen|desktop))|show(?: me)? (?:the |my )?desktop", "pc_windows", {"do": "down"}, 1),
    (r"(?:what|which)(?:'s| is| are|s)? (?:apps?|programs?|windows?|things?)?(?: are| is| do i have)? ?(?:open|running)(?: (?:right )?now)?|(?:show|list)(?: me)? (?:my |the |all )*(?:open )?(?:windows|apps|programs)", "pc_windows", {"do": "list"}, 0), (r"(?:what|which) (?:windows|apps|programs)(?: are| do i have)? (?:open|running)(?: (?:right )?now)?|(?:show|list)(?: me)? (?:my |the |all )*open (?:windows|apps|programs)", "pc_windows", {"do": "list"}, 1),
    (r"(?:maximi[sz]e|full ?screen|blow up)(?: (?P<what>.+?))?|make (?P<what2>.+?) (?:full ?screen|bigger|fill the screen|full)", "pc_window", {"how": "full"}, 2), (r"(?:minimi[sz]e|hide|put down)(?: (?P<what>.+?))?", "pc_window", {"how": "down"}, 2),
    (r"(?:put|move|snap|drag) (?P<what>.+?) (?:on|to) the other (?:screen|monitor|display)", "pc_window", {"how": "other"}, 2), (r"(?:put|move|snap|drag) (?P<what>.+?) (?:on |to |at )?(?:the )?(?P<how>left|right)(?: side| half)?(?: of the screen)?", "pc_window", {}, 2),
    (r"(?:bring|pull) (?:up )?(?P<what>.+?) (?:to the front|up front|forward|up)|(?:switch|jump|flip|tab)(?: over| back)? to (?P<what2>.+)|focus(?: on)? (?P<what3>(?!(?:my |the )?(?:mail|email|calendar|settings|weather|clock)\b).+)|go (?:back )?to (?P<what4>(?!(?:my |the )?(?:mail|email|calendar|settings|weather|clock)\b).+)", "pc_window", {"how": "front"}, 2),
    (r"(?:close|quit|exit|shut) (?:down |out of )?(?P<what>(?!(?:it|this|that|everything|all|tab|the tab|my eyes)$)[\w .+'-]{2,40})|get rid of (?P<what2>\w[\w .+-]{1,30}) window", "pc_close", {}, 2),
    # letters, copy, picture, lock
    (r"type (?P<text>(?!of\b|up\b|what i say|everything).+?) (?:in|into|on|to) (?P<into>(?:my |the )?[\w .&'-]{2,30})", "pc_type", {}, 2), (r"type (?!of\b|up\b|what i say|everything i say|(?:this |it |that )?up\b|faster|slower|(?:me |us )?(?:an?|the|my) (?:email|mail|letter|message|text|note|reply|answer|post)\b)(?:this:? |out:? |the words? |in )?(?P<text>.+)", "pc_type", {}, 1),
    (r"(?:take|grab|get|make|snap)(?: me)? (?:a |another )?(?:screen ?shot|picture of (?:my |the )?screen|screen grab)(?: of (?:it|this|that|my screen|the screen))?|screen ?shot(?: (?:it|this|that|please))?", "pc_shot", {}, 1),
    (r"lock(?: (?:it|up|(?:my |the |this )?(?:computer|screen|windows|machine)))?(?: up| down)?", "pc_lock", {}, 0), (r"lock (?:my |the |this )?(?:computer|screen|windows|machine)", "pc_lock", {}, 1),
    # desk, search, slow, update
    (r"(?:set ?up|prepare|get|make|open|build|bring up)(?: me)?(?: my| the| a)? (?P<name>trading|work|planning) (?:desk|set ?up|screens?|layout|station|pages)(?: ready| up)?|(?:set (?:me |things |everything |my desk |the desk )?up(?: my desk| the desk| everything)?|get (?:me |everything |my desk )?ready|prepare(?: my desk)?) (?:for |to )(?:my )?(?P<name2>trading|trade|work|planning|plan)", "pc_desk", {}, 1),
    (rf"(?:search|check|look on|look up on|go on|open) (?P<site>{'|'.join(SITES)}) (?:for|and (?:search|look)(?: up| for)*|and find) (?P<q>.+)|(?:search(?: for)?|look up|find|pull up) (?P<q2>.+) on (?P<site2>{'|'.join(SITES)})", "pc_search", {}, 1), (r"(?:google|search(?: the web| the internet| online)? for|look up) (?P<q>.+)", "pc_search", {"site": "google"}, 0),
    (r"(?:what(?:'s| is|s)?|who(?:'s| is)?) (?:slowing|making|dragging|bogging)(?: it| this| everything)?(?: (?:down|so |run |feel )*(?:slow|down|lag|laggy|slowly)?)?(?: (?:right )?now| down)?|why(?:'s| is| am)? (?:it |this |everything |so )*(?:running |being |getting )?(?:so )?(?:slow|laggy|lagging|freezing|sluggish)(?: today| now| again)?|what(?:'s| is) (?:eating|using|hogging) (?:all )?(?:my |the )?(?:cpu|processor)", "pc_slow", {}, 0), (r"(?:what(?:'s| is|s)?) (?:eating|using|hogging) (?:all )?(?:my |the )?(?:cpu|processor)", "pc_slow", {}, 1),
    (r"(?:keep|always keep) (?:yourself|jarvis|olympus) (?:up to date|updated|fresh|new)(?: .*)?|update (?:yourself|jarvis|olympus) (?:every night|at night|by yourself|automatically)", "pc_update", {"do": "nights"}, 1), (r"(?:stop|do not|don't) updat(?:ing|e) (?:yourself|jarvis|olympus)(?: .*)?", "pc_update", {"do": "never"}, 1),
    (r"(?:update|upgrade|refresh) (?:yourself|jarvis|olympus)(?: now)?|(?:get|install) (?:the )?(?:new|newest|latest) (?:jarvis|olympus|version|update)", "pc_update", {"do": "now"}, 1), (r"(?:are you|is jarvis|is olympus) (?:up to date|the newest|the latest)(?: version)?|(?:is there )?(?:a )?new(?:er)? (?:version|jarvis|olympus)(?: for you)?", "pc_update", {"do": "look"}, 1),
)]
STAYS_OFF = re.compile(r"\b(?:positions?|trades?|orders?|contracts?|deal|ticket|task|project|mission|day|account|invoice|goal|habit|list|book)\b", re.I)
def app_there(words):
    """is that a window or an app of this PC at all? Asked before a word like "close" or "switch to" is taken as mine"""
    try: return bool(find(words, titles=False)) or any(flat(bare(words)) in (flat(n), flat(n.split()[-1])) for n in M.keep("apps", 300, M.apps))
    except Refused: return True
def hear(t, sure=False):
    """(tool, inputs) for a sentence without "on my PC" in it, or None. sure = he named the PC, or he goes on from there"""
    if sure and (m := re.fullmatch(r"(?:close|quit|exit) (.+)", t, re.I)) and IT.fullmatch(m[1]): return "pc_close", {"what": "it"}
    for r, tool_, more, home in SAID:
        if not (m := r.match(t)) or not (sure or home): continue
        g = {k.rstrip("0123456789"): v.strip(" \"',") for k, v in m.groupdict().items() if v and v.strip()}; a = {**more, **g}
        if home == 2 and not sure and (w := a.get("into") or a.get("what")) and not (M.WIN and app_there(w)): continue
        if tool_ == "pc_side" and not sure and a.get("a") and not (M.WIN and app_there(a["a"]) and app_there(a["b"])): continue          # "june and july side by side" are no programs
        if tool_ in ("pc_call", "pc_message") and not sure and re.match(r"(?:me|us|it|an?|the|this|that|some|every\w+|people)\b(?!_)", a["who"], re.I): return None
        if tool_ in ("pc_close", "pc_window") and STAYS_OFF.search(a.get("what", "")): return None
        if tool_ == "pc_volume":
            if "to" in a:
                if int(a["to"]) > 100: return None
                a = {"to": int(a["to"])}
        if tool_ in ("pc_call", "pc_message"): a["who"] = re.sub(r"^(?:my (?:friend|boy|buddy|guy) )|@", "", a["who"]).strip()
        if tool_ == "pc_call": a = {"who": a["who"], **({"video": True} if re.match(r"video|.*\bvideo call\b", t, re.I) else {})}
        if tool_ == "pc_desk": a["name"] = {"trade": "trading", "plan": "planning"}.get(a["name"].lower(), a["name"].lower())
        if "site" in a: a["site"] = a["site"].lower()
        if "how" in a: a["how"] = a["how"].lower()
        if tool_ == "pc_type" and "into" in a and not find_soft(a["into"]): a = {"text": f"{a['text']} {t[m.end('text'):].strip()}"}          # "type see you in the morning": no window is called that
        return tool_, a
    return None
def find_soft(words):
    try: return not M.WIN or app_there(words)
    except Refused: return True
