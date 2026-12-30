"""Facts about the world without any AI and without a key: Wikipedia for who, what, where, when and how big, the European Central Bank's rates, a dictionary. All of them let a phone's page read them too.
The question itself is all that leaves, never one with something of his in it. What a page says is quoted with its name and link: found, not thought up, and "I found no clear answer" is an answer."""
import datetime as dt, html, json, re, time, urllib.parse
from . import store, web
from .tools import Refused, tool
RS, T, N = "Research", {"type": "string"}, {"type": "number"}
WIKI, RATES, WORDS = "https://en.wikipedia.org/w/api.php?", "https://api.frankfurter.dev/v1/", "https://api.dictionaryapi.dev/api/v2/entries/en/"
SMALL = set("a an the of in on at to for from by with and or is are was were be been do does did has have had can could will would should it its that this these those there what whats who whom whose which when where why how many much long far tall high old big deep fast wide heavy large please tell me about know exactly ever get got than people someone something mean means called name you your jarvis explain describe word".split())
KIN = {"win": "won winner champion victory defeated beat", "won": "winner champion victory defeated beat", "invent": "invented inventor patent patenting patented", "tall": "height elevation", "high": "height elevation highest", "height": "elevation", "die": "died death", "born": "birth", "write": "written wrote author novel", "wrote": "written author novel", "paint": "painted painter painting", "discover": "discovered discovery", "found": "founded founder", "start": "began started outbreak", "end": "ended surrender until", "big": "area size", "large": "area size", "old": "born age", "far": "distance", "deep": "depth deepest", "fast": "speed", "heavy": "mass weight", "live": "population", "cost": "price"}
MON = "January|February|March|April|May|June|July|August|September|October|November|December"
SORT = [(r"^how (?:tall|high|deep|long|wide|big)\b", r"\d[\d,.]* ?(?:m|km|cm|ft|feet|metres|meters|miles|mi|kilometres|kilometers|sq|square)\b"), (r"^how far\b", r"\d[\d,.]* ?(?:km|miles|mi|kilometres|kilometers|light)"), (r"^how (?:many|much)\b|\bpopulation\b", r"\d[\d,.]*(?: (?:million|billion|thousand))?"), (r"^how fast\b", r"\d[\d,.]* ?(?:km/h|mph|m/s|knots)"), (r"^(?:when|what year|which year)\b|^how old\b", rf"\b(?:{MON})\b|\b1\d{{3}}\b|\b20\d\d\b"), (r"^who\b", r"[A-Z][\w'’.-]+ (?:[A-Z][\w'’.-]+)")]


def get(u):
    """one public address read once -> its JSON; None = it has nothing on that. Replaced in tests"""
    if store.meta("offline"): raise Refused("You are working offline, so I look nothing up. Say go online again.", "stopped")
    r = web.get(u, 15)                                                     # the one way out to the internet (core/web.py), also on the phone
    if r["status"] == 404: return None
    if r["status"] >= 400: raise Refused(f"{web.called(u)} " + ("asks me to wait a moment. Try again in a minute." if r["status"] == 429 else f"did not answer ({r['status']})."), "no_connection")
    try: return json.loads(r["body"])
    except ValueError: raise Refused(f"{web.called(u)} sent something I cannot read. Try again in a minute.", "no_connection") from None
stem = lambda w: re.sub(r"(?:ing|ed|es|s|'s|’s)$", "", w.lower()) if len(w) > 4 else w.lower()
words = lambda s: [w for w in re.findall(r"[^\W_][\w'’-]*", s) if w.lower() not in SMALL]


