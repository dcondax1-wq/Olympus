"""Checks on what somebody else wrote: do the articles agree, does the page really say it, who said it first, what would prove it wrong; and the same care for a failed build, a change in the code, a chart and a table (J569-J584).
A copy of an article is no second witness, a price nobody names stays "on request", a preview is no release, and what cannot be opened stays unverified."""
import collections, datetime as dt, math, pathlib, re, urllib.parse
from . import context as X, missions, store, tools, tools_code as K, tools_data as D, tools_mac as M, tools_research as R, web
from .tools import Refused, tool
from .tools_marketing import bag, cut, day, iso, n_

RS, DEV, DT, T = "Research", "Projects and coding", "Research", {"type": "string", "maxLength": 400}
LONG = {"type": "string", "maxLength": 60000}
SITE = r"(?:https?://)?(?:[\w-]+\.)+[a-z]{2,}(?:/[^\s,]*)?"
ARTS = r"(?:the|these|those|my|our|all)(?: \w+)? (?:articles|sources|pages|reports|studies)"
QUOTE = " \"“”'.?!"
join = lambda L: ", ".join(L[:-1]) + " and " + L[-1] if len(L) > 1 else "".join(L)
said_on = lambda s: day(iso(s["published"])) if s.get("published") else "no date on it"
flat = lambda s: re.sub(r"\W+", " ", str(s or "").lower()).strip()


# ------------------------------------------------------------------ what a text says about a claim
def sentences(t): return [x.strip() for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“$])|\n+", t or "") if len(x.strip()) > 8]
def nums(s):
    """the numbers a sentence states, without years: {"30%", "$1200", "14"}"""
    s = re.sub(r"(\d)\s?(?:percent|per cent|%)", r"\1%", s or ""); return {x for m in re.findall(r"(?<![\w.])[$€£]?\d[\d,]*(?:\.\d+)?%?", s) if not re.fullmatch(r"(?:19|20)\d\d", x := m.replace(",", ""))}
NOT = re.compile(r"\b(?:not|no|never|none|nobody|hardly|without|fail(?:s|ed)?|false|myth|dead|stopped|cannot|(?:is|does|do|did|wo|ca|are|was|were|has|have)n['’]t|less|fewer|falls?|fell|drops?|dropped|declin\w+|decreas\w+|lower|worse)\b", re.I)
def about(text, claim, least=.5):
    """the sentences that speak of the claim, best first -> [(how much of it, sentence)]"""
    w, n = bag(claim), nums(claim)
    if not w: raise Refused("Say the claim in a few words, please.", "bad_input")
    L = [(len(w & bag(s)) / len(w) + .1 * len(n & nums(s)) + .05 * bool(nums(s)), s) for s in sentences(text)]; return sorted((x for x in L if x[0] >= least), key=lambda x: -x[0])
def against(s, claim): return bool(NOT.search(s)) != bool(NOT.search(claim))
def grams(t): w = flat(t).split(); return {tuple(w[i:i + 5]) for i in range(max(1, len(w) - 4))}
def witnesses(L):
    """[(source, [its copies])]: the same words on another site are one witness, the earliest one"""
    out = []
    for s in sorted(L, key=lambda s: s.get("published") or "9"):
        g = grams(s.get("text")); same = next((o for o in out if len(g & o[2]) > .6 * min(len(g), len(o[2]))), None)
        if same: same[1].append(s)
        else: out.append((s, [], g))
    return [(s, c) for s, c, _ in out]
def articles(claim=""):
    """the sources the talk is about, else all he kept, that say something on the claim -> ([(source, sentence)], silent ones)"""
    L = R.talked(("source",)); L = L if len(L) > 1 else store.find("source", scope="real", limit=300); hit = [(s, a[0][1]) for s in L if (a := about(s.get("text"), claim))]; return hit, [s for s in L if s["id"] not in {x["id"] for x, _ in hit}]
def looked(L): return "".join(f" {join([c['title'] for c in cs])} {'is' if len(cs) == 1 else 'are'} the text of {s['title']} again, so together they count once." for s, cs in L if cs)


@tool("claim_compare", "What several articles say on one claim: where they agree, where they contradict; a republished copy counts once", RS, "read", {"claim": T}, need=["claim"], hear=[rf"what do {ARTS} say (?:about|on) (?P<claim>.+)", rf"do {ARTS} agree (?:that|on|about|with) (?P<claim>.+)"])
def claim_compare(ctx, claim):
    hit, quiet = articles(claim); say = {s["id"]: t for s, t in hit}; W = witnesses([s for s, _ in hit])
    if not W: raise Refused(f"None of the sources I kept says anything about {claim.strip(QUOTE)}. Say: keep, the address, and \"as a source\".", "not_ready")
    G = []
    for s, _ in W:
        t, n = say[s["id"]], nums(say[s["id"]]); g = next((g for g in G if g["no"] == bool(NOT.search(t)) and (not n or not g["n"] or n & g["n"])), None)
        if g: g["who"].append(s); g["n"] |= n
        else: G.append({"no": bool(NOT.search(t)), "n": n, "who": [s], "says": t})
    G.sort(key=lambda g: -len(g["who"])); who = lambda s: f"{s['title']} ({said_on(s)})"; row = lambda g: f"{join([who(s) for s in g['who']])}: \"{cut(g['says'], 160)}\""
    head = (f"Only one independent source speaks of it, so there is nothing to compare yet. " if len(W) == 1 else f"All {len(W)} agree. " if len(G) == 1 else f"They contradict each other: {len(G)} different answers from {len(W)} independent sources. ")
    return {"say": head + " ".join(row(g) + "." for g in G[:4]).replace(".\".", ".\"") + looked(W) + (f" Nothing on it in {join([s['title'] for s in quiet[:3]])}." if quiet else ""), "groups": [{"who": [s["id"] for s in g["who"]], "says": g["says"], "numbers": sorted(g["n"])} for g in G], "independent": len(W), "copies": {s["id"]: [c["id"] for c in cs] for s, cs in W if cs}, "items": [{"id": s["id"], "kind": "source", "title": s["title"]} for s, _ in W]}


@tool("cite_check", "Open the page a claim is cited to and find the passage that says it, or say that it is not there", RS, "read", {"claim": T, "url": T}, need=["claim", "url"], hear=[rf"(?:check|verify) (?:whether |if |that )?(?P<url>{SITE}) (?:really |actually )?(?:says?|supports?|claims?|proves?) (?:that )?(?P<claim>.+)", rf"^does (?P<url>{SITE}) (?:really |actually )?(?:say|support|claim|prove|show) (?:that )?(?P<claim>.+)",
    rf"(?:check|verify) (?:the |this |that )?(?:quote|citation|claim|statement)[: ]+(?P<claim>.+?),? (?:from|in|on|at|against|with) (?P<url>{SITE})"])
