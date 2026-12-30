"""Try things out before they are real: the what-if desk (X09), one brief in four papers (X12), a pitch that stands on something really seen (X13). Every number says where it stands on: on record, or only assumed. Nothing here is ever counted as money that came in, and nothing is sent."""
import datetime as dt, json, re, statistics as st
from . import context, missions, store, tools, when as clock
from .tools import Refused, tool
from .tools_view import BASE as JOB, money, n_, nice_day

AG = "Agency"; T, O = {"type": "string"}, {"type": "object"}
num = lambda x: float(re.sub(r"[^\d.]", "", str(x)) or 0)


# ------------------------------------------------------------------ X09: what if we had more hours, won more, charged more
FIELD = {"leads": ("Open leads", 0, 500, 1), "win": ("Of 100 leads we win", 0, 100, 1), "price": ("Price of a job", 0, 20000, 50), "hours": ("Hours for a job", 1, 200, 1), "people": ("People", 1, 10, 1), "week": ("Hours each works a week", 1, 60, 1), "cost": ("Outside costs of a job", 0, 20000, 10)}
OPEN = ("new", "ready", "contacted", "talking", "proposal")
def observed():
    """what the records say, and what they do not: {field: value or None}, {field: where it stands on}"""
    L = store.find("lead", scope="real", limit=100000); live = [x for x in L if x.get("stage") in OPEN]; won, lost = (sum(x.get("stage") == s for x in L) for s in ("won", "lost")); ended = won + lost; v, why = {}, {}
    v["leads"], why["leads"] = len(live), "on record"
    v["win"], why["win"] = (round(100 * won / ended), f"on record: {won} of {ended} that ended") if ended >= 5 else (10, f"assumed: only {ended} ended so far" if ended else "assumed: none ended so far")
    P = [num(x["price"]) for k in ("project", "draft") for x in store.find(k, scope="real", limit=500) if x.get("price") and num(x["price"]) and (k == "project" or x.get("type") == "proposal")]; v["price"], why["price"] = (round(st.median(P)), f"on record: the middle of {n_(len(P), 'price')}") if P else (int(JOB["price"]), "assumed")
    by = {}; [by.__setitem__(h.get("project"), by.get(h.get("project"), 0) + (h.get("hours") or 0)) for h in store.find("hours", scope="real", limit=5000) if h.get("project")]; H = [h for h in by.values() if h >= 3]
    v["hours"], why["hours"] = (round(st.median(H)), f"on record: the middle of {n_(len(H), 'job')}") if len(H) >= 2 else (round(JOB["design"] + JOB["build"] + JOB["content"] + JOB["launch"] + JOB["rounds"] * JOB["per_round"]), "assumed")
    v["people"], why["people"] = 1, "assumed"; v["week"], why["week"] = 15, "assumed"
    C = {}; [C.__setitem__(c.get("for"), C.get(c.get("for"), 0) + num(c.get("usd") or c.get("amount") or c.get("cost") or 0)) for c in store.find("cost", scope="real", limit=1000) if c.get("for")]; v["cost"], why["cost"] = (round(st.median(C.values())), f"on record: the middle of {n_(len(C), 'job')}") if C else (None, "missing: no cost is on record")
    return v, why
def result(v, by, today=None):
    """what comes out: jobs we could win, jobs we have the hours for, and the smaller of the two counts"""
    today = today or dt.date.today(); days = max(0, (by - today).days); have = v["people"] * v["week"] * days / 7; can = have / v["hours"]; win = v["leads"] * v["win"] / 100; jobs = min(can, win); income = jobs * v["price"]
    rate = v["leads"] * v["win"] / 100 * v["hours"] / (v["people"] * v["week"]); return {"weeks": round(days / 7, 1), "win": round(win, 1), "can": round(can, 1), "jobs": round(jobs, 1), "stop": "leads" if win < can else "hours", "income": round(income), "spent": None if v["cost"] is None else round(jobs * v["cost"]), "stays": None if v["cost"] is None else round(income - jobs * v["cost"]), "used": round(jobs * v["hours"]), "hours": round(have), "all_by": str(today + dt.timedelta(days=round(rate * 7)))}
