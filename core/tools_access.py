"""His accounts as one thing he can talk about: who he is right now, what each connection may do, why one does not answer, whose project uses which, and how one ends.
Nothing here signs in by itself, sends, or widens an access: signing in is his own page in the browser, and "read-only" holds even against a yes he gave earlier."""
import json, pathlib, re, time, urllib.parse
from . import connections as C, context, missions, search as S, store, tools, tools_accounts as A, tools_files as F, tools_mac
from .adapters import google
from .context import one
from .tools import Refused, tool

M, R, AG, T = "Mac and Olympus", "Research and learning", "Agency", {"type": "string", "maxLength": 300}
n_, names = F.n_, F.names
PART = {"calendar": "calendar", "calendars": "calendar", "mail": "mail", "e-mail": "mail", "email": "mail", "mailbox": "mail", "inbox": "mail", "gmail": "mail", "drive": "drive", "google drive": "drive", "contacts": "contacts", "address book": "contacts", "reminders": "reminders", "notes": "notes"}
WHO = {"work": "agency", "business": "agency", "agency": "agency", "company": "agency", "studio": "agency", "personal": "personal", "private": "personal", "home": "personal", "own": "personal"}
THIS = r"(?:this|that|the|my|it)"
address = lambda id: C.pulse(id).get("account") or ""
used = lambda p: bool((d := C.pulse(p["id"])).get("ok") or d.get("account") or d.get("trouble") or d.get("file") or C.record(p["id"]))
def nm(p): a = address(p["id"]); return p["name"] + (f" ({a})" if a and a not in p["name"] else "")
def about(text="", every=False):
    """the connections his words mean: "this mailbox", "the calendar", "my agency gmail". One, or all of that kind with every=True"""
    t = re.sub(r"[^\w: -]", "", text.lower()).strip(); w = " ".join(x for x in t.split() if x not in ("this", "that", "the", "my", "account", "provider", "service", "connection", "it", "one", "last", "expired", "google" if "drive" in t or "calendar" in t else "")); last = store.meta("conn.last")
    if t in C.BY: L = [C.BY[t]]
    elif not w: L = [C.BY[last]] if last in C.BY else [p for p in C.TABLE if used(p) and (p["read"] or p.get("who"))]
    else:
        who = next((WHO[x] for x in w.split() if x in WHO), ""); k = PART.get(w) or next((PART[x] for x in w.split() if x in PART), "")
        if k: L = [p for p in C.TABLE if p.get("part") == k and (not who or p.get("who") == who)]; L = [p for p in L if used(p)] or L; mine = [p for p in L if p["id"] == last or p.get("who") == store.meta("space")]; L = L if every or len(mine) != 1 else mine
        else: L = [p for p in C.TABLE if any(set(w.split()) <= set(re.findall(r"\w+", x.lower())) for x in (p["name"], p["id"], address(p["id"])))]
    if not L: raise Refused(f"I know no connection called {text.strip() or 'that'}." if w else "No outside account is connected yet.", "bad_input")
    if len(L) > 1 and not every: raise Refused(f"Which one: {', '.join(map(nm, L[:5]))}?", "which", slot="what", choices=[{"id": p["id"], "kind": "connection", "title": nm(p)} for p in L[:6]])
    store.meta("conn.last", L[0]["id"]); return L if every else L[0]


# ------------------------------------------------------------------ who he is
def people():
    """every identity he has here: the two Google sides and the social accounts, each with the address that tells it apart"""
    out = []
    for who in ("personal", "agency"):
        P = [p for p in C.TABLE if p.get("who") == who and address(p["id"])]
        if P: out.append({"id": who, "name": next((x for p in P if (x := C.pulse(p["id"]).get("name"))), who), "address": address(P[0]["id"]), "in": [p["name"].split(" (")[0] for p in P], "who": who})
    return out + [{"id": a["id"], "name": a["handle"].lstrip("@"), "address": a["title"], "in": [a["platform"]], "who": "agency" if a["use"] != "personal" else "personal", "client": a["client"]} for a in store.find("account", scope="real", limit=200)]
def label(i): return f"{i['name']} ({i['address']}{', ' + i['who'] if i['who'] not in (i['name'], i['address']) else ''})"
@tool("identity_use", "Work as one of his accounts: the next drafts are from it", M, "write", {"who": T}, need=["who"], hear=[r"^(?:use|switch to|take|work (?:with|as)|be) (?:my |the )?(?P<who>.+?) identity$", r"^(?:which|what) (?P<who>identity|account) am i using$"])
def identity_use(ctx, who):
    L, w = people(), who.lower().strip(); now = store.meta("identity") or {}
    if w in ("identity", "account"): return {"say": f"You work as {now['label']}." if now else "You have not chosen one. " + (f"There is: {'; '.join(map(label, L))}." if L else "No account is connected yet."), "items": L}
    hit = [i for i in L if i["id"] == who] or [i for i in L if i["id"] == WHO.get(w)] or [i for i in L if all(x in f"{i['name']} {i['address']}".lower() for x in w.split())]
    if not hit: raise Refused(f"No {who} account is connected." + (f" There is: {'; '.join(map(label, L))}." if L else " Connect one first; nothing was changed."), "not_ready")
    if len(hit) > 1: raise Refused(f"{n_(len(hit), 'account')} fit \"{who}\": {'; or '.join(map(label, hit[:5]))}. Which one?", "which", slot="who", choices=[{"id": i["id"], "kind": "account", "title": label(i)} for i in hit[:6]])
    i = hit[0]; bad = next((t for p in C.TABLE if p.get("who") == i["id"] and (t := C.pulse(p["id"]).get("trouble"))), None); store.meta("identity", {"id": i["id"], "who": i["who"], "label": label(i), "address": i["address"]}); more = ""
    if i["id"] in ("personal", "agency"):
        if address(f"gmail:{i['id']}"): store.put("rule", {"about": "mailbox", "name": i["id"], "title": f"Drafts are written from {i['address']}"}, key="mailbox", by="owner"); more = " New mail drafts are from it."
        else: more = " It has no mailbox here, so mail drafts stay with the one they had."
    return {"say": f"You work as {label(i)} now: {names(i['in'])}.{more}" + (f" Careful: {bad['say']}" if bad else ""), "identity": i}


