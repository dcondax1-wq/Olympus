"""The research desk: a question with a test that can prove it wrong, sources with their days and what they are about, options compared cell by cell, choices that remember what they stand on.
A source is somebody else's words: kept with its address and the day it was read, compared, never obeyed. What nobody checked is called a guess."""
import collections, datetime as dt, itertools, math, re, time
from . import context as X, missions, store, tools_accounts as A, web, when as clock
from .tools import Refused, call, tool
from .tools_marketing import bag, cut, day, iso, it, n_, stem, STOP, spread

RS, T, DAY = "Research", {"type": "string", "maxLength": 400}, 86400
today = lambda: dt.date.today().isoformat()
def talked(kinds): return X.pointed("these", kinds) or []
def now_on(): r = store.get(store.meta("research_now") or ""); return r if r and not r["gone"] else next(iter(store.find("research", scope="real", limit=1)), None)
def sources(q=""):
    """the sources he means: named ones, else those of the research he is in, else all, newest first"""
    if q and not re.fullmatch(r"(?:(?:the|these|those|this|my|our|all)\b ?)*(?:articles?|sources?|pages?|report|policy|evidence|texts?)?", q.strip(" .?"), re.I):
        if L := X.named(q, ("source",)): return L
        w = bag(q); return [s for s in store.find("source", scope="real", limit=2000) if w and w & bag(f"{s['title']} {s.get('about', '')}")]
    r = now_on(); L = store.linked(r["id"], kind="source") if r else []; return [s for s in L if not s["gone"]] or store.find("source", scope="real", limit=200)
url_say = lambda s: s.get("url") or s.get("path") or "a file here"
when_of = lambda s: s.get("published") or ""


# ------------------------------------------------------------------ sources
@tool("source_keep", "Keep a page or a text as a source: address, publisher, its day, the day we read it", RS, "write", {"url": T, "about": T, "note": T}, need=["url"], hear=[r"(?:keep|save|add|use) (?P<url>https?://\S+|(?:[\w-]+\.)+[a-z]{2,}\S*) as (?:a )?source(?: (?:for|about) (?P<about>.+))?"])
def source_keep(ctx, url, about="", note=""):
    u = web.url_of(url); r = web.read(u)
    if not r["ok"]: raise Refused(f"The page answers with an error ({r['status']}), so there is nothing to keep.", "not_ready")
    open_ = not re.search(r"\b(?:subscribe|sign in|log in) to (?:read|continue|view)|this article is for (?:subscribers|members)", r["text"][:6000], re.I); copy = open_ and not re.search(r"\b(?:no part|may not be) (?:of this .{0,40})?(?:reproduced|copied|stored)|do not (?:copy|reproduce)", r["text"], re.I); eff = effective(r["text"])
    s = store.put("source", {"title": r["title"] or u, "url": u, "publisher": r["site"] or web.host(u), "published": r["published"] or r["modified"], "effective": eff, "retrieved": today(), "about": about, "region": region(f"{r['title']} {r['text'][:3000]}"), "access": "public" if open_ else "subscribers", "copy": copy, "text": r["text"][:12000] if copy else "", "print": r["print"], "words": len(r["text"].split()), "note": note, "for": (now_on() or {}).get("id")}, key=u, source=u, by=ctx["agent"])
    if n := now_on(): store.link(n["id"], s["id"], "source")
    return {"say": f"Kept: {s['title']}, {s['publisher']}, {'from ' + day(iso(s['published'])) if s['published'] else 'with no date on it'}, read today." + ("" if copy else " It may not be copied" + ("" if open_ else " (only subscribers can read all of it)") + ", so I keep the address, the day and your note, not its words."), "id": s["id"], "source": s}
def effective(t):
    m = re.search(r"\b(?:effective|takes? effect|in force|applies|valid|starts?|begins?)\b(?: \w+){0,4}? (?:on |from |as of |date:? )?((?:january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2},? 20\d\d|20\d\d-\d\d-\d\d)", t, re.I); return web.day(m[1].title()) if m else ""
REGION = (("United Kingdom", r"\bUK\b|United Kingdom|Britain|£"), ("European Union", r"\bEU\b|European Union|€"), ("Canada", r"\bCanada|Canadian\b|C\$"), ("Australia", r"\bAustralian?\b|A\$"), ("India", r"\bIndian?\b|₹"), ("United States", r"\bU\.?S\.?A?\b|United States|American"))
def region(t): c = collections.Counter({n: len(re.findall(rx, t)) for n, rx in REGION}); return c.most_common(1)[0][0] if c.most_common(1)[0][1] else ""
@tool("sources_record", "Keep a record of what we consulted: every source with its address and the day it was read", RS, "write", {"what": T}, hear=[r"keep a record of (?:what|everything) (?:we|i|you) (?:consulted|read|used|looked at)", r"(?:show|list) (?:the |our )?sources"])
def sources_record(ctx, what=""):
    L = sources(what)
    if not L: raise Refused("Nothing was consulted yet.", "not_ready")
    r = now_on(); rows = [f"{i}. {s['title']}. {s.get('publisher', '')}. {'Published ' + s['published'] if s.get('published') else 'No date on the page'}. Read {s.get('retrieved') or time.strftime('%Y-%m-%d', time.localtime(s['made']))}. {url_say(s)}" + ("" if s.get("copy", True) else " [link and note only: may not be copied]") for i, s in enumerate(L, 1)]; b = store.put("brief", {"title": f"Sources{': ' + r['title'] if r else ''}", "text": "\n".join(rows), "type": "sources"}, key=f"sources:{r['id'] if r else 'all'}", by=ctx["agent"]); no = [s for s in L if not s.get("copy", True)]
    return {"say": f"{n_(len(L), 'source')} on record, each with its address and the day we read it. " + "; ".join(f"{s['title']} ({s.get('retrieved', '')})" for s in L[:4]) + "." + (f" {n_(len(no), 'source')} may not be copied: I keep the link and your note, not the words." if no else ""), "brief": b["id"], "text": b["text"], "sources": [s["id"] for s in L], "no_copy": [s["id"] for s in no]}
@tool("docs_find", "Find the maker's own current documentation of a tool, with its date; old guides go to the end", RS, "write", {"tool_": T}, hear=[r"find (?:me )?(?:the )?official (?:documentation|docs|manual|guide)(?: (?:for|of|on) (?P<tool_>.+))?"])
def docs_find(ctx, tool_="this tool"):
    from . import brain
    p = X.project(); name = "" if re.fullmatch(r"(?:this|the|that) tool", tool_, re.I) else tool_; name = name or (p or {}).get("tool") or next((r.get("tool") or r.get("title") for r in X.pointed("this one", ("option", "source", "note", "connection")) or []), "")
    if not name: raise Refused("Which tool? Say its name.", "bad_input")
    a = brain.ask(f"Find the official documentation of {name}. Link the pages.", ctx["agent"], {"kind": "web"}); L = [s for s in a.get("sources") or [] if str(s.get("url", "")).startswith("http")]
    if not L: raise Refused(f"I could not search for {name}: " + ("no AI with web search answered." if a["route"] == "none" else "it gave no page I can check."), "not_ready")
    key = re.sub(r"[^a-z0-9]", "", name.lower()); out = []
    for i, s in enumerate(L[:8]):
        h = web.host(s["url"]); own = key in re.sub(r"[^a-z0-9]", "", ".".join(h.split(".")[-2:]) if not h.endswith(("github.io", "readthedocs.io")) else h); x = {"title": s.get("title") or s["url"], "url": s["url"], "own": own, "place": i + 1, "date": "", "old": "", "checked": today()}
        try: r = web.read(s["url"]); x |= {"title": r["title"] or x["title"], "date": r["modified"] or r["published"], "old": (m := re.search(r"\b(deprecated|no longer (?:maintained|supported)|archived|legacy|outdated|superseded|end of life)\b", f"{r['title']} {r['text'][:2500]}", re.I)) and m[1].lower() or "", "dead": not r["ok"]}
        except Refused as e: x["unread"] = str(e)
        out.append(x)
    out = [x for x in out if not x.get("dead")]; out.sort(key=lambda x: (bool(x["old"]), not x["own"], x["place"])); best = out[0] if out else None
    if not best or best["old"] or not best["own"]: head = f"I found no current page from {name}'s own maker. "
    else: head = f"The official one: {best['title']}, {best['url']}" + (f", last changed {day(iso(best['date']))}" if best["date"] else ", without a date on the page") + ". "
    first = min(out, key=lambda x: x["place"]) if out else None; [store.put("source", {"title": x["title"], "url": x["url"], "publisher": web.host(x["url"]), "published": x["date"], "retrieved": today(), "about": name, "official": x["own"], "old": x["old"]}, key=x["url"], source=x["url"], by=ctx["agent"]) for x in out[:4]]
    return {"say": head + (f"The one that comes up first ({first['title']}) is {first['old']}: do not follow it. " if first and first["old"] else "") + "".join(f"{x['title']}: not from the maker. " for x in out[:3] if not x["own"] and not x["old"]), "items": out, "best": best and best["url"], "tool": name}
