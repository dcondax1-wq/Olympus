"""One deal from the first email to the paid invoice (night 2027-01-01, team PAPER). He says what happened, JARVIS has the next words ready, he presses send. No AI needed.

    first     "write the first email to Fern Hill Dental, no menu on the phone"        sent      "I sent it" -> the day of the follow-up (day 3, day 7, then silence is the answer)
    price     "they said how much"        maybe   "they want to think about it until Friday"        dear   "they said it's too much"
    proposal  "write the proposal for Fern Hill Dental for the starter"                yes, agreement, invoice, second half: core/tools_deal.py and tools_paid.py
    thanks    "write the thank-you to Fern Hill Dental": with the ask for one name
    board     "show my deals": who, where it stands, what is next, how many dollars

Where a deal stands lives in the one log of shops he talked to (core/earn_shops.py, meta "earn.shops"); what was billed and paid is read from the papers themselves, never kept twice.
Prices only from agency/pricebook.json. Emails follow docs/COLD_CALLING_RULES.md: real name, postal address, a way out; what is missing stands as a marked blank. Nothing is sent from here, and no letter says there are clients already."""
import datetime as dt, re, time
from . import brain, context, earn_shops as shops, earn_stop as never, earn_words as words, store, tools, tools_deal as D, tools_money as MO
from .tools import Refused, tool

AG, T = "Agency", {"type": "string", "maxLength": 300}; FOLLOW = (3, 7); num = D.num
BLANK = {"me": "[YOUR NAME]", "name": "[YOUR BUSINESS NAME]", "address": "[YOUR MAILING ADDRESS]"}; SAW = "[WHAT YOU SAW ON THEIR PAGE]"
TELL = {"me": ("your name", "I sign my emails as"), "name": ("your business name", "my business name is"), "address": ("your mailing address", "my mailing address is")}
PRON = r"(?:they|them|he|him|she|her|it|this|that|this one|that one|(?:the|this|that|my) (?:client|customer|owner|shop|lead|deal|guy|lady|business))"
today = lambda: dt.date.today(); iso = lambda d: d.isoformat(); day_ = lambda s: dt.date.fromisoformat(s[:10])
def spoken(s):
    d = day_(s); n = (d - today()).days; return shops.spoken(s) if -2 < n < 7 else f"{d:%B} {d.day}"
def on(s): w = spoken(s); return w if w in ("today", "tomorrow", "yesterday") else f"on {w}"


# ------------------------------------------------------------------ which deal
def papers_of(name): return [r for r in D.papers() if r.get("client_name") and D.low(r["client_name"]) == D.low(name) and r.get("status") != "void"]
def known(w):
    """the name on file for his words, or ''. Nothing is guessed: two that fit are none"""
    w = re.sub(r"^(?:the|my) (?=\w)", "", str(w or "").strip(" .,!?\"'"), flags=re.I); q = D.low(w)
    if len(q) < 2: return ""
    if x := shops.find(w): return x["name"]
    L = {D.low(r["client_name"]): r["client_name"] for r in D.papers() if r.get("client_name")}; hit = [v for k, v in L.items() if k == q] or [v for k, v in L.items() if len(q) > 3 and k.startswith(q + " ")]; return hit[0] if len(hit) == 1 else ""
def now(name="", **more):
    """the deal we talk about, and the paper of it that waits for his tap"""
    if name: store.meta("deal.now", {"name": name, "at": time.time(), **more})
    return store.meta("deal.now") or {}
def waits():
    """what was made ready last and is not out yet -> {"kind", "id", "name"} or {}"""
    n = now(); return n if n.get("kind") and time.time() - n.get("at", 0) < 4 * 86400 else {}
def open_(): return [d for d in deals() if d["step"] not in ("done", "quiet")]
def current(most=6 * 3600):
    n = now()
    if n.get("name") and time.time() - n.get("at", 0) < most: return n["name"]
    L = open_(); return L[0]["name"] if len(L) == 1 else ""
def pick(who, **args):
    """his words -> the name; with none and several open deals he is asked"""
    w = (who or "").strip(" .,!?"); w = "" if re.fullmatch(PRON, w, re.I) else w
    if w: name = known(w) or D.firm(w)[0]
    else: name = current()
    if not name: L = open_()[:5]; raise Refused(f"Which one: {D.join([d['name'] for d in L])}?" if L else "Who is it for? Say the name of the business.", "which", slot="who", want="firm", args=args, choices=[{"id": d["name"], "title": d["name"]} for d in L])
    return name
def entry(name): return shops.find(name) or {"name": name, "state": "", "day": iso(today()), "next": "", "said": "", "hist": []}
def mark(name, how="", **k):
    """one more step of this deal, written down"""
    x = entry(name); x.update(k, at=time.time(), day=iso(today()) if how else x["day"])
    if how: x["hist"] = [*x.get("hist", []), {"day": iso(today()), "how": how, "said": k.get("said", "")}][-12:]
    shops.save([x, *[y for y in shops.log() if shops.flat(y["name"]) != shops.flat(x["name"])]]); return x
def gate(name):
    """his never-contact list goes before every letter"""
    if no := shops.may(name, email=entry(name).get("email", "")): raise Refused(f"No. {no} So I write nothing for them.", "denied")
def person(name): return D.firm(name)[2] or {}


# ------------------------------------------------------------------ the letter; a line can be a pair: the words, and what "shorter" leaves of them. The same shape as every other draft (core/earn_words.py), so "shorter", "warmer" and "add that ..." work on it
def who_am_i():
    try: from agency.os import leads as L; p = L.profile()
    except Exception: p = {}
    b = D.mine(); return {"me": p.get("your_name") or b.get("person") or store.meta("my_name") or "", "name": p.get("name") or b.get("name") or "", "address": p.get("postal_address") or b.get("address") or ""}
def sign(d):
    """his name, and under a sales email his address and the way out, always as they are today"""
    w = who_am_i(); v = lambda k: w[k] or BLANK[k]; d["me"] = f"{v('me')}\n{v('name')}" + (f"\n{v('address')}\n\nIf you do not want emails from me, answer \"no thanks\" and I will not write again." if d.get("cold") else ""); return d
def missing(t): return [k for k, v in BLANK.items() if v in t]
def letter(name, kind, subject, lines, cold=False, say="", x=None, **mark_):
    gate(name); p = person(name); d = sign({"kind": "email", "who": "", "greet": f"Hi {p['name'].split()[0]}" if p.get("name") else f"Hi {name}", "lines": [{"t": t, "is": ""} if isinstance(t, str) else {"t": t[0], "is": "", "less": t[1]} for t in lines], "end": "Thank you", "me": "", "subject": subject, "old": [], "par": True, "cold": cold, "deal": name, "step": kind})
    if mark_ or not shops.find(name): mark(name, **{"state": entry(name)["state"] or "ready", **mark_})
    return show(d, say)
def show(d, say=""):
    from . import tools_earn as E
    name, t = d["deal"], words.show(d); p = person(name); mail = entry(name).get("email") or p.get("email") or ""; old = d.get("id") and store.get(d["id"])
    r = store.put("draft", {"type": "mail", "title": f"{d['subject']}: {name}", "subject": d["subject"], "to": mail, "text": t, "body": t, "status": "draft", "sent": False, "deal": name}, **({"id": d["id"]} if old else {}), by="jarvis"); d["id"] = r["id"]
    E.keep(about="draft", draft=d, ask=None); now(name, kind=d["step"], id=r["id"]); gaps, saw = missing(t), SAW in t
    hole = " Tell me the one thing you saw, like: their menu does not open on a phone." if saw else f" Still blank: {D.join([TELL[k][0] for k in gaps])}." if gaps else ""; how = f" Say: {TELL[gaps[0]][1]}, and then yours." if gaps and not saw else ""
    from . import tools_quick as Q; ready = not (saw or d.get("cold") and gaps); link = Q.tap({"name": p.get("name") or name, "email": mail}, t, "mail", d["subject"])[0]          # a sales email without his address does not open in the mail (docs/COLD_CALLING_RULES.md, part 7)
    head = f"What did you see on their page? The first email to {name} waits for that." if saw and say.startswith("The first email") else say or "It is ready."; hole = " One thing they can check, like: their menu does not open on a phone." if saw else hole; return {"say": head + hole, "detail": f"{head}{hole}{how}\n\nSubject: {d['subject']}\n\n{t}\n\nNot sent. You press send.", "aloud": True, "read": True, "letter": {"id": r["id"], "subject": d["subject"], "text": t, "to": mail, "blank": [TELL[k][1] for k in gaps], "saw": saw}, "copy": t, "apps": [{"href": link["url"], "label": "Open in your mail"}] if ready else [], "visual": {"kind": "mail", "title": f"To {name}"[:40], "private": True, "data": {"to": mail or name, "subject": d["subject"], "lines": [" ".join(x.split()) for x in t.split("\n\n") if x.strip()], "missing": [*(["what you saw"] if saw else []), *(TELL[k][0] for k in gaps)]}}, "follow": ["I sent it", "Shorter"] if ready else []}