@tool("sender_set", "Choose the mailbox new drafts are from; drafts that exist stay as they are until he says so", "Planning", "write", {"box": T, "drafts": {"type": "boolean"}}, hear=[r"^(?:change|set|switch|choose) (?:the |my )?(?:default )?(?:sender|from address|sending account)(?: (?:to|for new drafts to) (?:my |the )?(?P<box>.+?)(?: account| mailbox)?)?$"])
def sender_set(ctx, box="", drafts=False):
    from .tools_mail import drafts as open_
    L = [p for p in C.TABLE if p.get("part") == "mail" and address(p["id"])]; now = A.sender(); hit = [p for p in L if box.lower() in (p["id"], p["who"], address(p["id"]).lower()) or WHO.get(box.lower()) == p["who"]]
    if not L: raise Refused("No mailbox is connected yet, so there is nobody to send from.", "not_ready")
    if box and not hit: raise Refused(f"{box} is not one of your mailboxes. There is: {' and '.join(address(p['id']) for p in L)}.", "bad_input")
    if not hit: raise Refused(f"Drafts are from {now.get('from') or 'the mailbox a conversation came to'} now. Which one from now on: {' or '.join(address(p['id']) for p in L)}?", "which", slot="box", choices=[{"id": p["id"], "kind": "connection", "title": f"{address(p['id'])} {p['who']}"} for p in L])
    p = hit[0]; at = address(p["id"]); store.put("rule", {"about": "mailbox", "name": p["who"], "title": f"Drafts are written from {at}"}, key="mailbox", by="owner"); D = [d for d in open_() if d.get("from") != at]; own = [d for d in D if not d.get("thread")]; tied = len(D) - len(own)
    if drafts: [store.put("draft", {"from": at, "box": p["who"]}, id=d["id"], by="owner") for d in own]; return {"say": f"{n_(len(own), 'draft')} changed to {at}." + (f" {n_(tied, 'answer')} stay{'s' if tied == 1 else ''} with the mailbox the conversation came to." if tied else ""), "from": at, "changed": [d["id"] for d in own]}
    ask = {"ask": {"tool": "sender_set", "args": {"box": p["id"]}, "yes": {"drafts": True}, "choices": []}, "yes": {"drafts": True}} if own else {}
    return {"say": f"New drafts are from {at} from now on." + (f" {n_(len(own), 'draft')} you have still {'says' if len(own) == 1 else 'say'} {own[0].get('from') or 'another mailbox'}: {names([d['title'] for d in own[:3]])}. I left {'it' if len(own) == 1 else 'them'} as {'it is' if len(own) == 1 else 'they are'}. Change {'it' if len(own) == 1 else 'them'} too?" if own else "") + (f" {n_(tied, 'answer')} in a conversation keep{'s' if tied == 1 else ''} the mailbox it came to." if tied else ""), "from": at, "old": [d["id"] for d in own], **ask}


@tool("space_use", "Switch between the personal and the agency workspace: search, mail and what is open follow", M, "write", {"who": {"type": "string", "enum": [*WHO, "both"]}}, hear=[r"^(?:switch|change|go|move) (?:back )?(?:in)?to (?:the |my )?(?P<who>personal|private|home|agency|work|business|company) (?:workspace|side|space|mode)$", r"^leave (?:the |my )?(?:personal |agency |work )?workspace$"])
def space_use(ctx, who="both"):
    w = WHO.get(who, "")
    if not w: store.meta("space", None); store.meta("search.only", None); return {"say": "Both sides are open again: I search and read mail everywhere.", "space": ""}
    is_agency = lambda r: bool(r["client"]) or r.get("room") == "agency" or r.get("box") == "agency" or r["kind"] in ("lead", "company", "deal", "inquiry", "campaign"); other = (lambda r: is_agency(r)) if w == "personal" else (lambda r: not is_agency(r) and r["kind"] in ("task", "thread", "project") and (r.get("room") or r.get("box") or "")not in ("", "agency"))
    t = context.talk(); away = [r for x in t["things"] if (r := context.record(x)) and other(r)]; ids = {r["id"] for r in away}; p = context.project()
    if away: context.keep(things=[x for x in t["things"] if x.get("id") not in ids], lists=[[x for x in L if x.get("id") not in ids] for L in t["lists"]])
    if p and other(p): store.meta("project_now", None); away.append(p)
    store.meta("space", w); store.meta("search.only", {"room": w, "say": f"{w} things"}); at = next((address(c["id"]) for c in C.TABLE if c.get("who") == w and address(c["id"])), "")
    return {"say": f"{w.capitalize()} workspace" + (f", as {at}" if at else "") + f". Search and mail show only {w} things now." + (f" I put away {names([missions.name(r) for r in list({r['id']: r for r in away}.values())[:3]])}, because {'that is' if len(ids | ({p['id']} if p and other(p) else set())) == 1 else 'those are'} {'agency work' if w == 'personal' else 'private'}." if away else "") + " Say leave the workspace to see both again.", "space": w, "account": at, "away": [missions.name(r) for r in away]}


# ------------------------------------------------------------------ what it can see, and why not
@tool("access_show", "Which folders and accounts JARVIS can see, and where that ends", M, "read", {}, hear=[r"^(?:which|what) (?:files|folders|data|accounts)(?: and (?:files|folders|accounts))? (?:can|do) you (?:see|read|open|access|reach)$", r"^what (?:do you have|have you got) access to$"])
def access_show(ctx):
    roots, out = tools_mac.roots(), []
    for r in roots:
        L = F.look(r) if r.is_dir() else []; share = {}
        for x in L:
            if s := F.shared(pathlib.Path(x["path"]), r): share.setdefault(str(s[0]), []).append(x["path"])
        out.append({"folder": str(r), "files": len(L), "shared": [{"folder": k, "files": len(v)} for k, v in share.items()], "links": sum(bool(x["link"]) for x in L), "here": r.is_dir()})
    acc = [p for p in C.TABLE if used(p) and not C.paused(p["id"]) and (p["read"] or p.get("who"))]; ro = "files" if (C.record("files")).get("readonly") else ""
    say = f"{n_(len(out), 'folder')} you approved: " + "; ".join(f"{pathlib.Path(x['folder']).name}, {n_(x['files'], 'file')}" + ("" if x["here"] else " (not there right now)") for x in out) + "." if out else "No folder is approved, so I see none of your files."
    say += "".join(f" {pathlib.Path(s['folder']).name} in {pathlib.Path(x['folder']).name} is shared: other people can open it, and {n_(s['files'], 'file')} inside inherit{'s' if s['files'] == 1 else ''} that." for x in out for s in x["shared"][:3]) + (f" {n_(sum(x['links'] for x in out), 'link')} to other places {'is' if sum(x['links'] for x in out) == 1 else 'are'} not followed." if any(x["links"] for x in out) else "")
    return {"say": say + (" Accounts: " + "; ".join(f"{nm(p)}: {p['may'][0].lower()}{p['may'][1:].split('. ')[0].rstrip('.')}" for p in acc[:8]) + "." if acc else " No outside account is connected.") + " Nothing outside of that: no hidden files, no keys, no other folder." + (" Files are read-only right now." if ro else ""), "folders": out, "accounts": [{"id": p["id"], "account": address(p["id"]), "may": p["may"]} for p in acc]}


