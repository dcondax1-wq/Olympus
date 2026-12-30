"""One call, from picking up to the work that follows (X18): a card with what to ask, the last offer, free times and the papers; what he types during the call; at the end the recap and the work.
Only what was really agreed becomes work: a "maybe" stays a thought, a client who wants to decide later gets no quote and no brief, and a day that can mean two days is asked, not guessed.
JARVIS records nothing: the note is what he writes. The records are the ones the rest already uses: the call itself, recap_write (core/tools_next.py), call_work and split_call (core/tools_flag.py)."""
import datetime as dt, re, time
from . import context, missions, search as S, store, tools, tools_accounts as A, tools_day as D, tools_flag as F, tools_next as N, when as clock
from .tools import Refused, tool

T = {"type": "string"}; AG = "Agency"; n_ = A._n; fn = lambda name: tools.TOOLS[name]["fn"]
def live():
    """the call he is on, or None; one he forgot to end counts for four hours"""
    return next((c for c in sorted(store.find("call", scope="real", limit=300, status="live"), key=lambda c: -c["made"]) if time.time() - c["made"] < 4 * 3600), None)
def who_is(c): return store.get(c.get("contact") or "") or {}
def card(ctx, c, p):
    """what he needs in sight while they talk. Every line is from his records; an empty part says so"""
    from .tools_ready import _ver, papers
    b = fn("call_ready")(ctx, p["name"]); g = papers(p); offer = store.get(b.get("offer") or ""); old = [x for x in g["call"] if x["id"] != c["id"]]
    ask = list(dict.fromkeys([q for x in old for q in x.get("open") or []] + (b.get("objections") or []) + (b.get("questions") or [])))[:5]
    try: note = A._need_calendar(); free = [clock.say(dt.datetime.fromtimestamp(a).astimezone()) for a, _ in A.free(30, 7)[:4]]
    except Refused as e: note, free = f" {e}", []
    doc = [x for k in ("draft", "file", "brief") for x in g[k] if not x.get("image") and not x["title"].startswith("Recap")][:4]
    if not offer: offer = max((x for x in g["file"] if re.search(r"proposal|quote|offer", missions.name(x), re.I)), key=lambda x: (_ver(x), S.day(x)), default=None)
    return {"with": D.full(p), "ask": ask, "last_talk": F.cut(F.words_of(old[0]), 220) if old else "", "offer": {"id": offer["id"], "title": missions.name(offer), "price": offer.get("price") or ""} if offer else None, "free": free, "calendar": note.strip(), "papers": [{"id": x["id"], "title": missions.name(x), "kind": x["kind"]} for x in doc], "promised": [t["title"] for t in g["task"][:4]], "recording": "off", "lines": [x["text"] for x in c.get("lines") or []], "settle": settle(c)}
def show(ctx, c, p, first=""):
    k = card(ctx, c, p); return {"say": first + (f"Ask: {' '.join(k['ask'][:3])} " if k["ask"] else "") + (f"Last offer: {k['offer']['title']}{', $' + format(k['offer']['price'], ',') if isinstance(k['offer']['price'], (int, float)) else ''}. " if k["offer"] else "No offer was made yet. ") + (f"Free: {', '.join(k['free'][:3])}. " if k["free"] else k["calendar"] + " " if k["calendar"] else "") + "I record nothing: write \"note: …\" for what they say, and \"the call is over\" at the end.", "card": k, "call": c, "items": [c, *k["papers"]], "recording": "off"}