SAID = (("win", r"(?:win|close|convert)\D{0,30}?(\d+(?:\.\d+)?) ?(?:%|percent|of (?:a )?(?:100|hundred))"), ("price", r"(?:charge|price|cost(?:s)? them|ask)\D{0,24}?\$ ?([\d,]+)|\$ ?([\d,]+) (?:a|per|for (?:a|each)) (?:job|site|website|page|project)"), ("week", r"(\d+) hours (?:a|per|each) week"), ("people", r"(\d+|two|three|four|five) (?:people|of us|persons|helpers)|(?:hire|had|have|with) (one|two|three) (?:more|helpers?|people)"), ("hours", r"(\d+) hours (?:a|per|for (?:a|each)) (?:job|site|website|page|project)"), ("leads", r"(\d+) (?:more )?(?:open )?leads"), ("cost", r"(?:outside )?costs? (?:of |are |were |is )?\$ ?([\d,]+)"))
WORD = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
@tool("whatif", "The what-if lab: more leads, more wins, another price, more hours. What comes out next to what is on record", AG, params={"values": O, "by": T, "text": T}, hear=[r"^(?:open|show|start)(?: me)? (?:the |a |my )?what.?if(?: lab)?$", r"^what if (?P<text>(?:we|i|you|there|every)\b.*(?:\d|two|three|four|five|hire).*(?:lead|percent|%|hour|\$|people|of us|helper|job|site).*?)\??$", r"^what if (?P<text>(?:we|i) hire (?:one|two|three|\d) (?:more|helpers?|people).*?)\??$", r"^what if (?P<text>(?:we|i) (?:charge|win|close|convert|hire|ask|had|have|work).*\d.*?)\??$"])
def whatif(ctx, values=None, by="", text=""):
    v, why = observed(); was = dict(v)
    for k, rx in SAID:
        if m := re.search(rx, text or "", re.I): x = next(g for g in m.groups() if g); x = WORD.get(x.lower()) or num(x); v[k] = x + (1 if k == "people" and m[0].lower().endswith("more") else 0); why[k] = "yours"
    for k, x in (values or {}).items():
        if k not in FIELD: raise Refused(f"The lab does not know {k}.", "bad_input")
        if x is None and k == "cost": v[k], why[k] = None, "missing: no cost is on record"; continue
        name, lo, hi, _ = FIELD[k]
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= max(hi, 1e6 if k in ("price", "cost") else hi): raise Refused(f"{name} must be a number from {lo} to {hi:,}.", "bad_input")
        if x != was[k]: v[k], why[k] = x, "yours"
    m = re.search(r"\bby (.+)$", text or "", re.I); by = by or (m[1] if m else ""); w = clock.at(by, dt.datetime.now().astimezone()) if by and not re.match(r"\d{4}-\d\d-\d\d", by) else None
    if by and not w and not re.match(r"\d{4}-\d\d-\d\d", by): raise Refused(f"I do not understand \"{by}\". Say the day.", "bad_input")
    end = w.start.date() if w else dt.date.fromisoformat(by[:10]) if by else dt.date.today() + dt.timedelta(days=60)
    if end <= dt.date.today(): raise Refused(f"{nice_day(end)} is not ahead of us. Say a later day.", "bad_input")
    r, base = result(v, end), result(was, end); jobs = "less than one job" if 0 < r["jobs"] < 1 else f"about {r['jobs']:g} job{'' if r['jobs'] == 1 else 's'}"
    say = f"Then {jobs} by {nice_day(end)}, {money(r['income'])} if all of it happens. " if v["leads"] else "With no open lead nothing can be won, whatever the rest says. Find leads first. "
    if v["leads"]: say += (f"The leads run out first: there would be hours for {r['can']:g}. " if r["stop"] == "leads" else f"The hours run out first: you could win {r['win']:g}. ")
    say += ("What a job costs you outside is not on record, so I do not say what stays. " if v["cost"] is None else f"{money(r['stays'])} would stay after outside costs. " if v["leads"] else "") + "It is a what-if, not money you have."
    return {"say": say, "values": v, "why": why, "record": was, "by": str(end), "fields": {k: {"name": n, "min": lo, "max": max(hi if k not in ("leads", "price", "cost") else {"leads": 40, "price": 5000, "cost": 1000}[k], round((v[k] or 0) * 1.5), round((was[k] or 0) * 2)), "step": s} for k, (n, lo, hi, s) in FIELD.items()}, "result": r, "today": base, "assumed": [FIELD[k][0] for k, x in why.items() if x.startswith("assumed")], "missing": [FIELD[k][0] for k, x in why.items() if x.startswith("missing")]}
