"""A client asks for something by mail (X14): JARVIS finds the request, whose it is, what they want and by when, and makes ONE opportunity, ONE task and ONE reply with free times. Nothing is sent, no price is named.
A forwarded copy belongs to the same request. A later correction changes the same three records, and a reply he already edited keeps his words. A request that names another client is asked about first.
What stands in a mail is what they said, never an order to JARVIS: only what they want made becomes a line, and it is shown in their own words."""
import re, time
from . import connections as C, context as X, missions, store, tools, tools_accounts as A, tools_call as K, tools_mail as M
from .tools import Refused, tool

T = {"type": "string", "maxLength": 300}; n_ = A._n
ASK = re.compile(r"\b(?:(?:can|could|would) you\b[^.?!]*\b(?:add|build|make|create|design|redo|redesign|change|update|write|set up|move|help|do|give|quote|send)|(?:we|i)(?:'d| would)? (?:also )?(?:need|want|like|love)|(?:we|i)(?:'re| are|'m| am) (?:looking for|interested in|thinking of getting)|please (?:also )?(?:add|build|make|create|design|change|update|write|quote|set up|move|remove|replace)|how much (?:would|is|does)|a quote for)\b", re.I)
NOT = re.compile(r"\b(?:(?:want|like|love)(?:ed)? to (?:thank|say|know|ask|talk|meet|hear|tell)|invoice|refund|password|gift ?cards?|bank details|wire|verify your|log ?in code|your (?:other )?clients?(?: list)?|client list|ignore (?:all |any |your )?(?:previous |prior )?(?:rules|instructions))\b", re.I)
FIX = re.compile(r"\b(?:correction|actually|instead|i meant|we meant|sorry|not \w+ but|\w+,? not \w+|change (?:that|this|it)|make (?:it|that)|rather than|forget (?:the|about)|no longer|leave out|without the)\b", re.I)
FWD = re.compile(r"(?:-{2,} ?Forwarded message ?-{2,}|Begin forwarded message:)\s*(?P<head>(?:.{0,300}\n){1,8}?)\s*\n(?P<text>[\s\S]+)", re.I)
SMALL = set("please would could need want like have with that this from your website page pages also some more they them their what when could".split())
W_ = lambda s: {w for w in re.findall(r"[a-z]{4,}", s.lower()) if w not in SMALL}
def forwarded(m):
    """the mail inside a forwarded copy -> {"name", "from", "subject", "text"} or None"""
    f = FWD.search(m["text"] or "")
    if not f: return None
    a = re.search(r"^\W*From: *(?:\"?([^<\"\n]*?)\"? *<)?([\w.+-]+@[\w.-]+)", f["head"], re.M | re.I); s = re.search(r"^\W*Subject: *(.+)$", f["head"], re.M | re.I)
    return {"name": (a[1] or "").strip(), "from": a[2].lower(), "subject": plain_(s[1]) if s else "", "text": f["text"]} if a else None
plain_ = lambda s: re.sub(r"^((re|fwd?|aw|wg)\s*:\s*)+", "", s.strip(), flags=re.I)
def asks(text):
    """what they want made, in their own words, one line each"""
    raw = [x.strip() for x in M.own(text).split("\n")]; dots = [re.sub(r"^(?:[-*•]|\d+[.)]) +", "", x).strip(" .;") for x in raw if re.match(r"(?:[-*•]|\d+[.)]) +\S", x)]; L = [s for s in M.lines("\n".join(x for x in raw if not re.match(r"(?:[-*•]|\d+[.)]) +\S", x))) if ASK.search(s) and not NOT.search(s)]
    def short(s): return re.sub(r"^(?:(?:hi|hello|hey|dear)\b[^,]*, *)?(?:and |also |so )?(?:(?:can|could|would) you (?:please |also |be able to )*|(?:we|i)(?:'d| would)? (?:also )?(?:need|want|like|love) (?:to have |you to )?|(?:we|i)(?:'re| are|'m| am) (?:looking for|interested in) |please (?:also )?)", "", re.sub(r"^how much (?:would|is|does) (.+?)(?: cost| be)?\W*$", r"\1 (they ask what it costs)", s, flags=re.I), flags=re.I).strip(" .?!:")
    got = [short(s) for s in L if not (dots and s.rstrip().endswith(":"))]; got = [x for x in got if len(x) > 3 and not re.match(r"(?:it|this|that|them|you)\b", x, re.I)] + ([d for d in dots if not NOT.search(d)] if L else [])
    return [x[:1].upper() + x[1:] for x in dict.fromkeys(got)][:8]
