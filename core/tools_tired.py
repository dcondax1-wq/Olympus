"""How a tired person talks on the phone: half sentences, typing slips, a sigh in front. Most of it is wording that leads to tools which are here already;
the few small tools below answer what nothing else did. Nothing is sent, booked or paid, and what is not on file is said to be not on file."""
import datetime as dt, json, re, time
from . import brain, connections as C, context, planner, store, tools, tools_everyday as E, tools_handy as H, tools_lists as L_, tools_money as MO, when as clock
from .tools import Refused, call, tool
from .tools_core import when

ME, PLAN, G, AG = "Missions and memory", "Planning", "Markets and money", "Agency"; T, N = {"type": "string", "maxLength": 300}, {"type": "number"}; n_ = E.n_
go = lambda ctx, name, **a: call(name, a, ctx["agent"], ctx["mission"], ctx["step"])
hm = lambda x: f"{x:%I:%M %p}".lstrip("0").replace(":00 ", " ")
L_.SAYS.update({"fine": "All right.", "gone": "It happens. Say it when it comes back; I am here.", "park": "I cannot text you, and I do not see when you park. Ask me for the address when you stand still, and I say it.",
    "there": "I do not see where you are. Say: say that again, when you are there.", "other": "Nothing is open to choose from right now. Say the name of the one you mean.", "faster": "Tell me what should go quicker: a task, a website or a routine. Say its name.",
    "fortnight": "Every other week I cannot keep. Every week works: say, remind me every Friday to back up.", "past": "That day is over. Say when I should remind you instead, like: remind me tomorrow at 9.",
    "good": "Good.", "hour": "There is no such hour. Say it like: remind me at 11 PM.", "love": "Good to hear. I am here whenever you need me.", "break": "Then take one. Say: set a timer for 15 minutes, and I call you back."})


# ------------------------------------------------------------------ the few things that were missing
@tool("late_for", "You are late for your next appointment: a message to the person, ready for you", PLAN, "write", {"late": T, "what": T})
def late_for(ctx, late="", what=""):
    D = [e for e in E.coming_up() if C.epoch(e["start"]) < time.time() + 86400]; e = next((e for e in D if what and re.search(rf"\b{re.escape(what)}\b", e["title"], re.I)), D[0] if D else None)
    if not e: raise Refused("I see no appointment in the next 24 hours. Say who is waiting, like: write Sam that I am late.", "bad_input")
    if not late: raise Refused(f"{e['title']}, {clock.say(C.epoch(e['start']))}. How many minutes late?", "which", slot="late", want="text", args={"what": what})
    m = clock.minutes(late) or int((re.search(r"\d+", late) or [0])[0])
    if not m: raise Refused("How many minutes late? Say a number.", "bad_input")
    who = (e.get("with") or [""])[0]; r = go(ctx, "message_write", who=who, text=f"I am running about {m} minutes late. Sorry about that") if who and context.named(who, ("contact",)) else None
    return {**(r or {}), "say": f"{e['title']} would start for you at {hm(dt.datetime.fromtimestamp(C.epoch(e['start']) + m * 60))}. " + (r["say"] if r else "I know nobody in it, so I wrote no message.")}
@tool("left_over", "What is left of your money after the bills of the next 30 days, from what you wrote down", G, "read", {"amount": T, "what": T})
def left_over(ctx, amount="", what=""):
    B = [b for b in store.find("balance", scope="real", limit=500) if not b["owe"] and b["currency"] == "USD"]; end = (dt.date.today() + dt.timedelta(30)).isoformat()
    if not B: raise Refused("I do not know what is in your account, so I cannot say. Tell me once, like: my checking has 900 dollars, and ask again.", "not_ready")
    S = [s for s in store.find("subscription", limit=2000) if s.get("cents") and dt.date.today().isoformat() <= str(s.get("next") or "")[:10] <= end and s.get("status") not in ("off", "gone", "cancelled")]
    have, out, c = sum(b["cents"] for b in B), sum(abs(s["cents"]) for s in S), MO.cents(amount)[0] if amount else 0; left = have - out - c; u = MO.usd
    say = f"You wrote down {u(have)}{'' if (d := min(b['day'] for b in B)) == dt.date.today().isoformat() else f', on {dt.date.fromisoformat(d):%B} {int(d[-2:])}'}. " + (f"Bills of the next 30 days: {u(out)}. " if S else "No bill with a day is on file. ")
    return {"say": say + (f"After {u(c)}{' for the ' + what if what else ''} " if c else "That leaves ") + (("" if not c else "it leaves ") + (u(left) + "." if left >= 0 else f"minus {u(-left)}: it does not fit.")) + " Food, gas and anything not written down is not in this.", "left": left, "items": [*B, *S][:20]}
