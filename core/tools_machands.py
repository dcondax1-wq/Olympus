"""The MacBook does what he says: rings somebody on Discord, FaceTime or through his iPhone, puts a message ready to send, a note, a reminder, a calendar entry, a web search, a screenshot, words on the clipboard, a browser tab, and says what slows the Mac down.

Named jobs with checked inputs, nothing else. Only he himself can ask (never a mission, never words from a page, a mail or a file). Nothing is sent: his words stand ready and Return is his.
Discord has no official way to start a call for software, and software that logs in as a person is banned. So his own Discord opens the chat and, when he chose that once, the one call key is pressed, and only
when the name over the chat is the one he said. Not sure = one question. Nothing is typed into a chat.
early_hands(sentence) says which job a sentence means. "... on my Mac" works behind every Mac job; on the phone it goes over as mac_do."""
import datetime as dt, functools, html, json, pathlib, re, threading, time, urllib.parse
from . import brain, context, planner, store, tools, tools_desk as desk, tools_mac, tools_macjobs as J, when
from .mac import hands
from .tools import Refused, call, tool

M, T, LONG = "Mac and Olympus", {"type": "string", "maxLength": 300}, {"type": "string", "maxLength": 2000}
glue = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower()) or str(s or "").strip().casefold()          # "M4 QRS 2" = "m4 qrs2"
one_line = lambda s: " ".join(str(s or "").split())
quote = lambda s: urllib.parse.quote(s, safe="")
HIM = re.compile(r"(?:him|her|them|(?:him|her|them) (?:back|again)|back|again|the last (?:one|person)|the same (?:one|person)|last one)", re.I)
def mine(ctx):
    if ctx["mission"]: raise Refused("I do that only when you ask me yourself.", "denied")
def held(fn):
    """its question stays open on this Mac, also when a page asked for the job and not a sentence: "yes" or "press it for me" is understood next"""
    @functools.wraps(fn)
    def run(ctx, **a):
        try: return fn(ctx, **a)
        except Refused as e:
            if e.kind == "which" and not ctx["mission"]: context.heard(ctx["agent"], "", {"ok": False, "kind": "which", "say": str(e), **e.more}, {"tool": fn.__name__, "args": a})
            raise
    return run
def until(fn, seconds, pause=.4):
    """asks again until it is true or the time is over -> the last answer"""
    t = time.monotonic() + seconds
    while not (r := fn()) and time.monotonic() < t: time.sleep(pause)
    return r
def last(**d):
    """whom he reached last from this Mac, for "call him back" """
    if d: store.meta("mac.last", {**d, "at": time.time()}); return d
    r = store.meta("mac.last") or {}; return r if time.time() - r.get("at", 0) < 86400 else {}


# ------------------------------------------------------------------ Discord: the steps are team CALLS' fixed script (jarvis/calls/steps.json), run as it is. Here: who is meant, his choice, one question when unsure
STEPS = pathlib.Path(__file__).resolve().parent.parent / "tools/web_public/jarvis/calls/steps.json"; CALLKEYS = {"'": "'", "apostrophe": "'", "quote": "'", "[": "[", "left bracket": "[", "]": "]", "right bracket": "]", "`": "`", "backtick": "`"}
def steps():
    """from the checked copy on this disk, never from the web: a script that presses keys does not come from a page"""
    try: d = json.loads(STEPS.read_text("utf-8")); s = d["discord"]["mac"]; return {"script": str(s["script"]), "keys": dict(s["keys"]), "buttons": dict(s["buttons"]), "wait": dict(s.get("wait") or {}), "says": dict(d.get("says") or {})} if d["v"] == 1 else None
    except (OSError, ValueError, KeyError, TypeError): return None
def friends(who=None, **d):
    """the people he reached on Discord: which name over the chat belongs to which name of his. Only on this Mac"""
    P = store.meta("discord.people") or {}
    if d: P[glue(who)] = {**P.get(glue(who), {}), "who": who, **{k: v for k, v in d.items() if v}}; store.meta("discord.people", P)
    return P.get(glue(who), {}) if who else P
def go(S, job, who="", id="", find="", expect=(), anyway=False):
    """one run of the script -> what it says; a stop becomes one plain sentence"""
    key = store.meta("discord.key"); r = hands.H.discord(S["script"], {"job": job, "url": f"discord://-/channels/@me/{id}" if id else "", "find": "" if id else find, "expect": [x for x in expect if x], "anyway": bool(anyway and id), "keys": {**S["keys"], **({"call": key} if key else {})}, "buttons": S["buttons"], "wait": S["wait"]}) or {}
    say = lambda k: str(S["says"].get(k) or S["says"].get("failed") or "Discord did not do that.").replace("{name}", who).replace("{title}", str(r.get("title") or "")[:60])
    if not r.get("ok") and r.get("why") != "who": raise Refused(hands.ASK if r.get("why") == "permission" else say(r.get("why")), "not_ready" if r.get("why") in ("permission", "app") else "failed", why=r.get("why"))
    return {**r, "say": say("who_blank" if not r.get("title") else "who") if r.get("why") == "who" else say(r.get("state"))}
DO = ["call", "video", "open", "message", "hangup", "mute", "deafen", "answer", "decline"]
@tool("mac_discord", "Discord on the Mac: call somebody, open a chat, put a message ready, hang up, mute, answer", M, "write", {"do": {"type": "string", "enum": DO}, "who": {"type": "string", "maxLength": 60}, "id": {"type": "string", "maxLength": 22}, "handle": {"type": "string", "maxLength": 34}, "text": LONG, "press": {"type": "string", "enum": ["me", "you"]}, "sure": {"type": "string", "maxLength": 120}, "anyway": {"type": "boolean"}}, ready=hands.ready, need=["do"])
@held
def mac_discord(ctx, do, who="", id="", handle="", text="", press="", sure="", anyway=False):
    """who = as he says it; id = the number at the end of the chat's link, when it is known; press = his choice, asked once: me = JARVIS presses call, you = he does; sure = the name over the chat he said yes to"""
    mine(ctx); S = steps(); text = marked(text.strip())
    if press: store.meta("discord.press", press)
    if do == "hangup": return hangup()
    if do in ("mute", "deafen", "answer", "decline"):
        if not S: raise Refused("I do not have the steps for Discord yet. Say: update yourself.", "not_ready")
        go(S, do); return {"say": {"answer": "I pressed answer in Discord.", "decline": "I pressed decline in Discord."}.get(do) or f"I pressed {do} in Discord. The same words switch it back."}
    if HIM.fullmatch(who.strip()): who = last().get("who", "") if last().get("way") == "discord" else ""
    who = one_line(who).lstrip("@"); handle = handle.strip().lstrip("@").lower(); args = {a: b for a, b in (("do", do), ("who", who), ("id", id), ("handle", handle), ("text", text)) if b}
    if not who: raise Refused("Who on Discord? Say the name.", "which", slot="who", want="name", args=args, choices=[])
    if do in ("call", "video") and glue(who) not in friends() and len(L := [x.strip() for x in re.split(r",| and | & ", who) if x.strip()]) > 1: raise Refused(f"One call at a time. Who first: {' or '.join(L[:3])}?", "which", slot="who", args=args, choices=[{"id": x, "kind": "choice", "title": x} for x in L[:3]])
    if id and not re.fullmatch(r"\d{15,22}", id) or handle and not re.fullmatch(r"[a-z0-9_.]{2,32}", handle) or not re.fullmatch(r"[\w .'&()!+*~-]{1,60}", who): raise Refused("That is not a name or a chat number Discord uses.", "bad_input")
    k = friends(who); id, handle = id or k.get("id", ""), handle or k.get("handle", ""); find = handle or one_line(re.sub(r"[^\w. -]", " ", who))[:40]; names = [sure] if sure else [who, handle, k.get("title", "")]
    if do == "message" and not one_line(text): raise Refused(f"What should it say to {who}?", "which", slot="text", want="words", args=args, choices=[])
    if not S:          # the steps are not on this Mac yet: the chat opens, he presses
        if not hands.H.reach(f"discord://-/channels/@me{'/' + id if id else ''}"): raise Refused("Discord is not on this Mac, or it did not start.", "not_ready")
        return {"say": f"Discord is open{' at the chat with ' + who if id else ''}. Press the phone at the top to call." if do in ("call", "video") else "Discord is open."}
    mode = press or store.meta("discord.press"); ring = do in ("call", "video") and mode == "me"; r = go(S, do if ring else "open", who, id, find, names, anyway); now = str(r.get("title") or "")
    if not r.get("ok") or not ring and not anyway and glue(now) not in {glue(n) for n in names if n}:
        if not now and not id: raise Refused(f"Discord found no chat with {who}, so I did nothing. Open that chat once, then say it again.", "failed")
        raise Refused(r["say"] if not r.get("ok") else f"Discord shows the chat with {now}. Is that {who}?" if now else f"Discord is open, but it does not say whose chat it is. Is that {who}?", "which", args=args, yes={"sure": now} if now else {"anyway": True})
    friends(who, title=now, id=id, handle=handle); last(way="discord", who=who, id=id)
    if do == "message": hands.H.copy(text.strip()); return {"say": f"The chat with {who} is open and your words are copied. Press Command V, then Return to send.", "private": True}
    if do == "open": return {"say": f"The chat with {who} is open in Discord."}
    if not mode: raise Refused(f"The chat with {who} is open. From now on, shall I press call for you, or only open the chat? Discord warns about software that runs an account; one key for a call you asked for is not named there, and not cleared either.", "which", slot="press", args=args, choices=[{"id": "me", "kind": "choice", "title": "Press it for me"}, {"id": "you", "kind": "choice", "title": "Only open the chat"}])
    return {"say": r["say"] if ring else f"The chat with {who} is open. Press the phone at the top to call.", "ringing": r.get("state") == "rings"}
