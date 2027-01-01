"""Bills, bonuses and the paycheck (owner 2026-12-31). No AI, no network: everything here stays on the device he says it on.

    the bill hunter     he opens a statement himself (jarvis/ideas.js reads the file on the page and hands over its words): what charges him again and again, what got dearer, what was charged twice, what looks like a forgotten one
    the bonus tracker   a new-account bonus: what it asks for, by when, what is still missing, how long the account has to stay open. He opens accounts himself; I check no offer and promise no payout
    the paycheck        when it comes, which bills fall before the next one, what is left for each day
The statement itself is never kept: only the charges that repeat, as "subscription" records like the ones he tells me. "Forget my statement" takes those away again. Nothing here cancels, pays, opens or moves anything."""
import base64, datetime as dt, io, re
from . import context, store, tools, when as clock
from .adapters import files
from .tools import Refused, tool
from .tools_life import add as step
from .tools_money import AMT as AMT_, ENDED, EVERY, cents, low, usd

G, T, AMT = "Markets and money", {"type": "string", "maxLength": 2000}, rf"(?:{AMT_})(?: ?dollars?)?"
today = lambda: dt.date.today()
D = dt.date.fromisoformat
nice = lambda d: store.nice(D(d[:10]) if isinstance(d, str) else d, "%A, %B %d") if abs(((D(d[:10]) if isinstance(d, str) else d) - today()).days) < 14 else store.nice(D(d[:10]) if isinstance(d, str) else d, "%B %d")
out = lambda say, detail="", **k: {"say": say, "read": True, "private": True, **({"detail": detail, "aloud": True} if detail and detail != say else {}), **k}
year_ = lambda r: usd(round(r["year"] / 100) * 100)                               # a year in whole dollars: nobody hears the cents
cap = lambda s: s[:1].upper() + s[1:]
n_ = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"


# ------------------------------------------------------------------ the statement -> rows of (day, cents, words); minus = money that left
MON = "jan feb mar apr may jun jul aug sep oct nov dec".split()
DAY = r"(?:(?P<iso>\d{4}-\d\d-\d\d)|(?P<m>\d{1,2})[/.-](?P<d>\d{1,2})(?:[/.-](?P<y>\d{4}|\d\d))?|(?P<mon>[A-Z][a-z]{2})[a-z]*\.? (?P<d2>\d{1,2})(?:,? (?P<y2>\d{4}))?)"
LINE = re.compile(rf"^\s*{DAY}\s+(?:\d{{1,2}}[/.-]\d{{1,2}}(?:[/.-]\d{{2,4}})?\s+)?(?P<text>.*?[A-Za-z].*?)\s+(?P<a>[-(]?\s?\$?\s?[-]?\d[\d,]*\.\d\d\)?-?)(?:\s+[-(]?\$?-?[\d,]+\.\d\d\)?-?)?\s*$")
INTO, OUTOF = re.compile(r"^(?:total )?(?:deposits|additions|credits|payments and (?:other )?credits|money in|direct deposits)\b", re.I), re.compile(r"^(?:total )?(?:withdrawals|purchases|debits|electronic (?:withdrawals|payments)|card purchases|fees|charges|money out|subtractions|checks|atm)\b", re.I)
PLUS = re.compile(r"\b(?:payroll|direct dep\w*|deposit|interest paid|refund|cash ?back|credit)\b", re.I)
MOVE = re.compile(r"\btransfer|\bxfer\b|to savings|from savings|payment[ -]*thank you|autopay payment|online payment|card payment|\batm\b|cash withdrawal|\bcheck #?\d+|\bzelle\b|\bvenmo\b", re.I)


def lines(text):
    """the words of a PDF statement, line by line. A line without a day and an amount is left out"""
    out, sign, end = [], -1, next((int(x) for x in re.findall(r"\b(20\d\d)\b", text)), today().year)
    for l in text.splitlines():
        s = " ".join(l.split())
        if INTO.match(s): sign = 1
        elif OUTOF.match(s): sign = -1
        if not (m := LINE.match(l)): continue
        try:
            if m["iso"]: d = D(m["iso"])
            else:
                y = m["y"] or m["y2"]; mo, da = (MON.index(m["mon"].lower()) + 1, int(m["d2"])) if m["mon"] else (int(m["m"]), int(m["d"])); d = dt.date(int(y) + (2000 if len(y) == 2 else 0) if y else end, mo, da)
                if not y and d > today(): d = d.replace(year=d.year - 1)
        except ValueError: continue
        c = files._cents(m["a"]); out.append((str(d), c if c < 0 else abs(c) * (1 if sign > 0 or PLUS.search(m["text"]) else -1), m["text"].strip()))
    return out


def rows(text="", pdf="", name=""):
    """-> (rows, notes). An export with columns is exact; the lines of a PDF or of pasted words are read as well as they can be, and that is said"""
    if pdf:
        from . import docs
        P = docs.pdf_pages(base64.b64decode(pdf)); text = "\n".join(p["text"] for p in P)
        if not text.strip(): raise Refused("That PDF is a picture without words. Take the CSV export from the bank's page instead.", "bad_input")
        L, notes = lines(text), ["a PDF is read line by line, so a charge can be missing: the CSV export is exact"]
    else:
        try: R, notes = files.money(io.BytesIO(text.encode()), name or "statement.csv"); L = [(r["date"], r["cents"], r["text"]) for _, r in R if r["status"] == "settled"]
        except Refused: L, notes = lines(text), ["read line by line, so a charge can be missing"]
    if not L: raise Refused("I found no line with a day and an amount in that file. Take the CSV export from the bank's page.", "bad_input")
    pos = [x for x in L if x[1] > 0]
    if len(pos) > 2 * (len(L) - len(pos)) and not any(PLUS.search(x[2]) for x in pos[:3]): L = [(d, -c, t) for d, c, t in L]; notes.append("the charges stood there without a minus, so I read plus as money you spent")          # a card's own export
    return sorted(L), notes


