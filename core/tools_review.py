"""What is about to change, who allowed it, for how long, and what really happened. The gate itself is in core/tools.py (call): this file fills its three hooks and shows it to him.
A yes covers what he saw: the same tool, the same input, the same place. Anything else needs a new one. Only his own words or his own tap allow something; a plan never can."""
import datetime as dt, hashlib, json, pathlib, re, time
from . import connections as C, context as X, missions, plans, store, tools, when as clock
from .tools import Refused, TOOLS, tool
from .tools_marketing import n_

ME, T = "Missions and memory", {"type": "string", "maxLength": 400}
STAND = {"ask_gpt", "review_work"}                                    # what a standing yes may cover; everything else that asks, asks each time
FINAL = {"mail_sent": "An email that is sent cannot be called back: your mailbox has no undo for it. I can write a short correction for you to send.", "ask_gpt": "What GPT has read cannot be taken back.", "review_work": "What GPT has read cannot be taken back.", "app_open": "Opening an app changes nothing; close it if you do not want it.", "clean_run": "Yes: say undo the clean-up, and every file goes back to where it was."}
his = lambda ctx: None if not ctx.get("mission") else (_ for _ in ()).throw(Refused("Only you can allow that, in your own words. A plan cannot.", "denied"))
def left(t): m = max(0, round((t - time.time()) / 60)); return f"{m // 60} h {m % 60} min" if m >= 60 else f"{m} min"
def until(words):
    if re.search(r"\btonight\b|end of (?:the )?day|\btoday\b", words, re.I): return dt.datetime.now().astimezone().replace(hour=23, minute=59, second=0).timestamp()
    w = clock.at(words)
    if not w or w.start.timestamp() <= time.time(): raise Refused(f"Until when? I do not understand \"{words}\".", "bad_input")
    return w.start.timestamp()
def target(args):
    """the records an input points at, with the name the provider itself knows them by"""
    return [r for v in args.values() for x in (v if isinstance(v, list) else [v]) if isinstance(x, str) and missions.ID.fullmatch(x) and (r := store.get(x))]
def ref(r): S = [s for s in (r.get("seen") or {}).values() if s.get("ref")]; return r.get("ref") or (S[0]["ref"] if S else "")
def now_plan():
    m = next((m for m in store.find("mission", limit=50) if m["status"] == "preview" and time.time() - m["made"] < 86400), None) or next((m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN), None); return m, [s for s in (m or {}).get("steps", []) if s["status"] in ("todo", "waiting", "running")]
def words_of(s): return s.get("say") or TOOLS[s["tool"]]["say"]
def paths(args):
    P = [r["path"] for r in target(args) if r.get("path")]; return list(dict.fromkeys(P + [v for k, v in args.items() if isinstance(v, str) and re.match(r"(?:/|~|[A-Za-z]:[\\/])", v) and k != "url"]))
def drop_yes(why, **where):
    n = 0
    for a in store.find("approval", limit=500, spent=None, **where):
        if a["status"] in ("yes", "waiting"): store.put("approval", {"status": "no" if a["status"] == "waiting" else "void", "why": why, "spent": time.time()}, id=a["id"], by="owner"); n += 1
    return n


# ------------------------------------------------------------------ the gate's hooks
def only_guard(name, args, mission):
    """a file he gave for one task is closed to every other"""
    if name in ("file_free", "file_only"): return
    P = set(paths(args)); ids = {r["id"] for r in target(args)}
    for f in store.find("file", limit=200, locked=True):
        if (f["id"] in ids or f.get("path") in P) and f.get("only") != mission: raise Refused(f"{missions.name(f)} was only for \"{(store.get(f['only']) or {}).get('title', 'one task')}\". Say: you may use {missions.name(f)} again.", "denied")
def standing(name, args, mission):
    """does a standing yes cover this step? The routine, the client, the tool, the limit a day and the date all have to fit"""
    m = store.get(mission or "") if name in STAND else None; sid = str((m or {}).get("asked") or "").split(":")[0]
    for g in store.find("grant", limit=200, routine=sid, on=True) if sid else []:
        day = dt.date.today().isoformat(); used = g["used"] if g.get("day") == day else 0
        if name in g["tools"] and g["until"] > time.time() and used < g["most"] and all(r["client"] in ("", g["client"]) for r in target(args)): store.put("grant", {"day": day, "used": used + 1}, id=g["id"], keep=False); return True
    return False
tools.GUARDS.append(only_guard); tools.STANDING.append(standing)
def over(m, st):
    """the task is over: its file is no longer in what "this" and "that file" point at, and stays closed"""
    for f in store.find("file", limit=200, only=m["id"], locked=True): store.put("file", {"used_up": time.time()}, id=f["id"], keep=False); X.forget(f["id"])
missions.ENDED.append(over)