# what he saw, in a sentence they can check
FIX = [(re.compile(a, re.I), b) for a, b in ((r"\bdoesnt\b", "doesn't"), (r"\bdont\b", "don't"), (r"\bcant\b", "can't"), (r"\bisnt\b", "isn't"), (r"\barent\b", "aren't"), (r"\bwont\b", "won't"), (r"\bdidnt\b", "didn't"), (r"\btheres\b", "there is"), (r"\btheyre\b|\bthey'?re\b|\bthey are\b", "you are"), (r"\btheir\b", "your"), (r"\bthey(?:'ve| have| has)(?: got)?\b", "you have"), (r"\bthey\b", "you"), (r"\bthem\b", "you"), (r"\bits (?=(?:web|site|page|menu|phone|photo|button))", "your "))]
NOSITE = re.compile(r"^(?:that |because |since )?(?:(?:they|he|she|you|it) )?(?:(?:have|has|got|'ve got|with) )?(?:no|(?:don'?t|doesn'?t|do not|does not) (?:even )?have (?:a|any)|without an?) (?:web ?site|site|web ?page|page)(?: (?:at all|yet|of their own|online))?$", re.I)
VAGUE = re.compile(r"^(?:your |the )?(?:(?:web ?)?site|page) (?:is|looks|sucks?)(?: (?:so|really|very|kind of|pretty))? ?(?:bad|ugly|old|awful|terrible|horrible|outdated|dated|trash|garbage|crap\w*|shit\w*|cheap|weird|not (?:good|great))?$", re.I)
def saw(t):
    """-> "" (nothing to check in it), "none" (they have no site) or the sentence"""
    t = " ".join(str(t or "").replace("’", "'").split()).strip(" .,!?;:")
    if not t: return ""
    if NOSITE.match(t): return "none"
    t = re.sub(r"^(?:because|since|that|about(?: the fact that)?|and|but|how) ", "", t, flags=re.I)
    for a, b in FIX: t = a.sub(b, t)
    if NOSITE.match(t): return "none"
    if VAGUE.match(t) or re.fullmatch(r"(?:your )?(?:web ?)?(?:site|page)", t, re.I): return ""                          # an insult is no fault, and nobody answers one
    t = re.sub(r"^(?:the|your)? ?(?=(?:web ?site|site|page|menu|phone number|form|buttons?|photos?|pictures?|hours|prices)\b)", "your ", t, flags=re.I); t = re.sub(r"^no (?=\w)", "there is no ", t, flags=re.I)
    if not re.match(r"(?:your|you|there|the|it|on|when|half|some|all|nothing|one|two|a|an)\b", t, re.I): t = f"your website is {t}" if len(t.split()) < 4 and not re.search(r"\b(?:is|are|does|do|has|have)\b", t) else t
    return t[:1].upper() + t[1:] + "."


# ------------------------------------------------------------------ the eight letters
BUILD = "I build small websites for local businesses. I can make you a first draft for free, so you see it before you decide anything."
@tool("deal_email", "Write the first email to a business about one real thing seen on its page; he sends it himself", AG, "write", {"who": T, "saw": T})
def deal_email(ctx, who="", saw_="", **k):
    what = k.get("saw") or saw_; name = pick(who, **({"saw": what} if what else {})); gate(name); s = saw(what); x = entry(name)
    if x.get("first"): raise Refused(f"{name} got the first email {on(x['first'])}. Say: write the follow-up for {name}.", "bad_input")
    if s == "none": a = f"I looked for the website of {name} and did not find one."; sub, L = f"A website for {name}", [(f"{a} Somebody who finds you on a phone then has no page with your prices, your hours and a button to call.", a)]
    else: sub, L = "Your website on a phone" if re.search(r"phone|mobile|screen", s, re.I) else "Your website", [(f"I looked at your website and noticed one thing. {s or SAW} Somebody who wants to call or book may give up there.", f"I looked at your website and noticed one thing. {s or SAW}")]
    return letter(name, "first", sub, [*L, (BUILD, "I build small websites for local businesses. A first draft is free to look at."), "Shall I send it to you?"], True, f"The first email to {name} is ready.", state=x["state"] or "ready", saw=s)
@tool("deal_saw", "The one thing he saw on their page goes into the first email that waits", AG, "write", {"what": T}, need=["what"])
def deal_saw(ctx, what):
    w = waits()
    if not w: raise Refused("Which business is that? Say: write the first email to them, and what you saw.", "bad_input")
    if not saw(what): raise Refused("They need to be able to check it. What exactly did you see? Like: the menu does not open on a phone.", "bad_input")
    return deal_email(ctx, w["name"], what)
def price_lines():
    b, p = D.book(), D.price("starter"); a, z = D.halves("starter"); f = b["no_upfront"]
    return [f"The website is {num(p['setup'])} once: {num(a)} to start and {num(z)} on the day it goes live. That is up to {p['pages']} pages, live {p['days']} days after the first payment and your photos and texts.", f"After that it is {num(p['monthly'])} a month for hosting, updates and small changes.", f"If you would rather pay nothing at the start, it is {num(f['monthly'])} a month for {f['months']} months, and then {num(b['care_plan']['monthly'])} a month."]
def price_short(): p = D.price("starter"); a, z = D.halves("starter"); f = D.book()["no_upfront"]; return [f"{num(p['setup'])} once, {num(a)} of it to start.", f"Then {num(p['monthly'])} a month.", f"Or nothing at the start: {num(f['monthly'])} a month for {f['months']} months, then {num(D.book()['care_plan']['monthly'])} a month."]
@tool("deal_price", "They asked what it costs: the answer with the prices of the price book", AG, "write", {"who": T})
def deal_price(ctx, who=""):
    name = pick(who); p = D.price("starter"); return letter(name, "price", "What a website costs", ["Thank you for asking. Here is the price.", *[(a, b) for a, b in zip(price_lines(), price_short())], "Which of the two fits you better? I send you a one-page proposal, and you decide in peace."], False, f"{num(p['setup'])} once, then {num(p['monthly'])} a month. The answer to {name} is ready.", state="price", next="")
@tool("deal_dear", "They said it is too expensive: an honest answer that keeps the price", AG, "write", {"who": T})
def deal_dear(ctx, who=""):
    name = pick(who); b = D.book(); f = b["no_upfront"]; p = D.price("starter"); a, z = D.halves("starter")
    return letter(name, "dear", "An easier way to pay", ["I understand, and thank you for telling me.", f"You do not have to pay it at once. Nothing at the start, then {num(f['monthly'])} a month for {f['months']} months, hosting and small changes included. After that it is {num(b['care_plan']['monthly'])} a month.", f"Or in two halves: {num(a)} to start, and {num(z)} only when you have seen the finished site.", "Would one of these work for you?"], False, f"Keep the price, change the way they pay: {num(f['monthly'])} a month, nothing at the start. The answer to {name} is ready.", state="price", next="")
@tool("deal_maybe", "They want to think about it: a short answer, and the day to ask once more", AG, "write", {"who": T, "said": T})
def deal_maybe(ctx, who="", said=""):
    name = pick(who, **({"said": said} if said else {})); gate(name); own = shops.day_of(said); d = shops.work_day(own or today(), 0 if own else 3); x = mark(name, "maybe", state="maybe", next=iso(d), said=said.strip(" ."), nudged=0)
    return letter(name, "maybe", "Take your time", ["Of course, take your time. There is nothing you have to decide today.", f"I will ask once more {on(iso(d))}. If a question comes up before then, just answer this email."], False, f"{name} is up again {spoken(iso(d))}. A short answer is ready.")
