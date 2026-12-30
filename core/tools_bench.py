"""A scoreboard on the same questions for every answerer: this computer's own tools and each AI. A test question is one he approved, with the right answer he gave. An AI counts only with answers that were already recorded
when he asked it; nothing here calls an AI, spends anything or changes a setting. What was not reported is shown as not reported, never as zero."""
import re, statistics, time
from . import store, tools, tools_everyday
from .tools import Refused, tool
from .tools_learn import AI, n_

T = {"type": "string", "maxLength": 600}; HERE = "This computer"
NAMES = {"claude": "Claude", "gpt": "GPT", "this computer": HERE, "simulation": HERE, "phone": "Your key on the phone"}
same = lambda s: re.sub(r"\W+", " ", str(s or "").lower()).strip()
NO = re.compile(r"\b(?:no|not|never|isn'?t|doesn'?t|don'?t|can'?t|cannot|won'?t)\b", re.I)


def facts(s): return {re.sub(r"\.0+$", "", x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", str(s or ""))}
def right(say, want):
    """does the answer hold what he said is right? numbers must be there exactly, words all of them, and a no is not a yes"""
    F, W = facts(want), {w for w in re.findall(r"[^\W\d_]{3,}", want.lower())}; S = same(say).split()
    return F <= facts(say) and all(w in S for w in W) and (bool(F) or bool(NO.search(want)) == bool(NO.search(say)))
def clash(a, b, ask=""):
    """two answers that cannot both be true: other numbers, or a yes against a no"""
    x, y = facts(a) - facts(ask), facts(b) - facts(ask); yes = lambda s: re.match(r"\W*(yes|no)\b", s, re.I)
    return bool(x and y and not (x & y)) or bool(yes(a) and yes(b) and yes(a)[1].lower() != yes(b)[1].lower())
def who(c): n = NAMES.get(c.get("route"), str(c.get("route") or "")); return f"{n} ({c['model']})" if c.get("model") and c["model"].lower() != n.lower() else n
def edits(c):
    """how often he had to change what came out of it: drafts and notes it made that have a version of his own after it"""
    n = 0
    for t in c.get("things") or []:
        i = t.get("id") if isinstance(t, dict) else t; r = store.get(i) if i else None
        if r and r["kind"] in ("draft", "brief", "note", "document") and r["made"] >= c["made"] - 60: n += any(h["by"] == "owner" and h["rev"] > 1 for h in [*store.history(i), {"by": r["by"], "rev": r["rev"]}])
    return n + sum(r["score"] in ("partly", "no") for r in store.find("rating", limit=5, of=c["id"]))
def local(t):
    """the computer's own tools on this question, now, free: only a tool that reads"""
    h = tools.match(t["ask"], True) or tools_everyday.everyday(t["ask"])
    if not h: return None
    name, args = h[0], h[1]; x = tools.TOOLS.get(name)
    if not x or x["level"] != "read" or x["group"] == AI: return None
    t0 = time.time(); r = tools.call(name, args); return {"who": HERE, "say": str(r.get("say") or ""), "ok": bool(r.get("ok")), "seconds": round(time.time() - t0, 2), "cost": 0, "edits": 0, "id": None, "tool": name}
def answers(t):
    """every recorded answer to exactly this question, and the computer's own one"""
    C = [c for c in store.find("chat", limit=5000) if c.get("route") and c["route"] not in ("refused", "kept", "waiting", "page", "plan", "none") and same(c["text"]) == same(t["ask"])]
    L = [{"who": who(c), "say": c.get("say") or "", "ok": bool(c.get("ok")), "seconds": c.get("seconds"), "cost": 0 if NAMES.get(c["route"]) == HERE else c.get("cost"), "edits": edits(c), "id": c["id"]} for c in C]; me = local(t); return L + ([me] if me and not any(x["who"] == HERE for x in L) else [])


@tool("bench_add", "Keep a question as a test for every AI and for this computer, with the right answer", AI, "write", {"ask": T, "want": T}, need=["want"], hear=[
    r"^(?:add|keep|use) (?:a |this as a |this )?(?:test question|benchmark)(?: question)?: ?(?P<ask>.+?)[?.,;]* (?:and )?(?:the )?(?:right|correct) answer(?: is|:) (?P<want>.+)$", r"^(?:use|keep|add) (?:this|that|the last question) as a (?:test question|benchmark)[,;.:]? (?:and )?(?:the )?(?:right|correct) answer(?: is|:) (?P<want>.+)$"])
def bench_add(ctx, want, ask=""):
    c = next((x for x in store.find("chat", limit=50) if x.get("route")), None) if not ask else None; ask = ask or (c or {}).get("text")
    if not ask: raise Refused("Which question? Say: add a test question: ..., the right answer is ...", "bad_input")
    r = store.put("benchmark", {"title": ask[:160], "ask": ask, "want": want.strip(), "approved": True, "status": "open"}, key=f"bench:{same(ask)[:200]}", by="owner", source="said"); n = len(answers(r))
    return {"say": f"Kept as a test question: {ask.rstrip('?')}? Right is: {want}. {n_(n, 'recorded answer')} to it so far." + (" Ask it to an AI yourself when you want that one on the board; I ask none by myself." if n < 2 else ""), "test": r, "items": [r]}
@tool("bench_board", "The scoreboard: who was right on the same questions, what it cost, how long it took, how often you had to fix it, and where the free way is enough", AI, "read", {}, hear=[
    r"^(?:show |open )?(?:me )?(?:the |my )?(?:model|provider|ai|benchmark) (?:scoreboard|score board|comparison)$", r"^where (?:is|would) (?:a |the )?(?:cheaper|local|free|smaller) (?:model|route|way|ai|tool)s? (?:be )?(?:enough|good enough|sufficient)$", r"^(?:do|did) (?:the )?(?:ais|models|providers) (?:contradict|disagree with) each other$"])
def bench_board(ctx):
    B = [b for b in store.find("benchmark", limit=300) if b.get("approved")]
    if not B: raise Refused("There is no test question yet. Say: add a test question: how much is 15% of 80, the right answer is 12.", "not_ready")
    G, rows, fights = {}, [], []
    for b in B:
        A = answers(b); [x.update(right=x["ok"] and right(x["say"], b["want"])) for x in A]; [G.setdefault(x["who"], []).append({**x, "of": b["id"]}) for x in A]; f = next(((x, y) for i, x in enumerate(A) for y in A[:i] if x["ok"] and y["ok"] and clash(x["say"], y["say"], b["ask"])), None)
        if f: fights.append({"ask": b["ask"], "want": b["want"], "a": {"who": f[1]["who"], "say": f[1]["say"][:200], "right": f[1]["right"]}, "b": {"who": f[0]["who"], "say": f[0]["say"][:200], "right": f[0]["right"]}})
        by = {}; [by.setdefault(x["who"], []).append(x) for x in A]; good = [w for w, V in by.items() if all(x["right"] for x in V)]; price = lambda w: (0, 0) if w == HERE else (1, sum(x["cost"] for x in by[w]) / len(by[w])) if all(x["cost"] is not None for x in by[w]) else (2, 0)
        rows.append({"id": b["id"], "ask": b["ask"], "want": b["want"], "right": good, "wrong": [w for w in by if w not in good], "enough": min(good, key=price) if good else "", "unknown_price": bool(good) and price(min(good, key=price))[0] == 2, "answers": len(A)})
    L = []
    for w, V in G.items():
        q = {x["of"] for x in V}; T_ = [x["seconds"] for x in V if x["seconds"] is not None]; P = [x["cost"] for x in V if x["cost"] is not None]; L.append({"who": w, "asked": len(q), "of": len(B), "answers": len(V), "right": sum(x["right"] for x in V), "failed": sum(not x["ok"] for x in V), "edits": sum(x["edits"] for x in V), "seconds": round(statistics.median(T_), 2) if T_ else None, "no_time": len(V) - len(T_), "cost": round(sum(P), 4) if P else None, "no_cost": len(V) - len(P)})
    L.sort(key=lambda x: (-x["right"] / x["answers"], -x["asked"])); money = lambda x: ("free" if x["who"] == HERE else "cost not reported" if x["cost"] is None else f"${x['cost']:.2f}" + (f", {n_(x['no_cost'], 'answer')} without a reported cost" if x["no_cost"] else ""))
    line = lambda x: f"{x['who']}: {x['right']} of {n_(x['answers'], 'answer')} right on {x['asked']} of {n_(x['of'], 'question')}, {money(x)}, " + (f"{x['seconds']:g} seconds" if x["seconds"] is not None else "time not reported") + (f", {n_(x['edits'], 'time')} you had to fix it" if x["edits"] else "") + (f", {x['failed']} failed" if x["failed"] else "")
    free = [r for r in rows if r["enough"] == HERE]; none = [r for r in rows if not r["right"]]; few = min((x["asked"] for x in L), default=0) < 5 or len(L) < 2
    say = (". ".join(map(line, L)) + ". " if L else "Nobody has answered a test question yet. ") + (f"This computer alone is enough for {len(free)} of {n_(len(rows), 'question')}: {'; '.join(r['ask'][:60] for r in free[:3])}. " if free else "") + "".join(f"{f['a']['who']} and {f['b']['who']} contradict each other on \"{f['ask'][:80]}\"" + (f"; {next(x['who'] for x in (f['a'], f['b']) if x['right'])} is right. " if f["a"]["right"] != f["b"]["right"] else "; neither matches the answer you gave. " if not f["a"]["right"] else ". ") for f in fights[:2]) + (f"{n_(len(none), 'question')} nobody got right. " if none and L else "") + ("Too few answers to call one the best. " if few else "") + "I asked no AI for this and changed no setting."
    return {"say": say, "board": L, "tests": rows, "contradictions": fights, "enough": {r["ask"]: r["enough"] for r in rows if r["enough"]}, "rows": [[x["who"], f"{x['right']} of {x['answers']}", money(x), f"{x['seconds']:g} s" if x["seconds"] is not None else "not reported"] for x in L]}
