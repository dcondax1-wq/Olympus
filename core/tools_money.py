"""The money desk: what he has, who owes him, what a job really earned. It reads and writes things down. It never moves money, pays, or logs in anywhere.
From a file his bank gave him (tools_accounts) or from his own words ("I paid $15 for Figma", "my savings are $4,000"). A number that is old, pending or missing is said, never filled in.
Everything here is private: brain.PRIVATE keeps it from every AI until he says to send it."""
import csv, datetime as dt, json, re, time
from . import connections as C, context as X, store, tools_accounts as A, tools_mail as M, when as clock
from .tools import Refused, tool

G, T, MONTH, DAY = "Markets and money", {"type": "string", "maxLength": 300}, {"type": "string", "maxLength": 40}, 86400
SMALL = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())} | {"a": 1, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100}
UNIT = {"k": 1e3, "thousand": 1e3, "grand": 1e3, "m": 1e6, "million": 1e6, "billion": 1e9, "hundred": 100}
AMT = r"(?:about |around )?[$€£]?\s?[\d][\d,]*(?:\.\d+)?(?:\s?(?:k\b|thousand|grand|m\b|million|billion))?(?: ?(?:dollars|bucks|euros?|pounds|usd|eur|gbp|cad))?|(?:a|one|two|three|four|five|ten|twenty|fifty|hundred)(?: hundred)? (?:hundred|thousand|grand|million|billion)(?: dollars)?"
CUR = {"€": "EUR", "euro": "EUR", "eur": "EUR", "£": "GBP", "pound": "GBP", "gbp": "GBP", "cad": "CAD"}; SIGN = {"USD": "$", "EUR": "€", "GBP": "£"}
EVERY = {"day": 365 / 12, "week": 52 / 12, "month": 1, "quarter": 1 / 3, "year": 1 / 12}
# what a payee is, and how sure that is. "ask" = sold to homes and companies alike, so only he knows
KINDS = (("Hosting and domains", "sure", r"hosting|hostinger|namecheap|godaddy|cloudflare|netlify|vercel|domain"), ("Software", "sure", r"figma|adobe|canva|notion|github|openai|anthropic|claude|chatgpt|google workspace|slack|zoom|dropbox|tradingview|ninjatrader"), ("Ads", "sure", r"google ads|meta ads|facebook|linkedin"),
         ("Trading fees", "sure", r"myfundedfutures|mffu|topstep|apex|evaluation|eval\b"), ("Payment fees", "sure", r"stripe fee|paypal fee|processing fee|bank fee|service charge"), ("Contractors", "likely", r"upwork|fiverr|contractor|freelanc"), ("Travel", "likely", r"uber(?! eats)|lyft|airline|hotel|parking|shell|exxon|gas\b|fuel"),
         ("Food", "likely", r"restaurant|cafe|coffee|starbucks|doordash|uber eats|grocer|pizza|\b(?:food|lunch|dinner|breakfast|brunch|snacks?|meals?|takeout|burgers?|tacos?|sandwich(?:es)?)\b"), ("Phone and internet", "ask", r"verizon|t-mobile|at&t|comcast|xfinity|phone|internet"), ("Mixed shop", "ask", r"amazon|walmart|target|costco|best buy|apple|staples|home depot"))
