"""After the yes (core/tools_deal.py): what came in, a discount or one more line, the monthly invoice, what they already sent us, launch day, a no. It works with no AI and no Mac.
Prices only from agency/pricebook.json or his own words; a sentence about a name with no paper of ours stays with the other tools ("what do I need from the store")."""
import datetime as dt, re
from . import store, tools, tools_deal as D, tools_everyday as E, tools_money as MO
from .tools import Refused, tool

G, AG, T = D.G, D.AG, D.T; MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"; usd = lambda c, u="USD": MO.usd(c, u)
GOT = D.GOT
def ours(who):
    """the newest paper for this name, or None: nobody we know, or a first name two people share"""
    try: n = D.low(D.firm(who)[0])
    except Refused: return None
    return next((r for r in D.papers() if n and D.low(r["client_name"]) == n), None)
def percent(t): m = re.search(r"([\w.]+)[ -]?(?:%|percent)", MO.digits(t), re.I); n = m and (MO.TEEN.get(m[1].lower()) or (float(m[1]) if re.fullmatch(r"\d+(?:\.\d+)?", m[1]) else None)); return f"{n:g}" if n else ""
def open_(ready=True): return [(r, b) for r in D.papers() if r["kind"] == "invoice" and r["status"] != "void" and (r["status"] != "draft") == ready for b in [MO.settle(r)] if b["got"] < b["total"]]
def the_one(what=""):
    """the open invoice he means; with several and no name he is asked"""
    if what and (r := D.find(what)): return r
    L = open_() or open_(False)                                                   # nothing sent is open: then the draft, because they paid it
    if not L: raise Refused("No open invoice is on file, so I wrote nothing down. Say who paid and how much: Cedar paid me $500.", "bad_input")
    if len(L) > 1: raise Refused(f"Which one: {', '.join(r['client_name'] for r, _ in L[:5])}?", "which", slot="who", choices=[{"id": r["client_name"], "title": r["client_name"]} for r, _ in L[:5]])
    return L[0][0]


@tool("invoice_paid", "An invoice is paid in full: write the payment down", G, "write", {"who": T})
def invoice_paid(ctx, who=""):
    r = the_one("" if re.fullmatch(r"(?:they|the client|client|it|that|the invoice)?", who.strip(), re.I) else who)
    return D.part_paid(ctx, r["client_name"], "everything")
@tool("invoice_due", "When an invoice is due and how much of it is open", G, "read", {"who": T, "paid": {"type": "boolean"}})
def invoice_due(ctx, who="", paid=False):
    r = D.find(who)
    if not r: raise Refused(f"I have no invoice{' for ' + who if who else ''} on file.", "bad_input")
    b = MO.settle(r); left = b["total"] - b["got"]; day = f"due {D.soon(r['due'])}" if r.get("due") else "due on launch day"; late = MO.ago(r["due"]) if r.get("due") else 0
    yes = ("" if not paid or r["status"] in ("draft", "void") else "Yes. " if left <= 0 else "Partly. " if b["got"] else "No. ")
    return {"say": yes + f"Invoice {r['number']} for {r['client_name']}: " + ("cancelled." if r["status"] == "void" else f"{usd(r['cents'], r['currency'])}, still a draft, {day}." if r["status"] == "draft" else "paid." if left <= 0 else f"{usd(left, r['currency'])} open, {day}" + (f", {E.n_(late, 'day')} late." if late > 0 else ".")), "items": [r]}
@tool("client_paid", "How much a client paid you so far", G, "read", {"who": T}, need=["who"])
def client_paid(ctx, who):
    name, slug, _ = D.firm(who); W = set(D.low(name).split()) - {"and", "the"}; P = [p for p in MO.pays() if p["cents"] > 0 and MO.about(p, W, slug)]; C = {}
    for p in P: C[p["currency"]] = C.get(p["currency"], 0) + p["cents"]
    if not P: return {"say": f"Nothing from {name} is on file yet.", "items": []}
    last = max(P, key=lambda p: p["date"]); return {"say": f"{name} paid {D.join([usd(c, u) for u, c in C.items()])} so far" + (f", in {len(P)} payments" if len(P) > 1 else "") + f". The last on {D.soon(last['date'])}.", "items": P[:10]}