# ------------------------------------------------------------------ what repeats
NOISE = re.compile(r"\b(?:pos|debit|credit|card|purchase|recurring|payment|authorized|on|ach|web|ppd|id|ref|visa|mastercard|inc|llc|co|corp|www|com|bill|autopay|online|pending|ending|in|us|usa|th|st|nd)\b|https?|[*#/.,:;_-]|\b\w*\d\w*\b", re.I)
SUB = re.compile(r"\b(?:membership|subscri\w*|premium|plus|pro|monthly|annual|yearly|trial|stream\w*|gym|fitness|club|cloud|storage|app|music|news|box|vpn|protect\w*|warranty|insurance|renewal|recurring)\b", re.I)
NEED = re.compile(r"\b(?:rent|mortgage|loan|insur\w*|electric\w*|energy|power|gas|water|sewer|utilit\w*|phone|mobile|wireless|internet|fiber|car payment|auto pay\w*|daycare|child\w*|medical|health|tuition|student|tax\w*|hoa)\b", re.I)
SPAN = (("week", 6, 8, 3), ("month", 26, 35, 2), ("quarter", 85, 97, 2), ("year", 350, 380, 2))
who = lambda t: " ".join(w for w in NOISE.sub(" ", low(t.replace("'", ""))).split()[:3]) or low(t)[:30]


def beat(P):
    """every how long this payee charges, or ''. One left-out month is forgiven when there are three charges or more"""
    gaps = [(D(b[0]) - D(a[0])).days for a, b in zip(P, P[1:])]
    for w, a, b, least in SPAN:
        if len(P) >= least and all(a <= g <= b for g in gaps): return w
    if len(P) >= 4 and sum(26 <= g <= 35 for g in gaps) >= len(gaps) - 1 and all(26 <= g <= 66 for g in gaps): return "month"
    return ""


def hunt(L):
    """rows -> {"found", "maybe", "twice"}. Found = the same payee, about the same amount, in a steady rhythm. Shops he visits at random days never get in"""
    end, G_, found, maybe, twice = max(x[0] for x in L), {}, [], [], []
    for d, c, t in L:
        if c < 0 and not MOVE.search(t): G_.setdefault(who(t), []).append((d, -c, t))
    for w, P in G_.items():
        for a, b in zip(P, P[1:]):
            if a[1] == b[1] and (D(b[0]) - D(a[0])).days <= 1 and a[1] >= 300: twice.append({"title": name_of(b[2], w), "cents": b[1], "day": b[0]})
        one = [p for i, p in enumerate(P) if not i or P[i - 1][:2] != p[:2]]; sets = [one] if beat(one) and min(p[1] for p in one) >= .6 * max(p[1] for p in one) else []
        if not sets:                                                                                     # one company, several plans: each amount on its own
            left = one
            while left: a = left[0][1]; S = [p for p in left if abs(p[1] - a) <= max(50, a * .03)]; left = [p for p in left if p not in S]; sets += [S] if beat(S) else []
        for S in sets:
            e = beat(S); d, c, t = S[-1]; age = (D(end) - D(d)).days; gone = age > {"week": 12, "month": 45, "quarter": 110, "year": 400}[e]; first = S[0][1]
            found.append({"payee": w, "title": name_of(t, w), "cents": c, "every": e, "n": len(S), "last": d, "next": str(step(D(d), e)), "year": round(c * EVERY[e] * 12), "was": first if c > first * 1.02 and c - first >= 50 else 0, "gone": gone, "need": bool(NEED.search(t)), "steady": len({p[1] for p in S}) == 1})
        if not sets and len(one) == 1 and SUB.search(one[0][2]): maybe.append({"title": name_of(one[0][2], w), "cents": one[0][1], "day": one[0][0]})
    return {"found": sorted(found, key=lambda f: -f["year"]), "maybe": maybe[:12], "twice": twice[:12], "from": min(x[0] for x in L), "to": end, "n": len(L)}


def name_of(t, w): return " ".join(x.capitalize() for x in w.split()) or t[:30]
def per(r): return f"{usd(r['cents'])} a {r['every']}"
def subs():
    """every charge that repeats and still runs, his own words and the statement together, with the next day rolled forward"""
    L = []
    for r in store.find("subscription", scope="real", limit=2000):
        if r.get("status") in ENDED or not r.get("cents") or r.get("every") not in EVERY: continue
        n = r.get("next") or ""
        if n and D(n[:10]) < today():
            d = first = D(n[:10]); k = 0
            while d < today(): k += 1; d = step(first, r["every"], k)
            n = str(d)
        L.append({**r, "next": n[:10], "year": round(r["cents"] * EVERY[r["every"]] * 12), "need": r.get("need") if r.get("need") is not None else bool(NEED.search(r["title"]))})
    return sorted(L, key=lambda r: -r["year"])


@tool("statement_ask", "How to give me a bank or card statement: he opens it, I read it on the device", G, "read", {})
def statement_ask(ctx): return out("Open your bank's own page, take the export of the last three months as a CSV file, then tap Choose the file. I read it here, nothing leaves this device, and the file itself is not kept.", pick="statement", follow=["Choose the file"])


@tool("statement_read", "Find what charges you again and again in a statement you opened. Read on this device; only the repeating charges are kept", G, "write", {"text": {"type": "string", "maxLength": 6000000}, "pdf": {"type": "string", "maxLength": 20000000}, "name": {"type": "string", "maxLength": 200}})
def statement_read(ctx, text="", pdf="", name=""):
    if not (text or pdf): return statement_ask(ctx)
    L, notes = rows(text, pdf, name); H = hunt(L); have = store.find("subscription", scope="real", limit=2000); new = []
    for f in H["found"]:
        old = next((r for r in have if r.get("payee") == f["payee"] and (not r.get("hunt") or abs(r["cents"] - f["cents"]) <= max(50, .4 * r["cents"]))), None) or next((r for r in have if not r.get("hunt") and low(r["title"]) and set(low(r["title"]).split()) <= set(f["payee"].split())), None)
        if old and old.get("status") in ENDED:
            if f["last"] > str(old.get("ended") or "9999"): f["zombie"] = True                               # he canceled it and it charged him again
            continue
        if f["gone"]: continue
        store.put("subscription", {"payee": f["payee"], "cents": f["cents"], "currency": "USD", "every": f["every"], "next": f["next"], "status": (old or {}).get("status") or "on", "need": f["need"], **({} if old else {"title": f["title"], "hunt": True})}, **({"id": old["id"]} if old else {"key": f"hunt {f['payee']} {f['cents']}"}), source="statement", by=ctx["agent"]); new.append(f)
    H["found"] = [f for f in H["found"]]; store.meta("bills.hunt", {**H, "day": str(today()), "notes": notes}); return report(H, notes)


