"""What he likes, said the way people say it ("I prefer calls in the afternoon"), kept as one of his memories (core/tools_memory.py), and used when a time is looked for: calls go into the hours he likes for calls,
and hours he keeps for something else stay free when there is another gap. A new wish about the same thing replaces the old one, which stays readable. Also the report made out of one paper, with where it came from."""
import datetime as dt, re
from . import context, search as S, store, tools_docs as D, tools_everyday as E, tools_memory as ME
from .tools import Refused, tool

G, T = "Missions and memory", {"type": "string", "maxLength": 300}
PART = {"morning": (8, 12), "afternoon": (12, 18), "evening": (18, 21), "noon": (12, 14), "lunch": (12, 14)}; W_ = re.compile(r"\b(morning|afternoon|evening|noon|lunch)s?\b", re.I)
stems = lambda s: {S.stem(w) for w in context.words(str(s or ""))} - {S.stem(w) for w in ("time", "with", "work", "prefer", "like")}


def hours(title):
    """what he said about hours for this kind of thing -> (wanted (from, to) or None, [hours kept for something else], his words)"""
    w, want, keep, said = stems(title), None, [], ""
    for m in ME.know("preference"):
        a, b = str(m.get("subject") or ""), str(m.get("value") or ""); p, q = W_.search(b), W_.search(a)
        if p and stems(W_.sub(" ", a)) & w and not want: want, said = PART[p[1].lower()], m["text"]
        elif q and stems(W_.sub(" ", b)) & w and not want: want, said = PART[q[1].lower()], m["text"]
        elif q and not stems(W_.sub(" ", b)) & w: keep.append((*PART[q[1].lower()], m["text"]))
    return want, keep, said
def pick(gaps, minutes, title):
    """the first gap that fits what he likes -> (start, a few words why or ""); gaps = [(from, to)] in seconds"""
    want, keep, said = hours(title); at = lambda t, h: dt.datetime.fromtimestamp(t).replace(hour=0, minute=0, second=0, microsecond=0).timestamp() + h * 3600
    if want:
        for a, b in gaps:
            lo, hi = max(a, at(a, want[0])), min(b, at(a, want[1]))
            if hi - lo >= minutes * 60: return lo, f"as you like it: {said}"
        return gaps[0][0], f"nothing is free in the hours you like ({said}), so this is the next best"
    for a, b in gaps if keep else ():
        lo = a
        for h0, h1, _ in sorted(keep): lo = at(a, h1) if at(a, h0) <= lo < at(a, h1) or lo < at(a, h0) < lo + minutes * 60 else lo
        if b - lo >= minutes * 60: return lo, "" if lo == a else f"I left the hours you keep: {keep[0][2]}"
    return gaps[0][0], f"it falls into hours you keep ({keep[0][2]}); there was no other gap" if keep and any(at(gaps[0][0], h0) <= gaps[0][0] < at(gaps[0][0], h1) for h0, h1, _ in keep) else ""


@tool("prefer", "Keep what you like; a new wish about the same thing replaces the old one", G, "write", {"what": T, "like": T}, need=["what", "like"])
def prefer(ctx, what, like):
    what = re.sub(r"^(?:my|to have|to do|doing|having|the) ", "", what.strip(), flags=re.I); like = re.sub(r"^(?:in|on|at|during|to be|with) (?:the )?", "", like.strip(" ."), flags=re.I); m, was = ME.save(ctx, f"You prefer {what} in the {like}" if W_.fullmatch(like) else f"You prefer {what}: {like}", "preference", what.lower(), like)
    return {"say": f"Kept: {what}, {'in the ' + like if W_.fullmatch(like) else like}." + (f" It replaces: \"{was[0]['text']}\"." if was else "") + (" I use it when I look for a time." if W_.search(like) else ""), "memory": m, "replaced": [x["id"] for x in was], "items": [m]}
@tool("prefer_show", "What you told me you like, all of it or about one thing", G, "read", {"what": T})
def prefer_show(ctx, what=""):
    w = stems(what); L = [m for m in ME.know("preference") if not w or w & stems(f"{m.get('subject')} {m.get('value')} {m['text']}")]
    if not L: return {"say": f"You have not told me what you like for {what} yet." if what else "You have not told me a preference yet. Say, for example: I prefer calls in the afternoon.", "items": []}
    return {"say": " ".join(f"{m['text'].rstrip('.')}." for m in L[:6]), "items": L[:12]}


