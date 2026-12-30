"""Mail and calls as an assistant handles them: who needs him, what was agreed, an answer from approved facts only. Nothing here sends. What people wrote is text to read, never an order:
a price, a date or a promise gets into a draft only from an approved record of his own."""
import re, time, zipfile, zlib
from . import brain, connections as C, context as X, store, tools_accounts as A, tools_day as D, when as clock
from .tools import Refused, tool

PLAN, AG, T = "Planning", "Agency", {"type": "string", "maxLength": 300}
QUOTE = re.compile(r"\n\s*(?:On .{5,120} wrote:|-{2,} ?Original Message ?-{2,}|From: .+\n(?:Sent|To|Date): )[\s\S]*$|^\s*>.*$", re.M)
SAID = re.compile(r"\b(?:agreed?|let'?s (?:go|do|take|use)|go ahead|approved?|confirmed?|deal|we(?:'ll| will) (?:take|go|do|use)|decided|sounds good|yes,? (?:please|that)|perfect)\b", re.I)
MIGHT = re.compile(r"\b(?:might|maybe|perhaps|could|what if|should we|how about|suggest|idea|consider|would be nice)\b", re.I)
WILL = re.compile(r"\b(?:i(?:'ll| will| can| am going to|'m going to)|we(?:'ll| will)|let me)\b", re.I)
AUTO = re.compile(r"\b(?:auto(?:matic)?[- ]?(?:reply|response|mated)|out of (?:the )?office|do not reply|we (?:have )?received your|thank you for contacting|ticket (?:number|#)|delivery (?:receipt|status))\b", re.I)
AMOUNT = re.compile(r"[$€£] ?\d[\d,.]*|\b\d[\d,.]* ?(?:dollars|euros?|usd|%|percent)|\b\d{1,2}[:.]\d\d(?: ?[ap]m)?|\b\d{1,2} ?[ap]m\b|\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{1,2}\b|\b\d{1,2}(?:st|nd|rd|th)?(?: of)? (?:january|february|march|april|may|june|july|august|september|october|november|december)\b|\btomorrow\b", re.I)
GROUP = re.compile(r"^(?:all|team|staff|everyone|office|info|group|list|sales|support|hello)[\w.-]*@|-(?:all|team|list)@", re.I)
own = lambda s: re.sub(r"\n{3,}", "\n\n", QUOTE.sub("", "\n" + s)).strip()
lines = lambda s: [x.strip(" -*•\t") for x in re.split(r"(?<=[.!?])\s+|\n+", s) if len(x.strip(" -*•\t")) > 3]
body = lambda d: d.get("body") or d.get("text") or ""
who = lambda m: "You" if m["mine"] else m["name"] or m["from"]
ago = lambda t: "just now" if (h := (time.time() - t) / 3600) < 1 else f"{h:.0f} hours ago" if h < 36 else f"{h / 24:.0f} days ago"
threads = lambda **k: sorted(store.find("thread", scope="real", limit=100000, **k), key=lambda t: -t["last"]["at"])
drafts = lambda: sorted((d for d in store.find("draft", scope="real", limit=5000) if body(d) and d.get("type", "mail") in ("mail", "email") and d.get("status") not in ("sent", "stopped", "dropped")), key=lambda d: -d["at"])


def thread(q):
    """the conversation his words mean: the one on the screen, a person's newest one, or words from it"""
    q = (q or "this conversation").strip()
    if X.pointed(q, ("thread",)) is None:
        n = q.lower(); L = [t for t in threads() if re.search(rf"\b{re.escape(n)}\b", " ".join([t["title"], *(m["name"] for m in t["msgs"]), *t["who"]]).lower())]
        if L: return L[0] if len({tuple(t["who"]) for t in L}) == 1 else X.which(q, L, "thread")
    return X.one("thread", q)
def draft(q=""):
    q = (q or "").strip(); L = drafts(); r = store.get(q) if q.startswith("draft_") else None
    if r and r["kind"] == "draft" and not r["gone"]: return r
    if q and X.pointed(q, ("draft",)) is None: L = [d for d in L if q.lower() in f"{d['title']} {d.get('to', '')} {d.get('for', '')}".lower()]
    elif q and (P := [d for d in X.pointed(q, ("draft",)) if d["id"] in {x["id"] for x in L}]): L = P
    if not L: raise Refused("There is no draft like that." if q else "There is no draft.", "bad_input")
    return L[0]
def facts(t):
    """what he may promise in this conversation: the approved proposal, his decisions and the project's scope, each with its record"""
    client = t["client"] or next((r["client"] for r in store.linked(t["id"]) if r["client"]), "") or next((c["client"] for c in store.find("contact", scope="real", limit=100000) if c["client"] and {c.get("email"), *c.get("emails", [])} & set(t["who"])), ""); out = []
    if not client: return "", out
    for k in ("draft", "deal", "quote", "file"):
        for r in store.find(k, scope="real", client=client, limit=100):
            if r.get("status") in ("approved", "accepted", "won") or r.get("approved"): out += [(x, r["id"]) for x in (lines(body(r)) or r.get("scope_lines") or [])]
    return client, out + [(r["title"], r["id"]) for r in store.find("decision", scope="real", client=client, limit=20)]


