"""Documents by voice: an outline out of a brief, notes put together, a memo on one page, facts with the day they were checked, a PDF that is read back before he gets it, two versions side by side, a copy without private things.
A document is a record of kind "doc" (core/docs.py says how it looks) with every version kept; a file in an approved folder is read into one and never changed. What is missing is marked [Missing: ...], not made up. Nothing is sent."""
import collections, datetime as dt, difflib, hashlib, html as H, json, pathlib, re, time
from agency.os import calls, sections as brand, studio
from . import brain, context as X, docs as D, missions, search as S, store, tools_mac, weave
from .tools import Refused, tool

DOC, T, LONG, N = "Documents", {"type": "string", "maxLength": 1000}, {"type": "string", "maxLength": 60000}, {"type": "integer"}
def n_(n, one, more=None): return f"{n:,} {one if n == 1 else more or one + 's'}"
def join(L): L = [str(x) for x in L]; return ", ".join(L[:-1]) + (" and " if len(L) > 1 else "") + L[-1] if L else ""
def sents(t): return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"“$])|\n+", t) if s.strip()]
norm = lambda s: re.sub(r"[^a-z0-9$%]+", " ", s.lower()).strip()
today = lambda: store.nice(dt.date.today(), "%B %d, %Y")
def client(q=""):
    """(slug, name) of the client he means: named, or of the project he is in"""
    if q: c = X.one("contact", q, "client"); return c["client"], c.get("company") or c["name"]
    p = X.project(); s = (p or {}).get("client") or ""; c = next(iter(store.find("company", limit=1, slug=s)), None) or next((x for x in store.find("contact", limit=5000) if s and x["client"] == s), {}); return s, c.get("company") or c.get("name") or (p or {}).get("title") or ""
def text(d):
    if d.get("book"): return "\n".join("\t".join(str(c.get("v")) for c in s["cells"].values()) for s in d["book"])
    return "\n".join(filter(None, ("\n".join(filter(None, [s.get("head"), s.get("text"), *("\t".join(map(str, r)) for r in s.get("rows") or []), s.get("note")])) for s in d.get("sections") or [])))
def save(ctx, title, form, sections=(), id=None, key=None, client="", by=None, **more):
    key = None if id else key or f"{form}:{title}"; was = next((x for x in store.find("doc", client=client, limit=3000) if x["key"] == key), None) if key and (by or ctx["agent"]) != "owner" and "path" not in more else None; kept = []
    if was and (was.get("sections") or sections): sections, kept = weave.his(was, store.history(was["id"])[::-1], list(sections)); id, key = was["id"], None                       # an agent writes it again: the parts he changed himself stay his
    d = store.put("doc", {"title": title, "form": form, "sections": list(sections), **({"kept": kept} if kept else {}), **more}, id=id, key=key, client=client, by=by or ctx["agent"]); d = store.put("doc", {"text": text(d)[:80000]}, id=d["id"], by=by or ctx["agent"], keep=False); store.meta("doc_now", d["id"]); return d
def folder(d, name=""): f = store.home() / "documents" / (d["client"] or "general") / name; f.mkdir(parents=True, exist_ok=True); return f
def write(d, ext, data, tag=""): f = folder(d) / f"{re.sub(r'[^A-Za-z0-9 ._&-]+', '', d['title']).strip(' .')[:80] or 'Document'}{tag}.{ext}"; f.write_bytes(data); return str(f)
def answer(d, say, **k): return {"say": say, "doc": d["id"], "items": [{"id": d["id"], "kind": "doc", "title": d["title"]}], **k}
GEN = set("the a an this that my our these those document doc memo report proposal contract agreement deck presentation slides workbook spreadsheet sheet table file csv pdf page letter please current open first two both versions version".split())
FORMS = {"deck": ("deck",), "presentation": ("deck",), "slide": ("deck",), "workbook": ("book",), "spreadsheet": ("book",), "sheet": ("book",), "csv": ("book",), "form": ("form",), "questionnaire": ("form",)}
EXT = {"deck": (".pptx",), "book": (".xlsx", ".csv", ".tsv"), "": (".pdf", ".docx", ".md", ".txt", ".html")}
def take(r):
    """a file from an approved folder -> a document record. The file stays as it is; read again only when it changed"""
    f = tools_mac.inside(r["path"]); b = f.read_bytes()[:80_000_000]; sha = hashlib.sha256(b).hexdigest()[:24]; e = f.suffix.lower(); old = next(iter(store.find("doc", limit=1, path=str(f))), None)
    if old and old.get("sha") == sha: return old
    more = {"path": str(f), "sha": sha, "file": r["id"]}; ctx = {"agent": "import"}; key = f"file:{f}"
    if e == ".xlsx": return save(ctx, f.stem, "book", key=key, client=r["client"], book=cells(D.xlsx_read(b)), **more)
    if e in (".csv", ".tsv"): R = D.table(b.decode("utf-8-sig", "replace")); return save(ctx, f.stem, "book", key=key, client=r["client"], book=[{"name": f.stem[:31], "cells": {D.ref(y, x): {"v": v, "t": "text"} for y, q in enumerate(R) for x, v in enumerate(q) if v != ""}, "hidden": [], "cols": [], "away": False}], raw=True, **more)
    if e == ".pptx": P = D.pptx_read(b); return save(ctx, f.stem, "deck", [{"id": f"slide-{p['n']}", "head": " ".join(t[0] for q in p["boxes"][:1] for t in q["text"]), "text": "\n".join(t[0] for q in p["boxes"][1:] for t in q["text"]), "note": p["note"]} for p in P], key=key, client=r["client"], slides=P, **more)
    if e == ".pdf": P = bare(D.pdf_pages(b))
    elif e == ".docx": x = D.docx_read(b); P = [{"text": x["text"], "scanned": False}]; more["under"] = {k: x[k] for k in ("head", "foot", "comments", "author", "changes", "hidden")}
    elif e in tools_mac.READS: P = [{"text": t, "scanned": False} for t in b.decode("utf-8", "replace").split("\f")]
    else: raise Refused(f"I cannot read {e or 'that kind of'} files as a document.", "bad_input")
    title, L = "", []
    for i, p in enumerate(P, 1):
        t, Q = D.split(p["text"]); title = title or t
        for s in Q:
            if L and not s["head"]: L[-1]["text"] += "\n" + s["text"]                      # a clause that runs on over the page
            else: L.append({**s, "page": i})
    return save(ctx, title or f.stem, "file", L, key=key, client=r["client"], pages=len(P), scans=[i for i, p in enumerate(P, 1) if p["scanned"]], **more)
def fresh(d):
    """a workbook I made and he changed in Excel since: read it again, his cells are his"""
    f = pathlib.Path(d.get("path") or ""); b = f.read_bytes() if d["form"] == "book" and f.suffix == ".xlsx" and f.is_file() else b""; sha = b and hashlib.sha256(b).hexdigest()[:24]
    return store.put("doc", {"book": cells(D.xlsx_read(b)), "sha": sha}, id=d["id"], by="owner") if b and sha != d.get("sha") else d
def bare(P):
    """pages without the line that stands on the top or bottom of each: the name and the page number"""
    T = [[l for l in p["text"].split("\n") if l.strip()] for p in P]; key = lambda l: re.sub(r"\d+", "#", l); num = re.compile(r"(?:^|.*\t|.* )(?:page )?\d+ of \d+$|^(?:page )?\d+$", re.I)
    for k in (0, -1):
        C = collections.Counter(key(L[k]) for L in T if L)
        for L in T:
            if L and (num.match(L[k]) or len(P) > 2 and C[key(L[k])] > .6 * len(P)): L.pop(k)
    return [{**p, "text": re.sub(r"(?<![.:!?\n])\n(?=[a-z(])", " ", "\n".join(L))} for p, L in zip(P, T)]
