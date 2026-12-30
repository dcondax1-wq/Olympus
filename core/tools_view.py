"""What the JARVIS screen shows beside a mission: what a command would touch before it is sent, the commands before it, a mission again, a private try from any step (nothing real happens in it),
what changed since last time, two records or two page versions side by side, and the estimator behind "can we deliver this by Friday and still make money?". docs/os/CONTRACT.md, "Views"."""
import copy, datetime as dt, hashlib, json, pathlib, re, time
from . import context, missions, plans, store, tools, tools_mac, when as clock
from .mac import hands
from .tools import Refused, tool

ME, AG, PROJ = "Missions and memory", "Agency", "Projects and coding"; T, N, O = {"type": "string"}, {"type": "number", "minimum": 0, "maximum": 1000000}, {"type": "object"}
n_ = lambda n, one, more="": f"{n} {one if n == 1 else more or one + 's'}"
nice_day = lambda d: store.nice(d, "%a %b %d")
def words(s): return re.findall(r"[a-z0-9][a-z0-9&'-]*", str(s).lower())


# ------------------------------------------------------------------ what a command would touch
DULL = set("a about after all an and any are at be before by can check do does for from get go have her his how i in is it its jarvis edith friday last make me mail mails email call calls meeting meetings task tasks file files my new next of on open or our please project ready show send some that the their them then there this to today tomorrow up we what when where which who will with write you your add ask but clean create draft first just keep let like more now off out over prepare remind say see set start stop take tell these turn focus session minute minutes hour hours us was were week month yes".split())
def near_day(x):
    """"today, 6:07 AM", "tomorrow", "Fri Jan 02": short enough for a line under a name"""
    x = str(x or "")
    if not x: return ""
    d = dt.datetime.fromisoformat(x); n = (d.date() - dt.date.today()).days; day = {0: "today", 1: "tomorrow", -1: "yesterday"}.get(n, nice_day(d)); late = d.hour == 23 and d.minute == 59
    return day if len(x) <= 10 or late else f"{day}, {d.hour % 12 or 12}:{d:%M %p}"


@tool("command_preview", "Show what a command would do and what it is about, before it is sent", ME, params={"text": {"type": "string", "maxLength": 4000}}, need=["text"])
def command_preview(ctx, text):
    t = tools.POLITE.sub("", " ".join(text.split())); hit = tools.match(t); W = {w.removesuffix("'s") for w in words(t)} - DULL; W = {w for w in W if len(w) > 2}; G = {}
    if W:
        old = lambda r: (r.get("status") or "") in ("done", "cancelled", "archived", "closed"); score = lambda s: sum(w in s for w in W)
        P = [(score(set(words(f"{c.get('name')} {c.get('company') or ''}"))), c) for c in store.find("contact", scope="real", limit=3000)]; top = max((s for s, _ in P), default=0); P = [c for s, c in P if s == top and s]; firm = {c["client"] for c in P if c["client"]} if len(P) == 1 else set()
        J = [p for p in store.find("project", scope="real", limit=500) if not old(p) and (score(set(words(f"{p['title']} {p.get('alias') or ''}"))) or p["client"] and p["client"] in firm)]; firm |= {p["client"] for p in J if p["client"]}
        near = lambda r, s: bool(score(set(words(s)))) if not firm else (r["client"] in firm if r["client"] else bool(score(set(words(s)))))
        soon = [e for e in store.find("event", scope="real", limit=2000) if e.get("start") and str(e["start"])[:10] >= str(dt.date.today()) and e.get("status") != "cancelled" and near(e, f"{e['title']} {' '.join(e.get('with') or [])}")]; soon.sort(key=lambda e: str(e["start"]))
        F = []
        for p in J[:2]:
            if p.get("folder") and pathlib.Path(p["folder"]).is_dir(): F += sorted((f for f in pathlib.Path(p["folder"]).iterdir() if f.is_file() and not f.name.startswith(".")), key=lambda f: (-score(set(words(f.stem))), -f.stat().st_mtime))
        G = {"people": [{"id": c["id"], "title": c["name"], "more": c.get("company") or ""} for c in P[:3]], "projects": [{"id": p["id"], "title": p["title"], "more": ""} for p in J[:2]],
             "meetings": [{"id": e["id"], "title": e["title"], "more": near_day(e["start"])} for e in soon[:2]],
             "tasks": [{"id": t["id"], "title": t["title"], "more": near_day(t.get("due"))} for t in store.find("task", scope="real", limit=2000) if not old(t) and near(t, f"{t['title']} {t.get('why') or ''}")][:3], "files": [{"path": str(f), "title": f.name, "more": ""} for f in F[:3]]}
    d = tools.TOOLS.get(hit[0]) if hit else None; n = sum(map(len, G.values()))
    return {"say": d["say"] if d else f"{n_(n, 'match', 'matches')}.", "does": {"tool": d["name"], "say": d["say"], "level": d["level"], "args": hit[1]} if d else None, "about": {k: v for k, v in G.items() if v}, "words": sorted(W), "which": len(G.get("people") or []) > 1}


@tool("command_history", "Show your last commands, with what came out", ME, params={"count": {"type": "integer", "minimum": 1, "maximum": 100}}, hear=[r"^(?:show|list|open)(?: me)? (?:my |the )?(?:(?:last|recent|earlier|past) )?(?:commands?|command history)$", r"^what did i (?:ask|say)(?: you)?(?: (?:today|before|last|earlier))?$"])
def command_history(ctx, count=30):
    L = []
    for c in store.find("chat", limit=count): p, m = store.get(c.get("project") or ""), store.get(c.get("mission") or ""); L.append({"text": c["text"], "agent": c["agent"], "at": c["made"], "say": (m.get("answer") if m else "") or c["say"], "ok": c.get("ok") is not False, "mission": m and {"id": m["id"], "title": m["title"], "status": m["status"]}, "project": p and p["title"], "about": [missions.name(r) for i in (c.get("things") or [])[:3] if (r := store.get(i if isinstance(i, str) else i.get("id") or ""))]})
    return {"say": f"Your last {n_(len(L), 'command')}. Nothing runs again until you send it." if L else "You have not asked anything yet.", "commands": L}


# ------------------------------------------------------------------ a mission again, and a private try
@tool("mission_repeat", "Do a mission again from the start, as a new one", ME, "write", {"mission": T}, need=["mission"])
def mission_repeat(ctx, mission):
    m = plans.get(mission); S, lost = plans.fresh(m["steps"])
    if not S: raise Refused("Nothing of that mission can run again.", "bad_input")
    n = missions.start(m["title"], S, m["agent"], goal=m["goal"], source="said", client=m["client"]); return {"say": f"{m['title']}: started again." + (f" Left out, because the file is gone: {', '.join(x['say'] for x in lost)}." if lost else ""), "mission": n["id"]}


DRY = re.compile(r"^(?:site_(?:edit|move|back|picture)|draft_edit|task_\w+|remember|fact_moved|facts_change|change_decide|record_edit|project_(?:note|add|save)|event_plan|event_moved|call_(?:save|correct)|mail_(?:rewrite|write|from)|reply_write|changes_rule|post_write|contact_merge|lead_stage|focus_start|schedule_add|routine_\w+|brief_proposal|estimate_save|page_note)$")       # write tools that touch the records only: they run inside a transaction that is always rolled back
FAR = {"Research", "AI collaboration"}                   # goes out for its answer: a try uses the answer that is there already
LOW = {"at", "seen", "read", "score", "rev", "last", "checked", "confirmed", "synced", "used", "uid", "mid", "ids", "hash", "sha", "mine", "origin", "front", "next_look", "etag", "updated", "text_hash"}
def flat(d, at=""):
    """a record's fields as one level: {"sections.top.head": "..."}"""
    out = {}
    for k, v in (d.items() if isinstance(d, dict) else ((x.get("id") if isinstance(x, dict) and x.get("id") else i, x) for i, x in enumerate(d))):
        p = f"{at}.{k}" if at else str(k); out.update(flat(v, p) if isinstance(v, (dict, list)) and v else {p: v})
    return out
def diff(a, b):
    """[{"field", "was", "now", "low"}] between two states of a record. low = only bookkeeping (when it was read, a score), nothing he would act on"""
    A, B = flat(a or {}), flat(b or {}); return [{"field": k, "was": A.get(k), "now": B.get(k), "low": bool(set(k.split(".")) & LOW)} for k in dict.fromkeys([*A, *B]) if A.get(k) != B.get(k) and (A.get(k) or B.get(k))]
def moved(L):
    """what [[id, version before, version after]] really did, record by record"""
    first, last, out = {}, {}, []
    for id, a, b in L: first.setdefault(id, a); last[id] = b
    for id in first:
        r = store.get(id); H = {h["rev"]: h["data"] for h in store.history(id)}
        if not r: continue
        now = H.get(last[id]) or {k: v for k, v in r.items() if k not in ("id", "kind", "key", "scope", "client", "source", "by", "made", "at", "rev", "gone")}; D = [x for x in diff(H.get(first[id]) if first[id] else {}, now) if not x["low"]]
        out.append({"id": id, "kind": r["kind"], "title": missions.name(r), "new": first[id] == 0, "changes": D[:12]})
    return out


