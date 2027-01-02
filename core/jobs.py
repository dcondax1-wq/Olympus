"""Do this while I am gone: a job he hands over, one record that survives a restart and runs once. What he says is read here; the tools are in core/tools_jobs.py; the page's half is jarvis/extra/jobs.js.

job: {"title", "words": what to do in his words, "do": look | own | tool | leads, "where": here | mac | pc, "state": waiting | running | done | failed | cancelled | every (repeats; each time makes a job of its own) | set (once, later),
      "why": one honest line while it waits, "pieces": [{"id", "h", "q", "state", "text", "sources", "tries"}], "result": {"say", "parts": [{"h", "text"}], "sources", "web", "by"}, "seen", "of": the repeating job it came from}
look = questions to the world, one piece after another. On his computer a mission asks them (core/brain.py); on the phone the open page asks them (job_next / job_got), because a phone page sleeps while it is closed.
own = a page made of his own records: nothing of it leaves the device. tool = one tool of this computer that looks or prepares. leads = the search for businesses (team LEADS).
Never in a job: send, post, pay, trade, delete. Three locks: his sentence (bad), the list of tools (may), and a guard in front of every call of a job's mission (guard). What a page or an AI answered is text: it is shown, never read as an order."""
import datetime as dt, re, secrets, time
from . import brain, missions, store, tools
from .tools import Refused

OPEN, LEASE, TRIES, CUTS = ("waiting", "running"), 100, 3, 8
I = r"i(?:['’ ]?m| am)?"
AWAY = re.compile(rf"\b(?:(?:while|when|as|during the time) (?:{I} )?(?:gone|away|asleep|sleep(?:ing)?|out(?: of (?:the house|town))?|at (?:work|the gym|school|dinner|church)|offline|busy|driving|in bed|not here|on the road)|(?<!\bthe )(?<!\ban )over ?night(?! (?:high|low|move|gap|range|session|futures|shift|trip|bag|stay|flight|bus|train|guest|rate|shipping|delivery|oats|nq|es|mnq|hours|market|news|success|sensation))|during the night|(?:before|by the time|until|till?) (?:i (?:wake(?: up)?|get (?:up|back|home)|come (?:back|home))|{I} back)|when (?:i (?:get|come) (?:back|home|up)|{I} back)|(?:by|for) (?:the |tomorrow )?morning|in the background)\b", re.I)
BACK = re.compile(rf"^(?:when|once|by the time) (?:{I}|i get|i come) (?:back|up|home|awake),? ", re.I)
# "while I do something else", "and get back to me", "tell me later": he goes on with his day, the looking up runs beside it. Only at the end of the sentence and only for something to find out
BESIDE = re.compile(rf"[,;.]? *\b(?:while|when) (?:{I} )?(?:(?:do|doing|work|working|get|getting|keep|go|going) (?:on )?(?:with )?(?:something else|some(?:thing)? other (?:things?|stuff|work)|other (?:things?|stuff|work)|my (?:own )?(?:thing|work|day)|working|on with (?:my day|things))|(?:cook|eat|shower|clean|drive|work|train)(?:ing)?)(?: (?:for a (?:bit|while)|now))?$", re.I)
REPORT = re.compile(r"(?:[,;.]|,? (?:and|then|and then))? *\b(?:(?:get|come|report) back to me(?: (?:later|with (?:it|that|them|an answer|the answer|what you find)|when (?:you(?:['’]?re| are|r)? (?:done|finished|ready)|it(?:['’]?s| is) (?:done|ready))))?|(?:tell|show|ping) me (?:later(?: on)?|when (?:you(?:['’]?re| are|r)? (?:done|finished|ready)|you (?:have|got) (?:it|something|an answer)|it(?:['’]?s| is) (?:done|ready)))|let me know (?:later(?: on)?|when (?:you(?:['’]?re| are|r)? (?:done|finished|ready)|you (?:have|got) (?:it|something|an answer)|it(?:['’]?s| is) (?:done|ready)))|(?:there(?:['’]?s| is) )?no (?:rush|hurry)|take your time)$", re.I)
SEEK = re.compile(r"^(?:do (?:some |a bit of |the )?)?(?:research|look(?:ing)? (?:up|into)|look for|find(?: out)?|figure out|dig into|read up on|investigate|check out|compare|search|work out|collect|gather)\b", re.I)
WITH = re.compile(r"\b(?:what|how|why|calories|burn|music|songs?|podcasts?|playlists?|videos?|audiobooks?|something) (?:\w+ ){0,6}$", re.I)          # "find a podcast while I cook": the cooking belongs to the podcast
NIGHT = re.compile(r"\b(?:tonight|by tomorrow|for tomorrow)\b", re.I)
ON = re.compile(r"\b(?:when(?:ever)?|once|as soon as|next time|if) (?:my |the )?(?P<d>mac ?book|mac|computer|windows(?: pc)?|pc|laptop|desktop)(?:['’]?s| is| comes| wakes| gets| goes)?(?: back)?(?: on(?:line)?| up| awake| there| running)(?: again)?\b", re.I)
AT = re.compile(r"\bon (?:my |the )?(?P<d>mac ?book|mac|computer|windows pc|pc|laptop)\b", re.I)
DAYS = r"mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun"
CLOCK = r"(?:at|around|by) (?P<at>noon|midnight|\d{1,2}(?::\d\d)?(?: ?[ap]\.?m\.?)?)"
EVERY = re.compile(rf"(?:\b(?:every|each) (?P<e>day|morning|evening|night|weekday|week|month|(?:{DAYS})(?:day)?)\b|\bon (?P<p>(?:{DAYS})days)\b|\b(?P<l>daily|weekly|monthly)\b(?! (?:report|summary|brief|page|list|plan)))(?: (?:morning|evening|night))?(?: on the (?P<n>\d{{1,2}})(?:st|nd|rd|th)?)?(?:,? {CLOCK})?", re.I)
LATER = re.compile(rf"^(?:(?P<d>tomorrow|today)(?: (?P<part>morning|evening|night|afternoon))?(?:,? {CLOCK})?|in the (?P<m>morning|evening)|{CLOCK.replace('?P<at>', '?P<at2>')}(?: (?P<d2>tomorrow|today|tonight))?),? ", re.I)
LEAD = re.compile(r"^(?:(?:hey|hi|ok(?:ay)?|yo|so|and|then|also|please|pls|jarvis|sir|um+|uh+|alright|right|now|just|go ahead and|(?:can|could|would|will) (?:you|u)(?: please)?|i (?:want|need|would like) you to|i['’]?d like you to|(?:here(?:['’]?s| is) )?(?:a |another |one more |new )?(?:job|task|mission)(?: for (?:you|u|tonight|later))?\s*[:,-]?|(?:do|handle|take care of|get|finish|run) (?:this|that|it|these|this one)(?: (?:for me|done))?\s*[:,-]?|while you['’]?re at it)[ ,.:-]+)+", re.I)
WANT = re.compile(r"^(?:(?:i|we) (?:want|need|would like|wanna have|want to have)|i['’]?d like|have|get me|give me|make me|write me|make|write|prepare|put together|do|build me) (?:me )?(?=(?:an? |the |one |some )?(?:\w+ ){0,2}(?:page|report|summary|write-?up|overview|comparison|briefing|one-?pager|breakdown|research|rundown)\b)", re.I)
PAPER = re.compile(r"^(?:an? |the |one |some )?(?:\w+ ){0,2}?(?:page|report|summary|write-?up|overview|briefing|one-?pager|breakdown|research|rundown) (?:on|about|of|for|covering) ", re.I)
TAIL = re.compile(r"[,;]? (?:and|then|and then) (?:then )?(?:write (?:it|that|them|this)(?: all)? (?:up|down)|(?:give|show|send|tell|bring|get) me (?:back )?(?:the |a |what |your |one )?(?:results?|summary|page|answers?|report|best (?:one|ones)|you (?:find|found|learn|got))?(?: (?:in the morning|later|tomorrow|when (?:i['’]?m|i get|i wake) \w+))?|put (?:it|them|that|everything) (?:all )?(?:on|in|into) (?:one|a|1) (?:page|report)|(?:make|write) (?:me )?an? (?:page|report|summary|list|write-?up)(?: (?:out )?of (?:it|that|them))?|have (?:it|that|them) ready|let me know)$|[, ]+(?:for me|ready|please|pls|thanks|thank you|ok|sir|jarvis)$", re.I)

