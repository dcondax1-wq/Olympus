"""A rehearsal: JARVIS plays the owner of any small business he names and stays in the role until he says stop, then two honest tips from what he really said. Every shop is invented, nobody is contacted.
start(sentence) -> a scene or None        hear(scene, words) -> what the owner answers (the scene keeps both)        tips(scene) -> what he hears at the end"""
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
    w = "" if re.search(r"\b(?:call|sales|discovery|cold|guy|me|you|talk|pitch)\b", w) else w; return w or "shop", ("", "what you sell", "I'm with a customer", "Word of mouth", w + (" shop" if w and not re.search("shop|store|company|business|studio|office", w) else "") if w else "small shop")


def start(t):
    """the scene, when he wants to rehearse with a kind of owner he names"""
    if not START.search(t) or not (WANT.search(t) or re.search(r"\bi(?:'m| am) (?:the |a )?(?:web|website|sales)", t, re.I)) or re.search(r"\b(?:how do i|remind|task|piano|guitar|my (?:speech|english|spanish))\b", t, re.I): return None
    k, v = trade_of(t)
    if k == "shop" and not re.search(r"\b(?:shop|store|business|company) ?owner|\bown\b", t, re.I): return None          # "practice a sales call" alone has its own invented buyer (core/tools_sales.py)
    mood = "hard" if re.search(r"angry|grumpy|rude|hard|tough|difficult|skeptic", t, re.I) else "busy"; return {"trade": k, "shop": v[4], "wants": v[1], "busy": v[2], "now": v[3], "mood": mood, "lines": []}
def opening(s): return f"I own {AN(s['shop'])} and you called me. Say stop when you have had enough. \"Yeah, hello? {s['busy']}, so make it quick.\""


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


def hear(s, words):
    L = s["lines"]; used = [x["key"] for x in L]; q = words.strip()
    k, _, R = next(((k, rx, R) for k, rx, R in REPLIES if re.search(rx, q, re.I)), ("else", "", ELSE))
    if re.match(r"(?:hi|hey|hello)\b", q, re.I) and k in ("site", "ask") and re.search(r"\b(?:noticed|saw|don'?t have|no) .*\b(?:web ?site|site)\b", q, re.I): a = "Yeah, I don't have a website. I've got a Facebook page and my regulars. Who is this?" if "noticed" not in used else "You said that already. So?"; k = "noticed"
    else:
        n = used.count(k); a = R[n % len(R)] if n < len(R) else ELSE[len(L) % len(ELSE)]
        if L and a.format(**s) in L[-1]["owner"] and k != "else" and n + 1 < len(R): a = R[n + 1]
        if L and a.format(**s) in L[-1]["owner"]: a = ELSE[(len(L) + 1) % len(ELSE)]
    a = a.format(**s); a = (HARD[len(L) % 3] if s["mood"] == "hard" else "") + a; L.append({"you": q[:500], "owner": a, "key": k}); return a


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