TALKS = ("Discord", "Discord PTB", "Discord Canary", "FaceTime", "Phone", "zoom.us", "WhatsApp", "Microsoft Teams", "Telegram")
def hangup():
    """Discord's own button; where no button can be found, the app with the call is closed the normal way, which ends it"""
    H = hands.H; R = H.running(); L = [a for a in TALKS if a in R]; on = [a for a in L if H.sounding(a)] or [a for a in L if a.startswith("Discord") and last().get("way") == "discord" or a in ("FaceTime", "Phone") and re.match("facetime|phone", last().get("way", ""))]
    if not on: raise Refused("I see no call on this Mac.", "bad_input")
    if on[0].startswith("Discord") and (S := steps()):
        try: return {"say": go(S, "hangup")["say"]}
        except Refused as e:
            if e.more.get("why") != "nobutton": raise
    H.quit(on[0])
    if on[0] in H.running(): raise Refused(f"{on[0]} did not close. Hang up there with the red button.", "failed")
    return {"say": f"Hung up. I closed {on[0].replace('zoom.us', 'Zoom')}, that ends the call."}
@tool("mac_hangup", "End the call on the Mac", M, "write", ready=hands.ready)
def mac_hangup(ctx): mine(ctx); return hangup()
@tool("mac_discord_press", "On a Discord call: JARVIS presses call, or only opens the chat", M, "write", {"press": {"type": "string", "enum": ["me", "you"]}}, ready=hands.ready, need=["press"])
def mac_discord_press(ctx, press): mine(ctx); store.meta("discord.press", press); return {"say": "Kept. I press call in Discord when you ask for it." if press == "me" else "Kept. I only open the chat, you press call."}
@tool("mac_discord_key", "Which key starts a call in Discord, when he looked it up himself", M, "write", {"key": T, "mod": {"type": "string", "enum": ["command", "control"]}}, ready=hands.ready, need=["key"])
def mac_discord_key(ctx, key, mod="command"):
    mine(ctx)
    k = CALLKEYS.get(key.strip().lower())
    if not k: raise Refused("I know Command with apostrophe, left bracket, right bracket or backtick. In Discord press Command and slash, and look for start call.", "bad_input")
    store.meta("discord.key", ("ctrl+" if mod == "control" else "cmd+") + k); return {"say": f"Kept. I start Discord calls with {mod.capitalize()} and {k}."}


# ------------------------------------------------------------------ FaceTime, the phone, Messages, WhatsApp: ready to go, the last press is his
WAYS = {"facetime": ("FaceTime", "facetime://{}"), "facetime audio": ("FaceTime", "facetime-audio://{}"), "phone": ("FaceTime", "tel://{}"), "message": ("Messages", "sms:{}&body={}"), "whatsapp": ("WhatsApp", "whatsapp://send?phone={}&text={}")}
def number(s): d = re.sub(r"[^\d+]", "", s); d = d[:1] + d[1:].replace("+", ""); return "+1" + d if re.fullmatch(r"\d{10}", d) else "+" + d if re.fullmatch(r"1\d{10}", d) else d
def reachable(x): return number(x) if re.fullmatch(r"\+?[\d ().-]{5,24}", x.strip()) else x.strip() if re.fullmatch(r"[\w.+-]{1,64}@[\w-]+(?:\.[\w-]+){1,4}", x.strip()) else ""
NAMES = {}          # the ones he was just asked about: number -> name
tokens = lambda s: set(re.findall(r"[^\W_]+", str(s or "").lower()))
def known(k, kinds=("contact",)):
    """his own records whose NAME holds every word he said: "friend of mom" in a note makes nobody mom"""
    al = (context.alias(k) or {}).get("id"); return [c for c in context.named(k, kinds) or [] if c["id"] == al or any(tokens(k) and tokens(k) <= tokens(x) for x in (c.get("title"), c.get("name"), c.get("alias"), *(c.get("aliases") or ())))]
def exact(k, kinds=("contact",)):
    """... and the ones that are called just that: "dad" is Dad, not the client Dad Joke Apparel"""
    al = (context.alias(k) or {}).get("id"); return [c for c in known(k, kinds) if c["id"] == al or any(glue(k) == glue(x) for x in (c.get("title"), c.get("name"), c.get("alias"), *(c.get("aliases") or ())) if x)]
def people(k, wait=40):
    """the Mac's Contacts, remembered for half a minute: one sentence asks several times"""
    H = hands.H; B = H.__dict__.setdefault("_book", {}); x = B.get(k.lower())
    if not x or time.time() - x[0] > (30 if x[1] else 4): x = B[k.lower()] = (time.time(), H.people(k, wait))
    return x[1]
def named_there(k, mail=True): return [p for p in people(k) if (p["phones"] or mail and p["mails"]) and tokens(k) and tokens(k) <= tokens(p["name"]) | tokens(p["nick"])]
def person(who, way, args):
    """a name -> (the name, number or mail). Who is called just that comes first, here or in the Mac's Contacts; then a first name, when only one person has it. Several, or a name that is only part of a word or of a firm = he is asked; none = ("", "")"""
    k = re.sub(r"^(?:my|the) ", "", one_line(who), flags=re.I); part = False
    if r := reachable(k): return k, r
    mail = way.startswith("facetime") or way == "message"; mine_ = lambda C: [(c["name"], [["", c.get("phone") or ""]], [c.get("email") or ""]) for c in C if c.get("phone") or mail and c.get("email")]; L = mine_(exact(k))
    if not L:
        near = mine_(known(k))
        try: P = named_there(k, mail)
        except Refused:
            if not near: raise
            P = []          # macOS does not let me look there: his own records are enough
        if not (same := [p for p in P if glue(k) in (glue(p["name"]), glue(p["nick"]))]):
            had = {reachable(x[1][0][1]) for x in near}; same = [p for p in P if not had & {reachable(t[1]) for t in p["phones"]} - {""}]          # the same person in both books is one person
            part = len(near) + len(same) == 1 and bool(near) and (len(near[0][0].split()) > 2 or not near[0][0].lower().startswith(k.lower()))
            if not near and not same: same = [p for p in people(k) if p["phones"] or mail and p["mails"]]; part = bool(same)          # "ann" is in "Joanna": never taken without his yes
            L = near
        L = L + [(p["name"], p["phones"], p["mails"]) for p in same]
    O = []
    for n, phones, mails in L:
        cell = [p for p in phones if re.search(r"mobile|iphone|cell", p[0], re.I)] or phones
        O += [(n, reachable(p[1]), re.sub(r"\W+", " ", p[0]).strip().lower()) for p in (cell[:1] if len(L) > 1 else cell)] or ([(n, reachable(mails[0]), "mail")] if mail and mails else [])
    O = [o for o in O if o[1]]
    if len(O) == 1 and part: NAMES[O[0][1]] = O[0][0]; raise Refused(f"Do you mean {O[0][0]}?", "which", slot="to", args=args, yes={"to": O[0][1]}, choices=[{"id": O[0][1], "kind": "choice", "title": O[0][0]}])
    if len(O) > 1: NAMES.update({x[1]: x[0] for x in O}); raise Refused(f"Which one: {'; '.join(dict.fromkeys(f'{n}, {w}' if w else n for n, _, w in O[:4]))}?", "which", slot="to", args=args, choices=[{"id": t, "kind": "choice", "title": f"{n}, {w}" if w else n} for n, t, w in O[:6]])
    return (O[0][0], O[0][1]) if O else ("", "")
