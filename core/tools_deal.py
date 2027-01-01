"""From the yes to the money: the agreement, the invoice for the first half, what we need from them, a receipt, a quote, a friendly reminder. It works with no AI and no Mac.
Every price comes from agency/pricebook.json or from his own words. His name, address and how he is paid are marked blanks until he tells them once ("my business name is ...").
Nothing is sent, no payment link is made up. A paper goes out when he shares it himself; from then on it does not change any more.

Numbers: 2026-001 on the Mac, 2026-KQ001 on a phone or the PC (two letters of its own for every device), so two devices that never met do not give the same one. The lowest free number is taken,
inside one transaction, from the records themselves: a restart neither doubles nor skips one. A cancelled invoice keeps its number and says cancelled."""
import base64, datetime as dt, json, os, pathlib, re, time
from . import context, docs, missions, store, sync, tools, tools_core, tools_everyday as E, tools_money as MO, tools_quick as Q
from .tools import Refused, tool

G, AG = "Markets and money", "Agency"; T = {"type": "string", "maxLength": 300}; LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ"
PACK = {"starter": r"\bstarter\b", "signature3d": r"\b(?:3 ?-?d|three d|signature)\b", "callengine": r"\bcall ?engine\b|\bgrowth\b"}; SITE = {"starter": "Starter site", "signature3d": "3D Signature site", "callengine": "Call engine"}
FIRST, REST = re.compile(r"\b(?:first half|half|deposit|up ?front|down payment|start(?:ing)? payment|first payment)\b", re.I), re.compile(r"\b(?:second half|other half|last half|rest|remainder|remaining|balance|launch payment|final payment|second payment)\b", re.I)
BLANK = {"name": "[YOUR BUSINESS NAME]", "address": "[YOUR ADDRESS]", "pay": "[HOW THEY PAY YOU]"}; SAYS = {"name": "your business name", "address": "your address", "pay": "how you get paid"}; TELL = {"name": "my business name is", "address": "my business address is", "pay": "clients pay me by"}
NEED = ("the logo", "5 to 10 photos", "the services, with prices if they should show", "the opening hours", "the web address they have, or the one they want"); num = lambda n: MO.usd(round(n * 100))
nice = lambda d: f"{(d := dt.date.fromisoformat(str(d)[:10])):%B} {d.day}, {d.year}"; soon = lambda d: f"{(d := dt.date.fromisoformat(str(d)[:10])):%B} {d.day}"; join = lambda L: ", ".join(L[:-1]) + " and " + L[-1] if len(L) > 1 else "".join(L)


# ------------------------------------------------------------------ the price book, his own details, who it is for
def book(): from agency import bot; return json.loads((pathlib.Path(bot.__file__).parent / "pricebook.json").read_text("utf-8"))
def pack(words): return next((k for k, p in PACK.items() if re.search(p, words or "", re.I)), "")
def price(k): return next(p for p in book()["packages"] if p["id"] == k)
def halves(k): b, p = book(), price(k); a = round(p["setup"] * b["deposit_pct"] / 100, 2); return a, p["setup"] - a
def mine(): return next(iter(store.find("business", limit=1)), {})
def low(s): return " ".join(re.findall(r"[a-z0-9]+", str(s).lower().replace("&", " and ")))
PICK = [{"id": v, "title": v} for v in SITE.values()]
def which(say, slot, **args): raise Refused(say, "which", slot=slot, want="pack", choices=PICK, args=args)
def fits(want, t):
    """is this the answer to my question? A package or an amount, or the name of a business; never the next order (core/context.py asks)"""
    if want == "percent" and re.fullmatch(r"\w+(?: |-)?\w* ?(?:%|percent)(?: off)?", t, re.I): return t
    if want == "firm": t = re.sub(r"^(?:it(?:'s| is) )?(?:for|to) (?=\w)", "", t, flags=re.I); return t if len(t.split()) < 7 and not re.search(r"\d{3}|\b(?:that|about|said|please|owns|runs|wants|needs|lives|works|has a|has an|has the|is a|is an|is the|is my|was|were|owes|likes|loves|hates|paid|told|asked|called)\b", t, re.I) and not re.match(r"(?:send|text|call|email|mail|write|make|show|open|remind|add|set|play|read|tell|find|search|cancel|delete|start|stop|turn|go|give|put|check|i|what|when|who|how|why|where|is|are|do|did|can|my|no|yes)\b", t, re.I) and not tools.match(t) else None
    return t if (amount_of(t)[0] and len(t.split()) < 9 or want == "pack" and pack(t) and len(t.split()) < 7) and not tools.match(t, True) else None
def firm(who):
    """his words for a client -> (the name on the paper, slug, the person or None, is the name known?)"""
    w = re.sub(r"^(?:my client|the client|client|the|my) (?=\w)", "", who.strip(" .,!?\"'"), flags=re.I)
    if not w or re.fullmatch(r"(?:an?|some|another) .+|they|them|him|her|it|that|someone|somebody|a client|(?:the )?client|me|us", w, re.I): return "", "", None
    c = next((r for r in store.find("company", scope="real", limit=5000) if low(r.get("name")) == low(w)), None) or next((r for r in store.find("contact", scope="real", limit=5000) if r.get("company") and low(r["company"]) == low(w)), None)
    p = (c if c and c["kind"] == "contact" else None) or (context.one("contact", w, "who") if not c and context.named(w, ("contact",)) else None) or c and next((x for x in store.find("contact", scope="real", client=c["client"], limit=5) if c["client"]), None)
    name = (c or {}).get("company") or (c or {}).get("name") or (p or {}).get("company") or (p or {}).get("name") or (w if w != w.lower() else " ".join(x if x in ("and", "of", "the", "for") and i else x[:1].upper() + x[1:] for i, x in enumerate(w.split())))
    return name, (c or p or {}).get("client") or "", p or None
def deal(name, slug):
    """what they took: from the last paper of theirs"""
    return next((r["package"] for r in papers() if r.get("package") and (slug and r["client"] == slug or low(r.get("client_name") or re.sub(r"^(?:an?|the) ", "", str(r.get("asked") or ""), flags=re.I)) == low(name))), "")
def papers(): return sorted([r for r in store.find("invoice", scope="real", limit=5000) if r.get("number")] + [r for r in store.find("draft", scope="real", limit=5000) if r.get("type") in ("agreement", "quote", "receipt") and r.get("client_name") is not None], key=lambda r: -r["made"])


# ------------------------------------------------------------------ the number
def series():
    s = store.meta("invoice.series")
    if s is not None: return s
    me = sync.me(); other = {r.get("series") for r in store.find("invoice", limit=5000) if r.get("number") and r.get("device") != me}; L = [a + b for a in LETTERS for b in LETTERS]; i = int(me, 16) % len(L)
    s = next(x for x in (*([""] if os.environ.get("OLYMPUS_PHONE") != "1" and os.name != "nt" else []), *L[i:], *L[:i]) if x not in other); store.meta("invoice.series", s); return s
def free(c, s, year, but=""):
    """the lowest number nobody has; one that was put away before it ever went out is free again"""
    used = set()
    for r in c.execute("SELECT id, gone, data FROM records WHERE kind='invoice'"):
        d = json.loads(r["data"]); m = re.fullmatch(rf"{year}-{s}(\d+)", str(d.get("number") or ""))
        if m and r["id"] != but and (not r["gone"] or d.get("out") or d.get("sent")): used.add(int(m[1]))
    return f"{year}-{s}{next(i for i in range(1, 100000) if i not in used):03d}"
def twins():
    """the same number twice, after two devices met or something came back: the younger one that never went out, and was made here, gets a new one -> what changed"""
    out, seen = [], {}
    with store.db() as c:
        for r in sorted((r for r in store.find("invoice", limit=5000) if r.get("number")), key=lambda r: (not (r.get("out") or r.get("sent")), r["made"], r["id"])):
            if r["number"] in seen and not (r.get("out") or r.get("sent")) and r.get("device") == sync.me(): n = free(c, series(), r["number"][:4]); out.append((r["number"], n)); r = store.put("invoice", {"number": n, "title": f"Invoice {n} for {r['client_name']}"}, id=r["id"], by="jarvis")
            seen[r["number"]] = r
    return out


