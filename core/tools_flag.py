"""One short sentence, a whole job: paid work with a first picture, the change from a call, the feed problem, may we launch, the work from this call, tidy this project, close the day,
where the money really came from, take it or not. Each looks at the records first, says where every line is from, prepares, and leaves the last step to him.
The second half (research, rescue, inbox, handing over, back online): core/tools_flag2.py"""
import collections, datetime as dt, hashlib, json, os, pathlib, re, time
from . import context, missions, store, tools, tools_accounts as A, tools_org as O, when as clock
from .context import one
from .tools import Refused, tool
from .tools_trade import ready as trade_ready

T = {"type": "string"}; AG, PLAN, PROJ, ME, G, DAY = "Agency", "Planning", "Projects and coding", "Missions and memory", "Markets and money", 86400
n_ = A._n; fn = lambda name: tools.TOOLS[name]["fn"]
MAYBE = re.compile(r"\b(?:maybe|might|perhaps|could|possibly|not sure|thinking (?:about|of)|some ?day|later on|if we|what if|would be nice|a guess|roughly|around \$)\b", re.I)
WANT = re.compile(r"\b(?:wants?|needs?|asked (?:for|us)|would like|please|should|has to|must|add|change|replace|move|make)\b", re.I)
LATER = re.compile(r"\b(?:(?:wants?|needs?|would like|asked|prefers?|would rather|has|have)\b[^.!?]{0,40}\b(?:think (?:about )?(?:it|this)|think it over|sleep on it|decide|talk (?:it|this|to|with)|ask (?:her|his|their|the) (?:partner|boss|wife|husband|accountant))\b|(?:decides?|decision|answer)\b[^.!?]{0,20}\b(?:later|after|next|in|once|when)\b|gets? back to (?:us|me)|(?:puts?|holds?) (?:it|this|off|on hold)\b[^.!?]{0,20}|hold off|not (?:right now|ready|yet)\b|not before\b|wait(?:s|ing)? (?:until|till|with)|lets? (?:us|me) know)", re.I)
said = lambda t: [x.strip(" -*•\t") for x in re.split(r"(?<=[.!?])\s+|\n+", t or "") if len(x.strip(" -*•\t")) > 3]
def join(L): L = [str(x) for x in L]; return L[0] if len(L) == 1 else ", ".join(L[:-1]) + f" and {L[-1]}" if L else ""
def cut(t, n=120): t = re.sub(r"\s+", " ", str(t or "")).strip(); return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"
def nice(x): return f"{x:%A, %B} {x.day}"
def person(c): return next((x for x in store.find("contact", scope="real", limit=5000) if c and x["client"] == c), None)
def firm(c):
    """the client's own record; made from the contact when a call was the first sign of them"""
    r = next(iter(store.find("company", scope="real", slug=c, limit=1)), None) if c else None; p = person(c)
    return r or (store.put("company", {"name": p.get("company") or p["name"], "title": p.get("company") or p["name"], "slug": c, "trade": p.get("trade", ""), "stage": "client", "phone": p.get("phone", ""), "email": p.get("email", "")}, key=c, client=c, by="edith", source=p["id"]) if p else None)
def call_of(who=""):
    """the call he means: on the screen, or this person's last one. Two people with that name who both called = one question"""
    if who.startswith("call_") and (r := store.get(who)): return r
    if not who and (P := context.pointed("this call", ("call",))): return P[0]
    L = sorted((c for c in store.find("call", scope="real", limit=2000)), key=lambda c: str(c.get("at") or c.get("start") or ""), reverse=True)
    if who:
        n = re.sub(r"'s$", "", who).strip().lower(); C = [c for c in store.find("contact", scope="real", limit=5000) if n in (c.get("name", "").lower(), c.get("name", "-").split(" ")[0].lower(), c.get("company", "").lower())]; own = {c["client"] for c in C if c["client"]}; L = [c for c in L if c["client"] in own]
        if len({c["client"] for c in L}) > 1: context.which(who, [c for c in C if c["client"] in {x["client"] for x in L}], "who")
    if not L: raise Refused(f"I have no call{' with ' + who if who else ''} on record. Log it first: say what was said, or paste the text.", "bad_input")
    return L[0]
def words_of(c): return c.get("text") or c.get("note") or ""
def split_call(c):
    """what was agreed, what was only a thought, what we promised, what they asked for -> each a list of their own sentences"""
    S_ = said(words_of(c)); ours = re.compile(r"\b(?:i|we)(?: have|'ve)? (?:promised|will|'ll|agreed to send|am going to)\b|\bi(?:'ll| will)\b", re.I); later = [s for s in S_ if LATER.search(s) and not ours.search(s)]; maybe = [s for s in S_ if MAYBE.search(s) and s not in later]; firm_ = [s for s in S_ if s not in maybe and s not in later]; wants = [s for s in firm_ if WANT.search(s) and not ours.search(s)]
    return {"maybe": maybe + (wants if later else []), "promised": [s for s in firm_ if ours.search(s)], "wants": [] if later else wants, "rest": [s for s in firm_ if not ours.search(s) and not WANT.search(s)], "later": later}          # later = they decide another day: then what they would like is a thought too
def plan(c):
    """the work a call really asks for -> [{"title", "why", "due", "said"}]: our promises, what they asked for, and asking again when they wanted to decide later"""
    from . import tools_call as K
    q = split_call(c); f = firm(c["client"]); name = (f or {}).get("name") or missions.name(c); out = []; base = dt.datetime.fromisoformat(c["began"]) if c.get("began") else A._now()
    for x in q["promised"]:
        what = re.sub(r"^(?:and |so )?(?:i|we)(?: have|'ve)? ?(?:promised|will|'ll|agreed to)(?: to)?(?: send| make| give)?\s+", "", x, flags=re.I).strip(" ."); w = clock.at(x, base); L = K.days_of(x, base); d = (c.get("settled") or {}).get(x); out.append({"title": f"{name}: {what}", "why": f"Promised on the call: {cut(x)}", "due": d or (w.start.isoformat(timespec="minutes") if w else L[0][0].isoformat() if L else ""), "said": x})
    for x in q["wants"]: out.append({"title": f"{name}: {cut(re.sub(r'^(?:she|he|they|maya) (?:wants?|needs?|would like) ', '', x, flags=re.I), 110)}", "why": f"Asked for on the call: {cut(x)}", "due": "", "said": x})
    for x in q["later"][:1]: m = re.search(r"\b(" + "|".join(clock.MONTHS) + r")\b(?! \d)", x, re.I); L = K.days_of(x, base) or ([(clock._month(m[1].lower(), 1, None, base.date()), m[1])] if m else []); out.append({"title": f"{name}: ask what they decided", "why": f"They wanted to decide later: {cut(x)}", "due": L[0][0].isoformat() if len(L) == 1 else "", "said": x})
    return out