@tool("bill_paid", "You paid a bill: its task is ticked off, and the money is written down when the amount is known", G, "write", {"what": T, "amount": T}, need=["what"])
def bill_paid(ctx, what, amount=""):
    w = context.words(re.sub(r"\b(?:the|my|bill)\b", " ", what, flags=re.I)); t = next((t for t in store.find("task", scope="real", limit=2000) if t.get("status") != "done" and w and re.search(r"\b(?:pay|bill|invoice)\b", t["title"], re.I) and all(x in t["title"].lower() for x in w)), None)
    said = [go(ctx, "task_done", task=t["id"])["say"]] if t else []; name = " ".join(w) or what
    if amount: said.append(go(ctx, "money_out", amount=amount, what=name)["say"])
    if not said: raise Refused(f"How much was {name}?", "which", slot="amount", want="text", args={"what": what})
    return {"say": " ".join(said) + ("" if amount else f" The amount is not written down. Say: I spent 20 dollars on {name}."), "items": [t] if t else []}
WIDE = "what you do and where, in the first line; one button that is always the same: call, book or ask; opening hours and the area you serve; real photos of your own work; two or three real reviews with a name"
SORTS = (("dentist|dental|doctor|clinic|vet", "how to become a new patient, insurance, an emergency line, who will treat them"), ("plumb|electric|roof|hvac|handyman|garage", "a phone number that calls with one tap, emergencies day and night if you do them, what a visit costs, a photo of each finished job"),
    ("coffee|cafe|restaurant|baker|pizza|food|bar", "the menu as text with prices, hours on the first screen, a map, how to order"), ("groom|salon|hair|barber|nail|spa", "a booking page, prices for each service, before and after photos"), ("garden|landscap|lawn|clean", "a request form with three questions, the towns you serve, before and after photos"))
@tool("site_tips", "What belongs on a small business website, or ideas for one, from a plain checklist", AG, "read", {"what": {**T, "enum": ["needs", "ideas", "name", "crowded", "home"]}, "about": T})
def site_tips(ctx, what="needs", about=""):
    own = next((s for h, s in SORTS if re.search(h, about, re.I)), ""); end = " This is a plain checklist, not a look at your page."
    if what == "crowded": return {"say": "Keep one headline, one photo and one button on the first screen. Everything else moves down or to its own page; what nobody would miss goes. Say: check the homepage, and I look at the real one." }
    if what == "name": return {"say": f"Three plain ways to name {'a ' + about if about else 'it'}: the street or town it is in; the name of the person behind it; the one thing people come for. Say each aloud, spell it on the phone once, and check that the web address is free."}
    if what == "home": return {"say": f"In this order: {WIDE}." + end}
    if what == "ideas": I = (own or WIDE).split(", " if own else "; ")[:3]; return {"say": "Three things worth building: " + "; ".join(f"{i}, {x}" for i, x in enumerate(I, 1)) + "." + end}
    return {"say": (f"For this kind of business: {own}. " if own else "") + f"And what every small site needs: {WIDE}." + end}
def spot(t): m = re.fullmatch(r"(\d{1,2})(?::(\d\d))? ?([ap])?\.?m?\.?", t.strip().lower()); return m and int(m[1]) < 24 and (int(m[1]) % 12 + 12 * (m[3] == "p") if m[3] else int(m[1])) * 60 + int(m[2] or 0) if m else None
@tool("time_apart", "How long it is between two times of a day", ME, "read", {"a": T, "b": T}, need=["a", "b"])
def time_apart(ctx, a, b):
    x, y = spot(a), spot(b)
    if x is None or y is None: raise Refused("Say two times, like: how long is it from 9:15 to 5.", "bad_input")
    if y <= x: y += 720 if y + 720 > x and not re.search("[ap]", b.lower()) else 1440
    d = y - x; f = lambda m: hm(dt.datetime(2000, 1, 1) + dt.timedelta(minutes=m)); return {"say": f"{f(x)} to {f(y)}: {clock.length(d)}.", "minutes": d}
@tool("time_after", "What time it is after a while from now", ME, "read", {"length": T}, need=["length"])
def time_after(ctx, length):
    m = clock.minutes(length)
    if not m: raise Refused("How long from now? Say it like: 45 minutes.", "bad_input")
    x = dt.datetime.now() + dt.timedelta(minutes=m); return {"say": f"{hm(x)}{'' if x.date() == dt.date.today() else f' on {x:%A}'}.", "when": x.isoformat(timespec="minutes")}
@tool("before_next", "A reminder a while before your next appointment", PLAN, "write", {"before": T}, need=["before"])
def before_next(ctx, before):
    L, m = E.coming_up(), clock.minutes(before) or 15
    if not L: raise Refused("Nothing is coming up in your calendar.", "bad_input")
    at = C.epoch(L[0]["start"]) - m * 60
    if at < time.time() + 30: raise Refused(f"{L[0]['title']} starts {clock.say(C.epoch(L[0]['start']))}: that is less than {clock.length(m)} away.", "bad_input")
    return go(ctx, "task_add", title=L[0]["title"], due=dt.datetime.fromtimestamp(at).isoformat(timespec="minutes"), ring="yes")