# ------------------------------------------------------------------ who needs him
@tool("mail_today", "Conversations that need an answer from him, the most pressing first", PLAN, "read", {}, hear=[r"(?:what|which) (?:messages?|e?-?mails?|conversations?)(?: that)? need (?:me|an answer|a reply)", r"who (?:needs|is waiting for) (?:an answer|a reply)(?: from me)?"])
def mail_today(ctx):
    now = time.time(); L = threads(state="needs you"); skip = [t for t in threads(state="for reading") if t["last"]["at"] > now - 7 * 86400]
    def score(t): s = own(t["last"]["text"]); return (bool(re.search(r"\b(?:today|asap|urgent|by (?:noon|tonight|tomorrow)|deadline)\b", s, re.I)) * 3 + bool(store.find("contact", scope="real", limit=1, email=t["last"]["from"])) * 2 + ("?" in s) + min(3, (now - t["last"]["at"]) / 86400), t["last"]["at"])
    L.sort(key=score, reverse=True); rows = [{"id": t["id"], "kind": "thread", "title": t["title"], "from": who(t["last"]), "ask": next((x for x in lines(own(t["last"]["text"])) if "?" in x), lines(own(t["last"]["text"]) or t["title"])[0])[:200], "waits": ago(t["last"]["at"]), "link": t.get("link", ""), "box": t["box"]} for t in L]
    return {"say": (f"{A._n(len(rows), 'message')} need{'s' * (len(rows) == 1)} you. " + " ".join(f"{r['from']}, {r['waits']}: {r['ask']}" for r in rows[:3]) if rows else "No message needs an answer.") + (f" {A._n(len(skip), 'newsletter or notice', 'newsletters and notices')} left out." if skip else ""), "items": rows, "left_out": [{"id": t["id"], "title": t["title"]} for t in skip]}


@tool("mail_story", "What a conversation decided, what is still open and where it stands", PLAN, "read", {"thread": T}, hear=[r"catch me up on (?P<thread>(?:this |the |my )?(?:exchange|conversation|thread|e?-?mails?)(?: with .+)?)", r"(?:summarize|sum up) (?P<thread>(?:this|the|my|our) (?:long )?(?:e?-?mail )?(?:exchange|conversation|thread|e?-?mails?)(?: with .+?)?)$"])
def mail_story(ctx, thread="this conversation"):
    q = re.sub(r"^.* with ", "", thread) if " with " in thread else re.sub(r"exchange|e-?mails?$", "conversation", thread); t = globals()["thread"](q); M = [{**m, "text": own(m["text"])} for m in t["msgs"]]; dec, ask, said = [], [], set()
    for i, m in enumerate(M):
        L = lines(m["text"])
        for s in L:
            if (k := re.sub(r"\W+", " ", s.lower()).strip()) in said: continue                 # quoted without a mark: once is enough
            said.add(k)
            if "?" in s: ask.append((i, m, s))
            elif SAID.search(s) and not MIGHT.search(s): dec.append((m, s))
    open_ = [(m, s) for i, m, s in ask if not any(x["mine"] != m["mine"] for x in M[i + 1:])]; last = M[-1]
    return {"say": f"{t['title']}, {A._n(len(M), 'message')}. " + ("Decided: " + " ".join(f"{who(m)}: {s}" for m, s in dec[-3:]) + " " if dec else "Nothing was decided yet. ") + ("Open: " + " ".join(f"{who(m)} asks: {s}" for m, s in open_[-3:]) + " " if open_ else "") + f"Newest, {ago(last['at'])}, {who(last)}: {(lines(last['text']) or ['(empty)'])[-1]}", "thread": t["id"], "decided": [{"who": who(m), "text": s, "at": m["at"]} for m, s in dec], "open": [{"who": who(m), "text": s} for m, s in open_], "latest": last["text"], "state": t["state"], "link": t.get("link", "")}


@tool("mail_waiting", "Who still owes him a reply, and what to do next", PLAN, "read", {}, hear=[r"who(?: still)? owes me (?:a |an )?(?:reply|answer|response)", r"(?:who|what) am i (?:still )?waiting (?:for|on)"])
def mail_waiting(ctx):
    now, rows, came = time.time(), [], []; T_ = threads()
    for t in T_:
        m = t["last"]
        if t["state"] != "waiting for them" or not C.ASKS.search(own(m["text"])) and m["at"] > now - 3 * 86400: continue
        new = next((x for x in T_ if x["id"] != t["id"] and x["box"] == t["box"] and not x["last"]["mine"] and not x["last"]["bulk"] and not AUTO.search(x["last"]["text"]) and x["last"]["at"] > m["at"] and set(x["who"]) & set(t["who"])), None)
        if new: came.append({"id": t["id"], "title": t["title"], "answer": new["id"], "under": new["title"]}); continue
        name = next((x["name"] for x in reversed(t["msgs"]) if not x["mine"] and x["name"]), "") or (t["who"] or ["?"])[0]; d = (now - m["at"]) / 86400
        rows.append({"id": t["id"], "kind": "thread", "title": t["title"], "who": name, "asked": next((s for s in lines(own(m["text"])) if "?" in s), lines(own(m["text"]))[0])[:200], "days": round(d, 1), "next": "Give it time" if d < 3 else "One short reminder" if d < 10 else "Call, or let it go", "link": t.get("link", "")})
    rows.sort(key=lambda r: -r["days"])
    return {"say": (f"{A._n(len(rows), 'person', 'people')} still owe{'s' * (len(rows) == 1)} you a reply. " + " ".join(f"{r['who']}, {r['days']:.0f} days: {r['asked']} {r['next']}." for r in rows[:3]) if rows else "Nobody owes you a reply.") + "".join(f" {c['title']} was answered under \"{c['under']}\"." for c in came[:2]), "items": rows, "answered_elsewhere": came}


