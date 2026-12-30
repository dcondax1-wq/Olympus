"""His own small things: who owes whom a few dollars, links he keeps, a short workout, what he did in numbers; and one sentence that must never be misheard: call 911.
Money here is only written down. Nothing is paid, sent or dialed: a tap does that, on his phone, by him."""
import datetime as dt, random, re
from . import store, tools, tools_everyday as E, tools_handy as H, tools_money as MO, tools_quick as Q
from .tools import Refused, call, tool

ME, PLAN, G = "Missions and memory", "Planning", "Markets and money"; T, N = {"type": "string", "maxLength": 300}, {"type": "number"}; n_ = E.n_


# ------------------------------------------------------------------ help, now
@tool("emergency", "Emergency numbers, one tap away", ME, "read", {"what": T})
def emergency(ctx, what="911"):
    if what == "life": return {"say": "I am glad you said it. You do not have to carry this alone. Tap to call 988 now, or send them a text: somebody answers day and night, and it is free. If you are in danger this minute, call 911.", "sources": [{"title": "Call 988", "url": "tel:988"}, {"title": "Text 988", "url": "sms:988"}, {"title": "Call 911", "url": "tel:911"}]}
    hard = what != "help"; return {"say": ("I cannot dial for you. Tap to call 911 now. Say where you are first. " if hard else "If somebody is hurt or in danger, tap to call 911 now. ") + ("" if hard else "If not: say in your own words what you need, like remind me, find, write, or what is on today."), "sources": [{"title": "Call 911", "url": "tel:911"}, {"title": "Call 988", "url": "tel:988"}]}


# ------------------------------------------------------------------ a few dollars between people
def debts(): return [d for d in store.find("debt", scope="real", limit=2000) if d.get("status") == "open"]
name = lambda s: " ".join(w if w != w.lower() else w.capitalize() for w in re.sub(r"^(?:my) ", "", s.strip(" ."), flags=re.I).split())
@tool("debt_note", "Write down that you lent somebody money, or owe them some", G, "write", {"who": T, "amount": T, "way": {**T, "enum": ["lent", "owe"]}, "why": T}, need=["who", "amount"])
def debt_note(ctx, who, amount, way="lent", why=""):
    c, cur = MO.cents(amount); w = name(who); d = store.put("debt", {"title": f"{w} owes you {MO.usd(c)}" if way == "lent" else f"You owe {w} {MO.usd(c)}", "who": w, "cents": c, "way": way, "why": why.strip(" ."), "status": "open", "day": dt.date.today().isoformat()}, by="owner", source="said"); L = [x for x in debts() if x["who"].lower() == w.lower() and x["way"] == way]
    return {"say": f"Written down: {d['title']}" + (f" for {why.strip(' .')}" if why else "") + "." + (f" With what was open before: {MO.usd(sum(x['cents'] for x in L))}." if len(L) > 1 else ""), "items": [d]}
@tool("debt_done", "Somebody paid you back, or you paid them", G, "write", {"who": T, "amount": T, "way": {**T, "enum": ["lent", "owe"]}}, need=["who"])
def debt_done(ctx, who, amount="", way="lent"):
    w = name(who); L = sorted((x for x in debts() if x["who"].lower() == w.lower() and x["way"] == way), key=lambda x: x["day"]); left = MO.cents(amount)[0] if amount else sum(x["cents"] for x in L); was = left
    if not L: raise Refused(f"I have no open money with {w} on file.", "bad_input")
    for x in L:
        if left <= 0: break
        n = min(left, x["cents"]); left -= n; rest = x["cents"] - n; store.put("debt", {"cents": rest or x["cents"], "status": "open" if rest else "paid", **({"title": f"{w} owes you {MO.usd(rest)}" if way == "lent" else f"You owe {w} {MO.usd(rest)}"} if rest else {})}, id=x["id"], by="owner")
    still = sum(x["cents"] for x in debts() if x["who"].lower() == w.lower() and x["way"] == way); return {"say": f"{'Got' if way == 'lent' else 'Paid'}: {MO.usd(was - max(left, 0))}. " + (f"Still open: {MO.usd(still)}." if still else f"You and {w} are even.") + (f" That was {MO.usd(left)} more than was open." if left > 0 else ""), "left": still}