def report(H, notes=()):
    F = [f for f in H["found"] if not f["gone"]]; days = (D(H["to"]) - D(H["from"])).days + 1; year = sum(f["year"] for f in F); cut = [f for f in F if not f["need"]]
    if not F: return out(f"I read {n_(H['n'], 'line')} from {n_(days, 'day')} and found no charge that repeats." + (" That is a short stretch: give me three months and I see more." if days < 60 else "") + (f" {n_(len(H['maybe']), 'charge')} could be a subscription: " + ", ".join(m["title"] for m in H["maybe"][:3]) + "." if H["maybe"] else ""), hunt=H)
    say = f"{n_(len(F), 'charge')} repeat{'s' if len(F) == 1 else ''}: {usd(round(year / 1200) * 100)} a month, {usd(round(year / 100) * 100)} a year."
    if cut: say += f" Not a basic need: {', '.join(f'{f_name(f)} {per(f)}' for f in cut[:3])}."
    if Z := [f for f in H["found"] if f.get("zombie")]: say += f" {Z[0]['title']} charged you again after you canceled it."
    if H["twice"]: t = H["twice"][0]; say += f" {t['title']} took {usd(t['cents'])} twice around {store.nice(D(t['day']), '%B %d')}: look at that one."
    if U := [f for f in F if f["was"]]: say += f" {U[0]['title']} went from {usd(U[0]['was'])} to {usd(U[0]['cents'])}."
    P = [f"{f['title']}: {per(f)}, {year_(f)} a year, {f['n']} charges, next about {store.nice(D(f['next']), '%B %d')}" + (f", was {usd(f['was'])}" if f["was"] else "") + ("" if f["steady"] or f["was"] else ", the amount moves") + (", a basic need" if f["need"] else "") for f in F]
    P += [f"Looks ended: {f['title']}, last on {store.nice(D(f['last']), '%B %d')}" for f in H["found"] if f["gone"]] + [f"Could be a subscription, seen once: {m['title']} {usd(m['cents'])}, {store.nice(D(m['day']), '%B %d')}" for m in H["maybe"]] + [f"Charged twice: {t['title']} {usd(t['cents'])}, {store.nice(D(t['day']), '%B %d')}" for t in H["twice"]]
    if days < 60: P.append("This covers less than two months, so yearly and most monthly charges cannot show yet.")
    return out(say, "\n".join([say, "", *P, *[cap(n) + "." for n in notes]]), hunt=H, follow=["What should I cancel?", "Forget my statement"])
f_name = lambda f: f["title"]


@tool("statement_forget", "Take away everything a statement gave me", G, "write", {})
def statement_forget(ctx):
    L = [r for r in store.find("subscription", scope="real", limit=2000) if r.get("hunt") and r.get("status") != "gone"]
    for r in L: store.put("subscription", {"status": "gone", "title": "removed", "payee": "", "cents": 0, "next": ""}, id=r["id"], by="owner")
    store.meta("bills.hunt", {}); return out(f"Forgotten: {n_(len(L), 'charge')} from the statement. The file itself was never kept.")


@tool("bills_all", "Everything that charges you again and again, and what it comes to", G, "read", {})
def bills_all(ctx):
    L = subs()
    if not L: raise Refused("I know no bill of yours yet. Say: read my statement. Or tell me one: my rent is 900 a month, due on the first.", "not_ready")
    m = round(sum(r["year"] for r in L) / 12); need = round(sum(r["year"] for r in L if r["need"]) / 12); N = sorted((r for r in L if r["next"]), key=lambda r: r["next"]); say = f"{n_(len(L), 'bill')}, {usd(m)} a month." + (f" {usd(need)} of that are basic needs." if need else "") + (f" Next: {N[0]['title']}, {usd(N[0]['cents'])}, {nice(N[0]['next'])}." if N else "")
    return out(say, "\n".join([say, ""] + [f"{r['title']}: {per(r)}" + (f", next {nice(r['next'])}" if r["next"] else ", no day on file") + (", to cancel" if r.get("status") == "cut" else "") for r in L]), follow=["What should I cancel?"])


@tool("bill_day", "Write down a bill with its amount and the day it is due", G, "write", {"what": T, "amount": T, "every": T, "next": T}, need=["what", "amount"])
def bill_day(ctx, what, amount, every="month", next=""):
    from .tools_money import bill_note
    what = re.sub(r"^(?:my|the|our) ", "", what.strip(), flags=re.I); w = clock.at(re.sub(r"^(?:due |on |every )+", "on ", next)) if next else None; r = bill_note(ctx, what, amount, every, str(w.start.date()) if w else ""); d = store.get(r["id"])
    return out(f"Noted: {what}, {usd(d['cents'])} a {every}" + (f", next {nice(d['next'])}." if d["next"] else ". Which day is it due? Say: the " + what.lower() + " is due on the first."))


@tool("bill_due", "Set the day a bill is due", G, "write", {"what": T, "day": T}, need=["what", "day"])
def bill_due(ctx, what, day):
    r = find(what); w = clock.at(re.sub(r"^(?:on )?", "on ", day)) or clock.at(day)
    if not r: raise Refused(f"I have no bill called {what}. Say it with the amount: my {what} is 60 a month, due on the first.", "bad_input")
    if not w: raise Refused("Which day?", "which", slot="day", want="time", args={"what": what})
    store.put("subscription", {"next": str(w.start.date())}, id=r["id"], by="owner"); return out(f"Noted: {r['title']} is due {nice(str(w.start.date()))}.")


W = lambda s: {w for w in re.findall(r"[a-z0-9]+", str(s).lower()) if w not in ("my", "the", "a", "subscription", "membership", "plan", "bill", "account", "that", "it", "payment")}
def find(what, L=None): w = W(what); H = [r for r in (subs() if L is None else L) if w and (w <= W(r["title"]) or W(r["title"]) and W(r["title"]) <= w)]; return H[0] if H else None


@tool("cut_ask", "Which repeating charges to look at first, the dearest that are no basic need", G, "read", {})
def cut_ask(ctx):
    L = [r for r in subs() if not r["need"] and r.get("status") != "cut" and not r.get("kept")]; C = [r for r in subs() if r.get("status") == "cut"]
    if not L and not C: raise Refused("I know no repeating charge you could cancel. Say: read my statement, and I look for them on this device.", "not_ready") if not subs() else Refused("Every repeating charge I know is a basic need or one you keep.", "not_ready")
    if not L: return out(f"All decided. Still to cancel by you: {', '.join(r['title'] for r in C)}.")
    r = L[0]; say = f"Look at {r['title']} first: {per(r)}, {year_(r)} a year" + (f", next on {nice(r['next'])}" if r["next"] else "") + ". I cannot see whether you use it. Used it in the last month? Say: keep " + r["title"] + f". If not: I want to cancel {r['title']}."
    return out(say, "\n".join([say, ""] + [f"{x['title']}: {per(x)}, {year_(x)} a year" for x in L] + [f"Marked to cancel: {x['title']}" for x in C]), follow=[f"Keep {r['title']}", f"I want to cancel {r['title']}"])


