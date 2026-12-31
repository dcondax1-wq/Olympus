"""EDITH's tools: find, prove, write, wait for his yes. There is no tool that sends, posts, pays or signs, on purpose."""
import re, time
from agency import bot as B, focus as F
from agency.os import leads, mail, run
from . import context, store, tools
from .tools import Refused, call, tool

T, INT = {"type": "string"}, {"type": "integer"}; DAILY = "agency_day"; s = lambda n, w, many=None: f"{n} {w if n == 1 else many or w + 's'}"


def pick(kind, q):
    """by id, or by a few words of the name"""
    r = store.get(q); r = r if r and r["kind"] == kind else None
    if not r and kind == "lead": hits = [x for x in store.find("lead", q, limit=20, scope="real") if x["stage"] != "rejected"] or store.find("lead", q, limit=2, scope="real"); r = hits[0] if len({x["id"] for x in hits}) == 1 else None
    if not r and kind == "draft" and (x := pick("lead", q)): ds = sorted((d for d in store.linked(x["id"], "for", "draft") if d.get("step") and d["status"] not in ("delivered", "stopped")), key=lambda d: d["at"]); r = ds[-1] if ds else None
    if not r: raise Refused(f"I found no single {'business' if kind == 'lead' else 'email'} for \"{q}\". Say the full name.", "bad_input")
    return r


def short(x): return {**{k: x.get(k) for k in ("id", "name", "type", "stage", "town", "miles", "need", "why", "score", "reason", "next", "due", "checked")}, "title": x["name"], "state": x.get("reason") or x.get("need", "")}
def card(d): return {k: d.get(k) for k in ("id", "title", "to", "subject", "text", "status", "why", "stamp", "step", "due", "lead", "preview", "scope")}


# ---- the day
@tool("agency_day", "Do the agency's daily work: replies, follow-ups, new businesses, drafts", "Agency", "write", {"again": {"type": "boolean"}}, hear=[r"^(?:run|do|start) (?:the |my )?agency(?:'s)?(?: day| work)?\b", r"^(?:find|look for|get)(?: me)?(?: some| new| more)* (?:leads|clients|customers|prospects)"])
def agency_day(ctx, again=False):
    try: return run.run(ctx, again=again)
    except run.Busy as e: raise Refused(str(e), "limit")


@tool("edith_brief", "What the agency has, what waits for you, what I can do alone", "Agency", "read", {}, hear=[r"^(?:how is|how's|show me|open|status of) (?:the |my )?agency\b", r"what can you (?:finish|do|get done)(?: today)? without me", r"edith(?:'s)? (?:brief|report|status)"])
def edith_brief(ctx):
    b = run.briefing(); L_, m, n = b["leads"], b["emails"], b["now"]
    say = f"{s(L_['open'], 'business', 'businesses')} worth writing to, {L_['rejected']} turned down. {s(m['waiting'], 'email')} waiting, {m['ready']} ready for your yes, {m['sent']} sent." + ("" if n else " The agency day has not run yet.") + (f" Next for you: {b['decisions'][0]['do']}." if b["decisions"] else "")
    alone = ["Look for new businesses and check their websites", "Look again at websites older than a week", "Write drafts and follow-ups", "Sort replies and stop the follow-ups"]
    return {"say": say, "items": [{"title": d["do"], "state": d["why"], "evidence": d["ids"]} for d in b["decisions"]], "alone": alone, "brief": b}


@tool("agency_replay", "Play the three bad nights with invented businesses and show if the agency survives them", "Agency", "read", {}, hear=[r"(?:replay|test) (?:the )?(?:last )?(?:failed )?agency (?:run|day)"])
def agency_replay(ctx): r = run.replay(); good = sum(x["ok"] for x in r); return {"say": f"{good} of {len(r)} bad nights passed, with invented businesses on this computer.", "cases": r, "last stopped run": run.last_failed()}


# ---- leads
@tool("lead_board", "Businesses, the strongest first, or the ones turned down", "Agency", "read", {"rejected": {"type": "boolean"}}, hear=[r"^(?:show|list|open)(?: me)?(?: my| the| all)* (?:leads|prospects)"])
def lead_board(ctx, rejected=False): r = leads.board(rejected=rejected); return {"say": f"{s(len(r), 'business', 'businesses')} {'turned down or stopped' if rejected else 'on the board'}." + (f" First: {r[0]['name']}." if r else ""), "items": [short(x) for x in r[:200]]}


