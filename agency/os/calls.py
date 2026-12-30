"""EDITH's call log: a typed note in, one call out, with what was said, the facts, who promised what, one task, one recap draft and one proposed change.

The note itself is never changed. Everything read out of it carries the words it came from (`src`), so a screen can point back at them.
Rules only, no model and no cost: what the rules are not sure of is listed under `open` for the owner instead of being guessed."""
import datetime as dt, json, re
from core import store
from core.tools import Refused

OUTCOMES = ("missed", "voicemail", "discovery", "estimate", "won", "lost", "support", "renewal")
DAYS = "monday tuesday wednesday thursday friday saturday sunday".split()
PLACE = r"[A-Z][\w'’.-]*[a-z](?: (?:[A-Z][\w'’-]*[a-z]))*"
WHEN = rf"(?:today|tomorrow|(?:on |by |next )?(?:{'|'.join(DAYS)})|\d{{4}}-\d\d-\d\d)"
CLOCK = r"(?:at |by |around |about )?(\d{1,2})(?::(\d\d))? ?([ap])\.?m\b\.?"
TOPICS = {"Where do you work?": r"where (?:do |are |they |we |you )*\w* ?(?:work|serve|cover|located)|service area|come (?:out )?to",
          "What does it cost?": r"how much|price|cost|charge|quote for", "How soon can you do it?": r"how (?:soon|long|fast)|when can you|turnaround|wait",
          "When are you open?": r"\bhours\b|open on|are you open", "Can I book online?": r"book online|online booking|book (?:a|an) (?:time|slot|visit) online"}


def now(): return dt.datetime.now().astimezone()
def digits(p): return re.sub(r"\D", "", p or "")[-10:]
def slugify(s): return re.sub(r"[^a-z0-9]+", "-", (s or "").lower().replace("&", " and ")).strip("-")[:40]
def listed(v):
    if isinstance(v, dict): v = [f"{a} {b}" for a, b in v.items()]
    return v if isinstance(v, str) else v[0] if len(v) == 1 else f"{', '.join(v[:-1])} and {v[-1]}" if v else ""


def zone(name, start):
    """the caller's own time zone; a computer without the zone list keeps the offset the call was logged with"""
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception: return start.tzinfo


def moment(text):
    try: d = dt.datetime.fromisoformat(text)
    except (TypeError, ValueError): raise Refused("The call needs a date and a time, like 2026-12-29T15:10-08:00.", "bad_input") from None
    return d if d.tzinfo else d.astimezone()


def due_in(text, start, tz=""):
    """('2026-12-30T10:00-08:00', sure) out of "tomorrow at 10 AM" said during a call that started then; ("", False) when no day is named"""
    day, clock = re.search(WHEN, text, re.I), re.search(CLOCK, text, re.I)
    if not day and not clock: return "", False
    z = zone(tz, start); local = start.astimezone(z); d = local.date(); w = day[0].lower().split()[-1] if day else "today"
    if w == "tomorrow": d += dt.timedelta(1)
    elif w in DAYS: d += dt.timedelta((DAYS.index(w) - d.weekday() - 1) % 7 + 1)
    elif w != "today": d = dt.date.fromisoformat(w)
    h, m = (int(clock[1]) % 12 + (12 if clock[3].lower() == "p" else 0), int(clock[2] or 0)) if clock else (17, 0)
    return dt.datetime.combine(d, dt.time(h, m), z).isoformat(timespec="minutes"), bool(clock)