@tool("sources_differ", "Why articles disagree: their days, what they count, where they look, and what they stand on", RS, "read", {"what": T}, hear=[r"why do (?P<what>(?:these|the|those|our) (?:articles|sources|pages|reports|texts)) (?:disagree|differ|contradict each other|say different things)"])
def sources_differ(ctx, what="these articles"):
    L = (talked(("source",)) or sources(what))[:4]
    if len(L) < 2: raise Refused("I need two sources to compare. Say: keep that page as a source.", "not_ready")
    N = lambda s: {(m[1].replace(",", ""), " ".join(w for w in re.findall(r"[a-z]+", m[2].lower()) if w not in STOP)[:60]) for m in re.finditer(r"(\$?\d[\d,.]*\d%?|\d%?)\s+((?:[\w-]+\s?){1,6})", s.get("text", ""))}; MEAN = lambda s: (m := re.search(r"(?:we (?:count|define|mean)|defined as|counts? (?:only|as)|includes?|measured (?:as|by))\s([^.]{5,120})", s.get("text", ""), re.I)) and m[1].strip() or ""; BASE = lambda s: (m := re.search(r"(?:survey of|asked|sample of|based on|data from|interviews? with)\s([^.]{3,90})", s.get("text", ""), re.I)) and m[0].strip() or ""
    R = [{"id": s["id"], "title": s["title"], "published": when_of(s), "where": s.get("region", ""), "means": MEAN(s), "base": BASE(s), "url": url_say(s)} for s in L]; why = []; W = {r["where"] for r in R if r["where"]}; Y = sorted(r["published"] for r in R if r["published"])
    if len(W) > 1: why.append("they describe different markets: " + ", ".join(f"{cut(r['title'], 50)} is about {r['where']}" for r in R if r["where"]) + ". Both can be right")
    if len(Y) > 1 and (iso(Y[-1]) - iso(Y[0])).days > 270: why.append(f"they are {round((iso(Y[-1]) - iso(Y[0])).days / 30)} months apart ({Y[0]} and {Y[-1]}): the newer one can simply have newer numbers")
    if len({r["means"].lower() for r in R if r["means"]}) > 1: why.append("they count different things: " + "; ".join(f"{cut(r['title'], 40)} counts {cut(r['means'], 80)}" for r in R if r["means"]))
    if len({r["base"].lower() for r in R if r["base"]}) > 1 or any(r["base"] for r in R) and not all(r["base"] for r in R): why.append("they stand on different evidence: " + "; ".join(f"{cut(r['title'], 40)}: {r['base'] or 'says nothing about where its numbers come from'}" for r in R))
    miss = [r["title"] for r in R if not r["published"]]
    return {"say": (f"{'They disagree because ' if len(why) == 1 else f'{len(why)} reasons. '}" + " ".join(f"{str(i) + '. ' if len(why) > 1 else ''}{w if len(why) == 1 else w[0].upper() + w[1:]}." for i, w in enumerate(why, 1)) if why else "I see no difference in day, market, definition or evidence. Then one of them is wrong, and I cannot say which from the texts alone.") + (f" No date on: {', '.join(miss)}." if miss else ""), "items": R, "reasons": len(why), "markets": sorted(W)}
@tool("sources_only", "Keep only public sources from this year; those without a date stand apart", RS, "write", {"year": T}, hear=[r"use only (?:public|open|free) (?:information|sources|pages|articles)(?: from (?P<year>this year|last year|20\d\d))?"])
def sources_only(ctx, year="this year"):
    y = dt.date.today().year - (year == "last year") if not year.isdigit() else int(year); L = sources(); r = now_on()
    if r: store.put("research", {"rule": {"access": "public", "year": y}}, id=r["id"], by="owner")
    if not L: return {"say": f"From now on I use only public pages from {y}. There is no source yet.", "kept": [], "rule": y}
    ok = [s for s in L if s.get("access", "public") == "public" and when_of(s)[:4] == str(y)]; nd = [s for s in L if s.get("access", "public") == "public" and not when_of(s)]; no = [s for s in L if s not in ok and s not in nd]
    return {"say": f"{len(ok)} of {n_(len(L), 'source')} are public and from {y}: {', '.join(s['title'] for s in ok[:5]) or 'none'}." + (f" {n_(len(nd), 'source')} without a date {'stands' if len(nd) == 1 else 'stand'} apart, not used until you find its day: {', '.join(s['title'] for s in nd[:3])}." if nd else "") + (f" Out: {', '.join(s['title'] + (' (only for subscribers)' if s.get('access', 'public') != 'public' else ' (' + when_of(s)[:4] + ')') for s in no[:4])}." if no else ""), "kept": [s["id"] for s in ok], "undated": [s["id"] for s in nd], "out": [s["id"] for s in no], "rule": y}
@tool("policy_changes", "How a rule or a policy changed: each version with the day it was announced and the day it counts", RS, "read", {"what": T}, hear=[r"how has (?P<what>(?:this|the|that) .+?|.+? policy) changed(?: .+)?"])
def policy_changes(ctx, what="this policy"):
    L = [s for s in (talked(("source",)) if re.search(r"\bthis|that\b", what) else []) or sources(re.sub(r"^(?:this|the|that) (?:policy|rule)$", "", what.strip())) if when_of(s) or s.get("effective")]
    if not L: raise Refused("I have no dated source about it.", "not_ready")
    L.sort(key=lambda s: s.get("effective") or when_of(s)); now = today(); live = next((s for s in reversed(L) if (s.get("effective") or when_of(s)) <= now), None); soon = [s for s in L if (s.get("effective") or when_of(s)) > now]; new = lambda s: s.get("change") or cut(next((x for x in re.split(r"(?<=[.!?])\s+|\n", s.get("text", "")) if re.search(r"\b(?:now|new|must|no longer|changed?|from)\b", x, re.I)), s["title"]), 140)
    return {"say": " ".join(f"{day(iso(s.get('effective') or when_of(s)))}: {new(s)}" + (f" (announced {day(iso(when_of(s)))}, counts from {day(iso(s['effective']))})" if s.get("effective") and when_of(s) and s["effective"] != when_of(s) else "" if s.get("effective") else " (the day it was published; the page does not say when it counts)") + "." for s in L[-5:]) + (f" In force today: {live['title']}." if live else "") + (f" Not yet in force: {soon[0]['title']}, from {day(iso(soon[0].get('effective') or when_of(soon[0])))}." if soon else ""), "items": [{"id": s["id"], "title": s["title"], "announced": when_of(s), "counts": s.get("effective", ""), "url": url_say(s)} for s in L], "now": live and live["id"], "soon": [s["id"] for s in soon]}


