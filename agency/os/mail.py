"""EDITH: the emails. Drafts, the queue that waits for him, follow-ups, replies, opt-outs, and what happens when a delivery is not certain.

NOTHING HERE SENDS. `Box` is a folder on this computer that plays the post office for tests and refuses every real record. The owner sends from his own
mailbox and taps "I sent it" (`sent`). Law we follow (docs/COLD_CALLING_RULES.md, part 7): true name, honest subject, postal address, a way to say no."""
import datetime as dt, hashlib, json, re, time
from agency import bot as B
from agency.autopilot import core as AP
from core import store
from . import leads as L

STEPS, WAIT = ("first", "second", "last"), dict(zip(("second", "last"), B.FOLLOW_UP_DAYS))   # days after the first mail, the numbers the nightly bot uses
OPEN = ("blocked", "ready", "approved", "stale")
NO = 'This is a sales email. Reply "no thanks" and I will not write again.'
SAY = {  # one observation he can check in ten seconds, in the words of a neighbour: what we saw, what it costs him, what we would do
    "wrong_number": "Your website shows one phone number, but the button under it dials a different one ({quote}). If the second one is an old number, those calls never reach you.",
    "dead_tap": "I tapped the phone number on your website ({quote}) and nothing happened. It looks like a button, but it isn't connected to a call.",
    "contact_broken": "The contact link on your home page opens an error page, so a visitor who wants a price can't reach you there.",
    "placeholder": "Your home page still shows filler text (\"{quote}\").",
    "mail_broken": "The email link on your home page opens a web address instead of an email.",
    "no_phone_layout": "I opened your website on a phone and it shows the full desktop page, so the words are too small to read without zooming.",
    "not_secure": "Your website opens without https, so the browser marks it \"Not secure\".",
    "no_form": "I looked for a way to ask for a price on your website and found no form, only a number to call.",
    "title": "The line Google shows for your website is \"{quote}\". It doesn't say what you do or where.",
    "asked": "Thank you for writing to us."}


def drafts(scope, **where): return [d for d in store.find("draft", scope=scope, limit=100000, **where) if d.get("step") in (*STEPS, "reply") and d.get("lead")]


def blanks():
    p = L.profile(); return [k for k in ("name", "your_name", "email", "postal_address") if not p.get(k)]


def sign():
    p = L.profile(); v = lambda k, w: p.get(k) or f"[{w}]"
    return f"{v('your_name', 'your first name')}\n{v('name', 'agency name')}", f"\n\n--\n{v('name', 'agency name')}, {v('postal_address', 'mailing address')}\n{NO}"


def stamp(d): return hashlib.sha256(json.dumps([d.get(k) for k in ("to", "subject", "text", "step")]).encode()).hexdigest()[:16]


def words(lead, step, ev):
    """the plain first version from the evidence; he or an agent may rewrite it, the checks below run either way"""
    use = [e for e in ev if e["code"] in SAY] ; top = use[0] if use else None; me, foot = sign(); o, name = lead.get("offer") or {}, lead["name"]
    if not top: return "", ""
    see = SAY[top["code"]].format(quote=re.sub(r"\s*->\s*tel:", " and ", top.get("quote", ""))); job = o.get("title", "a small fix"); job = job[0].lower() + job[1:]
    if step == "first":
        ask = "Want me to send you a picture of how it could look? It costs nothing to see." if lead["type"] == "prospect" else "When is a good time for a ten-minute call this week?"
        more = f"\n\nWhat I'd suggest: {job}. One small job, and you can test it yourself on your phone." if lead["type"] == "prospect" else ""
        return {"no_phone_layout": "your website on a phone", "wrong_number": "the phone number on your website", "dead_tap": "the phone number on your website"}.get(top["code"], "your request" if lead["type"] != "prospect" else "your website"), f"Hi,\n\n{see}{more}\n\n{ask}\n\nThanks,\n{me}{foot}"
    if step == "second": return "one more note about your website", f"Hi,\n\nI wrote a few days ago about {name}'s website. It's easy to check: {top['fact'][0].lower() + top['fact'][1:]}\n\nIf you'd like to see the fixed version first, reply \"yes\" and I'll send a picture.\n\nThanks,\n{me}{foot}"
    return "last note about your website", f"Hi,\n\nI'll leave it here so I don't fill your inbox. If you ever want that fix for {name}, reply any time.\n\nThanks,\n{me}{foot}"