class _Back(Exception): pass
@tool("mission_try", "Try a mission differently from one step on, without anything real happening", ME, "write", {"mission": T, "step": T, "args": O}, need=["mission", "step"])
def mission_try(ctx, mission, step, args=None):
    m = plans.get(mission); S = copy.deepcopy(m["steps"]); here = next((s for s in S if s["id"] == step), None)
    if not here: raise Refused("That step is not in the plan.", "bad_input")
    was = dict(here["args"]); here["args"] = {**was, **(args or {})}; tools.check(tools.TOOLS[here["tool"]], {k: v for k, v in here["args"].items() if not str(v).startswith("$")})
    redo = {step} | plans.after(S, step); outs = {s["id"]: s["out"] for s in S if s.get("out") and s["id"] not in redo}; rows, new, page = [], [], None; outer = getattr(store._local, "touched", None); t0 = time.time()
    did = {}                                             # what the real run changed, step by step, from its own log
    for l in store.logs(ref=m["id"], limit=3000): did.setdefault(l["data"].get("step"), []).extend(l["data"].get("undo") or [])
    try:
        store._local.touched = None
        with store.db():                                 # one transaction for all of it, and its end is always a rollback: nothing written in here ever exists for anybody else
            for s in S:
                t = tools.TOOLS.get(s["tool"]); r = {"id": s["id"], "words": s["say"] or t["say"], "args": s["args"] if s["id"] == step else None, "was": (s.get("out") or {}).get("say", "") or s.get("why", "")}; a = missions.fill(s["args"], outs); D = []
                if s["id"] not in redo: rows.append({**r, "how": "kept", "now": r["was"]}); continue
                if not s["any"] and any(n in redo and n not in outs and not next(x for x in S if x["id"] == n).get("may") for n in s["need"]): rows.append({**r, "how": "waits", "now": "A step before it has no result in this try."}); continue
                if t["level"] == "ask": rows.append({**r, "how": "not done", "now": f"This would ask for your yes: {t['say'][0].lower() + t['say'][1:]}. It was not asked and not done."}); continue
                if t["group"] in FAR:
                    old = s.get("out"); rows.append({**r, "how": "kept" if old else "not done", "now": f"{old['say']} (the answer from before, not asked again)" if old else "It would have to look this up. A try does not."}); outs.update({s["id"]: old} if old else {}); continue
                if t["level"] == "write" and not DRY.match(s["tool"]): rows.append({**r, "how": "not done", "now": f"This would {t['say'][0].lower() + t['say'][1:]}. In a try nothing leaves the records, so it was not done."}); continue
                try:
                    with store.touching() as L: o = t["fn"]({"agent": ctx["agent"], "mission": None, "step": None}, **a) or {}
                    o = {"ok": True, "say": "Done.", **o}; D = moved(L); outs[s["id"]] = o; rows.append({**r, "how": "tried", "now": o["say"], "changes": D}); new += D
                    if s["tool"].startswith("site_") and a.get("site") and t["level"] == "write":
                        from agency.os import studio
                        page = {"site": a["site"], "rev": studio.page_of(studio.site_of(a["site"]))["rev"], "html": studio.html(a["site"])}
                except Refused as e: rows.append({**r, "how": "failed", "now": str(e)})
                except Exception as e: rows.append({**r, "how": "failed", "now": f"{type(e).__name__}: {store.clean(str(e))[:160]}"})
            raise _Back
    except _Back: pass
    finally: store._local.touched = outer
    for r in rows: r["real"] = moved(did.get(r["id"], []))
    d = store.put("try", {"title": f"Try: {m['title']}", "of": m["id"], "step": step, "input": {k: {"was": was.get(k), "now": v} for k, v in here["args"].items() if was.get(k) != v}, "rows": rows, "seconds": round(time.time() - t0, 2)}, scope="test", by=ctx["agent"], source="said"); store.link(d["id"], m["id"], "try of")
    k = sum(r["how"] == "tried" for r in rows); x = [r for r in rows if r["how"] == "not done"]
    return {"say": f"Tried {n_(k, 'step')} in private." + (f" {n_(len(x), 'step')} would need the real world, so not done here." if x else "") + " The mission and your records are as they were.", "try": d, "page": page}


# ------------------------------------------------------------------ what changed since last time
DATES = re.compile(r"(?:^|\.)(?:due|when|start|end|date|until|at|ends|launch|deadline)$"); MONEY = re.compile(r"(?:^|\.)(?:price|monthly|amount|fee|value|cost|budget)$"); PLAIN = {"due": "Due", "start": "Starts", "end": "Ends", "when": "When", "until": "Until", "launch": "Launch", "deadline": "Deadline", "price": "Price", "monthly": "Monthly", "status": "State", "title": "Title", "name": "Name", "text": "Text", "next": "Next step"}
def shown(v):
    if isinstance(v, str) and plans.ISO.match(v): d = dt.datetime.fromisoformat(v); return store.nice(d, "%a %b %d") if len(v) == 10 else store.nice(d, "%a %b %d, %I:%M %p")
    return "nothing" if v in (None, "", [], {}) else ", ".join(map(str, v))[:120] if isinstance(v, list) else str(v)[:120]
def both(a, b, n=160):
    """an old and a new text, cut around the first place where they differ: in a long mail the changed words are what he must see"""
    if not (isinstance(a, str) and isinstance(b, str)) or max(len(a), len(b)) <= 120: return shown(a), shown(b)
    i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))); s = 0 if i < 60 else a.rfind(" ", 0, i - 50) + 1
    cut = lambda t: ("... " if s else "") + (t[s:s + n].rsplit(" ", 1)[0] + " ..." if len(t) > s + n else t[s:]); return cut(a), cut(b)
def last_time(now=None):
    """when his last session ended: his newest command before a break of half an hour"""
    now = now or time.time(); C = sorted((c["made"] for c in store.find("chat", limit=300)), reverse=True); a = now
    for t in C:
        if a - t > 1800 and a != now or a == now and now - t > 1800: return t + 300              # what his last command made in the minutes after it, he saw
        a = t
    return now - 86400
def before(r, since):
    """the record as it was at that moment, or None when it did not exist yet"""
    if r["made"] > since: return None
    return next((h["data"] for h in reversed(store.history(r["id"])) if h["at"] <= since), None) if r["at"] > since else {k: v for k, v in r.items()}
OWN = {"id", "kind", "key", "scope", "client", "source", "by", "made", "at", "rev", "gone", "seen", "mine", "pid", "synced", "unknown"}          # kept for the machine: joining two lists is no change he has to look at
def face(r): return hashlib.sha256(json.dumps({k: shown(v) if isinstance(v, str) and plans.ISO.match(v) else v for k, v in r.items() if k not in OWN and v not in ("", None)}, sort_keys=True, default=str).encode()).hexdigest()[:12]          # what he sees of a record; a change he put away stays away until this differs
KIND = {"task": "Promises and dates", "event": "Promises and dates", "promise": "Promises and dates", "project": "Promises and dates", "decision": "Promises and dates", "thread": "Clients", "reply": "Clients", "call": "Clients", "inquiry": "Clients", "contact": "Clients", "company": "Clients", "note": "Clients", "incident": "Trading",
        "draft": "New files and drafts", "file": "New files and drafts", "page": "New files and drafts", "asset": "New files and drafts", "estimate": "New files and drafts", "brief": "New files and drafts"}
@tool("what_changed", "Show what really changed since your last time here", ME, params={"since": {"type": "number"}, "scope": {"type": "string", "enum": ["real", "sample", "test"]}}, hear=[r"^what(?:'s| has| is)? (?:really )?(?:changed|new|different)(?: here)?(?: (?:since|after) (?:last time|my last (?:time|session|visit)|i (?:was (?:away|gone)|left)))?$", r"^what did i miss$", r"^(?:show|give)(?: me)? (?:the |my )?(?:daily )?change report$"])
def what_changed(ctx, since=None, scope="real"):
    since = since or last_time(); off = set(store.meta("changes_off") or []); G, small = {}, []
    def add(g, r, what, **k):
        x = {"key": f"{r['id']}:{face(r)}" if r.get("id") else f"{r.get('path')}:{r.get('rev', '')}", "id": r.get("id"), "path": r.get("path"), "kind": r.get("kind", "file"), "title": missions.name(r), "what": what, "at": r.get("at"), **k}
        if x["key"] not in off: G.setdefault(g, []).append(x)
    for r in store.find(None, scope=scope, limit=5000):
        if r["at"] <= since: continue
        if r["kind"] == "mission":
            if r["status"] in ("done", "partly", "failed") and (r.get("ended") or 0) > since and not (r["source"] == "schedule" and r["status"] == "done"): add("Finished missions", r, {"done": "Done", "partly": "Done, with gaps", "failed": "Did not work"}[r["status"]] + (f". {r['answer'].splitlines()[0][:160]}" if r.get("answer") else ""), bad=r["status"] != "done")
            continue
        if r["kind"] not in KIND: continue
        old = before(r, since)
        if old is None:
            if r["kind"] in ("contact", "company", "event") and r["by"] == "import" and r["kind"] != "event": small.append(r); continue
            if r["kind"] == "thread" and r.get("state") not in ("needs you", None): small.append(r); continue
            w = r.get("due") or r.get("start"); add(KIND[r["kind"]], r, {"task": "New", "incident": "New problem", "thread": "New mail", "call": "New call", "draft": "New draft", "event": "New in the calendar", "inquiry": "New request"}.get(r["kind"], "New") + (f", {shown(w)}" if w else ""), new=True, bad=r["kind"] == "incident"); continue
        D = [x for x in diff({k: v for k, v in old.items() if k not in ("id", "kind", "key", "scope", "client", "source", "by", "made", "at", "rev", "gone")}, {k: v for k, v in r.items() if k not in ("id", "kind", "key", "scope", "client", "source", "by", "made", "at", "rev", "gone")}) if not x["low"] and x["field"].split(".")[0] not in OWN]
        if not D: small.append(r); continue
        D.sort(key=lambda x: (not DATES.search(x["field"]), not MONEY.search(x["field"]), x["field"] != "status")); x = D[0]; f = x["field"].rsplit(".", 1)[-1]; hard = bool(DATES.search(x["field"]) or MONEY.search(x["field"]))
        add(KIND[r["kind"]], r, f"{PLAIN.get(f, f.replace('_', ' ').capitalize())}: {shown(x['now'])}" if not hard else PLAIN.get(f, f.capitalize()), was=shown(x["was"]) if hard else None, now=shown(x["now"]) if hard else None, more=len(D) - 1, hard=hard, bad=r["kind"] == "incident" and r.get("status") == "open")
    if scope == "real":
        seen = 0
        for root in tools_mac.roots():
            for f in pathlib.Path(root).rglob("*"):
                seen += 1
                if seen > 4000: break
                try:
                    if f.is_file() and not f.name.startswith(".") and (at := f.stat().st_mtime) > since: add("New files and drafts", {"path": str(f), "title": f.name, "at": at, "rev": int(at)}, "New or changed file")
                except OSError: continue
    order = ("Promises and dates", "Clients", "Trading", "Finished missions", "New files and drafts"); L = [{"name": g, "rows": sorted(G[g], key=lambda x: (not x.get("hard"), not x.get("bad"), -(x["at"] or 0)))[:12], "all": len(G[g])} for g in order if g in G]; n = sum(g["all"] for g in L); top = next((x for g in L for x in g["rows"] if x.get("hard")), L[0]["rows"][0] if L else None)
    return {"say": (f"{n_(n, 'change')} since {store.nice(dt.datetime.fromtimestamp(since), '%a %I:%M %p')}. " + (f"First: {top['title']}, {top['what'][0].lower() + top['what'][1:]}" + (f" moved from {top['was']} to {top['now']}." if top.get("was") else ".")) if n else f"Nothing that matters changed since {store.nice(dt.datetime.fromtimestamp(since), '%a %I:%M %p')}.") + (f" {n_(len(small), 'small update')} left out." if small else ""), "since": since, "groups": L, "small": [{"id": r["id"], "kind": r["kind"], "title": missions.name(r)} for r in small[:20]], "small_count": len(small)}


