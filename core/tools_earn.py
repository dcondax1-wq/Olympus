"""Work and money, together with him (owner 2026-12-30: "everything you do needs to be about money and making me the best I can be"). No AI needed.

    a work block     "let's make some money tonight", "I have 45 minutes", "lock in": ONE thing from what is really open, why, the first small step, then done / stuck / next / stop
    true money       "how do I make 500 this week", "find me remote work", "what can you do while I sleep": WAYS below, each with its link, what it needs, what it pays, when the first dollar comes, and what is ruled out
    the agency       the next step to a first client, a price, a proposal from three answers, a reply to a message, a rehearsal (core/earn_play.py)
    words            a text, an email, a post, changed line by line (core/earn_words.py)
    honest coach     what got done, what slows him down, one change

plan(sentence) says which part a sentence belongs to and does nothing; work_say(sentence) does it. What we are talking about lives in meta "earn" on this device only.
JARVIS prepares, he presses: nothing here sends, signs up, applies, pays, posts or trades. A number is his own, from the price book, or stands in WAYS with its source."""
import datetime as dt, random, re, time
from . import brain, connections as C, context, earn_play as play, earn_shops as shops, earn_stop as never, earn_words as words, store, tools, tools_deal as D, tools_income as I, when as clock
from .tools import Refused, tool

T = {"type": "string", "maxLength": 4000}; AG, PLAN = "Agency", "Planning"; KEEP = 45 * 60; DAY = 86400
n_ = lambda n, w, p="": f"{n} {w if n == 1 else p or w + 's'}"; cap = words.cap; low = lambda s: s[:1].lower() + s[1:]; usd = lambda n: f"${n:,.0f}"
LEAD = r"(?:(?:ok(?:ay)?|so|well|hey|jarvis|and|now|please|yo|alright|hmm|but|then|actually|honestly|yeah|right|sir)[, ]+)*"
UM = re.compile(r"(?:^|[, ]+)(?:u+m+|u+h+|e+r+m*)\b,?(?= |$)", re.I)                    # what a voice puts between the words
def bare(t): t = re.sub(rf"^{LEAD}", "", " ".join(UM.sub(" ", str(t).replace("’", "'")).split()).strip(" .!?"), flags=re.I); return re.sub(r"^(text|email|e-mail) to (?=[A-Z])", r"write a \1 to ", t, flags=0) if t[:1] in "te" else t


# ------------------------------------------------------------------ what we are talking about
def state(): s = store.meta("earn") or {}; return s if isinstance(s, dict) else {}
def keep(**k): s = {**state(), **k, "at": time.time(), "away": False}; store.meta("earn", {a: b for a, b in s.items() if b is not None}); return s
def off():
    """he talked about something else: a bare "shorter" or "yes" is no longer mine; the block goes on"""
    s = state()
    if s.get("play"): s = done_playing(s)
    if not s.get("away"): store.meta("earn", {**s, "away": True})
def done_playing(s):
    """the customer has gone: nothing is said to him any more; "how did I do" and "again" still know who it was"""
    p = s["play"]; return {k: v for k, v in {**s, "play": None, "about": "played", "was_play": {k: p[k] for k in ("shop", "wants")}, "last_play": p}.items() if v is not None}
def in_role(S, text, t):
    """is this sentence for the customer? Not after ten quiet minutes, not when it is plainly for JARVIS, never when it is an order to trade"""
    if not S.get("play") or not fresh(S, 600) or t == OVER: return False
    if play.STOP.search(t): return True
    if brain.trade(text) and not re.search(r"web ?site|shop|page|customer", t, re.I): return False
    h = tools.match(t); return not play.aside(text, h[0] if h else "")
OVER = "practice over"                                                                                                   # the page says this when he starts a new talk (jarvis/work-block.js); nobody hears an answer
def fresh(s, most=KEEP): return time.time() - (s.get("at") or 0) < most
def out(say, detail="", **k):
    """read = these words are meant for the ear as they are (core/aloud.py leaves them alone)"""
    return {"say": say, **({"detail": detail, "aloud": True} if detail and detail != say else {}), "read": True, **k}


# ------------------------------------------------------------------ money that is true. src = where the number comes from; day = when it was read
#  id, name, link, needs, pays, first dollar, start = minutes until he can begin, calls = "" | "voice" (his voice, nobody on the line), claude = may Claude do part of it, catch, src
WAYS = (
    dict(id="studies", name="Paid studies on Prolific", href="https://www.prolific.com/participants", needs="an account with an ID check and a PayPal, 10 minutes; there can be a waiting list", pays="at least $8 an hour, the platform's own floor", first="a few days once you are in: you can cash out from $6, and the first four cash-outs take 72 hours", start=10, calls="", claude=False, catch="Only the studies you fit, so it is pocket money, not 500. Your own answers only: Claude may not do them", src="Prolific's help pages, Dec 31"),
    dict(id="tests", name="Website tests on UserTesting", href="https://www.usertesting.com/get-paid-to-test", needs="a computer or phone and a quiet room: you talk out loud while you click, nobody is on the line for the usual ones", pays="shown on each test before you start; it differs", first="14 days after a test, by PayPal", start=20, calls="voice", claude=False, catch="Nobody can promise how many tests you get", src="UserTesting's help pages, Dec 31"),
    dict(id="training", name="AI training tasks on DataAnnotation", href="https://www.dataannotation.tech", needs="one entry test, one try, so take it rested", pays="about $15 to $25 an hour for general tasks, as reported", first="not known until you pass; work comes and goes", start=60, calls="", claude=False, catch="AI answers are banned there. Your own work only", src="my research from Nov 17"),
    dict(id="gig", name="One small gig on Fiverr", href="https://www.fiverr.com/start_selling", needs="an account in your own name and one gig page; I have the words ready", pays="what you ask: my list starts a one-page site at $120; Fiverr is reported to keep 20%", first="14 days after an order is finished, and the first order can take weeks", start=45, calls="", claude=True, catch="Crowded, and no reviews yet. The first five orders are the hard part", src="the gig pack and Fiverr's help pages"),
    dict(id="bids", name="Testing websites for clients on Upwork", href="https://www.upwork.com/freelance-jobs/website-testing/", needs="a free account and about 15 bids, around $30 in all", pays="my estimate: nothing in the first 30 days, about $200 by day 60, a bit under an even chance of a first job", first="about 40 days", start=60, calls="", claude=True, catch="It costs money first. Stop after 15 bids if nobody hires you", src="my research from Dec 29"),
    dict(id="sell", name="Sell things you own, by mail", href="https://www.ebay.com/sl/sell", needs="two or three things you do not use, photos, a box", pays="what they bring; my guess was about $150 in a month", first="often within a week or two", start=20, calls="", claude=True, catch="Works once. It is the fastest, not the biggest", src="my estimate from Dec 28"),
    dict(id="agency", name="One website client for the agency", href="", needs="ten good first emails to real businesses, sent by you", pays="", first="half at the start, the day they say yes", start=15, calls="", claude=True, catch="Nobody can say when the first yes comes", src="your price book"))
OUT = (("driving, shifts, stock counting, help at homes", "in person, and you said remote only"), ("phone sales and call centers", "you do not dial strangers"), ("survey apps that pay in points", "$1 to $3 an hour"), ("anything that wants a fee or a deposit first", "that is the scam"),
       ("another evaluation or a trade", "the strategies are off, and nobody can plan on that money"), ("a loan", "it has to be paid back whether the week goes well or not"), ("bank sign-up offers", "real, but the money comes after one to three months, not this week"))
def book(): b = D.book(); s = D.price("starter"); a, z = D.halves("starter"); return dict(setup=s["setup"], month=s["monthly"], pages=s["pages"], days=s["days"], half=a, rest=z, free=b["no_upfront"], care=b["care_plan"], rounds=b["revision_rounds"])
def ways(ids=None):
    B = book(); L = [{**w, "pays": w["pays"] or f"{usd(B['half'])} at the start of a {usd(B['setup'])} site"} for w in WAYS]; return [next(w for w in L if w["id"] == i) for i in ids] if ids else L
def link(w): return {"title": w["name"], "url": w["href"]}
def line(w): return f"{w['name']}. Pays {w['pays']}. First money: {w['first']}. Needs {w['needs']}. {w['catch']}. (From {w['src']}.)"
def listing(L, head, tail="", **more):
    keep(about="list", list=[{"t": x["t"], "more": x.get("more", ""), "do": x.get("do", ""), "id": x.get("id", ""), "easy": x.get("easy", 50), "why": x.get("why", "")} for x in L], pick=None)
    say = head + " " + " ".join(f"{('One', 'Two', 'Three', 'Four', 'Five')[i]}: {x['t'].rstrip('.')}." for i, x in enumerate(L[:3])) + (f" {tail}" if tail else "")
    return out(say, head + "\n" + "\n".join(f"{i}. {x['t'].rstrip('.')}." + (f" {x['more']}" if x.get("full", True) and x.get("more") else "") for i, x in enumerate(L, 1)) + (f"\n{tail}" if tail else ""), **more)
def site(w): return "eBay" if w["id"] == "sell" else w["name"].split(" on ")[-1]
def item(w): return {"id": w["id"], "t": w["name"], "more": f"Pays {w['pays']}. First money: {w['first']}. Needs {w['needs']}. {w['catch']}.", "do": "photograph two things you own and list them for sale, by mail" if w["id"] == "sell" else f"open {site(w)} and finish the sign-up", "easy": w["start"], "why": "one yes is worth more than all the small work together" if w["id"] == "agency" else f"you can begin in {w['start']} minutes. What it pays: {w['pays']}"}


def money(amount=0, days=7):
    B = book(); N = int(amount or 0); by = "today" if days <= 1 else "this week" if days <= 7 else "this month"
    if N and N <= 60 and days > 1: head = f"{usd(N)} {by} is possible, not sure." ; L = ["sell", "studies", "tests"]
    else: head = f"Straight: I see no sure {usd(N) if N else 'money'} {by} from home, and anyone who promises it is selling something." if N else "From home, honestly ranked by how soon the first dollar comes."; L = ["sell", "agency", "studies"]
    me = f"In your place I would list two things you own tonight, then put every free hour into one website client: {usd(B['half'])} at the start" + (f", so one yes covers the {usd(N)}" if N and N <= B["half"] else "") + ". Nobody has been asked yet, so I give no odds."
    r = listing([item(w) for w in ways(L)], head, me, sources=[link(w) for w in ways(L) if w["href"]]); r["say"] = f"{head} {me} Want to start on the first email now?"; r["detail"] += "\nLeft out, and why: " + "; ".join(f"{a} ({b})" for a, b in OUT) + "."; keep(ask={"do": "block", "id": "client"}); r["follow"] = ["Yes, start", "What is ruled out?", "Which is easiest to start?"]; return r
def fastest():
    w = ways(["sell"])[0]; s = ways(["studies"])[0]; L = [item(w), item(s), item(ways(["agency"])[0])]; r = listing(L, "Fastest from home, in this order.", "", sources=[link(w), link(s)]); r["say"] = f"Selling something you own, by mail: {w['first']}. It works once. After that paid studies, small but real. The biggest is a website client, and that one has no date."; r["detail"] = r["say"] + "\n" + "\n".join(f"{i}. {x['t']}. {x['more']}" for i, x in enumerate(L, 1)); return r
def ruled_out(): return out("Ruled out: " + "; ".join(f"{a}, {b}" for a, b in OUT[:3]) + ". There are four more on the screen.", "Ruled out, and why:\n" + "\n".join(f"{i}. {cap(a)}: {b}." for i, (a, b) in enumerate(OUT, 1)))


BOARDS = [{"title": "We Work Remotely", "url": "https://weworkremotely.com/remote-jobs"}, {"title": "Himalayas", "url": "https://himalayas.app/jobs"}, {"title": "Remotive", "url": "https://remotive.com/remote-jobs"}]
def remote(n=3, look=True, calls=False):
    """real posts when some are saved or a source answers; otherwise doors that are always open, and it says so"""
    L = I.ranked(); tried = False
    if not L and look: tried = True; tools.call("income_search", {"max_calls": 12}, "jarvis"); L = I.ranked()
    if L:
        P = L[:max(3, n)]; r = listing([{"id": x["id"], "t": x["title"], "more": f"Pay {x['pay']}, from {x['payer'] or 'a client the post does not name'}. " + (f"Check first: {x['missing'][0]}." if x["missing"] else ""), "do": f"answer the post {x['title']}", "easy": 40, "why": "it stands first by pay for each hour of yours"} for x in P[:n]], f"{n_(len(P[:n]), 'open post')} I can show you.", "Say: write a proposal for the first one. You read the post and send it yourself.", sources=[{"title": x["title"][:60], "url": x["link"]} for x in P[:n]]); return r
    W = [w for w in ways(["studies", "tests", "training"]) if not (calls and w["calls"])]; W += ways(["gig"]) if len(W) < 3 else []
    return listing([item(w) for w in W[:n]], ("The job boards did not answer me just now, so no single posts. " if tried else "I have no single posts saved. ") + "These remote doors are open any night, no calls with strangers." + (" None of them needs your voice." if calls else ""), "The boards themselves are one tap away. You sign up and apply yourself.", sources=[*[link(w) for w in W[:n]], BOARDS[0]])


SLEEP = (("write five first emails for businesses on my agency list, each with one real fault from their own site, ready for me to read and send", "Five first emails to businesses, each about one real fault on their site. You read and send them over coffee"),
         ("write my Fiverr gig page for a one-page website, title, text, three prices and the questions to ask a buyer", "Your Fiverr gig page, finished: title, text, prices. You paste it"),
         ("search the remote job sources, keep the three best posts with proof of pay, and draft an answer to each", "Three checked remote posts with a draft answer each"))
def sleep_(t=""): return {**listing([{"t": t, "more": "", "do": f"have Claude {j}", "id": f"job:{i}", "easy": i} for i, (j, t) in enumerate(SLEEP)], "Nothing earns by itself overnight, and I will not pretend it does. But Claude can have work ready for you by morning." if re.search("money|earn|sleep", t, re.I) else "Three things Claude can have ready for you by morning.", "Say one, two or three and I hand it over."), "follow": ["The first one", "The second one", "The third one"]}


# ------------------------------------------------------------------ the agency: from no client to the first one
def profile(): m = store.meta("agency.profile") or {}; return m if isinstance(m, dict) else {}
def leads():
    try: return [l for l in store.find("lead", scope="real", limit=3000) if l.get("stage") != "rejected"]
    except Exception: return []
def asked(): return [d for d in store.find("draft", scope="real", limit=2000) if d.get("sent") and re.search("mail|message", str(d.get("type") or ""))]
def clients(): return [p for p in store.find("payment", scope="real", limit=500) if p.get("client")] or store.find("agreement", scope="real", limit=50)
def next_client():
    n = (store.meta("earn.log") or {}).get("asked", 0) + len(asked()); B = book()
    if clients(): return "You have a client on file. The next one comes easiest from the first: ask them who else needs a site.", "ask your client who else needs a website", "refer"
    if n < 1: return f"The next step is the first email. Nobody has been asked yet, and that is the whole reason there is no client. One business, one real fault on their page, five lines. A yes is {usd(B['half'])} at the start.", "write the first email to one business", "client"
    if n < 10: return f"{n_(n, 'business has', 'businesses have')} been asked. Ten is the first number that tells you anything, so the next step is {n_(10 - n, 'more email')}.", f"send {10 - n} more first emails", "client"
    return f"{n} have been asked. Now follow up once with everyone who did not answer after three days, then change one thing in the first line.", "follow up with everyone who did not answer", "follow"
def agency_next(who=False):
    say, do, _ = next_client()
    if who: say = "The first shop on your lead list, hot ones first: those have a bad site or none, so your email has a real reason. Open Leads, take one, find one true fault. Nobody on it has been asked yet." if not asked() else "The next shop on your lead list that has not heard from you, hot ones first."
    keep(about="list", list=[{"t": do, "more": say, "do": do, "id": "client", "easy": 15, "why": "without an ask there is no client"}], ask={"do": "block", "id": "client"}); return out(f"{say} Shall we do it now? It takes about 15 minutes.", follow=["Yes, now", "Remind me tomorrow at 10"])
IDEAS3 = ({"t": "Somebody you already know who runs a business, or knows one", "more": "One text tonight: \"I build websites now. Who do you know with a bad one?\" It costs nothing, and people answer people they know.", "do": "text one person who knows a business owner", "easy": 5, "why": "it is one text to somebody who already trusts you"},
          {"t": "Ten first emails to businesses with one real fault on their page", "more": "Five lines each: what you saw, what it costs them, one question. No calls. I write them, you send them.", "do": "write the first of ten emails to a business", "easy": 15, "why": "it is the only one that can be repeated every week"},
          {"t": "One sample home page for a shop you like, shown before you ask for money", "more": "You have no client work to show yet, so a sample is the honest proof. Send the picture, ask if they want it.", "do": "pick one shop and build its sample home page", "easy": 90, "why": "it is the proof you are missing"})
def ideas(n=3): return listing([dict(x) for x in IDEAS3[:n]], "Three that need no calls and no money.", "I would start with the first.")


def charge(low_=False):
    B = book(); f = B["free"]; s = f"{usd(B['setup'])} once and {usd(B['month'])} a month for hosting and small changes. That is your starter site: up to {B['pages']} pages, live in {B['days']} days, {usd(B['half'])} to start and {usd(B['rest'])} when it is live. Or {usd(f['monthly'])} a month for {f['months']} months with nothing up front."
    keep(about="topic", topic="price"); return out(s, follow=["Is that too cheap?", "What if they say it is too much?"])
def cheap(high=False): B = book(); keep(about="topic", topic="price"); return out(f"No. {usd(B['setup'])} is a fair price: when I looked in November, freelancers asked $500 to $1,500 for a single page, and yours has up to {B['pages']}. " + ("If somebody says it is too much, take something out before you take money off." if not high else "It only feels high because nobody has paid it yet. If somebody says no to the price, take pages out, not dollars.") + " Raise it after your third client, not before the first.")
STEPS = ("name", "need", "price"); ASKS = {"name": "Three quick questions. Who is it for?", "need": "What do they need most from the site?", "price": "Your starter price, or another one, and by when do they need it?"}
def proposal(who="", need="", price="", by="", scope=None, half=True, old=None):
    """a one-page proposal; what nobody told me stands in brackets"""
    B = book(); p = {"who": who or (old or {}).get("who", ""), "need": need or (old or {}).get("need", ""), "price": price or (old or {}).get("price", 0) or B["setup"], "own": bool(price) or (old or {}).get("own", False), "by": by or (old or {}).get("by", ""), "half": half, "cut": list((old or {}).get("cut", [])), "extra": list((old or {}).get("extra", []))}; return p
def sections(p):
    B = book(); w = p["who"] or "[business]"; monthly = "" if p["own"] and p["price"] < B["setup"] else f" Then {usd(B['month'])} a month for hosting and small changes."
    L = [("What you need", f"{cap(p['need'])}." if p["need"] else f"A site that answers what a customer of {the(w)} wants to know, and makes it easy to call or order."), ("What you get", f"Up to {B['pages']} pages that work on a phone: home, what you offer, about you, reviews you already have, contact."), ("What I need from you", "Your logo, a few photos, and your opening hours and services."),
         ("Price", (f"{usd(p['price'])}: {usd(p['price'] / 2)} up front and {usd(p['price'] / 2)} when it is live." if p["half"] else f"{usd(p['price'])}, due when it is live.") + monthly), ("Time", f"Ready by {p['by']}." if p["by"] else f"Live {B['days']} days after the first payment and your material."), ("Changes", f"{n_(B['rounds'], 'round')} of changes are in the price."), *[("Also", x) for x in p["extra"]], ("Next step", "Answer yes and I send the agreement and the first invoice.")]
    return [(a, b) for a, b in L if a not in p["cut"]]
def the(w): return w if not w or re.match(r"(?:the|a|an|your|my)\b|[A-Z]", w) else f"the {w}"
def proposal_text(p): return f"Website for {the(p['who']) or '[business]'}\n\n" + "\n\n".join(f"{a}\n{b}" for a, b in sections(p))
def give_proposal(p, say=""):
    t = proposal_text(p); d = store.put("draft", {"type": "proposal", "title": f"Proposal: website for {p['who'] or 'a business'}", "text": t, "body": t, "status": "draft", "sent": False}, **({"id": p["id"]} if p.get("id") and store.get(p["id"]) else {}), by="jarvis"); p["id"] = d["id"]; keep(about="proposal", proposal=p, ask=None)
    return out(say or f"The proposal for {the(p['who']) or 'them'} is ready: {usd(p['price'])}" + (", half up front" if p["half"] else "") + ". Not sent. Read it, change what you like, then send it yourself.", f"{say or 'Draft. Not sent.'}\n\n{t}", copy=t, apps=words_link("email", t, f"Website for {p['who']}" if p["who"] else "Website"), follow=["Shorter time", "Make the price 1200", "Read it to me"][1:])