def price_said(c):
    """an amount both agreed on, or None; a "maybe $400" never counts"""
    for s in said(words_of(c)):
        if not MAYBE.search(s) and (m := re.search(r"\b(?:agreed(?: on| to)?|accepted|settled on|the price is|price of|for a total of|said yes to)\b[^$]{0,40}\$\s?([\d,]+)", s, re.I)): return int(m[1].replace(",", "")), s
    return None
def mine(c, words, title, why, due="", room="agency"):
    """one task for this piece of work: the open one that says the same, else a new one tied to the call"""
    W = {w for w in context.words(words) if len(w) > 3}; best = max(((len(W & set(context.words(t["title"]))), t) for t in store.find("task", scope="real", limit=3000) if t.get("status") != "done" and c["client"] and t["client"] == c["client"] and not (due and t.get("due") and t["due"][:10] != due[:10])), key=lambda x: x[0], default=(0, None))          # another day = another promise
    t = best[1] if best[0] >= 2 else store.put("task", {"title": title[:160], "status": "open", "due": due, "why": why[:200], "room": room}, key=f"{c['id']}:{hashlib.sha1(title.lower().encode()).hexdigest()[:10]}", client=c["client"], source=c["id"], by="edith"); store.link(t["id"], c["id"], "from"); return t


# ------------------------------------------------------------------ paid work while he is away: the check and the first picture (the search itself: tools_income.income_mission)
@tool("paid_check", "Check the best paid work once more: open, real pay, rules, deadline; closed ones stay out", "Research", "read", {"which": T})
def paid_check(ctx, which=""):
    from . import tools_income as I
    L = [I.pick(which)] if which else I.ranked(); shut = [r for r in store.find("opportunity", scope="real", limit=1000) if r not in L and (r["status"] != "open" or r["deadline"] and r["deadline"] < I.day())]; good = [r for r in L if not r["missing"]] or L
    if not good: raise Refused("No open paid work passes the rules" + (f"; {n_(len(shut), 'request')} {'is' if len(shut) == 1 else 'are'} closed" if shut else "") + ". I write to nobody.", "not_ready")
    r = good[0]; return {"say": f"The strongest open one: {r['title']} for {r['payer'] or 'a client who is not named'}, pay {r['pay']}, {'until ' + r['deadline'] if r['deadline'] else 'no deadline written'}. {'Money: ' + r['funded'] + '. ' if isinstance(r.get('funded'), str) and r['funded'] else ''}" + (f"Still to ask: {join(r['missing'])}. " if r["missing"] else "It passes every rule. ") + (f"Left out because closed: {join(cut(x['title'], 60) for x in shut[:3])}." if shut else ""), "id": r["id"], "closed": [x["id"] for x in shut], "items": [r]}


WEB = re.compile(r"\b(?:web ?sites?|web ?pages?|landing|home ?page|wordpress|shopify|webflow|squarespace|wix|redesign|storefront)\b", re.I)
@tool("paid_preview", "Make a private first picture for one piece of paid work and put it beside the draft", "Research", "write", {"which": T}, need=["which"])
def paid_preview(ctx, which):
    from agency.os import sections, studio
    from . import tools_income as I
    r = I.pick(which); d = next(iter(store.find("draft", key=f"proposal:{r['id']}", limit=1)), None) or next((x for x in store.linked(r["id"], kind="draft")), None)
    if r["status"] != "open": raise Refused(f"{r['title']} is closed. I prepare nothing for it.", "denied")
    if not WEB.search(f"{r['title']} {r['text']}"): return {"say": f"{r['title']} is not about a page, so a picture of one would prove nothing. The draft stands alone.", "path": "", "draft": d and d["id"]}
    name = r["payer"] or "your project"; style = sections.style_for(f"{r['title']} {r['text'][:600]}"); p = sections.enrich({"title": name, "name": name, "style": style, "mark": f"First sketch made for {name}, not their official site", "facts": {}, "sections": sections.starter(style)}); f = store.home() / "previews"; f.mkdir(exist_ok=True, mode=0o700)
    f = f / f"{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:40] or 'sketch'}-{r['id'][-6:]}.html"; f.write_text(sections.render(p, lambda k: None, "preview"), "utf-8"); from .tools_sales import shot; pic = shot(f.as_uri())
    if d: store.put("draft", {"preview": str(f), "picture": pic, "attachments": [{"name": pathlib.Path(x).name, "path": x} for x in (pic, str(f)) if x]}, id=d["id"], by=ctx["agent"])
    return {"say": f"A private first sketch for {name} is beside the draft" + (", with a phone picture of it" if pic else "") + ". It is a file on this computer: nobody can open it until you send it.", "path": str(f), "picture": pic, "draft": d and d["id"]}


# ------------------------------------------------------------------ from a call to the website
TOWN = r"[A-Z][a-z]+(?:[ -][A-Z][a-z]+)?"
ADD = re.compile(rf"(?:add|adds|added|wants?|needs?|include|with|and) ({TOWN}(?:(?:, (?:and )?| and | & ){TOWN})*) (?:added |included |put |as well |too )*(?:to|in|into|on) (?:the |our |her |his |their )?(?:service area|map|list of towns|towns)")
towns = lambda t: [x.strip() for x in re.split(r",\s*(?:and\s+)?|\s+and\s+|\s*&\s*", t) if x.strip()]
def areas(client): from agency.os import calls; return ((calls.client_brief(client, "real") or {"facts": {}})["facts"].get("areas") or {}).get("value") or []