def extract(note, start, tz=""):
    """what the rules can read in a note -> {said, facts, promises, open, next, due, src}; src["facts.areas"] = the exact words it came from"""
    start = moment(start); src, facts, promises, ask = {}, {}, [], []
    said = [q.strip() for q in re.findall(r"[\"“]([^\"”]{4,400})[\"”]", note)]
    for i, q in enumerate(said): src[f"said.{i}"] = q
    plain = re.sub(r"[\"“][^\"”]*[\"”]", lambda m: " " * len(m[0]), note)
    lines = [s.strip() for s in re.split(r"(?<=[a-z0-9)M][.!?])\s+(?=[A-Z])|\n+", plain) if s.strip()]
    def fact(k, v, s): facts[k] = v; src[f"facts.{k}"] = s
    for s in lines:
        if m := re.match(r"(areas?|hours|phone|email|address|offer|action|turnaround|prices)\s*:\s*(.+)", s, re.I):
            k = m[1].lower(); k = "areas" if k == "area" else k; v = m[2].strip(" .")
            if k == "prices": v = {a.strip(" ,"): b for a, b in re.findall(r"([A-Za-z][^$,;]*?)\s*[:=]?\s*(\$\d[\d,.]*\d|\$\d)", v)} or v
            fact(k, [x.strip() for x in re.split(r",| and ", v) if x.strip()] if k == "areas" else v, s); continue
        if m := re.search(rf"\b(?:[Ww]ork|works|working|serve|serves|cover|covers|travel to)\s+(?:in|across|around)?\s*((?:{PLACE})(?:(?:, (?:and )?| and | & )(?:{PLACE}))*)", s): fact("areas", re.split(r", and |, | and | & ", m[1].strip(" .")), s)
        if m := re.search(r"\b(?:[Ww]ants?|would like) (?:customers|people|visitors|callers|clients) to (?:be able to )?([a-z][^.,;]{3,60})", s): fact("action", m[1][0].upper() + m[1][1:].strip(), s)
        if m := re.search(r"\bopen ((?:mon|tue|wed|thu|fri|sat|sun|every|from|week)[^.;]+)", s, re.I): fact("hours", m[1].strip(), s)
        due, sure = due_in(s, start, tz)
        if due and (m := re.search(rf"\b(?:wants?|needs?|asked for|expects?|promised|send(?:ing)?|we(?:'ll| will)|i(?:'ll| will)|(she|he|they)(?:'ll| will))\b\s*(?:to )?(?:have |get |see |send )?(?:a |an |the |her |him |them )?(.+?)\s+(?={WHEN}|{CLOCK})", s, re.I)):
            src[f"promises.{len(promises)}"] = s; promises.append({"who": "them" if m[1] else "us", "what": m[2][0].upper() + m[2][1:], "due": due})
            if not sure: ask.append(f"What time: {m[2]}?")
        if s.endswith("?") or re.search(r"\b(?:maybe|not sure|perhaps|roughly|might)\b", s, re.I): ask.append(s)
    mine = next((p for p in promises if p["who"] == "us"), None)
    return {"said": said, "facts": facts, "promises": promises, "open": ask, "src": src, "next": f"Send the {mine['what'][0].lower() + mine['what'][1:]}" if mine else "", "due": mine["due"] if mine else ""}


# ---- who is calling
def contacts(scope): return [{"name": "", "email": "", "phone": "", "company": "", "stop": "", **c} for c in store.find("contact", scope=scope, limit=5000)]      # one found on a website often has no name


def match(phone="", email="", name="", scope="real"):
    """{"contact": the one person or None, "company": ..., "maybe": [people to choose from]}. A shared number is never settled by a guess."""
    p, e, n = digits(phone), (email or "").strip().lower(), (name or "").strip().lower(); people = contacts(scope)
    hit = [c for c in people if e and (c.get("email") or "").lower() == e] or [c for c in people if p and digits(c.get("phone")) == p]
    if n and len(hit) > 1: hit = [c for c in hit if c["name"].lower() == n] or hit
    named = [c for c in people if n and c["name"].lower() == n] if not hit else []
    if named and not (p or e): hit = named                                      # a name alone is enough; a name with a number nobody knows is only a maybe
    if len(hit) == 1: return {"contact": hit[0], "company": store.get(hit[0].get("company") or ""), "maybe": []}
    firms = [c for c in store.find("company", scope=scope, limit=5000) if p and digits(c.get("phone")) == p] if not hit else []
    return {"contact": None, "company": firms[0] if len(firms) == 1 else None, "maybe": [{"id": c["id"], "name": c["name"] or c["email"] or c["phone"], "company": (store.get(c.get("company") or "") or {}).get("name", "")} for c in hit or named]}


