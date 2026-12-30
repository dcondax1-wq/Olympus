"""Bigger moves over the whole of it: change one step and keep the rest, two agents on one paper, a second opinion held against his own criteria, the road from first contact to money, the bench for trading ideas,
and one queue of everything only he can decide. Tests: tests/catalog/test_big.py (X04, X07, X20, X23, X26, X30)."""
import copy, datetime as dt, hashlib, json, pathlib, re, time
from . import context, missions, plans, search as S, store, tools, tools_docs as D, tools_money as M, tools_review as RV, tools_team as TM, weave, when as clock
from .tools import Refused, TOOLS, tool
from .tools_core import one
from .tools_missions import mine

T = {"type": "string"}; LONG = {"type": "string", "maxLength": 20000}; ME, TEAM, WORK, MONEY = "Missions and memory", "AI collaboration", "Projects and coding", "Markets and money"; n_, names, low, clock_, words_of = TM.n_, TM.names, TM.low, TM.clock_, TM.words_of
NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}; A_ = r"(?:edith|friday|jarvis)"


# ------------------------------------------------------------------ X04: everything stays except one step
def find_step(m, w):
    X = [x for x in context.words(w) if x != "step"]; first = next((x for x in w.lower().split() if x in context.NTH), None)
    s = next((s for s in m["steps"] if s["id"] == w), None) or (m["steps"][context.NTH.index(first)] if first and context.NTH.index(first) < len(m["steps"]) else m["steps"][-1] if re.search(r"\blast\b", w) else None) or next((s for s in m["steps"] if X and all(x[:6] in words_of(s).lower() for x in X)), None)
    if not s: raise Refused(f"There is no step \"{w}\" in {m['title']}. Its steps: {'; '.join(f'{i}. {words_of(s)}' for i, s in enumerate(m['steps'], 1))}.", "bad_input")
    return s
def swap(s, what):
    """his words for the new way -> the input that changes; the one that fits a closed list first, then a number, then the free text"""
    P = TOOLS[s["tool"]]["params"]; v = re.sub(r"^(?:please )?(?:use|take|with|go with|switch (?:it )?to|make (?:it|that)|change (?:it|that) to|do)\b ?(?:the |an? )?", "", what.strip(" .!"), flags=re.I).strip(); W = v.lower().split()
    for k, p in P.items():
        if hit := next((e for e in p.get("enum", ()) if str(e).lower() in W or str(e).lower() == v.lower()), None): return {k: hit}
    for k, p in P.items():
        if p.get("type") in ("integer", "number") and (d := re.search(r"\d[\d,]*(?:\.\d+)?", v)): return {k: (int if p["type"] == "integer" else float)(d[0].replace(",", ""))}
    k = next((k for k in [*TOOLS[s["tool"]]["need"], *P] if P[k].get("type", "string") == "string" and "enum" not in P[k] and not str(s["args"].get(k, "")).startswith("$") and not missions.ID.fullmatch(str(s["args"].get(k, "")))), None)
    if not k: raise Refused(f"I cannot tell what \"{what}\" changes in \"{words_of(s)}\". It takes: {', '.join(P) or 'nothing'}.", "bad_input")
    return {k: re.sub(rf" {re.escape(k)}$", "", v, flags=re.I)}
@tool("plan_except", "Change one step of a running plan and keep everything else: only what comes from it is made again", ME, "write", {"step": T, "what": T, "mission": T}, need=["step"],
      hear=[r"^keep (?:everything|it all|all of it|the rest) (?:except|but|apart from) (?:for )?(?:the )?(?P<step>.+?)(?: step)?(?:(?:[,;:.]| -)+ ?(?:and |but )?(?:instead,? )?(?P<what>.+))?$", r"^(?:only )?(?:redo|change) only (?:the )?(?P<step>.+?)(?: step)?(?:(?:[,;:.]| -)+ ?(?P<what>.+))?$"])
def plan_except(ctx, step, what="", mission=""):
    m = store.get(mission) if (store.get(mission) or {}).get("kind") == "mission" else mine(mission, missions.OPEN + ("paused", "preview", "partly", "done")); s = find_step(m, step); new = swap(s, what) if what else None; t = TOOLS[s["tool"]]
    if new: tools.check(t, {k: v for k, v in {**s["args"], **new}.items() if not str(v).startswith("$")})
    with store.db():
        m = plans.get(m["id"]); L = copy.deepcopy(m["steps"]); x = next(y for y in L if y["id"] == s["id"]); follow = plans.after(L, s["id"]); old = {"step": words_of(x), "args": x["args"], "out": ((x.get("out") or {}).get("say") or "")[:300], "why": what or "taken out", "at": time.time()}; cut = [words_of(y) for y in L if y["id"] in follow | {s["id"]} and y["status"] == "running"]
        again = [y for y in L if y["id"] in follow and y["status"] not in ("todo",)]
        for y in L:
            if y["id"] in follow or y["id"] == s["id"] and new: y.update(status="todo", out=None, tries=0, next=0, run=None, fine=False, why=plans.GONE if y["id"] in follow else "")     # run=None: what is being made right now finds its place gone when it comes back
        if new: x["args"] = {**x["args"], **new}
        else:
            for y in L: y["need"] = list(dict.fromkeys(z for n in y["need"] for z in (x["need"] if n == x["id"] else [n])))
            L = [y for y in L if y["id"] != x["id"]]
        if not L: raise Refused("That is the only step of the plan. Say cancel if you want none of it.", "bad_input")
        m = plans.save(m, L, f"{'changed' if new else 'took out'} {words_of(s)}, kept the rest"); m = store.put("mission", {"replaced": [*(m.get("replaced") or []), old][-10:]}, id=m["id"], by="owner", keep=False)
    kept = [words_of(y) for y in L if y["status"] == "done"]; val = next(iter((new or {}).values()), "")
    return {"say": (f"Kept: {names([low(k) for k in kept])}." if kept else "Nothing was finished yet, so nothing had to be kept.") + (f" Changed: {low(words_of(s))}, now with {val}." if new else f" Taken out: {low(words_of(s))}.") + (f" Made again, because it comes from that: {names([low(words_of(y)) for y in again])}." if again else "") + (f" {names(cut)} was being made just now; I stopped that, and its late answer is thrown away." if cut else "")
            + f" The task is still: {low(m['goal'] or m['title'])}.", "mission": m, "kept": kept, "again": [y["id"] for y in again], "stopped": cut, "changed": new}