# ------------------------------------------------------------------ before: what, where, how much
@tool("review_changes", "What is about to change: where, what, with which input and what should come out", ME, "read", {}, hear=[r"what (?:are you|is jarvis|will you) (?:about to|going to) (?:change|do)", r"what (?:will|would) (?:you|this|it) change"])
def review_changes(ctx):
    m, S = now_plan(); O = missions.outs(m["id"]) if m else {}; L = [(s, missions.fill(s["args"], O)) for s in S if TOOLS.get(s["tool"], {}).get("level") in ("write", "ask")]; out, moved = [], []; old = {r["id"]: r for r in store.find("review", limit=1, about=m["id"])[0]["targets"]} if m and store.find("review", limit=1, about=m["id"]) else {}
    for s, a in L:
        R = target(a); acc = next((x for r in R for x in (r.get("account"), r.get("calendar"), r.get("box"), r.get("from")) if x), "this computer"); out.append({"step": s["id"], "do": words_of(s), "account": acc, "target": [missions.name(r) for r in R] or paths(a), "input": {k: v for k, v in a.items() if not (isinstance(v, str) and missions.ID.fullmatch(v))}, "result": TOOLS[s["tool"]]["say"], "asks": TOOLS[s["tool"]]["level"] == "ask"})
        for r in R:
            if r["id"] in old and ref(r) != old[r["id"]]["ref"]: moved.append(missions.name(r)); drop_yes("the target has another id now", mission=m["id"], step=s["id"])
    W = [a for a in store.find("approval", status="waiting", limit=50) if not m or a.get("mission") != m["id"]]; out += [{"do": a["say"], "account": "this computer", "target": [missions.name(r) for r in target(a["args"])] or paths(a["args"]), "input": a["args"], "result": a["say"], "asks": True, "approval": a["id"]} for a in W]
    if m: store.put("review", {"title": f"Looked at {m['title']}", "about": m["id"], "targets": [{"id": r["id"], "ref": ref(r)} for _, a in L for r in target(a)]}, key=f"review:{m['id']}", by=ctx["agent"])
    if not out: return {"say": "Nothing. No plan is waiting and nothing is running" + (f"; {m['title']} only reads." if m else "."), "items": []}
    return {"say": (f"{m['title']}: " if m and L else "") + f"{n_(len(out), 'change')}. " + " ".join(f"{i}. {x['do']}" + (f": {', '.join(x['target'][:3])}" if x["target"] else "") + f" (in {x['account']}{', asks you first' if x['asks'] else ''})." for i, x in enumerate(out[:6], 1)) + "".join(f" The provider gave {n} another id since you looked. I matched it by its own record, but your earlier yes no longer counts." for n in dict.fromkeys(moved)) + " Everything else only reads.", "items": out, "moved": moved, "mission": m and m["id"]}
def price(name):
    """(most in dollars or None = nobody says, words)"""
    t, cap = TOOLS.get(name) or {}, store.meta("gpt_cap")
    if t.get("group") != "AI collaboration": return 0, "free, on this computer"
    if name in ("ask_gpt", "review_work"): return (round(cap["usd"] - cap["spent"], 2), f"up to ${cap['usd'] - cap['spent']:.2f}, what is left of your cap") if cap else (None, "counts against your ChatGPT plan; OpenAI does not say how much one question uses")
    return None, "counts against your Claude plan; Anthropic does not say how much one question uses"
@tool("cost_preview", "What a plan could cost, step by step, and what nobody can say", ME, "read", {}, hear=[r"what (?:could|would|will|does|might) (?:this|that|the|it) ?(?:run|plan|mission)? cost"])
def cost_preview(ctx):
    m, S = now_plan()
    if not S: raise Refused("There is no plan to price. Say what you want done, starting with: show me how you would.", "not_ready")
    P = [(words_of(s), *price(s["tool"])) for s in S]; known = sum(p for _, p, _ in P if p); dark = [(w, y) for w, p, y in P if p is None]; lim, u = missions.limits(), missions.spent()
    return {"say": f"{m['title']}: {n_(len(P), 'step')}. " + (f"At most ${known:.2f} in dollars. " if known else "No dollars: ") + (f"{sum(p == 0 for _, p, _ in P)} run free on this computer." if any(p == 0 for _, p, _ in P) else "") + (f" {n_(len(dark), 'step')} {'has' if len(dark) == 1 else 'have'} no price I can show: {dark[0][1]}." if dark else "") + f" Stops by itself after {lim['ai']} AI questions a day ({u['ai']} used" + (f") or ${lim['usd']:g}." if lim["usd"] else ")."), "most": known, "unknown": [w for w, _ in dark], "steps": [{"do": w, "most": p, "why": y} for w, p, y in P]}
missions.MOST = lambda name: price(name)[0] or 0
@tool("budget_set", "Stop paid work when the budget is reached, and keep what is done", ME, "write", {"usd": {"type": "number", "minimum": 0.01, "maximum": 1000}}, hear=[r"(?:pause|stop) (?:when|if|once) (?:the |my )?(?:approved )?budget(?: of \$?(?P<usd>[\d.,]+)(?: dollars)?)? is (?:reached|used up|spent)", r"(?:the |my )?(?:approved )?budget (?:is|for today is) \$?(?P<usd>[\d.,]+)(?: dollars)?"])
def budget_set(ctx, usd=None):
    his(ctx); lim = missions.limits(); usd = usd or lim["usd"]
    if not usd: raise Refused("How much may I spend a day at most? Say: the budget is 2 dollars. Until then nothing paid runs.", "bad_input")
    store.meta("limits", {**(store.meta("limits") or {}), "usd": usd}); u = missions.spent()["usd"]; return {"say": f"Paid work stops at ${usd:.2f} a day; ${u:.2f} is used today. A step only starts when its highest price still fits, together with what is already running. What is done stays, and free steps go on.", "limit": usd, "used": u}