# ------------------------------------------------------------------ the paper itself: one shape for the page, the PDF and the copied text
def sheet(r):
    b = r.get("from") or mine(); own = [b.get("name") or BLANK["name"], *([b["person"]] if b.get("person") else []), b.get("address") or BLANK["address"], *(b[k] for k in ("phone", "email") if b.get(k))]; k = r.get("type") or "invoice"; to = [r["client_name"] or "[BUSINESS NAME]", *([r["person"]] if r.get("person") and r["person"] != r["client_name"] else [])]
    s = {"id": r["id"], "kind": k, "title": k.capitalize(), "from": own, "to": to, "facts": [], "rows": [], "total": "", "notes": [], "parts": [], "top": ""}; cur = r.get("currency", "USD"); usd = lambda n: MO.usd(round(n * 100), cur); day = nice(r["day"])
    if k in ("invoice", "receipt", "quote"): s["rows"] = [["What", "Amount"], *[[a, usd(n)] for a, n in r["lines"]]]; s["total"] = usd(r["total"])
    if k == "invoice": s["facts"] = [["Number", r["number"]], ["Date", day], ["Please pay by", nice(r["due"]) if r.get("due") else "launch day"]]; s["notes"] = [*([f"Now: {usd(r['parts'][0])}, by {nice(r['first_due'])}. On launch day: {usd(r['parts'][1])}."] if r.get("parts") else []), *([r["later"]] if r.get("later") else []), f"How to pay: {b.get('pay') or BLANK['pay']}", f"Please write {r['number']} with the payment. Thank you."]
    if k == "invoice" and r.get("status") == "void": s["title"] = "Invoice (cancelled)"
    if k == "receipt": s["facts"] = [["Date", day]]; s["notes"] = [f"Received from {to[0]}: {usd(r['total'])}. Thank you."]
    if k == "quote": s["facts"] = [["Date", day], *([] if r.get("proposal") else [["Good until", "[DAY]"]])]; s["notes"] = r["notes"]
    if r.get("proposal"): s["title"] = "Proposal"; s["parts"] = [(h, L) for h, L in r["parts"]]
    if k == "agreement": s["facts"] = [["Date", day], ["Package", r["what"]]]; s["parts"] = clauses(r, b); s["top"] = "" if store.meta("agreement.read") else "A lawyer should read this once before its first use."; s["notes"] = ["Accepted: answer \"I agree\" to the message this came with, or sign here.", f"{to[0]}: {'.' * 44}  Date: {'.' * 18}", f"{own[0]}: {'.' * 44}  Date: {'.' * 18}"]
    return {**s, "blanks": blanks(s), "file": re.sub(r"[^\w -]+", "", f"{s['title']} {r.get('number') or ''} {to[0]}".replace("&", "and")).strip().replace("  ", " ") + ".pdf"}
def blanks(s): t = json.dumps(s); return [k for k, v in BLANK.items() if v in t]
def words(s):
    """the same paper as plain text, to copy"""
    return "\n".join([s["title"], *([s["top"]] if s["top"] else []), *(f"{a}: {b}" for a, b in s["facts"]), "", "From: " + ", ".join(s["from"]), "To: " + ", ".join(s["to"]), "", *(f"{a}: {b}" for a, b in s["rows"][1:]), *([f"Total: {s['total']}", ""] if s["total"] else []), *(x for h, L in s["parts"] for x in (h, *(f"- {l}" for l in L), "")), *s["notes"]])
def pdf(s):
    small = s["kind"] == "agreement"; S = [{"text": "\n".join(f"**{a}:** {b}" for a, b in s["facts"])}] if not small else [{"text": "\n".join([*([s["top"]] if s["top"] else []), ", ".join(f"{a}: {b}" for a, b in s["facts"])])}]
    S += [{"text": f"From: {', '.join(s['from'])}\nTo: {', '.join(s['to'])}"}] if small else [{"head": "From", "text": "\n".join(s["from"])}, {"head": "To", "text": "\n".join(s["to"])}]
    if s["rows"]: S.append({"head": "", "rows": [*s["rows"], ["Total", s["total"]]]})
    S += [{"head": h, "text": "\n".join(f"- {l}" for l in L)} for h, L in s["parts"]] + [{"head": "Payment" if s["kind"] == "invoice" else "Notes" if s["rows"] else "Signatures", "text": "\n".join(s["notes"])}]
    d = {"title": s["title"], "sections": S, "look": {"main": "#111111", "ink": "#111111", "accent": "#111111"}, "foot": f"{s['title']}, {s['from'][0]}"}; b, n, notes = docs.pdf(d, 8.6 if small else 11); return b, n


def clauses(r, b):
    """our agreement in plain words, with the numbers of the price book (docs/agency/AGREEMENT.md is the long version)"""
    k = r["package"]; p, B = price(k), book(); a, z = halves(k); care, m = B["care_plan"], p["monthly"]; pages = f"Up to {p['pages']} pages: home, services, about, reviews, contact. " if p.get("pages") else ""
    what = {"starter": f"{pages}Tap to call, a contact form that emails you, your logo, photos and words. It works on every phone.", "signature3d": "Everything in the Starter site, and a 3D view of your space or your products that turns with a finger.", "callengine": "A one-page site made for calls, your Google profile set up and kept fresh, and a text after each job that asks for a review. You approve the wording."}[k]
    term = f"At least {p['min_months']} months, then month to month." if p.get("min_months") else f"{care['term_months']} months from launch day, then month to month: {care['notice_days']} days' notice by email ends it."
    return [("What we build", [what, "Your web address is set up in your name.", "Anything else is priced in writing before we start."]),
            ("Price", [f"{num(p['setup'])} once: {num(a)} to start, {num(z)} on launch day before the site goes live. Then {num(m)} a month from launch day.", f"Invoices are due within {B['invoice']['due_days']} days. After {B['invoice']['pause_after_days']} days late, work pauses until they are paid. No interest.", f"Where Maryland taxes this work, {B['md_sales_tax_pct']}% is added and shown on its own line."]),
            ("Time, and your part", [(f"We go live within {p['days']} days of your first payment and your content: " if p.get("days") else "We start with your first payment and your content: ") + "logo, photos, services, hours, web address. Late content moves the day, not the price.", f"{B['revision_rounds']} rounds of changes before launch are included. No answer in 14 days counts as a yes."]),
            ("Who owns what", ["Your web address is yours. When everything is paid, the finished pages, words and photos are yours too.", "We may use our own code again, and show your site as an example unless you say no in writing.", "You may use everything you send us, and it is true. We never publish made-up reviews."]),
            ("Each month", [f"Hosting, security updates, backups and small changes up to {care['edit_minutes']} minutes a month." if k != "callengine" else "Your Google profile, the review texts, an answer to every review, and a one-page report.", term, "When it ends, you get a copy of your site's files."]),
            ("No promised results", ["We build it well. We do not promise a place on Google, calls, visitors or sales."]),
            ("Limits and ending", ["What we can owe you is limited to what you paid us in the 12 months before. Nobody pays for lost profit.", "Either side may end this by email. Before launch we keep the first payment for work done, or give back the part we did not use.", "Maryland law applies. Changes are in writing, email is fine."])]


def give(r, say, **more):
    from . import tools_path as P
    if r.get("client_name") and r.get("status") == "draft" and r.get("type") != "receipt": P.now(r["client_name"], kind="invoice" if r["kind"] == "invoice" else "proposal" if r.get("type") == "quote" else r.get("type"), id=r["id"])          # "I sent it" means this one
    s = sheet(r); gaps = s["blanks"]; own = [k for k in gaps if k in BLANK]
    tail = f" Still blank: {join([SAYS[k] for k in own])}. Tell me once: {TELL[own[0]]}, and then yours." if own else " You look it over and share it yourself; I send nothing."
    return {"say": say + tail, "detail": f"{say}{tail}\n\n{words(s)}", "aloud": True, "paper": {**s, "text": words(s)}, "draft": r["id"], "body": words(s), "items": [r], "visual": light(s, r)}
MISS = {"name": "your business name", "address": "your address", "pay": "how you get paid"}
def light(s, r):
    """the paper as it stands in front of him (docs/os/brief/night-0101/SHAPES.md, kind "paper")"""
    f = dict(s["facts"]); due = f.get("Please pay by") or f.get("Good until") or ""; n = lambda c: int(c) if float(c).is_integer() else round(c, 2); lines = [[a[:48], n(b)] for a, b in r["lines"]] if s["rows"] else [h for h, _ in s["parts"]]
    return {"kind": "paper", "title": f"{s['title']} for {s['to'][0]}"[:40], "unit": "$", "private": True, "data": {"type": s["title"], "to": s["to"][0], **({"no": r["number"]} if r.get("number") else {}), "lines": lines, **({"total": n(r["total"])} if s["rows"] else {}), **({"due": due} if due and "[" not in due else {}), "missing": [MISS.get(k, k) for k in s["blanks"]]}}