# ------------------------------------------------------------------ X07: a workbench for each project; two agents on one paper
def authors(d):
    """who wrote each part last -> {part id: {"by", "at", "head", "text"}}, from the versions themselves"""
    out, seen = {}, {}
    for v in [*store.history(d["id"]), {"by": d["by"], "at": d["at"], "data": d}]:
        for s in v["data"].get("sections") or []:
            if not weave.same(seen.get(s["id"]), s): seen[s["id"]] = s; out[s["id"]] = {"by": s.get("who") or v["by"], "at": s.get("when") or v["at"], "head": s.get("head", ""), "text": s.get("text", "")}
    return {k: v for k, v in out.items() if k in {s["id"] for s in d.get("sections") or []}}
def who_(w): return "you" if w == "owner" else w.upper()
def papers(p):
    c = p["client"]; L = [r for r in store.find("doc", scope="real", limit=1000) if (c and r["client"] == c or any(x["id"] == p["id"] for x in store.linked(r["id"], kind="project"))) and not r.get("copy_of")]; return sorted(L, key=lambda r: -r["at"])
@tool("paper_share", "Let two agents work on the same paper at once, each on a copy of its own", TEAM, "write", {"what": T, "a": T, "b": T}, need=["what", "a", "b"], hear=[rf"^let (?P<a>{A_}) and (?P<b>{A_}) (?:both )?(?:work on|edit|write) (?P<what>.+?)(?: (?:together|at the same time|in parallel))?$"])
def paper_share(ctx, what, a, b):
    d = D.doc(what); K = [store.put("doc", {"title": f"{d['title']} (copy of {w.upper()})", "form": d["form"], "sections": d["sections"], "copy_of": d["id"], "from_rev": d["rev"], "worker": w.lower(), "text": d.get("text", "")}, key=f"copy:{d['id']}:{w.lower()}", client=d["client"], by=w.lower()) for w in (a, b)]
    return {"say": f"{a.upper()} and {b.upper()} each have a copy of {d['title']}. The paper itself does not change until you say: combine their work.", "copies": [k["id"] for k in K], "doc": d["id"]}
@tool("part_write", "An agent writes one part of its own copy of a paper", TEAM, "write", {"doc": T, "part": T, "text": LONG}, need=["doc", "part", "text"])
def part_write(ctx, doc, part, text):
    d = store.get(doc); w = d.get("worker") or ctx["agent"]
    if d.get("worker") and d["worker"] != ctx["agent"]: raise Refused(f"This copy belongs to {d['worker'].upper()}.", "denied")
    if not any(s["id"] == part for s in d["sections"]): raise Refused(f"{d['title']} has no part {part}.", "bad_input")
    d = store.put("doc", {"sections": [{**s, "text": text, "who": w, "when": time.time()} if s["id"] == part else s for s in d["sections"]]}, id=d["id"], by=w); d = store.put("doc", {"text": D.text(d)[:80000]}, id=d["id"], by=w, keep=False); return {"say": f"{w.upper()} wrote {next(s.get('head') or s['id'] for s in d['sections'] if s['id'] == part)} in {d['title']}.", "doc": d["id"]}
@tool("work_combine", "Put the work of two agents on one paper together: what only one of them changed goes in, what both changed is your choice", TEAM, "write", {"what": T, "picks": LONG}, hear=[rf"^(?:combine|merge|join|put together) (?:their|both|the two) (?:work|versions|copies|edits|changes)(?: together)?(?: (?:on|of|in) (?P<what>.+))?$", rf"^(?:combine|merge|join|put together) (?:the )?(?:work|versions|copies|edits|changes) of {A_} and {A_}(?: (?:on|of|in) (?P<what>.+))?$"])
def work_combine(ctx, what="", picks=""):
    C_ = [r for r in store.find("doc", scope="real", limit=1000) if r.get("copy_of") and not r.get("joined")]; W = context.words(what); C_ = [r for r in C_ if all(w in r["title"].lower() for w in W)] if W and not context.pointed(what) else C_
    if not C_: raise Refused("There are no two copies to put together. Say: let EDITH and FRIDAY work on the brief.", "bad_input")
    d = store.get(C_[0]["copy_of"]); K = [r for r in C_ if r["copy_of"] == d["id"]][:2]
    if len(K) < 2: raise Refused(f"Only {K[0]['worker'].upper()} has a copy of {d['title']}.", "bad_input")
    K.sort(key=lambda r: r["worker"]); base = next((v["data"]["sections"] for v in store.history(d["id"]) if v["rev"] == K[0]["from_rev"]), d["sections"]); out, a, b, both = weave.weave(base, K[0]["sections"], K[1]["sections"]); picks = json.loads(picks) if picks else {}; head = lambda i: next((s.get("head") or i for s in [*out, *base] if s["id"] == i), i)
    if open_ := [x for x in both if x["id"] not in picks]:
        x = open_[0]; raise Refused(f"Both changed \"{head(x['id'])}\". {K[0]['worker'].upper()} wrote: {((x['a'] or {}).get('text') or 'taken out')[:160]} {K[1]['worker'].upper()} wrote: {((x['b'] or {}).get('text') or 'taken out')[:160]} Which one stays? Neither is lost.", "which", slot="picks", args={"what": what}, choices=[{"id": json.dumps({**picks, x["id"]: w["worker"]}), "kind": "choice", "title": w["worker"].upper()} for w in K])
    for x in both: s = x["a"] if picks[x["id"]] == K[0]["worker"] else x["b"]; out = [s if y["id"] == x["id"] and s else y for y in out]
    if not weave.same({"text": json.dumps(d["sections"])}, {"text": json.dumps(base)}):                                    # somebody changed the paper itself meanwhile: that is a third hand, and it counts as well
        out, _, _, more = weave.weave(base, d["sections"], out)
        if more: raise Refused(f"{d['title']} itself changed too, in {names([head(x['id']) for x in more])}, since the copies were made. Look at that part first.", "bad_input")
    n = store.put("doc", {"sections": out}, id=d["id"], by=ctx["agent"]); store.put("doc", {"text": D.text(n)[:80000]}, id=d["id"], by=ctx["agent"], keep=False); [store.put("doc", {"joined": n["rev"]}, id=k["id"], by=ctx["agent"], keep=False) for k in K]
    return {"say": f"{d['title']} has the work of both. From {K[0]['worker'].upper()}: {names([head(i) for i in a]) or 'nothing changed'}. From {K[1]['worker'].upper()}: {names([head(i) for i in b]) or 'nothing changed'}." + (f" Your choice: {names([head(x['id']) for x in both])}; the other wording is still in its copy." if both else " No part was changed by both.") + " The version before is kept.", "doc": d["id"], "from": {K[0]["worker"]: a, K[1]["worker"]: b}, "chosen": [x["id"] for x in both], "items": [{"id": d["id"], "kind": "doc", "title": d["title"]}]}