@tool("debts_show", "Who owes you a few dollars, and whom you owe", G, "read", {"way": {**T, "enum": ["lent", "owe", "both"]}})
def debts_show(ctx, way="both"):
    L = debts(); a, b = ({} , {}); [(a if x["way"] == "lent" else b).__setitem__(x["who"], (a if x["way"] == "lent" else b).get(x["who"], 0) + x["cents"]) for x in L]; f = lambda D: ", ".join(f"{w} {MO.usd(c)}" for w, c in sorted(D.items(), key=lambda t: -t[1]))
    say = [f"They owe you: {f(a)}." if a and way != "owe" else "", f"You owe: {f(b)}." if b and way != "lent" else ""]; inv = call("who_owes", {}, ctx["agent"], ctx["mission"], ctx["step"]) if way != "owe" else {}
    return {"say": " ".join(s for s in say if s) + (f" Invoices: {inv['say']}" if a and inv.get("items") else inv.get("say", "") if not (a and way != "owe" or b and way != "lent") else "") or "You owe nobody anything that I know of.", "items": [*L, *(inv.get("items") or [])][:20]}
@tool("spent_day", "What you spent on one day", G, "read", {"day": T})
def spent_day(ctx, day="today"):
    d = H.day_of(day) or dt.date.today(); P = [p for p in MO.done(MO.pays()) if p["cents"] < 0 and p["is"] != "move" and str(p["date"])[:10] == d.isoformat()]
    return {"say": (f"{MO.usd(-sum(p['cents'] for p in P))} {H.nice(d)}: " + "; ".join(f"{p['text']} {MO.usd(-p['cents'])}" for p in P[:6]) + "." if P else f"Nothing is written down as spent {H.nice(d)}. Say: I spent 12 dollars on lunch."), "cents": -sum(p["cents"] for p in P), "items": P[:12]}
@tool("budget_say", "Set a budget for a month, said the other way round", G, "write", {"what": T, "amount": T}, need=["what", "amount"])
def budget_say(ctx, what, amount): return call("budget_note", {"what": what, "amount": amount}, ctx["agent"], ctx["mission"], ctx["step"])


# ------------------------------------------------------------------ links he keeps
@tool("link_keep", "Keep a link to find it again", ME, "write", {"url": T, "title": T}, need=["url"])
def link_keep(ctx, url, title=""):
    u = url.strip(" ."); u = u if re.match(r"https?://", u) else "https://" + u; host = re.sub(r"^https?://(?:www\.)?", "", u).split("/")[0]; r = store.put("link", {"title": title.strip(" .") or host, "url": u}, key=u, by="owner", source="said"); return {"say": f"Kept: {r['title']}. Say show my links to see them all.", "items": [r], "sources": Q.link(r["title"], u) if u.startswith("https://") else []}
@tool("links_show", "The links you kept, the newest first", ME, "read", {"about": T})
def links_show(ctx, about=""):
    L = [r for r in store.find("link", scope="real", limit=2000) if not about or about.lower() in f"{r['title']} {r['url']}".lower()]
    if not L: raise Refused("No link is kept" + (f" about {about}" if about else "") + ". Say: save this link, and the address.", "bad_input")
    return {"say": f"{n_(len(L), 'link')}: " + ", ".join(r["title"] for r in L[:4]) + (". The newest four are below." if len(L) > 4 else "."), "items": L[:20], "sources": [s for r in L[:4] if r["url"].startswith("https://") for s in Q.link(r["title"], r["url"])]}


