"""The second half of the big jobs: an idea into something he can use, a broken page repaired in a copy, a week of mail caught up, an approved project handed over, back online after a break.
Each stands on records and on tools that were there already. What nobody checked is called open; nothing is sent, nothing goes live."""
import datetime as dt, io, json, pathlib, re, shutil, time, zipfile
from . import connections as C, context, missions, store, tools, tools_code as K, tools_mail as M, tools_research as R, web, when as clock
from .tools import Refused, tool
from .tools_flag import AG, DAY, MAYBE, ME, PLAN, PROJ, T, cut, fn, join, n_, nice, person, said

NUM = re.compile(r"\$\s?\d[\d,.]*|\b\d[\d,.]*\s?%|\b\d{1,3}(?:,\d{3})+\b|\b(?:must|may not|no longer|required?|not allowed|refund|cancel(?:led|lation)?|per (?:month|year|week|user))\b", re.I)
PRICE = re.compile(r"\$\s?\d[\d,]*(?:\.\d\d)?(?:\s?(?:/|per|a)\s?(?:month|mo|year|yr|user|seat|week|hour|page|site))?", re.I)
stem = lambda t: re.sub(r"\W+", " ", t.lower()).strip()


# ------------------------------------------------------------------ an idea into something he can use
def about(idea):
    """(the record he means or None, a name for it, his own words about it)"""
    r = None if len(R.bag(re.sub(r"\b(?:business )?idea\b", "", idea))) > 1 else R.it("", ("note", "research", "campaign", "project"), "idea")[0]
    return r, (r["title"] if r else idea.strip(" .")), str((r or {}).get("text") or (r or {}).get("notes") or "")
def lines_of(s, words):
    """the few sentences of a source that carry a number or a rule, those about the idea first"""
    L = [x for x in said(s.get("text")) if NUM.search(x) and 15 < len(x) < 320]; return sorted(L, key=lambda x: -len(words & R.bag(x)))[:3]