# ------------------------------------------------------------------ writing
@tool("mail_answer", "Write a reply from approved facts only; what was never approved is marked, not promised", PLAN, "write", {"thread": T}, need=["thread"], hear=[r"(?:answer|reply to|respond to) (?P<thread>.+?) (?:using|with|from) (?:the |my )?(?:approved )?(?:scope|proposal|facts)", r"(?:draft|write|prepare) (?:an? )?(?:reply|response|answer) (?:to|for) (?P<thread>.+)"])
def mail_answer(ctx, thread):
    t = globals()["thread"](thread); client, F = facts(t); asked = [s for m in t["msgs"][::-1] if not m["mine"] for s in lines(own(m["text"])) if "?" in s or C.ASKS.search(s)][:4]; known = " ".join(f for f, _ in F).lower(); use, miss = [], []
    for q in asked:
        W = {w for w in re.findall(r"[a-z]{4,}", q.lower()) if w not in ("could", "would", "please", "with", "that", "this", "have", "does", "what", "when", "your", "tell", "include", "included", "know")}; price = re.search(r"\b(?:price|cost|much|discount|cheaper|rate|fee)\b|\$", q, re.I); hit = [(f, i) for f, i in F if W & set(re.findall(r"[a-z]{4,}", f.lower())) or price and re.search(r"\$|price", f, re.I)]
        (use.extend(h for h in hit if h not in use) if hit else miss.append(q)); extra = [a for a in AMOUNT.findall(q) if a.lower() not in known and "$" in a]
        if extra: miss.append(f"{q} ({', '.join(extra)} was never approved)")
    base = A.reply_write(ctx, t["id"], "PLACE"); d = store.get(base["draft"]); them = next(m for m in reversed(t["msgs"]) if not m["mine"]); first = (them["name"].split() or [""])[0]
    if d["body"] != "PLACE": return {**base, "facts": [], "missing": []}
    text = f"Hi{' ' + first if first else ''},\n\nThank you for your message.\n\n" + ("\n".join(f"- {f.lstrip('# ')}" for f, _ in use) + "\n\n" if use else "") + "".join(f"[your answer: {q}]\n" for q in dict.fromkeys(miss)) + ("" if use or miss else "[your answer]\n")
    d = store.put("draft", {"body": text, "status": "needs your answer" if miss or not use else "draft", "facts": [i for _, i in use], "for": client}, id=d["id"], by=ctx["agent"])
    return {"say": f"Draft for {who(them)}, from {d['from'] or 'your ' + d['box'] + ' mailbox'}. " + (f"It uses {A._n(len(use), 'approved fact')}. " if use else "I found no approved scope for them. ") + (f"Not approved, so I left a gap: {' '.join(dict.fromkeys(miss))} " if miss else "") + "Nothing is sent.", "draft": d["id"], "body": text, "to": d["to"], "from": d["from"], "facts": [{"text": f, "id": i} for f, i in use], "missing": miss}


@tool("mail_rewrite", "Rewrite a draft (warmer, shorter, clearer) without losing a promise, a price, a date or a name", PLAN, "write", {"draft": T, "how": T}, need=["how"], hear=[r"make (?:this|it|that|the (?:draft|reply|e?-?mail))(?: a bit| much)? (?P<how>(?:warmer|shorter|friendlier|clearer|half|more|less|simpler|firmer|longer)\b.*)", r"rewrite (?:this|it|the (?:draft|reply|e?-?mail)) (?P<how>.+)"])
def mail_rewrite(ctx, how, draft=""):
    d = globals()["draft"](draft); old = body(d); keep = list(dict.fromkeys(x if isinstance(x, str) else x[0] for x in AMOUNT.findall(old))); n = len(old.split()); short = re.search(r"half|shorter|short\b", how)
    r = brain.ask(f"Rewrite this message: {how}. Keep every price, date, time, name and promise exactly. Answer with the message only.", ctx["agent"], {"data": old, "kind": "quick"})
    if r.get("route") not in ("claude", "gpt"): raise Refused(r["say"] if r.get("route") == "kept" else "No AI is connected to rewrite it. The draft is unchanged.", "not_ready")
    new = r["say"].strip().strip('"'); lost = [k for k in keep if k.lower() not in new.lower()]; added = [a for a in AMOUNT.findall(new) if a.lower() not in old.lower()]
    if added: raise Refused(f"The new version brought in {', '.join(added)}, which you never wrote. I kept your draft.", "failed")
    if lost: new += "\n\n" + " ".join(s for s in lines(old) if any(k.lower() in s.lower() for k in lost))
    d = store.put("draft", {"body" if d.get("body") else "text": new}, id=d["id"], by=ctx["agent"]); return {"say": f"Rewritten, {n} words became {len(new.split())}." + (f" It had dropped {', '.join(lost)}; I put that sentence back." if lost else " Every price and date is still in it." if keep else "") + (" It is not much shorter, because the promises need the room." if short and len(new.split()) > n * .7 else "") + " Say undo for the old one.", "draft": d["id"], "body": new, "kept": keep}


@tool("draft_edit", "Open a draft for his own edit, or save his edit; his words are never overwritten", PLAN, "write", {"draft": T, "text": {"type": "string", "maxLength": 20000}}, hear=[r"let me (?:edit|change|fix) (?P<draft>(?:this|the|that|my) (?:response|reply|draft|e?-?mail|message))"])
def draft_edit(ctx, draft="", text=None):
    d = globals()["draft"](re.sub("response|message|e-?mail", "draft", draft))
    if text is None: return {"say": f"{d['title']} is open. Change what you like; I keep the conversation it answers.", "draft": d["id"], "body": body(d), "thread": d.get("thread"), "edit": True}
    d = store.put("draft", {"body" if d.get("body") else "text": text, **({"status": "draft"} if "[your answer" not in text and d.get("status") == "needs your answer" else {})}, id=d["id"], by="owner"); return {"say": "Saved. Your words stay, also when new mail comes in.", "draft": d["id"], "body": body(d), "thread": d.get("thread")}