@tool("improve_site", "Turn what a client asked for on a call into a new private version of their page, tested, with a follow-up draft", AG, "write", {"who": T}, hear=[r"^(?:make|do|build|handle|work in) the (?:improvements?|changes?|updates?) (?P<who>[\w'&. -]+?) (?:requested|asked for|wants|wanted|asked)(?: on the call)?$"])
def improve_site(ctx, who=""):
    from agency.os import studio
    c = call_of(who); cl = c["client"]; f = firm(cl); p = person(cl)
    if not f: raise Refused("I do not know whose call that is. Who was it?", "which", slot="who", want="text")
    q = split_call(c); s = studio.create(cl); r0 = studio.page_of(s)["rev"]; done, left = [], []
    for w in q["wants"]:
        new = [t for m in ADD.finditer(w) for t in towns(m[1]) if t not in areas(cl)]
        if new: now = [*areas(cl), *new]; studio.change(cl, {"areas": now}, "real", None, c["id"], {"areas": w}, (p or {}).get("name", "")); done.append(f"{join(new)} {'is' if len(new) == 1 else 'are'} in the service area: {join(now)}"); rest = re.sub(r"^(?:(?:she|he|they|we|also|and|with|please|the client)\b[\s,]*)+|\b(?:and|with)\s*$", "", ADD.sub(" ", w).strip(" .,"), flags=re.I).strip(" .,"); w = rest if len(rest.split()) > 1 else ""
        if w: left.append(w)
    t = tools.call("form_build", {"site": s["id"]}, ctx["agent"]); form = t["ok"] and "still one request" in t["say"]; v = studio.page_of(s); fin = tools.call("site_final", {"site": s["id"]}, ctx["agent"]); path = str(store.home() / "sites" / cl / "previews" / f"version-{v['rev']}.html"); path = path if os.path.exists(path) else next((str(x) for x in (store.home()).rglob(f"version-{v['rev']}.html")), ""); from .tools_sales import shot; pic = shot(pathlib.Path(path).as_uri()) if path else ""
    k = mine(c, " ".join([*q["promised"], *q["wants"]]), f"{f['name']}: show the new version of the page", f"Asked on the call: {cut(q['wants'][0]) if q['wants'] else cut(words_of(c))}", str(c.get("due") or "")); store.link(s["id"], c["id"], "from"); first = (p or {}).get("name", "").split(" ")[0]
    d = store.put("draft", {"type": "mail", "title": f"Your page: what changed", "to": (p or {}).get("email", ""), "body": f"Hi{' ' + first if first else ''},\n\nHere is what I changed after our call:\n" + "\n".join(f"- {x}." for x in done or ["Nothing yet that you can see"]) + ("\n\nThe request form is on the page and a test request arrived." if form else "") + ("\n\nTo look at together:\n" + "\n".join(f"- {x}" for x in left) if left else "") + "\n\nI can show you the phone version whenever it suits you.\n", "status": "draft", "sent": False, "attachments": [{"name": "phone.png", "path": pic}] if pic else []}, key=f"improve:{c['id']}", client=cl, source=c["id"], by="edith"); [store.link(d["id"], x["id"], "about") for x in (c, k, s)]
    store.put("task", {"next": "Look at the preview, then send the follow-up yourself"}, id=k["id"], by="edith")
    return {"say": f"From the {c['title'][0].lower() + c['title'][1:]}: " + (f"{join(done)}. " if done else "nothing I could change by myself. ") + f"The page went from version {r0} to {v['rev']}, only you can see it. " + ("The form is tested: one request arrives once. " if form else f"The form test did not end well: {cut(t['say'])} ") + (f"Not done by me, because it needs an eye: {'; '.join(left)}. " if left else "") + (f"Left out, only a thought: {'; '.join(q['maybe'])} " if q["maybe"] else "") + "The follow-up is a draft; nothing is sent.", "site": s["id"], "rev": v["rev"], "before": r0, "task": k["id"], "draft": d["id"], "preview": path, "picture": pic, "done": done, "left": left, "form": form, "items": [k, d, s], "open": "/" + O.PAGE["agency"]}


@tool("area_fix", "Put the service area right everywhere at once: page, drafts, posts, project", AG, "write", {"towns": T, "client": T}, need=["towns"], hear=[r"^(?:no,? |actually,? )?(?:correct (?:the )?service area(?: to|:)?|(?:the |her |his |their |maya's )?service area (?:is|should be|has to be|must be)) (?P<towns>[A-Z][\w ,&-]+?)(?:,? not [\w ,]+)?$"])
def area_fix(ctx, towns, client=""):
    from agency.os import calls, studio
    s = store.get(client) if missions.ID.fullmatch(client or "") else None; cl = (s or {}).get("client") or (context.project() or {}).get("client") or next((x["client"] for x in store.find("site", scope="real", limit=1)), ""); new = globals()["towns"](towns); old = areas(cl)
    if not cl: raise Refused("For which client?", "which", slot="client", want="text")
    if not old and not store.find("site", client=cl, limit=1): raise Refused("There is no page for this client yet, so there is no service area to correct.", "bad_input")
    r = studio.change(cl, {"areas": new}, "real", None, "", {"areas": "You corrected it"}, "you"); gone = [t for t in old if t not in new]; was = calls.listed(old); L = [d for d in store.find("draft", scope="real", client=cl, limit=500) if d.get("status") not in ("sent", "stopped", "replaced", "approved")]
    for d in L:                                           # the follow-up says it in other words than the page's own list
        f = lambda t: t.replace(was, calls.listed(new)) if was else t
        for k in ("body", "text", "subject"):
            if d.get(k) and f(d[k]) != d[k]: d = store.put("draft", {k: f(d[k])}, id=d["id"], by="owner")
    text = lambda d: "\n".join(str(d.get(k) or "") for k in ("subject", "body", "text")); L = [store.get(d["id"]) for d in L]; page = studio.html(next(iter(store.find("site", client=cl, scope="real", limit=1)))["id"]) if store.find("site", client=cl, scope="real", limit=1) else ""; bad = [missions.name(d) for d in L if any(re.search(rf"\b{re.escape(t)}\b", text(d)) for t in gone)]; has = [d for d in L if calls.listed(new) in text(d)]; ok = all(t in page for t in new) and not any(re.search(rf"\b{re.escape(t)}\b", page) for t in gone)
    return {"say": f"The service area is {join(new)}" + (f", without {join(gone)}" if gone else "") + f". I read it again everywhere: the page {'shows it' if ok else 'does NOT show it yet'}, {n_(len(has), 'draft')} {'says' if len(has) == 1 else 'say'} it" + (f"; still the old one in {join(bad)}" if bad else ", none says the old one") + ". What you approved before is untouched.", "areas": new, "page": ok, "drafts": [d["id"] for d in has], "stale": bad, "did": r["did"]}


# ------------------------------------------------------------------ the shared feed problem
def fresh(js, e, limit, src=""):
    """could the bot see a price young enough at that moment? -> (yes, age in seconds or None, the price); prices that arrived later are not used"""
    from .tools_trade import reads
    Q = [q for q in js if q["type"] == "quote" and q["at"] <= e["at"] and (q.get("seen") or q["at"]) <= e["at"] and reads(e, q["instrument"], q["source"]) and (e["data"].get("feed") or not src or q["source"] == src)]; q = max(Q, key=lambda q: q["at"], default=None); age = e["at"] - q["at"] if q else None; return age is not None and age <= limit, age, q