@tool("cut_set", "He keeps a repeating charge, or marks it to cancel himself", G, "write", {"what": T, "to": {"type": "string", "enum": ["keep", "cut"]}}, need=["what", "to"])
def cut_set(ctx, what, to):
    r = find(what)
    if not r: raise Refused(f"I have no repeating charge called {what}.", "bad_input")
    if to == "keep": store.put("subscription", {"status": "on", "kept": str(today())}, id=r["id"], by="owner"); return out(f"Kept: {r['title']}. I do not bring it up again.", follow=["What should I cancel?"])
    store.put("subscription", {"status": "cut", "kept": ""}, id=r["id"], by="owner"); d = D(r["next"]) - dt.timedelta(1) if r["next"] else None; d = max(d, today()) if d else None; url = None
    try: url = tools.call("sub_cancel", {"what": r["title"]}, ctx["agent"]).get("sources")
    except Exception: url = None
    return out(f"Marked. I cannot cancel it for you: open their page and do it" + (f" by {nice(d)}, the day before it charges again" if d else "") + f". That saves {year_(r)} a year. When it is done, say: I canceled {r['title']}.", **({"sources": url} if url else {}), follow=[f"Remind me {('on ' + store.nice(d, '%B %d')) if d and d > today() else 'tomorrow'} to cancel {r['title']}", f"I canceled {r['title']}"])


@tool("cut_done", "He canceled a repeating charge", G, "write", {"what": T}, need=["what"])
def cut_done(ctx, what):
    r = find(what)
    if not r: raise Refused(f"I have no repeating charge called {what}.", "bad_input")
    from .tools_personal import sub_end
    off = " Its reminder is off." if "reminder" in sub_end(ctx, r["title"])["say"] else ""; store.put("subscription", {"status": "cancelled", "ended": str(today())}, id=r["id"], by="owner"); s = store.meta("bills.saved") or []; store.meta("bills.saved", [*s, {"title": r["title"], "year": r["year"], "day": str(today())}]); k = sum(x["year"] for x in [*s, {"year": r["year"]}])
    return out(f"Done: {r['title']} is off. That is {year_(r)} a year" + (f", {usd(round(k / 100) * 100)} with the ones before" if s else "") + f".{off} If the next statement still shows it, I tell you.", follow=["What should I cancel?"])


# ------------------------------------------------------------------ new-account bonuses
SPANS = {"day": 1, "week": 7, "month": 30}
CHECK = "the last day to open and to meet every rule; what they count as a direct deposit; the monthly fee and how it is waived; how long the account has to stay open, or they take the bonus back; whether you had an account there before; whether they pull your credit; and that the bonus usually counts as income, so keep the letter for taxes"
bonuses = lambda open_=True: [b for b in store.find("bonus", scope="real", limit=500) if not open_ or b["status"] in ("open", "met", "paid") and not (b["status"] == "paid" and (not b.get("keep") or b["keep"] <= str(today())))]


def read_bonus(t):
    """the parts of an offer in his words; only what is there"""
    s = " ".join(t.replace("’", "'").split()); d = {}; g = lambda rx: re.search(rx, s, re.I)
    if m := g(rf"(?P<a>{AMT}) (?:new[- ]account |sign[- ]?up |welcome |bank |checking |savings |cash |account )*bonus") or g(rf"bonus (?:of |is |for |: ?)?(?P<a>{AMT})"): d["cents"] = cents(m["a"])[0]
    if m := g(rf"(?:deposits?|put in|move in|bring in|pay in|transfer)(?: of| totaling| at least| a total of| me| in)* (?P<a>{AMT})") or g(rf"(?P<a>{AMT})(?: in| of)? (?:direct )?deposits?"): d["need"] = cents(m["a"])[0]; d["how"] = "direct deposit" if g(r"direct deposit|paycheck") else "deposit"
    elif m := g(rf"spend(?:ing)? (?:at least )?(?P<a>{AMT})"): d["need"] = cents(m["a"])[0]; d["how"] = "spending"
    elif m := g(r"(?P<n>\d+) (?:debit |card )*(?:purchases|transactions|payments|swipes)"): d["times"] = int(m["n"])
    if m := g(r"(?:within|in|have|after|first|got) (?:the )?(?:first |next )?(?P<n>\d+) (?P<u>day|week|month)s?"): d["within"] = int(m["n"]) * SPANS[m["u"].lower()]
    if m := g(r"(?:keep|leave|stay|hold)(?:s|ing)? (?:it |the account |that )?open (?:for )?(?:at least )?(?P<n>\d+) (?P<u>day|week|month)s?"):
        d["hold"] = int(m["n"]) * SPANS[m["u"].lower()]
        if d.get("within") == d["hold"] and len(re.findall(r"\d+ (?:day|week|month)", s)) < 2: d.pop("within")
    if m := g(rf"(?P<a>{AMT}) (?:a month(?:ly)? |monthly )?(?:monthly )?fee"): d["fee"] = cents(m["a"])[0]
    if m := g(r"(?:account|card|checking|savings) (?:at|with|from) (?P<n>[\w&' ]+?)(?= (?:yesterday|today|on|for|last|this|with|and|that|which|has)\b|[,.;]|$)"): d["title"] = cap(m["n"].strip())
    if m := g(r"(?:opened|opening)(?: (?!yesterday|on |today|last)[\w'&]+){0,7} (?P<w>yesterday|today|last \w+|on [\w ]+?(?=[,.]|$| for| with))"):
        if w := clock.at(m["w"]): d["opened"] = str(min(w.start.date(), today()))
    return d


