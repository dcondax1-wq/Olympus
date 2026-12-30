"""The agency's experiment lab: propose an offer for a niche, argue against it, rank it. Only dated signals on file count; a guess is called a guess, and a sale is only a sale when an invoice was paid.
The ranking is done again without the source it leans on most. What changes then is not known yet, only believed. It ends in one small test with a line that says when the idea has failed. Nothing is sent."""
import collections, re, statistics, time
from . import store, tools_income as IN, tools_money as MO, tools_research as R
from .tools import Refused, tool
from .tools_marketing import bag as plain_bag, cut, n_

RS, T = R.RS, {"type": "string", "maxLength": 300}; OLD = 90

def bag(s):
    """a bakery and two bakeries are one trade"""
    return {re.sub(r"(?:ies|i|y)$", "", w) if len(w) > 4 else w for w in plain_bag(s)}
WEIGHT = {"offers money": 3, "asks": 2, "fault": .5}; WORD = {"offers money": "somebody names a price", "asks": "somebody asked", "fault": "a fault we can prove, nobody asked"}
MUST = re.compile(r"[^.\n;]*\b(?:must|need(?:s|ed)? to|requires?|required|only (?:hire|work with)|have to)\b[^.\n;]*", re.I)
CANNOT = (("a license or insurance", r"\b(?:licen[cs]ed?|insured|insurance|bonded|certifi\w+)\b"), ("being there in person", r"\b(?:on[- ]?site|in person|at our (?:office|shop|location)|local only)\b"), ("references we do not have", r"\b(?:\d+\+? years|references|portfolio of|proven track)\b"))
GENERIC = bag("small business businesses offer offers niche niches for and the with local shop shops owner owners fix fixes page pages site sites website websites new a studio studios company companies service services")


def split(q):
    q = re.sub(r"^(?:these |the |our |my )?(?:three |two |four |3 |2 |4 )?(?:niche |agency )?(?:offers?|niches?|ideas?)\s*[:,]?\s*", "", (q or "").strip(), flags=re.I); return [x.strip(" .,") for x in re.split(r"\s*(?:,|;|\bagainst\b|\bversus\b|\bvs\.?|\band\b)\s*", q) if len(x.strip(" .,")) > 2][:5]
def ours():
    """the niches there is something on file about, when he names none"""
    C = collections.Counter(); [C.update([x["trade"].lower()]) for x in store.find("lead", scope="real", limit=5000) if x.get("trade") and x["trade"] != "all"]; N = [r["title"][7:] for r in store.find("research", scope="real", limit=50) if r["title"].startswith("Niche: ")]; return list(dict.fromkeys([*N, *[t for t, _ in C.most_common(5)]]))[:3]
def key_words(n, among):
    """the words that tell this niche from the others: "website fixes for plumbers" is about plumbers"""
    w = bag(n); other = set().union(*(bag(x) for x in among if x != n)) if len(among) > 1 else set(); return (w - other - GENERIC) or (w - GENERIC) or w
def signals(n, among):
    """every sign of demand on file, one per buyer: the same request on two sites is one, and it belongs to the site that had it first"""
    W = key_words(n, among); txt = lambda o: " ".join(str(o.get(k) or "") for k in ("title", "text", "message", "trade", "name", "ai_quote")); born = lambda o: str(o.get("posted") or "")[:10] if re.match(r"\d{4}-\d\d-\d\d", str(o.get("posted") or "")) else time.strftime("%Y-%m-%d", time.localtime(o["made"])); G = {}
    for o in sorted((x for k in ("opportunity", "inquiry") for x in store.find(k, scope="real", limit=3000) if W & bag(txt(x)) and not x.get("test")), key=lambda x: (born(x), x["made"])):
        who = str(o.get("payer") or o.get("client") or o.get("email") or o.get("name") or "").lower(); k = who or " ".join(sorted(bag(o.get("title") or o.get("message") or ""))); pay = next(iter(re.findall(r"[$]?\s?\d[\d,]*", str(o.get("pay") or ""))), "") if o.get("pay") and not str(o["pay"]).startswith("not written") else o.get("budget") or ""
        usd = float(re.sub(r"[^\d.]", "", str(pay)) or 0); x = {"id": o["id"], "what": o.get("title") or cut(o.get("message") or "", 80), "how": "offers money" if usd else "asks", "usd": usd, "hours": o.get("hours"), "day": born(o), "source": o.get("site") if o["kind"] == "opportunity" else "our own contact form" if o.get("page") else o.get("from") or "a direct request", "text": txt(o)}
        old = G.get(k); places = {*(old["places"] if old else ()), x["source"]}
        if not old or usd and not old["usd"]: G[k] = {**x, "source": old["source"] if old else x["source"]}
        G[k]["places"] = places
    for l in store.find("lead", scope="real", limit=5000):
        if not W & bag(f"{l.get('trade', '')} {l.get('name', '')}"): continue
        e = next(iter(store.find("evidence", scope="real", limit=1, lead=l["id"])), None)
        if e: G[l["id"]] = {"id": e["id"], "what": f"{l['name']}: {e['fact']}", "how": "fault", "usd": 0, "hours": None, "day": str(e.get("checked") or "")[:10] or born(l), "source": "websites we looked at", "places": {"websites we looked at"}, "text": ""}
    now = time.time(); L = list(G.values()); [x.update(points=WEIGHT[x["how"]] * (.5 if now - time.mktime(time.strptime(x["day"], "%Y-%m-%d")) > OLD * 86400 else 1)) for x in L]; return L