# ------------------------------------------------------------------ the body
MOVES = ("squats", "push-ups, on your knees if you like", "lunges, one leg after the other", "a plank", "jumping jacks, or marching if your knees mind", "glute bridges", "mountain climbers", "a wall sit", "dips on a chair", "high knees")
@tool("workout", "A short workout without any equipment, as long as you say", ME, "read", {"minutes": N})
def workout(ctx, minutes=10):
    n = int(min(max(minutes, 4), 60)); r = random.Random(dt.date.today().toordinal()); L = r.sample(MOVES, 5); rounds = max(1, round((n - 2) / 5)); return {"say": f"{n} minutes, nothing needed. One minute easy to warm up. Then " + ("once" if rounds == 1 else f"{rounds} times") + f" through this, 40 seconds each and 20 seconds rest: {'; '.join(L)}. One minute slow to end. Stop if something hurts. Say: set a timer for {n} minutes, and after it: I did a workout.", "moves": L, "rounds": rounds}
SAYS = {"home": "Good to have you back. Say what did I miss, or what is left for today.", "lang": "I speak English here. A sentence in another language is one tap away: say translate, the words, and to which language.", "better": "Then I got it wrong. Say it once more in other words, or say what should have come out, and I keep that with the answer.", "honest": "I only say what is written here or what a page says, and I name it. When I do not know something, I say so. Ask how do you know that after any answer.", "ache": "I am no doctor. Water, a break from the screen and fresh air help with most headaches. If it is the worst one ever, comes with a stiff neck, fever, weakness or trouble speaking, that is an emergency: say call 911.",
        "timer": "A timer here cannot pause. Say stop the timer, and later set a new one for the time that was left.", "scan": "Drop the file here or tap the plus: a photo, a PDF, a table or a paper. I read it with you.", "show": "What should I show you? For example: my tasks, my notes, my lists, my projects, my drafts.", "pick": "Between what? Say: pick one of tea, coffee or water."}
@tool("say_plain", "One plain sentence where no tool fits", ME, "read", {"what": T}, need=["what"])
def say_plain(ctx, what): return {"say": SAYS.get(what, "Say it once more in other words, and I try again.")}


@tool("likes", "What you told me about somebody: what they like, want or cannot stand", ME, "read", {"what": T}, need=["what"])
def likes(ctx, what):
    w = re.sub(r"^my ", "", what.strip(), flags=re.I); M = [m for m in store.find("memory", w, limit=60) if m.get("state") != "old" and re.search(rf"\b{re.escape(w)}\b", m["text"], re.I)]; M.sort(key=lambda m: not re.search(r"\b(?:lik|lov|hat|want|prefer|enjoy|allerg|favou?rite)", m["text"], re.I))
    if not M: raise Refused(f"You have not told me what {what.strip()} likes. Say: remember that {what.strip()} likes tea.", "bad_input")
    return {"say": " ".join(m["text"].rstrip(".") + "." for m in M[:4]), "items": M[:10]}