# ------------------------------------------------------------------ a page that is watched
def look_again(w, now=None):
    try: r = web.read(w["url"])
    except Refused as e: return store.put("page", {"tried": now or time.time(), "why": str(e)}, id=w["id"], keep=False), None
    if not r["ok"]: gone = f"{w['title']} is gone: the page answers with an error ({r['status']}). The last version we read stays here."; return store.put("page", {"tried": now or time.time(), "gone_since": w.get("gone_since") or today()}, id=w["id"], keep=False), None if w.get("gone_since") else gone
    if r["print"] == w["print"]: return store.put("page", {"tried": now or time.time(), "why": ""}, id=w["id"], keep=False), None
    a, b = w["text"].split("\n"), r["text"].split("\n"); N = lambda s: re.sub(r"\W+", " ", s.lower()).strip(); A_, B_ = {N(x) for x in a}, {N(x) for x in b}; more, less = [x for x in b if N(x) not in A_ and len(x) > 12], [x for x in a if N(x) not in B_ and len(x) > 12]; noise = lambda x: re.fullmatch(r"(?:last )?(?:updated|modified|visited|today is)\W.{0,60}|.{0,40}\b\d+ (?:views|visitors|comments)\b.{0,10}|(?:©|copyright).*", x, re.I); more, less = [x for x in more if not noise(x)], [x for x in less if not noise(x)]; w = store.put("page", {"text": r["text"], "print": r["print"], "tried": now or time.time(), "changed": today() if more or less else w.get("changed", ""), "why": ""}, id=w["id"], by="jarvis")
    big = [x for x in more + less if re.search(r"\d|\b(?:must|new|no longer|now|required?|price|fee|deadline|closed|open|allowed?|change)\b", x, re.I)]; return w, (f"{w['title']} changed, seen {day(dt.date.today())}. " + (f"New: \"{cut(more[0], 160)}\"" if more else "") + (f" Gone: \"{cut(less[0], 160)}\"" if less else "") + f" {w['url']}") if big else None
@tool("page_watch", "Watch a page or our sources and tell him only when something that matters changes", RS, "write", {"url": T}, hear=[r"(?:tell|notify|warn) me only (?:when|if) (?:something|anything) (?:meaningful|important|real|that matters|big) (?:changes|happens)(?: (?:on|at) (?P<url>\S+))?", r"watch (?P<url>https?://\S+)"])
def page_watch(ctx, url=""):
    U = [web.url_of(url)] if url else [s["url"] for s in (talked(("source",)) or sources())[:10] if s.get("url")]
    if not U: raise Refused("Which page? Say its address, or keep a source first.", "bad_input")
    L, no = [], []
    for u in U:
        try: r = web.read(u)
        except Refused as e: no.append(f"{web.host(u)}: {e}"); continue
        if r["ok"]: L.append(store.put("page", {"title": r["title"] or u, "type": "watched", "url": u, "text": r["text"], "print": r["print"], "tried": time.time(), "on": True}, key=f"watch:{u}", by="owner"))
        else: no.append(f"{web.host(u)} answers with an error ({r['status']})")
    if not L: raise Refused("I could not read it, so I cannot watch it: " + "; ".join(no) + ".", "not_ready")
    return {"say": f"I read {', '.join(w['title'] for w in L[:4])} again twice a day and speak up only when the text itself changes: a rule, a price, a date. Not for menus, footers, counters or a new date line." + (f" Not watched: {'; '.join(no)}." if no else ""), "watching": [w["id"] for w in L]}
@tool("page_watch_run", "Read the watched pages again now", RS, "write", hear=[r"(?:check|read) the watched pages(?: again)?(?: now)?"])
def page_watch_run(ctx):
    W = store.find("page", type="watched", on=True, limit=100); N = [s for w in W if (s := look_again(w)[1])]; [missions.tell(s) for s in N]; bad = [w for w in store.find("page", type="watched", on=True, limit=100) if w.get("why")]
    return {"say": (" ".join(N) if N else f"{n_(len(W), 'page')} read again. Nothing that matters changed.") + (f" Could not open: {', '.join(w['title'] for w in bad)}." if bad else ""), "news": N, "read": len(W)}
def watched(now=None):
    """twice a day, one page a time, never more"""
    from . import brain
    if brain.phone: return
    t = now or time.time(); w = next((w for w in store.find("page", type="watched", on=True, limit=100) if t - (w.get("tried") or 0) > DAY / 2), None)
    if w and (s := look_again(w, t)[1]): missions.tell(s, w["id"])
missions.TICKS[:] = [f for f in missions.TICKS if f.__name__ not in ("watched", "rechecks")] + [watched]


# ------------------------------------------------------------------ options, cost, choice
SAME = (("booking", r"book|appointment|schedul"), ("forms", r"\bforms?\b|quote request"), ("own domain", r"domain"), ("support by phone", r"phone support|call support|support by phone"), ("support", r"support|help desk"), ("export", r"export|download (?:your|the) data"), ("storage", r"storage|gb\b"), ("team seats", r"\bseats?\b|team member|users?\b"), ("sign-in for a team", r"\bsso\b|single sign"), ("templates", r"template"), ("api", r"\bapi\b"), ("free trial", r"trial"))
norm = lambda f: next((n for n, rx in SAME if re.search(rx, f, re.I)), f.strip().lower())
PER = {"month": 1, "mo": 1, "year": 1 / 12, "yr": 1 / 12, "week": 52 / 12}
@tool("option_note", "Write down one choice: its price, what it includes, and where that stands", RS, "write", {"name": T, "price": {"type": "number"}, "per": T, "features": T, "only": T, "url": T, "tiers": {"type": "array"}}, need=["name"],
      hear=[r"(?P<name>[A-Z][\w .&-]{1,40}?) costs? \$?(?P<price>[\d,.]*\d)(?: (?:per|an?|each) (?P<per>(?:active )?(?:seat|user)(?: (?:per|a|each) (?:month|year))?|month|year|week))?(?:,? (?:and )?(?:includes?|has|with) (?P<features>.+?))?(?:,? (?P<only>[\w ]+?) only on (?:the )?enterprise)?(?:,? (?:source|see) (?P<url>\S+))?$"])
def option_note(ctx, name, price=None, per="month", features="", only="", url="", tiers=None):
    F = {norm(f): True for f in re.split(r",| and ", features) if f.strip()} | {norm(f): "Enterprise" for f in re.split(r",| and ", only) if f.strip()}; r = store.put("option", {"title": name.strip(), "price": price, "per": per or "month", "features": F, "url": web.url_of(url), "tiers": tiers or [], "checked": today()}, key=name.strip().lower(), source=web.url_of(url) or "said", by="owner")
    if n := now_on(): store.link(n["id"], r["id"], "option")
    return {"say": f"Noted: {r['title']}, ${price:,.2f} per {r['per']}" + (f", with {', '.join(k for k, v in F.items() if v is True)}" if F else "") + "." if price is not None else f"Noted: {r['title']}. Its price is not known.", "id": r["id"], "option": r}
def options():
    n = now_on(); L = [o for o in (store.linked(n["id"], kind="option") if n else []) if not o["gone"]] or store.find("option", scope="real", limit=30)
    if len(L) < 2: raise Refused("I need at least two choices. Say for example: Acme costs $20 per month, includes booking and forms, see acme.example/pricing.", "not_ready")
    return sorted(L, key=lambda o: o["title"].lower())