@tool("feed_case", "The shared feed problem as one case: who was blind, the first bad decision replayed, a repair task with its test", G, "write", {}, ready=trade_ready, hear=[r"^(?:explain|look into|investigate|what (?:is|was)|what's) (?:the |this |our )?(?:shared )?(?:price |data )?feed (?:problem|incident|outage|trouble|gap)$"])
def feed_case(ctx):
    from . import tools_trade as X
    js = X.J(); lim = X.F()[1].LIMITS["quote_gap_s"]; r = fn("feed_hurt")(ctx)
    if not r["hit"]: return {**r, "case": None}
    real = [g for g in X.gaps(js) if g[4] * 60 > lim]; i, s, a, b, mins, hit = max(real, key=lambda g: (len(g[5]), g[3])); S = [e for e in X.signals(js) if (e["bot"], e["strategy"]) in {tuple(k) for k in r["hit"]} and a <= e["at"] <= b]; bad = [e for e in S if e["type"] == "decision" and not fresh(js, e, lim, s)[0]]; first = min(bad, key=lambda e: e["at"], default=None); good = [e for e in js if e["type"] == "decision" and e not in bad and fresh(js, e, lim, s)[0]][-5:]
    base = {**r, "feed": [i, s], "minutes": mins, "first": first and first["decision"]}
    if not first: return {**base, "say": r["say"] + " No bot opened a trade on an old price in that time, so there is nothing to repair.", "case": None}
    ok, age, q = fresh(js, first, lim, s); p = X.F()[5].usd; name = f"No new trade when the {i} price is older than {round(lim / 60)} minutes"
    k = store.put("check", {"title": name, "rule": "feed age", "limit_s": lim, "must_hold": [e["decision"] for e in bad], "must_pass": [e["decision"] for e in good], "status": "failed", "text": f"Without the rule {n_(len(bad), 'trade')} opened on an old price.", "feed": [i, s]}, key=f"feed-age:{i}", by="friday"); t = store.put("task", {"title": f"Repair: {name[0].lower() + name[1:]}", "status": "open", "due": "", "why": f"{first['bot']} decided {first['decision']} on a price that was {age / 60:.0f} minutes old" if age else f"{first['bot']} decided {first['decision']} without any price", "next": "Say: run the feed test. Then the change goes to a branch; the bot itself is not touched here.", "room": "trading"}, key=f"feed-age:{i}:repair", by="friday", source=k["id"]); store.link(t["id"], k["id"], "test"); ran = feed_test(ctx)
    return {**base, "say": r["say"] + f" Replayed: at {X.at(first['at'])} {first['bot']} opened {first['decision']}" + (f" on a price from {X.at(q['at'])}, {age / 60:.0f} minutes old ({q['data'].get('price')})" if q else " with no price at all on record") + f". The repair is one rule: {name[0].lower() + name[1:]}. " + ran["say"] + " It is on your list as a repair; no bot was changed.", "case": k["id"], "task": t["id"], "price": q and q["data"].get("price"), "age_s": age, "test": ran, "items": [t, k]}


@tool("feed_test", "Run the test for the feed repair on the recorded trades", G, "write", {}, hear=[r"^(?:run|repeat|show) (?:the |that )?feed test(?: again)?$"])
def feed_test(ctx):
    from . import tools_trade as X
    k = next((c for c in store.find("check", limit=50) if c.get("rule") == "feed age"), None)
    if not k: raise Refused("There is no feed test yet. Say: explain the shared feed problem.", "not_ready")
    js = X.J(); D = {e["decision"]: e for e in js if e["type"] == "decision"}; hold = [d for d in k["must_hold"] if d in D and not fresh(js, D[d], k["limit_s"], k["feed"][1])[0]]; go = [d for d in k["must_pass"] if d in D and fresh(js, D[d], k["limit_s"], k["feed"][1])[0]]; ok = len(hold) == len(k["must_hold"]) and len(go) == len(k["must_pass"]); store.put("check", {"status": "ready" if ok else "failed", "ran": time.time()}, id=k["id"], by="friday")
    return {"say": f"The test on the recorded trades: with the rule {len(hold)} of {len(k['must_hold'])} bad ones are held back and {len(go)} of {len(k['must_pass'])} healthy ones still go through{', so the rule is right for this case' if ok else ': not right yet'}.", "good": ok, "held": hold, "passed": go}


# ------------------------------------------------------------------ may this go live
@tool("launch_ok", "Say if a site can go live: agreed work, your approval, pictures, tests, the address; safe gaps are closed, the decision is yours", AG, "write", {"site": T}, hear=[r"^(?:can|could|should|may|are) we (?:launch|publish|ship|go live with|ready to launch) (?P<site>this site|the site|this website|the website|it|this page|this)(?: now| today| yet)?$", r"^is (?P<site>this site|the site|this website|the website|this page) ready(?: to (?:launch|go live|publish))?$"])
def launch_ok(ctx, site=""):
    from agency.os import studio
    from .tools_sites import site as site_
    s = site_("" if re.match(r"(?:this|the|it)\b", site) else site); p = studio.page_of(s); rev = p["rev"]; ap = (s["approved"] or {}).get("rev"); c = studio.check(s["id"]); pr = next((x for x in store.find("project", scope="real", client=s["client"], limit=20) if x.get("scope_lines")), None); fixed, no, yes_ = [], [], []
    form = next((x for x in p["sections"] if x["type"] == "form"), None)
    if form: t = tools.call("form_build", {"site": s["id"]}, ctx["agent"]); (fixed if t["ok"] and "still one request" in t["say"] else no).append("the form is tested, one request arrives once" if t["ok"] and "still one request" in t["say"] else f"the form test failed: {cut(t['say'])}")
    else: no.append("the page has no request form, so a visitor cannot answer")
    yes_.append(f"agreed work: {n_(len(pr['scope_lines']), 'line')} on record ({pr['title']})") if pr else no.append("no agreed scope is on record, so I cannot say if it is all there")
    used = [x[k] for x in p["sections"] for k in ("image", "image2") if x.get(k)]; get = studio.picture(s["client"], "real"); norights = [u for u in used if not (get(u) or {}).get("rights") or re.search(r"unknown|review only|not cleared", (get(u) or {}).get("rights", ""), re.I)]; (no.append(f"no rights on record for {join(norights)}") if norights else yes_.append(f"{n_(len(used), 'picture')} with rights" if used else "no pictures that need rights"))
    faults = [f for f in c["faults"] if "rights on record" not in f]; (no.append(f"the check found: {'; '.join(cut(f, 90) for f in faults[:3])}") if faults else yes_.append(f"the page check: {c['checked']} points, no fault")); red = [k for k in store.find("check", limit=100) if k.get("status") == "failed" and k["client"] == s["client"]]; no += [f"a test failed: {k['title']}" for k in red[:2]]
    if c["missing"]: no.append(f"the client has to confirm: {join([m if isinstance(m, str) else str(m) for m in c['missing']][:4])}")
    if form and not s.get("to"): no.append("the form has no live address yet")
    if ap == rev: yes_.append(f"your approval is for exactly this version ({rev})")
    else: no.append(f"your approval is for version {ap}, and this is version {rev}: it does not count for this one" if ap else f"nobody has approved version {rev} yet")
    go = not no; since = [v["note"] for v in studio.versions(s["id"]) if ap and v["rev"] > ap]
    b = store.put("brief", {"title": f"May {s['title']} go live? Version {rev}", "type": "launch", "text": "\n".join([f"# May {s['title']} go live?", f"Version {rev}, {nice(dt.date.today())}", "", "## Ready", *[f"- {x}" for x in [*yes_, *fixed]], "", "## Not ready", *([f"- {x}" for x in no] or ["- Nothing."])]), "site": s["id"], "rev": rev, "go": go}, key=f"launch:{s['id']}", client=s["client"], by="edith", source=s["id"])
    say = (f"Yes, version {rev} can go live. Publishing it is your step. " if go else f"Not yet: {n_(len(no), 'thing')}. " + "; ".join(x[0].upper() + x[1:] for x in no[:5]) + ". ") + (f"New since your approval: {'; '.join(since[:4])}. " if since and ap != rev else "") + f"Fine: {'; '.join([*yes_, *fixed])}. " + ("" if go else f"The version that is out stays as it is. " if ap else ""); only = ap != rev and len(no) == 1
    return {"say": say.strip() + (f" Only your yes to version {rev} is missing. Shall I put it in front of you?" if only else ""), "go": go, "blocks": no, "ready": yes_, "fixed": fixed, "approved": ap, "rev": rev, "brief": b["id"], "items": [b, s], **({"ask": {"tool": "site_approve", "args": {"site": s["id"], "rev": rev}, "yes": {}}} if only else {})}