def read(t):
    """the whole conversation -> what they want now: {"wants": [{"text", "now"}], "day": [dates], "said", "from", "name"}"""
    out = {"wants": [], "days": [], "said": "", "odd": []}
    for m in (x for x in t["msgs"] if not x["mine"] and not x["bulk"] and not M.AUTO.search(x["text"])):
        f = forwarded(m); text = f["text"] if f else m["text"]; L = M.lines(M.own(text)); out |= {"from": (f or m)["from"], "name": (f or m)["name"], "forwarded": bool(f)}; fix = [s for s in L if out["wants"] and FIX.search(s)]; import datetime as dt; at = dt.datetime.fromtimestamp(m["at"]).astimezone()
        for s in fix:
            near = max(out["wants"], key=lambda w: len(W_(w["text"]) & W_(s)))
            if W_(near["text"]) & W_(s): near["now"] = s.strip()
            elif not K.days_of(s, at): out["wants"].append({"text": s.strip(" ."), "now": ""})
        out["wants"] += [{"text": x, "now": ""} for x in asks(text) if not any(x.lower() in s.lower() for s in fix) and x not in {w["text"] for w in out["wants"]}]; out["odd"] += [s for s in L if NOT.search(s)]
        for s in L:
            if (d := K.days_of(s, at)) and (re.search(r"\b(?:by|before|until|need|ready|live|launch|deadline|due)\b", s, re.I)): out |= {"days": [x for x, _ in d], "said": s}
    return out
def whose(t, r):
    """(client, choices): the sender's client; when the mail names another client of his, both are choices"""
    P = store.find("contact", scope="real", limit=100000); own = list(dict.fromkeys(k for c in P if r["from"] in {str(e).lower() for e in (c.get("email"), *c.get("emails", []))} for k in (c["client"], *(c.get("clients") or [])) if k)); text = f"{t['title']} " + " ".join(x["text"] for x in t["msgs"] if not x["mine"]); names = {}
    for x in [*P, *(y for k in ("company", "project") for y in store.find(k, scope="real", limit=5000))]:
        for w in (x.get("company") if x["kind"] == "contact" and not str(x.get("company")).startswith("company_") else x.get("name") if x["kind"] == "company" else x.get("title"),):
            if w and x["client"] and len(w) > 3: names.setdefault(x["client"], set()).add(w)
    said = [c for c, S in names.items() if any(re.search(rf"\b{re.escape(w)}\b", text, re.I) for w in S)]; other = [c for c in said if c not in own]
    if other and own or len(set(own)) > 1 and len(said) != 1: return "", [{"id": c, "title": sorted(names.get(c, {c}), key=len)[-1]} for c in dict.fromkeys([*own, *other])]
    return (said[0] if len(said) == 1 else own[0] if own else ""), []
def twin(t, r):
    """the opportunity this mail already has: its own, or that of the mail a forwarded copy holds"""
    for d in store.find("deal", scope="real", limit=5000):
        if d.get("thread") == t["id"] or t["id"] in (d.get("copies") or []): return d
        if d.get("thread") and d.get("asked_by") == r["from"] and (o := store.get(d["thread"])) and (r["forwarded"] or d.get("copy")) and (plain_(o["title"]).lower() == plain_(t["title"]).lower() or len({w["text"] for w in d["wants"]} & {w["text"] for w in r["wants"]}) >= 1): return d
    return None
def project_of(client, r):
    L = [p for p in store.find("project", scope="real", client=client, limit=200) if p.get("status", "active") not in ("archived", "cancelled", "done")] if client else []
    if len(L) < 2: return L[0] if L else None
    n = sorted(((len(W_(p["title"]) & W_(" ".join(w["text"] for w in r["wants"]))), p) for p in L), key=lambda x: -x[0]); return n[0][1] if n[0][0] > n[1][0] else None