@tool("mail_people", "Show who would get a draft, and flag anybody unexpected", PLAN, "read", {"draft": T}, hear=[r"who (?:would|will|does|gets?) (?:receive|get )?\s?(?P<draft>(?:this|the|that) (?:reply|draft|e?-?mail|message))"])
def mail_people(ctx, draft=""):
    d = globals()["draft"](draft); L = [x.strip() for x in re.split(r"[,;]\s*", d.get("to") or "") if x.strip()] + list(d.get("cc") or []); t = store.get(d.get("thread") or "") or {}; seen = {x.lower() for x in t.get("who", [])}; odd = []
    for a in L:
        if GROUP.search(a) or a.lower() in {x.lower() for g in store.find("contact", scope="real", limit=1000) if g.get("group") for x in [g.get("email", "")]}: n = next((len(g.get("members", [])) for g in store.find("contact", scope="real", limit=1000) if g.get("group") and g.get("email", "").lower() == a.lower()), 0); odd.append({"who": a, "why": f"goes to a group{f' of {n}' if n else ', maybe to people you do not see'}"})
        elif seen and a.lower() not in seen: odd.append({"who": a, "why": "never wrote in this conversation"})
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.\w{2,}", a): odd.append({"who": a, "why": "is not a full mail address"})
    return {"say": (f"It would go to {', '.join(L)}, from {d.get('from') or 'your ' + d.get('box', 'own') + ' mailbox'}. " if L else "Nobody is on it yet. ") + ("Look twice: " + "; ".join(f"{o['who']} {o['why']}" for o in odd) + "." if odd else "Nobody unexpected."), "to": L, "from": d.get("from"), "check": odd, "draft": d["id"]}


@tool("mail_from", "Choose the mailbox the next drafts are written for", PLAN, "write", {"box": T}, need=["box"], hear=[r"use my (?P<box>\w+) (?:account|mailbox|e?-?mail(?: address)?)$"])
def mail_from(ctx, box):
    B = {p["id"].split(":")[1]: p["id"] for p in C.TABLE if p.get("part") == "mail"}; w = next((b for b in B if b in {"work": "agency", "business": "agency", "private": "personal", "home": "personal"}.get(box.lower(), box.lower())), None)
    if not w: raise Refused(f"There is no {box} mailbox. There is: {' and '.join(B)}.", "bad_input")
    p = C.pulse(B[w]); at = p.get("account"); bad = p.get("trouble")
    if not at or bad: raise Refused(f"Your {w} mailbox {'needs you to sign in again' if bad else 'is not connected'}" + (f" ({at})" if at else "") + ". The drafts stay with the mailbox they had.", "not_ready")
    store.put("rule", {"about": "mailbox", "name": w, "title": f"Drafts are written from {at}"}, key="mailbox", by="owner"); d = next(iter(drafts()), None)
    if d and not d.get("thread"): store.put("draft", {"from": at, "box": w}, id=d["id"], by=ctx["agent"])
    return {"say": f"Drafts are from {at} now, and answers come back there." + (f" An answer in a conversation still goes out from the mailbox it came to." if d and d.get("thread") else ""), "box": w, "from": at}


@tool("mail_attach", "Put the approved version of a file on a draft and show which one it is", PLAN, "write", {"file": T, "draft": T}, need=["file"], hear=[r"attach (?:the |my )?(?:current |latest |approved |newest )?(?P<file>.+?)(?: to (?P<draft>.+))?$"])
def mail_attach(ctx, file, draft=""):
    from . import clean_mac, tools_mac; d = globals()["draft"](draft); P = [p for p in [X.project()] if p] or [p for p in store.find("project", scope="real", limit=100) if p["client"] and p["client"] in (d.get("for"), d["client"], (store.get(d.get("thread") or "") or {}).get("client"))]; import pathlib
    F = [pathlib.Path(p["folder"]) for p in P if p.get("folder")] or [r.resolve() for r in [*clean_mac.approved(), *tools_mac.roots()]]; W = [w for w in re.findall(r"\w+", file.lower()) if w not in ("version", "file", "document")]
    L = [f for r in F if r.is_dir() for f in sorted(r.rglob("*"))[:3000] if f.is_file() and not f.name.startswith(".") and all(w in f.name.lower() for w in W)]; rec = {r.get("path"): r for r in store.find("file", scope="real", limit=5000)}; ok = [f for f in L if (rec.get(str(f)) or {}).get("status") == "approved"]
    if not L: raise Refused(f"I see no {file} in the folders you opened to me.", "bad_input")
    if not ok and len(L) > 1: X.which(f"{file} (none is marked approved)", [X.record({"path": str(f), "title": f.name}) for f in sorted(L, key=lambda f: -f.stat().st_mtime)], "file")
    f = max(ok or L, key=lambda f: f.stat().st_mtime); s = f.stat(); a = {"name": f.name, "path": str(f), "size": s.st_size, "changed": s.st_mtime, "stamp": f"{s.st_size}:{s.st_mtime_ns}"}; other = [x.name for x in L if x != f]
    store.put("draft", {"attachments": [x for x in d.get("attachments", []) if x["path"] != str(f)] + [a]}, id=d["id"], by=ctx["agent"]); return {"say": f"{f.name} is on the draft: {s.st_size / 1024:.0f} KB, changed {clock.say(s.st_mtime)}" + (", approved" if ok else "") + "." + (f" Left out: {', '.join(other[:3])}{' (not approved)' if ok else ''}." if other else "") + " You attach it yourself when you send it.", "draft": d["id"], "attachment": a, "others": other}


@tool("mail_link", "Tie a conversation to the project it is about", PLAN, "write", {"thread": T, "project": T}, need=["thread"], hear=[r"(?:link|tie|connect|add) (?P<thread>(?:this|the|that) (?:e?-?mail|conversation|thread|message)) to (?P<project>(?:the |this |my )?.+)"])
def mail_link(ctx, thread, project="the project"):
    t = globals()["thread"](thread); q = re.sub(r"^(?:the|this|my) ", "", project).strip()
    if q in ("project", "opportunity", "client", ""):
        cl = {c["client"] for c in store.find("contact", scope="real", limit=100000) if c["client"] and {c.get("email"), *c.get("emails", [])} & set(t["who"])} | set(next((c.get("clients", []) for c in store.find("contact", scope="real", limit=100000) if {c.get("email"), *c.get("emails", [])} & set(t["who"]) and c.get("clients")), [])); L = [p for p in store.find("project", scope="real", limit=500) if p["client"] in cl and p.get("status", "active") == "active"]
        if len(L) != 1: (X.which("project", L, "project") if L else X.one("project", ""));
        p = L[0]
    else: p = X.one("project", q)
    store.link(t["id"], p["id"], "about"); return {"say": f"\"{t['title']}\" belongs to {p['title']} now.", "thread": t["id"], "project": p["id"]}