def cite_check(ctx, claim, url):
    u, claim = web.url_of(url), claim.strip(QUOTE); kept = next(iter(store.find("source", limit=1, url=u)), None)
    try: r = web.read(u); why = "" if r["ok"] else f"the page answers with an error ({r['status']})"
    except Refused as e: r, why = None, str(e).rstrip(".")
    if why:
        old = about(kept.get("text"), claim) if kept else []
        return {"say": f"I could not check it: {why}. The claim stays unverified." + (f" The copy I read on {day(iso(kept['retrieved']))} says: \"{cut(old[0][1], 200)}\" That is what it said then, not what it says today." if old else f" The copy I read on {day(iso(kept['retrieved']))} does not say it either." if kept and kept.get("text") else ""), "state": "unverified", "url": u, "passage": ""}
    A, n = about(r["text"], claim, .34), nums(claim); word = next((s for s in sentences(r["text"]) if flat(claim) in flat(s)), ""); best = word or (A[0][1] if A else ""); gone = n - nums(best); src = f"{r['title'] or u}, {web.host(u)}"
    state = "word for word" if word else "gap" if not A or A[0][0] < .6 else "opposite" if against(best, claim) else "other number" if gone else "supported"
    return {"say": {"word for word": f"Yes, word for word in {src}: \"{cut(best, 260)}\"", "supported": f"{src} supports it, in other words: \"{cut(best, 260)}\"", "opposite": f"No: {src} says the opposite: \"{cut(best, 260)}\"", "other number": f"{src} speaks of it, but does not say {join(sorted(gone))}. It says: \"{cut(best, 260)}\"",
        "gap": f"{src} does not say it. " + (f"The nearest passage is: \"{cut(best, 200)}\" That is not the same." if best else "I found no passage about it at all.") + " So the citation does not hold."}[state], "state": state, "passage": best, "url": u, "read": R.today()}


METHOD = re.compile(r"\b(?:we (?:asked|surveyed|interviewed|measured|analy[sz]ed|counted|called)|survey of|sample (?:of|size)|n ?= ?\d|methodology|respondents|data (?:was|were) collected|our (?:own )?(?:survey|study|data|measurements?))\b", re.I)
@tool("source_trace", "Follow a quoted number from article to article back to who measured it, and how", RS, "read", {"stat": T, "url": T}, need=["stat", "url"], hear=[rf"(?:find|trace|look for) the (?:original|primary|first|real) (?:source|origin|study|publication) (?:of|for|behind) (?P<stat>.+?),? (?:in|from|on|at) (?P<url>{SITE})"])
def source_trace(ctx, stat, url):
    u, way, stat = web.url_of(url), [], stat.strip(QUOTE); want = nums(stat); key = lambda x: web.host(x) + urllib.parse.urlsplit(x).path.rstrip("/"); end = ""; name = lambda s: f"{s['title']} ({web.host(s['url'])})"
    while len(way) < 6:
        try: r = web.read(u)
        except Refused as e: end = f"the next one, {web.host(u)}, could not be opened ({str(e).rstrip('.')})"; break
        if not r["ok"]: end = f"the next one, {web.host(u)}, answers with an error ({r['status']})"; break
        P = [s for _, s in about(r["text"], stat, .4) if not want or want & nums(s)] or [s for s in sentences(r["text"]) if want & nums(s)]; x = {"title": r["title"] or web.host(u), "url": u, "published": r["published"] or r["modified"], "says": P[0] if P else "", "how": next((s for s in sentences(r["text"]) if METHOD.search(s)), "")}; way.append(x)
        if not P: end = f"{name(x)} is named as the source, but the number is not on that page" if len(way) > 1 else f"{name(x)} does not state it"; break
        next_ = next((h for h, t in r["links"] if len(t) > 3 and any(t in s for s in P) and key(h) != key(u)), "")
        if x["how"] and not next_: return {"say": f"The first source is {name(x)}, {'published ' + day(iso(x['published'])) if x['published'] else 'without a date'}: \"{cut(x['says'], 200)}\" How they know: \"{cut(x['how'], 200)}\"" + (f" The way there: {' to '.join(name(w) for w in way)}." if len(way) > 1 else " It is the page you named."), "original": x, "way": way, "state": "found"}
        if not next_: end = f"{name(x)} states it without naming a source or saying how it was measured"; break
        if any(key(next_) == key(w["url"]) for w in way): return {"say": f"No first source: the articles quote each other in a circle, {' to '.join(name(w) for w in way)} and back to {web.host(next_)}. Nobody of them says how the number was measured, so treat it as unproven.", "original": None, "way": way, "state": "circle"}
        u = next_
    return {"say": f"I did not reach the first source: {end or 'the trail was longer than 6 pages'}." + (f" The way so far: {' to '.join(name(w) for w in way)}." if len(way) > 1 else "") + " Until then the number is unproven.", "original": None, "way": way, "state": "lost"}


# ------------------------------------------------------------------ what would prove it wrong
SEEN = re.compile(r"\b(?:based on|survey of|asked|surveyed|interviewed|called|sample of|among|out of|measured|counted|n ?=) ?(?:about |over |nearly )?(\d[\d,]*)\b(?!%| percent)", re.I)
@tool("claim_test", "Turn a claim into conditions that could prove it wrong, with what speaks for and against it and whether that is enough", RS, "read", {"claim": T}, need=["claim"], hear=[r"(?:test|challenge|stress.?test|try to disprove) (?:this |the |my |our )?(?:research )?(?:assumption|claim|hypothesis|theory|belief)(?: that|:)? (?P<claim>.+)", r"what (?:would|could|might) (?:disprove|prove wrong|refute|contradict) (?:the (?:claim|assumption|idea) )?(?:that )?(?P<claim>.+)"])
def claim_test(ctx, claim):
    c = claim.strip(QUOTE); hit, _ = articles(c); W = witnesses([s for s, _ in hit]); t = dict((s["id"], x) for s, x in hit); no = [s for s, _ in W if against(t[s["id"]], c) or nums(c) and nums(t[s["id"]]) and not nums(c) & nums(t[s["id"]])]; yes = [s for s, _ in W if s not in no]
    seen = sum(max((int(m.replace(",", "")) for m in SEEN.findall(s.get("text", ""))), default=0) for s, _ in W); p = next((float(x[:-1]) / 100 for x in nums(c) if x.endswith("%") and 0 < float(x[:-1]) < 100), None); need = math.ceil(16 * p * (1 - p) / (p / 2) ** 2) if p else 0; F = []
    if p: F.append(f"a fair count of at least {need:,} gives half of it or less ({p * 50:g}%)")
    if re.search(r"\b(?:all|always|every|everybody|everyone|never|nobody|no one|none|only)\b", c, re.I): F.append("one single clear counterexample turns up: the claim leaves no room for exceptions")
    if m := re.search(r"\b(?:better|more|faster|cheaper|higher|worse|less|slower|fewer|lower)\b.*?\bthan (.+)", c, re.I): F.append(f"{m[1].strip()} does just as well when both are measured the same way in the same weeks")
    if re.search(r"\b(?:because|leads? to|causes?|makes?|brings?|improves?|increases?|raises?|works?|helps?)\b", c, re.I): F.append("the result comes just as often without it, side by side")
    F.append("a second independent source that measured it itself finds the opposite" if no else "an independent source that measured it itself does not find it"); few = len(W) < 2 or seen < max(need, 30)
    q = lambda L: "; ".join(f"{s['title']} ({said_on(s)}): \"{cut(t[s['id']], 120)}\"" for s in L[:2])
    return {"say": f"\"{c[0].upper() + c[1:]}\" is wrong if " + "; or if ".join(F) + "." + (f" Against it already: {q(no)}." if no else "") + (f" For it: {q(yes)}." if yes else "") + looked(W) + (f" Not enough to judge yet: {n_(len(W), 'independent source')}" + (f" and {seen:,} observations; {max(need, 30):,} would be a fair start" if seen else ", and none says how many cases it counted") + "." if few else f" There are {n_(len(W), 'independent source')} with {seen:,} observations, so this can be judged: " + ("the evidence is mixed." if no and yes else "it speaks against the claim." if no else "nothing has disproved it so far.")), "conditions": F, "against": [s["id"] for s in no], "for_it": [s["id"] for s in yes], "enough": not few, "seen": seen, "need": max(need, 30)}