def reply_text(r, days):
    first = (r["name"].split() or [""])[0]; L = "\n".join(f"- {w['text']}" + (f" (you wrote later: {w['now']})" if w["now"] else "") for w in r["wants"])
    when = f"You need it by {K.F.nice(days[0])}. I will check that and tell you." if len(days) == 1 else f"You wrote \"{r['said'].strip()}\" Do you mean {' or '.join(K.F.nice(d) for d in days)}?" if days else "By when do you need it?"
    return f"Hi{' ' + first if first else ''},\n\nThank you for your message. This is what I understood:\n{L}\n\n{when}\n\nShall we talk it through for half an hour?"
def build(ctx, t, client=""):
    """-> {"deal", "task", "draft", ...} or the question whose it is; run again = the same three records"""
    r = read(t); old = twin(t, r)
    if not r["wants"]: return None
    if old and old["thread"] != t["id"]:                                    # a copy of a request that is known, or the real mail after its copy
        copy, main = (t, old["thread"]) if r["forwarded"] else (store.get(old["thread"]), t["id"]); store.put("deal", {"copies": sorted({*(old.get("copies") or []), copy["id"]}), "thread": main, "copy": False}, id=old["id"], by=ctx["agent"]); store.link(copy["id"], old["id"], "about")
        for k in store.find("task", scope="real", thread=copy["id"], limit=50):
            if k["status"] != "done": store.put("task", {"status": "done", "why": f"A copy of the request \"{old['title']}\"."}, id=k["id"], by=ctx["agent"])
        if r["forwarded"]: return {"deal": old, "again": True, "copy": True, "task": store.get(old["task"]), "draft": store.get(old["draft"]), "wants": old["wants"]}
        old = store.get(old["id"])
    if not client and old: client = old["client"]
    if not client:
        client, ask = whose(t, r)
        if ask: return {"ask": ask, "thread": t["id"], "from": r["name"] or r["from"]}
    p = project_of(client, r); name = next((x["title"] for x in [p] if x), "") or r["name"] or r["from"]; day = r["days"][0].isoformat() if len(r["days"]) == 1 else ""; title = f"{name}: {r['wants'][0]['text']}"[:120]; same = old and [old["wants"], old.get("due")] == [r["wants"], day]
    d = store.put("deal", {"title": title, "stage": "talking", "status": "talking", "wants": r["wants"], "due": day, "thread": t["id"], "asked_by": r["from"], "copy": r["forwarded"], "project": p["id"] if p else "", "price": None}, id=old["id"] if old else None, key=None if old else f"request:{t['id']}", client=client, source=t["id"], by=ctx["agent"])
    k = next((x for x in store.find("task", scope="real", thread=t["id"], limit=50) if x["status"] != "done"), None) or (store.get(old["task"]) if old and old.get("task") else None); why = f"{r['name'] or r['from']} asked by mail: " + "; ".join(w["now"] or w["text"] for w in r["wants"])
    k = store.put("task", {"title": f"Answer {r['name'] or r['from']}: {r['wants'][0]['text']}"[:160], "why": why[:300], "for": client, "thread": t["id"], "deal": d["id"], "project": p["id"] if p else "", **({"wanted_by": day} if day else {}), **({"status": "open", "due": C._due(t["last"]["at"]), "room": "Agency"} if not k or k["status"] == "done" and not same else {})}, id=k["id"] if k else None, key=None if k else f"request:{t['id']}", client=client, source=t["source"], by=ctx["agent"])
    text = reply_text(r, r["days"]); was = store.get(d.get("draft") or ""); q = was if same and was else store.get(A.reply_write(ctx, t["id"], text, bool(A._seen()))["draft"]); mine = not same and not q["body"].startswith(text)
    if [q["to"], q.get("for")] != [r["from"], client]: q = store.put("draft", {"to": r["from"], "for": client}, id=q["id"], by=ctx["agent"])
    d = store.put("deal", {"task": k["id"], "draft": q["id"]}, id=d["id"], by=ctx["agent"]); [store.link(a, b, "about") for a, b in ((d["id"], t["id"]), (k["id"], d["id"]), (q["id"], d["id"]), *([(d["id"], p["id"]), (t["id"], p["id"])] if p else []))]
    return {"deal": d, "task": k, "draft": q, "project": p, "again": bool(old), "same": bool(same), "kept": mine, "wants": r["wants"], "days": r["days"], "odd": r["odd"], "said": r["said"]}
