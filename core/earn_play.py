"""A rehearsal: JARVIS plays the owner of any small business he names and stays in the role until he says stop, then two honest tips from what he really said. Every shop is invented, nobody is contacted.
Three customers: easy (open, has time), busy (the usual one) and hard (short, and hangs up when he is pitched at). The practice ends with "stop", after ten quiet minutes, with a new talk, or when he plainly asks JARVIS for something (aside).
start(sentence) -> a scene or None        hear(scene, words) -> what the owner answers (the scene keeps both; scene["hung"] = he hung up)        aside(sentence) -> it is for JARVIS, not for the customer
tips(scene) -> what he hears at the end: a score out of ten, only from the words he said, and the two sentences to say better"""
import re

#   the trade: (words for it, what customers want there, what the owner is in the middle of, how they get customers now, one job in dollars is never made up)
TRADES = {
    "barber": (r"barber", "a cut", "I've got a guy in the chair", "Walk-ins, mostly. And my regulars", "barber shop"), "salon": (r"salon|hair ?dresser|hair ?stylist|nail", "an appointment", "I've got a color setting right now", "People know me, and Instagram", "hair salon"),
    "dentist": (r"dentist|dental", "an appointment", "I'm between two patients", "Insurance lists and word of mouth", "dental practice"), "roofer": (r"roof", "a roof looked at", "I'm on a job", "Referrals. And after a storm the phone rings by itself", "roofing company"),
    "plumber": (r"plumb", "a leak fixed", "I'm under a sink", "Referrals, and people find my number somewhere", "plumbing company"), "mechanic": (r"mechanic|auto|car repair|garage|tire", "a car fixed", "I've got two cars on the lift", "Same customers for years", "repair shop"),
    "restaurant": (r"restaurant|pizz|diner|taco|burger|food truck|caf[eé]|coffee", "a table or the menu", "We're getting ready for the lunch rush", "People walk by, and the delivery apps", "restaurant"), "bakery": (r"baker|cake", "a cake order", "I've got trays in the oven", "The neighborhood, and cake orders on Facebook", "bakery"),
    "gym": (r"gym|trainer|yoga|fitness|martial|karate", "a class", "I've got a class in ten minutes", "Members bring friends", "gym"), "cleaner": (r"clean|maid", "a quote for a house", "I'm driving between two houses", "Referrals and neighborhood groups", "cleaning company"),
    "landscaper": (r"landscap|lawn|garden|tree", "a yard quote", "I'm on the mower", "Yard signs and neighbors", "landscaping company"), "electrician": (r"electric", "a job quoted", "I'm in a panel right now", "Contractors call me", "electrical company"),
    "lawyer": (r"lawyer|attorney|law firm", "a consultation", "I have a client in five minutes", "Referrals from other attorneys", "law office"), "florist": (r"flor|flower", "flowers for a day", "I'm in the middle of a wedding order", "Regulars and the wedding venues", "flower shop"),
    "groomer": (r"groom|vet|pet|dog", "a slot for the dog", "I have a wet dog on the table", "Dog people talk", "grooming shop"), "photographer": (r"photograph", "a shoot", "I'm editing", "Instagram", "photo studio"), "contractor": (r"contractor|remodel|builder|painter|handyman|hvac|heating|carpenter|floor", "an estimate", "I'm on site", "Word of mouth", "contracting company")}