def proposal_change(p, t):
    """-> an answer, or None"""
    B = book(); p = {**p}; t = f"price {t}" if re.match(r"\$?\d", t) else t
    if m := re.search(r"\b(?:price|it|cost|total)\b.{0,12}?\$?(\d[\d,.]*)( ?k\b| thousand)?|\$(\d[\d,]*)", t, re.I):
        n = float((m[1] or m[3]).replace(",", "").rstrip(".")) * (1000 if m[2] else 1)
        if n >= 20: p.update(price=n, own=True); half = re.search(r"half|50 ?%", t, re.I); p["half"] = bool(half) or p["half"]; return give_proposal(p, f"Changed: {usd(n)}" + (f", {usd(n / 2)} up front and {usd(n / 2)} when it is live" if p["half"] else "") + "." + (f" That is under your own price of {usd(B['setup'])}, so I took the monthly part out too." if n < B["setup"] else ""))
    if re.search(r"half (?:up ?front|now|first|at the start)", t, re.I): p["half"] = True; return give_proposal(p, "Half up front it is.")
    if re.search(r"\b(?:all|everything|nothing) (?:at the end|up ?front|when)", t, re.I): p["half"] = False; return give_proposal(p, "Changed: all of it when the site is live. I would keep half up front: it shows they mean it.")
    if m := re.match(r"(?:take out|remove|delete|cut|drop|leave out|without)(?: the)?(?: (?:part|line|section|bit))?(?: (?:about|on|with))?(?: the| my)? (.+?)(?: part| line| section)?$", t, re.I):
        w = m[1].lower(); S = sections(p); hit = [a for a, b in S if w.rstrip("s") in a.lower()]
        if hit: p["cut"] += hit; return give_proposal(p, f"Out: {hit[0].lower()}.")
        if w == "logo": p["cut"].append("What I need from you"); p["extra"].append("From you I need a few photos, your opening hours and your services."); return give_proposal(p, "The logo is out of it.")
        x = [e for e in p["extra"] if w in e.lower()]
        if x: p["extra"] = [e for e in p["extra"] if e not in x]; return give_proposal(p, "That is out.")
        return out(f"There is nothing about {w} in the proposal, so nothing to take out.")
    if m := re.match(r"(?:add|put in|mention|include)(?: that)? (.+)$", t, re.I): x = words.body("that " + m[1]); p["extra"] += [l["t"] for l in x or [] if not l["is"]]; return give_proposal(p, "Added.")
    if m := re.match(r"(?:make it |it'?s |they need it |needed |have it )?(?:ready |done )?(?:by|before|until) (.+)$", t, re.I): p["by"] = m[1]; return give_proposal(p, f"Ready by {m[1]}. Only promise that if your week has the hours.")
    if m := re.match(r"(?:it'?s for|make it for|the name is|for) (.+)$", t, re.I): p["who"] = m[1]; return give_proposal(p, f"Now for {m[1]}.")
    return None


# ------------------------------------------------------------------ plain questions about the trade, each with a shorter form, an example and why. General knowledge, no numbers made up
TOPIC = {
    "hosting": (r"\bhosting\b", "Hosting is renting a small piece of land on the internet. Your website is the house on it. When somebody types your address, the land shows them the house. Stop paying the rent, and the house is gone from the street.", "Hosting is the computer that keeps a website switched on.", "A bakery's page has its photos and prices saved on a computer that never sleeps. That computer is the hosting.", "Yes. Every client's site needs it. In your price book it is part of the monthly plan, so they pay one amount and never think about it.", "because a page has to live on a computer that is always on, and yours is not"),
    "domain": (r"\bdomain\b|\bweb address\b", "A domain is the address people type, like a street number for a website. You rent it by the year. It should stand in the client's own name, so it stays theirs.", "The domain is the address, the site is the house.", "A florist could rent rosesbyanna and a dot com. If she changes the person who builds her site, she keeps the address.", "Yes, one for each client, in their name and paid by them.", "because it belongs to them, not to you"),
    "good_site": (r"(?:what|how).*\b(?:web ?site|page|site)\b.*\b(?:bring|get|win|make|customers?|sell|work)\b|\b(?:good|great) (?:small business )?web ?site\b", "Three things. It says in one line what they do and where. The phone number or booking button is at the top on a phone. And it has proof: real reviews and real photos. Fast loading comes next. Pretty comes last.", "Clear, easy to call, and real proof. In that order.", "A plumber's page: \"Leaks fixed the same day in Mapleton\", a big call button, five real reviews. That beats any animation.", "Yes, check those three on every client's page before you show it.", "because people decide in seconds, and most of them hold a phone"),
    "builder": (r"\b(?:builder|wix|squarespace|by hand|wordpress)\b", "By hand, with Claude, a simple site costs you no monthly fee, loads fast and is all yours, but you fix it yourself. A website builder is quicker to start and the client can edit it, but it costs every month and you can only do what it allows.", "By hand: free and yours. Builder: easy, but monthly.", "A one-page site for a barber: by hand it can sit on free hosting. On a builder the same page costs a fee every month.", "For a client who wants to edit every week, a builder. For everyone else, by hand.", "because it costs nothing each month, and the monthly plan stays your income"),
    "deposit": (r"\b(?:ask|request|bring up|mention|say)\b.*\bdeposit\b|half up ?front|ask .*\b(?:pay|money)\b.*(?:weird|awkward)", "Say it as how you work, not as a favor: \"I take half to start and half when your site is live. I send you the invoice for the first half today.\" Then stop talking. It protects both of you, and a real client expects it.", "\"Half to start, half when it is live.\" Then be quiet.", "\"I can start on Monday. I take half to start, so I send you that invoice today. Does the name of the shop go on it?\"", "Yes, on every job. Your price book says half up front.", "because a client who paid half answers your emails"),
    "price": (r"^$", "", "", "", "", "because the price has to pay for the hours and the changes after")}
#  plain money questions: id -> (sentence, answer, {follow-up pattern: answer}). No advice to trade, no invented rate; "ask somebody" where it belongs
CASH = {
    "needmoney": (r"i (?:really |just )?need (?:some |more )?(?:money|cash)(?: (?:fast|quick(?:ly)?|now|badly|asap))?|what(?:'s| is) the smartest (?:thing|move)(?: i can (?:do|make))?(?: (?:right )?now| tonight| today)?", "Two things, in this order. Tonight: photograph two things you own and list them, by mail, that is the soonest money. After that every free hour into one first email to a business, that is the biggest. Is it for a bill with a date? Then tell me the date and the sum, and we start there.", {}),
    "focus": (r"(?:should i |do i )?(?:focus on|do|choose|pick) (?:the )?(?:trading|agency)(?:,? or | and | vs )(?:the )?(?:trading|agency)(?: first)?.*|trading or (?:the )?agency.*", "The agency. Trading is off by your own decision, and the keep-alive holds the accounts without your evening. One client is money you can ask for; a trade is money you can only hope for. Look at trading again when the tests say so, not when a bill does.", {}),
    "tradeback": (r"when (?:will|does|do|is|are|can) (?:the )?(?:trading|strateg(?:y|ies)|the bot) .{0,24}(?:back|on|again|start|trade)\b.*", "When you say so. You wanted the strategies off past every date in the settings, so a date on the screen is a day to look again, not a start. Until then only the small keep-alive runs, and it does not earn anything. So plan this month without that money.", {}),
    "firstprice": (r"how (?:do|should|would) i price (?:my |the |a )?(?:first )?(?:web ?site|site|client|job|project)(?: .{0,20})?", "With your price book, not with a feeling: $1,500 for the starter, half first, then $79 a month. Say the number, then stop talking. If they flinch, take pages out or offer the plan with nothing up front: $149 a month for 12 months.", {}),
    "sayno": (r"how (?:do|should|can) i (?:say no to|turn down|reject|refuse) (?:a |the |my )?(?:client|customer|friend|project|job)(?: .{0,30})?", "Short, kind, without a long reason: \"Thank you for asking. I cannot take this on, and I would rather say it now than do it badly.\" A reason invites an argument. Say: write a text saying no to, and who.", {}),
    "payday": (r"i (?:just )?got paid(?: today)?[,. ]+(?:what (?:should|do|can) i do(?: with (?:it|the money))?|now what)|(?:how (?:should|do|can) i|help me) (?:split|divide|use|budget) my (?:paycheck|pay|salary)|what (?:should|do) i do with my (?:paycheck|pay)", "In this order. One: the bills that are due before the next paycheck, set aside today. Two: a small cushion, any sum that does not hurt, always the same. Three: debt with the highest interest. Then what is left is yours, without a bad feeling. Not from this money: a new evaluation or a course. Tell me your bills, and I put days on them.", {}),
    "myplace": (r"what would you do (?:in my place|if you were me|as me)(?: right now| tonight)?", "Tonight: one first email to one business, fifteen minutes, then sleep. It is the only thing on your side that can turn into money. Say lock in, and we do it together.", {}),
    "bigjob": (r"(?:(?:some(?:one|body)|a client|they|he|she) wants? (?:an? )?|how much (?:for|is|should i charge for) (?:an? )?|what (?:do|should) i charge for (?:an? )?)(?:online (?:shop|store)|web ?shop|app|booking (?:system|site)|\d+[- ]page (?:web ?)?site|big(?:ger)? (?:web ?)?site)(?:[,. ]+(?:how much|what do i (?:charge|say)|what now))?(?: .{0,16})?", "That is not in your price book, so do not name a number on the spot. Say: \"I send you a fixed price tomorrow.\" Then ask three things: how many pages or products, who fills them in, and what it must do besides showing. Your starter is 5 pages for $1,500, so start counting from there, and leave out what you have never built.", {}),
    "chargemore": (r"(?:can|could|should) i (?:charge|ask(?: for)?) \$? ?\d[\d,]*k?(?: dollars)?(?: for (?:a |one |the )?(?:web ?)?site)?", "You can ask what you like, the client decides. What makes a higher number fair is more in it: your price book has the 3D page at $2,500 for that. For the first client I would stay with the starter. A quick yes and a real page to show are worth more now than a bigger number.", {}),
    "shy": (r"(?:but )?i (?:don'?t|do not) (?:want to|like to|like) (?:e-?mail(?:ing)?|write to|writing to|contact(?:ing)?|bother(?:ing)?|sell(?:ing)? to) (?:people|strangers|businesses|anyone|anybody)|i(?:'?m| am) (?:nervous|scared|afraid|anxious) (?:about|of|to) (?:talk|email|writ|sell|ask|contact|call|client|reject)[\w ]{0,24}|i hate selling", "Fair. Then do not sell, tell them something useful: one thing on their page that does not work, and how to fix it. They can use it without you. That is an email you never have to be ashamed of. Two ways to make it easier: rehearse it here with me, or let Claude prepare five and you only read and send.", {r"(?:let'?s )?(?:rehearse|practice)(?: it)?": "Say: practice a call, you own a bakery. Or any other trade. I stay in the role until you say stop."}),
    "silence": (r"(?:what if|and if) (?:nobody|no one|they|he|she) (?:ever )?(?:answers?|replies|reply|writes? back|do(?:es)?n'?t (?:answer|reply))|(?:nobody|no one) (?:has )?(?:answered|replied|wrote back)(?: (?:my|to my|me|the) ?(?:e-?mails?|messages?)?)?|(?:the |my )?client is ghosting me|i(?:'m| am) being ghosted", "Silence is the normal answer, not a verdict. One follow-up after three or four days, short and with something new in it, then leave them alone. After thirty emails with nothing back, change one thing only: the first line or the trade. Shall I write the follow-up? Say: write a text to follow up on the website.", {}),
    "follow": (r"how (?:do|should|can) i follow up(?: with .{2,30})?|when (?:do|should) i follow up", "Once, three or four days later. Do not ask whether they saw it. Give them one new thing: a picture of how their page could look, or the fault in one sentence. End with a question they can answer with yes or no. After that you stop.", {}),
    "gotyes": (r"(?:some(?:one|body)|they|he|she|a client|the client) (?:just )?(?:said|says) yes[!, ]+(?:now what|what now|what do i do(?: now)?)|what (?:do|happens?|comes?)(?: i do)? after (?:a |the )?yes", "Good. In this order, today: thank them and ask for the logo, a few photos and the services. Send the agreement and the invoice for the first half. Start when it is paid, not before. Name the day the page goes live. Say: make an invoice for, and the name.", {}),
    "askclient": (r"what (?:do|should) i ask (?:the|a|my|them|new) ?(?:client|customer|owner)?(?: first)?", "Five things. What should a visitor do on the page: call, book or come by? Which three services bring you the most? What do people ask you on the phone every day? Which photos do you have? Who says yes to the finished page? The third one writes half the page for you.", {}),
    "refund": (r"(?:a |the |my )?client (?:wants|asks for|is asking for|demands) (?:a |their |his |her )?(?:refund|money back)(?: .{0,20})?", "Do not answer in the first hour. Then ask what is wrong, in one calm line, and offer to fix that one thing by a day. Read what your agreement says before you promise any money. If you want out of it, give back what you have not worked for, in writing, and end it politely.", {}),
    "free": (r"should i (?:work|do (?:it|one|a site|the first (?:one|site))) for (?:free|nothing|a (?:testimonial|review)|exposure)(?: first)?(?: .{0,20})?|(?:is it )?worth (?:it )?(?:to )?(?:work|working) for free", "No whole site for free. Show one thing for free: a picture of their home page, fixed. That proves enough. If you want the first one cheaper, give a reason and an end: a smaller site, and two honest sentences from them if they are happy. Free work gets treated like free work.", {}),
    "lower": (r"should i (?:lower|drop|cut|reduce) (?:my|the) prices?(?: .{0,20})?|am i too expensive", "Not before thirty people have heard it. Right now nobody said no to the price, because nobody was asked. If you must go lower, take pages out, not dollars. And there is the plan with nothing up front, for those who cannot pay half now.", {}),
    "standout": (r"(?:how (?:do|can|could) i stand out|what makes (?:my agency|me|us) (?:different|special|better)|who (?:is|are) my compet(?:ition|itors?))(?: .{0,24})?", "You are up against three things: a cheap builder they do themselves, a cousin, and doing nothing. The last one wins most often. What you have that they do not: you looked at their page and name one real fault, the price is on the table, and it is live in 7 days. Say those three, nothing else.", {}),
    "firstline": (r"what (?:do|should|can) i (?:write|put|say) (?:on|in|as|for) (?:the |my )?(?:first line|headline|top(?: line)?|title)(?: .{0,24})?|(?:give me |write )?(?:a )?headline(?: for (?:my|the) (?:home ?page|page|site|website))?", "Say what they get, for whom, and how fast: \"A website for your local business, live in 7 days.\" Under it the price, in full. A visitor decides in a few seconds, so no slogan.", {r"(?:that|it)(?:'s| is| sounds?)? (?:too )?(?:boring|plain|flat|dull)|(?:another|a different|give me another) one|something (?:else|better|catchier)": "Plain sells, because it is clear. If you want more life in it: \"Your customers look you up on a phone. Make it easy to call you.\" The price stays right under it.", r"(?:so )?which (?:one )?(?:is better|would you (?:take|pick))": "The first. It says what they get and when. The second one can stand further down."}),
    "pics": (r"(?:and )?what about (?:the )?(?:photos?|pictures?|images?)|(?:where do i get|which|what) (?:photos?|pictures?|images?)(?: .{0,30})?", "Your own phone is enough: your desk, your screen, you at work. No bought office with smiling people, everybody knows it, and no invented team. For a client's page: their own photos, taken by day, near a window.", {}),
    "wherehost": (r"where (?:do|should|can) i (?:host|put|publish) (?:it|my (?:web ?)?site|the (?:web ?)?site|my page)(?: .{0,16})?", "For your own small page a free host for simple pages is enough, as long as its terms allow a business. The one thing I would pay for is your own address, usually about $10 to $20 a year. A client's hosting is part of their monthly plan.", {r"(?:and )?how much (?:does|is|will|would) (?:that|it|this)(?: cost)?(?: me)?": "The address: usually $10 to $20 a year, and that is all you need to begin. You buy it yourself, I cannot."}),
    "short": (r"(?:i'?m |i am )(?:so |totally |really )?(?:broke|out of money|short(?: on (?:cash|money|rent|the rent))?(?: (?:by )?\$?\d+)?|behind on (?:rent|bills|my (?:rent|bills)))(?:[, ]+(?:what (?:do|should|can) i do|help(?: me)?))?|.{0,30}\b(?:rent|bill|payment) is due and i(?:'m| am) short.{0,12}|i can(?:'?t|not) (?:pay|make|afford) (?:my |the )?(?:rent|bills?)(?: this month)?", "First, write to them today, before it is due, and name a day and an amount you can keep. Most would rather have a date than silence. Then sell two things you own, by mail, tonight. Stay away from payday loans: the fee makes next month worse. In the US you can also call 211, it is free, and they know the help near you. Want me to write the message?", {}),
    "ai": (r"how (?:do|can|could) i (?:make|earn) money (?:with|using|from) (?:ai|claude|chat ?gpt|a\.?i\.?)(?: .{0,20})?", "Nobody pays for AI, they pay for a thing that is done. What you can sell with it: a small website, finished in days, because Claude does most of the building with you. That is your agency. Where AI is forbidden: paid studies and most training work, there it costs you the account.", {}),
    "audience": (r"(?:should i |what about |can i )?(?:start |starting |do |try |make money (?:with|on) |sell(?:ing)? )*(?:an? |my own |the )?(?:you ?tube(?: channel)?|tik ?tok|podcast|blog|newsletter|instagram page|(?:online )?course|e-?book)(?: .{0,20})?", "Not for money this year. It pays once many people listen, and that takes months or years without a dollar. A course needs a result you can show, and that comes after the first clients. Your free hours are few, so put them where one yes pays: a website client.", {}),
    "affiliate": (r"(?:should i |what about |can i |is )?(?:start |starting |do |try )?(?:affiliate marketing|drop ?shipping|print on demand|amazon fba|reselling courses)(?: (?:worth it|good|legit|.{0,20}))?", "I would leave it. You pay for ads or stock first, and the ones who earn for sure are those who sell the course about it. You already have something with no stock and no ad money: one website, sold to one business.", {}),
    "freelance": (r"(?:is )?freelanc(?:e|ing) (?:is )?(?:better|or|vs\.?|versus)(?: than| or)? (?:an? |the |my )?agency.*|(?:should i )?(?:freelance|agency) or (?:freelance|(?:an? )?agency)", "Right now it is the same thing: you, one client, one site. Call it whatever gets the yes. The difference comes later: a freelancer sells hours, an agency sells a fixed result and a monthly fee. Your price book already does the second, so keep that.", {}),
    "raise": (r"how (?:do|can|could) i (?:raise|increase|grow|double) my (?:income|pay|salary)|how (?:do|can) i (?:get|find) a better(?:[- ]pay(?:ing|ed))? job|how (?:do|can) i earn more(?: money)?", "Three doors, in this order. One: ask where you work, with one thing you did well and one number; it takes ten minutes. Two: remote posts that pay more than your hour now, I look and you apply. Three: the agency, slow at first and with no ceiling. Which one do we open?", {}),
    "notrade": (r"(?:what|which) (?:should|can|could) i trade\b.*|(?:how (?:do|can) i )?(?:make|earn) .{1,24}\b(?:by |from |with )?trading\b.*", "Nothing. The strategies are off, that was your decision, and I never tell you to take a trade. Money you need by a date cannot come from there. Ask me how to make it another way.", {}),
    "fake": (r"(?:can you )?(?:make|write|create|invent|get)(?: me| up)?(?: some| a few| \d+)? (?:fake |made[- ]up |invented )(?:reviews?|testimonials?|clients?|references?).*", "No. Invented reviews can bring a fine, and one that gets noticed costs you every client after it. The honest way is quick enough: do the first site, then ask for two sentences. I write that message for you.", {}),
    "worth": (r"(?:is|would) (?:the |my )?(?:web ?site |web )?agency (?:be )?(?:really |still |even )?(?:worth it|worth my time|a good idea|a waste of time).*", "Not proven yet, either way: nobody has been asked. Give it a fair test that costs no money: thirty first emails, ten a week. If nobody answers at all, change the offer or drop it. Before that, any answer from me is a guess.", {}),
    "quit": (r"(?:should|can) i quit (?:my |the )?(?:day )?job.*", "No, not now. The paycheck is what lets you try this without fear. Look at it again when the side money has paid your bills three months in a row and you hold three months of bills aside.", {}),
    "gigapp": (r"(?:should i|what about|can i) (?:do |try |sign up for |drive for |just do )?(?:door ?dash|uber(?: eats)?|lyft|instacart|deliver\w*|driving).*", "You ruled out anything in person, so I leave it off your list. It would pay quickly, that part is true. If you change your mind, say so and I look at it properly.", {}),
    "findbiz": (r"how (?:do|can|would) i find (?:businesses|shops|clients|companies|places|leads)(?: with (?:a )?(?:bad|old|no|ugly) (?:web ?)?sites?)?.*", "Your lead list has them already, hot ones first. By hand: search one trade and one town, open the results from the middle of the page, on your phone. Look for no phone button, tiny text, old hours, or no site at all. Write down five, with one fault each.", {}),
    "target": (r"(?:which|what)(?: kind of| type of)? (?:business(?:es)?|trades?|shops?|niche|clients?) (?:should|do|would) (?:i|we|you) (?:target|pick|go for|start with|write to|focus on)(?: first)?.*", "The ones where a single new customer is worth a lot and people search on a phone in a hurry: plumbers, roofers, dentists, garages. One new job can pay for the site. Pick one trade and stay with it for thirty emails, then compare.", {}),
    "mysite": (r"what (?:should|do|can) i (?:put|have|write|say) on my (?:own )?(?:agency )?(?:web ?site|home ?page|page|site)(?: first)?", "Five things, in this order: one line that says what you do and for whom, your price, one sample that is marked as a sample, how it works in three steps, one button to write to you. No invented clients and no numbers you cannot show.", {}),
    "llc": (r"(?:do|should) i (?:need|get|start|open|form|register|have)(?: to (?:get|have|open|form))? an? (?:llc|company|business license)(?: .{0,40})?", "In most places in the US you can start as yourself and take the first client without one. It starts to matter when real money or real risk comes in, because it keeps your own things apart from the business. Rules and fees differ by state, so check your state's own site before you pay anybody.", {}),
    "getpaid": (r"how (?:do|can|should|would) i (?:get paid(?: by (?:a |the |my )?clients?)?|take (?:a )?(?:payments?|cards?|money)|accept (?:payments?|cards?)|charge (?:a |the |their )?card).*", "Send an invoice with a card link, half first. Stripe and PayPal both do that without a monthly fee; they keep a small part of each payment. You open the account yourself, I cannot. Say: make an invoice for, and the name.", {}),
    "nopay": (r"what (?:if|do i do (?:if|when)|happens (?:if|when)) (?:a |the |my |they |somebody )?(?:clients? |customers? )?(?:does not|doesn'?t|do not|don'?t|won'?t|will not|refuses? to|never) pays?.*", "That is why half comes first. For the rest: the site goes live on their own address when the second half is in. Late? The invoice is due after 14 days. A friendly line the day after, a clear one with a date a week later, and after 30 days the work pauses, as in your price book. I write both.", {}),
    "howlong": (r"how long (?:does|would|will|do) (?:it|a (?:web)?site|you) (?:take|need)(?: me| us)? to (?:build|make|finish|do) (?:a |the |one )?(?:web ?)?(?:site|page)|how long does a (?:web ?)?site take", "Your price book promises a starter site within 7 days of the first payment and their texts and photos. The building is the short part. Waiting for photos is the long part, so ask for them the first day.", {}),
    "motivation": (r"i (?:have|got|'?ve got) (?:no|zero) (?:motivation|energy|drive).*|i(?:'m| am) (?:not|un)[- ]?motivated.*|how do i (?:get|stay) motivated.*", "Do not wait for it, it comes after the start. Two minutes: open one thing and read it. If you still want to stop then, stop, and that is fine. Say lock in, and I pick the thing.", {}),
    "keepalive": (r"(?:so )?(?:what(?:'s| is| was)|explain|tell me about) (?:the |this |that )?keep[- ]?alive(?: trade| thing)?(?: again)?(?: for)?", "One trade of a single micro contract, just so MFFU sees the account is used. It is small on purpose and it is not there to earn anything.",
        {r"(?:and |but )?(?:what (?:happens )?)?if (?:it|one|that|i) (?:gets? |is )?miss(?:ed|es)?(?: it)?.*": "After 7 calendar days without a trade MFFU may close the account, and then it is gone, with the fee you paid for it.", r"(?:and |but )?(?:does|will|can) (?:it|that|this) (?:even |ever )?(?:make|earn|bring)(?: me| in)?(?: any| some)? money.*|(?:is it|is that) (?:for )?(?:profit|worth it).*": "No, not really, and it is not meant to. One tiny trade can end a few dollars up or down. What it saves is the account."}),
    "request": (r"(?:can|could|will) you (?:please )?(?:request|ask for|take out|withdraw) (?:it|the payout|that|my payout|the money)(?: for me)?.*", "No, that request is yours: it is your account and your money, so you press it on MFFU's own page. I can tell you when the balance allows it and what to type in the amount.", {}),
    "pricey": (r"(?:what|how) (?:should|do|can|would) i (?:tell|say to|answer|say) (?:to )?(?:a |the |my )?(?:client|customer|owner|somebody|someone|people)?,? ?(?:who|that|when|if)? ?.*\b(?:too (?:expensive|much|high)|can'?t afford|cheaper)\b.*", "Say: \"I understand. What were you hoping to spend?\" Then wait. If their number is lower, take pages out, not dollars. If it is far lower, offer the monthly plan with nothing up front, or thank them and move on.", {}),
    "card": (r"(?:is it |would it be |should i |is )?.{0,20}\b(?:loan|consolidat\w+)\b.*\b(?:credit card|card|cards|debt)\b.*", "It can be, on two conditions: the loan's yearly rate with all fees is clearly lower than the card's, and the card stays at zero after. If the card fills up again, you have two debts. Never use a loan that wants money up front.",
        {r"what should i (?:look at|check)(?: first)?|where do i look": "First the yearly rate on both papers, with the fees in it, side by side. Then what you pay in all until it is gone, not the monthly number: a longer loan can cost more even at a lower rate.", r"(?:and )?(?:what about )?(?:a |the )?loan (?:to|for) (?:buy(?:ing)? )?(?:more )?(?:trading |prop |eval\w* )?(?:accounts?|evals?).*": "No. Borrowed money for evaluations is a debt for sure against a payout that may never come, and the strategies are off. Not one dollar of it."}),
    "acctloan": (r"(?:and |should i |what about |is )?.{0,16}\bloan\b.*\b(?:accounts?|evals?|trading)\b.*", "No. Borrowed money for evaluations is a debt for sure against a payout that may never come, and the strategies are off. Not one dollar of it.", {}),
    "acct": (r"(?:should i|is it (?:smart|worth it|a good idea) to|do i need to|would you) (?:buy|get|add|start|open) (?:another|a new|one more|more) (?:prop |eval\w* |mffu )?(?:accounts?|evals?|evaluations?)(?: (?:now|today|right now|this week))?", "Not now. The strategies are off, so a new account would sit there and only cost you its fee and one more thing to keep alive. The same money and hours do more on a first website client.",
        {r"(?:be honest,? ?)?(?:what are|what'?s) the odds.*|be honest.*|how likely.*": "Honest: with nothing trading, the odds of a pass are zero, because nothing would work on it. When you turn trading back on yourself, the test pages have the real pass rates. I will not guess one here.", r"(?:but |yeah but )?(?:it'?s|they'?re|it is) (?:so |really |pretty )?(?:cheap|on sale|a deal|discounted)(?: right now| now| today)?.*": "Cheap is still money out for something you cannot use now. A sale comes back, they always do. Keep it."}),
    "bills": (r"(?:i (?:get|got) paid .{3,30}[, ]+)?(?:how|what) (?:should|do|can|would) i (?:handle|manage|do about|deal with|split|plan|organi[sz]e|pay) (?:the |my |all (?:the |my )?)?bills?.*", "Give every bill a payday. Write down each one with its date. What is due before the next paycheck comes out of this one, on the day you are paid, before you spend anything. The big monthly one, like rent, you split in half over both checks. What is left is yours, and a small fixed part goes aside first.",
        {r"(?:can|could) you (?:just )?(?:pay|do) (?:it|them|that)(?: for me| too)*": "No. I never pay anything. I remind you and open the page, the pay button is yours.", r"where do i start|what (?:do|should) i do first": "Write the bills and their dates down tonight. Say: add bill, the name, the amount and the day. I keep the list."}),
    "tax": (r"(?:so )?how much (?:should|do) i (?:put|set) (?:aside|away|back)(?: for tax(?:es)?)?.*", "The plan on file is 30 percent of every payout or client payment, put aside the day it arrives. It is a safe guess, not your real rate, because that depends on your whole income. Better too much there than a bill you cannot pay.",
        {r"are you sure.*|should i ask (?:somebody|someone|a pro\w*|an accountant).*|.*\bor should i ask\b.*": "Not sure enough to file on. Ask a tax preparer once, before you file: bring the payouts, the fees you paid and the dates. One hour of theirs is cheaper than one wrong form.", r"(?:and )?(?:the )?fees.*(?:off|deduct\w*|write).*": "Often they can count against that income, but it depends on how your trading is treated. Keep every receipt and ask the preparer. I cannot decide that."}),
    "goon": (r"(?:honestly,? |be honest,? )?(?:would|should) (?:you|i) (?:keep going|quit|stop|give up|go on)(?: with (?:it|this|trading|the trading))?", "With trading, I would leave it exactly as you set it: off, accounts kept alive, nothing more spent on it until the numbers say otherwise. With the agency, yes, because it has not been tried yet: nobody has been asked.",
        {r"(?:so )?what would you do (?:with (?:the|that) money|with (?:the|that) time)?(?: instead)?": "First a small cushion, so one bad week does not turn into debt. Then debt that costs interest. Then only things that bring a client closer: a domain, a sample page. Nothing that needs luck."})}
