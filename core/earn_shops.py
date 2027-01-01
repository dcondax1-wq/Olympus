"""Who he talked to, and who comes next on which day (owner 2026-12-31, lane CLOSER). Only what he said himself is kept, on this device; nobody is contacted, nothing is put in his planner.

    log      "I talked to Fern Hill Dental, they want to think about it until Friday"      what happened, and the next day that is worth a try
    list     "who do I follow up with today", "my follow-ups this week"                    by day, the late ones first
    words    "write the follow-up for Fern Hill Dental"                                    the text, he sends it
    may()    the never-contact list always wins: his own words here, and every list of the agency (agency/os/leads.py)

One email gets ONE follow-up, never on a weekend or a holiday. "No" is the end; "don't contact me" is the end for good."""
import datetime as dt, re, time
from . import earn_stop as never, store, when as clock

KEEP = 300
TRADE = r"\b(?:barbers?(?: ?shop)?|salon|bakery|baker|caf[eé]|coffee|restaurant|pizz\w*|diner|grill|kitchen|florist|flowers?|plumbing|plumbers?|electric(?:al)?|electricians?|roofing|roofers?|landscaping|lawn(?: care)?|heating|cooling|hvac|cleaning|cleaners?|remodeling|construction|contractors?|builders?|painting|auto(?: ?repair)?|garage|mechanics?|detailing|gym|fitness|yoga|dental|dentists?|dentistry|grooming|vet|law(?: firm| office)?|lawyers?|photography|studio|shop|store|company|co|inc|llc|services?|market|deli|bar|spa|nails?|tattoo|clinic|towing|movers|moving)\b"
NAME = r"(?:the )?(?P<who>[\w&'][\w&'. -]{1,48}?)"
DID = r"talked (?:to|with)|spoke (?:to|with)|called|rang|visited|stopped (?:by|at)|went (?:to|by|into)|walked into|was (?:at|in)|e-?mailed|wrote to|texted|messaged|met(?: with)?|showed (?:the |a |their |my |him |her |them )*(?:page|site|website|draft|demo|preview) to"
WHEN = r"(?: (?:today|tonight|yesterday|just now|this (?:morning|afternoon|evening)|again|(?:on )?(?:mon|tues|wednes|thurs|fri|satur|sun)day))?"
LOG = re.compile(rf"^i(?:'ve| have)? (?:just |already |also )*(?P<v>{DID}) {NAME}(?P<d>{WHEN})(?:(?:,? (?:and|but)|[,.;:]) (?P<rest>.+))?$", re.I)
SAID = re.compile(rf"^{NAME} (?P<rest>(?:said|says|told me|wants?|asked|asks|will|is going to|didn'?t|did not|does not|doesn'?t|is not|isn'?t|never|has not|hasn'?t)\b.+)$", re.I)
LIST = re.compile(r"^(?:who (?:do|should|can|must) (?:i|we) (?:follow[- ]?up with|call back|get back to|go back to|check back with)(?P<a>.*)|(?:what(?:'s| is| are)|show(?: me)?|list|read(?: me)?|any|do i have(?: any)?)(?: all)?(?: my| the| our)? follow[- ]?ups?(?P<b>.*)|(?:my )?follow[- ]?ups(?P<c>(?: for)? (?:today|tomorrow|this week|next week))?|who is waiting for (?:me|my (?:call|answer)))$", re.I)
WORDS = re.compile(rf"^(?:help me )?(?:write|draft|make)(?: me)? (?:the |a |my )?follow[- ]?up(?: (?:message|e-?mail|text))? (?:for|to|with) {NAME}$|^what do i (?:say|write|send) to (?:the )?(?P<w2>[\w&'][\w&'. -]{{1,48}}?)(?: now| next| this time)?$", re.I)
PAST = re.compile(rf"^(?:what happened with|where (?:am i|are we|do (?:i|we) stand) with|when did i (?:last )?(?:talk to|call|e-?mail|write to|visit)) {NAME}$", re.I)
DROP = re.compile(rf"^(?:take|drop|remove|strike) {NAME} (?:off|from|out of) (?:my |the )?follow[- ]?ups?(?: list)?$", re.I)
NEVER = re.compile(r"\b(?:never|don'?t|do not|stop)\b.{0,24}\b(?:contact|call(?:ing)?|e-?mail(?:ing)?|writ(?:e|ing)|bother(?:ing)?|come (?:back|again)|text(?:ing)?)\b|\btake (?:me|them|us|him|her) off\b|\bleave (?:me|them|us) alone\b", re.I)
NO = re.compile(r"\b(?:not interested|no interest|said no|says no|no thanks|no thank you|(?:don'?t|doesn'?t|do not|does not|didn'?t) (?:want|need)|already (?:has|have|got) (?:a |an |one|somebody|someone)|too expensive|passed)\b", re.I)
YES = re.compile(r"\b(?:said yes|says yes|wants? (?:it|the (?:starter|3d|site|page|website)|to (?:do it|start|buy|go ahead))|is in\b|are in\b|agreed)\b", re.I)
NOBODY = re.compile(r"\b(?:nobody (?:was there|picked up|answered)|no (?:answer|one (?:was there|answered|picked up))|didn'?t (?:answer|pick up)|voice ?mail|(?:was|were) (?:closed|busy|not there|out)|not in)\b", re.I)
SILENT = re.compile(r"\b(?:didn'?t|did not|hasn'?t|has not|never) (?:wr[io]t(?:e|ten)(?: back)?|repl(?:y|ied)|answer(?:ed)?(?: (?:me|my e-?mail))?|got(?:ten)? back|get back)\b", re.I)

