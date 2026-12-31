"""Never contact them again (owner 2026-12-31, lane CLOSER). Takes the name, the email address, the website or the number of anybody, known here or not, at once; nothing that comes later is stronger.

    stop     "never contact Copper Kettle Diner", "put 410-555-0177 on the do not contact list", "don't ever email info@shop.example again"
    show     "who is on my do not contact list"
    gate     "write the first email for Copper Kettle Diner", "call Copper Kettle": refused before any other part of JARVIS reads the sentence
    lift     "take Copper Kettle Diner off the never-contact list": only his own entry, and only after one more yes

Kept in store.meta("earn.never"); addresses, websites and numbers also go to the agency's list (agency/os/leads.py), which every email checks."""
import datetime as dt, re, time
from . import store

MAIL = r"[^\s,;<>()]+@[^\s,;<>()]+\.[a-z]{2,}"
SITE = r"(?:https?://)?(?:www\.)?(?:[a-z0-9-]+\.)+(?:com|net|org|co|io|biz|us|shop|info|example|site|store|dev|app)(?:/\S*)?"
TEL = r"\+?1?[ .(-]*\d{3}[ .)-]*\d{3}[ .-]*\d{4}\b|\b\d{3}[ .-]?\d{4}\b"
TO = r"(?:contact|call|phone|ring|e-?mail|mail|write(?: to)?|text|message|dm|visit|pitch|bother|reach out to|get in touch with|follow up with|approach|contacting|calling|phoning|e-?mailing|writing(?: to)?|texting|messaging|visiting|pitching|bothering)"
LIST = r"(?:(?:do|don'?t)[- ]?not[- ]?(?:contact|call|e-?mail)|don'?t[- ](?:contact|call|e-?mail)|never[- ](?:contact|call|e-?mail)(?:[- ]again)?|no[- ](?:contact|call)|dnc|stop|block(?:ed)?|black)[- ]?list"
AGAIN = r"(?: (?:ever )?again| any ?more| ever)"
NEVER = [re.compile(x, re.I) for x in (
    rf"^(?:never(?: ever)?|(?:don'?t|do not) (?:you )?ever|i never want (?:you )?to|we (?:must |should )?never|make sure (?:we |you |i )?never(?: to)?) {TO} (?P<who>.+?)(?:{AGAIN})?$",
    rf"^(?:don'?t|do not|stop|please stop|no more) {TO} (?P<who>.+?)(?P<again>{AGAIN})?$",
    rf"^(?:put|add|place|get|write) (?P<who>.+?) (?:on|to|onto|in|into) (?:the |my |our |your |a )?{LIST}$",
    rf"^(?:blacklist|black list) (?P<who>.+)$", rf"^(?:mark|flag|set) (?P<who>.+?) (?:as )?(?:do not contact|never contact|don'?t contact|do not call|off limits)$", r"^(?P<who>.+?) (?:is|are) off limits(?: for good)?$",
    rf"^(?P<who>(?!(?:i|we|my|his|her|their|he|she|they|it|the owner|who|what|when|if)\b).+?) (?:said|says|told (?:me|us)|asked (?:me|us)|wants (?:me|us)|wrote)(?: that)?(?: (?:me|us))?(?: to)? (?:never(?: to)?|not to|don'?t|do not|stop) (?:ever )?{TO} (?:them|him|her|me|us)(?:{AGAIN})?$")]