@tool("research_fresh", "Which findings and sources are too old to rely on, and which have no date at all", RS, "read", {"what": T}, hear=[r"(?:which|what) (?:of (?:our|my|the) )?(?:claims|findings|sources|evidence|facts) (?:are|is) (?:outdated|out of date|stale|old|too old)", r"check (?:the )?freshness of (?:our|my|the|this) (?:research|sources|evidence|findings)", r"(?:is|are) (?:our|my|the) (?:research|evidence|findings|sources) still fresh"])
def research_fresh(ctx, what=""):
    S, now, out = R.sources(), dt.date.today(), {}
    if not S: raise Refused("Nothing is kept as a source yet.", "not_ready")
    for s in S:
        p, lim = R.when_of(s), 183 if re.search(r"\$\s?\d|\bprices?\b|\brates?\b", f"{s['title']} {s.get('text', '')[:3000]}", re.I) else 365; age = (now - iso(p)).days if p else None; r = s.get("review") or ""
        out[s["id"]] = ("no date", "it has no publication date, so its age is unknown; that is not the same as new") if age is None else ("old", f"you wanted to look again on {day(iso(r))}") if r and r <= R.today() else ("old", f"it is {round(age / 30.4)} months old" + (" and speaks of prices" if lim == 183 else "")) if age > lim else ("fresh", "")
    old, no = [s for s in S if out[s["id"]][0] == "old"], [s for s in S if out[s["id"]][0] == "no date"]; F = [f for f in (R.now_on() or {}).get("findings") or [] if f.get("sources") and not any(out.get(i, ("fresh",))[0] == "fresh" for i in f["sources"])]
    return {"say": (f"{len(old)} of {n_(len(S), 'source')} outdated: " + "; ".join(f"{s['title']}, {out[s['id']][1]}" for s in old[:5]) + "." if old else f"None of the {n_(len(S), 'source')} is outdated by its date.") + (f" Without a date: {join([s['title'] for s in no[:4]])}. I call that unknown, not fresh." if no else "") + "".join(f" Look at this finding again, it stands only on those: \"{cut(f['text'], 120)}\"." for f in F[:3]), "old": [s["id"] for s in old], "undated": [s["id"] for s in no], "findings": [f["text"] for f in F], "items": [{"id": s["id"], "kind": "source", "title": s["title"], "why": out[s["id"]][1]} for s in old + no]}


BASIC = re.compile(r"\b(?:guide|introduction|intro|what (?:is|are)|basics?|overview|beginners?|explained|handbook|start)\b", re.I)
@tool("reading_list", "A reading list on a topic that fits the time: what to read first, a line on each, paid ones apart", RS, "write", {"topic": T, "minutes": T, "unit": T}, need=["topic"], hear=[r"(?:make|prepare|build|give)(?: me)? (?:a |the |my )?reading list (?:on|about|for) (?P<topic>.+?)(?:,? (?:for|in|of|within|that takes) (?P<minutes>\d+|an?|one|two|three|half an) ?(?P<unit>minutes?|min|hours?))?$"])
def reading_list(ctx, topic, minutes="", unit=""):
    m = minutes.lower(); k = {"half an": .5, "a": 1, "an": 1, "one": 1, "two": 2, "three": 3}.get(m) or float(re.sub(r"\D", "", m) or 0); have = round(k * (60 if unit.lower().startswith("hour") else 1)) or 60; w = bag(topic); L = [s for s in store.find("source", scope="real", limit=2000) if w and w <= bag(f"{s['title']} {s.get('about', '')} {s.get('text', '')[:3000]}")]
    if not L: raise Refused(f"I have no source about {topic} yet. Say: keep, the address of a page, and \"as a source\". Then I put them in order.", "not_ready")
    paid = [s for s in L if s.get("access") == "subscribers"]; free = [s for s, _ in witnesses([s for s in L if s not in paid])]; mins = lambda s: max(1, math.ceil((s.get("words") or len(s.get("text", "").split())) / 230))
    free.sort(key=lambda s: (not BASIC.search(s["title"]), not s.get("official"), not METHOD.search(s.get("text", "")), -(iso(s["published"]).toordinal() if s.get("published") else 0))); line = lambda s: cut((about(s.get("text"), topic, .3) or [(0, (sentences(s.get("text")) or ["No text kept, only the address."])[0])])[0][1], 150); long = lambda s: f"{s['title']} ({mins(s)} minutes)"; take, rest, left = [], [], have
    for s in free:
        if mins(s) <= left: take.append(s); left -= mins(s)
        else: rest.append(s)
    text = f"# Reading list: {topic}\n\n{have} minutes\n\n" + "\n".join(f"{i}. [{s['title']}]({R.url_say(s)}), {mins(s)} min. {line(s)}" for i, s in enumerate(take, 1)) + ("\n\n## Did not fit\n" + "\n".join(f"- [{s['title']}]({R.url_say(s)}), {mins(s)} min" for s in rest) if rest else "") + ("\n\n## Only for subscribers\n" + "\n".join(f"- [{s['title']}]({R.url_say(s)}): not read, so no summary" for s in paid) if paid else "")
    b = store.put("brief", {"title": f"Reading list: {topic}", "text": text, "type": "reading"}, key=f"reading:{topic.lower()}", by=ctx["agent"]); used = have - left
    return {"say": (f"{n_(len(take), 'text')} for {used} of your {have} minutes. " + " ".join(f"{i}. {s['title']}, {mins(s)} minutes: {line(s)}" for i, s in enumerate(take[:4], 1)) if take else f"Nothing free on {topic} fits into {have} minutes.") + (f" Did not fit: {join([long(s) for s in rest[:3]])}." if rest else "") + (f" Only for subscribers, so I did not read it and it takes none of your time: {join([s['title'] for s in paid[:3]])}." if paid else ""), "brief": b["id"], "order": [s["id"] for s in take], "rest": [s["id"] for s in rest], "paid": [s["id"] for s in paid], "minutes": used, "text": text, "items": [{"id": s["id"], "kind": "source", "title": s["title"]} for s in take]}


# ------------------------------------------------------------------ a company, its rivals, its buyers, a maker's news
SITES = rf"(?P<sites>{SITE}(?:(?:,? and |, ?| )(?:{SITE}))*)"
LEGAL = {"inc", "llc", "ltd", "company", "corp", "gmbh", "the", "co"}
who = lambda s: [w for w in flat(s).split() if w not in LEGAL]
ASK = re.compile(r"(?:price|pricing|prices|cost|rates?) (?:up)?on request|(?:contact|call|ask|talk to) (?:us|sales|our team) for (?:an? |our )?(?:price|pricing|prices|quote|estimate)|(?:request|get) (?:an? )?(?:free )?(?:quote|estimate)|custom (?:pricing|price|quote)|priced? (?:individually|per project)", re.I)
MONEY = re.compile(r"(?:from |starting at |starts at )?[$€£]\s?\d[\d,]*(?:\.\d\d)?(?:\s?(?:/|per|a)\s?(?:month|mo|year|yr|user|seat|week|hour|hr|page|visit))?", re.I)
DULL = re.compile(r"\b(?:about|contact|home|news|blog|faq|questions|reviews?|testimonials?|menu|cookie|privacy|follow|newsletter|why|team|hours|location|welcome|call)\b", re.I)
def page(u):
    """-> (the page, "") or (None, why it could not be read)"""
    try: r = web.read(u)
    except Refused as e: return None, str(e).rstrip(".")
    return (r, "") if r["ok"] else (None, f"{web.host(u)} answers with an error ({r['status']})")
