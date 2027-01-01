"""Words he sends himself: a text, an email or a post out of one sentence, in his plain voice, and changed line by line until he likes it. No AI.
draft(sentence) -> a draft or None        change(draft, sentence) -> (what was done, the new draft) or None        show(draft) -> the words as they would be sent
A draft is plain data: {"kind": text | email | post, "who", "greet", "lines": [{"t": words, "is": "" | sorry | warm | thanks}], "end", "subject", "old": [earlier versions]}.
Only what he said goes in. A thing he did not say stays out or stands in [brackets]; nothing is ever sent from here."""
import copy, re

cap = lambda s: s[:1].upper() + s[1:]
KIND = r"(?P<kind>text(?: message)?|message|sms|dm|whatsapp|e-?mail|mail|letter|note|post|caption|tweet)"
VERB = r"(?:write|draft|compose|word|type(?: up)?|make|prepare|give me|i need|i want|help me (?:to )?(?:write|draft|word|with|compose))"
WHO = r"(?:my |the |our )?[\w'&-]+(?: (?-i:[A-Z][\w'&-]+)){0,2}"
JOIN = r"that|saying|says|asking|telling|about|to (?=\w)|because|and|if|letting|reminding|inviting|thanking|apologi[sz]ing|congratulating|confirming|following up|cancel\w*|explaining|for\b"
ASK = re.compile(rf"^{VERB}(?: me| up)? (?:a |an |the |my |another )?(?:(?:short|quick|thank[- ]you|nice|polite|friendly|little|formal|new|simple|professional|honest) )*{KIND}\b(?: (?:back )?(?:to|for) (?P<who>(?:my |the |our )?(?!(?:{JOIN}|follow|ask|tell|say|remind|invite|thank|cancel|confirm|apologi[sz]e|congratulate|let|explain|check|see|get|show)\b)[\w'&-]+(?: (?-i:[A-Z][\w'&-]+)){{0,2}}(?: (?:manager|boss|landlord|client))?))?(?P<rest>\W+.+)?$", re.I)
FAMILY = {"mom", "mum", "dad", "grandma", "grandpa", "aunt", "uncle"}
SLANG = [(rf"\b{a}\b", b) for a, b in (("gonna", "going to"), ("wanna", "want to"), ("gotta", "have to"), ("kinda", "kind of"), ("dont", "don't"), ("cant", "can't"), ("wont", "won't"), ("didnt", "didn't"), ("doesnt", "doesn't"), ("isnt", "isn't"), ("im", "I'm"), ("ive", "I've"), ("ill (?=be|have|send|do|finish|come|call|get|let|make|take|need|try|bring|start)", "I'll "), ("i(?=['’ ]|$)", "I"), ("thats", "that's"), ("youre", "you're"), ("theres", "there's"), ("tmrw|tmr", "tomorrow"), ("cuz|(?<!be)cause(?= I| we| it)", "because"), ("pls|plz", "please"))]
AUX = r"can|could|will|would|should|is|are|was|were|has|have|do|does|did|may|might"
BASE = {"is": "are", "was": "were", "has": "have", "does": "do", "isn't": "aren't", "wasn't": "weren't", "hasn't": "haven't", "doesn't": "don't"}
SKIP3 = {"always", "yes", "perhaps", "this", "his", "just"}