def sentences(t):
    """a text in sentences; "U.S. 1", "Dr. Bell", "8,848.86 m" and initials are not an end"""
    t = re.sub(r"\s+", " ", re.sub(r"\((?:[^()]*?(?:pronounced|listen|lit\.|[ˈˌəɪʊ]|; )[^()]*)\)", lambda m: m[0] if re.search(r"\b(?:born|1\d{3}|20\d\d)\b", m[0]) else "", t)).replace(" ,", ","); out, a = [], 0
    for m in re.finditer(r"[.!?][\"”’)]* (?=[\"“(]?[A-Z0-9])", t):
        if re.search(r"(?:\b(?:[A-Z]|St|Dr|Mr|Mrs|Ms|Jr|Sr|vs|No|Mt|Ft|c|ca|approx|e\.g|i\.e)|\.[A-Z])$", t[a:m.start()]): continue
        out.append(t[a:m.end()].strip()); a = m.end()
    return [s for s in out + [t[a:].strip()] if len(s) > 12]


def pages(query, n=4):
    """what Wikipedia finds, best first: [{title, url, text = its opening}]"""
    d = get(WIKI + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "origin": "*", "redirects": 1, "generator": "search", "gsrsearch": query[:280], "gsrlimit": n, "prop": "extracts|info", "exintro": 1, "explaintext": 1, "exlimit": n, "inprop": "url"})) or {}
    return [{"title": p["title"], "url": p.get("fullurl") or "https://en.wikipedia.org/?curid=" + str(p.get("pageid")), "text": p.get("extract") or ""} for p in sorted((d.get("query") or {}).get("pages") or [], key=lambda p: p.get("index", 99)) if not re.search(r"\bmay (?:also )?refer to\b", (p.get("extract") or "")[:200])]
def whole(title):
    """one page from top to bottom, for what its opening does not say"""
    P = ((get(WIKI + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "origin": "*", "redirects": 1, "titles": title, "prop": "extracts", "explaintext": 1})) or {}).get("query") or {}).get("pages") or [{}]
    return re.sub(r"\n=+ [^=\n]+ =+\n", "\n", re.split(r"\n== (?:See also|References|Notes|External links|Further reading|Bibliography) ==", (P[0].get("extract") or "")[:200000])[0])


def best(q, P):
    """(score, sentence, page) of the sentence that answers the question best. It has to name what was asked about, and to hold what the question wants (a height, a year, a name)"""
    W = list(dict.fromkeys(words(q))); names = {stem(w) for w in W}; ask = next((stem(w) for w in re.findall(r"\w+", q.lower()) if stem(w) in KIN or w in KIN), ""); kin = {stem(x) for k in {ask, *names} for x in KIN.get(k, "").split()}; want = next((b for a, b in SORT if re.search(a, q, re.I)), ""); top = (0, "", None); is_ = W and re.compile(rf"\b(?:is|was|are|were|as) (?:the|a|an|one of the)\b[^.;]{{0,40}}\b{re.escape(stem(W[0]))}", re.I)
    for i, p in enumerate(P):
        title = {stem(w) for w in words(p["title"])}; hit = len(names & title) / max(1, len(names)) if title <= names else 0          # a page about something narrower ("Capital punishment in Peru") is not the page on it
        for j, s in enumerate(sentences(p["text"])[:400]):
            S = {stem(w) for w in re.findall(r"[^\W_][\w'’-]*", s)}; told = names & (S | title)
            if len(told) < max(1, round(len(names) * .6)) and not (hit >= .5): continue
            x = 3 * len(told) / max(1, len(names)) + 2.5 * hit + (1.6 if kin & S else 0) - .55 * i - min(j, 12) * .06 - (len(s) > 420) * .5 + (1.5 if len(names) > 1 and is_.search(s) else 0) + (1.2 if not j and hit == 1 else 0)
            if want: x += 2.2 if re.search(want, s) else -1.5
            if x > top[0]: top = (x, s, p)
    return top