GONE = r"(?:send|e-?mail|text|message|dm|call|phone|ring|post|tweet|publish|share|upload|reply to|answer (?:my|the|his|her|their) (?:mail|e-?mails?|texts?|messages?)|submit|apply|sign (?:me |us )?up|subscribe|unsubscribe|log ?in|register|invite)"
PAY = r"(?:pay|buy|purchase|order(?! (?:them|it|those|these|by))|donate|transfer|wire|withdraw|deposit|book(?= (?:me|a|an|the|my|us)\b)|rent(?= (?:me|a|an)\b)|renew|cancel (?:my|the) (?:\w+ )?(?:subscription|membership|plan|card|order))"
WIPE = r"(?:delete|remove|erase|wipe|trash|uninstall|empty (?:the|my) (?:trash|bin)|format (?:the|my)|get rid of|throw (?:away|out)|clear (?:out )?(?:the|my)|shred|install|run (?:this|that|the|a) (?:command|script|code)|reset)"
TRADE = r"(?:sell|short|go (?:long|short)|arm|flatten|trade|scalp|(?:start|turn on|resume|restart|run) (?:the |my )?(?:bots?|trading|strateg\w+|atlas|lit))"
START = r"(?:^|\b(?:and|then|,|;|also) (?:then )?(?:please )?)"
BAD = [(re.compile(START + TRADE + r"\b", re.I), "trade"), (re.compile(START + PAY + r"\b", re.I), "pay"), (re.compile(START + WIPE + r"\b", re.I), "wipe"), (re.compile(START + GONE + r"\b", re.I), "send")]
NO = {"trade": "No. I never place, size, arm or close a trade, and nothing in a job can.", "pay": "No. Paying, buying and booking stay with you. I can find the best price while you are gone: say \"compare prices for\" and what it is.",
      "wipe": "No. Nothing gets deleted, installed or reset while you are gone. Say it when you are here and you see the list first.", "send": "No. I never send, post or sign up for anything while you are gone. I can have the words ready: say \"write\" and who it is for, and you press send."}