CASH["instead"] = (r"what would you do with (?:the|that) money(?: instead)?", CASH["goon"][2][next(iter(CASH["goon"][2]))], {}); CASH = {k: (re.compile(rf"^(?:{a})$", re.I), b, [(re.compile(rf"^(?:{p})$", re.I), x) for p, x in c.items()]) for k, (a, b, c) in CASH.items()}
def cash_of(t, last=""):
    """-> (id, answer) or None: a follow-up to the question we are on goes first"""
    for p, x in (CASH[last][2] if last in CASH else ()):
        if p.match(t): return last, x
    return next(((k, b) for k, (a, b, _) in CASH.items() if a.match(t)), None)
def topic(key, how=""):
    x = TOPIC[key]; keep(about="topic", topic=key, ask=None); return out({"": x[1], "short": x[2], "example": x[3], "need": x[4], "why": cap(x[5]) + "."}[how] or x[1], follow=["Simpler", "Give me an example"] if not how else None)
WEEKEND = ({"t": "Saturday morning: write the home page. What you do, for whom, the price, one button", "more": "Words first, no design yet.", "do": "write the home page: what I do, for whom, the price, one button", "easy": 20, "why": "every other page copies its words from it"}, {"t": "Saturday afternoon: a page with one sample site you built, marked as a sample", "more": "No invented client. A sample is honest.", "do": "put one sample site on its own page", "easy": 40, "why": "it is your proof"},
           {"t": "Sunday: the contact page, then open it on your phone and send yourself a test message", "more": "If the test arrives, it is live enough.", "do": "build the contact page and send yourself a test", "easy": 60, "why": "without it nobody can say yes"}, {"t": "Prices and what is included, from your price book", "more": "", "do": "add the prices page", "easy": 70, "why": "it saves questions"}, {"t": "One short line about who you are, with a photo if you like", "more": "", "do": "write the about line", "easy": 80, "why": "people buy from people"})
def weekend(n=5): L = [dict(x) for x in WEEKEND[:n]]; return listing(L, "One weekend is enough for a small, honest site." if n > 3 else "Then only these three.", "The rest can wait until somebody asks." if n <= 3 else "Too much? Say: cut it to three.")
TWOWEEKS = ({"t": "Days 1 and 2: pick one trade, and write down ten businesses with one real fault each", "more": "From your lead list, hot ones first.", "do": "write down ten businesses with one real fault each", "easy": 20, "why": "every email needs a true reason"}, {"t": "Days 3 to 6: ten first emails, two or three an evening", "more": "I write them, you send them.", "do": "write the first of ten emails to a business", "id": "client", "easy": 15, "why": "nobody pays before somebody is asked"},
            {"t": "Day 7: one sample home page for the friendliest answer, or for the best of the ten", "more": "Marked as a sample.", "do": "build one sample home page", "easy": 90, "why": "it is the proof you are missing"}, {"t": "Days 8 to 12: ten more, and one follow-up to everyone who said nothing", "more": "", "do": "send the follow-ups", "easy": 15, "why": "most people answer a second mail, if they answer at all"}, {"t": "Days 13 and 14: count the answers and change one thing, the first line or the trade", "more": "", "do": "count the answers and change one thing", "easy": 10, "why": "only one change shows you what helped"})
def two(t):
    """two questions in one breath: which one tonight, and how to ask for the deposit"""
    n = clock.minutes(t) or 0; B = book(); L = [{"t": "The agency, not job hunting", "more": f"One yes is {usd(B['half'])}; remote studies pay by the hour and stay small. Use the time for the first email to one business, then the home page.", "do": "write the first email to one business", "id": "client", "easy": 15, "why": f"one yes is worth {usd(B['half'])}, and no hour of small online work comes near it"}, {"t": "For the deposit, say it as how you work: half to start, half when it is live", "more": TOPIC["deposit"][1], "do": "write down my deposit sentence", "easy": 5, "why": TOPIC["deposit"][5]}]
    return listing(L, f"Two answers." if not n else f"With {clock.length(n) if hasattr(clock, 'length') else str(n) + ' minutes'}, two answers.", "")


# ------------------------------------------------------------------ after a list: "which would you pick", "the second one, say more", "a mix of one and three"
NTH = {"first": 0, "1": 0, "one": 0, "second": 1, "2": 1, "two": 1, "third": 2, "3": 2, "three": 2, "fourth": 3, "4": 3, "four": 3, "fifth": 4, "5": 4, "five": 4, "last": -1}
NW = "|".join(NTH); L_ = {k: re.compile(rf"^(?:{p})$", re.I) for k, p in {
    "mix": rf"(?:can we |could we |let'?s |i want |do |what about )*(?:do )?(?:a )?(?:mix|combine|combination|both|blend)(?: of| up)?(?: (?:number )?(?P<a>{NW})(?: and|,| with| \+)+ ?(?:number )?(?P<b>{NW}))?|(?P<a2>{NW}) and (?P<b2>{NW})(?: together)?",
    "pick": r"(?:and |so )*(?:which|what)(?: one)?(?: of (?:those|these|them))? (?:would|do|should) (?:you|i|we) (?:pick|choose|take|do|start with|go with|recommend)(?: first)?|(?:so )?which one|(?:just )?(?:you )?(?:pick|choose)(?: one)?(?: for me)?|(?:and )?(?:for )?(?:the )?(?P<n>first|second|third) one,? just pick(?: for me)?|which (?:one )?(?:is|matters) (?:the )?(?:best|most)|(?:so )?what would you do",
    "legit": rf"(?:is|are) (?:it|that|this|they|these|those|the (?P<n>{NW})(?: one)?)(?: (?:really|even|all))? (?:legit|legal|safe|real|a scam|scams?|trustworthy|ok(?:ay)?)|how do i know (?:it|that|they|this)(?:'s| is| are) (?:real|legit|not a scam)",
    "needs": rf"(?:so )?what (?:do|would|will) i need(?: (?:for|to start|to do) ?(?:it|that|this|the (?P<n>{NW})(?: one)?|with it)?)?|what does (?:it|that|the (?P<n2>{NW})(?: one)?) (?:need|take)",
    "hourly": rf"(?:and |so )?(?:how much|what) (?:is|does|would|do) (?:that|it|they|this|the (?P<n>{NW})(?: one)?)(?: (?:pay|make|bring|come to|work out to))?(?: (?:me|in))?(?: an| per| by the| each) hour|(?:which|what)(?: one)? (?:pays|is paid|makes) (?:the )?(?:best|most|more)(?: (?:an|per) hour)?|(?:and |so )?(?:how much|what) (?:does|do|would) (?:that|it|they|the (?P<n2>{NW})(?: one)?) (?:pay|bring)(?: me)?",
    "go": rf"(?:ok |so )?(?:help me start|let'?s (?:start|do it|go)|start (?:it|that|now)|help me (?:with|do) (?:it|that)|do (?:it|that) with me|how do i start(?: with (?:it|that|the (?P<n>{NW})(?: one)?))?)",
    "link": rf"(?:open|show me|take me to|go to) (?:it|that|the (?:link|page|site)|the (?P<n>{NW})(?: one)?)|(?:where is|give me|send me) the (?:link|page)",
    "others": r"none of (?:those|these|them)|(?:not|i don'?t (?:like|want)) (?:those|these|them|any(?: of (?:those|these|them))?)|(?:give me |show me )?(?:something|anything|what|any(?:thing)?) else|(?:give me |show me )?(?:other|different|more) (?:ones|ideas|ways|options)",
    "evenings": r"(?:but )?(?:only|just) (?:in the )?(?:evenings?|nights?|weekends?|after work)(?: (?:and|or) (?:evenings?|nights?|weekends?))?|(?:but )?(?:can i|could i) do (?:it|that|them|those) (?:after work|at night|in the evenings?|on weekends?)|(?:but )?i (?:have a (?:day )?job|work (?:all day|days|full time))",
    "all": r"(?:do |take )?(?:all|both|all three|all of (?:them|it|those)|every one|everything|the whole (?:thing|list))(?: of them)?(?: please)?",
    "left_out": r"(?:and |but |so )?(?:why not|what about|how about|and|not) (?P<x>(?:the )?(?:survey|driv|deliver|call cent|phone sales|sales calls|trad|another eval|an eval|eval|a loan|loans?|bank|credit card|warehouse|shifts?|babysit|dog)[\w ]{0,24})",
    "easy": r"(?:which|what)(?: one)?(?: of (?:those|these|them))? is (?:the )?(?:easiest|quickest|fastest|simplest)(?: (?:one )?(?:to (?:start|do|begin)(?: with)?|for me))?|the (?:easiest|quickest) one",
    "first": r"(?:so )?(?:what|which)(?: one)? (?:do|should) (?:i|we) (?:do |start |begin )?(?:with )?first|where do i (?:start|begin)|who should i (?:hit up|write|contact|ask|email|text) first",
    "more": rf"(?:the )?(?P<n>{NW})(?: one)?,? ?(?:say more|tell me more|more|explain(?: (?:it|that))?|go on)?|(?:tell me |say )?more about (?:the )?(?:number )?(?P<n2>{NW})(?: one)?|(?:let'?s )?(?:do|take|go with|start(?: with)?|i(?:'ll| will)? take|use) (?:the )?(?:number )?(?P<n3>{NW})(?: one)?",
    "cut": r"(?:(?:that|it)(?:'s| is) )?(?:way )?too much(?:,? (?:cut|make|bring) (?:it|that)(?: down)? to (?P<n>\w+)(?: things?| steps?| items?)?)?|(?:cut|make|bring) (?:it|that)(?: down)? to (?P<n2>\w+)(?: things?| steps?| items?)?|just (?:give me )?(?P<n3>three|two|one)(?: things?)?",
    "why": r"why(?: (?:that|this|the \w+)(?: one)?)?|how come|why not the others?",
    "calls": r"(?:but |and )?(?:no|without|not) (?:any )?(?:phone )?calls?\b.*|(?:but )?i (?:hate|don'?t (?:like|want|do)|can'?t do) (?:the )?(?:phone|calls?|talking|phone stuff)\b.*",
    "apply": r"(?:write|draft)(?: me)? (?:a |an |the )?(?:short |quick )?(?:message|text|email|note|application|answer|cover letter)(?: to (?:apply|send|them|answer))?(?: (?:for|to|with) (?:it|that|them|that one|the (?P<n>\w+) one))?",
    "remind": r"remind me (?P<when>.+?) to (?:start (?:on|with) |do |work on |get to )?(?:that|this|it|the (?P<n>first|second|third) one)"}.items()}