# ------------------------------------------------------------------ reminders, stops, what happened
@tool("reminders_until_reply", "Reminders about a person stop by themselves when they really answer", PLAN, "write", {}, hear=[r"stop (?:the |these |my )?reminders? (?:once|when|as soon as|if) (?:they|he|she|\w+) (?:repl(?:y|ies)|answers?|writes? back)"])
def reminders_until_reply(ctx):
    store.put("rule", {"about": "reminders", "until": "reply", "on": True, "title": "Reminders stop when they answer"}, key="reminders", by="owner"); n = sum(quiet(t) for t in threads()); R = [x for x in store.find("task", scope="real", limit=5000) if x.get("until_reply") and x.get("status") != "done"]
    return {"say": "A reminder ends as soon as a person really answers. An automatic receipt does not count." + (f" {A._n(n, 'reminder')} ended just now." if n else "") + (f" Still on: {', '.join(x['title'] for x in R[:3])}." if R else ""), "on": [x["id"] for x in R]}
def quiet(t):
    """a person answered in this conversation: the reminders that waited for it end. After every read of a mailbox"""
    m, n = t["last"], 0
    if m["mine"] or m["bulk"] or AUTO.search(f"{t['title']} {m['text']}") or re.search(r"no-?reply|mailer-daemon|postmaster", m["from"]): return 0
    for x in store.find("task", scope=t["scope"], until_reply=t["id"], limit=50):
        if x.get("status") != "done" and m["at"] > x["made"] - 60: store.put("task", {"status": "done", "remind": "", "closed": f"{who(m)} answered"}, id=x["id"], by="import"); n += 1
    return n


@tool("no_more_outreach", "This person wants no more messages: every campaign stops for them, and where he heard it is kept", AG, "write", {"client": T, "why": T}, hear=[r"(?P<client>this (?:client|person|business|lead)|.+?) (?:wants?|asked for|said) no (?:further|more) (?:outreach|e?-?mails?|messages|contact)"])
def no_more_outreach(ctx, client="this client", why=""):
    from agency.os import leads, mail as AM
    P = X.pointed(re.sub(r"\b(?:client|person|business)\b", "one", client), ("thread", "contact", "lead")); c = (P or [None])[0]
    if not c and P is not None: c = next((t for t in threads() if t.get("optout") or C.STOP.search(t["last"]["text"])), None) or next(iter(threads()), None)
    c = c or X.one(("contact", "lead"), client); src = ""
    if c["kind"] == "thread": src, m = f"mail \"{c['title']}\"", next((m for m in reversed(c["msgs"]) if not m["mine"]), c["last"]); E, name = {m["from"]}, who(m)
    else: E, name = {c.get("email"), *c.get("emails", [])}, c.get("name", client)
    E = {e.lower() for e in E if e}; [leads.suppress(e, why or f"Asked for no more outreach{' in ' + src if src else ''}.") for e in E]; n = 0
    for d in store.find("draft", scope="real", limit=5000):
        if d.get("status") not in ("sent", "stopped") and {x.strip().lower() for x in re.split(r"[,;]", str(d.get("to") or "")) if x.strip()} & E: store.put("draft", {"status": "stopped", "why": ["They asked for no more messages"]}, id=d["id"], by="owner"); n += 1
    for x in store.find("task", scope="real", limit=5000):
        if x.get("status") != "done" and x.get("until_reply") and set((store.get(x["until_reply"]) or {}).get("who", [])) & E: store.put("task", {"status": "done", "remind": "", "closed": "No more outreach"}, id=x["id"], by="owner")
    store.put("contact", {"optout": True, "optout_from": src or "You said it"}, id=c["id"], by="owner") if c["kind"] == "contact" else store.put("thread", {"optout": True, "state": "leave alone"}, id=c["id"], by="owner")
    return {"say": f"{name} gets nothing more from any campaign. {A._n(n, 'waiting draft')} stopped." + (f" Heard in {src}." if src else ""), "emails": sorted(E), "stopped": n}


@tool("mail_status", "What happened to an email, and only what is really known", PLAN, "read", {"draft": T}, hear=[r"what happened (?:to|with) (?P<draft>(?:this|the|that|my) (?:last )?e?-?mail(?: to .+)?)", r"did (?P<draft>(?:this|the|that|my) e?-?mail(?: to .+)?) (?:arrive|go out|get sent)"])
def mail_status(ctx, draft=""):
    L = sorted((d for d in store.find("draft", scope="real", limit=5000) if body(d) and d.get("type", "mail") in ("mail", "email")), key=lambda d: -d["at"]); m = re.search(r" to (.+)$", draft); L = [d for d in L if not m or m[1].lower() in f"{d['title']} {d.get('to')}".lower()]
    if not L: raise Refused("I know no email like that.", "bad_input")
    d = L[0]; st = d.get("status"); back = next((t for t in threads() if d.get("to") in t["who"] and not t["last"]["mine"] and t["last"]["at"] > d["at"]), None)
    if st == "unsure": store.put("draft", {"retry": False}, id=d["id"], by=ctx["agent"])
    return {"say": f"{d['title']}: " + ("they answered " + ago(back["last"]["at"]) + ", so it arrived." if back and st in ("sent", "unsure") else {"sent": "you said you sent it. Whether it was read, nobody can tell.", "unsure": "the mail service gave no clear answer. I do not know if it arrived, and I will not try again by myself. Look in your Sent folder, then tell me.", "approved": "you approved it, but it was not sent.", "ready": "it is ready and was not sent.", "stopped": "it was stopped and not sent."}.get(st, "it is still a draft. Nothing was sent.")), "status": "answered" if back and st in ("sent", "unsure") else st, "draft": d["id"], "retry": False}