def plain(q):
    """a question about the world, answered from Wikipedia -> {say, sources, ...} or None when it is not one, or holds something of his"""
    q = re.sub(r"\s+", " ", q).strip(" ?!.")
    if len(q.split()) < 6 and re.match(r"(?:(?:what|who|when|where|which|why|how(?: \w+)?)(?:'s|’s)? ?)?(?:is|are|was|were|did|does|do|has|have|will|can)? ?(?:it|that|this|they|those|these|he|she|you|your)\b", q, re.I): return None          # "is it used up?" is about the talk, not about the world
    if re.match(r"how(?:'s|’s| is| are) (?!.*\b(?:\w+ed|made|built|born|grown|known|sent|done|drawn|written|kept|told|different|related|similar|possible)\b)|what(?:'s|’s| is| are) .+ (?:doing|up to)(?: \w+)?$", q, re.I): return None          # "how is the market" is about now, never about a page called To Market, To Market
    if re.search(r"\b(?:my|mine|our|ours|me|we|us|i|i'm)\b", re.sub(r"\b(?:tell|give|show|teach) me\b", "", q), re.I) or len(q) > 200 or not re.match(r"(?:please |jarvis,? |hey )*(?:who|what|when|where|which|how (?:tall|high|deep|long|wide|big|far|many|much|fast|old|heavy|large|do|does|did|is|are|was)|why|tell me|give me|explain|describe|define|is|are|was|were|did|does|do)\b", q, re.I): return None
    q = re.sub(r"^(?:please |jarvis,? |hey )+", "", q, flags=re.I); W = words(q)
    if not W: return None
    P = pages(" ".join(W if re.match(r"how|when|what year|is|are|was|were|did|does|do", q, re.I) else [w for w in re.findall(r"[\w'’-]+", re.sub(r"^(?:who|what|where|which|why)(?:'s|’s| is| are| was| were)? |^(?:tell|give) me (?:about )?|^(?:explain|describe|define) ", "", q, flags=re.I)) if w.lower() not in ("the", "a", "an")] or W))
    if not P: return {"say": f"I found nothing about that on Wikipedia: {q[:80]}.", "sources": [], "found": False}
    x, s, p = best(q, P); want = next((b for a, b in SORT if re.search(a, q, re.I)), "")
    if p is None or want and not re.search(want, s):                                 # the opening does not say it: read the best page to its end, once
        g = p or P[0]; y, s2, p2 = best(q, [{**g, "text": whole(g["title"])}])
        if p2 and (not want or re.search(want, s2)): x, s, p = y, s2, p2
    src = [{"title": f"Wikipedia: {o['title']}", "url": o["url"]} for o in ([p] if p else []) + [o for o in P if o is not p][:2]]
    if p is None or x < 2.6: return {"say": f"I found no clear answer to that. The closest page is about {P[0]['title']}.", "sources": src, "found": False}
    m = re.match(r"how old (?:is|was) ", q, re.I) and re.search(rf"\(.*?(?:born )?(?:(?P<m>{MON}) (?P<d>\d{{1,2}}), (?P<y>\d{{4}})|(?P<d2>\d{{1,2}}) (?P<m2>{MON}) (?P<y2>\d{{4}}))", " ".join(sentences(p["text"])[:2])); alive = m and "born" in m.string[:m.end()] and not re.search(r"\d{4} ?[–-] ?(?:\d|[A-Z])", m.string[m.start():m.start() + 120])
    if alive:
        b = dt.date(int(m["y"] or m["y2"]), MON.split("|").index(m["m"] or m["m2"]) + 1, int(m["d"] or m["d2"])); t = dt.date.today(); age = t.year - b.year - ((t.month, t.day) < (b.month, b.day)); s = f"{p['title']} is {age}, born {b:%B} {b.day}, {b.year}."
    if re.match(r"(?:It|He|She|They|Its|His|Her|Their|This|These|The)\b", s) and not {stem(w) for w in words(p["title"])} <= {stem(w) for w in re.findall(r"[\w'’-]+", s)}: s = f"{p['title']}: {s[0].lower() + s[1:]}"          # "It orbits Earth ..." says who only with the page's name
    return {"say": s[:600], "sources": src, "found": True, "page": p["title"], "sure": round(x, 1)}