T_ = {k: re.compile(rf"^(?:{p})$", re.I) for k, p in {"short": r"(?:make (?:it|that) |say (?:it|that) )?(?:even )?(?:simpler|shorter)(?: please)?|(?:sum(?:marize| up)|summari[sz]e) (?:that|it|this)|too (?:long|complicated)|(?:say (?:that|it) )?in (?:one|a) (?:sentence|line)", "example": r"(?:give me |like |show me )?(?:an? |another )?example(?: of (?:that|it))?|like what", "need": r"(?:so )?do i (?:really )?need (?:that|it|this|one)\b.*|(?:so )?does (?:a|my|the) client need (?:that|it|one)\b.*", "why": r"why(?: (?:that|this|so|that one))?|how come", "free": r"(?:but )?i (?:don'?t|do not) (?:want to|wanna) (?:pay|spend).*|(?:but )?(?:for )?free(?: only| please)?|without paying.*", "pick": r"(?:so )?which(?: one)?(?: (?:would|should|is|do) .*)?|(?:so )?what would you (?:pick|do|use)", "cheap": r"(?:is (?:that|it)|(?:that|it)(?:'s| is)|isn'?t (?:that|it))(?: not)? too (?P<w>cheap|low|little|high|much|expensive)(?: for .*)?", "note": r"(?:put|save|keep|write) (?:that|it|this) (?:in|into|to|down in) (?:my )?notes?|(?:save|keep) (?:that|it|this)|make a note of (?:that|it|this)"}.items()}
def nth(s): return NTH.get(str(s or "").lower())
def do_list(S, how, m, t):
    L, g = S["list"], m.groupdict(); at = lambda *k: next((x for x in (nth(g.get(a)) for a in k) if x is not None), None); get_ = lambda i: L[i] if i is not None and -len(L) <= i < len(L) else None
    if how == "mix":
        a, b = get_(at("a", "a2")), get_(at("b", "b2")); a, b = (a, b) if a and b else (L[0], L[min(2, len(L) - 1)]); keep(about="list", pick=L.index(a)); return out(f"Yes, they fit together. Start with the first part: {low(a['t'].rstrip('.'))}. Then the other: {low(b['t'].rstrip('.'))}. The one feeds the other, so do not do both on one evening.", follow=["Remind me tomorrow at 10 to start on that", "Which one first?"])
    if how == "easy" and re.search(r"fast|quick", t, re.I) and any(x["id"] == "sell" for x in L): return fastest()
    if how in ("pick", "first", "easy"):
        x = get_(at("n")) or (min(L, key=lambda x: x["easy"]) if how == "easy" else L[S["pick"]] if how == "first" and S.get("pick") is not None else L[0]); keep(pick=L.index(x)); head = "The easiest to start is" if how == "easy" else "First" if how == "first" else "My pick"; r = out(f"{head}{'' if how == 'easy' else ':'} {low(x['t'].rstrip('.')) if not re.match(r'[A-Z][a-z]+(?:day)|I ', x['t']) else x['t'].rstrip('.')}" + (f", because {x['why']}" if x["why"] else "") + ". Shall we start on it now?", follow=["Yes, start", "Why?"]); keep(ask={"do": "block", "id": x["id"], "title": x["do"] or x["t"]}); return r
    if how == "more":
        x = get_(at("n", "n2", "n3"))
        if not x: return out(f"There {'is' if len(L) == 1 else 'are'} only {n_(len(L), 'thing')} on that list.")
        keep(pick=L.index(x)); job = x["do"].startswith("have Claude ")
        if job: keep(ask=None); return out(f"Handed over: {low(x['t'].split('. ')[0])}.", job=x["do"][12:])
        go = bool(g.get("n3")); keep(ask={"do": "block", "id": x["id"], "title": x["do"] or x["t"]})
        return start_block(0, {"id": x["id"], "title": x["do"] or x["t"], "why": x["why"], "min": 25}) if go else out(f"{x['t'].rstrip('.')}. {x['more']}".strip() + " Shall we start on it now?", follow=["Yes, start"])
    if how == "cut": n = nth(g.get("n") or g.get("n2") or g.get("n3")); n = 3 if n is None or n < 0 else n + 1; keep(list=L[:n], pick=0); return out(f"Then only {'this one' if n == 1 else 'these ' + ('two' if n == 2 else 'three')}. " + " ".join(f"{('One', 'Two', 'Three', 'Four', 'Five')[i]}: {x['t'].rstrip('.')}." for i, x in enumerate(L[:n])) + " Leave the rest.", follow=["What do I do first?"])
    if how == "why": x = L[S.get("pick") or 0]; return out(cap(f"because {x['why']}." if x["why"] else "because it is the smallest step that still brings money closer."))
    if how == "calls": return remote(look=False, calls=True)
    if how in ("legit", "needs", "hourly", "go", "link"):
        i = at("n", "n2") if how != "go" else at("n"); x = get_(i) or L[S.get("pick") or 0]; w = next((w for w in ways() if w["id"] == x["id"]), None); o = store.get(x["id"]) if str(x["id"]).startswith("opportunity") else None; name = low(x["t"].rstrip(".")) if not re.match(r"[A-Z]\w* [A-Z]|AI\b", x["t"]) else x["t"].rstrip(".")
        if how == "go": return start_block(0, {"id": x["id"], "title": x["do"] or x["t"], "why": x["why"], "min": 25}) if not x["do"].startswith("have Claude ") else out(f"Handed over: {name}.", job=x["do"][12:])
        if how == "hourly" and i is None and len([1 for y in L if next((w for w in WAYS if w["id"] == y["id"]), None)]) > 1:
            P = [f"{cap(w['name'].split(' on ')[-1]) if ' on ' in w['name'] else w['name']}: {re.split(r'[,;] ', w['pays'])[0]}" for y in L for w in ways() if w["id"] == y["id"]]; keep(); return out(". ".join(P) + ". Only paid studies have a floor by the hour; for the rest count your own hours before you believe a number.")
        if not w and not o: return None
        keep(pick=L.index(x))
        if how == "link": u = w["href"] if w else o["link"]; return out(f"The link is on the screen, one tap. {'You sign up yourself.' if w else 'You answer it yourself.'}", sources=[{"title": x["t"][:60], "url": u}]) if u else None
        if how == "needs": return out(cap(f"{w['needs']}." if w else f"{(o.get('missing') or ['read the post to the end and see what they ask for'])[0]}."))
        if how == "hourly": return out(f"{x['t'].rstrip('.')}: {w['pays']}. First money: {w['first']}." if w else x["more"])
        if w and w["id"] in ("sell", "agency"): return out("Yes, that is plain selling. Money that comes in is income, so write it down for the tax form. Never ship before the platform says it is paid." if w["id"] == "sell" else "Yes. One honest email to a business, with your real name and address and a way to say no, is allowed in the US. Lists of thousands are another thing, and we do not do that.")
        return out((f"As far as I know it is real: {w['src']}. " if w else "I have not proven it. ") + "Test it yourself: a real one never asks you to pay to start, never wants your bank password, and never sends you a check to pass on. One of those, and you leave.")
    if how == "evenings": keep(); return out("Then it fits. None of these has a shift: you open it when you are home and stop when you want." if all(not str(x["id"]).startswith("opportunity") for x in L) else "Some posts want fixed hours. Look for the word schedule before you write to them.")
    if how == "others": W = [w for w in ways(["gig", "training", "tests", "bids", "studies"]) if w["id"] not in [x["id"] for x in L]][:3]; return listing([item(w) for w in W], "Then these. Slower, but real.", sources=[link(w) for w in W]) if any(x["id"] for x in L) and W else None
    if how == "all":
        J = [x["do"][12:] for x in L if x["do"].startswith("have Claude ")]
        return out(f"Handed over, all {len(J)}.", job="; then ".join(J)) if J else out(f"One at a time. All of them at once is how none gets finished. First: {low(L[0]['t'].rstrip('.'))}. Shall we start?", follow=["Help me start"])
    if how == "left_out":
        q = g["x"].lower(); hit = next(((a, b) for r, (a, b) in zip((r"driv|deliver|warehouse|shift|babysit|dog", r"call|sales", r"survey", r"fee", r"trad|eval", r"loan|credit", r"bank"), OUT) if re.search(r, q)), None); keep()
        return out(f"I left out {hit[0]}: {hit[1]}.") if hit else None
    if how == "apply":
        S["pick"] = at("n") if get_(at("n")) else S.get("pick")
        x = L[S.get("pick") or 0]; o = store.get(x["id"]) if str(x["id"]).startswith("opportunity") else None
        if o: r = tools.call("proposal_draft", {"which": o["id"]}, "jarvis"); return out(r["say"], f"{r['say']}\n\n{r.get('draft', '')}", copy=r.get("draft", ""))
        d = words.new("text", "", [{"t": z, "is": ""} for z in (f"I'm interested in the work on {x['t'].split(' on ')[-1]}.", "I am careful, I answer fast, and I can work evenings from home.", "[One true thing you have done that fits, in one line.]", "What would you need from me to start?")], store.meta("my_name") or "", "Hi"); return give_draft(d, "It is a sign-up, not a letter. If the form asks about you, this is short, and the bracket has to be true." if x["id"] in ("studies", "tests", "training") else "A short one. Fill the bracket with something true; I do not make that up.")
    if how == "remind": x = get_(at("n")) or L[S.get("pick") or 0]; r = tools.call("remind", {}, "jarvis") if False else None; from . import planner; q = f"remind me {g['when']} to {re.sub(r'^have Claude ', 'hand to Claude: ', x['do'] or low(x['t']))}"; h = tools.match(q); r = tools.call(h[0], h[1], "jarvis") if h else {"ok": False}; return out(r.get("say") or "When exactly?", items=r.get("items") or []) if r.get("ok") else None
def do_topic(S, how, m):
    k = S["topic"]
    if how == "cheap": return cheap(bool(re.search("high|much|expensive", m["w"], re.I)))
    if how == "note": x = TOPIC[k]; t = f"{cap(k.replace('_', ' '))}: {x[1]}"; return note_down(t) if x[1] else None
    if k == "price": return cheap() if how == "why" else charge() if how in ("short", "example") else None
    if k == "builder" and how in ("free", "pick"): keep(about="topic", topic=k); return out("Then by hand, with Claude. It costs you nothing each month, and the page is yours." if how == "free" else "By hand. It is free, it is fast, and nobody can raise the rent on you.")
    return topic(k, how) if how in ("short", "example", "need", "why") else None
def note_down(t): r = store.put("note", {"title": t.split(":")[0][:80], "text": t}, by="owner"); keep(saved=t); return out("It is in your notes.", items=[r])


# ------------------------------------------------------------------ words
def words_link(kind, t, subject=""):
    if kind == "post": return []
    from . import tools_quick as Q; S = Q.tap(None, t, "mail" if kind == "email" else "", subject); return [{"href": s["url"], "label": s["title"]} for s in S]
def give_draft(d, say=""):
    c = None; t = words.show(d); L = context.named(d["who"], ("contact",)) if d.get("who") else []; c = L[0] if len(L) == 1 else None
    from . import tools_quick as Q; S = [] if d["kind"] == "post" else Q.tap(c, t, "mail" if d["kind"] == "email" else "", d.get("subject", ""))
    r = store.put("draft", {"type": {"email": "mail", "post": "post"}.get(d["kind"], "message"), "title": f"{ {'email': 'Email', 'post': 'Post'}.get(d['kind'], 'Text')}{' to ' + d['who'] if d['who'] else ''}", "subject": d.get("subject", ""), "text": t, "body": t, "status": "draft", "sent": False}, **({"id": d["id"]} if d.get("id") and store.get(d["id"]) else {}), by="jarvis"); d["id"] = r["id"]; keep(about="draft", draft=d, ask=None)
    if re.search(r"\b(?:built|made|have|had|with|over)\b.{0,14}\b(?:\d+|many|lots of|dozens of|hundreds of) (?:\w+ )?(?:web ?sites?|clients?|customers|reviews)\b", t, re.I) and not clients(): say = f"{say} Only send that number if it is true: I have no client on file.".strip()
    head = f"{say} " if say else ""; hole = " Fill in the brackets yourself." if "[" in t and "bracket" not in say else ""; return out(f"{head}{' '.join(t.split())}{hole} Not sent, that is your tap.", f"{say + chr(10) * 2 if say else ''}{'Subject: ' + d['subject'] + chr(10) * 2 if d.get('subject') else ''}{t}\n\nNot sent. You press send.{hole}", copy=t, apps=[{"href": s["url"], "label": s["title"]} for s in S], sources=S, draft=d["id"], me=d.get("me") or "", follow=["Shorter", "Warmer", "Read it to me"])
DID = {"copy": "The same words, for the other one.", "short": "Shorter.", "warm": "Warmer.", "firm": "Less sorry.", "easy": "Less formal.", "formal": "More formal.", "add": "Added.", "out": "It is out.", "swap": "Changed.", "back": "Back to the one before."}
def do_draft(S, t):
    d = S["draft"]; r = words.change(d, t)
    if not r: return None
    k, e = r; txt = words.show(d)
    if k == "send": return out("Not sent. I never send anything. It is ready: open it with the button, or copy it, and press send yourself.", f"Not sent. That tap is yours.\n\n{txt}", copy=txt, apps=words_link(d["kind"], txt, d.get("subject", "")))
    if k == "read": keep(); return out(" ".join(txt.split()), txt, copy=txt)
    if k == "subject": keep(); x = d.get("subject") or words.subject(d); return out(f"Subject: {x}. Plain, so they know what it is before they open it.", copy=x)
    if k == "drop": keep(about=None, draft=None); return out("Dropped. Nothing was sent.")
    if k == "who": keep(); return out(f"To {d['who']}." if d.get("who") else "Nobody yet. Say: use the name, and the name.")
    if k == "lang": return out("That needs the AI. My own words are English only, and I will not guess at another language in your name. The English one is here to copy.", copy=txt)
    if k == "diff":
        if not d.get("old"): return out("Nothing yet, this is the first version.", copy=txt)
        a, b = [x["t"] for x in d["old"][-1]["lines"]], [x["t"] for x in d["lines"]]; gone, new_ = [x for x in a if x not in b], [x for x in b if x not in a]
        return out(" ".join(x for x in (f"New: {' '.join(new_)}" if new_ else "", f"Gone: {' '.join(gone)}" if gone else "", "" if new_ or gone else "Only the greeting, the subject or the ending. The lines are the same.") if x), copy=txt)
    if k == "none": return out("This is the first version, there is none before it.")
    if k == "least": return out(f"That is as short as it gets without losing what it says: {' '.join(txt.split())}", copy=txt)
    if k == "same": keep(); return out(f"It is that way already: {' '.join(txt.split())}", copy=txt)
    if k == "only": return out("That is the only line in it. Tell me what it should say instead.")
    if k.startswith("nosuch:"): return out(f"There is nothing about {k[7:]} in it.", copy=txt)
    e["id"] = d.get("id") if k != "copy" else None; return give_draft(e, DID[k])
REPLY = re.compile(r"^(?:help me |can you |how (?:do|should) i |what (?:do|should|can) i )?(?:reply|answer|respond|write back|say back)(?: to)?(?: (?:this|that|it|him|her|them|the message|this message))*(?: (?:message|text|e-?mail))?(?:\s*[:,]\s*|\s+[\"“])(?P<x>.{3,})$|^(?:he|she|they|the (?:client|customer|owner|shop)|a (?:client|customer|shop|business)|somebody|someone|[A-Z][a-z]+) (?:wrote|texted|emailed|answered|replied|messaged|said|says|asks|asked)(?: me)?(?: back)?\s*[:,]?\s*[\"“]?(?P<y>.{3,}?)[\"”]?[,. ]+(?:what (?:do|should|can) i (?:say|write|answer|reply)(?: back)?|(?:help me )?(?:write|draft)(?: me)? (?:a |an )?(?:reply|answer)|how do i (?:answer|reply))$", re.I | re.S); REPLY0 = re.compile(r"^(?:help me |can you |i need to )?(?:reply|answer|respond|write (?:a |an )?(?:reply|answer))(?: to)? (?:this|that|a|the|my)(?: (?:message|text|e-?mail|one|client|customer|dm))?(?: (?:i got|from .+))?$|^help me (?:reply|answer)$", re.I)
PASTED = re.compile(r"^(?:he|she|they|(?:the|a|my) (?:client|customer|owner|shop|business)|somebody|someone) (?:just )?(?:wrote|texted|emailed|answered|replied|messaged)(?: me)?(?: back)?\s*(?::|,? ?[\"“])\s*(?P<x>.{3,}?)[\"”]?$", re.I | re.S)
def reply(message): B = book(); odd = bool(re.search(words.ANSWERS[0][1], message, re.I)); why, d = words.answer(message, {"price": f"The site is {usd(B['setup'])}, {usd(B['half'])} to start and {usd(B['rest'])} when it is live, then {usd(B['month'])} a month for hosting and small changes.", "plan": f"{usd(B['free']['monthly'])} a month for {B['free']['months']} months", "days": B["days"]}, me=store.meta("my_name") or ""); return {**give_draft(d, why), **({"stay": True} if odd else {})}


# ------------------------------------------------------------------ the work block
STEP = {
    "client": lambda: [("Open one business page you know or find: a shop with a bad website, or one that is hard to use on your phone. Look for one real fault. Tell me the name and the fault, like: Birch Lane Cafe, no menu on the phone.", "find", ""), ("Read the email once out loud. Change anything that does not sound like you.", "mail", ""), ("Copy it and send it from your own mailbox. I never send. Tell me when it is out.", "sent", ""), ("Same thing with a second business. Name and fault.", "find", "")],
    "gig": lambda: [("Open Fiverr and start one gig. The title is ready to copy.", "", "I will build a fast one-page website for your local business"), ("Paste the description.", "", "You get a one-page website that opens fast on a phone: what you do, where you are, your prices or services, and one big button to call or book. You send me your logo, a few photos and your hours. I use AI tools for drafts and check everything myself. Two rounds of changes are included."), ("Set the first price to $120, five days, two rounds of changes. Publish it only when you have read it on your phone.", "", "")]}
def tasks():
    from . import tools_work as TW
    try: return [t for t in TW.open_() if not TW.stuck(t)]
    except Exception: return []
MONEY = re.compile(r"\b(?:client|invoice|proposal|quote|website|agency|gig|preview|price|deposit|paid|sell|lead|home ?page|bakery|barber)\b", re.I); BILL = re.compile(r"\bpay\b|\bbill\b|\brent\b|\bdue\b", re.I); NOTWORK = re.compile(r"\b(?:gym|laundry|dentist|doctor|haircut|birthday|dinner|groceries|dog|walk)\b", re.I); TRADING = re.compile(r"\b(?:bot|pc|keep-?alive|ninja\w*|atlas|zlarior|eval|trad\w+|mffu|rapid|lit)\b", re.I)
def candidates():
    """[{id, title, why, min, steps?}] best first: what is really open, never invented"""
    now = time.time(); L = []; B = book()
    for t in tasks():
        T_t = t["title"]; at = C.epoch(t["due"]) if t.get("due") else 0; soon = at and at < now + 1.5 * DAY; money_ = bool(MONEY.search(T_t) or t.get("client") or t.get("room") in ("money", "agency"))
        if NOTWORK.search(T_t) or TRADING.search(T_t): continue
        s = 40 * bool(money_) + 35 * bool(soon) + 20 * bool(t.get("client")) + 10 * (t.get("order") == "first"); bill = BILL.search(T_t) and not t.get("client")
        why = ("it is due " + clock.say(at, False) if soon and at > now else "it is late" if soon else "it is open") + (", and it is client work, the only kind here that gets paid" if money_ and not bill else ", and a bill paid on time costs nothing extra" if bill else "")
        L.append((s + (15 if bill and soon else 0), {"id": t["id"], "title": T_t, "why": why, "min": t.get("minutes") or 25, "task": True}))
    for b in store.find("subscription", scope="real", limit=300):
        d = C.epoch(b["next"]) if b.get("next") else 0
        if d and now - DAY < d < now + 3 * DAY: L.append((70, {"id": b["id"], "title": f"pay {b['title']}", "why": f"it is due {clock.say(d, False)}. You pay it yourself, I only remind you", "min": 5}))
    if clients() or True: say, do, k = next_client(); L.append((60, {"id": "client", "title": do, "why": f"nobody pays before somebody is asked. One yes is {usd(B['half'])} at the start; no promise when", "min": 15} if k == "client" else {"id": k, "title": do, "why": "a warm client is worth more than ten cold ones" if k == "refer" else "most answers come after the second email", "min": 15}))
    for x in shops.due()[:1]: L.append((72, {"id": "own", "title": f"follow up with {x['name']}", "why": shops.why(x), "min": 10}))
    for o in I.ranked()[:1]: L.append((58 if not o["missing"] else 45, {"id": o["id"], "title": f"answer the post {o['title']}", "why": f"it pays {o['pay']} as written, and I can draft the answer. Most answers get no reply, so it is a try", "min": 30}))
    L.append((30, {"id": "gig", "title": "put up one small gig page on Fiverr", "why": "it takes an evening once and can bring orders later. The first can take weeks", "min": 45})); L.sort(key=lambda x: -x[0]); return [x for _, x in L]
def steps_of(x):
    if x["id"] in STEP: return [list(s) for s in STEP[x["id"]]()]
    t = low(x["title"]) if not re.match(r"[A-Z]{2}|I\b", x["title"]) else x["title"]; o = store.get(x["id"]) if str(x["id"]).startswith("opportunity") else None
    if o: return [["Open the post and read it to the end. Look for a rule about AI and what they want to see.", "", ""], ["Read my draft and fill the brackets with true things only.", "proposal", ""], ["Send it yourself on their page. Then tell me it is out.", "sent", ""]]
    if re.match(r"pay\b", t, re.I): return [[f"Open your bank or their page and {t}. I cannot pay, that is your hand.", "", ""]]
    if re.match(r"(?:write|draft|finish|build|make|prepare|design|create)\b", t, re.I): return [[f"Open it, whatever state it is in. Only that. Then say in one sentence what is missing to {t}.", "say", ""], ["Do the smallest part of that now. Rough is fine, no polishing.", "", ""], ["Go over it once, as the person who gets it. Fix what they would trip over.", "", ""]]
    if m := re.match(r"(?-i:[Ss]end) ((?-i:[A-Z])\w+) (?:the |a |an |my |your )?(.+)$", x["title"], re.I): return [[f"Open the {m[2]} once and look at it with {m[1]}'s eyes. Fix only what is wrong.", "", ""], [f"Say: write a text to {m[1]} that the {m[2]} is ready. I put the words together, and you check them.", "", ""], ["Send it yourself, from your phone. Tell me when it is out.", "sent", ""]]
    if (w := next((w for w in WAYS if w["id"] == x["id"]), None)): return [[f"Open {site(w)}, the link is on the screen. You need {w['needs']}.", "", ""], ["Fill it in yourself, with true answers. If it asks for money first, stop, that is not the real page.", "", ""], [f"Write down what it says about pay and when. As far as I know: {w['first']}.", "", ""]]
    if re.match(r"(?:call|text|email|send|ask|reply|answer|message)\b", t, re.I): return [[f"Write it in two lines. Say: write a text to, the name, and what about. I put the words together.", "", ""], ["Read it once, send it yourself, and tell me.", "sent", ""]]
    return [[f"Two minutes: open what you need for \"{x['title']}\" and put everything else away.", "", ""], ["Do the first piece you can finish today.", "", ""], ["Close it properly: save it, and tell me what comes next.", "", ""]]