def state(b):
    """what is missing, by when -> one plain sentence"""
    left = (b.get("need") or 0) - (b.get("done") or 0); keep = f" Keep it open until {store.nice(D(b['keep']), '%B %d')}, or they can take the bonus back." if b.get("keep") else " How long it has to stay open is not on file."
    if b["status"] == "paid": return f"{b['title']}: {usd(b['cents']) if b.get('cents') else 'the bonus'} came in." + keep
    if b["status"] == "met": return f"{b['title']}: your part is done by your own word. The {usd(b['cents']) if b.get('cents') else 'bonus'} is not here yet." + keep
    n = (D(b['until']) - today()).days if b.get("until") else None; what = (f"{usd(max(left, 0))} of {usd(b['need'])} {b.get('how', 'deposit')} still to go" if b.get("need") else f"{max(b['times'] - b.get('did', 0), 0)} of {b['times']} payments still to go" if b.get("times") else "what it asks for is not on file")
    if n is not None and n < 0: return f"{b['title']}: the last day was {store.nice(D(b['until']), '%B %d')}, and {what}. Look at the offer's rules before you close anything."
    return f"{b['title']}{', ' + usd(b['cents']) if b.get('cents') else ''}: {what}" + (f", last day {store.nice(D(b['until']), '%B %d')}, {n_(n, 'day')}." if n is not None else ". The last day is not on file.") + (keep if b.get("keep") else "")


def pick(what=""):
    L = bonuses()
    if not L: raise Refused("No bonus is on file. When you opened an account, say for example: I opened an account today, 300 dollar bonus, deposit 1,000 within 90 days.", "not_ready")
    if what and (r := find(what, L)): return r
    if len(L) == 1: return L[0]
    raise Refused(f"Which one: {', '.join(b['title'] for b in L[:5])}?", "which", slot="what", choices=[{"id": b["title"], "title": b["title"]} for b in L[:5]])


@tool("bonus_note", "Keep a new-account bonus: what it pays, what it asks for, by when", G, "write", {"text": T}, need=["text"])
def bonus_note(ctx, text):
    d = read_bonus(text); new = re.search(r"\b(?:opened|opening|new|add|track|another)\b|\b(?:want to|will|to|and) open\b", text, re.I); L = [b for b in bonuses() if b["status"] == "open"]; old = None if new or not L else find(d.get("title", ""), L) or (L[0] if len(L) == 1 else None)
    if not old and not d: return bonus_rules(ctx)
    r = {**(old or {}), **d}; opened = r.get("opened") or str(today()); f = {k: r[k] for k in ("cents", "need", "how", "times", "within", "hold", "fee") if k in r}; n = len(bonuses(False)) + 1
    f |= {"title": r.get("title") or f"New account {n}", "opened": opened, "until": str(D(opened) + dt.timedelta(r["within"])) if r.get("within") else "", "keep": str(D(opened) + dt.timedelta(r["hold"])) if r.get("hold") else "", "status": "open"}
    b = store.put("bonus", f, **({"id": old["id"]} if old else {}), by="owner"); lack = [w for k, w in (("cents", "how much it pays"), ("within", "how many days you have"), ("hold", "how long it has to stay open")) if not r.get(k)]
    if not (r.get("need") or r.get("times")): lack.insert(0, "what you have to do")
    fee = f" The {usd(r['fee'])} fee a month takes {usd(r['fee'] * max(1, round((r.get('hold') or r.get('within') or 90) / 30)))} of it if you do not get it waived." if r.get("fee") else ""
    return out(f"Written down. {state(b)}{fee}" + (f" Not on file yet: {', '.join(lack)}. Look in the offer and tell me." if lack else ""), f"{state(b)}{fee}\nCheck in the offer: {CHECK}.", follow=["What is left on my bonuses?"])


@tool("bonus_did", "Count a deposit toward a bonus", G, "write", {"amount": T, "what": T}, need=["amount"])
def bonus_did(ctx, amount, what=""):
    b = pick(what); c = cents(amount)[0]; done = (b.get("done") or 0) + c; met = bool(b.get("need")) and done >= b["need"]; late = b.get("until") and str(today()) > b['until']
    b = store.put("bonus", {"done": done, "status": "met" if met and not late else b["status"]}, id=b["id"], by="owner"); return out(f"Counted: {usd(c)}. " + state(b) + (" Only the bank decides what counts as a direct deposit." if b.get("how") == "direct deposit" and not met else ""))


@tool("bonus_set", "A bonus came in, or he is done with its rules, or he drops it", G, "write", {"to": {"type": "string", "enum": ["met", "paid", "off"]}, "what": T}, need=["to"])
def bonus_set(ctx, to, what=""):
    b = pick(what); b = store.put("bonus", {"status": to, **({"paid": str(today())} if to == "paid" else {})}, id=b["id"], by="owner")
    return out(f"Dropped: {b['title']}. The account itself is yours to close." if to == "off" else state(b) + (" It usually counts as income: keep the letter, and ask a tax preparer." if to == "paid" else ""))


@tool("bonus_show", "Every bonus: what is left to do, the last day, how long to keep the account", G, "read", {})
def bonus_show(ctx):
    L = sorted(bonuses(), key=lambda b: (b["status"] != "open", b.get("until") or "9999"))
    if not L: pick()
    s = sum(b.get("cents") or 0 for b in L if b["status"] != "paid"); return out(state(L[0]) + (f" {len(L) - 1} more on file." if len(L) > 1 else ""), "\n".join([*map(state, L), f"Not here yet: {usd(s)}, if every rule is met. I have not checked any offer."]))


@tool("bonus_rules", "What to check before he opens an account for a bonus", G, "read", {})
def bonus_rules(ctx): return out("You open it yourself, I keep the dates. Before you do, read these in the offer: the last day, what counts as a direct deposit, the monthly fee, and how long it has to stay open. Then tell me: I opened an account today, 300 dollar bonus, deposit 1,000 within 90 days.", f"Before you open an account, read in the offer: {CHECK}.\nIt pays one to three months later, so it is no answer to a bill this month. I check no offers and I promise no payout.")