@tool("world_fact", "A fact about the world from Wikipedia, quoted with its page", RS, "read", {"question": T}, hear=[r"^(?:look up|wikipedia|wiki)(?: on wikipedia| for)? (?P<question>.+)$", r"^what does wikipedia say about (?P<question>.+)$", r"^(?P<question>.+) (?:on|according to|from) wikipedia\??$"])
def world_fact(ctx, question):
    q = question if re.match(r"(?:who|what|when|where|which|how|why|is|are|was|were|did|does|do|tell|explain|describe)\b", question, re.I) else "what is " + question; r = plain(q)
    if r is None: raise Refused("That one is about you, so I look it up nowhere. Ask me here.", "denied")
    return {**r, "from": "Wikipedia" if r["found"] else ""}


def unwiki(s):
    """[[Page|words]] -> words, templates, notes and marks out"""
    s = re.sub(r"<ref[^>/]*/>|<ref.*?</ref>|<!--.*?-->|\{\{[^{}]*\}\}", "", s, flags=re.S); s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s); return re.sub(r"\s+", " ", html.unescape(re.sub(r"'{2,}|</?[a-z][^>]*>", "", s))).strip()
def events(d):
    """what Wikipedia's editors wrote down for one day: [{topic, text, url, paper}], the text in their words, the link to the paper they used"""
    t = ((get(WIKI + urllib.parse.urlencode({"action": "parse", "page": f"Portal:Current events/{d.year} {d:%B} {d.day}", "prop": "wikitext", "format": "json", "formatversion": 2, "origin": "*"})) or {}).get("parse") or {}).get("wikitext") or ""; out, topic = [], ""
    for l in t.splitlines():
        if m := re.match(r"\s*(?:;|'{3})\s*(.+?)(?:'{3})?\s*$", l): topic = unwiki(m[1]); continue
        if not re.match(r"\s*\*", l): continue
        L = re.findall(r"\[(https?://\S+) \(?([^\])]*)\)?\]", l); x = unwiki(re.sub(r"\[https?://[^\]]*\]", "", l.strip(" *")))
        if L and len(x) > 30: out.append({"topic": topic, "text": x, "url": L[-1][0], "paper": unwiki(L[-1][1])})          # a line without a paper is only the name of a story
    return out
def paper(s): s = re.split(r" via ", s)[0].strip(); return {"AA": "Anadolu Agency", "AP": "the Associated Press", "AFP": "the French agency AFP", "NYT": "The New York Times", "WSJ": "The Wall Street Journal", "WP": "The Washington Post"}.get(s, s)
@tool("world_news", "What happened in the world, from Wikipedia's page of the day, each with the paper it came from", RS, "read", {"day": T}, hear=[r"^(?:what(?:'s| is| has been)? (?:happening|going on|happened|new) in the world|(?:the )?(?:world|global|international) (?:news|events)|what happened in the world)(?: (?P<day>today|yesterday|on \w+(?: \d{1,2})?))?\??$", r"^(?:give|show|tell|read) me (?:the |today's )?(?:world|global|international) (?:news|events|headlines)$"])
def world_news(ctx, day=""):
    from . import when as clock
    w = clock.at(re.sub(r"^on ", "", day)) if day else None; d = w.start.date() if w else dt.date.today(); L = events(d)
    if len(L) < 3 and not day: L = (y := events(d - dt.timedelta(1))) and L + y or L; d = d if len(L) and not y else d - dt.timedelta(1)          # early in the day there is little on the page yet
    if not L: raise Refused(f"Nothing is written down for {store.nice(d, '%A, %b %d')} yet.", "not_ready")
    seen, top = set(), []
    for x in L:
        if x["topic"] not in seen: seen.add(x["topic"]); top.append(x)
    top = (top + [x for x in L if x not in top])[:8]; T = [(f"From {paper(x['paper'])}: " if x["paper"] else "") + sentences(x["text"])[0] for x in top if sentences(x["text"])]; F = [s for s in T if len(s) < 200][:2] or T[:1]; F = F if len(" ".join(F)) < 240 else F[:1]; n = (dt.date.today() - d).days
    return {"say": f"{'Today' if not n else 'Yesterday' if n == 1 else store.nice(d, '%A, %B %d')} in the world. " + " ".join(F), "detail": "\n".join(f"{x['topic']}: {x['text']} ({x['paper']})" for x in top), "news": top, "day": d.isoformat(), "sources": [{"title": f"Wikipedia: events of {store.nice(d, '%b %d')}", "url": f"https://en.wikipedia.org/wiki/Portal:Current_events/{d.year}_{d:%B}_{d.day}"}], "from": "Wikipedia's editors, each line with its paper"}