def cells(book): return [{**s, "cells": {a: {**c, "v": c["v"].isoformat(), "t": "date"} if isinstance(c.get("v"), dt.date) else c for a, c in s["cells"].items()}} for s in book]
def doc(q="", form=None, many=False):
    """the document his words mean: pointed at, named, the one he works on, or the newest of this client. A file is read into one"""
    q = (q or "").strip(" .?!"); f = form or next((v for k, v in FORMS.items() if re.search(rf"\b{k}s?\b", q, re.I)), None); r = store.get(q) if q else None; S.index(True)
    if r and r["kind"] == "doc": return r
    fits = lambda r: (r["form"] in f if f else r["form"] not in ("book", "deck", "form")) if r["kind"] == "doc" else pathlib.Path(r.get("path", "")).suffix.lower() in EXT[(f or ("",))[0] if (f or ("",))[0] in EXT else ""]
    W = [S.stem(w) for w in re.findall(r"[a-z0-9]+", re.sub(r"\.\w{2,4}\b", "", q.lower())) if w not in GEN]; own = (X.project() or {}).get("client"); P = [r for r in X.pointed(q, ("doc", "file")) or [] if fits(r)] if q and not W else []; now = store.get(store.meta("doc_now") or "")
    L = P or [r for k in ("doc", "file") for r in store.find(k, scope="real", limit=5000) if fits(r) and not (r["kind"] == "file" and S.hidden(r)) and (not W or all(w in norm(f"{r['title']} {r.get('form', '')}") for w in W))]
    if not P and not W: L = ([now] if now and not now["gone"] and fits(now) else []) or [r for r in L if own and r["client"] == own] or L
    if not W and not P and q: K = [r for r in L if any(S.stem(w) in norm(r["title"]) for w in re.findall(r"[a-z]+", q.lower()) if w in ("memo", "report", "proposal", "contract", "agreement", "letter"))]; L = K or L
    if not L: raise Refused(f"I see no {re.sub(r'^(?:the|this|that|my|our|these|those|a) ', '', q, flags=re.I) or 'document'} here. Open it, or put the file in a folder you approved.", "bad_input")
    more = lambda r: len(set(re.findall(r"[a-z0-9]+", r["title"].lower())) - GEN) if W else 0; L.sort(key=lambda r: (more(r), -(r.get("changed") or r["at"]))); seen = set(); L = [r for r in L if not ((k := r.get("path") or r["id"]) in seen or seen.add(k))]; L = [take(r) if r["kind"] == "file" else take({**r, "id": r["file"]}) if r.get("file") else fresh(r) for r in (L[:8] if many else L[:1])]; store.meta("doc_now", L[0]["id"]); return L if many else L[0]
def book_look(c):
    """the client's approved colors and type for a document"""
    b = next(iter(store.find("brandbook", client=c, limit=1)), None) if c else None
    if not b: return None, {}
    C = b["colors"]; g = lambda *k: next((C[x] for x in k if x in C), None); ink = g("ink", "text"); main = g("green", "main", "blue", "navy") or next((h for h in C.values() if brand.contrast(h, "#FFFFFF") >= 4.5 and h != ink), None); return b, {k: v for k, v in (("main", main if main and brand.contrast(main, "#FFFFFF") >= 4.5 else ink), ("ink", ink), ("accent", main)) if v}


# ------------------------------------------------------------------ out of a brief or notes
MONTH = "Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"; DATE = re.compile(rf"\b(?:(?P<m>{MONTH})\.? (?P<d>\d{{1,2}})(?:st|nd|rd|th)?|(?P<y>20\d\d)-(?P<m2>\d\d)-(?P<d2>\d\d)|(?P<m3>\d{{1,2}})/(?P<d3>\d{{1,2}})(?:/\d{{2,4}})?)\b")
def dates(t):
    """[(event, (month, day), as written, the sentence)]"""
    out = []
    for s in sents(t):
        for part in re.split(r", (?:but|and) |; | but ", s):
            for m in DATE.finditer(part): ev = re.search(r"\b(launch|go(?:es)? live|start|begin|deadline|due|deliver|hand ?over|meeting|review|pay)", part, re.I); mo = m["m2"] or m["m3"] or [i for i, x in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1) if m["m"].lower().startswith(x)][0]; out.append(({"go live": "launch", "goes live": "launch", "begin": "start", "due": "deadline"}.get(ev[1].lower(), ev[1].lower()) if ev else "date", (int(mo), int(m["d"] or m["d2"] or m["d3"])), m[0], s))
    return out
PARTS = {"proposal": (("Objective", r"\b(?:goal|aim|so that|because|objective|wants? (?:more|to)|needs? (?:more|to)|problem)\b", "what the client wants to reach"), ("What we build", r"\b(?:pages?|website|site|form|gallery|shop|booking|button|design|build|add|photos?|translat\w+|logo)\b", "what is included"), ("Not included", r"\b(?:not included|without|except|no (?:shop|blog|copy)|exclud\w+|out of scope|later)\b", "what is left out"), ("Price and payment", r"[$€£]\s?\d|\b(?:budget|price|deposit|pay(?:ment)?|invoice)\b", "the price"), ("Dates", DATE.pattern.replace("?P<", "?P<q_") + r"|\b(?:weeks?|deadline|by (?:monday|tuesday|wednesday|thursday|friday))\b", "a start and an end"), ("Who decides", r"\b(?:approves?|decides?|sign(?:s|ed)? off|contact person|owner)\b", "who approves it"), ("Next step", r"\b(?:next step|then we|call (?:back|on)|send (?:her|him|them|us|me)|meeting)\b", "the next step"))}
PARTS["project brief"] = (PARTS["proposal"][0][:2] + ("the client's objective",), ("Scope", *PARTS["proposal"][1][1:]), *PARTS["proposal"][2:6], ("How we know it works", r"\b(?:measure|success|test|check|number of|per (?:week|month))\b", "how success is measured"))
@tool("doc_outline", "Turn a brief or meeting notes into an outline he can edit, with what is missing marked", DOC, "write", {"brief": LONG, "form": T}, hear=[r"(?:turn|make) (?P<brief>(?:this|the|that|these|those) (?:brief|notes?|call|e?-?mail|request|meeting)) into an? (?:proposal |project )?outline", r"(?:draft|write|create|make|prepare) (?:a |the )(?P<form>project brief|proposal outline)(?: (?:from|out of|with) (?P<brief>.+))?"])
def doc_outline(ctx, brief="this one", form="proposal"):
    from .tools_sales import brief_text
    form = "project brief" if "brief" in form else "proposal"; t, src = brief_text("this one" if len(brief.split()) < 6 else brief); c, name = (src["client"], "") if src and src["client"] else client(); name = name or client()[1]; L = sents(re.sub(r"\*\*|^#+ .*$", "", t, flags=re.M)); used, out, miss = set(), [], []; DD = collections.defaultdict(dict)
    for ev, day, w, s in dates(t): DD[ev].setdefault(day, w)
    clash = {ev: list(v.values()) for ev, v in DD.items() if len(v) > 1 and ev != "date"}; at = {"id": src["id"], "title": missions.name(src)} if src else {"title": "what you said"}
    for h, rx, gap in PARTS[form]:
        hit = [s for s in L if re.search(rx, s, re.I)]; hit = [s for s in hit if h in ("Dates", "Price and payment") or s not in used]; used |= set(hit)
        x = "\n".join(f"- {s}" for s in hit) or f"[Missing: {gap}]"; miss += [gap] if not hit else []
        if h == "Dates": x += "".join(f"\n[Decide: the {ev} is {' in one place and '.join(w)} in another]" for ev, w in clash.items())
        out.append({"id": norm(h).replace(" ", "-"), "head": h, "text": x, "src": [at] if hit else []})
    rest = [s for s in L if s not in used and len(s.split()) > 2 and not any(s.lstrip("- ") in o["text"] for o in out)]
    if rest: out.append({"id": "also", "head": "Also said", "text": "\n".join(f"- {s}" for s in rest), "src": [at]})
    d = save(ctx, f"{form[0].upper() + form[1:]} for {name or 'the client'}", form, out, client=c, key=f"{form}:{src['id'] if src else norm(t)[:60]}", sub=today(), status="draft"); store.link(d["id"], src["id"], "from") if src else None
    return answer(d, f"The outline has {n_(len(out), 'part')}: {join(o['head'] for o in out)}. " + "".join(f"The {ev} date contradicts itself: {join(w)}. Which one? " for ev, w in clash.items()) + (f"Missing, and marked in it: {join(miss)}. " if miss else "Nothing is missing. ") + "Every part names where it comes from.", missing=miss, clash=clash, path=write(d, "docx", D.docx(d)))
@tool("doc_part", "Change one part of the document he works on", DOC, "write", {"head": T, "words": LONG, "what": T}, need=["head", "words"], hear=[r"(?:set|change|write) the (?P<head>.+?) (?:part|section|paragraph)(?: of (?:the|this) (?P<what>document|memo|report|proposal|brief))? to [\"“]?(?P<words>.+?)[\"”]?$"])
def doc_part(ctx, head, words, what=""):
    d = doc(what); L = [dict(s) for s in d["sections"]]; x = next((s for s in L if norm(head) in norm(s["head"])), None)
    if not x: raise Refused(f"It has no {head} part. It has: {join(s['head'] for s in L if s['head'])}.", "bad_input")
    x["text"] = words; d = save(ctx, d["title"], d["form"], L, id=d["id"], by="owner"); return answer(d, f"{x['head']} is changed. The version before is kept.")