def fix(p):
    """(what is missing, the one step that solves it, the tool that does it or None)"""
    id = p["id"]; s, why = C.state(id); t = C.pulse(id).get("trouble") or {}; go = ("google_open", {"who": p["who"]}) if p.get("who") else ("connection_check", {"connection": id}) if p["check"] else None
    if s == "disconnected": return "you turned it off", "turn it on again", ("connection_resume", {"connection": id})
    if C.pulse(id).get("hold"): return why, "sign in again with the right account", go
    if t.get("kind") == "limit": return t["say"], f"wait; I ask again at {C.clock_(t['until'])}" if t.get("until") else "say when I should try once more", None
    if s == "expired": return "its sign-in has ended", "sign in once more in the browser, about a minute", go
    if "not ticked" in why: return "this one part was not allowed at the sign-in", "sign in again and tick that box", go
    if "Turn on the" in why: return why, "press Enable on that page, then say test it again", None
    if s in ("needs sign-in", "available"): return "nobody has signed in yet", (p["step"] or why), go
    if s == "error": return t.get("say") or why, "try it again", go if not p.get("who") else ("connection_check", {"connection": id})
    return "", "", None
@tool("connection_why", "Why one account cannot be read, and the one step that solves it", M, "read", {"what": T}, hear=[rf"^why (?:can'?t|can not|cannot|don'?t|do) you (?:not )?(?:read|see|open|reach|access) (?P<what>{THIS} .+?)(?: anymore| any more)?$", r"^why (?:is|did) (?P<what>(?:my|the) (?:mail(?:box)?|inbox|calendar|drive|contacts|gmail))(?: \w+)? (?:not (?:working|connected|updating)|stop(?:ped)?(?: working)?)$"])
def connection_why(ctx, what=""):
    p = about(what); id = p["id"]; d = C.pulse(id); miss, step, go = fix(p); t = d.get("trouble") or {}; kept = t.get("kept") or 0
    if not miss: return {"say": f"I can read {nm(p)}: last read {C.ago(d.get('ok'))}. What I may do there: {p['may']}", "state": C.state(id)[0], "missing": ""}
    ok = bool(go); return {"say": f"I cannot read {nm(p)} because {miss[0].lower() + miss[1:] if not miss.startswith('Google') else miss}".rstrip(".") + "." + (f" It ended while I was reading: {n_(kept, 'item')} from before {'is' if kept == 1 else 'are'} kept, and I go on from the last safe place." if kept and t.get("kind") == "expired" else "") + (f" The last good read was {C.ago(d['ok'])}; what it brought is still here." if d.get("ok") else "") + f" The step: {step.rstrip('.')}." + (" Shall I start that?" if ok else ""), "state": C.state(id)[0], "missing": miss, "step": step, "kept": kept, **({"ask": {"tool": go[0], "args": go[1], "yes": {}, "choices": []}, "yes": {}} if ok else {})}


SAMPLE = lambda: {m for f in A.SAMPLES.iterdir() for m in re.findall(r"(?mi)^(?:UID|Message-ID):\s*(\S+)", f.read_text(errors="replace"))}
@tool("connection_test", "Read one harmless thing from an account and say how fresh it is", M, "write", {"what": T}, hear=[r"^(?:test|check|try) (?:the |my )?(?P<what>(?:\w+ )?(?:calendar|mail|e-?mail|mailbox|gmail|drive|contacts|reminders|notes))(?: connection| account| access)$", r"^(?:test|check) (?:the )?(?:connection|access) (?:to|of) (?:the |my )?(?P<what>calendar|mail|e-?mail|mailbox|contacts|reminders)$"])
def connection_test(ctx, what=""):
    out = []
    for p in about(what, every=True)[:4]:
        id = p["id"]
        try: C.sync(id) if p["read"] else C.check(id)
        except Refused as e: out.append({"id": id, "ok": False, "say": f"{nm(p)}: no. {e}"}); continue
        k = p.get("part"); L = [e for e in store.find("event", scope="real", limit=100000) if any(a.split("/")[0] == id for a in e.get("seen", {}))] if k == "calendar" else store.find("thread", scope="real", box=p["who"], limit=5000) if k == "mail" else [r for r in store.find({"drive": "file", "contacts": "contact", "reminders": "task", "notes": "note"}.get(k, "none"), scope="real", limit=5000) if r.get("via") == id or r["source"] == id]
        ids = {x for r in L for x in [r.get("uid"), *(r.get("ids") or [])] if x}
        if ids and ids <= SAMPLE(): C.pulse(id, trouble={"kind": "sample", "say": "It answered with the made-up sample data, not with your own.", "at": time.time()}, next=None); out.append({"id": id, "ok": False, "sample": True, "say": f"{nm(p)} answered, but with the made-up sample data, not with yours. I count it as not connected."}); continue
        new = max((max([s.get("updated") or 0 for s in r.get("seen", {}).values()] or [0]) if k == "calendar" else r["last"]["at"] if k == "mail" else r["at"] for r in L), default=0); one_ = max(L, key=lambda r: r["at"], default=None)
        out.append({"id": id, "ok": True, "at": time.time(), "newest": new, "items": len(L), "record": one_ and one_["id"], "say": f"{nm(p)} answers. Read just now: {n_(len(L), 'thing')} from it here" + (f", the newest changed {C.ago(new)}, for example \"{missions.name(one_)}\"" if L else "; it is empty") + "."})
    return {"say": " ".join(x["say"] for x in out), "tests": out, "ok": any(x["ok"] for x in out), **({} if any(x["ok"] for x in out) else {"kind": "failed"})}