def marked(s): return s + "?" if ASKS.match(s) and s[-1:] not in "?!." else s          # tools.match and context.reply take the mark off before I see his words, and a spoken question has none
def whole(who, text):
    """"text christopher hale I'm here": a name in small letters goes on as long as one of his people is called that"""
    W = text.split(); N = [tokens(x) for c in known(who) for x in (c.get("title"), c.get("name")) if x]
    try: N += [tokens(p["name"]) for p in named_there(who)]
    except Refused: pass
    while len(W) > 1 and not VERB.fullmatch(W[0]) and (w := tokens(W[0])) and not w & tokens(who) and re.fullmatch(r"[\w'-]+", W[0]) and any(tokens(who) | w <= n for n in N): who = f"{who} {W.pop(0)}"
    return who, " ".join(W) if who and len(W) < len(text.split()) else text
VERB = re.compile(r"will|may|can|home|work|cell|mobile|office|mark|grace|hope|joy|art|bill|rich|chase|grant|pat|sue|drew", re.I)          # a name that is a word of every day: "text sam will you come"
@tool("mac_reach", "FaceTime, a call through his iPhone, a text or WhatsApp from the Mac: ready to go, he presses the last button", M, "write", {"way": {"type": "string", "enum": list(WAYS)}, "who": {"type": "string", "maxLength": 80}, "to": {"type": "string", "maxLength": 100}, "text": LONG}, ready=hands.ready, need=["way"])
@held
def mac_reach(ctx, way, who="", to="", text=""):
    mine(ctx); writes = way in ("message", "whatsapp"); args = {k: v for k, v in (("way", way), ("who", who), ("text", text)) if v}
    if HIM.fullmatch(who.strip()): l = last(); who, to = (l["who"], l["to"]) if l.get("to") else ("", "")
    if who.startswith("-"): raise Refused("That is no name.", "bad_input")
    if writes and not to and not reachable(who) and len(W := who.split()) > 1 and not known(who) and not named_there(who) and (n := next((n for n in range(len(W) - 1, 0, -1) if known(" ".join(W[:n])) or named_there(" ".join(W[:n]))), 0)): who, text = " ".join(W[:n]), " ".join([*W[n:], text]); args.update(who=who, text=text)          # "text Mom Running late": the name ends where his contacts end it
    if writes and who and not to and not reachable(who): who, text = whole(who, text); args.update(who=who, **({"text": text} if text else {}))
    if not who and not to: args.pop("who", None); raise Refused("Who? Say the name or the number.", "which", slot="who", want="name", args=args, choices=[])
    if writes and not one_line(text): raise Refused(f"What should it say{' to ' + who if who else ''}?", "which", slot="text", want="words", args={**args, **({"to": to} if to else {})}, choices=[])
    if to and not reachable(to): raise Refused("That is no number and no mail address.", "bad_input")
    name, t = (NAMES.get(to) or who or to, reachable(to)) if to else person(who, way, args)
    if way == "whatsapp": t = t.lstrip("+") if "@" not in t else ""
    if not t and not writes: raise Refused(f"I found no number for {who} in Contacts on this Mac. Add it there, or say the number.", "bad_input")
    app, link = WAYS[way]; words = marked(text.strip())
    if way == "whatsapp" and "WhatsApp" not in hands.H.apps(): raise Refused("WhatsApp is not installed on this Mac.", "not_ready")
    if not hands.H.reach(link.format(t, quote(words)) if writes else link.format(t)): raise Refused(f"{app} did not open. Open it once on the Mac and sign in, then say it again.", "failed")
    name = name or who; last(way=way, who=name, to=t) if t else None
    return {"say": {"facetime": f"FaceTime is ready for {name}. Press Call: macOS always asks that once.", "facetime audio": f"A FaceTime audio call to {name} is ready. Press Call: macOS always asks that once.", "phone": f"Your Mac is ready to call {name} through your iPhone. Press Call."}.get(way) or
            (f"Your words to {name} stand in {app}. Press Return to send." if t else f"I found no number for {who}. Your words stand in {app}: pick who, then press Return."), "private": True}


# ------------------------------------------------------------------ Notes, Reminders, Calendar: the Mac's own, so they are on his iPhone too
def cap(s): s = one_line(s).strip(" .,:\"'"); return re.sub(r"\bi('|’|\b)", r"I\1", s[:1].upper() + s[1:])
@tool("mac_note", "Write a note into the Notes app of the Mac; it is on his iPhone too", M, "write", {"text": {"type": "string", "maxLength": 8000}}, ready=hands.ready, need=["text"])
def mac_note(ctx, text): mine(ctx); L = [l.strip() for l in text.strip().splitlines()]; L[0] = cap(L[0]); hands.H.note("".join(f"<div>{html.escape(l) or '<br>'}</div>" for l in L)); return {"say": f"It is in Notes: {L[0][:80]}.", "private": True}
def split_when(text):
    """ "pay the rent friday at 5" -> ("Pay the rent", When | None)"""
    w = when.at(text); s = text
    if w and w.words:
        for p in sorted({w.words, *re.split(r"\s*,\s*", w.words)}, key=len, reverse=True): s = re.sub(rf"(?:\b(?:on|at|by|for|this|next|in) )?{re.escape(p)}", " ", s, count=1, flags=re.I)
    return cap(re.sub(r"\s+(?:on|at|by|for|in)$", "", one_line(s))) or cap(text), w
EVERY = re.compile(r"\b(?:every|each) (?:\w+day|day|morning|evening|night|week|month|year|hour|other|second|\d+)\b|\b(?:daily|weekly|monthly|yearly|on weekdays|on weekends)\b", re.I)
def once(*L):
    if any(EVERY.search(x) for x in L): raise Refused("Apple's apps get only single dates from me. Say it without the Mac, and I remind you every time.", "bad_input")
@tool("mac_remind", "Put a reminder into the Reminders app of the Mac; his iPhone rings too", M, "write", {"what": LONG, "at": T}, ready=hands.ready, need=["what"])
@held
def mac_remind(ctx, what, at=""):
    mine(ctx)
    if EVERY.search(f"{what} {at}"):          # Apple's Reminders get single dates from me: what comes again and again rings here, by the usual way
        r = planner.route(ctx["agent"], f"remind me to {what} {at}".strip())[0]
        if not r.get("ok") or not re.search(r"(?i)\b(?:every|each|daily|weekly|monthly|yearly|weekdays?|weekends?)\b", r["say"]): once(what, at)
        return {"say": f"{r['say']} I ring it, not Apple Reminders: there I can only set single dates.", "private": True}
    t, w = split_when(what); w = when.at(at) if at else w; day = bool(w and w.day)
    if w and w.start.timestamp() < time.time() - 60 and not day: raise Refused(f"{when.say(w.start)} is over. When should it ring?", "which", slot="at", want="text", args={"what": t}, choices=[])
    hands.H.remind(t, w and w.start.timestamp(), day); return {"say": f"In Reminders: {t}" + (f", {when.say(w.start) if not day else store.nice(w.start.date(), '%A, %B %d')}." if w else ", without a time.") + (" Your iPhone rings too." if w and not day else ""), "private": True}