TOPIC = (("Price and payment", r"[$€£]\s?\d|\b(?:price|pay|deposit|budget|invoice)"), ("Dates", DATE.pattern.replace("?P<", "?P<q_") + r"|\b(?:deadline|tomorrow|weeks?)\b"), ("What we agreed", r"\b(?:agreed|promised|decided|approved|yes to|will)\b"), ("What the client wants", r"\b(?:wants?|needs?|asked|would like|prefers?)\b"), ("Everything else", r""))
@tool("doc_combine", "Put approved notes together in one document that says where every line comes from", DOC, "write", {"what": T}, hear=[r"(?:combine|merge|put together) (?P<what>(?:these|the|those|all|my)(?: \w+){0,2}? notes)(?: (?:into|in|as) .+)?"])
def doc_combine(ctx, what=""):
    c, name = client(); P = X.pointed("these", ("note", "decision", "call", "draft", "doc")) or []; P = P if len(P) > 1 else [r for k in ("note", "decision") for r in store.find(k, scope="real", limit=500) if not c or r["client"] == c]; ok = lambda r: r["kind"] == "decision" or r.get("status") in ("approved", "done") or r.get("approved") is True; A = sorted(filter(ok, P), key=lambda r: r["made"]); no = [r for r in P if not ok(r)]
    if not A: raise Refused(f"None of {n_(len(P), 'note')} here is approved yet. Say: approve this note." if P else "There are no notes here yet.", "bad_input")
    G, twice, seen = collections.defaultdict(list), [], []
    for i, r in enumerate(A, 1):
        for s in sents("\n".join(filter(None, [r["title"] if r["kind"] == "decision" else "", S.body(r)]))):
            old = next((o for o in seen if norm(o["t"]) == norm(s) or difflib.SequenceMatcher(None, norm(o["t"]), norm(s)).ratio() > .92), None)
            if old: old["n"] += [i] if i not in old["n"] else []; twice.append(s); continue
            seen.append(o := {"t": s, "n": [i]}); G[next(h for h, rx in TOPIC if re.search(rx, s, re.I))].append(o)
    L = [{"id": norm(h).replace(" ", "-"), "head": h, "text": "\n".join(f"- {o['t']} [{', '.join(map(str, o['n']))}]" for o in G[h])} for h, _ in TOPIC if G[h]] + [{"id": "sources", "head": "Sources", "text": "\n".join(f"- [{i}] {missions.name(r)}, {store.nice(dt.datetime.fromtimestamp(r['made']), '%b %d')}" for i, r in enumerate(A, 1))}]
    d = save(ctx, f"Notes on {name or 'this project'}", "notes", L, client=c, sub=today()); [store.link(d["id"], r["id"], "from") for r in A]
    return answer(d, f"{n_(len(A), 'approved note')} in one document, {n_(len(L) - 1, 'part')}; every line has the number of its source. " + (f"{n_(len(twice), 'passage')} stood in two notes: written once, with both sources. " if twice else "") + (f"Left out, not approved: {join(missions.name(r) for r in no[:4])}." if no else ""), twice=twice, left=[r["id"] for r in no], path=write(d, "docx", D.docx(d)))
@tool("note_ok", "Approve a note so it may go into documents", DOC, "write", {"what": T}, hear=[r"approve (?P<what>(?:this|that|the|my) (?:.+ )?note(?: about .+)?)$"])
def note_ok(ctx, what="this note"): r = X.one("note", re.sub(r"\bnote\b", "", what) if len(what.split()) > 2 else "this one"); store.put("note", {"status": "approved"}, id=r["id"], by="owner"); return {"say": f"Approved: {missions.name(r)}.", "note": r["id"]}


# ------------------------------------------------------------------ for a reader
LIMIT = re.compile(r"\b(?:not|never|only|except|unless|estimated?|assum\w+|limit\w*|cannot|can't|doesn't|isn't|may|risk\w*|exclud\w+|approximate\w*|based on|sample)\b", re.I)
PLAIN = {"conversion rate": "share of visitors who get in touch", "bounce rate": "share of visitors who leave at once", "call to action": "button", "CTA": "button", "latency": "waiting time", "page load": "loading time", "LCP": "time until the main picture shows", "SEO": "being found on Google", "responsive": "made to fit every screen", "deployed": "put online", "deployment": "going online", "metadata": "the lines Google shows", "analytics": "visitor numbers", "optimized": "improved", "optimize": "improve", "utilize": "use", "leverage": "use", "implemented": "built", "implement": "build", "functionality": "feature", "backend": "part behind the scenes", "frontend": "part visitors see", "stakeholders": "the people who decide", "KPI": "number we watch", "iterate": "improve step by step", "caching": "remembering what was loaded", "redirects": "forwarding of old addresses", "schema markup": "labels for Google", "above the fold": "on the first screen"}
def easy(t):
    for a, b in PLAIN.items(): t = re.sub(rf"\b{a}\b", lambda m: b[0].upper() + b[1:] if m[0][0].isupper() and not a.isupper() else b, t, flags=0 if a.isupper() else re.I)
    return t
nums = lambda t: {x.replace(",", "").rstrip(".") for x in re.findall(r"\d[\d,.]*", t)}
def kept(s, t):
    """is what this sentence says still in the text?"""
    W = {S.stem(w) for w in re.findall(r"[a-z]{4,}", s.lower())}; V = {S.stem(w) for w in re.findall(r"[a-z]{4,}", t.lower())}; return any(LIMIT.search(x) and len(W & {S.stem(w) for w in re.findall(r"[a-z]{4,}", x.lower())}) >= .34 * len(W) for x in sents(t)) and nums(s) <= nums(t) and bool(W & V)
@tool("doc_plain", "Rewrite a technical report for a client, with every limit still in it", DOC, "write", {"what": T}, hear=[r"(?:explain|rewrite|translate|put) (?P<what>(?:this|the|that|my) (?:\w+ )?(?:report|document|memo|file|audit|page)) (?:to|for|in|into) (?:a |the |my |our )?(?:clients?|customers?|normal person|plain (?:words|language|english))"])
def doc_plain(ctx, what=""):
    d = doc(what); t = text(d); must = [s for s in sents(t) if LIMIT.search(s) and len(s.split()) > 3]; r = brain.ask("Rewrite this report for a client who is not technical. Short sentences, no jargon, keep every number, every name and every limit or warning. Only the text, no greeting.", ctx["agent"], {"kind": "quick", "data": t[:20000]}); a = r["say"] if r.get("route") not in ("none", "refused") else ""
    odd = [s for s in sents(a) if nums(s) - nums(t)]; a = "\n".join(s for s in sents(a) if s not in odd); own = not a.strip(); a = easy(t) if own else a; back = [s for s in must if not kept(s, a)] if not own else []
    L = [{"id": "text", "head": "", "text": a}] if not own else [{**{k: v for k, v in s.items() if k != "page"}, "head": easy(s["head"]), "text": easy(s["text"])} for s in d["sections"]]; L += [{"id": "limits", "head": "Good to know", "text": "\n".join(f"- {easy(s)}" for s in back)}] if back else []
    n = save(ctx, f"{d['title']}, in plain words", "report", L, client=d["client"], key=f"plain:{d['id']}", sub=d.get("sub") or today()); store.link(n["id"], d["id"], "from"); return answer(n, f"{d['title']} in plain words. " + ("No AI was there, so I only swapped the technical words. " if own else "") + (f"The rewrite had dropped {n_(len(back), 'limit')}; I put {'it' if len(back) == 1 else 'them'} back under “Good to know”: {easy(back[0])} " if back else f"All {n_(len(must), 'limit')} in it are still there. " if must else "") + (f"I took out {n_(len(odd), 'sentence')} with a number the report does not have. " if odd else "") + "The original is unchanged.", back=back, odd=odd, text=text(n), path=write(n, "docx", D.docx(n)))