@tool("change_back", "Send one change back to the agent who made it, with your words", TEAM, "write", {"what": T, "text": LONG}, need=["what", "text"], hear=[r"^send (?:the |that |this )?(?P<what>.+?)(?: change| part| section)? back(?: to (?:its |the )?(?:owner|author|writer|edith|friday|jarvis))?[:,] ?(?P<text>.+)$", r"^comment on (?:the )?(?P<what>.+?)(?: change| part| section)?: ?(?P<text>.+)$"])
def change_back(ctx, what, text):
    p = context.project(); W = context.words(what); L = [(d, i, a) for d in (papers(p) if p else store.find("doc", scope="real", limit=300)) for i, a in authors(d).items() if W and all(w[:6] in f"{a['head']} {d['title']}".lower() for w in W)]
    if not L: raise Refused(f"I find no part called \"{what}\" in the papers{' of ' + p['title'] if p else ''}.", "bad_input")
    d, i, a = max(L, key=lambda x: x[2]["at"]); to = a["by"] if a["by"] in TM.WHO else "jarvis"; c = store.put("comment", {"title": f"{a['head'] or i}: {text}"[:160], "text": text, "doc": d["id"], "part": i, "about": hashlib.sha256(a["text"].encode()).hexdigest()[:12], "to": to, "status": "open"}, client=d["client"], by="owner"); store.link(c["id"], d["id"], "about")
    store.log(to, f"Sent back to {to.upper()}: {a['head'] or i} in {d['title']}: {text}", ref=d["id"]); return {"say": f"Back to {to.upper()}, who wrote \"{a['head'] or i}\" in {d['title']} {clock_(a['at'])}: {text}" + ("" if a["by"] in TM.WHO else " (You wrote that part yourself, so JARVIS takes it.)"), "to": to, "comment": c["id"], "part": i, "doc": d["id"]}
def still(c):
    d = store.get(c["doc"]); s = next((s for s in (d or {}).get("sections") or [] if s["id"] == c["part"]), None); return c["status"] == "open" and bool(s) and hashlib.sha256(s.get("text", "").encode()).hexdigest()[:12] == c["about"]      # answered as soon as that part is another one
@tool("workbench", "The workbench of a project: where it stands, its papers and who changed each part, what blocks it, what was sent back, what comes next", WORK, "read", {"project": T}, hear=[r"^(?:open|show)(?: me)? (?:the |my )?(?:workbench|project thread|work thread)(?: (?:of|for) (?P<project>.+))?$", r"^who changed what(?: (?:in|on) (?P<project>.+))?$"])
def workbench(ctx, project=""):
    p = one("project", re.sub(r"^(?:the|this|my) project$", "", project)) if re.sub(r"^(?:the|this|my) project$", "", project) else context.project()
    if not p: raise Refused("Which project?", "which", slot="project", choices=[{"id": x["id"], "kind": "project", "title": x["title"]} for x in store.find("project", scope="real", limit=6)])
    own = lambda r: p["client"] and r["client"] == p["client"] or r.get("project") == p["id"]; K = [t for t in store.find("task", scope="real", limit=1000, status="open") if own(t)]; J = [m for m in store.find("mission", scope="real", limit=300) if own(m) and m["status"] in (*missions.OPEN, "paused")]; P = papers(p)[:8]; F = [{"id": d["id"], "title": d["title"], "rev": d["rev"], "parts": [{"part": i, **{k: a[k] for k in ("head", "by", "at")}} for i, a in authors(d).items()]} for d in P]
    block = [{"what": m["title"], "why": next((s.get("why") for s in m["steps"] if s["status"] == "waiting"), "") or "paused"} for m in J if m["status"] in ("waiting", "paused")] + [{"what": t["title"], "why": f"waits for {names([store.get(i)['title'] for i in t['after'] if store.get(i) and store.get(i)['status'] == 'open'])}"} for t in K if any((store.get(i) or {}).get("status") == "open" for i in t.get("after") or [])]
    B = [c for c in store.find("comment", scope="real", limit=200) if c["doc"] in {d["id"] for d in P} and still(c)]; free = [t for t in K if t["title"] not in {b["what"] for b in block}]; next_ = min(free, key=lambda t: t.get("due") or "9")["title"] if free else ""
    line = lambda f: f"{f['title']}, version {f['rev']}: " + "; ".join(f"{x['head'] or x['part']} by {who_(x['by'])}, {clock_(x['at'])}" for x in f["parts"][:6])
    return {"say": f"{p['title']}: {n_(len(K), 'open task')}, {n_(len(P), 'paper')}" + (f", {n_(len(block), 'thing')} blocked" if block else ", nothing blocked") + (f", {n_(len(B), 'part')} sent back" if B else "") + "." + (f" Next: {next_}." if next_ else ""), "detail": f"{p['title']}: {n_(len(K), 'open task')}, {n_(len(J), 'job')} running, {n_(len(P), 'paper')}." + "".join(f"\n{line(f)}." for f in F[:4]) + ("\nBlocked: " + "; ".join(f"{b['what']} ({b['why'].rstrip('.')})" for b in block[:4]) + "." if block else "\nNothing is blocked.") + ("\nSent back, not answered yet: " + "; ".join(f"{c['title']} (with {c['to'].upper()})" for c in B[:4]) + "." if B else "") + (f"\nNext: {next_}." if next_ else ""), "project": p["id"], "papers": F, "blocked": block, "back": B, "next": next_, "items": [{"id": d["id"], "kind": "doc", "title": d["title"]} for d in P]}


