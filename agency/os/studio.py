"""EDITH's website studio: approved facts + sections -> one self-contained page, with versions, approvals, a client view and a form inbox.

A page keeps its words with tokens like {areas}; the facts it was built with are saved next to them. So a changed fact shows every place it touches,
an old version can always be drawn again exactly, and "Why did this change?" leads to the call the fact came from.
Nothing here publishes or sends. An approved version is also written to a file that no later change touches."""
import base64, copy, datetime as dt, hashlib, io, json, pathlib, re, secrets, time, zipfile
from core import store
from core.tools import Refused
from . import calls, sections

ROOT = pathlib.Path(__file__).resolve().parents[2]
def _get(id, kind, say):
    r = store.get(id)
    if not r or r["kind"] != kind or r["gone"]: raise Refused(say, "bad_input")
    return r
def site_of(id): return _get(id, "site", "That website is not here.")
def page_of(site): return next(iter(store.find("page", scope=site["scope"], client=site["client"], site=site["id"], limit=1)))
def kw(r, by="edith"): return dict(scope=r["scope"], client=r["client"], by=by)
def stamp(): return calls.now().isoformat(timespec="minutes")


# ---- facts: one approved list per client, each with who said it and where
def facts_put(client, facts, scope, source="", quotes=None, who="", by="edith"):
    if not client: raise Refused("Say which client these facts belong to.", "bad_input")
    old = (calls.client_brief(client, scope) or {}).get("facts", {}); new = {k: {"value": v, "source": source, "quote": (quotes or {}).get(k, ""), "who": who, "checked": stamp()} for k, v in facts.items() if (old.get(k) or {}).get("value") != v}
    return store.put("brief", {"title": "Approved facts", "facts": {**old, **new}}, key=client, scope=scope, client=client, source=source, by="edith")


def missing(site):
    """one compact list: what the client still has to confirm before this page may go live"""
    p = page_of(site); have = p["facts"]
    return [f"No {calls.LABEL.get(k, k).removeprefix('the ')} on file" for k in ("phone", "email", "areas") if k not in have and (k != "areas" or p["style"] in ("garden", "roof"))] + [f"“{s.get('head') or s['type']}”: written by us, the client has not confirmed it" for s in p["sections"] if s.get("unsure")]


# ---- a site and its page
def create(client, style="", scope="real", lead="", name="", title=""):
    """a first version from what is known; the same client twice is the same site"""
    firm = next(iter(store.find("company", scope=scope, slug=client, limit=1)), None)
    if not firm and client != "agency": raise Refused("There is no client with that name yet. Log a call or add the lead first.", "bad_input")
    firm = firm or {"name": "[Agency name]", "slug": "agency", "trade": "agency", "stage": "client"}; style = style or sections.style_for(firm.get("trade", ""))
    if style not in sections.STYLES: raise Refused(f"The looks are: {', '.join(sections.STYLES)}.", "bad_input")
    old = next((s for s in store.find("site", scope=scope, client=client)), None)
    if old: return old
    brief = calls.client_brief(client, scope); facts = (brief or facts_put(client, {k: firm[k] for k in ("phone", "email") if firm.get(k)}, scope, "company record"))["facts"]
    mark = f"Draft made for {firm['name']}, not their official site" if scope == "real" and firm.get("stage") != "client" else f"Concept. {firm['name']} is an invented business." if scope == "sample" and client != "agency" else ""
    with store.db():
        s = store.put("site", {"title": firm["name"], "style": style, "lead": lead, "state": "draft", "approved": None, "shared": 0, "code": secrets.token_urlsafe(12)}, key="main", scope=scope, client=client, source=lead or "studio", by="edith")
        store.put("page", sections.enrich({"site": s["id"], "title": title or firm["name"], "name": name or firm["name"], "style": style, "mark": mark, "facts": facts, "sections": sections.starter(style), "note": "First version", "call": ""}), key=f"{s['id']}:home", scope=scope, client=client, source=s["id"], by="edith")
        if lead: store.link(s["id"], lead, "preview")
        for a in sections.ART.get(style, ()): store.put("asset", {k: v for k, v in a.items()}, key=a["file"], scope=scope, client=client, source="made in the studio", by="edith")
    return s