# ------------------------------------------------------------------ making them
def amount_of(t):
    m = re.search(rf"(?:{MO.AMT})", MO.digits(t), re.I); return MO.cents(m[0]) if m and re.search(r"\d", m[0]) else (0, "USD")
@tool("invoice_make", "Write an invoice from the price book or your own amount: number, day, due day, lines, total. You send it", G, "write", {"who": T, "amount": T, "what": T, "again": {"type": "boolean"}})
def invoice_make(ctx, who="", amount="", what="", again=False):
    name, slug, person = firm(who); t = f"{amount} {what}"; k, n = pack(t), amount_of(re.sub(r"\b3 ?-?d\b", "", amount)); part = "rest" if REST.search(t) else "first" if FIRST.search(t) else ""; b = book(); today = dt.date.today()
    if not name: raise Refused("For whom is the invoice? Say the name of the business.", "which", slot="who", want="firm", args={k_: v for k_, v in (("amount", amount), ("what", what)) if v})
    if not n[0]:
        k = k or (deal(name, slug) if part else "")
        if re.search(r"\d", re.sub(r"\b3 ?-?d\b", "", amount)) and not part: raise Refused("An invoice needs an amount above zero.", "bad_input")
        if not k and part: which(f"Which one did {name} take: starter, 3D or call engine?", "what", who=who, amount="half" if part == "first" else "the rest")
        if not k: which(f"How much is the invoice for {name}? Say an amount, or starter, 3D or call engine.", "amount", who=who, **({"what": what} if what else {}))
        p = price(k); a, z = halves(k); full = p["setup"]; line = {"first": (f"{SITE[k]}, first half", a), "rest": (f"{SITE[k]}, second half", z), "": (SITE[k], full)}[part]; later = f"The second half, {num(z)}, comes with its own invoice on launch day." if part == "first" else ""; parts = [a, z] if not part else []; cur = "USD"
    else: (c, cur), later, parts = n, "", []; w = re.sub(r"^(?:the|a|an) ", "", re.sub(rf"^\s*(?:{MO.AMT})(?: for)?", "", what, flags=re.I).strip(" .")); line = (w[:1].upper() + w[1:] if w and not part else SITE[k] if k else f"Website work, {'first' if part == 'first' else 'second'} half" if part else "Website work", c / 100)
    if line[1] <= 0: raise Refused("An invoice needs an amount above zero.", "bad_input")
    with store.db() as c:                                                                            # number and record in one go: two at the same time cannot get the same one
        twins(); L = [r for r in store.find("invoice", scope="real", limit=5000) if r.get("number") and r["status"] != "void" and low(r["client_name"]) == low(name)]
        if (whole := next((r for r in L if part and k and r.get("package") == k and r.get("parts")), None)) and not again: left = MO.settle(whole); left = left["total"] - left["got"]; return give(whole, f"Both halves of the {SITE[k]} are on invoice {whole['number']} already: {MO.usd(left, whole['currency'])} is open." if left > 0 else f"Invoice {whole['number']} for the whole {SITE[k]} is paid already.")          # never billed twice
        same = next((r for r in L if r["lines"] == [list(line)] and (r["day"] == today.isoformat() or part and k and r.get("part") == part)), None)
        if same and same["status"] == "draft": return give(same, f"That one is there already: invoice {same['number']} for {name}, {num(line[1])}.")
        if same and not again: raise Refused(f"Invoice {same['number']} for {name} is the same, and it went out on {soon(same['sent'] or same['day'])}. Shall I write a second one?", "which", args={k_: v for k_, v in (("who", who), ("amount", amount), ("what", what)) if v}, yes={"again": True})
        no = free(c, series(), today.year); due = (today + dt.timedelta(b["invoice"]["due_days"])).isoformat()
        r = store.put("invoice", {"title": f"Invoice {no} for {name}", "number": no, "series": series(), "device": sync.me(), "client_name": name, "person": (person or {}).get("name", ""), "to": (person or {}).get("email", ""), "package": k, "part": part, "lines": [list(line)], "total": line[1], "cents": round(line[1] * 100), "currency": cur, "day": today.isoformat(), "sent": "", "due": due, **({"parts": parts, "first_due": due} if parts else {}), "later": later, "status": "draft"}, client=slug, by=ctx["agent"], source="said")
    return give(r, f"Invoice {no} for {name}: {MO.usd(round(line[1] * 100), cur)}" + (f", {num(parts[0])} now and {num(parts[1])} on launch day" if parts else f" for the {'first' if part == 'first' else 'second'} half" if part else "") + f", due {soon(due)}.")
@tool("receipt_make", "Write a receipt for money you got", G, "write", {"who": T, "amount": T, "what": T})
def receipt_make(ctx, who="", amount="", what=""):
    name, slug, person = firm(who); c, cur = amount_of(amount); last = None if amount or who and not name else next((p for p in sorted(MO.pays(), key=lambda p: (str(p.get("date")), p["made"]), reverse=True) if p["cents"] > 0 and (not name or MO.about(p, set(low(name).split()) - {"and", "the"}, slug))), None)
    if last: c, cur = last["cents"], last["currency"]; name, slug, person = (name, slug, person) if name else firm(last.get("client_name") or "")
    if not c: raise Refused(f"How much did {name} pay?" if name else "Who paid it, and how much? Say: make a receipt for $200 from Cedar.", "which" if name else "bad_input", slot="amount", want="money", args={"who": who})
    if not name: raise Refused("Who paid it?", "which", slot="who", want="firm", args={"amount": amount})
    W = set(low(name).split()) - {"and", "the"}; seen = next((p for p in MO.pays() if p["cents"] == c and MO.about(p, W, slug)), None)
    r = store.put("draft", {"type": "receipt", "title": f"Receipt for {name}", "client_name": name, "person": (person or {}).get("name", ""), "lines": [[what[:1].upper() + what[1:] or "Payment received", c / 100]], "total": c / 100, "currency": cur, "day": (seen or {}).get("date") or dt.date.today().isoformat(), "status": "draft", "sent": False}, client=slug, by=ctx["agent"], source="said")
    if seen: store.link(r["id"], seen["id"], "about")
    return give(r, f"A receipt for {name}: {MO.usd(c, cur)}" + ("." if seen else f". That payment is not on file yet: say {name} paid me {MO.usd(c, cur)}."))
def offer(who, what, kind):
    from . import tools_path as P
    who = P.known(who) or who if who else P.current(); name, slug, person = firm(who) if who else ("", "", None); k = pack(what) or pack(who) or (deal(name, slug) if name else "")
    return name, slug, person, k
@tool("quote_make", "Write a quote from the price book", AG, "write", {"who": T, "what": T, "amount": T})
def quote_make(ctx, who="", what="", amount=""):
    name, slug, person, k = offer(who, what, "quote"); c, cur = amount_of(amount)
    if c and not k:                                                                                    # his own price for his own work: no package, no monthly part
        w = what.strip(" ."); r = store.put("draft", {"type": "quote", "title": f"Quote{' for ' + name if name else ''}", "client_name": name, "person": (person or {}).get("name", ""), "lines": [[w[:1].upper() + w[1:] or "Website work", c / 100]], "total": c / 100, "currency": cur, "day": dt.date.today().isoformat(), "status": "draft", "sent": False, "notes": ["If it fits, answer yes."]}, client=slug, by=ctx["agent"], source="said")
        return give(r, f"A quote{' for ' + name if name else ''}: {MO.usd(c, cur)}.")
    if not k: which("For which one: starter, 3D or call engine?", "what", **({"who": who} if who else {}))
    p, b = price(k), book(); a, z = halves(k); r = store.put("draft", {"type": "quote", "title": f"Quote: {SITE[k]}{' for ' + name if name else ''}", "client_name": name, "asked": who, "person": (person or {}).get("name", ""), "package": k, "lines": [[SITE[k] + (f", {p['pages']} pages" if p.get("pages") else ""), p["setup"]]], "total": p["setup"], "day": dt.date.today().isoformat(), "status": "draft", "sent": False,
        "notes": [f"{num(a)} to start, {num(z)} on launch day. Then {num(p['monthly'])} a month" + (f", at least {p['min_months']} months." if p.get("min_months") else "."), *([f"Ready {p['days']} days after the first payment and your content."] if p.get("days") else []), f"{b['revision_rounds']} rounds of changes are included. If it fits, answer yes."]}, client=slug, by=ctx["agent"], source="said")
    return give(r, f"A quote{' for ' + name if name else ''}: {SITE[k]}, {num(p['setup'])}, then {num(p['monthly'])} a month.")