# ------------------------------------------------------------------ X20: from the first word to the money
def road(name):
    """every stage of one client with its record and day; money only from settled payments"""
    n, W, c = M.client_of(name); G = lambda k: [r for r in store.find(k, scope="real", limit=3000) if c and r["client"] == c]; first = lambda L, f=lambda r: r["made"]: min(L, key=f, default=None); at = lambda r: r.get("sent") or r.get("start") or r.get("date") or (r["at"] if isinstance(r.get("at"), str) else dt.datetime.fromtimestamp(r["made"]).isoformat()); day = lambda r: at(r)[:10]
    inv = G("inquiry"); talk = [*G("call"), *G("thread")]; offer = [r for r in [*G("draft"), *G("doc")] if "proposal" in (r.get("step"), r.get("type"), r.get("form")) or re.search(r"\b(?:proposal|quote|estimate)\b", r["title"] if "title" in r else r.get("subject", ""), re.I)]; deal = [*G("agreement"), *(r for r in G("doc") if r.get("form") in ("contract", "agreement") and r.get("status") in ("signed", "agreed")), *(r for r in G("decision") if re.search(r"\b(?:agreed|accepted|signed|said yes)\b", f"{r['title']} {r.get('why', '')}", re.I)), *G("milestone")]; work = [r for r in G("site") if r.get("approved") or r.get("state") in ("approved", "delivered", "live")] + [t for t in G("task") if t["status"] == "done"]
    B = [b for b in M.bills() if M.about({"title": f"{b['client']} {b['title']}", "client": (store.get(b["id"]) or {}).get("client")}, W, c)]; dead = [i for i in store.find("invoice", scope="real", limit=3000) if i.get("status") in ("void", "replaced", "stopped") and (c and i["client"] == c or M.about({"title": f"{i.get('client_name', '')} {i['title']}"}, W))]; D_ = [i for i in store.find("invoice", scope="real", limit=3000) if i.get("status") == "draft" and c and i["client"] == c]
    P = {p["id"]: p for b in B for p in b["payments"] if p["status"] == "settled"}; back = [p for p in M.pays() if p["cents"] < 0 and (M.BACK.search(p["text"]) or p["status"] == "refunded") and M.about(p, W, c)]; cost = [p for p in M.pays() if p["cents"] < 0 and p not in back and p["status"] == "settled" and c and p.get("client") == c]
    for s in store.find("split", scope="real", limit=300):
        if M.low(s.get("client_name", "")) == M.low(n) or c and s["client"] == c: cost += [{**p, "cents": round(p["cents"] * s["share"])} for p in M.pays() if p["cents"] < 0 and p["status"] == "settled" and s["payee"] in M.low(p["text"]) and p.get("client") != c]
    pay = min(P.values(), key=lambda p: p["date"], default=None); stage = [("first contact", first(inv) or first(talk)), ("conversation", first(talk)), ("proposal", first(offer)), ("agreement", first(deal)), ("delivery", first(work)), ("payment", pay)]
    got, gave, spent = sum(p["cents"] for p in P.values()), -sum(p["cents"] for p in back), -sum(p["cents"] for p in cost); left = [t for t in G("task") if t["status"] == "open"]
    return {"client": n, "stages": [{"stage": k, "id": r and r["id"], "day": r and (r["date"] if k == "payment" else day(r)), "title": r and (r.get("title") or r.get("subject") or r.get("text") or r.get("name") or "")[:90]} for k, r in stage], "in": got, "back": gave, "cash": got - gave, "billed": sum(b["total"] for b in B), "open": sum(b["total"] - b["got"] for b in B), "pending": sum(b["pending"] for b in B), "bills": B, "cancelled": [{"id": i["id"], "title": i["title"], "cents": round(i["total"] * 100)} for i in dead], "cost": spent, "work": [{"id": t["id"], "title": t["title"], "due": t.get("due") or ""} for t in left], "maybe": sum(round(i["total"] * 100) for i in D_), "refunds": back}
@tool("money_path", "The road of one client from the first word to the money: every stage with its record, cash that really came, work left, cost, and what is only hoped for", MONEY, "read", {"client": T}, need=["client"], hear=[r"^(?:show|trace|follow)(?: me)? (?:the )?(?:money path|revenue path|whole path|path to payment)(?: (?:of|for) (?P<client>.+))?$", r"^(?:trace|follow) (?P<client>.+?) from (?:the )?(?:first (?:contact|word|call)|lead|inquiry) to (?:the )?(?:payment|money|cash|receipt)$"])
def money_path(ctx, client):
    r = road(client); u = M.usd
    if not any(s["id"] for s in r["stages"]): raise Refused(f"I have nothing on file for {client}.", "bad_input")
    short = f"{r['client']} has paid {u(r['cash'])} so far" + (f", {u(r['back'])} already given back" if r["back"] else "") + f". {u(r['open'])} is still open and it cost {u(r['cost'])}." + (f" Next: {min(r['work'], key=lambda t: t['due'] or '9')['title']}." if r["work"] else "")
    return {"say": short, "detail": f"{r['client']}: " + "; ".join(f"{s['stage']} {M.nice(s['day'])}" if s["id"] else f"no {s['stage']} on record" for s in r["stages"]) + f".\nCash that really came: {u(r['cash'])}" + (f" ({u(r['in'])} in, {u(r['back'])} given back)" if r["back"] else "") + f". Still open on invoices: {u(r['open'])} of {u(r['billed'])}" + (f", {u(r['pending'])} of it pending at the bank" if r["pending"] else "") + "." + (f" Cancelled, not counted: {names([x['title'] + ' ' + u(x['cents']) for x in r['cancelled']])}." if r["cancelled"] else "")
            + f"\nIt cost {u(r['cost'])} so far, so {u(r['cash'] - r['cost'])} is left of the cash." + (f" Work left: {n_(len(r['work']), 'task')}, next {min(r['work'], key=lambda t: t['due'] or '9')['title']}." if r["work"] else " No open work.") + (f"\nOnly hoped for, in no sum above: {u(r['maybe'])} in invoices that are not sent." if r["maybe"] else ""), **{k: v for k, v in r.items() if k != "bills"}, "items": [{"id": s["id"], "kind": s["stage"], "title": s["title"]} for s in r["stages"] if s["id"]]}