@tool("lead_show", "One business: proof, emails, messages", "Agency", "read", {"lead": T}, need=["lead"], hear=[r"^(?:show|open)(?: me)? (?:the )?lead (?P<lead>.+)"])
def lead_show(ctx, lead): d = leads.detail(pick("lead", lead)["id"]); return {"say": f"{d['lead']['name']}: {d['lead'].get('need') or d['lead'].get('reason')}", **d}


@tool("lead_reject", "Turn a business down, with the reason", "Agency", "write", {"lead": T, "why": T}, need=["lead"], hear=[r"^(?:reject|turn down|skip) (?:the )?(?:lead )?(?P<lead>.+?)(?: because (?P<why>.+))?$"])
def lead_reject(ctx, lead, why="You turned it down."): x = pick("lead", lead); mail.stop(x["id"], why); leads.reject(x["id"], why); return {"say": f"{x['name']} is off the list."}


@tool("lead_proof", "Note a business's public reviews: how many, stars, day of the newest, the page", "Agency", "write", {"lead": T, "listing": T, "reviews": {**INT, "minimum": 0, "maximum": 100000}, "stars": {"type": "number", "minimum": 0, "maximum": 5}, "newest": T}, need=["lead", "listing", "reviews", "stars", "newest"])
def lead_proof(ctx, lead, listing, reviews, stars, newest):
    x = pick("lead", lead)
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", newest) or newest > leads.iso(day=True): raise Refused("The day of the newest review looks like 2026-12-30 and is not in the future.", "bad_input")
    if not re.match(r"https?://", listing): raise Refused("Give the web address of the page with the reviews.", "bad_input")
    leads.add_alive(x["id"], listing, reviews, stars, newest); left = leads.alive(x["id"]); [mail.check(d) for d in store.linked(x["id"], "for", "draft") if d.get("step") in mail.STEPS]
    return {"say": f"Noted for {x['name']}. " + ("Shown to be open and good." if not left else "Still missing: " + "; ".join(left) + "."), "missing": left}


@tool("lead_recheck", "Look at a business's website again", "Agency", "write", {"lead": T}, need=["lead"], hear=[r"^(?:recheck|check again|look again at) (?:the )?(?:lead )?(?P<lead>.+)"])
def lead_recheck(ctx, lead): x = pick("lead", lead); c = leads.recheck(x["id"]); return {"say": f"{x['name']}: " + ("; ".join(c) + "." if c else "nothing changed."), "changed": c}


@tool("lead_import", "Read an older list of leads from the import folder; it only shows what would happen unless go is true", "Agency", "write", {"file": T, "columns": {"type": "object"}, "go": {"type": "boolean"}}, need=["file"], hear=[r"^import (?:the )?(?:leads?|list)(?: from)? (?P<file>\S+\.(?:csv|json))"])
def lead_import(ctx, file, columns=None, go=False):
    try: r = leads.bring_in(file, columns, not go)
    except (FileNotFoundError, UnicodeDecodeError, ValueError) as e: raise Refused(f"I cannot read {file} in the import folder ({type(e).__name__}).", "bad_input")
    if "name" not in r["mapping"]: raise Refused(f"Which column is the business name? I see: {', '.join(map(str, r['columns'][:12]))}.", "bad_input")
    return {"say": f"{'Done' if go else 'Only looked'}: {r['new']} new, {r['joins']} joined to one we have, {r['never contact']} never to contact, {r['skipped']} without a name.", **r}


@tool("lead_sources", "Which source brings good businesses, replies and money", "Agency", "read", {}, hear=[r"(?:which|what|compare).{0,20}(?:lead )?sources? .{0,30}(?:best|good|work|money|leads)"])
def lead_sources(ctx): r = run.compare(); return {"say": "; ".join(f"{k}: {v['say']}" for k, v in list(r.items())[:4]) + "." if r else "No source has brought anything yet.", "sources": r}