FILL = re.compile(r"\b(?:very|really|quite|basically|actually|simply|just|in order (?=to)|at this point in time|please note that|it should be noted that|it is important to note that|as you know,?|as mentioned (?:before|above),?|needless to say,?|in general,?|overall,?)\s*", re.I)
def look_pages(d, size): _, n, notes = D.pdf(d, size); return n, notes
@tool("doc_shorten", "Make a document fit a number of pages, counted on the real pages, without losing a number or a limit", DOC, "write", {"what": T, "pages": T}, hear=[r"(?:make|get|shorten|cut|fit|bring) (?P<what>(?:this|the|that|my) (?:memo|document|letter|report|page|proposal|text))(?: to| down| fit| on| onto| into)* (?P<pages>one|two|three|1|2|3|a single) pages?"])
def doc_shorten(ctx, what="", pages="1"):
    want = {"one": 1, "two": 2, "three": 3, "a single": 1}.get(pages) or int(pages); d = doc(what); L = [dict(s) for s in d["sections"]]; x = {**d, "sections": L}; was, notes = look_pages(x, 10.5); size, did = 10.5, []; n = was; first = text(d)
    if n > want:
        seen, cut = set(), 0
        for s in L:
            keep = []
            for l in (s.get("text") or "").split("\n"):
                q = [y for y in sents(l) if len(y.split()) < 5 or not (norm(y) in seen or seen.add(norm(y)))]; cut += len(sents(l)) - len(q); q = [FILL.sub("", y) for y in q]; keep.append(" ".join(y[:1].upper() + y[1:] for y in q)) if q else None
            s["text"] = "\n".join(keep)
        did += [f"{n_(cut, 'repeated sentence')} out"] if cut else []; n, notes = look_pages(x, size)
    if n > want:
        r = brain.ask(f"Shorten every part to about {max(30, int(90 * want / n))}% of its words. Keep every number, name, date and limit. Answer with one line per part: its name, a colon, the new text.", ctx["agent"], {"kind": "quick", "data": "\n".join(f"{s['id']}: {s['text']}" for s in L if s.get("text"))[:24000]}); got = dict(re.findall(r"(?m)^\W*([a-z0-9-]+): *(.+)$", r["say"])) if r.get("route") not in ("none", "refused") else {}; k = 0
        for s in L:
            a = got.get(s["id"])
            if a and nums(a) == nums(s["text"]) and all(kept(y, a) for y in sents(s["text"]) if LIMIT.search(y)) and len(a) < len(s["text"]): s["text"] = a; k += 1
        did += [f"{n_(k, 'part')} tightened"] if k else []; n, notes = look_pages(x, size)
    while n > want and size > 9: size -= .5; n, notes = look_pages(x, size)
    did += [f"the letters set to {size:g} points"] if size < 10.5 else []; w = save(ctx, f"{d['title']}, short", d["form"] if d["form"] != "file" else "memo", [{k: v for k, v in s.items() if k != "page"} for s in L], client=d["client"], key=f"short:{d['id']}", size=size, look=d.get("look") or {}); b, n, notes = D.pdf(w, size); lost = nums(first) - nums(text(w)); big = sorted((s for s in L if s.get("text")), key=lambda s: -len(s["text"]))[:2]
    return answer(w, (f"It fits on {n_(n, 'page')} now, it was {was}. " if n <= want < was else f"It already fits on {n_(n, 'page')}. " if was <= want else f"It is {n_(n, 'page')} now, it was {was}. What is left is facts, so I stop here: the longest parts are {join(s['head'] or 'the start' for s in big)}; tell me which can go. ") + (f"Done: {join(did)}. " if did else "") + (f"The table: {join(notes)}, so nothing runs off the page. " if notes else "") + ("Every number is still in it." if not lost else f"Gone with the repeated lines: {join(sorted(lost))}."), pages=n, was=was, notes=notes, path=write(w, "pdf", b))
@tool("fact_sheet", "A company fact sheet: approved facts, each with where it comes from and the day it was checked", DOC, "write", {"client": T}, hear=[r"(?:create|make|build|write|prepare) (?:me )?(?:a |the )?(?:one[- ]page )?(?:company |client )?fact ?sheet(?: (?:for|about|of|on) (?P<client>.+))?"])
def fact_sheet(ctx, client=""):
    c, name = globals()["client"](client); b = calls.client_brief(c, "real"); F = (b or {}).get("facts") or {}; day = lambda s: store.nice(dt.datetime.fromisoformat(s) if isinstance(s, str) else dt.datetime.fromtimestamp(s), "%b %d, %Y"); co = next(iter(store.find("company", client=c, limit=1)), {})
    if not F: raise Refused(f"There are no approved facts about {name or 'this company'} yet. Say: note for the client: hours are ...", "bad_input")
    was = {}
    for h in store.history(b["id"]):
        for k, v in (h["data"].get("facts") or {}).items():
            if k in F and v["value"] != F[k]["value"]: was[k] = (v["value"], F[k].get("checked") or b["at"])
    old = [k for k, v in F.items() if v.get("checked") and (time.time() - dt.datetime.fromisoformat(v["checked"]).timestamp()) > 180 * 86400]; src = lambda s: missions.name(store.get(s)) if s and store.get(s) else str(s or "you")
    R = [["What", "Fact", "Checked", "Where it comes from"]] + [[(calls.LABEL.get(k) or k).removeprefix("the ").capitalize(), calls.listed(v["value"]) if isinstance(v["value"], list) else str(v["value"]), day(v.get("checked") or b["at"]), src(v.get("source"))] for k, v in F.items()]
    L = [{"id": "facts", "head": "Approved facts", "rows": R}] + ([{"id": "changed", "head": "What changed", "text": "\n".join(f"- {(calls.LABEL.get(k) or k).capitalize()}: was {calls.listed(v) if isinstance(v, list) else v} until {day(t)}." for k, (v, t) in was.items())}] if was else []); d = save(ctx, f"{name}: fact sheet", "facts", L, client=c, sub=join(filter(None, [co.get("trade"), co.get("town")])) or today())
    return answer(d, f"{n_(len(F), 'approved fact')} about {name}, each with its day and source. " + "".join(f"{(calls.LABEL.get(k) or k).capitalize()} changed on {day(t)}: it was {calls.listed(v) if isinstance(v, list) else v}, now {calls.listed(F[k]['value']) if isinstance(F[k]['value'], list) else F[k]['value']}. " for k, (v, t) in was.items()) + (f"Older than half a year, ask again: {join(old)}. " if old else ""), changed={k: v[0] for k, v in was.items()}, old=old, path=write(d, "pdf", D.pdf(d)[0]))


# ------------------------------------------------------------------ look, PDF
@tool("style_apply", "Put the client's approved colors and headings on a document; what is meant to differ stays", DOC, "write", {"what": T}, hear=[r"apply (?:the |our |their )?(?:approved )?(?:style ?guide|brand style|house style|brand look)(?: (?:to|on) (?P<what>.+))?"])
def style_apply(ctx, what=""):
    d = doc(what); b, look = book_look(d["client"] or client()[0])
    if not b: raise Refused("There is no approved style for this client yet. Say: the brand colors are main #1F3A2C, text #23291F.", "not_ready")
    L, ch, keep = [], [], []; case = b.get("headings") or "sentence"; bad = [w.lower() for w in b.get("avoid") or []]
    for s in d["sections"]:
        s = dict(s)
        if s.get("keep"): keep.append((s["head"] or "one part", s["keep"])); L.append(s); continue
        h = s["head"][:1].upper() + " ".join(w if i == 0 or w.isupper() and len(w) < 5 or w in (b["title"] + d["title"] + (s.get("text") or "")).split() else w.lower() for i, w in enumerate(s["head"].split()))[1:] if case == "sentence" and s["head"] else s["head"]
        if h != s["head"]: ch.append(f"“{s['head']}” is now “{h}”"); s["head"] = h
        if s.get("color"): ch.append(f"{h} lost its own color {s.pop('color')}")
        if s.get("picture"):
            a = next((a for a in store.find("asset", client=d["client"], limit=500) if a["key"] == s["picture"]), None); why = "not in the client's pictures" if not a else next((f"the style excludes {w}" for w in bad if w in norm(f"{a['title']} {a['alt']}")), "") or ("its rights are for review only" if re.search(r"internal|review only|not cleared", a["rights"], re.I) else "")
            if why: ch.append(f"the picture {s.pop('picture')} is out: {why}")
        L.append(s)
    d = save(ctx, d["title"], d["form"], L, id=d["id"], look=look, client=d["client"]); return answer(d, f"The approved style is on {d['title']}: {join(f'{k} {v}' for k, v in look.items())}. " + (f"Changed: {'; '.join(ch)}. " if ch else "The words needed no change. ") + (f"Left as it was on purpose: {join(f'{h} ({w})' for h, w in keep)}. " if keep else ""), changed=ch, kept=[h for h, _ in keep], look=look, path=write(d, "pdf", D.pdf(d)[0]))
@tool("part_keep", "Leave one part of a document out of the style, with the reason", DOC, "write", {"head": T, "why": T}, need=["head"], hear=[r"keep the (?P<head>.+?) (?:part|section) as it is(?:,? because (?P<why>.+))?$"])
def part_keep(ctx, head, why=""):
    d = doc(); L = [dict(s) for s in d["sections"]]; x = next((s for s in L if norm(head) in norm(s["head"])), None)
    if not x: raise Refused(f"{d['title']} has no {head} part.", "bad_input")
    x["keep"] = why or "you said so"; d = save(ctx, d["title"], d["form"], L, id=d["id"], by="owner"); return answer(d, f"{x['head']} stays as it is.")