flat = lambda s: " ".join(re.sub(r"[^a-z0-9& ]+", "", str(s).lower().replace("’", "'").replace("'s", "s")).split())
def log(): L = store.meta("earn.shops") or []; return L if isinstance(L, list) else []
def save(L): store.meta("earn.shops", sorted(L, key=lambda x: -x["at"])[:KEEP])
def find(name):
    q = flat(re.sub(r"^the ", "", str(name), flags=re.I)); L = log(); hit = [x for x in L if flat(x["name"]) == q] or [x for x in L if len(q) > 3 and (flat(x["name"]).startswith(q) or q.startswith(flat(x["name"])))]; return hit[0] if len(hit) == 1 or hit and flat(hit[0]["name"]) == q else None
def shoplike(name): return bool(find(name) or re.search(TRADE, name, re.I) and not re.match(r"(?:my|a|an|some|the (?:shop|store|bar|gym|market))\b", name.strip(), re.I) and flat(name) not in ("shop", "store", "bar", "gym", "market", "salon", "garage", "company"))
def closed(d):
    """a weekend or a US holiday: docs/COLD_CALLING_RULES.md says no calls then"""
    nth = lambda m, wd, n: d.month == m and d.weekday() == wd and (d.day - 1) // 7 + 1 == n
    return d.weekday() > 4 or (d.month, d.day) in ((1, 1), (6, 19), (7, 4), (11, 11), (12, 25)) or nth(1, 0, 3) or nth(2, 0, 3) or d.month == 5 and d.weekday() == 0 and d.day > 24 or nth(9, 0, 1) or nth(10, 0, 2) or nth(11, 3, 4)
def work_day(d, n=0):
    """n working days on, never a weekend or a holiday"""
    while n > 0 or closed(d): d += dt.timedelta(days=1); n -= not closed(d)
    return d