def packages(r):
    """[(name, stated price or "", what is in it)]: a heading with a price, or with "price on request", under it"""
    out = []
    for h, b in r["parts"]:
        p = MONEY.search(b[:500]) or MONEY.search(h); q = ASK.search(b[:500])
        if (p or q) and h and len(h) < 80: out.append((re.sub(r"\W*" + re.escape(p[0]) + r"\W*", " ", h).strip() if p and p[0] in h else h, p[0].strip() if p else "", cut(re.sub(r"\s+", " ", b[:500].replace(p[0] if p else "\0", " ")).strip(), 120)))
    return out


@tool("business_research", "What a company says it offers on its own site, each point with its page; a similar name is kept apart", RS, "write", {"name": T, "url": T}, need=["name", "url"], hear=[rf"(?:research|look up|look into|check out) (?:the )?(?:company|business|firm|agency|shop) (?P<name>.+?),? (?:at|on|with the (?:site|domain|website)) (?P<url>{SITE})"])
def business_research(ctx, name, url):
    u = web.url_of(url); r, why = page(u)
    if not r: raise Refused(f"I could not read their site: {why}. So I know nothing about {name} yet.", "not_ready")
    own = r["site"] or max(re.split(r"\s+[|–—:-]\s+", r["title"]), key=lambda x: (len(set(who(x)) & set(who(name))), -len(x))) or web.host(u); a, b = who(name), who(own); same = a == b; near = bool(set(a) & set(b)); P = [("home page", u, r)]
    for h, t in r["links"]:
        if len(P) < 4 and re.search(r"\b(?:services?|products?|pricing|prices|what we do|solutions|about)\b", t, re.I) and web.host(h) == web.host(u) and h.split("#")[0].rstrip("/") not in [x[1].rstrip("/") for x in P]:
            if (q := page(h.split("#")[0])[0]): P.append((t.lower(), h.split("#")[0], q))
    offers, prices = [], []
    for where, link, q in P:
        L = [h for h, _ in q["parts"] if 3 < len(h) < 70 and not DULL.search(h)]; offers += [(h, where, link) for h in L[0 if where != "home page" else 1:] if flat(h) not in {flat(x[0]) for x in offers} and set(who(h)) != set(b)]; prices += [(n, p, link) for n, p, _ in packages(q) if p]
    alike = [c for c in store.find("company", scope="real", limit=2000) + store.find("contact", scope="real", limit=2000) if (n := c.get("company") or c.get("name") or "") and set(who(n)) & set(a) and who(n) != b]; alike = list(dict.fromkeys(c.get("company") or c.get("name") for c in alike)); gap = [x for x, y in (("prices", prices), ("what it offers", offers)) if not y]
    text = f"# {own}\n\nSite: {u}, read {R.today()}\n\n{r['about']}\n\n## What it offers\n" + "\n".join(f"- {h} ([{w}]({l}))" for h, w, l in offers[:15]) + "\n\n## Stated prices\n" + ("\n".join(f"- {n}: {p} ({l})" for n, p, l in prices[:15]) or "- None on the pages I read"); d = store.put("brief", {"title": f"Company: {own}", "text": text, "type": "company", "url": u}, key=f"company:{web.host(u)}", by=ctx["agent"])
    return {"say": ("" if same else f"Careful, this site belongs to {own}, not to {name}." + (" The names are alike, but I do not treat them as one company. " if near else " ")) + f"{own}, {web.host(u)}" + (f": {cut(r['about'], 160).rstrip('.')}" if r["about"] else "") + ". " + (f"It offers {join([h for h, _, _ in offers[:6]])} (from its {join(list(dict.fromkeys(w for _, w, _ in offers[:6])))}). " if offers else "") + (f"Stated prices: {'; '.join(f'{n} {p}' for n, p, _ in prices[:4])}. " if prices else "") + (f"Not on the {n_(len(P), 'page')} I read: {join(gap)}." if gap else "") + (f" You also know {join(alike[:3])}: a different company with a similar name, nothing was mixed." if alike else ""),
        "brief": d["id"], "name": own, "same": same, "alike": alike, "offers": [{"what": h, "where": w, "url": l} for h, w, l in offers[:15]], "prices": [{"what": n, "price": p, "url": l} for n, p, l in prices], "pages": [l for _, l, _ in P], "text": text}


@tool("offers_compare", "Compare the packages and stated prices on several public pages; a price nobody names stays \"on request\"", RS, "write", {"sites": T}, need=["sites"], hear=[rf"compare (?:the |their |our competitors['’]? )?(?:service )?(?:packages|plans|offers|offerings|prices|pricing|services)(?: and (?:stated )?prices)? (?:of|on|at|from) {SITES}", rf"map (?:the |our )?competitor(?:s['’]?|['’]s)? offerings:? {SITES}"])
def offers_compare(ctx, sites):
    U = list(dict.fromkeys(web.url_of(x) for x in re.findall(SITE, sites, re.I)))[:6]
    if len(U) < 2: raise Refused("Which pages? Say at least two addresses.", "bad_input")
    out, bad = [], []
    for u in U:
        r, why = page(u)
        if not r: bad.append(why); continue
        L = packages(r); out.append({"name": r["site"] or r["title"] or web.host(u), "url": u, "read": R.today(), "packages": [{"name": n, "price": p, "with": w} for n, p, w in L], "ask": bool(ASK.search(r["text"])) and not L})
    if not out: raise Refused(f"I could not read any of them: {'; '.join(bad)}.", "not_ready")
    text = "| Company | Package | Stated price | What is in it |\n|---|---|---|---|\n" + "\n".join(f"| [{o['name']}]({o['url']}) | {p['name']} | {p['price'] or 'on request'} | {p['with'].replace('|', '/')} |" for o in out for p in o["packages"] or [{"name": "no package named", "price": "", "with": ""}]); b = store.put("brief", {"title": "Offers: " + ", ".join(o["name"] for o in out), "text": text, "type": "table"}, key="offers:" + ",".join(web.host(u) for u in U), by=ctx["agent"])
    ask = [f"{p['name']} at {o['name']}" for o in out for p in o["packages"] if not p["price"]] + [o["name"] for o in out if o["ask"]]
    return {"say": " ".join(f"{o['name']}: " + ("; ".join(f"{p['name']} {p['price'] or 'price on request'}" for p in o["packages"][:5]) if o["packages"] else "price on request" if o["ask"] else "no package and no price on that page") + "." for o in out) + (f" On request means they do not say it: {join(ask[:4])}. I do not guess and do not call them cheaper or dearer." if ask else "") + (f" Not read: {'; '.join(bad)}." if bad else "") + f" Read today; prices as each page writes them.", "sites": out, "on_request": ask, "brief": b["id"], "text": text}