def seen_all(skip): return bool(skip) and all(x["id"] in skip for x in candidates())
def pick_one(mins=0, skip=()):
    L = [x for x in candidates() if x["id"] not in skip] or candidates(); return next((x for x in L if not mins or x["min"] <= mins + 5), None) or L[0]
def start_block(mins=0, x=None, skip=(), again=False):
    x = {**(x or pick_one(mins, skip))}; x.setdefault("min", 25); x["id"] = x.get("id") or "own"; m = mins or max(15, min(60, x["min"])); S = steps_of(x); now = time.time(); keep(about="block", ask=None, block={"id": x["id"], "title": x["title"], "why": x.get("why", ""), "task": bool(x.get("task")), "steps": S, "i": 0, "at": now, "min": m, "end": now + m * 60, "did": [], "skip": [*skip, x["id"]], "stuck": 0})
    why = x.get("why", ""); say = f"{'Then this' if again else 'One thing'}: {x['title'].rstrip('.')}." + (f" Why: {why.rstrip('.')}." if why else "") + f" {m} minutes. First step: {S[0][0]}"; r = out(say, say.replace(" First step: ", "\n\nFirst step: ") + "\n\nSay done, stuck, something else, or stop.", timer={"minutes": m, "check": round(m / 2)}, follow=["Done", "Stuck", "Something else", "Stop"], block=board(), **({"copy": S[0][2]} if S[0][2] else {}))
    if w := next((w for w in WAYS if w["id"] == x["id"] and w["href"]), None): r["sources"] = [link(w)]
    if (o := store.get(x["id"]) if str(x["id"]).startswith("opportunity") else None): r["sources"] = [{"title": o["title"][:60], "url": o["link"]}]
    return r
def board(): b = state().get("block") or {}; return {"title": b.get("title"), "steps": [{"text": s[0], "done": i < b.get("i", 0)} for i, s in enumerate(b.get("steps", []))], "end": b.get("end"), "minutes": b.get("min")} if b else None
def left(b): n = round((b["end"] - time.time()) / 60); return f"{n_(n, 'minute')} left" if n > 0 else "the time is up"
def next_step(b, did=""):
    st = b["steps"]; i = b["i"]
    if did: b["did"].append(did)
    b["i"] = i + 1; b["stuck"] = 0
    if b["i"] >= len(st): return finish(b, True)
    s = st[b["i"]]; keep(about="block", block=b); extra = {}
    m, about = mail_of(b) if s[1] in ("mail", "sent") else ("", "")
    if m: extra = {"copy": m, "apps": words_link("email", m, about)}
    if s[1] == "proposal": r = tools.call("proposal_draft", {"which": b["id"]}, "jarvis"); extra = {"copy": r.get("draft", "")}
    if s[2]: extra = {"copy": s[2]}
    head = random.Random(f"{b['at']}{i}").choice(("Good.", "Right.", "That is one off.")); say = f"{head} Next: {s[0]} {cap(left(b))}."; return out(say, say + (f"\n\n{extra['copy']}" if extra.get("copy") else ""), follow=["Done", "Stuck", "Stop"], block=board(), **extra)
TAIL = "\n[your mailing address]\nNot interested? Tell me and I will not write again."
def mail_of(b): d = state().get("draft") if b.get("who") else None; return (words.show(d) + TAIL, d.get("subject", "")) if d and d.get("who") == b["who"] else ("", "")
def first_mail(b, name, fault):
    n = name.strip(" .,"); f = low(fault.strip(" .")); f = re.sub(r"^(?:they have |there is |there's |it has |has )", "", f); f = f if re.match(r"(?:the|your|no|a|an|it|slow|old|broken|tiny)\b", f) or " " in f else f"the {f}"; f = f"the {f}" if re.match(r"[\w-]+ (?:is|are|does|do|has|link|page)\b", f) and not re.match(r"(?:the|your|no|a|an|it|there|nobody|nothing)\b", f) else f
    see = f"I looked at your page on my phone and noticed: {f}."; L = [see, "People who search on a phone often leave at that point and call the next one.", "I build small websites for local businesses, and I can show you how I would fix it, free, before you decide anything.", "Shall I send you a picture of it?"]
    d = words.new("email", n, [{"t": x, "is": "warm" if "free, before" in x else ""} for x in L], store.meta("my_name") or "[your name]", f"Hi {n}"); d["subject"] = f"{n}: one thing on your page"; keep(draft=d); t = words.show(d) + TAIL; b["who"] = n; store.put("draft", {"type": "mail", "title": f"First email: {n}", "subject": d["subject"], "text": t, "body": t, "status": "draft", "sent": False}, by="jarvis"); return t
STUCK = {"find": ("Take the last place you ate, or had your hair cut. Open their page on your phone. Can you call them in one tap? If not, that is the fault.", "Then search \"bakery\" and a town near you, and open the third result. The third one usually has something wrong."), "mail": ("Do not make it better, make it true. Is the fault really there? Then it is good enough to send.",), "sent": ("What holds you is the send button, not the email. The worst answer is no answer. One tap.",), "say": ("Say it badly: \"it is missing ...\" and the first thing that comes to mind.",)}
ANY = ("Make it smaller. What could you finish in the next two minutes, even if it is ugly?", "Say out loud what exactly stops you, in one sentence. If it is a person, write to them. If it is a thing, that is the next step.", "Then leave this one. Say something else, and I give you another, or say stop.")
def stuck_(b): s = b["steps"][b["i"]]; L = [*STUCK.get(s[1], ()), *ANY]; n = min(b.get("stuck", 0), len(L) - 1); b["stuck"] = n + 1; keep(about="block", block=b); return out(f"{L[n]} {cap(left(b))}.", follow=["Done", "Something else", "Stop"], block=board())
def journal_(t):
    if not brain.phone:
        try: from . import journal; journal.line(t, "JARVIS", "work")
        except Exception as e: store.log("jarvis", f"the journal line was not written: {type(e).__name__}", level="warn")
    return t
def finish(b, all_=False):
    spent = max(1, round((time.time() - b["at"]) / 60)); did = b["i"]; n = len(b["steps"]); L = store.meta("earn.log") or {}; sent = b.get("sent", 0); L["asked"] = L.get("asked", 0) + (sent if b["id"] == "client" else 0); L["blocks"] = [*L.get("blocks", []), {"at": time.time(), "min": min(spent, 240), "title": b["title"], "steps": did, "of": n, "sent": sent}][-200:]; store.meta("earn.log", L)
    got = f"{n_(did, 'step')} of {n} done" if did else "no step finished"; more = f", {n_(sent, 'message')} sent by you" if sent else ""; j = journal_(f"Work block: {b['title']}. {n_(spent, 'minute')}, {got}{more}.")
    nxt = f"send {n_(max(1, 10 - L['asked']), 'more first email')}" if b["id"] == "client" and sent else b["title"] if not all_ else ""
    if all_ and b.get("task"): say = f"That is all of it: {n_(spent, 'minute')}, {got}. Is \"{b['title']}\" finished? Then I tick it off."; ask = {"do": "tick", "id": b["id"]}
    elif nxt: say = f"{'That is it' if all_ else 'Stopped'}: {n_(spent, 'minute')}, {got}{more}. " + ("Nothing came out this time, and it is better to know it. " if not did and not sent else "") + f"Shall I put the next step on your list for tomorrow: {low(nxt)}?"; ask = {"do": "list", "title": nxt}
    else: say = f"That is all of it: {n_(spent, 'minute')}, {got}{more}. Rest now, or say next for another."; ask = {"do": "next"}
    keep(about=None, block=None, ask=ask, last={"title": b["title"], "skip": b["skip"], "at": time.time()}); return out(say, journal=j, timer={"stop": True}, follow=["Yes", "No"] if ask["do"] != "next" else ["Next", "That is enough"], ended=True)
def do_block(S, how, t, m=None):
    b = S["block"]; s = b["steps"][b["i"]]
    if how == "why": keep(); return out(f"{cap(b['why'].rstrip('.'))}." if b.get("why") else f"You picked it yourself: {b['title']}. If it does not matter any more, say something else.", block=board())
    if how == "peek": n = len(b["steps"]) - b["i"] - 1; keep(); return out(f"After this: {b['steps'][b['i'] + 1][0]}" + (f" {n_(n, 'step')} after this one." if n > 1 else " That is the last one.") if n else "Nothing, this is the last step.", block=board())
    if how == "pause":
        if b.get("held"): keep(); return out("It is on hold already. Say I am back when you are.")
        b["held"] = max(1, b["end"] - time.time()); b["end"] = time.time() + 5400; keep(about="block", block=b); return out("On hold, the clock stands still. Say I am back when you are.", timer={"minutes": 0, "stop": True})
    if b.get("held"): h = b.pop("held"); b["end"] = time.time() + h; keep(about="block", block=b); back = True
    else: back = False
    if how == "resume": return out(f"{'Good. ' if back else ''}{cap(left(b))}. You are on: {s[0]}", timer={"minutes": max(1, round((b['end'] - time.time()) / 60)), "check": 0}, block=board())
    if how == "left": keep(); return out(f"{cap(left(b))}. You are on: {s[0]}", block=board())
    if how == "stop": return finish(b)
    if how == "stuck": return stuck_(b)
    if how == "other":
        if seen_all(b["skip"]): b["skip"] = [b["id"]]; keep(about="block", block=b); return out(f"That was everything I know of that is open. The first one was the best of it: {candidates()[0]['title']}. Say something else to go round again, or tell me what you would rather do.", follow=["Something else", "Stop"])
        tools_stop = b["skip"]; return start_block(max(10, round((b["end"] - time.time()) / 60)), None, tools_stop, True)
    if how == "again": keep(); return out(s[0], copy=s[2] or (mail_of(b)[0] if s[1] != "find" else ""), block=board())
    if how == "more": n = clock.minutes(re.sub(r"\b(?:more|another|add|plus)\b ?", "", t, flags=re.I)) or 10; b["end"] = max(time.time(), b["end"]) + n * 60; keep(about="block", block=b); return out(f"{n} more. {cap(left(b))}.", timer={"minutes": max(1, round((b['end'] - time.time()) / 60)), "check": 0}, block=board())
    if how == "found": first_mail(b, m["name"], m["fault"]); return next_step(b, "one business found")
    if how == "said": b["steps"][b["i"] + 1][0] = f"So: {low(t.strip(' .'))}. Do the smallest part of that now, rough is fine."; return next_step(b, t)
    if how in ("done", "next"):
        if s[1] == "find" and how == "done": keep(); return out("Good. Which business, and what is the fault? Like: Birch Lane Cafe, no menu on the phone.", block=board())
        if s[1] == "sent" and (how == "done"): b["sent"] = b.get("sent", 0) + 1
        return next_step(b, s[0])
FIND = re.compile(r"^(?:i (?:found|have|got) one[,:.]? |it'?s |the (?:shop|business|place) is |i (?:found|have|got|picked) )?(?P<name>[\w&'. -]{2,60}?)(?:\s*[,:;]\s*(?:and |but |they |the fault is )?|\s+(?:has|have|with)\s+)(?P<fault>.{3,200})$", re.I)
B_ = {k: re.compile(rf"^(?:{p})$", re.I) for k, p in {
    "stop": r"(?:ok(?:ay)? )?that'?s enough|stop(?: (?:it|here|now|the block|working|for (?:now|today|tonight)))?|(?:i'?m|we'?re|that'?s) (?:done for (?:now|today|tonight)|enough(?: for (?:now|today|tonight))?|it for (?:now|today|tonight))|enough|(?:end|finish|quit) (?:the block|it|here)|i (?:have to|gotta|need to) (?:go|stop)|call it a (?:day|night)",
    "done": r"(?:i'?m |it'?s |that'?s |all )?done(?: (?:with (?:it|that)|it))?|(?:i )?did (?:it|that)|finished(?: (?:it|that))?|got it done|(?:it'?s |i )?(?:just )?sent(?: (?:it|that|the \w+|him|her|them)){0,2}|(?:it'?s |it is )?out|check|ready", "next": r"next(?: (?:step|one))?|what'?s next|what now|go on|skip(?: (?:it|this|that)(?: (?:step|one))?)?|and now",
    "stuck": r"(?:i'?m |i am )?stuck(?: (?:here|on (?:it|this)))?|i (?:don'?t|do not) know(?: (?:how|what|where).*)?|i can'?t(?: (?:do (?:it|this)|find .*|think of .*))?|help(?: me)?|this is (?:hard|too hard)|i (?:don'?t|do not) (?:want to|feel like it)|i can'?t focus|i'?m distracted|(?:i'm )?not feeling (?:it|this)|i'm tired|this is boring",
    "other": r"(?:give me |no )*(?:something|anything) (?:else|quicker|shorter|smaller|easier|different)|(?:give me )?another one|not (?:that|this)(?: one)?|different (?:one|thing)|i don'?t want (?:that|this)(?: one)?", "again": r"(?:say (?:that|it) |what was that |the step )?again|what(?:'s| was| is) (?:the|my) step|repeat(?: (?:that|it))?|what am i (?:doing|on)|where (?:am i|were we|are we)",
    "why": r"(?:why|what(?:'s| is) the point)(?: (?:this|that|of (?:this|that|it)|am i doing (?:this|it)))?(?: one)?", "peek": r"what(?:'s| is| comes) after (?:this|that)|how many (?:steps )?(?:are )?left|what else is there after (?:this|that)", "pause": r"(?:wait|hold on|hang on|pause|one (?:sec|second|minute)|give me a (?:sec|second|minute)|be right back|brb)(?: (?:the (?:block|timer)|it|a (?:sec|second|minute)))?|(?:wait,? |hold on,? )(?:some(?:one|body)|the|my|i)(?:'s|'m| ).{2,40}|(?:some(?:one|body)(?:'s| is) at the door)", "resume": r"(?:i'?m |i am )back|resume|carry on|(?:let'?s )?(?:keep going|continue)|where were we",
    "left": r"how (?:long|much time)(?: (?:is|do i have))?(?: left)?|time(?: left)?|how much (?:is )?left", "more": r"(?:add|plus) (?:another )?(?:\d+|five|ten|fifteen|twenty)(?: more)?(?: min\w*)?|(?:give me |i need |make (?:it|that) )?(?:\d+|five|ten|fifteen|twenty) more(?: min\w*)?|(?:\d+|five|ten|fifteen|twenty) min\w* more|more time"}.items()}


# ------------------------------------------------------------------ the honest coach
def week():
    from . import tools_work as TW; since = time.time() - 7 * DAY; A = store.find("task", scope="real", limit=3000); done = [t for t in A if t.get("status") == "done" and (C.epoch(t["ended"]) if t.get("ended") else t["at"]) > since]; L = store.meta("earn.log") or {}; bl = [b for b in L.get("blocks", []) if b["at"] > since]
    try: off = tools.TOOLS["put_off"]["fn"]({"agent": "jarvis", "mission": None, "step": None})["items"]
    except Exception: off = []
    late = [t for t in TW.open_() if TW.due(t) and TW.due(t) < time.time()]; return dict(done=done, open=TW.open_(), late=late, off=off, blocks=bl, min=sum(b["min"] for b in bl), sent=sum(b.get("sent", 0) for b in bl) + sum(n for at, n in L.get("told", []) if at > since), money=[t for t in done if MONEY.search(t["title"]) or t.get("client")])
def change_one(w):
    if w["off"]: return f"take \"{w['off'][0]['title']}\", which keeps moving, and do only its first ten minutes"
    if not w["sent"]: return "one first email to a business before anything else on a free evening. Everything else you do is preparation"
    if w["late"]: return f"finish or drop \"{w['late'][0]['title']}\" before you add anything new"
    if len(w["open"]) > 10: return f"cut the list. {len(w['open'])} open things is a wish list; pick three for the week"
    if len(w["blocks"]) < 3: return "three work blocks of 25 minutes this week, at the same hour"
    return "keep the hour you have, and ask one more business each time"
def finished():
    w = week(); D_ = w["done"]; keep(about="coach")
    if not D_ and not w["blocks"]: return out("On my list, nothing this week. Maybe you did things you never told me. If you did, say \"I finished\" and what it was; if not, let us do one small thing now.", follow=["Lock in", "What is slowing me down?"])
    say = (f"{n_(len(D_), 'thing')} finished this week: {'; '.join(t['title'] for t in D_[:3])}{f' and {len(D_) - 3} more' if len(D_) > 3 else ''}." if D_ else "No task finished.") + (f" {n_(len(w['blocks']), 'work block')}, {w['min']} minutes." if w["blocks"] else "") + (f" {n_(w['sent'], 'message')} sent to businesses." if w["sent"] else "") + ((" It had to do with money." if len(D_) == 1 else f" {len(w['money'])} of them had to do with money.") if D_ and w["money"] else " None of it had to do with money." if D_ else ""); return out(say, say + ("\n" + "\n".join(f"- {t['title']}" for t in D_[:12]) if len(D_) > 3 else ""), items=D_[:12])
def moods(k):
    w = week(); keep(about="coach"); n = len(w["done"]); last = cap(w["done"][-1]["title"]) if n else ""; seen = f"{n_(n, 'thing')} finished this week, the last one: {last}" if n else "somebody with a job who still sits down in the evening to build something"
    if k == "blunt": return out(f"{'You build and you prepare, and you do not ask. ' if not w['sent'] and not asked() else ''}{n_(n, 'thing') if n else 'Nothing'} finished this week, {n_(len(w['open']), 'thing')} still open. Money comes from the one step that feels uncomfortable: {change_one(w).split(". ")[0]}. Do that one first, and the rest may wait.", follow=["Do it now"])
    if k == "quitit": return out("Three things. Starting something new while the last one is half done. Making the page nicer before anybody has seen it. " + (f"And {w['off'][0]['title']}, which keeps moving: do ten minutes of it or strike it." if w["off"] else "And looking for a faster way: I checked them, and the list does not get better by looking again."))
    if k == "moreof": return out(f"Asking. {cap(change_one(w).split('. ')[0])}. It is the only thing here that can turn into money by itself.", follow=["Do it now"])
    if k == "low": return out(f"That is a hard word for a week. What I can see is {seen}. That is not what failure looks like. Want to tell me what happened today? Or one small thing together, ten minutes, and then you stop.", follow=["Something small", "Not tonight"])
    if k == "nothing": return out("Then today went to other people's things, and that happens with a job. Do not make it up at night. One thing tomorrow, before the rest gets to you, and tonight you only write down which.", follow=["What is the one thing I should do tomorrow?"])
    keep(ask={"do": "proud"}); return out(f"Good. {f'On paper: {last}. ' if n else ''}Write down what made it work, one line, so you can do it again on a bad day. What was it?")
def slowing():
    w = week(); L = []; keep(about="coach")
    if w["off"]: x = w["off"][0]; L.append(f"\"{x['title']}\" keeps coming back" + (f": moved {x['moved']} times" if x["moved"] else f": {n_(x['late_days'], 'day')} late"))
    if len(w["late"]) > 1: L.append(f"{len(w['late'])} things are late, and each one pulls at you")
    if not w["sent"] and not asked(): L.append("nobody has been asked to buy anything, so nothing can come back")
    if len(w["open"]) > 10: L.append(f"{len(w['open'])} things are open at once")
    if not w["blocks"]: L.append("I have no work block from this week, so I cannot see an hour that belongs to you")
    if not L: return out(f"Nothing I can see in your list. {n_(len(w['done']), 'thing')} done, none late. If it still feels slow, it is probably sleep or hours, and those I do not measure.")
    return out(f"From what I can see: {L[0]}" + (f". Also, {L[1]}" if len(L) > 1 else "") + f". One change to try: {change_one(w)}.", follow=["Do it now", "What did I finish this week?"])
CHORE = ((r"client|customer|invoice|proposal|e-?mail|deadline|\bdue\b|bill|rent", 3, "it is the only one somebody waits for"), (r"cook|dinner|eat|food|sleep|bed|meds|kids?|dog", 2, "that one keeps you going"), (r"gym|run|workout|train", 1, "a missed evening costs nothing, a bad night does"), (r"laundry|clean|dishes|vacuum|tidy|groceries|closet|garage", 0, "it waits, and it is the same tomorrow"))
def split_list(t): return [re.sub(r"^(?:the|a|an|my|some) ", "", x.strip(" .,"), flags=re.I) for x in re.split(r",| and (?:the |a |an |my )?|(?<=\w) (?=(?:a|an|the|my) )", t) if x.strip(" .,")]
def drop_one(t):
    m = DROPS.match(t); L = [x for x in split_list(m["l"]) if len(x.split()) < 6]
    if len(L) < 2: return None
    r = lambda x: next(((n, w) for p, n, w in CHORE if re.search(rf"\b(?:{p})", x, re.I)), (1.5, "")); L.sort(key=lambda x: -r(x)[0]); a, z = L[0], L[-1]; keep(about="drop", drop=L, ask=None)
    return out(f"Drop the {z}{': ' + r(z)[1] if r(z)[1] else ''}. Do the {a} first{', ' + r(a)[1] if r(a)[1] else ''}, ten minutes, then stop. " + (f"The {L[1]} only if there is anything left in you." if len(L) > 2 else ""), follow=["What if I only have an hour?"])