@tool("idea_desk", "Turn an idea into something usable: pages read today, choices side by side, what is only assumed, a report and the first small test", "Research", "write", {"idea": T}, hear=[r"^research (?P<idea>.+?) and (?:give|bring|hand|make) me (?:something|anything) (?:that )?(?:i can (?:really )?use|useful|usable).*$"])
def idea_desk(ctx, idea="this idea"):
    from . import brain
    r, name, own = about(idea); test = fn("idea_test")(ctx, idea=idea if r is None else "this idea"); W = R.bag(f"{name} {own}")
    n = store.put("research", {"title": f"Idea: {name}", "question": f"Is {name} worth building?", "status": "open", "gaps": []}, key=f"idea:{stem(name)}", by=ctx["agent"]); store.meta("research_now", n["id"]); no = []
    a = brain.ask(f"Find current public pages about this: {store.clean(name)}. I need prices, rules, terms and who already offers it. Link each page.", ctx["agent"], {"kind": "web"})
    for x in [s for s in a.get("sources") or [] if str(s.get("url", "")).startswith("http")][:6]:
        try: fn("source_keep")(ctx, x["url"], about=name)
        except Refused as e: no.append(f"{web.host(x['url'])}: {str(e).rstrip('.')}")
    S = list({s["id"]: s for s in [*store.linked(n["id"], kind="source"), *[s for s in store.find("source", scope="real", limit=2000) if len(W & R.bag(f"{s['title']} {s.get('about', '')}")) >= 2]] if not s["gone"]}.values())[:8]
    if not S: return {"say": f"I could read no page about {name}" + (f" ({join(no[:3])})" if no else ": no AI with web search is connected here") + f", so there is no report. What you can do today without one: {test['say']} Or give me an address: keep it as a source.", "sources": [], "experiment": test["id"], "report": None}
    F = []
    for s in S:
        for x in lines_of(s, W):
            if y := next((f for f in F if set(re.findall(r"\d[\d,.]*", f["text"])) == set(re.findall(r"\d[\d,.]*", x)) and len(R.bag(f["text"]) & R.bag(x)) >= max(3, len(R.bag(x)) * 2 // 3)), None): y["on"] = list(dict.fromkeys([*y["on"], s["id"]]))
            else: F.append({"text": x, "on": [s["id"]], "state": "stands"})
    F = sorted(F, key=lambda f: -len(f["on"]))[:12]; by = {s["id"]: s for s in S}; P = [(s, list(dict.fromkeys(re.sub(r"\s+", " ", p) for p in PRICE.findall(s.get("text") or "")))[:4]) for s in S]; P = [(s, p) for s, p in P if p]
    try: open_ = [h["text"] for h in fn("plan_risks")(ctx, r["title"])["items"] if not h["evidence"]] if r and own else []
    except Refused: open_ = []
    open_ = list(dict.fromkeys([*open_, *[x for x in said(own) if MAYBE.search(x)]]))[:5] or [f"People who have the problem would pay for {name}. No page can tell us that; only the test can."]
    old = [s for s in S if not R.when_of(s)]; link = lambda i: f"[{by[i]['title']}]({R.url_say(by[i])})"; e = store.get(test["id"])
    text = f"# {name}\n\n## What the pages say (read {nice(dt.date.today())})\n" + ("\n".join(f"- {f['text']} {', '.join(map(link, f['on']))}" for f in F) or "- No page gave a number or a rule.") + ("\n\n## Side by side\n| Who | Prices on the page | Page from |\n|---|---|---|\n" + "\n".join(f"| {link(s['id'])} | {', '.join(p)} | {R.when_of(s) or 'no date'} |" for s, p in P) if P else "") + "\n\n## Only assumed so far\n" + "\n".join(f"- {x}" for x in open_) \
        + f"\n\n## The first test\n- Ask: {e['ask']}\n- Counts as yes: {e['counts']}\n- Go on at {e['yes_if']} of {e['of']}; stop when {e['no_if']}\n- {e['days']} days, at most ${e['most']}" + (f"\n\n## Not read\n" + "\n".join(f"- {x}" for x in no) if no else "")
    b = store.put("brief", {"title": f"Research: {name}", "text": text, "type": "research", "links": [R.url_say(s) for s in S if s.get("url")], "conclusions": F, "experiment": e["id"]}, key=f"idea:{stem(name)}", by=ctx["agent"]); [store.link(b["id"], s["id"], "source") for s in S]; again = fn("recheck_later")(ctx, what=b["title"], when="next month")
    return {"say": f"{name}: {n_(len(S), 'page')} read today, {n_(len(F), 'finding')}, each with its link. " + (f"Prices: {'; '.join(cut(s['title'], 40) + ' ' + p[0] for s, p in P[:3])}. " if P else "No page shows a price. ") + f"Only assumed: {cut(open_[0], 140)} " + (f"No date on {join(cut(s['title'], 40) for s in old[:2])}. " if old else "") + f"First test: {e['ask']}, go on at {e['yes_if']} of {e['of']}, {e['days']} days, at most ${e['most']}. " + (f"Not read: {join(no[:2])}. " if no else "") + "I read the pages again next month and mark a finding whose page has changed.", "report": b["id"], "sources": [s["id"] for s in S], "findings": F, "assumed": open_, "experiment": e["id"], "recheck": again["id"]}


def restate(of, news):
    """pages changed or gone -> which findings of the report no longer stand. news: {address: today's text, or None when it is gone}. The report's own words stay as they were"""
    b = store.get(of); hit = []
    if not b or not b.get("conclusions"): return ""
    for f in b["conclusions"]:
        L = [s for i in f["on"] if (s := store.get(i)) and s.get("url") in news]; gone = [s for s in L if news[s["url"]] is None or stem(f["text"]) not in stem(news[s["url"]])]
        if gone: hit.append(f); f.update(state="look again" if len(gone) == len(f["on"]) else "one source left it", why=f"{gone[0]['title']} " + ("is gone" if news[gone[0]["url"]] is None else "no longer says this"))
    if hit: store.put("brief", {"conclusions": b["conclusions"]}, id=b["id"], by="jarvis")
    n = len(b["conclusions"]) - len(hit); return (f" That touches {n_(len(hit), 'finding')}: " + " ".join(f"“{cut(f['text'], 110)}” {f['why']}." for f in hit[:3]) + " Do not build on it before you have looked." if hit else " No finding of the report hangs on what changed.") + (f" {n_(n, 'other finding')} still stand{'s' * (n == 1)}." if hit and n else "")
R.AFTER = restate


# ------------------------------------------------------------------ a broken page, repaired in a copy
SEE = '''import sys, unittest
sys.path[:0] = [".", "tests"]
s = unittest.defaultTestLoader.loadTestsFromName("%s"); r = unittest.TestResult(); s.run(r); B = r.failures + r.errors
if B:
    L = B[0][1].strip().split("\\n"); P = [x.strip() for x in L if x.strip().startswith('File "')]; H = [x for x in P if "/tests/" not in x and "unittest" not in x and "/lib/" not in x] or P; at = H[-1].split('"') if H else ["", "", ""]
    print("STEP %s | " + next((x.strip() for x in reversed(L) if "Error" in x), L[-1])[:160].replace("|", "/") + " | " + at[1].replace("\\\\", "/").split("/")[-1] + ":" + (at[2].split("line ")[-1].split(",")[0] if len(at) > 2 else "1"))
else: print("STEP %s | right")
print("WANT right")
'''
PAGE = r"dashboard|page|site|website|app|screen|board|report|form|menu|list"
def shown(d, page):
    """a page as the lines a visitor reads"""
    f = pathlib.Path(d) / page; return [l.strip() for l in re.sub(r"[ \t]+", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>|<[^>]+>", "\n", f.read_text("utf-8", "replace"))).split("\n") if l.strip()] if f.is_file() else []
@tool("page_rescue", "Find why a page or a program is broken, repair it in a trial copy, and keep other faults apart", PROJ, "write", {"what": T, "project": T}, ready=K.ready, hear=[rf"^(?:fix|repair|rescue) (?:the |my |this |our )?(?P<what>broken (?:[\w-]+ )?(?:{PAGE})|(?:[\w-]+ )?(?:{PAGE}) (?:that|which) .+)$"])
def page_rescue(ctx, what="the broken page", project=""):
    p, f = K.cur(project); r = K.baseline(ctx, p, f); bad = [(n, c["why"].get(n, "")) for c in r["checks"] for n in c["fails"]]; W = {w[:6] for w in K.words(what)} - {"broken", "that", "which", "does", "not", "the"}
    if not bad: raise Refused(f"Every test of {p['title']} passes, so nothing here shows me the fault. What do you see on it, and what should be there?", "not_ready", slot="what", want="text", args={"project": project})
    def body(n):
        x = next((q for q in K.files(f, {".py"}) if K.istest(q) and pathlib.PurePosixPath(q).stem in n.split(".")), ""); t = K.body(f, x) if x else ""; m = re.search(rf"def {re.escape(n.split('.')[-1])}\b[\s\S]*?(?=\n    def |\nclass |\Z)", t); return f"{x} {m[0] if m else t}"
    mark = lambda n, why: sum(w in f"{n} {why} {body(n)}".lower() for w in W); mine = max(bad, key=lambda b: mark(*b)); short = lambda n: n.split(".")[-1].removeprefix("test_").replace("_", " ")
    if not mark(*mine): raise Refused(f"{n_(len(bad), 'test fails', 'tests fail')}, but none is about {what.removeprefix('broken ')}: {join(short(n) for n, _ in bad[:3])}. What do you see on it, and what should be there?", "not_ready", slot="what", want="text", args={"project": project})
    rest = [store.put("bug", {"title": f"{short(n)} fails", "status": "seen", "project": p["id"], "why": why, "test": n, "steps": [], "first": None}, key=f"seen:{p['id']}:{n}", client=p["client"], by=ctx["agent"]) for n, why in bad if n != mine[0]]
    t = K.begin(ctx, p, f, f"see {what}"); d = K.path(t); full = mine[0]; s = SEE % (full, short(full), short(full)); K.change(t, [{"file": "repro_bug.py", "old": "", "new": s}]); L, w = K.trace(K.execute(["python3", "repro_bug.py"], d, 60)[1]); i = K.firstbad(L, w)
    if i is None: raise Refused(f"The test fails when all run together, but “{short(full)}” alone is right. So something before it leaves a mess behind. I changed nothing.", "failed")
    place = L[i][2]; x, _, ln = place.partition(":")
    if K.istest(f"tests/{x}") and (y := next((q for q in K.files(f, {".py"}) if q.split("/")[-1] == x), "")):      # the check itself failed: the place is the thing it asked, not the line of the check
        C_ = set(re.findall(r"(\w+)\(", K.body(f, y).split("\n")[int(ln) - 1])); place = next((f"{q}:{k}" for q in K.files(f, {".py"}) if not K.istest(q) for m, k in K.names(K.body(f, q)) if m in C_), place); L[i] = (*L[i][:2], place)
    b = store.put("bug", {"title": f"{what}: {short(full)}", "status": "open", "project": p["id"], "script": s, "steps": L, "want": w, "first": i, "test": full, "others": [x["id"] for x in rest]}, key=f"bug:{p['id']}:{K.slug(full)}", client=p["client"], by=ctx["agent"]); K.git(f, "worktree", "remove", "--force", str(d), ok=False)
    apart = f" Kept apart, not part of this: {join(x['title'] for x in rest[:3])}." if rest else ""; seen = f"I see it. {short(full)[0].upper() + short(full)[1:]}: {L[i][1]}" + (f", at {place}" if place else "") + "."
    try: x = K.bug_fix(ctx, b["title"], p["title"])
    except Refused as e:
        if e.kind != "not_ready": raise
        return {"say": f"{seen} {e}{apart}", "bug": b["id"], "others": [x["id"] for x in rest], "place": place}
    tr = store.get(x["trial"]); T_ = K.path(tr); views = [q for q in x["files"] if q.endswith((".html", ".htm"))]; diff = [{"page": v, "before": [l for l in shown(f, v) if l not in shown(T_, v)][:4], "after": [l for l in shown(T_, v) if l not in shown(f, v)][:4]} for v in views]
    look = "".join(f" On {q['page']} it said “{cut(' '.join(q['before']) or 'nothing', 60)}” and says “{cut(' '.join(q['after']) or 'nothing', 60)}” now." for q in diff if q["before"] or q["after"]); store.put("bug", {"difference": diff}, id=b["id"])
    return {**x, "say": f"{seen} {x['say']}{look}{apart}", "bug": b["id"], "others": [y["id"] for y in rest], "place": place, "difference": diff}


# ------------------------------------------------------------------ a week of mail
def since_(text):
    m = re.search(r"\b(\d+|a|an|one|two|three|four|five|six|ten)?\s*(day|week|month)s?\b", text or "", re.I); n = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "ten": 10}.get((m[1] or "a").lower(), 0) or int(m[1]) if m else 1; return n * {"day": 1, "week": 7, "month": 30}[(m[2] if m else "week").lower()]
def answered(d, L):
    """the conversation in which the person of this waiting draft has already written back since it was planned, or None. An automatic receipt does not count"""
    to = str(d.get("to") or "").lower(); return next((t for t in L if to and not t["last"]["mine"] and not t["last"]["bulk"] and not M.AUTO.search(t["last"]["text"]) and t["last"]["at"] > d["made"] and to in {x.lower() for x in t["who"]}), None)
@tool("week_back", "Catch up after time away: conversations by project, what was decided, answers prepared, promises that are late; planned follow-ups stop where they already answered", PLAN, "write", {"away": T}, hear=[r"^(?:help me |let me |please )?(?:to )?(?:catch|get) (?:me )?(?:up|back in)(?: on (?:my )?(?:mail|e-?mail|inbox|everything))? after (?P<away>.+?)(?: away| off| out)?$", r"^i(?:'m| am) back (?:from|after) (?P<away>.+)$"])
def week_back(ctx, away="a week"):
    t0 = time.time() - since_(away) * DAY; A_ = M.threads(); L = [t for t in A_ if t["last"]["at"] >= t0 and not t["last"]["bulk"]]; stop, made, G = [], [], {}
    for d in M.drafts():
        if (d.get("due") or d.get("step") in ("follow-up", "followup", "nudge", "day3", "day7")) and (t := answered(d, A_)): store.put("draft", {"status": "stopped", "why": [f"{M.who(t['last'])} answered on {nice(dt.date.fromtimestamp(t['last']['at']))}"]}, id=d["id"], by=ctx["agent"]); stop.append((d, t))
    quiet = sum(M.quiet(t) for t in A_); names = {p["client"]: p["title"] for p in reversed(store.find("project", scope="real", limit=500)) if p["client"]}
    for t in L: c = t["client"] or next((x["client"] for x in store.linked(t["id"]) if x["client"]), "") or next((x["client"] for x in store.find("contact", scope="real", limit=5000) if x["client"] and x.get("email", "").lower() in {y.lower() for y in t["who"]}), ""); G.setdefault(names.get(c) or (person(c) or {}).get("company") or "Everything else", []).append(t)
    need = [t for t in L if not t["last"]["mine"] and (("?" in M.own(t["last"]["text"])) or C.ASKS.search(M.own(t["last"]["text"])))]
    for t in need[:8]:
        try: made.append((t, M.mail_answer(ctx, t["id"])))
        except Refused: pass
    D = [d for d in store.find("decision", scope="real", limit=500) if d["made"] >= t0 and not d.get("guess")]; said_ = [(t, x) for t in L for m in t["msgs"] if m["at"] >= t0 and not m["bulk"] for x in M.lines(M.own(m["text"])) if M.SAID.search(x) and not M.MIGHT.search(x) and "?" not in x][:6]
    late = [x for x in store.find("task", scope="real", limit=5000) if x.get("status") not in ("done", "dropped") and x.get("due") and str(x["due"])[:10] < dt.date.today().isoformat()]
    late.sort(key=lambda x: str(x["due"])); gaps = sum(bool(r["missing"]) for _, r in made)
    text = "# While you were away\n" + "".join(f"\n## {g}\n" + "\n".join(f"- {t['title']} ({M.who(t['last'])}, {M.ago(t['last']['at'])})" + (" needs you" if t in need else "") for t in ts) + "\n" for g, ts in sorted(G.items(), key=lambda x: (x[0] == "Everything else", x[0]))) + "\n## Decided\n" + ("\n".join([f"- {d['title']}" for d in D] + [f"- {cut(x, 160)} ({M.who(t['last'])}, {t['title']})" for t, x in said_]) or "- Nothing was decided.") + "\n\n## Late\n" + ("\n".join(f"- {x['title']}, was due {str(x['due'])[:10]}" for x in late) or "- Nothing is late.")
    say_ = [cut(x, 90).rstrip(".") for x in [*[d["title"] for d in D], *[x for _, x in said_]]]
    b = store.put("brief", {"title": f"Back after {away}", "text": text, "type": "catch up"}, key=f"back:{dt.date.today()}", by=ctx["agent"])
    return {"say": (f"{n_(len(L), 'conversation')} in {n_(len(G), 'group')}: {join(f'{g} {len(ts)}' for g, ts in list(G.items())[:4])}. " if L else "No conversation came in" + ("" if A_ else ", because no mailbox is read here yet") + ". ") + (f"{n_(len(need), 'person waits', 'people wait')} for you; {n_(len(made), 'answer')} prepared" + (f", {gaps} with a gap only you can fill" if gaps else "") + ". " if need else "Nobody waits for an answer. ") + (f"Decided: {join(say_[:3])}. " if D or said_ else "")
        + (f"Late: {join(x['title'] for x in late[:3])}. " if late else "Nothing is late. ") + "".join(f"The follow-up to {M.who(t['last'])} is stopped: they already answered. " for d, t in stop[:3]) + (f"{n_(quiet, 'reminder')} ended the same way. " if quiet else "") + "Nothing was sent.", "groups": {g: [t["id"] for t in ts] for g, ts in G.items()}, "drafts": [r["draft"] for _, r in made], "stopped": [d["id"] for d, _ in stop], "late": [x["id"] for x in late], "decided": [d["id"] for d in D], "brief": b["id"]}


# ------------------------------------------------------------------ the approved project, handed over
def rights(a): r = str(a.get("rights") or "").strip(); return bool(r) and not re.search(r"\b(?:unknown|unclear|ask|missing|not sure|todo|\?)", r, re.I)
@tool("project_hand", "Pack an approved project for the client: the page, its tests, the rights, how to put it online, the invoice draft; a picture without rights stays out", PROJ, "write", {"project": T}, hear=[r"^(?:finish|hand ?over|deliver|wrap up|close out) (?:the |this |my )?(?P<project>.*?)\s*(?:approved )project$", r"^(?:finish|hand ?over|wrap up) (?:the )?approved (?P<project>.+?)(?: project)?$"])
def project_hand(ctx, project=""):
    from agency.os import calls, studio
    p = context.named(project, ("project",))[0] if project.strip() and context.named(project, ("project",)) else context.project(); c = p and p["client"]; s = next((x for x in store.find("site", client=c, scope="real", limit=5)), None) if c else None
    if not s: raise Refused(f"{p['title'] if p else 'That project'} has no page here, so there is nothing to hand over." if p else "Which project?", "bad_input")
    ap = s.get("approved") or {}; page = studio.page_of(s)
    if not ap: raise Refused(f"{s['title']} is at version {page['rev']} and you approved none of them yet. Look at it and say: approve it.", "not_ready")
    use = studio.at_rev(page, ap["rev"]); on = {x.get(k) for x in use["sections"] for k in ("image", "image2")} - {None, ""}; A_ = store.find("asset", client=c, scope="real", limit=500); bad = [a for a in A_ if not rights(a)]; keep = {a["key"] for a in bad}
    r = studio.export(s["id"], ap["rev"], leave=keep); F = store.home() / "handoff" / c; f = F / f"handover-{dt.date.today()}-v{ap['rev']}.zip"; deal = calls.deal(c, "real"); inv = next(iter(store.find("invoice", scope="real", client=c, status="draft", limit=1)), None) or (studio.papers(c)["invoice"] if deal and deal.get("price") else None)
    form = next(iter(store.find("inquiry", client=c, site=s["id"], limit=1)), None); proof = f"Checked {nice(dt.date.today())}, version {ap['rev']}, the one that was approved.\n\n{r['checked']} points, {n_(len(r['faults']), 'fault')}.\n" + "".join(f"- {x}\n" for x in r["faults"]) + ("Still to confirm:\n" + "".join(f"- {x}\n" for x in r["missing"]) if r["missing"] else "Nothing is left to confirm.\n") + (f"Request form: a test request arrived on {nice(dt.date.fromtimestamp(form['made']))}, sent from version {form['version']}.\n" if form else "Request form: no test request is on record.\n")
    with zipfile.ZipFile(r["file"]) as a, zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        for n in a.namelist(): z.writestr(n, a.read(n))
        z.writestr("TESTS.txt", proof); z.writestr("INVOICE DRAFT.txt", f"{inv['title']}\n" + "".join(f"{a_}: ${b_:,.2f}\n" for a_, b_ in inv["lines"]) + f"Total: ${inv['total']:,.2f}\nNot sent.\n") if inv else None
        if bad: z.writestr("NOT IN THE PARCEL.txt", "".join(f"{a_['key']}: nobody wrote down who made it or where it may be used. The original stays with us until that is clear.\n" for a_ in bad))
        names = z.namelist()
    d = store.put("brief", {"title": f"Hand-over: {s['title']}", "text": f"Version {ap['rev']}\n\n" + "\n".join(f"- {x}" for x in names) + ("\n\nKept back:\n" + "\n".join(f"- {a_['key']}: rights not clear" for a_ in bad) if bad else ""), "type": "handover", "file": str(f)}, key=f"hand:{s['id']}:{ap['rev']}", client=c, by=ctx["agent"]); ask = [store.put("task", {"title": f"Ask who made {a_['key']} and where it may be used", "status": "open", "due": "", "why": "It has no rights line, so it is not in the hand-over", "room": "agency"}, key=f"rights:{a_['id']}", client=c, source=a_["id"], by=ctx["agent"]) for a_ in bad]
    gap = [a_["key"] for a_ in bad if a_["key"] in on]; newer = page["rev"] > ap["rev"]
    return {"say": f"{s['title']} is packed: version {ap['rev']}, the one you approved" + (f" (version {page['rev']} is newer and not in it)" if newer else "") + f". In it: the page, {r['checked']} test points with {n_(len(r['faults']), 'fault')}, the rights list, how to put it online" + (f", the invoice draft over ${inv['total']:,}" if inv else "") + ". " + (f"Not in it: {join(a_['key'] for a_ in bad)}, because nobody wrote down the rights. The original stays here" + (" and the page shows a gap there" if gap else "") + ". " if bad else "Every picture has its rights line. ") + ("" if inv else "There is no invoice draft: no price is agreed on record. ") + "The parcel is on this computer; nothing was sent.", "path": str(f), "files": names, "kept_back": [a_["key"] for a_ in bad], "gaps": gap, "tasks": [x["id"] for x in ask], "invoice": inv and inv["id"], "rev": ap["rev"], "brief": d["id"]}


# ------------------------------------------------------------------ back online
@tool("back_online", "After a break: which jobs stood still, what each service says now, what goes on, what needs a look; a write that may have gone through is looked up first", ME, "write", {}, hear=[r"^what (?:happened|did i miss|went on) (?:while|when|as) (?:i|we|you|the (?:mac|computer|internet|power)) (?:was|were|went) (?:offline|off|away from the internet|disconnected|down|out)$"])
def back_online(ctx):
    n = missions.recover(); L = [m for m in store.find("mission", limit=200) if m["status"] in missions.OPEN + ("partly", "failed", "paused") and time.time() - m["at"] < 14 * DAY]; sure, go, open_ = [], [], []
    for m in L:
        found = False
        for s in m["steps"]:
            if s["status"] != "failed" or not s["tries"]: continue
            lev = tools.TOOLS.get(s["tool"], {}).get("level"); slow = re.search(r"time[d ]? ?out|took too long|no answer|did not answer|connection|offline|network|reset|unreachable", s["why"] or "", re.I); shut = re.search(r"sign.?in|signed out|not allowed|permission|expired|revoked|401|403", s["why"] or "", re.I)
            if shut or not slow: open_.append(f"{s['say'] or s['tool']}: {str(s['why']).rstrip('.')}"); continue
            if lev != "read":
                name = next((str(s["args"][k]) for k in ("title", "name", "text", "subject") if s["args"].get(k)), ""); hit = next((r for r in store.find(None, scope="real", limit=2000) if r["kind"] not in ("mission", "log", "brief") and (r["source"] == m["id"] or name and stem(missions.name(r)) == stem(name)) and r["made"] >= m["made"] - 5), None)
                if hit: s.update(status="done", why="", ended=time.time(), out={"ok": True, "say": f"It went through the first time: {missions.name(hit)}.", "record": hit}); found = True; sure.append(missions.name(hit)); continue
                if lev == "ask": open_.append(f"{s['say'] or s['tool']}: no trace that it went through; it needs your yes again"); s.update(status="todo", tries=0, next=0, why=""); go.append(s["say"] or s["tool"]); continue
            s.update(status="todo", tries=0, next=0, why=""); go.append(s["say"] or s["tool"])
        if found or any(s["status"] == "todo" for s in m["steps"]):
            for s in m["steps"]:
                if s["status"] == "skipped" and not s.get("fine"): s.update(status="todo", next=0, why="")
            if m["status"] in ("partly", "failed"): store.put("mission", {"steps": m["steps"], "status": "queued", "ended": None}, id=m["id"], by="owner", keep=False)
            elif m["status"] != "paused": store.put("mission", {"steps": m["steps"]}, id=m["id"], by="owner", keep=False)
    ask = [f"{m['title']}: {s['why']}" for m in store.find("mission", limit=100) if m["status"] in missions.OPEN for s in m["steps"] if s["status"] == "waiting"]; S = [(p["name"], C.pulse(p["id"])) for p in C.TABLE]; S = [(a, q) for a, q in S if q.get("read") or q.get("ok") or q.get("why")]; down = [f"{a} ({cut(q.get('why') or q.get('error') or 'no answer', 60)})" for a, q in S if q.get("ok") is False or q.get("why") or q.get("error")]
    late = [s for s in store.find("schedule", limit=200) if s.get("on", True) and (x := missions.slot(s["when"], time.time())) and x > (s.get("last") or time.time())]
    return {"say": (f"{n_(n, 'step')} stood still and go{'es' * (n == 1)} on where {'it' if n == 1 else 'they'} stopped. " if n else "") + (f"Already done the first time, so I do not do it twice: {join(sure[:3])}. " if sure else "") + (f"Going on now: {join(go[:4])}. " if go else "") + ("" if n or sure or go else "No job was cut off. ") + (f"Not answering: {join(down[:3])}. " if down else f"{n_(len(S), 'service')} answered last time I asked. " if S else "No service is connected here. ") + (f"Missed while off: {join(s['title'] for s in late[:3])}; say catch up on one to run it. " if late else "") + (f"Open, needs you: {'; '.join([*open_, *ask][:4])}." if open_ or ask else "Nothing is unresolved."), "picked_up": n, "confirmed": sure, "again": go, "open": [*open_, *ask], "down": down, "missed": [s["id"] for s in late]}