OWN = r"(?:own|run|have|manage)s?"
START = re.compile(rf"\b(?:practi[cs]e|rehearse|role ?play)\b|\b(?:you(?:'re| are| be|r)?(?: (?:a|an|the|my))?|you'll be|play|pretend (?:to be|you(?:'re| are))|act (?:like|as)) (?:now )?(?:the |a |an )?(?:owner of |guy who {OWN} |{OWN} |angry |busy |grumpy |skeptical )*(?:the |a |an )?[\w -]{{0,30}}?(?:barber|shop|salon|dentist|owner|restaurant|roofer|plumber|mechanic|bakery|baker|gym|lawyer|florist|company|business|client|customer|contractor|cleaner|landscaper|electrician|photographer|store|cafe)\b", re.I)
WANT = re.compile(r"^(?:ok |so |jarvis,? )*you(?:'re| are| be)\b.*\bi (?:sell|pitch|call)\b|\b(?:practi[cs]e|rehearse|role ?play|pretend|act (?:like|as)|play (?:a|an|the)\b)", re.I)
STOP = re.compile(r"^(?:(?:ok(?:ay)?|alright|jarvis|and|now|yeah|hey)[, ]+)*(?:stop|end (?:it|the call|scene|the practice)?|cut|scene|that'?s enough|enough|i'?m done|we'?re done|let'?s stop|stop (?:it|there|the (?:call|practice|role ?play)))(?:$|[,. ]+(?:how (?:did|was|am) (?:i|that)|now|here|please|thanks|jarvis|the call|practice|role ?play|acting|score|feedback).*)$|^(?:so[, ]+)?how (?:did i do|was (?:i|that))(?: (?:just )?now)?$|^(?:score|rate) (?:me|that|my (?:practice )?call)$|\bstop (?:the )?(?:practice|role ?play|acting)\b", re.I)
AN = lambda w: f"{'an' if w[:1] in 'aeiou' else 'a'} {w}"


def trade_of(t):
    k = next((k for k, v in TRADES.items() if re.search(rf"\b(?:{v[0]})", t, re.I)), "")
    if k: return k, TRADES[k]
    m = re.search(r"(?:own|run|have|you(?:'re| are)|play|pretend to be|owner of|owns|with|be) (?:an? |the )?(?!web|owner|client|customer|practice)([a-z][a-z -]{2,24}?)(?: owner| shop| store| business| company)?(?:$|[,.]| and| who| that)", t, re.I); w = m[1].strip().lower() if m else ""
    w = "" if re.search(r"\b(?:call|sales|discovery|cold|guy|me|you|talk|pitch|ray|dana)\b", w) else w; return w or "shop", ("", "what you sell", "I'm with a customer", "Word of mouth", w + (" shop" if w and not re.search("shop|store|company|business|studio|office", w) else "") if w else "small shop")


LEVELS = ("easy", "busy", "hard")
def level(t):
    """easy, busy or hard, when his words say so"""
    if re.search(r"\b(?:angry|grumpy|rude|hard(?:er|est)?|tough(?:er|est)?|difficult|skeptical|mean(?:er)?|level (?:3|three)|third level)\b", t, re.I): return "hard"
    if re.search(r"\b(?:easy|easier|easiest|friendly|friendlier|nice|nicer|kind|warm[- ]?up|gentle|level (?:1|one)|first level)\b", t, re.I): return "easy"
    return "busy" if re.search(r"\b(?:busy|normal|usual|medium|middle|level (?:2|two)|second level)\b", t, re.I) else ""