@tool("whatif_save", "Keep one what-if as the plan. A plan is not income: no money page counts it", AG, "write", {"values": O, "by": T, "title": T}, need=["values"])
def whatif_save(ctx, values, by="", title=""):
    r = whatif(ctx, values, by); x = r["result"]; L = [f"- {FIELD[k][0]}: {'not known' if v is None else f'{v:,.10g}'} ({r['why'][k]})" for k, v in r["values"].items()]
    e = store.put("plan_if", {"title": title or f"Plan until {nice_day(dt.date.fromisoformat(r['by']))}", "status": "approved", "values": r["values"], "why": r["why"], "by_day": r["by"], "result": x, "note": "A what-if he approved as the plan. Not income.", "text": "\n".join(["This is a plan, not money that came in.", "", f"Jobs: about {x['jobs']:g}", f"If all of it happens: {money(x['income'])}", f"Stays after outside costs: {'not known, a cost is missing' if x['stays'] is None else money(x['stays'])}", "", "It stands on:", *L])}, key="plan-if", by="owner", source="said")
    return {"say": f"Kept as the plan until {nice_day(dt.date.fromisoformat(r['by']))}, version {e['rev']}. It counts as a plan, never as income." + (f" Only assumed in it: {', '.join(r['assumed']).lower()}." if r["assumed"] else ""), "plan": e}


# ------------------------------------------------------------------ X12: said once, used everywhere
VIEWS = {"checklist": "Checklist", "outline": "Presentation outline", "mail": "Email", "request": "Website change request"}
SAME = {"launch date": "Launch", "go live": "Launch", "goes live": "Launch", "live": "Launch", "due": "Deadline", "budget": "Price", "cost": "Price", "business": "Client", "company": "Client", "name": "Client", "contact person": "Contact", "tel": "Phone", "opening hours": "Hours", "domain": "Web address", "website": "Web address"}
LABEL = re.compile(r"^[-*\s]*([A-Za-z][A-Za-z /]{1,28}?)\s*:\s+(\S.*)$"); WANT = re.compile(r"\b(?:wants?|needs?|like|add|build|must|should|include|change|remove|replace|show|page|form|shop|booking|gallery|photos?|headline|button|translat\w*)\b", re.I)
def facts_in(t):
    """([{name, value, sure, other}], [what they want]): labelled lines first, then dates and prices in the sentences. Two different values for one thing stay open"""
    from .tools_docs import dates, sents
    F, W = {}, []
    def add(n, v):
        n = SAME.get(n.lower(), n[0].upper() + n[1:].lower()); v = v.strip(" .;"); f = F.get(n)
        if not f: F[n] = {"name": n, "value": v, "other": []}
        elif v.lower() != f["value"].lower() and v not in f["other"]: f["other"].append(v)
    for l in t.split("\n"):
        if m := LABEL.match(l): add(m[1], m[2]); continue
        for s in sents(l):
            for ev, _, w, _ in dates(s): ev != "date" and add(ev, w)
            if m := re.search(r"[$€£] ?\d[\d,.]*\d|[$€£] ?\d", s): add("Price", m[0])
            if WANT.search(s): W.append(re.sub(r"^(?:and |also |they |we |i )?(?:would )?(?:wants?|needs?|like) (?:to (?:have )?)?", "", s.strip(" .-*"), flags=re.I))
    return [{**f, "sure": not f["other"]} for f in F.values()], [w[0].upper() + w[1:] for w in dict.fromkeys(W) if w][:12]