NEW = ("hero", "brand", "meta")                                       # set by hand on some pages only; an older version without them has none
def _save(site, page, note, call="", by="edith"):
    p = store.put("page", {k: page[k] for k in ("title", "facts", "sections", "mark", "style", "name")} | {k: page.get(k) for k in NEW} | {"note": note, "call": call, "who": by}, id=page["id"], by="edith")   # always one writer in the store, so a later fact change is never shut out; `who` says whose hand it was
    if call: store.link(p["id"], call, "because")
    store.put("site", {"state": "review" if site["state"] != "draft" or call else "draft"}, id=site["id"], by="edith"); return p


def at_rev(page, rev=None):
    if not rev or rev == page["rev"]: return page
    old = next((h for h in store.history(page["id"]) if h["rev"] == rev), None)
    if not old: raise Refused(f"There is no version {rev}.", "bad_input")
    return {**page, **{k: None for k in NEW}, **old["data"], "rev": rev, "at": old["at"]}


def picture(client, scope):
    """the only pictures a page can show: its own client's, each with its rights on record"""
    def get(name):
        a = next((x for x in store.find("asset", scope=scope, client=client, limit=500) if x["key"] == name), None)
        if not a: return None
        f = (store.home() / "assets" / client / name) if a.get("upload") else sections.HERE / "art" / name
        return {**a, "data": f"data:image/{'svg+xml' if name.endswith('.svg') else name.rsplit('.', 1)[-1].replace('jpg', 'jpeg')};base64,{base64.b64encode(f.read_bytes()).decode()}"} if f.is_file() else None
    return get


def html(site, rev=None, mode="preview", approved=False):
    """mode: preview (the form reports to the screen around it), edit (words can be changed, sections can be asked why), final (for the client's own host)"""
    s = site_of(site)
    if approved or (s["approved"] and rev == s["approved"]["rev"] and mode == "preview"):
        if not s["approved"]: raise Refused("No version is approved yet.", "not_ready")
        return (store.home() / "sites" / s["approved"]["file"]).read_text("utf-8")
    return sections.render(at_rev(page_of(s), rev), picture(s["client"], s["scope"]), mode)


def versions(site):
    s = site_of(site); p = page_of(s); ok = (s["approved"] or {}).get("rev"); row = lambda rev, at, d: {"rev": rev, "at": at, "note": d.get("note", ""), "call": d.get("call", ""), "who": d.get("who", "edith"), "approved": rev == ok, "shared": rev == s["shared"], "live": rev == p["rev"]}
    return [row(p["rev"], p["at"], p)] + [row(h["rev"], h["at"], h["data"]) for h in reversed(store.history(p["id"]))]


def studio(site):
    s = site_of(site); p = page_of(s)
    return {"site": {k: v for k, v in s.items() if k != "code"}, "page": {k: p[k] for k in ("id", "rev", "title", "note", "call", "facts", "style", "name", "mark")} | {"outline": [{"id": x["id"], "type": x["type"], "head": sections.fill(x.get("head") or x["type"], p["facts"]), "unsure": bool(x.get("unsure")), "uses": sections.uses(x)} for x in p["sections"]]},
            "versions": versions(site), "missing": missing(s), "comments": store.find("note", scope=s["scope"], client=s["client"], site=s["id"]), "changes": store.find("decision", scope=s["scope"], client=s["client"], status="proposed"), "project": next(iter(store.find("project", scope=s["scope"], client=s["client"], limit=1)), None)}


# ---- changing words, order and look
def edit(site, path, value, by="owner"):
    """path = "<section id>.head" or "<section id>.items.0.text". A fact typed over inside a sentence stays a fact: Portland in {areas} keeps following the client's list."""
    s = site_of(site); p = copy.deepcopy(page_of(s)); sec, *keys = path.split("."); x = next((q for q in p["sections"] if q["id"] == sec), None); value = re.sub(r"\s+", " ", value).strip()
    try:
        for k in keys[:-1]: x = x[int(k) if k.isdigit() else k]
        was = x[keys[-1]]
        if not isinstance(was, str): raise TypeError
    except (KeyError, IndexError, TypeError): raise Refused("That piece of text is not on this page.", "bad_input") from None
    for k in sections.uses({"t": was}):
        v = p["facts"].get(k, {}).get("value")
        if v and calls.listed(v) in value and not isinstance(v, dict): value = value.replace(calls.listed(v), "{%s}" % k)
    if value == was: return page_of(s)
    x[keys[-1]] = value; next(q for q in p["sections"] if q["id"] == sec).pop("unsure", None) if by == "owner" else None
    return _save(s, p, f"Words changed in “{sections.fill(next(q for q in p['sections'] if q['id'] == sec).get('head') or sec, p['facts'])}”", by=by)