def company_for(name, scope, **more):
    slug = slugify(name)
    old = next((c for c in store.find("company", scope=scope, limit=5000) if c["name"].lower() == name.lower() or c.get("slug") == slug), None)
    if old: return old
    key = digits(more.get("phone"))  # two businesses can share one number: the second keeps its own record
    if not key or any(c["key"] == key for c in store.find("company", scope=scope, limit=5000)): key = f"{slug}|"
    return store.put("company", {"name": name, "slug": slug, "stage": "prospect", **more}, key=key, scope=scope, source="call", by="edith")


# ---- one call
def full(c):
    """a call another part of EDITH wrote may be thinner than ours: nothing on a screen may break on that"""
    return {"tz": "", "minutes": None, "way": "in", "phone": "", "outcome": "discovery", "note": "", "maybe": [], "status": "open", "said": [], "facts": {}, "promises": [], "open": [], "src": {}, "next": "", "due": "", "company": "", "contact": "", "lead": "", **c}


def save(note, start="", tz="", way="in", outcome="", minutes=None, phone="", email="", person="", company="", contact="", scope="real", source="typed note"):
    """log a call. The same call twice (same client, same start) is one call, one task, one draft; what the owner corrected stays."""
    at = moment(start or now().isoformat(timespec="minutes")); start = at.isoformat(timespec="minutes"); found = {"contact": store.get(contact), "company": None, "maybe": []} if contact else match(phone, email, person, scope)
    c = found["contact"]
    if c and c["scope"] != scope: raise Refused("That person belongs to another list (real and sample never mix).", "bad_input")
    firm = company_for(company, scope, phone=phone) if company else found["company"] or (store.get(c.get("company") or "") if c else None)
    if firm and not c and person: c = store.put("contact", {"name": person, "email": email, "phone": phone, "company": firm["id"], "stop": ""}, key=email.lower() or f"{digits(phone)} {person}", scope=scope, source="call", by="edith")
    slug = firm["slug"] if firm else ""; got = extract(note, start, tz)
    if not firm: got["open"].insert(0, "Who was this? " + (f"{len(found['maybe'])} people share that number." if found["maybe"] else "No company matches yet."))
    lead = next((x for x in store.linked(firm["id"], "for", "lead")), None) if firm else None
    with store.db():
        key = f"{slug}:{start}" if firm else f"?{digits(phone)}:{start}"; old = next(iter(find(scope, key=key)), None)
        if old and "src" in store.get(old["id"]): return {**detail(old["id"]), "again": True}
        call = store.put("call", {"company": firm["id"] if firm else "", "contact": c["id"] if c else "", "lead": lead["id"] if lead else "", "start": start, "tz": tz, "minutes": minutes, "way": way, "phone": phone or (c or {}).get("phone", ""),
                                  "outcome": outcome or ("missed" if way == "missed" else "discovery"), "note": note, "maybe": found["maybe"], "recording": "off", "status": "open", **got}, key=key, scope=scope, client=slug, source=source, by="edith")
        for x in (firm, c, lead):
            if x: store.link(call["id"], x["id"], "about")
        _after(call)
    return {**detail(call["id"]), "again": False}


def find(scope, key=None): return [full(r) for r in store.find("call", scope=scope, limit=5000) if key is None or r["key"] == key]