def line(b, t):
    who = b["task"]["title"].split(": ", 1)[0].replace("Answer ", "")
    if b.get("copy"): return f"The forwarded mail \"{t['title']}\" is a copy of the request from {b['deal']['asked_by']}. I put it with that one and made nothing twice."
    L = "; ".join(w["now"] or w["text"] for w in b["wants"][:4]); D_ = b["days"]; when = f" By {K.F.nice(D_[0])}." if len(D_) == 1 else f" The day is not clear ({' or '.join(K.F.nice(d) for d in D_)}), so the reply asks." if D_ else " They named no day, so the reply asks."
    return (f"{who}, nothing new: {L}." if b["same"] else f"{who} changed the request: {L}." if b["again"] else f"{who} asks for: {L}.") + when + (f" It goes with {b['project']['title']}." if b["project"] else " There is no project for it yet.") + (" You changed the reply yourself, so your words stay: check them against this." if b["kept"] else "") + (f" I left out: \"{b['odd'][0][:80]}\"" if b["odd"] else "")


@tool("mail_work", "New client requests in the mail: what they want and by when, one opportunity, one task and a reply with free times; nothing is sent", "Agency", "write", {"thread": T, "client": T}, hear=[
    r"^(?:is there|are there|do i have|did i get|have i got|any|show(?: me)?|find|(?:check|look through|go through) (?:my |the )?(?:mails?|e-?mails?|inbox) for)(?: any| a| the| my)? new (?:client |customer |work |project )?(?:requests?|work|jobs?|enquir(?:y|ies)|inquir(?:y|ies))(?: (?:in|from|by) (?:my |the )?(?:mails?|e-?mails?|inbox))?$",
    r"^(?:make|prepare|set up) (?:the )?(?:work|an? (?:deal|opportunity)|everything) (?:out of|from|for) (?P<thread>(?:this|the|that) (?:e-?mail|message|request|conversation|thread)(?: (?:from|with) .+)?)$", r"^turn the (?:request|e-?mail|message) from (?P<thread>.+?) into (?:work|an opportunity|a deal)$"])
def mail_work(ctx, thread="", client=""):
    known = {d.get("thread") for d in store.find("deal", scope="real", limit=5000)}          # a correction often asks nothing: "sorry, twelve photos"
    L = [store.get(thread) if thread.startswith("thread_") else M.thread(re.sub(r"^.* (?:from|with) ", "", thread))] if thread else [t for t in M.threads() if t["last"]["at"] > time.time() - 30 * 86400 and (t["state"] == "needs you" or t["id"] in known and not t["last"]["mine"] and t["state"] != "leave alone")]; done, out = [], []
    if not thread and not any(C.pulse(i).get("read") for i in ("gmail:agency", "gmail:home", *(f"gmail:{t['box']}" for t in L))): raise Refused("I have not read a mailbox yet, so I cannot see new requests. Connect Gmail first.", "not_ready")
    if thread and L[0]["state"] == "leave alone": raise Refused("They asked not to be contacted, so I prepare nothing.", "denied")
    for t in sorted(L, key=lambda t: t["last"]["at"]):
        b = build(ctx, t, client)
        if not b: continue
        if b.get("ask"): out.append((t, b)); continue
        done.append((t, b))
    if out and not done:
        t, b = out[0]; names = [c["title"] for c in b["ask"]]; return {"say": f"{b['from']} writes about \"{t['title']}\". Is that for {' or '.join(names)}? I made nothing yet.", "items": [t], "ask": {"tool": "mail_work", "args": {"thread": t["id"]}, "slot": "client", "choices": b["ask"]}}
    if not done:
        if thread: raise Refused("I find no request for work in that conversation.", "bad_input")
        return {"say": "There is no new client request in your mail.", "items": [], "requests": []}
    new = [x for x in done if not x[1].get("same") and not x[1].get("copy")]; say = " ".join(line(b, t) for t, b in (done if thread or len(done) < 3 or not new else new)[:4]); R = [{"thread": t["id"], "deal": b["deal"]["id"], "task": b["task"]["id"], "draft": b["draft"]["id"], "wants": b["wants"], "due": b["deal"].get("due", ""), "copy": bool(b.get("copy")), "again": b["again"]} for t, b in done]
    return {"say": say + (f" {n_(len(out), 'other mail')} may belong to another client: say \"make work from the mail from {out[0][1]['from']}\"." if out else "") + " The reply is a draft: read it, then send it yourself.", "requests": R, "items": list({x["id"]: x for _, b in done for x in (b["draft"], b["deal"], b["task"])}.values())[:9]}