CLAUDES = re.compile(r"^(?:have|get|ask|tell|let) claude\b|^(?:build|design|code|fix|program|develop|redesign|test|improve|debug|refactor|draw|create)\b|^(?:work on|make|finish) (?:me )?(?:an? |the |my )?(?:\w+ ){0,3}(?:logo|website|site|app|page for|landing page|demo|program|script|video|design|code|colors?|charts?)\b", re.I)
OTHERS = re.compile(r"^(?:remind|wake|ring|set|start|play|turn|note|remember|add|put|log|save|stop|pause|cancel|open|lights?|mute|be quiet|keep quiet|practi[cs]e)\b", re.I)          # one answer now, or a thing with a tool of its own: never a job
LOOK = re.compile(r"^(?:do (?:some |a bit of |the )?)?(?:research(?:ing)?|look(?:ing)? (?:up|into)|look for|find out|figure out|dig into|read up on|study|learn(?: everything)? about|investigate|check out|compare|search(?: (?:for|the web for|online for))?|find(?: me)?|get me|give me|list|make (?:me )?a list of|collect|gather|see|work out|explain|work on|tell me)\s+(?:about |on |if |whether )?(?P<x>.+)$", re.I)
ASK = re.compile(r"^(?:what|which|who|how|why|where|when|is|are|does|do|can|should)\b", re.I)
LIKE = re.compile(r"^(?:(?:the|some|a few) )?(?:(?P<n>\d{1,2}|two|three|four|five|six|seven|eight|nine|ten|a dozen|twenty) )?(?:(?:of )?the )?(?P<b>best|top|cheapest|good|fastest|most \w+|biggest|highest paid|easiest)(?: (?P<n2>\d{1,2}|two|three|four|five|six|seven|eight|nine|ten|twenty))? (?P<x>.+)$", re.I)
TOWN = r"(?:roofers?|plumbers?|electricians?|landscapers?|dentists?|salons?|barbers?(?: ?shops?)?|restaurants?|cafes?|bakeries|gyms?|contractors?|painters?|cleaners|cleaning (?:companies|services)|mechanics?|auto shops?|body shops?|movers|lawyers?|law firms|florists?|tattoo shops?|shops|stores|businesses|leads|companies|hvac(?: companies)?|handym[ae]n|locksmiths?|vets?|chiropractors?|pest control(?: companies)?|towing(?: companies)?)"
LEADS = re.compile(rf"^(?:work on |find(?: me)?|get me|look for|make (?:me )?|research|search for|list|collect|build (?:me )?)?\s*(?:an? list of |the list of |list of )?(?:\d+ |some |a few |ten |five |twenty |more |new |local |small )*{TOWN}\b.*\b(?:in|near|around|with(?:out)?)\b.+$|^(?:find|get) (?:me )?(?:\d+ |some |more |new |a few )*(?:leads|clients|customers)\b.*$", re.I)
IDIOM = re.compile(r"\b(?:make|making|earn|earning|get|getting|makes?|brings? in) (?:me )?(?:\w+ )?(?:money|cash|income|paid|dollars)\b.*\b(?:while|when|as) i['’ ]?(?:m |am )?(?:sleep|asleep|sleeping)\b", re.I)          # a wish, not a job
FILES = re.compile(r"\b(?:files?|folders?|downloads?|desktop|documents|disk|trash|photos|screenshots|storage)\b", re.I)
OWN = [("week", re.compile(r"\b(?:list|plan|page|overview|summary|look)\b.*\b(?:(?:i|we) (?:have|need|got) to do|to-?dos?|my tasks)\b.*|\b(?:what (?:i|we) (?:have|need|got) to do|my (?:week|to-?do(?: list)?|tasks))\b.*|^(?:the |a )?(?:week(?:ly)? (?:plan|overview|summary|list))$", re.I)),
       ("money", re.compile(r"\b(?:my )?(?:money|finance|financial|spending|cash|budget|bills?)\b(?: (?:summary|report|overview|page|check|update|list|look|review))?$|\b(?:summary|report|overview|page|look) (?:of|on|at|about) (?:my |the )?(?:money|finances|spending|bills?|budget|cash)\b|\bmy (?:money|finances|spending|bills)\b", re.I)),
       ("clients", re.compile(r"\bwho (?:i|we) (?:need|have|should|got) to (?:follow up|call|write|answer)|\b(?:follow-?ups?|my (?:clients?|leads|deals|pipeline)|client (?:list|summary|report|overview))\b", re.I)),
       ("day", re.compile(r"\b(?:my day|what(?:['’]?s| is) (?:on )?(?:today|tomorrow)|my (?:schedule|agenda|calendar|appointments)|day (?:plan|overview)|what my day looks like)\b", re.I))]
NAMES = {"week": "Your week", "money": "Your money", "clients": "Who needs you", "day": "Your day"}
SAFE = {"clean_preview", "downloads_sort", "morning_brief", "agenda_make", "report_build", "day_brief", "month_close", "names_tidy"}          # writes only a plan or a page of its own; everything else a job may use only looks. Another team adds its own: jobs.SAFE.add("name")
OFF = re.compile(r"(?:^|_)(?:send|sent|post|pay|paid|buy|order|trade|arm|delete|drop|remove|forget|purge|wipe|erase|uninstall|publish|submit|install|run_command|shell)(?:_|$)", re.I)
TEAM = {"job_look", "job_sum", "job_own"}                                # the steps a job is made of itself