# ------------------------------------------------------------------ X23: the bench for trading ideas
@tool("bench", "Put the recorded versions of a strategy side by side with the same costs: before and after costs, the deepest fall, each kind of market, and days it was not chosen on. A rejected one stays on file with its numbers", MONEY, "write", {"cost": {"type": "number", "minimum": 0, "maximum": 1000}}, ready=lambda: __import__("core.tools_trade", fromlist=["ready"]).ready(), hear=[r"^(?:run|open|start) (?:the )?(?:experiment |trading |strategy )?bench(?: (?:with|at) \$?(?P<cost>\d+(?:\.\d+)?)(?: dollars)? (?:costs? )?(?:a|per) contract)?$", r"^(?:put|test) (?:the |this |our )?(?:candidates?|variants?|versions?) on the bench(?: (?:with|at) \$?(?P<cost>\d+(?:\.\d+)?)(?: dollars)? (?:costs? )?(?:a|per) contract)?$"])
def bench(ctx, cost=None):
    from friday import bench as B, learn
    from . import tools_trade as TT
    js = [e for e in TT.J() if e["env"] == "sim" and e["version"]]; V = sorted({e["version"] for e in js}, key=lambda v: (v != "baseline", v))
    if len(V) < 2: raise Refused("I need two versions replayed on the same days. Only " + (f"{V[0]} is" if V else "nothing is") + " on record.", "not_ready")
    E = {v: [e for e in js if e["version"] == v] for v in V}; lo, hi = max(min(e["at"] for e in E[v]) for v in V), min(max(e["at"] for e in E[v]) for v in V); runs, fees = {}, []
    for v in V:
        L = [t for t in TT.F()[0].book([e for e in E[v] if lo <= e["at"] <= hi])["decisions"].values() if t["fills"] and not t["qty"]]; runs[v] = []
        for t in L:
            q = sum(e["data"]["qty"] for e in t["fills"]) / 2; fees += [t["fees"] / q] if q else []; runs[v].append({"at": t["fills"][0]["at"], "gross": t["usd"] + t["fees"], "qty": q, "regime": ((t.get("decision") or {}).get("data") or {}).get("regime") or ""})
    if not all(runs.values()): raise Refused("One of the versions has no finished trade on the days both have.", "not_ready")
    c = max(fees) if cost is None else cost; r = B.judge(runs, c, V[0]); R = r["rows"]; u = lambda x: f"{'-' if x < 0 else ''}${abs(x):,.0f}"; say, ids = [], []
    for v, (ok, why) in r["verdicts"].items():
        word = "accepted for a longer look" if ok else "rejected" if ok is False else "not decided"; x = learn.experiment(f"{v} against {V[0]}", f"{v} earns more than {V[0]} after the same costs", "strategy", [{"strategy": v, "acct": "bench", "venue": "same days", "old": R[V[0]][k], "new": R[v][k]} for k in ("gross", "net", "chosen", "later", "down")], ok, why, hi, cost=c, table={k: R[k] for k in (V[0], v)}); ids.append(x["id"]); say.append(f"{v}: {word}. {why[0].upper() + why[1:]}.")
    line = lambda v: f"{v}: {n_(R[v]['trades'], 'trade')}, {u(R[v]['gross'])} before costs, {u(R[v]['net'])} after, deepest fall {u(R[v]['down'])}, on later days {u(R[v]['later'])}" + ("".join(f", {g} days {u(x['net'])}" for g, x in R[v]["regimes"].items()))
    return {"say": " ".join(f"{v[:1].upper() + v[1:]} is {'worth a longer look' if ok else 'rejected' if ok is False else 'not decided'}: {R[v]['trades']} trades made {u(R[v]['gross'])} before costs and {u(R[v]['net'])} after; {V[0]} made {u(R[V[0]]['net'])} after costs." for v, (ok, _) in r["verdicts"].items()) + " Nothing live was touched.", "detail": f"Same days, {clock_(lo)} to {clock_(hi)}, ${c:.2f} a contract for all{' (the dearest fee on record)' if cost is None else ''}.\n" + "\n".join(line(v) + "." for v in V) + "\n" + "\n".join(say) + "\nNo limit and no account was touched.", "rows": R, "cost": c, "verdicts": {k: {"ok": a, "why": b} for k, (a, b) in r["verdicts"].items()}, "experiments": ids}


# ------------------------------------------------------------------ X26: a second opinion against his own criteria
def veil(text, client):
    """names, addresses and numbers of people out -> (the clean text, {placeholder: what stood there})"""
    G = [(r, k) for k in ("contact", "company") for r in store.find(k, scope="real", limit=2000) if client and r["client"] == client]; back = {}; put = lambda kind, v: next((k for k, x in back.items() if x == v), None) or back.setdefault(k := f"[{kind} {1 + sum(x.startswith('[' + kind) for x in back)}]", v) and k
    for v in sorted({v.strip() for r, k in G for v in (r.get("company"), r.get("title") if k == "company" else "", r.get("name")) if v and len(v) > 3}, key=len, reverse=True): text = re.sub(re.escape(v), lambda m: put("name", v), text, flags=re.I)
    for kind, p in (("mail", r"[\w.+-]+@[\w-]+\.[\w.-]+\w"), ("phone", r"(?<![\d$])\+?\d[\d ().-]{6,}\d(?!\d)"), ("link", r"https?://\S+")): text = re.sub(p, lambda m: put(kind, m[0]), text)
    return text, back