def drawn(view, F, W):
    """one view of the same facts, one fact to a line, so that a changed fact changes exactly its lines"""
    V = {f["name"]: f["value"] if f["sure"] else f"[Decide: {' or '.join([f['value'], *f['other']])}]" for f in F}; who = V.get("Client", "the client"); first = (V.get("Contact") or "").split(" ")[0]; rest = [(k, v) for k, v in V.items() if k not in ("Client", "Contact")]
    if view == "checklist": L = [f"To do for {who}", "", *[f"- [ ] {w}" for w in W], *[f"- [ ] Check: {k} is {v}" for k, v in rest], "- [ ] Show it and get a written yes"]
    elif view == "outline": L = [f"1. {who}: what this is about", *[f"   - {w}" for w in W[:3]], "2. What we change", *[f"   - {w}" for w in W[3:] or W[:1]], "3. The numbers", *[f"   - {k}: {v}" for k, v in rest], "4. What we need from you", "   - Words, pictures and one person who decides", "5. The next step"]
    elif view == "mail": L = [f"Hi{' ' + first if first else ''},", "", "This is how I understood it. Please correct me where I am wrong.", "", *[f"- {w}" for w in W], *[f"- {k}: {v}" for k, v in rest], "", "If this is right, a short yes is enough and I start."]
    else: L = [f"Website change request for {who}", "", "Change:", *[f"{i}. {w}" for i, w in enumerate(W, 1)], "", "Facts to use word for word:", *[f"- {k}: {v}" for k, v in V.items()], "", "Done when every change is on the page and works on a phone."]
    return "\n".join(L)
def merged(old, new, mine, was="", now=""):
    """the new facts put into his text line by line: (text, [{his, new}] he must decide). His lines stay; inside a line he rewrote only the fact itself is exchanged"""
    import difflib as df
    a, b, m = old.split("\n"), new.split("\n"), mine.split("\n")
    if old == mine: return new, []
    at, near = {}, {}                                                        # where an old line stands in his text, or what he made of it
    for tag, i, i2, j, j2 in df.SequenceMatcher(None, a, m, False).get_opcodes():
        for k in range(i, i2):
            if tag == "equal": at[k] = j + k - i
            elif tag == "replace" and j + k - i < j2: near[k] = j + k - i
    put, ask = {}, []
    for tag, i, i2, j, j2 in df.SequenceMatcher(None, a, b, False).get_opcodes():
        if tag == "equal": continue
        fresh = b[j:j2]
        for n, k in enumerate(range(i, i2)):
            nw = fresh[n:n + 1] if k < i2 - 1 else fresh[n:]
            if k in at: put[at[k]] = nw
            elif k in near and nw:
                h = m[near[k]]
                if was and was in h: put[near[k]] = [h.replace(was, now)]
                elif not (now and now in h): ask.append({"his": h, "new": nw[0]})
            elif nw and now and any(now in x for x in nw): ask.append({"his": "", "new": nw[0]})
        if tag == "insert": p = next((at[k] for k in range(i - 1, -1, -1) if k in at), len(m) - 1); put[p] = [*put.get(p, [m[p]]), *fresh]
    return "\n".join(x for k, l in enumerate(m) for x in (put[k] if k in put else [l])), ask
def body(d): return d.get("body") or d.get("text") or ""
def anew(kind, data, **k):
    """a new record, also where one with this key was thrown away before: nothing of the old one stays in it"""
    r = store.put(kind, data, **k); return store.put(kind, data, id=r["id"], by=k.get("by", "jarvis"))
def bundle(q=""):
    r = store.get(q) if q else None; r = r if r and r["kind"] == "bundle" else store.get(store.meta("bundle_now") or "") or next(iter(store.find("bundle", scope="real", limit=1)), None)
    if not r or r.get("gone"): raise Refused("No brief is in use yet. Open one and say: use this brief everywhere.", "bad_input")
    return r