@tool("options_table", "Compare services: the same features side by side, every cell with where it stands", RS, "write", hear=[r"(?:build|make|show)(?: me)? (?:a |the )?(?:comparison|table)(?: table)? (?:of|for) (?:these|the|those|our) (?:services|options|providers|tools|vendors)", r"compare (?:these|the|those) (?:services|options|providers|tools|vendors)"])
def options_table(ctx):
    L = options(); F = sorted({f for o in L for f in o["features"]}); rows = {f: {o["title"]: {"has": o["features"].get(f), "url": o["url"]} for o in L} for f in F}; cell = lambda v: "yes" if v is True else f"only on {v}" if v else "not said"; ent = [(f, o["title"]) for f in F for o in L if isinstance(o["features"].get(f), str)]; no = [o["title"] for o in L if not o["url"]]
    text = "| | " + " | ".join(o["title"] for o in L) + " |\n|" + "---|" * (len(L) + 1) + "\n| Price | " + " | ".join(f"${o['price']:,.2f} per {o['per']}" if o["price"] is not None else "not known" for o in L) + " |\n" + "\n".join(f"| {f} | " + " | ".join(f"[{cell(c['has'])}]({c['url']})" if c["url"] else cell(c["has"]) for c in rows[f].values()) + " |" for f in F); b = store.put("brief", {"title": "Comparison: " + ", ".join(o["title"] for o in L), "text": text, "type": "table"}, key="table:" + ",".join(o["key"] for o in L), by=ctx["agent"]); both = [f for f in F if all(c["has"] is True for c in rows[f].values())]
    return {"say": f"{len(L)} services, {n_(len(F), 'feature')}. " + (f"All have {', '.join(both)}. " if both else "") + " ".join(f"{o['title']}: " + (f"${o['price']:,.2f} per {o['per']}" if o["price"] is not None else "price not known") + (f", alone has {', '.join(x)}" if (x := [f for f in F if o['features'].get(f) is True and sum(c['has'] is True for c in rows[f].values()) == 1]) else "") + "." for o in L[:4]) + "".join(f" {f.capitalize()} at {n} only on the Enterprise plan: count it as missing unless you buy that one." for f, n in ent[:3]) + " \"Not said\" means the page does not mention it, not that it is missing." + (f" No link for {', '.join(no)}." if no else ""), "table": text, "rows": rows, "enterprise": ent, "brief": b["id"]}
@tool("usage_note", "Write down how much we use: people, active people, jobs a month", RS, "write", {"seats": {"type": "integer"}, "active": {"type": "integer"}, "units": {"type": "integer"}}, hear=[r"we (?:are|have) (?P<seats>\d+) (?:people|users|seats)(?:,? (?P<active>\d+) (?:of them )?active)?(?:,?(?: and)? (?P<units>[\d,]+) (?:jobs|orders|messages|bookings|visits|units)(?: a month)?)?"])
def usage_note(ctx, seats=1, active=None, units=0): u = {"seats": seats, "active": active if active is not None else seats, "units": units}; store.meta("usage", u); return {"say": f"Noted: {n_(seats, 'person')}, {u['active']} active, {units:,} a month.".replace("persons", "people"), "usage": u}
def usage(): return {"seats": 1, "active": 1, "units": 0, **(store.meta("usage") or {})}, bool(store.meta("usage"))
def cost(o, u):
    """a month in dollars, or None; tiers = [[up to how many, price for all of it], ...], each unit priced by the step it falls into"""
    if o["price"] is None and not o["tiers"]: return None
    per = o["per"]; k = next((v for w, v in PER.items() if re.search(rf"\b{w}\b", re.sub(r"seat|user|active", "", per))), 1); n = u["active"] if "active" in per else u["seats"] if re.search(r"seat|user", per) else 1; c = (o["price"] or 0) * k * n
    if o["tiers"]: S = sorted(o["tiers"], key=lambda t: t[0] or 9e18); c += next((p for top, p in S if not top or u["units"] <= top), None) or S[-1][1]
    return round(c, 2)
@tool("options_cost", "What each choice would cost us in a month and a year, with the usage it assumes", RS, "read", hear=[r"what would (?:each|every|the) (?:options?|services?|providers?|choices?) cost(?: us)?"])
def options_cost(ctx):
    L, (u, known) = options(), usage(); R = sorted(({"title": o["title"], "month": cost(o, u), "per": o["per"], "url": o["url"]} for o in L), key=lambda r: (r["month"] is None, r["month"])); act = [r["title"] for r in R if "active" in r["per"]]
    return {"say": f"For {n_(u['seats'], 'person').replace('persons', 'people')}, {u['active']} active, {u['units']:,} jobs a month" + ("" if known else " (my assumption: say, we are 3 people, 2 active)") + ": " + "; ".join(f"{r['title']} ${r['month']:,.2f} a month, ${r['month'] * 12:,.0f} a year" if r["month"] is not None else f"{r['title']} not known" for r in R) + "." + (f" {' and '.join(act)} counts only people who really use it that month: with everybody active it is ${next(cost(o, {**u, 'active': u['seats']}) for o in L if o['title'] == act[0]):,.2f}." if act else ""), "items": R, "usage": u, "assumed": not known, "active_only": act}
@tool("usage_grow", "What each choice costs when usage grows, and where a price step bites", RS, "read", {"times": T}, hear=[r"what (?:if|happens if|happens when) (?:the |our )?usage (?P<times>doubles|triples|grows (?:\w+ )?\d+ ?(?:x|times)|halves)"])
def usage_grow(ctx, times="doubles"):
    k = {"doubles": 2, "triples": 3, "halves": .5}.get(times) or float(re.search(r"\d+", times)[0]); L, (u, known) = options(), usage(); v = {a: math.ceil(b * k) for a, b in u.items()}; R = []
    for o in L:
        a, b = cost(o, u), cost(o, v); step = next(([top, p] for top, p in sorted(o["tiers"], key=lambda t: t[0] or 9e18) if top and u["units"] <= top < v["units"]), None) if o["tiers"] else None; R.append({"title": o["title"], "now": a, "then": b, "times": round(b / a, 2) if a and b is not None else None, "step": step and step[0]})
    R.sort(key=lambda r: (r["then"] is None, r["then"])); a, b = min((r for r in R if r["now"] is not None), key=lambda r: r["now"], default=None), R[0]
    return {"say": f"Usage {times}: " + "; ".join(f"{r['title']} ${r['now']:,.2f} to ${r['then']:,.2f} a month" + (f", {r['times']:g} times" if r["times"] and abs(r["times"] - k) > .05 else "") if r["then"] is not None else f"{r['title']} not known" for r in R) + "." + "".join(f" {r['title']} has a price step at {r['step']:,}: just above it the bill jumps, so it does not simply {times.rstrip('s')}." for r in R if r["step"]) + (f" The cheapest changes from {a['title']} to {b['title']}." if a and a["title"] != b["title"] else ""), "items": R, "from": u, "to": v, "assumed": not known}
@tool("weights_set", "What matters to him in a choice, each with a weight, and what it must have", RS, "write", {"words": T}, need=["words"], hear=[r"what matters(?: to me| to us)?(?: is|:) (?P<words>.+)", r"my weights(?: are|:) (?P<words>.+)"])
def weights_set(ctx, words):
    must = [norm(m) for m in re.findall(r"must have ([^,;.]+)", words, re.I)]; W = {("price" if re.search(r"price|cost|cheap", k, re.I) else norm(k)): int(v) for k, v in re.findall(r"([a-z][a-z ]*?) (\d+)", re.sub(r"must have [^,;.]+", "", words), re.I)}
    if not W and not must: raise Refused("Say it like: what matters is price 5, booking 3, must have export.", "bad_input")
    store.meta("weights", {"w": W, "must": must}); return {"say": "Noted. " + ", ".join(f"{k} counts {v}" for k, v in W.items()) + (f". It must have {' and '.join(must)}" if must else "") + ".", "weights": W, "must": must}