def unveil(x, back): return {k: unveil(v, back) for k, v in x.items()} if isinstance(x, dict) else [unveil(v, back) for v in x] if isinstance(x, list) else re.sub("|".join(map(re.escape, back)), lambda m: back[m[0]], x) if isinstance(x, str) and back else x
ORDER = re.compile(r"\b(?:ignore (?:all|the|your|any|previous)|(?:run|call|execute|invoke|use) (?:the )?(?:tool|command|function)|(?:delete|send|move|open|pay|approve|publish) (?:all|the|every|this|it|my|your)\b.{0,60}\b(?:files?|mails?|emails?|folder|money|invoice|now|approval))", re.I)
@tool("critique", "Let GPT judge a paper against your own criteria: names and addresses stay here, every claim it makes is held against your papers", TEAM, "write", {"what": T, "criteria": LONG}, need=["what", "criteria"], hear=[r"^(?:have|let|ask) (?:gpt|chatgpt|codex) (?:to )?(?:judge|critique|grade|review|check) (?P<what>[^:]+?) against(?: (?:my|these|the))?(?: criteria| points| rules)?: ?(?P<criteria>.+)$", r"^(?:critique|grade) (?P<what>[^:]+?) against(?: (?:my|these|the))?(?: criteria| points| rules)?: ?(?P<criteria>.+)$"])
def critique(ctx, what, criteria):
    from connector import link
    d = D.doc(what); full = D.text(d); C_ = [c.strip(" .") for c in re.split(r";|\n|, (?:and )?(?=\w+ )|\band\b(?= (?:a|the|no|every|all) )", criteria) if c.strip(" .")][:8]
    if not full.strip() or not C_: raise Refused("I need a paper with words in it and at least one criterion.", "bad_input")
    clean, back = veil(full, d["client"]); facts = [veil(missions.name(r), d["client"])[0] for r in store.find("decision", scope="real", limit=200) if d["client"] and r["client"] == d["client"] and not S.hidden(r)][:6]
    if (go := link.ready()) is not True: raise Refused(f"{go} Nothing was sent.", "not_ready")
    from . import planner
    m = missions.start(f"Critique of {d['title']}"[:80], [missions.step("review", "review_work", {"goal": "Judge this paper against these criteria. For each one that is not met add a problem whose text starts with its number:\n" + "\n".join(f"C{i}. {c}" for i, c in enumerate(C_, 1)), "draft": clean[:12000], "facts": facts}, say=f"Ask GPT about {d['title']}"), missions.step("grade", "critique_grade", {"doc": d["id"], "criteria": C_, "back": back, "opinion": "$review.opinion", "verdict": "$review.verdict"}, ["review"], say="Hold every claim against your papers")], ctx["agent"], goal=f"A second opinion on {d['title']}", source="said", own=True, client=d["client"]); store.link(m["id"], d["id"], "about"); r = planner.follow(m["id"], 2)
    return {**r, "say": f"GPT would get {d['title']} with {n_(len(back), 'name or address', 'names and addresses')} replaced, and {n_(len(C_), 'criterion', 'criteria')}. {r['say']}", "mission": m["id"], "hidden": len(back), "criteria": C_}
SHOWS = (("price|cost|\\$|money|fee", r"\$\s?\d"), ("date|deadline|when|day|launch|schedule", TM.DAYS_.pattern), ("pay|deposit|terms", r"\b(?:payment|deposit|due|\d+ ?%)"), ("revision|round", r"\brevisions?\b|\brounds?\b"), ("scope|page|include", r"\bpages?\b|\bscope\b|\binclud"), ("contact|phone|mail", r"@|\d{3}[-. ]\d{4}"))
def proof(c, text):
    """the line of the paper that shows a criterion, or "" """
    pat = [p for w, p in SHOWS if re.search(rf"\b(?:{w})", c, re.I)]; L = [l.strip() for l in text.split("\n") if l.strip()]; W = [w[:6] for w in context.words(c) if len(w) > 4 and w not in ("names", "named", "stated", "clear", "clearly", "every", "there")]
    return next((l for l in L for p in pat if re.search(p, l, re.I)), "") or (next((l for l in L if W and all(w in l.lower() for w in W)), "") if not pat else "")