@tool("agreement_make", "Write the agreement with a client from the price book, in plain words", AG, "write", {"who": T, "what": T})
def agreement_make(ctx, who="", what=""):
    name, slug, person, k = offer(who, what, "agreement")
    if not k: which(f"Which one did {name or 'they'} take: starter, 3D or call engine?", "what", **({"who": who} if who else {}))
    old = next((r for r in papers() if r.get("type") == "agreement" and low(r["client_name"]) == low(name) and r["package"] == k and r["status"] == "draft"), None)
    r = old or store.put("draft", {"type": "agreement", "title": f"Agreement{' with ' + name if name else ''}", "client_name": name, "person": (person or {}).get("name", ""), "package": k, "what": SITE[k], "day": dt.date.today().isoformat(), "status": "draft", "sent": False}, client=slug, by=ctx["agent"], source="said")
    return give(r, f"The agreement{' with ' + name if name else ''}: {SITE[k]}, {num(price(k)['setup'])}." + ("" if store.meta("agreement.read") else " A lawyer should read it once before its first use."))
@tool("agreement_read_note", "A lawyer read the agreement: the line about that goes away", AG, "write", {})
def agreement_read_note(ctx): store.meta("agreement.read", dt.date.today().isoformat()); return {"say": "Good. The line about the lawyer is off the agreement from now on."}


# ------------------------------------------------------------------ his own details, once
MAIL = {"name": "name", "person": "your_name", "email": "email", "mailing": "postal_address"}; ASKS = {"name": ("your business name", "my business name is"), "your_name": ("the first name you sign with", "I sign my emails as"), "email": ("the address you send from", "I send my emails from"), "postal_address": ("a mailing address (a PO box is fine)", "my mailing address is")}
def mail_blanks():
    """what EDITH's written emails still wait for -> the fields, in the order he is asked"""
    try: from agency.os import leads
    except ImportError: return []
    p = leads.profile(); return [k for k in ASKS if not p.get(k)]
def for_mail(ctx, field, v):
    """his name or address goes into the emails that wait for him too (nothing is sent). An address he only calls his business address stays on his papers: every sales email shows the mailing one"""
    if field not in MAIL: return ""
    try: from .tools_agency import agency_set
    except ImportError: return ""
    agency_set(ctx, **{MAIL[field]: v}); m = mail_blanks()
    return (" The emails still need " + join([ASKS[k][0] for k in m]) + f". Say {ASKS[m[0]][1]}, and then yours." if m else " The emails have all they need. Nobody gets one until you press send.")
@tool("mail_needs", "What the written emails still wait for: your name, the address you send from, a mailing address", AG, "read", {"open": {"type": "string", "maxLength": 80}})
def mail_needs(ctx, open=""):
    if open: raise Refused(f"The end is missing. Type it after \"{open.strip()[:1].upper() + open.strip()[1:]}\", then press send.", "bad_input")
    m = mail_blanks(); return {"say": "The emails still need " + join([ASKS[k][0] for k in m]) + f". Say {ASKS[m[0]][1]}, and then yours." if m else "The emails have all they need. Nobody gets one until you press send."}
@tool("business_set", "Keep your business name, address, phone, email or how clients pay you, for your papers and your emails", G, "write", {"field": {**T, "enum": ["name", "address", "mailing", "person", "phone", "email", "pay"]}, "value": T, "ask": {"type": "boolean"}}, need=["field", "value"])
def business_set(ctx, field, value, ask=False):
    v = " ".join(value.strip(" .").split())
    if ask: raise Refused("Shall I put that address on your invoices and agreements?", "which", args={"field": field, "value": v}, yes={"ask": False})
    if re.search(r"\[(?:card|number|hidden|secret|key|password|iban|account)[^\]]*\]", v, re.I) or field == "pay" and re.search(r"(?:\d[ -]?){12,}|password|\bpin\b", v, re.I): raise Refused("That looks like a card or account number. I do not keep those; say it without the number, like by check or by Zelle.", "refused")
    if field == "pay": v = v[:1].upper() + v[1:]
    elif field in ("name", "address", "mailing", "person") and v == v.lower(): v = re.sub(r",? ([A-Za-z]{2})(?= \d{5})", lambda m: ", " + m[1].upper(), re.sub(r"\b[a-z]", lambda m: m[0].upper(), v)) if field in ("address", "mailing") else " ".join(x if x in ("and", "of", "the", "for") and i else x[:1].upper() + x[1:] for i, x in enumerate(v.split()))              # heard, not typed: a name starts with a capital
    if field in ("address", "mailing"): v = re.sub(r"\bp\.? ?o\.? box\b", "PO Box", v, flags=re.I)
    if field == "email" and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]{2,}", v): raise Refused("That is not an email address. Say it like: I send my emails from name@example.com.", "bad_input")
    to_mail = for_mail(ctx, field, v)
    if field == "mailing":
        if not mine().get("address"): store.put("business", {"title": "My business", "address": v}, key="me", by="owner", source="you")
    else: store.put("business", {"title": "My business", field: v}, key="me", by="owner", source="you")
    b = mine(); miss = [k for k in BLANK if not b.get(k)]; from . import tools_path as P
    if field in ("name", "person", "address", "mailing") and (w := P.waits()) and (d := P.draft_of(w)): return P.show(d, f"Kept: {v}.")                       # the letter that waits has it at once
    if to_mail: return {"say": f"Kept for your emails and your papers: {v}." + to_mail, "items": [b]}
    return {"say": f"Kept for your papers: {v}." + (f" Still blank: {join([SAYS[k] for k in miss])}. Say {TELL[miss[0]]}, and then yours." if miss else " Your papers are complete now."), "items": [b]}
@tool("business_show", "What stands on your papers about you", G, "read", {})
def business_show(ctx):
    b = mine(); L = [f"{SAYS.get(k, k)}: {b[k]}" for k in ("name", "address", "person", "phone", "email", "pay") if b.get(k)]; miss = [k for k in BLANK if not b.get(k)]
    return {"say": ("On your papers stands " + "; ".join(L) + "." if L else "Nothing about your business is written down yet.") + (f" Say {TELL[miss[0]]}, and then yours." if miss else ""), "items": [b] if b else []}


# ------------------------------------------------------------------ after it is out
def find(what="", open_=False):
    """the invoice he means: by number, by client, or the last one"""
    L = [r for r in papers() if r["kind"] == "invoice" and r["status"] != "void"]; m = re.search(r"\b(20\d\d)[- ]?([A-Z]{0,2})[- ]?0*(\d{1,4})\b", what.upper()) or re.fullmatch(r"()()0*(\d{1,3})", what.strip()); w = re.sub(r"^(?:the|my|that|this|to) |\b(?:invoice|bill|number)\b", "", what, flags=re.I).strip()
    if m: return next((r for r in L if (n := re.fullmatch(r"(\d{4})-([A-Z]*)0*(\d+)", r["number"])) and n[3] == m[3] and m[1] in ("", n[1]) and m[2] in ("", n[2])), None)                    # 2026-K001, or just "2026 1"
    if w and not re.fullmatch(r"it|that|this|them|last(?: one)?|", w, re.I): name, slug, _ = firm(w); L = [r for r in L if low(r["client_name"]) == low(name) or slug and r["client"] == slug]
    return next((r for r in L if not open_ or r["status"] == "draft"), L[0] if L and not open_ else None)
@tool("invoice_sent", "You sent an invoice yourself: write that down", G, "write", {"what": T})
def invoice_sent(ctx, what=""):
    r = find(what, True)
    if not r:
        r = find(what)
        if r: return {"say": f"Invoice {r['number']} is already written down as sent, on {soon(r['sent'])}.", "items": [r]}
        raise Refused("I have no invoice of ours that waits. Say: I sent Cedar an invoice for $500 due Friday.", "bad_input")
    r = store.put("invoice", {"status": "sent", "sent": dt.date.today().isoformat(), "from": {k: v for k, v in mine().items() if k in ("name", "address", "person", "phone", "email", "pay")}}, id=r["id"], by="owner"); gaps = sheet(r)["blanks"]
    return {"say": f"Written down: invoice {r['number']} went to {r['client_name']} today. {MO.usd(r['cents'], r['currency'])} is open, due {soon(r['due'])}." + (f" Careful: it still had blanks, {join([SAYS[k] for k in gaps])}." if gaps else ""), "items": [r]}