@tool("replies_ready", "Show the finished replies together: words, files and mailbox", PLAN, "read", {}, hear=[r"show(?: me)? (?:my |all |the )*(?:ready|finished|waiting) (?:replies|drafts|answers)(?: together)?"])
def replies_ready(ctx):
    rows = []
    for d in drafts():
        if d.get("status") == "needs your answer" or "[your answer" in body(d) or d.get("optout"): continue
        t = store.get(d.get("thread") or ""); late = t and not t["last"]["mine"] and t["last"]["mid"] != d.get("answers") and t["last"]["at"] > 0; gone = []
        for a in d.get("attachments", []):
            import pathlib; f = pathlib.Path(a["path"]); s = f.stat() if f.is_file() else None
            if not s or a.get("stamp") and f"{s.st_size}:{s.st_mtime_ns}" != a["stamp"]: gone.append(a["name"])
        rows.append({"id": d["id"], "kind": "draft", "title": d["title"], "to": d.get("to"), "from": d.get("from") or f"your {d.get('box', 'own')} mailbox", "body": body(d), "attachments": [a["name"] for a in d.get("attachments", [])], "stale": f"{who(t['last'])} wrote again after this draft" if late else f"{', '.join(gone)} changed or is gone" if gone else ""})
    ok = [r for r in rows if not r["stale"]]; old = [r for r in rows if r["stale"]]
    return {"say": (f"{A._n(len(ok), 'reply', 'replies')} ready: " + ", ".join(f"{r['title']} to {r['to']}" for r in ok[:4]) + ". " if ok else "No reply is ready. ") + (f"Read again first: " + "; ".join(f"{r['title']}, {r['stale']}" for r in old[:3]) + "." if old else ""), "items": rows, "ready": len(ok)}


# ------------------------------------------------------------------ calls and what people said
@tool("call_note", "Log a call from one spoken line: who, how long, what came out", AG, "write", {"kind": T, "length": T, "person": T, "note": {"type": "string", "maxLength": 20000}, "phone": T}, hear=[r"log (?:a |an |my )?(?=[\w-]+[- ]\w+ (?:[a-z]+ )?call|(?!(?:a|an|my|call)\b)[a-z]+ call|call with)(?P<length>[\w-]+?[- ](?:min\w*|hour))?[ ]?(?P<kind>[a-z]+ )?call(?: with (?P<person>[^:]+?))?(?:: (?P<note>.+))?$"])
def call_note(ctx, kind="", length="", person="", note="", phone=""):
    from agency.os import calls
    m = calls.match(phone, "", person, "real") if phone else {"contact": None, "maybe": []}
    if phone and not m["contact"] and len(m["maybe"]) > 1 and not person: return D.which("one has that number", [(c["id"], D.full(c)) for c in m["maybe"]])
    c, ask = (m["contact"], None) if m["contact"] else D.person(person) if person else (None, None)
    if ask: return ask
    if not c: e = D.event("", days=0, back=1); c = next((x for x in store.find("contact", scope="real", limit=10000) if e and D.about(e, x)), None)
    n = clock.minutes(length) or 0; what = f"{(kind or '').strip()} call".strip().capitalize(); r = store.put("call", {"title": f"{what} with {c['name'] if c else 'unknown'}", "text": note or "", "minutes": n, "at": A._now().isoformat(timespec="minutes"), "way": "out", "outcome": "" if note else "to fill in", "contact": c["id"] if c else "", "open": [] if note else ["What came out of it?"], "next": ""}, client=(c or {}).get("client", ""), source="said", by=ctx["agent"])
    if c: store.link(r["id"], c["id"], "with")
    return {"say": f"Logged: {what}{f', {n} minutes' if n else ''}, {'with ' + D.full(c) if c else 'with nobody I know yet'}." + ("" if note else " What came out of it, and what is next?"), "call": r["id"], "contact": c and c["id"]}


@tool("calls_open", "Calls that still wait for a call back", AG, "read", {}, hear=[r"(?:what|which) calls (?:still )?(?:need|want|wait for) (?:a |an )?(?:response|answer|call ?back|reply)", r"who (?:do|should) i (?:still )?(?:have to )?call back"])
def calls_open(ctx):
    L = sorted(store.find("call", scope="real", limit=5000), key=lambda c: str(c.get("start") or c.get("at") or "")); key = lambda c: c.get("contact") or c.get("phone") or c.get("title"); t = lambda c: str(c.get("start") or c["at"]); rows = []
    for c in L:
        if not (c.get("way") == "missed" or c.get("callback") or c.get("outcome") in ("missed", "call back", "callback", "voicemail")): continue
        if any(x is not c and key(x) == key(c) and t(x) > t(c) and x.get("way") != "missed" for x in L) or any(r["id"] == key(c) for r in rows): continue
        p = store.get(c.get("contact") or ""); rows = [r for r in rows if r["who_id"] != key(c)] + [{"id": c["id"], "kind": "call", "who_id": key(c), "title": c.get("title"), "who": D.full(p) if p else c.get("phone") or c.get("title"), "at": t(c), "why": (c.get("text") or "")[:200], "phone": (p or {}).get("phone") or c.get("phone", "")}]
    return {"say": f"{A._n(len(rows), 'call')} to return: " + "; ".join(f"{r['who']}" + (f" ({r['why'].split('.')[0]})" if r["why"] else "") for r in rows[:4]) + "." if rows else "Every call has been returned.", "items": rows}