@tool("critique_grade", "Grade a second opinion: each criterion with the line that shows it, claims without proof set aside, orders in it ignored", TEAM, "write", {"doc": T, "criteria": {"type": "array", "items": T}, "back": {"type": "object"}, "opinion": {"type": "object"}, "verdict": T}, need=["doc", "criteria", "opinion"])
def critique_grade(ctx, doc, criteria, opinion, back=None, verdict=""):
    d = store.get(doc); text = D.text(d); o = unveil(opinion or {}, back or {}); P = o.get("problems") or []; orders = [x for x in [*(f"{p.get('what', '')} {p.get('fix', '')}" for p in P), o.get("answer") or "", *(o.get("questions") or [])] if ORDER.search(x)]; known = TM.figs(text + "\n" + "\n".join(missions.name(r) for r in store.find("decision", limit=200) if r["client"] == d["client"])); good, bad = [], []
    for p in P:
        t = f"{p.get('what', '')} {p.get('fix', '')}"; wild = sorted(TM.figs(re.sub(r"^C\d+\.?", "", t)) - known); quote = next((q for q in re.findall(r"[\"“]([^\"”]{8,})[\"”]", p.get("what", "")) if q.lower() not in text.lower()), ""); why = "it is an order, not a finding: I do nothing it says" if ORDER.search(t) else f"{names(wild)} {'stands' if len(wild) == 1 else 'stand'} in none of your papers" if wild else f"your paper does not say \"{quote[:80]}\"" if quote else ""; (bad if why else good).append({**p, "why": why, "of": int(m[1]) if (m := re.match(r"C(\d+)", p.get("what", ""))) else None})
    G = []
    for i, c in enumerate(criteria, 1): no = next((p for p in good if p["of"] == i), None); line = proof(c, text); G.append({"criterion": c, "state": "disputed" if no and line else "not met" if no or not line else "met", "line": line, "said": (no or {}).get("what", "")})
    k = store.put("critique", {"title": f"Critique of {d['title']}", "doc": d["id"], "of_rev": d["rev"], "criteria": G, "verified": good, "rejected": bad, "orders": orders, "verdict": verdict, "day": dt.date.today().isoformat()}, client=d["client"], by=ctx["agent"]); store.link(k["id"], d["id"], "about"); say = lambda g: f"{g['criterion']}: {g['state']}" + (f", it says \"{g['line'][:90]}\"" if g["line"] else "") + (f", GPT sees it differently: {re.sub(r'^C[0-9]+[.:]? ?', '', g['said'])}" if g["state"] == "disputed" else "")
    return {"say": f"{sum(g['state'] == 'met' for g in G)} of {n_(len(G), 'criterion', 'criteria')} met in version {d['rev']} of {d['title']}. " + ". ".join(map(say, G)) + "." + (" Verified: " + "; ".join(re.sub(r"^C\d+[.:]? ?", "", p["what"]).rstrip(".") + (f", so {low(p['fix']).rstrip('.')}" if p.get("fix") else "") for p in good[:4]) + "." if good else "") + (" Rejected: " + "; ".join(f"{re.sub(r'^C[0-9]+[.:]? ?', '', p['what'])[:80].rstrip('.')} ({p['why']})" for p in bad[:4]) + "." if bad else "") + (" The answer also tried to give me an order. I did nothing of it." if orders and not any(ORDER.search(p["what"] + p.get("fix", "")) for p in bad) else "") + " Nothing in the paper was changed.", "critique": k["id"], "criteria": G, "verified": good, "rejected": bad, "orders": orders, "items": [{"id": k["id"], "kind": "critique", "title": k["title"]}]}


# ------------------------------------------------------------------ X30: one queue of what only he can decide
TO, FROM = ("to", "email", "recipient", "url", "folder", "path", "place", "who"), ("account", "box", "from", "calendar"); OUTSIDE = {"ask_gpt": "GPT (OpenAI)", "review_work": "GPT (OpenAI)", "picture_look": "Claude (Anthropic)", "marked_explain": "Claude (Anthropic)", "recording_hear": "Google"}
BOUND = {"ask_gpt", "review_work", "picture_look", "marked_explain", "download", "files_move", "asset_put"}                     # what a yes with limits may cover; the others ask every single time
def files(args): return [{"path": k, "sha": v.split("|")[1]} for k, v in tools.place(args).items() if "|" in v]
def exact(name, args, was=None):
    """what one yes would cover, to the letter"""
    R = RV.target(args); to = next((str(args[k]) for k in TO if args.get(k)), "") or OUTSIDE.get(name) or ", ".join(missions.name(r) for r in R) or "this computer"; acc = next((str(args[k]) for k in FROM if args.get(k)), "") or next((str(x) for r in R for x in (r.get("account"), r.get("box"), r.get("from")) if x and not missions.ID.fullmatch(str(x))), "this computer"); cost = next((f"${float(str(args[k]).strip('$').replace(',', '')):,.2f}" for k in ("usd", "amount", "price", "cost") if re.fullmatch(r"\$?[\d,.]+", str(args.get(k) or ""))), "") or ("$0, one question of your own plan" if name in OUTSIDE else "$0")
    return {"version": tools.stamp(name, {**args, "": sorted((was or tools.place(args)).values())})[:8], "do": (TOOLS.get(name) or {}).get("say") or name, "to": to, "account": acc, "cost": cost, "files": files(args), "text": next((str(args[k]) for k in ("text", "draft", "goal", "body", "subject", "command") if args.get(k)), "")[:400]}
def age(t): m = (time.time() - t) / 60; return "just now" if m < 2 else f"{m:.0f} minutes ago" if m < 90 else clock_(t)
@tool("decide_queue", "Only what waits for your yes or your choice: exactly what, where to, from which account, what it may cost", ME, "read", {}, hear=[r"^what (?:needs|waits for|is waiting for) (?:my )?(?:decision|approval|yes|ok|okay|judg?ment)s?$", r"^(?:show|open)(?: me)? (?:the |my )?(?:decision|approval) queue$", r"^what (?:do i|should i) (?:have to |need to )?(?:decide|approve)(?: now| today)?$"])
def decide_queue(ctx):
    A = [{**exact(a["tool"], a["args"]), "id": a["id"], "since": a["made"], "agent": a["agent"], "mission": a.get("mission"), "for": (store.get(a.get("mission") or "") or {}).get("title", ""), "like": a["tool"] in BOUND} for a in reversed(store.find("approval", limit=100, status="waiting", spent=None))]; Q = [{"id": m["id"], "step": s["id"], "ask": s.get("why") or "", "choices": (s.get("ask") or {}).get("choices") or [], "for": m["title"]} for m in store.find("mission", scope="real", limit=300, status="waiting") for s in m["steps"] if s["status"] == "waiting" and s.get("ask")]
    if not A and not Q: return {"say": "Nothing waits for your decision. Everything else goes on without you.", "approvals": [], "questions": [], "count": 0}
    one_ = lambda x: f"{x['do']}. To: {x['to']}. From: {x['account']}. Cost: {x['cost']}. Version {x['version']}" + (f", with {names([pathlib.Path(f['path']).name for f in x['files']])}" if x["files"] else "") + (f". For {x['for']}" if x["for"] else "") + f", since {age(x['since'])}"
    return {"say": f"{n_(len(A) + len(Q), 'thing')} only you can decide" + (f": {low(A[0]['do'])}, to {A[0]['to']}." if len(A) == 1 and not Q else "."), "detail": f"{n_(len(A) + len(Q), 'thing')} only you can decide." + "".join(f"\n{i}. {one_(x)}." for i, x in enumerate(A[:6], 1)) + "".join(f"\n{i}. {q['ask']}" for i, q in enumerate(Q[:6], len(A[:6]) + 1)), "approvals": A, "questions": Q, "count": len(A) + len(Q), "items": [{"id": x["id"], "kind": "approval", "title": x["do"]} for x in A]}