def last_out(x): return next((h for h in reversed(x.get("hist", [])) if h["how"] in ("first", "follow", "price", "proposal", "agreement", "maybe", "talked")), None)
def nudge(name):
    """the words of the next follow-up, by what really happened -> (subject, lines, cold)"""
    x = entry(name); s, n = step(name), x.get("nudged", 0); when = lambda how: next((on(h["day"]) for h in reversed(x.get("hist", [])) if h["how"] == how), "the other day")
    if s == "mailed":
        if n: return "My last note about your website", ["This is my last note, so your inbox stays yours.", "If you ever want the free draft, just answer this email. It costs nothing to look at."], True
        fault = x.get("saw", ""); return "One more note about your website", [f"I wrote to you {when('first')} about your website." + (f" What I had noticed: {fault[:1].lower() + fault[1:] if not fault.startswith('I ') else fault}" if fault and fault != "none" else ""), "I can show you a first draft, free to look at. Shall I send it?"], True
    if s == "price": return "Your question about the price", [f"You asked what a website costs, and I answered {when('price')}.", "Is there something I can explain? If it is not the right time, just tell me."], False
    if s == "offer": return "The proposal for your website", [f"I sent you the proposal {when('proposal')}.", "Is there anything you would change? If it fits, answer yes, and I send the agreement and the first invoice."], False
    if s == "signing": return "The agreement", [f"I sent you the agreement {when('agreement')}. Did it arrive?", "If something in it is not clear, tell me, and I explain it. If it fits, answer \"I agree\" and I start."], False
    return "Your website", ["You wanted to think about the website, so I ask once more, as promised." if s == "maybe" else "Thank you for your time the other day.", "What would help you decide? If it is a no, that is fine too. Just tell me."], False
@tool("deal_follow", "Write the follow-up to a business, by what really happened; day 3 and day 7 after the first email, never a third", AG, "write", {"who": T})
def deal_follow(ctx, who=""):
    name = pick(who); gate(name); x = entry(name); s = step(name)
    if s in ("billed", "late", "second"):
        if s == "second" and not any(i["status"] == "sent" and b["got"] < b["total"] for i, b in bills(name)): raise Refused(f"The second half for {name} is not billed yet. When the site is live, say: {name} is live.", "bad_input")
        return D.pay_reminder(ctx, name)
    if s in ("ready", "") and (w := waits()) and D.low(w["name"]) == D.low(name): raise Refused(f"The first email to {name} is still here, as far as I know. If you sent it, say: I sent it.", "bad_input")
    if s in ("ready", ""): raise Refused(f"{name} has not heard from you yet. Say: write the first email to {name}.", "bad_input")
    if s == "quiet" or x.get("nudged", 0) >= 2: raise Refused(f"No more to {name}: they had the follow-up, and silence is an answer. On to the next one.", "bad_input")
    if s in ("yes", "signed", "building", "done"): d = deal(name); raise Refused(f"{name} needs no follow-up: {d['now']}. Next: {d['next']}.", "bad_input")
    if s == "no": raise Refused(f"{name} said no. I leave it there. On to the next one.", "bad_input")
    sub, L, cold = nudge(name); early = x.get("next") and day_(x["next"]) > today(); return letter(name, "follow", sub, L, cold, f"The follow-up to {name} is ready." + (f" Best sent {spoken(x['next'])}." if early else ""))
@tool("deal_thanks", "The thank-you to a client, with the ask for one name; he sends it himself", AG, "write", {"who": T})
def deal_thanks(ctx, who=""):
    name = pick(who); s = step(name)
    if s in ("mailed", "price", "maybe", "offer", "quiet", "ready", ""): L = ["Thank you for your time. I know a day in a business is full.", "Whatever you decide, I am glad we talked. If a question comes up, just answer this email."]; say = f"The thank-you to {name} is ready. I left out the ask for a name: that comes when the site is done."
    else: L = ["Thank you for trusting me with your website.", "If something on it does not work the way you want, tell me, and I look at it.", "One question: who is one other business owner you know that could use a better website? One name is enough, and I will say hello from you only if you are fine with that."]; say = f"The thank-you to {name} is ready, with the ask for one name."
    return letter(name, "thanks", "Thank you", L, False, say)
@tool("proposal_make", "Write the one-page proposal from the price book, as a paper to share", AG, "write", {"who": T, "what": T, "amount": T})
def proposal_make(ctx, who="", what="", amount=""):
    name = pick(who, **({"what": what} if what else {})); gate(name); _, slug, p = D.firm(name); k = D.pack(what) or D.deal(name, slug) or "starter"; x = entry(name); b, pr = D.book(), D.price(k); a, z = D.halves(k); c, cur = D.amount_of(amount); f = b["no_upfront"]; fault = x.get("saw", "")
    own = bool(c) and c != round(pr["setup"] * 100); total = c / 100 if own else pr["setup"]; h1 = round(total / 2, 2); cl = dict(D.clauses({"package": k}, D.mine()))
    parts = [*([("What you need", ["A website of your own: you have none yet, or I did not find it." if fault == "none" else f"What I noticed: {fault[:1].lower() + fault[1:]} That gets fixed first."])] if fault else []), ("What you get", [cl["What we build"][0], "Your web address is set up in your name."]),
        ("How you pay", [f"{num(h1)} to start, {num(total - h1)} on launch day, before the site goes live.", f"Then {num(pr['monthly'])} a month from launch day: hosting, updates, small changes." if k != "callengine" else f"Then {num(pr['monthly'])} a month, at least {pr['min_months']} months.", *([f"Or nothing at the start: {num(f['monthly'])} a month for {f['months']} months, then {num(b['care_plan']['monthly'])} a month."] if k == "starter" and not own else [])]),
        ("When", [f"Live {pr['days']} days after the first payment and your content." if pr.get("days") else "We start with the first payment and your content.", f"{b['revision_rounds']} rounds of changes before launch are included."]), ("What I need from you", [D.join([re.sub(r"^the ", "", n) for n in D.NEED[:4]])[:1].upper() + D.join([re.sub(r"^the ", "", n) for n in D.NEED[:4]])[1:] + "."])]
    same = next((r for r in papers_of(name) if r.get("proposal") and r["status"] == "draft" and not r.get("out")), None)
    r = store.put("draft", {"type": "quote", "proposal": True, "title": f"Proposal for {name}", "client_name": name, "person": (p or {}).get("name", ""), "package": k, "lines": [[D.SITE[k] + (f", up to {pr['pages']} pages" if pr.get("pages") else ""), total]], "total": total, "day": iso(today()), "status": "draft", "sent": False, "parts": parts, "notes": ["If it fits, answer yes, and I send the agreement and the first invoice."]}, **({"id": same["id"]} if same else {}), client=slug, by=ctx["agent"], source="said")
    mark(name, state=x["state"] if x["state"] in ("yes",) else "price" if x["state"] in ("price", "maybe") else x["state"] or "ready", pack=k); return D.give(r, f"The proposal for {name} is ready: {num(total)}" + (", your own price." if own else f", then {num(pr['monthly'])} a month."))