def _old(iso, days, now):
    try: return (dt.datetime.fromtimestamp(now, dt.timezone.utc) - dt.datetime.fromisoformat(iso)).days > days
    except (ValueError, TypeError): return True


def problems(d, now=None):
    """[] = he can say yes to it. Everything that is missing, in plain words."""
    now, lead, out = now or time.time(), store.get(d["lead"]), []; ev = [store.get(i) for i in d.get("evidence", [])]; scope = d["scope"]
    c = store.get(lead.get("company", "")) or {}; r = lead.get("route") or {}
    if why := L.held(scope): out.append(why)
    if why := L.suppressed(d["to"], c.get("site"), c.get("phone"), lead["name"], scope, [lead.get("row_id")]): out.append(f"do not contact: {why}")
    if lead["stage"] in ("rejected", "stopped", "lost"): out.append(f"this lead is {lead['stage']}")
    if r.get("how") != "email" or L.norm(r.get("value")) != d["to"]: out.append("the address is not the one the business prints")
    if any(m["way"] == "in" for m in store.linked(lead["id"], "about", "message")) and d["step"] in STEPS: out.append("they already answered")
    if other := [x for x in drafts(scope, to=d["to"]) if x["id"] != d["id"] and x["step"] == d["step"] and x["lead"] != d["lead"] and x["status"] not in ("stopped",)]: out.append(f"the same address already has a mail for {store.get(other[0]['lead'])['name']}")
    if d["step"] in STEPS and lead["type"] == "prospect":
        if not [e for e in ev if e]: out.append("no evidence behind it")
        elif any(_old(e["checked"], L.FRESH_DAYS, now) for e in ev if e): out.append(f"the website was last checked more than {L.FRESH_DAYS} days ago")
        out += [f"proof they are open and good: {x}" for x in L.alive(lead["id"], dt.date.fromtimestamp(now))]
    if b := blanks(): out.append("you still have to decide: " + ", ".join(x["ask"] for x in L.setup() if x["field"] in b))
    p, t = L.profile(), f"{d['subject']}\n{d['text']}"; body = d["text"].split("\n--\n")[0]
    if "no thanks" not in d["text"].lower(): out.append("no way to say no")
    if not b and p["postal_address"] not in d["text"]: out.append("no mailing address in it")
    if re.search(r"\[(your first name|agency name|mailing address)\]", t) and not b: out.append("an open blank is still in the text")
    if re.match(r"\s*(re|fwd?):", d["subject"], re.I) and not d.get("reply_to"): out.append("the subject pretends to be an answer")
    if re.search(r"\[Your answer", t): out.append("your own words are still missing in it")
    if s := B.slop_problems(body): out.append("words that read like a mass mail: " + ", ".join(s))
    if len(body.split()) > 130: out.append("longer than 130 words")
    if m := [x for x in re.findall(r"\$\s?([\d,]+)", body) if int(x.replace(",", "") or 0) not in {int(v) for v in (lead.get("offer", {}).get("price"), lead.get("offer", {}).get("monthly")) if v}]: out.append("a price that is not in the offer: $" + ", $".join(m))
    links = set(re.findall(r"https?://[^\s)>\"']+", body)); ok = {p.get("site") or "", *(e.get("url", "") for e in ev if e)} - {""}
    if links - ok: out.append("a link we do not know: " + ", ".join(sorted(links - ok)))
    return out