# ------------------------------------------------------------------ renewing, reducing, ending
@tool("connection_renew", "Sign in again where a sign-in has ended", M, "write", {"what": T}, hear=[r"^(?:reconnect|renew|refresh|restore) (?P<what>(?:an?|the|my|this|every|all) (?:expired|broken|ended|lost) (?:services?|connections?|accounts?|sign-?ins?))$", r"^(?:sign me in|sign in) again$"])
def connection_renew(ctx, what=""):
    L = [p for p in C.TABLE if C.state(p["id"])[0] == "expired" or C.pulse(p["id"]).get("hold")]; W = sorted({p.get("who") or p["id"] for p in L})
    if not L: return {"say": "No sign-in has ended. " + ("Everything that was connected still answers." if any(used(p) for p in C.TABLE) else "Nothing is connected yet."), "open": []}
    if len(W) > 1: raise Refused(f"{n_(len(W), 'sign-in')} ended: {names([nm(p) for p in L[:4]])}. Which one first?", "which", slot="what", choices=[{"id": p["id"], "kind": "connection", "title": nm(p)} for p in L[:6]])
    p = L[0]; at = address(p["id"]); r = A.google_open(ctx, p["who"], [q["part"] for q in C.TABLE if q.get("who") == p["who"] and not C.paused(q["id"])]) if p.get("who") else {"say": f"{p['name']}: {p['step'] or 'open it once, then say test it again'}"}
    return {**r, "say": r["say"] + (f" It has to be {at}. If it is another one, I read nothing and tell you." if at and p.get("who") else ""), "who": p.get("who"), "expect": at, "names": [q["name"] for q in L]}
@tool("account_take", "Accept that a connection belongs to the new account he signed in with", M, "write", {}, hear=[r"^(?:use|take|keep|accept) (?:the )?(?:new|other) (?:google )?account(?: for it)?$"])
def account_take(ctx):
    L = [p for p in C.TABLE if C.pulse(p["id"]).get("hold")]
    if not L: raise Refused("No other account is waiting for your word.", "bad_input")
    was, new = address(L[0]["id"]), C.pulse(L[0]["id"])["hold"]; [C.pulse(p["id"], account=new, hold=None, since=None, next=time.time(), trouble=None) for p in L]
    return {"say": f"{names([p['name'] for p in L])} {'is' if len(L) == 1 else 'are'} {new} now. What came from {was} stays here with its date; projects that used it ask you before they use the new one.", "account": new, "was": was}


FILES_ = {t for t in ("files_move", "files_back", "asset_put", "names_tidy", "dates_add", "downloads_sort", "shots_file", "projects_archive", "meta_clean", "folder_link", "links_mend", "pack", "download", "download_resume", "doc_create", "copies_compare")}
DRAFTS = {"reply_write", "mail_answer", "mail_rewrite", "draft_edit", "mail_attach"}
def writes(name, args):
    """the connections a tool call would change something in, or write for"""
    if name in FILES_: return ["files"]
    r = store.get(str(args.get("thread") or args.get("draft") or "")) or {}
    if name in DRAFTS and r.get("box"): return [f"gmail:{r['box']}"]
    if name == "post_write": return [a["platform"] for x in args.get("accounts") or [] if isinstance(x, str) and (a := store.get(x))]
    return []
def guard(name, args, mission=None):
    for id in writes(name, args if isinstance(args, dict) else {}):
        if at := C.record(id).get("readonly"): raise Refused(f"{C.BY[id]['name']} is read-only since {C.clock_(at)}, so I changed nothing. Say: allow changes in {C.BY[id]['name'].split(' (')[0]} again.", "denied")
tools.GUARDS[:] = [g for g in tools.GUARDS if g.__name__ != "guard" or g.__module__ != __name__] + [guard]
@tool("access_reduce", "Make one account read-only, or allow changes there again", M, "write", {"what": T, "on": {"type": "boolean"}}, hear=[rf"^(?:use|set|make|give)(?: me| you| it)? (?:only )?read[- ]only (?:access )?(?:for|to|on|in) (?P<what>.+)$", r"^make (?P<what>(?:my|the|this) .+?) read[- ]only$"])
def access_reduce(ctx, what="", on=True):
    p = C.BY["files"] if re.search(r"\b(?:files?|folders?|disk|mac)\b", what, re.I) else about(what); id = p["id"]
    if on: C._set(id, {"readonly": time.time()}, "owner")
    else: C._set(id, {"readonly": None}, "owner"); return {"say": f"Changes in {nm(p)} are allowed again. Everything that asks for your yes still asks."}
    gone = []
    for a in store.find("approval", limit=500, spent=None):
        if a["status"] in ("yes", "waiting") and id in writes(a["tool"], a["args"]): store.put("approval", {"status": "no" if a["status"] == "waiting" else "void", "why": f"{p['name']} is read-only now", "spent": time.time()}, id=a["id"], by="owner"); gone.append(a)
    mine = p["may"].lower().startswith("read") and id != "files"; return {"say": f"{nm(p)} is read-only now: I look, I change nothing" + (", and I write no drafts for it" if p.get("part") == "mail" or p.get("social") else "") + "." + (" The sign-in itself never allowed more than reading." if mine and p.get("who") else "") + (f" {n_(len(gone), 'change')} you had already said yes to or that waited for you {'is' if len(gone) == 1 else 'are'} cancelled: {names([a['say'] for a in gone[:3]])}." if gone else ""), "connection": id, "cancelled": [a["id"] for a in gone]}
@tool("access_widen", "Allow changes in an account again", M, "write", {"what": T}, need=["what"], hear=[r"^allow (?:changes|writing)(?: again)? (?:in|for|to) (?P<what>.+?)(?: again)?$"])
def access_widen(ctx, what): return access_reduce(ctx, what, on=False)


@tool("connection_remove", "End one connection: what depends on it stops, what it brought stays", M, "write", {"what": T, "sure": {"type": "boolean"}}, hear=[r"^(?:remove|delete|take|disconnect|unlink) (?P<what>.+?) (?:from|out of) (?:olympus|jarvis|here)$", rf"^disconnect (?P<what>{THIS} (?:provider|account|service|mailbox))$"])
def connection_remove(ctx, what="", sure=False):
    p = about(what); id = p["id"]; run = id in C._busy; kept = C.kept(id); J = [s for s in store.find("schedule", on=True, limit=300) if any(id == v for x in s["steps"] for v in (x.get("args") or {}).values())]; at = address(id)
    r = A.connection_stop(ctx, id); [store.put("schedule", {"on": False, "why": f"{p['name']} was removed"}, id=s["id"], by="owner") for s in J]; same = [q for q in C.TABLE if p.get("who") and q.get("who") == p["who"] and q["id"] != id and address(q["id"]) and not C.paused(q["id"])]
    return {**r, "say": f"{p['name']}{f' ({at})' if at else ''} is off and reads nothing any more." + (" It was being read just now; that stops at the next page, and what was read so far is whole." if run else "") + (f" {n_(len(J), 'job')} that needed it {'is' if len(J) == 1 else 'are'} off: {names([s['title'] for s in J[:3]])}." if J else "") + (f" {n_(kept, 'record')} it brought stay{'s' if kept == 1 else ''} on this computer with {'its' if kept == 1 else 'their'} date, out of search until you connect it again." if kept else " It had brought nothing.") + (f" Still connected on the same sign-in: {names([q['name'] for q in same])}." if same else "") + r["say"].split("with its date.", 1)[-1], "kept": kept, "stopped": [s["id"] for s in J], "running": run}