ORDER = re.compile(r"^(?:remind me (?:to|at|in|on|tomorrow|tonight)|(?:set|start|cancel|stop) (?:a |an |the |my )?(?:[\w-]+ )?(?:[\w-]+ )?(?:timer|alarm)|what time is it|what(?:'?s| is) (?:the (?:weather|time|date|news)|my |on my |\d)|what day is (?:it|today)|how (?:are|is) my |how(?:'s| is) the (?:market|weather|agency|bot)|(?:add|put) .* (?:to|on) my |(?:open|show|read|check)(?: me)? (?:my|the (?:planner|agency|dashboard|calendar))\b|(?:build|make|create) (?:me )?(?:a |the )?(?:web ?site|site|page) for |(?:play|pause|skip) (?:some |the |this |my )?(?:music|song)|turn (?:on|off|up|down) |good ?night$|lock in$|write (?:me )?(?:a|an|the|my) |call it a (?:night|day)$|what is the capital|who won |note that i |take a note|tell me a joke|translate |search (?:for|the web)|google )", re.I)
#   said to the customer and never told to JARVIS: "they said yes" and "I sold you a site" on a practice call are no deal and no fact about a real client
TOLD = re.compile(r"^(?:(?:yes|yeah|ok|okay|well|so|great|deal)[, ]+)*(?:(?:they|he|she|we|you) (?:said|say|agreed|signed|paid|bought|took|owe)\b|i(?:'ll|'ve| will| can| have| would|'d)?\b(?! (?:want|need|would like|'d like) you to\b).*\byou(?:rs?|'ll|'re)?\b)", re.I)
def aside(raw, tool=""):
    """plainly for JARVIS, not for the customer on the line. tool = the part of him that would take exactly this sentence, if any"""
    t = " ".join(str(raw).split()).strip(" .!?"); m = re.match(r"(?:(?:hey|ok(?:ay)?|so|wait|hold on)[, ]+)*jarvis\b[, ]*(.*)$", t, re.I)
    if m: return bool(m[1]) and not STOP.search(m[1])
    t = re.sub(r"^(?:(?:ok(?:ay)?|so|hey|and|now|wait|please|hold on)[, ]+)+", "", t, flags=re.I)
    if TOLD.match(t) and not ORDER.match(t): return False
    return bool(ORDER.match(t)) or bool(tool and tool != "sort_as" and not re.search(r"\b(?:you|your|you're)\b", t, re.I))


ANYONE = re.compile(r"^(?:(?:ok(?:ay)?|so|now|please|jarvis)[, ]+)*(?:(?:can|could|will|would) you |(?:can|could|may) i |let me |let'?s |i (?:want|need|would like) to |i'd like to )?(?:(?:be|play|act like|pretend (?:to be|you(?:'re| are))) (?:a |an |my |the )?(?:\w+ ){0,2}(?:customer|buyer|client)|(?:practi[cs]e|rehearse|train)(?: \w+){0,3} (?:on|with|against) (?:a |an |my |the |you as a )?(?:\w+ ){0,2}(?:customer|buyer|client))(?: (?:for me|now|please|again|who \w+(?: \w+){0,4}))?[.!?]*$", re.I)
def start(t):
    """the scene, when he wants to rehearse: with any customer, or a kind of owner he names"""
    if ANYONE.match(t): return scene_of("shop", level(t) or "busy")          # "be a tough customer": any shop will do
    if not START.search(t) or not (WANT.search(t) or re.search(r"\bi(?:'m| am) (?:the |a )?(?:web|website|sales)", t, re.I)) or re.search(r"\b(?:how do i|remind|task|piano|guitar|my (?:speech|english|spanish))\b", t, re.I): return None
    k, v = trade_of(t)
    if k == "shop" and not re.search(r"\b(?:shop|store|business|company) ?owner|\bown\b", t, re.I): return None          # "practice a sales call" alone has its own invented buyer (core/tools_sales.py)
    mood = level(t) or "busy"; return {"trade": k, "shop": v[4], "wants": v[1], "busy": v[2], "now": v[3], "mood": mood, "lines": []}
def scene_of(shop, mood="busy"):
    """the same kind of owner once more, with nothing said yet"""
    k, v = next(((k, v) for k, v in TRADES.items() if v[4] == shop), ("shop", ("", "what you sell", "I'm with a customer", "Word of mouth", shop))); return {"trade": k, "shop": v[4], "wants": v[1], "busy": v[2], "now": v[3], "mood": mood if mood in LEVELS else "busy", "lines": []}
HELLO = {"easy": "Hi there, how can I help?", "busy": "Yeah, hello? {busy}, so make it quick.", "hard": "What is it? {busy}, and I don't buy on the phone."}
def opening(s):
    n = LEVELS.index(s["mood"]) if s["mood"] in LEVELS else 1; return f"{('Easy', 'Busy', 'Hard')[n]} customer, level {n + 1} of 3. I own {AN(s['shop'])} and you called me. Say stop when you have had enough. \"{HELLO[LEVELS[n]].format(**s)}\""