# ------------------------------------------------------------------ what happened
@tool("deal_sent", "He sent the letter or the paper that was ready: write it down, with the day of the next step", AG, "write", {"who": T, "kind": {**T, "enum": ["price", "proposal"]}})
def deal_sent(ctx, who="", kind=""):
    w = {"kind": kind, "name": pick(who), "id": ""} if kind else waits(); name = known(who) if who and not re.fullmatch(PRON, who.strip(), re.I) else w.get("name", "")
    if not w or D.low(w["name"]) != D.low(name or w["name"]): raise Refused("Nothing of mine waits to be sent" + (f" for {name}" if name else "") + ". Say: write the first email to, and the name.", "bad_input")
    k, name, t = w["kind"], w["name"], today(); x = entry(name); r = store.get(w.get("id") or ""); after = lambda n: iso(shops.work_day(t + dt.timedelta(n)))
    if k == "invoice": out = D.invoice_sent(ctx, (r or {}).get("number", "")); now(name); return out
    if r: store.put("draft", {"status": "sent", "sent": True, "sent_day": iso(t)}, id=r["id"], by="owner")
    if k == "first": mark(name, "first", state="mailed", first=iso(t), nudged=0, next=after(FOLLOW[0])); say = f"Noted. If {name} stays quiet, the follow-up is {spoken(after(FOLLOW[0]))}."
    elif k == "follow":
        n = x.get("nudged", 0) + 1; f = day_(x["first"]) if x.get("first") and step(name) == "mailed" else t; d = max(shops.work_day(f + dt.timedelta(FOLLOW[1])), shops.work_day(t + dt.timedelta(FOLLOW[1] - FOLLOW[0]))); last = n >= 2
        mark(name, "follow", nudged=n, next="" if last else iso(d)); say = f"Noted. That was the last one to {name}; now it is their turn." if last else f"Noted. One more {on(iso(d))}, and then no more."
    elif k in ("price", "dear"): mark(name, "price", state="price", nudged=0, next=after(3)); say = f"Noted. If {name} stays quiet, I bring it up {spoken(after(3))}."
    elif k == "maybe": mark(name, "answer"); say = f"Noted. {name} is up {spoken(x['next'])}." if x.get("next") else "Noted."
    elif k == "proposal": mark(name, "proposal", state="offer", nudged=0, next=after(3)); say = f"Noted. The proposal is with {name}. Next: ask them {spoken(after(3))}."
    elif k == "agreement": mark(name, "agreement", state="signing", nudged=0, next=after(2)); say = f"Noted. When {name} answers I agree, tell me: they signed."
    elif k == "thanks": mark(name, "thanks", next="", **({"thanked": iso(t)} if step(name) == "paid" else {})); say = "Noted. A name from them is the easiest next client."
    else: mark(name, k); say = "Noted."
    now(name); return {"say": say, "read": True}
@tool("deal_no", "They said no: the deal is closed, no follow-up", AG, "write", {"who": T, "said": T})
def deal_no(ctx, who="", said=""):
    name = pick(who); x, say = shops.note(name, "talked to", "said no" + (f", {said}" if len(said.split()) > 2 else "")); now(name)
    if papers_of(name): from . import tools_paid; off = tools_paid.no_note(ctx, name)["say"].split(".", 1)[1].split(" To try again", 1)[0]; say += off          # the plan that waits goes too, and an invoice that never went out is named
    return {"say": say, "read": True}
@tool("deal_signed", "They signed the agreement: next is the invoice for the first half", AG, "write", {"who": T})
def deal_signed(ctx, who=""):
    name = pick(who); L = papers_of(name); a = next((r for r in L if r.get("type") == "agreement"), None); mark(name, "signed", state="signed", next="")
    if a: store.put("draft", {"status": "signed", "signed_day": iso(today())}, id=a["id"], by="owner")
    i = next((r for r in L if r["kind"] == "invoice"), None); k = (a or {}).get("package") or D.deal(name, D.firm(name)[1])
    if i and i["status"] != "draft": d = deal(name); return {"say": f"{name} signed. {d['now'][:1].upper() + d['now'][1:]}.", "read": True}
    if not i and not k: D.which(f"Which one did {name} take: starter, 3D or call engine?", "what", who=name)
    r = D.give(i, "") if i else D.invoice_make(ctx, name, "", f"first half of the {D.SITE[k]}"); i = r["items"][0]; r["say"] = f"{name} signed. Next: send the invoice, {MO.usd(i['cents'], i['currency'])}." + r["say"].split(".", 1)[-1] * ("Still blank" in r["say"]); r["detail"] = f"{r['say']}\n\n{r['body']}"; return r
@tool("deal_yes", "They said yes: the agreement, the first invoice and the list of what we need, shown before it runs", AG, "write", {"who": T, "what": T})
def deal_yes(ctx, who="", what=""):
    name = pick(who, **({"what": what} if what else {})); gate(name); mark(name, "yes", state="yes", next="", **({"pack": D.pack(what)} if D.pack(what) else {})); now(name); return D.yes_plan(ctx, name, what or D.SITE.get(entry(name).get("pack", ""), ""))
@tool("deal_mail_at", "Keep the email address of a business for the letters to it", AG, "write", {"who": T, "email": T}, need=["email"])
def deal_mail_at(ctx, email, who=""):
    name = pick(who, email=email); e = email.strip(" .<>").lower()
    if not re.fullmatch(words_mail, e): raise Refused("That is not an email address. Say it like: their email is hello@example.com.", "bad_input")
    if no := never.said(email=e): raise Refused(f"No. {no}", "denied")
    x = mark(name, email=e, state=entry(name)["state"] or "ready"); w = waits(); d = draft_of(w) if w and D.low(w["name"]) == D.low(name) else None
    return show(d, f"Kept: {name} is at {e}.") if d else {"say": f"Kept: {name} is at {e}.", "read": True}
words_mail = r"[^\s@]+@[^\s@]+\.[a-z]{2,}"
def draft_of(w):
    from . import tools_earn as E
    d = E.state().get("draft") or {}; return sign(d) if d.get("deal") and d.get("id") == w.get("id") else None
@tool("deal_show", "Show the letter that waits again, with his name and address filled in", AG, "read", {"who": T, "send": {"type": "boolean"}})
def deal_show(ctx, who="", send=False):
    w = waits(); name = known(who) if who and not re.fullmatch(PRON, who.strip(), re.I) else w.get("name", "")
    if w and D.low(w["name"]) == D.low(name) and (d := draft_of(w)): return show(d, f"I never send. {'Open it in your mail and press send' if not missing(words.show(d)) else 'The email to ' + name + ' is right here'}." if send else f"The email to {name}.")
    r = next((r for r in store.find("draft", scope="real", limit=2000) if r.get("deal") and D.low(r["deal"]) == D.low(name)), None) if name else None
    if not r: raise Refused("No letter is waiting. Say: write the first email to, and the name.", "bad_input")
    t = r["text"]; return {"say": f"The last email to {r['deal']}{', sent ' + on(r['sent_day']) if r.get('sent_day') else ''}.", "detail": f"Subject: {r['subject']}\n\n{t}", "aloud": True, "read": True, "copy": t}


CHANGED = {"short": "Shorter", "warm": "Warmer", "firm": "Less sorry", "easy": "Less formal", "formal": "More formal", "add": "Added", "out": "It is out", "swap": "Changed", "back": "Back to the one before"}
@tool("deal_change", "Change the letter that waits: shorter, warmer, add or leave out a line", AG, "write", {"text": T}, need=["text"])
def deal_change(ctx, text):
    w = waits(); d = draft_of(w) if w else None; r = words.change(d, text) if d else None
    if not r or r[0] not in CHANGED: raise Refused("No letter of a deal is waiting. Say: show me the email to, and the name.", "bad_input")
    return show(sign(r[1]), f"{CHANGED[r[0]]}.")


# ------------------------------------------------------------------ where every deal stands: read from the log and the papers, never kept twice
def bills(name): return [(r, MO.settle(r)) for r in papers_of(name) if r["kind"] == "invoice"]
def step(name):
    """ready mailed price maybe offer yes signing signed billed late building second paid done quiet no never"""
    x = entry(name); s = x.get("state", ""); B = bills(name)
    if s == "never": return s
    if any(b["got"] for _, b in B) or any(i["status"] not in ("draft", "void") for i, _ in B):
        L = [(i, b) for i, b in B if i["status"] != "draft" and b["got"] < b["total"] and (i.get("due") or not b["got"])]
        if L: return "late" if any(i.get("due") and i["due"] < iso(today()) for i, _ in L) else "second" if any(i.get("part") == "rest" for i, _ in L) else "billed"
        if rest(name) > 0: return "building"
        return "done" if x.get("thanked") else "paid"
    if s == "no": return s
    if s in ("yes", "signing", "signed"): return s
    if B: return "yes"
    if s == "mailed2": return "quiet"
    if s in ("mailed", "price", "maybe", "offer") and x.get("nudged", 0) >= 2: return "quiet"
    return {"talked": "maybe", "showed": "maybe", "nobody": "maybe"}.get(s, s) or ("offer" if any(r.get("proposal") and r["status"] == "sent" for r in papers_of(name)) else "ready")
def rest(name):
    """cents of the one-time price that are not paid yet, from the package they took and what came in"""
    B = bills(name); k = next((i["package"] for i, _ in B if i.get("package")), ""); got = sum(b["got"] for _, b in B); billed = sum(b["total"] for _, b in B); return max((round(D.price(k)["setup"] * 100) if k and any(i.get("part") for i, _ in B) else billed), billed) - got