@tool("buyer_requests", "Requests from buyers that are open now, with their day, pay and deadline; what has expired is left out", RS, "read", {"service": T, "market": T}, need=["service"], hear=[r"(?:find|show|list)(?: me)? (?:the |any )?(?:current|open|live|new|recent) (?:buyer|client|customer) (?:requests|needs|inquiries) (?:for|about) (?P<service>.+?)(?: (?:in|from|around|near) (?P<market>.+))?$"])
def buyer_requests(ctx, service, market=""):
    w, m, now = bag(service), bag(market), R.today(); txt = lambda o: " ".join(str(o.get(k) or "") for k in ("title", "text", "message")); L = [o for o in store.find("opportunity", scope="real", limit=3000) + store.find("inquiry", scope="real", limit=1000) if w & bag(txt(o))]
    dead = [o for o in L if o.get("status") in ("closed", "lost", "done") or o.get("deadline") and o["deadline"][:10] < now]; live = [o for o in L if o not in dead]; there = lambda o: bool(m & bag(f"{txt(o)} {o.get('place', '')} {o.get('town', '')}")) or bool(re.search(r"\b(?:remote|worldwide|anywhere)\b", txt(o), re.I)); other = [o for o in live if m and not there(o)]; live = [o for o in live if o not in other]
    since = lambda o: str(o.get("posted") or "")[:10] or dt.date.fromtimestamp(o["made"]).isoformat(); live.sort(key=since, reverse=True); terms = lambda o: ", ".join(x for x in (o.get("pay") or o.get("budget") and f"${o['budget']:,}" or "pay not written", f"until {day(iso(o['deadline']))}" if o.get("deadline") else "no deadline named", o.get("payer") or o.get("name") or "") if x)
    last = max((str(o.get("checked") or "")[:10] for o in store.find("opportunity", scope="real", limit=3000)), default=""); stale = last < (dt.date.today() - dt.timedelta(1)).isoformat()
    return {"say": (f"{n_(len(live), 'open request')} for {service}{' in ' + market if market else ''}: " + "; ".join(f"{day(iso(since(o)))}, {cut(o['title'], 80)} ({terms(o)})" for o in live[:5]) + "." if live else f"No open request for {service}{' in ' + market if market else ''} in what I have.") + (f" Left out, expired: {'; '.join(cut(o['title'], 60) + (' (until ' + day(iso(o['deadline'])) + ')' if o.get('deadline') else ' (closed)') for o in dead[:3])}." if dead else "") + (f" {n_(len(other), 'more')} without a word about {market}." if other else "") + ((f" The public sites were last read on {day(iso(last))}." if last else " The public sites were not read yet.") + " Say \"find paid work\" and I read them now." if stale else ""),
        "items": [{"id": o["id"], "kind": o["kind"], "title": o["title"], "day": since(o), "terms": terms(o), "link": o.get("link") or ""} for o in live], "expired": [o["id"] for o in dead], "elsewhere": [o["id"] for o in other], "checked": last}


PRE = re.compile(r"\b(?:preview|beta|alpha|rc ?\d*|release candidate|canary|nightly|insiders?|experimental|early access|planned|upcoming|coming soon|not yet released)\b", re.I)
MATTERS = ((r"\b(?:security|vulnerab\w*|cve-\d+)\b", 5), (r"\b(?:breaking|removed?|removes|no longer|drops?|dropped|must|required?|end of (?:life|support))\b", 4), (r"\b(?:deprecat\w+|renamed?|changed?|prices?|default)\b", 3), (r"\b(?:new|adds?|added|now|support(?:s|ed)?)\b", 2), (r"\bfix(?:es|ed)?\b", 1))
@tool("release_news", "What changed in a maker's release notes, with dates; previews are kept apart from real releases", RS, "read", {"url": T}, hear=[rf"what(?:'s| is| has| was)? (?:new|changed) in (?:the |these )?(?:release notes|change ?log|official updates)(?: (?:of|at|on|from) (?P<url>{SITE}))?", rf"(?:summari[sz]e|read|check|monitor) (?:these|the|those) (?:release notes|change ?log|official updates)(?: (?:of|at|on|from) (?P<url>{SITE}))?"])
def release_news(ctx, url=""):
    u = web.url_of(url) or next((s["url"] for s in R.talked(("source",)) + store.find("source", scope="real", limit=300) if re.search(r"release|change ?log|what.?s new|updates", f"{s['title']} {s.get('url')}", re.I)), "")
    if not u: raise Refused("Which release notes? Say their address.", "bad_input")
    r, why = page(u)
    if not r: raise Refused(f"I could not read the release notes: {why}. So I report nothing as new.", "not_ready")
    E = []
    for h, b in r["parts"]:
        d = web.day(h) or web.day(b[:160])
        if not d and not re.search(r"\bv?\d+\.\d+", h): continue
        L = sorted(((max((n for rx, n in MATTERS if re.search(rx, s, re.I)), default=0), s) for s in sentences(re.sub(web.DATE, " ", b)) if not web.day(s[:24])), key=lambda x: -x[0]); E.append({"name": h, "day": d, "preview": bool(PRE.search(f"{h} {b[:200]}")), "changes": [cut(s, 140) for n, s in L if n][:4]})
    real, pre = [e for e in E if not e["preview"]], [e for e in E if e["preview"]]; when_ = lambda e: f"{e['name']}{', ' + day(iso(e['day'])) if e['day'] and e['day'] not in e['name'] else '' if e['day'] else ', no date given'}"
    if not E: raise Refused(f"I see no versions or dates on {r['title'] or u}.", "not_ready")
    return {"say": (f"{r['title'] or web.host(u)}: " + " ".join(f"{when_(e)}: {' '.join(c.rstrip('.') + '.' for c in e['changes'][:3]) or 'nothing that changes your work.'}" for e in real[:3]) if real else "No finished release on that page.") + (f" Not released, only announced as a preview: {join([when_(e) for e in pre[:3]])}. Do not plan on it yet." if pre else ""), "releases": real, "previews": pre, "url": u}


@tool("software_fit", "Rank the software we noted by what we need and may spend, each price looked up on its own page now; a price for another country is not compared", RS, "read", {"needs": T, "budget": {"type": "number"}}, need=["needs"],
    hear=[r"(?:compare|rank) (?:the |our )?(?:software|tools?|apps?)(?: options| choices)?(?: for [\w ]+?)? (?:with|that (?:have|has|can do|offer)|having) (?P<needs>.+?)(?: (?:under|below|for (?:less than|at most|up to)|within|up to) \$?(?P<budget>[\d,.]*\d)(?: dollars)?(?: (?:a|per) month)?)?$", r"(?:which|what) (?:software|tool|app) has (?P<needs>.+?) (?:under|below|for less than|within) \$?(?P<budget>[\d,.]*\d)(?: dollars)?(?: (?:a|per) month)?$"])