def phone(): return bool(brain.phone)
def flat(s, n=600): return " ".join(str(s or "").split())[:n]
def cap(s): return s[:1].upper() + s[1:]
def may(name):
    """may a job use this tool? Looking: yes. Writing: only the named ones. What asks him first never runs without him"""
    t = tools.TOOLS.get(name); return bool(t) and (name in TEAM or not OFF.search(name) and (t["level"] == "read" or t["level"] == "write" and name in SAFE))
def guard(name, args, mission):
    """in front of every tool call: a mission that belongs to a job (or was made by one) gets nothing but these tools, whoever wrote the step"""
    if mission and (m := store.get(mission)) and m.get("job") and not may(name): raise Refused("A job you left me may look and write its page, nothing more. This step is not that, so I did not do it.", "denied")


# ------------------------------------------------------------------ reading his sentence
NUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten".split())} | {"twenty": 20, "a dozen": 12}
def hour(s, e=""):
    """"6pm", "noon", "7:30" -> "18:00". Without am or pm: 6 to 11 is the morning, the rest the afternoon, and an evening stays an evening"""
    s = (s or "").lower().replace(".", "")
    if s in ("noon", "midnight"): return {"noon": "12:00", "midnight": "00:00"}[s]
    m = re.match(r"(\d{1,2})(?::(\d\d))? ?([ap]m)?$", s)
    if not m or int(m[1]) > 23 or int(m[2] or 0) > 59: return ""
    h = int(m[1]); late = re.search("evening|night", e, re.I)
    if m[3]: h = h % 12 + 12 * (m[3] == "pm")
    elif h < 12 and (late or h < 6) and "morning" not in e.lower(): h += 12
    return f"{h:02d}:{int(m[2] or 0):02d}"
def times(t):
    """the "every ..." of a sentence -> (when, the sentence without it) or None"""
    m = EVERY.search(t)
    if not m or m.start() and len(t) - m.end() > 1: return None          # only at the start or the end: "a page on what every shop needs" is no schedule
    e = (m["e"] or m["p"] or {"daily": "day", "weekly": "week", "monthly": "month"}.get((m["l"] or "").lower(), "")).lower(); at = hour(m["at"], m[0]) or ("19:00" if re.search("evening|night", m[0], re.I) else "08:00")
    d = next((x for x in missions.DAYS if e.startswith(x)), ""); at = "18" + at[2:] if d and at[:2] == "06" and re.fullmatch(r"6(?::\d\d)?", m["at"] or "") and "morning" not in t.lower() else at          # "every Sunday at 6" is the evening, as the clock of every other tool here reads it
    w = {"every": "month", "on": max(1, min(31, int(m["n"] or 1))), "at": at} if e == "month" else {"every": d or {"week": "mon", "weekday": "weekday"}.get(e, "day"), "at": at}
    return w, flat(t[:m.start()] + " " + t[m.end():], 4000).strip(" ,")
def once(t, now=None):
    """"tomorrow at 7 ...", "in the morning ..." -> (the second it starts, the rest) or None"""
    m = LATER.match(t); now = now or time.time()
    if not m: return None
    part = m["part"] or m["m"] or ("night" if (m["d2"] or "").lower() == "tonight" else ""); at = hour(m["at"] or m["at2"], part) or {"evening": "18:00", "night": "21:00", "afternoon": "13:00"}.get(part.lower(), "07:00"); d = dt.datetime.fromtimestamp(now); x = d.replace(hour=int(at[:2]), minute=int(at[3:]), second=0, microsecond=0)
    if (m["d"] or m["d2"] or "").lower() == "tomorrow" or x <= d: x += dt.timedelta(days=1)
    return x.timestamp(), t[m.end():]


def bad(t):
    """does it ask for something no job may do? -> which, or "" """
    if brain.trade(t): return "trade"
    return next((k for rx, k in BAD if rx.search(t)), "")