def _after(call):
    """the one task, the one recap draft and the one proposed change that belong to a call; run again after a correction"""
    firm, c = store.get(call["company"]) or {}, store.get(call["contact"]) or {}; who = firm.get("name") or c.get("name") or "the caller"; kw = dict(scope=call["scope"], client=call["client"], source=call["id"], by="edith")
    title = call["next"] or ("Call back " + (c.get("name") or call.get("phone") or who) if call["way"] == "missed" or call["outcome"] in ("missed", "voicemail") else "")
    if title:
        if c and c.get("name") and not call["next"] and firm: title += f", {who}"
        t = store.put("task", {"title": title if who in title else f"{title} for {who}", "status": "open", "due": call["due"], "next": "Open the call", "why": f"From the call on {day(call['start'], call['tz'])}", "room": "Agency"}, key=f"{call['id']}:next", **kw); store.link(t["id"], call["id"], "next")
    if call["way"] != "missed" and firm and (call["facts"] or call["promises"]):
        old = next((d for d in store.linked(call["id"], "for", "draft") if d["key"] == f"recap:{call['id']}"), None)
        if not old or old["status"] in ("ready", "blocked", "stale"):
            d = store.put("draft", {"lead": call["lead"], "step": "recap", "to": c.get("email", ""), "subject": f"What we agreed on {day(call['start'], call['tz'])}", "text": recap(call, firm, c), "evidence": [call["id"]], "preview": "",
                                    "status": "ready" if c.get("email") else "blocked", "why": ["Written from the call note, word for word"] if c.get("email") else ["No email address for this person yet"], "due": "", "blanks": ["Your name under the email"], "stamp": ""}, key=f"recap:{call['id']}", **kw); store.link(d["id"], call["id"], "for")
    if firm and call["facts"]:
        have = (client_brief(call["client"], call["scope"]) or {}).get("facts", {}); new = {k: {"was": (have.get(k) or {}).get("value"), "now": v, "quote": call["src"].get(f"facts.{k}", "")} for k, v in call["facts"].items() if (have.get(k) or {}).get("value") != v}
        old = next((d for d in store.linked(call["id"], "because", "decision")), None)
        if new or old:
            p = store.put("decision", {"title": f"Put {listed([LABEL.get(k, k) for k in new] or ['the facts'])} on the website", "facts": new, "call": call["id"], "status": "proposed" if new else "applied", "room": "Agency"}, key=f"{call['id']}:change", **kw); store.link(p["id"], call["id"], "because")


LABEL = {"areas": "the service area", "action": "the button", "hours": "the hours", "phone": "the phone number", "email": "the email address", "address": "the address", "offer": "the offer", "turnaround": "the turnaround", "prices": "the prices"}
def deal(client, scope):
    """the agreed work with a client: the project that has a scope; his own project folder for the same client is not one"""
    return next((p for p in store.find("project", scope=scope, client=client, limit=100) if p.get("scope_lines")), None)
def client_brief(client, scope): return next(iter(store.find("brief", scope=scope, client=client, limit=1)), None) if client else None


def day(iso, tz=""):
    d = moment(iso); d = d.astimezone(zone(tz, d)) if tz else d; return f"{d:%A}, {d:%B} {d.day}"


def clock(iso, tz=""):
    d = moment(iso); d = d.astimezone(zone(tz, d)) if tz else d; return f"{day(iso, tz)} at {d.hour % 12 or 12}{f':{d:%M}' if d.minute else ''} {'AM' if d.hour < 12 else 'PM'}"


def recap(call, firm, c):
    f, p = call["facts"], call["promises"]; out = [f"Hi {c.get('name', '').split(' ')[0] or 'there'},", "Thanks for the call. This is what I wrote down, so you can correct anything I got wrong."]
    if call["said"]: out.append(f"You told me: “{call['said'][0]}”")
    if f.get("areas"): out.append(f"You work in {listed(f['areas'])}. I will put that near the top of the homepage.")
    if f.get("action"): out.append(f"The main button will say “{f['action']}”.")
    out += [f"{k[0].upper() + k[1:]}: {listed(v)}." for k, v in f.items() if k not in ("areas", "action")]
    out += [f"{'I will send you the ' + x['what'][0].lower() + x['what'][1:] if x['who'] == 'us' else 'You will send ' + x['what'][0].lower() + x['what'][1:]} by {clock(x['due'], call['tz'])}, your time." for x in p]
    return "\n\n".join(out + ["If something is not right, just reply with the correction."])