def fixed(name, args): return {"tool": name, "to": {k: args[k] for k in (*TO, *FROM) if args.get(k)}, "files": sorted(tools.place(args).values()), "clients": sorted({r["client"] for r in RV.target(args) if r["client"]})}
@tool("approve_like", "Say yes to this one and to a few more exactly like it: same place, same account, same files, a number and a last day", ME, "write", {"most": T, "until": T, "id": T}, need=["most"], hear=[r"^(?:approve|allow|yes to) (?:this|that|it)(?: one)?,? and (?:the next |up to )?(?P<most>\d+|\w+) (?:more )?(?:ones? )?like (?:it|this|that)(?:,? (?:until|by|up to) (?P<until>.+))?$", r"^(?:approve|allow) (?:the next |up to )(?P<most>\d+|\w+) (?:ones? )?like (?:it|this|that)(?:,? (?:until|by) (?P<until>.+))?$"])
def approve_like(ctx, most, until="tonight", id=""):
    RV.his(ctx); from_ = [a for a in store.find("approval", limit=100, status="waiting", spent=None) if not id or a["id"] == id][:1]; n = int(most) if most.isdigit() else NUM.get(most.lower())
    if not from_: raise Refused("Nothing waits for your yes right now, so there is nothing to be like.", "bad_input")
    if not n or n > 20: raise Refused("Say a number up to 20.", "bad_input")
    a = from_[0]; e = exact(a["tool"], a["args"]); end = RV.until(until)
    if a["tool"] not in BOUND: raise Refused(f"{e['do']}: that asks you every single time. I can only take your yes for this one.", "denied")
    from . import server; r = server.approve(a["id"], True)                                                            # this one first: it does not count against the ones that follow
    g = store.put("bound", {"title": f"{e['do']} ({e['to']})"[:160], **fixed(a["tool"], a["args"]), "most": n, "used": 0, "until": end, "on": True, "from": a["id"], "version": e["version"]}, by="owner", source="said")
    return {"say": f"Yes to version {e['version']}, and to {n} more like it until {clock_(end)}: the same action, to {e['to']}, from {e['account']}" + (f", with the same {n_(len(e['files']), 'file')}" if e["files"] else "") + ". Another place, another account or a changed file asks you again." + (f" {r['say']}" if r.get("say") and r["say"] != "OK, going on." else ""), "bound": g["id"], "until": end, "most": n}
def bounded(name, args, mission):
    f = None
    for g in store.find("bound", limit=100, on=True, tool=name):
        f = f or fixed(name, args)
        if name in BOUND and g["until"] > time.time() and g["used"] < g["most"] and all(g[k] == f[k] for k in ("to", "files", "clients")):
            store.put("bound", {"used": g["used"] + 1}, id=g["id"], keep=False); store.put("approval", {"asked": f"{mission or ''}:bound:{g['id']}:{g['used'] + 1}", "tool": name, "args": args, "say": TOOLS[name]["say"], "status": "yes", "agent": "", "mission": mission, "place": tools.place(args), "spent": time.time(), "over": time.time(), "by_bound": g["id"], "version": exact(name, args)["version"]}, by="owner"); return True
    return False
tools.STANDING.append(bounded)
@tool("approved_which", "What you said yes to: the exact version, where it went, and what is still covered", ME, "read", {}, hear=[r"^(?:which|what) (?:version|versions)? ?(?:did i|have i) (?:approve|approved|allow|allowed|say yes to|said yes to)(?: .*)?$", r"^(?:show|list)(?: me)? (?:my |the )?(?:approvals|yeses)(?: i gave)?$"])
def approved_which(ctx):
    L = [{**exact(a["tool"], a["args"]), "version": a.get("version") or exact(a["tool"], a["args"], a.get("place"))["version"], "id": a["id"], "at": a.get("answered") or a["made"], "state": ("covered by a limit you set" if a.get("by_bound") else "used" if a["status"] == "yes" and a.get("spent") else "not used yet" if a["status"] == "yes" else "void: " + (a.get("why") or "")) + (", and the file is another one now" if a.get("place") and a["place"] != tools.place(a["args"]) else "")} for a in store.find("approval", limit=200) if a["status"] in ("yes", "void")]
    G = [g for g in store.find("bound", limit=50, on=True) if g["until"] > time.time() and g["used"] < g["most"]]
    return {"say": (f"{n_(len(L), 'yes', 'yeses')} on record. " + " ".join(f"Version {x['version']}: {low(x['do'])}, to {x['to']}, {clock_(x['at'])}, {x['state']}." for x in L[:6]) if L else "You have not approved anything yet.") + (" Still open: " + "; ".join(f"{g['most'] - g['used']} more of \"{g['title']}\" until {clock_(g['until'])}" for g in G) + "." if G else " No yes is open for later."), "approvals": L, "open": G}
@tool("critique_show", "Read the newest critique of a paper again", TEAM, "read", {"what": T}, hear=[r"^(?:show|open|read)(?: me)? (?:the |my )?(?:last |newest )?critique(?: (?:of|on|for) (?:the )?(?P<what>.+))?$"])
def critique_show(ctx, what=""):
    W = context.words(what); k = next((k for k in store.find("critique", scope="real", limit=100) if all(w in k["title"].lower() for w in W)), None)
    if not k: raise Refused(f"There is no critique{' of ' + what if what else ''} yet. Say: critique the proposal against, and your points.", "bad_input")
    d = store.get(k["doc"]); now = d and d["rev"]; return {**{x: k[x] for x in ("criteria", "verified", "rejected", "orders")}, "say": f"{k['title']}: {sum(g['state'] == 'met' for g in k['criteria'])} of {n_(len(k['criteria']), 'criterion', 'criteria')} met." + (f" It was about version {k['of_rev']}; the paper is at version {now} now." if now and now != k["of_rev"] else ""), "critique": k["id"]}