@tool("change_dismiss", "Put a change away: it is not shown again until that thing changes once more", ME, "write", {"key": T}, need=["key"])
def change_dismiss(ctx, key): store.meta("changes_off", [*(store.meta("changes_off") or []), key][-2000:]); return {"say": "Put away. It comes back when that thing changes again."}


# ------------------------------------------------------------------ two records side by side
SKIP = {"id", "kind", "key", "scope", "by", "made", "at", "rev", "gone", "seen", "client", "source", "uid", "origin", "alias", "folder"}
def side(r): return {"id": r["id"], "kind": r["kind"], "title": missions.name(r), "at": r["at"], "source": r.get("source") or "", "from": next(({"id": s["id"], "kind": s["kind"], "title": missions.name(s)} for s in [store.get(r.get("call") or r.get("thread") or r.get("source") or "")] if s), None)}
@tool("records_compare", "Put two records next to each other and mark what differs", ME, params={"a": T, "b": T, "about": T}, hear=[r"^compare (?:the |both )?(?:two )?(?P<about>deadlines?|dates|prices)(?: (?:for|of|in) (?P<a>.+))?$", r"^compare (?P<a>(?!.*(?:page|version|screen|file|repl|export|column))[^,]+?) (?:with|and|to|against) (?P<b>[^,]+)$"])
def records_compare(ctx, a="", b="", about=""):
    if about:
        rx = DATES if about[0] == "d" else MONEY; p = context.one("project", a) if a else context.project(); L = [r for r in store.find(None, scope="real", limit=5000) if r["kind"] in ("task", "decision", "project", "event", "draft", "promise") and (not p or r["id"] == p["id"] or p["client"] and r["client"] == p["client"]) and (r.get("status") or "") not in ("done", "cancelled", "old")]
        val = lambda r: next((str(v)[:10] if about[0] == "d" else str(v) for k, v in flat(r).items() if rx.search(k) and k not in ("at",) and v), None); L = [(r, set(words(missions.name(r))) - DULL, val(r)) for r in L]; best = max(((len(x[1] & y[1]), x[0], y[0]) for i, x in enumerate(L) for y in L[i + 1:] if x[2] and y[2] and x[2] != y[2]), key=lambda t: t[0], default=None)
        if not best or not best[0]: raise Refused(f"I found no two {about if about.endswith('s') else about + 's'} for the same thing that differ" + (f" in {p['title']}" if p else "") + ".", "bad_input")
        x, y = best[1:]
    else: x, y = context.one(None, a, "a"), context.one(None, b, "b")
    if x["id"] == y["id"]: raise Refused("That is the same record twice.", "bad_input")
    A, B = [{k: v for k, v in flat({k: v for k, v in r.items() if k not in SKIP}).items() if v not in (None, "")} for r in (x, y)]; F = [{"field": k, "name": PLAIN.get(k.rsplit(".", 1)[-1], k.replace("_", " ").replace(".", " ").capitalize()), "a": shown(A.get(k)) if k in A else "", "b": shown(B.get(k)) if k in B else "", "same": A.get(k) == B.get(k), "date": bool(DATES.search(k))} for k in dict.fromkeys([*A, *B])]
    F.sort(key=lambda f: (f["same"], not f["date"])); d = [f for f in F if not f["same"]]; h = next((f for f in d if f["date"] and f["a"] and f["b"]), None)
    return {"say": (f"They do not agree: {h['a']} in one, {h['b']} in the other. " if h else "") + f"{n_(len(d), 'field')} differ{'s' * (len(d) == 1)}." if d else "They say the same.", "a": side(x), "b": side(y), "fields": F[:24]}


# ------------------------------------------------------------------ two versions of a page, and what he says about one of them
def newest(s):
    """the site there is most to say about: a change waits for him, then several versions, then the newest"""
    from agency.os import studio
    p = studio.page_of(s); return not store.find("decision", scope=s["scope"], client=s["client"], status="proposed", limit=1), p["rev"] < 2, -p["at"]
def _site(site="", scope=""):
    from agency.os import studio
    s = store.get(site) if site else next((s for sc in ([scope] if scope else ["real", "sample"]) for s in sorted(store.find("site", scope=sc, limit=200), key=newest)), None)
    if not s or s["kind"] != "site": raise Refused("There is no website here yet. Say: load the sample clients, or start one for a client.", "bad_input")
    return studio, s
def proposed(studio, s, d):
    """(page, html) as they would be after his yes: made inside a transaction that is always taken back"""
    outer = getattr(store._local, "touched", None); out = None
    try:
        store._local.touched = None
        with store.db(): studio.decide(d["id"], True); x = studio.site_of(s["id"]); out = studio.page_of(x), studio.html(x["id"]); raise _Back
    except _Back: return out
    finally: store._local.touched = outer
@tool("pages_compare", "Show two versions of a page next to each other, or the page now and the one a call proposes", AG, params={"site": T, "a": {"type": "integer", "minimum": 1}, "b": {"type": "integer", "minimum": 1}, "scope": {"type": "string", "enum": ["real", "sample", "test"]}}, hear=[r"^compare (?:the |both |my )?(?:last )?(?:two )?(?:web)?(?:site|page|website)(?:'s)? versions$", r"^(?:show|compare)(?: me)? (?:the )?(?:old|previous|last) (?:and|with|to|next to) (?:the )?(?:new|proposed) (?:page|website|version)$", r"^open the comparison room$"])
def pages_compare(ctx, site="", a=None, b=None, scope=""):
    from agency.os import sections
    studio, s = _site(site, scope); V = studio.versions(s["id"]); now = V[0]["rev"]; ok = s.get("approved"); W = next(iter(store.find("decision", scope=s["scope"], client=s["client"], status="proposed", limit=1)), None) if a is None and b is None else None; P = studio.page_of(s); new = proposed(studio, s, W) if W else None
    if new: a, b, A, B, HB = now, now + 1, P, *new
    else: b = b or now; a = a or (ok["rev"] if ok and ok["rev"] != b else next((v["rev"] for v in V if v["rev"] < b), b)); A, B = studio.at_rev(P, a), studio.at_rev(P, b); HB = studio.html(s["id"], b)
    two = {}
    for k, p in (("a", A), ("b", B)): two[k] = {x["id"]: {"n": i, "head": sections.fill(x.get("head") or x["type"], p["facts"]), "x": {f: sections.fill(v, p["facts"]) if isinstance(v, str) else v for f, v in flat({f: v for f, v in x.items() if f != "id"}).items()}} for i, x in enumerate(p["sections"])}
    C = []
    for id in dict.fromkeys([*two["b"], *two["a"]]):
        x, y = two["a"].get(id), two["b"].get(id); D = [{"field": d["field"], "was": d["was"], "now": d["now"], "picture": d["field"].startswith("image")} for d in diff((x or {}).get("x"), (y or {}).get("x")) if d["field"] not in ("unsure", "type")]
        if D or not x or not y: C.append({"section": id, "head": (y or x)["head"], "how": "new" if not x else "taken off" if not y else "changed", "changes": D if x and y else [], "picture": any(d["picture"] for d in D)})
    stale = bool(ok and ok["rev"] != now); D2 = [c for c in C if ok and a == ok["rev"]]; row = lambda r: next((v for v in V if v["rev"] == r), None)
    return {"say": (f"{s['title']}: the page now, next to the one the call asks for. " if new else f"{s['title']}: version {a} next to version {b}. ") + (f"{n_(len(C), 'section')} {'would change' if new else 'changed'}: {', '.join(c['head'] for c in C[:3])}." if C else "Nothing differs.") + (f" Your approval was for version {ok['rev']}. It does not count for version {now}" + (": a picture was replaced." if any(c["picture"] for c in D2) else ".") if stale else ""), "site": {"id": s["id"], "title": s["title"], "client": s["client"], "scope": s["scope"]}, "a": row(a), "b": row(b) or {"rev": b, "note": W["title"], "proposed": True}, "changed": C, "proposal": new and {"id": W["id"], "title": W["title"], "call": W.get("call")}, "html": {"a": studio.html(s["id"], a), "b": HB},
            "sections": [{"id": x["id"], "head": two["b"][x["id"]]["head"]} for x in B["sections"]], "versions": V[:30], "approved": ok and {"rev": ok["rev"], "at": ok["at"], "stale": stale}, "notes": [{"id": x["id"], "rev": x["rev_of"], "sections": x.get("sections") or [x.get("section")], "text": x["text"], "at": x["made"], "status": x.get("status")} for x in store.find("note", scope=s["scope"], client=s["client"], site=s["id"], limit=200) if x.get("rev_of")]}