#   what he said -> what the owner says; two or three each, the next one when it comes up again
REPLIES = (
    ("bye", r"\b(?:bye|goodbye|have a (?:good|great|nice) (?:day|one))\b", ("Alright. Bye.", "Okay, take care.")),
    ("yours", r"\byour (?:web ?)?(?:site|page)\b.*\b(?:doesn'?t|does not|won'?t|isn'?t|is not|not|slow|broken|old|hard|wrong|small|down)\b", ("It doesn't? It opened fine for me. What did you see?", "My cousin made that page. What exactly is wrong with it?")),
    ("fix", r"\b(?:i|we) (?:could|can|would) (?:fix|change|repair|build|do|make) (?:that|it|this|you)\b", ("Maybe. How long does that take, and do I have to do anything?", "And if I don't like it afterwards?")),
    ("mail", r"\bcan i (?:e-?mail|send|text|show)\b|\b(?:e-?mail|send) (?:it|you|that)\b", ("Fine. Send it to the shop's mail, and keep it short.", "You can send it. I don't promise I answer.")),
    ("worth", r"\bworth\b|(?:how much|what) (?:does|is|would|do) (?:one|a|each|you) .*\b(?:customer|client|patient|visit|make|earn)", ("Depends. A good one comes back for years, so more than I'd say on the phone.", "Enough that I'd rather not lose one.")),
    ("whoareyou", r"^(?:and |so )?(?:who are you|who am i (?:talking|speaking) (?:to|with)|are you the owner|what(?:'s| is) your name)\b", ("I'm the owner. And who are you?", "Still the owner. Who is this again?")),
    ("day", r"\b(?:monday|tuesday|wednesday|thursday|friday|tomorrow|next week|(?:at|around) \d|what time|when (?:works|is good)|good time)\b", ("Tomorrow is bad. Day after, before we open. Ten minutes, not more.", "Fine, but send it to me in writing first.")),
    ("price", r"\$ ?\d|\bdollars\b|\bhundred\b|\bthousand\b|\bprice|\bcosts?\b|a month\b|\bfree\b", ("Hm. And what do I get for that, exactly?", "That's real money for me. My nephew says he can do it for nothing.", "Okay, and what does it cost me a year from now?")),
    ("sample", r"\b(?:sample|mock ?up|preview|example|draft|show you|already (?:built|made))\b", ("You made that without asking me? Alright, I'm curious. Where do I see it?", "Send it. If it looks good on my phone, we talk.")),
    ("ask0", r"\b(?:how do|where do) (?:you|people|(?:new )?customers|they)\b", ("{now}. Why do you ask?", "Like I said, it works. Mostly they want {wants}.")),
    ("problem", r"\b(?:customers?|people|they) (?:who |that )?(?:can'?t|cannot|don'?t|won'?t|search|look|google|find|leave)|lose|losing|missing|competitor|next to you|down the street", ("You think so? Nobody ever told me that.", "Maybe. How do you know that's happening to me?", "Okay, that I believe. So what would you do about it?")),
    ("site", r"\b(?:web ?site|web ?page|site|online|google)\b", ("I've got a Facebook page. Why would I need a website?", "I had one years ago. It never brought me a single customer.", "And who keeps it up to date? I don't have time for that.")),
    ("ask", r"\b(?:how do (?:you|people|customers)|what do you|who|where do|do you|are you|have you|how many|how often)\b.*", ("{now}. Why do you ask?", "Depends on the week. Mostly they want {wants}.", "Honestly? I never counted.")),
    ("me", r"\b(?:my name is|this is|i'?m |i am |i build|i make|i do)\b", ("Okay. And what do you want from me?", "I get three of these calls a week. What's different about you?")),
    ("hello", r"^(?:hi|hey|hello|good (?:morning|afternoon|evening))\b", ("Yeah, hi. Who is this?", "Hello. Is this about an order?")))