def sales(n, among):
    """paid invoices only"""
    W = key_words(n, among); trade = {str(c.get("name")).lower() for c in store.find("company", scope="real", limit=5000) if W & bag(str(c.get("trade") or ""))}; return [b for b in MO.bills() if b["got"] and (W & bag(b["title"]) or str(b["client"]).lower() in trade)]
def judged(n, among, without=""):
    S = [x for x in signals(n, among) if x["places"] != {without}]; [x.update(places=sorted(x["places"])) for x in S]; P = [x["usd"] for x in S if x["usd"]]; H = [x["hours"] for x in S if x["hours"]]; text = " \n".join(f"{n} {x['text']}" for x in S) or n; need = [k for k, (_, rx) in IN.SKILLS.items() if rx.search(text)]; Q = [(name, m[0].strip()[:140], x["id"]) for x in S for m in MUST.finditer(x["text"]) for name, rx in CANNOT if re.search(rx, m[0], re.I)]; src = collections.Counter(); [src.update({x["source"]: x["points"]}) for x in S]
    hours = round(statistics.median(H)) if H else sum(sorted((IN.SKILLS[k][0] for k in need), reverse=True)[:2]) or 12; price = statistics.median(P) if P else None; asked = [x for x in S if x["how"] != "fault"]; blocked = {i for _, _, i in Q}; pts = sum(x["points"] * (.5 if x["id"] in blocked else 1) for x in S if x["how"] != "fault") + min(2, sum(x["points"] for x in S if x["how"] == "fault")); sold = sales(n, among)
    return {"name": n, "score": round(pts + 5 * len({b["client"] for b in sold}), 1), "signals": sorted(S, key=lambda x: (-x["points"], x["day"])), "asked": len(asked), "faults": len(S) - len(asked), "price": price, "price_from": f"{n_(len(P), 'written price')}" if P else "nobody names a price", "hours": hours, "hours_from": "their posts" if H else "our guess", "per_hour": round(price / hours) if price else None, "skills": need, "blocked": [{"what": a, "quote": q, "id": i} for a, q, i in Q], "sources": dict(src), "sales": [{"id": b["id"], "client": b["client"], "usd": b["got"] / 100} for b in sold]}
def against(x):
    """the strongest honest argument against a niche"""
    if not x["signals"]: return "there is not one sign of demand on file"
    if not x["asked"]: return f"nobody asked for it; there are only {n_(x['faults'], 'fault')} we found ourselves"
    if x["blocked"]: b = x["blocked"][0]; return f"a buyer asks for {b['what']} (\"{cut(b['quote'], 90)}\")"
    if len(x["sources"]) == 1: return f"every sign comes from one place, {next(iter(x['sources']))}"
    if not x["price"]: return "nobody has named a price yet"
    if all(s["points"] < WEIGHT[s["how"]] for s in x["signals"]): return f"every sign is older than {OLD} days"
    return "nobody has paid us for it yet" if not x["sales"] else f"only {n_(len(x['sales']), 'paid invoice')} so far"
def ranked(names, without=""): return sorted((judged(n, names, without) for n in names), key=lambda x: (-x["score"], -(x["per_hour"] or 0), x["name"]))


@tool("lab_run", "Compare niche offers on what is really on file: demand, price, hours, what buyers insist on; argue against each, rank them, and rank again without the best source", RS, "write", {"what": T}, hear=[
    r"^(?:run |open |start )?(?:the )?(?:agency )?experiment lab(?: (?:on|for|with) (?P<what>.+))?$", r"^(?:compare|rank|challenge) (?P<what>(?:these |our |the |my )?(?:three |two |four |3 |2 |4 )?niche (?:offers?|ideas?)\b.*)$", r"^which (?:niche|agency offer|niche offer)s? (?:should|do) (?:we|i) (?:test|try|start with|go for)(?: first| next)?(?: (?:of|between|out of) (?P<what>.+))?$"])