@tool("did_i", "Whether you did something already, as your list knows it", PLAN, "read", {"what": T}, need=["what"])
def did_i(ctx, what):
    W = [w for w in context.words(what) if w not in ("already", "send", "sent", "do", "make")]; hit = [t for t in store.find("task", scope="real", limit=5000) if W and all(w in t["title"].lower() for w in W)]
    if not hit: raise Refused("Your list says nothing about that, so I do not know.", "bad_input")
    t = sorted(hit, key=lambda t: t.get("status") == "done")[0]; return {"say": f"Your list says yes: {t['title']} is ticked off." if t.get("status") == "done" else f"Your list says no: {t['title']} is still open.", "items": [t]}
@tool("timer_more", "Give a running timer more time", PLAN, "write", {"length": T}, need=["length"])
def timer_more(ctx, length):
    from .tools_small import secs, timers
    r = next(iter(timers()), None)
    if not r: raise Refused("No timer is running. Say: set a timer for 5 minutes.", "bad_input")
    s = secs(length if re.search("[a-z]", length) else length + " minutes"); r = store.put("timer", {"ends": r["ends"] + s, "seconds": r["seconds"] + s, "end": dt.datetime.fromtimestamp(r["ends"] + s).isoformat(timespec="seconds")}, id=r["id"], by="owner"); return {"say": f"{r['title']}: until {hm(dt.datetime.fromtimestamp(r['ends']))}.", "items": [r]}
@tool("client_word", "A client went quiet, since when they are a client, when to call them: what is on file, and the next step", AG, "read", {"who": T, "ask": {**T, "enum": ["quiet", "since", "call", "mood"]}}, need=["who"])
def client_word(ctx, who, ask="quiet"):
    r = go(ctx, "last_talk", who=who)
    if not r["ok"]: return {**r, **({"ask": {**r["ask"], "tool": "client_word", "args": {"ask": ask}}} if r.get("ask") else {})}
    c, t = r["contact"], r["items"][0]; first = c["name"].split()[0]
    if ask == "mood": return {**r, "say": f"How {first} feels I cannot see. What I have: {r['say']}"}
    if ask == "call": return {**r, "say": f"I do not know when {first} picks up." + (f" The last call was {r['say'][:r['say'].find('M: ') + 1]}, so about that hour is a fair try." if t["kind"] == "call" else " No call is on file.") + (f" The number: {c['phone']}." if c.get("phone") else "")}
    if ask == "since":
        L = []
        for k in ("call", "event", "thread", "project", "invoice", "contact"):
            for x in store.find(k, scope="real", limit=5000):
                if x["id"] == c["id"] or c["client"] and x["client"] == c["client"]: L.append((str(x.get("start") or dt.datetime.fromtimestamp(x["made"]).isoformat())[:10], k, x))
        day, k, x = min(L, key=lambda x: x[0]); return {**r, "say": f"The first thing I have with {c['name']} is from {dt.date.fromisoformat(day):%B} {int(day[-2:])}, {day[:4]}" + (f": {x['title']}." if k != "contact" and x.get("title") else ".") + " What was before that I do not know."}
    return {**r, "say": f"{r['say'].rstrip('.')}. Next step, if you want it: say, write {c['name']} a short follow-up, and I get it ready for you."}
@tool("weekend", "What Saturday and Sunday hold", PLAN, "read", {})
def weekend(ctx): D = [go(ctx, "day_look", day=d) for d in ("saturday", "sunday")]; return {"say": " ".join(d["say"] for d in D), "items": [i for d in D for i in d["items"]]}
@tool("clear_time", "What lies in a part of today, and how each of it is called off", PLAN, "read", {"part": T})
def clear_time(ctx, part="afternoon"):
    lo, hi = {"morning": (0, 12), "afternoon": (12, 18), "evening": (17, 24)}.get(part, (0, 24)); D = [e for e in E.coming_up() if (x := dt.datetime.fromtimestamp(C.epoch(e["start"]))).date() == dt.date.today() and lo <= x.hour < hi]; p = "day" if part == "day" else part
    return {"say": (f"Still in your {p}: " + "; ".join(f"{hm(dt.datetime.fromtimestamp(C.epoch(e['start'])))} {e['title']}" for e in D) + f". I never delete an appointment. Say: cancel {D[0]['title']}, and I get the message ready.") if D else f"Nothing more is in your {p} that I can see.", "items": D}