def move(site, section, way, by="owner"):
    s = site_of(site); p = copy.deepcopy(page_of(s)); q = p["sections"]; i = next((i for i, x in enumerate(q) if x["id"] == section), None)
    if i is None: raise Refused("That section is not on this page.", "bad_input")
    if way == "off":
        if q[i]["type"] in ("hero", "form"): raise Refused("The top of the page and the form stay: without them nobody can ask for anything.", "denied")
        gone = q.pop(i); return _save(s, p, f"Took off “{sections.fill(gone.get('head', section), p['facts'])}”", by=by)
    if way == "ok": q[i].pop("unsure", None); return _save(s, p, f"Confirmed “{sections.fill(q[i].get('head', section), p['facts'])}”", by=by)
    j = i + (-1 if way == "up" else 1)
    if not 1 <= j < len(q) or i == 0: raise Refused("It cannot go further that way.", "bad_input")
    q[i], q[j] = q[j], q[i]; return _save(s, p, f"Moved “{sections.fill(q[j].get('head', section), p['facts'])}” {way}", by=by)


def back(site, rev, by="owner"):
    """an older version becomes the newest one; nothing in between is lost"""
    s = site_of(site); p = page_of(s)
    if rev == p["rev"]: return p
    return _save(s, at_rev(p, rev), f"Back to version {rev}", at_rev(p, rev).get("call", ""), by)


# ---- a fact changes: everything it touches, before and after
def _swap(text, old, new):
    """the new words in a text, or None when a person has to look: only the whole list, or one town that was replaced by one other, can be swapped safely"""
    if (a := calls.listed(old)) and a in text: return text.replace(a, calls.listed(new))
    if isinstance(old, list) and isinstance(new, list):
        out, came = [x for x in old if x not in new], [x for x in new if x not in old]
        if len(out) == len(came) == 1 and out[0] in text: return re.sub(rf"\b{re.escape(out[0])}\b", came[0], text)
    return None


def where(client, new, scope="real"):
    """preview of a fact change: every section, draft, proposal and task that says it now. Nothing is changed here."""
    brief = calls.client_brief(client, scope); have = brief["facts"] if brief else {}; out = []; same = set(k for k, v in new.items() if (have.get(k) or {}).get("value") == v); new = {k: v for k, v in new.items() if k not in same}
    for s in store.find("site", scope=scope, client=client):
        p = page_of(s); after = sections.enrich({**copy.deepcopy(p), "facts": {**p["facts"], **{k: {"value": v} for k, v in new.items()}}}); before = {x["id"]: x for x in p["sections"]}
        for x in after["sections"]:
            old = before.get(x["id"]); touched = [k for k in sections.uses(x) if k in new]
            if touched or not old: a, b = sections.words(old, p["facts"]) if old else "", sections.words(x, after["facts"]); out.append({"id": f"{s['id']}#{x['id']}", "kind": "page", "title": sections.fill(x.get("head") or x["type"], after["facts"]), "old": a, "new": b, "keep": False, "facts": touched or [k for k in new], "can": True})
        if s["approved"] and out: out.append({"id": s["id"], "kind": "approved", "title": f"Approved version {s['approved']['rev']}", "old": "", "new": "", "keep": True, "facts": [], "can": False})
    for d in store.find(scope=scope, client=client, limit=2000):
        if d["kind"] not in ("draft", "project", "invoice") or d.get("status") in ("replaced", "stopped"): continue
        text = "\n".join([d.get("subject", ""), d.get("text", ""), *d.get("scope_lines", [])])
        for k, v in new.items():
            old = (have.get(k) or {}).get("value"); bits = old if isinstance(old, list) else [calls.listed(old)] if old else []
            if any(b in text for b in bits): t = _swap(text, old, v); fixed = d.get("status") in ("approved", "delivered", "accepted", "sent"); out.append({"id": d["id"], "kind": d["kind"], "title": d.get("subject") or d["title"], "old": text, "new": t or "", "keep": fixed, "facts": [k], "can": t is not None})
    return out