@tool("invoice_void", "Cancel an invoice: it keeps its number and says cancelled. A draft nobody saw is put away", G, "write", {"what": T, "away": {"type": "boolean"}, "paid": {"type": "boolean"}})
def invoice_void(ctx, what="", away=False, paid=False):
    r = find(what)
    if not r: raise Refused("I have no such invoice.", "bad_input")
    if away and r["status"] == "draft" and not r.get("out"): store.drop(r["id"]); return {"say": f"Invoice {r['number']} for {r['client_name']} is put away. It never went out, so its number is free again. Say undo that, and it is back.", "items": [r]}
    if r["status"] == "void": return {"say": f"Invoice {r['number']} for {r['client_name']} is cancelled already.", "items": [r]}
    if not paid and (got := MO.settle(r)["got"]): raise Refused(f"{MO.usd(got, r['currency'])} came in for invoice {r['number']} from {r['client_name']}. Cancel it only when you gave that back. Cancel it anyway?", "which", args={"what": r["number"]}, yes={"paid": True})
    r = store.put("invoice", {"status": "void"}, id=r["id"], by="owner"); return {"say": f"Invoice {r['number']} for {r['client_name']} is cancelled. It keeps its number, so none is missing.", "items": [r]}
@tool("invoice_change", "Change the amount or the due day of an invoice that is not out yet", G, "write", {"what": T, "amount": T, "due": T})
def invoice_change(ctx, what="", amount="", due=""):
    r = find(what)
    if not r: raise Refused("I have no invoice to change yet.", "bad_input")
    if r["status"] != "draft": raise Refused(f"Invoice {r['number']} is out already, so it stays as it is. Say cancel that invoice, and I write a new one.", "bad_input")
    c, cur = amount_of(amount) if amount else (r["cents"], r["currency"]); d = tools_core.when(due) if due else None
    if not c: raise Refused("An invoice needs an amount above zero.", "bad_input")
    if due and not d: raise Refused("By which day? Say Friday, or January 20.", "which", slot="due", want="time", args={"what": r["number"]})
    d = d.date().isoformat() if d else ""; r = store.put("invoice", {**({"cents": c, "currency": cur, "total": c / 100, "lines": [[r["lines"][0][0], c / 100]], "parts": [], "later": ""} if amount else {}), **({"due": d, "first_due": d} if d else {})}, id=r["id"], by="owner"); return give(r, f"Changed: invoice {r['number']} for {r['client_name']}, {MO.usd(r['cents'], r['currency'])}, due {soon(r['due'])}." + (" You saved it once before; send this one." if r.get("out") else ""))
@tool("deposit_show", "How much a client pays to start, for every package", AG, "read", {})
def deposit_show(ctx): return {"say": f"{book()['deposit_pct']}% to start: " + join([f"{num(halves(k)[0])} for the {'call engine' if k == 'callengine' else SITE[k]}" for k in SITE]) + ". The rest is due on launch day."}
@tool("paper_how", "How an invoice or agreement gets to the client", AG, "read", {})
def paper_how(ctx): return {"say": "Say: show the invoice. Under it is Save or share: your phone opens Mail or Messages with the PDF, and you send it yourself. Then tell me: I sent it."}
@tool("paper_show", "Show an invoice, agreement, quote or receipt again", G, "read", {"what": T, "id": T, "send": {"type": "boolean"}})
def paper_show(ctx, what="", id="", send=False):
    r = store.get(id) if id else paper(what)
    if not r or r["gone"] or r["kind"] not in ("invoice", "draft") or r.get("client_name") is None: raise Refused(f"I have no {kind_of(what)} like that yet.", "bad_input")
    return give(r, f"Here is the {kind_of(r['title'])}{' for ' + r['client_name'] if r['client_name'] else ''}. I do not send it myself: Save or share is right under it." if send else f"{r['title']}.")
def kind_of(what): return next((k for k in ("agreement", "quote", "receipt") if re.search({"agreement": "agreement|contract", "quote": "quote|proposal"}.get(k, k), what, re.I)), "invoice")
def paper(what):
    """the paper his words mean: the newest of that kind, for that client; None when there is none"""
    k = kind_of(what); w = re.sub(r"\b(?:the|my|that|this|last|invoice|agreement|contract|quote|proposal|receipt|number|no|for|of|to|with|from)\b\.?", " ", what, flags=re.I).strip()
    return find(w) if k == "invoice" else next((r for r in papers() if r.get("type") == k and (not w or low(w) in low(r["client_name"]))), None)
@tool("paper_file", "The paper as a PDF file for the page", G, "read", {"id": T}, need=["id"])
def paper_file(ctx, id):
    r = store.get(id)
    if not r or r["gone"] or r["kind"] not in ("invoice", "draft") or r.get("client_name") is None: raise Refused("That paper is not here.", "bad_input")
    s = sheet(r); b, n = pdf(s); return {"say": f"{s['file']}, {E.n_(n, 'page')}.", "name": s["file"], "pages": n, "b64": base64.b64encode(b).decode()}
@tool("paper_out", "The paper left the page: he saved, shared, printed or copied it", G, "write", {"id": T}, need=["id"])
def paper_out(ctx, id):
    r = store.get(id)
    if not r or r["kind"] not in ("invoice", "draft") or r.get("client_name") is None: raise Refused("That paper is not here.", "bad_input")
    store.put(r["kind"], {"out": r.get("out") or time.time(), **({"from": {k: v for k, v in mine().items() if k in ("name", "address", "person", "phone", "email", "pay")}} if not r.get("from") and not sheet(r)["blanks"] else {})}, id=id, by="owner"); return {"say": "Say I sent it, when it is on its way." if r["kind"] == "invoice" and r["status"] == "draft" else "Saved."}
@tool("part_paid", "A client paid the deposit, the rest or the whole invoice: the amount comes from the invoice", G, "write", {"who": T, "part": T, "amount": T}, need=["who"])
def part_paid(ctx, who, part="", amount=""):
    from . import tools_path as P
    name, slug, _ = firm(P.known(who) or who)
    if not name: from . import tools_paid; cur = P.current(2 * 86400); name = who = cur if P.papers_of(cur) and not {low(r["client_name"]) for r, _ in tools_paid.open_()} - {low(cur)} else tools_paid.the_one()["client_name"]          # money: with two open invoices he is asked; slug = firm(who)[1]
    if amount:
        if (d := next((r for r in papers() if r["kind"] == "invoice" and low(r["client_name"]) == low(name)), None)) and d["status"] == "draft": store.put("invoice", {"status": "sent", "sent": dt.date.today().isoformat()}, id=d["id"], by="owner")      # money came for it, so it went out
        return MO.money_in(ctx, amount, name or who)
    mine_ = [r for r in papers() if r["kind"] == "invoice" and r["status"] != "void" and (low(r["client_name"]) == low(name) or slug and r["client"] == slug)]; all_ = [(r, MO.settle(r)) for r in [*mine_, *(r for r in MO.S("invoice") if not r.get("number") and r.get("status") not in ("draft", "void", "replaced", "stopped") and (low(r.get("client_name")) == low(name) or slug and r["client"] == slug))]]
    want = "rest" if REST.search(part) else "first" if FIRST.search(part) else ""; L = [(r, b) for r, b in all_ if b["got"] < b["total"]]; L = [x for x in L if x[0].get("part") == want] or L
    if want == "rest" and not L and all_ and not amount and (left := P.rest(name)) > 0 and (k := deal(name, slug)):                          # the second half came in before its invoice was written: both are noted
        r = invoice_make(ctx, name, "", f"second half of the {SITE[k]}")["items"][0]; L = [(r, MO.settle(r))]; want = "rest"
    if not L:
        if all_: return {"say": f"Every invoice of {name} is paid already, so I wrote nothing down twice.", "items": [r for r, _ in all_]}
        raise Refused(f"No invoice for {name or who} is on file. How much came in?", "which", slot="amount", want="money", args={"who": name or who})
    r, b = L[0]; p = r.get("parts")
    if want == "first" and not p and r.get("part") != "first" and not re.search(r"\bhalf\b", part, re.I): raise Refused(f"Invoice {r['number'] if r.get('number') else 'for ' + name} is for {MO.usd(b['total'], b['currency'])} in one go. How much came in?", "which", slot="amount", want="money", args={"who": name or who})
    c = b["total"] // 2 if want == "first" and not p and r.get("part") != "first" and not b["got"] else round(p[0] * 100) if p and want == "first" and not b["got"] else b["total"] - b["got"]
    if want == "first" and p and b["got"]: return {"say": f"The first half of {r['number']} is in already. Still open: {MO.usd(b['total'] - b['got'], b['currency'])}.", "items": [r]}
    if r["status"] == "draft": store.put("invoice", {"status": "sent", "sent": dt.date.today().isoformat()}, id=r["id"], by="owner")
    pay = MO.told(f"Payment from {r['client_name']}", c, b["currency"], client_name=r["client_name"], **({"client": r["client"]} if r["client"] else {})); store.link(pay["id"], r["id"], "pays"); left = MO.settle(store.get(r["id"])); left = left["total"] - left["got"]
    if p and left > 0: store.put("invoice", {"due": ""}, id=r["id"], by=ctx["agent"])                                       # the second half is due on launch day, not in two weeks
    return {"say": f"Noted: {MO.usd(c, b['currency'])} from {r['client_name']}, {'the first half' if want == 'first' or r.get('part') == 'first' else 'paid in full' if left <= 0 else 'a part'}." + (f" Still open: {MO.usd(left, b['currency'])}{', on launch day' if p else ''}." if left > 0 else f" Next: the second half, {num(halves(r['package'])[1])}, on launch day." if r.get("part") == "first" and r.get("package") else ""), "items": [store.get(r["id"]), pay], "id": pay["id"]}