@tool("files_touched", "Which files a plan will touch, and how", ME, "read", {}, hear=[r"(?:which|what) files (?:will|would|are going to) be (?:touched|changed|opened|used)", r"(?:which|what) files (?:will|would) (?:you|it|this) (?:touch|change|use)"])
def files_touched(ctx):
    m, S = now_plan(); O = missions.outs(m["id"]) if m else {}; now = [{"step": s["id"], "path": p, "leads_to": str(pathlib.Path(p).expanduser().resolve()), "how": {"read": "read", "write": "write", "ask": "change, after your yes"}[TOOLS[s["tool"]]["level"]], "do": words_of(s), "there": pathlib.Path(p).expanduser().exists()} for s in S for p in paths(missions.fill(s["args"], O))]
    old = store.find("review", limit=1, about=f"files:{m['id']}") if m else []; was = {(x["step"], x["path"]): x["leads_to"] for x in old[0]["files"]} if old else {}; new = [x for x in now if was and was.get((x["step"], x["path"])) != x["leads_to"]]
    if not now: return {"say": "None." if m else "Nothing is planned, so no file.", "files": []}
    for x in new: drop_yes("the file is another one now", mission=m["id"], step=x["step"])
    store.put("review", {"title": f"Files of {m['title']}", "about": f"files:{m['id']}", "files": now}, key=f"files:{m['id']}", by=ctx["agent"]); return {"say": f"{n_(len({x['path'] for x in now}), 'file')} for {m['title']}: " + "; ".join(f"{x['path']} ({x['how']}{'' if x['there'] else ', not there yet'})" for x in now[:6]) + "." + "".join(f" Changed since you looked: {x['path']}" + (f" now leads to {x['leads_to']}" if x["leads_to"] != x["path"] else " is a different place") + ". An earlier yes for it no longer counts." for x in new) + " No other file.", "files": now, "changed": [x["path"] for x in new]}


# ------------------------------------------------------------------ messages: exactly these words, to exactly these people
def seal(d): return hashlib.sha256(json.dumps([d.get("from"), d.get("to"), d.get("cc"), d.get("subject"), d.get("body") or d.get("text"), [a.get("stamp") for a in d.get("attachments", [])]], sort_keys=True).encode()).hexdigest()[:16]
def who_gets(d): return list(dict.fromkeys(x.strip() for v in (d.get("to"), d.get("cc")) for x in (v if isinstance(v, list) else re.split(r"[,;]\s*", v or "")) if x.strip()))
@tool("replies_bundle", "Every client reply that waits for him, by mailbox and person, numbered", "Planning", "read", {}, hear=[r"show (?:me )?(?:my |the |all )*(?:pending |waiting |open )?(?:client )?(?:replies|drafts|answers) (?:together|at once|in one list|as a bundle)"])
def replies_bundle(ctx):
    from .tools_mail import drafts; D = [d for d in drafts() if d.get("to")]; D.sort(key=lambda d: (d.get("from") or d.get("box") or "", who_gets(d)[0] if who_gets(d) else "", d["made"])); old = {x["id"]: x["seal"] for x in store.meta("bundle") or []}
    if not D: return {"say": "No reply is waiting.", "items": []}
    store.meta("bundle", [{"id": d["id"], "seal": seal(d)} for d in D]); ch = [i for i, d in enumerate(D, 1) if old.get(d["id"], seal(d)) != seal(d)]; [store.put("draft", {"yes": None}, id=D[i - 1]["id"], by=ctx["agent"]) for i in ch if D[i - 1].get("yes")]; by = {}; [by.setdefault(d.get("from") or f"your {d.get('box', 'own')} mailbox", []).append((i, d)) for i, d in enumerate(D, 1)]
    return {"say": f"{n_(len(D), 'reply').replace('replys', 'replies')} waiting. " + " ".join(f"From {b}: " + "; ".join(f"{i}. to {', '.join(who_gets(d)) or 'nobody yet'}: \"{(d.get('body') or d.get('text') or '').strip()[:90]}\"" for i, d in L) + "." for b, L in by.items()) + "".join(f" Number {i} was edited since you last saw the list; this is the new text, and it needs a new yes." for i in ch) + " Say which one you approve. I send nothing.", "items": D, "edited": ch}
@tool("reply_yes", "Approve one reply of the list, exactly the version he saw; it is not sent", "Planning", "write", {"nth": {"type": "integer", "minimum": 1}, "word": T}, hear=[r"approve (?:only )?(?:the )?(?P<word>first|second|third|fourth|fifth|sixth|last) (?:draft|reply|one|answer|e?-?mail)", r"approve (?:only )?(?:draft|reply|number|e?-?mail) (?P<nth>\d+)"])
def reply_yes(ctx, nth=0, word=""):
    his(ctx); B = store.meta("bundle") or []; nth = nth or (len(B) if word == "last" else {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}.get(word.lower(), 0))
    if not B: raise Refused("Show me the list first: say, show my pending client replies together. Then your number means what you saw.", "not_ready")
    if not 0 < nth <= len(B): raise Refused(f"The list you saw has {len(B)}.", "bad_input")
    x = B[nth - 1]; d = store.get(x["id"])
    if not d or d["gone"]: raise Refused(f"Number {nth} is gone since you saw the list. Nothing is approved.", "bad_input")
    if seal(d) != x["seal"]: raise Refused(f"Number {nth} was changed after you saw it, so I approve nothing. Look at the list again.", "denied")
    store.put("draft", {"yes": {"seal": x["seal"], "at": time.time(), "version": d["rev"]}}, id=d["id"], by="owner"); return {"say": f"Approved, only this one: to {', '.join(who_gets(d))}, version {d['rev']}, starting \"{(d.get('body') or d.get('text')).strip()[:60]}\". The other {len(B) - 1} are untouched. If a word changes, the yes is gone. You send it from your mailbox.", "draft": d["id"], "version": d["rev"]}