# ------------------------------------------------------------------ a day that can mean two days
def days_of(s, now=None):
    """[(date, words)] a sentence can mean: one = clear, two = he has to say which, none = no day was named"""
    t = (now or A._now()).date(); low = s.lower(); W = [m for m in re.finditer(rf"\b(?:(next|this|on|by) )?({'|'.join(clock.DAYS)})\b", low)]
    if len(W) == 2 and re.search(r"\bor\b", low[W[0].end():W[1].start()]): return [(clock._weekday("on", clock.DAYS.index(m[2]), t), m[2]) for m in W]
    if W and W[0][1] == "next" and (a := clock._weekday("on", clock.DAYS.index(W[0][2]), t)) and a - dt.timedelta(a.weekday()) == t - dt.timedelta(t.weekday()): return [(a, "this week"), (a + dt.timedelta(7), "the week after")]
    if m := re.search(r"\b(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\b", low):
        a, b = int(m[1]), int(m[2]); L = [x for x in ((a, b), (b, a)) if 1 <= x[0] <= 12 and 1 <= x[1] <= 31]; out = []
        for mo, d in dict.fromkeys(L):
            try: x = dt.date(t.year, mo, d); out.append((x if x >= t else x.replace(year=t.year + 1), m[0]))
            except ValueError: pass
        return out
    if m := re.search(r"\b(?:the|on|by) (?:the )?(\d{1,2})(?:st|nd|rd|th)\b(?! (?:of|page|version|round))", low):
        x = next((x for i in range(62) if (x := t + dt.timedelta(i)).day == int(m[1])), None); return [(x, m[0])] if x else []
    w = clock.at(s, now or A._now()); return [(w.start.date(), w.words)] if w else []
def settle(c):
    """the promises whose day can mean two days -> [{"text", "choices": [iso]}]; what he already answered is out"""
    said = c.get("settled") or {}; base = c.get("began"); base = dt.datetime.fromisoformat(base) if base else None
    return [{"text": s, "choices": [d.isoformat() for d, _ in L]} for s in F.split_call(c)["promised"] if s not in said and len(L := days_of(s, base)) > 1]
def day_(iso): return F.nice(dt.date.fromisoformat(iso[:10]))


# ------------------------------------------------------------------ the call
@tool("call_start", "Open the card for the call you are on: what to ask, the last offer, free times, their papers", AG, "write", {"who": T}, hear=[r"^(?:start|begin|open) (?:the |a |my )?call with (?P<who>.+?)(?: now)?$", r"^i(?:'m| am) (?:now )?(?:on (?:the|a) (?:call|phone)|calling|talking) (?:with |to )?(?P<who>.+?)(?: now| right now)?$", r"^(?P<who>[\w' ]{2,40}?) is (?:on the (?:phone|line)|calling(?: me)?)(?: now)?$", r"^(?:show|open)(?: me)? the (?:call card|card for (?:this|the|my) call)$"])
def call_start(ctx, who=""):
    c = live(); e = None
    if not who and c: return show(ctx, c, who_is(c), f"You are on the call with {who_is(c).get('name')}. ")
    if not who and not ((e := D.event("", days=1)) and (who := next((p["name"] for p in store.find("contact", scope="real", limit=5000) if D.about(e, p)), ""))): raise Refused("Who is on the phone?", "which", slot="who")
    p, ask = D.person(who)
    if ask: return ask
    if c and who_is(c).get("id") == p["id"]: return show(ctx, c, p, f"You are already on this call since {clock.say(c['made']).split(', ')[-1]}. ")
    if c: raise Refused(f"You are still on the call with {who_is(c).get('name')}. Say \"the call is over\" first, then I open this one.", "conflict")
    now = A._now().isoformat(timespec="minutes"); c = store.put("call", {"title": f"Call with {p['name']}", "text": "", "at_time": now, "began": now, "minutes": 0, "way": "out", "status": "live", "outcome": "", "contact": p["id"], "lines": [], "open": [], "next": "", "recording": "off"}, client=p["client"], source="typed during the call", by=ctx["agent"]); store.link(c["id"], p["id"], "with")
    return show(ctx, c, p, f"The card for {D.full(p)} is open. ")


@tool("call_line", "Write down what was just said on the call", AG, "write", {"text": {"type": "string", "maxLength": 2000}}, need=["text"], hear=[r"^(?:note|write down|add|put)(?: this| that)? (?:for|on|to|from) (?:the|this) call(?::| that)? (?P<text>.+)$", r"^call notes?: (?P<text>.+)$"])
def call_line(ctx, text):
    c = live()
    if not c: raise Refused("You are not on a call now. Say \"start the call with\" and the name, or \"log a call with\" the name and what came out.", "not_ready")
    if context.temporary(): raise Refused("This talk is not kept, so I write nothing down. Turn it off to take notes.", "not_ready")
    s = store.clean(text).strip(); s = s[:1].upper() + s[1:] + ("" if s[-1:] in ".!?" else "."); L = [*(c.get("lines") or []), {"text": s, "when": time.time()}]; c = store.put("call", {"lines": L, "text": " ".join(x["text"] for x in L)}, id=c["id"], source="typed during the call", by="owner")
    w = next((x for x in settle(c) if x["text"] in s), None); return {"say": "Noted." + (f" Ask before you hang up: is that {' or '.join(day_(x) for x in w['choices'])}?" if w else ""), "call": c, "lines": len(L), "items": [c]}