OPEN = re.compile(r"\[(?:Missing|Decide|Not verified|Proof to come)[^\]]*\]")
@tool("doc_pdf", "Make a PDF and read it back: pages, every word, the head of a table again on the next page", DOC, "write", {"what": T}, hear=[r"(?:export|make|save|create|give me) (?:me )?(?:a |the |this (?:as )?(?:a )?|it as a )?(?:client[- ]ready |final |finished )?pdf(?: (?:of|from|out of) (?P<what>.+))?", r"(?:export|save) (?P<what>(?:this|the|that|my) \w+) as (?:a )?(?:client[- ]ready )?pdf"])
def doc_pdf(ctx, what=""):
    d = doc(what); b, n, notes = D.pdf(d, d.get("size") or 10.5); P = D.pdf_pages(b); W = lambda t: re.findall(r"\w+", re.sub(r"\*\*|__", "", t).encode("cp1252", "ignore").decode("cp1252")); have = collections.Counter(w for p in P for w in W(p["text"])); lost = [w for w, k in collections.Counter(W(text({"sections": [{k: v for k, v in s.items() if k != "note"} for s in d["sections"]]}) + " " + d["title"])).items() if have[w] < k and len(w) > 3]; gaps = OPEN.findall(text(d)); over = []
    for s in d["sections"]:
        if s.get("rows") and not any("row by row" in x for x in notes):
            head = [i for i, p in enumerate(P, 1) if "\t".join(map(str, s["rows"][0])) in p["text"]]; body = [i for i, p in enumerate(P, 1) if any("\t".join(map(str, r)) in p["text"] for r in s["rows"][1:])]
            if len(body) > 1: over.append({"head": s["head"], "pages": body, "ok": set(body) <= set(head)})
    f = write(d, "pdf", b); store.log("jarvis", f"PDF of {d['title']}, {n} pages", ref=d["id"])
    return answer(d, f"The PDF has {n_(n, 'page')}" + (". " if len(P) == n else f", but I read {len(P)} back: look at it before it goes out. ") + (f"I read it back: {len(lost)} words are not in it: {join(lost[:5])}. " if lost else "I read it back and every word is there, as text a screen reader can say. ") + "".join(f"The table {o['head']} runs over pages {join(o['pages'])}; " + ("its head is again on every page and no row is cut. " if o["ok"] else "its head is missing on one of them. ") for o in over) + (f"It is not ready for a client: {n_(len(gaps), 'gap')} still in it: {join(gaps[:3])}. " if gaps else "Ready for the client. Nothing was sent. ") + (f"Note: {join(notes)}." if notes else ""), pages=n, tables=over, lost=lost, gaps=gaps, ready=not gaps and not lost, path=f)


# ------------------------------------------------------------------ versions
def pair(q):
    """the two versions he means: pointed at, or the two newest of one family that fits his words"""
    from .tools_ready import _family, _ver
    P = [r for r in X.pointed("these", ("file", "doc")) or []] if X.THAT.match("these") else []; W = [g for w in re.findall(r"[a-z]+", q.lower()) if w not in ("the", "these", "two", "revisions", "revision", "versions", "version", "drafts", "document", "my", "our", "both") for g in [S.group(S.stem(w))]]
    if len(P) != 2:
        S.index(True); own = (X.project() or {}).get("client"); L = [r for r in store.find("file", scope="real", limit=5000) if not S.hidden(r) and pathlib.Path(r["path"]).suffix.lower() in EXT[""] and (not W or any(any(g in norm(r["title"]) for g in G) for G in W)) and (not own or r["client"] == own)]; F = collections.defaultdict(list); [F[_family(r)].append(r) for r in L]; best = max((v for v in F.values() if len(v) > 1), key=lambda v: max(r.get("changed") or 0 for r in v), default=None)
        if not best: raise Refused(f"I need two versions of one {'document' if not W else re.sub(r'^(?:the|these|two|my|our|both) ', '', q)}; I see {len(L)} that could be one.", "bad_input")
        P = sorted(best, key=lambda r: (_ver(r), r.get("changed") or 0))[-2:]
    return [take(r) if r["kind"] == "file" else r for r in P]
KINDS = (("price", r"[$€£]\s?\d|\b(?:price|fee|deposit|payment|cost)\b"), ("scope", r"\b(?:scope|pages?|deliver\w*|revisions?|rounds?|include[sd]?|service)\b"), ("dates", DATE.pattern.replace("?P<", "?P<q_") + r"|\b(?:days?|weeks?|term)\b"))
def compare(a, b):
    """what changed between two documents, clause by clause; a clause that only moved is said to have moved"""
    A, B = ([s for s in d["sections"] if s["head"] or s["text"]] for d in (a, b)); body = lambda s: norm(re.sub(r"^\d+[.)] ", "", s["head"]) + " " + s["text"]); hd = lambda s: norm(re.sub(r"^\d+[.)] ", "", s["head"])); M, free = {}, set(range(len(A)))
    for test in (lambda x, y: body(x) == body(y), lambda x, y: hd(x) and hd(x) == hd(y), lambda x, y: difflib.SequenceMatcher(None, body(x), body(y)).ratio() > .6):
        for j, y in enumerate(B):
            if j not in M: i = next((i for i in sorted(free, key=lambda i: abs(i - j)) if test(A[i], y)), None); (M.__setitem__(j, i), free.discard(i)) if i is not None else None
    J = sorted(M); best = [[]]                                              # the longest run that kept its order; what is not in it moved
    for j in J: c = max((x for x in best if not x or M[x[-1]] < M[j]), key=len) + [j]; best.append(c)
    still = set(max(best, key=len)); out = []; cut = lambda s: s["text"] or s["head"]; pg = lambda s: s.get("page", 1); kind = lambda t: next((k for k, rx in KINDS if re.search(rx, t, re.I)), "words")
    for j, y in enumerate(B):
        i = M.get(j)
        if i is None: out.append({"what": y["head"] or cut(y)[:40], "kind": kind(f"{y['head']} {y['text']}"), "how": "new", "was": "", "now": cut(y), "to": pg(y)}); continue
        x = A[i]
        if body(x) != body(y): out.append({"what": y["head"] or x["head"], "kind": kind(f"{y['head']} {y['text']}"), "how": "changed", "was": cut(x), "now": cut(y), "from": pg(x), "to": pg(y)})
        if j not in still: out.append({"what": y["head"] or cut(y)[:40], "kind": "moved", "how": "moved", "was": cut(x), "now": cut(y), "from": pg(x), "to": pg(y), "same": body(x) == body(y)})
    for i in sorted(free): out.append({"what": A[i]["head"] or cut(A[i])[:40], "kind": kind(f"{A[i]['head']} {A[i]['text']}"), "how": "gone", "was": cut(A[i]), "now": "", "from": pg(A[i])})
    return out
@tool("contract_compare", "Two versions of a contract or proposal: what changed in price, scope and dates, on which page, and what only moved", DOC, "write", {"what": T}, hear=[r"(?:compare|check) (?P<what>(?:these|the|my|our|both|two)?(?: two)? ?(?:contract|agreement|proposal|document|offer)s?)(?: revisions?| versions?| drafts?)$", r"what changed between (?P<what>the two (?:contracts|agreements|proposals|documents|offers))"])
def contract_compare(ctx, what=""):
    a, b = pair(what); C = compare(a, b); nm = lambda d: pathlib.Path(d["path"]).name if d.get("path") else d["title"]; order = {"price": 0, "scope": 1, "dates": 2, "words": 3, "moved": 4}; C.sort(key=lambda c: order[c["kind"]]); page = lambda c: f"page {c['from']}" + (f", now page {c['to']}" if c.get("to") and c.get("to") != c["from"] else "") if c.get("from") else f"page {c['to']}"
    say = lambda c: f"{c['what']} moved from place to place, {'its words are the same' if c['same'] else 'and changed'} ({page(c)})" if c["how"] == "moved" else f"{c['kind'].capitalize()}: {c['what']} " + (f"was “{c['was'][:140]}”, is “{c['now'][:140]}”" if c["how"] == "changed" else f"is {c['how']}: “{(c['now'] or c['was'])[:140]}”") + f" ({page(c)})"
    d = save(ctx, f"{nm(a)} against {nm(b)}", "comparison", [{"id": "changes", "head": "What changed", "rows": [["Kind", "Clause", "Before", "After", "Page"]] + [[c["how"] if c["how"] == "moved" else c["kind"], c["what"], c["was"], c["now"], page(c)] for c in C]}] if C else [{"id": "none", "head": "Nothing changed", "text": "The words are the same."}], client=b["client"], key=f"compare:{a['id']}:{b['id']}")
    real = [c for c in C if c["how"] != "moved"]; return answer(d, f"{nm(a)} against {nm(b)}: " + (f"{n_(len(real), 'change')}. " + ". ".join(say(c) for c in C[:6]) + "." if C else "the words are the same.") + " This is what changed, not legal advice.", changes=C, path=write(d, "pdf", D.pdf(d)[0]))