@tool("invoices_late", "Which invoices are past their day", G, "read", {})
def invoices_late(ctx):
    L = sorted((b for b in MO.bills() if b["got"] < b["total"] and b["due"] and MO.ago(b["due"]) > 0), key=lambda b: b["due"])
    return {"say": f"{E.n_(len(L), 'invoice')} late: " + "; ".join(f"{b['client']}, {usd(b['total'] - b['got'], b['currency'])}, {E.n_(MO.ago(b['due']), 'day')} late" for b in L[:6]) + f". Say remind {L[0]['client']}, and I write the message." if L else "None. No open invoice is past its day.", "items": [r for b in L if (r := store.get(b["id"]))]}
@tool("made_then", "What came in during a year you name", G, "read", {"year": T})
def made_then(ctx, year="last year"):
    y = str(int(year) if year.isdigit() else dt.date.today().year - ("last" in year.lower())); P = [p for p in MO.done(MO.pays()) if p["cents"] > 0 and p["currency"] == "USD" and p["is"] != "move" and p["date"][:4] == y]
    if not P: return {"say": f"No payment is on file for {y}. Say: Cedar paid me $500.", "items": []}
    M = {}
    for p in P: M[p["date"][:7]] = M.get(p["date"][:7], 0) + p["cents"]
    best = max(M, key=M.get); return {"say": f"{usd(sum(M.values()))} came in during {y}, in {E.n_(len(P), 'payment')}" + (f". The best month was {MO.mname(best)}, {usd(M[best])}" if len(M) > 1 else "") + ". Trading accounts are not counted here.", "items": sorted(P, key=lambda p: p["date"], reverse=True)[:10]}
@tool("clients_mine", "Who your clients are and what is open with each", AG, "read", {})
def clients_mine(ctx):
    L = {}
    for r in D.papers():
        if r["client_name"] and not (r["kind"] == "invoice" and r["status"] == "void") and r.get("type") != "quote": L.setdefault(D.low(r["client_name"]), []).append(r)
    B = {b["id"]: b for b in MO.bills()}; out = []
    for R in L.values(): left = sum(b["total"] - b["got"] for r in R if (b := B.get(r["id"]))); draft = any(r["status"] == "draft" and r["kind"] == "invoice" for r in R); out.append(f"{R[0]['client_name']}, " + (f"{usd(left)} open" if left > 0 else "an invoice still to send" if draft else "nothing open"))
    return {"say": f"{E.n_(len(L), 'client')} with papers here: {'; '.join(out[:8])}." if L else "No client has a paper here yet. When one says yes, tell me: Cedar said yes.", "items": [R[0] for R in L.values()][:20]}


# ------------------------------------------------------------------ the invoice before it goes out
@tool("invoice_line", "Add a line to an unsent invoice, or take a discount off", G, "write", {"who": T, "amount": T, "label": T, "off": {"type": "boolean"}})
def invoice_line(ctx, who="", amount="", label="", off=False):
    r = D.find(who, True) or D.find(who)
    if not r: raise Refused(f"There is no invoice{' for ' + D.firm(who)[0] if who else ''} to change yet. Say: make an invoice for them first.", "bad_input")
    if r["status"] != "draft": raise Refused(f"Invoice {r['number']} for {r['client_name']} is out already, so it stays as it is. Say cancel that invoice, and I write a new one.", "bad_input")
    p = percent(amount); c = round(r["cents"] * float(p) / 100) if p else D.amount_of(amount)[0]
    if not c: raise Refused(f"How much {'off' if off else 'more'}? Say an amount" + (", or 10 percent." if off else "."), "which", slot="amount", want="percent" if off else "money", args={"who": r["number"], "off": off, **({"label": label} if label else {})})
    t = r["cents"] + (-c if off else c)
    if t <= 0: raise Refused("That is as much as the whole invoice. Nothing was changed.", "bad_input")
    name = (label[:1].upper() + label[1:]) if label else f"Discount, {p}%" if off and p else "Discount" if off else "More work"; a = round(t * D.book()["deposit_pct"] / 10000, 2)
    r = store.put("invoice", {"lines": [*r["lines"], [name, (-c if off else c) / 100]], "cents": t, "total": t / 100, **({"parts": [a, round(t / 100 - a, 2)]} if r.get("parts") else {})}, id=r["id"], by="owner"); return D.give(r, f"Changed: invoice {r['number']} for {r['client_name']} is {usd(t, r['currency'])} now" + (f", {D.num(a)} first" if r.get("parts") else "") + "." + (f" That is the first half only; the second half stays {D.num(D.halves(r['package'])[1])}." if r.get("part") == "first" and r.get("package") else ""))