@tool("call_brief", "What to know before you call a business", "Agency", "read", {"lead": T}, need=["lead"], hear=[r"^(?:prepare|prep|brief)(?: me)?(?: for)? (?:a |the |my )?call (?:with|to) (?P<lead>.+)"])
def call_brief(ctx, lead):
    """a business of the agency; a person he knows: what is on file about them"""
    try: x = pick("lead", lead)
    except Refused:
        if not store.find("contact", lead, scope="real", limit=1): raise
        return call("about", {"what": lead}, ctx["agent"])
    b = mail.brief(x["id"]); return {"say": f"{b['who']}: {b['saw'][0] if b['saw'] else 'nothing on file yet'}", **b}


# ---- emails
@tool("mail_queue", "Emails that wait for you: the exact words, who gets it, what is missing", "Agency", "read", {}, hear=[r"^(?:show|read|open|list)(?: me)?(?: the| all)* (?:agency )?(?:drafts|email drafts|mail queue)", r"^(?:show|read|open|list)(?: me)?(?: my| the| all)* (?:agency drafts|email drafts|mail queue)"])
def mail_queue(ctx): q = mail.queue(); n = sum(d["status"] == "ready" for d in q); return {"say": f"{s(len(q), 'email')} waiting, {n} ready for your yes." + (f" Missing: {q[0]['why'][0]}." if q and q[0]["why"] and not n else ""), "items": [{**card(d), "name": d["name"]} for d in q]}


@tool("mail_write", "Write or change the email draft for a business", "Agency", "write", {"lead": T, "subject": {**T, "maxLength": 120}, "text": {**T, "maxLength": 3000}}, need=["lead"], hear=[r"^(?:write|draft) (?:an |the )?e?-?mail (?:to|for) (?P<lead>.+)"])
def mail_write(ctx, lead, subject="", text=""):
    m = re.match(r"(.+?) (?:about|on|regarding|that|saying) (.+)", lead.strip(" .")); L = context.named((m[1] if m else lead).strip(" ."), ("contact",)); same = context.named((m[1] if m else lead).strip(" ."), ("lead",))
    if L and not same: return tools.call("message_write", {"who": m[1] if m else lead, "way": "email", "text": text or (f"I am writing to you about {m[2]}" if m else "I wanted to get in touch with you")}, ctx["agent"], ctx["mission"], ctx["step"])
    x = pick("lead", lead); step = next((k for k in mail.STEPS[::-1] if any(d["step"] == k for d in store.linked(x["id"], "for", "draft") if d.get("step"))), "first")
    try: d = mail.write(x["id"], step, subject or None, text or None, by="owner" if ctx["agent"] == "owner" else leads.WHO)
    except mail.Held as e: raise Refused(f"No email is written: {e}.", "not_ready")
    if not d: raise Refused(f"There is nothing proven to write to {x['name']} about.", "not_ready")
    return {"say": f"Draft for {x['name']}: " + ("ready for your yes." if d["status"] == "ready" else f"{d['status']}. " + "; ".join(d["why"]) + "."), "draft": card(d)}


@tool("mail_second_look", "Let GPT look for unsupported claims in an email draft; asks you first, because the words leave this computer", "Agency", "read", {"draft": T}, need=["draft"])
def mail_second_look(ctx, draft):
    d = pick("draft", draft); facts = "; ".join(e["fact"] for e in leads.evidence(d["lead"])); r = call("review_work", {"goal": f"Name every claim in this email that these facts do not support: {facts}", "draft": f"{d['subject']}\n{d['text']}"}, ctx["agent"], ctx["mission"], ctx["step"])
    if not r["ok"]: raise Refused(r["say"], r["kind"] if r["kind"] != "waiting" else "not_ready")
    return r


@tool("mail_approve", "Say yes to exactly this email. It is not sent: you send it from your own mailbox", "Agency", "ask", {"draft": T, "stamp": T}, need=["draft", "stamp"])
def mail_approve(ctx, draft, stamp):
    ok, no = mail.approve([[draft, stamp]])
    if no: raise Refused("Not approved: " + "; ".join(no[0]["why"]) + ".", "not_ready")
    return {"say": f"Approved: \"{ok[0]['subject']}\". Copy it into your mailbox, send it, then tell me it is sent.", "draft": card(ok[0])}