@tool("page_note", "Say in plain words what to change on this version of a page; a new headline, text or button is put in at once as a new version", AG, "write", {"site": T, "rev": {"type": "integer", "minimum": 1}, "sections": {"type": "array"}, "text": {"type": "string", "maxLength": 2000}}, need=["site", "rev", "text"])
def page_note(ctx, site, rev, text, sections=()):
    studio, s = _site(site); page = studio.at_rev(studio.page_of(s), rev); have = {x["id"]: x for x in page["sections"]}
    if bad := [x for x in sections if x not in have]: raise Refused(f"There is no section {bad[0]} in version {rev}.", "bad_input")
    note = store.put("note", {"site": s["id"], "rev_of": rev, "section": (list(sections) or [""])[0], "sections": list(sections), "text": text, "title": text[:80], "status": "open", "who": "you"}, scope=s["scope"], client=s["client"], by="owner", source=s["id"]); store.link(note["id"], s["id"], "about"); now = studio.page_of(s)["rev"]
    m = re.match(r"^(?:please )?(?:change|make|set|let)(?: the)? (?P<what>headline|title|heading|text|button|subtitle)(?: (?:of|in|on) (?:the )?.+?)? (?:to|say|read)(?: be)?:? [\"“”']?(?P<to>.+?)[\"“”']?\.?$", text.strip(), re.I)
    if m and len(sections) == 1 and rev == now:
        x = have[sections[0]]; f = {"headline": ("head",), "title": ("head",), "heading": ("head",), "text": ("text", "sub"), "subtitle": ("sub", "text"), "button": ("cta",)}[m["what"].lower()]; k = next((k for k in f if isinstance(x.get(k), str)), None)
        if k: p = studio.edit(s["id"], f"{sections[0]}.{k}", m["to"]); store.put("note", {"status": "done", "done_in": p["rev"]}, id=note["id"], by="edith"); return {"say": f"Done in version {p['rev']}. Version {rev} stays as it was.", "note": note["id"], "site": s["id"], "a": rev, "b": p["rev"]}
    t = store.put("task", {"title": f"Page change: {text[:100]}", "status": "open", "due": "", "why": f"Your words about version {rev}" + (f", section {', '.join(sections)}" if sections else ""), "room": "agency", "note": note["id"], "site": s["id"]}, scope=s["scope"], client=s["client"], by="owner", source=note["id"])
    return {"say": f"Saved for exactly version {rev}." + (f" The page is at version {now} by now." if rev != now else "") + " EDITH has it as a task.", "note": note["id"], "task": t, "site": s["id"]}


# ------------------------------------------------------------------ can we do it by then, and does it pay
BASE = {"design": 5.0, "build": 9.0, "content": 3.0, "launch": 2.0, "rounds": 2, "per_round": 1.5, "per_day": 5.0, "wait": 1, "price": 1500.0, "costs": 0.0, "rate": 40.0}
NAMES = {"design": "Design hours", "build": "Building hours", "content": "Hours for words and pictures", "launch": "Hours for checks and launch", "rounds": "Rounds of changes", "per_round": "Hours for one round", "per_day": "Hours you work on it a day", "wait": "Days waiting for the client", "price": "Price", "costs": "Outside costs", "rate": "What an hour of yours costs"}
def work_day(d, n):
    """n working days on from a day (n may be a part: the day it falls into)"""
    while d.weekday() > 4: d += dt.timedelta(1)
    for _ in range(int(n)):
        d += dt.timedelta(1)
        while d.weekday() > 4: d += dt.timedelta(1)
    return d
def plan(v, start, need):
    """the parts one after the other on his hours; waiting for the client runs beside the design. need = who waits for whom"""
    pd = max(.25, v["per_day"]); L = [("wait", "The client sends words and pictures", v["wait"]), ("design", "Design", v["design"] / pd), ("content", "Words and pictures", v["content"] / pd), ("build", "Building", v["build"] / pd), ("changes", n_(int(v["rounds"]), "round") + " of changes", v["rounds"] * v["per_round"] / pd), ("launch", "Checks and launch", v["launch"] / pd)]; end, free, out = {}, 0.0, []
    for id, name, days in L:
        a = max([0.0, *(end[x] for x in need.get(id, []) if x in end)] + ([] if id == "wait" else [free])); end[id] = a + days
        if id != "wait": free = end[id]
        out.append({"id": id, "name": name, "from": round(a, 2), "to": round(end[id], 2), "start": str(work_day(start, a)), "end": str(work_day(start, max(a, end[id] - 1e-6))), "hours": 0 if id == "wait" else round(days * pd, 1), "need": need.get(id, [])})
    return out, max(end.values())
NEED = {"content": ["wait"], "build": ["design", "content"], "changes": ["build"], "launch": ["changes"]}
def estimate(v, start, end, need=None):
    need = need or NEED; P, days = plan(v, start, need); hours = v["design"] + v["build"] + v["content"] + v["launch"] + v["rounds"] * v["per_round"]; cost = hours * v["rate"] + v["costs"]; done = work_day(start, max(0, days - 1e-6)); left = v["price"] - cost
    return {"parts": P, "days": round(days, 2), "hours": round(hours, 2), "finish": str(done), "fits": done <= end, "cost": round(cost, 2), "margin": round(left, 2), "percent": round(100 * left / v["price"]) if v["price"] else None, "per_hour": round((v["price"] - v["costs"]) / hours, 2) if hours else None}
def money(x): return f"{'-' if x < 0 else ''}${abs(x):,.0f}"
@tool("estimate_work", "Work out if a job can be done by a day and still pays, with numbers you can change", AG, params={"project": T, "deadline": T, "values": O, "need": O, "start": T}, hear=[r"^can we (?:deliver|finish|launch|ship|do|build)(?: (?P<project>.+?))? (?:by|before|on|until) (?P<deadline>.+?),? and (?:still |also )?(?:make (?:money|a profit)|earn (?:money|something)|profit|come out ahead|be profitable)$", r"^(?:open|show)(?: me)? the estimator(?: for (?P<project>.+))?$", r"^(?:does|will|would) (?P<project>.+?) (?:still )?(?:pay|make money)(?: (?:by|if we finish by) (?P<deadline>.+))?$"])
def estimate_work(ctx, project="", deadline="", values=None, need=None, start=""):
    p = None if re.match(r"^(?:this|the|that|it|my)?\s*(?:web)?(?:site|page|job|work|project)?$", project or "", re.I) else context.one("project", project)
    p = p or context.project() or next(iter(store.find("project", scope="real", limit=1)), None); today = dt.date.fromisoformat(start) if start else dt.date.today(); w = clock.at(deadline, dt.datetime.now().astimezone()) if deadline and not plans.ISO.match(deadline) else None
    if deadline and not w and not plans.ISO.match(deadline): raise Refused(f"I do not understand \"{deadline}\". Say the day.", "bad_input")
    saved = next(iter(store.linked(p["id"], kind="estimate")), None) if p else None; why = {k: "my guess, change it" for k in BASE}; v = dict(BASE); num = lambda x: float(re.sub(r"[^\d.]", "", str(x)) or 0)
    if p:
        R = [r for r in [p, *store.linked(p["id"]), *(store.find("draft", client=p["client"], limit=50) if p["client"] else [])] if r.get("price") and num(r["price"])]
        if R: v["price"] = num(max(R, key=lambda r: r["at"])["price"]); why["price"] = f"from {missions.name(max(R, key=lambda r: r['at']))}"
        if h := next((float(r["hours"]) for r in R if isinstance(r.get("hours"), (int, float)) and r["hours"]), 0): k = h / (BASE["design"] + BASE["build"] + BASE["content"] + BASE["launch"]); v.update({x: round(BASE[x] * k * 2) / 2 for x in ("design", "build", "content", "launch")}); why.update({x: "my estimate for what the proposal lists" for x in ("design", "build", "content", "launch")})
    if saved and not values: v.update({k: x for k, x in saved["values"].items() if k in BASE}); why.update({k: "saved by you" for k in saved["values"]})
    for k, x in (values or {}).items():
        if k not in BASE: raise Refused(f"The estimator does not know {k}.", "bad_input")
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1000000: raise Refused(f"{NAMES[k]} must be a number from 0 up.", "bad_input")
        v[k] = x; why[k] = "yours"
    if v["per_day"] <= 0: raise Refused("With no hours a day it never ends. Say at least a quarter of an hour.", "bad_input")
    end = dt.date.fromisoformat(deadline[:10]) if deadline and plans.ISO.match(deadline) else w.start.date() if w else dt.date.fromisoformat(saved["deadline"]) if saved else work_day(today, 7)
    if need and (loop := plans.loop([{"id": k, "need": [x for x in need.get(k, []) if x in ("wait", "design", "content", "build", "changes", "launch")]} for k in ("wait", "design", "content", "build", "changes", "launch")])): raise Refused("Two parts would wait for each other forever.", "bad_input")
    E = estimate(v, today, end, need); S = []
    for k in BASE:                                       # what matters most: each number a quarter worse (or one round, one day more), and what that does
        x = {**v, k: v[k] + 1 if k in ("rounds", "wait") else v[k] * (.75 if k in ("price", "per_day") else 1.25)}
        if x[k] == v[k]: continue
        e = estimate(x, today, end, need); S.append({"id": k, "name": NAMES[k], "try": f"{'one more' if k in ('rounds', 'wait') else 'a quarter less' if k in ('price', 'per_day') else 'a quarter more'}", "days": round(e["days"] - E["days"], 2), "margin": round(e["margin"] - E["margin"], 2), "breaks": E["fits"] and not e["fits"] or E["margin"] >= 0 > e["margin"]})
    S.sort(key=lambda s: -(abs(s["margin"]) / max(1, v["price"]) + abs(s["days"]) / max(1, E["days"]) + 2 * s["breaks"])); top = [s["id"] for s in S[:3]]
    say = f"{'Yes' if E['fits'] and E['margin'] > 0 else 'No'}. It would be done on {nice_day(dt.date.fromisoformat(E['finish']))}{', in time' if E['fits'] else f', not by {nice_day(end)}'}. {money(E['margin'])} {'would stay' if E['margin'] >= 0 else 'would be lost'} of {money(v['price'])} after {E['hours']:g} hours. This is an estimate; what matters most is {NAMES[top[0]].lower()} and {NAMES[top[1]].lower()}."
    return {"say": say, "project": p and {"id": p["id"], "title": p["title"]}, "start": str(today), "deadline": str(end), "values": v, "why": why, "names": NAMES, **E, "top": top, "effects": S, "saved": saved and {"id": saved["id"], "rev": saved["rev"], "first": (store.history(saved["id"]) or [{"data": saved}])[0]["data"]["values"]},
            "formulas": [f"Hours = design {v['design']:g} + building {v['build']:g} + words and pictures {v['content']:g} + checks {v['launch']:g} + {v['rounds']:g} x {v['per_round']:g} for changes = {E['hours']:g}", f"Working days = the longest chain of parts, at {v['per_day']:g} hours a day = {E['days']:g}", f"What stays = {money(v['price'])} - {E['hours']:g} hours x {money(v['rate'])} - {money(v['costs'])} outside costs = {money(E['margin'])}"]}