def correct(id, by="owner", **edit):
    """the owner's corrections, saved once: they win over every later import. The note itself cannot be edited."""
    call = store.get(id)
    if not call or call["kind"] != "call": raise Refused("That call is not here.", "bad_input")
    call = full(call); edit = {k: v for k, v in edit.items() if v is not None}
    if "note" in edit: raise Refused("The original note stays as it was written. Correct the facts instead.", "bad_input")
    if edit.get("outcome") and edit["outcome"] not in OUTCOMES: raise Refused(f"The outcome is one of: {', '.join(OUTCOMES)}.", "bad_input")
    if "facts" in edit: edit["facts"] = {k: v for k, v in {**call["facts"], **edit["facts"]}.items() if v not in (None, "", [])}
    if edit.get("due"): moment(edit["due"])
    with store.db():
        if p := edit.pop("contact", None):                                  # an unknown or shared number, settled by the owner
            c = store.get(p); firm = store.get((c or {}).get("company") or "")
            if not firm or c["scope"] != call["scope"]: raise Refused("Pick a person who belongs to a company.", "bad_input")
            edit |= {"contact": p, "company": firm["id"], "maybe": [], "open": [x for x in call["open"] if not x.startswith("Who was this?")]}
            old, call = call, store.put("call", {**call, **edit}, key=f"{firm['slug']}:{call['start']}", scope=call["scope"], client=firm["slug"], source=call["source"], by=by); id = call["id"]   # it moves to its client: a new record, the unknown one goes
            if old["id"] != id:
                for t in store.linked(old["id"], "next", "task"): store.drop(t["id"])
                store.drop(old["id"])
            for x in (c, firm): store.link(id, x["id"], "about")
        call = full(store.put("call", edit, id=id, by=by)); _after(call)
    return detail(id)


def flags(c, answered=()):
    late = c["due"] and c["status"] != "done" and moment(c["due"]) < now(); missed = c["way"] == "missed" or c["outcome"] in ("missed", "voicemail")
    return [n for n, on in (("missed", missed and c["id"] not in answered), ("questions", bool(c["open"])), ("overdue", bool(late)), ("no next step", not c["next"] and not missed)) if on]


def rows(scope="real", q="", only="", client=None):
    """the log, newest call first. `q`: every word must be somewhere in the call, the person, the company, the date, the outcome or the next step"""
    calls = sorted((c for c in find(scope) if client is None or c["client"] == client), key=lambda c: moment(c["start"]), reverse=True); out = []; later = {}
    for c in calls:                                                          # newest first: a missed call is answered when a later call with the same person was not missed
        firm, p = store.get(c["company"]) or {}, store.get(c["contact"]) or {}; k = c["client"] or digits(c.get("phone")); fl = flags(c, {c["id"]} if later.get(k) else ()); later[k] = later.get(k) or c["way"] != "missed" and c["outcome"] not in ("missed", "voicemail")
        r = {"id": c["id"], "who": p.get("name") or c.get("phone") or "Unknown caller", "company": firm.get("name", ""), "start": c["start"], "tz": c["tz"], "way": c["way"], "outcome": c["outcome"], "next": c["next"], "due": c["due"], "flags": fl, "scope": c["scope"], "status": c["status"]}
        hay = " ".join([*map(str, r.values()), c["note"], c.get("phone", ""), day(c["start"], c["tz"]), json.dumps(c["facts"]), " ".join(c["open"])]).lower()
        if all(w in hay for w in q.lower().split()) and (not only or only in fl): out.append(r)
    return out


