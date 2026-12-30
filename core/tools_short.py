"""Short orders and small sums: "push it to Monday", "that's done", "note to self", "add call Tom at 3 pm", what percent, how old, how many weeks, sunset, the moon, and what to say when a phone is asked for something only the page or the computer does.
"It" is the task he talked about last. Trading is never touched from here: "stop trading" says where the real switch is."""
import datetime as dt, itertools, re, time
from . import context, store, tools, tools_daily as DA, tools_everyday as E, tools_handy as H, tools_quick as Q
from .tools import Refused, call, tool

ME, PLAN, G, RS = "Missions and memory", "Planning", "Markets and money", "Research"; T, N = {"type": "string", "maxLength": 300}, {"type": "number"}; num = E.num
def ask(say, tool_, slot, want="text", **args): return {"say": say, "ask": {"tool": tool_, "args": args, "slot": slot, "want": want, "choices": []}}
def the_task():
    """the task he talked about last; none = he is asked, never guessed"""
    L = [t for t in context.pointed("that", ("task",)) or [] if t.get("status", "open") != "done"]
    if not L: raise Refused("Which task do you mean? Say its name.", "bad_input")
    return L[0]


# ------------------------------------------------------------------ the task he just talked about
@tool("that_task", "Finish, move or put first the task you just talked about", PLAN, "write", {"do": {**T, "enum": ["done", "move", "first", "normal", "later"]}, "day": T})
def that_task(ctx, do="done", day=""):
    t = the_task(); go = lambda n, **a: call(n, a, ctx["agent"], ctx["mission"], ctx["step"])
    if do == "done": return go("task_done", task=t["title"])
    if do == "move": return go("task_set", task=t["title"], due=re.sub(r"^(?:to|until|till|for) ", "", day.strip(), flags=re.I))
    return go("task_rank", task=t["id"], to=do)
def to_do(text):
    """"call Tom at 3 pm" -> the task and its time, in the words he used"""
    text = re.sub(r"^(?:to|a task to|a task:?|task:?) ", "", text.strip(" ."), flags=re.I); hit = tools.match(f"Remind me to {text}"); n, a = hit if hit and hit[0] == "task_add" else ("task_add", {"title": text})
    if not a.get("due"): a.pop("ring", None)
    return n, a
@tool("task_said", "Keep something to do in your own words, with its time when you said one", PLAN, "write", {"text": T}, need=["text"])
def task_said(ctx, text): return call(*to_do(text), ctx["agent"], ctx["mission"], ctx["step"])
@tool("task_ask", "Ask what the new task is", PLAN, "read", {})
def task_ask(ctx): return ask("What is the task?", "task_said", "text", "words")
@tool("note_to_task", "Make a task out of the note you just wrote or talked about", PLAN, "write", {})
def note_to_task(ctx):
    L = context.pointed("that", ("note",)) or store.find("note", scope="real", limit=1)
    if not L: raise Refused("Which note do you mean? There is none here yet.", "bad_input")
    x = L[0]; r = call("task_said", {"text": (x.get("text") or x.get("title") or "")[:200]}, ctx["agent"], ctx["mission"], ctx["step"]); store.link(r["task"]["id"], x["id"], "from") if r.get("task") else None; return r
@tool("note_find", "Your notes about something", ME, "read", {"about": T}, need=["about"])
def note_find(ctx, about):
    W = [w[:5] for w in context.words(about)] or [about.lower()]; L = [n for n in store.find("note", scope="real", limit=5000) if all(w in f"{n.get('title', '')} {n.get('text', '')}".lower() for w in W)]
    if not L: raise Refused(f"I have no note about {about}.", "bad_input")
    return {"say": f"{E.n_(len(L), 'note')} about {about}: " + "; ".join((n.get("text") or n.get("title") or "")[:160] for n in L[:4]) + ".", "items": L[:12]}