@tool("pay_reminder", "A friendly reminder about an open invoice, ready to send yourself", G, "write", {"who": T}, need=["who"])
def pay_reminder(ctx, who):
    name, slug, person = firm(who); W = set(low(name).split()) - {"and", "the"}; L = [b for b in MO.bills() if b["got"] < b["total"] and (low(b["client"]) == low(name) or MO.about({"title": f"{b['client']} {b['title']}", "client": (store.get(b["id"]) or {}).get("client")}, W, slug))]
    if not L:
        d = find(name) if name else None
        raise Refused(f"Invoice {d['number']} for {name} is still a draft, so there is nothing to remind them of. When it is out, say: I sent it." if d and d["status"] == "draft" else f"{name or who} owes you nothing that I know of. To remind them of something else, say: write to {(person or {}).get('name', '').split(' ')[0] or name or who}, and what.", "bad_input")
    b = min(L, key=lambda b: b["due"] or "9"); r = store.get(b["id"]); open_ = MO.usd(b["total"] - b["got"], b["currency"]); late = MO.ago(b["due"]) if b["due"] else 0; me, hi = mine(), (person or {}).get("name", "").split(" ")[0] or name; no = f" {r['number']}" if r.get("number") else ""
    t = f"Hi {hi},\n\n" + (f"a quick note about invoice{no}: {open_} was due on {soon(b['due'])}, and I do not see it yet. It may just have slipped through." if late > 0 else f"a short reminder of invoice{no}: {open_}" + (f" is due on {soon(b['due'])}." if b["due"] else " is still open.")) + (f"\n\nYou can pay like this: {me['pay']}." if me.get("pay") else "") + f"\n\nIf something about it is not right, tell me and I sort it out.\n\nThank you,\n{me.get('person') or me.get('name') or store.meta('my_name') or '[your name]'}"
    d = store.put("draft", {"type": "mail", "title": f"Reminder: {name}, {open_}", "subject": f"Invoice{no}", "to": (person or {}).get("email", ""), "text": t, "body": t, "status": "draft", "sent": False}, client=slug, by=ctx["agent"]); store.link(d["id"], b["id"], "about")
    say = f"{name} owes {open_}, {f'{late} days late' if late > 1 else 'one day late' if late == 1 else 'due ' + soon(b['due']) if b['due'] else 'no due day'}. The reminder is ready; you send it yourself."; return {"say": say, "detail": f"{say}\n\n{t}", "aloud": True, "text": t, "draft": d["id"], "items": [d], "sources": [*Q.tap(person, t), *Q.tap(person, t, "mail", f"Invoice{no}")]}


# ------------------------------------------------------------------ they said yes
@tool("needs_list", "What you need from a client before you start: a message to send yourself, and a task", AG, "write", {"who": T}, need=["who"])
def needs_list(ctx, who):
    name, slug, person = firm(who); hi = (person or {}).get("name", "").split(" ")[0] or name; old = next((x for x in store.find("task", scope="real", limit=5000) if x["key"] == f"needs:{low(name)}"), None) or {}; got = old.get("got") or []; want = [x for x in NEED if not any(re.search(GOT[g], x, re.I) for g in got)]
    if not want: return {"say": f"Nothing is missing from {name}: everything on the list came in.", "items": [old]}
    t = f"Hi {hi},\n\nso we can start, please send me:\n" + "\n".join(f"- {x}" for x in want) + f"\n\nWhat you have is enough for now; the rest can follow.\n\nThank you,\n{mine().get('person') or mine().get('name') or store.meta('my_name') or '[your name]'}"
    d = store.put("draft", {"type": "message", "title": f"What we need from {name}", "subject": "What I need from you to start", "to": (person or {}).get("email", ""), "text": t, "body": t, "status": "draft", "sent": False}, key=f"needs:{low(name)}", client=slug, by=ctx["agent"])
    k = store.put("task", {"title": f"Get from {name}: {', '.join(g.removeprefix('the ') for g in GOT if g not in got)}", "status": "open", "due": "", "why": "The build starts with their first payment and this", "room": "agency"}, key=f"needs:{low(name)}", client=slug, by=ctx["agent"]); store.link(k["id"], d["id"], "about")
    m = store.get(ctx["mission"]) if ctx.get("mission") else None
    if m and str(m.get("asked")).startswith("yes:") and all(s["status"] == "done" or s["id"] == ctx.get("step") for s in m["steps"]):
        i = find(name); gaps = join([SAYS[k_] for k_ in sheet(i)["blanks"] if k_ in SAYS]) if i else ""
        store.put("mission", {"answer": f"Done for {name}: the project, the agreement, invoice {i['number']} for {MO.usd(i['cents'], i['currency'])}, and the list of what we need from them. Say show the agreement, show the invoice, or show the list for {name}." + (f" Still blank on both: {gaps}." if gaps else "") if i else ""}, id=m["id"], keep=False)
    say = f"The list for {name} is ready to send yourself: {len(want)} thing{'s' * (len(want) > 1)}{'. Already here: ' + join(got) if got else ''}. It is on your list, too."; return {"say": say, "detail": f"{say}\n\n{t}", "aloud": True, "text": t, "draft": d["id"], "items": [k, d], "sources": Q.tap(person, t)}
@tool("yes_plan", "A client said yes: one plan with the project, the agreement, the first invoice and what you need from them. You see it before it runs", AG, "write", {"who": T, "what": T})
def yes_plan(ctx, who="", what=""):
    name, slug, _ = firm(who); k = pack(what) or (deal(name, slug) if name else "")
    if not name: raise Refused("Well done. Who said yes? Say the name of the business.", "which", slot="who", want="firm", args={"what": what} if what else {})
    if not k: which(f"Well done. Which one did {name} take: starter, 3D or call engine?", "what", who=who)
    a, _z = halves(k); st = missions.step; old = next((m for m in store.find("mission", scope="real", limit=300) if m.get("asked") == f"yes:{low(name)}:{k}" and m["status"] not in ("cancelled", "failed")), None)
    if old and old["status"] != "preview": return {"say": f"That is done already for {name}: the agreement, the invoice and the list are there. Say show the agreement, or show the invoice.", "mission": old, "items": [old]}
    m = old or missions.start(f"{name} said yes: {SITE[k]}", [st("client", "client_add", {"name": name}, say=f"Make {name} a client with a project"), st("paper", "agreement_make", {"who": name, "what": SITE[k]}, ["client"], say=f"Write the agreement: {SITE[k]}, {num(price(k)['setup'])}"),
        st("invoice", "invoice_make", {"who": name, "what": f"first half of the {SITE[k]}"}, ["client"], say=f"Write the invoice for the first half, {num(a)}"), st("needs", "needs_list", {"who": name}, ["client"], say="List what we need from them, ready to send yourself")], ctx["agent"], goal=f"{name} said yes to the {SITE[k]}", key=f"yes:{low(name)}:{k}", source="said", status="preview", client=slug, own=True)
    from . import plans; say = f"Well done. My plan for {name}: a project, the agreement, the invoice for {num(a)}, and the list of what we need from them. Nothing is sent. Shall I write them?"
    return {"say": say, "detail": f"{say}\n\n" + "\n".join(f"{i}. {s['say']}" for i, s in enumerate(m["steps"], 1)), "aloud": True, "mission": m, "steps": plans.effects(m), "ask": {"tool": "plan_go", "args": {}, "yes": {"mission": m["id"]}, "choices": []}}