@tool("estimate_save", "Keep an estimate with its project", AG, "write", {"project": T, "values": O, "deadline": T, "start": T, "title": T}, need=["values"])
def estimate_save(ctx, values, project="", deadline="", start="", title=""):
    r = estimate_work(ctx, project, deadline, values, None, start); p = store.get(r["project"]["id"]) if r["project"] else None; k = f"estimate:{p['id']}" if p else None
    d = {"title": title or f"Estimate for {p['title'] if p else 'a job'}", "values": r["values"], "deadline": r["deadline"], "finish": r["finish"], "hours": r["hours"], "margin": r["margin"], "text": f"{r['say']}\n\n" + "\n".join(r["formulas"])}; e = store.put("estimate", d, key=k, client=p["client"] if p else "", by="owner", source="said")
    if p: store.link(e["id"], p["id"], "in")
    return {"say": f"Saved with {p['title']}, version {e['rev']}. The versions before it stay." if p else "Saved.", "estimate": e}


# ------------------------------------------------------------------ one email as it would leave, with what stands behind each claim and what he approved
def _draft(q=""):
    from . import tools_mail
    return tools_mail.draft(q)
def _sign(box):
    r = next(iter(store.find("rule", limit=1, about="signature", name=box)), None)
    if r: return r["text"]
    if box != "agency": return ""
    from agency.os import mail
    return mail.sign()[0]
def boxes():
    from . import connections as C
    return [{"box": p["id"].split(":")[1], "address": a, "sign": _sign(p["id"].split(":")[1])} for p in C.TABLE if p.get("part") == "mail" and (a := C.pulse(p["id"]).get("account"))]
SAME = ("to", "cc", "subject", "text", "body", "attachments", "from")
def yes_of(d):
    """what he said yes to, if ever, and what was changed after it"""
    a = next((x for x in store.find("approval", limit=400) if x["status"] == "yes" and d["id"] in map(str, (x.get("args") or {}).values())), None); at = a and a.get("answered"); H = store.history(d["id"]); y = next((h for h in H if at and h["at"] <= at < (H[H.index(h) + 1]["at"] if H.index(h) + 1 < len(H) else d["at"])), None) if at else next((h for h in reversed(H) if h["data"].get("status") == "approved"), None)
    if not a and not y and d.get("status") != "approved": return None
    was = (y or {}).get("data") or d; D = [x for x in diff({k: was.get(k) for k in SAME}, {k: d.get(k) for k in SAME})]; return {"at": at or (y or d)["at"], "good": not D and d.get("status") not in ("stale",), "edits": [{"field": x["field"].split(".")[0], **dict(zip(("was", "now"), both(x["was"], x["now"])))} for x in D[:8]]}
def card_of(d):
    L = store.get(d.get("lead") or ""); th = store.get(d.get("thread") or ""); why = []; text = d.get("body") or d.get("text") or ""
    for i in d.get("evidence") or d.get("facts") or []:
        r = store.get(i) if isinstance(i, str) and missions.ID.fullmatch(i) else None; gone = not r or bool(r["gone"]); why.append({"id": i if r else None, "say": (r or {}).get("fact") or missions.name(r) if r else str(i), "url": (r or {}).get("url") or "", "checked": str((r or {}).get("checked") or "")[:10], "gone": gone, "flag": "The page behind this claim is gone. Check it before you send." if gone else ""})
    box = d.get("box") or "agency"; B = boxes(); me = next((b for b in B if b["box"] == box), {"box": box, "address": d.get("from") or "", "sign": _sign(box)})
    return {"id": d["id"], "rev": d["rev"], "title": d["title"], "from": {**me, "address": d.get("from") or me["address"]}, "to": [x.strip() for x in re.split(r"[,;]", str(d.get("to") or "")) if x.strip()], "cc": d.get("cc") or [], "subject": d.get("subject") or (f"Re: {th['title']}" if th else d["title"]), "text": text, "sign": me["sign"] if me["sign"] and me["sign"] not in text else "", "files": [{"name": a.get("name"), "path": a.get("path"), "size": a.get("size")} for a in d.get("attachments") or []],
            "status": d.get("status") or "draft", "why": d.get("why") or [], "boxes": B, "locked": bool(th), "claims": why, "yes": yes_of(d), "versions": [{"rev": h["rev"], "at": h["at"], "by": h["by"]} for h in store.history(d["id"])] + [{"rev": d["rev"], "at": d["at"], "by": d["by"]}], "for": L and {"id": L["id"], "name": L.get("name")}, "thread": th and {"id": th["id"], "title": th["title"]}}
@tool("mail_card", "Show an email exactly as it would leave: from, to, subject, words, files, and what stands behind it", AG, params={"draft": T}, hear=[r"^(?:show|preview|open)(?: me)? (?:the |my |this )?(?:e?-?mail|reply|draft)(?: draft)?(?: (?:to|for) (?P<draft>.+?))?$"])
def mail_card(ctx, draft=""):
    d = _draft(draft) if not draft.startswith("draft_") else store.get(draft)
    if not d or d["kind"] != "draft": raise Refused("There is no draft like that.", "bad_input")
    c = card_of(d); y = c["yes"]; bad = [w for w in c["claims"] if w["gone"]]
    return {"say": f"{c['subject']}, to {', '.join(c['to']) or 'nobody yet'}, from {c['from']['address'] or 'no mailbox yet'}." + (f" Your yes from before does not count any more: {', '.join(dict.fromkeys(e['field'] for e in y['edits']))} changed." if y and not y["good"] else " You approved exactly this." if y else "") + (f" {n_(len(bad), 'claim')} without a page behind {'it' if len(bad) == 1 else 'them'}." if bad else ""), "mail": c}
@tool("mail_sender", "Send this draft from another of your mailboxes, with that mailbox's signature", AG, "write", {"draft": T, "box": T, "sign": {"type": "string", "maxLength": 600}}, need=["draft", "box"])
def mail_sender(ctx, draft, box, sign=None):
    b = next((b for b in boxes() if b["box"] == box), None); d = store.get(draft)
    if not d or d["kind"] != "draft": raise Refused("There is no draft like that.", "bad_input")
    if not b: raise Refused(f"There is no {box} mailbox connected.", "not_ready")
    if d.get("thread") and d.get("box") and d["box"] != box: raise Refused(f"This answers a conversation in your {d['box']} mailbox, so it goes out from there.", "denied")
    if sign is not None: store.put("rule", {"about": "signature", "name": box, "text": sign, "title": f"Signature for {box}"}, key=f"signature:{box}", by="owner")
    d = store.put("draft", {"box": box, "from": b["address"]}, id=draft, by="owner"); return {"say": f"From {b['address']} now.", "mail": card_of(d)}
@tool("draft_versions", "Show the saved versions of a draft or document and what each one added and removed", ME, params={"what": T}, need=["what"], hear=[r"^(?:show|compare)(?: me)? (?:the )?(?:saved |older )?versions of (?P<what>.+)$"])
def draft_versions(ctx, what):
    r = context.one(None, what, "what"); H = [*store.history(r["id"]), {"rev": r["rev"], "by": r["by"], "at": r["at"], "data": r}]; k = next((k for k in ("body", "text", "value") if any(h["data"].get(k) for h in H)), "title"); V, last = [], None
    for h in H:
        x = {"rev": h["rev"], "at": h["at"], "by": h["by"], "text": str(h["data"].get(k) or ""), "files": [a.get("name") for a in h["data"].get("attachments") or []]}
        if last is None or (x["text"], x["files"]) != (last["text"], last["files"]): V.append(x)
        last = x
    return {"say": f"{missions.name(r)}: {n_(len(V), 'version')}.", "record": {"id": r["id"], "kind": r["kind"], "title": missions.name(r), "rev": r["rev"]}, "versions": V[::-1][:40]}
@tool("draft_back", "Bring an earlier version of a draft back, words and files", ME, "write", {"id": T, "rev": {"type": "integer", "minimum": 1}}, need=["id", "rev"])
def draft_back(ctx, id, rev):
    r = store.get(id); h = next((h for h in store.history(id) if h["rev"] == rev), None)
    if not r or not h: raise Refused("That version is not kept.", "bad_input")
    d = store.put(r["kind"], {k: h["data"].get(k, [] if k == "attachments" else "") for k in ("body", "text", "value", "attachments", "subject", "to") if k in r or k in h["data"]}, id=id, by="owner"); return {"say": f"Version {rev} is back, as version {d['rev']}. Nothing in between is lost.", "record": d}


@tool("thread_line", "Show a conversation in order: what came, what you sent, what is planned and what stopped", "Planning", params={"what": T}, hear=[r"^(?:show|open)(?: me)? (?:the )?(?:reply |mail |conversation )?timeline(?: (?:with|for|of) (?P<what>.+))?$"])
def thread_line(ctx, what=""):
    from . import tools_mail
    r = store.get(what) if what else None; L = store.get(r["lead"]) if r and r["kind"] == "draft" and r.get("lead") else r if r and r["kind"] == "lead" else None; R = []
    if L is None and what and not r: L = next((x for x in store.find("lead", scope="real", limit=2000) if what.lower() in x["name"].lower()), None)
    if L:
        for d in store.linked(L["id"], kind="draft"): R.append({"at": d.get("sent_at") or d["at"], "when": d.get("when") or d.get("due") or "", "who": "You", "text": d.get("subject") or d["title"], "state": {"delivered": "sent", "sent": "sent", "stopped": "stopped", "approved": "planned"}.get(d["status"], "planned"), "why": ", ".join(d.get("why") or []) if d["status"] == "stopped" else "", "id": d["id"], "kind": "draft"})
        for m in store.linked(L["id"], kind="message"): R.append({"at": m["made"], "when": m.get("when", ""), "who": L["name"] if m["way"] == "in" else "You", "text": m["text"][:240], "state": "came" if m["way"] == "in" else "sent", "id": m["id"], "kind": "message"})
        name = L["name"]
    else:
        t = r if r and r["kind"] == "thread" else tools_mail.thread(what or "this conversation"); name = t["title"]
        for m in t["msgs"]: R.append({"at": m["at"], "when": "", "who": "You" if m["mine"] else m["name"] or m["from"], "text": tools_mail.own(m["text"])[:240], "state": "sent" if m["mine"] else "came", "id": t["id"], "kind": "thread"})
        for x in store.find("task", limit=500, until_reply=t["id"]): w = x.get("remind") or x.get("due") or ""; R.append({"at": dt.datetime.fromisoformat(w).timestamp() if w and len(w) > 10 else x["made"], "when": w, "who": "You", "text": x["title"], "state": "stopped" if x.get("closed") or x.get("status") == "done" else "planned", "why": x.get("closed") or "", "id": x["id"], "kind": "task"})
        for d in store.find("draft", limit=50, thread=t["id"]):
            if d.get("status") != "sent": R.append({"at": d["at"], "when": "", "who": "You", "text": f"Draft: {(d.get('body') or '')[:160]}", "state": "draft", "id": d["id"], "kind": "draft"})
    R.sort(key=lambda x: (x["state"] in ("planned",), x["at"])); p, s = [sum(x["state"] == k for x in R) for k in ("planned", "stopped")]
    return {"say": f"{name}: {n_(len(R), 'entry', 'entries')}." + (f" {n_(s, 'follow-up')} stopped." if s else "") + (f" {n_(p, 'follow-up')} planned." if p else ""), "title": name, "line": R}