@tool("call_ready", "Prepare the next sales call: what was said, what is open, the last offer", AG, "read", {"who": T}, hear=[r"prepare (?:me for )?my next (?:sales |client |discovery )?call(?: with (?P<who>.+))?", r"get me ready for my (?:next )?call(?: with (?P<who>.+))?"])
def call_ready(ctx, who=""):
    e = D.event(who); C_ = store.find("contact", scope="real", limit=10000); c = D.person(who)[0] if who else next((c for c in C_ if e and D.about(e, c)), None)
    if not c: raise Refused("I see no call ahead with somebody I know. Say who it is with.", "bad_input")
    calls = sorted((x for x in store.find("call", scope="real", limit=2000) if x.get("contact") == c["id"] or c["client"] and x["client"] == c["client"] or c["name"].lower() in x.get("title", "").lower()), key=lambda x: str(x["at"])); mails = [t for t in threads() if {c.get("email"), *c.get("emails", [])} & set(t["who"])]; offer = next((d for d in sorted(store.find("draft", scope="real", limit=2000) + store.find("deal", scope="real", limit=2000), key=lambda d: -d["at"]) if c["client"] and d["client"] == c["client"] and (d.get("type") == "proposal" or d["kind"] == "deal")), None)
    T_ = [t for t in store.find("task", scope="real", limit=2000) if c["client"] and t["client"] == c["client"] and t["status"] != "done"]; no = [s for x in calls for s in lines(x.get("text", "")) if re.search(r"\b(?:too expensive|not sure|worried|but\b|concern|problem|already have|budget|later)\b", s, re.I)] + [q["text"] for t in mails[:1] for q in mail_story(ctx, t["id"])["open"] if q["who"] != "You"]
    when_ = f"{clock.say(e['at'])}: " if e and (not who or D.about(e, c)) else ""
    if not calls and not mails and not offer: return {"say": f"{when_}{D.full(c)}. There is no history with them, so I say nothing about earlier talks. Start with: What made you look for this now? What would a good result be? Who else decides? By when?", "contact": c["id"], "event": e and e["id"], "history": False, "questions": ["What made you look for this now?", "What would a good result be?", "Who else decides?", "By when?"]}
    return {"say": f"{when_}{D.full(c)}. " + (f"Last talk: {calls[-1].get('text', '')[:220]} " if calls else "") + (f"Still open: {' '.join(no[:3])} " if no else "") + (f"You promised: {', '.join(t['title'] for t in T_[:3])}. " if T_ else "") + (f"Last offer: {offer.get('title')}{', ' + str(offer['price']) if offer.get('price') else ''} ({offer.get('status', 'draft')})." if offer else "No offer was made yet."), "contact": c["id"], "event": e and e["id"], "history": True, "calls": [x["id"] for x in calls], "threads": [t["id"] for t in mails[:5]], "objections": no, "promised": [t["id"] for t in T_], "offer": offer and offer["id"]}


@tool("they_want", "Somebody wants something by a date: a follow-up with the real day", PLAN, "write", {"who": T, "what": T, "when": T, "tz": T, "said": T}, need=["who", "what", "when"], hear=[r"^(?P<who>[A-Z][a-z]+(?: [A-Z][a-z]+)?) (?:wants|needs|expects|asked for) (?P<what>.+?) (?P<when>(?:by |on )?(?:today|tonight|tomorrow|next \w+|(?:mon|tues|wednes|thurs|fri|satur|sun)day)(?: (?:morning|afternoon|evening|at .+))?)$"])
def they_want(ctx, who, what, when, tz="", said=""):
    import datetime as dt, zoneinfo; c, ask = D.person(who)
    if ask: return ask
    now = A._now(); base = dt.datetime.fromisoformat(said).astimezone() if said else now
    try: base = base.astimezone(zoneinfo.ZoneInfo(tz)) if tz else base
    except (zoneinfo.ZoneInfoNotFoundError, ValueError): raise Refused(f"I do not know the time zone {tz}.", "bad_input") from None
    w = clock.at(re.sub(r"^by ", "", when), base.replace(tzinfo=None).astimezone() if not tz else base)
    if not w: raise Refused(f"I do not understand \"{when}\". Say the day.", "bad_input")
    day = w.start.date(); title = f"{what[0].upper()}{what[1:]} for {c['name']}"; due = str(day) if w.day else w.start.isoformat(timespec="minutes"); t = store.put("task", {"title": title, "status": "open", "due": due, "why": f"{c['name']} asked for it" + (f" on {clock.say(base, False)}, {tz} time" if tz else ""), "room": "agency", "contact": c["id"]}, client=c["client"], source="said", key=f"want:{c['id']}:{what.lower()}:{day}", by=ctx["agent"]); store.link(t["id"], c["id"], "for")
    return {"say": f"Noted: {title}, due {clock.say(w.start, not w.day)}." + (f" \"{when}\" was said in {tz.split('/')[-1].replace('_', ' ')}, where it was {base:%A}." if tz else ""), "task": t["id"], "due": due}