# ------------------------------------------------------------------ the work from this call
@tool("call_work", "Turn a call into its work: promises as tasks, a project brief, a price draft and a review, thoughts kept apart", AG, "write", {"who": T}, hear=[r"^(?:handle|do|take care of|sort out|prepare) (?:the |all (?:the )?)?(?:work|things|tasks|to-?dos|follow-?up) from (?:this|the|that|my)(?: last)? call(?: with (?P<who>.+))?$"])
def call_work(ctx, who=""):
    from . import tools_call as K
    c = call_of(who); q = split_call(c); cl = c["client"]; f = firm(cl); p = person(cl); name = (f or {}).get("name") or missions.name(c); W = plan(c)
    if x := next(iter(K.settle(c)), None): return fn("call_end")(ctx, c["id"])                       # a day that can mean two days: asked first
    T_ = list({t["id"]: t for t in (mine(c, x["said"], x["title"], x["why"], x["due"]) for x in W)}.values())
    if q["later"]: return {"say": f"{name}: {n_(len(T_), 'task')} ({join([cut(t['title'], 60) for t in T_[:3]])}). They decide later, so there is no brief, no quote and no price." + (f" Not agreed: {' '.join(q['maybe'][:3])}" if q["maybe"] else ""), "tasks": [t["id"] for t in T_], "brief": None, "draft": None, "agreed": False, "deferred": q["later"], "thoughts": q["maybe"], "items": T_[:4]}
    price = price_said(c); from .tools_sales import HOURS; got = [(t, h) for s in q["wants"] for rx, t, h in HOURS if re.search(rx, s, re.I)]; book = json.loads((pathlib.Path(tools.__file__).resolve().parent.parent / "agency" / "pricebook.json").read_text("utf-8")); pk = book["packages"][0]; cost = price[0] if price else pk["setup"]; src = f"agreed on the call: “{cut(price[1])}”" if price else f"the price book, {pk['name']}: no price was agreed on the call"
    b = store.put("brief", {"title": f"Project brief: {name}", "type": "project", "text": "\n".join([f"# {name}: what we do", f"From: {missions.name(c)}, {str(c.get('at') or c.get('start') or '')[:10]}", "", "## They asked for", *([f"- {x}" for x in q["wants"]] or ["- Nothing clear."]), "", "## We promised", *([f"- {x}" for x in q["promised"]] or ["- Nothing."]), "", "## Price", f"- ${cost:,} ({src})", "", "## Only a thought, not agreed and not in the work", *([f"- {x}" for x in q["maybe"]] or ["- Nothing."])])}, key=f"work:{c['id']}", client=cl, by="edith", source=c["id"])
    first = (p or {}).get("name", "").split(" ")[0]; d = store.put("draft", {"type": "mail", "title": f"Quote for {name}", "to": (p or {}).get("email", ""), "body": f"Hi{' ' + first if first else ''},\n\nThank you for the call. This is what I understood:\n" + "\n".join(f"- {x}" for x in q["wants"] or ["[what you asked for]"]) + f"\n\nPrice: ${cost:,}, {book['deposit_pct']}% to start and the rest at launch, then ${pk['monthly']} a month.\n{book['revision_rounds']} rounds of changes are included.\n\nIs that right for you?\n", "status": "draft", "sent": False, "price": cost, "price_from": src}, key=f"quote:{c['id']}", client=cl, source=c["id"], by="edith"); [store.link(d["id"], x["id"], "from") for x in (c, b)]
    due = min((t["due"] for t in T_ if t.get("due")), default=""); rv, note = None, ""
    try: note = A._need_calendar(); F = A.free(30, 7); end = dt.datetime.fromisoformat(due).timestamp() if due else 9e12; spot = next((x for x in reversed(F) if x[0] < end - 3600), F[0] if F else None); rv = tools.call("event_plan", {"title": f"Look over the work for {name}", "start": A._iso(spot[0]), "minutes": 30, "text": f"Brief and quote: {b['title']}"}, ctx["agent"]) if spot else None
    except Refused as e: note = f" No review time: {e}"
    return {"say": f"{name}: {n_(len(T_), 'task')} ({join([cut(t['title'], 60) for t in T_[:3]])}), the brief and a quote of ${cost:,} ({'agreed on the call' if price else 'from the price book, because no price was agreed'}). " + (f"Not agreed, so it is in none of them: {' '.join(q['maybe'])} " if q["maybe"] else "") + (f"A review is ready to put in your calendar: {rv['say'].split(': ', 1)[-1].split('.')[0]}. " if rv and rv["ok"] else "") + "Nothing is sent." + note, "tasks": [t["id"] for t in T_], "brief": b["id"], "draft": d["id"], "price": cost, "agreed": bool(price), "thoughts": q["maybe"], "review": rv and rv.get("draft"), "files": (rv or {}).get("files") or [], "items": [*T_[:4], b, d]}