def software_fit(ctx, needs, budget=0):
    N, (u, _), home = [R.norm(x) for x in re.split(r",| and ", needs) if x.strip()], R.usage(), store.meta("income_country") or "United States"; good, out = [], []
    for o in R.options():
        c, miss, why = R.cost(o, u), [f for f in N if o["features"].get(f) is not True], ""; r, no = page(o["url"]) if o["url"] else (None, "no page is noted"); state = f"not verified today ({no}), noted on {day(iso(o['checked']))}"
        if r:
            P = [float(x) for x in (re.sub(r"[^\d.]", "", m[1]) for m in re.finditer(r"[$€£]\s?(\d[\d,]*(?:\.\d\d)?)", " ".join([*(b for _, b in r["parts"]), r["text"]]))) if x]; land = R.region(f"{r['title']} {r['text'][:6000]}"); far = land if land and land != home and "$" not in " ".join(r["prices"]) or land and land != home and re.search(rf"prices? (?:shown |are |is )?(?:for|in) (?:the )?{land}", r["text"], re.I) else ""
            state = f"the page shows the price for the {land}, not for the {home}".replace("the Canada", "Canada").replace("the Australia", "Australia").replace("the India", "India") if far else f"checked today on {web.host(o['url'])}" if o["price"] in P else f"the page no longer shows ${o['price']:g}" if o["price"] is not None and P else "the page names no price"
            why = state if not state.startswith("checked") else ""
        if miss: only = [o["features"][f] for f in miss if o["features"].get(f)]; why = f"no {' and no '.join(miss)}" + (f" (only on {only[0]})" if only else "")
        elif c is None: why = why or "its price is not known"
        elif budget and c > budget and not why: why = f"${c:,.2f} a month is over ${budget:,.0f}"
        (out if why or not r else good).append({"id": o["id"], "kind": "option", "title": o["title"], "month": c, "state": state, "why": why or state, "url": o["url"]})
    good.sort(key=lambda x: x["month"])
    return {"say": (f"{good[0]['title']} fits best. " if good else "None fits everything with a price I could verify today. ") + " ".join(f"{i}. {g['title']}, ${g['month']:,.2f} a month, {g['state']}." for i, g in enumerate(good, 1)) + (" Not in the ranking: " + "; ".join(f"{x['title']}, {x['why']}" for x in out) + "." if out else ""), "items": good, "out": out, "needs": N}


# ------------------------------------------------------------------ a failed build, a change in the code
def _miss(m): x = m[1] or m[2] or m[3]; return (f"the file {x} is not where the code looks for it", f"look if {x} exists, capital letters too") if x[0] in "./" else (f"the package {x} is not installed", f"look for {x} in package.json or requirements.txt, install, build again")
CAUSES = [(re.compile(rx, re.I if f else 0), g) for rx, f, g in (
    (r"Cannot find module '([^']+)'|Can't resolve '([^']+)'|No module named '?([\w.]+)", 0, _miss),
    (r"(?:ENOENT[^'\"]{0,80}|No such file or directory:? ?)['\"]([^'\"]+)['\"]", 0, lambda m: (f"the file {m[1]} is missing", f"look if {m[1]} exists in the folder the build runs in")),
    (r"([\w./-]+\.\w+)[(:](\d+)[,:]?\d*\)?:? ?-? ?(?:error|SyntaxError)", 0, lambda m: (f"{m[1]} has a fault on line {m[2]}", f"open {m[1]} at line {m[2]}; one fault there can cause many messages below it")),
    (r"(SyntaxError|Unexpected token|IndentationError|TabError)[^\n]{0,80}", 0, lambda m: ("a line cannot be read as code", "look at the line named just above the message, often a missing bracket or quote")),
    (r"EADDRINUSE[^\d]{0,40}(\d{2,5})|address already in use", 1, lambda m: (f"port {m[1] or ''} is taken by something that already runs".replace("  ", " "), "close the other copy, then start again")),
    (r"ERESOLVE|peer dep\w*|version (?:conflict|solving failed)|incompatible with", 1, lambda m: ("two packages want different versions of a third one", "read which two are named right after this line")),
    (r"heap out of memory|exit(?:ed)?(?: with)? code 137|out of memory", 1, lambda m: ("the computer ran out of memory", "build again with nothing else open and watch the memory")),
    (r"([\w-]+): (?:command )?not found|'([\w-]+)' is not recognized", 0, lambda m: (f"the program {m[1] or m[2]} is not installed here", f"ask the computer for the version of {m[1] or m[2]}")),
    (r"EACCES|permission denied", 1, lambda m: ("it may not write or open a file", "look which file is named and who owns it")),
    (r"ECONNREFUSED|ENOTFOUND|could not connect|connection refused|ETIMEDOUT|network (?:error|timeout)", 1, lambda m: ("something it needs from the network did not answer", "open the named address yourself, then build again")),
    (r"\b([A-Z][A-Z0-9]*_[A-Z0-9_]+)\b[^\n.]{0,30}(?:is not (?:set|defined)|is missing|is required|undefined)", 0, lambda m: (f"the setting {m[1]} is missing", f"look if {m[1]} is set where the build runs (its name only, never its value)")),
    (r"\b(\w+(?:Error|Exception)): ([^\n]{3,120}?)(?=\s+(?:at|File|npm|error)\b|$|\n)", 0, lambda m: (f"{m[1]}: {m[2].strip()}", "run only the step that stops there, with the same input")))]
FRAME = re.compile(r"File \"([^\"]+)\", line (\d+)|\bat (?:[\w.<> ]+ )?\(?((?:/|\w:\\|\./|\w[\w/-]*/)?[\w./\\-]+\.\w{1,4}):(\d+)")
def build_log(q=""):
    """what he pasted, else the newest log in the folders he approved, else the last test run that failed -> (text, where it is from)"""
    if q.strip(): return q, "what you gave me"
    L = [p for r in M.roots() if r.is_dir() for g in ("*", "*/*", "*/*/*") for p in r.glob(g) if p.suffix.lower() in (".log", ".txt", ".out") and re.search(r"log|build|error|trace|output", p.name, re.I) and p.is_file() and not p.is_symlink() and not M.hidden(p, r) and p.stat().st_size < 5_000_000]
    if L: p = max(L, key=lambda p: p.stat().st_mtime); return M.inside(str(p)).read_text("utf-8", "replace")[-60000:], p.name
    c = next((c for r in store.find("checkrun", limit=5) for c in r["checks"] if not c["passed"]), None)
    if c: return c["tail"], "the last test run"
    raise Refused("I see no log. Paste the error, or put the log file into a folder you approved.", "not_ready")
@tool("error_causes", "Why a build or a run failed: the likely causes in order, each with the line it comes from and one check that proves it", DEV, "read", {"log": LONG}, hear=[r"why did (?:this|the|that|my|our|last) (?:\w+ )?(?:build|deploy|install|script|test run|run) (?:fail|break|crash|stop)(?:[:,.]? (?P<log>.+))?$", r"(?:investigate|explain|read|look at) (?:this|the|that) (?:error log|error|build error|failed build|build log|log|stack ?trace|traceback)(?:[:,.]? (?P<log>.+))?$"])
def error_causes(ctx, log=""):
    t, src = build_log(log); t = store.clean(t); L, seen = [], set(); line = lambda m: cut(re.sub(r"\s+", " ", t[max(t.rfind("\n", 0, m.start()) + 1, m.start() - 60):m.end() + 60].split("\n")[0]), 160)
    for k, (rx, g) in enumerate(CAUSES):
        for m in list(rx.finditer(t))[:3]:
            if re.search(r"\b(?:warn(?:ing)?|deprecated)\b", t[t.rfind("\n", 0, m.start()) + 1:m.start()], re.I): continue
            what, check = g(m); near = next((x for x in L if abs(x["at_"] - m.start()) < 40), None)
            if what not in seen and not near: seen.add(what); L.append({"cause": what, "check": check, "line": line(m), "at_": m.start(), "sure": k < len(CAUSES) - 1})
    L.sort(key=lambda x: (not x["sure"], x["at_"])); F = [(m[1] or m[3], m[2] or m[4]) for m in FRAME.finditer(t)]; mine = [x for x in F if not re.search(r"node_modules|site-packages|node:|/lib/python|internal/", x[0])]; py = "Traceback (most recent call last)" in t; last = (mine or F or [None])[-1 if py else 0]
    tail = t[t.rfind("File \""):] if py else t; whole = bool(re.search(r"\b\w*(?:Error|Exception|Exit|Interrupt)\b", tail if py else t[:t.find(" at ")] if F else t)) and not re.search(r"(?:\.\.\.|…|\[truncated\]|more lines)\s*$", t); cut_ = bool(F or py) and not whole; where = f"{pathlib.PurePath(last[0]).name} line {last[1]}" if last else ""
    if not L and not where: return {"say": f"I read {src} and see no error I know in it. " + "Its last line is: \"" + cut(t.strip().split("\n")[-1], 160) + "\" Send me what comes before it.", "causes": [], "complete": True, "where": ""}
    [x.pop("at_") for x in L]
    return {"say": (f"The trace is cut off, so the error itself is missing: what follows is a guess, not a cause. " if cut_ else "") + (f"It stopped in {where}. " if where else "") + (f"{n_(len(L), 'possible cause')}, the likeliest first. " + " ".join(f"{i}. {x['cause'][0].upper() + x['cause'][1:]}. To prove it: {x['check']}." for i, x in enumerate(L[:3], 1)) if L else "") + (" Run it once more, keep everything it prints from the first line to the last, and show me that." if cut_ else " Later messages often come only from the first." if len(L) > 1 else ""), "causes": L, "complete": not cut_, "where": where, "log": src}


