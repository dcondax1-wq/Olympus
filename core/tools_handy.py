"""What people say to a phone all day and no other file took: what a day holds, how many hours between two towns, which week it is, his own birthday, he got paid, lunch with Sam on Friday, a proverb, count to ten.
All worked out here without an AI. What is not possible is said in one plain sentence with what is. Nothing is sent, booked or bought."""
import datetime as dt, json, pathlib, random, re, time
from . import store, tools, tools_accounts as A, tools_day as D, tools_everyday as E, tools_quick as Q, when as clock
from .tools import Refused, tool

ME, PLAN, G, RS = "Missions and memory", "Planning", "Markets and money", "Research"; T, N = {"type": "string", "maxLength": 300}, {"type": "number"}; n_ = E.n_
day_of = lambda s: dt.date.today() - dt.timedelta(1) if s.lower().strip() == "yesterday" else (w.start.date() if (w := clock.at(s)) else None)
nice = lambda d: "today" if d == dt.date.today() else "tomorrow" if d == dt.date.today() + dt.timedelta(1) else f"{d:%A}, {d:%B} {d.day}"
hm = lambda t: f"{dt.datetime.fromtimestamp(t):%I:%M %p}".lstrip("0")


# ------------------------------------------------------------------ days and hours
@tool("day_look", "Everything one day holds: appointments, tasks, birthdays, holidays", PLAN, "read", {"day": T}, need=["day"])
def day_look(ctx, day):
    from .tools_work import holiday
    d = day_of(day)
    if not d: raise Refused(f"I do not know which day {day} is.", "bad_input")
    lo = dt.datetime.combine(d, dt.time()).astimezone(); E_ = [e for e in A.between(lo, lo + dt.timedelta(1)) if dt.date.fromtimestamp(e["at"]) == d or e["day"]]; L = [t for t in store.find("task", scope="real", limit=5000) if t.get("status", "open") != "done" and str(t.get("due") or "")[:10] == d.isoformat()]
    B = [b["who"] for b in store.find("birthday", limit=2000) if str(b.get("day", ""))[-5:] == d.isoformat()[-5:]]; h = holiday(d); P = [f"{hm(e['at'])} {e['title']}" if not e["day"] else e["title"] for e in E_[:6]]; K = [t["title"] + (f" at {hm(A.C.epoch(t['due']))}" if "T" in str(t["due"]) else "") for t in L[:6]]
    say = [f"It is {h}." if h else "", f"{n_(len(E_), 'appointment')}: {'; '.join(P)}." if P else "", f"{n_(len(L), 'task')}: {'; '.join(K)}." if K else "", f"{' and '.join(B)} {'has' if len(B) == 1 else 'have'} a birthday." if B else ""]; name = nice(d); head = name[:1].upper() + name[1:]
    return {"say": f"{head}: " + (" ".join(s for s in say if s) or "nothing is written down.") + ("" if A._seen() else " No calendar is read here, so appointments that are only there are not in this."), "day": d.isoformat(), "items": [*E_, *L][:20]}
@tool("zone_between", "How many hours lie between two places", PLAN, "read", {"a": T, "b": T}, need=["a", "b"])
def zone_between(ctx, a, b):
    import zoneinfo
    def at(p):
        k = re.sub(r"^the ", "", p.strip().lower()); z = D.CITY.get(k) or next((n for n in sorted(zoneinfo.available_timezones()) if "/" in n and n.split("/")[-1].lower().replace("_", " ") == k), None)
        if not z: raise Refused(f"I do not know the time zone of {p.strip()}. Say a bigger city near it.", "bad_input")
        return dt.datetime.now(zoneinfo.ZoneInfo(z))
    x, y = at(a), at(b); h = (y.utcoffset() - x.utcoffset()).total_seconds() / 3600; a, b = (s.strip() if s != s.lower() else s.strip().title() for s in (a, b)); f = lambda t: f"{t:%I:%M %p}".lstrip("0")
    return {"say": (f"{b} is {abs(h):g} hour{'s' * (abs(h) != 1)} {'ahead of' if h > 0 else 'behind'} {a}." if h else f"{a} and {b} have the same time.") + f" Now it is {f(x)} in {a} and {f(y)} in {b}.", "hours": h}