def day_of(text):
    """the day they named themselves: "until Friday", "in two weeks", "Tuesday" """
    t, now = (text or "").lower(), dt.date.today(); M = "january february march april may june july august september october november december".split()
    if re.search(r"\bnext month\b|\bin a month\b", t): return max(dt.date(now.year + now.month // 12, now.month % 12 + 1, 1), now + dt.timedelta(14))          # said on the 31st it is not tomorrow
    if m := re.search(r"\b(?:in|until|till|after|early|by|maybe|around) (" + "|".join(M) + r")\b(?! \d)", t): n = M.index(m[1]) + 1; return dt.date(now.year + (n <= now.month), n, 1)
    if m := re.search(r"\bafter (?:the )?(?:christmas|xmas|holidays?|new year)", t): return max(dt.date(now.year + (now.month > 1), 1, 4), now + dt.timedelta(3))
    if m := re.search(r"\b(?:the|this|next|in) (spring|summer|fall|autumn|winter)\b", t): n = {"spring": 3, "summer": 6, "fall": 9, "autumn": 9, "winter": 12}[m[1]] + 3 * ("after" in t); n = (n - 1) % 12 + 1; return dt.date(now.year + (n <= now.month), n, 1)
    if re.search(r"\bnext year\b|\bnew year\b", t): return dt.date(now.year + 1, 1, 4)
    w = clock.at(re.sub(r"\buntil\b|\btill\b|\bafter\b", "on", text or "", flags=re.I)); return w.start.date() if w and w.start.date() > dt.date.today() else None
def spoken(iso):
    d = dt.date.fromisoformat(iso); n = (d - dt.date.today()).days; return "today" if n == 0 else "tomorrow" if n == 1 else "yesterday" if n == -1 else f"{d:%A}" if -7 < n < 7 else f"{d:%A}, {d:%B} {d.day}"


def may(name="", site="", phone="", email=""):
    """'' = nothing says no; else why not. His own word here and the agency's lists, whichever says no first"""
    if no := never.said(name, site, phone, email): return no
    x = find(name) if name else None
    if x and x.get("state") == "never": return f"They asked not to be contacted ({spoken(x['day'])})." if x.get("day") else "They asked not to be contacted."
    try:
        from agency.os import leads as L
        if no := L.suppressed(email, site, phone, name): return f"They are on the never-contact list: {no}"
    except Exception as e: store.log("jarvis", f"the never-contact list did not read: {type(e).__name__}", level="warn"); return "I could not read the never-contact list, and it goes first."
    return ""


def note(name, how, rest=""):
    """what he just told -> (the shop as it stands now, what to say)"""
    today = dt.date.today(); x = find(name) or {"name": name.strip(" ."), "hist": []}; mail = bool(re.search("mail|wrote", how, re.I)); show = how.lower().startswith("showed"); was = x.get("state", ""); r = rest or ""; own = day_of(r)
    if was == "never" or never.said(x["name"]): return x, f"{x['name']} asked not to be contacted. That stays, so there is no next day for them."
    if NEVER.search(r): st, nx, say = "never", None, f"{x['name']} is off for good. I never put them on a day again, and I write no words to them."
    elif NO.search(r): st, nx, say = "no", None, f"Noted: {x['name']} said no. That is the end of it, no follow-up. On to the next one."
    elif YES.search(r): st, nx, say = "yes", None, f"Well done. Say: {x['name']} said yes to the starter site. Then I get the agreement and the first invoice ready."
    elif NOBODY.search(r) and not (was.startswith("mailed") and SILENT.search(r) and not mail): st = "nobody"; nx = work_day(own or today, 0 if own else 1); say = f"Nobody there. Try {x['name']} again {spoken(nx.isoformat())}, at another hour of the day."
    elif mail:
        st = "mailed2" if was == "mailed" else "mailed"
        if st == "mailed2" or was == "mailed2": st, nx, say = "mailed2", None, f"That was the follow-up to {x['name']}. One is enough: now it is their turn, and I put no further day on it."
        else: nx = own or work_day(today, 3); say = f"Noted. If {x['name']} does not answer, one follow-up {spoken(nx.isoformat())}, and then no more."
    elif SILENT.search(r):
        if was == "mailed2": return x, f"{x['name']} got one follow-up already. No more from us; silence is an answer."
        st = was or "mailed"; nx = work_day(own or today); say = f"One follow-up is fair: {spoken(nx.isoformat())}. Say: write the follow-up for {x['name']}."
    else: st = "showed" if show else "talked"; nx = work_day(own or today, 0 if own else 2); say = f"Noted. {x['name']} is up {spoken(nx.isoformat())}" + (", the day they named." if own == nx else f", the first working day after the one they named." if own else ", two working days from now.")
    if st == "never": never.add(x["name"])                                                                               # the same list for everybody (core/earn_stop.py)
    x.update(state=st, at=time.time(), day=today.isoformat(), next=nx.isoformat() if nx else "", said=r.strip(" .")[:200]); x["hist"] = [*x.get("hist", []), {"day": today.isoformat(), "how": how.lower(), "said": x["said"]}][-12:]; save([x, *[y for y in log() if flat(y["name"]) != flat(x["name"])]]); return x, say


WHY = {"talked": "you talked", "showed": "you showed them the page", "mailed": "your email went out", "mailed2": "your follow-up went out", "nobody": "nobody was there"}
def why(x): s = x.get("said", ""); d = spoken(x["day"]); return f"{WHY.get(x['state'], 'you talked')} {d if d in ('today', 'yesterday') else 'on ' + d}" + (f", {s[0].lower() + s[1:]}" if s and x["state"] != "nobody" else "")
def due(until=None):
    """the shops whose day has come (or comes before until), the oldest day first; one that is not to be contacted is never in it"""
    e = (until or dt.date.today()).isoformat(); return [x for x in sorted((y for y in log() if y.get("next") and y["next"] <= e), key=lambda y: y["next"]) if not may(x["name"])]
def board(span="today"):
    t = dt.date.today(); s = span.lower(); a, b, w = (t + dt.timedelta(1),) * 2 + ("tomorrow",) if "tomorrow" in s else (t + dt.timedelta(7 - t.weekday()), t + dt.timedelta(13 - t.weekday()), "next week") if "next week" in s else (t, t + dt.timedelta(max(6 - t.weekday(), 0)), "this week") if "week" in s or "all" in s else (t, t, "today")
    L = [x for x in due(b) if a == t or x["next"] >= a.isoformat()]; rest = [x for x in due(t + dt.timedelta(60)) if x not in L]
    if not L: return (f"Nobody {w}." + (f" The next one is {rest[0]['name']}, {spoken(rest[0]['next'])}." if rest else " Tell me when you talked to a shop, like: I talked to Fern Hill Dental, they want to think about it until Friday.")), "", []
    D = {}
    for x in L: D.setdefault("Late" if x["next"] < t.isoformat() else spoken(x["next"]).capitalize(), []).append(x)
    say = f"{len(L)} {w}: " + "; ".join(f"{x['name']}, {why(x)}" for x in L[:3]) + (f"; and {len(L) - 3} more" if len(L) > 3 else "") + "."
    return say, "\n".join(f"{d}\n" + "\n".join(f"  {x['name']}: {why(x)}." for x in X) for d, X in D.items()), L


def lines(x):
    """the words of a follow-up, from what really happened; nothing is claimed that he did not say"""
    s = x["state"]; day = f"{dt.date.fromisoformat(x['day']):%A}" if (dt.date.today() - dt.date.fromisoformat(x["day"])).days in range(1, 7) else "today" if x["day"] == dt.date.today().isoformat() else "the other day"
    if s == "mailed": return "email", ["I wrote to you " + ("on " + day if day not in ("today", "the other day") else day) + " about your page.", "Would you like to see the draft I made? It is free to look at.", "If not, just say so. I will not write again."]
    if s == "nobody": return "text", None
    if s == "showed": return "email", [f"Thank you for looking at the page {'on ' + day if day not in ('today', 'the other day') else day}.", "What is the one thing you would change? I change it, and you look again.", "If it is not for you, tell me, and I leave you in peace."]
    return "email", [f"Thank you for your time {'on ' + day if day not in ('today', 'the other day') else day}.", "You wanted to think about it. Is there a question I can answer?", "If it is a no, that is fine too. Just tell me."]


def plan(t, known=True):
    """-> (how, match) or None. No side effect"""
    if (m := LIST.match(t)) and (log() or re.search(r"shop|business", t, re.I)): return "list", m                          # no shop on it yet: the people he knows (quiet_people) answer
    if (m := WORDS.match(t)) and find(m["who"] or m["w2"]): return "words", m
    if (m := PAST.match(t)) and find(m["who"]): return "past", m
    if (m := DROP.match(t)) and find(m["who"]): return "drop", m
    if (m := LOG.match(t)) and shoplike(m["who"]): return "log", m
    if (m := SAID.match(t)) and shoplike(m["who"]) and not (YES.search(m["rest"]) and not find(m["who"])) and not re.search(r"\bsa(?:id|ys) yes to\b|\bpaid\b|\?$", t, re.I) and any(r.search(m["rest"]) for r in (NEVER, NO, NOBODY, SILENT, re.compile(r"\b(?:think|call(?: me)? back|come back|get back|later|next (?:week|month)|busy|in (?:a|two|three) (?:weeks?|months?)|until|after)\b", re.I))): return "said", m
    return None