@tool("invoice_month", "The invoice for one month of care", G, "write", {"who": T, "month": T, "what": T}, need=["who"])
def invoice_month(ctx, who, month="", what=""):
    name, slug, _ = D.firm(who); k = D.pack(what) or D.deal(name, slug)
    if not name: raise Refused("For whom?", "which", slot="who", want="firm")
    if not k: raise Refused(f"Which one does {name} have: starter, 3D or call engine?", "which", slot="what", want="pack", choices=D.PICK, args={"who": who, "month": month})
    t = dt.date.today(); w = month.lower().split(); m = next((i for i, x in enumerate(MONTHS.split("|"), 1) if x in w), None) or (t.month % 12 + 1 if "next" in w else t.month); y = t.year + (m < t.month - 6 or "next" in w and m == 1); label = f"{'Call engine' if k == 'callengine' else 'Care plan'}, {dt.date(y, m, 1):%B} {y}"
    old = next((r for r in D.papers() if r["kind"] == "invoice" and r["status"] != "void" and D.low(r["client_name"]) == D.low(name) and r["lines"][0][0] == label), None)
    if old: return D.give(old, f"{label} is on invoice {old['number']} for {name} already.")
    return D.invoice_make(ctx, who, f"${D.price(k)['monthly']}", label)
@tool("package_show", "What one of your packages costs and what is in it", AG, "read", {"what": T}, need=["what"])
def package_show(ctx, what):
    k = D.pack(what)
    if not k: raise Refused("Which one: starter, 3D or call engine?", "which", slot="what", want="pack", choices=D.PICK)
    p = D.price(k); a, z = D.halves(k); build, cost, time_ = D.clauses({"package": k}, {})[:3]; say = f"{SITE(k)}: {D.num(p['setup'])}, {D.num(a)} to start and {D.num(z)} on launch day. Then {D.num(p['monthly'])} a month{f', at least {n} months' if (n := p.get('min_months')) else ''}."
    return {"say": say, "detail": "\n".join([say, "", build[1][0], *([f"Ready in {p['days']} days."] if p.get("days") else [])]), "aloud": True}
def SITE(k): return ("The " + (D.SITE[k] if k != "callengine" else "call engine"))


# ------------------------------------------------------------------ the work: what they sent, launch day, a no
@tool("needs_got", "A client sent something you were waiting for", AG, "write", {"who": T, "what": T}, need=["who", "what"])
def needs_got(ctx, who, what):
    name, slug, _ = D.firm(who); t = next((t for t in store.find("task", scope="real", limit=5000) if t["key"] == f"needs:{D.low(name)}"), None) or store.get(D_needs(ctx, who)); new = list(GOT) if re.search(r"\b(?:everything|all of it|it all)\b", what, re.I) else [k for k, p in GOT.items() if re.search(p, what, re.I)]
    if not new: raise Refused(f"I wait for {D.join(list(GOT))} from {name}. Which of them came?", "which", slot="what", want="words", args={"who": who})
    got = [k for k in GOT if k in new or k in (t.get("got") or [])]; left = [k for k in GOT if k not in got]; t = store.put("task", {"got": got, "status": "open" if left else "done", **({"title": f"Get from {name}: {', '.join(k.removeprefix('the ') for k in left)}"} if left else {})}, id=t["id"], by="owner")
    return {"say": f"Noted from {name}: {D.join(new)}. " + (f"Still missing: {D.join(left)}." if left else "That is everything, so the build can start."), "items": [t]}