@tool("year_is", "Which week of the year it is, how much of the year is left, or if a year is a leap year", ME, "read", {"what": T, "year": N})
def year_is(ctx, what="week", year=None):
    d = dt.date.today(); y = int(year or d.year); leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0); end = dt.date(d.year, 12, 31)
    if what == "leap": nx = next(k for k in range(y + 1, y + 9) if k % 4 == 0 and (k % 100 != 0 or k % 400 == 0)); return {"say": f"{'Yes' if leap else 'No'}, {y} is {'a' if leap else 'not a'} leap year. The next one is {nx}.", "leap": leap}
    return {"say": f"Week {d.isocalendar()[1]}. {d:%A}, {d:%B} {d.day} is day {d.timetuple().tm_yday} of {d.year}; {n_((end - d).days, 'day')} {'is' if (end - d).days == 1 else 'are'} left.", "week": d.isocalendar()[1]}
@tool("my_birthday", "Keep your own birthday, or say how long until it", ME, "write", {"day": T})
def my_birthday(ctx, day=""):
    if day:
        w = clock.at(re.sub(r",? \d{4}$", "", day)); x = w and w.start.date()
        if not x: raise Refused("Which day? Say: my birthday is May 3.", "bad_input")
        store.put("birthday", {"who": "me", "day": f"{x:%m-%d}", "title": "My birthday"}, key="birthday:me", by="owner")
    b = next((b for b in store.find("birthday", limit=2000) if b["who"] == "me"), None)
    if not b: raise Refused("You have not told me. Say: my birthday is May 3.", "bad_input")
    x, n = Q.next_(b["day"])[:2]; return {"say": ("Noted. " if day else "") + (f"Your birthday is {x:%A}, {x:%B} {x.day}: " + ("today. Happy birthday." if not n else "tomorrow." if n == 1 else f"in {n} days.")), "days": n}


# ------------------------------------------------------------------ pure chance, counting, a kind word
@tool("dice", "Roll some dice, or a number by pure chance", ME, "read", {"count": T, "high": N})
def dice(ctx, count="one", high=6):
    n = int(count) if count.isdigit() else {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}.get(count.lower(), 1); n = min(max(n, 1), 20); L = [random.SystemRandom().randint(1, int(high)) for _ in range(n)]
    return {"say": f"{L[0]}." if n == 1 else f"{', '.join(map(str, L[:-1]))} and {L[-1]}: {sum(L)} together.", "rolled": L}
WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()
@tool("count_to", "Count to a number", ME, "read", {"n": T}, need=["n"])
def count_to(ctx, n):
    k = int(n) if n.isdigit() else WORDS.index(n.lower()) if n.lower() in WORDS else 0
    if not 0 < k <= 100: raise Refused("I count to anything up to a hundred.", "bad_input")
    return {"say": ", ".join(WORDS[i] if i <= 20 else str(i) for i in range(1, k + 1)).capitalize() + "."}
OLD = ("Well begun is half done.", "Little strokes fell great oaks.", "A smooth sea never made a skilled sailor.", "Fall seven times, stand up eight.", "The best time to plant a tree was twenty years ago. The second best time is now.", "Slow is smooth, and smooth is fast.", "Many hands make light work.", "Measure twice, cut once.", "Constant dripping wears away the stone.", "You cannot plough a field by turning it over in your mind.")
STORY = ("A baker opened a shop on a street where nobody walked. The first week she sold three loaves. She put a bench in front of the window and gave the first cup of coffee away. People sat. People who sit get hungry. By spring she had to buy a second bench.",
         "Two brothers had to cross a hill before dark. One ran ahead and rested, ran and rested. The other walked. At the top the walker found his brother asleep under a tree, woke him, and they came home together. The runner still says he was first.",
         "A clockmaker had one clock that was always four minutes slow. He never repaired it. When customers asked, he said: this one is for whoever comes in late. It was the only clock he sold every year, because every year somebody needed it.")