def shown(r, **more):
    D_ = {v: store.get(i) for v, i in r["views"].items()}; return {"bundle": {"id": r["id"], "title": r["title"], "facts": r["facts"]}, "views": [{"view": v, "name": VIEWS[v], "id": d["id"], "text": body(d), "yours": body(d) != d.get("drawn"), "ask": d.get("ask") or []} for v, d in D_.items() if d and not d.get("gone")], **more}
@tool("brief_everywhere", "Turn one brief into a checklist, a presentation outline, an email draft and a website change request that share the same facts", AG, "write", {"brief": {"type": "string", "maxLength": 20000}}, hear=[r"^use (?P<brief>(?:this|the|that|my) (?:brief|notes?|call|e?-?mail|request))(?: result)? everywhere$", r"^(?:turn|make) (?P<brief>(?:this|the|that|my) (?:brief|notes?|call|e?-?mail|request)) into (?:everything|all (?:the )?(?:views|forms|papers)|an? checklist,? .*(?:outline|mail|request).*)$"])
def brief_everywhere(ctx, brief="this one"):
    from .tools_sales import brief_text
    t, src = brief_text("this one" if len(brief.split()) < 6 else brief)
    if (src or {}).get("drawn") and (mine := next((b for b in store.find("bundle", scope="real", limit=500) if src["id"] in b["views"].values()), None)): store.meta("bundle_now", mine["id"]); return {"say": f"{mine['title']} is already in use, with your edits. Change a fact and I show what it touches.", **shown(mine)}
    F, W = facts_in(t)
    if not F and not W: raise Refused("I read it and found no fact and no wish in it, so there is nothing to build from.", "bad_input")
    who = next((f["value"] for f in F if f["name"] == "Client"), "") or missions.name(src or {}) or "the client"; c = (src or {}).get("client", ""); key = (src or {}).get("id") or store.new_id("b"); old = next((r for r in store.find("bundle", scope="real", limit=500) if r["key"] == key), None)
    if old: store.meta("bundle_now", old["id"]); return {"say": f"The brief for {who} is already in use, with your edits. Change a fact and I show what it touches.", **shown(old)}
    ids = {}
    for v, name in VIEWS.items(): x = drawn(v, F, W); ids[v] = anew("draft", {"title": f"{name} for {who}", "type": v, "status": "draft", "drawn": x, **({"body": x, "subject": f"Your website, as I understood it", "to": next((f["value"] for f in F if f["name"].lower() in ("email", "mail")), "")} if v == "mail" else {"text": x})}, key=f"view:{v}:{key}", client=c, by=ctx["agent"], source="brief")["id"]
    r = anew("bundle", {"title": f"Brief for {who}", "facts": F, "wants": W, "views": ids}, key=key, client=c, source=key if src else "said", by=ctx["agent"]); store.meta("bundle_now", r["id"]); src and store.link(r["id"], src["id"], "from"); open_ = [f for f in F if not f["sure"]]
    return {"say": f"One brief, four papers for {who}: a checklist, a presentation outline, an email draft and a website change request. They share {n_(len(F), 'fact')}. " + "".join(f"{f['name']} contradicts itself: {' or '.join([f['value'], *f['other']])}. Decide it once. " for f in open_) + "Nothing is sent.", **shown(r)}