@tool("final_view", "The final message as it would go out: sender, people, version, files and time", "Planning", "read", {"draft": T}, hear=[r"show (?:me )?the final (?:message|e?-?mail|draft|version)(?: (?:and|with) (?:the |its )?attachments?)?(?: (?:for|to) (?P<draft>.+))?"])
def final_view(ctx, draft=""):
    from .tools_mail import draft as one; d = one(draft); P = who_gets(d); y = d.get("yes"); seen = store.meta(f"final:{d['id']}") or {}; new = [p for p in P if seen and p not in seen["to"]]; store.meta(f"final:{d['id']}", {"to": P, "seal": seal(d)}); F = []
    for a in d.get("attachments", []): f = pathlib.Path(a["path"]); s = f.stat() if f.is_file() else None; F.append({**a, "state": "not there any more" if not s else "changed since you attached it" if f"{s.st_size}:{s.st_mtime_ns}" != a["stamp"] else "the same file"})
    ok = bool(y and y["seal"] == seal(d)); body = d.get("body") or d.get("text") or ""
    return {"say": f"From {d.get('from') or 'your ' + d.get('box', 'own') + ' mailbox'} to {', '.join(P) or 'nobody yet'}. Subject: {d.get('subject') or 'none'}. Version {d['rev']}, {'approved by you' if ok else 'your yes was for another version' if y else 'not approved'}. " + (f"Files: {', '.join(a['name'] + (' (' + a['state'] + ')' if a['state'] != 'the same file' else '') for a in F)}. " if F else "No file. ") + ("".join(f"New since you last looked: {', '.join(new)}. " for _ in [0] if new)) + "It goes when you press send, not before.\n\n" + body, "draft": d["id"], "to": P, "new": new, "files": F, "approved": ok, "version": d["rev"]}
@tool("publish_view", "What would be published: the approved version of a site and where it would go", "Agency", "read", {"what": T}, hear=[r"what (?:would|will) (?:be|get|go) (?:published|live|online)", r"what (?:would|will) (?:you|we) publish"])
def publish_view(ctx, what=""):
    S = store.find("site", scope="real", limit=100); L = [s for s in S if s.get("approved")]
    if not L: return {"say": "Nothing. " + (f"{n_(len(S), 'site')} here, none approved." if S else "There is no site yet."), "items": []}
    out = [{"site": s["title"] if s.get("title") else s["client"], "id": s["id"], "version": s["approved"]["rev"], "file": s["approved"]["file"], "to": s.get("to") or "", "moved": s["approved"].get("to", s.get("to") or "") != (s.get("to") or ""), "newer": s.get("state") == "review"} for s in L]
    for x, s in zip(out, L):
        if "to" not in s["approved"]: store.put("site", {"approved": {**s["approved"], "to": s.get("to") or ""}}, id=s["id"], keep=False)
    return {"say": " ".join(f"{x['site']}: approved version {x['version']}" + (f", to {x['to']}" if x["to"] else ", and no address is set yet") + "." + (f" The address changed after your yes, so that yes does not count for {x['to']}: approve it again." if x["moved"] else "") + (" There is a newer version you have not approved; it stays out." if x["newer"] else "") for x in out) + " I have no button that publishes: you do that.", "items": out}
@tool("publish_to", "Note the address a site is meant for; nothing is published", "Agency", "write", {"site": T, "to": T}, need=["to"], hear=[r"(?:this|the) site (?:should )?go(?:es)? to (?P<to>[\w.-]+\.\w{2,})"])
def publish_to(ctx, to, site=""): s = X.one("site", site or "this site", "site") if site or X.pointed("this one", ("site",)) else next(iter(store.find("site", scope="real", limit=1)), None) or (_ for _ in ()).throw(Refused("Which site?", "bad_input")); store.put("site", {"to": to.lower()}, id=s["id"], by="owner"); return {"say": f"Noted: {s.get('title') or s['client']} is meant for {to.lower()}. Nothing is published.", "site": s["id"]}
@tool("invite_view", "Who would be invited to an appointment: people, title, time and calendar", "Planning", "read", {"event": T}, hear=[r"who (?:would|will|gets|is) (?:be )?(?:invited|asked|on the invite)(?: to (?P<event>.+))?"])
def invite_view(ctx, event=""):
    now = dt.datetime.now().astimezone().isoformat(); L = [e for e in (X.named(event, ("event",)) if event else X.pointed("this one", ("event",)) or []) if e["kind"] == "event"] or sorted((e for e in store.find("event", scope="real", limit=1000) if (e.get("start") or "") > now and (e.get("with") or e.get("invite"))), key=lambda e: e["start"])
    if not L: return {"say": "Nobody: no coming appointment has other people on it.", "people": []}
    e = L[0]; got, twice = {}, []
    for x in [*(e.get("invite") or []), *(e.get("with") or [])]:
        a = (re.search(r"[^\s<>]+@[^\s<>]+", x) or [""])[0].lower(); n = re.sub(r"<.*?>|\S+@\S+", "", x).strip(); c = next((c for c in store.find("contact", scope="real", limit=2000) if a and (c.get("email") or "").lower() == a or n and not a and c["name"].lower() == n.lower()), None); k = (c or {}).get("email", "").lower() or a or n.lower()
        if k in got: twice.append(n or a)
        else: got[k] = {"name": (c or {}).get("name") or n or a, "email": (c or {}).get("email") or a}
    P = list(got.values()); no = [p["name"] for p in P if not p["email"]]; return {"say": f"{e['title']}, {clock.say(C.epoch(e['start']))}, in your {e.get('calendar') or 'own'} calendar: " + ", ".join(p["name"] + (f" ({p['email']})" if p["email"] else "") for p in P) + "." + (f" {', '.join(twice)} stood there twice; one invitation is enough." if twice else "") + (f" No address for {', '.join(no)}." if no else "") + " I invite nobody: you press send in your calendar.", "people": P, "twice": twice, "event": e["id"]}