def change(client, new, scope="real", picks=None, call="", quotes=None, who="", by="owner"):
    """put the new facts in: the page gets a new version, picked drafts are rewritten together, approved or sent ones stay and get a new draft beside them"""
    hits = where(client, new, scope); did = []; pick = lambda i: picks is None or i in picks
    with store.db():
        old = {k: (v or {}).get("value") for k, v in ((calls.client_brief(client, scope) or {}).get("facts", {})).items()}; brief = facts_put(client, new, scope, call, quotes, who, by)
        for s in store.find("site", scope=scope, client=client):
            mine = [h for h in hits if h["kind"] == "page" and h["id"].startswith(s["id"] + "#")]
            if mine and any(pick(h["id"]) or pick(s["id"]) for h in mine):
                p = page_of(s); _save(s, sections.enrich({**copy.deepcopy(p), "facts": {**p["facts"], **{k: brief["facts"][k] for k in new}}}), f"{calls.listed([calls.LABEL.get(k, k)[0].upper() + calls.LABEL.get(k, k)[1:] if i == 0 else calls.LABEL.get(k, k) for i, k in enumerate(new)])} changed", call, by); did.append(s["id"])
        for h in hits:
            if h["kind"] in ("page", "approved") or not pick(h["id"]) or not h["can"]: continue
            d = store.get(h["id"]); k = h["facts"][0]; f = lambda t: _swap(t, old[k], new[k]) or t; more = {q: f(d[q]) for q in ("subject", "text") if q in d} | ({"scope_lines": [f(t) for t in d["scope_lines"]]} if "scope_lines" in d else {})
            if h["keep"]: n = store.put(d["kind"], {**d, **more, "status": "ready", "why": ["A fact changed after you approved the first one; that one is untouched"], "stamp": ""}, key=f"{d['key']}:{hashlib.sha1(json.dumps(new, sort_keys=True).encode()).hexdigest()[:8]}", scope=scope, client=client, source=d["id"], by="edith"); store.link(n["id"], d["id"], "replaces"); did.append(n["id"])
            else: store.put(d["kind"], {**more, "why": [*d.get("why", []), "A fact changed: read it again"][-3:], "stamp": ""}, id=d["id"], by="owner"); did.append(d["id"])
        for x in store.find("decision", scope=scope, client=client, status="proposed"):
            if call and x["call"] == call: store.put("decision", {"status": "applied"}, id=x["id"], by="edith")
    return {"did": did, "hits": hits}


def decide(decision, yes=True, picks=None):
    """the owner's tap on a change a call proposed"""
    d = _get(decision, "decision", "That change is not here."); call = store.get(d["call"])
    if d["status"] != "proposed": raise Refused("That one is already decided.", "bad_input")
    if not yes: store.put("decision", {"status": "dropped"}, id=decision, by="owner"); return {"did": [], "hits": []}
    if not store.find("site", scope=d["scope"], client=d["client"], limit=1): create(d["client"], scope=d["scope"], lead=call.get("lead", ""))
    return change(d["client"], {k: v["now"] for k, v in d["facts"].items()}, d["scope"], picks, d["call"], {k: v["quote"] for k, v in d["facts"].items()}, (store.get(call["contact"]) or {}).get("name", ""))


def why(site, section, rev=None):
    """Why did this change? -> the call, the exact words, who and when, for every fact this section stands on"""
    s = site_of(site); p = at_rev(page_of(s), rev); x = next((q for q in p["sections"] if q["id"] == section), None)
    if not x: raise Refused("That section is not on this page.", "bad_input")
    out = []
    for k in sections.uses(x):
        f = p["facts"].get(k) or {}; c = store.get(f.get("source") or ""); c = c if c and c["kind"] == "call" and c["client"] == s["client"] else None; whose = c and (store.get(c.get("contact")) or store.get(c.get("company")))
        if f: out.append({"fact": k, "value": f["value"], "quote": f.get("quote", ""), "who": whose.get("name", "") if whose else f.get("who", ""), "checked": c["start"] if c else f.get("checked", ""), "call": c["id"] if c else "", "said": (c or {}).get("said", [])})
    return {"section": sections.fill(x.get("head") or x["type"], p["facts"]), "because": out, "unsure": bool(x.get("unsure"))}


# ---- approve, share, comment
def approve(site, rev=None, by="owner"):
    """the owner's or the client's yes to exactly this version: written to its own file, and no later change can touch it"""
    s = site_of(site); p = at_rev(page_of(s), rev); doc = sections.render(p, picture(s["client"], s["scope"]), "preview"); f = store.home() / "sites" / s["client"]; f.mkdir(parents=True, exist_ok=True); name = f"{s['client']}/{s['scope']}-v{p['rev']}.html"; (store.home() / "sites" / name).write_text(doc, "utf-8")
    return store.put("site", {"approved": {"rev": p["rev"], "file": name, "sha": hashlib.sha256(doc.encode()).hexdigest(), "at": stamp(), "by": by}, "shared": p["rev"], "state": "approved" if p["rev"] == page_of(s)["rev"] else "review"}, id=site, by="edith")