SHOW = re.compile(rf"^(?:who(?:'s| is| do we have)?|what(?:'s| is)|show(?: me)?|read(?: me)?|list|open)(?: everybody| everyone| all)?(?: on)?(?: the| my| our)? {LIST}$|^who (?:can'?t (?:we|i)|(?:must|may|should|can|do) (?:we|i) (?:never|not)) {TO}(?: again)?$", re.I)
LIFT = re.compile(rf"^(?:take|remove|get|strike|delete) (?P<who>.+?) (?:off|from|out of) (?:the |my |our )?{LIST}$|^(?:i|we) (?:can|may) {TO} (?P<w2>.+?) again$", re.I)
ASK = re.compile(rf"^(?:(?:can|could|will|would) you |please |now |ok(?:ay)? |and |let'?s |help me |i (?:want|need|would like) (?:you )?to |remind me to |add (?:a )?(?:task|reminder)(?: to)?:? )*(?:write|draft|make|prepare|create|send|shoot|e-?mail|mail|text|message|dm|call|ring|phone|contact|pitch|invite|visit|follow|reach out|get in touch|build|design|start|schedule|book|reply|answer)\b", re.I)
WHOLE = re.compile(r"^(?:me|us|it|this|that|these|those|you|him|her|them|they|anyone|anybody|someone|somebody|people|everyone|everybody|nobody|strangers|jarvis|claude|(?:my |the )?(?:mom|mum|dad|wife|husband|boss|friends?|family))$", re.I)
LATER = re.compile(r"\b(?:until|till|before|after|today|tonight|tomorrow|now|yet|right now|this (?:week|morning|afternoon|evening)|next week|(?:mon|tues|wednes|thurs|fri|satur|sun)days?|while|when|if|unless|because|so (?:late|early|often)|at (?:night|\d))\b", re.I)

THING = re.compile(r"^(?:(?:the|my|our|his|her|their|your) )?(?:invoices?|e-?mails?|mails?|posts?|pages?|sites?|web ?sites?|proposals?|quotes?|agreements?|contracts?|letters?|texts?|messages?|notes?|lists?|code|tasks?|numbers?|people|clients?|customers?|shops?|businesses|leads?|owners?|cash|money|reports?|plans?|drafts?)\b", re.I)
ORDER = re.compile(r"^(?:don'?t|do not|never|stop|no|yes|what|who|when|where|why|how|is|are|can|could|will|would|show|open|play|add|build|make|write|remind|set|tell|i|the weather)\b", re.I)
FREE = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com", "aol.com", "live.com", "msn.com", "me.com", "comcast.net", "verizon.net", "proton.me", "protonmail.com"}

flat = lambda s: " ".join(re.sub(r"[^a-z0-9& ]+", " ", re.sub(r"['’]", "", str(s or "").lower())).split())
short = lambda s: re.sub(r"^the | (?:llc|inc|co|ltd|corp)$", "", flat(s))
def tel(s): d = re.sub(r"\D", "", str(s or "")); d = d[1:] if len(d) == 11 and d[0] == "1" else d; return d if len(d) in (7, 10) else ""
def host(s): return re.sub(r"^(?:https?://)?(?:www\.)?", "", str(s or "").strip().lower()).split("/")[0]
def log(): L = store.meta("earn.never") or []; return L if isinstance(L, list) else []


def parts(who):
    """'Copper Kettle, 410-555-0177' -> (the name, its addresses, websites, numbers)"""
    s = str(who); M = [m.lower().rstrip(".") for m in re.findall(MAIL, s, re.I)]; s = re.sub(MAIL, " ", s, flags=re.I); S = [host(m[0]) for m in re.finditer(SITE, s, re.I)]; s = re.sub(SITE, " ", s, flags=re.I); T = [tel(m[0]) for m in re.finditer(TEL, s)]; s = re.sub(TEL, " ", s)
    s = re.sub(r"\b(?:at|on|with|and|or|the (?:number|address|website|site|email)|number|phone|email|address)\s*$|^\s*(?:the )?(?:number|address|website|email|phone(?: number)?|people (?:at|from)|(?:business|shop|company|place)(?: called| named)?)\s+", "", " ".join(s.split()).strip(" ,;:.()\"'"), flags=re.I).strip(" ,;:.()\"'")
    return s, M, S, [t for t in T if t]


def said(name="", site="", phone="", email=""):
    """'' or why his own list forbids it"""
    n, h, p, e = short(name), host(site), tel(phone), str(email or "").strip().lower()
    for x in log():
        a = short(x.get("name")); same = a and n and (a == n or len(a.split()) > 1 and n.startswith(a + " ") or len(n.split()) > 1 and a.startswith(n + " "))
        if same or e and (e in x["mail"] or e.split("@")[-1] in x["site"]) or h and h in x["site"] or p and any(p.endswith(t[-7:]) if min(len(t), len(p)) == 7 else p == t for t in x["tel"]):
            return f"You said never to contact {label(x)} again, on {dt.date.fromisoformat(x['day']):%B} {dt.date.fromisoformat(x['day']).day}."
    return ""