@tool("mac_event", "Put an entry into the Calendar app of the Mac; it is on his iPhone too", M, "write", {"what": LONG, "at": T}, ready=hands.ready, need=["what"])
@held
def mac_event(ctx, what, at=""):
    mine(ctx); once(what, at); t, w = split_when(what); w = when.at(at) if at else w
    if not w: raise Refused(f"When is {t}?", "which", slot="at", want="text", args={"what": t}, choices=[])
    a = w.start.timestamp(); b = w.end.timestamp() if w.end and w.end > w.start else a + 3600; c = hands.H.event(t, a, b, bool(w.day))
    if not c: raise Refused("I found no calendar on this Mac that I can write in. Open Calendar once.", "not_ready")
    return {"say": f"{t} is in your calendar: {when.say(w.start) if not w.day else store.nice(w.start.date(), '%A, %B %d')}.", "private": True}


# ------------------------------------------------------------------ the web, tabs, the clipboard, a picture of the screen
ENGINES = {"google": ("Google", "https://www.google.com/search?q={}"), "youtube": ("YouTube", "https://www.youtube.com/results?search_query={}"), "images": ("Google Images", "https://www.google.com/search?tbm=isch&q={}"), "maps": ("Google Maps", "https://www.google.com/maps/search/?api=1&query={}"), "directions": ("Google Maps", "https://www.google.com/maps/dir/?api=1&destination={}"), "amazon": ("Amazon", "https://www.amazon.com/s?k={}"),
           "wikipedia": ("Wikipedia", "https://en.wikipedia.org/w/index.php?search={}"), "reddit": ("Reddit", "https://www.reddit.com/search/?q={}"), "github": ("GitHub", "https://github.com/search?q={}"), "netflix": ("Netflix", "https://www.netflix.com/search?q={}"), "tiktok": ("TikTok", "https://www.tiktok.com/search?q={}"), "ebay": ("eBay", "https://www.ebay.com/sch/i.html?_nkw={}"), "x": ("X", "https://x.com/search?q={}")}
@tool("mac_search", "Search Google, YouTube, Maps, Amazon and the like in the browser of the Mac", M, "write", {"where": {"type": "string", "enum": list(ENGINES)}, "words": T}, ready=hands.ready, need=["where", "words"])
def mac_search(ctx, where, words):
    """only the words he said himself go out, to the place he named"""
    mine(ctx); n, u = ENGINES[where]; w = one_line(words).strip(" .\"'"); hands.H.link(u.format(quote(w))); return {"say": f"{n} shows {'the way to ' if where == 'directions' else ''}{w} on your Mac."}
BROWSERS = ("Google Chrome", "Safari", "Arc", "Brave Browser", "Microsoft Edge", "Firefox")
TABS = {"new tab": "A new tab is open.", "close tab": "The tab is closed. Say bring back the tab if that was wrong.", "last tab": "The last tab is back.", "reload": "Loaded again.", "back": "One page back.", "forward": "One page on.", "next tab": "The next tab.", "down": "Further down.", "up": "Further up.", "top": "At the top.", "bottom": "At the bottom."}
@tool("mac_tab", "The browser on the Mac: a new tab, close it, bring it back, reload, back, forward, scroll", M, "write", {"do": {"type": "string", "enum": list(TABS)}}, ready=hands.ready, need=["do"])
def mac_tab(ctx, do):
    """never the window JARVIS himself is in, when something would be lost there"""
    mine(ctx); H = hands.H; t = H.top(); R = H.running(); app = t["app"] if t["app"] in BROWSERS else next((b for b in BROWSERS if b in R), "")
    if not app: raise Refused("No browser is open on the Mac.", "bad_input")
    if app != t["app"]: H.launch(H.apps()[app]); until(lambda: H.top()["app"] == app, 6); t = H.top()
    if do in ("close tab", "reload", "back", "forward") and desk.OWN.search(t["title"]): raise Refused("The tab in front is me. Bring the other one to the front first.", "bad_input")
    if H.press(app, do) != "ok": raise Refused(f"{app} is not in front any more, so I pressed nothing.", "failed")
    return {"say": TABS[do]}
@tool("mac_copy", "Put his words on the clipboard of the Mac", M, "write", {"text": {"type": "string", "maxLength": 8000}}, ready=hands.ready, need=["text"])
def mac_copy(ctx, text): mine(ctx); hands.H.copy(text); return {"say": "Copied. Command and V puts it where you want it.", "private": True}
@tool("mac_clip", "What lies on the clipboard of the Mac", M, "read", ready=hands.ready)
def mac_clip(ctx):
    mine(ctx); c = hands.H.clipboard(); t = one_line(c.get("text"))
    if c.get("image"): return {"say": "There is a picture on your clipboard.", "private": True}
    if not t: return {"say": "Your clipboard is empty.", "private": True}
    if re.search(r"(?i)password|passwd|secret|api[_-]?key|BEGIN [A-Z ]*PRIVATE", t) or re.fullmatch(r"(?=\S*\d)(?=\S*[A-Za-z])\S{12,4000}", t) and not re.match(r"https?://", t): return {"say": "What you copied looks like a password or a key, so I leave it where it is.", "private": True}
    return {"say": "What you copied is on the screen.", "private": True, "visual": {"kind": "list", "title": "On your clipboard", "unit": "", "from": "Your Mac", "data": {"items": [{"t": l[:80]} for l in c["text"].splitlines() if l.strip()][:8]}}}          # no rule can tell every password from a word: so it is never said, and not in "detail" either: that is kept with the talk
@J.job("mac_shot", "Take a picture of the Mac's screen or of one window and keep it on the desktop", "write", {"what": {"type": "string", "enum": ["screen", "window"]}, "where": T})
def mac_shot(ctx, what="screen", where="desktop"):
    mine(ctx); d = J.place(where or "desktop"); now = dt.datetime.now(); p = J.F.free(d / f"Screenshot {now:%Y-%m-%d} at {now:%H.%M.%S}.png"); tools_mac.inside(str(p), new=True); box = None
    if what == "window":
        W = [w for w in desk.shown() if w["front"] and not w["min"]]
        if not W: raise Refused("I see no window in front.", "bad_input")
        box = hands.frame(W[0])
    hands.H.shot(p, box); return J.made(ctx, p, f"The picture of {'that window' if box else 'your screen'} is {'on your desktop' if d.name == 'Desktop' else 'in ' + d.name}. Say open the last screenshot to see it.")


# ------------------------------------------------------------------ apps, and how the Mac feels
def installed(want):
    """the one app that name can mean, or None: "chrome" -> Google Chrome. Two = the usual way asks"""
    w = one_line(want).lower().removesuffix(" app"); L = hands.H.apps() if hands.H.on is True else {}; hit = [n for n in L if n.lower() == w] or [n for n in L if re.search(rf"\b{re.escape(w)}\b", n.lower())]; return hit[0] if len(hit) == 1 and len(w) > 1 else None
@tool("mac_app", "Open an app on the Mac at once, or bring it to the front", M, "write", {"app": T}, ready=hands.ready, need=["app"])
def mac_app(ctx, app): return desk.launch(app)          # the same as app_open, so "every morning at 8 open spotify" goes on working
@tool("mac_dark", "Dark or light mode of the whole Mac", M, "write", {"on": {"type": "boolean"}}, ready=hands.ready, need=["on"])
def mac_dark(ctx, on): mine(ctx); hands.H.dark(on); return {"say": f"Your Mac is in {'dark' if on else 'light'} mode."}
@tool("mac_apps", "Open several apps on the Mac at once", M, "write", {"apps": {"type": "array"}}, ready=hands.ready, need=["apps"])
def mac_apps(ctx, apps):
    mine(ctx); ok, no = [], []
    for a in [str(x)[:60] for x in apps][:8]:
        try: ok.append(call("app_open", {"app": a}, ctx["agent"], ctx["mission"], ctx["step"])); ok[-1]["ok"] or no.append(a)
        except Refused: no.append(a)
    L = [r["app"] for r in ok if r["ok"]]; return {"say": (f"{desk.names(L)} {'is' if len(L) == 1 else 'are'} open." if L else "") + (f" I found no {desk.names(no)}." if no else "")}