@tool("lift", "A proverb, a push with your own numbers, or a very short story", ME, "read", {"what": T})
def lift(ctx, what="proverb"):
    if what == "story": return {"say": random.SystemRandom().choice(STORY)}
    if what != "push": return {"say": random.SystemRandom().choice(OLD) + " An old proverb."}
    L = store.find("task", scope="real", limit=5000); done = [t for t in L if t.get("status") == "done" and (t.get("done_at") or t["at"]) > time.time() - 7 * 86400]; todo = [t for t in L if t.get("status", "open") != "done"]; s = min(todo, key=lambda t: (str(t.get("due") or "9"), t.get("minutes") or 99), default=None)
    return {"say": (f"You finished {n_(len(done), 'thing')} in the last seven days. That was you. " if done else "") + (f"Take the next one, only ten minutes of it: {s['title']}. Say: set a timer for 10 minutes." if s else "Your list is empty. Say one thing you want done by tonight, and I hold you to it.") + " " + random.SystemRandom().choice(OLD), "items": [s] if s else []}


# ------------------------------------------------------------------ what is not possible, and what is
PLAIN = {"made": "I was built for you, in your own project, Olympus. I run on your own things; bigger questions go to an AI you choose.", "real": "No, I am a program. The records, sums and drafts I give you are real, and I say so when I do not know something.", "love": "I am a program, so no. But I keep an eye on your things all day, and I do not get tired of it.", "sing": "My voice is made for talking, not for singing. Say play and a song, and you get a real singer.",
         "game": "I can flip a coin, roll dice, think of a number, or quiz you on your own cards. Say: roll two dice.", "ip": "A page cannot see that. On an iPhone: Settings, Wi-Fi, tap the small i next to your network.", "phone": "A page cannot see the exact model. On an iPhone: Settings, General, About.", "app": "A whole app needs an AI on your computer: say it there, with one line on what it should do, and I plan it with you first. A list, a form or a calculator page I can start with you here: say what goes in it.",
         "draw": "Pictures need an AI, and none is ready here. Say what the picture is for, and I write you the exact words to order it with.", "show": "Paste the words, or drop the picture or file here, and I go through it with you.", "scam": "Do not tap anything in it yet. Signs of a scam: it hurries you, wants a code, a gift card or a password, or the sender's address is not the real one. A bank never asks for a code. Call the company with the number on your own card, not the one in the message. Paste it here, and I look at it with you.",
         "advice": "That is yours to decide: I never say buy or sell, and I place nothing. I can give you the price, or work out what you would win or lose. Say: how is bitcoin doing.", "sites": "Which website, and what is wrong with it? Say for example: check the website bakery.example.", "location": "I cannot see where you are. In Messages, tap the name at the top of the talk, then Send My Current Location.", "facetime": "Only your phone can start that. Open FaceTime and type the name."}
@tool("plain_word", "Say in one sentence what is not possible here, and what is", ME, "read", {"what": T}, need=["what"])
def plain_word(ctx, what): return {"say": PLAIN.get(what, "That I cannot do.")}
@tool("paid_by", "Write down money you received when the name is still missing", G, "write", {"amount": T}, need=["amount"])
def paid_by(ctx, amount): return {"say": f"Good. From whom did you get {amount}?", "ask": {"tool": "money_in", "args": {"amount": amount}, "slot": "who", "want": "text", "choices": []}}
@tool("translate_ask", "Ask for the missing language of a translation", RS, "read", {"text": T}, need=["text"])
def translate_ask(ctx, text): return {"say": f"Into which language should I put \"{text}\"?", "ask": {"tool": "translate_tap", "args": {"text": text}, "slot": "to", "want": "text", "choices": []}}