# ------------------------------------------------------------------ going on, limits, offline
@tool("refresh_continue", "Go on reading an account from the last confirmed place", M, "write", {"what": T}, hear=[r"^(?:continue|resume|go on with|finish) (?:the |my )?(?:last |interrupted )?(?P<what>(?:google )?(?:drive|calendar|mail|gmail|contacts|inbox)) (?:refresh|sync|import|reading|update)$"])
def refresh_continue(ctx, what="drive"):
    p = about(what); d = C.pulse(p["id"]); was, had = d.get("read"), bool(d.get("since")); C.sync(p["id"]); d = C.pulse(p["id"]); r = d["runs"][-1]
    return {"say": f"{nm(p)}: " + (d["note"] + f" {n_(r['n'], 'thing')} new or changed." if d.get("note") else f"went on from {C.clock_(was)}, {n_(r['n'], 'thing')} new or changed since." if had and was else f"read from the start, {n_(r['n'], 'thing')}."), "new": r["n"], "restarted": bool(d.get("note")), "from": was}


@tool("import_why", "Why a reading of an account stopped: the provider's own reason and the next try", M, "read", {"what": T}, hear=[r"^why (?:did|has|have) (?:the |my )?(?:last )?(?P<what>.*?) ?(?:import|sync|refresh|reading) (?:stop|stopped|fail|failed|end|ended)$", r"^why is (?:the |my )?(?P<what>.*?) ?(?:import|sync|refresh) (?:stuck|not (?:going on|running|working))$"])
def import_why(ctx, what=""):
    L = about(what, every=True) if what else [p for p in C.TABLE if C.pulse(p["id"]).get("trouble")]; L = sorted((p for p in L if C.pulse(p["id"]).get("trouble")), key=lambda p: -C.pulse(p["id"])["trouble"]["at"])
    if not L: x = max((p for p in C.TABLE if C.pulse(p["id"]).get("runs")), key=lambda p: C.pulse(p["id"])["runs"][-1]["at"], default=None); return {"say": "No reading stopped." + (f" The last one was {x['name']}, {C.ago(C.pulse(x['id'])['runs'][-1]['at'])}: {C.pulse(x['id'])['runs'][-1]['say']}" if x else " Nothing was read yet."), "stopped": False}
    p = L[0]; d = C.pulse(p["id"]); t = d["trouble"]; lim = C.limit(p); also = [q["name"] for q in C.TABLE if q["id"] != p["id"] and lim and p.get("sign") and q.get("sign") == p["sign"] and used(q)]; got = t.get("kept") or d.get("got") or 0; nxt = lim.get("until") or d.get("next")
    return {"say": f"{nm(p)} stopped {C.ago(t['at'])}. {t['say']}".rstrip(".") + "." + (f" {n_(got, 'thing')} read before that {'is' if got == 1 else 'are'} kept." if got else "") + (f" The next try is at {C.clock_(nxt)}, by itself." if nxt else f" It does not start again by itself: {fix(p)[1]}.") + (f" The limit is for the whole sign-in, so {names(also)} wait{'s' if len(also) == 1 else ''} too, whoever of us asks." if also else " JARVIS, FRIDAY and EDITH share this limit." if lim else ""), "stopped": True, "connection": p["id"], "next": nxt, "limit": lim.get("say", "")}


@tool("offline_on", "Work only with what is already on this computer: no account and no page is asked", M, "write", {}, hear=[r"^work (?:only )?with (?:what is|what's|the things) already (?:cached|here|saved|on (?:this|the) (?:computer|mac))$", r"^(?:go|work|stay) offline$"])
def offline_on(ctx):
    store.meta("offline", time.time()); rows, no = [], []
    for p in C.TABLE:
        k = C.kept(p["id"])
        if not k: continue
        dead = C.paused(p["id"]) or (C.pulse(p["id"]).get("trouble") or {}).get("kind") == "expired"; d = C.pulse(p["id"]); at = d.get("read") or d.get("ok") or (d.get("file") or {}).get("at"); (no if dead else rows).append({"id": p["id"], "name": nm(p), "items": k, "at": at})
    f = store.find("file", limit=20000, indexed=True) if tools_mac.roots() else []
    return {"say": "Offline: I use only what is here. " + ("; ".join(f"{x['name']}, {n_(x['items'], 'thing')}, as of {C.clock_(x['at']) if x['at'] else 'an unknown day'}" for x in rows) + ". " if rows else "No account has left anything here. ") + (f"{n_(len(f), 'file')} from your folders. " if f else "") + (f"Left out, because the access ended: {names([f'''{x['name']} ({n_(x['items'], 'thing')})''' for x in no])}. " if no else "") + "Off until you say go online: reading accounts, web pages, downloads. Drafts, tasks, notes and files work.", "sources": rows, "left_out": no}
@tool("offline_off", "Go online again", M, "write", {}, hear=[r"^(?:go|be|come|we are|i am|we're|i'm) (?:back )?online(?: again)?$", r"^(?:the |my )?(?:internet|wi-?fi|network|connection) is (?:back|working)(?: on| again)?$"])
def offline_off(ctx):
    was = store.meta("offline"); store.meta("offline", None); L = [p for p in C.TABLE if used(p) and p["read"] and not C.paused(p["id"]) and C.pulse(p["id"]).get("ok")]; [C.pulse(p["id"], next=time.time()) for p in L if (C.pulse(p["id"]).get("trouble") or {}).get("kind") not in ("expired", "limit")]
    from . import tools_offline; x = tools_offline.again(ctx, was)
    return {**x, "say": ("Online again." + (f" I read {n_(len(L), 'account')} in the next minute." if L else "") if was else "You were online.") + (" " + x["say"].strip() if x["say"] else "")}