# ------------------------------------------------------------------ how people say it
P = r"(?P<who>(?:my )?[\w'-]+(?: (?-i:[A-Z][\w'-]+))?)"; P2, P3 = P.replace("<who>", "<who2>"), P.replace("<who>", "<who3>"); AM, AM2 = rf"(?P<amount>{Q.AM})", rf"(?P<amount2>{Q.AM})"; UR = r"(?:https?://)?[a-zA-Z0-9][\w.-]*\.[a-zA-Z]{2,8}(?:/\S*)?"; DAY = H.DAY
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (r"(?:please )?(?:call|dial|ring|phone|get) (?:911|9 1 1|nine one one|an ambulance|the (?:police|ambulance|fire (?:department|brigade|men)))(?: now| please)?|(?:this is an |it'?s an )?emergency|(?:there(?:'s| is) )?(?:a )?fire|help me,? (?:now|please)|i(?:'m| am) (?:having a heart attack|hurt|bleeding|in danger)", "emergency", {}), (r"i (?:want|am going|'?m going) to (?:die|kill myself|hurt myself|end (?:it|my life))|i(?:'m| am) (?:feeling )?suicidal|i (?:do not|don'?t) want to live(?: anymore)?", "emergency", {"what": "life"}), (r"i need (?:some )?help|help me|can you help(?: me)?|i need you", "emergency", {"what": "help"}),
    (rf"i (?:just )?(?:lent|loaned) {P} {AM}(?: (?:for|because) (?P<why>.+))?|{P2} owes me {AM2}(?: for (?P<why2>.+))?|{P3} borrowed (?P<amount3>{Q.AM})(?: from me)?(?: for (?P<why3>.+))?", "debt_note", {"way": "lent"}), (rf"i owe {P} {AM}(?: for (?P<why>.+))?|i borrowed {AM2} from {P2}(?: for (?P<why2>.+))?", "debt_note", {"way": "owe"}),
    (rf"{P} (?:paid me back(?: (?:the |my )?(?:money|{AM}))?|(?:gave me back|returned) (?:the |my )?(?:money|{AM2}))", "debt_done", {"way": "lent"}), (rf"i (?:just )?(?:paid (?:back {P}|{P2} back)|gave {P3} (?:the |their )?money back)(?: {AM})?", "debt_done", {"way": "owe"}),
    (r"(?:who|does (?:any|some)(?:one|body)) owes?(?: me)?(?: any| some)?(?: money)?|who (?:has not|hasn'?t|did not|didn'?t) (?:paid|pay)(?: me)?(?: yet)?", "debts_show", {"way": "lent"}), (r"(?:how much|what|who|whom|who all) do i owe(?: (?:people|money|anyone|anybody|everyone))?(?: money)?(?: to)?|(?:show |list )?my debts?|who do i owe money(?: to)?", "debts_show", {"way": "owe"}),
    (rf"(?:how much|what) (?:did|have) i (?:spend|spent) (?P<day>{DAY})", "spent_day", {}), (rf"(?:set|make|give me|i want) (?:a |my )?(?:monthly )?budget (?:of |to )?{AM}(?: a month| per month)? for (?P<what>[\w ]+)|(?:set|make) (?:a |my )?(?P<what2>[\w ]+) budget (?:of |to |at )?{AM2}(?: a month| per month)?", "budget_say", {}), (r"what (?:am i|are we|do i|do we) pay(?:ing)?(?: for)?(?: every month| each month| monthly| a month)?|(?:show |list )?my (?:monthly )?(?:subscriptions|fixed costs|bills)", "recurring_show", {}),
    (rf"(?:save|keep|bookmark|remember)(?: me)?(?: this| the)?(?: (?:link|site|page|address|url|website))?:? (?P<url>{UR})(?: (?:as|called|named) (?P<title>(?!an? source|the source|proof|evidence).+))?", "link_keep", {}), (r"(?:show |list |open |what are )?(?:me )?my (?:saved |kept )?(?:links|bookmarks)(?: about (?P<about>.+))?", "links_show", {}),
    (rf"read (?:this (?:page|site|link):? )?(?P<url>https?://\S+)", "page_test", {}),
    (r"(?:e-?mail|write to) (?P<lead>(?-i:[A-Z])[\w'-]+(?: (?-i:[A-Z][\w'-]+))? (?:about|regarding) .+)", "mail_write", {}),
    (r"i(?:'ve| have)? (?:just )?parked(?: the car| my car| the truck| the van)? (?P<where>(?:on|in|at|by|near|behind|next to|under|outside|level|row|section) ?.+)", "put_down", {"what": "car"}), (r"where (?:did i park|is my car|is the car)(?: the car| my car)?", "put_where", {"what": "car"}),
    (r"wake me(?: up)? in (?P<length>(?:an? |\d+ |half an )(?:minutes?|mins?|hours?|hour)(?: and .+)?)", "timer_set", {"title": "Wake up"}), (r"how (?:much time|long)(?: is| do i have)? (?:left )?(?:on|for) (?:the |my )?[\w ]+|how long (?:is|has) (?:the |my )?[\w ]+ (?:timer )?left", "timer_left", {}), (r"pause (?:the |my )?(?:timer|alarm|countdown)", "say_plain", {"what": "timer"}),
    (r"(?:give me |i want |suggest |do |what(?:'s| is) )?(?:a |an )?(?:good |quick |short |easy )?(?:(?P<minutes>\d+)[- ]minutes? )?(?:home )?workout(?: (?:for )?(?:today|now|at home))?", "workout", {}), (r"(?:log|note|add|track) (?:my |a )?workout[:,]? ?(?P<what>.+)", "did_it", {}), (r"how (?:much|long|well|many hours) (?:did|have) i (?P<what>sleep|slept|run|ran|walk|walked|read|swim|bike|train|study)(?: (?P<when>today|yesterday|this week|last week|this month|last night))?", "did_often", {}), (r"i have (?:a |got a )?(?:bad |terrible )?(?:headache|migraine)|my head hurts", "say_plain", {"what": "ache"}),
    (r"what does (?P<what>(?!(?:this|that|it|he|she|edith|friday|jarvis)\b)(?:my )?[\w'-]+(?: (?-i:[A-Z][\w'-]+))?) (?:like|love|hate|want|prefer|enjoy)", "likes", {}), (r"what (?:day|time) is it(?: now| today| right now)?", "time_now", {}), (r"forget (?:that|it|about it)|scratch that|(?:never mind|forget) what i (?:just )?said", "undo_last", {}),
    (r"what(?:'s| is| does) my week (?:like|look like|looking like)|what does (?:my|the|this) week look like|how (?:does|do|is) (?:my|the|this) week (?:look|looks|looking|shaping up)|(?:show |give |tell |how is )?(?:me )?my week(?: looking| ahead)?", "due_show", {"when": "this week"}), (r"(?:write|make|give me)(?: me)? (?:a |my )?(?:short )?(?:report|summary|recap) (?:about|of|on|for) (?:this|the|my) week|(?:my )?week(?:ly)? (?:report|summary|recap)", "how_am_i", {}),
    (r"i(?:'m| am) (?:running |going to be |gonna be )?late", "letter_make", {"kind": "late"}), (r"i(?:'m| am) (?:back )?home|i(?:'m| am) back", "say_plain", {"what": "home"}), (r"(?:speak|talk|answer)(?: to me)?(?: in)? (?:spanish|french|german|italian|greek|portuguese)|habla espa[nñ]ol|do you speak \w+", "say_plain", {"what": "lang"}),
    (r"you(?:'re| are) (?:useless|stupid|dumb|bad|terrible|no help|not helping|wrong)|(?:that|this|it) (?:did(?:n't| not)|does(?:n't| not)) (?:work|help)|not what i (?:asked|meant|wanted)(?: for)?", "say_plain", {"what": "better"}), (r"be honest|tell me the truth|who told you(?: that)?|do you lie", "say_plain", {"what": "honest"}), (r"scan (?:this|a|my) .+|(?:upload|add) (?:a |my |this )?(?:file|document|photo|picture)", "say_plain", {"what": "scan"}), (r"show me(?: more| something)?", "say_plain", {"what": "show"}), (r"(?:pick|choose|decide)(?: one)? for me|which one is (?:best|better)", "say_plain", {"what": "pick"}),
    (r"surprise me|teach me something(?: new)?|tell me something(?: new| i don't know)?", "on_this_day", {}), (r"(?:what time|when) (?:does|do|is) (?P<what>(?!the (?:sun|moon|market|stock)|my |the next )[\w' &]+?) (?:open|close)(?:s|d)?(?: today| tomorrow| tonight)?|is (?P<what2>(?!.*\b(?:market|task|project|mission|incident|invoice|bug|account|trade|position|ticket|issue|deal|quote|tab|window|file|page|site|website|app|door|pr|request|case)s?\b|this |that |it |my |anything |everything )[\w' &]+?) (?:open|closed)(?: today| now| right now| on sunday)?", "near_me", {}),
)]
FIRST = {"emergency", "likes", "time_now", "mail_write", "debt_note", "debt_done", "debts_show", "spent_day", "link_keep", "links_show", "say_plain", "due_show", "undo_last", "put_down", "put_where", "how_am_i", "recurring_show"}; ALONE = {"letter_make", "say_plain", "workout", "on_this_day", "near_me"}
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_own"]
def early_own(text): return E.everyday(text, [x for x in _new if x[1] in FIRST and x[2].get("what") not in ("show", "pick", "better")])
tools.EARLY.insert(0, early_own)                                           # "call 911" is nobody's appointment
E.SAY += [x for x in _new if not any(x[0].pattern == y[0].pattern for y in E.SAY)]