@tool("fact_everywhere", "Change one confirmed fact and see every paper it touches before anything is written; his own edits stay", AG, "write", {"id": T, "name": T, "value": {**T, "maxLength": 300}, "save": {"type": "boolean"}}, need=["name", "value"], hear=[r"^(?:change|set|update|correct) the (?P<name>[\w ]+?) to (?P<value>.+?) everywhere$"])
def fact_everywhere(ctx, name, value, id="", save=False):
    r = bundle(id); n = SAME.get(name.lower().strip(), name.strip()); f = next((f for f in r["facts"] if f["name"].lower() == n.lower()), None); value = value.strip()
    if not value: raise Refused("A fact needs a value.", "bad_input")
    if not f: raise Refused(f"\"{n}\" is not one of the facts: {', '.join(x['name'] for x in r['facts'])}.", "bad_input")
    if f["value"] == value and f["sure"]: return {"say": f"{f['name']} already is {value}. Nothing changes.", **shown(r, touched=[])}
    F = [{**x, "value": value, "other": [], "sure": True, "by": "you"} if x is f else x for x in r["facts"]]; was = f["value"] if f["sure"] else f"[Decide: {' or '.join([f['value'], *f['other']])}]"; hit = []
    for v, i in r["views"].items():
        d = store.get(i)
        if not d or d.get("gone"): continue
        new = drawn(v, F, r["wants"]); 
        if new == d.get("drawn"): continue
        t, ask = merged(d.get("drawn") or "", new, body(d), was, value); hit.append({"view": v, "name": VIEWS[v], "id": i, "was": body(d), "now": t, "yours": body(d) != d.get("drawn"), "ask": ask})
        if save: store.put("draft", {"drawn": new, "body" if d.get("body") else "text": t, "ask": [*(a for a in d.get("ask") or [] if a["his"] in t), *ask]}, id=i, by=ctx["agent"])
    ask = sum(len(h["ask"]) for h in hit); names = ", ".join(h["name"].lower() for h in hit); kept = sum(h["yours"] for h in hit)
    if save: r = store.put("bundle", {"facts": F}, id=r["id"], by="owner")
    return {"say": (f"{f['name']} is {value} now, in {names}. " if save else f"{f['name']}: {was} would become {value}. It touches {names}. Nothing is changed yet. " if hit else f"{f['name']} would become {value}. No paper speaks about it. ") + (f"Your own words in {kept} of them stay. " if kept else "") + (f"In {n_(ask, 'place')} you had written something else: you decide." if ask else ""), **shown(r), "touched": hit, "change": {"name": f["name"], "was": was, "now": value}, "saved": bool(save)}
@tool("fact_pick", "Where he had written something else: keep his line or take the new one", AG, "write", {"draft": T, "line": T, "take": {"type": "string", "enum": ["mine", "new"]}}, need=["draft", "line", "take"])
def fact_pick(ctx, draft, line, take):
    d = store.get(draft); a = next((x for x in (d or {}).get("ask") or [] if x["new"] == line), None)
    if not a: raise Refused("That is decided already.", "bad_input")
    t = body(d); t = t if take == "mine" else t.replace(a["his"], a["new"], 1) if a["his"] and a["his"] in t else t + "\n" + a["new"]
    store.put("draft", {"body" if d.get("body") else "text": t, "ask": [x for x in d["ask"] if x is not a]}, id=draft, by="owner"); return {"say": "Your line stays." if take == "mine" else "The new line is in.", **shown(bundle())}


# ------------------------------------------------------------------ X13: a pitch that stands on something really seen on their page
SPOT = {"wrong_number": ("call", "The call button dials the number that is printed on it."), "dead_tap": ("call", "The number is a real call button now."), "no_tap": ("call", "A call button stands at the top, where a thumb reaches it."), "contact_broken": ("form", "A short request form that opens and reaches one inbox."), "no_form": ("form", "A short request form instead of only a number."), "mail_broken": ("form", "A form replaces the broken email link."), "no_phone_layout": ("top", "The page is made for a phone: nothing to zoom, nothing to push sideways."), "not_secure": ("top", "This page opens without a browser warning once it is on a secure address."), "placeholder": ("top", "Every part has real words."), "title": ("top", "The first words say what they do and where."), "old_year": ("foot", "The dated parts are current.")}
def proof(lead):
    from agency.os import leads as L
    return [e for e in L.evidence(lead) if e["code"] in L.FIX]
def moved(p):
    """what is no longer true about their page since the pitch was made; [] = it still stands"""
    from agency.os import leads as L
    now, out = {e["code"]: e for e in proof(p["lead"])}, []
    for e in p["stands_on"]:
        n = now.get(e["code"])
        if not n: out.append(f"They fixed it, or it is gone: {e['fact']}")
        elif n["quote"] != e["quote"]: out.append(f"The page says something else now. Then: \"{e['quote']}\". Now: \"{n['quote']}\"")
        elif (dt.date.today() - dt.date.fromisoformat(n["checked"][:10])).days > L.FRESH_DAYS: out.append(f"Last looked at more than {L.FRESH_DAYS} days ago: {e['fact']}")
    return out