def check(d, now=None, by=L.WHO):
    """look again and set the status. A yes counts only for exactly the text and the campaign he said yes to."""
    if d["status"] not in OPEN: return d
    why = problems(d, now); keep = d["status"] == "approved" and not why and d.get("yes") == [stamp(d), allowed()] and not expired(now)
    status = "approved" if keep else "stale" if d.get("stale") else "blocked" if why else "ready"
    return store.put("draft", {"status": status, "why": ([d["stale"]] if d.get("stale") else []) + why, "stamp": stamp(d), "blanks": blanks()}, id=d["id"], by=by)


def write(lead_id, step="first", subject=None, text=None, due="", by=L.WHO, now=None, **more):
    """one draft per lead and step, however often it is asked for. What he typed stays his."""
    lead = store.get(lead_id)
    if why := L.held(lead["scope"]): raise Held(why)
    old = store.find("draft", scope=lead["scope"], limit=1, lead=lead_id, step=step); old = old[0] if old else None
    if old and old["status"] not in OPEN: return old
    ev = [e for e in L.evidence(lead_id) if e["code"] != "alive"]
    if step == "first" and not old and (same := [x for x in drafts(lead["scope"], to=L.norm((lead.get("route") or {}).get("value")), step="first") if x["lead"] != lead_id]):
        store.log(L.WHO, f"{lead['name']}: that address already has a draft for another lead", ref=lead_id); return same[0]
    s, t = words(lead, step, ev); custom = old and old.get("custom") and text is None and not old.get("stale")
    data = {"lead": lead_id, "step": step, "to": L.norm((lead.get("route") or {}).get("value")), "evidence": [e["id"] for e in ev], "preview": next((x["id"] for x in store.linked(lead_id, "preview", "site")), ""), "stale": "", "status": old["status"] if old else "blocked", **more}
    if due: data["due"] = due
    if not custom: data |= {"title": f"Email to {lead['name']}", "subject": subject or (old and old.get("custom") and not old.get("stale") and old["subject"]) or s, "text": (text.rstrip() + ("" if NO in text else sign()[1])) if text else t, "custom": bool(text)}
    if not (old or data["text"]): return None
    d = store.put("draft", data, id=old["id"] if old else None, key=f"{lead_id}:{step}", scope=lead["scope"], source=lead_id, by=by); store.link(d["id"], lead_id, "for")
    for e in ev: store.link(d["id"], e["id"], "uses")
    if lead["stage"] == "new": store.put("lead", {"stage": "ready", "next": "Say yes to the email"}, id=lead_id, by=L.WHO)
    return check(d, now)


def refill(scope="real"):
    """he filled in the blanks: put them into every open draft"""
    p = L.profile(); names = {"[your first name]": p["your_name"], "[agency name]": p["name"], "[mailing address]": p["postal_address"]}
    for d in drafts(scope):
        if d["status"] in OPEN and (t := re.sub("|".join(map(re.escape, names)), lambda m: names[m[0]] or m[0], d["text"])) != d["text"]: check(store.put("draft", {"text": t}, id=d["id"], by="owner" if d["by"] == "owner" else L.WHO))


def queue(scope="real", now=None):
    """everything that waits for him, ready ones first: the exact words, the address, why it is held"""
    rows = [check(d, now) for d in drafts(scope) if d["status"] in OPEN]
    return sorted(({**d, "name": (store.get(d["lead"]) or {}).get("name", "")} for d in rows), key=lambda d: (("ready", "approved", "stale", "blocked").index(d["status"]), d.get("due") or "", d["name"]))


# ------------------------------------------------------------------ what he allows
def policy(**change):
    """the campaign: who, how many, until when. Any change ends every earlier yes."""
    p = store.find("campaign", scope="real", limit=1, id_name="outreach"); p = p[0] if p else store.put("campaign", {"id_name": "outreach", "who": "businesses in the profile's trades and area", "expires": "", "per_day": 5, "follow_ups": 2, "budget": 0, "paused": False, "hours": [9, 16]}, key="outreach", by=L.WHO)
    return store.put("campaign", change, id=p["id"], by="owner") if change else p