@tool("call_end", "End the call: the recap as a draft, and the work that was really agreed, for your yes", AG, "write", {"call": T, "day": T}, hear=[r"^(?:the|this|my) (?:call|phone call) (?:is|was) (?:over|done|finished)$", r"^(?:end|finish|close) (?:the|this|my) call$", r"^(?:i|we) (?:just )?hung up$", r"^(?:we(?:'re| are)|i(?:'m| am)) (?:done|finished) (?:with|on) the call$"])
def call_end(ctx, call="", day=""):
    c = store.get(call) if call else live()
    if not c or c["kind"] != "call": raise Refused("You are not on a call now.", "not_ready")
    p = who_is(c); first = (p.get("name") or "they").split(" ")[0]
    if c.get("status") == "live": c = store.put("call", {"status": "ended", "minutes": max(1, round((time.time() - c["made"]) / 60)), "outcome": "talked" if c.get("text") else "nothing written down"}, id=c["id"], by=ctx["agent"])
    if not c.get("text"): return {"say": f"The call with {p.get('name')} is over: {n_(c['minutes'], 'minute')}. You wrote nothing down, so there is no recap and no work. Say \"log a call with {first}:\" and what came out, if there was something.", "call": c, "items": [c], "work": []}
    if day and (w := next(iter(settle(c)), None)): c = store.put("call", {"settled": {**(c.get("settled") or {}), w["text"]: day}}, id=c["id"], by="owner")
    if w := next(iter(settle(c)), None):
        return {"say": f"The call is over. One thing first: \"{w['text']}\" Is that {' or '.join(day_(x) for x in w['choices'])}?", "call": c, "items": [c], "work": [], "ask": {"tool": "call_end", "args": {"call": c["id"]}, "slot": "day", "choices": [{"id": x, "title": day_(x)} for x in w["choices"]]}}
    q = F.split_call(c); r = fn("recap_write")(ctx, call=c["id"]); W = F.plan(c); store.put("call", {"open": [s for s in q["maybe"] + q["later"]]}, id=c["id"], by=ctx["agent"])
    out = {"call": store.get(c["id"]), "recap": r["draft"]["id"], "work": W, "deferred": q["later"], "thoughts": q["maybe"], "items": [c, r["draft"]], "recording": "off"}; body = f"{n_(len(W), 'thing')} to do: {'; '.join(x['title'].rstrip('.') + (' by ' + day_(x['due']) if x['due'] else ', no day was said') for x in W)}. " if W else "Nothing was agreed that is work. "
    head = f"The call with {p.get('name')} is over, {n_(c['minutes'], 'minute')}. The recap is a draft, nothing is sent. "
    if q["later"]: head += f"They want to decide later (\"{F.cut(q['later'][0], 90)}\"), so I make no brief and no quote. "
    if q["maybe"]: body += f"Only a thought, so not in it: {' '.join(q['maybe'][:2])} "
    return {**out, "say": head + body + ("Shall I put it in your tasks?" if W and q["later"] else "Shall I make the tasks, the brief and the quote?" if W else ""), **({"ask": {"tool": "call_work", "args": {"who": c["id"]}, "yes": {}}} if W else {})}


@tool("call_recording", "Why JARVIS does not record a call, and what he does instead", AG, "read", {}, hear=[r"^(?:record|start recording|turn on (?:the )?recording (?:of|for)|can you record) (?:this|the|my|our) (?:phone )?(?:call|meeting|conversation)(?: with .+)?$", r"^(?:start|turn on) (?:the )?recording$"])
def call_recording(ctx): return {"say": "I do not record calls: recording is off, and in many places everybody on the line has to agree first. Write \"note: …\" while you talk and I make the recap from that.", "recording": "off"}