BLANK = r"(?:_{3,}|\.{5,}|\[ *\]|…{2,})"
@tool("sign_check", "What still needs a signature: every field, its page, and the names that are missing", DOC, "read", {"what": T}, hear=[r"what (?:still )?(?:needs|requires) (?:a |my |their |to be )?sign(?:atures?|ed|ing)(?: in (?P<what>.+))?", r"what(?:'s| is) (?:left|missing) to sign(?: in (?P<what>.+))?"])
def sign_check(ctx, what=""):
    d = doc(what or "the contract"); F, P = [], {}; [P.setdefault(s.get("page", 1), []).append(f"{s['head']}: {s['text']}" if s["head"] else s["text"]) for s in d["sections"]]
    if d.get("path", "").lower().endswith(".pdf"): P = {i: [p["text"]] for i, p in enumerate(D.pdf_pages(pathlib.Path(d["path"]).read_bytes()), 1)}
    for n, L in P.items():
        lines = "\n".join(L).split("\n"); who = ""
        for i, l in enumerate(lines):
            if m := re.match(r"\s*(?:for )?(?:the )?(client|agency|customer|contractor|provider|buyer|seller|owner|landlord|tenant)\b[: ]*(.*)$", l, re.I): who = m[1].capitalize() + (f" ({m[2].strip()})" if m[2].strip(" _.:") and not re.search(BLANK, m[2]) and len(m[2]) < 50 else "") if len(l) < 70 else who
            if re.search(r"\b(?:signature|signed(?: by)?|sign here|autograph)\b", l, re.I) and len(l) < 160:
                near = lines[i:i + 4] + lines[max(0, i - 3):i][::-1]; name = next((m for x in near if (m := re.search(r"\b(?:printed )?name\b\s*:?\s*(.*)$", x, re.I))), None); done = re.search(r"/s/|\bsigned (?:by )?[A-Z][a-z]+ [A-Z]|electronically signed", l); nm = name and re.sub(BLANK, "", name[1]).strip(" :.")
                F.append({"page": n, "who": who or "Somebody", "name": nm or "", "missing": bool(name) and not nm or not name and not who, "signed": bool(done), "line": l.strip()[:120]})
    dark = [i for i in d.get("scans") or []]; said = max([int(m) for L in P.values() for m in re.findall(r"\bpage \d+ of (\d+)\b", " ".join(L), re.I)] or [0]); short = said > (d.get("pages") or 1) and said; todo = [f for f in F if not f["signed"]]
    if not F and not dark and not short: return answer(d, f"{d['title']} has no signature line that I can see.", fields=[])
    return answer(d, (f"{n_(len(todo), 'signature')} open in {d['title']}: " + "; ".join(f"{f['who']}, page {f['page']}" + (", the name under it is missing" if f["missing"] else f", {f['name']}" if f["name"] else "") for f in todo) + ". " if todo else f"Every signature line I can read in {d['title']} is signed. " if F else "") + (f"Page {join(dark)} is a picture without words: there may be a field I cannot see, so look at it yourself. " if dark else "") + (f"The document says it has {said} pages, this file has {d.get('pages') or 1}: {n_(said - (d.get('pages') or 1), 'page is', 'pages are')} missing. " if short else "") + "I sign nothing.", fields=F, scans=dark, short=bool(short))
@tool("before_mine", "A copy of a document from before his own edits; his version stays", DOC, "write", {"what": T}, hear=[r"(?:restore|bring back|get back) the version (?:from )?before my (?:last )?(?:edits?|changes?)(?: (?:of|to|in|on) (?P<what>.+))?"])
def before_mine(ctx, what=""):
    d = doc(what); f = pathlib.Path(d["path"]) if d.get("path") else None; r = store.get(d["file"]) if d.get("file") else d; HI = store.history(r["id"]); body = S.body if r["kind"] == "file" else text; say = ""
    if f:
        lock = next((x for x in (f.with_name("~$" + f.name), f.with_name("~$" + f.name[2:]), f.with_name(f".~lock.{f.name}#")) if x.exists()), None)
        if lock: say = f"{f.name} is open in another program and may have changes that are not saved yet, so I did not touch it. "
    mine = [h for h in reversed(HI)]; now = body(r); old = None
    if r["kind"] == "file": old = next((h for h in mine if body(h["data"]) != now), None)
    else:                                                                   # his edits are the last run of versions saved by him
        L = [*HI, {"by": r["by"], "data": r}]; i = len(L) - 1
        while i > 0 and L[i]["by"] == "owner": i -= 1
        old = L[i] if i < len(L) - 1 else None
    if not old: return answer(d, say + f"There is no version of {d['title']} from before your edits here" + (": I know the file only as it is now." if r["kind"] == "file" else "."), found=False)
    t = body(old["data"]); when_ = store.nice(dt.datetime.fromtimestamp(old["data"].get("changed") or old.get("at") or r["made"]), "%b %d, %I:%M %p")
    if f:
        if f.suffix.lower() not in tools_mac.READS: raise Refused(f"I know the words of the older {f.name} but not its layout. Say: show me the version before the last change.", "bad_input")
        for k in range(1, 50):
            g = f.with_name(f"{f.stem} (before your edits{'' if k == 1 else f' {k}'}){f.suffix}"); tools_mac.inside(str(g), new=True)
            if g.exists() and g.read_text("utf-8", "replace") != t: continue
            g.write_text(t, encoding="utf-8"); break
        return answer(d, say + f"The version from {when_} is back as a copy: {g.name}. Your own {f.name} is as you left it.", found=True, path=str(g), locked=bool(say))
    n = save(ctx, f"{d['title']} (before your edits)", d["form"], old["data"]["sections"], client=d["client"], look=old["data"].get("look") or {}, sub=old["data"].get("sub", "")); store.link(n["id"], d["id"], "from"); return answer(n, say + f"The version from {when_}, before your edits, is back as a copy. Your own version of {d['title']} is as you left it.", found=True, mine=d["id"])


# ------------------------------------------------------------------ to share, to use again, to look something up
def private(c):
    """what names a client: [(kind, words, placeholder)]"""
    out = []; F = (calls.client_brief(c, "real") or {}).get("facts") or {}
    for r in [*(x for x in store.find("company", limit=5000) if x["client"] == c or x.get("slug") == c), *(x for x in store.find("contact", limit=5000) if c and x["client"] == c)]:
        co = r.get("company") if r["kind"] == "contact" else r.get("name"); nm = r.get("name") if r["kind"] == "contact" else ""; out += [("company", co, "{client}")] if co and not str(co).startswith("company_") else []; out += [("name", nm, "{contact}"), ("name", nm.split()[0], "{contact first name}")] if nm else []; out += [(k, r.get(k), "{" + k + "}") for k in ("email", "phone", "site", "address") if r.get(k)]
    out += [(k, x, "{" + k + "}") for k, v in F.items() for x in (v["value"] if isinstance(v["value"], list) else [v["value"]]) if k in ("phone", "email", "address", "booking", "areas")]; seen = set(); return sorted((o for o in out if o[1] and not (o[1].lower() in seen or seen.add(o[1].lower()))), key=lambda o: -len(o[1]))
CONTACT = (("email", r"[\w.+-]+@[\w-]+\.[\w.]+\w"), ("phone", r"(?<![\w$.,])(?:\+?1[ .-]?)?(?:\(\d{3}\) ?|\d{3}[ .-])\d{3}[ .-]\d{4}\b|\b555-0\d{3}\b"), ("address", r"\b\d{1,5} (?:[NSEW]\.? )?[A-Z][a-z]+(?: [A-Z][a-z]+)? (?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Way|Court|Ct)\b\.?(?:,? [A-Z][a-z]+(?:,? [A-Z]{2})?(?: \d{5})?)?"), ("account number", r"\b(?:\d[ -]?){12,18}\d\b"))
def swap(d, f):
    """every text of a document through f"""
    s_ = lambda s: {**s, **{k: f(s[k]) for k in ("head", "text", "note") if s.get(k)}, **({"rows": [[f(str(c)) for c in r] for r in s["rows"]]} if s.get("rows") else {})}; return [{k: v for k, v in s_(s).items() if k not in ("src", "page")} for s in d["sections"]]