def share(site, rev=None):
    """what the client's private view shows from now on. The code opens this one site and nothing else."""
    s = site_of(site); p = at_rev(page_of(s), rev); store.put("site", {"shared": p["rev"]}, id=site, by="edith"); return {"code": s["code"], "rev": p["rev"]}


def client_view(code):
    s = next(iter(store.find("site", code=code, limit=1)), None) if code else None
    if not s or not s["shared"]: raise Refused("This preview is not open.", "denied")
    return {"title": s["title"], "rev": s["shared"], "html": html(s["id"], s["shared"]), "approved": (s["approved"] or {}).get("rev") == s["shared"], "comments": [{"section": n["section"], "rev": n["rev_of"], "text": n["text"]} for n in store.find("note", scope=s["scope"], client=s["client"], site=s["id"])]}


EXTRA = {r"\b(shop|store|cart|check ?out|sell online|payments?)\b": ("an online shop", 24), r"\b(booking|calendar|appointments?) (system|tool|online)|book online": ("online booking", 10), r"\b(blog|news page)\b": ("a blog", 6), r"\b(another|new|extra|second|more) pages?\b|\bpage (for|about)\b": ("another page", 5), r"\b(logo|branding)\b": ("a logo", 12), r"\b(translate|spanish|second language)\b": ("a second language", 9)}


def client_say(code, section, text):
    """a client's comment, tied to the exact version they looked at; one that is outside the agreed work says so instead of being promised"""
    v = client_view(code); s = next(iter(store.find("site", code=code, limit=1))); pr = next(iter(store.find("project", scope=s["scope"], client=s["client"], limit=1)), None)
    agreed = " ".join((pr or {}).get("scope_lines", [])).lower(); more = next(((n, h) for p, (n, h) in EXTRA.items() if re.search(p, text, re.I) and not re.search(p, agreed, re.I)), None)
    said = store.find("note", scope=s["scope"], client=s["client"], site=s["id"], rev_of=v["rev"])
    n = store.put("note", {"text": text.strip()[:2000], "site": s["id"], "section": section, "rev_of": v["rev"], "extra": more[0] if more else "", "hours": more[1] if more else 0, "status": "open"}, key=hashlib.sha1(f"{s['id']}{section}{v['rev']}{text.strip()}".encode()).hexdigest(), scope=s["scope"], client=s["client"], source="client", by="edith")
    store.put("task", {"title": f"{s['title']} asks for {'something extra: ' + more[0] if more else 'a change'}", "status": "open", "due": "", "next": "Open the comment", "why": text.strip()[:140], "room": "Agency"}, key=f"{n['id']}:next", **kw(s), source=n["id"])
    if pr and not more and not any(not x["extra"] for x in said): store.put("project", {"rounds_used": pr.get("rounds_used", 0) + 1}, id=pr["id"], by="edith")  # all changes to one version are one round
    return n