@tool("option_choose", "Score the choices with his own weights; one that lacks something he must have is out", RS, "read", hear=[r"help me (?:choose|pick|decide(?: on)?) (?:a |an |the |between )?(?:provider|service|vendor|option|tool|one|these|them)s?"])
def option_choose(ctx):
    L, m = options(), store.meta("weights")
    if not m: raise Refused("What matters to you? Say for example: what matters is price 5, booking 3, must have export.", "bad_input")
    u, _ = usage(); C_ = {o["id"]: cost(o, u) for o in L}; out = [(o, [f for f in m["must"] if o["features"].get(f) is not True]) for o in L]; dead = [(o, x) for o, x in out if x]; ok = [o for o, x in out if not x]; lo, hi = min((c for i, c in C_.items() if c is not None), default=0), max((c for c in C_.values() if c is not None), default=0); top = sum(m["w"].values()) or 1
    part = lambda o: {k: round(w * ((1 if hi == lo else (hi - C_[o["id"]]) / (hi - lo)) if C_[o["id"]] is not None else 0) if k == "price" else w * (o["features"].get(k) is True), 2) for k, w in m["w"].items()}; S = sorted(({"id": o["id"], "kind": "option", "title": o["title"], "parts": (p := part(o)), "score": round(sum(p.values()) / top * 100)} for o in ok), key=lambda r: -r["score"]); close = len(S) > 1 and S[0]["score"] - S[1]["score"] < 8
    gone = "".join(f" Out: {o['title']}, it has no {' and no '.join(x)}" + (" (only on Enterprise)" if any(isinstance(o["features"].get(f), str) for f in x) else "") + "." for o, x in dead)
    if not S: return {"say": f"None of them has everything you must have.{gone} Drop one of the musts, or look for another one.", "items": [], "out": [o["title"] for o, _ in dead]}
    return {"say": f"With your weights: " + "; ".join(f"{r['title']} {r['score']} of 100 (" + ", ".join(f"{k} {v:g} of {m['w'][k]}" for k, v in r["parts"].items()) + ")" for r in S[:4]) + "." + (" The first two are too close to call: take the one you can leave more easily." if close else f" {S[0]['title']} comes first.") + gone + " It is your choice; say: save our final choice.", "items": S, "best": S[0]["id"], "close": close, "out": [o["title"] for o, _ in dead]}
@tool("choice_save", "Save the final choice: why, on what evidence, what it assumes, whose it is and when to look again", RS, "write", {"what": T, "why": T, "revisit": T}, hear=[r"save (?:our|my|the) final (?:choice|decision)(?:: ?(?P<what>.+?))?(?:,? because (?P<why>.+?))?(?:,? (?:look|check|revisit) again (?P<revisit>.+))?$"])
def choice_save(ctx, what="", why="", revisit=""):
    o = next(iter(X.named(what, ("option",)) if what else X.pointed("this one", ("option",)) or []), None); pick = None
    if not o and not what:
        r = call("option_choose", {}, ctx["agent"])
        if not r["ok"] or not r.get("best"): raise Refused("What did you choose? Say: save our final choice: Acme, because it can export.", "bad_input")
        o, pick = store.get(r["best"]), r
    u, known = usage(); m = store.meta("weights") or {}; W = clock.at(revisit, dt.datetime.now().astimezone()) if revisit else None; again = (W.start.date() if W else dt.date.today() + dt.timedelta(90)).isoformat(); name = o["title"] if o else what; ev = [x for x in [o and o["url"], *(url_say(s) for s in (sources() if now_on() else [])[:4])] if x]; as_ = {"price": o and [o["price"], o["per"]], "features": o and o["features"], "usage": u} if o else {}
    d = store.put("decision", {"title": f"We chose {name}", "why": why or (f"{pick['items'][0]['score']} of 100 with your weights" + (f"; must have {', '.join(m['must'])}" if m.get("must") else "") if pick else "No reason was given."), "evidence": ev, "owner": "you", "assumes": as_, "option": o and o["id"], "revisit": again, "said": today()}, key=f"choice:{name.lower()}", by="owner", source="said")
    if o: store.link(d["id"], o["id"], "about")
    return {"say": f"Saved: {d['title']}. Why: {d['why']}{'' if d['why'].endswith('.') else '.'} Evidence: {', '.join(ev) or 'none on file, so it stands on your word'}. " + (f"It assumes {n_(u['seats'], 'person').replace('persons', 'people')}, {u['units']:,} jobs a month and ${o['price']:,.2f} per {o['per']}. If one of these changes, I say so. " if o and o["price"] is not None else "") + f"I bring it up again {day(iso(again))}.", "id": d["id"], "revisit": again}
@tool("choices_check", "Look whether what our choices stand on is still true", RS, "read", hear=[r"(?:are|is) (?:our|my|the) (?:final )?(?:choices?|decisions?) still (?:right|good|valid|true)"])
def choices_check(ctx):
    N = []; u, _ = usage(); L = [d for d in store.find("decision", scope="real", limit=1000) if d.get("assumes")]
    for d in L:
        a, o = d["assumes"], store.get(d.get("option") or ""); why = []
        if o and [o["price"], o["per"]] != a["price"]: why.append(f"the price was ${a['price'][0]:,.2f} per {a['price'][1]} and is ${o['price']:,.2f} per {o['per']} now")
        if o: why += [f"it no longer has {f}" for f, v in a["features"].items() if v is True and o["features"].get(f) is not True]
        why += [f"{'we were' if k != 'units' else 'it was for'} {a['usage'][k]:,} {'people' if k != 'units' else 'jobs a month'} and it is {u[k]:,} now" for k in ("seats", "units") if u[k] != a["usage"][k]]
        if why or d["revisit"] <= today(): N.append({"id": d["id"], "title": d["title"], "why": why or [f"you wanted to look at it again on {d['revisit']}"]})
    return {"say": " ".join(f"{x['title']}: look at it again, because {' and '.join(x['why'])}. The old reason stays on record." for x in N) if N else f"{n_(len(L), 'choice')} on file. What they stand on is unchanged." if L else "No choice with its reasons is on file yet.", "again": N}
def rechecks(now=None):
    """once a day: a choice whose ground moved, a report whose day has come"""
    t = now or time.time()
    if t - (store.meta("rechecks.at") or 0) < DAY / 2: return
    store.meta("rechecks.at", t); told = set(store.meta("rechecks.told") or [])
    for x in choices_check({"agent": "jarvis"})["again"]:
        if (k := f"{x['id']}:{x['why'][0]}") not in told: told.add(k); missions.tell(f"{x['title']}: look at it again, because {x['why'][0]}.", x["id"])
    for r in store.find("recheck", status="open", limit=100):
        if r["due"] <= dt.date.fromtimestamp(t).isoformat(): out = recheck(r); missions.tell(out["say"], r["id"])
    store.meta("rechecks.told", sorted(told)[-500:])
missions.TICKS.append(rechecks)


# ------------------------------------------------------------------ questions, risks, evidence
@tool("niche_research", "Start research on a niche: who buys, the bet, how we judge it, and what would prove it wrong", RS, "write", {"niche": T, "campaign": T}, hear=[r"research (?:me )?(?P<niche>(?:a |another )?new (?:agency )?niche|the .+? niche|.+? as an? (?:new )?niche)"])
def niche_research(ctx, niche="", campaign=""):
    from agency.os import leads as L
    C_ = [c for c in store.find("campaign", scope="real", status="active", limit=20) if c.get("audience")]; pick = store.get(campaign) if campaign else None; kinds = {" ".join(sorted(bag(c["audience"]))): c for c in C_}
    if not pick and len(kinds) > 1: V = list(kinds.values())[:4]; raise Refused(f"Your goals point at different people: {' and '.join(c['audience'] + ' (' + c['title'] + ')' for c in V)}. For which one is this niche?", "which", slot="campaign", choices=[{"id": c["id"], "kind": "campaign", "title": f"{c['audience']} ({c['title']})"} for c in V])
    pick = pick or (C_[0] if C_ else None); g = collections.Counter(x.get("trade") for x in store.find("lead", scope="real", limit=5000) if x.get("trade") and x.get("offer")); name = re.sub(r"^(?:the|a|an|another|new)\s+|\s+(?:niche|as an? (?:new )?niche)$", "", niche, flags=re.I).strip(); name = "" if re.fullmatch(r"(?:new )?(?:agency )?(?:niche)?", name, re.I) else name; guess = not name; name = name or (g.most_common(1)[0][0] if g else (L.profile().get("trades") or ["home services"])[0]); n = g.get(name, 0); buyer = f"{(pick or {}).get('audience') or 'The owner'} in {name}" if pick else f"The owner of a small {name} business who answers the phone alone"
    crit = ["at least 40 such businesses in reach", "at least 5 of 20 looked at have a fault we can prove", "one public sign that they pay for this (a job post, a competitor's price)", "we can deliver it in 7 days from what we already have"]; r = store.put("research", {"title": f"Niche: {name}", "question": f"Is {name} worth a month of our work?", "buyer": buyer, "hypothesis": f"{name.capitalize()} businesses lose requests because their website does not work on a phone, and pay $1,500 to fix it.", "wrong_if": "fewer than 5 of 20 have a fault we can prove, or nobody answers 20 honest emails", "criteria": crit, "gaps": [{"text": c, "impact": 3 if i < 2 else 2, "how": h, "minutes": t} for i, (c, h, t) in enumerate(zip(crit, ("count them on the map", "look at 20 home pages", "search job posts and price pages", "one trial page"), (20, 40, 30, 120)))], "status": "open", "campaign": pick and pick["id"]}, key=f"niche:{name.lower()}", by=ctx["agent"]); store.meta("research_now", r["id"])
    return {"say": f"{name.capitalize()}" + (" (my pick: " + (f"{n} of our leads there have a proven fault" if n else "it is the first trade in our profile") + ")" if guess else "") + f". Who buys: {buyer}. The bet: {r['hypothesis']} We judge it by: {'; '.join(crit)}. It is wrong if {r['wrong_if']}. So far we have {n_(n, 'business')} with a proven fault there. Next: look at 20 home pages, about 40 minutes of my time.".replace("businesss", "businesses"), "id": r["id"], "buyer": buyer, "criteria": crit, "hypothesis": r["hypothesis"]}