# ------------------------------------------------------------------ his yes: how long, for what, and who gave it
@tool("allow_until", "Let the action that waits go on, but only until the time he says", ME, "write", {"until_": T}, hear=[r"allow (?:this|that|the|it)(?: action| step| one)? (?:until|till) (?P<until_>.+)"])
def allow_until(ctx, until_="tonight"):
    his(ctx); W = store.find("approval", status="waiting", limit=20); x = X.talk()["ask"]; a = next((a for a in W if x and a["id"] == x.get("approval")), W[0] if len(W) == 1 else None)
    if not a: raise Refused("Nothing waits for your yes." if not W else f"{len(W)} things wait: {'; '.join(w['say'] for w in W[:4])}. Say yes or no to them one by one.", "bad_input")
    t = until(until_); store.put("approval", {"status": "yes", "answered": time.time(), "until": t}, id=a["id"], by="owner"); at = dt.datetime.fromtimestamp(t).astimezone(); return {"say": f"Allowed once, until {store.nice(at, '%A %I:%M %p')} ({at.tzname()}): {a['say']}. That is {left(t)} from now, and it stays that moment if this computer changes its time zone. After that I ask again.", "approval": a["id"], "until": t, "at": at.isoformat()}
@tool("routine_allow", "A standing yes for one routine and one client: which steps, how often, until when", ME, "write", {"routine": T, "client": T, "days": {"type": "integer", "minimum": 1, "maximum": 90}, "most": {"type": "integer", "minimum": 1, "maximum": 50}}, hear=[r"allow (?P<routine>(?:this|that|the|my) (?:\w+ )?(?:routine|schedule|automation)) for (?P<client>(?:this|that|the) client|.+?)(?: for (?P<days>\d+) days)?$"])
def routine_allow(ctx, routine="this routine", client="", days=30, most=5):
    his(ctx); s = sched(routine); p = X.project(); c = next(iter(X.named(client, ("contact", "company"))), None) if client and not re.fullmatch(r"(?:this|that|the) client", client, re.I) else next(iter(store.find("contact", scope="real", client=p["client"], limit=1)), None) if p and p["client"] else None
    if not c: raise Refused("For which client? Say the name.", "bad_input")
    t = sorted({x["tool"] for x in s["steps"]}); ask = [x for x in t if TOOLS.get(x, {}).get("level") == "ask"]; no = [x for x in ask if x not in STAND]; g = store.put("grant", {"title": f"{s['title']} for {c.get('company') or c['name']}", "routine": s["id"], "tools": t, "until": time.time() + days * 86400, "most": most, "used": 0, "on": True}, key=f"grant:{s['id']}:{c['client']}", client=c["client"], by="owner", source="said")
    return {"say": f"Allowed: {s['title']}, only for {c.get('company') or c['name']}, at most {most} times a day, until {store.nice(dt.datetime.fromtimestamp(g['until']), '%B %d')}. It covers {', '.join(TOOLS[x]['say'][:50].lower() for x in t if x in TOOLS)}." + (f" {n_(len(no), 'step')} still asks you each time: {', '.join(TOOLS[x]['say'][:50].lower() for x in no)}." if no else "") + " A new step in the routine is not covered.", "grant": g["id"], "tools": t}
def sched(q):
    L = [s for s in X.pointed("this one", ("schedule",)) or [] if s["kind"] == "schedule"]; W = [w for w in X.words(q) if w not in ("routine", "schedule", "automation", "this", "that")]; L = [s for s in store.find("schedule", limit=200) if all(w[:5] in s["title"].lower() for w in W)] if W else L or store.find("schedule", limit=1)
    if not L: raise Refused("There is no routine like that yet.", "bad_input")
    return L[0]
@tool("routine_who", "Who allowed a routine, when, for what and until when", ME, "read", {"routine": T}, hear=[r"who (?:authori[sz]ed|allowed|approved|set up|started) (?P<routine>(?:this|that|the|my) (?:[\w ]+ )?(?:routine|schedule|automation))"])
def routine_who(ctx, routine="this routine"):
    s = sched(routine); h = store.history(s["id"]); by = (h[0]["by"] if h else s["by"]); G = store.find("grant", limit=50, routine=s["id"]); now = {x["tool"] for x in s["steps"]}; say = [f"{s['title']}: set up {'by you' if by == 'owner' or s.get('goal') else 'by ' + by.upper()} on {store.nice(dt.datetime.fromtimestamp(s['made']), '%B %d at %I:%M %p')}, {'on' if s['on'] else 'off'}."]
    for g in G:
        new = [TOOLS[x]["say"][:60].lower() for x in now - set(g["tools"]) if x in TOOLS]; dead = g["until"] <= time.time(); say.append(f"Your standing yes from {store.nice(dt.datetime.fromtimestamp(g['made']), '%B %d')} covers {g['title'].split(' for ')[-1]}, {g['most']} times a day, " + ("and was taken back." if not g["on"] else f"and ended on {store.nice(dt.datetime.fromtimestamp(g['until']), '%B %d')}: every step that needs you asks again." if dead else f"until {store.nice(dt.datetime.fromtimestamp(g['until']), '%B %d')}.") + (f" Not covered, added later: {', '.join(new)}." if new else ""))
    if not G: say.append("There is no standing yes: " + ("a step that needs you asks each time." if any(TOOLS.get(x, {}).get("level") == "ask" for x in now) else "it needs none, because it only reads and writes notes on this computer."))
    return {"say": " ".join(say), "routine": s["id"], "grants": [{"id": g["id"], "until": g["until"], "expired": g["until"] <= time.time(), "on": g["on"]} for g in G]}