# ------------------------------------------------------------------ tidy one project and keep the way back
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
COPY = re.compile(r"\bcopy\b|\(\d+\)|\bduplicate\b|-\d$| \d$", re.I)
KINDS = (("documents", r"\.(?:md|txt|docx?|pdf|rtf|pages)$"), ("tables", r"\.(?:csv|xlsx?|numbers|tsv)$"), ("pictures", r"\.(?:png|jpe?g|webp|heic|svg|gif)$"), ("web and code", r"\.(?:html?|css|js|ts|py|json)$"))


@tool("project_sort", "Look through one project folder, group the exact copies, write a plan you can undo, and save a shortcut to come back", PROJ, "write", {"project": T}, hear=[r"^(?:organi[sz]e|tidy(?: up)?|clean up|sort)(?: up)? (?P<project>this project|the project|my project|[\w &'-]+ project)(?: folder)?(?: and (?:make it easy to (?:resume|come back to|pick up)|save (?:a|the) shortcut))?$"])
def project_sort(ctx, project=""):
    from .tools_mac import workspace
    q = re.sub(r"\bproject\b", "", project).strip(); p = context.project() if q.lower() in ("", "this", "the", "my") else one("project", q)
    if not p: raise Refused("Which project?", "which", slot="project", want="text")
    f = pathlib.Path(workspace(p)); F = [x for x in sorted(f.rglob("*")) if x.is_file() and not x.is_symlink() and not any(q.startswith(".") or q in ("node_modules", "Duplicates") for q in x.relative_to(f).parts)][:5000]; kinds = collections.Counter(next((k for k, rx in KINDS if re.search(rx, x.name, re.I)), "other") for x in F); by = collections.defaultdict(list); [by[x.stat().st_size].append(x) for x in F if x.stat().st_size]; same = collections.defaultdict(list); [same[sha(x)].append(x) for L in by.values() if len(L) > 1 for x in L]
    moves = []; code = (f / ".git").exists()
    for h, L in same.items():
        if len(L) < 2 or code and any(re.search(r"\.(?:py|js|ts|css|html?|json)$", x.name) for x in L): continue      # twins inside a code project belong there
        keep = min(L, key=lambda x: (bool(COPY.search(x.stem)), len(x.relative_to(f).parts), len(x.name), x.stat().st_mtime)); moves += [{"from": str(x.relative_to(f)), "to": f"Duplicates/{x.name}", "sha": h, "size": x.stat().st_size, "same_as": str(keep.relative_to(f))} for x in L if x != keep]
    for i, m in enumerate(moves): m["to"] = m["to"] if m["to"] not in [x["to"] for x in moves[:i]] and not (f / m["to"]).exists() else f"Duplicates/{pathlib.Path(m['to']).stem} {i + 1}{pathlib.Path(m['to']).suffix}"
    P = store.put("tidy", {"title": f"Tidy {p['title']}", "project": p["id"], "folder": str(f), "moves": moves, "status": "planned", "stamp": hashlib.sha256(json.dumps(moves, sort_keys=True).encode()).hexdigest()[:16]}, key=f"tidy:{p['id']}:{hashlib.sha256(json.dumps(moves, sort_keys=True).encode()).hexdigest()[:8]}", client=p["client"], by=ctx["agent"]); newest = sorted(F, key=lambda x: -x.stat().st_mtime)[:4]
    r = store.put("routine", {"title": f"{p['title']} workspace", "steps": [missions.step("open", "project_open", {"project": p["id"]}, say=f"Open {p['title']}"), missions.step("back", "where_now", {}, ["open"], any=True, say="Say where it stands", may=True)], "params": {}, "hidden": [], "needs": [], "project": p["id"], "from": None, "goal": f"Open {p['title']} and go on"}, key=f"{p['title'].lower()} workspace", client=p["client"], by=ctx["agent"]); store.link(r["id"], p["id"], "about"); a = tools.call("project_sort_go", {"plan": P["id"], "stamp": P["stamp"]}, ctx["agent"]) if moves else {}
    return {"say": f"{p['title']}: {n_(len(F), 'file')} ({join([f'{n} {k}' for k, n in kinds.most_common()]) or 'empty'}). " + (f"{n_(len(moves), 'exact copy', 'exact copies')}: {'; '.join(m['from'] + ' is the same as ' + m['same_as'] for m in moves[:3])}. After your OK they go to the folder Duplicates in the project; one sentence brings them back, nothing is deleted. " if moves else "No file is there twice, so I move nothing. ") + f"To come back later say: run {r['title']}. It opens the folder and tells you where it stands; the newest file is {newest[0].name if newest else 'none yet'}.", "plan": P["id"], "moves": moves, "kinds": dict(kinds), "routine": r["id"], "approval": a.get("approval"), "items": [r]}


def shift(P, back=False):
    """rename inside the project folder only; a file that is not what the plan saw stays where it is"""
    f = pathlib.Path(P["folder"]); ok, skip = [], []
    for m in P["moves"]:
        a, b = (f / m["to"], f / m["from"]) if back else (f / m["from"], f / m["to"])
        if back and not m.get("done"): continue
        why = "is gone" if not a.is_file() or a.is_symlink() else "something else has that name now" if b.exists() else "changed since you saw the plan" if sha(a) != m["sha"] else ""
        if why: skip.append(f"{a.relative_to(f)} ({why})"); continue
        b.parent.mkdir(parents=True, exist_ok=True); os.rename(a, b); m["done"] = not back; ok.append(m["from"])
    return ok, skip
@tool("project_sort_go", "Move the exact copies of one project into its folder Duplicates, as in the plan you saw", PROJ, "ask", {"plan": T, "stamp": T}, need=["plan", "stamp"])
def project_sort_go(ctx, plan, stamp):
    P = store.get(plan)
    if not P or P["kind"] != "tidy" or P["stamp"] != stamp or P["status"] != "planned": raise Refused("That is not the plan you saw any more. Ask me to organize the project again.", "denied")
    ok, skip = shift(P); store.put("tidy", {"moves": P["moves"], "status": "done", "skipped": skip}, id=P["id"], by="owner"); return {"say": f"{n_(len(ok), 'copy', 'copies')} moved to Duplicates." + (f" Left where it was: {'; '.join(skip)}." if skip else "") + " Say: put the copies back, and they are where they were.", "moved": ok, "skipped": skip, "plan": P["id"]}