@tool("got_it", "Take what you bought off the list it is on", ME, "write", {"item": T}, need=["item"])
def got_it(ctx, item):
    w = re.sub(r"^(?:the|some|a|an) ", "", item.lower().strip()); L = [(r, i) for r in store.find("list", scope="real", limit=200) for i in r.get("items", []) if not i["done"] and (w in i["text"].lower() or i["text"].lower() in w)]
    if not L:
        B = [t for t in store.find("task", status="open", limit=500) if re.fullmatch(rf"(?:buy|get|pick up|order|grab) (?:the |some |a |an |new )?{re.escape(w)}", t["title"].strip(" ."), re.I)]          # "buy printer paper" on his list
        if len(B) == 1: return call("task_done", {"task": B[0]["title"]}, ctx["agent"], ctx["mission"], ctx["step"])
        raise Refused(f"{item.strip().capitalize()} is on none of your lists.", "bad_input")
    return call("list_cross", {"item": w, "list": L[0][0]["title"]}, ctx["agent"], ctx["mission"], ctx["step"])


# ------------------------------------------------------------------ small sums people ask in words
@tool("percent", "What percent one number is of another", ME, "read", {"a": N, "b": N}, need=["a", "b"])
def percent(ctx, a, b):
    if not b: raise Refused("Nothing can be a part of zero.", "bad_input")
    return {"say": f"{num(a)} of {num(b)} is {num(round(a / b * 100, 2))} percent.", "value": a / b * 100}
@tool("age_of", "How old somebody is who was born in a year", ME, "read", {"year": N}, need=["year"])
def age_of(ctx, year):
    n = dt.date.today().year - int(year)
    if not 0 <= n <= 130: raise Refused("Say a year like 1990.", "bad_input")
    return {"say": f"{n} by the end of this year, {n - 1} until their birthday." if n else "Born this year: not one yet.", "age": n}
@tool("weeks_to", "How many weeks until a day", ME, "read", {"day": T}, need=["day"])
def weeks_to(ctx, day):
    r = call("days_to", {"day": day}, ctx["agent"], ctx["mission"], ctx["step"])
    if not r.get("ok"): return r
    n = (dt.date.fromisoformat(r["date"]) - dt.date.today()).days; w, d = divmod(abs(n), 7); return {"say": (E.n_(w, "week") if w else "") + (" and " if w and d else "") + (E.n_(d, "day") if d or not w else "") + (" until then." if n >= 0 else " ago."), "days": n}
@tool("bmi", "Your body mass index from weight and height", ME, "read", {"weight": N, "feet": N, "inches": N, "kg": N, "cm": N})
def bmi(ctx, weight=None, feet=None, inches=0, kg=None, cm=None):
    lb = weight or (kg or 0) * 2.20462; h = (feet or 0) * 12 + (inches or 0) or (cm or 0) / 2.54
    if lb < 30 or h < 24: raise Refused("Say it like: my BMI at 180 pounds and 6 feet 1.", "bad_input")
    x = 703 * lb / h ** 2; return {"say": f"{x:.1f}. For adults 18.5 to 25 counts as the usual range. It knows nothing about muscle or age, so a doctor's word is worth more.", "value": x}
@tool("moon", "What the moon looks like tonight, and when it is full", ME, "read", {})
def moon(ctx):
    M = 29.530588853; age = (time.time() / 86400 - 10962.7597) % M; name = ("new moon", "a growing crescent", "a half moon, growing", "almost full, growing", "full moon", "just past full", "a half moon, shrinking", "a thin crescent, shrinking")[int(age / M * 8 + .5) % 8]; n = round((M / 2 - age) % M); full = dt.date.today() + dt.timedelta(n)
    return {"say": f"Tonight: {name}. " + ("It is full now." if name == "full moon" else f"Full around {full:%A}, {full:%B} {full.day}."), "age": age}
@tool("sun_times", "When the sun rises and sets in your town today", ME, "read", {"what": T, "place": T})
def sun_times(ctx, what="sunset", place=""):
    place = place.strip() or store.meta("home_town") or ""
    if not place: return ask("For which town? I keep it for the weather too.", "sun_times", "place", what=what)
    S = DA.ask_sky(place); d = S["days"][0]; h = lambda s: f"{dt.datetime.fromisoformat(s):%I:%M %p}".lstrip("0")
    if not d.get("up"): raise Refused("The weather service did not say. Try again in half an hour.", "no_connection")
    store.meta("home_town") or store.meta("home_town", place); return {"say": f"In {S['place']} the sun {'rises at ' + h(d['up']) + ' and sets at ' + h(d['down']) if 'rise' in what else 'sets at ' + h(d['down']) + ' and rose at ' + h(d['up'])} today.", "up": d["up"], "down": d["down"]}