def allowed(): p = L.profile(); return [policy()["rev"], *(str(p.get(k)) for k in ("trades", "town", "miles", "excluded"))]       # what his yes stood on: other rules or another area = ask again


def expired(now=None): e = policy().get("expires"); return bool(e) and dt.date.fromtimestamp(now or time.time()).isoformat() > e


def approve(pairs, now=None):
    """his yes to these exact texts: [[draft id, stamp he saw], ...]. A text that changed since is not covered."""
    done, no = [], []
    for i, seen in pairs:
        d = store.get(i)
        if d and d["kind"] == "draft" and d["status"] in OPEN: d = check(d, now)
        if not d or d["kind"] != "draft" or d["status"] != "ready" or stamp(d) != seen or expired(now): no.append({"id": i, "why": (d or {}).get("why") or ["the text changed since you saw it, or it is not ready"]}); continue
        done.append(store.put("draft", {"status": "approved", "yes": [seen, allowed()]}, id=i, by=L.WHO))
    return done, no


# ------------------------------------------------------------------ delivery: the test post office, and his own hand
class Held(Exception): "a do-not-contact list is missing: nothing is written"


class Uncertain(Exception): "the post office did not say whether it took the mail"


class Box:
    """a folder that plays the post office. fail: "" | "lost" (no answer, not taken) | "late" (no answer, but taken)"""
    def __init__(self, fail=""): self.dir, self.fail = store.home() / "test-mail", fail; self.dir.mkdir(exist_ok=True)
    def path(self, mid): return self.dir / (re.sub(r"\W", "_", mid) + ".json")
    def has(self, mid): return self.path(mid).exists()
    def all(self): return [json.loads(p.read_text()) for p in sorted(self.dir.glob("*.json"))]
    def take(self, m):
        if self.fail != "lost": self.path(m["id"]).write_text(json.dumps(m))
        if self.fail: raise Uncertain("no answer")


def deliver(id, box, now=None):
    """TEST AND SAMPLE ONLY. The mark `sending` is saved before the mail leaves, so a crash can never send it twice."""
    now = now or time.time()
    with store.db():
        d = store.get(id)
        if d["scope"] == "real": raise PermissionError("this app does not send real mail")
        if d["status"] in ("sending", "unsure", "delivered", "stopped"): return d
        d = check(d, now)
        if policy()["paused"] or store.meta("stop"): return d
        if d["status"] != "approved" or (d.get("due") or "") > L.iso(now): return d
        d = store.put("draft", {"status": "sending", "mid": f"<{d['id']}.{stamp(d)}@olympus.example>", "tried": L.iso(now)}, id=id, by=L.WHO)
    try: box.take({"id": d["mid"], "to": d["to"], "subject": d["subject"], "text": d["text"], "reply_to": d.get("reply_to", "")})
    except Exception as e: return store.put("draft", {"status": "unsure", "why": [f"The post office did not answer ({type(e).__name__}). It may have arrived. Held: it is never sent again by itself."]}, id=id, by=L.WHO)
    return _delivered(d, d["mid"], now)


def _delivered(d, mid, now, how="test mailbox"):
    with store.db():
        d = store.put("draft", {"status": "delivered", "why": [], "when": L.iso(now), "how": how, "mid": mid}, id=d["id"], by=L.WHO); lead = store.get(d["lead"])
        m = store.put("message", {"lead": lead["id"], "draft": d["id"], "way": "out", "from": L.profile().get("email", ""), "to": d["to"], "subject": d["subject"], "text": d["text"], "reply_to": d.get("reply_to", ""), "sort": "", "when": L.iso(now)}, key=mid, scope=d["scope"], by=L.WHO); store.link(m["id"], lead["id"], "about")
        if lead["stage"] in ("new", "ready"): store.put("lead", {"stage": "contacted", "next": "Wait for an answer"}, id=lead["id"], by=L.WHO)
        nxt = {"first": "second", "second": "last"}.get(d["step"])
        if nxt and not L.held(d["scope"]) and STEPS.index(nxt) <= policy()["follow_ups"] and lead["type"] == "prospect": write(lead["id"], nxt, due=due(d, nxt, now), now=now)
    return store.get(d["id"])