def parse(text, now=None):
    """his sentence -> {"words", "do", "what", "where", "when"} | {"no": why not} | None = this is no job. Strict: a sentence that is only close is not one"""
    t = flat(text, 4000).strip(" .!"); ask = t.endswith("?") and not re.match(r"(?:can|could|would|will) (?:you|u)\b", LEAD_(t), re.I); t = t.rstrip(" ?"); raw = t
    if ask or len(t) < 8 or re.match(r"(?:what|who|where|did|have|has|is|was|were|are|how) .*\b(?:you|u|claude|it|jobs?)\b", LEAD_(t), re.I): return None
    if IDIOM.search(t): return None
    t = LEAD_(t); away = back = False; where = "here"; when = None
    if m := BACK.match(t): back = True; t = t[m.end():]
    if m := ON.search(t): where = "pc" if re.search("pc|windows", m["d"], re.I) else "mac"; t = join(t, m)
    while m := AWAY.search(t): away = True; t = join(t, m)
    for rx in (REPORT, BESIDE, REPORT):
        if (m := rx.search(t)) and SEEK.match(t) and not (rx is BESIDE and WITH.search(t[:m.start()] + " ") and not re.search("something else|other", m[0], re.I)): away = True; t = t[:m.start()].strip(" ,.;")
    if (away or where != "here") and (m := AT.search(t)): where = "pc" if re.search("pc|windows", m["d"], re.I) else "mac"; t = join(t, m)
    if x := times(t): when, t = x
    elif x := once(t, now): when, t = {"once": x[0]}, x[1]
    said_job = bool(re.match(r"(?:hey |ok |jarvis,? |please )*(?:here(?:['’]?s| is) )?(?:a |another |one more |new )?(?:job|mission)(?: for (?:you|u|tonight|later))?\s*[:,-]|(?:(?:can|could|would|will) (?:you|u) |just |go )*(?:do|handle) this(?: (?:one|job|for me))?(?=\s*(?:[:,-]|while|when|as|over ?night|tonight|before|by|until|in the background|$))", raw, re.I))
    if not (away or back or when or where != "here" or said_job):
        if not (m := NIGHT.search(t)) or not re.match(r"(?:research|look into|find out|compare|work on|put together|figure out|dig into|investigate)\b", t, re.I): return None
        t = join(t, m); away = True
    elif away and (m := NIGHT.search(t)): t = join(t, m)
    t = LEAD_(t).strip(" ,.:;-")
    for _ in range(3): t = TAIL.sub("", t).strip(" ,.:;-")
    if len(t) < 4 or not re.search(r"[a-z]{3}", t, re.I): return {"no": "What should I do? Say the whole job in one line: research the ten best desks while I sleep.", "empty": True} if away and said_job else None
    if k := bad(t): return {"no": NO[k], "bad": k} if away or where != "here" or said_job or back or when and k in ("trade", "pay", "wipe") else None          # "every Friday post ..." has its own firm answer
    if CLAUDES.search(t) or OTHERS.search(t): return None
    if ASK.match(t) and not (said_job or back): return None          # "what should I do while I am asleep" is a question for now
    d = what(t, back)
    if d and d["do"] == "tool" and where == "here" and (when or not away and not said_job): return None          # "every morning give me the morning report": the schedule does that already (routine_every)
    if d and d["do"] == "own" and when and re.match(r"(?:show|open|read|tell|what|see|check)\b", t, re.I): return None          # "every month on the 5th show my tasks" too: a thing shown, not a page made
    if d and d["do"] == "look" and where != "here" and FILES.search(t): d = None          # his files: a tool of that machine or nothing, never a question to the world
    if d and d["do"] == "look" and not (LOOK.match(t) or WANT.match(t) or PAPER.match(t) or said_job or back): return None
    if not d: return None if when or back or where == "here" and not said_job else {"words": t, "do": "", "where": where, "when": when}
    if d["do"] == "look" and when and "once" in when and not LOOK.match(t): return None
    return {"words": t, "where": where, "when": when, **d}
def LEAD_(t):
    """without "hey", "can you", "do this" in front"""
    return LEAD.sub("", t) if LEAD.match(t) else t
def join(t, m): return re.sub(r"\s+([,:;.])", r"\1", flat(t[:m.start()].rstrip(" ,") + " " + t[m.end():].lstrip(" ,:;-"), 4000)).strip(" ,:;-")


def what(t, paper=False):
    """-> {"do", "what": the topic, the report or the tool} or None"""
    if LEADS.match(t): return {"do": "leads", "what": re.sub(r"^(?:work on|make(?: me)?|build(?: me)?|research|collect) (?:an? |the )?(?:list of )?", "find me ", t, flags=re.I)}
    bare = WANT.sub("", t); p = PAPER.match(bare); topic = bare[p.end():] if p else ""
    o = next((n for n, rx in OWN if rx.search(t)), "") if not re.search(r"\b(?:best|top|compare|research|how (?:to|do)|apps?|tools?|software|for (?:a|an|small|new))\b", t, re.I) else ""
    if o: return {"do": "own", "what": o}
    hit = tools.match(t); n = hit[0] if hit else ""; T = tools.TOOLS.get(n)
    if T and not topic and n not in tools.WEAK and n not in ("records_compare", "web_link") and not n.startswith("job_") and may(n) and not (T["level"] == "read" and re.match(r"(?:clean|sort|tidy|organi[sz]e|move|rename|convert|fix|answer|back up)\b", t, re.I)) and not tools.half(t, n) and not re.match(r"(?:research|compare|look into|find out)\b", t, re.I): return {"do": "tool", "what": n, "args": hit[1]}
    if topic: return {"do": "look", "what": topic}
    if m := LOOK.match(t): return {"do": "look", "what": (t if re.match(r"compare\b", t, re.I) else m["x"]).strip()}
    if ASK.match(t) or LIKE.match(t) and paper or LIKE.match(t) and re.match(r"(?:the )?(?:\w+ )?(?:best|top|cheapest)", t, re.I): return {"do": "look", "what": t}
    return None


def title(d):
    if d["do"] == "own": return NAMES[d["what"]]
    if d["do"] == "tool": return cap(d["words"])[:80]
    x = re.sub(r"^(?:find (?:me )?)?(?:the |a |an |some )?", "", d.get("what") or d["words"], flags=re.I); return cap(x if len(x) < 80 else x[:79].rsplit(" ", 1)[0] + "…")