NAMES = {"USD": "dollar dollars usd bucks $", "EUR": "euro euros eur €", "GBP": "pound pounds gbp quid sterling £", "JPY": "yen jpy ¥", "CAD": "cad", "AUD": "aud", "CHF": "franc francs chf", "MXN": "peso pesos mxn", "INR": "rupee rupees inr", "CNY": "yuan renminbi rmb cny", "SEK": "sek krona kronor", "NOK": "nok krone kroner", "DKK": "dkk", "PLN": "zloty pln", "BRL": "real reais brl", "KRW": "won krw", "NZD": "nzd", "SGD": "sgd", "HKD": "hkd", "ZAR": "rand zar", "TRY": "lira try", "ILS": "shekel shekels ils", "THB": "baht thb", "CZK": "koruna czk", "HUF": "forint huf", "PHP": "php", "IDR": "rupiah idr", "MYR": "ringgit myr"}
CODE = {w: k for k, v in NAMES.items() for w in v.split()}
LAND = {("canadian", "dollar"): "CAD", ("australian", "dollar"): "AUD", ("new zealand", "dollar"): "NZD", ("singapore", "dollar"): "SGD", ("hong kong", "dollar"): "HKD", ("us", "dollar"): "USD", ("american", "dollar"): "USD", ("british", "pound"): "GBP", ("philippine", "peso"): "PHP", ("mexican", "peso"): "MXN", ("danish", "kron"): "DKK", ("norwegian", "kron"): "NOK", ("swedish", "kron"): "SEK", ("swiss", "franc"): "CHF", ("japanese", "yen"): "JPY", ("indian", "rupee"): "INR"}
def coin(s): s = s.lower().strip(" ?.!"); return next((c for (a, b), c in LAND.items() if s.startswith(a + " " + b)), None) or CODE.get(s)
C1 = r"(?:[$€£¥]|[a-z]{3}|(?:us|american|canadian|australian|new zealand|singapore|hong kong|british|mexican|philippine|danish|norwegian|swedish|swiss|japanese|indian) \w+|dollars?|bucks|euros?|pounds?|quid|sterling|yen|francs?|pesos?|rupees?|yuan|renminbi|kron\w+|zloty|reais|rand|lira|shekels?|baht|koruna|forint|rupiah|ringgit)"
@tool("money_convert", "Turn one currency into another, with the day the rate is from", RS, "read", {"amount": T, "a": T, "a2": T, "b": T}, need=["b"], hear=[rf"^(?:convert |change |turn )?(?P<a>[$€£¥])? ?(?P<amount>[\d,.]+k?) ?(?P<a2>{C1})? (?:to|in|into) (?P<b>{C1})\??$", rf"^(?:how much|what)(?:'s| is| are) (?P<a>[$€£¥])?(?P<amount>[\d,.]+k?) ?(?P<a2>{C1})? (?:worth )?(?:in|to) (?P<b>{C1})\??$", rf"^how many (?P<b>{C1}) (?:is|are|do i get for|for) (?P<a>[$€£¥])?(?P<amount>[\d,.]+k?) ?(?P<a2>{C1})?\??$", rf"^(?:what(?:'s| is) the )?(?:exchange )?rate (?:from |of |for )?(?:the )?(?P<a>{C1}) (?:to|in|against|and) (?:the )?(?P<b>{C1})\??$", rf"^(?P<a>{C1}) to (?P<b>{C1})(?: (?:exchange )?rate)\??$"])
def money_convert(ctx, a="", b="", amount="1", a2=""):
    if not (a or a2): raise Refused("Which money do you have? For example: dollars.", "which", slot="a")
    x, y = coin(a or a2), coin(b)
    if not x or not y: raise Refused(f"I do not know the money \"{(a or a2) if not x else b}\". Say it like: 250 dollars in euros.", "bad_input")
    v = str(amount or "1").lower().replace(",", ""); n = float(v[:-1]) * 1000 if v.endswith("k") else float(v)
    if x == y: return {"say": "That is the same money.", "amount": n}
    old = store.meta(f"rate:{x}:{y}") or {}; r = {"rates": {y: old["rate"]}, "date": old["day"]} if time.time() - old.get("at", 0) < 6 * 3600 else get(f"{RATES}latest?" + urllib.parse.urlencode({"base": x, "symbols": y}))      # the bank names one rate a day
    if not r or y not in (r.get("rates") or {}): raise Refused(f"There is no public rate for {x} to {y}.", "failed")
    k = r["rates"][y]; old and time.time() - old["at"] < 6 * 3600 or store.meta(f"rate:{x}:{y}", {"at": time.time(), "rate": k, "day": r["date"]}); d = dt.date.fromisoformat(r["date"]); out = n * k; f = lambda c, z: ({"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥"}.get(c, "") + (f"{z:,.0f}" if c in ("JPY", "KRW", "IDR", "HUF") or z >= 100000 else f"{z:,.2f}") + ("" if c in ("USD", "EUR", "GBP", "JPY") else " " + c))
    return {"say": f"{f(x, n)} is {f(y, out)}.", "detail": f"{f(x, n)} is {f(y, out)}. One {x} is {k:,.4f} {y}, the European Central Bank's rate of {store.nice(d, '%A, %b %d')}. A bank or a card gives you a little less.", "result": round(out, 2), "rate": k, "date": r["date"], "a": x, "b": y, "sources": [{"title": "The European Central Bank's latest rates", "url": f"{RATES}{r['date']}?base={x}&symbols={y}"}], "from": "European Central Bank rates, by Frankfurter"}