def eastern():
    """New York time; a Windows PC without the time zone list uses its own clock, which stands there"""
    from zoneinfo import ZoneInfo
    try: return ZoneInfo("America/New_York")
    except Exception: return dt.datetime.now().astimezone().tzinfo


def due(d, step, now):
    """a weekday morning, 9:15 Eastern"""
    t = dt.datetime.fromtimestamp(now, eastern()) + dt.timedelta(days=WAIT[step] - (WAIT["second"] if step == "last" else 0)); t = t.replace(hour=9, minute=15, second=0, microsecond=0)
    while t.weekday() > 4: t += dt.timedelta(days=1)
    return L.iso(t.timestamp())


def sent(id, now=None):
    """he sent this one himself, from his own mailbox"""
    d = store.get(id); return d if d["status"] == "delivered" else _delivered(d, d.get("mid") or f"by-hand:{id}", now or time.time(), "sent by you")


def settle(id, arrived, now=None):
    """his answer about an uncertain one: it arrived, or it surely did not (then it goes back to the queue for a fresh yes)"""
    d = store.get(id)
    if d["status"] != "unsure": return d
    return _delivered(d, d["mid"], now or time.time(), "confirmed by you") if arrived else check(store.put("draft", {"status": "ready", "yes": None, "why": []}, id=id, by=L.WHO), now)


def reconcile(box=None, scope="test", now=None):
    """after a crash or a time-out: a mail found in the outbox is delivered; one that is not found stays held for him. Never a second copy."""
    out = {"found": 0, "held": 0}
    for d in drafts(scope):
        if d["status"] not in ("sending", "unsure"): continue
        if box and d.get("mid") and box.has(d["mid"]): _delivered(d, d["mid"], now or time.time()); out["found"] += 1
        else: store.put("draft", {"status": "unsure", "why": ["We do not know if it arrived. Look in the sent folder, then say so here. It is never sent again by itself."]}, id=d["id"], by=L.WHO); out["held"] += 1
    return out


# ------------------------------------------------------------------ what comes back
SORTS = [("scheduling", r"\b(what time|when (can|could|are) (we|you)|available|calendar|(mon|tues|wednes|thurs|fri)day (at|works|morning|afternoon))\b"), ("referral", r"\b(talk to|speak (to|with)|contact|ask|try) (my|our) (wife|husband|son|partner|brother|office manager|nephew|web|friend)|forward(ed)? (this|you) to|someone (else )?who (needs|could use)"),
         ("wrong contact", r"\b(wrong (person|address|email|number|company)|no longer (work|own|with)|not (the|my) (right|company|business)|don'?t own)\b"),
         ("objection", r"\b(too (expensive|much|high)|can'?t afford|already have (a|someone|somebody)|no budget|had bad luck|got burned|scam)\b")]


def sort(subject, sender, text):
    """bounce | unsubscribe | decline | wrong contact | referral | scheduling | objection | question | interested | needs review. Rules, no guessing: what fits two boxes or none goes to him."""
    k = AP.classify(subject, sender, text); t = AP.trim(text, mask=False).lower()
    if k == "bounce": return "bounce"
    if re.search(r"unsubscribe|remove (me|us)|take (me|us) off|stop (emailing|writing|contacting)|do(n'?t| not) (email|contact|write)|no thanks|leave (me|us) alone|^\s*(stop|no)\W*$", t, re.M): return "unsubscribe"
    if re.search(r"not interested|no,? thank you|we'?re (all set|good)|\bpass\b", t): return "decline"
    hits = [n for n, rx in SORTS if re.search(rx, t)]
    if len(hits) == 1: return hits[0]
    if len(hits) > 1 or len(t.split()) < 1: return "needs review"
    return "question" if "?" in t or AP.PRICEQ.search(t) else "interested" if AP.INTERESTED.search(t) else "needs review"