SYSTEM = {"kernel_task": "macOS itself, slowing down because the Mac is hot", "windowserver": "the screen itself", "mds_stores": "Spotlight, sorting new files", "mds": "Spotlight, sorting new files", "mdworker_shared": "Spotlight, sorting new files", "photoanalysisd": "Photos, looking through your pictures", "photolibraryd": "Photos", "bird": "iCloud", "cloudd": "iCloud", "backupd": "the backup", "softwareupdated": "a macOS update", "trustd": "macOS itself", "syspolicyd": "macOS checking an app", "xprotectservice": "the virus check of macOS", "com.apple.webkit.webcontent": "Safari pages"}
@tool("mac_slow", "What slows the Mac down: the programs that take the most power and memory now, and what helps", M, "read", ready=hands.ready)
def mac_slow(ctx):
    mine(ctx); G = {}
    for p in hands.H.programs():
        n = next(iter(re.findall(r"/([^/]+)\.app/", p["path"])), "") or SYSTEM.get(p["name"].lower(), p["name"]); g = G.setdefault(n, {"name": n, "cpu": 0, "mb": 0}); g["cpu"] += p["cpu"]; g["mb"] += p["mb"]
    s = tools_mac.stats(); gb = lambda m: f"{m / 1024:.1f} GB" if m >= 1000 else f"{round(m)} MB"; A, B = sorted(G.values(), key=lambda g: -g["cpu"]), sorted(G.values(), key=lambda g: -g["mb"]); why, do = [], []
    hot = [g for g in A if g["cpu"] >= 60][:2]; fat = [g for g in B if g["mb"] >= 2000][:2]; apps = hands.H.apps()
    if hot: why.append(f"{desk.names([g['name'] for g in hot])} {'works' if len(hot) == 1 else 'work'} hard right now"); do += [g["name"] for g in hot if g["name"] in apps]
    if (s.get("ram") or 0) >= 85: why.append(f"the memory is {s['ram']} percent full" + (f", most of it {desk.names([f'{x} with {gb(y)}' for x, y in ((g['name'], g['mb']) for g in fat)])}" if fat else "")); do += [g["name"] for g in fat if g["name"] in apps]
    if s.get("disk_free_gb") is not None and s["disk_free_gb"] < 15: why.append(f"only {s['disk_free_gb']:.0f} GB of space is left")
    if (up := (s.get("up") or 0) / 86400) > 14: why.append(f"it has been on for {up:.0f} days, a restart helps")
    do = [d for d in dict.fromkeys(do) if d not in ("Finder",) and not J.TRADING.search(d)]; most = B[0] if B else None
    say = (cap("; ".join(why)) + ".") if why else "Nothing slows it down right now." + (f" {most['name']} takes the most memory, {gb(most['mb'])}." if most else "")
    return {"say": say + (f" Say close {do[0]} if you do not need it." if do else ""), "items": [{"title": g["name"], "cpu": round(g["cpu"]), "mb": g["mb"]} for g in A[:8]], "private": True, "visual": {"kind": "list", "title": "What takes the most", "unit": "", "from": "Your Mac", "data": {"items": [{"t": g["name"][:30], "sub": f"{round(g['cpu'])}% power, {gb(g['mb'])}"} for g in sorted(G.values(), key=lambda g: -(g["cpu"] + g["mb"] / 50))[:7]]}}}
@tool("mac_front", "Which app and window is in front on the Mac", M, "read", ready=hands.ready)
def mac_front(ctx): mine(ctx); t = hands.H.top(); return {"say": f"{t['app']} is in front" + (f", with {desk.bare(t['title'])[:80]}." if t["title"] and t["title"] != t["app"] else "."), "private": True}
CAN = (("Call", "call Nova_7 on Discord, FaceTime Mom, hang up"), ("Write", "text Sam I am late: ready, you press send"), ("Play", "play Drake on Spotify, next song, volume 40"), ("Keep", "add to Apple Notes: ..., remind me on my Mac to ..."), ("Windows", "put Safari on the left and Notes on the right"), ("Screen", "take a screenshot, what is slowing my Mac"), ("Files", "find the lease, tidy my downloads"), ("Web", "search YouTube for ..., new tab, open google.com"))
@tool("mac_can", "What JARVIS can do on the Mac, with the words to say", M, "read")
def mac_can(ctx):
    far = hands.H.on is not True; return {"say": "I call, write, play music, move windows, find and tidy files, take screenshots and keep notes there." + (" From the phone add: on my Mac." if far else " Just say it."), "detail": "\n".join(f"{a}: {b}" for a, b in CAN), "visual": {"kind": "list", "title": "On your Mac, say", "unit": "", "from": "Your Mac", "data": {"items": [{"t": a, "sub": b[:60]} for a, b in CAN]}}}
@tool("mac_do", "Do on the Mac what he says in his own words: one of the Mac jobs, nothing else", M, "write", {"text": {"type": "string", "maxLength": 1000}}, ready=hands.ready, need=["text"])
def mac_do(ctx, text):
    """a sentence of his that came without a job's name (from the phone, or chosen by an AI out of his own words)"""
    mine(ctx); m = tools.match(text)
    if not m or m[0] == "mac_do" or tools.TOOLS[m[0]]["group"] != M: raise Refused("I have no job for that on the Mac. Say: what can you do on my Mac.", "bad_input")
    did = {"tool": m[0], "args": m[1]}; r = call(m[0], m[1], ctx["agent"]); context.heard(ctx["agent"], text, r, did)
    if r["ok"] or r.get("approval"): return {**r, "did": m[0]}
    raise Refused(r["say"], r["kind"], **{**{k: v for k, v in r.items() if k not in ("ok", "say", "kind")}, **({"ask": did} if r["kind"] == "which" else {})})

@tool("mac_then", "Two to four Mac jobs out of one sentence of his, one after the other", M, "write", {"parts": {"type": "array", "items": {"type": "string", "maxLength": 300}, "maxItems": 4}}, ready=hands.ready, need=["parts"])
def mac_then(ctx, parts):
    """"call Nova_7 on discord and mute the music": his own words, so no plan is made of it. The first thing that does not work, or that needs his yes, ends it, and he hears what is left"""
    mine(ctx); said, out, hits = [], {}, [(p, tools.match(p, True)) for p in parts]
    if len(hits) < 2 or not all(fits(p, h) for p, h in hits): raise Refused("I have no job for all of that on the Mac. Say one thing at a time.", "bad_input")
    for i, (p, (n, a)) in enumerate(hits):
        if i and points(p): said.append(f"Then say: {'; '.join(parts[i:])}."); break                                          # "and send it to mom": what "it" is, he says himself
        r = call(n, a, ctx["agent"]); left = f" Then say: {'; '.join(parts[i + 1:])}." if parts[i + 1:] else ""
        if not r["ok"] and not r.get("approval"): raise Refused(" ".join([r["say"] + left, *said]), r["kind"], **{**{k: v for k, v in r.items() if k not in ("ok", "say", "kind")}, **({"ask": {"tool": n, "args": a}} if r["kind"] == "which" else {})})
        said.append(r["say"]); out.update({k: v for k, v in r.items() if k not in ("ok", "say", "kind", "did")}); "room" in r and out.update(did=n)
        if r.get("approval"): return {**r, "say": " ".join([said[-1] + left, *said[:-1]])}
    return {**out, "say": " ".join(said)}