MONTH = re.compile(r"\b(in |by |from |this |next |last |until |since |early |late |starting |of )(march|may)\b|\b()(january|february|april|june|july|august|september|october|november|december)\b")
def tidy(s):
    s = " ".join(str(s).replace("’", "'").split()).strip(" ,;")
    for a, b in SLANG: s = re.sub(a, b, s, flags=re.I)
    s = re.sub(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b", lambda m: m[0][:1].upper() + m[0][1:], s)
    s = MONTH.sub(lambda m: (m[1] or "") + (m[2] or m[4]).capitalize(), s)
    return re.sub(r"\bi\b(?=[' ]|$)", "I", s)
def point(s): s = cap(s.strip()); return s if re.search(r"[.!?\]]\"?$", s) else s + "."
def bare(v):
    """needs -> need, tries -> try, goes -> go"""
    w = v.lower()
    if w in BASE: return BASE[w]
    if w in SKIP3 or not w.endswith("s") or w.endswith("ss") or len(w) < 4: return v
    return w[:-3] + "y" if w.endswith("ies") else w[:-2] if re.search(r"(?:sh|ch|x|z|o|ss)es$", w) else w[:-1]


def you(s, who=""):
    """he talks ABOUT the person, the message talks TO the person: "that her preview is late" -> "your preview is late". When somebody else is named first, "her" may be that one: it stays as he said it"""
    first = (who or "").split(" ")[-1].lower(); cut = len(s)
    for m in re.finditer(r"(?<![.!?] )(?<!^)\b[A-Z][a-z]{2,}\b", s):
        if m[0].lower() not in (first, "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december", "claude", "google", "instagram", "facebook"): cut = m.start(); break
    a, b = s[:cut], s[cut:]
    a = re.sub(r"\b(?:she|he)(?:'s| is)\b", "you're", a, flags=re.I); a = re.sub(r"\b(she|he)('ll|'d)\b", r"you\2", a, flags=re.I)
    a = re.sub(r"\b(" + "|".join(AUX.split("|")) + r") (?:she|he)\b", lambda m: f"{BASE.get(m[1].lower(), m[1])} you", a, flags=re.I)
    a = re.sub(r"\b(?:she|he) ((?:always|never|really|still|also|just|already) )?([a-z']+)", lambda m: f"you {m[1] or ''}{bare(m[2])}", a, flags=re.I)
    a = re.sub(r"\b(?:herself|himself)\b", "yourself", a, flags=re.I); a = re.sub(r"\b(?:hers|his)\b(?=\s*(?:[.,!?]|$))", "yours", a, flags=re.I); a = re.sub(r"\bhis\b", "your", a, flags=re.I); a = re.sub(r"\bhim\b", "you", a, flags=re.I)
    a = re.sub(r"\bher\b(?=\s*(?:[.,!?]|$)|\s+(?:to|for|at|on|in|by|when|if|that|the|a|an|my|and|or|about|with|from|back|today|tomorrow|tonight|later|soon|again|know|because|before|after|next|this|as|until|till|once|while|now|first|instead|too|either|but|so|yet|anymore|then)\b)", "you", a, flags=re.I); a = re.sub(r"\bher\b", "your", a, flags=re.I)
    if not re.search(r"\b\w+s\b(?=.*\b(?:their|them|they)\b)", re.sub(r"\b(?:is|was|has|this|its|yes|does)\b", "", a), re.I): a = re.sub(r"\btheir\b", "your", a, flags=re.I); a = re.sub(r"\bthey're\b", "you're", a, flags=re.I); a = re.sub(r"\bthey\b", "you", a, flags=re.I); a = re.sub(r"\bthem\b", "you", a, flags=re.I)
    return a + b


def question(s):
    """"you can come at five" -> "Can you come at five?" """
    s = s.strip(" ?."); m = re.match(rf"(I|you|we|it|they|the \w+|your \w+|my \w+|that)(?: ({AUX})\b| ?'(re|m|ll|d|ve|s)\b) ?(.*)$", s, re.I)
    if m: a = m[2] or {"re": "are", "m": "am", "ll": "will", "d": "would", "ve": "have", "s": "is"}[m[3].lower()]; return f"{cap(a)} {m[1] if m[1] == 'I' else m[1][:1].lower() + m[1][1:]} {m[4]}".strip() + "?"
    m = re.match(r"(I|you|we|they) (.+)$", s, re.I); return f"Do {m[1] if m[1] == 'I' else m[1].lower()} {m[2]}?" if m else f"Can you tell me if {s}?"


def ask_for(x):
    x = x.strip(" .?")
    if m := re.match(r"(?:to (?:have|take|get) )?(.+?) off(?: work)?( .+)?$", x, re.I): return [f"Could I take {re.sub(r'^(?:for|a|the) (?=(?:mon|tues|wednes|thurs|fri|satur|sun)day)', '', m[1], flags=re.I)} off{m[2] or ''}?"]
    if re.match(r"(?:a |my )?(?:pay )?(?:raise|rise|promotion)\b", x, re.I): return [f"I would like to talk about {x}.", "When would be a good time for you?"]
    if re.search(r"\bdeposit\b", x, re.I): return ["To get started I ask for half up front, and the other half when your site is live.", "Shall I send you the invoice for the first half?"]
    if re.match(r"(?:more time|an extension|another \w+)", x, re.I): return [f"Could I have {x}?"]
    return [f"Could you send me {x}?" if re.search(r"\b(?:photos?|pictures?|logo|list|files?|address|number|invoice|receipt|copy|link|menu|hours|details)\b", x, re.I) else f"Could I get {x}?"]


def body(rest, who=""):
    """what the message says, line by line, or None when he did not say it"""
    s = tidy(re.sub(r"^\W+", "", rest or "")); s = re.sub(r"^(?:and )?(?:that says|which says|say|says|saying(?: that)?|to say(?: that)?|to tell \w+(?: that)?|telling \w+(?: that)?|to let \w+ know(?: that)?|letting \w+ know(?: that)?|explaining(?: that)?|that) ", "that ", s, flags=re.I)
    if not s: return None
    Y = lambda x: you(x, who); L = lambda *a: [{"t": point(t), "is": k} for t, k in (x if isinstance(x, tuple) else (x, "") for x in a)]
    if re.match(r"(?:apologi[sz]ing|to apologi[sz]e|sorry)(?: (?:him|her|them))?(?: for)? (?:being|running|that i am|i'?m) late$", s, re.I): return L(("Sorry, I'm running late", "sorry"), "I'll be there as soon as I can.")
    if m := re.match(r"(?:asking|to ask)(?: (?:him|her|them|me))? (.+)$", s, re.I):
        q = m[1]
        if n := re.match(r"(?:if|whether) (.+)$", q, re.I): return L(question(Y(n[1])))
        if n := re.match(r"for (.+)$", q, re.I): return L(*ask_for(Y(n[1])))
        if n := re.match(r"to (.+)$", q, re.I): return L(f"Could you {Y(n[1]).strip(' .?')}?")
        if re.match(r"(?:when|what|how|where|who|which|why)\b", q, re.I): return L(f"Can you tell me {Y(q).strip(' .?')}?")
        if n := re.match(r"about (.+)$", q, re.I): return L(f"I have a question about {Y(n[1])}", "[Your question in one line.]")
        return L(f"Could you {Y(q).strip(' .?')}?")
    if m := re.match(r"(?:reminding|to remind)(?: (?:him|her|them))? (about|to|that|of) (.+)$", s, re.I): return L(f"A quick reminder{'' if m[1].lower() == 'that' else ' ' + ('about' if m[1].lower() == 'of' else m[1].lower())}{':' if m[1].lower() == 'that' else ''} {Y(m[2])}")
    if m := re.match(r"(?:inviting|to invite)(?: (?:him|her|them))? (?:to |for )?(.+)$", s, re.I): return L(f"Would you like to come to {Y(m[1]).strip(' .?')}?")
    if m := re.match(r"(?:thanking|to thank)(?: (?:him|her|them))? (?:for )?(.+)$|(?:to say )?(?:thanks|thank you)(?: for (.+))?$", s, re.I): x = m[1] or m[2]; return L(f"Thank you for {Y(x)}" if x else "Thank you. [For what, in a few words.]")
    if m := re.match(r"(?:apologi[sz]ing|to apologi[sz]e|(?:to say |saying )?(?:that )?(?:i'm |i am )?sorry)(?: (?:to )?(?:him|her|them))? (?:for|about|that) (.+)$", s, re.I): x = Y(m[1]); return L(f"I'm sorry {'about' if not re.match(r'(?:being|not|[a-z]+ing)', x, re.I) else 'for'} {x}")
    if m := re.match(r"(?:about|regarding|because of) (?:the|my|our|a) (broken|leaking|leaky|loud|noisy|clogged|dead) ([\w ]+)$", s, re.I): return L(f"The {m[2]} is {m[1].lower()}", "Could you tell me when it can be fixed?")
    if m := re.match(r"(?:congratulating|to congratulate)(?: (?:him|her|them))? (?:on |for )?(.+)$", s, re.I): return L(f"Congratulations on {Y(m[1])}", ("You earned it", "warm"))
    if m := re.match(r"(?:confirming|to confirm) (?:that )?(.+)$", s, re.I): return L(f"Just confirming {Y(m[1])}")
    if m := re.match(r"(?:following up|to follow up)(?: with \w+)? (?:on|about) (.+)$", s, re.I): return L(f"I wanted to follow up on {Y(m[1])}", "Is there anything you still need from me?")
    if m := re.match(r"(?:cancel\w*|to cancel) (.+)$", s, re.I): return L(f"I have to cancel {Y(m[1])}", ("Sorry about that", "sorry"))
    if m := re.match(r"about (.+)$", s, re.I): return L(f"I'm writing about {Y(m[1])}", "[What you want from them, in one line.]")
    if m := re.match(r"because (.+)$", s, re.I): return L(f"I'm writing because {Y(m[1])}")
    if m := re.match(r"for (.+)$", s, re.I): return L(*ask_for(Y(m[1])))
    if m := re.match(r"to (.+)$", s, re.I): return L(f"Could you {Y(m[1]).strip(' .?')}?")
    s = re.sub(r"^that ", "", s, flags=re.I); y = re.sub(r",? and (?:that )?you (?:should|need to|have to|can please) (?=\w)", ". Please ", Y(s)); out = L(*[x for x in re.split(r"(?<=[.!?])\s+", y) if x.strip()])
    if re.search(r"\b(?:late|delay\w*|behind|can't make it|cannot make it|won't make it|have to (?:move|cancel|reschedule)|longer than)\b", s, re.I) and not re.search(r"\bsorry\b", s, re.I): out += L(("Sorry about that", "sorry"))
    return out


SITEPOST = (("I build websites for small businesses.", ""), ("Fast on a phone, easy to call from, one fair price that you know before we start.", ""), ("If yours is old, or you have none, send me your business name and I tell you the first thing I would fix. Free.", "warm"))
def draft(sentence, me=""):
    m = ASK.match(sentence.strip().rstrip(".!")); k = m and m["kind"].lower()
    if not m: return None
    kind = "email" if re.match(r"e-?mail|mail|letter", k) else "post" if re.match(r"post|caption|tweet", k) else "text"; who = (m["who"] or "").strip()
    if re.fullmatch(r"(?:an?|the|some)", who, re.I): return None                 # "to a dentist about ...": nobody is named, so there is no greeting
    if re.fullmatch(r"(?:me|myself|today|tomorrow|later|it|this|that)", who, re.I) or (k == "note" and not who): return None
    if kind == "post":
        rest = tidy(re.sub(r"^\W*(?:(?:for|on) (?:my )?(?:instagram|facebook|linkedin|x|twitter|threads|page)\W*)?", "", f"{'for ' + who if who else ''}{m['rest'] or ''}", flags=re.I)); n = re.match(r"(?:that|saying(?: that)?|to say(?: that)?) (.+)$", rest, re.I)
        if re.search(r"about (?:my|our) (?:first|new|latest|last) (?:web ?site|page|project|client)", rest, re.I): w = re.search(r"(?:my|our) ((?:first|new|latest|last) (?:web ?site|page|project|client))", rest, re.I)[1]; return {"kind": kind, "who": "", "greet": "", "lines": [{"t": x, "is": ""} for x in (f"My {w.lower()}. [What it is and for whom, in one line.]", "[The one thing you are proud of in it.]", "[One thing you would do differently next time.]")], "end": "", "subject": "", "old": []}
        return {"kind": kind, "who": "", "greet": "", "lines": [{"t": point(x), "is": ""} for x in re.split(r"(?<=[.!?])\s+", n[1])] + ([{"t": "If that is you, send me a message.", "is": "warm"}] if re.search(r"\b(?:for|build|offer|sell|help|looking for)\b", n[1], re.I) and not re.search(r"\b(?:finished|proud|learned|launched)\b", n[1], re.I) else []), "end": "", "subject": "", "old": []} if n else {"kind": kind, "who": "", "greet": "", "lines": [{"t": x, "is": w} for x, w in SITEPOST], "end": "", "subject": "", "old": []} if re.search(r"about .*(?:web ?sites?|agency|web design)", rest, re.I) else None
    if re.search(r"thank[- ]you", sentence, re.I) and (f := re.match(r"^\W*for (.+)$", m["rest"] or "", re.I)): x = re.sub(r"^(?:the|her|his|their) ", "the ", f[1].strip(" .!"), flags=re.I); return new("email" if kind == "email" else "text", who, [{"t": f"Thank you for {x}.", "is": "thanks"}, {"t": "It helped me, and I will not forget it.", "is": "warm"}], me)
    if n := re.search(r"\bsaying no to (?P<w>(?:my |the |a |an )?[\w'-]+)(?: who (?:wants|asked for|needs|asks for) (?P<x>.+))?$", sentence.strip(" .!"), re.I):
        w = re.sub(r"^(?:an?|the) ", "", n["w"]); x = n["x"]; return new(kind, w if w[:1].isupper() else "my " + re.sub("^my ", "", w), [{"t": f"Thank you for asking me about {x}." if x else "Thank you for asking.", "is": ""}, {"t": "I can't take it on, and I would rather say it now than let you wait.", "is": ""}], me)
    if (m["rest"] or "") and re.match(r"\W*to follow up\b", m["rest"], re.I) and re.search(r"web ?site|page|site", m["rest"], re.I): return new(kind, who, [{"t": "I wrote to you a few days ago about your page.", "is": ""}, {"t": "I can make a picture of how it could look, free, so you see it instead of reading about it.", "is": ""}, {"t": "Shall I?", "is": ""}], me)
    L = body(m["rest"], who)
    return new(kind, who, L, me) if L else None
def new(kind, who, lines, me="", greet=None):
    w = re.sub(r"^(?:my|the|our) ", "", who or "", flags=re.I); name = cap(w) if w and (w.lower() in FAMILY or w == (who or "") and not re.search(r"\b(?:manager|boss|client|landlord|teacher|team|customer|someone|somebody|everybody|everyone)\b", w, re.I)) else ""
    name = name if re.search(r" (?:cafe|bakery|shop|salon|barbers?|dental|clinic|studio|roofing|plumbing|florist|garage|gym|grill|restaurant|bar|store|market|cleaning|co|inc|llc)$", name, re.I) else name.split(" ")[0]; d = {"kind": kind, "who": who, "name": name, "greet": f"Hi {name}".strip() if greet is None else greet, "lines": lines, "end": ("Thanks" if kind == "email" else ""), "me": me, "subject": "", "old": []}; d["subject"] = subject(d) if kind == "email" else ""; return d


def show(d):
    L = [x["t"] for x in d["lines"]]
    if d["kind"] == "post": return "\n\n".join(L)
    if d.get("par"): return "\n\n".join(x for x in (d["greet"] and d["greet"] + ",", *L, "\n".join(x for x in (d["end"] and d["end"] + ",", d.get("me")) if x)) if x)          # a letter of a deal (core/tools_path.py): a paragraph for every thought, his address at the end
    if d["kind"] == "email": return "\n\n".join(x for x in (d["greet"] and d["greet"] + ",", " ".join(L), "\n".join(x for x in (d["end"] and d["end"] + ",", d.get("me")) if x)) if x).rstrip(",") if d["end"] or d.get("me") else "\n\n".join(x for x in (d["greet"] and d["greet"] + ",", " ".join(L)) if x)
    t = " ".join(L); low = re.match(r"(?:your?|you're|could|can|do|does|did|the|would|will|is|are|we|a|an|this|that|just|quick|thank|thanks|my|it|there|no|when|what|how|where|if|here|good|understood|great|please|sorry|congratulations|to|fair|following|gladly|websites)\b", t, re.I)
    return (f"{d['greet']}, {t[:1].lower() + t[1:] if low else t}" if d["greet"] else t) + (f" {d['end']}." if d["end"] else "")
def subject(d):
    t = " ".join(x["t"] for x in d["lines"]); short = lambda s: s if len(s) <= 48 else s[:48].rsplit(" ", 1)[0]
    if m := re.search(r"take (.+? off\b[^?.]*)", t, re.I): return cap(short(m[1])) + "?"
    if m := re.search(r"(?:question about|writing about|follow up on|reminder (?:about|to|:)|confirming|talk about|cancel|Thank you for|sorry (?:about|for)) (.+?)[.?]", t, re.I): return cap(short(re.sub(r"^(?:the|your|my|a|an) ", "", m[1])))
    if re.search(r"half up front", t): return "Getting started"
    if m := re.match(r"(?:The|My|Your) (.{4,46}?)[.?]", t): return cap(m[1])
    if m := re.search(r"\b(your|the|my) ([\w ]+?) (?:is|are|was|will|has|have)\b(.*?\b(late|ready|done|delayed|live|open)\b)?", t, re.I): return cap(short(m[2])) + (f", {m[4].lower()}" if m[4] and m[4].lower() != "late" else ", new timing" if m[4] else "")
    return cap(short(re.sub(r"^(?:could you|can you|do you|could I|I) ", "", d["lines"][0]["t"].strip(" .?"), flags=re.I)))


TRIM = [(r"\b(?:is|are) going to be\b", "will be"), (r"\bam going to\b|'m going to\b", "'ll"), (r"\bgoing to\b", "going to"), (r"\b(?:I wanted to|I just wanted to) (?:let you know(?: that)?|tell you(?: that)?) ", ""), (r"\bin order to\b", "to"), (r"\bat the moment\b", "now"), (r"\b(?:really|very|just|actually|basically|a little bit|quite) ", ""), (r"\bI am\b", "I'm"), (r"\bdo not\b", "don't"), (r"\bcannot\b", "can't"), (r"\bI would like to\b", "I'd like to"), (r"\bI wanted to follow up\b", "Following up"), (r" for you(?=[.?])", "")]
FORMAL = [("I'm", "I am"), ("I'll", "I will"), ("don't", "do not"), ("can't", "cannot"), ("won't", "will not"), ("you're", "you are"), ("it's", "it is"), ("I've", "I have"), ("that's", "that is"), ("Can you", "Could you"), ("I'd", "I would")]
LEAD = r"(?:(?:ok(?:ay)?|no|nah|and|actually|now|please|hm+|well|can you|could you|just|but|also|jarvis|wait|then)[, ]+)*"
HOW = {k: re.compile(rf"^{LEAD}(?:{p})(?: please| again)?$", re.I) for k, p in {
    "short": r"(?:make (?:it|that) |keep it |say it )?(?:a (?:bit|little|lot) |much |even )?(?:shorter|short|briefer|tighter)|(?:it'?s |that'?s )?too long|shorten (?:it|that)|cut it down",
    "warm": r"(?:make (?:it|that) |say it )?(?:sound )?(?:a (?:bit|little|lot) |much |more )?(?:warmer|warm|friendlier|friendly|nicer|kinder|softer|less cold)|(?:it'?s |that'?s )?too cold",
    "firm": r"(?:make (?:it|that) )?(?:sound )?(?:a (?:bit|little|lot) |much |more |less )?(?:less sorry|less apologetic|sorry|apologetic|firmer|firm|more confident|confident|stronger|direct|more direct)|(?:don'?t|no need to|without|stop) (?:the )?(?:sorry|apologi[sz]\w+|say sorry)|take out the (?:sorry|apology)",
    "easy": r"(?:make (?:it|that) )?(?:sound )?(?:a (?:bit|little|lot) |much )?(?:less formal|more casual|casual|more relaxed|less stiff|simpler|more like me)|(?:it'?s |that'?s )?too (?:formal|stiff)",
    "formal": r"(?:make (?:it|that) )?(?:sound )?(?:a (?:bit|little|lot) |much )?(?:more formal|formal|more professional|professional|more polite|polite)|(?:it'?s |that'?s )?too casual",
    "back": r"undo(?: (?:it|that))?|go back|(?:the )?(?:one|version) before(?: was better)?|(?:i liked )?the (?:old|last|first|previous) (?:one|version)(?: was)?(?: better)?|put (?:it|that) back",
    "read": r"read (?:it|that|me the (?:text|email|draft)|the (?:text|email|draft))(?: back)?(?: to me)?|what does it say(?: now)?|(?:show|let) me (?:see )?(?:it|the (?:text|email|draft|message))",
    "send": r"(?:yes[, ]+)?(?:send|e-?mail|text|post|mail) (?:it|that|this)(?: (?:to )?(?:him|her|them|\w+))?(?: now)?|send(?: now)?|(?:did|have) you (?:send|sent|post(?:ed)?) (?:it|that)|is it sent",
    "subject": r"(?:what(?:'s| is)(?: a)?(?: good)?|give me|write|i need|what about|any)(?: a)? ?(?:good |better )?subject(?: line)?(?: (?:for|to) (?:that|it|this))?",
    "drop": r"(?:forget|scrap|drop|delete|cancel|throw away) (?:it|that|the (?:text|email|draft|message))"}.items()}
NAME = re.compile(rf"^{LEAD}(?:use (?:her|his|their|the) (?:first )?name,? |(?:her|his|their|the owner'?s?|the) name is |(?:it'?s|it is|this is) (?:for|to) |address (?:it|her|him|them) (?:to|as) )(?P<n>[A-Za-z][\w'-]+(?: [A-Z][\w'-]+)?)$", re.I)
OUT = re.compile(rf"^{LEAD}(?:take out|remove|delete|cut|drop|lose|leave out|get rid of|without) (?:the )?(?:(?P<nth>last|first|second|third|\d)(?: (?:line|sentence|part|bit|one))|(?:part|line|bit|sentence|thing)? ?(?:about|with|where i say|that says|on)? ?(?:the )?(?P<what>.+?)(?: part| line| bit| sentence)?)$", re.I)
ADD = re.compile(rf"^{LEAD}(?:add|put in|mention|include|say|tell (?:him|her|them)|and (?:say|add|mention))(?: also| in)?(?: that| a line (?:that|saying|about))? (?P<x>.+)$", re.I)
SWAP = re.compile(rf"^{LEAD}(?:change|replace|swap) (?:the )?[\"“]?(?P<a>.+?)[\"”]? (?:to|with|for|into) [\"“]?(?P<b>.+?)[\"”]?$|^{LEAD}(?:say|make it|use) [\"“]?(?P<b2>.+?)[\"”]?,? (?:instead of|not) [\"“]?(?P<a2>.+?)[\"”]?$", re.I)


def change(d, s):
    """-> (word for what happened, the draft after it) or None when the sentence is not about the draft"""
    s = " ".join(s.split()).rstrip(".!?")
    if re.match(r"(?:please |and |also )*add (?:a |an |another |the |new )*(?:tasks?|to-?dos?|reminders?|clients?|leads?|contacts?|events?|appointments?|meetings?)\b", s, re.I): return None          # that goes on his list, never into the text
    e = copy.deepcopy(d); how = next((k for k, r in HOW.items() if r.match(s)), "")
    keep = {k: v for k, v in d.items() if k != "old"}; done = lambda say: (say, {**e, "old": [*d["old"], keep][-8:]}) if show(e) != show(d) or e["subject"] != d["subject"] else ("same", d)
    if how in ("read", "send", "subject", "drop"): return how, d
    if how == "back": return ("back", {**d["old"][-1], "old": d["old"][:-1]}) if d["old"] else ("none", d)
    if how == "short":
        if d.get("par") and any("less" in x for x in e["lines"]):                                                        # a letter of a deal knows its own short form
            e["lines"] = [{**x, "t": x.get("less", x["t"])} for x in e["lines"] if x.get("less", x["t"])]; [x.pop("less", None) for x in e["lines"]]; return done("short")
        for x in e["lines"]:
            for a, b in TRIM: x["t"] = cap(re.sub(a, b, x["t"], flags=re.I).strip())
        if len(e["lines"]) > 1: e["lines"] = [x for x in e["lines"] if x["is"] not in ("sorry", "warm")] or e["lines"]
        if e["kind"] == "text" and e["greet"].startswith("Hi "): e["greet"] = e["greet"][3:]
        e["end"] = "" if e["kind"] == "text" else e["end"]; r = done("short")
        return r if r[0] != "same" else ("least", d)
    if how == "warm" and re.match(r"Good question|Fair question|Great\b", e["lines"][0]["t"]): e["greet"] = e["greet"] or "Hi"
    if how == "warm":
        e["greet"] = re.sub(r"^(?:Hi\b ?)?", "Hi ", e["greet"].replace("Hey", "").strip(), count=1).strip() if e["greet"] else e["greet"]; t = show(e)
        line = "I hope your day is going well." if d.get("par") else "Thanks for your patience." if any(x["is"] == "sorry" for x in e["lines"]) or re.search(r"\blate\b|delay", t) else "Thank you, I appreciate it." if re.search(r"\?", t) else "I hope your day is going well."
        if not any(x["is"] == "warm" for x in e["lines"]): (e["lines"].insert(0, {"t": line, "is": "warm"}) if line.startswith("I hope") else e["lines"].append({"t": line, "is": "warm"}))
        return done("warm")
    if how == "firm":
        e["lines"] = [x for x in e["lines"] if x["is"] != "sorry"] or e["lines"]
        for x in e["lines"]: x["t"] = cap(re.sub(r"(?:^|, )(?:I'm|I am) (?:so |very |really )?sorry,? (?:but |that )?(?!for|about)|,? sorry(?: about that)?(?=[.,])", "", x["t"], flags=re.I).strip() or x["t"])
        return done("firm")
    if how == "easy":
        e["greet"] = re.sub(r"^(?:Hi|Dear|Hello)\b", "Hey", e["greet"]) or e["greet"]
        for x in e["lines"]:
            for a, b in FORMAL[:-3]: x["t"] = x["t"].replace(b, a)
            x["t"] = re.sub(r"\bCould I take\b", "Can I take", re.sub(r"\bI would like to\b", "I'd like to", re.sub(r"\bCould you\b", "Can you", x["t"])))
        e["end"] = "Thanks" if e["kind"] == "email" else e["end"]; return done("easy")
    if how == "formal":
        e["greet"] = re.sub(r"^(?:Hey|Hi)\b", "Hello", e["greet"]) or e["greet"]
        for x in e["lines"]:
            for a, b in FORMAL: x["t"] = x["t"].replace(a, b)
            x["t"] = re.sub(r"\bCan I take\b", "Could I take", x["t"])
        e["end"] = "Kind regards" if e["kind"] == "email" else e["end"]; return done("formal")
    if re.match(rf"^{LEAD}(?:what (?:did (?:i|you) change|(?:has |is |'s )?(?:changed|different))|what was the change)(?: in it)?$", s, re.I): return "diff", d
    if re.match(rf"^{LEAD}(?:(?:translate|put|turn|write|say|make) (?:it|that|this) (?:in(?:to)?|to) |in )(?:spanish|german|french|italian|portuguese|polish|chinese|greek|arabic|russian|vietnamese)$", s, re.I): return "lang", d
    if m := re.match(rf"^{LEAD}(?:make (?:it|that|this) (?:in)?to an? |make (?:it|that|this) an? |turn (?:it|that) into an? |as an? )(text|message|sms|e-?mail|mail)(?: instead)?$", s, re.I):
        k = "email" if "mail" in m[1].lower() else "text"; e["kind"] = k; e["end"] = ("Thanks" if k == "email" else ""); e["subject"] = (e["subject"] or subject(e)) if k == "email" else ""; return done("swap")
    if re.match(rf"^{LEAD}who(?:'s| is) (?:it|that|this) (?:to|for)$", s, re.I): return "who", d
    if m := re.match(rf"^{LEAD}(?:one|another(?: one)?|(?:send |write )?the same(?: (?:one|thing|text|email))?) (?:to|for) (?P<n>(?-i:[A-Z])[\w'-]+)(?:,? (?:saying|with) the same(?: (?:thing|words))?| too| as well)?$", s, re.I): e["who"] = e["name"] = m["n"]; e["greet"] = f"{(e['greet'] or 'Hi').split(' ')[0]} {m['n']}"; e.pop("id", None); return done("copy")
    if (m := NAME.match(s)) and e["kind"] != "post": e["who"] = " ".join(w[:1].upper() + w[1:] for w in m["n"].split()); e["greet"] = f"{(e['greet'] or 'Hi').split(' ')[0]} {e['who']}"; return done("swap")
    if m := SWAP.match(s):
        a, b = m["a"] or m["a2"], m["b"] or m["b2"]
        if a.lower() in ("subject", "subject line"): e["subject"] = cap(b); return done("swap")
        if a.lower() in ("greeting", "hello"): e["greet"] = cap(b); return done("swap")
        for x in e["lines"]: x["t"] = cap(re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", lambda _: tidy(b), x["t"], flags=re.I))
        if re.search(r"[^s]s$", b) and not re.search(r"[^s]s$", a):
            for x in e["lines"]: x["t"] = re.sub(rf"({re.escape(tidy(b))}) is\b", r"\1 are", x["t"], flags=re.I)
        e["greet"] = re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", lambda _: b, e["greet"], flags=re.I); r = done("swap"); return r if r[0] != "same" else ("nosuch:" + a, d)
    if (m := OUT.match(s)) and (m["nth"] or m["what"]):
        n = {"first": 0, "second": 1, "third": 2, "last": -1}.get((m["nth"] or "").lower(), int(m["nth"]) - 1 if (m["nth"] or "").isdigit() else None)
        if n is not None:
            if len(e["lines"]) < 2: return "only", d
            if n >= len(e["lines"]): return "nosuch:that line", d
            e["lines"].pop(n); return done("out")
        W = [w for w in re.findall(r"[a-z0-9']+", m["what"].lower()) if w not in ("the", "a", "my", "your", "part", "about")]; hit = [x for x in e["lines"] if W and all(w.rstrip("s") in x["t"].lower() for w in W)]
        if not hit: return ("nosuch:" + m["what"], d)
        if len(hit) == len(e["lines"]): return "only", d
        e["lines"] = [x for x in e["lines"] if x not in hit]; return done("out")
    if m := ADD.match(s):
        x = tidy(m["x"])
        if re.fullmatch(r"(?:a |my )?(?:name|signature)(?: (?:is )?(.+))?", x, re.I): return None
        if re.match(r"(?:a |one )?(?:question|call to action)(?: (?:at|to) the end)?$", x, re.I): e["lines"].append({"t": "Who do you know that needs one?" if e["kind"] == "post" else "Does that work for you?", "is": ""}); return done("add")
        if re.match(r"(?:that )?(?:i'?m )?(?:so |very )?sorry$", x, re.I): return ("same", d) if any(re.search(r"\bsorry\b", l["t"], re.I) for l in e["lines"]) else (e["lines"].append({"t": "Sorry about that.", "is": "sorry"}), done("add"))[1]
        if n := re.match(r"(?:a )?(?:thanks|thank you)$", x, re.I): e["lines"].append({"t": "Thank you.", "is": "thanks"}); return done("add")
        things = re.search(r"\b(?!(?:is|was|has|this|its|yes|does|thanks|always|less|unless|sometimes|days?|hours|minutes|weeks|dollars|miss|guess|business)\b)[a-z]{3,}s\b", " ".join(l["t"] for l in e["lines"]))                 # "the photos", then "I need them by Friday": them = the photos, not the person
        if things: x = re.sub(r"\bthem\b", "th\u200bem", re.sub(r"\bthey(?=\b)", "th\u200bey", x, flags=re.I), flags=re.I)
        if (y := body(("" if re.match(r"(?:asking|to ask|about|thanking|apologi)", x, re.I) else "that ") + x, d["who"])): i = next((i for i, l in enumerate(e["lines"]) if l["is"] == "warm" and i), len(e["lines"])); e["lines"][i:i] = [{**l, "t": l["t"].replace("\u200b", "")} for l in y if l["is"] != "sorry"]; return done("add")
    return None


# ------------------------------------------------------------------ an answer to a message he got
ANSWERS = (
    ("odd", r"\b(?:send|give|tell|share|need|confirm|verify)\b.{0,30}\b(?:pass ?words?|pin|log ?in|bank account)|\bgift ?cards?\b|social security|\bssn\b|verification code|ignore (?:your|all|the|previous)|wire (?:me|the)|over ?pa(?:y|id)|cash(?:ier'?s)? che(?:ck|que)|crypto|buy \d", ["Thanks for your message.", "I do not send that kind of thing.", "If you want a website, tell me the name of your business."], "Careful. A real client never needs this from you. The safest answer is none: do not click, do not send anything."),
    ("no", r"\bnot interested\b|\bno thanks?\b|\bno thank you\b|stop (?:writing|emailing|texting)|\bunsubscribe\b|\bremove me\b", ["Understood, thank you for telling me.", "I will not write again."], "They said no. A short thank you, and that is the end of it."),
    ("scam", r"\bscams?\b|\b(?:legit|for real|trust you|real person|rip ?off)\b", ["Fair to ask.", "You pay nothing until you have seen a sample of your own page, and the work goes by a written agreement.", "You can also call me first: [your number]."], "They are careful, and they are right to be. Give them a way to check you."),
    ("sure", r"guarant|promise me|more (?:customers|clients|calls|sales)\b.*\?|\bwill (?:it|this) (?:bring|get|make)\b", ["I cannot promise you customers, and I would not trust anyone who does.", "What I can promise: a page that opens fast on a phone, with your hours, your prices and a button to call.", "Shall I show you a sample?"], "They want a promise nobody can keep. Say what you control."),
    ("redo", r"\b(?:hate|don'?t like|do not like|not what i|start over|disappointed|looks? (?:bad|cheap|wrong|terrible|awful))\b", ["Thank you for saying it straight.", "Tell me the one thing that bothers you most, and send me one page you like.", "I change that first and show you before I touch the rest."], "Do not defend it and do not start over yet. Get one clear thing first."),
    ("fix", r"(?:can'?t|cannot|could not|couldn'?t|won'?t) (?:log ?in|open|load|see|find|get (?:in|on))|\b(?:is|it'?s) (?:down|broken|not working|offline)|\bnot working\b|\berror\b|stopped working", ["Thanks for telling me, I am looking at it.", "Which page is it, and are you on a phone or a computer?", "I write back by [time], fixed or not."], "Something is broken. Answer fast, ask one thing, name a time."),
    ("haggle", r"(?:do (?:it|that|this)|\btake|go|settle|only (?:have|got|pay|spend)|\bbudget (?:is|of)|\boffer(?:ing)?)\b.{0,24}?\$? ?\d{2,4}\b", ["Thank you for being open about it.", "I can work with a smaller number if the site is smaller too: one page with what you do, your hours and a button to call.", "Is one page enough to start with?"], "They name their own number. Do not just say yes: take pages out, not dollars."),
    ("dear", r"(?:too|so|very|pretty|kind of|bit) (?:expensive|much|high|pricey)|can(?:'?t|not) afford|over (?:my|our) budget", ["I understand.", "What were you hoping to spend?", "I can make it smaller, one page to start with, or there is a plan with nothing up front: {plan}."], "Too much means: too much for what they see. Ask for their number, then take pages out, not dollars."),
    ("price", r"expensive|too much|pric(?:e|ey|ing)|how much|\bcost|\bbudget|cheaper|discount|afford|\brates?\b|\bcharge\b", ["Good question.", "{price}", "If that is too much at once, there is also a plan with nothing up front: {plan}.", "Shall I send you what is included?"], "They ask about the price, so the price comes first, plainly."),
    ("extra", r"\bdo you (?:also |even )?(?:do|make|offer|design|handle)\b(?!.*\b(?:web|sites?|host|pages?|updates?|changes?)\w*)|can you also|\b(?:logos?|seo|ads|social media|photos)\b.*\?", ["Websites are what I do well, so I would rather not promise the other thing.", "I can put it on the page once you have it, and tell you exactly what I need for that.", "Shall we start with the page?"], "They ask for something outside your offer. A clear no to that part keeps their trust."),
    ("talk", r"when can we (?:talk|speak|meet|call)|(?:can|could) (?:we|i|you) (?:call|talk|speak|hop on)|\bcall me\b|give me a (?:call|ring)", ["Gladly.", "Does [day] at [time] work for you? Ten minutes is enough.", "If writing is easier for you, that works too."], "They want to talk, and that is the best sign there is. Offer one time, not a list. You only call because they asked."),
    ("have", r"already have|have (?:a |someone|somebody)|\bmy (?:nephew|cousin|friend|son|daughter)\b.*(?:site|does)|happy with", ["Good to hear.", "When you have a minute, open it on your phone and try to call yourself from it.", "If anything is slow or hard to find, tell me and I will say how I would fix it."], "They have one already. No argument, one useful thing."),
    ("later", r"\blater\b|think about|\bbusy\b|not (?:right )?now|next (?:week|month|year)|get back to you|let you know", ["No rush at all.", "When should I check back with you?"], "They want time. Give it, and get a day."),
    ("when", r"how long|\bwhen (?:can|could|would|will)\b|how (?:soon|fast)|turn ?around|deadline", ["A starter site is live within {days} days, counted from your first payment and your texts and photos.", "When do you need it?"], "They ask how long it takes."),
    ("who", r"who (?:is|are) (?:this|you)|how did you (?:get|find)|where did you get", ["Fair question.", "I build websites for small businesses, and I found you by looking at your page.", "If you would rather not hear from me, say so and I will not write again."], "They want to know who you are. Say it straight."),
    ("proof", r"example|portfolio|work you|show me|references?|\bpast (?:work|clients?)\b|samples?|who else", ["I am just starting, so I have no client work to show yet.", "I can build a sample of your own home page first, and you decide after you have seen it."], "They want proof. You have no client yet, so the honest answer is a sample."),
    ("glad", r"\b(?:love (?:it|this)|looks? (?:great|good|amazing|awesome)|perfect|thank(?:s| you) so much|great (?:job|work))\b", ["That makes me happy to read.", "If you have a minute: could you write me two sentences about how it went? I would like to show them to the next client.", "And tell me any time something should change."], "They are happy. This is the moment to ask for two honest sentences."),
    ("yes", r"\bsounds good\b|\binterested\b|\byes\b|let'?s (?:do|go|talk)|\bsend (?:me|it|over|more)\b|tell me more|\bcall me\b|go ahead", ["Great.", "To start I need three things: your logo, a few photos, and the services you want on the page.", "Which one can you send me first?"], "They are open to it. Ask for one small thing now."),
    ("late", r"\blate\b|where is|still waiting|\bupdate\b|status|ready yet|heard (?:back|from you)", ["You are right to ask.", "Here is where it stands: [one line, true today].", "You will have it by [day]."], "They wait for something. Say where it stands and name a day."))
def answer(message, facts, who="", me=""):
    """-> (why this answer, a draft)"""
    _, _, L, why = next((a for a in ANSWERS if re.search(a[1], message, re.I)), ("", "", ["Thank you for your message.", "[Your answer in one line.]", "Does that work for you?"], "I do not see one clear question in it, so the middle line is yours."))
    return why, new("text", who, [{"t": x.format(**facts), "is": ""} for x in L], me)