# ------------------------------------------------------------------ which account belongs to what
def evidence(p):
    """the accounts a project really used, by what is linked to it: {id: how many things}"""
    n = {}; rows = {r["id"]: r for r in [*store.linked(p["id"]), *(store.find(None, client=p["client"], scope="real", limit=5000) if p["client"] else [])]}.values()
    for r in rows:
        for id in ([f"gmail:{r['box']}"] if r["kind"] == "thread" else [k.split("/")[0] for k in r.get("seen", {}) if not k.startswith("file/")] if r["kind"] == "event" else [r["via"]] if r.get("via") else [r["id"]] if r["kind"] == "account" else []):
            if id in C.BY or r["kind"] == "account": n[id] = n.get(id, 0) + 1
    return n
def owner_of(id): r = store.get(id) if id not in C.BY else None; return (r["title"], r["handle"]) if r else (C.BY[id]["name"], address(id))
@tool("project_accounts", "Which accounts a project uses, and whether they still belong to the same person", M, "write", {"project": T, "take": {"type": "boolean"}}, hear=[r"^(?:which|what) (?:account|accounts|service|services|mailbox)s? (?:owns?|does|do|belongs? to|uses?|is used by|are used by) (?P<project>.+?)(?: use| have)?$"])
def project_accounts(ctx, project="this project", take=False):
    p = one("project", project); was = {s["id"]: s for s in p.get("services") or []}; now = evidence(p); ids = list(dict.fromkeys([*was, *now])); moved = [(i, was[i]["account"], owner_of(i)[1]) for i in ids if i in was and was[i]["account"] and owner_of(i)[1] and owner_of(i)[1] != was[i]["account"]]
    rows = [{"id": i, "account": was[i]["account"] if i in was and not take and any(i == m[0] for m in moved) else owner_of(i)[1], "since": was[i]["since"] if i in was and not take else time.time()} for i in ids]; store.put("project", {"services": rows}, id=p["id"], by=ctx["agent"]); g = p.get("folder")
    if take and moved: return {"say": f"{p['title']} uses {names([f'{owner_of(i)[0]} as {b}' for i, _, b in moved])} from now on.", "services": rows, "items": [p]}
    say = f"{p['title']}: " + ("; ".join(f"{owner_of(i)[0]}" + (f" as {was[i]['account'] if any(i == m[0] for m in moved) else owner_of(i)[1]}" if owner_of(i)[1] and owner_of(i)[1] not in owner_of(i)[0] else "") + (f", {n_(now[i], 'thing')}" if i in now else "") for i in ids) if ids else "no outside account is tied to it yet") + (f"; files in {pathlib.Path(g).name} on this computer" if g else "") + "."
    ask = {"ask": {"tool": "project_accounts", "args": {"project": p["id"]}, "yes": {"take": True}, "choices": []}, "yes": {"take": True}} if moved else {}
    return {"say": say + "".join(f" Careful: {owner_of(i)[0]} was {a} when we tied it to this project and is {b} now. I keep the two apart." for i, a, b in moved) + (" Use the new one for this project?" if moved else ""), "services": rows, "moved": [{"id": i, "was": a, "now": b} for i, a, b in moved], "items": [p], **ask}


def owners(r):
    """every client a file belongs to: its own, and those of the projects it hangs on"""
    return {c for c in (r["client"], *(p["client"] for p in store.linked(r["id"], kind="project"))) if c}
def company(c): x = next(iter(store.find("contact", client=c, limit=1)), {}); return x.get("company") or x.get("name") or c
@tool("client_files", "Show and search only one client's files", M, "write", {"what": T}, hear=[r"^(?:open|show|see|use|load)(?: me)? only (?P<what>(?:this|that|the|my) client|[A-Z][\w &.-]+?)(?:'s|s')? (?:files|things|documents|material)$"])
def client_files(ctx, what="this client"):
    p = context.project() if re.match(r"(?:this|that|the|my) client$", what, re.I) else None; c = p["client"] if p and p["client"] else one("contact", what, "what")["client"]
    if not c: raise Refused("Which client?", "which", slot="what", want="name")
    S.index(True); L = [r for r in store.find("file", scope="real", limit=20000) if not S.hidden(r) and r.get("status") != "ready"]; own = [r for r in L if c in owners(r) or not owners(r) and any(q["client"] == c and q.get("folder") and str(r.get("path") or "").startswith(q["folder"] + "/") for q in F.projects())]; both = [r for r in own if len(owners(r)) > 1]; store.meta("search.only", {"client": c, "say": f"{company(c)}"})
    return {"say": f"Only {company(c)} from now on: {n_(len(own), 'file')}" + (f", {names([r['title'] for r in own[:4]])}" + (" and more" if len(own) > 4 else "") if own else "") + "." + (f" {names([r['title'] for r in both[:3]])} also belong{'s' if len(both) == 1 else ''} to {names(sorted({company(x) for r in both for x in owners(r) - {c}}))}: you see {'it' if len(both) == 1 else 'them'}, but I put {'it' if len(both) == 1 else 'them'} in no parcel unless you approved {'it' if len(both) == 1 else 'them'} for this project." if both else "") + " Search is limited too; say search everything again to end it.", "items": own, "shared": [r["id"] for r in both], "client": c}