MADE = re.compile(r"(?:^|/)(?:package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Cargo\.lock|dist/.*|build/.*|vendor/.*|.*\.min\.(?:js|css)|.*\.map|.*\.snap|.*_pb2\.py|.*[._]generated?\..*)$")
GUARD = re.compile(r"^\s*(?:}? ?else )?(?:if\b.*|assert\b.*|raise\b.*|throw\b.*|except\b.*|}? ?catch\b.*|try\b.*|.*\b(?:validate|escape|sanitize|require_?\w*)\(.*)$")
def pieces(d):
    """a diff -> {file: {"add": [(line, text)], "del": [text]}}"""
    out, f, n = {}, None, 0
    for l in d.split("\n"):
        if l.startswith("diff --git "): f = out.setdefault(l.split(" b/")[-1], {"add": [], "del": []})
        elif m := re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", l): n = int(m[1])
        elif f is None or l[:4] in ("+++ ", "--- "): f = f if f is not None else out.setdefault(l[4:].removeprefix("b/"), {"add": [], "del": []}) if l.startswith("+++ ") else None
        elif l[:1] == "+": f["add"].append((n, l[1:])); n += 1
        elif l[:1] == "-": f["del"].append(l[1:])
        elif l[:1] == " ": n += 1
    return out
@tool("diff_review", "Look through a change in the code: what it may break, which checks are missing, what was asked but is not in it; generated files do not hide the real lines", DEV, "read", {"needs": T, "project": T, "diff": LONG}, ready=K.ready, hear=[r"review (?:this|the|that|my|our) (?:code )?(?:change|changes|diff|patch)(?: (?:in|of) (?P<project>.+?))?(?:,? (?:against|for|with|it should)[: ]+(?P<needs>.+))?$"])
def diff_review(ctx, needs="", project="", diff=""):
    f, src = None, "the change you gave me"
    if not diff:
        p, f = K.cur(project); t = K.trial(p)
        if t and K.touched(t): diff, f, src = K.diff(t), K.path(t), f"the trial copy of {p['title']}"
        elif d := K.git(f, "diff", "--no-ext-diff", "--no-textconv", "HEAD", ok=False): diff, src = d, f"your open changes in {p['title']}"
        else: diff, src = K.git(f, "show", "--no-ext-diff", "--no-textconv", "--format=", "HEAD", ok=False), f"the last commit of {p['title']}"
        needs = needs or " ; ".join((b or {}).get("done") or [] if isinstance((b := next(iter(store.find("doc", limit=1, form="feature brief", project=p["id"])), None)) and b.get("done"), list) else [])
    P = pieces(diff); size = lambda x: len(P[x]["add"]) + len(P[x]["del"]); made = [x for x in P if MADE.search(x) or re.search(r"@generated|do not edit|generated by", " ".join(l for _, l in P[x]["add"][:5]), re.I)]; hand = [x for x in P if x not in made]; bad, miss = [], []
    if not P: raise Refused(f"There is no change to look at in {src}.", "not_ready")
    code = {x: K.body(f, x) for x in K.files(f, K.LANG)} if f else {}; tests = " ".join(t for x, t in code.items() if K.istest(x)) + " ".join(l for x in hand if K.istest(x) for _, l in P[x]["add"])
    for x in hand:
        A, D_ = "\n".join(l for _, l in P[x]["add"]), "\n".join(P[x]["del"]); new, old = dict(K.names(A)), dict(K.names(D_)); left = {re.sub(r"\s", "", l) for l in A.split("\n")}
        for n in old:
            if n in new: 
                a, b = (re.search(rf"\b{n}\s*\(([^)]*)\)", t) for t in (D_, A))
                if a and b and flat(a[1]) != flat(b[1]): use = [y for y, t in code.items() if y != x and re.search(rf"\b{n}\s*\(", t)]; bad.append((x, f"{n} takes other values now ({a[1] or 'nothing'} before, {b[1] or 'nothing'} now)" + (f"; {join(use[:3])} still {'calls' if len(use) == 1 else 'call'} it" if use else "")))
            else:
                if K.istest(x): bad.append((x, f"the test {n} is gone")); continue
                use = [f"{y}:{t[:m.start()].count(chr(10)) + 1}" for y, t in code.items() if (m := re.search(rf"\b{n}\s*\(", t))]; bad.append((x, f"{n} is gone" + (f" but {join(use[:3])} still {'calls' if len(use) == 1 else 'call'} it" if use else "")))
        if not K.istest(x): bad += [(x, f"a check was taken out: \"{l.strip()[:90]}\"") for l in P[x]["del"] if GUARD.match(l) and re.sub(r"\s", "", l) not in left][:3]
        for n, l in P[x]["add"]:
            if re.search(r"(?:api[_-]?key|secret|token|password)\w*\s*[:=]\s*['\"][^'\"]{8,}['\"]|\b(?:sk|ghp|pk)[-_][A-Za-z0-9_-]{16,}", l, re.I): bad.insert(0, (f"{x}:{n}", "a key or password stands in the code (I do not repeat it)"))
            elif re.search(r"^\s*except(?: Exception)?:\s*(?:pass)?\s*$|catch\s*(?:\([^)]*\))?\s*{\s*}", l): bad.append((f"{x}:{n}", "errors are swallowed without a word"))
            elif re.search(r"\bdebugger\b|\bbreakpoint\(\)|console\.log\(", l): bad.append((f"{x}:{n}", "a debugging line was left in"))
        if pathlib.PurePath(x).suffix in K.LANG and not K.istest(x): miss += [f"{n} in {x}" for n in new if n not in old and not re.search(rf"\b{n}\b", tests)]
    all_ = bag(" ".join(l for x in hand for _, l in P[x]["add"]).replace("_", " ") + " " + " ".join(hand)); asked = [q.strip() for q in re.split(r"[;,]| and ", needs) if len(bag(q)) > 0]; open_ = [q for q in asked if len(bag(q) & all_) < max(1, len(bag(q)) / 2)]; big = sum(map(size, made)); tot = sum(map(size, P))
    return {"say": f"I looked at {src}: {n_(len(hand), 'file')} written by hand, {n_(tot - big, 'line')}." + (f" {join(made[:3])} {'is' if len(made) == 1 else 'are'} generated ({big:,} of {tot:,} lines), so I judged only the rest." if made else "") + (" May break: " + "; ".join(f"{x}: {w}" for x, w in bad[:5]) + "." if bad else " I see nothing that breaks by reading it.") + (f" No test touches {join(miss[:4])}." if miss else "") + (f" Asked for, but not in the change: {join(open_)}." if open_ else " Everything asked for has lines in it." if asked else "") + " I only read it; running the tests is the proof.", "problems": [{"where": x, "what": w} for x, w in bad], "untested": miss, "missing": open_, "generated": made, "hand": hand, "lines": tot - big}