ELSE = ("Okay, and what does that mean for my business?", "I'm listening. But I've only got a minute.", "Say that again in plain words?", "Hm. Let me think about it.", "And what do you need from me?")
HARD = ("Look, I'm busy. ", "Another one of these calls. ", "")
EASY = {"site": ("I only have a Facebook page. I always meant to do something about that.", "I had one years ago, and nobody looked after it."), "price": ("Okay. What do I get for that?", "That sounds fair, if I can see it first."), "sample": ("Oh, I'd like to see that. Where do I look?", "Nice, send it over."),
        "day": ("Sure, that works. In the morning, before we open.", "Good, I'll be here."), "mail": ("Sure, send it to the shop.", "Yes, please do."), "me": ("Nice to meet you. What is it about?", "Okay, and how can you help me?"), "problem": ("You know, somebody told me the same last week.", "That could be. What would you do about it?"),
        "fix": ("That would be great. How does it work?", "And what do you need from me?"), "yours": ("Oh. I had no idea. What did you see?", "That explains a few things. Can it be fixed?")}
QUIT = {"price": "You gave me a number before you asked me one thing. No thanks. Bye.", "speech": "You talk a lot. I've got people waiting. Bye.", "gap": "You called to tell me what I don't have? Bye."}
PRICE = r"\$ ?\d|\b\d[\d,]* ?(?:dollars|bucks)\b|\bdollars\b|\bhundred\b|\bthousand\b"; NEXT = r"\b(?:monday|tuesday|wednesday|thursday|friday|tomorrow|next week|when (?:works|is)|(?:can|could|may) i (?:send|show|e-?mail|text|come|call|stop by)|(?:i'll|i will|let me) (?:send|show))\b"
WHO = r"\b(?:my name is|this is (?-i:[A-Z])|i'?m (?-i:[A-Z])|i am (?-i:[A-Z])|i (?:build|make|design|do) (?:web|small|one|simple|sites|pages))"; WORTH = r"\b(?:how many|how much|how often|what happens|do you (?:lose|miss|get)|worth|what do (?:people|they|customers)|how do (?:new |your )*(?:customers|people|they|you))\b"
LIKED = r"\b(?:i (?:saw|noticed|looked|found|read|like|liked|love|loved|walked|drove|came)|i was (?:looking|in|at|there)|your (?:work|cuts|photos|pictures|shop|food|reviews) )\b"
asks = lambda x: "?" in x or bool(re.match(r"(?:hi |hey |hello |so |and |ok )*(?:how|what|who|where|when|why|do you|are you|would|could|can)\b", x, re.I)) or bool(re.search(r"\b(?:can|could|may|shall|should) i\b|\bwould (?:you|it)\b", x, re.I))
GAP = re.compile(r"(?:noticed|saw|see) (?:that )?(?:you|your)? ?.*(?:don'?t|do not|no) .*\b(?:web ?site|site)\b", re.I)


def hear(s, words):
    L = s["lines"]; used = [x["key"] for x in L]; q = words.strip()
    k, _, R = next(((k, rx, R) for k, rx, R in REPLIES if re.search(rx, q, re.I)), ("else", "", ELSE))
    if re.match(r"(?:hi|hey|hello)\b", q, re.I) and k in ("site", "ask") and re.search(r"\b(?:noticed|saw|don'?t have|no) .*\b(?:web ?site|site)\b", q, re.I): a = "Yeah, I don't have a website. I've got a Facebook page and my regulars. Who is this?" if "noticed" not in used else "You said that already. So?"; k = "noticed"
    else:
        n = used.count(k); a = R[n % len(R)] if n < len(R) else ELSE[len(L) % len(ELSE)]
        if L and a.format(**s) in L[-1]["owner"] and k != "else" and n + 1 < len(R): a = R[n + 1]
        if L and a.format(**s) in L[-1]["owner"]: a = ELSE[(len(L) + 1) % len(ELSE)]
    if s["mood"] == "easy" and k in EASY and used.count(k) < len(EASY[k]): a = EASY[k][used.count(k)]
    a = a.format(**s); mine = [x["you"] for x in L] + [q]
    if s["mood"] == "hard":
        why = "price" if re.search(PRICE, q, re.I) and not any(map(asks, mine)) else "speech" if len(q.split()) > 45 else "gap" if len(L) >= 2 and not any(map(asks, mine)) else ""
        a = QUIT[why] if why else HARD[len(L) % 3] + a; s["hung"] = why
    L.append({"you": q[:500], "owner": a, "key": k}); return a