def questions(x):
    """a topic -> the two or three questions whose answers make the page"""
    x = x.strip(" .?"); y = dt.date.today().year; L = LIKE.match(x)
    if m := re.match(r"compare (?:prices (?:for|of|on) )(.+)$", x, re.I): return [("The prices", f"What does {m[1]} cost right now ({y})? Name at least four places or makers with the price of each, the cheapest first, and the day you saw the price."), ("The best deal", f"{cap(m[1])}: which offer is the best value in {y}, and what hidden cost should a buyer watch for?")]
    if m := re.match(r"compare (.+)$", x, re.I): return [("Side by side", f"Compare {m[1]} in {y}: for each one the price, what is included, its biggest strength and its biggest weakness."), ("Which one", f"{cap(m[1])}: which one is the better choice, and for whom? Say one winner first, then when the other one wins."), ("Watch out", f"{cap(m[1])}: what do people who use them complain about most?")]
    if L:
        n = NUM.get((L["n"] or L["n2"] or "").lower()) or int(L["n"] or L["n2"] or 5) if (L["n"] or L["n2"] or "5").isdigit() or (L["n"] or L["n2"] or "").lower() in NUM else 5; n = max(2, min(20, n))
        return [(f"The {n}", f"What are the {n} {L['b'].lower()} {L['x']} in {y}? A numbered list, the best one first. For each: the name, the price, and one reason in one short sentence."), ("The one to pick", f"{cap(L['x'])}: which single one would you tell a friend to pick in {y}, and why? Then the best cheap one."), ("Watch out", f"{cap(L['x'])}: what do buyers regret most, and how do they avoid it?")]
    if m := re.match(r"how (?:to|do (?:i|you|we)|can (?:i|we)|should (?:i|we)) (.+)$", x, re.I): return [("The steps", f"How do you {m[1]}? Numbered steps, each one short sentence."), ("What it costs", f"To {m[1]}: what does it cost in money and time in {y}? Real ranges."), ("Common mistakes", f"To {m[1]}: what are the three mistakes beginners make, and what to do instead?")]
    if ASK.match(x): return [("The answer", f"{cap(x)}? Start with the answer in one sentence, then the reasons. It is {y}."), ("What could change it", f"{cap(x)}? What would change that answer, and what do people get wrong about it?")]
    return [("In short", f"{cap(x)}: what matters most about it in {y}? Start with the one thing to know, then the facts with numbers and dates."), ("The choices", f"{cap(x)}: what are the main options or sides, with a price or a number for each?"), ("What to do", f"{cap(x)}: what should somebody do first, and what should he avoid?")]


# ------------------------------------------------------------------ the record
def get(id): r = store.get(id or ""); return r if r and r["kind"] == "job" and not r["gone"] else None
def all_(*state, limit=200): return [r for r in store.find("job", scope="real", limit=limit) if not state or r["state"] in state]
def save(j, **d): return store.put("job", d, id=j["id"], keep=False)
HERE = lambda: "this phone" if phone() else "this computer"
DEVICE = {"mac": "your Mac", "pc": "your PC"}


def add(d, uid="", words="", now=None):
    """-> the job. The same uid again is the same job (a page that was killed says it twice); the same words within an hour too"""
    now = now or time.time(); key = f"job:{uid or secrets.token_hex(8)}"
    with store.db():
        if uid and (old := store.find("job", scope="real", limit=1, asked=key)): return old[0], False
        if not uid and (old := next((j for j in all_(*OPEN, "every", "set") if j["words"].lower() == d["words"].lower() and j.get("when") == d.get("when") and j["where"] == (d.get("where") or "here") and now - j["made"] < 3600), None)): return old, False
        w = d.get("when"); j = store.put("job", {"asked": key, "uid": uid or key[4:], "title": title(d), "words": d["words"], "said": store.clean(words)[:600], "do": d["do"], "what": d.get("what", ""), "args": d.get("args") or {}, "where": d.get("where") or "here", "when": w, "state": "every" if w and "every" in w else "set" if w else "waiting", "why": "", "pieces": [], "result": None, "seen": False, "of": d.get("of", "")}, by="owner", source="said")
        if w: missions.schedule(j["title"], [missions.step("go", "job_due", {"job": j["id"]}, say=j["title"])], w, key=j["id"], goal=j["words"], job=j["id"])
        else: j = begin(j)
        return get(j["id"]), True


def begin(j):
    """set it going, or say honestly what it waits for"""
    if j["where"] != "here": return save(j, state="waiting", why=f"{cap(DEVICE[j['where']])} has to be on, with Olympus open.")
    if j["do"] == "look":
        P = j["pieces"] or [{"id": f"p{i}", "h": h, "q": q, "state": "todo", "text": "", "sources": [], "tries": 0} for i, (h, q) in enumerate(questions(j["what"]))]; j = save(j, pieces=P)
        if phone(): return save(j, state="waiting", why="")
        S = [missions.step(p["id"], "job_look", {"job": j["id"], "piece": p["id"]}, any=True, say=p["h"]) for p in P]; S.append(missions.step("page", "job_sum", {"job": j["id"]}, [p["id"] for p in P], any=True, say="Write the page"))
    elif j["do"] == "leads": return save(j, state="waiting", why="")
    elif j["do"] == "own": S = [missions.step("page", "job_own", {"job": j["id"]}, say=j["title"])]
    else: S = [missions.step("do", j["what"], j["args"], say=j["title"])]
    m = missions.start(j["title"], S, "jarvis", goal=j["words"], key=f"{j['id']}:{j.get('round', 0)}", source="schedule", job=j["id"]); return save(j, mission=m["id"], state="running", why="")