@tool("yes_steps", "What comes after a client says yes", AG, "read", {})
def yes_steps(ctx):
    b, p = book(), price("starter"); a, z = halves("starter"); L = ["You send the agreement; they answer: I agree.", f"You send the invoice for the first half: {num(a)} for a {SITE['starter'].lower()}, due in {b['invoice']['due_days']} days.", f"They send the {join(['logo', 'photos', 'services', 'hours'])} and their web address.", f"The build: {p['days']} days, with {b['revision_rounds']} rounds of changes.", f"Launch day: the second half, {num(z)}, before it goes live.", f"Then {num(p['monthly'])} a month for care."]
    say = "The agreement, the invoice for the first half, and what we need from them. Tell me who said yes, and I get all three ready."; return {"say": say, "detail": say + "\n\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(L, 1)), "aloud": True}


# ------------------------------------------------------------------ his words for it
GOT = {"the logo": r"logo", "photos": r"photo|picture|image", "the services": r"service|price|menu", "the opening hours": r"hour", "the web address": r"domain|web address|address|login"}
W = r"(?:please |can you |could you )?(?:(?:make|write|create|draft|prepare|do|send|give)(?: me| up)?|(?:i|we) need)"; I_ = r"(?:an? |the )?(?:new )?(?:invoice|bill)"; A_ = rf"(?:{MO.AMT}|(?:(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|and) ?)+(?:dollars|bucks)?)"; PART = r"(?:(?:the |a )?(?:first half|second half|other half|half|deposit|rest|remainder|balance|down payment|full|whole|monthly)\b.*|(?:the |an? |his |her |their )?(?:starter|3 ?-?d|three d|signature|call ?engine|growth)\b.*)"
WHO = r"(?:the |my |our )?(?P<who{}>(?!(?:me|us|it|that|this|today|tomorrow)\b)[\w&' .-]+?)"; w_ = lambda n="": WHO.format(n); Y = r"(?:yes|agreed|accepted|is in|signed|wants (?:it|the (?:site|website))|took it|took the)"; K_ = r"(?:the |an? )?(?:services? )?(?:contract|agreement)"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"{W} {I_} (?:for|to) {w_()},? (?:for |of |over )?(?P<amount>{A_})(?: (?:for|as) (?P<what>.+))?", "invoice_make", {}), (rf"{W} {I_} (?:for|to) {w_()},? for (?P<what>{PART})", "invoice_make", {}), (rf"{W} {I_} (?:for|of|over) (?P<amount>{A_}) (?:for|to) {w_()}(?: for (?P<what>.+))?", "invoice_make", {}),
    (rf"{W} {I_} (?:for|over) (?P<what>{PART.replace('.*', '[^,]*?')}) (?:for|to) {w_()}", "invoice_make", {}), (rf"(?:send|write|give|make) (?!(?:up |out |me |us )?(?:an?|the|another|my|our|one)(?: new)? (?:invoice|bill)\b)(?!.*\b(?:about|e-?mail|message|letter|note|reminder|text)\b){w_()} (?:an?|one|another)(?: new)? (?:invoice|bill)(?: (?:for|of|over) (?:(?P<amount>{A_})(?: for (?P<what>.+))?|(?P<what2>.+)))?", "invoice_make", {}), (rf"(?:invoice|bill) (?!number)(?!.*\b(?:is|was|paid|late|due)\b){w_()} (?:for |of |over )?(?:(?P<amount>{A_})(?: for (?P<what>.+))?|(?P<what2>{PART}))", "invoice_make", {}),
    (rf"{W} {I_} (?:for|to) {w_()}", "invoice_make", {}), (rf"{W} (?:an? )?receipt (?:for|of|over) (?P<amount>{A_}) (?:from|for|to) {w_()}(?: for (?P<what>.+))?", "receipt_make", {}), (rf"{W} (?:an? )?receipt (?:for|to) {w_()} (?:for|of|over) (?P<amount>{A_})(?: for (?P<what>.+))?", "receipt_make", {}),
    (rf"{W} (?:an? )?(?:quote|quotation|estimate|offer) (?:for|to) {w_()} for (?P<what>{PART})", "quote_make", {}), (rf"{W} (?:an? )?(?:quote|quotation|estimate|offer) for (?P<what>{PART})", "quote_make", {}), (rf"{W} (?:an? )?(?:quote|quotation|estimate) (?:for|to) {w_()} (?:for|of|over) (?P<amount>{A_})(?: for (?P<what>.+))?", "quote_make", {}), (rf"{W} (?:an? )?(?:quote|quotation|estimate) (?:for|to) (?!.*\b(?:about|insurance|the day)\b){w_()}", "quote_make", {}), (rf"{W} (?:an? )?receipt(?: (?:for|to|from) {w_()})?", "receipt_make", {}), (rf"quote {w_()} (?:for )?(?P<what>{PART})", "quote_make", {}),
    (rf"{W} {K_} (?:for|with) (?:an? |the |my )?(?:new )?(?:web ?site|site|client|customer|web design)(?: client)?|{W} {K_}", "agreement_make", {}), (rf"{W} {K_} (?:for|with) {w_()} for (?P<what>{PART})", "agreement_make", {}), (rf"{W} {K_} for (?P<what>{PART})", "agreement_make", {}), (rf"{W} {K_} (?:for|with) {w_()}", "agreement_make", {}),
    (r"(?:my|the|a) lawyer (?:has )?(?:read|checked|looked at) (?:the |our |my )?(?:agreement|contract|it)|the (?:agreement|contract) was read by a lawyer", "agreement_read_note", {}),
    (r"(?:my|our|the) (?:business|company|agency|studio)(?:'s)?(?: name)? is (?:called |named )?(?P<value>(?!(?:doing|going|slow|good|bad|great|ok|okay|open|closed|not|in|on|at|a|an|the best)\b).+)|(?:my|our) (?:business|company|agency|studio)(?:'s)? name(?: is|:) (?P<value2>.+)|(?:my|our) (?:business|company|agency) is called (?P<value3>.+)", "business_set", {"field": "name"}),
    (r"(?:my|our) (?:mailing|postal) address(?: is|:) (?P<value>.+)|(?:use|put) (?P<value2>.+) as my (?:mailing|postal) address", "business_set", {"field": "mailing"}),
    (r"i sign (?:my |the |our |all )?(?:e-?mails |mails )?(?:as|with) (?P<value>[^\d@]{2,40})|(?:sign|put) (?P<value2>[^\d@]{2,40}) (?:under|on) (?:my|the|our) e-?mails", "business_set", {"field": "person"}), (r"(?:i|we) send (?:my |the |our |all )?(?:e-?mails |mails )?from (?P<value>\S+@\S+)|send (?:my|the|our) e-?mails from (?P<value2>\S+@\S+)", "business_set", {"field": "email"}),
    (r"what do (?:the|my|our) e-?mails (?:still )?(?:need|wait for|miss)|what are (?:the|my|our) e-?mails waiting for", "mail_needs", {}), (r"(?P<open>my business name is|i sign my emails as|i send my emails from|my mailing address is)", "mail_needs", {}),
    (r"(?:my|our) (?:business|company|agency|work|office) address(?: is|:) (?P<value>.+)|(?:put|use) (?P<value2>.+) as my (?:business )?address", "business_set", {"field": "address"}), (r"(?:my|our) (?:business|company|agency|work) (?:phone|number|phone number)(?: is|:) (?P<value>[\d+() .-]{7,})", "business_set", {"field": "phone"}), (r"(?:my|our) (?:business|company|agency|work) e-?mail(?: address)?(?: is|:) (?P<value>\S+@\S+)", "business_set", {"field": "email"}),
    (r"change (?:my|our) (?:business|company|agency) name to (?P<value>.+)", "business_set", {"field": "name"}), (r"change (?:my|our) (?:business|company|agency|work) address to (?P<value>.+)", "business_set", {"field": "address"}), (r"my address is (?P<value>.*\d.*)", "business_set", {"field": "address", "ask": True}), (r"(?:clients?|customers?|people|they)(?: can| should)? pay (?:me|us) (?:by|with|through|via|using|on) (?P<value>.+)|(?:i|we) (?:get|am|are) paid (?:by|with|through|via) (?P<value2>.+)|(?:i|we) (?:take|accept) (?P<value3>(?:zelle|venmo|pay ?pal|checks?|cash|cards?|bank transfers?|ach|apple pay|cash app)\b.*)", "business_set", {"field": "pay"}),
    (r"what(?:'s| is) (?:my|our) (?:business|company|agency) (?:name|address|phone|email)|how do (?:clients|people|they|customers) pay (?:me|us)|(?:show|what are) (?:me )?my business details|what stands on my (?:papers|invoices)", "business_show", {}),
    (rf"(?:i|we) (?:just |have |already )*(?:sent|emailed|mailed|texted) (?:it|that|the invoice|the bill|them the (?:invoice|bill)|invoice (?P<what>\S+))(?: (?:out|to (?P<what2>.+?)))?(?: today| just now)?|(?:i|we) (?:just |have |already )*(?:sent|emailed|mailed|texted) (?P<what3>[\w&' .-]+?) (?:the|their|his|her) (?:invoice|bill)|mark (?:it|that|the invoice|invoice (?P<what4>\S+)) as sent", "invoice_sent", {}),
    (r"(?:cancel|void|kill) (?:that|this|the|my last|the last) (?:invoice|bill)(?: (?:for|to) (?P<what>.+))?|(?:cancel|void) invoice (?P<what2>\S+)", "invoice_void", {}), (r"(?:delete|remove|throw away|scrap) (?:that|this|the|my last|the last) (?:invoice|bill)(?: (?:for|to) (?P<what>.+))?|(?:delete|remove) invoice (?P<what2>\S+)", "invoice_void", {"away": True}),
    (rf"(?:change|set|make|correct) (?:the |that |this |my )?(?:last )?(?:invoice|bill)(?: (?:for|to) (?P<what>[a-z][\w&' .-]*?))? (?:to |for )?(?P<amount>{A_})|make (?:it|that) (?P<amount2>{A_})", "invoice_change", {}), (r"(?:the |that )?(?:invoice|bill)(?: for (?P<what>.+?))? should be due (?:on |by )?(?P<due>.+)|(?:make|set) (?:the |that )?(?:invoice|bill) due (?:on |by )?(?P<due2>.+)", "invoice_change", {}),
    (r"how much is (?:the|a|our|my) (?:deposit|down payment|first half)|what(?:'s| is) (?:the|our|my) deposit", "deposit_show", {}), (r"how do (?:i|we) (?:send|share|save|print|get) (?:an?|the|my|our) (?:invoice|agreement|contract|quote|receipt|paper)s?(?: .+)?", "paper_how", {}),
    (r"what (?:does|is in|stands in) (?:the |our |my )(?P<what>(?:contract|agreement|invoice|quote)(?: (?:for|with|to) .+?)?)(?: say)?|(?:print|copy|share|save|send|email|text) (?P<what2>(?:the |my |that |this )(?:last )?(?:invoice|agreement|contract|quote|receipt)(?: (?:for|to|with|from|of) .+)?)|(?P<what3>invoice (?:number |no\.? )?[\w-]*\d)", "paper_show", {}), (r"(?:show|open|see)(?: me)? (?P<what>(?:the |my )?(?:last )?(?:invoice|agreement|contract|quote|proposal|receipt)(?: (?:for|to|with|from|of) .+| \d{4}-\S+)?)", "paper_show", {}),
    (rf"{w_()} (?:has |have |just )*paid (?:me |us )?(?P<part>(?:the |his |her |their )?(?:deposit|first half|down payment|rest|second half|other half|balance|remainder|whole (?:invoice|thing)|full (?:invoice|amount)|invoice|bill)|half|in full|everything|it all|up front)(?: today| yesterday| now)?", "part_paid", {}), (rf"(?:the |we got the |i got the )(?P<part>deposit|first half|rest|second half|balance) (?:from {w_()} )(?:came in|is in|arrived|is here|landed)?", "part_paid", {}),
    (rf"remind (?!(?:me|us|myself|everyone|everybody|the team)\b){w_()}(?: (?:about|of) (?:the |his |her |their |our |my )?(?:open |late |unpaid )?(?:invoice|bill|payment|money|deposit)| to pay(?: me| us| the .+)?| that (?:he|she|they) owes? me.*)?", "pay_reminder", {}), (rf"(?:write|send|draft) (?:an? |the )?(?:friendly )?(?:payment|invoice) reminder (?:to|for) {w_()}|(?:write|send|draft) {w_(2)} an? (?:friendly )?(?:payment|invoice) reminder", "pay_reminder", {}), (rf"(?:ask|chase|nudge) {w_()} (?:for|about) (?:the |his |her |their |my |our )?(?:money|payment|invoice|deposit)", "pay_reminder", {}),
    (rf"(?!(?:i|you|jarvis|edith|friday|he|she|nobody|who|what|if|when)\b){w_()} (?:just |has |have )*said yes(?: to (?:us|me|(?P<what>.+)))?", "yes_plan", {}), (rf"(?!(?:i|you|jarvis|edith|friday|nobody|who|what|if|when|he|she|they|we)\b){w_()} (?:just |has |have )*(?:signed|agreed|accepted|signed up)|(?:we|i) (?:just )?(?:got|have|won|landed) a new client(?:,? (?:called |named |it's |it is )?(?P<who2>.+))?|new client:? (?P<who3>.+)", "yes_plan", {}), (rf"(?!(?:i|you|jarvis|edith|friday|nobody|who|what|if|when)\b){w_()} (?:just |has |have )*(?:accepted|signed|took|takes|wants) (?P<what>(?:the |our )?(?:starter|3 ?-?d|call ?engine)\b.*|the (?:offer|quote|proposal|agreement|contract))", "yes_plan", {}), (r"(?:they|he|she) said yes|(?:i|we) got a yes", "yes_plan", {"who": "they"}),
    (r"what (?:comes|happens|do i do|do we do|is next)(?: next)? (?:after|when|once) (?:the|a|they|somebody|someone|a client)(?: (?:says?|said))? (?:yes|deal)|what (?:comes )?after (?:the|a) yes|(?:they|a client) said yes,? (?:and )?(?:now what|what now)|what (?:do i need|do we need) from (?:them|a (?:new )?client)", "yes_steps", {}), (rf"(?:show|open|give)(?: me)? the list (?:for|of|from) {w_()}|what (?:else )?do (?:i|we) (?:still )?need from {w_(2)}|(?:show|list|write)(?: me)? what (?:i|we) need from {w_(3)}", "needs_list", {}))]
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_deal"]
def doubt(t):
    """a question, an "if" or a "not": then nothing was paid, signed or agreed, and nothing is written down"""
    return bool(re.search(r"\bnot\b|n't\b|\bnever\b|\?\s*$", t, re.I) or re.match(r"(?:has|have|had|did|does|do|is|was|will|would|can|if|when|once|until|before|after|maybe|why|how|what|who|i (?:think|hope|guess|wish|believe))\b", t, re.I))