def stop(lead_id, why, final=False):
    """nothing more goes out to this lead by itself"""
    n = 0
    for d in store.linked(lead_id, "for", "draft"):
        if d["status"] in OPEN: store.put("draft", {"status": "stopped", "why": [why]}, id=d["id"], by=L.WHO); n += 1
    if final: store.put("lead", {"stage": "stopped", "reason": why, "next": ""}, id=lead_id, by=L.WHO)
    return n


def opt_out(lead_id, why="They asked us to stop.", address=""):
    """at once, for the address, their own domain, website and phone; it never runs out"""
    lead = store.get(lead_id); c = store.get(lead["company"]) or {}; mail = L.norm(address) or L.norm((lead.get("route") or {}).get("value")); dom = mail.split("@")[-1] if "@" in mail else ""
    for w in {mail, dom if dom not in L.FREE else "", L.site_host(c.get("site")), B.phone10(c.get("phone"))} - {""}: L.suppress(w, why, lead["scope"])
    if lead.get("contact"): store.put("contact", {"stop": why}, id=lead["contact"], by=L.WHO)
    n = 0
    for x in store.find("lead", scope=lead["scope"], limit=100000):                                    # another lead behind the same address or website stops too
        cx = store.get(x["company"]) or {}
        if x["id"] == lead_id or x["stage"] not in ("won", "stopped", "rejected") and L.suppressed((x.get("route") or {}).get("value") if (x.get("route") or {}).get("how") == "email" else "", cx.get("site"), cx.get("phone"), "", lead["scope"]): n += stop(x["id"], why, final=True)
    return n


def receive(m, scope="real", now=None):
    """one incoming mail {id, from, subject, text, reply_to} -> stored once, tied to its lead, sorted, and the follow-ups stopped"""
    now = now or time.time(); old = store.find("message", scope=scope, limit=1, mid=m["id"])
    if old: return old[0]
    ref = store.find("message", scope=scope, limit=1, mid=m.get("reply_to")) if m.get("reply_to") else []; out = drafts(scope, mid=m.get("reply_to")) if m.get("reply_to") else []
    who, k = L.norm(m["from"]), sort(m.get("subject", ""), m["from"], m.get("text", ""))
    if k == "bounce": to = AP.bounced_address(m.get("text", ""), {d["to"] for d in drafts(scope)}); who = to or who
    person = store.find("contact", scope=scope, limit=1, email=who); hits = [store.get(out[0]["lead"])] if out else [store.get(ref[0]["lead"])] if ref else [x for x in store.find("lead", scope=scope, limit=100000) if L.norm((x.get("route") or {}).get("value")) == who or person and x.get("contact") == person[0]["id"]]
    lead = hits[0] if len(hits) == 1 else None
    if not lead: k = k if k == "unsubscribe" else "needs review"
    with store.db():
        r = store.put("message", {"mid": m["id"], "lead": lead["id"] if lead else "", "way": "in", "from": who, "to": m.get("to", ""), "subject": m.get("subject", ""), "text": m.get("text", ""), "reply_to": m.get("reply_to", ""), "sort": k, "when": L.iso(now)}, key=m["id"], scope=scope, by=L.WHO)
        if k == "unsubscribe" and not lead: L.suppress(who, "They asked us to stop.", scope)
        if not lead: return r
        store.link(r["id"], lead["id"], "about")
        if k in ("unsubscribe", "bounce"): opt_out(lead["id"], "They asked us to stop." if k == "unsubscribe" else "The address does not take mail.", who) if k == "unsubscribe" else (L.suppress(who, "The address does not take mail.", scope), stop(lead["id"], "The address does not take mail.", final=True))
        elif k == "decline": stop(lead["id"], "They said no."); store.put("lead", {"stage": "lost", "reason": "They said no.", "next": ""}, id=lead["id"], by=L.WHO)
        else:
            stop(lead["id"], "They answered."); store.put("lead", {"stage": lead["stage"] if lead["stage"] in ("won", "proposal") else "talking", "next": f"Answer them ({k})"}, id=lead["id"], by=L.WHO)
            t = store.put("task", {"title": f"Answer {lead['name']} ({k})", "status": "open", "due": L.iso(now + 86400), "next": "Read their mail, then the draft", "why": AP.trim(m.get("text", ""), mask=False, limit=200), "room": "Agency"}, key=f"{r['id']}:answer", scope=scope, by=L.WHO); store.link(t["id"], lead["id"], "next")
            answer(lead, r, k, now)
    return store.get(r["id"])