# ------------------------------------------------------------------ a project's milestones, the posts by day, the money line by line, what ran by itself, what the AIs cost
@tool("milestones", "Show a project's steps to the finish: what is done, what is due and what blocks the next one", PROJ, params={"project": T, "client": T, "scope": T}, hear=[r"^(?:show|open)(?: me)? (?:the )?(?:project )?(?:milestones|project timeline)(?: (?:of|for) (?P<project>.+))?$"])
def milestones(ctx, project="", client="", scope="real"):
    p = None if client else context.one("project", project) if project else context.project() or next(iter(store.find("project", scope="real", limit=1)), None); c = client or (p and p["client"]) or ""; M = []
    if not c and not p: raise Refused("There is no project yet.", "bad_input")
    add = lambda id, title, state, due="", why="", ref=None, **k: M.append({"id": id, "title": title, "state": state, "due": due, "why": why, "ref": ref, **k})
    call = next(iter(store.find("call", scope=scope, client=c, limit=1)), None) if c else None; dec = store.find("decision", scope=scope, client=c, status="proposed", limit=20) if c else []; site = next(iter(store.find("site", scope=scope, client=c, limit=1)), None) if c else None
    if call: add("call", "What they asked for is written down", "done", "", missions.name(call), call["id"])
    for d in dec: add(d["id"], d["title"], "you", d.get("due") or "", "Waits for your yes or no", d["id"], do="change_decide")
    if site:
        from agency.os import studio
        now = studio.page_of(site)["rev"]; ok = site.get("approved"); good = bool(ok and ok["rev"] == now); add("page", f"Approve version {now} of the page", "done" if good else "waits" if dec else "you", site.get("due") or "", f"Version {ok['rev']} was approved, the page changed since" if ok and not good else "" if good else "After the change is decided" if dec else "Your yes to exactly this version", site["id"], do=None if good or dec else "site_approve", args={"site": site["id"], "rev": now})
        out = next(iter(store.find("file", scope=scope, client=c, limit=1)), None); add("copy", "Make the client's own copy", "open" if good else "waits", "", "" if good else f"Opens when version {now} is approved", site["id"], do="site_export" if good else None, args={"site": site["id"], "rev": now})
    for t in store.find("task", scope=scope, limit=2000):
        if (p and t.get("project") == p["id"]) or c and t["client"] == c: w = [store.get(i) for i in t.get("needs") or []]; w = [x for x in w if x and x.get("status") not in ("done", "accepted", "yes")]; add(t["id"], t["title"], "done" if t.get("status") == "done" else "waits" if w else "open", t.get("due") or "", f"Waits for: {missions.name(w[0])}" if w else t.get("why") or "", t["id"], do=None if w or t.get("status") == "done" else "task_done")
    order = {"done": 0, "you": 1, "open": 2, "waits": 3}; T1 = [m for m in M if m["id"] in ("call", "page", "copy") or m["ref"] and m["ref"].startswith("decision")]; T2 = sorted((m for m in M if m not in T1), key=lambda m: (order[m["state"]], m["due"] or "9")); M = T1 + T2; nxt = next((m for m in M if m["state"] in ("you", "open")), None)
    return {"say": (f"{p['title'] if p else (site or {}).get('title') or c}: {sum(m['state'] == 'done' for m in M)} of {len(M)} done." + (f" Next: {nxt['title']}." if nxt else "")) if M else "Nothing is planned in this project yet.", "title": p["title"] if p else (site or {}).get("title") or c, "steps": M}


@tool("posts_calendar", "Show each post on its day and channel", AG, params={"client": T, "scope": T}, hear=[r"^(?:show|open)(?: me)? (?:the |my )?(?:campaign|post|content) calendar(?: (?:of|for) (?P<client>.+))?$"])
def posts_calendar(ctx, client="", scope="real"):
    D = [d for d in store.find("draft", scope=scope, type="post", limit=2000) if not client or d["client"] == client]; L = [{"id": d["id"], "title": d["title"], "text": d["text"][:300], "day": (d.get("when") or "")[:10], "time": store.nice(dt.datetime.fromisoformat(d["when"]), "%I:%M %p") if len(d.get("when") or "") > 10 else "", "platform": d["platform"], "handle": d.get("handle") or "", "status": "planned" if d["status"] == "draft" and d.get("when") else d["status"]} for d in D]; L.sort(key=lambda x: (x["day"] or "9", x["time"]))
    return {"say": f"{n_(len(L), 'post')}, {sum(x['status'] == 'planned' for x in L)} with a day." if L else "No post is written yet.", "posts": L, "today": str(dt.date.today())}
@tool("post_move", "Move a post to another day", AG, "write", {"post": T, "day": T}, need=["post", "day"])
def post_move(ctx, post, day):
    d = store.get(post)
    if not d or d.get("type") != "post": raise Refused("There is no such post.", "bad_input")
    if d["status"] == "posted": raise Refused("That one is already out.", "denied")
    try: x = dt.date.fromisoformat(day)
    except ValueError: raise Refused("Say the day like 2027-01-08.", "bad_input") from None
    old = d.get("when") or ""; d = store.put("draft", {"when": f"{x}{old[10:] if len(old) > 10 else 'T10:00'}"}, id=post, by="owner"); return {"say": f"{d['title']}: now on {nice_day(x)}. It is a plan: you post it yourself.", "post": d}


@tool("money_lines", "Open a payment total into the single payments behind it", "Markets and money", params={"month": T}, hear=[r"^(?:show|open|explain|break down)(?: me)? (?:the |my )?(?:payments?|payment total|invoice total|income)(?: (?:for|of|in) (?P<month>\d{4}-\d\d))?$"])
def money_lines(ctx, month=""):
    P = store.find("payment", scope="real", limit=100000); month = month or max((p["date"][:7] for p in P), default=str(dt.date.today())[:7]); G = {}
    for p in P:
        if p["date"].startswith(month): G.setdefault(p["currency"], []).append(p)
    row = lambda p: {"id": p["id"], "day": p["date"], "who": p.get("who") or p.get("name") or p.get("text") or p.get("title") or "Payment", "cents": p["cents"], "fee": p.get("fee") or 0, "status": p["status"], "from": p.get("file") or p["source"], "ref": p.get("ref") or p.get("key") or ""}
    S = [{"currency": u, "in": sum(p["cents"] for p in L if p["cents"] > 0 and p["status"] == "settled"), "out": sum(p["cents"] for p in L if p["cents"] < 0 and p["status"] == "settled"), "pending": sum(p["cents"] for p in L if p["status"] == "pending"), "lines": [row(p) for p in sorted(L, key=lambda p: p["date"])]} for u, L in G.items()]; m = lambda c, u: f"{'-' if c < 0 else ''}{'$' if u == 'USD' else u + ' '}{abs(c) / 100:,.2f}"
    nice = f"{dt.date.fromisoformat(month + '-01'):%B %Y}"; return {"say": " ".join(f"{nice}: {m(g['in'], g['currency'])} came in, from {n_(sum(x['cents'] > 0 and x['status'] == 'settled' for x in g['lines']), 'payment')}." for g in S) or f"No payments are read for {nice}.", "month": month, "groups": S}


@tool("runs_line", "Show what ran by itself, what is next and what was missed", "Planning", params={"days": {"type": "integer", "minimum": 1, "maximum": 14}}, hear=[r"^(?:show|open)(?: me)? (?:the |my )?(?:scheduled runs|run history|schedule timeline|automation timeline)$", r"^what ran (?:by itself|overnight|last night)$"])
def runs_line(ctx, days=2):
    now, R = time.time(), []; L = [m for m in store.find("mission", limit=2000) if m["source"] == "schedule"]
    for s in store.find("schedule", limit=200):
        for m in L:
            if not str(m.get("key") or "").startswith(s["id"] + ":") or m["made"] < now - days * 86400: continue
            t = int(m["key"].rsplit(":", 1)[1]); late = m["made"] - t > 3600; R.append({"at": t, "ran": m["made"], "title": s["title"], "state": "missed" if late else {"done": "done", "partly": "gaps", "failed": "failed"}.get(m["status"], "running"), "say": (f"The computer was off then. It ran once, {store.nice(dt.datetime.fromtimestamp(m['made']), '%a %I:%M %p')}" + (f"; {m['late']} set times were missed in all" if isinstance(m.get("late"), int) and m["late"] > 1 else "") + ".") if late else (m.get("answer") or m.get("why") or "").split("\n")[0][:160], "result": m["status"], "mission": m["id"]})
        if s["on"] and (n := missions.coming(s["when"], now)): R.append({"at": n, "title": s["title"], "state": "next", "say": "", "schedule": s["id"]})
    R.sort(key=lambda x: x["at"]); bad = sum(x["state"] == "missed" for x in R); nx = next((x for x in R if x["state"] == "next"), None)
    return {"say": f"{n_(sum(x['state'] in ('done', 'gaps') for x in R), 'run')} done" + (f", {bad} missed and caught up once" if bad else "") + "." + (f" Next: {nx['title']}, {store.nice(dt.datetime.fromtimestamp(nx['at']), '%a %I:%M %p')}." if nx else ""), "now": now, "runs": R}