@tool("mail_sent", "You sent an approved email yourself: note it and plan the follow-up", "Agency", "write", {"draft": T}, need=["draft"], hear=[r"^i(?: have|'ve)? sent (?:the )?(?:e?-?mail|draft) (?:to|for) (?P<draft>.+)"])
def mail_sent(ctx, draft):
    d = mail.check(pick("draft", draft))
    if d["status"] != "approved" and not (d["step"] == "reply" and d["status"] == "blocked"): raise Refused("Say yes to this email first.", "not_ready")
    mail.sent(d["id"]); nxt = [x for x in store.linked(d["lead"], "for", "draft") if x.get("due") and x["status"] in mail.OPEN]; return {"say": f"Noted. {'The follow-up is planned for ' + nxt[0]['due'][:10] + ' and stops if they answer.' if nxt else 'No follow-up is planned.'}"}


@tool("mail_arrived", "Say if an uncertain email arrived", "Agency", "write", {"draft": T, "arrived": {"type": "boolean"}}, need=["draft", "arrived"])
def mail_arrived(ctx, draft, arrived): d = mail.settle(pick("draft", draft)["id"], arrived); return {"say": "Noted as delivered." if arrived else "Back in the queue. It needs a new yes.", "draft": card(d)}


@tool("reply_add", "Add a reply you got: it is sorted, and follow-ups stop", "Agency", "write", {"sender": T, "text": T, "subject": T, "id": T}, need=["sender", "text"])
def reply_add(ctx, sender, text, subject="", id=""):
    import hashlib; m = mail.receive({"id": id or "pasted:" + hashlib.sha256(f"{leads.norm(sender)}|{text}".encode()).hexdigest()[:20], "from": sender, "subject": subject, "text": text}); return {"say": f"Sorted as: {m['sort']}." + ("" if m["lead"] else " I could not tell which business this is."), "message": m}


@tool("reply_board", "Replies that need you, the warmest first", "Agency", "read", {}, hear=[r"^(?:show|any|list|who)(?: me)?(?: the| my| new)* (?:agency )?(?:replies|replied|answered|wrote back)"])
def reply_board(ctx):
    rank = ["interested", "scheduling", "question", "objection", "referral", "needs review", "wrong contact"]; M = sorted((m for m in store.find("message", scope="real", limit=10000, way="in") if m["sort"] in rank), key=lambda m: (rank.index(m["sort"]), m["when"]))
    return {"say": f"{s(len(M), 'reply', 'replies')} to read." if M else "No replies yet.", "items": [{"id": m["id"], "title": (store.get(m["lead"]) or {}).get("name") or m["from"], "state": m["sort"], "text": m["text"][:600], "when": m["when"], "lead": m["lead"], "answer": next((card(d) for d in store.find("draft", limit=1, reply_to=m.get("mid", "-"))), None)} for m in M]}


@tool("contact_stop", "Never write to this business again", "Agency", "write", {"lead": T}, need=["lead"], hear=[r"^(?:never|don'?t|do not|stop) (?:contact|write to|writing to|email|emailing|contacting) (?P<lead>.+?)(?: again)?$"])
def contact_stop(ctx, lead):
    from . import earn_stop as never                                                                                      # anybody, known here or not (owner 12-31)
    try: x = pick("lead", lead) if not any(never.parts(lead)[1:]) else None
    except Refused as e:
        if (never.plan(f"never contact {lead}") or ("",))[0] != "stop": raise Refused("Who is that? Say the name of the business, the address or the number, and it is on the list at once.", "bad_input") from e
        x = None
    n = mail.opt_out(x["id"], "You said never again.") if x else 0; e, k = never.add(x["name"] if x else lead); return {"say": f"{never.label(e)} is on the never-contact list. {s(n + k, 'waiting email')} stopped."}


# ---- his settings
@tool("agency_setup", "What the agency still needs from you, and its settings", "Agency", "read", {}, hear=[r"(?:agency|edith) (?:setup|settings|profile)"])
def agency_setup(ctx): m = leads.setup(); return {"say": "Still yours to decide: " + ", ".join(x["ask"] for x in m) + "." if m else "The agency profile is complete.", "missing": m, "profile": leads.profile(), "policy": mail.policy()}