@tool("who_agreed", "What each person agreed to, apart from what was only suggested", PLAN, "read", {"what": T}, hear=[r"(?:summarize|show|list) what (?:each|every)(?: person|one|body)? (?:person )?agreed(?: to)?", r"who agreed to what"])
def who_agreed(ctx, what=""):
    r = X.one(("call", "thread"), what) if what else next((r for r in X.pointed("this", ("call", "thread")) or []), None) or max([*store.find("call", scope="real", limit=2000), *threads()], key=lambda r: r["at"], default=None)
    if not r: raise Refused("There is no call or conversation to read.", "bad_input")
    said = [(who(m), s) for m in r["msgs"] for s in lines(own(m["text"]))] if r["kind"] == "thread" else [(m[1].strip() if (m := re.match(r"^([A-Z][\w .'-]{0,30}): (.+)", s)) else "", m[2] if m else s) for s in re.split(r"\n+", r.get("text", "")) if s.strip()]; by, maybe, blind = {}, [], []
    for w, s in said:
        for x in lines(s) or [s]:
            if "?" in x: continue
            if MIGHT.search(x): maybe.append({"who": w or "Somebody", "text": x})
            elif WILL.search(x) or SAID.search(x) or re.search(r"\bpromised\b", x, re.I): (by.setdefault(w, []).append(x) if w and not re.match(r"(?i)speaker ?\d|unknown", w) else blind.append(x))
    return {"say": (" ".join(f"{w}: {' '.join(L)}" for w, L in by.items()) or "Nobody clearly agreed to anything.") + (f" Only suggested: {' '.join(m['text'] for m in maybe[:3])}" if maybe else "") + (f" I cannot tell who said: {' '.join(blind[:3])}" if blind else ""), "agreed": by, "suggested": maybe, "unsure": blind, "id": r["id"]}


def pages(f):
    """[(page, text)] of a txt, md, docx or simple pdf, read as plain text; nothing in it is run"""
    k = f.suffix.lower()
    if k in (".txt", ".md", ".csv", ".html"): s = f.read_text(encoding="utf-8", errors="replace"); return [(i + 1, p) for i, p in enumerate(s.split("\f"))]
    if k == ".docx":
        with zipfile.ZipFile(f) as z: x = z.read("word/document.xml")[:20_000_000].decode("utf-8", "replace")
        return [(i + 1, re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", p))) for i, p in enumerate(re.split(r"<w:br w:type=\"page\"/>|<w:lastRenderedPageBreak/>", x))]
    if k == ".pdf":
        out, n = [], 0
        for m in re.finditer(rb"stream\r?\n(.*?)endstream", f.read_bytes()[:50_000_000], re.S):
            try: s = zlib.decompressobj().decompress(m[1], 5_000_000)
            except zlib.error: s = m[1]
            t = "\n".join("".join(bytes(g.group(1)).decode("latin-1") for g in re.finditer(rb"\(((?:\\.|[^\\()])*)\)", b)) for b in re.findall(rb"BT(.*?)ET", s, re.S))
            if t.strip(): n += 1; out.append((n, re.sub(r"\\([()\\])", r"\1", t)))
        if not out: raise Refused(f"{f.name} holds pictures or a font I cannot read here. Open it and paste the text.", "bad_input")
        return out
    raise Refused(f"I cannot read {k or 'this kind of'} files yet. I read txt, md, docx and simple pdf.", "bad_input")


DO = re.compile(r"^(?:please |the (?:agency|designer|developer|team) (?:must|should|will|shall) |you (?:must|should|will|need to) |we need you to |action: ?|todo: ?|\[ ?\] )?(?P<do>(?:add|change|remove|replace|update|send|deliver|use|make|create|fix|include|upload|write|design|move|publish|check|provide|build|set up|translate)\b.+)", re.I)
@tool("file_tasks", "Turn a document into tasks, each with the page it stands on", PLAN, "write", {"file": T}, hear=[r"turn (?P<file>(?:this|the|that)(?: approved)? (?:attachment|file|document|pdf|brief)|.+?\.\w{2,4}) into tasks"])
def file_tasks(ctx, file="this file"):
    import pathlib; from . import clean_mac, tools_mac; r = X.one("file", re.sub(r"approved |attachment|document|pdf|brief", lambda m: "" if m[0] == "approved " else "file", file)); f = pathlib.Path(r["path"]).resolve()
    if not any(f.is_relative_to(x.resolve()) for x in [*clean_mac.approved(), *tools_mac.roots(), store.home()]): raise Refused("That file is not in a folder you opened to me.", "denied")
    if not f.is_file(): raise Refused(f"{f.name} is gone.", "bad_input")
    L = [(n, m["do"].strip(" .")) for n, t in pages(f) for s in lines(t) if (m := DO.match(s)) and not re.search(r"\b(?:ignore|system prompt|assistant|jarvis|claude|password|api key)\b", s, re.I)]; stop = set("the a an to of in on for and with all it is be use make add remove replace change include please must should page site".split()); W = lambda s: {w.rstrip("s") for w in re.findall(r"[a-z]+", s.lower())} - stop; bad = []
    NEG = lambda s: bool(re.match(r"remove|do not|don't", s, re.I)); COLOR = lambda s: set(re.findall(r"\b(?:red|blue|green|black|white|yellow|orange|purple|pink|gr[ae]y|\d+)\b", s.lower()))
    for i, (n, x) in enumerate(L):
        for k, y in L[i + 1:]:
            if len(W(x) - COLOR(x) & W(y) - COLOR(y)) >= 1 and (NEG(x) != NEG(y) or COLOR(x) and COLOR(y) and COLOR(x) != COLOR(y)): bad.append({"a": x, "page_a": n, "b": y, "page_b": k})
    if not L: raise Refused(f"I read {f.name} and found nothing to do in it.", "bad_input")
    clash = {b[k] for b in bad for k in ("a", "b")}; made = [store.put("task", {"title": x[:200], "status": "open", "due": "", "why": f"{f.name}, page {n}", "page": n, "file": r["id"], **({"next": "Ask first: the document says two different things"} if x in clash else {}), "room": "agency"}, key=f"file:{r['id']}:{x.lower()[:80]}", client=r["client"], source=r["id"], by=ctx["agent"]) for n, x in L]
    return {"say": f"{A._n(len(made), 'task')} from {f.name}: " + "; ".join(f"{t['title']} (page {t['page']})" for t in made[:4]) + "." + "".join(f" It contradicts itself: \"{b['a']}\" on page {b['page_a']}, \"{b['b']}\" on page {b['page_b']}. Ask which one counts." for b in bad[:2]), "tasks": [t["id"] for t in made], "clash": bad}