def D_needs(ctx, who): return D.needs_list(ctx, who)["items"][0]["id"]
@tool("launch_note", "A client's site is live: the second half is due", AG, "write", {"who": T}, need=["who"])
def launch_note(ctx, who):
    name, slug, _ = D.firm(who); L = [r for r in D.papers() if r["kind"] == "invoice" and r["status"] != "void" and D.low(r["client_name"]) == D.low(name)]; k = D.deal(name, slug); p = next(iter(store.find("project", scope="real", client=slug, limit=1)), None) if slug else None; today = dt.date.today().isoformat()
    if p: store.put("project", {"live": p.get("live") or today}, id=p["id"], by="owner")
    care = f" From today it is {D.num(D.price(k)['monthly'])} a month: say, make the monthly invoice for {name}." if k else ""; both = next((r for r in L if r.get("parts")), None); hi = f"Well done, {name} is live."
    if both:
        b = MO.settle(both); left = b["total"] - b["got"]
        if left > 0: store.put("invoice", {"due": today}, id=both["id"], by=ctx["agent"])
        return {"say": f"{hi} " + (f"{usd(left, both['currency'])} of invoice {both['number']} is due today. Say remind {name}, and I write the message." if left > 0 else "Everything is paid.") + care, "items": [store.get(both["id"])]}
    if not k: return {"say": f"{hi} I have no package on file for them, so I made no invoice.", "items": [p] if p else []}
    r = D.invoice_make(ctx, who, "", f"second half of the {D.SITE[k]}")
    if (i := next((x for x in store.find("invoice", scope="real", limit=5000) if x.get("number") and x.get("part") == "rest" and D.low(x["client_name"]) == D.low(name) and x["status"] == "draft"), None)) and i["due"] != today: i = store.put("invoice", {"due": today}, id=i["id"], by=ctx["agent"]); r = D.give(i, f"Invoice {i['number']}: {usd(i['cents'], i['currency'])} for the second half, due today, as your agreement says.")
    late = next((b for x, b in open_() if x.get("part") == "first" and D.low(x["client_name"]) == D.low(name)), None)
    if late: care = f" The first half is still open too: {usd(late['total'] - late['got'], late['currency'])}.{care}"
    top, gap, rest = r["detail"].partition("\n\n")
    return {**r, "say": f"{hi} {r['say']}{care}", "detail": f"{hi} {top}{care}{gap}{rest}"}
@tool("no_note", "A client said no: the waiting plan goes, what is unsent stays until you say so", AG, "write", {"who": T}, need=["who"])
def no_note(ctx, who):
    name, slug, _ = D.firm(who); n = 0
    for m in store.find("mission", scope="real", limit=300):
        if str(m.get("asked")).startswith(f"yes:{D.low(name)}:") and m["status"] == "preview": store.put("mission", {"status": "cancelled", "why": "They said no"}, id=m["id"], by="owner", keep=False); n += 1
    store.put("note", {"title": f"{name} said no", "text": f"{name} said no on {D.nice(dt.date.today().isoformat())}."}, client=slug, by="owner", source="said"); d = [r["number"] for r in D.papers() if r["kind"] == "invoice" and r["status"] == "draft" and D.low(r["client_name"]) == D.low(name)]
    return {"say": f"Noted: {name} said no." + (" The plan for them is off." if n else "") + (f" The unsent invoice {d[0]} is still here: say, delete the invoice for {name}." if d else "") + " To try again later, say: remind me in three months to write to them."}
@tool("client_change", "A client wants something changed: on your list, with what your agreement includes", AG, "write", {"who": T, "what": T}, need=["who"])
def client_change(ctx, who, what="a change"):
    name, slug, _ = D.firm(who); b = D.book(); what = re.sub(r"^(?:a|an|some|another|more) (?=changes?$|edits?$)", "", what.strip(" ."), flags=re.I); p = next(iter(store.find("project", scope="real", client=slug, limit=1)), None) if slug else None; live = bool(p and p.get("live"))
    t = store.put("task", {"title": f"{name}: {what}", "status": "open", "due": "", "why": f"{name} asked for it", "room": "agency"}, key=f"change:{D.low(name)}:{D.low(what)}", client=slug, by="owner")
    return {"say": f"On your list: {t['title']}. " + (f"Their plan covers small changes up to {b['care_plan']['edit_minutes']} minutes a month; more than that needs its own price." if live else f"Before launch {b['revision_rounds']} rounds of changes are included; more than that needs its own price.") + f" For a price say: write a quote for {name}, and the amount.", "items": [t]}