@tool("doc_redact", "A copy to share without contact details, comments, tracked changes or hidden data, and a list of what came out", DOC, "write", {"what": T}, hear=[r"(?:redact|black out|anonymi[sz]e) (?P<what>.+?)(?:,? (?:for sharing|to share|before (?:i|we) share it))?$", r"make a (?:redacted|clean|shareable) copy of (?P<what>.+)"])
def doc_redact(ctx, what=""):
    d = doc(re.sub(r"\b(?:a |the )?shared copy(?: of)?\b", "", what)); hit = []; names = [(k, w, "") for k, w, _ in private(d["client"]) if k in ("name", "email", "phone", "address")]
    def f(t):
        for k, rx in (*CONTACT, *((k, rf"\b{re.escape(w)}\b") for k, w, _ in names)):
            def sub(m, k=k): hit.append({"kind": k, "words": m[0]}); return f"[{k} removed]"
            t = re.sub(rx, sub, t)
        return t
    L = swap(d, f); title = f(d["title"]); u = d.get("under") or {}; hid = [x for x in (f"the author {u['author']}" if u.get("author") else "", n_(len(u.get("comments") or []), "comment") if u.get("comments") else "", n_(u["changes"], "tracked change") if u.get("changes") else "", n_(u["hidden"], "hidden passage") if u.get("hidden") else "", "the header" if u.get("head") and f(u["head"]) != u["head"] else "", "the footer" if u.get("foot") and f(u["foot"]) != u["foot"] else "") if x]
    n = save(ctx, f"{title}, to share", "report", L, client=d["client"], key=f"redact:{d['id']}", foot=title, look=d.get("look") or {}); b = D.pdf(n)[0]; back = "\n".join(p["text"] for p in D.pdf_pages(b)); left = [h["words"] for h in hit if h["words"].lower() in re.sub(r"\s+", " ", back).lower()]; C = collections.Counter(h["kind"] for h in hit)
    rv = save(ctx, f"{title}: what came out", "report", [{"id": "list", "head": "Look over this list", "rows": [["Kind", "Words"]] + [[h["kind"], h["words"]] for h in hit]}, {"id": "hidden", "head": "Hidden data", "text": "\n".join(f"- {x}" for x in hid) or "None."}], client=d["client"], key=f"redacted:{d['id']}", private=True); store.meta("doc_now", n["id"])
    return answer(n, f"The copy to share is a new PDF. Out of it: {join(n_(v, k, k + 's' if not k.endswith('ss') else k + 'es') for k, v in C.items()) or 'nothing, I found no contact details'}. " + (f"It also does not carry the hidden data of the original: {join(hid)}. " if hid else "") + ("" if not left else f"Careful, still in it: {join(left)}. ") + "Look over the list of what came out: I know the usual forms, not every secret. Nothing was sent.", found=hit, hidden=hid, left=left, list=rv["id"], path=write(n, "pdf", b))
@tool("doc_template", "Turn a document into a template: the client's facts become placeholders", DOC, "write", {"what": T}, hear=[r"(?:make|create|build) (?:a )?(?:reusable )?template (?:from|of|out of) (?P<what>.+)", r"turn (?P<what>.+?) into a (?:reusable )?template", r"create a reusable template$"])
def doc_template(ctx, what=""):
    d = doc(what or "the proposal"); P = private(d["client"]); used = collections.Counter()
    def f(t):
        for k, w, p in P: t = re.sub(rf"(?<![\w@]){re.escape(w)}(?!\w)", lambda m, p=p: (used.update([p]), p)[1], t, flags=re.I)
        for rx, p in (*((rx, "{" + k + "}") for k, rx in CONTACT), (r"[$€£]\s?\d[\d,]*(?:\.\d\d)?", "{price}"), (DATE.pattern.replace("?P<", "?P<q_") + r"(?:,? 20\d\d)?", "{date}")): t = re.sub(rx, lambda m, p=p: (used.update([p]), p)[1], t)
        return t
    L = swap(d, f); foot = f(d.get("foot") or (d.get("under") or {}).get("foot") or d["title"]); t = save(ctx, f"Template: {f(d['title'])}", "template", L, client="", key=f"template:{d['id']}", foot=foot, look={}); all_ = json.dumps([t["title"], t["sections"], t["foot"]], ensure_ascii=False).lower(); left = [w for k, w, _ in P if k != "areas" and re.search(rf"(?<!\w){re.escape(w.lower())}(?!\w)", all_)]
    return answer(t, f"The template has {n_(len(used), 'placeholder')}: {join(used)}. " + ("The footer had the client in it too; that is a placeholder now. " if foot != (d.get("foot") or (d.get("under") or {}).get("foot") or d["title"]) else "") + (f"Still in it: {join(left)}. " if left else "I looked again: no name, address or number of the client is left. ") + f"{d['title']} is unchanged.", placeholders=list(used), left=left, foot=foot, path=write(t, "docx", D.docx(t)))
@tool("docs_index", "Read a folder of PDFs so he can ask on which page something stands", DOC, "write", {"what": T}, hear=[r"index (?:a |the |this |my |these )?(?:document collection|pdfs?(?: folder)?|(?:document )?folder|documents)(?: (?P<what>.+))?$"])
def docs_index(ctx, what=""):
    S.index(True); R = tools_mac.roots(); W = [w for w in re.findall(r"[a-z0-9]+", what.lower()) if w not in GEN | {"of", "in", "for", "folder"}]; L = [r for r in store.find("file", scope="real", limit=5000) if str(r.get("path", "")).lower().endswith((".pdf", ".docx")) and not S.hidden(r) and (not W or all(w in r["path"].lower() for w in W))]; n, dark, bad = 0, [], []
    if not R: raise Refused("No folder is approved yet. Say: approve the folder, and its name.", "not_ready")
    if not L: raise Refused("There is no PDF or Word file in the folders you approved.", "bad_input")
    for r in L:
        try: P = D.pdf_pages(pathlib.Path(r["path"]).read_bytes()) if r["path"].lower().endswith(".pdf") else [{"text": D.docx_read(pathlib.Path(r["path"]).read_bytes())["text"], "scanned": False}]
        except Refused as e: bad.append(f"{r['title']} ({str(e).rstrip('.')})"); continue
        for i, p in enumerate(P, 1):
            store.put("page", {"title": f"{r['title']}, page {i}", "file": r["id"], "path": r["path"], "page": i, "text": store.clean(p["text"][:20000]), "scanned": p["scanned"], "restricted": False}, key=f"{r['path']}#{i}", client=r["client"], source=r["id"], by="import", keep=False); n += 1
            if not p["text"].strip(): dark.append(f"{r['title']} page {i}")
        for x in store.find("page", file=r["id"], limit=5000):
            if x["page"] > len(P): store.drop(x["id"])
    return {"say": f"{n_(n - len(dark), 'page')} of {n_(len(L) - len(bad), 'document')} can be searched now. Ask: which page mentions the deposit? " + (f"Pictures without words, so not searchable: {join(dark[:5])}. Open them, or scan them again with text. " if dark else "") + (f"Not read: {join(bad)}." if bad else ""), "pages": n, "dark": dark, "bad": bad, "files": [r["id"] for r in L]}
@tool("page_find", "On which page of his documents something stands", DOC, "read", {"words": T}, need=["words"], hear=[r"(?:which|what) page (?:says|mentions|has|talks about|speaks of|is about) (?P<words>.+)", r"on (?:which|what) page (?:is|does it say|do they mention) (?P<words>.+)"])
def page_find(ctx, words):
    W = [S.stem(w) for w in S.terms(words)] or [words.lower()]; L = sorted(((sum(w in norm(p["text"]) for w in W), p) for p in store.find("page", limit=20000) if not S.hidden({**p, "kind": "file", "indexed": True})), key=lambda x: -x[0]); L = [p for k, p in L if k == len(W)][:8]; dark = [p for p in store.find("page", limit=20000) if p.get("scanned")]
    if not L: return {"say": f"No page I can read mentions {words}." + (f" {n_(len(dark), 'page')} {'is' if len(dark) == 1 else 'are'} a picture, I cannot look there." if dark else ""), "items": []}
    q = lambda p: max(sents(p["text"]), key=lambda s: (sum(w in norm(s) for w in W), min(len(s.split()), 6)), default="")[:200]; return {"say": f"{L[0]['title']}: “{q(L[0])}”" + (f" Also: {join(p['title'] for p in L[1:4])}." if len(L) > 1 else ""), "items": [{"id": p["id"], "kind": "page", "title": p["title"], "path": p["path"], "page": p["page"], "text": q(p)} for p in L]}