def detail(id):
    c = store.get(id)
    if not c or c["kind"] != "call": raise Refused("That call is not here.", "bad_input")
    c = full(c); near = store.linked(id); by = lambda k: [r for r in near if r["kind"] == k]
    site = next(iter(store.find("site", scope=c["scope"], client=c["client"], limit=1)), None) if c["client"] else None
    return {"call": c, "company": store.get(c["company"]), "contact": store.get(c["contact"]), "tasks": by("task"), "drafts": by("draft"), "changes": by("decision"), "site": site and site["id"], "when": clock(c["start"], c["tz"])}


def done(id, by="owner"):
    t = store.get(id)
    if not t or t["kind"] != "task": raise Refused("That task is not here.", "bad_input")
    t = store.put("task", {"status": "done"}, id=id, by=by)
    for c in store.linked(id, "next", "call"): store.put("call", {"status": "done"}, id=c["id"], by=by)
    return t


def briefing(company):
    """read this before you dial: the last talk, what is still promised, what changed on the site, the quote, three questions"""
    firm = store.get(company)
    if not firm or firm["kind"] != "company": raise Refused("That company is not here.", "bad_input")
    s, slug = firm["scope"], firm["slug"]; log = [full(store.get(r["id"])) for r in rows(s, client=slug)]; brief = client_brief(slug, s) or {}; have = set(brief.get("facts", {})) | {k for c in log for k in c["facts"]}
    ask = [q for c in log for q in c["open"]] + [q for k, q in (("areas", "Which towns do you work in?"), ("action", "What should a visitor do first: call, book or ask for a visit?"), ("hours", "When are you open?"), ("offer", "What do you want more of?"), ("budget", "What budget did you have in mind?"), ("decider", "Who else decides on this?")) if k not in have]
    return {"company": firm, "last": log[0] if log else None, "owed": [t for t in store.find("task", scope=s, client=slug, status="open")], "pages": [{"title": p["title"], "note": p.get("note", ""), "at": p["at"]} for p in store.find("page", scope=s, client=slug, limit=3)],
            "quote": deal(slug, s), "ask": list(dict.fromkeys(ask))[:3]}


def merge(keep, other, go=False):
    """two records of one person or company: a preview first, then the second one folds into the first (it can come back: store.undo)"""
    a, b = store.get(keep), store.get(other)
    if not a or not b or a["id"] == b["id"] or (a["kind"], a["scope"]) != (b["kind"], b["scope"]) or a["kind"] not in ("contact", "company"): raise Refused("Pick two people or two companies from the same list.", "bad_input")
    skip = {"id", "kind", "key", "scope", "client", "source", "by", "made", "at", "rev", "gone"}; add = {k: v for k, v in b.items() if k not in skip and v and not a.get(k)}; clash = {k: [a[k], v] for k, v in b.items() if k not in skip and v and a.get(k) and a[k] != v}
    if b.get("stop") and not a.get("stop"): add["stop"] = b["stop"]
    if a["kind"] == "company" and a.get("slug") != b.get("slug") and b.get("slug") and any(store.find(k, scope=b["scope"], client=b["slug"], limit=1) for k in ("site", "call", "project")): raise Refused(f"{b['name']} has its own calls or website. Those stay apart, so these two cannot be merged.", "denied")
    if go:
        with store.db():
            store.put(a["kind"], add, id=a["id"], by="owner")
            for r in store.linked(b["id"]):
                store.link(r["id"], a["id"], "about")
                if r.get(a["kind"]) == b["id"]: store.put(r["kind"], {a["kind"]: a["id"]}, id=r["id"], by="owner")
            store.drop(b["id"])
    return {"keep": store.get(keep), "adds": add, "clash": clash, "done": go}