@tool("project_sort_back", "Put the copies of the last tidy-up back where they were", PROJ, "write", {}, hear=[r"^(?:put|bring|move) (?:the |those |all )?(?:copies|duplicates|files) back$", r"^undo (?:the |that )?(?:tidy(?:-| )?up|project (?:tidy|sort)|organizing)$"])
def project_sort_back(ctx):
    P = next(iter(store.find("tidy", status="done", limit=1)), None)
    if not P: raise Refused("No copies were moved, so there is nothing to put back.", "bad_input")
    ok, skip = shift(P, True); store.put("tidy", {"moves": P["moves"], "status": "undone"}, id=P["id"], by="owner"); d = pathlib.Path(P["folder"]) / "Duplicates"; d.is_dir() and not any(d.iterdir()) and d.rmdir(); return {"say": f"{n_(len(ok), 'file')} back in the old place." + (f" Not moved: {'; '.join(skip)}." if skip else ""), "back": ok, "skipped": skip}


# ------------------------------------------------------------------ the end of the day
@tool("close_out", "Close out the workday: what got done, what still runs, drafts, and a real time for tomorrow's first thing", PLAN, "write", {}, hear=[r"^(?:close out|wrap up|finish off) (?:my |the |this )?(?:work ?day|day|work)(?: for today)?$", r"^(?:i'm|i am) done (?:for today|for the day|working)$"])
def close_out(ctx):
    from .tools_work import today0
    d0 = today0(); D = [t for t in store.find("task", scope="real", status="done", limit=500) if t["at"] >= d0]; M = [m for m in store.find("mission", scope="real", limit=300) if m["source"] != "schedule"]; fin = [m for m in M if m["status"] == "done" and m["at"] >= d0]; run = [m for m in M if m["status"] in missions.OPEN]; wait = [m for m in run if any(s["status"] == "waiting" for s in m["steps"])]; r = fn("day_close")(ctx); day = dt.date.fromisoformat(r["day"]); first = r.get("task"); slot, note = None, ""
    try:
        note = A._need_calendar(); lo = dt.datetime.combine(day, dt.time(8)).astimezone().timestamp(); F = [x for x in A.free(50, 14) if x[0] >= lo and dt.datetime.fromtimestamp(x[0]).date() == day]; x = F[0] if F else None
        if x: slot = tools.call("event_plan", {"title": f"Focus: {first['title'] if first else 'first thing'}"[:120], "start": A._iso(max(x[0], lo)), "minutes": 50}, ctx["agent"]); store.put("handoff", {"focus_at": A._iso(max(x[0], lo)), "focus_draft": slot.get("draft")}, id=r["handoff"]["id"], by=ctx["agent"])
        else: note += f" {nice(day)} has no free 50 minutes, so I set no time."
    except Refused as e: note = f" No time set: {e}"
    head = (f"Done today: {join([cut(t['title'], 60) for t in D[:4]])}. " if D else "") + (f"{n_(len(fin), 'mission')} finished: {join([cut(m['title'], 50) for m in fin[:3]])}. " if fin else "") + (f"{n_(len(run) - len(wait), 'mission')} {'runs' if len(run) - len(wait) == 1 else 'run'} on tonight. " if len(run) > len(wait) else "") + (f"Waiting for you: {join([cut(m['title'], 50) for m in wait[:3]])}. " if wait else "")
    return {**r, "say": (head or "Nothing was ticked off today. ") + r["say"] + (f" The first focus time is ready for your calendar: {clock.say(dt.datetime.fromisoformat(store.get(r['handoff']['id'])['focus_at']).timestamp())}." if slot and slot["ok"] else "") + note, "finished": [t["id"] for t in D], "missions": [m["id"] for m in fin], "running": [m["id"] for m in run], "focus": slot and slot.get("draft"), "files": (slot or {}).get("files") or []}


# ------------------------------------------------------------------ where the money really came from
@tool("money_real", "Where you really made money: cash that arrived, what it cost, what the agents cost, trading apart; open invoices are not income", G, "read", {"when": {"type": "string", "enum": ["", "this week", "last week", "this month", "last month"]}}, hear=[r"^where did (?:we|i) (?:actually|really) (?:make|earn) (?:any |our |my )?money(?: (?P<when>this week|last week|this month|last month))?$", r"^(?:my |the |our )?weekly money review$"])
def money_real(ctx, when=""):
    from . import tools_money as M
    t = M.today(); w = when or "this week"; mon = t - dt.timedelta(t.weekday()); first = t.replace(day=1); lo, hi = {"this week": (mon, t), "last week": (mon - dt.timedelta(7), mon - dt.timedelta(1)), "this month": (first, t), "last month": ((first - dt.timedelta(1)).replace(day=1), first - dt.timedelta(1))}[w]; P = [p for p in M.pays() if lo.isoformat() <= p["date"] <= hi.isoformat() and p["currency"] == "USD"]; ok = M.done(P); pend = [p for p in P if p["status"] == "pending"]; prop = re.compile(r"\b(?:payout|mffu|my ?funded|apex|topstep|kalshi)\b", re.I); aix = re.compile(r"openai|anthropic|claude|chatgpt|elevenlabs|gemini", re.I)
    pay = [p for p in ok if p["cents"] > 0 and prop.search(p["text"])]; B = {q["id"]: b for b in M.bills() for q in b["payments"]}; ag = [p for p in ok if p["cents"] > 0 and p not in pay and (p["id"] in B or p.get("client") or M.side(p)[0] == "business")]; other = [p for p in ok if p["cents"] > 0 and p not in pay and p not in ag]; cost = [p for p in ok if p["cents"] < 0 and M.side(p)[0] == "business"]; ai = [p for p in cost if aix.search(p["text"])]; cost = [p for p in cost if p not in ai]; trade_ = [p for p in cost if prop.search(p["text"])]; cost = [p for p in cost if p not in trade_]; s = lambda L: sum(p["cents"] for p in L); u = M.usd
    billed = sum((store.meta(f"spent:{lo + dt.timedelta(i)}") or {}).get("usd", 0) for i in range((hi - lo).days + 1)); rows = [{"name": "Agency", "in": s(ag), "out": s(cost), "from": [p["id"] for p in [*ag, *cost]]}, {"name": "Trading", "in": s(pay), "out": s(trade_), "from": [p["id"] for p in [*pay, *trade_]]}, {"name": "AI and agents", "in": 0, "out": s(ai) - round(billed * 100), "from": [p["id"] for p in ai]}]; net = sum(r["in"] + r["out"] for r in rows); open_ = [b for b in M.bills() if b["got"] < b["total"]]; try_ = tools.call("results_week", {"when": w}, "friday")
    say = f"{w.capitalize()} ({nice(lo)} to {nice(hi)}): " + ("; ".join(f"{r['name']} {u(r['in'] + r['out'])} ({u(r['in'])} in, {u(-r['out'])} out)" for r in rows if r["in"] or r["out"]) or "no business money moved") + f". Together {u(net)}. " + (f"Also in, not from the business: {u(s(other))}. " if other else "")
    if open_: say += "Not counted, because it is not here yet: " + join([b["client"] + " still owes " + u(b["total"] - b["got"]) for b in open_[:3]]) + ". "
    if pend: say += f"{n_(len(pend), 'payment')} of {u(sum(p['cents'] for p in pend))} still pending, not counted. "
    say += ("On the trading accounts: " + cut(try_["say"].split("): ", 1)[-1], 220) + " " if try_["ok"] else "") + ("" if P else "I have no payment on file for that time: put a bank file in, or tell me.")
    return {"say": say.strip(), "net": net, "rows": rows, "owed": [b["id"] for b in open_], "pending": [p["id"] for p in pend], "from": lo.isoformat(), "to": hi.isoformat(), "items": [store.get(p["id"]) for p in [*ag, *pay, *cost][:6]]}