@tool("trading_why", "Why trading is off, and until when", G, "read", {})
def trading_why(ctx):
    try: from friday import ROOT; o = json.loads((ROOT / "trading_off.json").read_text("utf-8")); a, b = (dt.date.fromisoformat(str(o[k])[:10]) for k in ("set", "until"))
    except Exception: a = b = None
    if not b or b <= dt.date.today(): raise Refused("I find no switch here that says trading is off. Say: check trading, and I look at the records.", "not_ready")
    return {"say": f"You switched it off yourself on {a:%B} {a.day}. It stays off until {b:%B} {b.day}, or until you say otherwise." + (" Only the small trade that keeps an account alive may run." if str(o.get("keepalive")).lower() == "true" else "")}
@tool("note_fix", "Put other words into the note you just wrote", ME, "write", {"text": T}, need=["text"])
def note_fix(ctx, text):
    r = next(iter(context.pointed("that", ("note",)) or store.find("note", scope="real", limit=1)), None)
    if not r: raise Refused("There is no note to change. Say: make a note, and the words.", "bad_input")
    W = text.split(); old = r["text"]; m = re.search(r"\b" + r"[\w'-]+ " * (len(W) - 1) + re.escape(W[-1]) + r"\b", old, re.I); new = old[:m.start()] + text + old[m.end():] if m else text
    r = store.put("note", {"text": new, "title": new[:60]}, id=r["id"], by="owner"); return {"say": f"Changed: {new.strip(' .')}.", "items": [r]}