@tool("cost_lines", "Show which AI each mission used and what it really cost", ME, params={"mission": T}, hear=[r"^(?:show|open)(?: me)? (?:the )?(?:ai )?cost(?:s| breakdown)?(?: by mission)?$", r"^what did (?:the ai|that|it|(?:this|that|the) mission) cost(?: me)?$"])
def cost_lines(ctx, mission=""):
    L = []
    for m in ([plans.get(mission)] if mission else store.find("mission", limit=300)):
        A = []
        for s in m["steps"]:
            o = s.get("out") or {}; u = o.get("usage"); ai = (tools.TOOLS.get(s["tool"]) or {}).get("group") == "AI collaboration" or o.get("model") or "cost" in o
            if not ai or not (o or s["tries"]): continue
            c = o.get("cost"); plan_ = o.get("route") in ("codex", "mock", "claude") and c is None; ut = u if isinstance(u, dict) else {}
            A.append({"step": s["say"] or s["tool"], "model": o.get("model") or "not reported", "in": ut.get("input_tokens"), "out": ut.get("output_tokens"), "cost": c if isinstance(c, (int, float)) and not isinstance(c, bool) else None, "how": "paid" if isinstance(c, (int, float)) and c else "nothing" if c == 0 or plan_ else "unknown"})
        if A: k = [a["cost"] for a in A if a["cost"] is not None]; L.append({"id": m["id"], "title": m["title"], "at": m["made"], "uses": A, "usd": round(sum(k), 4), "unknown": sum(a["how"] == "unknown" for a in A)})
    t, un, s = sum(x["usd"] for x in L), sum(x["unknown"] for x in L), missions.spent(); return {"say": (f"${t:.2f} on record for {n_(len(L), 'mission')}" + (f", and {n_(un, 'use')} with unknown cost: that is not zero, nobody told me the price" if un else "") + ".") if L else "No mission used an AI that costs anything.", "missions": L, "usd": round(t, 4), "unknown": un, "today": s, "limit": missions.limits()["usd"]}


# ------------------------------------------------------------------ trading, looked at only: a day step by step, who hangs on which price, why a simulated order would be stopped
def _trade():
    try: from friday import book, checks, journal, venues; return book, checks, journal, venues
    except ImportError as e: raise Refused(f"The trading part needs the Python package {e.name or 'pandas'} here.", "not_ready") from None
SAYS = {"quote": "Price", "decision": "Signal", "skip": "Left out", "risk": "Check", "order": "Order", "ack": "Order taken", "reject": "Order refused", "cancel": "Order cancelled", "fill": "Fill", "close": "Booked", "settle": "Settled", "position": "The broker says what is held", "balance": "Balance", "down": "Connection lost", "up": "Connection back", "restart": "Restart", "beat": "Alive", "manual": "By hand", "report": "Report"}
def knew(past, e):
    """what a bot had in front of it at one signal: the price and how old it was, the checks, what was held. `past` is cut by the caller to what was known at that second: nothing later can get in here"""
    B, C, _, V = _trade(); fut = V.get("futures"); g = lambda x: (V.get(x["venue"]).parse(x["instrument"]) or {}).get("group") or x["instrument"]; late = [x for x in past if x["type"] == "quote" and g(x) == g(e)]; q = max(late, key=lambda x: x["at"], default=None); lim = C.LIMITS["quote_gap_s"]; cut = next((x for x in reversed(past) if x["type"] in ("down", "up") and x["by"] == "feed" and (not q or x["at"] > q["at"])), None)
    risk = [x for x in past if x["type"] == "risk" and x["decision"] and x["decision"] == e["decision"]]; ok, why = B.position_known(past, e["env"], e["acct"]); P = B.book([x for x in past if x["env"] == e["env"] and x["acct"] == e["acct"]])["positions"]; held = [{"what": k[2], "qty": p["qty"]} for k, p in P.items() if k[2] and p["qty"]]; age = q and round(e["at"] - q["at"])
    return {"price": q and {"value": q["data"].get("last") or q["data"].get("price"), "at": q["at"], "age": age, "old": age > lim and fut.open_at(q["at"] + 60), "source": q["source"]}, "cut": (cut["data"].get("why") or "the connection was lost") if cut and cut["type"] == "down" else "", "checks": [{"name": x["data"].get("check") or "Check", "ok": x["data"].get("ok"), "why": x["data"].get("why") or ""} for x in risk], "held": held, "sure": ok, "unsure": why, "from": len(past)}
@tool("trade_steps", "Go through the recorded events of a trading day one by one, and what the bot knew at each signal", "Markets and money", params={"day": T, "acct": T, "scope": T, "look": T}, hear=[r"^(?:show|replay|open|go through)(?: me)? (?:the |every |all )?(?:trading |bot'?s? )?(?P<look>decisions|signals)(?: (?:of|for|on) (?:the |that )?(?:last )?(?:day|(?P<day>\d{4}-\d\d-\d\d)))?$", r"^what (?:did|does) (?:the |my )?bots? (?P<look>know|see)(?: (?:at|for|before|when) .+| then)?$", r"^(?:step|go|scrub) through (?:the )?(?:trading )?day(?: (?:of |on )?(?P<day>\d{4}-\d\d-\d\d))?$", r"^(?:show|open)(?: me)? (?:the )?trading replay(?: (?:of|for|on) (?P<day>\d{4}-\d\d-\d\d))?$"])
def trade_steps(ctx, day="", acct="", scope="real", look=""):
    B, _, J, V = _trade(); whole = J.load(scope); E = [e for e in whole if (not acct or e["acct"] in ("", acct))]; day = day or max((e["session"] for e in E if e["type"] == "fill" and e["session"]), default="") or max((e["session"] for e in E if e["session"]), default=""); E = sorted((e for e in E if e["session"] == day), key=lambda e: (e["at"], B.TURN.get(e["type"], 1)))[:400]
    if not E: raise Refused("There is no recorded trading day here. Say: check trading.", "not_ready")
    out = []
    for i, e in enumerate(E):
        d = e["data"]; P = B.book(E[:i + 1])["positions"] if e["type"] in ("fill", "position", "settle", "down", "restart") or not i else None; pos = out[-1]["held"] if P is None else [{"acct": k[1], "what": k[2], "qty": p["qty"], "avg": round(p["avg"], 2), "usd": round(p["usd"], 2), "known": p["state"] == "known"} for k, p in P.items() if k[2]]
        t = f"{d.get('side', '')} {d.get('qty', '')} at {d.get('price')}" if e["type"] == "fill" else f"{d.get('side', '')} {d.get('qty') or ''}" + (f", entry {d['entry']:,}" if isinstance(d.get("entry"), (int, float)) else f", entry {d['entry']}" if d.get("entry") else "") + (f", stop {d['stop']:,}" if isinstance(d.get("stop"), (int, float)) else f", stop {d['stop']}" if d.get("stop") else "") if e["type"] in ("decision", "order") else f"{d.get('last') or d.get('price') or ''}" if e["type"] == "quote" else f"{d.get('check', '')}: {d.get('why', '')}" if e["type"] == "risk" else str(d.get("why") or d.get("usd") or d.get("qty") or "")
        out.append({"id": B.eid(e), "at": e["at"], "seen": e.get("seen"), "type": e["type"], "say": SAYS.get(e["type"], e["type"]), "text": " ".join(t.split()), "acct": e["acct"], "bot": e["bot"], "by": e["by"], "source": e["source"], "env": e["env"], "ok": d.get("ok"), "held": pos, **({"decision": e["decision"], "why": d.get("why") or "", "knew": knew([x for x in whole if max(x["at"], x.get("seen") or 0) <= e["at"] and x["id"] != e["id"]], e)} if e["type"] in ("decision", "skip") else {})})
    f = sum(x["type"] == "fill" for x in out); S = [i for i, x in enumerate(out) if "knew" in x]; no = sum(out[i]["type"] == "skip" for i in S)
    if look and not S: raise Refused(f"No signal is on record for {nice_day(dt.date.fromisoformat(day))}.", "not_ready")
    return {"say": f"{nice_day(dt.date.fromisoformat(day))}: " + (f"{n_(len(S), 'signal')}, {len(S) - no} taken, {no} left out. Each one shows only what was known at that second. " if look else f"{n_(len(out), 'event')} on record, {n_(f, 'fill')}. ") + "This only looks: nothing is traded.", "day": day, "steps": out, "signals": S, "at": S[0] if look else len(out) - 1}


@tool("feed_view", "Show which bots hang on which price feed, and who is hit when one stands still", "Markets and money", params={"scope": T, "now": {"type": "number"}}, hear=[r"^(?:show|open)(?: me)? (?:the )?(?:bot health|price feeds?|feed health)$", r"^which bots (?:hang on|use|depend on) (?:which|the|this) (?:price )?feed$"])
def feed_view(ctx, scope="real", now=None):
    _, C, J, V = _trade(); now = now or time.time(); E = J.load(scope); c = C.Ctx(E, now, "live", None); F, hit = {}, set()
    for e in E:
        if e["type"] == "quote": k = (e["instrument"], e["source"]); F[k] = e if k not in F or e["at"] > F[k]["at"] else F[k]
    off = {(e["instrument"], e["source"]): e for e in sorted((e for e in E if e["type"] in ("down", "up") and e["by"] == "feed"), key=lambda e: e["at"])}; L = []
    for (i, s), e in F.items():
        age = now - e["at"]; d = off.get((i, s)) or off.get(("", s)); cut = bool(d and d["type"] == "down" and d["at"] >= e["at"]); old = age > C.LIMITS["quote_gap_s"] and V.get(e["venue"]).open_at(int(now)); U = sorted(c.users(i)); bad = cut or old; hit |= set(U) if bad else set(); L.append({"feed": i, "source": s, "at": e["at"], "age": round(age), "state": "cut" if cut else "old" if old else "market closed" if age > C.LIMITS["quote_gap_s"] else "fresh", "bots": U})
    all_ = sorted({e["bot"] for e in E if e["bot"]}); bots = [{"name": b, "hit": b in hit, "feeds": [f["feed"] for f in L if b in f["bots"]]} for b in all_]; bad = [f for f in L if f["state"] in ("cut", "old")]
    if not L: raise Refused("There is no price feed on record here yet. Say: check trading.", "not_ready")
    return {"say": (f"{bad[0]['feed']} stands still: {', '.join(bad[0]['bots']) or 'no bot'} {'is' if len(bad[0]['bots']) == 1 else 'are'} hit. " if bad else "Every price feed on record is fresh or the market is closed. ") + f"{len(all_) - len(hit)} of {len(all_)} bots are not touched.", "feeds": sorted(L, key=lambda f: f["state"] not in ("cut", "old")), "bots": bots}