@tool("best_day", "Three things that move you forward today: the one that is due, the one for money, the one for you", PLAN, "read", {})
def best_day(ctx):
    from agency import bot as B
    from .tools_org import inbox, site_tasks
    site_tasks(); I = [i for i in inbox() if i["kind"] != "event"]; a = I[0] if I else None; b = next((i for i in I[1:] if i.get("room") in ("agency", "money")), None); p = json.loads((pathlib.Path(B.__file__).parent / "pricebook.json").read_text("utf-8"))["packages"][0]
    done = {x["habit"] for x in store.find("habitlog", limit=2000, day=str(dt.date.today()))}; h = next((x["title"] for x in store.find("habit", limit=200, status="on") if x["title"].lower() not in done), "")
    return {"say": "Three things today. " + (f"First: {a['title'].rstrip('.')}. " if a else "First: nothing is due, so the morning is yours. ") + (f"For money: {b['title'].rstrip('.')}. " if b else f"For money: write to one business that needs a website; one yes is ${p['setup']:,}. ") + (f"For you: {h.lower()}." if h else "For you: a 20 minute walk."), "items": [i for i in (a, b) if i]}


@tool("saved_up", "What a sum put away every week or month comes to", G, "read", {"amount": N, "every": T, "n": N, "unit": T}, need=["amount", "every", "n"])
def saved_up(ctx, amount, every, n, unit="month"):
    """no interest, no promise: how many times, times how much"""
    D_ = {"day": 1, "week": 7, "paycheck": 14, "month": 365.25 / 12, "year": 365.25}; k = round(n * D_[unit] / D_[every]) if every != unit else round(n); return {"say": f"${amount * k:,.2f}".removesuffix(".00") + f": {k} times ${amount:,.2f}".removesuffix(".00") + ", without interest.", "total": amount * k, "times": k}
@tool("our_prices", "What the agency charges: every package, set up and by the month, from the one price book", "Agency", "read", {})
def our_prices(ctx):
    from agency import bot as B
    b = json.loads((pathlib.Path(B.__file__).parent / "pricebook.json").read_text("utf-8")); P = b["packages"]; d = lambda x: f"${x:,}"; p = P[0]
    return {"say": f"{d(p['setup'])} for the {p['name'].lower()}: {p['pages']} pages in {p['days']} days, half of it before you start, then {d(p['monthly'])} a month.", "detail": "; ".join(f"{x['name']} {d(x['setup'])} and {d(x['monthly'])} a month" for x in P[1:]) + ".", "table": {"head": ["Package", "Set up", "A month"], "rows": [[x["name"], d(x["setup"]), d(x["monthly"])] for x in P]}}
@tool("tax_aside", "What to put away for taxes from money you got, by your own rule of 30 percent", G, "read", {"amount": N}, need=["amount"])
def tax_aside(ctx, amount): return {"say": f"${amount * .3:,.2f}".removesuffix(".00") + " by your own rule of 30 percent. That leaves " + f"${amount * .7:,.2f}".removesuffix(".00") + ". Pay from a normal job is already taxed; this is for client and trading money.", "aside": round(amount * .3, 2)}