# ------------------------------------------------------------------ the paycheck
RHYTHM = {"every week": "week", "weekly": "week", "a week": "week", "per week": "week", "every two weeks": "two", "every 2 weeks": "two", "every other week": "two", "biweekly": "two", "bi-weekly": "two", "twice a month": "semi", "every month": "month", "monthly": "month", "a month": "month", "per month": "month", "once a month": "month"}
def pay(): return store.meta("pay") or {}
def paydays(p, start, n=3):
    """the next n paydays from a day on (that day counts)"""
    if p.get("days"):
        L, m = [], start.replace(day=1)
        while len(L) < n:
            end = (m + dt.timedelta(32)).replace(day=1) - dt.timedelta(1); L += [d for d in sorted({min(m.replace(day=1) + dt.timedelta(x - 1), end) for x in p["days"]}) if d >= start]; m = end + dt.timedelta(1)
        return L[:n]
    if not p.get("next"): return []
    d, every = D(p["next"]), p.get("every")
    if every == "month": k = 0; L = []; first = d
    if every == "month":
        while len(L) < n: d = step(first, "month", k); k += 1; L += [d] if d >= start else []
        return L
    if every not in ("week", "two"): return [d] if d >= start else []
    s = 7 if every == "week" else 14; d += dt.timedelta(max(0, -(-(start - d).days // s)) * s); return [d + dt.timedelta(s * i) for i in range(n)]


def due(a, b):
    """bills that fall from day a up to, not including, day b -> [(day, record)]; and the ones without a day"""
    L, no = [], []
    for r in subs():
        if not r["next"]: no.append(r); continue
        first = D(r["next"]); d, k = first, 0
        while d < b:
            if d >= a: L.append((d, r))
            k += 1; d = step(first, r["every"], k)
    return sorted(L, key=lambda x: x[0]), no


@tool("pay_note", "Keep when his paycheck comes and how much it is. Stays on this device", G, "write", {"amount": T, "every": T, "next": T}, need=[])
def pay_note(ctx, amount="", every="", next=""):
    p = pay(); e = RHYTHM.get(every.lower().strip(), "") if every else ""
    if amount: p["cents"] = cents(amount)[0]
    if D2 := [int(x) for x in re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", every)] if not e else []: p.update(days=[x for x in D2 if 1 <= x <= 31], every="semi", next="")
    elif re.search(r"\bfirst\b|\bfifteenth\b|last day", every, re.I): p.update(days=[x for w, x in (("first", 1), ("fifteenth", 15), ("last day", 31)) if w in every.lower()], every="semi", next="")
    elif m := re.search(r"\bevery (other )?(\w+day)s?\b", every, re.I): p.update(every="two" if m[1] else "week", days=[]); next = next or m[2]
    elif e: p.update(every=e, **({"days": [1, 15]} if e == "semi" and not p.get("days") else {} if e == "semi" else {"days": []}))
    if next:
        w = clock.at(re.sub(r"^(?:on )?", "on ", next)) or clock.at(next)
        if not w: raise Refused("When is the next payday?", "which", slot="next", want="time")
        d = w.start.date(); d = d if d >= today() else d + dt.timedelta(7); d = today() if next.lower().strip(" .") == today().strftime("%A").lower() else d; p["next"] = str(d)
        if p.get("days") and not every: p["days"] = []
    store.meta("pay", p); L = paydays(p, today()); lack = [w for k, w in (("cents", "how much it is: my paycheck is 900"), ("every", "how often: every two weeks")) if not p.get(k)] + ([] if L else ["the next day: next payday is Friday"])
    return out("Kept on this device" + (f": {usd(p['cents'])}" if p.get("cents") else "") + (f", next on {nice(L[0])}" if L else "") + "." + (f" Still missing: {'; '.join(lack)}." if lack else " Say: plan my paycheck."), follow=["Plan my paycheck"] if not lack else [])


def ready(need=True):
    p = pay(); L = paydays(p, today() + dt.timedelta(1))
    if not L: raise Refused("I do not know your payday. Say it once: I get paid 900 every two weeks, next on Friday.", "not_ready")
    return p, L


@tool("pay_when", "When the next paycheck comes", G, "read", {})
def pay_when(ctx):
    p, L = ready(); T_ = paydays(p, today(), 1); now = T_ and T_[0] == today(); d = L[0]; n = (d - today()).days; B, _ = due(today(), d)
    return out(("Today is payday. The one after: " if now else "Payday is ") + f"{nice(d)}, {'tomorrow' if n == 1 else f'in {n} days'}." + (f" Before that: {', '.join(r['title'] + ' ' + usd(r['cents']) for _, r in B[:3])}." if B else ""), follow=["How much is left until payday?"])


@tool("pay_left", "What is left until payday after the bills that come before it, for each day", G, "read", {"have": T, "minus": T})
def pay_left(ctx, have="", minus=""):
    p, L = ready(); d = L[0]; n = max(1, (d - today()).days); B, no = due(today(), d); b = sum(r["cents"] for _, r in B); old = ""
    if have and re.match(r"(?:can|could|should|do|is|are)\b", have, re.I):                                # he asked something else instead of answering
        x = tools.match(have); return tools.call(*x, ctx["agent"]) if x and x[0] != "pay_left" else out("Say it like this: I have 400 until payday.")
    if have: c = cents(have)[0]
    else:
        K = [x for x in store.find("balance", scope="real", limit=200) if not x.get("owe") and re.search(r"check|cash|bank|account|wallet", x["title"], re.I) and x["currency"] == "USD" and (today() - D(x["day"])).days <= 3]
        if not K: raise Refused(f"What is in your checking right now? Say: I have 400 until payday." + (f" Bills before {nice(d)}: {usd(b)}." if B else ""), "which", slot="have", want="text", args={"minus": minus} if minus else {})
        c = sum(x["cents"] for x in K); o = min(x["day"] for x in K); old = f" The balance is from {nice(o)}." if o != str(today()) else ""
    m = cents(minus)[0] if minus else 0; left = c - b - m; say = f"Until {nice(d)}: {usd(c)}" + (f", less {usd(b)} of bills" if b else ", no bill with a day before that") + (f", less {usd(m)}" if m else "") + (f", leaves {usd(left)}, {usd(left // n // 100 * 100)} a day for {n_(n, 'day')}." if left >= 0 else f": {usd(-left)} short. Move or call about one bill before its day: {max(B, key=lambda x: x[1]['cents'])[1]['title'] if B else 'the biggest one'} first.")
    return out(say + old + (f" Without a day, so not counted: {', '.join(r['title'] for r in no[:3])}." if no else ""), "\n".join([say, "", *[f"{nice(x)}: {r['title']} {usd(r['cents'])}" for x, r in B], "Food, gas and anything not written down is not in this."]), left=left)


@tool("pay_plan", "Where the next paycheck goes: the bills until the one after, then what is left for each day", G, "read", {"aside": T})
def pay_plan(ctx, aside=""):
    p, L = ready(); T_ = paydays(p, today(), 1); a = today() if T_ and T_[0] == today() else L[0]; b = next((x for x in paydays(p, a + dt.timedelta(1), 1)), None)
    if not p.get("cents"): raise Refused("How much is the paycheck, after taxes? Say: my paycheck is 900.", "not_ready")
    if not b: raise Refused("How often does it come? Say: I get paid every two weeks.", "not_ready")
    B, no = due(a, b); s = sum(r["cents"] for _, r in B); keep = cents(aside)[0] if aside else 0; left = p["cents"] - s - keep; n = (b - a).days
    say = f"{'Today' if a == today() else cap(nice(a))}: {usd(p['cents'])} comes in. Bills until {nice(b)}: {usd(s)}." + (f" Set aside: {usd(keep)}." if keep else "") + (f" That leaves {usd(left)}, about {usd(left // n // 100 * 100)} a day." if left >= 0 else f" That is {usd(-left)} short, so one bill has to move or wait. Call them before the day, not after.") + (f" Not counted, because I know no day: {', '.join(r['title'] for r in no[:3])}." if no else "")
    return out(say, "\n".join([say, "", *[f"{nice(d)}: {r['title']} {usd(r['cents'])}" for d, r in B], "Pay the basic needs first. Food, gas and anything not written down is not in this."]), left=left, follow=["What should I cancel?"])


# ------------------------------------------------------------------ which of these a sentence means
E_ = "|".join(sorted(map(re.escape, RHYTHM), key=len, reverse=True)); DAYS = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
WHEN = rf"(?:{E_}|every (?:other )?{DAYS}|(?:on )?the (?:\d{{1,2}}(?:st|nd|rd|th)?|first|fifteenth|last day)(?: and (?:the )?(?:\d{{1,2}}(?:st|nd|rd|th)?|fifteenth|last day))?(?: of (?:the|every|each) month)?)"
HEAR = [(re.compile(r + r"[ .!?]*", re.I), n, a) for r, n, a in (
    (r"(?:please |can you |could you |help me )?(?:read|check|look (?:at|through|over)|go through|scan|open|hunt|analy[sz]e) (?:my |the |this |a )?(?:bank |card |credit card |account )*statements?(?: for (?:me|subscriptions|bills|charges))?|(?:please |can you )?(?:find|hunt|look for|show me|catch) (?:my |the |all my |any )?(?:forgotten |hidden |old |unused |repeating |recurring )*(?:subscriptions|bills|charges)(?: (?:i|that i) (?:forgot|don't use|do not use).*)?|bill hunt(?:er)?|hunt (?:down )?my bills|choose (?:the|a) (?:file|statement)", "statement_ask", {}),
    (r"(?:forget|delete|throw away|remove) (?:my |the )?(?:bank )?statement(?: data| again)?", "statement_forget", {}),
    (r"(?:what are|show(?: me)?|list|read me) (?:all )?(?:of )?my (?:monthly |repeating |regular )?bills|my bills|what bills do i have|(?:how much|what) (?:do|are) (?:all )?my (?:monthly )?bills(?: cost| come to| add up to)?(?: (?:a|per|each|every) month| in all| together)?|how much do i (?:pay|spend) (?:on|in|for) (?:bills|subscriptions)(?: (?:a|per|each|every) month)?", "bills_all", {}),
    (r"(?:what|which)(?: subscriptions?| bills?| charges?| one| ones| of (?:them|those|my subscriptions))? (?:should|could|can) i (?:cancel|cut|drop|get rid of|stop paying(?: for)?)(?: first| now| next)?|where can i save(?: money)?|how (?:can|do) i (?:save (?:money )?on|cut|lower) my (?:monthly )?bills", "cut_ask", {}),
    (rf"(?:my |the |our )?(?P<what>rent|mortgage|[\w&' -]{{2,30}}? (?:bill|payment|insurance|subscription|membership|loan|plan)|(?:car |health |home )?insurance|internet|electric(?:ity)?|electric|water|gas|phone|gym|daycare) (?:is|costs(?: me)?|runs(?: me)?) (?P<amount>{AMT}) (?:a|every|per|each) (?P<every>week|month|quarter|year)(?:,? ?(?:and )?(?:it(?:'s| is) )?(?:due|comes(?: out)?|charged|renews|is due)? ?(?P<next>(?:on |every )?(?:the )?[\w ,]+))?", "bill_day", {}),
    (r"(?:my |the )?(?P<what>rent|mortgage|[\w&' -]{2,30}? (?:bill|payment|insurance|subscription|membership|loan)|insurance|internet|electric(?:ity)?|water|gas|phone|gym) is due (?P<day>(?:on )?(?:the )?(?:\d|first|fifteenth|mon|tue|wed|thu|fri|sat|sun|tomorrow|today|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[\w ,]*)", "bill_due", {}),
    # bonuses
    (r"(?:what(?:'s| is| are)?|show me|when(?:'s| is| are| do i get)|how much|how long|is there|where am i with|how(?:'s| is| are)|list|do i have) ?(?:.{0,30}\b)?(?:my |the |on my |on the )?(?:bank |new account |account |sign[- ]?up )*bonus(?:es)?\b(?: .{0,30})?|my (?:bank |account )*bonus(?:es)?|bonus tracker", "bonus_show", {}),
    (r"(?:what|which)(?: (?:rules|things))? (?:should|do|must) i (?:check|look (?:for|at)|read|know) (?:before|when) (?:i |opening |i'm )?(?:open(?:ing)? )?(?:an? |the )?(?:new )?(?:bank )?(?:account|bonus)(?: for a bonus)?|(?:how do|should i do|how does a?) ?(?:bank |account )*bonus(?:es)?(?: work)?|(?:find|get) me (?:a |some )?(?:bank |account )*bonus(?:es)?|(?:add|track|start) (?:a |my )?(?:new )?(?:bank |account )*bonus", "bonus_rules", {}),
    (rf"i (?:just )?(?:deposited|put|moved|paid|transferred|spent) (?P<amount>{AMT})(?: more)? (?:in(?:to)?|for|toward|towards|on|to|at) (?:the |my )?(?P<what>[\w&' ]*?) ?bonus(?: account)?", "bonus_did", {}),
    (r"(?:the |my )?(?P<what>[\w&' ]*?) ?bonus (?:came(?: in)?|arrived|is here|was paid|got paid|paid out|landed|is paid)(?: today| yesterday)?|i got (?:the |my )?(?P<what2>[\w&' ]*?) ?bonus", "bonus_set", {"to": "paid"}),
    (r"(?:the |my )?(?P<what>[\w&' ]*?) ?bonus (?:rules |conditions |requirements? )?(?:is|are) (?:done|met|finished)|i(?:'m| am) done with (?:the |my )?(?P<what2>[\w&' ]*?) ?bonus(?: rules)?", "bonus_set", {"to": "met"}),
    (r"(?:drop|forget|remove|delete|cancel) (?:the |my )?(?P<what>[\w&' ]*?) ?bonus", "bonus_set", {"to": "off"}),
    # the paycheck
    (rf"(?:i(?:'ll| will)? (?:get|am|'m) paid|i'm paid|my (?:paycheck|pay|salary|wage|check|take[- ]home)(?: pay)? (?:is|comes(?: in)?)|i (?:make|bring home|take home)) ?(?:about |around )?(?P<amount>{AMT})?,? ?(?:after tax(?:es)?,? ?)?(?P<every>{WHEN})(?: after tax(?:es)?)?(?:,? (?:and )?(?:the )?(?:next(?: one| payday| time)?|starting|again|first)(?: is| on)* (?P<next>[\w ,]+))?", "pay_note", {}),
    (rf"my (?:paycheck|take[- ]home(?: pay)?|check) is (?P<amount>{AMT})(?: after tax(?:es)?)?", "pay_note", {}),
    (rf"(?:my )?(?:next )?(?:payday|paycheck) is (?:on )?(?P<next>(?:the |next |this )?(?:{DAYS}|tomorrow|today|\d{{1,2}}(?:st|nd|rd|th)|first|jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*)[\w ,]*)|i(?:'m| am| get) paid (?:next |again )?(?:on )?(?P<next2>(?:next |this )?(?:{DAYS}|tomorrow|today))", "pay_note", {}),
    (r"when (?:do i|will i|am i going to) get (?:paid|my (?:paycheck|money|pay))(?: next| again)?|when(?:'s| is) (?:my )?(?:next )?(?:payday|paycheck|pay ?day)(?: coming)?|how (?:long|many days) (?:until|till|to) (?:my )?(?:next )?(?:payday|paycheck|i get paid)", "pay_when", {}),
    (rf"i(?:'ve| have)?(?: only)?(?: got| have)? (?P<have>{AMT})(?: left)? (?:until|till|to last (?:me )?(?:until|till)|before) (?:my )?(?:next )?(?:payday|paycheck|i get paid)|(?:how much|what)(?: money)? (?:is left|do i have(?: left)?|can i spend|have i got|(?:is|'s) safe to spend|is there)(?: (?:until|till|before) (?:my )?(?:next )?(?:payday|paycheck|i get paid))|what(?:'s| is) (?:left (?:until|till|before) (?:payday|my (?:next )?paycheck)|safe to spend)|how much (?:can i (?:safely )?spend|is safe to spend)(?: (?:today|this week|until payday|right now|now))?|will (?:my money|it|i) (?:last|make it) (?:until|till|to) (?:payday|my (?:next )?paycheck)", "pay_left", {}),
    (rf"(?:can you |help me )?(?:plan|split|divide|sort) (?:out )?(?:my |the )?(?:next )?(?:paycheck|pay|payday)(?: for me)?(?:,? (?:and |but )?(?:put|set|keep) (?P<aside>{AMT}) (?:aside|away))?|(?:and )?(?:put|set|keep) (?P<aside2>{AMT}) (?:aside|away)(?: first)?|where does my (?:next )?paycheck go|paycheck plan(?:ner)?|what do i do with my (?:next )?paycheck", "pay_plan", {}))]
CUTS = ((re.compile(r"(?:i (?:just |have |finally )?|i've (?:just )?)(?:cancell?ed|stopped|ended|quit) (?P<w>.+)|(?P<w2>.+?) is (?:cancell?ed|off|gone)(?: now)?", re.I), "cut_done", None), (re.compile(r"(?:i(?:'d| would)? (?:want|like) to |i'm going to |i will |i'll |let's |help me |can you |please )*(?:cancel|cut|get rid of|stop paying(?: for)?) (?P<w>.+?)(?: for me| please)?", re.I), "cut_set", "cut"), (re.compile(r"(?:i(?:'ll| want to| will)? )?(?:keep|still use|am using|use) (?P<w>.+)", re.I), "cut_set", "keep"))
BONUS = re.compile(r"\bbonus\b", re.I)


def mine(text):
    from .tools_ideas import bare
    t = bare(text)
    if not t or len(t) > 600: return None
    if BONUS.search(t) and re.search(r"\b(?:open(?:ed|ing)?|within|deposit|keep it open|spend|requires?|asks? for|wants|needs|pays)\b", t, re.I) and not re.match(r"(?:what|when|how|should|is|are|do|did|i (?:just )?(?:deposited|put|moved|paid|transferred|spent)|(?:drop|forget|remove|delete|cancel))\b", t, re.I) and read_bonus(t): return "bonus_note", {"text": t}
    if bonuses() and context.talk().get("did") and context.talk()["did"][0]["tool"].startswith("bonus_") and re.match(r"(?:it|i|and|keep|the|within|deposit|spend|\d)\b", t, re.I) and re.search(r"\d", t) and read_bonus(t) and not BONUS.search(t): return "bonus_note", {"text": t}
    for r, n, a in HEAR:
        if m := r.fullmatch(t):
            g = {k.rstrip("2"): v.strip(" ,") for k, v in m.groupdict().items() if v and v.strip(" ,")}
            if n == "pay_plan" and "aside" in g and re.match(r"(?:and )?(?:put|set|keep)", t, re.I) and not (context.talk().get("did") or [{"tool": ""}])[0]["tool"].startswith("pay_"): return None
            if n == "bonus_set" and re.fullmatch(r"(?:the|my|a)?", g.get("what", ""), re.I): g.pop("what", None)
            return n, {**a, **g}
    for r, n, to in CUTS:
        if (m := r.fullmatch(t)) and find(next(x for x in m.groups() if x)): return n, {"what": next(x for x in m.groups() if x), **({"to": to} if to else {})}
    return None


def early_bills(text):
    try: return mine(text)
    except Exception as e: store.log("jarvis", f"tools_bills could not read a sentence: {type(e).__name__}", level="warn"); return None
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_bills"]; tools.EARLY.insert(0, early_bills)