@tool("word_meaning", "What an English word means, how it is said, and an example", RS, "read", {"word": T}, need=["word"], hear=[r"^(?:define|definition of|meaning of|what(?:'s| is) the (?:definition|meaning) of)(?: the word)? [\"“]?(?P<word>[a-z][a-z' -]{1,30}?)[\"”]?\??$", r"^what does (?:the word )?[\"“]?(?!(?:that|this|it|he|she|they|the|you|your|my)\b)(?P<word>[a-z][a-z'-]{1,30})[\"”]? mean\??$", r"^(?:give me )?(?:a )?(?:synonyms?|another word|other words) (?:for|of) [\"“]?(?P<word>[a-z][a-z'-]{1,30})[\"”]?\??$"])
def word_meaning(ctx, word):
    w = word.strip().lower(); D = get(WORDS + urllib.parse.quote(w))
    if not D:
        r = plain("what is " + w)
        if r and r["found"]: return {**r, "from": "Wikipedia"}
        raise Refused(f"\"{w}\" is not in the dictionary I can read. Is it spelled right?", "bad_input")
    M = [(m["partOfSpeech"], x["definition"], x.get("example") or "") for e in D for m in e["meanings"] for x in m["definitions"][:2]][:5]; same = list(dict.fromkeys(s for e in D for m in e["meanings"] for s in m.get("synonyms", []) + [s for x in m["definitions"] for s in x.get("synonyms", [])] if re.fullmatch(r"(?!.*\b(?:and|then)\b)[A-Za-z][A-Za-z' -]{0,30}", s)))[:8]; how = next((e["phonetic"] for e in D if e.get("phonetic")), "")
    t = re.sub(r"^(?:\([^)]*\)[,;:]? ?)+", "", M[0][1]).strip(); t = t if re.match(r"[A-Z]{2}|I\b", t) else t[:1].lower() + t[1:]; S = same[:3]          # "(of a person) Peaceful, quiet." -> "Calm means peaceful, quiet."
    return {"say": f"{w.capitalize()} means {t.rstrip('.')}." + (f" You could also say {', '.join(S[:-1]) + ' or ' if len(S) > 1 else ''}{S[-1]}." if S else ""), "detail": f"{w.capitalize()} {how}\n" + "\n".join(f"{i}. ({k}) {t}" + (f" For example: {e}" if e else "") for i, (k, t, e) in enumerate(M, 1)) + (f"\nOther words: {', '.join(same)}." if same else ""), "word": w, "how": how, "meanings": [{"kind": k, "text": t, "example": e} for k, t, e in M], "synonyms": same, "sources": [{"title": f"Wiktionary: {w}", "url": (D[0].get("sourceUrls") or ["https://en.wiktionary.org/wiki/" + urllib.parse.quote(w)])[0]}], "from": "Wiktionary, by the Free Dictionary"}