# ------------------------------------------------------------------ how people say it
DAY = r"(?:today|tomorrow|yesterday|tonight|(?:on |this |next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:on )?(?:january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}(?:st|nd|rd|th)?)"; MEET = r"(?:lunch|dinner|breakfast|brunch|coffee|drinks|a? ?(?:phone |video )?call|an? (?:meeting|appointment)|meeting|appointment)"; NUM = r"(?:\d+|a|one|two|three|four|five|six)"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"(?:so |and )?what (?:do|have) i (?:have |got |need to do |have to do )(?:on |planned |going on |scheduled |to do )?(?P<day>{DAY})|what(?:'s| is)(?: my)?(?: the)? (?:plan|schedule|agenda|on|happening|planned|coming up|day)(?: like| for| on)? (?P<day2>{DAY})|(?:how|what) (?:does|will) (?P<day3>{DAY}) look(?: like)?|(?:show me |show )?my (?P<day4>{DAY})(?:'s (?:plan|schedule|day|agenda))?|anything (?:on |planned |going on )?(?:for )?(?P<day5>{DAY})|what should i do (?P<day6>{DAY})|(?:my )?(?:schedule|agenda|plan) for (?P<day7>{DAY})", "day_look", {}),
    (r"what (?:do i (?:need|have) to do|is due|do i have|is on(?: my list)?|are my tasks)(?: for)? this week|(?:my )?(?:tasks|week)(?: for)? this week", "due_show", {"when": "this week"}),
    (r"(?:what(?:'s| is) the |how (?:big|much) is the )?time (?:difference|zone difference) between (?P<a>.+?) and (?P<b>.+)|how many hours (?:is it |are there )?between (?P<a2>.+?) and (?P<b2>.+)|how many hours (?:ahead|behind) (?:of (?P<a3>[\w ]+?) )?is (?P<b3>[\w ]+)", "zone_between", {}),
    (r"what (?:week|number week|week number|week of the year) (?:is it|is this|are we in)|which week (?:is it|is this)|what day of the year is it|how many days are left (?:in|of) (?:the|this) year", "year_is", {}), (r"is (?:it|this|this year|(?P<year>\d{4})) a leap year", "year_is", {"what": "leap"}),
    (r"my birthday(?:'s| is) (?:on )?(?P<day>.+)|i was born on (?P<day2>.+)", "my_birthday", {}), (r"(?:how (?:many days|long)(?: is it)? until|when(?:'s| is)) my birthday", "my_birthday", {}),
    (rf"(?:roll|throw) (?P<count>{NUM}) (?:dice|die)", "dice", {}), (r"(?:give me |pick |say )?(?:a )?random number", "dice", {"high": 100}), (r"count (?:to|up to) (?P<n>\w+)(?: for me)?", "count_to", {}), (r"spell (?:the word |out )?(?P<who>[a-z]{3,})(?: for me)?", "name_spell", {}),
    (r"(?:give me |tell me |say |i need )?(?:a |an |some )?(?:quote|proverb|saying|wise words|words of wisdom)(?: (?:of|for) (?:the day|today))?", "lift", {}), (r"(?:please )?(?:motivate|inspire|encourage|push) me|(?:i need|give me)(?: some| a bit of)? (?:motivation|encouragement|inspiration)|i (?:can't|cannot|don't want to) (?:do (?:this|it)|work)(?: today| anymore)?", "lift", {"what": "push"}), (r"tell me (?:a |another )?(?:short )?(?:bedtime )?story|(?:a )?bedtime story", "lift", {"what": "story"}),
    (r"help me (?:to )?(?:focus|concentrate)", "focus_start", {}), (r"(?:bring|get|put|give) (?:it|that|them)(?: to me)? back|i (?:want|need) (?:it|that) back|i did(?:n't| not) mean (?:to do )?that", "undo_last", {}),
    (rf"i (?:just )?(?:got paid|earned|made) (?P<amount>{Q.AM})(?: today| yesterday| just now)?", "paid_by", {}),
    (r"(?:help me |let'?s |time to |i want to |i need to )?(?:lock(?: me)? in|be(?:come)?(?: (?:my|the))? best(?: i can be| version of (?:me|myself))?)|make me (?:the best i can be|better|rich|money)|coach me(?: today)?|(?:my |the |what are (?:my |the )?)?three things(?: for)?(?: today)?|be my coach|how (?:can|do) i (?:get|be|become) better(?: today)?|what (?:will|would|can) move me forward(?: today)?", "best_day", {}),
    (r"what(?:'s| is) the (?:one|biggest|most important|most valuable|best|main|number one) (?:thing|task|move|step) (?:(?:that )?i (?:should|can|need to|must|have to) (?:do|finish)|to do|for me)(?: (?:today|now|right now|first|this week))?|what should i (?:focus|concentrate) on(?: (?:today|now|right now|first))?", "best_day", {}), (rf"(?:add|note)(?: a| the| my)?(?: new)? (?:subscription|recurring bill|monthly bill)(?: for| to|:)? (?P<what>[\w&' .+-]+?),? (?:for |at |costs? )?(?P<amount>{Q.AM}) ?(?:a|per|every|each|/) ?(?P<every>month|year|week)|(?:add|note) (?P<what2>[\w&' .+-]+?) subscription,? (?:for |at )?(?P<amount2>{Q.AM}) ?(?:a|per|every|each|/) ?(?P<every2>month|year|week)|i (?:pay|subscribed? to) (?P<what3>[\w&' .+-]+?),? (?:for )?(?P<amount3>{Q.AM}) ?(?:a|per|every|each|/) ?(?P<every3>month|year|week)", "bill_note", {}),
    (r"(?:if i |how much is it if i )?(?:save|put away|put aside|saving)s? \$?(?P<amount>[\d,.]+)(?: dollars)? (?:a|per|every|each) (?P<every>day|week|month|paycheck) for (?P<n>\d+) (?P<unit>day|week|month|year)s?", "saved_up", {}),
    (r"how much (?:tax(?:es)? )?(?:should|do|must) i (?:set aside|put away|put aside|save|keep)(?: for tax(?:es)?)? (?:from|of|on|out of) \$?(?P<amount>[\d,.]+)(?: dollars)?(?: for (?:the )?tax(?:es)?)?", "tax_aside", {}),
    (r"what (?:am|did|have) i (?:forget(?:ting)?|forgotten|miss(?:ing|ed)?)(?: today)?|am i forgetting (?:any|some)thing", "attention", {}), (r"(?:who|which (?:lead|business|client)) (?:should|do|can|must) i (?:e-?mail|write(?: to)?|contact|message|reach out to|start with)(?: first| next| today)?", "lead_board", {}),
    (r"(?:read|show|tell)(?: me| us)? (?:all )?(?:of )?my notes", "notes_show", {}), (r"what did i (?:tell you|say|write|note)(?: down)? about (?P<q>.+)", "recall", {}), (r"(?:please )?(?:watch|check|keep an eye on) my (?:e-?mails?|mail|inbox)", "mail_today", {}),
    (r"find (?:me )?(?:a |some )?(?:free )?(?:time|slot|gap|hour)(?: (?:for|to) .+?)? (?P<day>today|tomorrow|(?:on |this |next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day)", "day_free", {}),
    (r"(?:when(?:'s| is)|what(?:'s| is)) (?:my |the )?next (?:bill|payment)(?: due)?", "bills_next", {}), (r"(?:what|which|how many) (?:clients|customers) (?:do i|do we|have i|have we) (?:have|got)|who are my (?:clients|customers)", "people_show", {}),
    (rf"(?:(?:please )?(?:schedule|plan|add|put|set up|arrange|i have|i've got|there(?:'s| is)) )?(?P<title>(?:(?:my|the) )?{MEET}(?: with (?:my |the )?[\w'-]+(?: (?-i:[A-Z][\w'-]+))?)?)(?: (?:to|on|in|into) (?:my|the) calendar)?,? (?P<when>(?:on |at |next |this )?(?:today|tomorrow|tonight|noon|(?:mon|tues|wednes|thurs|fri|satur|sun)day|(?:january|february|march|april|may|june|july|august|september|october|november|december) \d|\d).*)", "appointment", {}),
    (rf"(?:cancel|call off|drop) (?P<event>(?:my |the )?(?:lunch|dinner|breakfast|brunch|coffee|drinks|appointment|meeting|call)(?: (?:with|at|on) .+)?)", "event_off", {}),
    (r"(?:please )?(?:learn|keep in mind|don'?t forget) that (?P<text>.+)", "remember", {}), (r"translate (?P<text>[\w' ]{2,60})", "translate_ask", {}),
    (r"(?:who|what company) (?:made|built|created|programmed|invented|owns) you|where do you come from", "plain_word", {"what": "made"}), (r"are you (?:real|human|a (?:real )?(?:person|human|robot|bot|computer)|alive|conscious|an ai)|what are you", "plain_word", {"what": "real"}), (r"do you (?:love|like|hate|miss) me|i love you|marry me|will you marry me", "plain_word", {"what": "love"}), (r"(?:can you )?sing(?: me)?(?: a song| something| for me)?|sing happy birthday", "plain_word", {"what": "sing"}),
    (r"(?:let'?s |can we |i want to )?play (?:a )?(?:game|trivia|chess|cards)(?: with me)?|(?:let'?s |can we )?play something(?: fun)?", "plain_word", {"what": "game"}), (r"quiz me|test me", "card_next", {}), (r"what(?:'s| is) my ip(?: address)?", "plain_word", {"what": "ip"}), (r"what (?:phone|device|iphone)(?: model)? (?:is this|do i have|am i (?:on|using))", "plain_word", {"what": "phone"}),
    (r"(?:build|make|create|write|code)(?: me| us)? (?:a |an |another |my )?(?:new )?(?:mobile |phone |iphone )?(?:app|application|program|software)", "plain_word", {"what": "app"}), (r"(?:draw|paint|sketch|generate|create|make)(?: me)? (?:a |an |another )?(?:picture|image|drawing|photo|painting|sketch)(?: of .+)?", "plain_word", {"what": "draw"}),
    (r"(?:explain|read|check) (?:this|that|it)(?: to me| for me)?|what does (?:this|that|it) (?:say|mean)", "plain_word", {"what": "show"}), (r"is (?:this|that|it|this (?:e-?mail|message|text|call|website|offer))(?: a)?(?: real or a)? (?:scam|fake|phishing|legit|fraud|real)", "plain_word", {"what": "scam"}),
    (r"(?:should i|is it a good time to|would you) (?:buy|sell|short|invest in|hold) .+", "plain_word", {"what": "advice"}), (r"(?:fix|repair) (?:my|the|our) (?:web ?site|web ?page|home ?page)", "plain_word", {"what": "sites"}), (r"(?:send|share|text) (?:.+ )?my (?:current )?location(?: (?:to|with) .+)?", "plain_word", {"what": "location"}), (r"(?:face ?time|video ?call) (?:with )?.+", "plain_word", {"what": "facetime"}),
)]
@tool("bills_next", "Which bill comes next", G, "read", {})
def bills_next(ctx):
    L = sorted((x for x in store.find("subscription", limit=2000) if x.get("next") and str(x["next"])[:10] >= dt.date.today().isoformat() and x.get("status") not in ("off", "gone", "cancelled")), key=lambda x: str(x["next"]))
    if not L: raise Refused("No bill with a day is on file. Say for example: add a bill: rent 1200 on the first.", "not_ready")
    x = L[0]; d = dt.date.fromisoformat(str(x["next"])[:10]); return {"say": f"{x['title']}" + (f", ${x['cents'] / 100:,.2f}".removesuffix(".00") if x.get("cents") else "") + f", {nice(d)}." + (f" After that {L[1]['title']}, {nice(dt.date.fromisoformat(str(L[1]['next'])[:10]))}." if len(L) > 1 else ""), "items": L[:10]}
AIDO = {"story", "draw", "app", "show", "scam"}                            # with an AI ready these are its work, not a plain sentence
FIRST = {"best_day", "our_prices", "attention", "paid_by", "saved_up", "tax_aside", "notes_show", "recall", "mail_today", "day_free", "day_look", "due_show", "my_birthday", "dice", "remember", "bills_next", "event_off", "plain_word", "card_next", "people_show", "zone_between", "year_is", "undo_last", "bill_note"}
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_handy"]
def early_handy(text):
    ai = Q.brain.claude_ready() is True; hit = E.everyday(text, [x for x in _new if x[1] in FIRST and x[2].get("what") not in AIDO or not ai and (x[1] == "translate_ask" or x[2].get("what") in AIDO)])
    return ("today", {}) if hit and hit[0] == "day_look" and hit[1].get("day", "").lower() == "today" else hit                                   # today has a fuller answer of its own
tools.EARLY.append(early_handy)
E.SAY += [x for x in _new if x[2].get("what") not in AIDO and x[1] != "translate_ask" and not any(x[0].pattern == y[0].pattern for y in E.SAY)]