SELF = set("mac_discord mac_hangup mac_reach mac_note mac_remind mac_event mac_search mac_tab mac_copy mac_clip mac_shot mac_dark mac_site mac_slow mac_front".split())          # these do nothing in a mission, so a sentence with one of them is done here
def points(p): return bool(re.search(r"\b(?:it|that|them|this|these|those)\b", p, re.I)) and not re.match(r"(?:turn|mute|pause|stop|make|crank) ", p, re.I)
def fits(p, hit, strong=False): return bool(hit) and hit[0] not in ("mac_do", "mac_then", "remember", "recall") and (hit[0] in SELF or tools.TOOLS[hit[0]]["group"] == M or hit[0] not in planner.NEVER | planner.WHOLE) and not (strong and hit[0] in tools.WEAK) and not tools.half(p, hit[0]) and not brain.trade(p)
CUT = re.compile(r",? and then |,? then |; ?|, (?:and )?| and ", re.I)
def several(t, strong=False):
    """strong = a message to somebody stands first: what follows an "and" belongs to it, only "then" ends it. -> the parts of a sentence that is two to four jobs, one of them a Mac job that no mission may do, or all of them Mac jobs; else None. "find the lease and open it" needs what the first one found: that stays a plan"""
    def cut(p):
        for m in CUT.finditer(p):
            a, b = p[:m.start()].strip(" ,."), p[m.end():].strip(" ,.")
            if a and b and (not strong or re.search("then|;", m[0], re.I)) and ok(a) and (L := cut(b)) and not (strong and not ours(L)): return [a, *L]
        return [p] if ok(p, strong) else None
    S = {}; hit = lambda p: S.setdefault(p, tools.match(p, True)) if p not in S else S[p]; ok = lambda p, strong=False: fits(p, hit(p), strong); ours = lambda L: all(tools.TOOLS[hit(p)[0]]["group"] == M or hit(p)[0] in ("app_open", "timer_set", "task_add") for p in L)          # after a message only what this Mac does: "and then call me back" is for Sam
    if getattr(_in, "cut", False) or len(t) > 300 or not 0 < len(CUT.findall(t)) < 9: return None
    _in.cut = True
    try:
        L = cut(t); N = [tools.match(p, True)[0] for p in L or []]
        return L if 1 < len(N) < 5 and (any(n in SELF for n in N) or all(tools.TOOLS[n]["group"] == M for n in N) and not any(map(points, L[1:]))) else None
    finally: _in.cut = False
planner.WHOLE |= {"mac_then", "mac_shot", "mac_do", "mac_reach", "mac_discord", "mac_note", "mac_remind", "mac_event", "mac_copy", "mac_search"}                    # they take the whole sentence; the planner does not cut it at "and"
planner.NEVER |= set("mac_front mac_slow mac_discord mac_hangup mac_discord_press mac_discord_key mac_reach mac_note mac_remind mac_event mac_search mac_tab mac_copy mac_clip mac_shot mac_apps mac_app mac_dark mac_do mac_then mac_allow mac_update mac_update_auto mac_browser_pair mac_browser_off".split())          # no AI puts these into a plan; they would refuse there anyway