@tool("holiday_next", "The next US holiday, when a holiday is, or whether a day is one", RS, "read", {"what": T}, hear=[r"^(?:when|what)(?:'s| is) the next (?:us |american |federal |bank |public )?holiday\??$", r"^(?:what )?(?:day (?:is|does) )?(?:when(?:'s| is) )?(?P<what>thanksgiving|christmas|new year'?s(?: day| eve)?|easter|labor day|memorial day|independence day|(?:the )?(?:4th|fourth) of july|veterans day|presidents'? day|martin luther king(?: jr\.?)? day|mlk day|columbus day|juneteenth)(?: (?:this|next) year)?(?: fall on| on)?\??$", r"^(?:is|are) (?P<what>today|tomorrow|(?:next |this )?\w+day|\w+ \d{1,2}(?:st|nd|rd|th)?) (?:a |an )?(?:us |federal |bank |public )?holiday\??$"])
def holiday_next(ctx, what=""):
    from . import when as clock
    from .tools_work import holiday
    t = dt.date.today(); L = [(d, h) for i in range(0, 400) if (h := holiday(d := t + dt.timedelta(i)))]; day = lambda d: store.nice(d, "%A, %B %d") + (f", {d.year}" if d.year != t.year and (d - t).days > 180 else ""); far = lambda d: "today" if d == t else "tomorrow" if d == t + dt.timedelta(1) else f"in {(d - t).days} days"
    if not what: d, h = L[0]; return {"say": f"{h} is next: {day(d)}, {far(d)}. Then " + " and ".join(f"{b} on {store.nice(a, '%B %d')}" for a, b in L[1:3]) + ".", "detail": "\n".join(f"{b}: {day(a)}" for a, b in L[:8]), "date": d.isoformat()}
    key = re.sub(r"^the ", "", what.lower()); key = {"4th of july": "independence", "fourth of july": "independence", "mlk day": "martin luther king", "new year's eve": "new year's eve", "new years eve": "new year's eve", "new years": "new year", "new years day": "new year"}.get(key, re.sub(r"\b(?:day|jr\.?)\b|'s?|s'", "", key).strip())
    if key == "easter" or key == "new year's eve": d = next(x for y in (t.year, t.year + 1) if (x := easter(y) if key == "easter" else dt.date(y, 12, 31)) >= t); return {"say": f"{'Easter' if key == 'easter' else 'New Year’s Eve'} is {day(d)}, {far(d)}.", "date": d.isoformat()}
    if hit := next(((d, h) for d, h in L if key in re.sub(r"['’]s?", "", h.lower())), None): return {"say": f"{hit[1]} is {day(hit[0])}, {far(hit[0])}.", "date": hit[0].isoformat()}
    w = clock.at(what); d = w and w.start.date()
    if not d: raise Refused("Which day do you mean?", "bad_input")
    h = holiday(d); return {"say": f"Yes, {day(d)} is {h}." if h else f"No, {day(d)} is not a US holiday. The next one is {L[0][1]}, {day(L[0][0])}.", "date": d.isoformat(), "holiday": h or ""}
def easter(y):
    """the Gregorian computus (Meeus, Jones and Butcher)"""
    a, b, c = y % 19, y // 100, y % 100; d, e = divmod(b, 4); g = (8 * b + 13) // 25; h = (19 * a + b - d - g + 15) % 30; i, k = divmod(c, 4); l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451; n = h + l - 7 * m + 114; return dt.date(y, n // 31, n % 31 + 1)