# ------------------------------------------------------------------ how people say it
W = r"[\w'&.-]+(?: [\w'&.-]+){0,3}?"; NUM = r"\$?\d[\d,]*(?:\.\d+)?(?: ?(?:dollars?|bucks))?"; LEN = r"(?:an?|\d+)[ -]?(?:hours?|minutes?|mins?|min|hrs?)"; FOOD = r"(?:milk|eggs?|bread|butter|cheese|coffee|tea|sugar|salt|flour|rice|pasta|apples?|bananas?|onions?|potatoes|tomatoes|chicken|beef|fish|yogurt|juice|water|soap|shampoo|toothpaste|toilet paper|paper towels|dog food|cat food|batteries|detergent)"
DO = r"(?:buy|call|pay|email|text|write|get|pick up|fix|clean|order|return|print|sign|check|finish|renew|book|wash|bring|ask)"; R = lambda P: [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in P]
FIRST = R((                                                                  # these were heard as something else before
    (r"what (?:do|should|am|can|would) i (?:even |actually |really |gotta |supposed to |have to )+do(?: first| today| now| next| with my day)*|what do i do(?: first| today| now| next| with my day)*", "first_what", {}),
    (r"(?:add|put) (?:buy|get) (?P<items>.+) (?:to|on) (?:my|the) shopping list", "list_put", {"list": "shopping"}), (rf"add (?P<text>{DO} (?!.*\b(?:to|on) (?:my|the) ).+)", "task_said", {}), (r"did i (?:already )?(?!write (?:down|anything|something))(?P<what>(?:send|call|pay|write|finish|do|email|book|buy|sign)\b.+)", "did_i", {}), (r"forget it", "say_simple", {"what": "fine"}), (rf"(?:start|set) (?:a |the )?timer for (?P<length>\d+)", "timer_set", {}),
    (rf"remind me (?P<before>{LEN}) before (?:my|the) next (?:meeting|call|appointment|event)", "before_next", {}), (r"remind me yesterday\b.*", "say_simple", {"what": "past"}), (r"remind me every (?:other|second|2nd) .+|remind me every (?:2|two) weeks\b.*", "say_simple", {"what": "fortnight"}),
    (r"clear my (?P<part>morning|afternoon|evening|day)", "clear_time", {}), (r"(?:pick|give me|say) a (?:random )?number (?:from |between )?(?P<low>\d+) (?:to|and) (?P<high>\d+)", "chance", {"what": "number"}), (r"i (?:need|have|want) to (?:be|get|wake) up (?:by|at|before) (?P<at>\d{1,2}(?::\d\d)?(?: ?[ap]\.?m\.?)?(?: tomorrow| today)?)", "alarm", {}), (r"(?:cancel|kill|delete|drop|remove|stop) (?:the|my|that) (?P<what>(?!last|next|prep)[\w' ]+?) (?:reminder|alarm)", "ring_drop", {}), (r"(?:kill|drop) (?:that|the|my) (?:reminder|alarm)", "ring_drop", {}),
    (r"(?:move|change|push) (?:my|the) (?P<task>[\w' ]+?) reminder to (?P<due>.+)", "task_set", {}), (r"(?:move|push) my (?P<event>\d{1,2}(?::\d\d)?(?: ?[ap]m)?)(?: ?o'?clock)?(?: (?:call|meeting|appointment))? to (?P<to>.+)", "event_move", {}),
    (rf"how (?:many hours|long|much time)(?: is it| is there)? (?:between|from) (?P<a>\d[\d:]*(?: ?[ap]m)?) (?:and|to|until) (?P<b>\d[\d:]*(?: ?[ap]m)?)", "time_apart", {}), (r"(?:why is|who turned|who switched|since when is) (?:the )?trading (?:is )?off", "trading_why", {}),
    (rf"(?:block|book|keep|hold)(?: me)? (?P<length>{LEN}) (?P<day>(?:today|tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?: (?:morning|afternoon|evening))?) (?:for|to) (?P<title>.+)", "time_block", {}),
    (rf"what did (?P<who>{W}) (?:want|say|ask for|need)(?: (?:again|last time|on the call))?", "last_talk", {}), (rf"when does (?P<project>{W}) (?:end|finish)", "project_status", {}), (r"(?:i'm|i am) done with (?P<task>the (?:first|second|third|last) one)", "task_done", {}), (r"what(?:'s| is) first(?: today)?|(?:pick|choose) (?:one|one of my tasks|a task)(?: for me)?", "first_what", {}), (r"(?:read|show)(?: me)? my (?:last|latest|newest) (?:email|mail|message)", "mail_today", {}), (r"(?:read|tell|give)(?: me)? my day", "day_look", {"day": "today"}),
))
THEN = R((
    (r"(?:i )?(?:barely|hardly|didn't|did not) (?:slept|sleep)\b.*|i'm running on \d+ hours? of sleep\b.*|i'm (?:so )?(?:exhausted|dead|wiped)(?: today)?", "feeling", {"how": "tired"}), (r"i'm (?:so |really )?stressed(?: out)?(?: right now| today)?", "feeling", {"how": "stressed"}), (r"i don't feel (?:so |very |that )?(?:good|well|great)(?: today)?", "feeling", {"how": "sick"}),
    (r"did i miss (?:anything|something)(?: (?:overnight|last night|today|while i slept))?", "attention", {}), (r"what time (?:do i have|do i need) to (?:be out(?: the door)?|leave|go)|(?:when|what time) do i (?:have|need) to leave|how much time do i have (?:before|until) my first .+|who(?:'s| is) my next (?:meeting|call|appointment) with|what(?:'s| is) next", "next_up", {}),
    (r"(?:is there )?anything i (?:can't|cannot|must not) skip(?: today)?|give me the short version of (?:today|my day)|what does (?:today|my day) look like", "day_look", {"day": "today"}), (r"what can i (?:push|move|leave)(?: to| until| for)? (?:tomorrow|later)|i can't (?:do|finish|get) (?:all )?(?:of )?(?:this|that|it)(?: done)?(?: all)?(?: today)?", "can_wait", {}),
    (r"(?:is it )?(?:going to|gonna) be (?:freezing|cold|hot|warm|windy|sunny|nice)(?: (?:later|today|outside))?|is it (?:going to|gonna) be (?:freezing|cold|hot|warm|windy|sunny|nice)(?: (?:later|today|outside))?", "weather", {}), (rf"i'm (?:going to|gonna) be late(?: (?:to|for) (?:the|my) (?P<what>\w+))?|i'm (?:running )?late (?:to|for) (?:the|my) (?P<what2>\w+)", "late_for", {}),
    (r"text me .+ when i (?:park|arrive|stop|get there)", "say_simple", {"what": "park"}), (r"tell me (?:the rest|more|that) when i(?:'m| get| am) .+", "say_simple", {"what": "there"}), (r"(?:just )?(?:tell|give) me one thing (?:to do|i can do)|what(?:'s| is) first|i don't know what to do(?: today| now| next)?", "first_what", {}),
    (r"what was i doing(?: (?:before|earlier|yesterday|this morning)\b.*)?|where did i leave off(?: .+)?|(?:ok(?:ay)? )?(?:i'm )?back", "pick_up", {}), (r"i forgot what i (?:was|wanted)\b.*", "say_simple", {"what": "gone"}), (rf"can i afford (?:a |an |the )?(?P<amount>{NUM}) (?P<what>.+)|can i afford (?:a |an |the )?(?P<what2>.+?) for (?P<amount2>{NUM})", "left_over", {}),
    (r"what(?:'s| is) left(?: over)? (?:after|when i paid) (?:the |my )?bills|am i (?:ok|okay|good|fine) (?:for|on|with) money(?: this month)?|can i afford .+", "left_over", {}), (rf"(?:put|log|add) (?P<amount>{NUM}) (?:for|on) (?P<what>.+)|spent (?P<amount2>{NUM}) (?:on|for|at) (?P<what2>.+)", "money_out", {}), (rf"i (?:just )?paid (?:the|my) (?P<what>[\w' ]*?bill)(?:,? (?P<amount>{NUM}))?", "bill_paid", {}),
    (r"(?:no )?(?:not that one )?the other one", "say_simple", {"what": "other"}), (r"is \$?\d[\d,]* (?:for|on) (?:a |the )?(?:web)?site (?:too )?(?:cheap|little|much|expensive|low|high|ok|enough)", "our_prices", {}),
    (rf"(?P<who>{W}) (?:went|has gone|is|got) (?:quiet|silent|dark)(?:[, ]+what (?:do|should) i do)?|it'?s been .+ since i heard from (?P<who2>{W})|should i (?:follow up with|check in with|write to|call) (?P<who3>{W})", "client_word", {"ask": "quiet"}), (rf"is (?P<who>{W}) (?:mad|angry|upset|annoyed)(?: (?:at|with) me)?", "client_word", {"ask": "mood"}), (r"who (?:hasn't|has not|didn't) (?:answered|answer|replied|reply|written back)(?: to)?(?: me)?(?: yet)?", "mail_waiting", {}),
    (rf"has (?P<who>{W}) (?:written|got|gotten) back(?: to me)?(?: yet)?|did (?P<who2>{W}) (?:email|write|text|answer|reply)(?: back)?(?: to)?(?: me)?(?: back)?(?: yet| today)?", "replied", {}), (r"(?:that|i)(?:'s|'m| is| am) (?:good|fine|great|ok|okay|perfect)(?:,? thanks)?", "say_simple", {"what": "good"}), (rf"(?:what(?:'s| is) (?:going on|up|happening) with|how(?:'s| is)) (?P<project>{W})(?: (?:going|doing|coming along))?|is (?P<project2>{W}) (?:done|finished|ready)(?: yet)?|when(?:'s|s| is) (?P<project3>{W})(?:'?s)? (?:deadline|due)", "project_status", {}),
    (rf"(?:how long has|since when is) (?P<who>{W}) (?:been )?(?:a |our |my )?(?:client|customer)", "client_word", {"ask": "since"}), (r"did i (?:write|note) (?:down )?(?:anything|something) (?:about|on) (?P<about>.+)", "note_find", {}), (r"where did i (?:put|save|leave) (?:the|my) (?P<q>(?:proposal|contract|invoice|draft|file|pdf|logo|notes?)\b.*)", "find_all", {}), (r"what was (?:that|the|my) idea(?: i had)?", "note_find", {"about": "idea"}),
    (r"(?:i (?:had|have|got) an |my )?idea(?::| for|,)? (?P<text>.+)", "note_write", {"title": "Idea"}), (r"(?:write|jot) (?:this|that) down[,:]? (?P<text>.+)|note (?:for later|to self)[,:]? (?P<text2>.+)", "note_write", {}), (r"(?:actually|no|wait)[, ]+make (?:that|it) (?:a |an )?(?P<text>.+)", "note_fix", {}),
    (r"what should (?:the|my|a) (?:home ?page|front page|first page|website) (?:say|have|show)", "site_tips", {"what": "home"}), (r"(?:give me )?(?:\d |some |a few )?(?:website )?ideas for (?:a |an |my |the )?(?P<about>.+?) (?:web)?site", "site_tips", {"what": "ideas"}), (r"what (?:goes|belongs|should be|needs to be) on (?:a |an |my |the )?(?P<about>.+?) (?:web)?site", "site_tips", {"what": "needs"}),
    (r"(?:a |some )?names? for (?:a |an |my |the )?(?P<about>(?:.+ )?(?:shop|store|business|company|cafe|bakery|salon|studio|brand|agency|restaurant|(?:web)?site))", "site_tips", {"what": "name"}), (r"(?:the |my )?(?:[\w' ]+ )?(?:home ?page|website|site|page) is (?:too|so|very) (?:crowded|busy|full|cluttered|messy)", "site_tips", {"what": "crowded"}), (r"remind me in (?P<when>\d+)", "remind_ask", {}), (r"don't let me forget (?:about |to )?(?P<what>.+)", "remind_ask", {}),
    (r"how many (?P<b>[a-z]+) (?:is|are|in) (?P<n>\d[\d,.]*) ?(?P<a>[a-z]+)", "convert", {}), (rf"(?P<length>{LEN}) from now is what time|what time is it in (?P<length2>{LEN})|what time will it be in (?P<length3>{LEN})", "time_after", {}), (r"what(?:'s| is) (?P<at>\d[\d:]*(?: ?[ap]m)) (?:in )?(?P<z>[\w ]+?)(?: time)? in my time", "time_say", {}),
    (rf"(?:add|get|buy|pick up) (?P<items>{FOOD}(?:(?:,? and |, | ){FOOD})*)", "list_put", {}), (rf"take (?P<item>{FOOD}) off(?: (?:it|the list))?", "list_off", {}), (r"(?P<length>\d+[ -]?(?:minutes?|mins?|min|hours?|seconds?|secs?)) timer|timer (?:for|with) (?P<title>(?!\d)[\w ]+?) (?P<length2>\d+ ?(?:minutes?|mins?|min))", "timer_set", {}),
    (r"how much (?:time )?is left|how long (?:is )?left", "timer_left", {}), (r"(?:add|give (?:it|me)) (?P<length>\d+(?: ?(?:minutes?|mins?))?) more(?: minutes?)?", "timer_more", {}), (r"i(?:'m| am) done with (?P<task>the (?:first|second|third|last) one|that(?: one)?|it)|i (?:already )?did (?P<task2>that|it)(?: already)?|cross off (?P<task3>.+)|i already did (?P<task4>that|it)", "task_done", {}),
    (r"(?:wait[, ]+)?(?:no[, ]+)?put (?:it|that) back", "undo_last", {}), (r"what (?:does|do) (?:my|the) weekend look like|what(?:'s| is)(?: on)? (?:this|my) weekend|anything (?:on )?(?:this|the) weekend", "weekend", {}), (r"what(?:'s| is)(?: on)? (?P<day>(?:the day after )?tomorrow|(?:mon|tues|wednes|thurs|fri|satur|sun)day)", "day_look", {}),
    (r"love you(?: too)?|i love you|you're the best", "say_simple", {"what": "love"}), (r"i need a break", "say_simple", {"what": "break"}), (r"how (?:do|can) i (?:make|do) (?:this|it|that) (?:quicker|faster)", "say_simple", {"what": "faster"}),
    (r"(?:turn )?the (?:brightness|screen) (?P<to>up|down)(?: a (?:bit|little))?|turn (?P<to2>up|down) the (?:brightness|screen)|turn the (?:brightness|screen) (?P<to3>up|down)(?: a (?:bit|little))?", "brightness", {}), (r"(?:did|have) (?:the |my )?bots? (?:do|done|trade|traded|make) .+|what did (?:the |my )?bots do(?: today)?|how(?:'s| is) (?:atlas|lit|blitz|zlarior)(?: doing| going)?|how (?:close|far) am i (?:to|from) (?:a|my|the)(?: next)? payout", "friday_brief", {}),
    (r"(?:do i have )?any (?:important )?(?:emails?|mails?|messages?)(?: (?:i should (?:care about|see|read|answer)|that matter|today))?", "mail_today", {}), (r"(?:what|where)(?:'s|s| is) (?P<who>[\w' -]+?)'?s (?:phone |cell |email |mail )?(?:number|email|mail|address)", "person", {}), (r"(?:make|say) (?:it|that) (?:nicer|friendlier|kinder|softer)", "mail_rewrite", {"how": "warmer"}), (r"(?:read|say) (?:that|it)(?: again)?,? (?:slower|slowly)|(?:a (?:bit|little) )?slower", "cannot", {"what": "voice"}), (r"(?:start|begin) work(?:ing)? on (?P<what>.+)", "track_on", {}),
    (r"(?:reply|say|answer) (?P<text>yes|no|ok) to (?P<who>[\w' -]+)", "message_write", {}), (rf"(?:what(?:'s| is)|when(?:'s| is)) (?:the )?best time to call (?P<who>{W})(?: today| tomorrow)?", "client_word", {"ask": "call"}), (rf"how do i ask (?P<who>{W}) for (?:the |my )?money(?: nicely)?", "pay_reminder", {}),
    (r"(?:there's |there is )?nothing on my (?:plate|list|calendar)(?:[, ]+right)?", "day_look", {"day": "today"}), (r".*\b(?:check|see|tell me) (?:if|whether) i'm free (?:at )?(?P<when>.+)", "free_at", {}),
))
LEAD = re.compile(r"^(?:(?:ugh|hey|hi|yo|ok(?:ay)?|so|um+|uh+|well|bro|man|jarvis|good morning|morning|one more thing|also|btw|by the way|oh|quick question|real quick|i'm (?:so |really |very |just )?(?:tired|driving|broke|busy|in the car|on the road))\b[\s,.:]+)+", re.I)
TAIL = re.compile(r"(?:[\s,]+(?:again|jarvis|please|pls|right now|bro|man|lol|real quick|so far|though|keep it short|or (?:something|whatever)))+$", re.I)
WAYS = re.compile(r"split (?P<amount>\$?[\d,.]+)(?: dollars| bucks)? (?P<n>two|three|four|five|six|seven|eight|\d+) ways", re.I); PER = re.compile(r"how much is \$?(?P<n>[\d,.]+)(?: dollars| bucks)? (?:a|per|every) (?P<u>week|month) for (?P<k>an?|\d+|two|three|four|five) (?P<v>month|year)s?", re.I); COUNT = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {"a": 1, "an": 1}; num = lambda w: COUNT.get(w.lower()) if not w.isdigit() else int(w)