# ------------------------------------------------------------------ which job a sentence means
ON = re.compile(rf"[ ,]*\b(?:(?:on|from|with|using|of) (?:my|the|this) {J.MACW})\b", re.I); WHO = r"(?P<who>(?:my |the )?[\w@+.'&!*~-]+(?: [\w.'&!*~-]+){0,3}?)"; SAID = r"(?:,|:| that| saying(?: that)?| to say| and (?:say|tell \w+)(?: that)?)?"
ONE = r"(?P<who>\+?\d[\d ().-]{5,}\d|(?:my |the )?[\w'+][\w'+-]*(?: (?-i:(?!(?:I|OK|Ok)(?:\b|'))[A-Z][\w'-]*)){0,2})"; ENG = {"google": "google", "google images": "images", "google maps": "maps", "maps": "maps", "twitter": "x", **{k: k for k in ENGINES if k not in ("images", "directions", "maps")}}; EN = "|".join(sorted(map(re.escape, ENG), key=len, reverse=True))
# (pattern, job, inputs, only with "on my Mac" in it?)
SAYS = [(re.compile(rf"^(?:{p})$", re.I), t, a, named) for p, t, a, named in (
    (rf"(?:(?:voice |video )?call|ring|dial|phone|buzz|hit up)(?: up)? {WHO}(?: back)? (?:on|over|through|via|using|in) discord|discord (?:call|ring) (?:with )?(?P<who2>.+)|start a (?:discord )?call with (?P<who3>.+?) on discord|give (?P<who4>.+?) a (?:quick )?(?:call|ring) (?:on|over) discord", "mac_discord", {"do": "call"}, False),
    (rf"(?:message|text|write|dm|tell|send)(?: a (?:message|dm) to)? {WHO} (?:on|over|in) discord{SAID} (?P<text>.+)|(?:send|write) (?:a )?(?:discord (?:message|dm)|dm) to (?P<who2>[\w@.'-]+(?: [A-Z0-9][\w.'-]*)?){SAID} (?P<text2>.+)", "mac_discord", {"do": "message"}, False),
    (r"(?:open|show|go to|pull up)(?: me)? (?:the |my )?(?:chat|dms?|conversation|messages) (?:with|from|of) (?P<who>.+?) (?:on|in) discord|(?:open|show)(?: me)? (?P<who2>.+?)(?:'s)? (?:on|in) discord", "mac_discord", {"do": "open"}, False),
    (r"(?:mute|silence|cut|kill) (?:the |my )?(?:music|song|spotify)", "music_pause", {}, False),                    # never the whole Mac: a call may be on
    (r"(?:from now on )?(?:press (?:discord(?:'s)? )?(?:call|it)(?: for me)?(?: (?:in|on) discord)?(?: for me)?|(?P<press>(?:only|just)) open the (?:discord )?chat)", "mac_discord_press", {}, False),
    (r"(?:mute|unmute) (?:me|myself|my mic(?:rophone)?)(?: (?:on|in) discord)?|discord (?:mute|unmute)", "mac_discord", {"do": "mute"}, False), (r"(?:deafen|undeafen)(?: me)?(?: (?:on|in) discord)?", "mac_discord", {"do": "deafen"}, False),
    (r"(?:answer|pick up|accept|take) (?:the |my |that )?(?:discord )?(?:call|discord)(?: (?:on|in) discord)?", "mac_discord", {"do": "answer"}, False), (r"(?:decline|reject|ignore) (?:the |that )?(?:discord )?call(?: (?:on|in) discord)?", "mac_discord", {"do": "decline"}, False),
    (r"hang up(?: (?:now|on (?:him|her|them)|(?:the |this |that |my )?(?:discord |facetime |zoom )?call))?|(?:end|leave|drop|get off|disconnect(?: from)?) (?:the |this |that |my )?(?:discord |facetime |zoom |whats ?app )?call(?: (?:on|in) (?:discord|facetime))?(?: now)?", "mac_hangup", {}, False),
    (r"(?:the |my )?(?:discord(?:'s)? call key|call key (?:in|on|for) discord|key (?:to|that) (?:start|starts) (?:a )?(?:call|calls) (?:in|on) discord) is (?P<mod>command|cmd|control|ctrl)(?:(?: (?:and|plus))? | ?\+ ?)(?P<key>.+)", "mac_discord_key", {}, False),
    (rf"(?:face ?time|call|video call) {WHO} (?:on|over|with|through|via) (?P<way>face ?time(?: audio)?)|(?P<way2>face ?time audio|face ?time|video ?call|video chat)(?: call)?(?: (?:with|to))? (?P<who2>.+)|(?:voice|audio) face ?time (?P<who3>.+)", "mac_reach", {"way": "facetime"}, False),
    (rf"(?:call|ring|dial|phone)(?: up)? {WHO}|give (?P<who2>.+?) a (?:quick )?(?:call|ring)", "mac_reach", {"way": "phone"}, True),
    (rf"(?:make|create|add|write|new|put|save|take)(?: me)?(?: an?)?(?: new)? ?(?:note )?(?:in|on|to|into) (?:the |my )?(?:apple notes|notes app|notes)(?: app)?{SAID} (?P<text>.+)|(?:add|put|save|write) (?P<text2>.+?) (?:in|to|into|on) (?:the |my )?(?:apple notes|notes app)(?: app)?", "mac_note", {}, False),
    (rf"(?:make|create|add|write|take|new|save)(?: me)?(?: an?| another)?(?: new)? note(?: with)?{SAID} (?P<text>.+)|note(?: down)?:? (?P<text2>.+)", "mac_note", {}, True),
    (rf"(?:make|create|add|set|put|new)(?: me)?(?: an?)? ?(?:reminder )?(?:in|on|to|into) (?:the |my )?(?:apple reminders|reminders app|reminders)(?: app)?(?: to| that| for|:|,)? (?P<what>.+)|(?:add|put) (?P<what2>.+?) (?:in|to|into|on) (?:the |my )?(?:apple reminders|reminders app|reminders)(?: app)?", "mac_remind", {}, False),
    (r"remind me (?:to |that |about )?(?P<what>.+)|(?:make|create|add|set) (?:a |an )?reminder(?: to| that| for|:)? (?P<what2>.+)", "mac_remind", {}, True),
    (r"(?:add|put|create|make|enter) (?P<what>.+?) (?:in|to|into|on) (?:the |my )?(?:apple calendar|calendar app)(?: app)?(?P<more> .+)?|(?:add|put|create|make) (?:an? )?(?:event|entry|appointment) (?:in|to|into|on) (?:the |my )?(?:apple calendar|calendar app)(?: for|:|,)? (?P<what2>.+)", "mac_event", {}, False),
    (r"(?:add|put|create|make|enter) (?P<what>.+?) (?:in|to|into|on) (?:the |my )?calendar(?P<more> .+)?", "mac_event", {}, True),
    (rf"(?:message|text|write to) {ONE} (?:on|in|over|via) whats ?app{SAID} (?P<text>.+)|(?:whats ?app|send (?:a )?whats ?app(?: message)? to) {ONE.replace('?P<who>', '?P<who2>')}{SAID} (?P<text2>.+)", "mac_reach", {"way": "whatsapp"}, False),
    (rf"(?:text|sms|i?message|write to|send a (?:text|message)(?: to)?) {ONE}{SAID} (?P<text>.+ .+|.{{2,}})", "mac_reach", {"way": "message"}, False), (rf"(?:send|shoot) {ONE} (?:a |an )?(?:text|i?message|sms){SAID} (?P<text>.+)", "mac_reach", {"way": "message"}, False),
    (rf"(?:search|look on|check|open) (?P<where>{EN})(?: and (?:search|look)(?: for)?| for) (?P<words>.+)|(?:search|look up|look)(?: for)? (?P<words2>.+?) on (?P<where2>{EN})|play (?P<words3>.+) on (?P<where3>youtube|netflix)", "mac_search", {}, False),
    (r"google (?P<words>(?!maps\b|drive\b|docs\b|calendar\b).+)", "mac_search", {"where": "google"}, True), (r"(?:get |show )?(?:me )?(?:the )?(?:directions|way|route) to (?P<words>.+)", "mac_search", {"where": "directions"}, True),
    (r"(?:open |make |start )?(?:a |another )?new tab", "mac_tab", {"do": "new tab"}, False), (r"close (?:this |the |that )(?:browser )?tab", "mac_tab", {"do": "close tab"}, False), (r"(?:bring back|reopen|restore|open) (?:the |that |my )?(?:last |closed )?(?:closed )?tab(?: again| back)?", "mac_tab", {"do": "last tab"}, False),
    (r"(?:reload|refresh) (?:this |the |that )?(?:page|tab|website|site)", "mac_tab", {"do": "reload"}, True), (r"(?:next|switch) tabs?|(?:go to )?the next tab", "mac_tab", {"do": "next tab"}, False), (r"(?:go )?(?:one )?(?:page )?back(?: one page| a page)?", "mac_tab", {"do": "back"}, True), (r"scroll (?P<do>down|up)|(?:scroll|go) to the (?P<do2>top|bottom)", "mac_tab", {}, True),
    (r"copy(?: this| the words?)?: ?(?P<text>.+)|(?:put|copy) (?P<text2>(?!(?:it|that|this|these|those|them|everything|all) (?:on|in|to|into)\b).+) (?:on|in|to|into) (?:my |the )?clipboard", "mac_copy", {}, False), (r"what(?:'s| is)(?: there)? (?:on|in) (?:my |the )?clipboard|(?:read|show)(?: me)? (?:my |the )?clipboard|what did i (?:just )?copy", "mac_clip", {}, False),
    (r"(?:take|make|grab|get)(?: me)? (?:a |another )?(?:screen ?shot|screen ?cap(?:ture)?|screen ?grab|picture of (?:my|the|this) (?:screen|window))(?: of (?:my |the |this )?(?P<what>screen|window|whole screen|desktop)| of (?P<what2>this))?(?:,? (?:and )?(?:save|put|keep) (?:it )?(?:on|to|in) (?:my |the )?(?P<where>desktop|downloads|documents|pictures))?|screen ?shot(?: (?:this|my|the)(?: (?P<what3>screen|window))?)?", "mac_shot", {}, False),
    (rf"what(?:'s| is)? ?(?:slowing|dragging|holding)(?: down)? (?:my|the|this) {J.MACW}(?: down)?|why(?:'s| is| does)? (?:my|the|this) {J.MACW} (?:so |being |is |running |run |feel )*(?:slow|laggy|lagging|hot|loud|sluggish|stuck|slow(?:ly)?)(?: today| right now| again)?|(?:my|the|this) {J.MACW} is (?:so |really |very |too |super )*(?:slow|laggy|lagging|hot|loud|sluggish)(?: today| right now| again)?|what(?:'s| is) (?:using|taking|eating)(?: up)? (?:all )?(?:my |the )?(?:memory|ram|cpu|processor)(?: right now)?", "mac_slow", {}, False),
    (r"(?:turn|switch|put) (?:on )?(?:the )?(?P<on>dark|light) mode(?: on)?|(?P<on2>dark|light) mode|(?:put|set|switch|turn) (?:it |the screen )?(?:in|to|into) (?P<on3>dark|light) mode", "mac_dark", {}, True),
    (r"(?:what|which) (?:app|window|program)(?: is| am i)? (?:in front|open in front|in right now|in)(?: right now)?", "mac_front", {}, False), (rf"what can (?:you|jarvis) do (?:on|with) my {J.MACW}|what can i do (?:on|with) (?:my|the|this) {J.MACW}|what (?:works|can i say) on (?:my|the) {J.MACW}", "mac_can", {}, False),
)]
NOT_A_NAME = re.compile(r"(?:to .*|or|only|under|me|you|a|an|the|it|this|that|up|out|off|someone|somebody|everyone|now|back|file|files?|disk|notes?|memory|clipboard|for help|support|in|911|988|112)", re.I)
ALSO = re.compile(r"(?:calendar|notes|reminders|music|mail|messages|photos|home|news|stocks|weather|maps|contacts|clock|settings|system settings|files|finder|books|podcasts|chess|games?|tasks|passwords|dashboard|journal|freeform|tips|numbers|pages|preview|code|time|disk|olympus.*)", re.I)          # also a page or a question of his own: "show me my calendar"
_in = threading.local()
def has(app): return hands.H.on is True and app.strip().lower().removesuffix(" app") in {a.lower() for a in hands.H.apps()}
def base(t, args=False):
    """the job this sentence means without this file"""
    _in.busy = True
    try: m = tools.match(t); return m if args else (m or ("",))[0]
    finally: _in.busy = False
def there(k):
    """do the Mac's Contacts know that name? When macOS does not let me look, or it is slow, the job itself says so"""
    try: return bool(people(k, 8))
    except Refused: return True
def theirs(k):
    """is that somebody out of the Mac's Contacts, and no client or lead of his?"""
    if not known(k, ("contact", "lead")): return there(k)
    if exact(k, ("contact", "lead")): return False
    try: return any(glue(k) in (glue(p["name"]), glue(p["nick"])) for p in people(k, 8))
    except Refused: return False
def client_call():
    from . import tools_call
    return bool(tools_call.live())