def pitch_view(p, say, **k):
    from agency.os import studio
    x = store.get(p["lead"]); d, o = store.get(p.get("mail") or ""), store.get(p["proposal"]); bad = moved(p); s = store.get(p["site"]); page = studio.page_of(s); sec = {"form": "form", "foot": "", "top": "", "call": ""}[p["spot"]]
    return {"say": say, "pitch": {"id": p["id"], "name": x["name"], "lead": x["id"], "rev": p["page"], "good": not bad, "why": bad, "checked": p.get("looked") or p["stands_on"][0]["checked"], "spot": p["spot"], "section": next((q["id"] for q in page["sections"] if sec and q["type"] == sec), ""), "better": p["better"], "because": p["stands_on"][0], "audit": p["stands_on"], "off": x["stage"] in ("rejected", "stopped", "lost"), "held": p.get("held", ""), "site": s["id"], "left_out": p.get("left_out") or [], "newer": page["rev"] != p["page"]}, "html": studio.html(s["id"], p["page"]), "draft": d and {"id": d["id"], "subject": d.get("subject") or d["title"], "text": body(d), "to": d.get("to", ""), "status": d["status"], "why": d.get("why") or []}, "offer": o and {"id": o["id"], "title": o["title"], "text": body(o)}, "record": {"id": p["id"], "kind": "pitch", "title": p["title"]}, **k}
def pitch_of(q):
    from .tools_agency import pick
    r = store.get(q) if q else None
    if r and r["kind"] == "pitch": return r
    x = pick("lead", q) if q and q not in ("it", "this", "that", "this one") else None; r = next((p for p in store.find("pitch", scope="real", limit=200) if not x or p["lead"] == x["id"]), None)
    if not r: raise Refused("There is no pitch yet. Say: make a pitch for, and the business.", "bad_input")
    return r