# ------------------------------------------------------------------ take it or not
@tool("take_it", "Should we take this project: the work, the hours, your free time, the money picture, and another day if it does not fit", AG, "write", {"what": T}, hear=[r"^(?:should|shall|do) (?:we|i) (?:take|accept|do) (?:on )?(?P<what>(?:this|that|the) (?:project|job|client|work|request|brief)|it)(?: on)?$"])
def take_it(ctx, what=""):
    from .tools_sales import HOURS
    from .tools_work import open_, size, due
    P = context.pointed("this one", ("opportunity", "lead", "brief", "deal", "thread")) or [x for x in sorted((r for k in ("opportunity", "deal", "lead", "brief") for r in store.find(k, scope="real", limit=50) if r.get("status", "open") in ("open", "new", "", None, "qualified")), key=lambda r: -r["at"])]
    if not P: raise Refused("Which project? Open the request, or paste what they want.", "bad_input")
    r = P[0]; text = "\n".join(str(r.get(k) or "") for k in ("title", "text", "wants", "note")); got = list(dict.fromkeys((t, h) for rx, t, h in HOURS if re.search(rx, text, re.I))); hrs = sum(h for _, h in got) or r.get("hours") or 0; w = r.get("deadline") and clock.at(str(r["deadline"]), A._now()) or next((x for m in re.finditer(r"\b(?:by|before|until|due|deadline(?: is)?:?|live on)\s+([A-Za-z0-9 ,/-]{3,30})", text) if (x := clock.at(m[1], A._now()))), None); end = w.start.date() if w else None
    fr = tools.call("friday_brief", {}, "friday"); note = A._need_calendar(); T_ = [t for t in open_() if not t.get("owner")]; busy = sum((size(t) or 60) for t in T_ if (due(t) or 0) < time.time() + 28 * DAY) / 60; F = A.free(30, 42); clash = [x for x in [*({"title": e["title"], "at": e["at"]} for e in A.between(A._now(), A._now() + dt.timedelta(days=60)) if e["busy"]), *({"title": t["title"], "at": due(t)} for t in T_ if due(t))] if end and dt.datetime.fromtimestamp(x["at"]).date() == end]
    def fits(day):
        lim = dt.datetime.combine(day, dt.time(18)).timestamp(); return sum(min(b, lim) - a for a, b in F if a < lim) / 3600 - busy
    days = [dt.date.today() + dt.timedelta(i) for i in range(1, 43)]; soon = next((d for d in days if fits(d) >= hrs and d.weekday() < 5 and not any(dt.datetime.fromtimestamp(x["at"]).date() == d for x in clash)), None) if hrs else None; have = fits(end) if end else None; ok = bool(hrs) and (end is None or have >= hrs and not clash)
    if end and not ok and soon and soon <= end: soon = next((d for d in days if d > end and d.weekday() < 5 and fits(d) >= hrs), None)
    verdict = "Yes" if ok else "Not as it stands" if hrs else "I cannot say yet"; why = f"about {hrs:g} hours of work ({join([t for t, _ in got]) or 'as written'})" if hrs else "the request does not say what has to be built"; pay = r.get("pay") or (f"${r['price']:,}" if isinstance(r.get("price"), (int, float)) else "")
    lines = [f"# Should we take “{missions.name(r)}”?", nice(dt.date.today()), "", f"**{verdict}.**", "", "## The work (EDITH)", *([f"- {t}: about {h} hours" for t, h in got] or ["- Not clear yet: ask what has to be there at the end."]), "", "## Your time (JARVIS)", f"- {busy:.0f} hours are promised already", f"- {'Wanted by ' + nice(end) + f': {max(0, have):.0f} free hours until then' if end else 'No deadline is written'}", *([f"- That day is taken: {join([x['title'] for x in clash[:3]])}"] if clash else []), *([f"- It fits by {nice(soon)}"] if soon and not ok else []), "", "## Money (FRIDAY, only read)", f"- {cut(fr['say'], 300)}", f"- Pay as written: {pay or 'not written'}", "", f"Source: {r['kind']} {missions.name(r)}"]
    b = store.put("brief", {"title": f"Take it? {missions.name(r)}"[:140], "type": "decision", "text": "\n".join(lines), "verdict": verdict, "day": dt.date.today().isoformat()}, key=f"take:{r['id']}", client=r["client"], by="jarvis", source=r["id"]); store.link(b["id"], r["id"], "about")
    say = f"{verdict}: {why}. " + (f"They want it by {nice(end)}; until then you have {max(0, have):.0f} free hours after what is promised. " if end else "No deadline is written. ") + (f"{nice(end)} is also the day of {join([x['title'] for x in clash[:2]])}. " if clash else "") + (f"Offer {nice(soon)} instead: then it fits. " if soon and not ok else "" if ok or not hrs else "I see no day in the next six weeks where it fits. ") + (f"Pay as written: {pay}. " if pay else "No pay is written: ask first. ") + "The decision is yours; the page with the numbers is saved." + note
    return {"say": say, "verdict": verdict, "hours": hrs, "free": have, "wanted": end and end.isoformat(), "offer": soon and not ok and soon.isoformat() or None, "clash": [x["title"] for x in clash], "brief": b["id"], "items": [b, r]}