@tool("pay_ways", "How clients can pay you, from what you told me", AG, "read", {})
def pay_ways(ctx): p = D.mine().get("pay"); return {"say": f"On your papers stands: {p}. I take no payments and know no card link of yours." + ("" if re.search("card", p, re.I) else " If you take cards, say how: clients pay me by, and then yours.") if p else "You have not told me yet how clients pay you. Say: clients pay me by check or bank transfer. I take no payments myself."}
@tool("cancel_terms", "What your agreement says when a client wants to stop", AG, "read", {"who": T})
def cancel_terms(ctx, who=""):
    c = D.book()["care_plan"]; k = (r := ours(who)) and r.get("package"); n = D.price(k).get("min_months") if k else None; return {"say": "By our agreement: before launch you keep the first payment for work done, or give back the part you did not use. After launch " + (f"it runs at least {n} months, then month to month." if n else f"it runs {c['term_months']} months, then it ends with {c['notice_days']} days' notice by email.") + " They get a copy of their site's files.", "items": [r] if r else []}
@tool("discount_idea", "A client wants it cheaper: what you can offer from your price book", AG, "read", {"who": T})
def discount_idea(ctx, who=""):
    b = D.book().get("no_upfront") or {}; n = D.firm(who)[0] or "them"; return {"say": (f"Before you go down with the price: offer {D.num(b['monthly'])} a month for {b['months']} months with no start payment. " if b.get("monthly") and b.get("months") else "") + f"Or say: give {n} 10 percent off, and I change the unsent invoice."}


PART = {"morning": ("9 am", "3 hours"), "afternoon": ("1 pm", "4 hours"), "evening": ("6 pm", "3 hours"), "night": ("6 pm", "3 hours")}
@tool("part_block", "Keep a part of a day for yourself, as a calendar entry you add with one tap", "Planning", "write", {"day": T, "part": T, "what": T}, need=["part"])
def part_block(ctx, part, day="today", what=""):
    at, n = PART[re.search("morning|afternoon|evening|night", part.lower())[0]]; w = (what[:1].upper() + what[1:]) if what else "Time for myself"
    return E.appointment(ctx, w, f"{re.sub(r'^on ', '', day) or 'today'} at {at}", length=n)


@tool("money_sheet", "Your payments, expenses or invoices as a table for Excel or Numbers", G, "read", {"what": T, "month": T})
def money_sheet(ctx, what="payments", month=""):
    import csv, io
    safe = lambda x: "'" + str(x) if re.match(r"[=+@\t\r-]", str(x)) and not re.fullmatch(r"-?\d+(?:\.\d+)?", str(x)) else x                                                        # a text that a table program would run as a formula stays a text
    w = what.lower(); y = f"{dt.date.today():%Y}"
    if re.search("invoice|bill", w): head, rows, name = ["number", "client", "date", "due", "amount", "currency", "received", "status"], [[r["number"], r["client_name"], r["day"], r.get("due") or "", f"{r['cents'] / 100:.2f}", r["currency"], f"{MO.settle(r)['got'] / 100:.2f}", {"void": "cancelled"}.get(r["status"], r["status"])] for r in reversed(D.papers()) if r["kind"] == "invoice"], "invoices"
    else:
        m = MO.month_of(month) if month and "year" not in month else y; out = re.search("expens|cost|spen", w); inc = re.search("income|came in|earn", w); P = sorted((p for p in MO.done(MO.pays()) if p["is"] != "move" and p["date"].startswith(m) and (p["cents"] < 0 if out else p["cents"] > 0 if inc else True)), key=lambda p: p["date"])
        head, rows, name = ["date", "what", "amount", "currency", "category"], [[p["date"], p["text"], f"{p['cents'] / 100:.2f}", p["currency"], MO.side(p)[2]] for p in P], f"{'expenses' if out else 'income' if inc else 'payments'}-{m}"
    if not rows: return {"say": f"There is nothing on file for that table yet: no {name.replace('-', ' in ', 1)}."}
    f = io.StringIO(); c = csv.writer(f); c.writerow(head); c.writerows([[safe(x) for x in r] for r in rows]); return {"say": f"Your table is ready: {E.n_(len(rows), 'row')}. Tap Save, and it opens in Numbers or Excel.", "files": [{"name": f"{name}.csv", "text": f.getvalue()}]}