def questions(scope="real"):
    """what callers and visitors keep asking, counted, with the calls behind every number"""
    calls = find(scope); asked = store.find("inquiry", scope=scope, limit=5000); out = []
    for t, pat in TOPICS.items():
        hit = [{"id": r["id"], "words": w, "at": r.get("start") or r["made"], "client": r["client"]} for r in calls + asked for w in [next((x for x in [*r.get("said", []), *r.get("open", []), r.get("message", "")] if re.search(pat, x or "", re.I)), "")] if w]
        if hit: out.append({"question": t, "times": len(hit), "of": len(calls) + len(asked), "from": hit})
    return sorted(out, key=lambda r: -r["times"])


def timeline(client, scope="real"):
    """one history of one client: everything that carries its name, and nothing else"""
    if not client: raise Refused("Say which client.", "bad_input")
    out = [{"id": r["id"], "kind": r["kind"], "at": moment(r["start"]).timestamp() if r["kind"] == "call" else r["made"], "say": {"call": lambda: f"Call: {r['next'] or r['outcome']}", "draft": lambda: f"Draft: {r['subject']}", "inquiry": lambda: f"{r['name']} filled in the form", "page": lambda: f"{r['title']}: {r.get('note', '')}", "decision": lambda: r["title"], "task": lambda: r["title"], "project": lambda: r["title"], "invoice": lambda: f"Invoice {r['status']}: ${r['total']:,}", "note": lambda: r["text"]}.get(r["kind"], lambda: r.get("name") or r.get("title") or r["kind"])(), "status": r.get("status", "")}
           for r in store.find(scope=scope, client=client, limit=2000) if r["kind"] not in ("asset", "brief", "file", "approval")]
    return sorted(out, key=lambda r: -r["at"])


def today(scope="real"):
    """the short list: every line is a record he can open, the late ones first"""
    out, t0 = [], now(); name = lambda r: next((c["name"] for c in store.find("company", scope=scope, slug=r["client"], limit=1)), "") if r["client"] else ""
    def add(r, say, sub, do, due="", rank=5): out.append({"id": r["id"], "kind": r["kind"], "say": say, "sub": sub, "do": do, "due": due, "late": bool(due) and moment(due) < t0, "scope": r["scope"], "rank": rank})
    for t in store.find("task", scope=scope, room="Agency", limit=500):
        if t["status"] != "done": add(t, t["title"], t.get("why", ""), "Open", t["due"] or "", 1 if t["title"].startswith("Call back") else 2)
    for d in store.find("decision", scope=scope, room="Agency", status="proposed"): add(d, d["title"], f"{name(d)} said so on the phone", "Decide", rank=2)
    for d in store.find("draft", scope=scope, limit=500):
        if d["status"] == "ready": add(d, f"Read the email to {next((c['name'] for c in contacts(scope) if c['name'] and c['email'] == d['to']), d['to'] or 'nobody yet')}", d["subject"] + ". " + (name(d) or (store.get(d.get("lead") or "") or {}).get("name", "")), "Read", d.get("due") or "", 3)
        elif d["status"] == "delivered" and d["step"] == "proposal": add(d, "Proposal without an answer", name(d), "Open", rank=4)
    for s in store.find("site", scope=scope, state="review"): add(s, f"{s['title']}: look at the page and approve it", "Website ready for your eye", "Look", rank=3)
    for i in store.find("invoice", scope=scope, limit=500):
        if i["status"] == "sent" and i.get("due") and moment(i["due"]) < t0: add(i, f"${i['total']:,} is overdue", name(i), "Open", i["due"], 1)
    for p in store.find("project", scope=scope, limit=500):
        if p.get("renews") and moment(p["renews"]) - t0 < dt.timedelta(30): add(p, f"{p['title']} renews soon", name(p), "Open", p["renews"], 4)
    return sorted(out, key=lambda r: (not r["late"], r["rank"], r["due"] or "9"))