@tool("gap_note", "Write down something we still need to know", RS, "write", {"text": T, "how": T}, need=["text"], hear=[r"we (?:still )?(?:need to|don'?t) know (?P<text>.+?)(?:,? (?:we can )?(?:find out|check) by (?P<how>.+))?$"])
def gap_note(ctx, text, how=""):
    r = now_on() or store.put("research", {"title": "Open questions", "question": "", "gaps": [], "status": "open"}, key="open questions", by="owner"); store.put("research", {"gaps": [*(r.get("gaps") or []), {"text": text, "how": how, "impact": 2, "minutes": 30 if how else None}]}, id=r["id"], by="owner"); return {"say": f"Noted as open: {text}.", "id": r["id"]}
@tool("gaps_show", "What we still need to know: the most important first, each with the cheapest way to find out", RS, "read", hear=[r"what do we (?:still|yet)? ?(?:need to|have to|not) know(?: yet)?", r"what (?:is|are) (?:the )?(?:still )?(?:missing|open) (?:in|for) (?:this|the|our) research"])
def gaps_show(ctx):
    r = now_on(); G = [g for g in (r or {}).get("gaps") or [] if not g.get("done")]
    if not r: raise Refused("There is no open research. Say: research a new agency niche.", "not_ready")
    if not G: return {"say": f"Nothing is open in \"{r['title']}\".", "items": []}
    K = lambda g: (re.sub(r"\W+", " ", (g.get("how") or "").lower()).strip() or g["text"].lower()); by = collections.defaultdict(list); [by[K(g)].append(g) for g in G]; L = sorted(({"texts": [g["text"] for g in v], "how": v[0].get("how") or "", "impact": max(g["impact"] for g in v) + .5 * (len(v) - 1), "minutes": max((g.get("minutes") or 0) for g in v) or None} for v in by.values()), key=lambda x: (-x["impact"], x["minutes"] or 999)); two = [x for x in L if len(x["texts"]) > 1]
    return {"say": f"{n_(len(G), 'thing')} open in \"{r['title']}\". " + " ".join(f"{i}. {' and '.join(x['texts'])}: " + (f"{x['how']}" + (f", about {x['minutes']} minutes" if x["minutes"] else "") if x["how"] else "nobody has said yet how to find out") + "." for i, x in enumerate(L[:5], 1)) + (f" One step answers {len(two[0]['texts'])} of them at once ({two[0]['how']}), so do it once." if two else ""), "items": L}