# ------------------------------------------------------------------ his words for it
w_, A_ = D.w_, D.A_; OFF = rf"(?:\d+(?:\.\d+)? ?(?:%|percent)|(?:five|ten|fifteen|twenty|twenty[- ]five|thirty|fifty) ?(?:%|percent)|{A_})"; INV = r"(?:invoice|bill)"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"{w_()} (?:still )?(?:has not|hasn't|have not|haven't|did not|didn't|never) (?:paid|pay)(?: me| us| yet| (?:the|his|her|their) (?:{INV}|deposit|first half|second half|rest|balance|money))*|{w_(2)} is late(?: with (?:the |his |her |their )?(?:payment|{INV}|money))|send {w_(3)} a reminder(?: (?:about|for) the (?:{INV}|payment|money|deposit))?|send a (?:payment )?reminder to {w_(4)}", "pay_reminder", {}),
    (rf"(?:has|have|did) {w_()} (?:paid|pay)(?: me| us)?(?: (?:the|his|her|their) (?:{INV}|deposit|first half|second half|rest|balance))?(?: yet| already)?", "invoice_due", {"paid": True}),
    (rf"mark {w_()}(?:'s)? {INV} (?:as )?paid|mark {INV} (?P<who2>\S+) (?:as )?paid|mark (?:it|that|the {INV}) (?:as )?paid|the {INV} (?:is|was|got) paid|(?:the )?{INV} (?:for|to|from) {w_(3)} (?:is|was|got) paid|(?P<who4>they|the client) paid(?: the {INV})?|{w_(5)} (?:just |has |have )*paid", "invoice_paid", {}),
    (rf"when is (?:the |my )?{INV} (?:for|to|of) {w_()} due|when is {w_(2)}'s {INV} due|when does {w_(3)} have to pay|when is (?:the|my|that) {INV} due", "invoice_due", {}), (rf"how much (?:did|has|have) {w_()} (?:pay|paid)(?: me| us)?(?: so far| already)?", "client_paid", {}),
    (r"who (?:has )?paid(?: me| us)?(?: (?P<month>this month|last month))?", "made_in", {"month": "this month"}), (r"did (?:they|everyone|everybody|anyone|anybody) pay(?: me| yet)*|how many invoices are (?:still )?(?:open|unpaid)|what(?:'s| is) still open", "who_owes", {}),
    (r"(?:which|what|how many) (?:invoices|bills) are (?:late|overdue|past due)|(?:show |list )?(?:my |the )?(?:late|overdue) invoices|who is late|who is behind(?: on (?:the )?payments?)?", "invoices_late", {}),
    (r"(?:how much|what) (?:money )?(?:did|have|has) (?:i|we) (?:make|made|earn(?:ed)?|bring in|take in) (?:in |during )?(?P<year>this year|last year|20\d\d)|(?:how much|what) (?:money )?came in (?:in |during )?(?P<year2>this year|last year|20\d\d)", "made_then", {}),
    (r"who are (?:my|our) (?:clients|customers)|(?:show|list)(?: me)? (?:my |our |all )?(?:clients|customers)|how many (?:clients|customers) do (?:i|we) have", "clients_mine", {}), (rf"{w_()} (?:has |have |just )*paid (?:me |us )?(?P<amount>{A_})(?: today| yesterday)?", "part_paid", {}),
    (rf"(?:change|move|set) the due (?:date|day)(?: (?:of|for|on) (?:the |that |this )?{INV}(?: (?:for|to) (?P<what>.+?))?)? to (?P<due>.+)", "invoice_change", {}), (rf"{D.W} (?:an?|the) proposal (?:for|to) {w_()}", "quote_make", {}),
    (r"(?:please )?(?:block|keep|reserve|hold)(?: off| out)? (?:my |the )?(?:(?P<day>today|tomorrow|(?:this |next )?(?:mon|tues|wednes|thurs|fri|satur|sun)day) )?(?P<part>morning|afternoon|evening|tonight)(?: (?P<day2>today|tomorrow|(?:on )?(?:mon|tues|wednes|thurs|fri|satur|sun)day))?(?: free| open| off| clear)?(?: for (?P<what>.+))?", "part_block", {}),
    (r"(?:show|list|what are)(?: me)? (?:my |the )?(?:expenses|costs|spending)(?: (?:for |of )?(?P<month>this month|last month|this year))?|what (?:did|have) i (?:spend|spent)(?: (?P<month2>this month|last month|this year|this week|last week))?", "spent_on", {}),
    (r"(?:make|create|give me|export|save|download)(?: me)? (?:a |an |the )?(?:spreadsheet|table|excel(?: file| sheet)?|csv(?: file)?) (?:of|with|for|from) (?:all )?(?:my |the )?(?P<what>expenses|costs|spending|payments|income|invoices|money)(?: (?:for |of |from |in )?(?P<month>this month|last month|this year))?|export (?:all )?(?:my |the )?(?P<what2>expenses|costs|spending|payments|income|invoices)(?: (?:for |of |from |in )?(?P<month2>this month|last month|this year))?", "money_sheet", {}),
    (rf"(?P<way>text|message|whatsapp|e-?mail) {w_()} (?P<text>(?:that|to say|saying) .+)", "message_write", {}), (rf"(?:write(?: to)?|tell) {w_()} (?P<text>(?:that|to say) .+)", "message_write", {}), (rf"follow up with {w_()}(?: (?:about|on) .+)?", "followup_make", {}),
    (r"do i have (?:any |some |enough )?time (?:to|for) .+? (?P<day>today|tonight|tomorrow|(?:on )?(?:mon|tues|wednes|thurs|fri|satur|sun)day)", "day_free", {}),
    (rf"(?:show|open|find)(?: me)? {w_()}'s (?P<what>invoice|bill|agreement|contract|quote|receipt)|(?:where is|show me) (?:the )?(?P<what2>invoice|agreement|contract|quote|receipt) (?:of|for|from) {w_(2)}", "paper_show", {}), (r"(?:please )?(?:start|create|make|open) (?:a |the )?(?:new )?project (?:for|with) (?:the )?(?P<title>[\w&' .-]{2,60})", "project_save", {}),
    (rf"(?:give|offer) {w_()} (?:a )?(?P<amount>{OFF}) (?:off|discount|less)|take (?P<amount2>{OFF}) off (?:the |that |this )?{INV}(?: (?:for|to) {w_(2)})?|(?:give|offer) {w_(3)} a discount(?: of (?P<amount3>{OFF}))?", "invoice_line", {"off": True}),
    (rf"add (?P<amount>{A_}) to (?:the |that |this )?{INV}(?: (?:for|of) (?P<label>.+))?|add (?:a |another )?line to (?:the |that |this )?{INV}(?: (?:for|of) (?P<label2>.+))?", "invoice_line", {}),
    (rf"{INV} {w_()} (?:monthly|for (?:the )?(?:care(?: plan)?|month|monthly (?:fee|care))|for (?P<month>(?:this|next|last) month|{MONTHS}))|{D.W} (?:the |a )?(?P<month2>(?:{MONTHS}) )?(?:monthly |care )?(?:monthly|care|month's|{MONTHS}) {INV} (?:for|to) {w_(2)}(?: for (?P<month3>{MONTHS}))?", "invoice_month", {}),
    (rf"(?:how much is|how much does|what does|what is) (?:the |our |my )?(?P<what>starter|3 ?-?d|three d|signature(?: 3d)?|call ?engine|growth)(?: (?:site|website|package|plan))?(?: cost| include| have| come with)?|what(?:'s| is) in (?:the |our |my )(?P<what2>starter|3 ?-?d|signature|call ?engine)(?: (?:site|website|package|plan))?", "package_show", {}),
    (rf"{w_()} (?:has |have |just |already )*(?:sent|gave|emailed|brought)(?: me| us)? (?P<what>(?:the|their|his|her|some|all|everything|it all).*)|(?:i|we) (?:just )?got (?P<what2>(?:the|their) .+) from {w_(2)}", "needs_got", {}),
    (rf"(?:the )?{w_()}(?:'s)? (?:site|website|page) (?:is|went|has gone) (?:live|online)(?: now| today)?|(?:we|i) (?:just )?launched {w_(2)}(?:'s)?(?: (?:site|website|page))?(?: today)?|{w_(3)} (?:is|went) live(?: now| today)?", "launch_note", {}),
    (rf"{w_()} (?:has |just )*(?:said no|declined|is not interested|isn't interested|does not want (?:it|the site)|doesn't want (?:it|the site))", "no_note", {}), (rf"{w_()} (?:has |just )*(?:asked for|wants|needs|would like) (?P<what>(?:an? |some |another |more )?(?:small |new |extra |another |more )?(?:changes?|edits?|pages?|photos?|pictures?|colou?rs?|text|logo|menu|buttons?)\b.*)", "client_change", {}), (rf"(?:can|could) .+ pay (?:me |us )?(?:by|with|via) (?:card|credit card|check|cash|bank|paypal|zelle|venmo|transfer|apple pay).*|{w_()} wants to pay (?:by|with|via) .+|how (?:can|do) (?:they|clients|people|customers) pay(?: me| us)?", "pay_ways", {}),
    (rf"{w_()} wants to (?:cancel|stop|quit|leave|end (?:it|the (?:plan|agreement|contract)))", "cancel_terms", {}), (rf"{w_()} (?:wants (?:a discount|it cheaper|to pay less|a (?:lower|better) price)|(?:thinks|says) (?:it is|it's|that is|we are|i am) too expensive)", "discount_idea", {}),
    (rf"what did (?:i|we) agree(?: on)? with (?P<what>.+)", "paper_show", {}), (rf"(?!.*\bsend\b){D.W} (?:an?|the|another) (?:new )?{INV}", "invoice_make", {}))]