def fit(hit):
    """a name in the sentence has to be one he really has; otherwise the sentence means something else"""
    if not hit: return None
    n, a = hit
    if n == "site_tips" and brain.claude_ready() is True: return None                                  # with an AI ready it looks at the real page and thinks itself
    if n == "replied" and not context.named(a.get("who", ""), ("contact", "company")) and len(a.get("who", "").split()) < 4: return "mail_find", {"words": a["who"]}
    if n == "note_write" and a.get("title") == "Idea": return n, {"text": "Idea, " + a["text"]}
    if n == "remind_ask" and re.match(r"(?:the|my|our) ", a.get("what", "")): a = {**a, "what": "about " + a["what"]}
    if n in ("last_talk", "client_word", "replied", "person", "pay_reminder", "message_write") and not context.named(a.get("who", ""), ("contact", "company")) or n == "project_status" and not context.named(re.sub(r"'s$", "", a.get("project", "")), ("project", "company", "site", "campaign", "contact")): return None
    if n == "timer_set" and a.get("length", "").isdigit(): a = {**a, "length": a["length"] + " minutes"}
    if n == "event_move": a = {**a, "event": a["event"] + ("" if re.search("m$", a["event"]) else " o'clock")}
    if n == "remind_ask" and a.get("when", "").isdigit(): a = {**a, "when": f"in {a['when']} minutes"}
    if n == "list_put": a = {**a, "items": ", ".join(re.findall(FOOD, a["items"], re.I)) if re.fullmatch(rf"{FOOD}(?:(?:,? and |, | ){FOOD})*", a["items"], re.I) else a["items"]}
    return n, a