@tool("client_finish", "A client is finished: end what still runs for them and list what is kept", AG, "write", {"client": T}, hear=[r"^(?P<client>(?:this|that|the|my) client|client [\w &.-]+?) is (?:finished|done|over|completed)$", r"^(?:we are|i am|i'm|we're) (?:done|finished) with (?:client )?(?P<client>(?:this|that|the) client|[A-Z][\w &.-]+)$"])
def client_finish(ctx, client="this client"):
    p = context.project(); c = p["client"] if p and p["client"] and re.match(r"(?:this|that|the|my) client$", client, re.I) else one("contact", re.sub(r"^client ", "", client), "client")["client"]; P = [x for x in F.projects() if x["client"] == c]; ids = {x["id"] for x in P}; off = []
    for k in ("folderwatch", "watch", "lookout", "saved_search", "schedule"):
        for w in store.find(k, limit=1000):
            if w.get("on") is False or not (w["client"] == c or w.get("project") in ids or ids & set(w.get("for") or []) or k == "schedule" and any(i in json.dumps(w["steps"]) for i in ids)): continue
            if k == "lookout" and set(w.get("for") or []) - ids: store.put(k, {"for": [i for i in w["for"] if i not in ids]}, id=w["id"], by="owner"); continue
            store.put(k, {"on": False, "why": f"{company(c)} is finished"}, id=w["id"], by="owner"); off.append(w)
    acc = {i for x in P for i in evidence(x)}; still = {}
    for q in F.projects():
        if q["client"] and q["client"] != c and q["status"] == "active":
            for i in evidence(q): still.setdefault(i, set()).add(company(q["client"]))
    mine, both = [i for i in acc if i not in still and (i not in C.BY or i not in ("gmail:personal", "gmail:agency") and not C.BY[i].get("who") and not C.BY[i].get("sign"))], [i for i in acc if i in still]
    R_ = [r for r in store.find(None, client=c, scope="real", limit=20000) if r["kind"] not in ("chat", "approval", "review", "folderwatch", "watch", "lookout", "schedule", "saved_search")]; keep = [r for r in R_ if r["kind"] in ("invoice", "payment", "contract", "agreement", "bill", "expense") or r["kind"] in ("doc", "draft", "file") and re.search(r"contract|invoice|agreement", missions.name(r), re.I)]; todo = [r for r in R_ if r["kind"] == "task" and r.get("status") == "open"]; k = {}
    for r in R_: k[r["kind"]] = k.get(r["kind"], 0) + 1
    v = store.put("review", {"title": f"What to keep from {company(c)}", "type": "retention", "keep": [r["id"] for r in keep], "rest": [r["id"] for r in R_ if r not in keep], "accounts": sorted(acc), "status": "open"}, key=f"retention:{c}", client=c, by=ctx["agent"]); t = store.put("task", {"title": f"Decide what to keep from {company(c)}", "status": "open", "due": "", "why": f"{len(R_)} records, nothing is deleted", "room": "agency"}, key=f"retention:{c}", client=c, by=ctx["agent"]); store.link(t["id"], v["id"], "about"); [store.put("project", {"status": "done"}, id=x["id"], by="owner") for x in P if x["status"] == "active"]
    return {"say": f"{company(c)} is finished. " + (f"{n_(len(off), 'watch', 'watches')} ended: {names([w['title'] for w in off[:3]])}. " if off else "Nothing was running for them. ") + (f"{names([owner_of(i)[0] for i in both])} stay{'s' if len(both) == 1 else ''} connected, because {names(sorted({x for i in both for x in still[i]}))} still use{'s' if len({x for i in both for x in still[i]}) == 1 else ''} {'it' if len(both) == 1 else 'them'}. " if both else "") + (f"Only they used {names([owner_of(i)[0] for i in mine])}; say remove it from Olympus if you want that gone too. " if mine else "") + (f"{n_(len(todo), 'task')} {'is' if len(todo) == 1 else 'are'} still open: {names([r['title'] for r in todo[:3]])}. " if todo else "") + f"{n_(len(R_), 'record')} stay" + (f", {n_(len(keep), 'paper')} of them for the tax office" if keep else "") + ". What to keep is a task for you; I delete nothing.", "ended": [w["id"] for w in off], "shared": both, "only": mine, "review": v, "items": [*P, t]}


# ------------------------------------------------------------------ Google Drive: folders and who may see a file
def drive(): return [r for r in store.find("file", scope="real", limit=100000) if str(r.get("via")).startswith("drive:") and not S.hidden(r)]
def place(r, L):
    """where a Drive thing lies: "Clients / Garden", from the folders Google named"""
    by, out, up = {x["ref"]: x for x in L}, [], r.get("up")
    while up and (x := by.get(f"{r['via']}|drive:{up}")) and len(out) < 12: out.insert(0, x["title"]); up = x.get("up")
    return " / ".join(out) or "the top of the Drive"
@tool("drive_folder", "Find the Google Drive folder of a project; once approved it is found by its number, not its name", M, "write", {"project": T, "take": T}, hear=[r"^(?:find|show|open|where is) (?:me )?(?:the |my |our )?(?:approved |right |shared |client |project )*(?:google )?drive folder(?: (?:for|of) (?:the |my )?(?P<project>.+?)(?: project)?)?$"])
def drive_folder(ctx, project="", take=""):
    L = drive(); D = [r for r in L if r.get("type") == "folder"]; p = one("project", project, "project") if project else context.project()
    if not L: raise Refused("I have not read a Google Drive yet, so I know no folder there.", "not_ready")
    if not p: raise Refused("The folder of which project?", "which", slot="project", choices=[{"id": x["id"], "kind": "project", "title": x["title"]} for x in F.projects()[:6]])
    tell = lambda r: f"{r['title']}, in {place(r, L)} ({r['via'].split(':')[1]} Drive{', of ' + r['owner'] if r.get('owner') else ''})"; have = next((r for r in store.find("file", scope="real", limit=100000, gone=True) if r.get("ref") == (p.get("drive") or {}).get("ref")), None) if p.get("drive") else None
    if have and have["gone"] and not take: raise Refused(f"The approved folder {p['drive']['title']} is gone from the Drive. Say which one now.", "failed")
    if have and not take: return {"say": f"{tell(have)}." + (f" It was called {p['drive']['title']} when you approved it; it is the same folder." if have["title"] != p["drive"]["title"] else " It is the one you approved."), "folder": have, "ref": have["ref"], "link": have.get("link", ""), "place": place(have, L), "items": [have]}
    if take: r = store.get(take); store.put("project", {"drive": {"ref": r["ref"], "title": r["title"], "at": time.time()}}, id=p["id"], by="owner"); store.link(p["id"], r["id"], "drive"); return {"say": f"{tell(r)} is the folder of {p['title']} now. I keep its number, so a new name or place does not lose it.", "folder": r, "ref": r["ref"], "place": place(r, L), "items": [r]}
    W = {w for v in (p["title"], p.get("alias") or "", company(p["client"]) if p["client"] else "") for w in context.words(v) if len(w) > 3 and w not in ("site", "website", "page")}; C_ = [r for r in D if any(w in r["title"].lower() for w in W)]
    if not C_: raise Refused(f"No Drive folder has {p['title']} in its name. {n_(len(D), 'folder')} I know: {names([r['title'] for r in D[:5]])}.", "bad_input")
    if len(C_) > 1: raise Refused(f"{n_(len(C_), 'folder')} fit, and none is approved yet: {'; '.join(map(tell, C_[:4]))}. Which one?", "which", slot="take", choices=[{"id": r["id"], "kind": "file", "title": tell(r)} for r in C_[:6]], args={"project": p["id"]})
    return {"say": f"I found {tell(C_[0])}. It is not approved for {p['title']} yet. Is it the right one?", "folder": C_[0], "place": place(C_[0], L), "ref": C_[0]["ref"], "items": [C_[0]], "ask": {"tool": "drive_folder", "args": {"project": p["id"]}, "yes": {"take": C_[0]["id"]}, "choices": []}, "yes": {"take": C_[0]["id"]}}