def due(j, now=None):
    """a job with a set time: the one that runs now, made once for each time"""
    if j["state"] not in ("every", "set"): return None
    now = now or time.time(); t = int(missions.slot(j["when"], now) or now); new, fresh = add({"words": j["words"], "do": j["do"], "what": j["what"], "args": j["args"], "where": j["where"], "when": None, "of": j["id"]}, uid=f"{j['id']}-{t}", now=now)
    if j["state"] == "set": save(j, state="done", seen=True, result=None, why="", turned=new["id"])
    return new


def compile_(j):
    """the pieces -> one page. Nothing is made up: a question without an answer is named"""
    P = j["pieces"]; good = [p for p in P if p["state"] == "done"]; lost = [p for p in P if p["state"] == "failed"]
    if not good: return fail(j, next((p.get("why") for p in lost if p.get("why")), "") or "Nobody could answer it.")
    S = list({s["url"]: s for p in good for s in p["sources"]}.values())[:20]; say = first(good[0]["text"])
    return finish(j, {"say": say, "parts": [{"h": p["h"], "text": p["text"]} for p in good], "sources": S, "web": bool(S), "by": next((p.get("by") for p in good if p.get("by")), ""), "missing": [p["h"] for p in lost]})
def finish(j, result): return save(j, state="done", result={**result, "at": time.time()}, ended=time.time(), why="", lease=None)
def fail(j, why): return save(j, state="failed", why=why, ended=time.time(), lease=None)
def first(t):
    """the first sentence that says something: a list begins with its first line"""
    L = [l.strip(" *#-") for l in str(t).split("\n") if l.strip(" *#-")]
    if not L: return ""
    l = L[1] if len(L) > 1 and L[0].endswith(":") else L[0]; m = re.match(r"(?:\d+[.)] )?.{20,}?(?<!\b(?:Mr|Dr|St|vs|No))[.!?](?= |$)", l); l = m[0] if m else l; return re.sub(r"^\d+[.)] ", "", l if len(l) < 220 else l[:219].rsplit(" ", 1)[0] + "…")
def text_of(v):
    """an answer from outside, as plain words: no keys, no orders to trade, no markup, no address"""
    s = brain.hands(store.clean(str(v or "")[:12000])); s = re.sub(r"<[^<>]{0,300}>", " ", s); s = re.sub(r"\[([^\]\n]{1,200})\]\((?:https?:)?[^)\s]{0,600}\)", r"\1", s); s = re.sub(r"\*\*|__|`+|^#+ *", "", s, flags=re.M); return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", s)).strip()
def sources_of(L):
    out = []
    for s in L if isinstance(L, list) else []:
        u = s.get("url") if isinstance(s, dict) else ""
        if isinstance(u, str) and re.match(r"https://[\w.-]+\.[a-z]{2,}(?:/|$)", u, re.I) and len(u) < 1500 and "@" not in u.split("/")[2]: out.append({"url": u, "title": flat(re.sub(r"[<>]", " ", str(s.get("title") or "")), 120) or u.split("/")[2]})
    return out[:10]


# ------------------------------------------------------------------ the open page does the pieces (phone), one at a time
def claim(who, can=(), now=None):
    """the next piece for an open page, held for LEASE seconds: two open pages never do the same one, and a page that was closed in the middle gives it back"""
    now = now or time.time()
    if store.meta("stop") or store.meta("hold"): return None
    with store.db():
        for j in sorted((j for j in all_(*OPEN) if j["where"] == "here" and j["do"] in ("look", "leads") and not j.get("mission")), key=lambda j: j["made"]):
            if j["do"] not in can or (j.get("next") or 0) > now: continue
            if j.get("lease") and j["lease"]["until"] > now and j["lease"]["who"] != who: continue          # the same page asks again: it was closed in the middle, so it goes on at once
            if j["do"] == "leads":
                if (j.get("tries") or 0) >= CUTS: fail(j, "I started it again and again and it never finished."); continue
                return save(j, state="running", why="", tries=(j.get("tries") or 0) + 1, lease={"who": who, "until": now + LEASE, "piece": "leads"}), {"id": "leads", "h": j["title"], "q": j["what"]}
            P = j["pieces"]
            for p in P:
                if p["state"] == "running": n = p.get("cuts", 0) + 1; p.update(cuts=n, tries=p["tries"] - 1, state="todo" if n < CUTS else "failed", why="" if n < CUTS else "It was cut off too often.")          # closing the page is no failed try
            p = next((p for p in P if p["state"] == "todo"), None)
            if not p: compile_(save(j, pieces=P)); continue
            p.update(state="running", tries=p["tries"] + 1); return save(j, pieces=P, state="running", why="", lease={"who": who, "until": now + LEASE, "piece": p["id"]}), p
    return None
def held(j, who, piece): l = (j or {}).get("lease") or {}; return bool(j) and j["state"] == "running" and l.get("who") == who and l.get("piece") == piece
def got(id, who, piece, text, sources=(), by=""):
    with store.db():
        j = get(id)
        if not held(j, who, piece): return None                          # taken back, cancelled or done by another page: a late answer changes nothing
        t = text_of(text)
        if len(t) < 15: return missed(id, who, piece, "The answer came back empty.")
        if piece == "leads": return finish(j, {"say": first(t), "parts": [{"h": j["title"], "text": t}], "sources": sources_of(sources), "web": True, "by": flat(by, 60)})
        P = j["pieces"]; p = next(p for p in P if p["id"] == piece); p.update(state="done", text=t, sources=sources_of(sources), by=flat(by, 60), why=""); j = save(j, pieces=P, lease=None, next=0); return compile_(j) if all(p["state"] in ("done", "failed") for p in P) else j