def worth(name):
    """(cents, is it only a guess?): what the papers say, or the starter price of the price book"""
    x = entry(name); B = bills(name); L = papers_of(name)
    if B: return rest(name) + sum(b["got"] for _, b in B), False
    q = next((r for r in L if r.get("type") == "quote" and r.get("total")), None)
    if q: return round(q["total"] * 100), False
    k = x.get("pack") or next((r["package"] for r in L if r.get("package")), ""); return round(D.price(k or "starter")["setup"] * 100), not k
def deal(name):
    """one deal as a line: where it stands, what is next, the words that do it, the day, the dollars"""
    x = entry(name); s = step(name); c, guess = worth(name); day = x.get("next", ""); ask = f"ask once more {spoken(day)}" if day and day_(day) > today() else "ask once more today"; fu = f"write the follow-up for {name}"; n = x.get("nudged", 0); B = bills(name); due = next((i for i, b in B if i["status"] != "draft" and b["got"] < b["total"]), None); left = MO.usd(MO.settle(due)["total"] - MO.settle(due)["got"]) if due else ""
    got = sum(b["got"] for _, b in B); w = waits(); fresh = w and D.low(w["name"]) == D.low(name)
    now_, next_, do = {"ready": ("not written to yet", "send the first email", "show the email" if fresh and w["kind"] == "first" else f"write the first email to {name}"), "mailed": (f"{'follow-up' if n else 'first email'} is out", ask, fu), "price": ("asked what it costs", ask if day else "send the price", fu if day else f"write the price for {name}"), "maybe": ("thinking about it", ask, fu), "offer": ("has the proposal", ask, fu),
        "yes": ("said yes", "send the agreement and the first invoice", f"show the agreement for {name}" if any(r.get("type") == "agreement" for r in papers_of(name)) else f"{name} said yes"), "signing": ("has the agreement", ask, fu), "signed": ("signed", "send the first invoice", f"show the invoice for {name}"), "billed": (f"has the invoice, {left}", f"money due {spoken(due['due'])}" if due and due.get("due") else "money due on launch day", f"{name} paid"), "late": (f"is late with {left}", "send the reminder", f"remind {name}"),
        "building": (f"paid {MO.usd(got)}", "finish the site, then bill the second half", f"{name} is live"), "second": (f"has the last invoice, {left}", f"money due {spoken(due['due'])}" if due and due.get("due") else "money due", f"{name} paid the rest"), "paid": ("paid in full", "say thank you and ask for one name", f"write the thank-you to {name}"), "done": ("done and paid", "nothing open", ""), "quiet": ("never answered", "leave it", ""), "no": ("said no", "leave it", ""), "never": ("must not be contacted", "leave it", "")}[s]
    if fresh and w["kind"] not in ("first",) and s not in ("done", "no", "never", "quiet"): next_ = {"invoice": "send the invoice that is ready", "agreement": "send the agreement that is ready", "proposal": "send the proposal that is ready", "thanks": "send the thank-you that is ready"}.get(w["kind"], "send the email that is ready")
    hot = s in ("late", "yes", "signed", "paid") or s in ("price",) and not day or bool(day and day_(day) <= today())
    return {"name": x["name"], "step": s, "now": now_, "next": next_, "do": do, "day": day, "cents": c, "guess": guess, "got": got, "hot": hot}
RANK = ("late", "signed", "yes", "price", "offer", "signing", "second", "billed", "building", "paid", "maybe", "mailed", "ready", "quiet", "done")
def deals():
    N = {shops.flat(x["name"]): x["name"] for x in shops.log() if x.get("state") not in ("no", "never")}
    for r in D.papers():
        if r.get("client_name") and r.get("type") != "receipt" and r.get("status") != "void" and not (entry(r["client_name"]).get("state") in ("no", "never") and r["status"] == "draft"): N.setdefault(shops.flat(entry(r["client_name"])["name"]), entry(r["client_name"])["name"])
    return sorted((deal(n) for n in N.values() if not never.said(n)), key=lambda d: (not d["hot"], RANK.index("maybe" if d["step"] == "mailed" else d["step"]) if d["step"] in RANK else 99, d["day"] or "9"))