@tool("file_only", "Open a file for one task only", ME, "write", {"file": T}, hear=[r"use (?P<file>(?:this|that|the) (?:file|document|picture)) only for (?:this|that|the) (?:task|mission|job|project)", r"only use (?P<file>(?:this|that|the) (?:file|document|picture)) for (?:this|that|the) (?:task|mission|job)"])
def file_only(ctx, file="this file"):
    f = X.one("file", file, "file"); m = next((m for m in store.find("mission", limit=200) if m["status"] in (*missions.OPEN, "preview", "paused")), None)
    if not m: raise Refused("No task is running that I could tie it to. Start the task first.", "not_ready")
    store.put("file", {"only": m["id"], "locked": True}, id=f["id"], by="owner"); store.link(f["id"], m["id"], "used in"); return {"say": f"{missions.name(f)} is only for \"{m['title']}\". When that is done I forget where it is, and nothing else may open it.", "file": f["id"], "mission": m["id"]}
@tool("file_free", "Open a file again that was only for one task", ME, "write", {"file": T}, hear=[r"you may use (?P<file>.+?) again"])
def file_free(ctx, file): his(ctx); f = next((f for f in store.find("file", limit=200, locked=True) if X.words(file) and all(w in missions.name(f).lower() for w in X.words(file))), None) or X.one("file", file, "file"); store.put("file", {"only": None, "locked": False}, id=f["id"], by="owner"); return {"say": f"{missions.name(f)} is open again.", "file": f["id"]}


# ------------------------------------------------------------------ after: what happened, and can it go back
def done_logs(n=1): return [l for l in reversed(store.logs(limit=2000)) if l["data"].get("tool") in TOOLS and TOOLS[l["data"]["tool"]]["level"] != "read" and l["data"]["tool"] != "undo_last" and not l["data"].get("kind")][:n]
@tool("undo_can", "Can the last thing be taken back, and how", ME, "read", {}, hear=[r"can (?:you|i|we|this|that|it)(?: be)? (?:reverse|undo|take back|undone|reversed|taken back)(?: (?:that|this|it|the last))?(?: action| step| one)?", r"^reverse (?:that|this|the last) (?:action|step|change)$"])
def undo_can(ctx):
    L = done_logs()
    if not L: return {"say": "Nothing was changed here lately.", "can": False}
    l = L[0]; t = l["data"]["tool"]; U = l["data"].get("undo") or []; R = [r for id, *_ in U if (r := store.get(id))]; gone = l["n"] in (store.meta("undone") or [])
    if gone: return {"say": f"It is already taken back: {l['what'].split(chr(10))[0][:100]}", "can": False}
    if t in FINAL: return {"say": f"The last thing was: {l['what'].split(chr(10))[0][:100]} {FINAL[t]}" + (f" My own note about it can go back: say undo that." if U and not FINAL[t].startswith("Yes") else ""), "can": FINAL[t].startswith("Yes"), "tool": t}
    if not U: return {"say": f"The last thing was: {l['what'].split(chr(10))[0][:100]} I kept no earlier version of that, so I cannot put it back.", "can": False, "tool": t}
    late = [r for (id, a, b) in U if (r := store.get(id)) and store.touched(r, b) and not r["gone"]]; return {"say": f"Yes. Say undo that, and {', '.join(missions.name(r) for r in R[:3])} {'goes' if len(R) == 1 else 'go'} back to how {'it was' if len(R) == 1 else 'they were'}." + (f" {missions.name(late[0])} was changed again since; that part would stay." if late else "") + (" The file in its folder stays; I only take back my record of it." if any(r.get("path") for r in R) else ""), "can": True, "tool": t, "records": [r["id"] for r in R]}
SKIP = {"at", "rev", "mine", "undo", "stamp", "seal"}
@tool("changed_list", "What was really changed: before and after, with proof, and what is not certain", ME, "read", {"mission": T}, hear=[r"what did you (?:actually|really) (?:change|do)(?: in (?P<mission>.+))?", r"show (?:me )?(?:what changed|the changes),? before and after"])
def changed_list(ctx, mission=""):
    m = X.one("mission", mission, "mission") if mission else next((m for m in store.find("mission", limit=50) if m["status"] in ("done", "partly", "failed") and time.time() - m["at"] < 3600), None); L = [l for l in store.logs(ref=m["id"], limit=2000) if l["data"].get("undo")] if m else []; L = L or [l for l in done_logs(8) if time.time() - l["at"] < 3600][::-1]; out = []
    for l in L:
        for id, a, b in l["data"].get("undo") or []:
            r = store.get(id)
            if not r or r["kind"] in ("review", "chat", "approval"): continue
            H = {h["rev"]: h["data"] for h in store.history(id)}; new = H.get(b) or {k: v for k, v in r.items()}; old = H.get(a) or {}; D = {k: (old.get(k), new.get(k)) for k in new if k in (old or new) and k not in SKIP and old.get(k) != new.get(k) and k not in ("id", "kind", "key", "scope", "client", "source", "by", "made", "gone")} if a > 0 else {}
            out.append({"id": id, "what": missions.name(r), "how": "new" if a in (0, -1) else "changed" if D else "touched", "diff": D, "at": l["at"], "log": l["n"]})
    unsure = [f"{words_of(s)}: {s.get('why') or 'no answer came back'}" for s in (m or {}).get("steps", []) if s["status"] == "failed" and TOOLS.get(s["tool"], {}).get("level") != "read" or s["status"] == "done" and (s.get("out") or {}).get("unsure")]; short = lambda v: "nothing" if v in (None, "", []) else str(v)[:50]
    if not out and not unsure: return {"say": "In the last hour: nothing." if not m else f"{m['title']} changed nothing.", "items": []}
    return {"say": (f"{m['title']}: " if m and any(l["ref"] == m["id"] for l in L) else "") + f"{n_(len(out), 'record')}. " + " ".join(f"{x['what']}: {x['how']}" + ("".join(f", {k} from {short(a)} to {short(b)}" for k, (a, b) in list(x["diff"].items())[:3]) if x["diff"] else "") + "." for x in out[:6]) + (" Not certain: " + " ".join(unsure[:3]) + " I do not count that as done; look yourself." if unsure else "") + " Each one is read back from the record itself.", "items": out, "unsure": unsure, "mission": m and m["id"]}