def lazy(S):
    w = week(); d = len(w["done"]); L = S.get("drop"); keep(about="coach")
    seen = f"I see {n_(d, 'thing')} finished this week" + (f" and {n_(len(w['blocks']), 'work block')}" if w["blocks"] else "") + ("" if d else ", and I only see what you tell me")
    return out(f"Tired and lazy are not the same. Lazy is a free evening, a clear head and still nothing. {seen}. " + (f"Do the {L[0]}, ten minutes, and then rest without a bad conscience." if L else "Test it: ten minutes on one small thing. If it goes, you were stuck, not lazy. If it does not, sleep."), follow=["Lock in", "What did I finish this week?"])
DROPS = re.compile(r"^.*?\b(?:i (?:still )?(?:got|have|need to do|gotta do)|there'?s(?: still)?)\b(?: still)?(?: to do)? (?P<l>.+?)[.,;?]* (?:what|which)(?: one)? (?:would you|should i|do i|can i) (?:drop|skip|leave|cut|do first)(?: tonight| today)?$", re.I)
def well():
    w = week(); keep(about="coach", ask={"do": "block", "id": ""}); d, m = len(w["done"]), len(w["money"])
    a = "Mixed" if d and not w["sent"] else "Yes, this week moved" if w["sent"] and d >= 3 else "Partly" if d or w["sent"] else "I cannot say yes from what I see"
    return out(f"{a}. {n_(d, 'thing') if d else 'Nothing'} done this week that I know of{f', {m} of them about money' if d else ''}, {n_(len(w['late']), 'thing') if w['late'] else 'nothing'} late, {n_(w['sent'], 'business', 'businesses') if w['sent'] else 'nobody'} asked. One change: {change_one(w)}. Shall we start on it now?", follow=["Yes, start", "What is slowing me down?"])


# ------------------------------------------------------------------ which part is it? No side effects: the page asks this first (planner.can)
AMT = r"\$? ?(?P<n>\d[\d,]*)(?P<k>k| ?thousand| ?grand)?(?: ?(?:dollars|bucks|usd))?"
AMT0 = re.sub(r"\?P<\w+>", "?:", AMT)
P = [(k, re.compile(p, re.I)) for k, p in (
    ("play", r"^$"),
    ("two", r"(?=.*\b(?:agency|site)\b)(?=.*\b(?:remote|job|work)\b)(?=.*\bdeposit\b).{60,}"),
    ("sleep", r"what (?:can|could|will) you (?:take off my (?:plate|hands|list)|do for me)(?: tonight| overnight)?|what (?:should|can|could) i (?:ask|have|give|get|tell|let) claude (?:to )?(?:do|make|work on)?(?: for me)?(?: tonight| overnight)?|(?:start |keep )?(?:work(?:ing)?|do|doing|find|make|making|build(?:ing)?|earn\w*) .{0,40}(?:makes?|earns?|making|earning|bring\w*) (?:me |us )?(?:some )?money (?:while|when) i(?:'m| am)? (?:sleep|asleep|at work).*|what (?:can|could|will) you (?:do|make|get done|work on)(?: for me)? (?:while|when) i(?:'m| am)? (?:sleep\w*|asleep|at work)(?: tonight)?|(?:can you )?(?:make|earn) (?:me )?(?:some )?money (?:while|when) i(?:'m| am)? (?:sleep\w*|asleep|at work|away|out).*|(?:how (?:do|can) i )(?:make|earn) (?:some )?money (?:while|when) i(?:'m| am)? sleep\w*"),
    ("money", rf"(?:how (?:would|do|can|could|should) (?:you|i|we) |help me |i (?:need|want|have) to |what(?:'s| is) the (?:best|fastest|quickest) way to |can (?:i|you|we) )(?:really )?(?:make|earn|get)(?: me)?(?: an?)?(?: extra| another| up to| around| about)? {AMT0}(?: extra| more)?(?P<by> (?:this|by|before|in|a|today|tonight|until|next|over|per|every) ?.{{0,24}}?)?(?: if you were me| in my place| from home| online| fast| quickly)*|i need {AMT0} (?:by|this|before|in) .{{2,24}}"),
    ("money0", r"how (?:would|do|can|could|should) (?:you|i|we) (?:make|earn)(?: some| more| extra| real| quick)* money(?: (?:this week|this month|tonight|today|online|from home|fast|quickly|on the side|at night|if you were me))*|(?:give me |any )?(?:ways|ideas) to make(?: some| more| extra)? money(?: .{0,20})?|money ideas"),
    ("fast", r"(?:which|what)(?:'s| is)? (?:the )?(?:fastest|quickest|easiest|soonest) (?:money|way to (?:make|earn|get) (?:some )?money|cash)(?: .{0,20})?|(?:fastest|quickest|quick|fast) (?:money|cash)"),
    ("out", r"what (?:is|did you|have you|was|got)(?: already)? rul(?:ed|e) out.*|what (?:should|would) (?:i|you) not do(?: for money)?|what (?:is a |are the )?scams?.*|why (?:not|no) (?:doordash|uber|surveys|driving|phone sales).*"),
    ("remote", r"(?:can you |could you )?(?:find|get|show|look for|search(?: for)?)(?: me)?(?: (?P<n>\d+|a|one|two|three|four|five|some|a few|any))? (?:good |real |easy |online |part[- ]time )*(?:remote|online|work[- ]from[- ]home|night) (?:jobs?|work|gigs?)(?: .{0,60})?|(?:any |are there )?remote (?:jobs?|work)(?: (?:for me|tonight|i (?:could|can) .{0,40}))?"),
    ("block", r"(?:let'?s |ok |come on,? )*(?:go (?:and )?(?:make|earn|get) (?:some |that |us )?(?:money|bread|cash)|do something (?:productive|useful|that (?:makes|pays|brings)(?: \w+)?))(?: (?:tonight|now|today))?|i have nothing (?:else )?to do(?: tonight| today| right now)?|(?:i'?m )?(?:at work )?(?:and )?on (?:my |a )?(?:lunch )?break(?:[,. ]+what (?:can|should) i do(?: now)?)?|(?:let'?s (?:do|start|go for) |start |do )?(?:another|one more|a new|the next) (?:block|round|session|one)(?: now)?|i(?:'?m| am) (?:exhausted|tired|wiped|beat|drained),? but i (?:want|need|have) to (?:make (?:some )?money|work|do something)|i only (?:have|got) (?P<t2>(?:an?|half an|\d+|five|ten|fifteen|twenty|thirty) ?(?:hours?|min\w*))(?: tonight| today| now)?|(?:let'?s|time to|i want to|wanna|help me|let us) (?:make|earn|get) (?:some |a little |us some |me some )?(?:money|paid|cash|bread)(?: (?:tonight|today|now|together|this evening|right now))*|(?:let'?s )?(?:lock(?:ed)? in|get to work|get (?:something|some work|stuff) done|do some work|work together|grind|start (?:a |the )?work (?:block|session)|work (?:block|session))(?: (?:tonight|now|today|with me|for .{2,30}|together))*|i(?:'ve| have)?(?: got| have)?(?: only| about| like| maybe| just)* (?P<t>(?:an?|half an|\d+|one|two|three|five|ten|fifteen|twenty|thirty|forty|forty[- ]five|sixty|ninety)(?: and a half)? ?(?:h|hours?|hrs?|min\w*))(?: (?:free|now|tonight|today|to (?:work|spare|kill|use)|before .{2,24}|left|right now))*(?:,? (?:what (?:should|can|do) (?:i|we) (?:do|work on)|let'?s (?:work|go|lock in)|make (?:it|them) count|use (?:it|them)))?(?: now| with (?:it|that|them))?|what (?:should|do|can) (?:i|we) (?:work on|do to make money|do for money)(?: (?:now|tonight|today|next|first|right now|this evening))*|(?:put me to work|give me (?:something|one thing) to (?:work on|do for money)|make me work)(?: now| tonight)?|start working on (?:something )?(?:that )?(?:makes|making) (?:me )?money(?: with me)?|what (?:should|can|do) i do with (?:my|this|the) (?:free )?(?:evening|time|hour|night|afternoon|morning)(?: tonight| today)?"),
    ("anext", r"(?:what(?:'s| is)|tell me|whats) (?:the |my )?next step (?:to|for|toward\w*|to get(?:ting)?) (?:a |the |my |an? )?(?:first |new )?(?:client|customer|agency)(?: client)?|(?:what(?:'s| is) next|what (?:do|should) i do(?: next)?) (?:for|with) (?:the |my )?agency|how (?:do|can|would) (?:i|we|you) get (?:my|a|the|our) (?:first |new )?(?:client|customer|website client)s?(?: .{0,30})?|who should i (?:hit up|contact|write to|email) first"),
    ("ideas", r"(?:give me |i need |any |what are )?(?:some |a few |three |3 |good |two |\d )*(?:ideas|ways)(?: on how| for how)? (?:to|for) (?:get(?:ting)?|find(?:ing)?|land(?:ing)?) (?:my |a |the )?(?:first |new |more )*(?:website )?(?:clients?|customers?)(?: .{0,30})?"),
    ("made", r"how much (?:money )?(?:did|have) (?:i|we) (?:actually |really )?(?:make|made|earn(?:ed)?)(?: (?:with|from|on) (?:the |my )?(?:agency|websites?|clients?))?(?: (?:this|last) week| so far| today)?|what (?:did|have) i (?:made?|earn(?:ed)?) (?:with|from) (?:the |my )?(?:agency|websites?|clients?)"),
    ("tomorrow", r"what(?: is|'s) (?:the )?(?:one|most important|first|best) thing (?:i should do|to do|for me)?(?: for)? ?tomorrow|what should i do (?:first )?tomorrow(?: evening| night)?"),
    ("target", r"how many (?:new )?(?:clients|customers|web ?sites|sites|sales) (?:do i need |would i need |does it take )?(?:to (?:sell to )?(?:make|earn|get|reach)|for) \$? ?(?P<n>\d[\d,]*)(?P<k>k)?(?: dollars| bucks)?(?: (?:a|per|each|every) month| monthly)?|(?:is|how long until i (?:make|earn|get to)|can i (?:make|earn|get to)|how (?:do|can) i (?:make|earn|get to)) \$? ?(?P<n2>\d[\d,]*)(?P<k2>k)?(?: dollars| bucks)? (?:(?:a|per|each|every) month|monthly)(?: (?:realistic|possible))?"),
    ("quitsum", r"how much (?:do|would|should) i (?:need|have) to (?:make|earn|have|save)(?: a month)? (?:to|before i|so i can) (?:quit|leave)(?: my (?:day )?job)?|when can i quit(?: my (?:day )?job)?"),
    ("sentmail", r"i (?:just )?(?:sent|wrote|e-?mailed)(?: out)? (?P<n>an?|one|two|three|four|five|six|seven|eight|nine|ten|\d{1,2})(?: (?:first|cold|more|new))? (?:e-?mails?|businesses|shops|messages)(?: to (?P<who>(?-i:[A-Z])[\w&'. -]{2,40}?))?(?: (?:today|tonight|just now|this evening))?"),
    ("blocksum", r"how many (?:work )?(?:blocks|sessions) (?:did i do|have i done|this week)(?: (?:this week|so far|today))?|what did (?:i|we) (?:do|get done|finish) in the last (?:block|session)|how did the last (?:block|session) go|what came out (?:of it|last time)"),
    ("sentsum", r"how many (?:e-?mails|businesses|shops|people) (?:have|did) i (?:sent?|write|written|ask(?:ed)?|contact(?:ed)?|e-?mail(?:ed)?)(?: (?:so far|this week|today|yet))?"),
    ("earnings", r"(?:how much|what) (?:could|can|would|will|do) (?:i|we) (?:make|earn)(?: a month)? (?:with|from|on|by) (?:the |my |an? )?(?:agency|websites?|web ?sites?|clients?).*"),
    ("howmany", r"how (?:many|long|much) .{0,40}\b(?:until|before|till|to get|for) .{0,14}(?:client|customer|yes|reply|answer)s?(?: .{0,20})?"),
    ("firstsay", r"what (?:(?:do|should|can) i|am i supposed to) (?:say|write|put) (?:in|on) (?:the|my|a) (?:first |cold )?(?:e-?mail|mail|message)(?: to (?:a|the) (?:business|shop|client|owner))?"),
    ("charge", r"(?:what|how much) (?:should|do|can|would|could) (?:i|we|you) (?:charge|ask|take|bill)(?: them| people| a client)?(?: for)? (?:a |an |the |my )?(?:simple |small |basic |one[- ]page |starter |normal |new )*(?:web ?)?(?:site|page|website)s?(?: .{0,30})?|what(?:'s| is) my (?:website |starter )?price(?: for (?:a )?(?:web)?site)?"),
    ("prop", r"(?:can you |help me )?(?:draft|write|make|create|prepare|put together)(?: me)?(?: a| an| the| up a)?(?: (?:one|1)[- ]page| short| quick| simple| website)* proposal(?: (?:for|to) (?:an? |the |my )?(?P<who>.+?))?(?: (?:that|who|which) (?:needs?|wants?|is looking for) (?P<need>.+?))?(?: (?:for|at) \$?(?P<price>\d[\d,]*)(?: dollars)?)?"),
    ("twoweeks", r"(?:make|give|write|build)(?: me)? (?:a |the )?plan (?:to|for) (?:get(?:ting)?|find(?:ing)?|land(?:ing)?) (?:my |a |the )?first (?:website )?client.*|(?:help me )?plan (?:out )?(?:how )?to get (?:my |a )?first client.*"),
    ("weekend", r"(?:help me )?(?:plan(?: out)?|build|make|finish|start|set up)(?: out)? (?:my |our )?(?:own )?(?:agency|business|web) ?(?:web ?)?(?:site|website|page|home ?page)?\b.*\b(?:weekend|saturday|sunday)\b.*"),
    ("finished", r"what (?:did|have) we (?:get|got|gotten|finish(?:ed)?|do|done)(?: done)?(?: (?:this week|tonight|today))?|what (?:did|have) i (?:finish(?:ed)?|get done|got(?:ten)? done|done|do|accomplish(?:ed)?|achieve[d]?)(?: (?:this|the past|in the last) week| so far this week)|what(?:'s| is| was) done this week"),
    ("blunt", r"(?:don'?t|do not) sugar ?coat(?: it)?|be (?:(?:brutally|really) honest|blunt)(?: with me)?|(?:give me |tell me )?the (?:hard|ugly|whole) truth|no (?:bs|excuses)"),
    ("quitit", r"what (?:should|can|do) i (?:stop|quit|drop)(?: doing)?|what is (?:a waste of|wasting) my time"),
    ("moreof", r"what (?:should|can|do) i (?:do|need to do) more(?: of)?"),
    ("low", r"i(?:'m| am| feel like| feel)(?: such)? (?:a |like a )?(?:failure|loser|useless|worthless|behind(?: in life)?|stupid|not good enough)|i(?:'m| am) (?:failing|going nowhere|wasting my life)"),
    ("nothing", r"i (?:worked|was busy|did stuff) all day (?:and|but) (?:got|have) nothing (?:done|to show)(?: for it)?|i got nothing done(?: today)?|today was a waste"),
    ("proud", r"i(?:'m| am) (?:really |so |pretty )?(?:proud of|happy with) (?:today|myself|what i did|this week)|today was (?:a )?(?:good|great)(?: day)?"),
    ("slow", r"what(?:'s| is| has been|s)? (?:slowing|holding|keeping|dragging) me (?:down|back|up)|(?:i keep|why (?:do|am) i(?: keep)?|i'?m) (?:procrastinat\w+|putting (?:things|everything|it) off)|why am i (?:so slow|not getting (?:anything|things|stuff) done|not making (?:any )?(?:money|progress)|stuck)|where am i wasting (?:my )?time"),
    ("lazy", r"(?:be honest(?: with me)?,? |honestly,? |tell me straight,? )?am i (?:just )?(?:being )?(?:so )?(?:lazy|a slacker|wasting my (?:time|life)|useless)(?: .{0,16})?"),
    ("well", r"(?:am i|how am i) doing (?:well|good|okay|ok|enough)(?: .{0,24})?|am i (?:on track|getting anywhere|making progress|good enough|productive)|how (?:can|do) i (?:do|get) better(?: (?:at (?:this|it|all this|life|work|business|everything)|this week|next week|this month|today|tomorrow|from here))?|be honest(?: with me)?,? (?:am i|how am i) doing.*"),
    )]
YES, NO = context.YES, context.NO
YES2 = re.compile(r"^(?:yes|yeah|yep|sure|ok|okay|do it|let'?s (?:do it|go|start|do that)|go)(?:[, ]+(?:please|start|now|do it|start (?:now|it)|let'?s (?:go|do it)|go ahead|put it on(?: the list)?))*$|^(?:start|do it now|start now)$", re.I)


BLOCK = dict(P)["block"]
WORKON = re.compile(r"^(?:let'?s |let us |i want to |i'd like to |i need to |time to |we should |can we |help me |i'?m going to )(?:sit down and )?(?:work|focus) on (?P<x>.+?)(?:,? for (?:like |about |around )*(?P<t>(?:an?|half an|\d+|one|two|three|five|ten|fifteen|twenty|thirty|forty[- ]five) ?(?:hours?|min\w*|hrs?)(?: or so)?))?(?: (?:now|tonight|today|together|with me))*$|^start (?:a |the )?(?:work )?(?:block|session) (?:on|for) (?P<y>.+?)(?:,? for (?P<u>(?:an?|half an|\d+|one|two|ten|fifteen|twenty|thirty|forty[- ]five) ?(?:hours?|min\w*|hrs?)))?$", re.I)
OCC = re.compile(r"^(?:help me )?(?:write|draft|make)(?: me)? (?:a |an |my )?(?:short |nice |little )?(?P<k>new year'?s?|birthday|christmas|get[- ]well|congratulations?|resignation|apology|sorry|thank[- ]you)(?: (?:text|message|note|card|letter|wish(?:es)?|email))?(?: (?:to|for) (?P<who>(?:my |our )?[\w'-]+(?: [A-Z][\w'-]+)?))?(?: (?:for|about) (?P<x>.+))?$", re.I)
LISTING = re.compile(r"^(?:help me )?(?:write|draft|make)(?: me)? (?:an? |the )?(?:short |good )?(?:listing|ad|sales? (?:post|text)|description|e-?bay (?:listing|text)|marketplace (?:listing|post)) (?:for|to sell) (?P<x>(?:my |the |an? |some )?(?!.*\b(?:agency|web ?site|job|page|business|client)\b)[\w][\w '-]{1,50}?)(?: (?:that )?i(?:'m| am| want to) sell(?:ing)?)?(?:,? (?:for )?\$? ?(?P<p>\d[\d,]*)(?: dollars| bucks)?)?$", re.I)
BIO = re.compile(r"^(?:help me )?(?:write|draft|make)(?: me)? (?:an? |the |my )?(?:short |good )?(?:bio|about(?: me| us)?(?: (?:page|text|section))?|profile(?: text)?|introduction)(?: (?:for|on) (?:my |the )?(?:agency|web ?site|page|instagram|linkedin|fiverr|upwork|profile|business))?$", re.I)
DM = re.compile(r"^(?:help me )?(?:write|draft|make)(?: me)? (?:an? |the )?(?:short |cold |first )*(?:linkedin|facebook|instagram|insta|fb)? ?(?:message|dm|note|e-?mail|mail) (?:to|for) (?:an? |the |some )(?:[\w-]+ ){0,3}(?:owner|shop|barber|baker|bakery|dentist|roofer|plumber|mechanic|salon|gym|restaurant|cafe|florist|garage|business)(?: owner)?(?: about (?:his|her|their|the) (?:web ?)?(?:site|page))?$", re.I)
TELL = re.compile(r"^(?:tell|let) (?P<who>my (?:friend|buddy|boss|mom|mum|dad|brother|sister|girlfriend|boyfriend|wife|husband|landlord|neighbor|coach|cousin|roommate)(?: (?-i:[A-Z])[\w'-]+)?)(?: know)?(?: that)? (?P<x>.{4,})$", re.I)
FIRSTMAIL = re.compile(r"^(?:help me )?(?:write|draft)(?: me)? (?:a|the|my) (?:first |cold )+(?:e-?mail|mail|message) (?:for|to) (?P<name>[\w&'. -]{2,60}?)(?:[,;:]| because| since| that|,? and) ?(?:they have |there is |their |they |it )?(?P<fault>.{3,200})$", re.I)
THEYSAY = re.compile(r"^(?:and |but |ok |so )*(?:what (?:if|when) )?(?:they|he|she|somebody|someone|the client|the owner) (?:say|says|said|tells? me|told me)(?: that)? (?P<x>(?:it'?s |they |he |she |i |we |no\b|not |too ).{2,120}?)(?P<y>)$", re.I)
COVER = re.compile(r"^(?:help me (?:with |write )?|write(?: me)? |draft(?: me)? )(?:a |my )?cover letter(?: (?:for|to) (?:a |an |the |this )?(?P<x>.+))?$", re.I)
FINISHED = re.compile(r"^i(?:'ve)? (?:just |finally )*(?:finished|completed|got done with) (?:the |my |a )?(?P<x>[\w][\w '&-]{2,80}?)(?: today| tonight| this week)?$", re.I)
def work_on(m):
    """the thing he named, not the one I would pick"""
    x = re.sub(r"^(?:the|my|our|a|an) ", "", (m["x"] or m["y"]).strip(), flags=re.I); g = m["t"] or m["u"] or ""; mins = min(180, clock.minutes(g) or 0) if g else 0
    if re.fullmatch(r"something|anything|stuff|it|this|that|things|work|money|making (?:some )?money", x, re.I): return start_block(mins)
    if re.fullmatch(r"(?:web ?site |web )?(?:agency|business|side hustle|clients?|getting (?:a |my )?(?:first )?clients?)", x, re.I): return start_block(mins, next((c for c in candidates() if c["id"] == "client"), None))
    W = set(re.findall(r"[a-z0-9]{3,}", x.lower())); hit = next((c for c in candidates() if W and W <= set(re.findall(r"[a-z0-9]{3,}", c["title"].lower()))), None)
    return start_block(mins, hit or {"id": "own", "title": cap(x), "why": "", "min": 25})