STAGES = ["Email", "Price", "Offer", "Yes", "Half", "Live", "Paid"]; STAGE = {"price": 1, "offer": 2, "yes": 3, "signing": 3, "signed": 3, "billed": 3, "late": 3, "building": 4, "second": 5, "paid": 6, "done": 6}
def tile(d): return {"name": d["name"][:30], "value": d["cents"] / 100 if d["cents"] % 100 else d["cents"] // 100, "stage": STAGE.get(d["step"], 0), "stages": STAGES, "next": d["next"][:60], **({"when": spoken(d["day"])} if d["day"] else {})}
def picture(L): return {"kind": "deal", "title": "Your deals", "unit": "$", "private": True, "data": {"items": [tile(d) for d in L[:8]], "stages": STAGES}}
def one_line(d): return f"{d['name']}: {d['now']}. Next: {d['next']}. {MO.usd(d['cents'])}{' as a starter site' if d['guess'] else ''}." if d["step"] not in ("no", "never", "quiet") else f"{d['name']}: {d['now']}."
@tool("deal_board", "Every deal in one line: who, where it stands, what is next, how many dollars", AG, "read", {})
def deal_board(ctx):
    A = deals(); L = [d for d in A if d["step"] not in ("done", "quiet")]; Z = [d for d in A if d["step"] in ("done", "quiet")]; won = sum(d["got"] for d in A)
    if not L: return {"say": ("Nothing is open. " if A else "No deal yet. ") + "Say: write the first email to, the name, and one thing you saw on their page.", "detail": "\n".join(one_line(d) for d in Z) or None, "read": True, "deals": []}
    total = sum(d["cents"] - d["got"] for d in L); f = L[0]; say = f"{len(L)} open, {MO.usd(total)} if {'all say' if len(L) > 1 else 'they say'} yes." if not any(d["got"] for d in L) else f"{len(L)} open, {MO.usd(total)} still to come, {MO.usd(won)} is in."
    say += f" First: {f['name']}, {f['next']}."; return {"say": say, "detail": "\n".join([say, "", *(one_line(d) for d in L), *(["", f"Closed or quiet: {D.join([d['name'] for d in Z[:8]])}."] if Z else [])]), "aloud": True, "read": True, "deals": A, "visual": picture(L), "follow": [cap(d["do"]) for d in L[:2] if d["do"]]}
cap = lambda s: s[:1].upper() + s[1:]
@tool("deal_where", "Where one deal stands, what is next and how many dollars", AG, "read", {"who": T})
def deal_where(ctx, who=""):
    name = pick(who); d = deal(name); x = entry(name); now(name, **{k: v for k, v in now().items() if k in ("kind", "id") and D.low(now().get("name", "")) == D.low(name)}); H = [f"{D.soon(h['day'])}: " + {"first": "first email sent", "follow": "follow-up sent", "price": "price sent", "proposal": "proposal sent", "agreement": "agreement sent", "signed": "signed", "yes": "said yes", "maybe": "wants to think about it", "thanks": "thank-you sent"}.get(h["how"], h["how"]) + (f", {h['said']}" if h.get("said") else "") for h in x.get("hist", [])[-6:]]; say = one_line(d)
    return {"say": say, "detail": "\n".join([say, *([""] + H if H else [])]), "aloud": True, "read": True, "deal": d, "visual": {"kind": "deal", "title": name[:40], "private": True, "data": tile(d)}, "follow": [cap(d["do"])] if d["do"] else []}
@tool("deal_next", "Who needs words from him today: follow-ups that are due, a proposal, a late invoice; the best one first", AG, "read", {"span": T})
def deal_next(ctx, span=""):
    L = [d for d in deals() if d["hot"]]; later = sorted((d for d in deals() if not d["hot"] and d["day"]), key=lambda d: d["day"])
    if not L: return {"say": (f"Nobody today. {later[0]['name']} is next, {spoken(later[0]['day'])}." if later else "Nobody waits. One new first email is the next step: say the name and one thing you saw on their page."), "read": True, "deals": []}
    f = L[0]; now(f["name"], **{k: v for k, v in now().items() if k in ("kind", "id") and D.low(now().get("name", "")) == D.low(f["name"])}); say = f"{f['name']}: {f['next']}." + (f" Then {D.join([d['name'] for d in L[1:4]])}." if len(L) > 1 else ""); return {"say": say, "detail": "\n".join([say, "", *(one_line(d) for d in L)]), "aloud": True, "read": True, "deals": L, "visual": picture(L) if len(L) > 1 else None, "follow": [cap(f["do"])] if f["do"] else []}
@tool("deal_refused", "Somebody on the never-contact list is not filed as a client", AG, "read", {"who": T}, need=["who"])
def deal_refused(ctx, who): raise Refused(f"No. {never.said(who) or who + ' is on your never-contact list.'} So I did not file them as a client. If that changed, say: take {who} off the never-contact list.", "denied")
@tool("deal_money", "How much money is open with clients: invoices that are out, and deals that are not billed yet", AG, "read", {})
def deal_money(ctx):
    L = [d for d in deals() if d["step"] not in ("done", "quiet")]; B = [(d, sum(b["total"] - b["got"] for i, b in bills(d["name"]) if i["status"] not in ("draft", "void"))) for d in L]; owed = [(d, c) for d, c in B if c > 0]; more = sum(d["cents"] - d["got"] for d in L) - sum(c for _, c in owed)
    if not owed and not open_(): return MO.who_owes(ctx)
    say = (f"{MO.usd(sum(c for _, c in owed))} is open: {D.join([f'{d['name']} {MO.usd(c)}' for d, c in owed[:4]])}." if owed else "No invoice is open.") + (f" {MO.usd(more)} more if every open deal says yes." if more > 0 else ""); return {"say": say, "aloud": True, "read": True, "visual": picture(L) if L else None}
@tool("deal_practice", "Practice a sales call: a new customer with three levels, and a score at the end", AG, "write", {"level": T})
def deal_practice(ctx, level=""):
    from . import tools_earn as E
    return E.go(f"be {'an easy' if re.search('easy|friendly|nice', level, re.I) else 'a tough' if re.search('hard|tough|mean|rude|difficult|angry|grumpy', level, re.I) else 'a'} customer")


# ------------------------------------------------------------------ his words for it
W_ = r"(?:the |my )?(?P<who>[\w&'][\w&'. -]{0,48}?)"; ABOUT = r"(?P<rest>(?:their|they|they're|theyre|there|theres|there's|its|it's|no|the|his|her|he|she|has|have|dont|don't|doesnt|doesn't)\b .+)"; MK = r"(?:help me )?(?:write|draft|make|prepare|do|create|send|get|give|show)(?: me| them| him| her| up| out)?(?: ready)?"; MAIL = r"(?:e-?mail|mail|message)"; SITEWORD = re.compile(r"\b(?:web ?sites?|sites?|web ?pages?|pages?|phones?|mobile|menu|booking|google|online|load\w*|button|contact form)\b", re.I)
SAYS = r"(?:(?:just |have |has )*(?:said|says|say|told me|tell me|wrote|replied|answered|asked|asks|ask|texted|emailed|goes|went|wants?|wanted|is asking|are asking)(?: me| us| back)*(?: that)?)"
RX = {k: re.compile(rf"^(?:{p})$", re.I) for k, p in {
    "first": rf"(?!show|get|give|read){MK}(?: an?| the| my| another)? (?P<cold>(?:(?:first|cold|intro|introduction|opening|sales|outreach) )*){MAIL} (?:to|for) {W_}(?:(?:,|;|:| about| because| since| that)? {ABOUT})?",
    "first2": rf"(?:e-?mail|write(?: to)?|message|pitch) {W_}(?:,|;|:| about| because| that) {ABOUT}",
    "first3": rf"{W_} (?P<rest>(?:has no|has not got a|hasn'?t got a|does(?:n'?t| not) have a|have no|don'?t have a) (?:web ?site|site|page))(?:,| and|;|\.)? ?(?:so )?(?:please )?(?:write|e-?mail|draft|pitch|contact)(?: to)?(?: them| him| her)?(?: an? (?:first )?e-?mail)?",
    "price": rf"{W_} {SAYS} (?:how much(?: .*)?|what (?:does |do |would |will |is |are |it |that |you |i |the |my |your )*(?:cost|costs|charge|price|prices|rates?)\b.*|(?:about |for )?(?:the |a |my |your |our )?(?:price|prices|pricing|cost|quote|rates?)|what(?:'s|s| is) (?:the |my |your )?(?:price|cost)|to know (?:how much|the price|what it costs|the cost|what i charge).*)",
    "price2": rf"{MK}(?: an?| the| my)? (?:(?:answer|reply)(?: to| about)? (?:how much|the price|the price question|what it costs)|price(?: answer| e-?mail| reply| message)?|prices)(?: (?:for|to) {W_})?|what do i (?:say|answer|write|tell them) (?:when|if) (?:they|somebody|someone) asks? (?:how much|the price|what it costs).*|(?:send|tell|give) (?P<who2>them|him|her) (?:the |my |our )?prices?",
    "dear": rf"{W_} {SAYS} (?:(?:it'?s|that'?s|it is|that is|im|i'm|you'?re|they'?re|its|thats) )?(?:way |far |a (?:bit|little) |kind of |really )*(?:too (?:much|expensive|high|pricey)|out of (?:their|his|her|my|our) budget|(?:can'?t|cant|cannot) afford (?:it|that)|more than (?:they|he|she|i|we) (?:can|have|wanted).*)(?: for (?:them|him|her|me|us))?",
    "maybe": rf"{W_} (?:{SAYS} )?(?P<x>maybe\b.*|(?:they'?(?:ll|d| will| would)|he'?ll|she'?ll|i'?ll|we'?ll|(?:they|he|she) (?:will|would|want|wants|need|needs|have|has)(?: to)?|to|needs? to|has to|have to|will|is going to|are going to|gotta) (?:let (?:me|us|you) know|think|talk (?:to|with|it over)|ask (?:his|her|their|my|the)|sleep on|discuss|check with|get back|call (?:me |us |you )?back|come back|look at it|look into it|decide)\b.*|(?:to |about )?think(?:ing)? (?:about|on|over) it\b.*|not (?:sure|now|yet|right now)\b.*|(?:is |are )?(?:busy|on vacation|away)\b.*|(?:call|ask|try|write|come|email) (?:me |us |him |her |them |again |back )+(?:on |in |after |next |later|tomorrow|monday|tuesday|wednesday|thursday|friday).*|later|next (?:week|month|year|spring|summer|fall|winter)|(?:in|after) (?:a|two|three|four|the|january|february|march|april|may|june)\b.*)",
    "no": rf"{W_} (?:{SAYS} )?(?P<x>no|nope|no thanks|no thank you|not interested|(?:they|he|she)(?:'re|re|'s| are| is) not interested|(?:is|are|isn'?t|aren'?t|was|were) (?:not )?interested|they passed|passed)(?: thanks| thank you)?",
    "silent": rf"{W_} (?:still )?(?:never|has ?n'?t|have ?n'?t|did ?n'?t|has not|have not|did not|does ?n'?t|do ?n'?t)(?: even)? (?:answer(?:ed)?|repl(?:y|ied)|wr[io]t(?:e|ten)(?: back)?|respond(?:ed)?|get back|got(?:ten)? back|said anything|say anything)\b.*|(?:no|still no) (?:answer|reply|response|word) from {W_.replace('who>', 'who2>')}(?: yet)?|{W_.replace('who>', 'who3>')} (?:went|is|has gone) (?:quiet|silent|cold)|{W_.replace('who>', 'who4>')} ghosted me",
    "follow": rf"{MK}(?: an?| the| my| another| next| last| second)* follow[- ]?ups?(?: {MAIL}| text| note)?(?: (?:for|to|with) {W_})?|(?:please )?follow up with {W_.replace('who>', 'who2>')}",
    "prop": rf"{MK}(?: an?| the| my| our)? (?:one[- ]page )?proposal(?: (?:for|to) (?!(?:the |a )?(?:starter|3 ?-?d|signature|call ?engine)\b){W_})??(?:,? (?:for|with|of|at) (?P<what>(?:the |a )?(?:starter|3 ?-?d|signature|call ?engine)\b.*?))?(?:,? (?:for|at|of) (?P<amount>\$ ?[\d,.]+k?|[\d,.]+ ?(?:dollars|bucks|usd)))?",
    "signed": rf"{W_} (?:just |have |has )*(?:signed(?: (?:it|the (?:agreement|contract)))?|agreed(?: to (?:it|the (?:agreement|contract)))?|accepted the (?:agreement|contract)|(?:said|says|wrote|answered) i agree)",
    "yes": rf"{W_} (?:just |have |has )*(?:said|says|say|told me|wrote|answered|replied) (?:yes|yeah|ok|okay|sure|let'?s do it|lets do it|they'?re in|they want it|go ahead|they'?ll take it|sounds good)(?: to (?P<what>.+))?|{W_.replace('who>', 'who2>')} (?:want|wants|take|takes|took|went with|picked|chose) (?P<what2>(?:the |our )?(?:starter|3 ?-?d|call ?engine|signature)\b.*)|{W_.replace('who>', 'who3>')} (?:is|are) in|(?P<who4>they)'?re in",
    "thanks": rf"{MK}(?: an?| the| my)? thank[- ]?you(?: (?:note|{MAIL}|card|letter|text))?(?: (?:to|for) {W_})?|(?:please )?(?:say thank you to|thank) {W_.replace('who>', 'who2>')}|(?:ask|write) {W_.replace('who>', 'who3>')} (?:for|to) (?:an? |one |give me an? )?(?:referral|name|introduction|intro|recommendation|other names?)s?(?: of .*)?|ask {W_.replace('who>', 'who4>')} who (?:else )?(?:they know|needs .*)",
    "board": r"(?:(?:show|read|tell|give|list|open)(?: me)?(?: all)?(?: of)? |what(?:'s| is|s|s in| are)? (?:in |up with |going on with )?|how (?:are|is|r) |check )?(?:all )?(?:my|our|the)(?: open| website| current)? (?:deals|deal list|pipeline|sales pipeline)(?: (?:doing|looking|going|at|now|today))*|deals|pipeline|what deals (?:do i have|are open|have i got).*|where (?:do|are|is) (?:all )?(?:my|our|the) (?:deals|pipeline)(?: stand| at)?|how many deals (?:do i have|are open)?.*|how much (?:money )?is (?:in|on) (?:my |the )?(?:pipeline|table)|who am i (?:talking to|selling to|working on)",
    "money": r"(?:and )?how much (?:money |cash )?(?:is|do i have|do we have|have i got) (?:still )?(?:open|outstanding|unpaid|coming in|owed)(?: (?:from|with|by) (?:my |the )?(?:clients?|customers?|deals?))?(?: now| right now)?|how much (?:money )?(?:do|does) (?:my |the )?(?:clients|customers|people|everybody|everyone) (?:still )?owe me|what(?:'s| is) (?:still )?(?:outstanding|unpaid)",
    "where": rf"(?:where|how) (?:do|am|are|did) (?:i|we) (?:stand |at )?(?:stand|at|with|leave it)(?: with)? {W_}(?: now)?|what(?:'s| is|s) (?:up|next|happening|going on|the (?:status|story|latest)|new) (?:with|for|on) {W_.replace('who>', 'who2>')}|(?:how(?:'s| is|s) it going with|status of|update on|what happened with) {W_.replace('who>', 'who3>')}",
    "next": r"who (?:do|should|must|can) (?:i|we) (?:need to )?(?:follow[- ]?up with|write(?: to)?|e-?mail|get back to|check (?:in|back) with|chase|contact)(?: today| now| next| this week| tonight)?|who (?:needs|is due for) (?:a |an )?(?:follow[- ]?up|answer|e-?mail)(?: today| from me)?|(?:any|what|show|my|what are my)(?: me)?(?: my)? ?follow[- ]?ups?(?: today| due| for today| are due| do i have)?|(?:anyone|anybody) (?:to|i should|i need to) follow[- ]?up with(?: today)?|what (?:do|should) i send (?:today|now|next)|what(?:'s| is) next with (?:my |the )?(?:clients?|deals?|sales)",
    "show": rf"(?:show|read|open|see)(?: me)?(?: it| that)? ?(?:the |my |that )?(?:first |last |follow[- ]?up |price |thank[- ]you )?(?:{MAIL}|letter|follow[- ]?up|thank[- ]you|answer)(?: again)?(?: (?:for|to) {W_})?",
    "mailat": rf"(?:{W_}(?:'s|s)? )(?:e-?mail|mail)(?: address)?(?: is|:) (?P<email>\S+@\S+)|(?:send (?:it|that|this) to|(?:it|that) goes to|e-?mail (?:them|him|her) at) (?P<email2>[^\s@]+@\S+)",
    "practice": r"(?:(?:can|could|let'?s|lets|i (?:want|need|wanna) to?|help me|we)(?: you| we| i)? )?(?:practi[cs]e|rehearse|role ?play|train)(?: me)?(?: (?:an? |my |the |some |for an? )?(?:sales |cold |client |real |phone )*(?:calls?|pitch|selling|sales|talk))(?: (?:with|on) (?:me|you|an? (?P<level>easy|friendly|nice|busy|tough|hard|rude|mean) (?:one|customer|client|buyer|owner)))?(?: (?:now|please|tonight|today))?|(?:be|play|act like|pretend (?:to be|you are|you're)) (?:an? |my )?(?P<level2>easy|friendly|nice|busy|tough|hard|difficult|angry|grumpy|rude|mean) (?:customer|client|buyer)(?: (?:for me|now|please))?"}.items()}
SENT = re.compile(rf"^(?:(?:ok|okay|yes|yep|yeah|done|alright)[, ]+)*(?:(?:i|we) )?(?:have |'ve |just |already |finally )*(?:sent|e-?mailed|mailed)(?: (?:it|that|this|them|him|her|(?:the |my |that )?(?:first |cold |follow[- ]?up |price |thank[- ]you )*(?:{MAIL}|letter|note|proposal|agreement|contract|follow[- ]?up|thank[- ]you|answer|price|prices)))?(?: (?:out|off))?(?: to (?P<who>(?!me\b)[\w&'][\w&'. -]{{1,48}}?))?(?: (?:today|just now|now|already))?$|^(?:it|that|(?:the|my) (?:{MAIL}|letter|proposal|agreement|contract|follow[- ]?up|answer)(?: (?:to|for) (?P<who2>[\w&'][\w&'. -]{{1,48}}?))?)(?:'s| is|s| went) (?:sent|out|gone|on its way)(?: now| today)?$|^(?:mark|note) (?:it|that) (?:as |down as )?sent$", re.I)
TOLD = re.compile(r"^(?:(?:ok|okay|yes|so)[, ]+)*i (?:just |already |have )*(?:sent|gave|told|e-?mailed|texted) (?P<who>them|him|her|(?!(?:the|my)\b)[\w&'][\w&'. -]{1,40}?) (?:the |my |a )?(?P<what>prices?|proposal)$", re.I)          # by his own hand, without a letter of mine
ORDER = re.compile(rf"^(?:(?:ok|okay|yes|now)[, ]+)*(?:send|e-?mail|mail|shoot)(?: (?:it|that|this|them|him|her|(?:the |my )?(?:{MAIL}|letter|proposal|answer|follow[- ]?up)))(?: (?:off|out|now|over))*(?: to (?:them|him|her))?$", re.I)
GENERIC = re.compile(r"^(?:(?:put|add|move|set|book|schedule|remind|cancel|delete|change|push|shift|squeeze|fit) (?:the|a|an|my|me|it|that|in|up|them)|me|us|you|my|i|we|nobody|everybody|everyone|somebody|someone|people|mom|mum|dad|grandma|boss|teacher|doctor|landlord|wife|husband|girlfriend|boyfriend|sister|brother|friend|what|who|when|where|why|how|if|maybe|and|so|but|jarvis|edith|friday|claude|google|the (?:weather|market|bank|news|doctor|teacher|boss|landlord|police|court|email|mail|post)|market|weather)\b", re.I)
def bare(t):
    from . import tools_earn as E
    t = re.sub(r"^(?:(?:can|could|would|will) (?:you|u) |please |pls |i (?:want|need|would like|wanna) (?:you )?to |let'?s |go ahead and |now )+", "", E.bare(t), flags=re.I); return re.sub(r"(?: please| pls| for me| real quick| thanks| thank you)+$", "", t, flags=re.I)
def g(m, k):
    return next((v.strip() for n, v in m.groupdict().items() if v and re.fullmatch(rf"{k}\d?", n)), "")
BUSY = [False]
def first(text):
    """-> (tool, its words) or None. No side effect: the planner asks before it runs anything. Strict: a name nobody knows is mine only when the sentence is about a website or a price"""
    if BUSY[0]: return None                                                                                               # a check inside asks the tools again (tools.match)
    BUSY[0] = True
    try: return _first(text)
    except Exception as e: store.log("jarvis", f"tools_path could not read a sentence: {type(e).__name__}", level="warn"); return None
    finally: BUSY[0] = False
def _first(text):
    from . import tools_earn as E
    raw = " ".join(str(text or "").split()); t = re.sub(r"^(.{2,60}? (?:said|says|wrote(?: back)?|replied|answered|asked|texted)) ?[:,] ?[\"']?", r"\1 ", bare(raw)).strip(" \"?")
    if not t or len(t) > 300 or never.plan(t) or brain.trade(raw) and not SITEWORD.search(t): return None          # the never-contact list and the trade guard answer first
    if never.log() and re.search(r"\b(?:client|customer|lead|contacts?)\b", t, re.I) and (x := never.named(t)) and ((tools.match(t) or ("",))[0] in ("client_add", "contact_add", "lead_add", "yes_plan") or E.NEWCLIENT.match(t)): return "deal_refused", {"who": never.label(x)}
    S = E.state()
    if E.in_role(S, raw, E.bare(raw)): return None                                                                        # the practice customer is talking
    R = {k: m for k, r in RX.items() if (m := r.match(t))}
    if m := R.get("practice"): return "deal_practice", {"level": g(m, "level")}
    if "board" in R: return "deal_board", {}
    if "money" in R: return "deal_money", {}
    if "next" in R and (shops.log() or open_()): return "deal_next", {}
    asks = raw.rstrip().endswith("?") and "price" not in R; iffy = asks or bool(re.match(r"(?:if|when|what if|suppose|did|do|does|has|have|will|would|is|are)\b", t, re.I))
    w = waits()
    if not iffy and (m := TOLD.match(t)) and (x := "" if re.fullmatch(PRON, g(m, "who") or "them", re.I) else g(m, "who")) is not None and (known(x) if x else current()) and not (w and w["kind"] == m["what"].lower().rstrip("s")): return "deal_sent", {"who": x, "kind": m["what"].lower().rstrip("s")}
    if (m := SENT.match(t)) and w and not iffy:
        n = g(m, "who")
        if not n or re.fullmatch(PRON, n, re.I) or D.low(known(n)) == D.low(w["name"]): return "deal_sent", {"who": "" if re.fullmatch(PRON, n or "it", re.I) else n}
    if ORDER.match(t) and w and time.time() - w["at"] < 3 * 3600: return ("deal_show", {"send": True}) if w["kind"] not in ("invoice", "agreement", "proposal") else ("paper_show", {"id": w["id"], "send": True})
    if w.get("kind") == "first" and (d := draft_of(w)) and SAW in words.show(d) and not asks and re.match(r"(?:their|the|they|its|it's|theres|there|no|they're|i saw)\b", t, re.I) and len(t.split()) > 2 and not R: return "deal_saw", {"what": re.sub(r"^i saw (?:that )?", "", t, flags=re.I)}
    if not R and S.get("about") == "draft" and w and time.time() - w["at"] < 3 * 3600 and (d := draft_of(w)) and (r := words.change(d, t)) and r[0] in CHANGED: return "deal_change", {"text": t}
    ok = lambda n: bool(n) and not GENERIC.match(n)
    for k in ("first3", "first", "first2"):
        if not (m := R.get(k)): continue
        who, rest_ = g(m, "who"), g(m, "rest"); 
        if re.match(r"(?:an?|some|any) ", who, re.I): continue                                                            # "a dentist" is a kind of shop, not a shop
        pron = bool(re.fullmatch(PRON, who, re.I)); real = known(who) or not pron and ok(who) and (shops.shoplike(who) or (m.groupdict().get("cold") or k == "first3" or k == "first") and len(who.split()) > 1 and SITEWORD.search(rest_) or m.groupdict().get("cold"))
        if k == "first2" and not (known(who) or ok(who) and shops.shoplike(who)) or k == "first" and not m["cold"] and not rest_ and not known(who) or k == "first" and not m["cold"] and rest_ and not SITEWORD.search(rest_) or k == "first2" and not SITEWORD.search(rest_): continue
        if real and not re.match(r"(?:my|a|an|some)\b", who, re.I): return "deal_email", {"who": who, **({"saw": rest_ if k != "first3" else "no website"} if rest_ else {})}
        if pron and current() and (m.groupdict().get("cold") or rest_): return "deal_email", {"who": "", **({"saw": rest_} if rest_ else {})}
    def deal_who(n, loose=False):
        """-> the word to hand on, or None when it is nobody of his deals"""
        n = re.sub(r"^(?:a|an) ", "", n.strip()) if n else ""
        if not n or re.fullmatch(PRON, n, re.I): return "" if current() or open_() else None
        return n if known(n) or loose and ok(n) and shops.shoplike(n) else None
    if m := R.get("mailat"): n = deal_who(re.sub(r"'s$|^(?:their|his|her)$", "", m["who"] or "", flags=re.I)); return ("deal_mail_at", {"who": n, "email": m["email"] or m["email2"]}) if n is not None else None
    for k, name in (("price2", "deal_price"), ("prop", "proposal_make"), ("follow", "deal_follow"), ("thanks", "deal_thanks"), ("show", "deal_show"), ("where", "deal_where")):
        if not (m := R.get(k)): continue
        who = g(m, "who"); n = deal_who(who, k in ("price2", "prop")) if not re.match(r"(?:an?|some|any) ", who, re.I) else None
        if n is None and k == "prop" and ok(who) and len(who.split()) < 7 and not re.match(r"(?:a|an|the|my) ", who, re.I) and m["what"]: n = who
        if n is None or k == "show" and not (n or waits()) or k in ("show", "where", "thanks", "prop") and not n and not (who or current()): continue
        if k == "show" and not (w and (not n or D.low(known(n)) == D.low(w["name"]))) and not any(r.get("deal") and D.low(r["deal"]) == D.low(known(n) or current()) for r in store.find("draft", scope="real", limit=500)): continue
        return name, {"who": n, **({"what": g(m, "what")} if k == "prop" and g(m, "what") else {}), **({"amount": g(m, "amount")} if k == "prop" and g(m, "amount") else {})}
    if iffy: return None                                                                                                  # a question or an "if": nothing happened, nothing is written down
    lately = time.time() - now().get("at", 0) < 3600
    for k, name in (("signed", "deal_signed"), ("yes", "deal_yes"), ("price", "deal_price"), ("dear", "deal_dear"), ("no", "deal_no"), ("silent", "deal_follow"), ("maybe", "deal_maybe")):
        if not (m := R.get(k)): continue
        who = g(m, "who")
        if k in ("maybe", "no") and not known(who) and re.match(r"(?:push|move|bump|shift|reschedule|postpone|delay|put|call|text|email|finish|send|new (?:lead|client|customer))\b|.*\bremind me\b", who, re.I): continue          # "push call the dentist to next week": his own list, no client
        n = deal_who(who, k in ("price", "dear", "yes") or k == "maybe" and not shops.find(who))
        if n is None or k == "signed" and not any(r.get("type") == "agreement" for r in papers_of(known(n) or current())): continue
        if k == "yes" and (x := g(m, "what")) and not (D.pack(x) or SITEWORD.search(x) or re.fullmatch(r"(?:it|that|this|us|me|the (?:price|offer|proposal|draft|deal|plan|agreement|whole thing))", x, re.I)): continue          # "he said yes to the date"
        if not n and re.fullmatch(r"he|she|him|her", who, re.I) and not lately: continue                                  # one person, and no deal on the table: somebody else
        if k in ("signed", "silent", "maybe", "no", "yes", "dear") and not n and not current(): return (name, {"who": ""}) if open_() else None
        return name, {"who": n, **({"what": g(m, "what")} if k == "yes" and g(m, "what") else {}), **({"said": m["x"]} if k in ("maybe", "no") else {})}
    return None
def early_path(text): return first(text)
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_path"]; tools.EARLY.insert(0, early_path)