@tool("risk_check", "Say why a simulated order would be stopped, check by check. It never becomes an order", "Markets and money", params={"side": {"type": "string", "enum": ["buy", "sell"]}, "contracts": {"type": "integer", "minimum": 1, "maximum": 100}, "stop_points": {"type": "number", "minimum": 0, "maximum": 2000}, "acct": T, "room": {"type": "number"}, "scope": T}, hear=[r"^why would (?:a|an|the|this|my) (?:simulated )?(?P<side>buy|sell)(?: (?:of |order )?(?P<contracts>\d+)(?: micros?)?)?(?: with (?:a )?(?P<stop_points>\d+)[- ]points? stop)? (?:order )?be (?:blocked|stopped|refused)$"])
def risk_check(ctx, side="buy", contracts=1, stop_points=20.0, acct="sim-1", room=None, scope="real"):
    from friday import ROOT; import json
    B, C, J, V = _trade(); now = time.time(); E = J.load(scope); K = []; mine = [e for e in E if e["acct"] == acct]
    add = lambda name, ok, say, miss="": K.append({"name": name, "ok": ok, "say": say, "missing": miss})
    try: off = json.loads((ROOT / "trading_off.json").read_text("utf-8")); on = str(dt.date.today()) < off["until"]; add("Trading switch", not on, f"Trading is off by your own word until {nice_day(dt.date.fromisoformat(off['until'][:10]))}." if on else "Trading is not paused.")
    except (OSError, ValueError, KeyError): add("Trading switch", None, "I cannot read the pause file, so this counts as stopped.", "the pause file")
    q = max((e for e in E if e["type"] == "quote" and e["instrument"].lstrip("M").startswith("NQ")), key=lambda e: e["at"], default=None); age = q and now - q["at"]; add("Price age", None if not q else age <= C.LIMITS["quote_gap_s"], "There is no NQ price on this computer." if not q else f"The newest price is {age / 60:.0f} minutes old; the limit is {C.LIMITS['quote_gap_s'] // 60}.", "" if q else "a live price")
    env = mine[-1]["env"] if mine else "sim"; P = [p for (_, a, _i), p in B.book(mine)["positions"].items() if a == acct]; said = any(e["type"] in ("position", "fill") for e in mine); known, why = B.position_known(E, env, acct)
    if not said: add("Position", None, f"Nobody has said what {acct} holds now. Without that the size of the risk is unknown.", f"the open position of {acct}")
    elif not known: add("Position", None, f"What {acct} holds is unknown: {why}.", f"the open position of {acct}")
    else: h = sum(p["qty"] for p in P); same = h * (1 if side == "buy" else -1); add("Position", same <= 0, f"{acct} already holds {abs(h)} {'long' if h > 0 else 'short'}: this would add to it." if same > 0 else f"{acct} holds {'nothing' if not h else f'{abs(h)} the other way'}.")
    risk = contracts * stop_points * 2; r = room if room is not None else next((e["data"].get("room") for e in sorted(mine, key=lambda e: -e["at"]) if e["type"] == "balance" and e["data"].get("room") is not None), None)
    if not stop_points: add("Stop", False, "There is no stop. An order without a stop is never allowed.")
    add("Room", None if r is None else risk <= r * .4, f"It risks ${risk:,.0f} ({contracts} micro x {stop_points:g} points x $2)." + (" How much the account may still lose is not on record." if r is None else f" The account has ${r:,.0f} of room; at most 40% of it (${r * .4:,.0f}) goes on one trade."), "" if r is not None else f"the room of {acct}")
    bad, miss = [k for k in K if k["ok"] is False], [k["missing"] for k in K if k["missing"]]
    return {"say": ("Stopped. " if bad or miss else "It would pass every check. ") + (f"{n_(len(bad), 'check')} failed: {', '.join(k['name'].lower() for k in bad)}. " if bad else "") + (f"Missing: {', '.join(miss)}." if miss else "") + " Simulated only.", "order": {"side": side, "contracts": contracts, "stop_points": stop_points, "acct": acct}, "risk": risk, "checks": K, "blocked": bool(bad or miss), "missing": miss}


# ------------------------------------------------------------------ a free day at a glance, and more ways to say what is already here
@tool("day_free", "Show when you are free on a day and the best stretch for focus", "Planning", params={"day": T}, hear=[r"^when am i (?:free|open|available)(?: on)?(?: (?P<day>today|tonight|tomorrow|(?:next |this )?\w+day|\d{4}-\d\d-\d\d))?$", r"^(?:am i|do i have (?:any )?(?:free )?time) (?:free )?(?:on )?(?P<day>today|tomorrow|(?:next |this )?\w+day)$"])
def day_free(ctx, day=""):
    from . import tools_accounts as A
    a = A._day("today" if day == "tonight" else day or "today"); now = A._now(); b = a + dt.timedelta(1); ev = A.between(a, A._day((a.date() + dt.timedelta(1)).isoformat())); n = (a.date() - now.date()).days
    if not ev and not A._seen(): return {"say": "No calendar has been read on this computer yet.", "route": "page", "events": [], "day": str(a.date())}          # the Planner on this page knows more
    F = [(max(s, a.timestamp()), e) for s, e in A.free(30, max(1, n + 1), weekend=True) if a.timestamp() <= s < b.timestamp()] if n >= 0 else []; t = lambda x: f"{(d := dt.datetime.fromtimestamp(x)).hour % 12 or 12}:{d:%M %p}"; best = max(F, key=lambda f: (min(3 * 3600, f[1] - f[0]), -f[0]), default=None); w = near_day(str(a.date())); w = w[:1].upper() + w[1:]
    return {"say": (f"{w}: free " + " and ".join(f"{t(s)} to {t(e)}" for s, e in F[:4]) + "." + (f" Best for focus: {t(best[0])}." if len(F) > 1 and best[1] - best[0] >= 3600 else "") if F else f"{w}: nothing free of half an hour or more between 9 AM and 6 PM."), "events": ev, "free": [{"start": A._iso(s), "end": A._iso(e)} for s, e in F], "day": str(a.date())}


tools.also("risk_check", r"^why would (?:a|an|the|this|my|that)?\s?(?P<contracts>\d+)[ -](?:micros?|mnq|contracts?)(?: (?:long|short))?(?: (?:order|trade))? be (?:blocked|stopped|refused)$", r"^(?:check|explain|show)(?: me)? the risk (?:of|for|on) (?:a |an )?(?P<contracts>\d+)[ -]?(?:micros?|mnq|contracts?)?(?: (?:long|short|order|trade))*(?: with (?:a )?(?P<stop_points>\d+)[- ]points? stop)?$", r"^(?:show|explain)(?: me)? the risk check$")
tools.also("meeting_ready", r"^(?:prepare|prep)(?: me)?(?: for)? (?:the |my |tomorrow'?s |today'?s )?(?!call |meeting )(?P<event>.+? (?:call|meeting|appointment))(?: with (?P<who>[\w .'&-]+))?$")


# ------------------------------------------------------------------ where the windows would stand, before one of them moves
@tool("layout_preview", "Show in small where the windows would stand, before one of them moves", "Mac and Olympus", "read", {"name": T, "windows": {"type": "array"}}, ready=hands.ready, hear=[r"^(?:show|preview|draw)(?: me)? (?:the |my |a )?(?:(?P<name>.+?) )?(?:window |work )?(?:layout|arrangement)(?: (?:first|before (?:you|anything|it) (?:moves?|move it|apply it)))?$", r"^(?:preview|show me) (?:the |my )?windows (?:for|as) (?:the |my |a )?(?P<name>.+)$"])
def layout_preview(ctx, name="", windows=None):
    """the same plan windows_group and workspace_open use; only read here, nothing is placed"""
    from . import tools_desk as K
    name = re.sub(r"\b(?:window|work)s?$", "", name or "").strip() or "work"; W, D = [w for w in K.shown() if not K.OWN.search(w["title"])], hands.H.displays(); L = lambda t: next(iter(store.find("layout", limit=1, title=t)), None); work = L(f"workspace: {name}"); kept = L(name) or work; gone = []
    if not W and not kept: raise Refused("No window is open to arrange.", "bad_input")
    box = lambda win, /, **m: {k: win[k] for k in ("app", "x", "y", "w", "h", "min")} | {"id": K.key(win, W), "title": K.call_it(win)} | m; now = [box(x) for x in W]; then = {x["id"]: dict(x) for x in now}
    if kept and not windows:
        for g in kept["windows"]:
            x = next((x for x in W if x["app"] == g["app"] and K.bare(x["title"]) == g["title"]), None) or next((x for x in W if x["app"] == g["app"] and g["doc"] and x["doc"] == g["doc"]), None)
            if not x: gone.append(g["title"] or g["app"]); continue
            d = K.on(g, D) or next(d for d in D if d["main"]); then[K.key(x, W)] = box(x, **({k: g[k] for k in "xywh"} if K.on(g, D) else K.fit(g, d)), min=bool(work and kept is work and g["min"]))
    else:
        P = [K.one(w, W, "windows") for w in windows] if windows else sorted(W, key=lambda x: (x["min"], not x["front"])); P = P[:4]; d = K.on(P[0], D) or D[0]
        for x, b in zip(P, K.HALVES[len(P)]): then[K.key(x, W)] = box(x, **K.fit(x, d, b), min=False)
    then = list(then.values()); same = lambda a, b: all(a[k] == b[k] for k in ("x", "y", "w", "h", "min")); moves = sum(not same(a, b) for a, b in zip(now, then)); go = ("workspace_open", {"name": name}) if kept and kept is work else ("windows_group", {"name": name, **({"windows": windows} if windows else {})})
    return {"say": (f"{name[:1].upper() + name[1:]}: {n_(moves, 'window')} would move. Nothing has moved yet." if moves else f"{name[:1].upper() + name[1:]}: every window stands there already.") + (f" Not open: {', '.join(gone[:4])}." if gone else ""), "layout_of": name, "displays": D, "now": now, "then": then, "moves": moves, "missing": gone, "apply": {"tool": go[0], "args": go[1]}}