# ------------------------------------------------------------------ a chart, a table
@tool("chart_explain", "Explain the chart that is open with the values behind it; an axis that does not start at zero is said", DT, "read", {"axis": {"type": "number"}}, hear=[r"explain (?:the|this|that|our|my) (?:chart|graph|bars)(?: of .+?)?,? (?:where |whose |if |when |with |but )?(?:the |its |an )?(?:\w+ )?axis (?:starts|starting|begins|that starts|cut) (?:at|from) \$?(?P<axis>[\d,.]*\d)", r"what does (?:our|the|my) (?:money|sales|open|last) chart (?:show|say|tell)(?: (?:me|us))?"])
def chart_explain(ctx, axis=0):
    c = store.meta("last_chart")
    if not c or not c["bars"]: raise Refused("There is no chart open. Say: show the money by month.", "not_ready")
    B = c["bars"]; hi, lo = max(B, key=lambda b: b["sum"]), min(B, key=lambda b: b["sum"]); time_ = all(re.match(r"20\d\d-\d\d", b["label"]) for b in B); usd = D.usd; say = [f"{c['title']}, from {c['from']}. {n_(len(B), 'bar')}: " + "; ".join(f"{b['label']} {usd(b['sum'])} ({n_(len(b['rows']), 'row')})" for b in B[:8]) + "."]
    if len(B) > 1:
        say.append(f"Highest is {hi['label']}, lowest {lo['label']}, {usd(hi['sum'] - lo['sum'])} apart.")
        if time_: a, b = B[0], B[-1]; j = max(zip(B, B[1:]), key=lambda x: abs(x[1]["sum"] - x[0]["sum"])); say.append((f"From {a['label']} to {b['label']} it went {'up' if b['sum'] > a['sum'] else 'down' if b['sum'] < a['sum'] else 'nowhere, both are the same'}" + (f" by {usd(abs(b['sum'] - a['sum']))}" + (f" ({abs(b['sum'] / a['sum'] - 1) * 100:.0f}%)" if a["sum"] else "") if b["sum"] != a["sum"] else "")) + f"; the biggest step is {j[0]['label']} to {j[1]['label']}, {usd(j[1]['sum'] - j[0]['sum'])}." + (" Two months are no trend." if len(B) == 2 else ""))
    look = None
    if axis and len(B) > 1 and lo["sum"] > 0: real = hi["sum"] / lo["sum"]; look = (hi["sum"] - axis) / (lo["sum"] - axis) if lo["sum"] > axis else None; say.append(f"Careful with the picture: its axis starts at {usd(axis)}, not at zero. " + (f"{hi['label']} looks {look:.1f} times as high as {lo['label']}; really it is {real:.1f} times." if look else f"{lo['label']} seems to be nothing; really it is {usd(lo['sum'])}."))
    return {"say": " ".join(say), "bars": B, "looks": look and round(look, 2), "really": round(hi["sum"] / lo["sum"], 2) if lo["sum"] else None}


@tool("table_audit", "Check an export: months without rows, empty cells, real doubles; the same payment every month is no double", DT, "read", {"what": T}, hear=[r"audit (?:the|this|that|my|our|these) (?P<what>(?:[\w-]+ )?(?:data ?set|export|table|file|sheet|spreadsheet|data|records))"])
def table_audit(ctx, what=""):
    t = D.table(what); L = D.rows(t); usd = D.usd; g, pay = collections.defaultdict(list), collections.defaultdict(list); ids = any(r.get("id") or r.get("invoice") for r in L); num = lambda r: (r.get("source") or "", r.get("id") or r.get("invoice")) if r.get("id") or r.get("invoice") else None
    for r in L: g[num(r) or tuple(flat(v) for v in r["raw"].values())].append(r); pay[(flat(r.get("client")), r.get("amount"))].append(r)
    two = [v for v in g.values() if len(v) > 1]; extra = {r["n"] for v in two for r in v[1:]}; again = [v for (c, a), v in pay.items() if c and a and len({r["n"] for r in v} - extra) > 1]; again = [[r for r in v if r["n"] not in extra] for v in again]; sameday = [v for v in again if len({r.get("date") for r in v}) < len(v)]; again = [v for v in again if v not in sameday]
    M_ = sorted({r["date"].isoformat()[:7] for r in L if r.get("date")}); span = []
    if M_:
        y, m = map(int, M_[0].split("-"))
        while f"{y}-{m:02d}" <= M_[-1]: span.append(f"{y}-{m:02d}"); y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    holes = [x for x in span if x not in M_]; empty = [(c["name"], [r["n"] for r in L if not str(r["raw"].get(c["name"], "")).strip()]) for c in t["cols"]]; empty = [(c, r) for c, r in empty if r]; late = [(v[0]["client"], [x for x in span if x not in {r["date"].isoformat()[:7] for r in v if r.get("date")}]) for v in again if len(v) > 2]; late = [(c, x) for c, x in late if x and x != holes]; tot = sum(r["amount"] for r in L if r.get("amount") is not None); less = sum(r["amount"] for r in L if r["n"] in extra and r.get("amount") is not None); nm = lambda x: M_ and D.M.mname(x)
    return {"say": f"{t['title']}, {n_(len(L), 'row')}, {M_[0]} to {M_[-1]}. " .replace("  ", " ") * bool(M_) + (f"Without a single row: {join([nm(x) for x in holes[:6]])}. " if holes else "No month is empty. " if M_ else "") + "".join(f"{c} is missing in {n_(len(set(x) - set(holes)), 'month')}: {join([nm(y) for y in x if y not in holes][:3])}. " for c, x in late[:2] if set(x) - set(holes)) + (f"{n_(len(two), 'row')} there twice: " + "; ".join(f"rows {join([str(r['n']) for r in v])}, {v[0].get('client') or 'no name'}, {usd(v[0].get('amount') or 0)}" for v in two[:4]) + f". Counted once, the total is {usd(tot - less)} instead of {usd(tot)}. " if two else "No row is there twice. ") + "".join(f"{v[0]['client']} paid {usd(v[0]['amount'])} {len(v)} times on different days{', each with its own number' if ids else ''}: a repeated payment, not a double. " for v in again[:3]) + "".join(f"{v[0]['client']} paid {usd(v[0]['amount'])} {len(v)} times on one day with different numbers: look at it, I did not take it out. " for v in sameday[:2]) + (f"Empty cells: {'; '.join(f'{c} in rows ' + ', '.join(map(str, r[:5])) for c, r in empty[:3])}. " if empty else "") + "Nothing was changed.",
        "doubles": [[r["n"] for r in v] for v in two], "repeated": [[r["n"] for r in v] for v in again], "ask_": [[r["n"] for r in v] for v in sameday], "empty_months": holes, "total": round(tot, 2), "clean_total": round(tot - less, 2), "table": t["id"]}