def score(s):
    """out of ten, from the words he said and nothing else -> (points, [(what, got, of)])"""
    L = [x["you"] for x in s["lines"]]; n = len(L); all_ = "\n".join(L); at = lambda rx: next((i for i, x in enumerate(L) if re.search(rx, x, re.I)), None); q = next((i for i, x in enumerate(L) if asks(x)), None); p, w = at(PRICE), at(WORTH)
    P = [("You said who you are", 1 if re.search(WHO, all_, re.I) else 0, 1), ("You opened with something about their shop", 1 if L and re.search(LIKED, L[0], re.I) and not GAP.search(L[0]) else 0, 1), ("You asked a question early", 0 if q is None else 2 if q < 2 else 1, 2),
         ("You asked about their customers", 2 if w is not None else 0, 2), ("The price waited for a reason", 0 if not n or p is not None and (w is None or w > p) else 1, 1), ("Your lines were short", 1 if n and max(len(x.split()) for x in L) <= 30 else 0, 1), ("You asked for a next step", 2 if at(NEXT) is not None else 0, 2)]
    got = sum(x[1] for x in P); return (min(got, 3) if n < 2 else 0 if s.get("hung") and got < 2 else got), P


def sharper(s):
    """his own weak lines with a better one for each, two at most: (what he said, what to say)"""
    out = []; L = s["lines"]; sh = AN(s["shop"]); seen = False
    def put(i, new):
        if len(out) < 2 and all(i != x[0] for x in out) and all(new != x[2] for x in out): out.append((i, L[i]["you"], new))
    for i, x in enumerate(L):
        y = x["you"]; before = L[i - 1]["owner"] if i else ""
        if i == 0 and (GAP.search(y) or not asks(y)): put(i, f"Hi, I was looking for {sh} nearby and found you. How do new customers reach you today?")
        elif re.search(PRICE, y, re.I) and not seen: put(i, "Before I say a number: what do people ask you most when they call?")
        elif len(y.split()) > 30: put(i, "I build small pages for shops like yours. Can I show you yours on my phone?")
        elif re.search(r"why would i need|had one years ago", before, re.I) and not asks(y): put(i, "So people see your prices and hours without calling you. What do they call to ask?")
        elif re.search(r"nephew|cousin", before, re.I) and not asks(y): put(i, "He may be good at it. Who fixes it when he is busy?")
        elif re.search(r"what do i get|what does that mean", before, re.I) and not re.search(r"\bpages?\b|\bphone\b|\bhours\b", y, re.I): put(i, "One page with your hours, your prices and a button to book. You see it before you pay.")
        elif re.search(r"\b(?:sorry to bother|i was just|just wondering|maybe|kind of|sort of|i think i could|i guess)\b", y, re.I): put(i, re.sub(r"\s+", " ", re.sub(r"\b(?:sorry to bother you|sorry to bother|just wondering|i was just|maybe|kind of|sort of|i think|i guess)\b[, ]*", "", y, flags=re.I)).strip(" ,").capitalize() if len(y.split()) > 7 else "I have one question, then I let you go.")
        seen = seen or bool(re.search(WORTH, y, re.I))
    if L and not re.search(NEXT, "\n".join(x["you"] for x in L), re.I): put(len(L) - 1, "Can I send you a draft of your own page tomorrow?")
    if L and not re.search(WORTH, "\n".join(x["you"] for x in L), re.I): put(max(range(len(L)), key=lambda i: len(L[i]["you"].split())), "What do people ask you most when they call?")
    return [(a, b) for _, a, b in sorted(out)]