MOVE, BACK = re.compile(r"\btransfer|xfer|to savings|from savings|to checking|from checking|zelle to self|payment thank you|own account", re.I), re.compile(r"\brefund|returned|reversal|chargeback|credit back", re.I)
now = lambda: A._now(); today = lambda: now().date(); this = lambda: today().strftime("%Y-%m"); S = lambda k, **w: store.find(k, scope="real", limit=100000, **w)
day = lambda s: dt.date.fromisoformat(s[:10]); nice = lambda s: clock.say(dt.datetime.combine(day(s), dt.time()), False).split(" ", 1)[1] if s else "no date"; low = lambda s: " ".join(re.findall(r"[a-z0-9&]+", str(s).lower()))
def usd(c, u="USD"): return f"{'-' if c < 0 else ''}{SIGN.get(u, u + ' ')}{abs(c) / 100:,.2f}".removesuffix(".00")
TEEN = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())} | {w: i * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
def digits(t):
    """number words as digits: "one thousand five hundred" -> 1500, "fifteen hundred" -> 1500, "seven fifty" stays two words. One small word alone ("one invoice") stays a word"""
    w = "|".join([*TEEN, "hundred", "thousand"])
    def one(m):
        L = [x for x in re.findall(r"[a-z]+", m[0].lower()) if x != "and"]; all_ = n = 0; last = None
        if len(L) < 2 or not any(x in ("hundred", "thousand") for x in L) and not (len(L) == 2 and TEEN[L[0]] >= 20 and TEEN[L[1]] < 10): return m[0]
        for x in L:
            if x == "hundred": n = (n or 1) * 100
            elif x == "thousand": all_ += (n or 1) * 1000; n = 0
            else: n += TEEN[x]
        return str(all_ + n) + (" " if m[0].endswith(" ") else "")
    return re.sub(rf"\b(?:{w})\b(?:[ -]+(?:and )?(?:{w})\b)+", one, str(t), flags=re.I)
def cents(s):
    """"$1,500", "1.5k", "one million" -> (cents, currency) or a plain refusal"""
    t = digits(s).lower().strip(" ."); u = next((v for k, v in CUR.items() if k in t), "USD"); m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s?([a-z]+)?", t); n = float(m[1].replace(",", "")) * UNIT.get(m[2] or "", 1) if m else 1
    if not m:
        W = [w for w in re.findall(r"[a-z]+", t) if w in SMALL or w in UNIT]
        if not W: raise Refused(f"I see no amount in \"{s}\".", "bad_input")
        n = 0
        for w in W: n = (n or 1) * UNIT[w] if w in UNIT else n + SMALL[w]
    return round(n * 100), u
def month_of(s=""):
    """the words for a month -> "2026-12" """
    s = (s or "").lower().strip(" ."); t = today()
    if not s or "this month" in s: return this()
    if re.fullmatch(r"\d{4}-\d\d", s): return s
    if "last month" in s: return (t.replace(day=1) - dt.timedelta(1)).strftime("%Y-%m")
    M_ = [dt.date(2000, i, 1).strftime("%B").lower() for i in range(1, 13)]; i = next((i for i, m in enumerate(M_) if m[:3] in s), None)
    if i is None: raise Refused(f"I do not know the month \"{s}\".", "bad_input")
    return f"{t.year - (i + 1 > t.month)}-{i + 1:02d}"
mname = lambda m: dt.date.fromisoformat(m + "-01").strftime("%B" if m[:4] == str(today().year) else "%B %Y")
ago = lambda s: (today() - day(s)).days
def old(s): n = ago(s); return "today" if n <= 0 else "yesterday" if n == 1 else f"{n} days old"


# ------------------------------------------------------------------ the records, put right once for every answer
def pays(m=None):
    """payments, each once: one he told me goes when the bank's own file has it; money between his own accounts is marked "move" """
    P = [dict(p) for p in S("payment")]; said = [p for p in P if p["account"] == "told"]; file = [p for p in P if p["account"] != "told"]
    same = {}; [same.setdefault((f["cents"], f["currency"]), []).append(f) for f in file]                                                     # looked up by amount: years of payments stay fast
    for p in said: p["twin"] = next((f["id"] for f in same.get((p["cents"], p["currency"]), ()) if abs((day(f["date"]) - day(p["date"])).days) <= 4), None)
    P = [p for p in P if not p.get("twin")]; out = sorted((p for p in P if p["cents"] < 0), key=lambda p: p["date"]); used = set(); same = {}; [same.setdefault((q["cents"], q["currency"]), []).append(q) for q in P]
    for p in out:
        q = next((q for q in same.get((-p["cents"], p["currency"]), ()) if q["account"] != p["account"] and q["id"] not in used and abs((day(q["date"]) - day(p["date"])).days) <= 4), None)
        if q: used.add(q["id"]); how = "move" if MOVE.search(p["text"] + " " + q["text"]) else "maybe"; p["pair"], q["pair"], p["is"], q["is"] = q["id"], p["id"], how, how
    for p in P: p.setdefault("is", "move" if MOVE.search(p["text"]) and not p.get("client") else "")
    return [p for p in P if not m or p["date"].startswith(m)]
done = lambda P: [p for p in P if p["status"] == "settled" and p["is"] != "move"]
def add(P, u="USD"): return sum(p["cents"] for p in P if p["currency"] == u)
def client_of(q):
    """his words for a client -> (name as he says it, words that must be in a payment)"""
    r = next(iter(X.named(q, ("project", "company", "contact", "invoice", "agreement"))), None); n = q.strip(" .?!"); return n, {w for w in low(n).split() if len(w) > 2 and w not in ("and", "the", "inc", "llc", "company")}, (r or {}).get("client") or ""
def about(p, W, c=""): return bool(W) and W <= set(low(f"{p.get('text', '')} {p.get('title', '')} {p.get('client_name', '')}").split()) or bool(c and p.get("client") == c)
def settle(i):
    """one invoice against the payments: linked by him, or its client's name on the payment; an equal amount alone is only a suggestion"""
    tot = round(i["total"] * 100); L = {p["id"] for p in store.linked(i["id"], "pays", "payment")}; n, W, c = client_of(i.get("client_name") or i.get("client") or i["title"]); since = (i.get("sent") or i.get("day") or "0000")[:10]; P = [p for p in pays() if p["cents"] > 0 and p["is"] != "move"]
    mine = [p for p in P if p["id"] in L or not store.linked(p["id"], "pays", "invoice") and about(p, W, i.get("client")) and p["date"] >= since and p["cents"] <= tot + 1]; got = sum(p["cents"] for p in mine if p["status"] == "settled")
    return {"id": i["id"], "kind": "invoice", "title": i["title"], "client": n, "total": tot, "got": min(got, tot) if i.get("status") != "paid" or mine else tot, "pending": sum(p["cents"] for p in mine if p["status"] == "pending"), "payments": mine, "maybe": [p for p in P if p not in mine and p["cents"] == tot and p["date"] >= since], "due": i.get("due") or "", "currency": i.get("currency", "USD"), "status": i.get("status")}
def bills(): return [settle(i) for i in S("invoice") if i.get("status") not in ("draft", "void", "replaced", "stopped")]
def side(p):
    """business, personal, a share of it, or not decided yet -> (side, share for the business, category, how sure, why)"""
    t = low(p["text"]); r = next((r for r in S("sorting") if r["payee"] in t), None); k = next((k for k in KINDS if re.search(k[2], t)), None); cat = (r or {}).get("category") or (k[0] if k else "Other")
    if r and r.get("side"): return r["side"], r["share"], cat, "yours", f"you said so on {nice(r['day'])}"
    if p.get("client"): return "business", 1, cat, "sure", "it is tied to a client"
    if re.search(r"business|agency|company", p["account"], re.I): return "business", 1, cat, k[1] if k else "unsure", f"the account is {p['account']}"
    return ("", 0, cat, "ask", "homes and companies both buy there") if k and k[1] == "ask" else ("business" if k and k[0] in ("Hosting and domains", "Software", "Ads", "Payment fees") else "", 1 if k else 0, cat, k[1] if k else "unsure", f"the payee is {p['text'][:40]}")
ENDED = ("stopped", "cancelled", "off", "gone")                                             # sub_end writes "cancelled": such a one is not counted any more
def repeat():
    """recurring charges: what he told me, and what the payments prove (same payee, about the same amount, a month or a year apart)"""
    out = [{"id": r["id"], "kind": "subscription", "title": r["title"], "cents": r["cents"], "currency": r["currency"], "every": r["every"], "next": r.get("next", ""), "how": "you told me"} for r in S("subscription") if r.get("status") not in ENDED]; g, off = {}, {r["payee"] for r in S("subscription") if r.get("status") in ENDED}
    for p in pays():
        if p["cents"] < 0 and p["is"] != "move" and p["status"] == "settled": g.setdefault((re.sub(r"[\d#*]+", "", low(p["text"])).strip(), p["currency"]), []).append(p)
    for (n, u), P in g.items():
        P.sort(key=lambda p: p["date"]); gaps = [(day(b["date"]) - day(a["date"])).days for a, b in zip(P, P[1:])]; ok = bool(gaps) and min(-p["cents"] for p in P) >= 0.75 * max(-p["cents"] for p in P)
        every = "month" if ok and all(26 <= x <= 35 for x in gaps) else "year" if ok and all(350 <= x <= 380 for x in gaps) else "week" if ok and len(gaps) > 1 and all(6 <= x <= 8 for x in gaps) else ""
        if every and n not in off and not any(low(o["title"]) in n or n in low(o["title"]) for o in out): d = day(P[-1]["date"]); nx = (d + dt.timedelta({"month": 30, "year": 365, "week": 7}[every])).isoformat(); out.append({"id": P[-1]["id"], "kind": "payment", "title": P[-1]["text"], "cents": -P[-1]["cents"], "currency": u, "every": every, "next": nx, "how": f"{len(P)} charges on file"})
    for o in out: o["month"] = round(o["cents"] * EVERY[o["every"]])
    return sorted(out, key=lambda o: -o["month"])
def maybe(P): L = [p for p in P if p["is"] == "maybe" and p["cents"] < 0]; return f" {len(L)} of them look{'s' * (len(L) == 1)} like a move between your own accounts ({usd(-sum(p['cents'] for p in L))}): tell me and I leave {'it' if len(L) == 1 else 'them'} out." if L else ""


# ------------------------------------------------------------------ what he tells me
def told(text, c, u, when="", **more):
    d = clock.at(when, now()) if when else None; d = (d.start.date() if d else today()).isoformat(); r = store.put("payment", {"date": d, "cents": c, "currency": u, "text": text, "title": text, "account": "told", "status": "settled", "fee": 0, "ref": f"told|{store.new_id('p')}", **more}, source="you", by="owner"); return r
@tool("money_out", "Write down something you paid for", G, "write", {"amount": T, "what": T, "when": T}, hear=[rf"i (?:just )?(?:paid|spent) (?P<amount>{AMT}) (?:for|on) (?P<what>.+?)(?: (?P<when>today|yesterday|on (?:\w+day|the \d+\w*|\w+ \d+)))?$"])
def money_out(ctx, amount, what, when=""): c, u = cents(amount); r = told(what, -c, u, when); s = side(r); return {"say": f"Noted: {usd(c, u)} for {what}, {old(r['date']) if ago(r['date']) < 2 else nice(r['date'])}. Filed under {s[2]}" + (". Is that for the business or for you?" if s[3] == "ask" else "."), "id": r["id"]}
@tool("money_in", "Write down money you received", G, "write", {"amount": T, "who": T, "when": T}, hear=[rf"i (?:just )?(?:got|received|was paid|earned|made) (?P<amount>{AMT}) from (?P<who>.+?)(?: (?P<when>today|yesterday|on .+))?$", rf"(?P<who>[\w&' .-]+?) (?:just )?paid (?:me|us) (?P<amount>{AMT})(?: (?P<when>today|yesterday|on .+))?"])
def money_in(ctx, amount, who, when=""):
    c, u = cents(amount); n, W, cl = client_of(who); r = told(f"Payment from {n}", c, u, when, client_name=n, **({"client": cl} if cl else {})); inv = next((b for b in bills() if r["id"] in {p["id"] for p in b["payments"]}), None)
    return {"say": f"Noted: {usd(c, u)} from {n}." + (f" {inv['title']}: {usd(inv['got'], u)} of {usd(inv['total'], u)} is in" + (f", {usd(inv['total'] - inv['got'], u)} still open." if inv["got"] < inv["total"] else ", paid in full.") if inv else ""), "id": r["id"]}
@tool("balance_note", "Write down what an account holds, or what you owe on it", G, "write", {"name": T, "amount": T, "side": T}, hear=[rf"(?P<side>i owe) (?P<amount>{AMT}) on (?:my |the )?(?P<name>.+)", rf"(?:my |the )?(?P<name>[\w' ]*?(?:savings|checking|account|cash|wallet|brokerage|car|house|truck|fund|401k|ira|crypto|paypal|venmo))(?: account)? (?:is|are|has|have|holds) (?:now )?(?:at |worth )?(?P<amount>{AMT})(?: (?:in it|now))?"])
def balance_note(ctx, name, amount, side=""): c, u = cents(amount); n = name.strip().removeprefix("my ").capitalize(); r = store.put("balance", {"title": n, "cents": c, "currency": u, "owe": bool(side), "day": today().isoformat()}, key=low(n), source="you", by="owner"); return {"say": f"Noted: {'you owe ' if side else ''}{usd(c, u)} {'on' if side else 'in'} {n.lower()}, today.", "id": r["id"]}
@tool("invoice_note", "Write down an invoice you sent", G, "write", {"who": T, "amount": T, "due": T, "what": T}, hear=[rf"(?:i )?(?:sent|billed|invoiced) (?P<who>[\w&' .-]+?) (?:an invoice for |for )?(?P<amount>{AMT})(?: for (?P<what>.+?))?(?:,? due (?P<due>.+))?"])
def invoice_note(ctx, who, amount, due="", what=""):
    c, u = cents(amount); d = clock.at(due, now()) if due else None; n, W, cl = client_of(who)
    if due and not d: raise Refused(f"I do not understand the due date \"{due}\".", "bad_input")
    if D := next((i for i in S("invoice") if i.get("status") == "draft" and i.get("number") and low(i.get("client_name")) == low(n) and i.get("cents") == c), None):              # the one I wrote, now it is out: no second one
        store.put("invoice", {"due": d.start.date().isoformat()}, id=D["id"], by="owner") if d else None; from . import tools_deal; return tools_deal.invoice_sent(ctx, D["number"])
    r = store.put("invoice", {"title": f"{n}: {what or 'invoice'}", "client_name": n, "total": c / 100, "currency": u, "status": "sent", "sent": today().isoformat(), "due": d.start.date().isoformat() if d else "", "lines": [[what or "Work", c / 100]]}, client=cl, source="you", by="owner"); return {"say": f"Noted: {n} owes {usd(c, u)}" + (f", due {nice(r['due'])}." if r["due"] else ". No due date yet."), "id": r["id"]}
@tool("payment_for", "Tie a payment to the invoice it belongs to", G, "write", {"amount": T, "who": T}, hear=[rf"(?:the|that) (?P<amount>{AMT}) (?:payment |deposit )?(?:was|is) (?:for|from) (?P<who>.+)"])
def payment_for(ctx, amount, who):
    c, u = cents(amount); n, W, cl = client_of(who); P = [p for p in pays() if p["cents"] == c]; B = [b for b in bills() if about({"title": b["client"] + " " + b["title"]}, W)]
    if not P: raise Refused(f"There is no payment of {usd(c, u)} on file.", "bad_input")
    if not B: raise Refused(f"There is no open invoice for {n}.", "bad_input")
    b = next((b for b in B if b["got"] < b["total"]), B[0]); store.link(P[0]["id"], b["id"], "pays"); b = settle(store.get(b["id"])); return {"say": f"Tied: {usd(c, u)} of {nice(P[0]['date'])} to {b['title']}. {usd(b['total'] - b['got'], u)} is still open.", "id": b["id"]}
@tool("agreement_note", "Write down a client who pays every month or year", G, "write", {"who": T, "amount": T, "every": T}, hear=[rf"(?P<who>[\w&' .-]+?) pays (?:me |us )?(?P<amount>{AMT}) (?:a|every|per|each) (?P<every>week|month|quarter|year)"])
def agreement_note(ctx, who, amount, every="month"): c, u = cents(amount); n, W, cl = client_of(who); r = store.put("agreement", {"title": f"{n}, every {every}", "client_name": n, "cents": c, "currency": u, "every": every, "since": today().isoformat(), "until": ""}, key=f"pays {low(n)}", client=cl, source="you", by="owner"); return {"say": f"Noted: {n} pays {usd(c, u)} every {every}.", "id": r["id"]}
@tool("agreement_end", "Write down that a client stops a repeating payment", G, "write", {"who": T, "when": T}, hear=[r"(?P<who>[\w&' .-]+?) (?:canceled|cancelled|stops|stopped|ended|ends|is not renewing|did not renew|won't renew)(?: (?:the |their |his |her )?(?:care plan|plan|renewal|agreement|contract|subscription|monthly payment))(?: (?P<when>.+))?"])
def agreement_end(ctx, who, when=""):
    n, W, cl = client_of(who); r = next((a for a in S("agreement") if about(a, W, cl)), None); d = clock.at(when, now()) if when else None
    if not r: raise Refused(f"I have no repeating payment of {n} on file.", "bad_input")
    r = store.put("agreement", {"until": (d.start.date() if d else today()).isoformat()}, id=r["id"], by="owner"); return {"say": f"Noted: {n} stops on {nice(r['until'])}. I count nothing from them after that day.", "id": r["id"]}
@tool("bill_note", "Write down something that charges you every month or year", G, "write", {"what": T, "amount": T, "every": T, "next": T}, hear=[rf"(?P<what>[\w&' .-]+?) costs (?:me |us )?(?P<amount>{AMT}) (?:a|every|per|each) (?P<every>week|month|quarter|year)(?:,? (?:and )?(?:it )?renews? (?P<next>.+))?"])
def bill_note(ctx, what, amount, every="month", next=""):
    if every not in EVERY: raise Refused("A bill here comes again and again. How often: every week, month, quarter or year? One that comes once goes on your list with its day.", "which", slot="every")
    c, u = cents(amount); d = clock.at(next, now()) if next else None; r = store.put("subscription", {"title": what.strip().removeprefix("my "), "payee": low(what), "cents": c, "currency": u, "every": every, "next": d.start.date().isoformat() if d else "", "status": "on"}, key=low(what), source="you", by="owner"); return {"say": f"Noted: {r['title']} costs {usd(c, u)} every {every}" + (f", that is about {usd(round(c * EVERY[every]), u)} a month." if every != "month" else "."), "id": r["id"]}
@tool("budget_note", "Set what you allow for something each month", G, "write", {"what": T, "amount": T}, hear=[rf"(?:my |the )?(?P<what>[\w&' -]+?) budget is (?:now )?(?P<amount>{AMT})(?: (?:a|per|each) month)?", rf"(?:set|allow) (?P<amount>{AMT})(?: a month)? for (?P<what>[\w&' -]+)"])
def budget_note(ctx, what, amount): c, u = cents(amount); r = store.put("budget", {"title": what.strip(), "cents": c, "currency": u}, key=low(what), source="you", by="owner"); return {"say": f"Your {what.strip()} budget is {usd(c, u)} a month. I only count and warn, I cannot stop a charge.", "id": r["id"]}
@tool("rate_note", "Write down an exchange rate with its day", G, "write", {"a": T, "rate": T, "b": T, "when": T}, hear=[r"(?:one|1) (?P<a>euro|pound|eur|gbp|cad|canadian dollar) (?:is|was|=) (?P<rate>\d+\.\d+) (?P<b>dollars|usd)(?: (?P<when>.+))?"])
def rate_note(ctx, a, rate, b="usd", when=""): u = {"canadian dollar": "CAD"}.get(a.lower()) or cents("1 " + a)[1]; d = clock.at(when, now()) if when else None; r = store.put("rate", {"title": f"{u} to USD", "from": u, "rate": float(rate), "day": (d.start.date() if d else today()).isoformat()}, key=u, source="you", by="owner"); return {"say": f"Noted: 1 {u} = ${float(rate):g}, {nice(r['day'])}.", "id": r["id"]}
@tool("sort_as", "Say what a payee is: business, personal or half and half", G, "write", {"payee": T, "side": T}, hear=[r"(?:file |put )?(?P<payee>[\w&' .-]+?) (?:is|as|under|was) (?:for )?(?:my |the )?(?P<side>business|personal|half (?:business|and half)|both|\d+ ?(?:%|percent) business)"])
def sort_as(ctx, payee, side): share = 1 if side == "business" else 0 if side == "personal" else int(re.sub(r"\D", "", side) or 50) / 100; r = store.put("sorting", {"title": payee, "payee": low(payee), "side": "business" if share == 1 else "personal" if not share else "shared", "share": share, "day": today().isoformat()}, key=low(payee), source="you", by="owner"); return {"say": f"From now on {payee} is {'business' if share == 1 else 'personal' if not share else f'{share:.0%} business'}.", "id": r["id"]}
@tool("cost_split", "Say how much of a shared cost belongs to a client", G, "write", {"share": T, "what": T, "who": T}, hear=[r"put (?P<share>half|all|a third|a quarter|\d+ ?(?:%|percent)) of (?P<what>.+?) on (?P<who>.+)"])
def cost_split(ctx, share, what, who): s = {"half": .5, "all": 1, "a third": 1 / 3, "a quarter": .25}.get(share) or int(re.sub(r"\D", "", share)) / 100; n, W, cl = client_of(who); r = store.put("split", {"title": f"{what} on {n}", "payee": low(what), "client_name": n, "share": s}, key=f"{low(what)}|{low(n)}", client=cl, source="you", by="owner"); return {"say": f"Noted: {s:.0%} of {what} counts as a cost of {n}.", "id": r["id"]}
@tool("milestone_note", "Write down a payment a client agreed to, and when", G, "write", {"who": T, "amount": T, "at": T, "when": T}, hear=[rf"(?P<who>[\w&' .-]+?) (?:agreed to pay|will pay|pays) (?:me |us )?(?P<amount>{AMT}) (?:at|on|after) (?P<at>[\w ]*?)(?:,? ?(?:on|by) (?P<when>.+))"])
def milestone_note(ctx, who, amount, at, when):
    c, u = cents(amount); d = clock.at(when, now()); n, W, cl = client_of(who)
    if not d: raise Refused(f"I do not understand the day \"{when}\".", "bad_input")
    r = store.put("milestone", {"title": f"{n}: {at or 'payment'}", "step": at or "payment", "client_name": n, "cents": c, "currency": u, "due": d.start.date().isoformat(), "was": [], "status": "open"}, key=f"{low(n)}|{low(at)}", client=cl, source="you", by="owner"); return {"say": f"Noted: {n} pays {usd(c, u)} at {r['step']}, {nice(r['due'])}.", "id": r["id"]}
@tool("milestone_move", "Write down that a client moved a date a payment hangs on", G, "write", {"who": T, "at": T, "when": T}, hear=[r"(?P<who>[\w&' .-]+?) moved (?:the |their )?(?P<at>[\w ]+?) (?:date )?to (?P<when>.+)"])
def milestone_move(ctx, who, at, when):
    n, W, cl = client_of(who); d = clock.at(when, now()); L = [m for m in S("milestone") if about(m, W, cl) and m["status"] == "open" and set(low(at).split()) & set(low(m["step"]).split() + ["date", "deadline"])]
    if not L or not d: raise Refused(f"I have no open payment of {n} that hangs on {at}." if not L else f"I do not understand the day \"{when}\".", "bad_input")
    for m in L: store.put("milestone", {"due": d.start.date().isoformat(), "was": [*m["was"], m["due"]]}, id=m["id"], by="owner")
    return {"say": f"Moved: {usd(L[0]['cents'], L[0]['currency'])} of {n} is now due {nice(d.start.date().isoformat())}, it was {nice(L[0]['due'])}. The terms did not change, only the day.", "id": L[0]["id"]}


# ------------------------------------------------------------------ what he asks
@tool("balances_show", "Every balance on file with its source and its day", G, "read", hear=[r"(?:show|list|what are)(?: me)? (?:all )?(?:my |the )?(?:account )?balances", r"how much (?:money )?do i have"])
def balances_show(ctx):
    B = S("balance"); have = {low(b["title"]) for b in B}; rest = sorted({p["account"] for p in S("payment") if p["account"] != "told" and low(p["account"]) not in have}); L = []
    for b in B:
        off = b["source"] in {p["id"] for p in C.rows()} and C.state(b["source"])[0] not in ("verified", "authorized", "limited"); L.append({"id": b["id"], "kind": "balance", "title": b["title"], "cents": b["cents"], "currency": b["currency"], "owe": b["owe"], "day": b["day"], "from": b["source"], "off": off})
    if not L and not rest: raise Refused('I have no balance on file. Say for example: "my savings are $4,000". It stays on this device.', "not_ready")
    line = lambda b: f"{b['title']}: {'you owe ' if b['owe'] else ''}{usd(b['cents'], b['currency'])}, {old(b['day'])}" + (" (you told me)" if b["from"] == "you" else f" ({b['from']}{', not connected now, so this is the last number I got' if b['off'] else ''})")
    return {"say": ". ".join(map(line, L)) + ("." if L else "") + (f" No balance on file for {', '.join(rest)}: the file only had payments." if rest else ""), "items": L, "without": rest}


def worth():
    B = S("balance"); T_ = {}
    for b in B: T_[b["currency"]] = T_.get(b["currency"], 0) + (-b["cents"] if b["owe"] else b["cents"])
    return B, T_, [b for b in B if ago(b["day"]) > 35]
@tool("net_worth", "What you own minus what you owe, and how complete that is", G, "read", hear=[r"what(?:'s| is)? my (?:current )?net worth(?: now| right now)?", r"(?:show )?my net worth"])
def net_worth(ctx):
    B, N, late = worth()
    if not B: raise Refused('I cannot say yet: no balance is on file. Say for example: "my savings are $4,000" or "I owe $2,300 on my car".', "not_ready")
    own, owe = sum(b["cents"] for b in B if not b["owe"] and b["currency"] == "USD"), sum(b["cents"] for b in B if b["owe"] and b["currency"] == "USD")
    return {"say": f"{usd(N.get('USD', 0))}: you have {usd(own)} and owe {usd(owe)}, from {A._n(len(B), 'balance')} on file." + "".join(f" Plus {usd(c, u)}, not converted." for u, c in N.items() if u != "USD") + (f" Not recent: {', '.join(b['title'] + ' (' + old(b['day']) + ', ' + usd(b['cents'], b['currency']) + ')' for b in late)}. Without {'it' if len(late) == 1 else 'them'} it is {usd(N.get('USD', 0) - sum((-1 if b['owe'] else 1) * b['cents'] for b in late if b['currency'] == 'USD'))}." if late else "") + " An evaluation account is not counted: that money is not yours until a payout.", "have": own, "owe": owe, "net": N, "late": [b["title"] for b in late]}
@tool("goal_gap", "How far your money is from a goal", G, "read", {"goal": T}, hear=[rf"how (?:far|close) (?:am i|are we) (?:from|to) (?P<goal>{AMT})"])
def goal_gap(ctx, goal):
    c, u = cents(goal); B, N, late = worth(); named = sorted({p["account"] for p in S("payment") if p["account"] != "told"} - {b["title"] for b in B if True}); have = N.get(u, 0)
    if not B: raise Refused(f"I cannot say how far {usd(c, u)} is: no balance is on file. Tell me one, for example: my savings are $4,000.", "not_ready")
    named = [a for a in named if low(a) not in {low(b["title"]) for b in B}]; h = sorted((v["at"], v["data"]["cents"]) for b in B for v in store.history(b["id"]) if not b["owe"])
    return {"say": f"{usd(have, u)} is on file, so {usd(max(0, c - have), u)} to go ({have / c:.1%} of the way)." + (f" No balance for {', '.join(named)}, so the real number may be different." if named else "") + (f" {late[0]['title']} is {old(late[0]['day'])}." if late else "") + " I make no guess about when: that needs a few months of numbers.", "have": have, "goal": c, "gap": max(0, c - have), "missing": named}
@tool("cash_flow", "Where your money came from and went in a month", G, "read", {"month": MONTH}, hear=[r"where did (?:all )?(?:my|the) (?:cash|money) go(?: in| during)?(?: (?P<month>.+))?", r"(?:show )?my cash ?flow(?: (?:for|in|of))?(?: (?P<month>.+))?"])
def cash_flow(ctx, month=""):
    m = month_of(month); P = pays(m); D = [p for p in done(P) if p["currency"] == "USD"]; mv = [p for p in P if p["is"] == "move"]; pend = [p for p in P if p["status"] == "pending"]; g = {}
    if not P: raise Refused(f"I have no payments for {mname(m)}. Put a file from your bank in Olympus, or tell me: I paid $15 for Figma.", "not_ready")
    for p in D: k = ("in", "Money in") if p["cents"] > 0 else ("out", side(p)[2]); g[k] = g.get(k, 0) + p["cents"]
    outs = sorted(((k[1], -c) for k, c in g.items() if k[0] == "out"), key=lambda x: -x[1]); i, o = sum(p["cents"] for p in D if p["cents"] > 0), -sum(p["cents"] for p in D if p["cents"] < 0)
    return {"say": f"{mname(m)}: {usd(i)} in, {usd(o)} out, {'+' if i >= o else ''}{usd(i - o)}. " + ("Most went to " + ", ".join(f"{k} {usd(c)}" for k, c in outs[:4]) + "." if outs else "Nothing went out.") + (f" {usd(sum(p['cents'] for p in mv if p['cents'] > 0) or -sum(p['cents'] for p in mv))} moved between your own accounts is not counted." if mv else "") + maybe(D) + (f" {len(pend)} still pending." if pend else ""), "in": i, "out": o, "groups": dict(outs), "moved": len(mv), "pending": len(pend), "month": m}


@tool("money_collected", "What clients really paid, from settled payments; invented sample clients stand apart and never count", G, "read", {"month": MONTH}, hear=[r"how much (?:money |revenue )?(?:did|have|has) (?:we|i|the agency) (?:already |really )?(?:collect(?:ed)?|taken? in|bring in|brought in)(?: (?P<month>this month|last month|in \w+(?: \d{4})?|so far))?", r"how much (?:did|have) (?:our |my |the )?clients (?:really )?pa(?:y|id)(?: me| us)?(?: (?P<month>this month|last month|in \w+(?: \d{4})?|so far))?", r"(?:what is |show )?(?:our |my |the )?collected (?:revenue|money)(?: (?:for |of |in )?(?P<month>.+))?"])
def money_collected(ctx, month=""):
    m = month_of(re.sub(r"^in ", "", month)) if month and month != "so far" else ""; I = {p["id"]: (p, b["client"]) for b in bills() for p in b["payments"] if p["status"] == "settled" and p["currency"] == "USD" and p["date"].startswith(m)}; by = {}
    for p, c in I.values(): by[c] = by.get(c, 0) + p["cents"]
    real, X_ = sum(by.values()), [i for i in store.find("invoice", scope="sample", limit=5000) if i.get("status") == "paid" or i.get("paid")]; toy = sum(round((i["paid"] if isinstance(i.get("paid"), (int, float)) and i.get("paid") is not True else i.get("total") or 0) * 100) for i in X_ if str(i.get("sent") or i.get("day") or dt.date.fromtimestamp(i["made"])).startswith(m) or not m)
    return {"say": f"{usd(real)} came in from clients{' in ' + mname(m) if m else ' so far'}, on settled payments that belong to an invoice" + (": " + ", ".join(f"{k} {usd(v)}" for k, v in sorted(by.items(), key=lambda x: -x[1])[:4]) if by else "") + "." + (f" The invented sample clients show {usd(toy)}: practice only, not in this number." if toy else ""), "collected": real / 100, "totals": [{"label": "Real", "usd": real / 100, "payments": len(I)}, *([{"label": "Sample, invented", "usd": toy / 100, "payments": len(X_)}] if X_ else [])], "month": m}
@tool("who_owes", "Invoices that are not paid in full", G, "read", hear=[r"who (?:still )?owes (?:us|me)(?: money| anything)?", r"(?:what|which) invoices are (?:open|unpaid|outstanding)", r"(?:show )?(?:the |my )?(?:open|unpaid|outstanding) invoices"])
def who_owes(ctx):
    L = [b for b in bills() if b["got"] < b["total"]]; L.sort(key=lambda b: b["due"] or "9")
    D = [i for i in S("invoice") if i.get("status") == "draft" and i.get("number")]
    if not L and D: return {"say": f"Nobody yet: invoice {D[0]['number']} for {D[0]['client_name']} is still a draft" + (f", and {len(D) - 1} more" if len(D) > 1 else "") + ". When it is out, say: I sent the invoice.", "items": []}
    if not L: return {"say": "Nobody: every invoice on file is paid." if bills() else "Nobody on file. No sent invoice is written down. Say: I sent Cedar an invoice for $500 due Friday.", "items": []}
    line = lambda b: f"{b['client']}: {usd(b['total'] - b['got'], b['currency'])}" + (f" of {usd(b['total'], b['currency'])}, {usd(b['got'], b['currency'])} came in" if b["got"] else "") + (f", {'was due' if day(b['due']) < today() else 'due'} {nice(b['due'])}" + (f", {ago(b['due'])} days late" if day(b["due"]) < today() else "") if b["due"] else ", no due date") + (f", {usd(b['pending'], b['currency'])} is on its way" if b["pending"] else "")
    return {"say": f"{usd(sum(b['total'] - b['got'] for b in L if b['currency'] == 'USD'))} is open. " + ". ".join(map(line, L[:6])) + "." + "".join(f" There is a payment of {usd(b['total'], b['currency'])} without a name that could be {b['client']}'s: tell me if it is." for b in L if b["maybe"] and not b["got"]), "items": [{**b, "payments": len(b["payments"]), "maybe": len(b["maybe"])} for b in L]}
@tool("project_paid", "Say if a project's invoice was really paid", G, "read", {"what": T}, hear=[r"did (?P<what>this project|this client|it|that|.+?) pay(?: us| me| yet)*", r"(?:is|was) (?P<what>.+?) paid(?: yet)?"])
def project_paid(ctx, what="this project"):
    P = X.pointed(what if what not in ("it", "that") else "this project", ("project", "invoice", "company", "contact")); r = (P or [None])[0] if P is not None else None; n, W, c = client_of(r["title"] if r and r.get("title") else what)
    if r: c = r.get("client") or c
    B = [b for b in bills() if about({"title": f"{b['client']} {b['title']}", "client": (store.get(b["id"]) or {}).get("client")}, W, c)]
    if P is not None and not P: raise Refused("Which project? Open it or say its name.", "bad_input")
    if not B: return {"say": f"I have no sent invoice for {n}, so I cannot say it was paid.", "paid": None, "items": []}
    b = B[0]; ok = b["got"] >= b["total"]; last = max((p["date"] for p in b["payments"] if p["status"] == "settled"), default="")
    return {"say": (f"Yes. {b['title']}: {usd(b['total'], b['currency'])} came in, the last of it on {nice(last)}." if ok and last else f"It is marked paid by you, but I see no payment on file for it." if ok else f"Not yet. {usd(b['pending'], b['currency'])} for {b['title']} is pending at the bank: it counts when it is settled." if b["pending"] else f"Not in full. {usd(b['got'], b['currency'])} of {usd(b['total'], b['currency'])} is in." if b["got"] else f"No. Nothing came in for {b['title']} ({usd(b['total'], b['currency'])}).") + (f" A payment of {usd(b['total'], b['currency'])} without a name could be it." if b["maybe"] and not ok else ""), "paid": ok, "evidence": [{"id": p["id"], "date": p["date"], "cents": p["cents"], "status": p["status"], "text": p["text"]} for p in b["payments"]], "id": b["id"]}
@tool("refunds_show", "Refunds of a month with the payment each one belongs to", G, "read", {"month": MONTH}, hear=[r"what did we refund(?: in| during)?(?: (?P<month>.+))?", r"(?:show |list )?(?:the |my )?refunds(?: (?:of|in|for))?(?: (?P<month>.+))?"])
def refunds_show(ctx, month=""):
    m = month_of(month); every = pays(); L = []
    for p in every:
        if not p["date"].startswith(m) or not (BACK.search(p["text"]) or p["status"] == "refunded"): continue
        W = {w for w in low(BACK.sub("", p["text"])).split() if len(w) > 2 and w not in ("payment", "from", "for", "the")}; o = [q for q in every if q["id"] != p["id"] and q["cents"] * p["cents"] < 0 and abs(q["cents"]) >= abs(p["cents"]) and q["date"] <= p["date"] and (q["ref"].split("|")[-1] in p["text"] or W and W & set(low(q["text"]).split()))]; o.sort(key=lambda q: (abs(q["cents"]) != abs(p["cents"]), -day(q["date"]).toordinal())); L.append({"id": p["id"], "date": p["date"], "cents": p["cents"], "currency": p["currency"], "text": p["text"], "status": p["status"], "first": {k: o[0][k] for k in ("id", "date", "cents", "text")} if o else None})
    gave, back = [x for x in L if x["cents"] < 0], [x for x in L if x["cents"] > 0]; line = lambda x: f"{usd(abs(x['cents']), x['currency'])} on {nice(x['date'])}" + (f", for the payment of {usd(abs(x['first']['cents']), x['currency'])} on {nice(x['first']['date'])}" + (f" (that income was counted in {mname(x['first']['date'][:7])})" if x["first"]["date"][:7] != m else "") if x["first"] else ", I find no payment it belongs to")
    return {"say": (f"{mname(m)}: we gave back {usd(-sum(x['cents'] for x in gave))}. " + ". ".join(map(line, gave)) + "." if gave else f"{mname(m)}: no refund to a client is on file.") + (f" We got back {usd(sum(x['cents'] for x in back))}: " + ". ".join(map(line, back)) + "." if back else ""), "items": L, "month": m}


@tool("recurring_show", "What charges you again and again, the dearest first", G, "read", hear=[r"(?:what|which) (?:recurring |monthly )?(?:tools|subscriptions|charges|bills)(?: tools)? (?:cost|charge)(?: me| us)?(?: the)? most", r"what recurring (?:tools|charges|bills) .+", r"(?:show |list )?(?:my |our |the )?(?:subscriptions|recurring charges)"])
def recurring_show(ctx):
    L = repeat()
    if not L: raise Refused("No repeating charge is proven on file. I need two payments to the same company, or tell me: Figma costs $15 a month.", "not_ready")
    line = lambda o: f"{o['title']} {usd(o['cents'], o['currency'])} a {o['every']}" + (f" (about {usd(o['month'], o['currency'])} a month, charged once a {o['every']})" if o["every"] != "month" else "") + (f", next {nice(o['next'])}" if o["next"] else ", renewal day not on file")
    return {"say": f"{usd(sum(o['month'] for o in L if o['currency'] == 'USD'))} a month in all. " + ". ".join(map(line, L[:6])) + ".", "items": L, "month": sum(o["month"] for o in L if o["currency"] == "USD")}
@tool("agents_cost", "What the agents and their AI cost", G, "read", {"days": {"type": "integer", "minimum": 1, "maximum": 400}}, hear=[r"(?:how much|what) (?:did|do|have) (?:the |my )?(?:agents|ai|jarvis)(?: agents)? cost(?: me| us)?(?: (?:today|this week|this month|so far))?", r"what (?:did|do) (?:i|we) spend on ai"])
def agents_cost(ctx, days=30):
    usd_, asks, calls = 0.0, 0, 0
    for i in range(days): u = store.meta(f"spent:{today() - dt.timedelta(i)}") or {}; usd_ += u.get("usd", 0); asks += u.get("ai", 0); calls += u.get("calls", 0)
    runs = sum((r.get("cost") or {}).get("usd", 0) for r in S("run") if time.time() - r["made"] < days * DAY); u = store.meta("brain.used") or {}; AI = [p for p in done(pays()) if p["cents"] < 0 and ago(p["date"]) < days and re.search(r"openai|anthropic|claude|chatgpt|elevenlabs|gemini", p["text"], re.I)]; plan = [r for r in repeat() if re.search(r"openai|anthropic|claude|chatgpt|gemini", r["title"], re.I)]
    return {"say": f"Last {days} days: {usd(round((usd_ + runs) * 100))} billed per question, from {A._n(asks + (u.get('n', 0) if u.get('day') == today().isoformat() else 0), 'AI question')} on record. " + (f"Charges on file from AI companies: {usd(-sum(p['cents'] for p in AI))}. " if AI else "No charge from an AI company is on file. ") + (f"{plan[0]['title']} is a fixed plan of {usd(plan[0]['month'])} a month: it gives no price per question, so I do not make one up." if plan else "Claude and ChatGPT plans give no price per question, so I do not make one up."), "billed": round(usd_ + runs, 4), "questions": asks, "charges": -sum(p["cents"] for p in AI), "steps": calls}


@tool("earned_on", "What a client or project really earned: money in minus what it cost", G, "read", {"who": T}, hear=[r"(?:what|how much) (?:did|do|have) (?:we|i) (?:earn(?:ed)?|make|made) on (?P<who>.+)", r"(?:what is |show )?(?:the )?profit (?:on|of|from) (?P<who>.+)"])
def earned_on(ctx, who):
    n, W, c = client_of(who); P = done(pays()); L = {p["id"] for b in bills() if about({"title": f"{b['client']} {b['title']}", "client": (store.get(b["id"]) or {}).get("client")}, W, c) for p in b["payments"]}; mine = [p for p in P if p["id"] in L or about(p, W, c)]; i, o = [p for p in mine if p["cents"] > 0], [p for p in mine if p["cents"] < 0]
    SP = S("split"); share, wait = [], []
    for p in P:
        if p["cents"] > 0 or p in mine: continue
        s = next((s for s in SP if s["payee"] in low(p["text"]) and about(s, W, c)), None); any_ = [s for s in SP if s["payee"] in low(p["text"])]
        if s: share.append((p, round(-p["cents"] * s["share"]), s["share"]))
        elif not any_ and i and side(p)[0] == "business" and min(x["date"] for x in i)[:7] <= p["date"][:7] <= max(x["date"] for x in i)[:7]: wait.append(p)
    if not mine: return {"say": f"No payment on file names {n}, so I cannot say what it earned.", "items": [], "profit": None}
    a, b, s = sum(p["cents"] for p in i), -sum(p["cents"] for p in o), sum(x for _, x, _ in share)
    return {"say": f"{n}: {usd(a)} really came in, {usd(b + s)} went out for it, so {usd(a - b - s)}." + "".join(f" {q:.0%} of {p['text']} ({usd(x)}) is counted, as you said." for p, x, q in share[:3]) + (f" Not counted, because you have not said who it belongs to: {', '.join(p['text'] + ' ' + usd(-p['cents']) for p in wait[:3])}. Say for example: put half of {wait[0]['text']} on {n}." if wait else "") + " Your own hours are not in it.", "in": a, "out": b + s, "profit": a - b - s, "open": [p["id"] for p in wait]}
@tool("repeat_next", "Money that repeats next month, from agreements that are still on", G, "read", hear=[r"what (?:revenue|income|money) (?:repeats|comes back|is coming(?: in)?)(?: again)?(?: next month)?", r"(?:show )?(?:my |our )?(?:recurring|repeating|monthly) (?:revenue|income)"])
def repeat_next(ctx):
    f = (today().replace(day=1) + dt.timedelta(32)).replace(day=1); e = (f + dt.timedelta(32)).replace(day=1); on, off = [], []
    for a in S("agreement"): (off if a.get("until") and day(a["until"]) < f else on).append(a)
    if not on and not off: raise Refused("No repeating agreement is on file. Say for example: Cedar pays $79 a month.", "not_ready")
    val = lambda a: round(a["cents"] * EVERY[a["every"]]) if a["every"] in ("week", "month") else a["cents"] if (e - f).days and any((day(a["since"]).month + k) % 12 == f.month % 12 for k in (range(0, 12, 3) if a["every"] == "quarter" else [0])) else 0
    return {"say": f"{f:%B}: {usd(sum(val(a) for a in on if a['currency'] == 'USD'))} expected. " + ". ".join(f"{a['client_name']} {usd(val(a), a['currency'])}" + (f", until {nice(a['until'])}" if a.get("until") else "") for a in on) + ("." if on else "Nobody is still on.") + "".join(f" {a['client_name']} stopped on {nice(a['until'])} and is not counted ({usd(a['cents'], a['currency'])} a {a['every']})." for a in off if ago(a["until"]) < 90) + " It is expected, not received.", "expected": sum(val(a) for a in on if a["currency"] == "USD"), "on": [a["id"] for a in on], "off": [a["id"] for a in off]}


@tool("expenses_sort", "Suggest where each expense belongs and how sure that is", G, "read", {"month": MONTH}, hear=[r"sort (?:these |the |my |our )?(?:agency |business )?expenses(?: (?:of|for|in))?(?: (?P<month>.+))?", r"categori[sz]e (?:my |these |the )?expenses"])
def expenses_sort(ctx, month=""):
    m = month_of(month) if month else ""; L = []
    for p in done(pays(m)):
        if p["cents"] < 0: s = side(p); L.append({"id": p["id"], "kind": "payment", "title": p["text"], "date": p["date"], "cents": p["cents"], "category": s[2], "side": s[0] or "you decide", "share": s[1], "sure": s[3], "why": s[4]})
    if not L: raise Refused("No expense is on file for that.", "not_ready")
    ask = [x for x in L if x["side"] == "you decide"]; g = {}
    for x in L: g[x["category"]] = g.get(x["category"], 0) - x["cents"]
    return {"say": f"{A._n(len(L), 'expense')}: " + ", ".join(f"{k} {usd(c)}" for k, c in sorted(g.items(), key=lambda x: -x[1])[:5]) + "." + (f" {len(ask)} could be business or personal, so I leave that to you: " + "; ".join(f"{x['title']} {usd(-x['cents'])}" for x in ask[:4]) + f". Say for example: {ask[0]['title'].split()[0]} is half business." if ask else " Each one has a side."), "items": L, "ask": [x["id"] for x in ask]}
@tool("budget_left", "What is left of a budget this month, pending charges apart", G, "read", {"what": T}, hear=[r"how much (?:is|do i have|do we have) left (?:for|in|of) (?:the |my )?(?P<what>.+?)(?: budget)?$", r"what(?:'s| is) left (?:for|in|of) (?:the |my )?(?P<what>.+?)(?: budget)?$"])
def budget_left(ctx, what):
    k = low(what.removesuffix(" budget")); b = next((b for b in S("budget") if low(b["title"]) == k), None) or next((b for b in S("budget") if k in low(b["title"])), None)
    if not b: raise Refused(f"No budget for {what} is set. Say: my {what} budget is $50.", "not_ready")
    P = [p for p in pays(this()) if p["cents"] < 0 and p["is"] != "move" and (low(b["title"]) in low(p["text"]) or low(b["title"]) in low(side(p)[2]))]; o, w = -sum(p["cents"] for p in P if p["status"] == "settled"), -sum(p["cents"] for p in P if p["status"] == "pending"); r = b["cents"] - o
    return {"say": f"{usd(r)} of {usd(b['cents'])} is left for {b['title']} this month. {usd(o)} is charged" + (f", and {usd(w)} is pending: when it posts, {usd(r - w)} is left" + (", that is over your limit." if r - w < 0 else ".") if w else ".") + (" You are over it." if r < 0 else ""), "left": r, "spent": o, "pending": w, "budget": b["cents"]}
@tool("runway", "How long the cash lasts, in three honest cases", G, "read", {"earn": T, "spend": T}, hear=[rf"how long (?:would|will|does|can) (?:this |my |our |the )?(?:cash|money|savings) last(?: (?:if|with) (?:i |we )?(?:make |earn |income of )?(?P<earn>{AMT})(?: in)?(?: and (?:i )?(?:spend(?:ing)? )?(?P<spend>{AMT})(?: out)?)?)?", r"(?:what is |show )?my runway"])
def runway(ctx, earn="", spend=""):
    B = [b for b in S("balance") if not b["owe"] and b["currency"] == "USD" and not re.search(r"401k|ira|house|car|truck", b["title"], re.I)]; cash = sum(b["cents"] for b in B); ms = sorted({p["date"][:7] for p in pays()} - {this()})[-6:]; F = {m: (sum(p["cents"] for p in done(pays(m)) if p["cents"] > 0), -sum(p["cents"] for p in done(pays(m)) if p["cents"] < 0)) for m in ms}
    if not B: raise Refused("Tell me what is there first, for example: my checking account has $1,200.", "not_ready")
    if not F and not spend: raise Refused("I have no full month of spending on file. Say: how long would this cash last if I make $500 and spend $1,400.", "not_ready")
    o = sorted(x[1] for x in F.values()); i = sorted(x[0] for x in F.values()); mid = lambda L: L[len(L) // 2] if L else 0; e, s = cents(earn)[0] if earn else mid(i), cents(spend)[0] if spend else mid(o)
    life = lambda e, s: None if s <= e else cash / (s - e); word = lambda x: "it does not run out" if x is None else f"{x:.1f} months"
    C_ = [("As usual" if not spend else "With your numbers", e, s), ("A dear month every month", e, max(o + [round(s * 1.25)])), ("No income at all", 0, s)]; swing = bool(o) and o[-1] > 1.5 * max(o[0], 1)
    return {"say": f"With {usd(cash)}: " + ". ".join(f"{n} ({usd(a)} in, {usd(b)} out): {word(life(a, b))}" for n, a, b in C_) + "." + (f" Your spending moves a lot, from {usd(o[0])} to {usd(o[-1])} a month, so trust the second line more than the first." if swing else "") + " Say other numbers and I work it out again.", "cash": cash, "cases": [{"name": n, "in": a, "out": b, "months": life(a, b)} for n, a, b in C_], "months_used": ms}
@tool("foreign_sum", "Add invoices in other currencies, each with its rate and the day of that rate", G, "read", hear=[r"(?:combine|add up|convert|total) (?:these |the |my |our )?foreign (?:invoices|payments|bills)", r"(?:combine|convert) (?:the |my )?invoices (?:to|into|in) dollars"])
def foreign_sum(ctx):
    L = [b for b in bills()]; R = {r["from"]: r for r in S("rate")}; ok, no = [], []
    if not any(b["currency"] != "USD" for b in L): raise Refused("No invoice in another currency is on file.", "not_ready")
    for b in L: r = {"rate": 1, "day": ""} if b["currency"] == "USD" else R.get(b["currency"]); (ok if r else no).append((b, r))
    F = [(b, r) for b, r in ok if b["currency"] != "USD"]
    return {"say": f"{usd(round(sum(b['total'] * r['rate'] for b, r in ok)))} in all. " + " ".join(f"{b['client']} {usd(b['total'], b['currency'])} is {usd(round(b['total'] * r['rate']))} (1 {b['currency']} = ${r['rate']:g}, {nice(r['day'])})." for b, r in F) + (f" Left out, because I have no rate: {', '.join(b['client'] + ' ' + usd(b['total'], b['currency']) for b, _ in no)}. Say for example: one {'pound' if no[0][0]['currency'] == 'GBP' else 'euro' if no[0][0]['currency'] == 'EUR' else no[0][0]['currency']} is 1.10 dollars today." if no else ""), "usd": round(sum(b["total"] * r["rate"] for b, r in ok)), "items": [{"client": b["client"], "cents": b["total"], "currency": b["currency"], "rate": r["rate"], "day": r["day"]} for b, r in ok], "left_out": [b["id"] for b, _ in no]}


@tool("results_week", "Closed trades with their fees by account, open ones apart", G, "read", {"when": T}, hear=[r"what were (?:my |the )?(?:realized |trading |closed )*results (?P<when>today|yesterday|this week|last week|this month|last month)?", r"(?:show )?(?:my )?(?:realized|trading) results(?: (?P<when>today|yesterday|this week|last week|this month|last month))?"])
def results_week(ctx, when="this week"):
    from . import tools_friday as F
    if (r := F._ready()) is not True: raise Refused(r, "not_ready")
    f = F._f(); t = today(); when = when or "this week"; a = t - dt.timedelta(t.weekday()); lo, hi = {"today": (t, t), "yesterday": (t - dt.timedelta(1),) * 2, "this week": (a, t), "last week": (a - dt.timedelta(7), a - dt.timedelta(1)), "this month": (t.replace(day=1), t), "last month": ((t.replace(day=1) - dt.timedelta(1)).replace(day=1), t.replace(day=1) - dt.timedelta(1))}[when]
    B = f["book"]; b = B.book(f["journal"].load()); G_, open_ = {}, []
    for (env, acct, d), x in b["decisions"].items():
        if not x["fills"]: continue
        c = x.get("close"); at = dt.datetime.fromtimestamp(c["at"] if c else x["events"][-1]["at"]).date()
        if not c and x["qty"]: open_.append(f"{F._name(acct)}, {x['bot'] or d}"); continue
        if not lo <= at <= hi: continue
        g = G_.setdefault((env, acct), {"n": 0, "usd": 0.0, "fees": 0.0}); g["n"] += 1; n, how, why = B.own_result(x); g["usd"] += n if n is not None else c["data"].get("usd") or 0; g["fees"] += x.get("fees") or 0; g["booked"] = g.get("booked", 0) + (n is None)
    return {"say": f"{when.capitalize()} ({clock.say(dt.datetime.combine(lo, dt.time()), False)} on): " + (". ".join(f"{F._name(k[1])}{'' if k[0] in ('live', 'real', 'eval', 'funded') else ' (' + k[0] + ')'}: {A._n(v['n'], 'closed trade')}, {f['venues'].usd(v['usd'], True)}" + (f" after {f['venues'].usd(v['fees'])} in fees" if v["fees"] else "") + (f" ({v['booked']} of them only as the bot booked it, no exit fill on file)" if v["booked"] else "") for k, v in G_.items()) + "." if G_ else "no closed trade is on record.") + (f" Not counted, still open: {', '.join(open_[:4])}." if open_ else "") + " Prop account money is not yours until a payout.", "accounts": [{"env": k[0], "acct": F._name(k[1]), **v} for k, v in G_.items()], "open": open_}
@tool("milestones_due", "Payments clients agreed to, the next one first", G, "read", hear=[r"(?:which|what) (?:milestones|payments)(?: are| is)? (?:coming (?:due|up)|due(?: soon| next)?)", r"(?:show )?(?:the )?payment schedule"])
def milestones_due(ctx):
    L = sorted((m for m in S("milestone") if m["status"] == "open"), key=lambda m: m["due"]); B = [b for b in bills() if b["got"] < b["total"] and b["due"]]
    if not L and not B: raise Refused("No agreed payment is on file. Say for example: Cedar will pay $750 at launch on January 20.", "not_ready")
    line = lambda m: f"{m['client_name']}: {usd(m['cents'], m['currency'])} at {m['step']}, {'was due' if day(m['due']) < today() else 'due'} {nice(m['due'])}" + (f" (moved from {nice(m['was'][-1])})" if m["was"] else "") + (". Next: finish and send the invoice" if 0 <= (day(m["due"]) - today()).days <= 7 else ". Next: ask for it" if day(m["due"]) < today() else "")
    return {"say": ". ".join([*map(line, L[:6]), *[f"{b['client']}: {usd(b['total'] - b['got'], b['currency'])} of {b['title']}, invoice due {nice(b['due'])}" for b in B[:4]]]) + ".", "items": [{"id": m["id"], "kind": "milestone", "title": m["title"], "cents": m["cents"], "due": m["due"], "was": m["was"]} for m in L]}


def receipts():
    """receipts he wrote down, and files with "receipt" in their name inside the folders he approved"""
    from . import tools_mac as K
    L = [{**r, "file": ""} for r in S("receipt")]
    for root in K.roots():
        for f in list(root.rglob("*"))[:5000]:
            if f.is_file() and re.search(r"receipt", f.name + f.parent.name, re.I) and f.suffix.lower() in (".txt", ".md", ".pdf", ".docx", ".html"):
                t = "\n".join(x for _, x in M.pages(f)); a = re.search(r"(?:total|amount|paid)[^\d$]{0,20}\$?\s?(\d[\d,]*\.\d\d)", t, re.I); d = re.search(r"\d{4}-\d\d-\d\d", t)
                L.append({"id": f"file:{f.name}", "title": f.stem, "text": t[:300], "cents": round(float(a[1].replace(",", "")) * 100) if a else None, "date": d[0] if d else "", "file": f.name})
    return L
@tool("receipts_match", "Match receipts to expenses and say what does not fit", G, "read", hear=[r"match (?:the |my |our )?receipts(?: (?:to|with) (?:the |my )?(?:expenses|payments|charges))?", r"which (?:expenses|charges) (?:have|miss) (?:no |a )?receipts?"])
def receipts_match(ctx):
    P = [p for p in done(pays()) if p["cents"] < 0]; R = receipts(); fit, two, none, used = [], [], [], set()
    if not R: raise Refused("I find no receipt. Put them in a folder you approved, with the word receipt in the name.", "not_ready")
    for r in R:
        W = {w for w in low(r["title"] + " " + r.get("text", "")).split() if len(w) > 3}; c = [p for p in P if r["cents"] and -p["cents"] == r["cents"] and p["id"] not in used]; near = [p for p in c if r["date"] and abs((day(p["date"]) - day(r["date"])).days) <= 5] or ([] if r["date"] else c); name = [p for p in near if W & set(low(p["text"]).split())]
        c = name if len(name) == 1 else near
        if len(c) == 1: used.add(c[0]["id"]); fit.append({"receipt": r["title"], "payment": c[0]["id"], "title": c[0]["text"], "date": c[0]["date"], "cents": r["cents"]})
        elif c: two.append({"receipt": r["title"], "cents": r["cents"], "could": [{"id": p["id"], "title": p["text"], "date": p["date"]} for p in c]})
        else: x = next((p for p in P if W & {w for w in low(p["text"]).split() if len(w) > 3} and r["cents"]), None); none.append({"receipt": r["title"], "cents": r["cents"], "why": f"{x['text']} was {usd(-x['cents'])}, the receipt says {usd(r['cents'])}" if x else "no charge of that amount" if r["cents"] else "I cannot read an amount in it"})
    miss = [p for p in P if p["id"] not in used and p["id"] not in {q["id"] for t in two for q in t["could"]}]
    return {"say": f"{len(fit)} of {A._n(len(R), 'receipt')} fit one charge." + "".join(f" {t['receipt']} ({usd(t['cents'])}) fits {len(t['could'])} charges of the same amount: {' or '.join(q['title'] + ' on ' + nice(q['date']) for q in t['could'][:3])}. You choose." for t in two[:3]) + "".join(f" {n['receipt']}: {n['why']}." for n in none[:3]) + (f" {A._n(len(miss), 'charge')} without a receipt, {usd(-sum(p['cents'] for p in miss))}." if miss else ""), "fit": fit, "choose": two, "no_fit": none, "without": [p["id"] for p in miss]}


def _month(m):
    P = pays(m); D = [p for p in done(P) if p["currency"] == "USD"]; i, o = sum(p["cents"] for p in D if p["cents"] > 0), -sum(p["cents"] for p in D if p["cents"] < 0); no = [f"{p['text']} {usd(p['cents'], p['currency'])} is pending" for p in P if p["status"] == "pending"] + [f"{p['text']} {usd(p['cents'], p['currency'])} looks like a move between accounts" for p in P if p["is"] == "maybe" and p["cents"] < 0] + [f"{p['text']} {usd(p['cents'])}: business or personal?" for p in D if p["cents"] < 0 and not side(p)[0]] + [f"{p['text']} {usd(p['cents'], p['currency'])} has no rate" for p in P if p["currency"] != "USD" and not next((r for r in S("rate") if r["from"] == p["currency"]), None)]
    return P, D, i, o, no
@tool("month_close", "Go through a month: what is complete, what is still open, and what changed since you closed it", G, "write", {"month": MONTH}, hear=[r"(?:prepare|do|make|start) (?:a |the |my )?month(?:ly|'s|-end)? (?:reconciliation|close|books)(?: (?:for|of))?(?: (?P<month>.+))?", r"close (?:the )?(?:books|month)(?: (?:for|of))?(?: (?P<month>.+))?", r"reconcile (?P<month>.+)"])
def month_close(ctx, month=""):
    m = month_of(month) if month else sorted({p["date"][:7] for p in S("payment")} or {this()})[-1]; P, D, i, o, no = _month(m); was = next((r for r in S("close") if r["month"] == m), None); ids = sorted(p["id"] for p in P); new = [p for p in P if was and p["id"] not in was["ids"]]
    if not P: raise Refused(f"No payment is on file for {mname(m)}.", "not_ready")
    r = store.put("close", {"title": f"Books of {mname(m)}", "month": m, "in": i, "out": o, "ids": ids, "open": no, "day": today().isoformat()}, key=f"close {m}", by=ctx["agent"]); d = (i - o) - (was["in"] - was["out"]) if was else 0
    return {"say": f"{mname(m)}: {A._n(len(P), 'record')}, {usd(i)} in, {usd(o)} out, {usd(i - o)} left. " + (f"Since you went through it on {nice(was['day'])} the result changed by {usd(d)}: " + ", ".join(f"{p['text']} {usd(p['cents'], p['currency'])} on {nice(p['date'])}" for p in new[:4]) + ". " if was and d else "") + (f"{len(no)} open: " + "; ".join(no[:5]) + "." if no else "Nothing is open: every record has a side and is settled."), "in": i, "out": o, "open": no, "changed": d, "new": [p["id"] for p in new], "id": r["id"], "month": m}
@tool("books_export", "A folder for your accountant: only the business records, with a summary", G, "write", {"month": MONTH}, hear=[r"(?:prepare|make|export) (?:a |the )?(?:report|export|file|folder)s? for (?:my |the |our )?(?:accountant|bookkeeper|taxes)(?: (?:for|of))?(?: (?P<month>.+))?"])
def books_export(ctx, month=""):
    M_ = [month_of(month)] if month else sorted({p["date"][:7] for p in S("payment")}); y = M_[-1][:4] if M_ else ""; M_ = [m for m in M_ if m[:4] == y or month]; own, shared, wait, rows = 0, 0, 0, []
    for m in M_:
        for p in done(pays(m)):
            s = side(p)
            if p["cents"] > 0 and (p.get("client") or p.get("client_name") or store.linked(p["id"], "pays", "invoice") or any(p["id"] in {q["id"] for q in b["payments"]} for b in bills())): s = ("business", 1, "Income", "sure", "it pays an invoice or names a client")
            if s[0] in ("business", "shared"): rows.append([p["date"], p["text"], f"{p['cents'] * s[1] / 100:.2f}", p["currency"], s[2], f"{s[1]:.0%}", s[4], p["account"], p["ref"].split("|")[-1]]); shared += s[0] == "shared"
            elif s[0] == "personal": own += 1
            else: wait += 1
    if not rows: raise Refused("No record is marked as business yet, so there is nothing to give away. Say for example: Figma is business.", "not_ready")
    to = store.home() / "exports" / ("books-" + M_[0] + (f"-to-{M_[-1]}" if len(M_) > 1 else "")); to.mkdir(parents=True, exist_ok=True); sm = lambda f: sum(float(r[2]) for r in rows if f(float(r[2])) and r[3] == "USD"); a, b = sm(lambda x: x > 0), sm(lambda x: x < 0); safe = lambda v: "'" + v if str(v)[:1] in "=+@" else v
    with open(to / "business.csv", "w", newline="", encoding="utf-8") as f: w = csv.writer(f); w.writerow(["date", "what", "amount", "currency", "category", "business share", "why it is here", "account", "reference"]); w.writerows([[safe(v) for v in r] for r in rows])
    with open(to / "invoices.csv", "w", newline="", encoding="utf-8") as f: w = csv.writer(f); w.writerow(["invoice", "client", "total", "received", "currency", "due"]); w.writerows([[safe(b_["title"]), safe(b_["client"]), b_["total"] / 100, b_["got"] / 100, b_["currency"], b_["due"]] for b_ in bills()])
    (to / "summary.txt").write_text(f"Business records {M_[0]} to {M_[-1]}\nMade on {today()}\n\nMoney in: ${a:,.2f}\nMoney out: ${-b:,.2f}\nResult: ${a + b:,.2f}\n\nRecords in business.csv: {len(rows)} ({shared} counted by their business share)\nPersonal records left out: {own}\nNot decided yet, left out: {wait}\nOnly settled payments are counted. Moves between own accounts are not income or cost.\nThis is a record, not tax advice.\n", encoding="utf-8")
    return {"say": f"The folder is ready: {len(rows)} business records, ${a:,.2f} in, ${-b:,.2f} out. {own} personal records are left out and not named." + (f" {wait} are left out because you have not said what they are: say \"sort my expenses\"." if wait else "") + " Nothing was sent: you give it to your accountant yourself.", "folder": to.name, "files": ["business.csv", "invoices.csv", "summary.txt"], "count": len(rows), "personal": own, "undecided": wait}