# ---- the form
def inquiry(site, form, name, email="", phone="", message="", **more):
    """one filled form is one inquiry, however often it arrives. On a client's page it is that client's customer; on our own page it becomes a lead."""
    s = site_of(site); name, email, phone, message = (str(x or "").strip()[:n] for x, n in ((name, 120), (email, 200), (phone, 40), (message, 4000))); real = s["scope"] == "real"
    if not name: raise Refused("Please write your name.", "bad_input")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", email) and len(calls.digits(phone)) < 10: raise Refused("Please add an email address or a full phone number, so we can answer.", "bad_input")
    if not re.fullmatch(r"[\w-]{8,64}", form): raise Refused("The form could not be read. Please load the page again.", "bad_input")
    scope = "test" if real else s["scope"]; w = dict(scope=scope, client=s["client"], by="edith")
    with store.db():
        old = next((i for i in store.find("inquiry", scope=scope, client=s["client"], site=site, limit=500) if i["key"] == form or (time.time() - i["made"] < 86400 and (i["email"].lower(), calls.digits(i["phone"]), i["message"]) == (email.lower(), calls.digits(phone), message))), None)
        if old: return {**old, "again": True}
        firm = next(iter(store.find("company", scope=s["scope"], slug=s["client"], limit=1)), None); who = next((c["name"] for c in calls.contacts(s["scope"]) if c["name"] and c["company"] == firm["id"]), "") if firm else ""
        i = store.put("inquiry", {"name": name, "email": email, "phone": phone, "message": message, "more": {k: str(v)[:300] for k, v in more.items()}, "page": page_of(s)["id"], "version": page_of(s)["rev"], "site": site, "lead": "", "task": "", "owner": who or "You", "test": True}, key=form, source=site, **w)
        t = store.put("task", {"title": f"Answer {name}" + (f" for {s['title']}" if s["client"] != "agency" else " about their website"), "status": "open", "due": (calls.now() + dt.timedelta(days=1)).isoformat(timespec="minutes"), "next": "Read the answer that is ready", "why": message[:140] or "Filled in the form", "room": "Agency"}, key=f"{i['id']}:next", source=i["id"], **w)
        d = store.put("draft", {"lead": "", "step": "reply", "to": email, "subject": "Your visit" if s["style"] == "garden" else "Your message", "text": f"Hi {name.split(' ')[0]},\n\nThank you for writing. I read your note" + (f" about {more['town']}" if more.get("town") else "") + (f": “{message[:200]}”" if message else "") + ".\n\nWhich two days next week suit you? I will confirm one of them.\n\n" + (who or "[Your name]"), "evidence": [i["id"]], "preview": "", "status": "ready" if email else "blocked", "why": ["Answers a form"] if email else ["They left a phone number, no email"], "due": "", "blanks": ["The two days"], "stamp": ""}, key=f"reply:{i['id']}", source=i["id"], **w)
        for a, b, r in ((i["id"], site, "from"), (t["id"], i["id"], "next"), (d["id"], i["id"], "for")): store.link(a, b, r)
        i = store.put("inquiry", {"task": t["id"]}, id=i["id"], by="edith")
    if s["client"] == "agency":
        try:
            from . import leads
            lead = leads.from_inquiry(i["id"]); i = store.put("inquiry", {"lead": lead["id"]}, id=i["id"], by="edith")
        except ImportError: store.log("edith", "The lead list is not installed here: the inquiry is saved with its task only.", ref=i["id"], level="warn")
    return {**i, "again": False}


# ---- the paper around a job
def project(client, scope="real", title="Homepage and visit request form", scope_lines=("Homepage with the service area near the top", "Request form that reaches one inbox"), accept=("The towns can be read on a phone near the top", "One test request arrives once"), days=7):
    book = json.loads((ROOT / "agency" / "pricebook.json").read_text("utf-8")); pack = book["packages"][0]; firm = next(iter(store.find("company", scope=scope, slug=client, limit=1)), None)
    if not firm: raise Refused("There is no client with that name yet.", "bad_input")
    return store.put("project", {"title": title, "status": "agreed", "scope_lines": list(scope_lines), "accept": list(accept), "not_in": ["Online shop", "Online booking", "Logo", "Paid ads"], "price": pack["setup"], "monthly": pack["monthly"], "deposit_pct": book["deposit_pct"], "price_from": "agency/pricebook.json, Starter site", "rounds": book["revision_rounds"], "rounds_used": 0, "days": days}, key=f"{client}:site", scope=scope, client=client, source="scope", by="edith")