def verdict(s):
    """what he hears when he comes out of the role"""
    r = tips(s); n, P = score(s); B = sharper(s)
    if not s["lines"]: return {**r, "score": None, "better": [], "points": []}
    cut = lambda x: x if len(x) < 90 else x[:84].rsplit(" ", 1)[0] + " and so on"; end = " He hung up on you." if s.get("hung") else ""
    say = f"{n} out of 10.{end} {r['good'] + ' ' if r['good'] else ''}" + ("Two sentences to change. " if len(B) > 1 else "One sentence to change. " if B else "") + " ".join(f"You said: \"{cut(a).rstrip('.')}.\" Say: \"{b}\"" for a, b in B) + ("" if B else r["say"].replace(r["good"], "").strip())
    detail = say + "\n\n" + "\n".join(f"{'Yes' if g == of else 'Partly' if g else 'Not yet'}: {what[0].lower() + what[1:]} ({g} of {of})" for what, g, of in P); return {"say": say, "detail": detail, "score": n, "better": B, "points": P, "good": r["good"], "tips": r["tips"]}


def tips(s):
    """two tips at most and one good thing, only from the words he said"""
    L = [x["you"] for x in s["lines"]]; all_ = " ".join(L); n = len(L); asked = sum("?" in x or bool(re.match(r"(?:hi |hey |so |and |ok )*(?:how|what|who|where|when|why|do you|are you|would|could|can)\b", x, re.I)) or bool(re.search(r"\b(?:can|could|may|shall|should) i\b|\bwould (?:you|it)\b", x, re.I)) for x in L); first = L[0] if L else ""
    if not n: return {"say": "You did not say anything yet, so there is nothing to judge. Say it once and stop me after.", "good": "", "tips": []}
    price_at = next((i for i, x in enumerate(L) if re.search(r"\$ ?\d|\bdollars\b|\bhundred\b|\bthousand\b", x, re.I)), None); T = []
    if re.search(r"(?:noticed|saw|see) (?:that )?(?:you|your)? ?.*(?:don'?t|do not|no) .*\b(?:web ?site|site)\b", first, re.I): T.append("Your first line told them what they lack. Start with something you liked, then ask one question: \"How do new customers find you today?\"")
    if not asked: T.append("You asked no question. The one who asks leads the call, so ask one early and wait for the answer.")
    if price_at is not None and price_at < 2: T.append("The price came before they had a reason to want it. Hold it until they have told you what they lose now.")
    if n > 1 and not re.search(r"\b(?:monday|tuesday|wednesday|thursday|friday|tomorrow|next week|send you|when (?:works|is)|can i (?:send|show))\b", all_, re.I): T.append("You did not ask for a next step. End with one small thing: \"Can I send you a sample of your own page tomorrow?\"")
    if any(len(x.split()) > 45 for x in L): T.append("One of your lines was a speech. Two sentences, then stop talking.")
    if not re.search(r"\b(?:my name is|this is|i'?m [A-Z]|i build|i make)\b", all_): T.append("You never said who you are. One line is enough: your name, and that you build websites for small shops.")
    if n == 1: T.append("That was one line, so take this as a warm-up. Go three rounds next time; the useful part starts when they push back.")
    good = f"You asked {'a question' if asked == 1 else f'{asked} questions'}, and that is the right habit." if asked else "Your line was short, and short is good on a call." if len(first.split()) < 14 else ""
    T = T[:2] or ["Say less about you and more about what their customer sees.", "Ask for the next step earlier."]; return {"say": f"{good + ' ' if good else ''}Two things to change. One: {T[0]}" + (f" Two: {T[1]}" if len(T) > 1 else ""), "good": good, "tips": T} if len(T) > 1 else {"say": f"{good + ' ' if good else ''}One thing to change: {T[0]}", "good": good, "tips": T}


def better(s=None):
    """one better first sentence for that kind of shop"""
    w = (s or {}).get("shop") or "shop"; return f"Try this: \"Hi, I was looking for {AN(w)} nearby and found you, but no page with your prices and hours. How do new customers reach you today?\" It is true if you really looked, and it ends in a question."