# ------------------------------------------------------------------ hand over, stop, hold and go on
@tool("prepare_next", "EDITH prepares the next step of a client's work: drafts and notes only", "Agency", "write", {"what": T}, hear=[r"let (?:edith|friday|jarvis|her|him|them) prepare (?:the |my )?next step(?: (?:for|with) (?P<what>.+))?"])
def prepare_next(ctx, what=""):
    p = next(iter(X.named(what, ("project",))), None) if what else X.project() or next(iter(store.find("project", scope="real", status="active", limit=1)), None)
    if not p: raise Refused("For which project?", "bad_input")
    t = next((t for t in store.find("thread", scope="real", client=p["client"], limit=50) if t.get("state") == "needs you" or t.get("msgs") and not t["msgs"][-1]["mine"]), None) if p["client"] else None
    if t: r = tools.call("mail_answer", {"thread": t["id"]}, "edith", ctx["mission"], ctx["step"])
    else:
        k = next((k for k in sorted(store.find("task", scope="real", client=p["client"], status="open", limit=200), key=lambda k: k.get("due") or "9")), None)
        if not k: return {"say": f"Nothing is open for {p['title']}. EDITH has nothing to prepare.", "missing": []}
        n = store.put("note", {"title": f"Prepared: {k['title']}", "text": f"{k['title']}\nWhy: {k.get('why') or 'not written down'}\nDue: {k.get('due') or 'no date'}\n\nReady when: ______\nFirst thing to do: ______", "task": k["id"]}, key=f"prep:{k['id']}", client=p["client"], by="edith"); return {"say": f"EDITH prepared the next step for {p['title']}: {k['title']}. The note holds why, by when and two lines only you can fill. Nobody was written to.", "note": n["id"], "missing": [], "agent": "edith"}
    if not r["ok"]: raise Refused(r["say"], r["kind"])
    miss = r.get("missing") or []; return {"say": f"EDITH prepared the next step for {p['title']}: an answer to {(t['msgs'][-1].get('name') or r['to'])}, as a draft. " + (f"It asks for something you never agreed to: {' '.join(miss)} She left that open; only you can promise it. " if miss else "It only says what you approved. ") + "Nothing is sent.", "draft": r["draft"], "missing": miss, "agent": "edith"}
@tool("campaign_stop", "Stop a campaign: take back every yes for it and hold what is still planned", "Agency", "write", {"campaign": T}, hear=[r"(?:stop|end|kill|cancel) (?:this|that|the|my|our) campaign$", r"(?:stop|end|kill|cancel) (?:the |my |our )?(?P<campaign>[\w ]+?) campaign$"])
def campaign_stop(ctx, campaign=""):
    W = [w for w in X.words(campaign) if w != "campaign"]; L = [c for c in store.find("campaign", scope="real", limit=100) if c.get("status") != "stopped" and all(w in c["title"].lower() for w in W)]
    if not L: raise Refused("There is no running campaign" + (" like that." if W else "."), "bad_input")
    c = L[0]; D = [d for d in store.find("draft", scope="real", limit=2000) if c["title"][:40].lower() in str(d.get("campaign") or "").lower() and d.get("status") not in ("sent", "stopped", "posted")]; soon = [d for d in D if d.get("when") and 0 < C.epoch(d["when"]) - time.time() < 3600]; away = [d for d in D if (d.get("remote") or {}).get("id")]
    store.put("campaign", {"status": "stopped", "stopped": time.time()}, id=c["id"], by="owner"); [store.put("draft", {"status": "stopped", "approved": None, "yes": None}, id=d["id"], by="owner") for d in D]; ids = {c["id"], *(d["id"] for d in D)}; hit = lambda x: bool(ids & set(re.findall(missions.ID, json.dumps(x, default=str))))
    S = [s for s in store.find("schedule", on=True, limit=200) if hit(s["steps"])]; [store.put("schedule", {"on": False, "why": f"{c['title']} was stopped"}, id=s["id"], by="owner") for s in S]; [store.put("grant", {"on": False}, id=g["id"], by="owner") for g in store.find("grant", limit=200, on=True) if g["routine"] in {s["id"] for s in S}]
    A = [a for a in store.find("approval", limit=500, spent=None) if a["status"] in ("yes", "waiting") and hit(a["args"])]; [store.put("approval", {"status": "no" if a["status"] == "waiting" else "void", "spent": time.time(), "why": "campaign stopped"}, id=a["id"], by="owner") for a in A]; air = []
    for m in [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN and hit(m["steps"])]: air += [words_of(s) for s in m["steps"] if s["status"] == "running"]; missions.do(m["id"], "cancel")
    return {"say": f"Stopped: {c['title']}. {n_(len(D), 'planned post')} on hold and no longer approved" + (f", {n_(len(S), 'routine')} off" if S else "") + (f", {n_(len(A), 'yes').replace('yess', 'yeses')} taken back" if A else "") + "." + (f" {soon[0]['title'][:60]} was due within the hour; it is held too." if soon else "") + (f" {air[0]} had already started; its result is thrown away." if air else "") + (f" {n_(len(away), 'post')} already sit{'s' * (len(away) == 1)} at the platform itself: only you can take {'it' if len(away) == 1 else 'them'} down there." if away else ""), "held": [d["id"] for d in D], "campaign": c["id"], "revoked": len(A), "at_platform": [d["id"] for d in away]}