def papers(client, scope="real"):
    """proposal, two campaign emails, three posts and the invoice: all drafts, all built from the approved facts"""
    p = next(iter(store.find("project", scope=scope, client=client, limit=1)), None) or project(client, scope); f = {k: v["value"] for k, v in (calls.client_brief(client, scope) or {"facts": {}})["facts"].items()}; firm = next(iter(store.find("company", scope=scope, slug=client, limit=1))); area = calls.listed(f.get("areas", [])) or f"[towns {firm['name']} works in]"; act = f.get("action") or "Get in touch"; w = dict(scope=scope, client=client, source=p["id"], by="edith")
    to = next((c["email"] for c in calls.contacts(scope) if c["email"] and c["company"] == firm["id"]), "")
    text = {"proposal": (to, f"{p['title']} for {firm['name']}", f"What you get\n- " + "\n- ".join(p["scope_lines"]) + f"\n- Service area on the page: {area}\n\nHow we know it is done\n- " + "\n- ".join(p["accept"]) + f"\n\nNot included\n- " + "\n- ".join(p["not_in"]) + f"\n\nPrice: ${p['price']:,}, {p['deposit_pct']}% to start, the rest at launch. Then ${p['monthly']} a month for care.\n{p['rounds']} rounds of changes are included. About {p['days']} days after the start payment."),
            "campaign-1": ("", f"{firm['name']} works in {area}", f"{firm['name']} takes on work in {area}.\n\n{act} on the website: it takes a minute.\n\n[Address and unsubscribe line go here]"), "campaign-2": ("", f"Is your home in {area}?", f"If you live in {area}, {firm['name']} can come and look.\n\n{act}: name, town and what you have in mind. That is all we need.\n\n[Address and unsubscribe line go here]"),
            "post-1": ("", "Post: where", f"We work in {area}. {act} on our website."), "post-2": ("", "Post: how it starts", f"It starts with one form: your name, your town, what you have in mind. {area}."), "post-3": ("", "Post: a question we hear a lot", f"“Where do you work?” {area}. Now it is on the front page, too.")}
    out = [store.put("draft", {"lead": "", "step": k, "to": t, "subject": sub, "text": body, "evidence": [], "preview": "", "status": "ready" if k == "proposal" and t else "blocked", "why": ["Built from the approved facts and the price book"] if k == "proposal" else ["Needs a mailing list that agreed, or an account to post from"], "due": "", "blanks": [], "stamp": ""}, key=f"{client}:{k}", **w) for k, (t, sub, body) in text.items() if not next((d for d in store.find("draft", scope=scope, client=client, step=k)), None)]
    inv = store.put("invoice", {"title": f"Start payment, {p['title']}", "lines": [[f"{p['deposit_pct']}% to start: {p['title']}", p["price"] * p["deposit_pct"] / 100]], "total": int(p["price"] * p["deposit_pct"] / 100), "status": "draft", "due": ""}, key=f"{client}:start", **w)
    return {"project": p, "drafts": out or store.find("draft", scope=scope, client=client), "invoice": inv}


def money(scope="real"):
    """each stage on its own; the scope decides which list is added up, so sample money can never reach a real total"""
    inv = store.find("invoice", scope=scope, limit=5000); s = lambda st: sum(i["total"] for i in inv if i["status"] == st)
    return {"quoted": sum(p.get("price") or 0 for p in store.find("project", scope=scope, limit=5000)), "draft": s("draft"), "invoiced": s("sent") + s("paid"), "collected": s("paid"), "scope": scope}


# ---- check and hand over
def check(site, rev=None):
    """the page's own faults, each with the section it is in; what a computer cannot see (does it look right?) is not claimed"""
    from .. import sitecheck
    s = site_of(site); p = at_rev(page_of(s), rev); doc = sections.render(p, picture(s["client"], s["scope"]), "final"); st = sections.STYLES[p["style"]]; r = sitecheck.check_page(doc, "index.html", st["colors"], st["pairs"], "live" if not p["mark"] else "demo"); bad = [c["msg"] for c in r["checks"] if not c["ok"]]
    ids = set(re.findall(r'\sid="([^"]+)"', doc)); bad += [f"The link #{h} goes nowhere" for h in re.findall(r'href="#([^"]+)"', doc) if h not in ids]; bad += ["A fact is missing where the page needs it: " + x for x in sorted(set(re.findall(r"\{(\w[\w. ]*)\}", re.sub(r"<(script|style)[\s\S]*?</\1>", "", doc))))]
    bad += [f"The picture {x.get(k)} has no rights on record" for x in p["sections"] for k in ("image",) if x.get(k) and not (picture(s["client"], s["scope"])(x[k]) or {}).get("rights")]
    return {"ok": not bad, "faults": bad, "kb": round(len(doc.encode()) / 1024), "checked": len(r["checks"]) + 3, "missing": missing(s)}


def export(site, rev=None):
    """the client's own copy as a zip: the page, its words, its pictures, notes and the check. It opens on any computer without Olympus."""
    s = site_of(site); p = at_rev(page_of(s), rev or (s["approved"] or {}).get("rev")); c = check(site, p["rev"]); get = picture(s["client"], s["scope"]); buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("index.html", sections.render(p, get, "final")); z.writestr("words.json", json.dumps({"sections": p["sections"], "facts": {k: v["value"] for k, v in p["facts"].items()}}, indent=1, ensure_ascii=False))
        for a in store.find("asset", scope=s["scope"], client=s["client"]):
            if g := get(a["key"]): z.writestr(f"pictures/{a['key']}", base64.b64decode(g["data"].split(",", 1)[1]))
        z.writestr("pictures/RIGHTS.txt", "\n".join(f"{a['key']}: {a['rights']}" for a in store.find("asset", scope=s["scope"], client=s["client"])))
        z.writestr("START HERE.txt", f"{s['title']}, version {p['rev']}\n\nindex.html is the whole website: one file, nothing to install. Open it to look at it.\nTo go live: put index.html on your host and set the address the form reports to (search for data-to in the file). Until then the form says that it is not connected.\n\nStill to confirm:\n" + ("\n".join("- " + m for m in c["missing"]) or "- nothing") + "\n\nFaults the check found:\n" + ("\n".join("- " + m for m in c["faults"]) or "- none"))
    f = store.home() / "handoff" / s["client"]; f.mkdir(parents=True, exist_ok=True); f = f / f"{s['scope']}-v{p['rev']}.zip"; f.write_bytes(buf.getvalue()); return {"file": str(f), "rev": p["rev"], **c}