@tool("plan_risks", "What could make a plan fail: what it takes for granted, and what evidence would show it", RS, "read", {"what": T}, hear=[r"what (?:could|might|would|can) make (?P<what>(?:this|the|our|my) .+?) fail", r"what (?:could|can|might) go wrong (?:with|in) (?P<what>.+)"])
def plan_risks(ctx, what="this plan"):
    r = it(what, ("research", "plan", "campaign", "note", "project", "mission"), "plan")[0]; E = [e for k in ("evidence", "source") for e in store.find(k, scope="real", limit=2000)]; S = [s.strip(" -•*") for s in re.split(r"(?<=[.!?])\s+|\n+", " ".join(str(r.get(k) or "") + "\n" for k in ("text", "notes", "hypothesis", "goal", "offer", "why"))) if len(s.strip()) > 10] + [str(a.get("text", a) if isinstance(a, dict) else a) for a in r.get("assumptions") or []]; hard = [s for s in S if re.search(r"\b(?:will|should|assum|expect|need|every|always|all|enough|by \w+day|per (?:week|month)|\$?\d)", s, re.I) and not re.search(r"\b(?:might|maybe|could|perhaps|worr|afraid|fear|what if)\b", s, re.I)]; soft = [s for s in S if re.search(r"\b(?:might|maybe|could|perhaps|worr|afraid|fear|what if)\b", s, re.I)]
    ev = lambda s: next((e for e in E if len(bag(s) & bag(f"{e.get('fact', '')} {e.get('title', '')} {e.get('text', '')}")) >= max(2, len(bag(s)) // 2)), None); how = lambda s: "ask the person who has to do it" if re.search(r"\b(?:client|they|he|she|team|maya|partner)\b", s, re.I) else "count it on a small part first" if re.search(r"\d", s) else "find one case where it was really so"; H = [{"text": s, "evidence": (e := ev(s)) and url_say(e), "check": "" if e else how(s)} for s in hard[:8]]
    if not H and not soft: return {"say": f"\"{r['title']}\" names nothing it depends on, so I cannot say what would break it. Write down what has to be true for it to work.", "items": [], "worries": []}
    bare = [h for h in H if not h["evidence"]]
    return {"say": f"\"{r['title']}\" takes {n_(len(H), 'thing')} for granted, {len(bare)} without evidence. " + " ".join(f"{i}. \"{cut(h['text'], 120)}\" If that is not so, it fails. Check: {h['check']}." for i, h in enumerate(bare[:4], 1)) + "".join(f" \"{cut(h['text'], 80)}\" has evidence: {h['evidence']}." for h in H if h["evidence"])[:300] + (f" Only a worry so far, nothing on file shows it: \"{cut(soft[0], 120)}\"" + (f" and {len(soft) - 1} more" if len(soft) > 1 else "") + ". Do not plan around it before something points to it." if soft else ""), "items": H, "worries": soft}
WEAK = re.compile(r"reddit|quora|facebook|tiktok|x\.com|twitter|medium\.com|blogspot|wordpress\.com|youtube|forum", re.I)
@tool("finding_note", "Write down one finding with the sources it stands on", RS, "write", {"text": T, "sources_": {"type": "array"}}, need=["text"], hear=[r"(?:our |the )?finding(?: is|:) (?P<text>.+)"])
def finding_note(ctx, text, sources_=None):
    r = now_on() or store.put("research", {"title": "Findings", "question": "", "gaps": [], "status": "open"}, key="findings", by="owner"); S = sources_ or [s["id"] for s in talked(("source",))]; store.put("research", {"findings": [*(r.get("findings") or []), {"text": text, "sources": S}]}, id=r["id"], by="owner"); return {"say": f"Noted, standing on {n_(len(S), 'source')}.", "id": r["id"]}
@tool("evidence_page", "The evidence on one page: findings first, each with its links, weak ones marked", RS, "write", {"what": T}, hear=[r"summari[sz]e (?:the |our |all )?evidence(?: (?:on|in) (?:one|a) page)?", r"(?:write|make) (?:the |an? )?evidence page"])
def evidence_page(ctx, what=""):
    r = now_on()
    if not r: raise Refused("There is no research open to sum up.", "not_ready")
    F = r.get("findings") or [{"text": s.get("fact") or cut((s.get("text") or s["title"]).split("\n")[0], 160), "sources": [s["id"]]} for s in sources()[:8]]
    if not F: raise Refused("Nothing is found yet.", "not_ready")
    def weigh(f): S = [s for x in f["sources"] if (s := store.get(x)) and not s["gone"]]; weak = [s for s in S if WEAK.search(s.get("url") or "") or not when_of(s) or s.get("old")]; hosts = {web.host(s["url"]) for s in S if s.get("url")}; return {"text": f["text"], "links": [url_say(s) for s in S], "how": "no source" if not S else "one weak source" if len(S) == 1 and weak else "one source" if len(hosts) == 1 and len(S) >= 1 else "weak sources" if len(weak) == len(S) else f"{len(hosts)} separate sources"}
    W = [weigh(f) for f in F]; bad = [w for w in W if w["how"] in ("no source", "one weak source", "weak sources")]; good = [w for w in W if w not in bad]; row = lambda w: f"- {w['text'].rstrip('.')}. ({w['how']}: {', '.join(w['links']) or 'none'})"; G = [g["text"] for g in r.get("gaps") or [] if not g.get("done")]
    text = f"# {r['title']}\n\n" + (f"Question: {r['question']}\n\n" if r.get("question") else "") + "## What we found\n" + "\n".join(map(row, good) if good else ["- Nothing that stands on good evidence yet."]) + ("\n\n## Weak: do not decide on these\n" + "\n".join(map(row, bad)) if bad else "") + ("\n\n## Still open\n" + "\n".join(f"- {g}" for g in G[:5]) if G else "") + f"\n\nRead {today()}."
    b = store.put("brief", {"title": f"Evidence: {r['title']}", "text": text, "type": "evidence"}, key=f"evidence:{r['id']}", by=ctx["agent"]); store.link(b["id"], r["id"], "about"); return {"say": f"One page: {n_(len(W), 'finding')}. " + (good[0]["text"].rstrip(".") + f" ({good[0]['how']}). " if good else "") + "".join(f"Careful: \"{cut(w['text'], 90)}\" hangs on {w['how']}. Nothing should be decided on it alone. " for w in bad[:2]) + (f"{n_(len(G), 'question')} still open." if G else ""), "brief": b["id"], "text": text, "items": W, "weak": len(bad)}
@tool("client_words", "The words clients really use, from approved notes, counted once per client", RS, "read", hear=[r"(?:what|which) (?:words|phrases|language) do (?:our |my |the )?(?:clients|customers|callers|people) use"])
def client_words(ctx):
    R = [r for k in ("call", "note", "inquiry", "comment") for r in store.find(k, scope="real", limit=2000) if text_ok(r)]; by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in R:
        w = [x for x in re.findall(r"[a-z']+", str(r.get("text") or r.get("message") or "").lower())]; who = r["client"] or r.get("name") or r["id"]
        for n in (3, 2):
            for i in range(len(w) - n + 1):
                g = w[i:i + n]
                if g[0] in STOP or g[-1] in STOP or sum(x not in STOP and len(x) > 2 for x in g) < 2: continue
                by[" ".join(g)][who].append(r["id"])
    if len(R) < 2: raise Refused("There are not enough approved notes yet.", "not_ready")
    people = {r["client"] or r.get("name") or r["id"] for r in R}; c = collections.Counter(r["client"] or r.get("name") or r["id"] for r in R); top, k = c.most_common(1)[0]; L = sorted(((g, len(v), sum(map(len, v.values()))) for g, v in by.items() if len(v) > 1), key=lambda x: (-x[1], -x[2], -len(x[0]))); L = list(itertools.islice((x for i, x in enumerate(L) if not any(x[0] in y[0] and x[0] != y[0] and y[1] >= x[1] for y in L[:i + 12])), 8)); lone = sorted(((g, sum(map(len, v.values()))) for g, v in by.items() if len(v) == 1 and top in v and sum(map(len, v.values())) > 2), key=lambda x: -x[1]); big = k > len(R) / 2 and len(people) > 1
    return {"say": f"From {n_(len(R), 'approved note')} of {len(people)} people. " + ("Said by more than one: " + "; ".join(f"\"{g}\" ({p} people)" for g, p, _ in L[:5]) + "." if L else "No phrase comes from more than one of them yet.") + (f" One client wrote {k} of the {len(R)} notes, so I count people, not notes" + (f"; \"{lone[0][0]}\" is only their word" if lone else "") + "." if big else ""), "items": [{"phrase": g, "people": p, "times": t, "from": sorted({i for v in by[g].values() for i in v})[:6]} for g, p, t in L], "notes": len(R), "people": len(people), "one_dominates": big}
def text_ok(r): return bool(r.get("text") or r.get("message")) and r.get("approved") is not False and r.get("type") not in ("terms", "chat") and not re.search(r"guide|voice|popular terms", r.get("title", ""), re.I)
@tool("sites_compare", "Compare public websites: what they promise, what they ask visitors to do, what they sell for how much", RS, "write", {"sites": T}, hear=[r"compare (?:these |the )?(?:\w+ )?(?:public )?(?:web)?sites?(?:: ?| )?(?P<sites>(?:\S+\.\S+[, and]*)+)?"])
def sites_compare(ctx, sites=""):
    U = [web.url_of(x) for x in re.split(r"[,\s]+", sites or "") if web.url_of(x)] or [s["url"] for s in (talked(("source", "option", "lead")) or [o for o in store.find("option", scope="real", limit=6)] or sources())[:3] if s.get("url")]
    if len(U) < 2: raise Refused("Which sites? Say their addresses in the sentence.", "bad_input")
    out = []
    for u in U[:4]:
        try: a = web.read(u); b = web.read(u) if a["prices"] else a
        except Refused as e: out.append({"url": u, "why": str(e)}); continue
        if not a["ok"]: out.append({"url": u, "why": f"it answers with an error ({a['status']})"}); continue
        mine = a["prices"] != b["prices"] or bool(re.search(r"\b(?:your (?:personal|special|exclusive) (?:price|offer)|price (?:for|based on) (?:you|your)|prices? (?:may )?var(?:y|ies) by|based on your (?:location|visit|history)|log ?in to see)\b", a["text"], re.I)); out.append({"url": u, "name": a["site"] or web.host(u), "promise": a["h"][0] if a["h"] else a["title"], "about": a["about"], "asks": a["buttons"][:4], "prices": [] if mine else a["prices"][:4], "personal": mine, "read": today()})
        store.put("source", {"title": a["title"] or u, "url": u, "publisher": a["site"] or web.host(u), "published": a["published"], "retrieved": today(), "about": "comparison", "text": a["text"][:8000], "print": a["print"], "copy": True, "access": "public"}, key=u, source=u, by=ctx["agent"])
    ok = [o for o in out if "why" not in o]
    if not ok: raise Refused("None of them could be read: " + "; ".join(f"{web.host(o['url'])}: {o['why']}" for o in out), "not_ready")
    return {"say": " ".join(f"{o['name']}: promises \"{cut(o['promise'], 80)}\", asks to {', '.join(o['asks'][:3]) or 'do nothing clear'}, " + ("shows a price that changes with the visitor, so I do not use it" if o["personal"] else f"prices {', '.join(o['prices'])}" if o["prices"] else "no price on the page") + "." for o in ok) + "".join(f" {web.host(o['url'])} could not be read: {o['why']}." for o in out if "why" in o) + " Only the first page of each, read today.", "items": out}
@tool("demand_watch", "Watch what buyers in a niche ask for: dated requests, each counted once wherever it is posted", RS, "write", {"niche": T}, hear=[r"(?:watch|look out|keep an eye out) for demand (?:in|for) (?P<niche>.+)"])
def demand_watch(ctx, niche="this niche"):
    r = now_on(); name = (r or {}).get("title", "").replace("Niche: ", "") if re.fullmatch(r"(?:this|the|that) niche", niche, re.I) else niche
    if not name: raise Refused("Which niche?", "bad_input")
    w = bag(name); L = [o for o in store.find("opportunity", scope="real", limit=3000) if w & bag(f"{o['title']} {o.get('text', '')}")] + [i for i in store.find("inquiry", scope="real", limit=1000) if w & bag(f"{i.get('message', '')} {i.get('title', '')}")]; g = collections.defaultdict(list); key = lambda o: " ".join(sorted(bag(o["title"]))) + "|" + str(o.get("client") or o.get("name") or "").lower(); [g[key(o)].append(o) for o in L]; one = [min(v, key=lambda o: str(o.get("posted") or o["made"])) for v in g.values()]; twice = {o["id"]: len(g[key(o)]) for o in one if len(g[key(o)]) > 1}; c = collections.Counter(n for o in one for n, rx in SAME if re.search(rx, f"{o['title']} {o.get('text', '')} {o.get('message', '')}", re.I)); when = lambda o: str(o.get("posted") or time.strftime("%Y-%m-%d", time.localtime(o["made"])))[:10]; one.sort(key=when, reverse=True)
    s = store.put("saved_search", {"title": f"New: demand in {name}", "f": {"q": name, "kind": "opportunity,inquiry"}, "only": {}, "seen": [o["id"] for o in L], "on": True, "project": None}, key=f"watch:demand:{name.lower()}", by="owner")
    return {"say": f"I watch for {name}. {n_(len(one), 'request')} so far" + (": " + "; ".join(f"{when(o)} {cut(o['title'], 70)}" + (f" (on {twice[o['id']]} sites, counted once)" if o["id"] in twice else "") for o in one[:4]) if one else "") + "." + (f" They keep asking for {', '.join(f'{k} ({n})' for k, n in c.most_common(3) if n > 1)}." if any(n > 1 for n in c.values()) else "") + " You hear from me when a new one comes in, not when an old one is posted again.", "items": [{"id": o["id"], "title": o["title"], "day": when(o), "copies": twice.get(o["id"], 1)} for o in one], "watch": s["id"], "need": dict(c)}
CLOSE = re.compile(r"\b(?:(?:my |our )?(?:friends?|family)|my (?:mom|mum|dad|brother|sister|coworkers?|colleagues?|followers|clients?)|our (?:clients?|customers|followers))\b", re.I)
@tool("idea_test", "A small honest test for a business idea: whom to ask, what counts as yes, when to stop, what it may cost", RS, "write", {"idea": T, "people": T}, hear=[r"how (?:could|can|do|should) (?:we|i) (?:validate|test|check) (?P<idea>(?:this|the|my|our) (?:business )?idea|.+? idea)(?: with (?P<people>.+))?"])
def idea_test(ctx, idea="this idea", people=""):
    r = None if len(bag(re.sub(r"\b(?:business )?idea\b", "", idea))) > 1 else it(re.sub(r"(?:business )?idea", "", idea), ("note", "research", "campaign", "project"), "idea")[0]; name = r["title"] if r else idea; ppl = people or str((r or {}).get("people") or ""); bias = CLOSE.search(ppl) or CLOSE.search(str((r or {}).get("text") or "")); price = next(iter(re.findall(r"\$\s?[\d,]+", str((r or {}).get("text") or ""))), "")
    t = store.put("experiment", {"title": f"Test: {name}", "type": "idea", "ask": "20 people who have the problem and do not know us", "counts": f"they pay a deposit{' on ' + price if price else ''} or book a date; \"nice idea\" counts as no", "yes_if": 3, "of": 20, "no_if": "fewer than 3 of 20", "cost": 0, "most": 25, "days": 14, "status": "planned", "bias": bias and bias[0]}, key=f"idea:{name.lower()}", by=ctx["agent"]); lo, hi = spread(3, 20)
    return {"say": f"{name}: one page that says what it is and what it costs, shown to 20 people who have the problem and do not know you. What counts: {t['counts']}. Go on if 3 or more of 20 do it. Stop if fewer do. Two weeks, $0, at most $25. 3 of 20 still only means between {lo:.0%} and {hi:.0%} of such people, so it opens a second round, not a business." + (f" Do not ask {bias[0]}: people who like you say yes to be kind. Their answers do not count here." if bias else "") + " Nothing is sent until you say so.", "id": t["id"], "yes_if": 3, "of": 20, "most": 25, "biased": bool(bias)}
@tool("recheck_later", "Look at a report's sources again on a day, and keep the version from today", RS, "write", {"what": T, "when": T}, hear=[r"(?:re-?check|check|review|look at) (?P<what>(?:this|the|that|our) (?:report|research|page|brief|comparison|evidence)) (?:again )?(?P<when>(?:next|in|on|every) .+)"])
def recheck_later(ctx, what="this report", when="next month"):
    b = it(what, ("brief", "research"), "report")[0]; w = clock.at(when, dt.datetime.now().astimezone()); d = w.start.date() if w else None
    if re.search(r"next month", when): t = dt.date.today(); y, m = (t.year + (t.month == 12), t.month % 12 + 1); d = dt.date(y, m, min(t.day, 28))
    if not d or d <= dt.date.today(): raise Refused("Say a day in the future.", "bad_input")
    S = [{"id": s["id"], "title": s["title"], "url": s["url"], "print": s.get("print", ""), "text": s.get("text", "")[:12000]} for s in (sources() if not b.get("links") else [x for u in b["links"] for x in store.find("source", url=u, limit=1)]) if s.get("url")]; r = store.put("recheck", {"title": f"Check again: {b['title']}", "of": b["id"], "rev_kept": b["rev"], "was": b.get("text", ""), "sources": S, "due": d.isoformat(), "status": "open"}, key=f"recheck:{b['id']}", by="owner"); store.link(r["id"], b["id"], "about")
    return {"say": f"On {day(d)} I read the {n_(len(S), 'source')} of \"{b['title']}\" again and tell you what changed. Today's version is kept.", "id": r["id"], "due": r["due"]}
AFTER = None      # tools_flag2.restate: which findings of the report hang on a page that changed
def recheck(r):
    same, new, gone, news = [], [], [], {}
    for s in r["sources"]:
        try: x = web.read(s["url"])
        except Refused as e: gone.append((s["title"], str(e))); news[s["url"]] = None; continue
        (gone.append((s["title"], f"error {x['status']}")) if not x["ok"] else same.append(s["title"]) if x["print"] == s["print"] else new.append((s["title"], next((l for l in x["text"].split("\n") if l not in s["text"] and len(l) > 12), ""))))
        if not x["ok"] or x["print"] != s["print"]: news[s["url"]] = x["text"] if x["ok"] else None
    store.put("recheck", {"status": "done", "result": {"same": same, "changed": [t for t, _ in new], "gone": [t for t, _ in gone]}}, id=r["id"], by="jarvis"); t = r["title"].replace("Check again: ", "")
    return {"say": f"I read the sources of \"{t}\" again: {len(same)} unchanged" + (f", {len(new)} changed" + "".join(f". {a}: \"{cut(l, 120)}\"" for a, l in new[:2]) if new else "") + (f". Gone: {', '.join(f'{a} ({w})' for a, w in gone[:3])}; what we read then is kept" if gone else "") + "." + (AFTER(r["of"], news) if AFTER and news else "") + " The old version of the report is untouched.", "same": same, "changed": [a for a, _ in new], "gone": [a for a, _ in gone], "id": r["id"]}
@tool("recheck_now", "Read a report's sources again now", RS, "write", {"what": T}, hear=[r"(?:re-?check|check) (?P<what>(?:this|the|that|our) (?:report|research|brief|comparison)) (?:again )?now"])
def recheck_now(ctx, what=""):
    r = next(iter(store.find("recheck", status="open", limit=1)), None)
    if not r: raise Refused("No report is set to be checked again.", "not_ready")
    return recheck(r)