# ------------------------------------------------------------------ what only the page, the computer or he himself does
SAID = {"hear": "I hear you. If my voice is too quiet: turn the phone up while I talk, and check that the small switch on its side is not on silent.", "reload": "Pull this page down and let go: it loads again. Nothing is lost, everything is saved.",
        "agents": "Tap a name at the top of JARVIS to talk to FRIDAY or EDITH. Or stay here and say: ask FRIDAY, or ask EDITH, and your question.", "edith": "EDITH does the agency: she finds businesses with a weak website, checks the site, writes the first mail for you, keeps leads, quotes and clients, and builds websites. Ask: which clients need me. She sends nothing.",
        "friday": "FRIDAY watches the trading: every bot, every account, what went wrong and why, and she replays a day. She only reads. She never trades.", "jarvis": "I keep your day: tasks, reminders, notes, lists, files, money, letters, and missions with many steps. Say help for examples.",
        "home": "Tap the house at the bottom of the page. Or say open, and the name of a page, like open planner.", "delete": "I delete nothing for good by a sentence. Say which thing: delete my notes about the garage. Everything lies in this browser only; clearing the site's data in your phone's settings removes all of it, so say back up everything first.",
        "grammar": "For real grammar I need an AI, and none is ready here. What I can do now: say how do you spell, and a word.", "price": "Your own price list is what counts, and I have none on file here. Write down what the work takes in hours, times what an hour must bring you, plus what you pay for. Say: 12 hours at 60 dollars, and I work it out.", "water": "Most adults do well with 6 to 8 glasses a day, more in heat or with sport. Ask a doctor if you have a heart or kidney illness."}
@tool("short_word", "Where a thing is done that no sentence here does", ME, "read", {"what": T}, need=["what"])
def short_word(ctx, what): return {"say": SAID.get(what.lower(), "That I cannot do.")}
@tool("bots_stop", "Say where the bots are really stopped", G, "write", {})
def bots_stop(ctx): raise Refused("I never touch the bots, so nothing there changed now. The real switch is in Olympus under Remote: Pause stops new entries, and the page shows if they are paused already.", "not_allowed")