@tool("project_history", "The dated history of a project with links to everything in it", DOC, "write", {"client": T}, hear=[r"export (?:a |the |this )?(?:project|client)(?:'s)? (?:history|timeline)(?: (?:for|of) (?P<client>.+))?"])
def project_history(ctx, client=""):
    c, name = globals()["client"](client); E = []; S.index(True)
    if not c: raise Refused("Which client? Open the project first, or say: export the client history for Maya Cole.", "bad_input")
    word = {"call": "Call", "decision": "Decided", "draft": "Draft", "doc": "Document", "site": "Website", "task": "Task", "event": "Meeting", "file": "File", "inquiry": "Request", "note": "Note", "invoice": "Invoice"}
    for k, w in word.items():
        for r in store.find(k, scope="real", client=c, limit=5000, gone=True):
            if S.hidden(r) and not r["gone"]: continue
            E.append({"at": dt.datetime.fromtimestamp(S.day(r)), "kind": w, "title": missions.name(r), "id": r["id"], "path": r.get("path", ""), "gone": bool(r["gone"]), "more": r.get("why") or (f"done" if r.get("status") == "done" else "")})
            if k == "site": E += [{"at": dt.datetime.fromtimestamp(v["at"]), "kind": "Website", "title": f"Version {v['rev']}: {v['note']}", "id": r["id"], "path": "", "gone": False, "more": ""} for v in studio.versions(r["id"]) if v.get("at")]
    E.sort(key=lambda e: e["at"]); gone = [e for e in E if e["gone"]]; link = lambda e: "deleted, only its name is left" if e["gone"] else e["path"] or e["id"]
    d = save(ctx, f"History of {name}", "history", [{"id": "timeline", "head": "Day by day", "rows": [["Day", "What", "Name", "Where"]] + [[store.nice(e["at"], "%b %d, %Y"), e["kind"], e["title"] + (f" ({e['more']})" if e["more"] else ""), link(e)] for e in E]}], client=c, sub=f"Made {today()}")
    f = folder(d) / f"History of {re.sub(r'[^A-Za-z0-9 &-]', '', name)}.html"; f.write_text("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>History</title><style>body{font:16px/1.55 system-ui;max-width:860px;margin:0 auto;padding:32px 20px;color:#1b1d22;background:#fff}li{padding:8px 0;border-bottom:1px solid #e3e5ea}ol{list-style:none;padding:0}time{color:#5b6170;display:inline-block;min-width:7.5em}</style>" + f"<h1>{H.escape(d['title'])}</h1><ol>" + "".join(f"<li><time datetime={e['at']:%Y-%m-%d}>{store.nice(e['at'], '%b %d, %Y')}</time><b>{e['kind']}</b> " + (f"<s>{H.escape(e['title'])}</s> deleted, only its name is left" if e["gone"] else f"<a href=\"{H.escape(pathlib.Path(e['path']).as_uri() if e['path'] else 'http://127.0.0.1:4870/?open=' + e['id'])}\">{H.escape(e['title'])}</a>") + (f" ({H.escape(e['more'])})" if e["more"] else "") + "</li>" for e in E) + "</ol></html>", "utf-8")
    return answer(d, f"The history of {name}: {n_(len(E), 'entry', 'entries')} from {store.nice(E[0]['at'], '%b %d, %Y')} to {store.nice(E[-1]['at'], '%b %d, %Y')}, each with a link. " + (f"{n_(len(gone), 'thing')} in it {'is' if len(gone) == 1 else 'are'} deleted: {join(e['title'] for e in gone[:4])}; the history says so, the link is gone. " if gone else "") if E else f"There is nothing on record for {name} yet.", entries=[{**e, "at": e["at"].isoformat(timespec="minutes")} for e in E], gone=[e["id"] for e in gone], path=str(f))


# ------------------------------------------------------------------ meetings, omissions
@tool("agenda_make", "A meeting agenda that fits the minutes: what is open, what matters most first", DOC, "write", {"minutes": N, "client": T}, hear=[r"(?:generate|make|build|write|create|draft) (?:a |an |the |my )?(?:meeting )?agenda(?: for (?:a |the )?(?P<minutes>\d+)[- ]minutes?(?: \w+)?)?(?: (?:with|for) (?P<client>.+))?$", r"(?:we |i )?(?:only |now only |just )+have (?P<minutes>\d+) minutes(?: .*)?$"])
def agenda_make(ctx, minutes=0, client=""):
    c, name = globals()["client"](client); ev = next((e for e in store.find("event", limit=500) if c and e["client"] == c and e.get("start", "") > dt.datetime.now().astimezone().isoformat()), None); span = (dt.datetime.fromisoformat(ev["end"]) - dt.datetime.fromisoformat(ev["start"])).seconds // 60 if ev and len(ev["start"]) > 10 else 0; m = minutes or span or 30; soon = (dt.datetime.now().astimezone() + dt.timedelta(3)).isoformat(); A = []
    if m < 5: raise Refused("Under five minutes is a phone call, not a meeting.", "bad_input")
    for r in [r for k in ("task", "note", "doc") for r in store.find(k, scope="real", limit=2000) if r["client"] == c and r.get("status") not in ("done", "resolved", "closed", "approved")]:
        if r["kind"] == "doc" and not OPEN.search(r.get("text") or ""): continue
        p = 5 * bool(r.get("due") and r["due"] <= soon) + 4 * bool(re.search(r"promis", f"{r.get('why')} {S.body(r)}", re.I)) + 3 * (r["kind"] == "note") + 3 * bool(re.search(r"\b(?:decide|approve|choose|price|budget|deadline)", f"{r['title']} {S.body(r)[:300]}", re.I)) + 2 * (r["kind"] == "doc"); A.append((p, r, 8 if p >= 7 else 5))
    if not A: raise Refused(f"Nothing is open with {name or 'this client'}, so there is nothing to put on an agenda.", "bad_input")
    A.sort(key=lambda a: -a[0]); start, end = (2, 3) if m >= 15 else (1, 1); left = m - start - end; on, off = [], []
    for p, r, t in A: t = t if left >= t else 5 if left >= 5 else 3 if left >= 3 and m < 15 else 0; (on.append([r, t]), left := left - t) if t else off.append(r)
    i = 0
    while left and on: on[i % len(on)][1] += 1; left -= 1; i += 1
    if not on: end += left
    q = lambda r: missions.name(r) + (f": {OPEN.findall(r['text'])[0].strip('[]')}" if r["kind"] == "doc" else ""); R = [["Minutes", "What", "Goal"], [start, "Hello, and what we want to have at the end", ""]] + [[t, q(r), "decide" if re.search(r"\b(?:decide|approve|choose)", S.body(r) + r["title"], re.I) or r["kind"] == "doc" else "agree on the next step"] for r, t in on] + [[end, "Who does what by when", "write it down together"]]
    old = next(iter(store.find("doc", limit=1, form="agenda", client=c)), None); d = save(ctx, f"Agenda{' with ' + name if name else ''}", "agenda", [{"id": "agenda", "head": f"{m} minutes", "rows": R}] + ([{"id": "after", "head": "Not in this meeting, by message afterwards", "text": "\n".join(f"- {q(r)}" for r in off)}] if off else []), client=c, minutes=m, sub=f"{ev['title']}, {store.nice(dt.datetime.fromisoformat(ev['start']).astimezone(), '%b %d, %I:%M %p')}" if ev else today()); assert sum(r[0] for r in R[1:]) == m
    return answer(d, (f"Cut from {old['minutes']} to {m} minutes. " if old and old.get("minutes", 0) > m else f"{m} minutes: ") + "; ".join(f"{t} for {q(r)}" for r, t in on) + f"; {end} to write down who does what. " + (f"No room for {join(q(r) for r in off[:4])}: handle {'it' if len(off) == 1 else 'them'} by message afterwards." if off else ""), minutes=m, on=[[r["id"], t] for r, t in on], off=[r["id"] for r in off])
@tool("doc_gaps", "What a document leaves out, against the scope and the acceptance list", DOC, "read", {"what": T}, hear=[r"check (?P<what>(?:this|the|a|my|that) (?:\w+ )?(?:document|proposal|contract|report|page|draft)) for (?:omissions|gaps|missing \w+)", r"what (?:did (?:i|we) forget|is missing) in (?P<what>(?:this|the|my|that) (?:document|proposal|contract|report|draft))"])
def doc_gaps(ctx, what=""):
    d = doc(what); c = d["client"] or client()[0]; pr = next((p for p in store.find("project", limit=300) if c and p["client"] == c), {}); L = [str(x) for x in pr.get("scope_lines") or pr.get("scope") or [] if isinstance(x, str)] if isinstance(pr.get("scope_lines") or pr.get("scope"), list) else []; src = "the project's scope" if L else ""
    Q = [r for r in store.find("doc", limit=500) + store.find("note", limit=500) if r["client"] == c and r["id"] != d["id"] and re.search(r"checklist|acceptance|scope", r["title"], re.I)]
    for r in Q: L += [re.sub(r"^\s*(?:[-*•]|\[.?\]|\d+[.)])\s*", "", l).strip() for l in S.body(r).split("\n") if re.match(r"\s*(?:[-*•]|\[.?\]|\d+[.)])", l)]; src = join(filter(None, [src, missions.name(r)]))
    if not L: raise Refused("I need the scope or a checklist to compare with. Write a note called acceptance checklist, one line for each thing.", "not_ready")
    t = {S.stem(w) for w in re.findall(r"[a-z0-9]+", text(d).lower())}; miss, opt, there = [], [], []
    for l in dict.fromkeys(L):
        o = bool(re.search(r"\boptional|if (?:there is )?time|nice to have\b", l, re.I)); W = {S.stem(w) for w in re.findall(r"[a-z0-9]{3,}", re.sub(r"\(.*?\)|\boptional\b:?", "", l.lower())) if w not in S.SKIP and w not in ("optional", "page", "pages")}; ok = W and len(W & t) >= .6 * len(W); (there if ok else opt if o else miss).append(re.sub(r"\s*\(optional\)|^optional:?\s*", "", l, flags=re.I))
    return answer(d, f"I compared {d['title']} with {src}: {len(there)} of {len(there) + len(miss)} things are in it. " + (f"Missing: {join(miss)}. " if miss else "Nothing that was agreed is missing. ") + (f"Also not in it, but optional: {join(opt)}. " if opt else ""), missing=miss, optional=opt, there=there)