NAMED = {"client_change", "part_paid", "needs_got", "launch_note", "no_note", "cancel_terms", "discount_idea", "pay_reminder", "client_paid", "invoice_due"}
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_paid"]
def early_paid(text):
    hit = E.everyday(MO.digits(text) if re.search(r"percent|%|invoice|bill", text, re.I) else text, _new)
    if not hit: return None
    name, args = hit; who = args.get("who", "")
    if name == "part_block" and re.match(r"(?:please )?keep", text, re.I) and not args.get("day"): return None                                                              # "keep the morning clear for research" is a rule for every day
    if name in ("message_write", "followup_make"): return hit if " and " in who.lower() and ours(who) else None                      # "text garden and stone that ..." is one business, not Garden and a second order
    if name == "paper_show":
        s = re.sub(r"^show me |^(?:show|open|find|where is) ", "", text.strip(), flags=re.I) if not re.match("what did", text, re.I) else f"agreement with {args['what']}"
        if m := re.match(r"(?:the )?(.+)'s (\w+)$", s, re.I): s = f"{m[2]} for {m[1]}"
        return (name, {"what": s}) if D.paper(s) else None
    if name == "part_paid" and D.doubt(text) or name == "clients_mine" and not D.papers(): return None
    if name == "project_save":
        t = args["title"]; old = next((p for p in store.find("project", scope="real", limit=5000) if D.low(t) in (D.low(p["title"]), D.low((store.get(p["client"]) or {}).get("name") or p["client"]))), None); return ("project_status", {"project": old["title"]}) if old else (name, {"title": t if t != t.lower() else t[:1].upper() + t[1:]})
    if name == "quote_make":                                                                                                                                                # a proposal for a piece of paid work he found is another paper (core/tools_income.py)
        from . import tools_income
        try: return tools_income.pick(who) and None
        except Refused: return hit if not re.match(r"(?:gig|paid work|opportunity|number|\d)", who, re.I) else None
    if name == "pay_reminder" and re.search(r"invoice|payment|money|deposit", text, re.I): return hit
    if (name in NAMED or name == "invoice_paid" and who.lower() not in ("they", "the client")) and who and not ours(who): return None                                                                     # nobody we have a paper with: "Sam sent the photos" is a talk about something else
    if name == "invoice_paid" and (not D.papers() or D.doubt(text)) or name == "invoice_month" and re.search(r"\d\d$", who): return None
    return hit
tools.EARLY.insert(0, early_paid); tools.SAID.update({"part_paid": "invoice_due", "invoice_paid": "invoice_due", "invoice_sent": "invoice_due"})