def times(now=None, n=2):
    """two free half hours in the next working days, 10:00 and 14:00 Eastern, checked against the calendar he connected"""
    at = lambda s: dt.datetime.fromisoformat(s).timestamp(); busy, out = [], []; t = dt.datetime.fromtimestamp(now or time.time(), eastern()).replace(minute=0, second=0, microsecond=0)
    for e in store.find("event", scope="real", limit=100000):
        if e.get("status") == "cancelled" or e.get("day") or not e.get("busy", True): continue
        try: a = at(e["start"]); busy.append((a, at(e["end"]) if e.get("end") else a + 3600))
        except (KeyError, ValueError, TypeError): pass
    for day in range(1, 15):
        for h in (10, 14):
            x = (t + dt.timedelta(days=day)).replace(hour=h); s = x.timestamp()
            if x.weekday() < 5 and not any(a < s + 1800 and b > s for a, b in busy) and not any(o[:10] == x.isoformat()[:10] for o in out): out.append(x.isoformat(timespec="minutes"))
            if len(out) == n: return out
    return out


def answer(lead, m, k, now=None):
    """a first version of our answer; only facts we have. No offer changes, no promises, nothing on an unclear mail."""
    me, foot = sign(); o = lead.get("offer") or {}; two = " or ".join(store.nice(dt.datetime.fromisoformat(x), "%A %B %d at %I %p") for x in times(now)) + " Eastern"
    say = {"interested": f"Thanks for writing back. The job would be: {'; '.join(o.get('scope') or ['what you asked for'])}. You can check it yourself: {'; '.join(o.get('accept') or ['we agree on that first'])}.\n\nI can call you {two}. Does one of those work?",
           "scheduling": f"Thanks for writing back. I can call you {two}. Which one suits you?", "question": "Thanks for the question. [Your answer here: this needs you.]", "objection": "Thanks for being straight with me. [Your answer here: this needs you.]",
           "referral": "Thank you. I'll write to them and say you sent me, if that is all right with you.", "wrong contact": "Sorry about that, and thanks for telling me. I won't write to this address again."}.get(k)
    if not say or L.held(lead["scope"]): return None
    d = store.put("draft", {"title": f"Answer to {lead['name']}", "lead": lead["id"], "step": "reply", "to": m["from"], "subject": m["subject"] if m["subject"].lower().startswith("re:") else "Re: " + m["subject"], "text": f"Hi,\n\n{say}\n\nThanks,\n{me}{foot}", "reply_to": m["mid"], "evidence": [], "preview": "", "status": "blocked", "stale": "", "why": ["An answer always waits for your eyes."], "kind_of": k}, key=f"reply:{m['mid']}", scope=lead["scope"], by=L.WHO)
    store.link(d["id"], lead["id"], "for"); return d


def brief(lead_id):
    """before he calls: who, what we saw, what was said, three questions"""
    x = L.detail(lead_id); lead = x["lead"]
    return {"who": lead["name"], "town": lead.get("town", ""), "phone": (x["company"] or {}).get("phone", ""), "saw": [e["fact"] for e in x["evidence"]], "said": [AP.trim(m["text"], mask=False, limit=300) for m in x["messages"] if m["way"] == "in"][-3:], "offer": lead.get("offer", {}).get("title", ""),
            "ask": ["Where do most of your jobs come from now?", "What would you want a visitor to do first on your website?", "Who else decides, and when would you want it done?"]}