# ------------------------------------------------------------------ how people say it
D_ = H.DAY; IT = r"(?:it|that|this|that one|this one)"; DO = r"(?:call|text|e-?mail|phone|ring|buy|pay|book|clean|fix|pick up|drop off|send|order|return|renew|cancel|ask|tell|visit|water|feed|wash|finish|start|check|print|write|read|bring|take|get|meet)"
WHEN = r"(?:tomorrow|today|tonight|later|next week|on (?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:this|tomorrow) (?:morning|afternoon|evening)|at \d.*)"; NUM = r"\d[\d,]*(?:\.\d+)?"
NAME = r"(?!(?:what|which|who|how|when|if|is|are|does|remember|note|remind|add|tell|say|ask|think|nothing|everything|all|this|that|it)\b).+?"; TOP = r"(?:high(?:est)? priority|top priority|(?:very |really |more |most )?(?:urgent|important)|number one|priority (?:one|1))"
ORDER = [("first", rf"(?:make|mark|set) TASK (?:as |to |a |the |my )*(?:{TOP}|first)|TASK(?:'s| is| are) (?:a |the |my |now )*{TOP}(?: now)?|(?:put|do|move) TASK (?:in |on |to |at )?(?:the )?(?:first|top)(?: of (?:my|the) list)?|TASK (?:comes|goes) first|prioriti[sz]e TASK|raise the priority (?:of|for) TASK|(?:set|change|make) the priority (?:of|for) TASK (?:to )?(?:high|top|urgent|first)"),
         ("later", r"(?:make|mark|set) TASK (?:as |to |a )*(?:low(?:er|est)? priority|less (?:urgent|important))|TASK(?:'s| is| are) (?:a )?(?:low priority|not (?:that |so |very )?(?:urgent|important)(?: now)?)|(?:put|move|do) TASK (?:in |on |to |at )?(?:the )?(?:last|bottom|end)(?: of (?:my|the) list)?|TASK (?:can wait|comes last|goes last|has time)(?: a bit| a while)?|let TASK wait|lower the priority (?:of|for) TASK|(?:set|change|make) the priority (?:of|for) TASK (?:to )?low"),
         ("normal", r"(?:make|mark|set|put|move) TASK (?:back )?(?:as |to |a )*normal(?: priority| again| place)*|TASK(?:'s| is| are) (?:(?:a )?normal(?: priority| again)*|no longer (?:urgent|important)|not (?:that |so )?(?:urgent|important) any ?more)|(?:set|change|make) the priority (?:of|for) TASK (?:back )?(?:to )?normal")]
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"(?:i'?m |i am )?(?:done|finished)(?: with {IT})?|{IT}(?:'s| is) (?:done|finished)|i (?:did|finished) {IT}|(?:mark|check) {IT} (?:off|(?:as )?done)", "that_task", {"do": "done"}), (rf"(?:push|move|shift|postpone|delay|put) {IT}(?: off)? (?:to|until|till|for) (?P<day>.+)", "that_task", {"do": "move"}), *((p.replace("TASK", IT), "that_task", {"do": o}) for o, p in ORDER), *((re.sub("TASK", lambda m, n=itertools.count(): f"(?P<task{next(n) or ''}>{NAME})", p), "task_rank", {"to": o}) for o, p in ORDER), (rf"{IT} can wait (?:to|until|till|for) (?P<day>.+)", "that_task", {"do": "move"}), (rf"(?P<task>{NAME}) can wait (?:to|until|till|for) (?P<due>.+)", "task_set", {}),
    (rf"(?P<text>(?:call|text|e-?mail|phone|ring) [\w'-]+(?: (?-i:[A-Z][\w'-]+))? {WHEN})|add (?:to )?(?P<text2>{DO} .+?)(?: to my (?:list|tasks|to-?dos?))?|new (?:task|to-?do): ?(?:to )?(?P<text3>.+)", "task_said", {}), (r"(?:add|create|make|new) (?:a )?(?:new )?(?:task|to-?do)", "task_ask", {}),
    (r"remind me when i (?:get|am|come|arrive|leave|go|see|wake)\b.*? to (?P<what>.+)", "remind_ask", {}), (r"what (?:did|have|will) you (?:remind(?:ed)?|be reminding) me (?:about|of)|what are you reminding me (?:about|of)", "rings_show", {}),
    (rf"what(?:'s| is) on my (?:list|calendar|plate|schedule|agenda) (?:for )?(?P<day>{D_})|(?:my )?(?:tasks|to-?dos?|list) for (?P<day2>{D_})", "day_look", {}), (r"(?:show me |show |what(?:'s| is) )?(?:everything |all |anything )?(?:that(?:'s| is) |i am )?(?:overdue|late)", "due_show", {"when": "overdue"}),
    (r"(?:sum up|summari[sz]e|go through) my notes", "notes_show", {}), (r"note to (?:self|myself)[:, ]+(?P<text>.+)", "note_write", {}), (r"what (?:was|did|is) (?:that|my|the) notes? (?:about|on|say about) (?P<about>.+)|(?:show |read )?(?:me )?(?:my |the )?notes? (?:about|on) (?P<about2>.+)|what did i (?:write|note)(?: down)? about (?P<about3>.+)", "note_find", {}), (r"(?:put|add|make|turn) (?:that|this|it|that note)(?: in| on| to| into)? (?:a |my )?(?:tasks?|to-?dos?|task list|to-?do list)", "note_to_task", {}),
    (r"(?:new|start a|make a|create a) (?P<list>shopping|grocery|packing) list(?: with|:|,)? (?P<items>(?!for\b|to\b|about\b|of\b|and\b).+)", "list_put", {}), (r"(?:i )?(?:got|bought|have) (?P<item>(?:the|some) [\w ]{2,40})", "got_it", {}),
    (rf"(?P<a>{NUM}) ?/ ?(?P<b>{NUM}) (?:as|in) (?:a )?percent(?:age)?|what(?:'s| is) (?P<a2>{NUM}) ?(?:/|out of|divided by) ?(?P<b2>{NUM}) (?:as|in) (?:a )?percent(?:age)?|(?P<a3>{NUM}) is what percent(?:age)? of (?P<b3>{NUM})|what percent(?:age)? is (?P<a4>{NUM}) (?:of|out of) (?P<b4>{NUM})|what percent(?:age)? of (?P<b5>{NUM}) is (?P<a5>{NUM})", "percent", {}),
    (r"divide (?P<a>[\d.,]*\d) by (?P<b>[\d.,]*\d)", "divide", {}), (r"how old (?:is|are|would|am) (?:someone|somebody|a person|people|you|i|they)(?: be)?(?: who (?:is|was|were))?(?: if)?(?: (?:i|they) (?:was|were))? born in (?P<year>\d{4})", "age_of", {}), (r"how many weeks(?: is it| are there| left)? (?:until|till|to|before) (?P<day>.+)", "weeks_to", {}),
    (rf"(?:what(?:'s| is|s) )?(?:my )?bmi (?:if i (?:weigh|am)|at|with|for) (?P<weight>{NUM}) ?(?:pounds|lbs?)(?: and| at|,)?(?: i)?(?: am| i'm)? ?(?P<feet>\d)(?: ?(?:feet|foot|ft|'))(?: ?(?P<inches>\d{{1,2}})(?: ?(?:inches|in|\"))?)?(?: tall)?|(?:what(?:'s| is|s) )?(?:my )?bmi (?:if i (?:weigh|am)|at|with|for) (?P<kg>{NUM}) ?(?:kg|kilos?)(?: and| at|,)?(?: i)?(?: am| i'm)? ?(?P<cm>\d{{3}}) ?cm(?: tall)?", "bmi", {}),
    (r"(?:what(?:'s| is) the )?(?:moon|moon phase|phase of the moon)(?: (?:tonight|today|now|like tonight))?|(?:when(?:'s| is) the )?(?:next )?full moon", "moon", {}), (r"(?:when|what time)(?:'s| is| does| will)? (?:the )?(?:sun ?(?P<what>rise|set)s?|sun (?:go down|come up))(?: be)?(?: today| tonight)?(?: in (?P<place>.+))?", "sun_times", {}), (r"how (?:many hours|long|much time)(?: is it| left)? (?:until|till|to) midnight", "until_time", {"at": "11:59 pm"}),
    (r"what(?:'s| is) (?:the )?temp(?:erature)?(?: (?:outside|now|right now|today|like))*|how (?:hot|cold|warm) is it(?: (?:outside|now|right now|today))*", "weather", {}), (r"(?:what(?:'s| is|s) )?(?:a |another |the )?(?:synonyms?|another word|other words?) (?:for|of) (?P<word>[a-z-]+)", "word_meaning", {}),
    (r"(?:write|make|create)(?: me)? (?:a |an )?(?:to-?do|check) ?list for (?:the |my )?(?P<about>.+)", "checklist", {}), (r"follow up with (?P<who>.+)", "followup_make", {}), (r"who (?:haven'?t|have not|did(?:n't| not)|have) i (?:not )?(?:answer(?:ed)?|repl(?:ied|y)(?: to)?|gotten back to)(?: yet)?", "mail_today", {}), (r"what are we (?:still )?waiting (?:for|on)", "mail_waiting", {}),
    (r"(?:show |list |who are )?(?:me )?(?:my |the |our )?(?:best|top|strongest) (?:leads|prospects)", "lead_board", {}), (r"how are (?:my |the |our |your )?(?:web ?sites|sites)(?: doing)?|are (?:my |the |our )?(?:web ?sites|sites) (?:ok|okay|fine|working)", "sites_up", {}), (r"how much (?:did|have) (?:we|i) (?:make|made|earn(?:ed)?) this year", "made_year", {}), (r"what (?:did|have) (?:i|we) (?:sell|sold)(?: .+)?", "sites_sold", {}), (r"(?:export|download|save|copy) (?:all )?my (?:data|things|records)", "copy_save", {}),
    (r"(?:ask friday )?how (?:the )?(?:bots|accounts|trading) (?:are|is) doing|how did (?:the |my )?(?:bots?|trading|accounts?) (?:do|go)(?: .+)?|(?:how much (?:did|have) i ma(?:k|d)e|what did i make) (?:from |with |in )?trading(?: .+)?|what(?:'s| is) (?:my|the) (?:draw ?down|p&l|pnl)|(?:when can i (?:take|get|request)|what(?:'s| is)) (?:a |my )?(?:next )?payout|which account is (?:the )?(?:closest|nearest) to (?:a |its |the )?payout|what(?:'s| is) the plan for (?:the )?trading", "friday_health", {}),
    (r"(?:stop|pause|halt|turn off|switch off)(?: all)?(?: the| my)? (?:trading|bots?|strategies)", "bots_stop", {}), (r"is (?:the|my) (?:pc|computer|mac|laptop) (?:on|online|awake|running)", "cannot", {"what": "mac"}), (r"open my projects?", "projects_show", {}), (r"what(?:'s| is) the (?:status|state) of (?:everything|all|things)|status of everything|where (?:do|does) (?:we|everything|things) stand", "attention", {}), (r"(?:is there )?anything new(?: today| with you)?|what(?:'s| is) new(?: today)?", "what_changed", {}), (r"(?:what else|and after that|then what|what comes after that)", "today", {}), (r"how much time do i have(?: left)?(?: today)?", "next_up", {}), (r"(?:give me )?something (?:quick|short|small|easy)(?: to do)?|(?:give me )?a quick (?:one|task|win)", "one_thing", {"length": "15 minutes"}),
    (r"(?:can you )?hear me(?: now)?|i (?:can'?t|cannot) hear you|testing(?: testing)?(?: 1 2 3| one two three)?|test|speak up", "short_word", {"what": "hear"}), (r"restart|refresh|reload|update yourself|(?:refresh|reload|restart) (?:the |this )?(?:page|app)", "short_word", {"what": "reload"}), (r"(?:let me |i want to |can i )?(?:talk|speak|switch)(?: to| with) (?:friday|edith|jarvis)", "short_word", {"what": "agents"}),
    (r"what (?:can|does|will) (?P<what>edith|friday|jarvis) do(?: for me)?|who is (?P<what2>edith|friday)|what is (?P<what3>edith|friday)", "short_word", {}), (r"go home|(?:show|open)(?: me)? (?:the |my )?(?:dashboard|home ?page|home screen|start page)|main (?:page|menu)", "short_word", {"what": "home"}), (r"(?:delete|erase|wipe|remove) (?:all )?(?:of )?my (?:data|account|records)", "short_word", {"what": "delete"}), (r"how much water should i drink(?: .+)?", "short_word", {"what": "water"}),
    (r"(?:check|correct|fix) (?:my |the |this )?(?:grammar|spelling|sentence|text)(?:[: ].+)?|proofread (?:this|it|my .+)", "short_word", {"what": "grammar"}), (r"(?:what should i charge for|how much (?:is|should i charge for|does)|what does) (?:a |an |my )?(?:web ?site|landing page|web ?page)(?: cost)?", "our_prices", {}),
)]
@tool("divide", "Divide one number by another", ME, "read", {"a": N, "b": N}, need=["a", "b"])
def divide(ctx, a, b):
    if not b: raise Refused("Nothing can be divided by zero.", "bad_input")
    return {"say": num(a / b) + ".", "value": a / b}