def early_deal(text):
    t = MO.digits(text) if re.search(r"invoice|bill|receipt|quote", text, re.I) else text; hit = E.everyday(t, _new)
    if hit and re.search(r"\b(?:e-?mail|message|text|note|letter|reply|about)\b", str(hit[1].get("who") or ""), re.I): return None          # "write an email to Maya about the invoice" is a mail
    if hit and hit[0] in ("part_paid", "yes_plan", "invoice_sent") and doubt(text): return None
    if hit and hit[0] == "invoice_change" and re.match(r"make (?:it|that)\b", text, re.I) and not next((x for x in (context.talk().get("things") or [])[:1] if x["kind"] == "invoice"), None): return None              # "make it 1200" only right after an invoice
    if hit and hit[0] == "invoice_make" and not hit[1].get("amount") and not hit[1].get("what") and (m := re.match(r"send the (?:invoice|bill) to (.+)", text, re.I)) and paper(f"invoice for {m[1]}"): return "paper_show", {"what": f"invoice for {m[1]}", "send": True}
    if hit and hit[0] == "paper_show" and re.match(r"(?:send|e-?mail|text|share)\b", text, re.I): hit[1]["send"] = True
    if hit and hit[0] == "paper_show" and re.match(r"(?:send|print|copy|share|save|email|text)\b", text, re.I) and not paper(hit[1].get("what", "")): return ("invoice_make", {"who": m[1]}) if (m := re.search(r"^send .*\binvoice to (.+?)[.!]?$", text, re.I)) else None
    if hit and hit[0] == "needs_list" and not next((r for r in papers() if low(r["client_name"]) == low(firm(hit[1]["who"])[0])), None): return None                              # "what do I need from the store" is about no client
    if hit and (hit[0] == "pay_reminder" and not firm(hit[1]["who"])[0] or hit[0] == "paper_show" and re.search(r"contract|agreement", text, re.I) and not next((r for r in papers() if r.get("type") == "agreement"), None) or hit[0] == "invoice_sent" and not re.search(r"invoice|bill", text, re.I) and not find("", True)): return None                     # "I sent it" can be a mail, too
    return hit
tools.EARLY.insert(0, early_deal)