@tool("hold_all", "Hold everything that runs by itself until he is back", ME, "write", {}, hear=[r"(?:pause|hold|stop) (?:all )?(?:the |my )?automation(?:s)?(?: until i(?:'m| am)? (?:return|come back|get back|back))?", r"(?:pause|hold) (?:everything|all) until i(?:'m| am)? (?:return|come back|get back|back)"])
def hold_all(ctx):
    store.meta("hold", {"at": time.time()}); M = [m for m in store.find("mission", limit=500) if m["status"] in missions.OPEN]; R = [f"{m['title']}: {words_of(s)}" for m in M for s in m["steps"] if s["status"] == "running"]; S = store.find("schedule", on=True, limit=500)
    return {"say": f"Held. {n_(len(S), 'routine')} will not start and {n_(len(M), 'mission')} {'waits' if len(M) == 1 else 'wait'}" + (f". Still finishing one step: {'; '.join(R[:3])}" if R else "") + ". New automatic work may line up, but nothing starts. What you ask me yourself still works. Say resume my routines when you are back.", "missions": [m["id"] for m in M], "running": R, "routines": len(S)}
@tool("hold_off", "Let the routines run again: each one is checked first", ME, "write", {}, hear=[r"(?:resume|restart|continue|turn on) (?:all )?(?:my |the )?(?:permitted |allowed |approved )?(?:routines|automations?|schedules)(?: again)?", r"^i(?:'m| am) back(?:,? (?:go on|resume))?$"])
def hold_off(ctx):
    his(ctx); h = store.meta("hold"); go, no = [], []; bad = {k: p["trouble"] for k in {p["id"] for p in C.TABLE} if (p := C.pulse(k)).get("trouble")}
    for s in store.find("schedule", on=True, limit=500):
        why = next((f"{TOOLS[x['tool']]['say'][:50]}: {y}" for x in s["steps"] if x["tool"] in TOOLS for st, y in [tools.state(TOOLS[x["tool"]])] if st != "ready"), "") or next((f"{k} is no longer connected ({v})" for k, v in bad.items() if k in json.dumps(s["steps"]) or k in (s.get("uses") or [])), ""); g = next((g for g in store.find("grant", limit=50, routine=s["id"]) if g["until"] <= time.time() and g["on"]), None)
        if why: store.put("schedule", {"on": False, "why": why}, id=s["id"], by="owner"); no.append({"title": s["title"], "why": why})
        else: store.put("schedule", {"last": time.time()}, id=s["id"], keep=False); go.append(s["title"] + (" (your standing yes has ended, so it asks you)" if g else ""))
    store.meta("hold", None); W = [m for m in store.find("mission", limit=500) if m["status"] in missions.OPEN]
    return {"say": (f"Going on. {n_(len(go), 'routine')} back" + (f": {', '.join(go[:5])}" if go else "") if h else f"Nothing was on hold. {n_(len(go), 'routine')} checked") + "." + "".join(f" {x['title']} stays off: {x['why'].rstrip('.')}." for x in no[:4]) + (f" {n_(len(W), 'mission')} {'goes' if len(W) == 1 else 'go'} on." if W and h else "") + (" What was missed meanwhile is not run in one heap." if h and go else ""), "back": go, "off": no}


# ------------------------------------------------------------------ the microphone
@tool("mic_state", "The page tells when its microphone opens, closes or is taken away", "Mac and Olympus", "write", {"on": {"type": "boolean"}, "why": T, "where": T}, need=["on"])
def mic_state(ctx, on, why="", where="this page"): m = store.meta("mic") or {}; store.meta("mic", {"on": on, "since": m["since"] if on and m.get("on") else time.time(), "beat": time.time(), "why": why, "where": where}); return {"say": "Noted."}
@tool("mic_show", "Is a microphone open now, since when, where, and how to close it", "Mac and Olympus", "read", {}, hear=[r"show (?:me )?when (?:the )?(?:voice capture|microphone|mic|recording) is (?:active|on|open)", r"is (?:the |my )?(?:microphone|mic|voice capture) (?:on|open|active)", r"are you (?:recording|listening)(?: now)?"])
def mic_show(ctx):
    m, claps = store.meta("mic") or {}, bool(store.meta("claps")); lost = m.get("on") and time.time() - m["beat"] > 90; at = lambda t: store.nice(dt.datetime.fromtimestamp(t), '%I:%M %p'); on = bool(m.get("on") and not lost)
    return {"say": (f"Yes. The microphone on {m['where']} is open since {at(m['since'])}. Say stop listening, or tap the microphone, and it closes." if on else f"No. {m['where'].capitalize()} listened until {at(m['beat'])} and then went away." if lost else f"No. It closed at {at(m['since'])}: {m['why'].rstrip('.')}. What came after that was not heard." if m.get("why") else "No. The microphone is closed.") + (" The clap listener is on; it only hears loudness, never words." if claps else "") + " The sign on the JARVIS screen shows the same. Nothing is recorded to a file.", "on": on, "claps": claps, "since": m.get("since"), "why": m.get("why", "")}