@tool("made_year", "What came in this year", G, "read", {})
def made_year(ctx):
    y = str(dt.date.today().year); P = [p for p in E.MO.done(E.MO.pays("")) if str(p["date"])[:4] == y and p["cents"] > 0 and p["currency"] == "USD" and p["is"] != "move"]
    if not P: raise Refused(f"No payment is on file for {y}. Say: Cedar paid me $500.", "not_ready")
    return {"say": f"{E.MO.usd(sum(p['cents'] for p in P))} came in during {y}, from {E.n_(len(P), 'payment')}. Trading accounts are not counted here.", "cents": sum(p["cents"] for p in P), "items": P[:12]}
AIDO = {"grammar", "price", "water"}
LAST = {"made_year", "sites_up", "due_show", "weather", "day_look", "followup_make", "list_put", "note_write", "copy_save", "today", "lead_board"}                              # another file may know these words better: asked after it
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_short"]
def early_short(text):
    ai = Q.brain.claude_ready() is True; hit = E.everyday(text, [x for x in _new if x[1] not in LAST and not (ai and x[2].get("what") in AIDO)])
    if hit and hit[0] == "that_task":                   # the real tool by its own name, so "undo that" and "do that again" know what happened
        try: t = the_task(); return ("task_done", {"task": t["id"]}) if hit[1].get("do", "done") == "done" else ("task_rank", {"task": t["id"], "to": hit[1]["do"]}) if hit[1]["do"] != "move" else ("task_set", {"task": t["id"], "due": re.sub(r"^(?:to|until|till|for) ", "", hit[1]["day"].strip(), flags=re.I)})
        except Refused: return hit
    return to_do(hit[1]["text"]) if hit and hit[0] == "task_said" else hit
tools.EARLY.append(early_short)
E.SAY += [x for x in _new if x[2].get("what") not in AIDO and not any(x[0].pattern == y[0].pattern for y in E.SAY)]