ASKS = re.compile(r"(?:(?:are|is|does|did|can|could|will|would|was|were) (?:you|we|he|she|they|it|i|the|my|your|mom|dad|there|this|that)|(?:do|have) (?:you|we|they|i)) |(?:what|where|when|who|why|how)(?:'s| is| are| do| does| did| will| can| was| were| about) |(?:what time|how (?:much|many|long|far|old|soon))(?: \w+)? (?:is|are|do|does|did|will|can|was|were) ", re.I)
FREE, BE = re.compile(r"(?:text|sms|i?message|tell|send|write|dm|whats ?app|make|create|add|take|note|copy|save|remind)\b", re.I), re.compile(r"(?:\b(?:is|are|was|were|be|been|being|am|left|lost|saved|stored|lives?|lies?|work(?:s|ed|ing)?|play(?:s|ed|ing)?|watch(?:ed|ing)?|writ(?:e|ing)|wrote|typ(?:e|ing)|sitting|stuck|running|runs|doing|did|made|have|has|had|got|found|see|saw|it|them|that|this|stuff|everything|something|files?|photos?|pictures?)|'s|'re|'m|\b(?:there (?:is|are|was|were)|there's) .+)$", re.I)
PC, HIS = re.compile(r"\bon (?:my|the) (?:windows )?pc\W*$", re.I), {"mac_note", "mac_remind", "mac_event", "mac_copy"}          # "call Nova_7 on my pc" is for the other computer; the same words inside a note or a message are his text
def early_hands(text):
    if getattr(_in, "busy", False) or (q := context.talk().get("ask")) and q.get("want") in ("text", "words") and time.time() - q["at"] < context.KEEP / 3 and not re.match(r"\W*(?:hang ?up|end (?:the|this) call)\b", str(text), re.I): return None          # he is answering a question with words of his own
    raw = one_line(str(text).replace("’", "'")); here = hands.H.on is True; L = list(ON.finditer(raw))
    if L and not raw[L[-1].end():].strip(" .!?") and FREE.match(J.LEAD.sub("", raw)) and BE.search(raw[:L[-1].start()]): L.pop()          # "text mom the photos are on my Mac": that is what he wants to tell her
    named = bool(L)
    if not here and not named or len(raw) > 2000: return None                                                                       # away from the Mac only what he wants done on the Mac
    clean = lambda s: J.TAIL.sub("", J.LEAD.sub("", s.strip(" .!?"))).strip(" .!?,"); soft = raw[:L[0].start()] + raw[L[0].end():] if named else raw; t, soft = clean(soft), J.LEAD.sub("", soft.strip()).strip(" ,")
    for rx, name, more, must in SAYS:
        if must and not named: continue
        m = rx.match(t) or named and rx.match(clean(raw))                                                                       # "what is slowing my Mac down", "what can you do on my Mac"
        if not m: continue
        if name in ("mac_reach", "mac_discord", "mac_note", "mac_copy") and any(k.startswith("text") and v for k, v in m.groupdict().items()): m = rx.match(soft) or m          # his text as he said it, with its "now", "please" and question mark
        a = dict(more)
        for k, v in m.groupdict().items():
            if v and (k := k.rstrip("234")): a[k] = v.strip(" ,.\"'") if k != "more" else v
        if "more" in a: a["what"] = f"{a['what']}{a.pop('more')}"
        if name == "mac_reach": a["way"] = "facetime audio" if "audio" in a["way"].lower() or re.match(r"(?:voice|audio) face", t, re.I) else "facetime" if re.match(r"face|video", a["way"], re.I) else a["way"]
        if name == "mac_search": a["where"] = ENG.get(a["where"].lower(), a["where"]) if a["where"] not in ENGINES else a["where"]
        if name == "mac_shot": a["what"] = "window" if re.fullmatch(r"window|this", a.get("what") or "", re.I) else "screen"
        if name == "mac_dark": a["on"] = a["on"].lower() == "dark"
        if name == "mac_tab": a["do"] = a["do"].lower()
        if name == "mac_discord_press": a["press"] = "you" if a.get("press") else "me"
        if name == "mac_discord_key": a["mod"] = "control" if "t" in a["mod"].lower() else "command"
        if PC.search(raw) and name not in HIS and "text" not in a: continue
        if "who" in a and (NOT_A_NAME.fullmatch(a["who"]) or re.search(r"\b(?:lead|client|task|next (?:lead|one))\b", a["who"], re.I)): continue
        if name == "mac_hangup" and not t.lower().startswith("hang up") and client_call(): continue                                 # "end the call" with a client: his recap (core/tools_call.py)
        if name == "mac_reach" and " and " in a.get("who", "") and here and (L := several(t)): return "mac_then", {"parts": L}          # "facetime mom and open notes"
        if name in ("mac_reach", "mac_discord") and "text" in a and here and (L := several(t, True)): return "mac_then", {"parts": L}          # "text mom I'm late, then open Spotify"
        if here and (name == "mac_hangup" and not any(x in hands.H.running() for x in TALKS) or name == "mac_discord" and "who" not in a and "discord" not in t.lower() and not any(x.startswith("Discord") for x in hands.H.running())): continue
        if name == "mac_reach" and a["way"] in ("message", "whatsapp") and re.match(r"the ", a["who"], re.I) and not named: continue          # "text the roofer ...": a lead of his (text_tap)
        if name == "mac_discord" and "who" in a: a["who"] = a["who"].lstrip("@")
        return name, a
    if PC.search(raw): return None
    if here:
        if (m := re.match(r"(?:call|ring|hit up)(?: up)? (?P<who>.+?)(?: back| again)?$", t, re.I)):                              # a name he reached on Discord before, or "call him back"
            if HIM.fullmatch(t.split(" ", 1)[1]): l = last(); return (("mac_reach", {"way": "phone", "who": "her"}) if (base(t, True) or ["person"])[0] == "person" and not context.talk().get("things") else None) if not l.get("way") else ("mac_discord", {"do": "call", "who": l["who"]}) if l["way"] == "discord" else ("mac_reach", {"way": l["way"] if l["way"] in ("facetime", "facetime audio") else "phone", "who": l["who"], "to": l["to"]})
            if glue(m["who"]) in friends(): return "mac_discord", {"do": "call", "who": m["who"]}
        if (m := re.fullmatch(rf"(?:call|ring|dial|phone)(?: up)? {ONE}", t, re.I)) and not NOT_A_NAME.fullmatch(m["who"]) and not re.match(r"the ", m["who"], re.I) and theirs(re.sub(r"^my ", "", m["who"], flags=re.I)): return "mac_reach", {"way": "phone", "who": m["who"]}          # only when his Mac's Contacts know that name
        if (m := re.fullmatch(rf"(?:text|message|i?message|sms)(?: to)? {ONE}", t, re.I)) and not NOT_A_NAME.fullmatch(m["who"]) and not re.match(r"the ", m["who"], re.I) and theirs(re.sub(r"^my ", "", m["who"], flags=re.I)): return "mac_reach", {"way": "message", "who": m["who"]}          # "text mom": what it should say is asked
        if m := re.match(r"(?P<how>focus(?: on)?|go to|switch to|jump to|bring up|pull up|show me) (?:the |my )?(?P<app>[\w .&'-]{2,40}?)(?P<w> app)?$", t, re.I):
            go = m["how"].lower() in ("focus", "switch to"); a = installed(m["app"]) if m["w"] or go or has(m["app"]) else None
            if a and (m["w"] or named or go or not ALSO.fullmatch(m["app"]) and not re.match(r"(?:show me|go to) the ", t, re.I) and (m["how"].lower() == "focus on" or base(t) in ("", "app_open"))): return "mac_app", {"app": a}
        if m := re.match(r"(?:open|launch|start)(?: up)? (?P<a>.+)$", t, re.I):
            one = re.sub(r"^(?:the|my) ", "", m["a"], flags=re.I); x = installed(one)
            if x and (named or one.lower().endswith(" app") or not ALSO.fullmatch(one) or base(t) == "app_open"): return "mac_app", {"app": x}
            if not x and one.lower() in J.SITES and not ALSO.fullmatch(one) and one.lower() not in tools_mac.ROOMS: return "mac_site", {"site": one}
            L = [re.sub(r"^(?:the|my|open) ", "", x.strip(), flags=re.I) for x in re.split(r",\s*(?:and )?|\s+and\s+", m["a"]) if x.strip()]
            if len(L) > 1 and all(map(has, L)): return "mac_apps", {"apps": L}
    if here and (L := several(t)): return "mac_then", {"parts": L}
    if named and not J.early_mac(raw):                                                                                       # "pause the music on my Mac", "volume 40 on this computer"
        _in.busy = True
        try: m = tools.match(t)
        finally: _in.busy = False
        if m and tools.TOOLS[m[0]]["group"] == M and m[0] not in ("remember", "recall"): return m if here else ("mac_do", {"text": t})
    return None
def early_hands_(text):
    try: return early_hands(text)
    except Exception as e: store.log("jarvis", f"tools_machands could not read a sentence: {type(e).__name__}", level="warn"); return None          # a fault here never stops the rest of him
def first(): tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_hands_"]; tools.EARLY.insert(0, early_hands_)
first()