def occasion(m):
    k, who, x = m["k"].lower(), re.sub(r"^(?:my|our) (?:\w+ )?(?=(?-i:[A-Z]))", "", m["who"] or ""), (m["x"] or "").strip(" ."); me = store.meta("my_name") or ""; L = lambda *a: [{"t": t, "is": w} for t, w in a]
    if k == "resignation": return give_draft({**words.new("email", "", L(("I am leaving my position as [your job].", ""), ("My last day is [date].", ""), ("I will hand over my work properly, and I thank you for the time here.", "")), me, "Hello [name]"), "subject": "My resignation", "own": True}, "Before this goes out: have the next income signed, and check the notice period in your contract. The letter stays short on purpose.")
    if re.match("apology|sorry", k): lines = L((f"I'm sorry {'for' if re.match(r'(?:being|not|[a-z]+ing)', x) else 'about'} {x}." if x else "I'm sorry. [What happened, in one line.]", "main"), ("That was on me.", ""), ("[How you make it right, in one line.]", "")); why = "No excuse in it, that is what makes it work."
    elif "thank" in k: lines = L((f"Thank you for {x}." if x else "Thank you. [For what, in a few words.]", ""), ("It helped me.", "")); why = ""
    else: lines = L(*{"n": (("Happy New Year.", ""), ("I hope this one is good to you.", ""), ("Let's see each other soon.", "warm")), "b": (("Happy birthday.", ""), ("I hope today is a good one.", ""), ("[One thing you like about them, in your words.]", "")), "g": (("I heard you are not well.", ""), ("Get better soon, and tell me if you need anything.", ""))}.get(k[0], (("Merry Christmas.", ""), ("I hope you have a quiet, good day.", "")) if k.startswith("chr") else ((f"Congratulations{' on ' + x if x else ''}.", ""), ("You earned it.", "warm")))); why = ""
    return give_draft(words.new("text", who, lines, me), why)
NEWCLIENT = re.compile(r"^(?:add|create|make|save|set up|put in)(?: me)? (?:a |another |my )?(?:new )?client,?:? (?:called |named |whose name is )(?P<who>(?!who\b).+?)(?:,? with (?P<p>(?-i:[A-Z])[\w'-]+(?: (?-i:[A-Z])[\w'-]+)?))?$|^(?!)(?P<x>)", re.I)
WEB = r"(?:web ?site|web ?page|site|home ?page|landing page)"
NEWSITE = re.compile(rf"^(?:(?:can|could|will|would) you |let'?s |i (?:need|want)(?: you to)? |go ahead and )*(?:(?:start|build|make|create|design|do|draft|put together|whip up)(?: me| us)? )?(?:(?:a|the|another) )?(?:(?:new|quick|nice|draft|free|60[- ]second) )*{WEB} (?:for|called|named) (?P<a>.+)$|^(?P<b>(?!(?:i|we|who|what|which|he|she|it|they|my|everybody|every)\b).+?) (?:needs|wants) a (?:new )?{WEB}$|^new {WEB}:? (?:for )?(?P<c>.+)$", re.I)
def firm_of(x):
    """the name in "a new business called Juniper Cakes", "my client Juniper Cakes in Salem, they do cakes"; '' when no business is named"""
    x = re.sub(r"[,;.] ?(?:they|he|she|it|a |an |phone|in ).*$", "", x.strip(), flags=re.I); x = re.sub(r"^(?:(?:a|an|the|my|our|this|another) )?(?:(?:new|local|small) )*(?:clients?|customers?|business|company|shop|store|firm|place|barber(?: ?shop)?|bakery|restaurant|caf[eé]|salon)(?:,| (?:called|named)|:)? (?=\S)", "", x, flags=re.I) if re.search(r"^(?:a|an|the|my|our|this|another) |^(?:client|new) | (?:called|named) ", x, re.I) else x
    x = re.sub(r" in (?:the )?(?-i:[A-Z])[\w.-]+(?: (?-i:[A-Z])[\w.-]+)?$", "", x).strip(" ,.\"'")
    return "" if len(x) < 2 or len(x) > 60 or re.match(r"(?:a|an|my|our|me|us|him|her|them|it|this|that|some|any|every|free|sale|the (?:agency|planner|bot|dashboard|call|client|business|project)|agency|jarvis|kalshi|trading|clients?|\$?\d+)\b", x, re.I) else x
WHERE = re.compile(r"^(?:where (?:do|are) (?:we|i) (?:stand )?(?:with|on|at with)|where am i with|how (?:far|are) (?:are )?we (?:with|on)|what(?:'s| is) (?:the status|the state|going on|happening|new) (?:of|with|on|at|for)|status (?:of|on|for)|what do (?:we|you|i) (?:know|have) (?:about|on)|tell me about|show me) (?:my client |the client )?(?P<a>.+)$|^(?:how(?:'s| is)) (?P<b>.+?) (?:going|doing|coming along)$", re.I)
def client_of(x):
    """his own client by the full name, exactly as he added it, or '' """
    same = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower()); return next((c["name"] for c in store.find("company", scope="real", limit=5000) if c.get("stage") == "client" and c.get("name") and same(c["name"]) == same(x)), "")
def known(who): W = who.lower().split(); return any(all(w in f"{c.get('name')} {c.get('slug')}".lower() for w in W) for sc in ("real", "sample") for c in store.find("company", scope=sc, limit=5000))
def new_site(who):
    """a business nobody has on file yet: it goes on file with its name and nothing else, and its first page starts"""
    from agency import osm
    name = who if re.search(r"[A-Z]", who) else " ".join(w if w in ("and", "of", "the") and i else w[:1].upper() + w[1:] for i, w in enumerate(who.split())); same = lambda s: re.sub(r"[^a-z0-9]", "", str(s or "").lower()); p = next((x for x in store.find("contact", scope="real", limit=5000) if same(x.get("company")) == same(name)), None); slug = (p or {}).get("client") or osm.slug(name, 30); store.put("company", {"name": name, "title": name, "slug": slug, "stage": "draft"}, key=slug, client=slug, by="owner", source="said")
    r = tools.call("site_start", {"client": name}, "jarvis"); keep(about="site", ask=None)
    return out(("" if p else f"{name} is new, so I started with the name alone. ") + r["say"].replace(", No ", ", no ").replace(" and No ", " and no ").replace("there. No ", "there: no ") + f" It is a draft, it is not online, and what I do not know stays blank.", site=r.get("site"), follow=[f"Write the proposal for {name}"]) if r.get("ok") else out(r["say"])
def stop_talk(how, x):
    """who is never to be contacted (core/earn_stop.py)"""
    if how == "last":
        L = sorted(shops.log(), key=lambda y: -y["at"]); y = L[0] if L and time.time() - L[0]["at"] < 1800 else None
        if not y: keep(about="ask", ask={"do": "never"}); return out("Who? Say the name, the address or the number.")
        how, x = "stop", y["name"]
    if how == "stop":
        e, n = never.add(x); keep(about="never", ask=None); more = never.ways(e) if e["name"] else []
        return out(f"{never.label(e)} is off for good{', with ' + ' and '.join(more) if more else ''}. On the never-contact list as of now: no email, no call, no follow-up from here, whatever comes later." + (f" {n_(n, 'waiting email')} stopped." if n else ""))
    if how == "show":
        L = never.log(); keep(about="never"); return out(f"{len(L)} on your never-contact list: {'; '.join(never.label(e) for e in L[:6])}{f'; and {len(L) - 6} more' if len(L) > 6 else ''}." if L else "Nobody is on your own never-contact list yet. Say: never contact, and the name, the address or the number.", "\n".join(f"{never.label(e)}: {', '.join(never.ways(e) if e['name'] else []) or 'by name' if e['name'] else 'by address'}, since {e['day']}" for e in L))
    if how == "unknown": return out(f"{x} is not on your own never-contact list.")
    if how == "lift": keep(about="ask", ask={"do": "unstop", "id": never.label(x)}); return out(f"Only if they asked you to themselves. Did {never.label(x)} say you may write to them again?", follow=["Yes", "No"])
    keep(about="never", ask=None); return out(f"No. {never.said(x['name'], (x['site'] or [''])[0], (x['tel'] or [''])[0], (x['mail'] or [''])[0])} That goes first, so I write nothing and start nothing for them.")
def shop_talk(how, m):
    """the shops he talked to, by day (core/earn_shops.py). Nothing is sent and nothing goes on his list"""
    if how == "list":
        g = m.groupdict(); say, detail, L = shops.board(next((g[k] for k in "abc" if g.get(k)), "") or "today"); keep(about="shops"); return out(say, detail, follow=[f"Write the follow-up for {L[0]['name']}"] if L else [])
    if how in ("log", "said"):
        x, say = shops.note(m["who"], m["v"] if how == "log" else "talked to", m["rest"] or ""); keep(about="shops")
        if how == "log" and re.search("mail|wrote", m["v"], re.I): L = store.meta("earn.log") or {}; store.meta("earn.log", {**L, "asked": L.get("asked", 0) + 1, "told": [*L.get("told", []), [time.time(), 1]][-60:]})      # it counts as one business asked
        return out(say, follow=["Who do I follow up with this week?"] if x.get("next") else [])
    x = shops.find(m["who"] or m.groupdict().get("w2")); keep(about="shops")
    if how == "past": return out(f"{x['name']}: {'; '.join(h['how'] + ' ' + shops.spoken(h['day']) + (', ' + h['said'] if h['said'] else '') for h in x['hist'][-4:])}." + (f" Next: {shops.spoken(x['next'])}." if x.get("next") else " No next day."))
    if how == "drop": shops.save([{**y, "next": ""} if y["name"] == x["name"] else y for y in shops.log()]); return out(f"{x['name']} has no follow-up day any more. What happened stays noted.")
    if no := shops.may(x["name"]): return out(f"No words for {x['name']}. {no}")
    if x["state"] in ("no", "yes", "mailed2"): return out({"no": f"{x['name']} said no. I leave it there.", "yes": f"{x['name']} is a yes. Say: {x['name']} said yes to the starter site.", "mailed2": f"{x['name']} got one follow-up already. No more from us."}[x["state"]])
    kind, L = shops.lines(x)
    if not L: return out(f"Nobody was there, so there is nothing to write yet. Go by or call {shops.spoken(x['next']) if x.get('next') else 'at another hour'}. First sentence: I was here before and missed you. How do new customers reach you today?")
    return give_draft({**words.new(kind, x["name"], [{"t": t, "is": ""} for t in L], store.meta("my_name") or "[your name]", f"Hi {x['name']}"), "subject": f"Your page, {x['name']}"}, "One follow-up, no more than that. Your mailing address goes under it.")
HARDER = re.compile(r"^(?:(?:ok(?:ay)?|now|again|and)[, ]+)*(?:(?:make|do|try|be|give me|let'?s (?:do|try|go)|go|switch to|i want) )?(?:it |that |a |an |the |one )?(?:(?:harder|tougher|easier|friendlier|nicer|ruder|meaner)(?: one| customer| this time| now)?|next level|(?:easy|busy|hard|normal|friendly|rude|angry|tough) (?:customer|owner|one|level|mode)|level (?:1|2|3|one|two|three))$", re.I)
def plan(text, away=False):
    """-> (part, how, match) or None"""
    t = bare(text); S = state()
    if t == OVER: return "play", "over", None
    if s := never.plan(t): return "never", *s                                                                             # before everything: who is not to be contacted wins over every part that writes, calls or builds
    if in_role(S, text, t):
        if play.STOP.search(t): return "play", "stop", None
        if (n := HARDER.match(t)): return "play", "level", n
        if n := play.start(t): return "play", "start", n
        return "play", "say", None
    if S.get("play"): S = done_playing(S)
    if t and (c := cash_of(t, S.get("cash", "") if fresh(S, 900) and (not (away or S.get("away")) or S.get("cash") == "keepalive") else "")) and not re.search(r"\bbuy (?:it|one|them)\b", t, re.I) and not (c[0] in ("pricey", "gotyes") and theirs(text)): return "cash", c[0], c[1]
    if not t or brain.trade(text) and not (S.get("about") == "play" and re.search(r"web ?site|shop", t, re.I)): return None
    a = S.get("about") if fresh(S) and not (away or S.get("away")) else ""; b = S.get("block"); live = b and time.time() < b["end"] + 5400
    if s := play.start(t): return "play", "start", s
    if s := shops.plan(t): return "shops", *s
    if m := NEWCLIENT.match(t): return "client", "", m
    if (m := WHERE.match(t)) and client_of(m["a"] or m["b"]): return "status", client_of(m["a"] or m["b"]), None
    if (m := NEWSITE.match(t)) and (who := firm_of(m["a"] or m["b"] or m["c"])) and not known(who): return "newsite", who, None
    if m and re.match(rf"(?:a|an|some|another) (?:[\w-]+ )?{shops.TRADE[2:]}", m["a"] or "", re.I) and len(m["a"].split()) < 5: return "newsite", "", m
    if S.get("last_play") and a == "played" and re.match(r"(?:so )?(?:how did i do|how was (?:i|that)|(?:what(?:'s| is|s) )?my score|score me)\b.{0,20}$", t, re.I): return "play", "score", None
    if S.get("was_play") and a == "played" and (n := HARDER.match(t)): return "play", "level", n
    if re.search(r"better (?:opening|first) (?:line|sentence)|(?:opening|first) line (?:again|better)", t, re.I) and (S.get("was_play") or re.search(r"\bcall|sales|shop\b", t, re.I)): return "play", "better", None
    if S.get("was_play") and a == "played" and any(v[4] == S["was_play"]["shop"] for v in play.TRADES.values()) and (m := re.match(r"(?:ok |let'?s (?:do it |go )?)?(?:(?:try (?:it )?|practi[cs]e |call me |play )?again|one more time|once more|another round)(?:,? (?:but |and )?(?:be |make it )?(\w+(?: this time)?))?$", t, re.I)): return "again", "", m if m[1] else None
    if S.get("was_play") and a == "played" and re.match(r"what (?:should|could) i have (?:said|done|answered)(?: (?:instead|better|differently))?(?: .{0,24})?$|how (?:should|could) i (?:have )?sa(?:y|id) (?:the price|it)(?: better)?$", t, re.I): return "instead", "", None
    ask = S.get("ask") if fresh(S, 900) and not (away or S.get("away")) else None
    if ask:
        if YES2.match(t): return "yes", ask["do"], None
        if NO.match(t) or re.match(r"^(?:no|nah|not now|later|that'?s enough|no thanks|not tonight)\b[\w ,]{0,14}$", t, re.I): return "no", ask["do"], None
        if ask["do"] in ("never", "newsite") and len(t.split()) <= 8 and not never.ORDER.match(t): return "slot", ask["do"], None
        if ask["do"] in ("prop", "reply", "post", "proud") and not tools.TOOLS.get("") and len(t) > 1 and not re.match(r"(?:what|when|who|where|why|remind|open|show|set)\b", t, re.I): return "slot", ask["do"], None
        if ask["do"] == "next" and re.match(r"next(?: one)?$", t, re.I): return "yes", "next", None
    if live:
        for k, r in B_.items():
            if (m := r.match(t)) and not ((a != "block") and k in ("again", "left") and a): return "block", k, None
        st = b["steps"][b["i"]][1]
        if a == "block" and st in ("mail", "sent") and S.get("draft") and not re.match(r"(?:e-?mail|send|mail) ", t, re.I) and words.change(S["draft"], t): return "draft", "", None
        if a == "block" and st == "find" and (m := FIND.match(t)) and not re.match(r"(?:what|when|who|where|why|how|remind|open|show|set|add|write|is|are|do|can)\b", t, re.I): return "block", "found", m
        if a == "block" and st == "say" and len(t.split()) > 2 and not (tools.match(text) or re.match(r"(?:what|when|who|where|why|how|open|show)\b", t, re.I)): return "block", "said", None
    if a == "draft" and S.get("draft") and words.change(S["draft"], t): return "draft", "", None
    if S.get("draft") and re.search(r"\b(?:the|my|that) (?:text|email|mail|message|draft|post)\b", t, re.I) and fresh(S) and words.change(S["draft"], t): return "draft", "", None
    if a == "proposal" and S.get("proposal") and (re.match(r"(?:make|take|remove|delete|cut|drop|leave|without|add|put|mention|include|by |(?:it'?s )?for|\$?\d[\d,]{2,6}(?: dollars| bucks)?$|half|change|read|e-?mail|send|text|undo|what does it say|for )", t, re.I)): return "proposal", "", None
    if m := REPLY.match(t) or PASTED.match(t): return "reply", "", m
    if REPLY0.match(t): return "reply", "ask", None
    if a == "list" and S.get("list") and (m := L_["apply"].match(t)): return "list", "apply", m
    if DM.match(t) and (tools.match(text) or ("mail_write",))[0] == "mail_write": return "dm", "mail" if re.search(r"\be?-?mail\b", t, re.I) else "", None
    if words.draft(t): return None if re.search(r"thank[- ]you|\bposts?\b|caption", t, re.I) and not re.search(r"\bposts? (?:that|saying|to say)\b", t, re.I) and theirs(text) else ("write", "", None)
    if re.match(r"(?:help me )?(?:write|draft|make)(?: me)? (?:a |an |another )?(?:\w+ )?(?:post|caption)\b", t, re.I) and not theirs(text): return "topicpost", "", None
    if a == "list" and S.get("list"):
        for k, r in L_.items():
            if m := r.match(t): return "list", k, m
    if a == "draft" and S.get("list"):                              # a message for one of them was written in between: the list is still what "which pays best" means
        for k in ("hourly", "legit", "evenings", "others", "calls", "easy"):
            if m := L_[k].match(t): return "list", k, m
    if a == "topic" and S.get("topic"):
        for k, r in T_.items():
            if m := r.match(t): return "topic", k, m
    if S.get("saved") and re.match(r"what did (?:i|you) just (?:save|note|write down|keep)(?: in my notes)?$", t, re.I): return "saved", "", None
    bits = [x for x in re.split(r"[,.;]+ *| and (?=i have)", t) if x]
    if len(bits) > 1 and all(BLOCK.fullmatch(bare(x)) for x in bits): return "block", "", None
    if a in ("list", "coach") and re.match(r"(?:is there |do you have |got )?(?:anything|something|a) (?:faster|quicker|sooner)(?: way)?$", t, re.I): return "fast", "", None
    if a == "list" and re.match(r"(?:what|anything|is there anything) else$|(?:any )?other (?:ideas|ways)$|more (?:ideas|ways)$", t, re.I): return "others", "", None
    if (m := WORKON.match(t)) and not theirs(text): return "workon", "", m
    if (m := LISTING.match(t)) and not theirs(text): return "listing", "", m
    if BIO.match(t) and not theirs(text): return "bio", "", None
    if (m := OCC.match(t)) and not theirs(text): return "occasion", "", m
    if (m := TELL.match(t)) and not theirs(text) and words.draft(f"write a text to {m['who']} that {m['x']}"): return "tell", "", m
    if re.match(r"make (?:it|that) (?:a (?:bit|little) )?(?:funnier|funny|more fun|poetic|cooler|smarter|catchier|better)$", t, re.I) and S.get("draft") and a == "draft": return "draft", "taste", None
    if re.match(r"i (?:found|have|got) one[,:.]? \w", t, re.I) and (m := FIND.match(t)): return "mailto", "", m
    if m := FIRSTMAIL.match(t): return "mailto", "", m
    if (m := THEYSAY.match(t)) and not theirs(text): return "reply", "", m
    if (m := COVER.match(t)) and not theirs(text): return "cover", "", m
    if (m := FINISHED.match(t)) and not any(set(re.findall(r"\w{4,}", x["title"].lower())) & set(re.findall(r"\w{4,}", m["x"].lower())) for x in tasks()): return "log", "", m
    if a == "drop" and S.get("drop") and re.match(r"(?:and |but |so )?(?:what )?if i(?:'ve)? (?:only )?(?:got|have|had)(?: only)? .{1,24}$|i only (?:have|got) .{1,20}$", t, re.I): return "drop", "less", None
    if DROPS.match(t) and len(split_list(DROPS.match(t)["l"])) > 1: return "drop", "", None
    for k, r in P:
        if (m := r.fullmatch(t)): return None if k == "prop" and re.match(r"(?:write|prepare)\b.* (?:for|to) ", t, re.I) and not m["need"] and not m["price"] else (k, "", m)
    if re.match(r"(?:what|how|explain|tell me|compare|why|should i use|is it better|do i need)\b", t, re.I) and not re.search(r"\b(?:price|cost|mine|our|friday|edith)\b", t, re.I):
        for k, x in TOPIC.items():
            if x[1] and re.search(x[0], t, re.I) and (k in ("deposit", "good_site") or re.search(r"\b(?:explain|what(?:'s| is| are)|compare|better|how does)\b", t, re.I)) and (k != "good_site" or re.search(r"small business|customers|good|sell", t, re.I)) and (k != "builder" or re.search(r"\b(?:web ?)?sites?\b|website", t, re.I)): return "explain", k, None
    return None