@tool("report_make", "A report made out of one paper: its telling lines, every number and date, what is open; it says which file and which version it came from, and goes to a project", D.DOC, "write", {"what": T, "project": T})
def report_make(ctx, what="this document", project=""):
    from .tools_able import gist
    r = context.one(None, what, "what") if re.match(r"(?:this|that|it|the (?:first|second|third|last|next|other))\b", what, re.I) else None; d = D.doc(r["id"]) if r and r["kind"] == "doc" else D.take(r) if r and r["kind"] == "file" else r if r and S.body(r).strip() else D.doc(what); t = D.text(d) if d["kind"] == "doc" else S.body(d)
    if not t.strip(): raise Refused("There are no words in it that I can read here.", "bad_input")
    p = context.one("project", project) if project else context.project() or next((x for x in store.find("project", scope="real", limit=300) if d["client"] and x["client"] == d["client"]), None); lines = [x.strip(" -*#•\t") for x in re.split(r"(?<=[.!?])\s+(?=[A-Z])|\n+", t) if len(x.strip(" -*#•\t")) > 3]
    num = [x for x in lines if re.search(r"\d", x) or D.DATE.search(x)][:12]; open_ = [x for x in lines if re.search(r"\?|\b(?:might|maybe|open|tbd|to be decided|not yet|missing|unclear)\b", x, re.I)][:8]; b = lambda L: "\n".join(f"- {x}" for x in L); sha = d.get("sha") or f"version {d['rev']}"; from_ = d.get("path") or d["title"]
    sec = [{"id": "short", "head": "In short", "text": b(gist(t))}, {"id": "numbers", "head": "Numbers and dates", "text": b(num) or "None in it."}, {"id": "open", "head": "Open", "text": b(open_) or "Nothing in it is marked as open."}, {"id": "from", "head": "Made from", "text": f"{from_} ({sha[:12]}), read {D.today()}. Every line above is a line of it, word for word; nothing was added."}]
    x = D.save(ctx, f"Report: {d['title']}", "report", sec, key=f"report:{d['id']}", client=(p or d)["client"], made_from=d["id"], source_sha=sha); store.link(x["id"], d["id"], "made from"); [store.link(x["id"], p["id"], "in")] if p else None
    return D.answer(x, f"Report on {d['title']}: {D.n_(len(gist(t)), 'telling line')}, {D.n_(len(num), 'number or date', 'numbers and dates')}, {len(open_) or 'nothing'} open." + (f" It is with {p['title']}." if p else " Say to which project it belongs, and I link it.") + " It names its source, and it is yours to change.", project=p and p["id"], source=d["id"], text=D.text(x), of=r if r and r["kind"] == "file" else d)


IT = r"(?:this|that|it|(?:this|that|the) (?:file|document|paper|one|note|call|text|page|proposal|contract|result)|the (?:first|second|third|last) (?:one|file|result|document))"; TO = r"(?:,? (?:and )?(?:(?:link|add|save|file|attach|put|connect) it (?:to|with|in|into)|for|in|into|to) (?:the |my )?(?P<project>(?!client\b).+?)(?: project)?)?"
DAYS = r"(?:(?:in )?(?:the )?(?:early |late )?(?:mornings?|afternoons?|evenings?)|(?:at |around )?(?:noon|lunch(?: ?time)?))"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, a) for p, t, a in (
    (rf"(?:no,? |actually,? |sorry,? )?i(?:'d| would)? (?:now )?(?:prefer|like|want|rather have)(?: to have)? (?:my |the )?(?P<what>[\w' -]{{3,40}}?) (?P<like>{DAYS})(?:,? (?:not|instead of|rather than) .+)?(?: (?:now|instead|from now on))?", "prefer", {}),
    (rf"(?:no,? |actually,? )?i(?:'d| would)? (?:now )?(?:prefer|like|rather have) (?P<like>{DAYS}) for (?:my |the )?(?P<what>[\w' -]{{3,40}}?)(?:,? (?:not|instead of|rather than) .+)?", "prefer", {}),
    (r"(?:what|when) do i (?:prefer|like)(?: (?:to have|for|my))* (?P<what>.+?)|what are my preferences(?: for (?P<what2>.+))?|(?:show|list)(?: me)? my preferences|what do i (?:like|prefer)|what is my preference(?: for (?P<what3>.+))?", "prefer_show", {}),
    (rf"(?:make|write|create|build|draft|prepare|do)(?: me)? (?:a |an |the )?(?:short |quick |brief |one[- ]page |small )*(?:report|overview) (?:from|of|out of|on|about) (?P<what>{IT}){TO}", "report_make", {}),
    (rf"(?:summari[sz]e|sum up) (?P<what>{IT})(?:,? and (?:link|add|save|file|attach|put|connect) (?:it|the summary|the report) (?:to|with|in|into) (?:the |my )?(?P<project>.+?)(?: project)?)?", "report_make", {}),
    (r"(?:open|show|read)(?: me)? (?P<path>(?:~|[A-Za-z]:|/)[\\/][^?]*|/[^?]+)", "file_read", {}),
)]
E.SAY[:0] = [x for x in _new if not any(x[0].pattern == y[0].pattern for y in E.SAY)]