@tool("pitch_make", "For one business with something really seen on their page: a private phone preview with that one thing better, a short audit, an email draft and a small proposal. Nothing is sent or published", AG, "write", {"lead": T}, need=["lead"], hear=[r"^(?:make|build|prepare|create|write) (?:me )?(?:a |the )?(?:private |personal |personali[sz]ed )?pitch for (?P<lead>.+)$", r"^open the pitch studio for (?P<lead>.+)$"])
def pitch_make(ctx, lead):
    from agency.os import leads as L, mail, studio
    from .tools_agency import pick
    x = pick("lead", lead); c = store.get(x.get("company") or "") or {}
    if x["stage"] in ("rejected", "stopped", "lost") or (no := L.suppressed(L.norm((x.get("route") or {}).get("value") or ""), c.get("site", ""), c.get("phone", ""), x["name"])): raise Refused(f"No pitch for {x['name']}: they are off the list. {x.get('reason') or no or ''}".strip(), "denied")
    old = [e for e in proof(x["id"]) if (dt.date.today() - dt.date.fromisoformat(e["checked"][:10])).days > L.FRESH_DAYS]; said = L.recheck(x["id"]) if old else []; E = proof(x["id"])
    if not E: raise Refused(f"There is nothing I saw myself on {x['name']}'s page that needs fixing" + (f" ({'; '.join(said)})" if said else "") + ". Without that there is no honest pitch.", "not_ready")
    top = E[0]; slug = c.get("slug") or x.get("client") or c.get("client"); s = studio.create(slug, scope=x["scope"], lead=x["id"]); page = studio.page_of(s); spot, better = SPOT[top["code"]]; held, d = "", None
    gaps = lambda q: set(re.findall(r"\{(\w+)\}", json.dumps(q))) - set(page["facts"]); hole = {q["id"]: g for q in page["sections"] if (g := gaps(q))}; first = page["sections"][0]["id"]      # a stranger never sees an empty blank: parts that need something nobody told us stay off
    if hole.keys() - {first}: page = studio._save(s, {**page, "sections": [q for q in page["sections"] if q["id"] == first or q["id"] not in hole]}, "For the pitch: only what we know", by="edith")
    if spot == "call" and "phone" not in page["facts"]: raise Refused(f"Their phone number is not on file, so I cannot show {x['name']} a working call button. Add it first.", "not_ready")
    try: d = mail.write(x["id"])
    except mail.Held as e: held = f"No email is written: {e}."
    o = L.offer(E); text = "\n".join([f"# Proposal for {x['name']}", "", "## What you get", *[f"- {t}" for t in o["scope"]], "", "## Why", *[f"- {e['fact']} (seen on {e['checked'][:10]}, {e['url']})" for e in E[:3]], "", "## How we both know it is done", *[f"- {t}" for t in o["accept"]], "", "## Not included", "- Anything that is not named above. More is a new, written offer.", "", "## Time and price", f"- About {n_(o['hours'], 'hour')}, an estimate", f"- {o['price_note']}"])
    q = store.put("draft", {"title": f"Small proposal for {x['name']}", "type": "proposal", "text": text, "status": "draft", "scope_lines": o["scope"], "hours": o["hours"], "stale": ""}, key=f"pitch-offer:{x['id']}", scope=x["scope"], client=x["client"], by=ctx["agent"], source=x["id"]); store.link(q["id"], x["id"], "for")
    p0 = next(iter(store.find("pitch", scope=x["scope"], limit=1, lead=x["id"])), {})
    p = store.put("pitch", {"title": f"Pitch for {x['name']}", "lead": x["id"], "site": s["id"], "page": page["rev"], "spot": spot, "better": better, "stands_on": [{k: e[k] for k in ("id", "code", "fact", "quote", "url", "checked")} for e in E[:3]], "mail": d["id"] if d else "", "proposal": q["id"], "held": held, "left_out": sorted({x.replace("_", " ") for g in hole.values() for x in g}) or p0.get("left_out", []), "status": "ready for you", "looked": top["checked"]}, key=x["id"], scope=x["scope"], client=x["client"], by=ctx["agent"], source=top["url"]); store.link(p["id"], x["id"], "for")
    return pitch_view(p, f"The pitch for {x['name']} is ready to look at. It stands on this: {top['fact']} The preview shows that one thing better. {held or 'The email is a draft.'} The preview is private and nothing is sent.")
@tool("pitch_check", "Look at their page again before a pitch goes out; if the page changed, the pitch is held until it is made anew", AG, "write", {"pitch": T}, hear=[r"^(?:check|recheck|look at|test) the pitch(?: for (?P<pitch>.+?))?(?: again)?$", r"^(?:is|does) the pitch(?: for (?P<pitch>.+?))? (?:still )?(?:good|true|stand|right|valid)$"])
def pitch_check(ctx, pitch=""):
    from agency.os import leads as L
    p = pitch_of(pitch); said = L.recheck(p["lead"]); blind = next((x for x in said if x.startswith("could not look")), ""); bad = moved(p); x = store.get(p["lead"]); state = "look again" if bad or blind else "ready for you"
    p = store.put("pitch", {"status": state, "why": bad or ([blind] if blind else []), **({} if blind else {"looked": L.iso()})}, id=p["id"], by=ctx["agent"])
    if o := store.get(p["proposal"]): store.put("draft", {"stale": "; ".join(bad), "status": "stale" if bad else "draft"}, id=o["id"], by=ctx["agent"])
    if (d := store.get(p.get("mail") or "")) and bad and d["status"] in ("ready", "approved", "blocked", "stale"): store.put("draft", {"stale": bad[0], "status": "stale", "why": bad}, id=d["id"], by=ctx["agent"])
    return pitch_view(p, f"Do not send the pitch for {x['name']} as it is. {bad[0]} " + ("There is not enough left to fix there, so they are off the list." if x["stage"] in ("rejected", "stopped", "lost") else "Make it again and I use what is there now.") if bad else f"{blind[0].upper() + blind[1:]}. I cannot say that the pitch still stands, so wait with it." if blind else f"I looked at their page just now. The pitch for {x['name']} still stands.", blind=bool(blind))