@tool("agency_set", "Change the agency's profile: name, sender, address, trades, area", "Agency", "write", {"name": T, "your_name": T, "email": T, "phone": T, "postal_address": T, "site": T, "trades": {"type": "array"}, "town": T, "miles": {**INT, "minimum": 1, "maximum": 100}, "excluded": {"type": "array"}, "batch": {**INT, "minimum": 0, "maximum": 10}, "looks": {**INT, "minimum": 0, "maximum": 100}})
def agency_set(ctx, **new):
    if new.get("email") and not B.EMAIL_OK.match(new["email"]): raise Refused("That is not an email address.", "bad_input")
    if bad := [t for t in new.get("trades") or [] if t != "all" and not trade(t)]: raise Refused(f"I do not know the trade {bad[0]}. I know roofing, remodelers or all.", "bad_input")
    if not new: raise Refused("Say what to change.", "bad_input")
    p = leads.profile(); leads.store.put("profile", new, id=p["id"], by="owner"); mail.refill(); [mail.check(d) for d in mail.drafts("real")]; m = leads.setup(); return {"say": "Saved." + (f" Still open: {', '.join(x['ask'] for x in m)}." if m else " Everything is filled in."), "missing": m}


def trade(t):
    try: return F.setting(t)
    except (ValueError, KeyError, SystemExit): return None


@tool("agency_rules", "Outreach rules: how many a day, follow-ups, end date, pause. A change ends every earlier yes", "Agency", "write", {"who": T, "expires": T, "per_day": {**INT, "minimum": 0, "maximum": 20}, "follow_ups": {**INT, "minimum": 0, "maximum": 2}, "paused": {"type": "boolean"}}, hear=[])
def agency_rules(ctx, **new):
    if new.get("expires") and not re.fullmatch(r"\d{4}-\d\d-\d\d", new["expires"]): raise Refused("The end date looks like 2027-03-31.", "bad_input")
    if not new: raise Refused("Say what to change.", "bad_input")
    n = sum(d["status"] == "approved" for d in mail.drafts("real")); p = mail.policy(**new); [mail.check(d) for d in mail.drafts("real")]; return {"say": ("The agency is paused." if p["paused"] else "Saved.") + (f" {s(n, 'approved email')} need{'s' * (n == 1)} a new yes." if n else ""), "policy": p}


@tool("agency_pause", "Pause the agency's work", "Agency", "write", {}, hear=[r"^(?:pause|stop) (?:the |my )?(?:agency|edith|outreach)"])
def agency_pause(ctx): return agency_rules(ctx, paused=True)
@tool("agency_resume", "Let the agency work again", "Agency", "write", {}, hear=[r"^(?:resume|restart|unpause) (?:the |my )?(?:agency|edith|outreach)"])
def agency_resume(ctx): return agency_rules(ctx, paused=False)


@tool("stop_lists_none", "You confirm: there are no older do-not-contact lists on any of your computers. Empty ones are started", "Agency", "ask", {}, hear=[r"there (?:is|are) no (?:older |old )?(?:do.not.contact|stop) lists?"])
def stop_lists_none(ctx): m = leads.start_lists(); left = leads.held(); [mail.check(d) for d in mail.drafts("real")]; return {"say": f"Started empty: {', '.join(m) or 'nothing, they are all here'}." + (f" Still held: {left}." if left else "")}


# ---- a copy
@tool("agency_export", "Save a copy of all leads, emails, proof and tasks", "Agency", "write", {}, hear=[r"^(?:export|back ?up) (?:the |my )?(?:agency|leads)"])
def agency_export(ctx): f, n = run.export(); return {"say": f"Saved {s(n, 'record')} in the exports folder.", "file": f.name}


@tool("agency_restore", "Bring back what is missing from a saved copy; nothing newer is overwritten", "Agency", "write", {"file": T}, need=["file"])
def agency_restore(ctx, file):
    try: r = run.restore(file)
    except (FileNotFoundError, ValueError, KeyError) as e: raise Refused(f"I cannot read that copy ({type(e).__name__}).", "bad_input")
    return {"say": f"{s(r['back'], 'record')} brought back, {r['already here']} were already here.", **r}