OWN = {"short", "quit", "raise", "payday"}
def face(x):
    """what the page is told about the sentence (planner.can): "own" = about his job, his rent, his debts or a letter from there, and that never goes to an AI, with or without a key"""
    return "own" if x[0] == "cash" and x[1] in OWN or x[0] in ("draft",) and (state().get("draft") or {}).get("own") else x[0]
def theirs(text):
    """an older tool answers this sentence already (a letter to grandma, a caption, "compared to what?"): it keeps it"""
    h = tools.match(text); return bool(h)
def yes(S, do):
    a = S["ask"]; keep(ask=None)
    if do == "unstop":
        store.meta("earn.never", [e for e in never.log() if never.label(e) != a["id"]]); y = shops.find(a["id"]); shops.save([{**z, "state": "talked"} if y and z["name"] == y["name"] else z for z in shops.log()])
        return out(f"{a['id']} is off your own list. An address or a number that is on the agency's list stays there; that one is changed by hand.")
    if do == "block":
        L = [x for x in candidates() if x["id"] == a.get("id")] if a.get("id") else []; return start_block(0, L[0] if L else {"id": a.get("id") or "own", "title": a["title"], "why": "", "min": 25} if a.get("title") else None)
    if do == "next": return start_block(0, None, (S.get("last") or {}).get("skip") or (), True)
    if do == "tick": r = tools.call("task_done", {"task": a["id"]}, "jarvis"); return out(r["say"], sync=True)
    if do == "list3": d = (dt.date.today() + dt.timedelta(4)); r = store.put("task", {"title": cap(a["title"]), "status": "open", "due": d.isoformat(), "why": "Four days after the first email", "room": "agency"}, by="owner"); return out(f"On your list for {store.nice(dt.datetime(d.year, d.month, d.day), '%A')}: {r['title']}.", items=[r], sync=True)
    if do == "list": d = (dt.date.today() + dt.timedelta(1)).isoformat(); r = store.put("task", {"title": cap(a["title"]), "status": "open", "due": d, "why": "Next step of your work block", "room": "money"}, by="owner"); return out(f"On your list for tomorrow: {r['title']}.", items=[r], sync=True)
    return out("Good.")
def slot(S, do, t):
    if do == "newsite": keep(ask=None); return new_site(firm_of(t) or t.strip(" ."))
    if do == "never": keep(ask=None); return stop_talk("stop", t.strip(" ."))
    if do == "reply": keep(ask=None); return reply(t)
    if do == "proud": keep(ask=None); note_down(f"What worked: {t.strip(' .')}."); return out("Written down. On a bad evening ask me for your notes, and it is there.")
    if do == "post": keep(ask=None); return give_draft(words.draft(f"write a post that {t}") or words.new("post", "", [{"t": cap(t.rstrip('.')) + ".", "is": ""}]))
    a = S["ask"]; p = dict(a.get("p") or {}); k = a["step"]; x = t.strip(" .")
    if k == "price": m = re.search(r"\$? ?(\d[\d,]{1,6})\b(?! ?(?:st|nd|rd|th|days?|weeks?|am|pm)\b)", x); p["price"] = float(m[1].replace(",", "")) if m and float(m[1].replace(",", "")) >= 100 else 0; w = re.search(r"\b(?:by|before|until|in) (.+)$", x, re.I); p["by"] = (w[1] if w else "") if not (w and w[1].startswith("$")) else ""
    else: p["who" if k == "name" else "need"] = re.sub(r"^(?:it'?s |for |they (?:need|want) |a proposal for )+", "", x, flags=re.I)
    i = STEPS.index(k) + 1
    if i < len(STEPS): keep(about="ask", ask={"do": "prop", "step": STEPS[i], "p": p}); return out(ASKS[STEPS[i]])
    return give_proposal(proposal(**p))


AFTER = ["Practice again", "Make it harder", "Give me one better opening line"]
def go(text, away=False):
    x = plan(text, away); S = state(); t = bare(text)
    if not x: return None
    part, how, m = x
    if S.get("play") and part != "play": S = done_playing(S); store.meta("earn", S)                                        # he asked for something of mine: the customer is gone
    if part == "play":
        if how == "start": keep(about="play", play=m, ask=None, was_play=None); return out(play.opening(m), scene=m["shop"], follow=["Stop, how did I do?"])
        if how == "over":
            if S.get("play"): store.meta("earn", {**done_playing(S), "about": None, "away": True})
            return out("The practice is over.")
        if how == "better": return out(play.better(S.get("was_play")))
        if how == "score": r = play.verdict(S["last_play"]); return out(r["say"], r.get("detail", ""), follow=AFTER)
        if how == "level":
            p = S.get("play") or S.get("last_play") or {}; now = p.get("mood", "busy"); i = play.LEVELS.index(now) if now in play.LEVELS else 1; L = play.LEVELS[max(0, min(2, i + (1 if re.search("harder|tougher|next level", t, re.I) else -1)))] if re.search(r"harder|tougher|easier|next level", t, re.I) else play.level(t) or "busy"
            s = {**(p or play.scene_of(S["was_play"]["shop"])), "mood": L, "lines": [], "hung": ""}; keep(about="play", play=s, ask=None, was_play=None); return out(play.opening(s), scene=s["shop"], follow=["Stop, how did I do?"])
        s = S["play"]
        if how == "stop": keep(about="played", play=None, was_play={k: s[k] for k in ("shop", "wants")}, last_play=s); r = play.verdict(s); return out("Out of the role. " + r["say"], "Out of the role. " + r["detail"] if r.get("detail") else "", follow=AFTER, score=r["score"])
        a = play.hear(s, text)
        if s.get("hung"): keep(about="played", play=None, was_play={k: s[k] for k in ("shop", "wants")}, last_play=s); r = play.verdict(s); return out(f"\"{a}\" Out of the role. {r['say']}", f"\"{a}\"\n\nOut of the role. {r['detail']}", follow=AFTER, score=r["score"])
        keep(about="play", play=s); return out(a, scene=s["shop"])
    if part == "shops": return shop_talk(how, m)
    if part == "never": return stop_talk(how, m)
    if part == "client": r = tools.call("client_add", {"name": m["who"].strip(" ,.\"'"), "person": m["p"] or ""}, "jarvis"); keep(about="client", ask=None); return out(r["say"], follow=[f"Build a site for {m['who'].strip()}"])
    if part == "status": r = tools.call("project_status", {"project": how}, "jarvis"); keep(about="client", ask=None); return out(r["say"], r.get("detail", ""))
    if part == "newsite" and how: return new_site(how)
    if part == "newsite": keep(about="ask", ask={"do": "newsite"}); return out(f"What is {re.sub('^(?:a|an|some|another) ', 'the ', m['a'], flags=re.I)} called?")
    if part == "cash": keep(about="cash", cash=how, ask=None); return out(m)
    if part == "drop":
        if how == "less": L = S["drop"]; keep(); return out(f"Then only the {L[0]}. {cap(clock.length(clock.minutes(t) or 60))} is plenty: do it, close everything, and let the {' and the '.join(L[1:])} wait for tomorrow.")
        return drop_one(t)
    if part == "yes": return yes(S, how)
    if part == "no": keep(ask=None); return out("All right. It stays as it is.")
    if part == "slot": return slot(S, how, t)
    if part == "block" and how: return do_block(S, how, t, m)
    if part == "draft" and how == "taste": keep(); return out("That one needs the AI, and a joke in the wrong place costs more than no joke. Without it I can do shorter, warmer, more direct, or add a line of yours.", copy=words.show(S["draft"]))
    if part == "draft": return do_draft(S, t)
    if part == "proposal":
        if re.match(r"(?:e-?mail|send|text) ", t, re.I): p = S["proposal"]; x = proposal_text(p); return out("Not sent. I never send anything, and I have no address for them here. Open it in your mail with the button and press send yourself.", copy=x, apps=words_link("email", x, "Website"))
        if re.match(r"(?:read|what does it say)", t, re.I): x = proposal_text(S["proposal"]); keep(); return out(" ".join(x.split("\n")), x, copy=x)
        return proposal_change(S["proposal"], t) or out("I did not get that change. Name the price, the day, who it is for, or say take out, and what.")
    if part == "reply":
        g = (m["x"] or m["y"]) if m else ((context.given().get("paste") or {}).get("text") or "")
        if g: return reply(g)
        keep(about="ask", ask={"do": "reply"}); return out("Paste it here or read it to me, and I write the answer.")
    if part == "topicpost": keep(about="ask", ask={"do": "post"}); return out("What should people know after reading it? One sentence, the way you would say it.")
    if part in ("blunt", "quitit", "moreof", "low", "nothing", "proud"): return moods(part)
    if part == "workon": return work_on(m)
    if part == "occasion": return occasion(m)
    if part == "instead": return out("Something they get, before the number: \"People look you up on a phone and call from there. I make sure that works, and you see it before you pay.\" Then ask what a new customer is worth to them. When they ask for the price, say it in one breath, and stop talking.", follow=["Practice again"])
    if part == "again":
        s = play.scene_of(S["was_play"]["shop"], (play.level(m[1]) if m else "") or (S.get("last_play") or {}).get("mood", "busy"))
        keep(about="play", play=s, ask=None, was_play=None); return out(play.opening(s), scene=s["shop"], follow=["Stop, how did I do?"])
    if part == "tell": return give_draft(words.draft(f"write a text to {m['who']} that {m['x']}", store.meta("my_name") or ""))
    if part == "mailto": b = {}; first_mail(b, m["name"], m["fault"]); d = state()["draft"]; return {**give_draft({**d, "id": None}, "Your first email. True only if you really looked at their page."), "copy": words.show(d) + TAIL}
    if part == "cover": return give_draft(words.new("email", "", [{"t": x, "is": ""} for x in (f"I would like to apply for the {re.sub(r' (?:job|position|role)$', '', m['x'], flags=re.I)} job." if m["x"] else "I would like to apply for the [job].", "[What you do now, in one true line.]", "[One thing you did well that fits this job.]", "I work carefully, I answer fast, and I can start with a small paid task so you see how I work.")], store.meta("my_name") or "", "Hello"), "Keep it this short. The brackets have to be true, so they are yours.")
    if part == "log": r = store.put("task", {"title": cap(m["x"]), "status": "done", "ended": dt.datetime.now().astimezone().isoformat(timespec="seconds")}, by="owner"); return out(f"Written down as done: {r['title']}. It counts for this week.", items=[r], sync=True)
    if part == "others": W = [w for w in ways(["gig", "training", "tests", "bids"]) if w["id"] not in [x.get("id") for x in S["list"]]][:3]; return listing([item(w) for w in W], "Slower, but real.", sources=[link(w) for w in W])
    if part == "write": return give_draft(words.draft(t, store.meta("my_name") or ""))
    if part == "list": return do_list(S, how, m, t)
    if part == "topic": return do_topic(S, how, m)
    if part == "saved": keep(); return out(f"This one: {S['saved']}")
    if part == "explain": return topic(how)
    if part == "two": return two(t)
    if part == "sleep": return sleep_(t)
    if part == "money":
        g = m.groupdict(); w = re.search(AMT, t); n = float(w["n"].replace(",", "")) * (1000 if w["k"] else 1); by = t.lower(); return money(n, 1 if re.search("today|tonight|tomorrow", by) else 31 if re.search("month", by) else 7)
    if part == "money0": return money(0, 31 if "month" in t.lower() else 7)
    if part == "fast": return fastest()
    if part == "out": return ruled_out()
    if part == "remote": g = m.groupdict().get("n") or ""; return remote(min(5, int(g) if g.isdigit() else (nth(g) + 1 if nth(g) is not None else 3)))
    if part == "block": g = m.groupdict().get("t") if m else ""; return start_block(min(180, clock.minutes(g or t) or 0) if g or re.search(r"\b(?:hours?|min\w*|hrs?)\b", t, re.I) else 0)
    if part == "anext": return agency_next(t.lower().startswith("who"))
    if part == "ideas": return ideas()
    if part == "charge": return charge()
    if part == "made": r = tools.call("money_collected", {"month": ""}, "jarvis"); return out((r["say"] if r.get("ok") else "I have no payment from a client written down.") + " That is only client money I can see. Your paycheck is not in it.", follow=["Which is the fastest money?"], private=True)
    if part == "tomorrow": c = next(iter(candidates()), None); return out(f"One thing: {c['title']}. Why: {c['why']}. {c['min']} minutes. Say remind me tomorrow at 7 pm, with those words, and it is on your list.") if c else out("Nothing is open. So: one first email to one business.")
    if part == "target":
        B = book(); g = m.groupdict(); N = int((g["n"] or g["n2"]).replace(",", "")) * (1000 if g["k"] or g["k2"] else 1); up = lambda a, b: -(-a // b); s_ = up(N, B["setup"]); c_ = up(N, B["month"])
        return out(f"Arithmetic, not a forecast. {usd(N)} a month is {n_(s_, 'new site') + ' a month' if N * 2 > B['setup'] else 'one new site every ' + str(B['setup'] // N) + ' months'} at {usd(B['setup'])}, or {n_(c_, 'client')} on the {usd(B['month'])} plan, before tax and costs. Most likely a mix. " + ("How long it takes I cannot say: nobody has been asked, so there is no rate. Thirty emails give you one." if not asked() else "How long depends on your own rate, and every email you send makes that number better."), follow=["What is the next step to a client?"])
    if part == "quitsum": return out("Three numbers. What your month really costs, all bills in it. On top of that the tax, because nobody takes it off for you any more; ask a tax preparer once for your share. And three months of that sum put aside. When the side money has covered the first two for three months in a row, we talk about it. Tell me your bills, and I add them up here, on this device.")
    if part == "listing": x = re.sub(r"^(?:my|the|an?|some|old) (?=\w)", "", re.sub(r"^my old ", "old ", m["x"].strip(), flags=re.I), flags=re.I); return give_draft(words.new("post", "", [{"t": z, "is": ""} for z in (f"{cap(x)}{', ' + usd(int(m['p'].replace(',', ''))) if m['p'] else ', [price]'}.", "[Condition in one honest line, scratches too.]", "[Size, age, model number.]", "[Shipping and what it costs.] Ask me for more photos.")]), "Look up what the same thing really sold for before you set the price. The honest flaw in the text is what sells it without trouble later.")
    if part == "bio": B = book(); return give_draft(words.new("post", "", [{"t": z, "is": ""} for z in ("I build small websites for local businesses.", f"One price you know before we start: {usd(B['setup'])}, live in {B['days']} days.", "You talk to me the whole way, and you see it before it goes live.", "[One true line about you, like what you built last.]")]), "No years of experience and no client list in it, because there are none yet. That is fine.")
    if part == "dm" and how: b = {}; first_mail(b, "[the business]", "[the real fault you saw]"); d = state()["draft"]; return {**give_draft({**d, "id": None, "subject": "One thing on your page"}, "Put in the business and the fault you saw. Without a real fault it is spam."), "copy": words.show(d) + TAIL}
    if part == "dm": return give_draft(words.new("text", "", [{"t": z, "is": ""} for z in ("I looked at your page on my phone and noticed one thing: [the real fault you saw].", "I build small websites for local businesses, and I can show you how I would fix it, free, before you decide anything.", "Shall I send you a picture of it?")], store.meta("my_name") or "", "Hi [name]"), "Short, because it gets read on a phone. Look at their page first, the fault has to be real.")
    if part == "blocksum":
        w = week(); B_L = (store.meta("earn.log") or {}).get("blocks", []); b = B_L[-1] if B_L else None; keep(about="coach")
        if not b: return out("No block yet. Say lock in, and the first one starts.", follow=["Lock in"])
        return out(f"{n_(len(w['blocks']), 'block')} this week, {n_(w['min'], 'minute')} in all. The last one: {b.get('title') or 'no title'}, {n_(b['min'], 'minute')}, {n_(b.get('steps', 0), 'step')} done.")
    if part in ("sentmail", "sentsum"):
        L = store.meta("earn.log") or {}
        if part == "sentmail":
            n = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}.get(m["n"].lower()) or int(m["n"]); who = (m["who"] or "").strip(" .")
            if who and shops.shoplike(who): shops.note(who, "e-mailed")
            store.meta("earn.log", {**L, "asked": L.get("asked", 0) + n, "told": [*L.get("told", []), [time.time(), n]][-60:]}); tot = len(asked()) + L.get("asked", 0) + n; keep(about="coach", ask={"do": "list3", "id": "", "title": f"follow up with {who or 'the businesses I wrote to'}, once"})
            return out(f"Counted. {n_(tot, 'business', 'businesses')} asked so far{', and after thirty you know your own rate' if tot < 30 else ', enough to look at your own rate now'}. In four days comes one follow-up. Shall I put it on your list?", follow=["Yes", "No"])
        n = len(asked()) + L.get("asked", 0); return out(f"{n_(n, 'business', 'businesses')} that I know of. {'Tell me when you send more, and I keep the count.' if n else 'If you sent some without me, say: I sent, and the number.'}", follow=["What is the next step to a client?"])
    if part == "earnings": B = book(); return out((f"Arithmetic, not a forecast: one client is {usd(B['setup'])} once and {usd(B['month'])} a month. Two new ones a month would be {usd(2 * B['setup'])}, and after half a year the monthly part alone would be {usd(12 * B['month'])}. " + ("" if clients() else "Today it is zero, because nobody has paid yet.")).strip(), follow=["What is the next step to a client?"])
    if part == "howmany": n = (store.meta("earn.log") or {}).get("asked", 0) + len(asked()); return out((f"You have asked {n} so far. " if n else "I have no number of yours, because nobody has been asked. ") + "Expect most to say nothing. Ten tell you whether the email gets any answer, about fifty give you your own rate. So count emails, not clients: ten a week is a plan you can keep.", follow=["What do I say in the first email?"])
    if part == "firstsay": return out("Four lines. What you saw on their page, one real fault. What it costs them. What you do, and that you show the fix first, free. One question they can answer with yes. No price, no flattery, your name and address under it. Give me a business and its fault, and I write it.", follow=["Lock in"])
    if part == "prop":
        g = m.groupdict(); w = (g["who"] or "").strip()
        if not w: keep(about="ask", ask={"do": "prop", "step": "name", "p": {}}); return out(ASKS["name"])
        return give_proposal(proposal(w if re.match(r"(?-i:[A-Z])", w) else f"your {w}" if False else w, g["need"] or "", float(g["price"].replace(",", "")) if g["price"] else ""))
    if part == "weekend": return weekend()
    if part == "twoweeks": return listing([dict(x) for x in TWOWEEKS], "Two weeks, about half an hour an evening. It gets you asked-for answers, not a sure client.", "After thirty emails you know more than any plan.")
    if part == "lazy": return lazy(S)
    return {"finished": finished, "slow": slowing, "well": well}[part]()


@tool("work_say", "Work and money together: a work block, honest money ideas, the agency's next step, a proposal, a rehearsal, a text changed line by line, how the week really went", PLAN, "write", {"text": T, "away": {"type": "boolean"}}, need=["text"])
def work_say(ctx, text, away=False):
    r = go(text, bool(away))
    if r is None: raise Refused("That is not about the work we were on.", "bad_input")
    return {k: v for k, v in r.items() if v not in (None, "")}
@tool("shop_may", "Say if anything forbids writing to a business: your own word or a never-contact list", AG, "read", {k: {"type": "string", "maxLength": 120} for k in ("name", "site", "phone", "email")})
def shop_may(ctx, name="", site="", phone="", email=""): no = shops.may(name, site, phone, email); return {"say": no or "Nothing on file says no.", "may": not no, "why": no}
@tool("work_state", "What work is open between us: the block that runs, its step and its time", PLAN, "read", {})
def work_state(ctx): S = state(); b = S.get("block"); return {"say": f"{b['title']}: {left(b)}." if b else "No work block is running.", "block": board(), "about": S.get("about") or "", "at": S.get("at")}