def pretty(d): return f"{d[:3]}-{d[3:6]}-{d[6:]}" if len(d) == 10 else f"{d[:3]}-{d[3:]}"
def ways(x): return [*x["mail"], *[s for s in x["site"] if not any(m.endswith("@" + s) for m in x["mail"])], *map(pretty, x["tel"])]
def label(x): return x.get("name") or ", ".join(ways(x))


def named(t):
    """the entry of his list this sentence talks about, or None: a name as whole words, an address, a site or a number"""
    f = f" {flat(t)} "; _, M, S, T = parts(t)
    for x in log():
        a = short(x.get("name"))
        if a and f" {a} " in f or a and f" {a}s " in f or set(M) & set(x["mail"]) or any(m.split("@")[-1] in x["site"] for m in M) or set(S) & set(x["site"]) or any(said(phone=p) for p in T): return x
        w = a.split()
        if len(w) > 2 and f" {' '.join(w[:-1])} " in f: return x                                                          # "call Copper Kettle" for Copper Kettle Diner
    return None


def add(who):
    """on the list now -> (entry, waiting emails stopped)"""
    name, M, S, T = parts(who); S = [*S, *[d for m in M if (d := m.split("@")[-1]) not in FREE]]; n = 0;          # another address at the same shop is the same shop
    L = log(); old = next((x for x in L if name and short(x.get("name")) == short(name) or not name and (set(M) & set(x["mail"]) or set(T) & set(x["tel"]) or set(S) & set(x["site"]))), None)
    x = old or {"name": name, "mail": [], "site": [], "tel": [], "day": dt.date.today().isoformat(), "at": time.time()}
    for k, v in (("mail", M), ("site", S), ("tel", T)): x[k] = sorted({*x[k], *v})
    store.meta("earn.never", [x, *[y for y in L if y is not old]])                                                        # first, so a fault further down never loses it
    try:
        from agency.os import leads as A, mail as mails
        for w in (*x["mail"], *x["site"], *[t for t in x["tel"] if len(t) == 10]): A.suppress(w, "You said never again.")
        for l in store.find("lead", scope="real", limit=100000) if name else []:
            if said(l.get("name")): n += mails.opt_out(l["id"], "You said never again.")
        [mails.check(d) for d in mails.drafts("real")]
    except Exception as e: store.log("jarvis", f"never-contact: the agency part did not finish: {type(e).__name__}", level="warn")
    from . import earn_shops as shops
    if name and (y := shops.find(name)): shops.save([{**z, "state": "never", "next": "", "day": x["day"]} if z["name"] == y["name"] else z for z in shops.log()])
    return x, n


def plan(t):
    """-> (how, what) or None. No side effect"""
    if SHOW.match(t): return "show", None
    if m := LIFT.match(t): return ("lift", x) if (x := named(m["who"] or m["w2"])) else ("unknown", m["who"] or m["w2"])  if m["who"] else None
    for i, r in enumerate(NEVER):
        if not (m := r.match(t)): continue
        who = re.sub(r"^(?:to )", "", m["who"]).strip(" ,.\"'"); name, M, S, T = parts(who); strong = i != 1 or bool(m["again"])
        if len(who) > 120 or not (name or M or S or T) or LATER.search(who): return None
        if re.fullmatch(r"them|him|her|they|this (?:one|shop|business)|that (?:one|shop|business)", who, re.I): return ("last", None) if strong else None
        if name and THING.match(name) or WHOLE.match(name or "x") and name or i == 1 and not strong and not (M or S or T) and re.match(r"(?:my|a|an|any|the|it|me|about|back|for)\b", name, re.I) or re.match(r"(?:a|an|any|my|that|this|these|those|and|or) ", name, re.I) or len(name.split()) > 7: return None
        return "stop", who
    if ASK.match(t) and (x := named(t)) : return "gate", x
    return None