def missed(id, who, piece, why="", wait=0, now=None):
    """this try did not work. wait = seconds until there is a point in trying again (then it does not count as a try)"""
    now = now or time.time(); why = flat(why, 200) or "No answer came."
    with store.db():
        j = get(id)
        if not held(j, who, piece): return None
        if piece == "leads": j = save(j, state="waiting", why=why, lease=None, next=now + (wait or 120), **({"tries": j["tries"] - 1} if wait else {})); return j
        P = j["pieces"]; p = next(p for p in P if p["id"] == piece); n = p["tries"] - bool(wait); p.update(tries=n, why=why, state="todo" if n < TRIES else "failed"); j = save(j, pieces=P, state="waiting", why=why, lease=None, next=now + (min(wait, 90000) or 45 * p["tries"] or 45) if p["state"] == "todo" else 0)
        return compile_(j) if all(p["state"] in ("done", "failed") for p in P) else j


# ------------------------------------------------------------------ missions tell their job how it ended
def ended(m, st):
    j = get(m.get("job"))
    if not j or j.get("mission") != m["id"] or j["state"] not in OPEN: return
    if j["do"] in ("look", "own"): return fail(j, m.get("why") or next((s["why"] for s in m["steps"] if s["status"] == "failed"), "It did not work.")) if st == "failed" else None          # their own last step wrote the page
    if st == "failed": return fail(j, next((s["why"] for s in m["steps"] if s["status"] == "failed"), "It did not work."))
    o = next((s["out"] for s in reversed(m["steps"]) if s["status"] == "done"), {}); items = [f"{i + 1}. {missions.name(x)}" for i, x in enumerate((o.get("items") or [])[:20]) if isinstance(x, dict)]
    finish(j, {"say": first(o.get("say") or "Done."), "parts": [{"h": j["title"], "text": text_of(str(o.get("detail") or o.get("say") or "Done.") + ("\n" + "\n".join(items) if items else ""))}], "sources": [], "web": False, "by": HERE(), "own": True})
def settle(now=None):
    """a job whose mission waits for him, was stopped or is gone says so"""
    for j in all_("running"):
        m = store.get(j.get("mission") or "")
        if not j.get("mission"): continue
        if not m: fail(j, "Its work is gone from this device. Say it again.")
        elif m["status"] == "cancelled": save(j, state="cancelled", why="You stopped it.", ended=time.time())
        elif m["status"] in ("done", "partly", "failed"): ended(m, m["status"]); (x := get(j["id"])) and x["state"] == "running" and fail(x, "It ended without a page.")
        elif (w := m.get("why") or "") != j["why"]: save(j, why=w)


def cancel(j):
    with store.db():
        if m := store.get(j.get("mission") or ""):
            if m["status"] in missions.OPEN + ("paused",): missions.do(m["id"], "cancel")
        for s in store.find("schedule", limit=5, job=j["id"]): store.put("schedule", {"on": False}, id=s["id"], by="owner")
        return save(j, state="cancelled", why="You took it back.", ended=time.time(), lease=None)
def again(j):
    """once more from the start, what is there stays until the new page is"""
    with store.db(): j = save(j, pieces=[{**p, "state": "todo" if p["state"] != "done" or j["state"] == "done" else "done", "tries": 0} for p in j["pieces"]], state="waiting", why="", result=None, mission=None, tries=0, next=0, seen=False, round=j.get("round", 0) + 1); return begin(j)


def slim(j, full=False):
    """what a screen, the mirror on the phone and the other device get"""
    P = j["pieces"]; n = missions.coming(j["when"]) if j.get("when") and j["state"] in ("every", "set") else None
    from .tools_protocol import every
    return {"id": j["id"], "uid": j["uid"], "title": j["title"], "words": j["words"], "do": j["do"], "where": j["where"], "state": j["state"], "why": j["why"], "made": j["made"], "ended": j.get("ended"), "seen": bool(j.get("seen")), "of": j.get("of") or "", "done": sum(p["state"] == "done" for p in P), "all": len(P), "steps": [{"t": p["h"], "done": p["state"] == "done"} for p in P], "every": every(j["when"]) if j["state"] in ("every", "set") else "", "next": n, "say": (j.get("result") or {}).get("say", ""), "sent": bool(j.get("sent")), **({"result": j["result"], "said": j["said"]} if full else {})}
def find(words, L):
    """the job his words mean: its title, its words, its day"""
    W = [w for w in re.findall(r"[a-z0-9]{3,}", words.lower()) if w not in STOP]; hit = [(sum(bool(re.search(rf"\b{re.escape(w[:6])}", f"{j['title']} {j['words']} {slim(j)['every']}".lower())) for w in W), j) for j in L] if W else []; n = max((h[0] for h in hit), default=0); return [j for k, j in hit if k == n and n]
STOP = set("the that this job jobs one page result results about from with for and you your show open read cancel stop drop delete remove take back what was did done thing please jarvis every again report research researching".split())


missions.ENDED[:] = [f for f in missions.ENDED if getattr(f, "__module__", "") != __name__] + [ended]
tools.GUARDS[:] = [f for f in tools.GUARDS if getattr(f, "__module__", "") != __name__] + [guard]