@tool("who_can", "Who can open a file, as its provider shows it, and what the provider hides", M, "read", {"what": T}, hear=[r"^who (?:can|could|may|is able to) (?:access|open|see|read|edit|change|view) (?P<what>.+)$", r"^who (?:has access to|is) (?P<what>(?:this|that|the|my) .+?)(?<!\bof .)(?: shared with)$"])
def who_can(ctx, what=""):
    w = re.sub(r"\b(?:document|doc|file|sheet)\b", " ", what).strip(); r = one("file", w, "what") if w and not context.THAT.match(w) else F.one_file(what)
    if str(r.get("via")).startswith("drive:"):
        me = r["via"]
        if C.paused(me): raise Refused("That Drive is disconnected.", "stopped")
        try: L = google.sharing(me.split(":")[1], r["ref"].split("drive:")[-1])
        except Refused as e:
            if e.kind != "denied": raise
            return {"say": f"{r['title']}: {e}" + (f" It belongs to {r['owner']}, who can tell you." if r.get("owner") else "") + (" Google does mark it as shared." if r.get("shared") else ""), "people": [], "complete": False, "source": "Google Drive", "items": [r]}
        hid = r.get("shared") and len(L) < 2; open_ = [x for x in L if x["who"] == "anybody with the link"]
        return {"say": f"{r['title']}: " + "; ".join(f"{x['who']} {x['role']}{', ' + x['by'] if x['by'] else ''}" for x in L[:8]) + (f"; and {len(L) - 8} more" if len(L) > 8 else "") + "." + (" Careful: the link alone is enough to open it." if open_ else "") + (" Google marks it as shared but names nobody else to me: somebody may have it through a folder above, and Google does not show me who." if hid else "") + f" Asked Google just now, as {address(me) or me}.", "people": L, "complete": not hid, "source": "Google Drive", "items": [r]}
    p, _ = F.living(r); root = next((x for x in tools_mac.roots() if p.is_relative_to(x)), p.parent); s = F.shared(p, root); mode = p.stat().st_mode
    return {"say": f"{p.name} is on this computer: you" + (", and every other user of it" if mode & 0o004 else "") + "." + (f" {s[0].name} is {s[1]}, so whoever shares that folder can open it too; who they are, only the sharing window in the Finder shows." if s else " It lies in no shared folder.") + " I read that from the disk just now.", "people": ["you"], "complete": not s, "source": "this computer", "items": [r]}


# ------------------------------------------------------------------ setting up and trying
def bare(u):
    """an address without what may be private in it: no name, no password, no parameters"""
    p = urllib.parse.urlsplit(u); return urllib.parse.urlunsplit((p.scheme, p.hostname or "", p.path, "", "")) if p.scheme in ("http", "https") else u
def plain(s): return store.clean(re.sub(r"https?://\S+", lambda m: bare(m[0].rstrip(".,)")) + m[0][len(m[0].rstrip(".,)")):], str(s)))
@tool("setup_list", "Make a checklist of the sign-ins and permissions that are still missing, without any key in it", M, "write", {}, hear=[r"^(?:make|create|write|give me|show)(?: me)? (?:a |the |my )?(?:set-?up|connection|sign-?in) (?:checklist|check list|list)$", r"^what (?:is|do i) still (?:missing|have|need) to (?:set up|connect)$"])
def setup_list(ctx):
    L = C.to_do(); social = [a for a in store.find("account", scope="real", limit=100) if a.get("url")]; rows = [{"title": plain(x["title"]), "do": plain(x["do"]), "opens": x["opens"]} for x in L]
    if not rows: return {"say": "Nothing is missing: every connection you use has answered.", "rows": []}
    text = "\n".join(f"[ ] {x['title']}\n    {x['do']}\n    Opens: {', '.join(x['opens'])}" for x in rows) + ("\n\nAccounts listed here: " + "; ".join(f"{a['title']} {bare(a['url'])}" for a in social) if social else "") + "\n"
    r = store.put("note", {"title": "Setup checklist", "text": text, "rows": rows}, key="setup checklist", by=ctx["agent"]); return {"say": f"{n_(len(rows), 'step')}, the one that opens the most first: " + "; ".join(f"{i}. {x['title']} ({n_(len(x['opens']), 'service')})" for i, x in enumerate(rows[:5], 1)) + (f"; and {len(rows) - 5} more" if len(rows) > 5 else "") + ". The exact steps are in the note Setup checklist, without any key or password.", "rows": rows, "text": text, "record": r}


@tool("integration_test", "Try the whole import with made-up data, far away from the real accounts", M, "write", {"with_": T}, hear=[r"^(?:run|start|do) (?:the |an? )?integration tests?(?: (?:with|on|against) (?:the |my )?(?P<with_>.+))?$"])
def integration_test(ctx, with_=""):
    live = next((p for p in C.TABLE if used(p) and p.get("who") and address(p["id"])), None); asked = with_ and "sample" not in with_.lower(); count = lambda: {k: len(store.find(k, scope="real", limit=100000)) for k in ("event", "thread", "contact", "payment", "task", "lead", "file")}
    if asked and not C.record(about(with_)["id"]).get("test"): raise Refused(f"{nm(about(with_))} is a real account, so I run no test there. Say run the integration test, and I use the made-up samples.", "denied")
    a = count(); r = A.samples_try(ctx); b = count(); made = {k: len(store.find(k, scope="sample", limit=100000)) for k in ("event", "thread", "contact", "payment")}; ok = a == b and r["second"] == 0
    return {"say": ("The test passed. " if ok else "The test failed. ") + f"I used the made-up sample files: {names([n_(v, {'event': 'appointment', 'thread': 'conversation'}.get(k, k)) for k, v in made.items() if v])}, all marked as sample. Read twice, nothing doubled; your own records did not change." + (f" Your default account {address(live['id'])} is real, so the test did not touch it." if live else ""), "passed": ok, "scope": "sample", "made": made, "real": b, "ok": ok, **({} if ok else {"kind": "failed"})}