def early_tired(text):
    t = " ".join(text.split()).strip(" .!?")
    if (b := re.sub(r"(?<!\bmy)(?<!\bthe)(?<!\ba)[ ,]+(?:bro|lol|jarvis)$", "", t, flags=re.I)) != t and b: return tools.match(b)          # "what time is it in London bro"; "text my bro" keeps him
    if re.fullmatch("forget it", t, re.I) and any(time.time() - d["at"] < 120 and tools.TOOLS.get(d["tool"], {}).get("level") == "write" for d in context.talk()["did"][:1]): return None          # right after something was written it means: take it back
    if re.fullmatch(r"(?:and )?(?:on )?the (?:day after(?: that)?|next day|following day)", t, re.I) and (o := next(iter(context.talk()["did"]), None)) and o["args"].get("day") and time.time() - o["at"] < 600 and (d := H.day_of(o["args"]["day"])): return o["tool"], {**o["args"], "day": (d + dt.timedelta(1)).isoformat()}
    if m := WAYS.fullmatch(t): return "bill_split", {"amount": m["amount"], "people": num(m["n"])}
    if (m := PER.fullmatch(t)) or (x := re.fullmatch(r"and (?:for )?(?P<k>\w+) (?P<v>month|year)s?", t, re.I)) and (o := PER.search(planner.plain((context.talk().get("words") or "") if PER.search(context.talk().get("words") or "") else store.meta("tired.per") or ""))) and (m := PER.fullmatch(f"how much is {o['n']} a {o['u']} for {x['k']} {x['v']}")):
        if num(m["k"]): store.meta("tired.per", m[0]); return "sum", {"q": f"{m['n'].replace(',', '')} * {num(m['k']) * ({'week': 52, 'month': 12} if m['v'].lower() == 'year' else {'week': 4, 'month': 1})[m['u'].lower()]}"}
    if m := re.fullmatch(r"(?:what's |what is |how much is |and )?(?P<f>\d) ?(?:feet|foot|ft|')(?: ?(?P<i>\d{1,2})(?: ?(?:inches|inch|in|\"))?)?(?: (?:in|to) (?P<b>cm|centimeters|m|meters))?", t, re.I):
        if m["b"] or t.lower().startswith("and "): return "convert", {"n": float(int(m["f"]) * 12 + int(m["i"] or 0)), "a": "inches", "b": m["b"] or "cm"}
    if m := re.search(r"^remind me at (?:2[5-9]|[3-9]\d)(?::\d\d)?\b", t): return "say_simple", {"what": "hour"}
    if m := re.fullmatch(rf"(?:add|put) (?P<i>{FOOD}(?:(?:,? and |, | ){FOOD})+) (?:to|on) (?:the|my) list", t, re.I): return "list_put", {"items": ", ".join(re.findall(FOOD, m["i"], re.I))}
    return fit(E.everyday(t, FIRST) or E.everyday(LEAD.sub("", t), FIRST))
def bare(t): return TAIL.sub("", LEAD.sub("", t)).strip(" ,.")                          # the sentence without the sigh in front and the "bro" behind
def late_tired(text):
    t = " ".join(text.split()).strip(" .!?")
    if x := fit(E.everyday(t, [y for y in THEN if y[1] != "time_say"])): return x
    if m := re.fullmatch(r"what(?:'s| is) (\d[\d:]*(?: ?[ap]m)) (?:in )?([\w ]+?)(?: time)? in my time", t, re.I): return "time_say", {"at": f"{m[1]} {m[2]} time"}
    s = bare(t); return tools.match(s) if s and s != t else None
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_tired"]; tools.EARLY.insert(0, early_tired)
tools.LATE[:] = [f for f in tools.LATE if f.__name__ != "late_tired"]; tools.LATE.append(late_tired)