def lab_run(ctx, what=""):
    N = split(what); N = N if len(N) > 1 else ours()
    if len(N) < 2: raise Refused("Name at least two offers, like: compare niche offers: booking pages for yoga studios, quote forms for roofers.", "bad_input")
    L = ranked(N); top = L[0]
    if not any(x["signals"] for x in L): raise Refused("There is no sign of demand on file for any of them, so a ranking would be made up. First: find paid work, or look for leads in one of them.", "not_ready")
    tie = len(L) > 1 and L[1]["score"] == top["score"]; all_ = collections.Counter(); [all_.update(x["sources"]) for x in L]; lean = max(top["sources"], key=top["sources"].get) if top["sources"] else ""; again = ranked(N, lean) if lean else L; flip = again[0]["name"] != top["name"] or not again[0]["signals"]; usd = lambda v: f"${v:,.0f}"
    price = top["price"]; test = {"title": f"Test: {top['name']}", "type": "niche", "why": f"Of {n_(len(L), 'niche')} it has the most real demand on file", "ask": f"10 businesses for {top['name']}" + (f", none of them from {lean}" if flip and lean else ""), "counts": f"they ask for a date or a written price{' at about ' + usd(price) if price else ''}; \"sounds good\" counts as no", "yes_if": 2, "of": 10, "no_if": "fewer than 2 of 10 within 14 days", "cost": 0, "most": 0, "days": 14, "status": "planned", "ranking": [{k: x[k] for k in ("name", "score", "asked", "faults", "price", "hours", "per_hour")} for x in L], "without": {"source": lean, "first": again[0]["name"] if again[0]["signals"] else "", "changes": flip}, "stands_on": [s["id"] for s in top["signals"]][:20]}
    e = store.put("experiment", test, key="niche-lab:" + "|".join(sorted(x["name"].lower() for x in L)), by=ctx["agent"], source="said"); [store.link(e["id"], i, "stands on") for i in e["stands_on"][:8]]
    line = lambda i, x: f"{i}. {x['name']}: {n_(x['asked'], 'request')}, {n_(x['faults'], 'proven fault')}, " + (f"{usd(price_)} for about {x['hours']} hours ({x['price_from']}, hours from {x['hours_from']})" if (price_ := x["price"]) else f"no price on file, about {x['hours']} hours ({x['hours_from']})") + f". Against it: {against(x)}"
    sold = [x for x in L if x["sales"]]; say = (f"{top['name']} and {L[1]['name']} are level; nothing on file decides it. " if tie else f"Test {top['name']} first. ") + ". ".join(line(i, x) for i, x in enumerate(L, 1)) + ". " + ("Paid so far: " + "; ".join(f"{x['name']} {usd(sum(s['usd'] for s in x['sales']))}" for x in sold) + ". All the rest are signs, not sales. " if sold else "None of this is a sale: no invoice was paid for any of them. ")
    say += (f"Without {lean}, the source it leans on most, " + (f"{again[0]['name']} would be first, so this ranking hangs on one source and is not settled. " if again[0]["signals"] else "nothing is left, so this ranking hangs on one source. ") if flip else f"Without {lean} it stays first. " if lean else "") + f"The test: {test['ask']}; it counts when {test['counts']}. The idea has failed with {test['no_if']}. $0. Nothing is sent until you say so."
    return {"say": say, "experiment": e, "first": top["name"], "ranking": [{**x, "against": against(x)} for x in L], "without": {"source": lean, "ranking": [{"name": x["name"], "score": x["score"]} for x in again], "changes": flip}, "items": [e], "rows": [[x["name"], f"{n_(x['asked'], 'request')}", usd(x["price"]) if x["price"] else "no price", f"{x['hours']} h", against(x)] for x in L]}
@tool("lab_end", "Write down how the niche test ended; it is judged by the line drawn before, not by hope", RS, "write", {"yes": T, "of": T}, need=["yes"], hear=[r"^(?P<yes>\d+|none|nobody|one|two|three) (?:of (?:the |them )?(?P<of>\d+|ten) )?(?:businesses |of them |people )?(?:said yes|booked|asked for (?:a|the) (?:price|date)|wanted it) in the (?:niche |agency )?test$"])
def lab_end(ctx, yes, of=None):
    e = next((x for x in store.find("experiment", limit=50) if x.get("type") == "niche" and x["status"] == "planned"), None)
    if not e: raise Refused("There is no niche test open.", "not_ready")
    num = lambda v: {"none": 0, "nobody": 0, "one": 1, "two": 2, "three": 3, "ten": 10}.get(str(v).lower()) if not str(v).isdigit() else int(v); yes, of = num(yes), num(of) if of else e["of"]
    if yes is None or of is None or yes > of: raise Refused("How many of how many said yes? Like: 3 of 10.", "bad_input")
    part = of < e["of"]; ok = yes >= e["yes_if"]; lo, hi = R.spread(yes, of) if of else (0, 1); out = "failed" if not ok and not part else "passed" if ok else "too few asked"
    e = store.put("experiment", {"outcome": f"{yes} of {of}: {out}", "status": "planned" if out == "too few asked" else "done", "result": {"yes": yes, "of": of}}, id=e["id"], by="owner")
    return {"say": f"{e['title']}: {yes} of {of}. " + ({"failed": f"It failed: the line was {e['yes_if']} of {e['of']}, drawn before we asked. Drop it or change the offer, do not ask the same again.", "passed": f"It passed the line of {e['yes_if']} of {e['of']}. That means between {lo:.0%} and {hi:.0%} of such businesses, so the next step is one paid job, not a campaign.", "too few asked": f"Too early to judge: {e['of'] - of} more to ask."}[out]), "experiment": e, "result": out, "items": [e]}