def asset_add(client, name, data, alt, rights, scope="real"):
    """a client's own picture. Without words for the blind and a line about the rights it does not get in."""
    name = re.sub(r"[^a-z0-9.-]+", "-", pathlib.PurePath(name).name.lower()).strip(".-"); raw = base64.b64decode(data.split(",")[-1]); ok = {b"\x89PNG": "png", b"\xff\xd8\xff": "jpg", b"RIFF": "webp"}; ext = next((e for k, e in ok.items() if raw.startswith(k)), None)
    if not ext or not client or not re.fullmatch(r"[a-z0-9-]+", client): raise Refused("Only a PNG, JPG or WebP picture can go in.", "bad_input")
    name = f"{name.rsplit('.', 1)[0] or 'picture'}.{ext}"; f = store.home() / "assets" / client; f.mkdir(parents=True, exist_ok=True); (f / name).write_bytes(raw)
    return store.put("asset", {"file": name, "title": name, "alt": alt, "rights": rights, "focus": "50% 50%", "upload": True}, key=name, scope=scope, client=client, source="upload", by="owner")


def picture_set(site, section, asset, by="owner"):
    s = site_of(site); p = copy.deepcopy(page_of(s)); x = next((q for q in p["sections"] if q["id"] == section and "image" in q), None); a = picture(s["client"], s["scope"])(asset)
    if not x or not a: raise Refused("Pick a picture of this client and a section that has one.", "bad_input")
    x["image"], x["alt"] = asset, a["alt"]; return _save(s, p, f"New picture in “{sections.fill(x.get('head') or section, p['facts'])}”", by=by)


def library(client, scope="real"):
    """every picture of a client with its rights and each place it is used"""
    pages = [(s, page_of(s)) for s in store.find("site", scope=scope, client=client)]
    return [{**{k: a.get(k, "") for k in ("id", "key", "title", "alt", "rights", "focus")}, "used": [{"site": s["id"], "section": x["id"]} for s, p in pages for x in p["sections"] if x.get("image") == a["key"]]} for a in store.find("asset", scope=scope, client=client, limit=500)]


def sample():
    """the whole Cedar & Co. path with invented people, a repair shop as the second client, and our own page: to look at and to test. Twice is once."""
    data = json.loads(pathlib.Path(__file__).with_name("sample.json").read_text("utf-8")); rec = {r["ref"]: r for r in data["records"]}; firm, who, call = rec["cedar"]["data"], rec["maya"]["data"], rec["call"]["data"]
    try:
        from . import leads; leads.sample()
    except (ImportError, AttributeError): store.put("company", firm, key=rec["cedar"]["key"], scope="sample", source="sample.json", by="edith")
    cedar = create(firm["slug"], "garden", "sample"); project(firm["slug"], "sample")
    first = calls.save(call["note"], call["start"], call["tz"], call["way"], call["outcome"], call["minutes"], who["phone"], who["email"], who["name"], firm["name"], scope="sample", source="sample.json")
    two = calls.company_for("Lowgear Cycle Repair", "sample", trade="bicycle repair", phone="218-555-0117"); store.put("company", {"stage": "client"}, id=two["id"], by="edith")
    second = calls.save("Prices: Flat tire $18, Brakes $35, Gears $40, Chain $30, Wheel true $28, Full tune-up $110\nHours: Tuesday to Saturday, 10 to 6\nTurnaround: two days\n\"Half my day is people asking what a flat costs.\"", "2026-12-29T11:00-06:00", "America/Chicago", "in", "estimate", 6, "218-555-0117", "dana@lowgear.example", "Dana Ruiz", "Lowgear Cycle Repair", scope="sample", source="sample")
    create(two["slug"], "workshop", "sample"); create("agency", "agency", "sample"); return {"site": cedar["id"], "calls": [first["call"]["id"], second["call"]["id"]], "changes": [d["id"] for r in (first, second) for d in r["changes"] if d["status"] == "proposed"]}
