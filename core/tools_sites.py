"""The website studio by voice: a call becomes a brief, a map of pages, three fronts, his colors, the right picture, sharper words, a tested form, search details, a check of every page and a parcel for the client.
The page itself lives in agency/os/studio.py; every change here is a new version he can go back from. Nothing publishes, sends or charges."""
import collections, copy, hashlib, html as H, json, os, pathlib, re, struct, subprocess, tempfile, time
from agency.os import calls, sections, studio
from . import brain, context as X, store, web
from .tools import Refused, tool

AG, T, N = "Agency", {"type": "string", "maxLength": 2000}, {"type": "integer"}
def n_(n, one, more=None): return f"{n:,} {one if n == 1 else more or one + 's'}"
def join(L): L = list(L); return ", ".join(L[:-1]) + (" and " if len(L) > 1 else "") + L[-1] if L else ""
def folder(s, name): f = store.home() / name / s["client"]; f.mkdir(parents=True, exist_ok=True); return f
def site(q=""):
    """the website his words mean: named, or of the project he is in, or the one he worked on last"""
    L = store.find("site", limit=200); w = [x for x in re.findall(r"[a-z0-9]+", (q or "").lower()) if x not in ("the", "this", "that", "site", "website", "page", "homepage", "my", "our", "and")]
    if (r := store.get(q)) and r["kind"] == "site": return r
    if w: L = [s for s in L if all(x in f"{s['title']} {s['client']}".lower() for x in w)]
    else:
        p, last = X.project(), store.get(store.meta("site_now") or ""); mine = [s for s in L if p and p.get("client") and s["client"] == p["client"]]
        L = mine or ([last] if last and last["kind"] == "site" and not last["gone"] else []) or [s for s in L if s["scope"] == "real"] or L
    if not L: raise Refused(f"There is no website for {q} here." if w else "There is no website in the studio yet. Say: start a website for a client.", "bad_input")
    if len(L) > 1: X.which("website", L, "site")
    store.meta("site_now", L[0]["id"]); return L[0]
@tool("site_start", "Start a website for a client from what is known about them", AG, "write", {"client": T}, need=["client"], hear=[r"(?:start|make|build|create) (?:a |the )?(?:new )?(?:website|site|home ?page) for (?P<client>(?!(?:an?|some) ).+)"])
def site_start(ctx, client):
    w = client.lower().split(); L = [c for sc in ("real", "sample") for c in store.find("company", scope=sc, limit=5000) if all(x in f"{c.get('name')} {c.get('slug')}".lower() for x in w)]
    if not L: raise Refused(f"I have no company called {client} yet. Save a call with them or add the lead first.", "bad_input")
    if len(L) > 1 and L[0]["scope"] == L[1]["scope"]: X.which("company", L, "client")
    c = L[0]; s = studio.create(c.get("slug") or c["client"], scope=c["scope"]); store.meta("site_now", s["id"]); return {"say": f"The first page for {s['title']} is there. {join(studio.missing(s)[:3]) or 'Nothing is missing'}.", "site": s["id"]}
PART = [("form", r"book|visit|request|form|quote|contact|estimate"), ("prices", r"price|cost|package"), ("packages", r"price|cost|package"), ("areas", r"area|town|where|cover"), ("services", r"service|what we do|offer|work"), ("steps", r"step|how it|process"), ("hero", r"opening|top|hero|headline|front|first screen"), ("house", r"opening|top|hero|headline"), ("bike", r"opening|top|hero|headline"), ("report", r"report|check")]
def part(p, q):
    """the section his words mean"""
    q = q.lower(); L = [x for x in p["sections"] if x["id"] == q or any(x["type"] == t and re.search(r, q) for t, r in PART)] or [x for x in p["sections"] if q and q in sections.fill(x.get("head") or "", p["facts"]).lower()]
    if not L: raise Refused(f"This page has no {q} section. It has: {join(sections.fill(x.get('head') or x['type'], p['facts']) for x in p['sections'])}.", "bad_input")
    return L[0]
def head(x, p): return sections.fill(x.get("head") or x["type"], p["facts"])
def out(s, say, **k): return {"say": say, "site": s["id"], **k}


# ---- from a call to a plan
LOOSE = re.compile(r"\b(?:might|may ?be|perhaps|possibly|not sure|thinking (?:about|of)|some ?day|probably|i guess|we'?ll see|could|later)\b", re.I)
@tool("site_brief", "A website brief out of a call: facts, open points and what we deliver", AG, "write", {"call": T}, hear=[r"(?:turn|make|write) (?P<call>(?:this|the|that|my|last|today).*?call.*?) into a (?:web ?site |web |site )?brief", r"(?:write|make) (?:me )?a (?:web ?site|site|web) brief(?: (?:from|out of) (?P<call>.+))?"])
def site_brief(ctx, call=""):
    p = X.project(); L = X.pointed(call, ("call",)) if call else None; L = [c for c in L or [] if c["kind"] == "call"] or store.find("call", limit=1, client=(p or {}).get("client") or None) or store.find("call", limit=1)
    if not L: raise Refused("There is no call on record yet. Say: log a call.", "bad_input")
    c = L[0]; text = c.get("note") or c.get("text") or ""; who = c["client"]; r = calls.extract(text, c.get("start") or calls.dt.datetime.fromtimestamp(c["made"]).astimezone().isoformat(), c.get("tz") or "") if text else {"facts": {}, "promises": [], "open": []}
    S = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", text) if x.strip()]; maybe = [x for x in S if LOOSE.search(x)]; firm = [x for x in S if x not in maybe]; have = {**{k: v["value"] for k, v in ((calls.client_brief(who, c["scope"]) or {}).get("facts") or {}).items()}, **{k: v for k, v in (c.get("facts") or r["facts"]).items() if not isinstance(v, dict) or "now" not in v}}
    gaps = [f"{calls.LABEL[k]}" for k in ("phone", "email", "areas", "hours", "prices", "action") if k not in have] + ["their own pictures"] * (not store.find("asset", client=who, limit=1)); pr = next(iter(store.find("project", client=who, limit=1)), {})
    do = [x for x in firm if re.search(r"\b(?:wants?|needs?|asked for|would like|promised|add|change)\b", x, re.I)] + list(pr.get("scope_lines") or [])
    n = store.put("note", {"title": f"Website brief from {c['title'] if c.get('title') else 'the call'}", "what": "site-brief", "facts": have, "gaps": gaps, "deliver": do, "unsure": maybe, "status": "open"}, key=f"brief:{c['id']}", scope=c["scope"], client=who, source=c["id"], by="edith"); store.link(n["id"], c["id"], "from")
    return {"say": f"The brief from {c.get('title') or 'the call'}. " + (f"Agreed: {join(f'{k} {calls.listed(v)}' for k, v in have.items())}. " if have else "") + (f"We deliver: {' '.join(do)} " if do else "Nothing was clearly asked for. ") + (f"Not agreed, so not in the work: {' '.join(maybe)} " if maybe else "") + f"Still missing: {join(gaps)}.", "brief": n["id"], "facts": have, "gaps": gaps, "deliver": do, "unsure": maybe}
AIMS = [("home", "Home", "say what you do, where, and how to ask", r"home|start"), ("ask", "Request a visit", "get the request, with as few questions as possible", r"contact|request|quote|book|estimate|visit|get in touch"), ("areas", "Where we work", "answer: do you come to me?", r"area|town|where|location"), ("services", "Services", "show each service and what it includes", r"service|offer|price|what we do"), ("proof", "Our work", "prove it with finished jobs", r"galler|project|portfolio|review|our work|proof|case"), ("about", "About us", "show who comes to the door", r"about|team|story"), ("faq", "Questions", "answer what callers keep asking", r"question|faq|help"), ("care", "After the work", "keep customers coming back", r"care|after|guarantee|maint"), ("news", "News", "show that somebody is there", r"news|blog")]
NUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten".split())}
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
@tool("site_map", "Map the pages of a website: the goal of each and the way through", AG, "write", {"count": T, "pages": T, "site": T}, hear=[r"(?:map|plan|sketch)(?: out)? (?:a |the )?(?P<count>\d+|one|two|three|four|five|six|seven|eight|nine)?[- ]?pages? (?:service |business |web)?(?:site|website)(?: (?:with|of|for):? (?P<pages>.+))?", r"(?:make|draw|show)(?: me)? (?:a |the )?site ?map(?: (?:with|for|of) (?P<pages>.+))?"])
def site_map(ctx, count="", pages="", site=""):
    n = int(count) if count.isdigit() else NUM.get(count, 5); said = [x.strip(" .") for x in re.split(r",| and |;", pages) if x.strip(" .")]
    try: s = globals()["site"](site)
    except Refused as e:
        if e.kind == "which": raise
        s = None
    order = ["home", "services", "areas", "proof", "ask", "about", "faq", "care", "news"]; pick = [a for i in (["home", "services", "ask"] if n == 3 else ["home", "services", "areas", "ask"] if n == 4 else order[:max(1, min(n, 9))]) for a in AIMS if a[0] == i]
    if said: pick = [next(((a[0], x[0].upper() + x[1:], a[2], "") for a in AIMS if re.search(a[3], x, re.I)), (slug(x), x[0].upper() + x[1:], "", "")) for x in said]; pick = pick if any(a[0] == "home" for a in pick) else [AIMS[0], *pick]
    keep, twice = [], []
    for a in pick:
        if (o := next((k for k in keep if k[0] == a[0]), None)): twice.append((o[1], a[1], a[2]))
        else: keep.append(a)
    ask = next((a for a in keep if a[0] == "ask"), None); P = [{"path": "/" if a[0] == "home" else "/" + slug(a[1]), "title": a[1], "goal": a[2] or "you say what it is for", "nav": "Home" if a[0] == "home" else f"Home > {a[1]}", "next": (ask[1] if ask and a[0] != "ask" else "a thank-you with a number" if a[0] == "ask" else "the phone number")} for a in keep]; moves = {"/" + slug(b): next(p["path"] for p in P if p["title"] == a) for a, b, _ in twice}
    c = s["client"] if s else (X.project() or {}).get("client") or ""; m = store.put("sitemap", {"title": "Map of the website", "pages": P, "moves": moves, "site": s["id"] if s else ""}, key=c or "plan", scope=s["scope"] if s else "real", client=c, by="edith")
    return {"say": f"{n_(len(P), 'page')}: " + " ".join(f"{p['title']}: {p['goal']}, then to {p['next']}." for p in P) + "".join(f" {b} and {a} want the same thing ({g}), so I made them one page; {'/' + slug(b)} leads to it. Two pages for one job share the visitors and confuse Google." for a, b, g in twice), "map": m["id"], "pages": P, "overlap": [[a, b] for a, b, _ in twice]}


# ---- how it looks
def usable(s, name):
    """a picture that is really there and may be public: "" or why not"""
    a = studio.picture(s["client"], s["scope"])(name) if name else None
    return "it is missing" if not a else f"its rights say: {a.get('rights')}" if PRIVATE.search(a.get("rights") or "") else "" if a.get("rights") else "nobody noted its rights"
PRIVATE = re.compile(r"\binternal\b|review only|not for (?:public|web|the web|publi)|draft only|do not publish|don't publish|editorial (?:use )?only|expired|comp(?:ing)? image", re.I)
def front(s, p, look):
    """the page with another first screen; -> (page, a note about the picture)"""
    p = copy.deepcopy(p); x = p["sections"][0]; note = ""
    if look != "split" and x["type"] != "hero": p["sections"][0] = x = {k: v for k, v in x.items() if k in ("id", "head", "sub", "line", "cta", "to", "unsure")} | {"type": "hero", "image": "", "alt": ""}
    if look != "words" and x["type"] == "hero" and (bad := usable(s, x.get("image", ""))):
        other = next((a for a in studio.library(s["client"], s["scope"]) if not usable(s, a["key"])), None); was = x.get("image") or "a picture"
        if other: x["image"], x["alt"] = other["key"], other["alt"]; note = f"uses {other['title']} because {was} cannot be shown ({bad})"
        else: note = f"needs a picture: {was} cannot be shown ({bad}), so it says Picture to come"
    return p | {"hero": look}, note
@tool("fronts", "Three different first screens from the same facts", AG, "read", {"site": T}, hear=[r"show (?:me )?(?:three|3|some|other|different) (?:home ?page|front|first screen|hero)(?: page)? (?:options|versions|ideas|directions|concepts|layouts)"])
def fronts(ctx, site=""):
    s = globals()["site"](site); p = studio.page_of(s); O = []
    for i, (k, what) in enumerate(sections.HEROS.items(), 1):
        q, note = front(s, p, k); what = "the drawing you can tap" if k == "split" and p["sections"][0]["type"] in ("house", "bike") else what; f = folder(s, "previews") / f"front-{i}.html"; f.write_text(sections.render(q, studio.picture(s["client"], s["scope"]), "preview"), "utf-8"); O.append({"n": i, "id": k, "title": f"Option {i}: {what}", "note": note, "path": str(f)})
    return out(s, "Three first screens, the same words and facts in each. " + " ".join(f"{o['title']}." + (f" It {o['note']}." if o["note"] else "") for o in O) + " Which one?", options=O, kind="which", slot="look", choices=[{"id": o["id"], "title": o["title"]} for o in O], ask={"tool": "front_pick", "slot": "look", "args": {"site": s["id"]}})
@tool("front_pick", "Use one of the three first screens", AG, "write", {"site": T, "look": {**T, "enum": ["split", "cover", "words"]}}, need=["look"])
def front_pick(ctx, look, site=""): s = globals()["site"](site); q, note = front(s, studio.page_of(s), look); p = studio._save(s, q, f"First screen: {sections.HEROS[look]}", by="owner"); return out(s, f"Done, version {p['rev']}: {sections.HEROS[look]}." + (f" It {note}." if note else ""), rev=p["rev"])
ROLE = {"garden": {"background": "ivory", "text": "ink", "main": "green", "second": "sand"}, "workshop": {"background": "sky", "text": "navy", "main": "red", "second": "white"}, "roof": {"background": "sky", "text": "ink", "main": "lime", "second": "white"}, "agency": {"background": "silver", "text": "black", "main": "grey", "second": "white"}}
SAME = {"background": r"background|paper|page|base", "text": r"text|words?|letters|ink", "main": r"main|button|accent|brand|primary|green|blue|red", "second": r"second|secondary|panel|soft background|sand|cream"}
@tool("brand_set", "Note a client's approved colors and headline font", AG, "write", {"site": T, "colors": T, "font": T}, hear=[r"(?:the |their |our )?(?:brand |approved )?colou?rs are:? (?P<colors>.*#.*)", r"(?:the |their |our )?(?:brand|headline|approved) font is (?P<font>.+)"])
def brand_set(ctx, site="", colors="", font=""):
    s = globals()["site"](site); p = studio.page_of(s); st = p["style"]; C, odd = {}, []
    for name, hx in [(a or d, b or c) for a, b, c, d in re.findall(r"([A-Za-z][A-Za-z ]*?)\s*[:=]?\s*(#[0-9A-Fa-f]{6})\b|(#[0-9A-Fa-f]{6})\s+(?:for |as )?(?:the )?([A-Za-z][A-Za-z ]*)", colors)]:
        name = re.sub(r"^(?:and|the|a)\s+", "", name.strip().lower()).strip(); k = name if name in sections.STYLES[st]["colors"] else next((ROLE[st][r] for r, w in SAME.items() if re.search(rf"\b(?:{w})\b", name)), None)
        C.update({k: hx.upper()}) if k and k not in C else odd.append(f"{name} {hx}")
    f = next((k for k in sections.FONTS if font and re.sub(r"\W", "", font.lower()) in re.sub(r"\W", "", k)), "") if font else ""
    if font and not f: raise Refused(f"I do not have {font.strip(' .')} as a font file. I have {join(k.title() for k in sections.FONTS)}. A font needs a licence for the web before I can use it.", "bad_input")
    if not C and not f: raise Refused("Tell me each color with its job and code, like: the colors are background #F7F1E4, text #23291F, main #1F3A2C.", "bad_input")
    old = next(iter(store.find("brandbook", client=s["client"], scope=s["scope"], limit=1)), {}); b = store.put("brandbook", {"title": f"Colors and type of {s['title']}", "colors": {**(old.get("colors") or {}), **C}, "font": f or old.get("font") or "", "approved": True}, key=s["client"], scope=s["scope"], client=s["client"], by="owner")
    return out(s, "Noted as approved: " + join([*(f"{k} {v}" for k, v in C.items()), *([f"headlines in {f.title()}"] if f else [])]) + "." + (f" I do not know what {join(odd)} is for: say background, text or main." if odd else "") + " Say: apply the approved type and colors.", brand=b["id"], colors=C)
def shade(tok, name, pairs):
    """the nearest shade of a color that can be read with every color it meets, or None"""
    mix = lambda h, to, k: "#" + "".join(f"{round(int(h[i:i + 2], 16) * (1 - k) + to * k):02X}" for i in (1, 3, 5)); B = [(k, to) for k in (x / 50 for x in range(1, 50)) for to in (0, 255)]
    return next((h for k, to in B for h in [mix(tok[name], to, k)] if all(sections.contrast({**tok, name: h}[a], {**tok, name: h}[b]) >= n for a, b, n in pairs if name in (a, b))), None)
@tool("brand_apply", "Put the approved colors and type on the whole site, after a check that everything can be read", AG, "write", {"site": T, "fix": {"type": "boolean"}}, hear=[r"apply (?:the |our |their )?(?:approved |brand )*(?:type|fonts?|colou?rs|brand|look)(?: and (?:the )?(?:type|fonts?|colou?rs))?(?: to (?P<site>.+))?"])
def brand_apply(ctx, site="", fix=False):
    s = globals()["site"](site); p = studio.page_of(s); b = next(iter(store.find("brandbook", client=s["client"], scope=s["scope"], limit=1)), None)
    if not b: raise Refused(f"There are no approved colors for {s['title']} on file. Say: the colors are background #F7F1E4, text #23291F, main #1F3A2C.", "bad_input")
    st = sections.STYLES[p["style"]]; tok = {**st["colors"], **b["colors"]}; use, bad = dict(b["colors"]), []
    for a, c, need in st["pairs"]:
        r = sections.contrast(tok[a], tok[c])
        if r >= need: continue
        k = a if a in b["colors"] else c
        if k not in use: continue
        h = shade(tok, k, st["pairs"]); bad.append({"color": k, "was": tok[k], "with": c if k == a else a, "ratio": round(r, 1), "need": need, "better": h})
        if fix and h: use[k] = tok[k] = h
        else: use.pop(k); tok[k] = st["colors"][k]
    q = copy.deepcopy(p) | {"brand": {"colors": use, "font": b.get("font") or ""}}; q = studio._save(s, q, "Approved colors and type", by="owner"); f = folder(s, "previews") / "parts.html"; f.write_text(parts(q), "utf-8")
    say = f"Version {q['rev']}: " + (f"{join(f'{k} {v}' for k, v in use.items())} everywhere at once" if use else "no color changed") + (f", headlines in {b['font'].title()}" if b.get("font") else "") + ". "
    for x in bad: say += f"{x['color']} {x['was']} on {x['with']} is too weak to read ({x['ratio']} to 1, it needs {x['need']}). " + (f"I used {x['better']} instead. " if fix and x["better"] else f"I left that one out. The nearest that works is {x['better']}. " if x["better"] else "I left that one out. ")
    return out(s, say + ("Use the nearest shade?" if bad and not fix else "Buttons, headlines and form fields are in the preview."), rev=q["rev"], tokens=use, weak=bad, path=str(f), **({"ask": True, "yes": {"fix": True}} if bad and not fix else {}))
def parts(p): return f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Parts</title><style>{sections.dress(p)}main{{padding:32px;display:grid;gap:26px}}.c{{display:flex;flex-wrap:wrap;gap:12px}}.c b{{display:grid;place-items:end start;width:128px;height:88px;padding:10px;border:1px solid}}</style><body class='l-{p['style']}'><main><h1>{H.escape(p['name'])}</h1><h2>A second headline</h2><p>Text as visitors read it, with <a href='#x'>a link</a>.</p><p class=go><a class=btn href='#x'>A button</a></p><div><label for=q>A question</label><input id=q value='An answer'></div><div class=c>" + "".join(f"<b style='background:{v};color:{max(('#000000', '#FFFFFF'), key=lambda t: sections.contrast(t, v))}'>{k}<br>{v}</b>" for k, v in sections.tokens(p).items()) + "</div></main>"


# ---- pictures
def size(b):
    """(width, height) of a PNG, JPG or WebP from its first bytes"""
    if b[:4] == b"\x89PNG": return struct.unpack(">II", b[16:24])
    if b[:4] == b"RIFF":
        k = b[12:16]
        if k == b"VP8X": return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if k == b"VP8L": v = int.from_bytes(b[21:25], "little"); return (v & 0x3FFF) + 1, (v >> 14 & 0x3FFF) + 1
        return struct.unpack("<HH", b[26:30])
    i = 2
    while b[:2] == b"\xff\xd8" and i + 9 < len(b):
        m, n = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
        if m in (0xC0, 0xC1, 0xC2): return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        i += 2 + n
    return None
def file_of(s, a): return (store.home() / "assets" / s["client"] / a["key"]) if a.get("upload") else sections.HERE / "art" / a["key"]
def asset(s, key): return next((a for a in store.find("asset", scope=s["scope"], client=s["client"], limit=500) if a["key"] == key), None)
def dims(s, a): f = file_of(s, a); return tuple(a["size"]) if a.get("size") else size(f.read_bytes()[:200_000]) if f.is_file() else None
@tool("photo_choose", "Choose a picture for a section: where it comes from, what we may do with it, where it goes", AG, "write", {"section": T, "site": T}, hear=[r"(?:choose|pick|find) (?:a |the )?(?:best )?(?:photo|picture|image) for (?:the |our )?(?P<section>.+?)(?: (?:page|section|part))?$"])
def photo_choose(ctx, section="services", site=""):
    s = globals()["site"](site); p = studio.page_of(s); x = part(p, section); L = studio.library(s["client"], s["scope"]); W = set(re.findall(r"[a-z]{4,}", sections.words(x, p["facts"]).lower()))
    if not L: raise Refused(f"There is no picture of {s['title']} yet. Add their own: a real job beats any stock photo.", "bad_input")
    no = [(a, usable(s, a["key"])) for a in L]; good = sorted((a for a, w in no if not w), key=lambda a: (-len(W & set(re.findall(r"[a-z]{4,}", f"{a['alt']} {a['title']}".lower()))), len([u for u in a["used"] if u["section"] != x["id"]]))); out_ = [f"{a['title']} stays out: {w}" for a, w in no if w]
    if not good: raise Refused(f"None can go on a public page. {'. '.join(out_)}.", "denied")
    a = good[0]; src = asset(s, a["key"]); hit = W & set(re.findall(r"[a-z]{4,}", f"{a['alt']} {a['title']}".lower())); did = ""
    if "image" in x and x["image"] != a["key"]: did = f" It is in now, version {studio.picture_set(s['id'], x['id'], a['key'])['rev']}."
    elif x.get("image") == a["key"]: did = " It is the one there already."
    return out(s, f"{a['title']} for “{head(x, p)}”. It shows: {a['alt']}." + (f" It fits the words {join(sorted(hit)[:3])}." if hit else "") + f" From: {src.get('source') or 'unknown'}. Rights: {a['rights']}{'' if a['rights'].endswith('.') else '.'}{did}" + (f" {'. '.join(out_)}." if out_ else ""), picture=a["id"], left=out_)
BOX = {"hero": {"split": {"phone": (390, 437), "tablet": (361, 860), "desktop": (662, 900)}, "cover": {"phone": (390, 726), "tablet": (820, 940), "desktop": (1440, 900)}}, "services": {"phone": (390, 312), "tablet": (411, 452), "desktop": (727, 800)}}
SIDE = {"left": (22, None), "right": (78, None), "middle": (50, 50), "center": (50, 50), "top": (None, 22), "bottom": (None, 80)}
def crop(size, box, spot):
    """where the picture must sit so that the spot is as near the middle as it can be -> (x%, y%, is the spot in view)"""
    (W, Hh), (w, h) = size, box; k = max(w / W, h / Hh); o = []
    for whole, box_, at in ((W * k, w, spot[0] / 100), (Hh * k, h, spot[1] / 100)): o.append(50.0 if whole - box_ < 1 else min(1, max(0, (whole * at - box_ / 2) / (whole - box_))) * 100)
    return round(o[0]), round(o[1]), seen(size, box, spot, o)
def seen(size, box, spot, at): (W, Hh), (w, h) = size, box; k = max(w / W, h / Hh); return all(.05 <= (whole * s / 100 - (whole - b) * p / 100) / b <= .95 for whole, b, s, p in ((W * k, w, spot[0], at[0]), (Hh * k, h, spot[1], at[1])))
@tool("photo_keep", "Keep one thing of a picture in view on every screen size", AG, "write", {"thing": T, "where": T, "site": T, "section": T, "x": {"type": "number"}, "y": {"type": "number"}}, hear=[r"keep (?:the )?(?P<thing>.+?) (?:visible|in view|in the picture|in frame)(?: on (?:the )?(?:mobile|phones?|small screens?|every screen))?$", r"the (?P<thing>entrance|door|gate|face|sign|logo|house|building|person) is (?:at|on|in) the (?P<where>(?:top|bottom|left|right|middle|center)(?:[ -](?:left|right|center))?)(?: of the (?:picture|photo|image))?$"])
def photo_keep(ctx, thing="", where="", site="", section="", x=None, y=None):
    s = globals()["site"](site); p = studio.page_of(s); sec = part(p, section) if section else next((q for q in p["sections"] if q.get("image")), None)
    if not sec or not sec.get("image"): raise Refused("There is no picture in that place.", "bad_input")
    a = asset(s, sec["image"]); d = a and dims(s, a)
    if not d: raise Refused(f"{sec['image']} is not on this computer, so I cannot place it.", "bad_input")
    was = next((v for v in (studio.at_rev(p, h["rev"]) for h in studio.versions(s["id"])[1:]) for q in v["sections"] if q["id"] == sec["id"] and q.get("image") not in (None, sec["image"])), None); old = was and asset(s, next(q["image"] for q in was["sections"] if q["id"] == sec["id"])); od = old and dims(s, old); turn = od and (od[0] > od[1]) != (d[0] > d[1])
    turned = f"The new picture is {'wide' if d[0] > d[1] else 'upright'}, the old one was {'wide' if od[0] > od[1] else 'upright'}, so the old crop does not count any more. " if turn else ""; w = where.lower().split() if where else []; spots = a.get("spots") or {}
    spot = (x, y) if x is not None and y is not None else next((v for k, v in spots.items() if set(re.findall(r"[a-z]+", thing.lower())) & set(k.split())), None) if not w else [next((SIDE[q][i] for q in re.split(r"[ -]", where.lower()) if q in SIDE and SIDE[q][i] is not None), 50) for i in (0, 1)]
    if not spot: return out(s, f"{turned}I cannot see where the {thing} is in {a['title']}. Where is it: top, bottom, left, right or in the middle?", ask={"args": {"thing": thing, "site": s["id"], "section": sec["id"]}}, slot="where", want="text", picture=a["id"], turned=bool(turn))
    B = BOX["services"] if sec["type"] != "hero" else BOX["hero"]["cover" if p.get("hero") == "cover" else "split"]; ph = crop(d, B["phone"], spot); tb, dk = crop(d, B["tablet"], spot), crop(d, B["desktop"], spot); big = next((c for c in (dk, tb, ((dk[0] + tb[0]) / 2, (dk[1] + tb[1]) / 2)) if seen(d, B["tablet"], spot, c[:2]) and seen(d, B["desktop"], spot, c[:2])), tb)
    view = {"phone": ph[2], "tablet": seen(d, B["tablet"], spot, big[:2]), "desktop": seen(d, B["desktop"], spot, big[:2])}; name = thing or "that spot"
    store.put("asset", {"focus": f"{round(big[0])}% {round(big[1])}%", "focus_phone": f"{ph[0]}% {ph[1]}%", "size": list(d), "spots": {**spots, name.lower(): [round(spot[0]), round(spot[1])]}}, id=a["id"], by="owner"); q = studio._save(s, copy.deepcopy(p), f"The {name} stays in view", by="owner")
    return out(s, turned + f"The {name} is in view on " + (join(k for k, v in view.items() if v) or "no screen") + (f"; not on {join(k for k, v in view.items() if not v)}, the picture is too narrow there" if not all(view.values()) else "") + f". Phone crop {ph[0]}% {ph[1]}%. Version {q['rev']}.", focus={"phone": ph[:2], "other": [round(big[0]), round(big[1])]}, view=view, turned=bool(turn), picture=a["id"])
TEXTY = re.compile(r"logo|sign\b|flyer|poster|menu|price list|screenshot|banner|certificate|chart|diagram|before and after|coupon|badge", re.I)
def shown(s, p): return [{"section": x["id"], "in": head(x, p), "key": x[k], "alt": x.get(a, ""), "alt_key": a, "plain": bool(x.get("plain_" + k)), "a": asset(s, x[k])} for x in p["sections"] for k, a in (("image", "alt"), ("image2", "alt2")) if x.get(k)]
@tool("photo_words", "The words blind visitors hear for each picture, and which pictures are only decoration", AG, "read", {"site": T}, hear=[r"describe (?:the |all )?(?:meaningful |important )?(?:images|pictures|photos)", r"(?:check|show)(?: me)? the (?:image|picture|alt) (?:text|words|descriptions)"])
def photo_words(ctx, site=""):
    s = globals()["site"](site); p = studio.page_of(s); R, say = [], []
    for i in shown(s, p):
        a = i["a"] or {}; text = a.get("words") or ""; holds = text or TEXTY.search(f"{a.get('title', '')} {i['key']} {i['alt']}"); bad = "" if i["plain"] else "has no words" if len(i["alt"]) < 5 else f"does not say the text in the picture (“{text}”)" if text and text.lower() not in i["alt"].lower() else "looks like it carries text; tell me what it says" if holds and not text else ""
        R.append({"picture": a.get("title") or i["key"], "in": i["in"], "alt": "" if i["plain"] else i["alt"], "decoration": i["plain"], "problem": bad}); say.append(f"{a.get('title') or i['key']}: " + ("decoration, screen readers skip it" if i["plain"] else f"“{i['alt']}”" if i["alt"] else "nothing yet") + (f". It {bad}" if bad else ""))
    if not R: return out(s, "This page has no pictures.", items=[])
    return out(s, ". ".join(x.rstrip(".") for x in say) + ". To change one say: the garden path picture shows a stone path to a gate. Or: the flowers picture is decoration.", items=R)
@tool("photo_words_set", "Write the words for a picture, say what text is in it, or mark it as decoration", AG, "write", {"picture": T, "alt": T, "text": T, "plain": {"type": "boolean"}, "site": T}, need=["picture"], hear=[r"the (?P<picture>.+?) (?:picture|photo|image) (?:shows|is of) (?P<alt>.+)", r"the (?P<picture>.+?) (?:picture|photo|image) (?:says|reads) [\"“]?(?P<text>.+?)[\"”]?$", r"(?:mark )?the (?P<picture>.+?) (?:picture|photo|image) (?:is|as) (?:only |just )?decorati(?:on|ve)$"])
def photo_words_set(ctx, picture, alt="", text="", plain=None, site=""):
    s = globals()["site"](site); p = copy.deepcopy(studio.page_of(s)); w = picture.lower().split(); L = [i for i in shown(s, p) if all(q in f"{(i['a'] or {}).get('title', '')} {i['key']} {i['alt']}".lower() for q in w)]
    if not L: raise Refused(f"No picture on this page fits “{picture}”.", "bad_input")
    for i in L:
        x = next(q for q in p["sections"] if q["id"] == i["section"]); k = "image" + i["alt_key"][3:]
        if alt or text: x.pop("plain_" + k, None); base = (alt or i["alt"]).strip().rstrip("."); x[i["alt_key"]] = base if not text or text.lower() in base.lower() else f"{base}. Text in the picture: {text}"
        else: x["plain_" + k], x[i["alt_key"]] = True, ""
        if i["a"] and text: store.put("asset", {"words": text}, id=i["a"]["id"], by="owner")
    q = studio._save(s, p, f"Words for {L[0]['a'] and L[0]['a']['title'] or L[0]['key']}", by="owner"); return out(s, (f"Blind visitors now hear: “{x[i['alt_key']]}”." if alt or text else "Marked as decoration: screen readers skip it.") + f" Version {q['rev']}.", rev=q["rev"])


# ---- sections and words
def into(s, id):
    """everything that leads to #id: buttons and menus of the page, moved addresses, notes and drafts"""
    p = studio.page_of(s); n = len(re.findall(rf'href="#{re.escape(id)}"', sections.render(p, lambda k: None, "final"))); more = [d for d in store.find(client=s["client"], scope=s["scope"], limit=2000) if d["kind"] in ("draft", "mail", "redirects", "inquiry") and re.search(rf"#{re.escape(id)}\b", json.dumps({k: v for k, v in d.items() if k in ("text", "body", "rules", "preview")}, default=str))]
    return n, more
@tool("section_move", "Move a section of the page; every link to it keeps working", AG, "write", {"section": T, "way": T, "site": T}, need=["section"], hear=[r"move (?:the )?(?P<section>.+?) section (?P<way>higher|up|lower|down|to the top|to the bottom|first|last)", r"put (?:the )?(?P<section>.+?) section (?P<way>higher|up|lower|down|at the top|at the bottom|first|last)"])
def section_move(ctx, section, way="higher", site=""):
    s = globals()["site"](site); p = copy.deepcopy(studio.page_of(s)); q = p["sections"]; x = part(p, section); i = q.index(x)
    if i == 0: raise Refused("That is the opening; it stays on top.", "bad_input")
    j = 1 if re.search("top|first", way) else len(q) - 1 if re.search("bottom|last", way) else max(1, i - 1) if way in ("higher", "up") else min(len(q) - 1, i + 1)
    if i == j: return out(s, f"“{head(x, p)}” is as {'high' if j == 1 else 'low'} as it can go: right {'under the opening' if j == 1 else 'above the footer'}.", order=[a["id"] for a in q])
    q.insert(j, q.pop(i)); n, more = into(s, x["id"]); r = studio._save(s, p, f"Moved “{head(x, p)}” {'up' if j < i else 'down'}", by="owner")
    return out(s, f"“{head(x, p)}” now comes after “{head(q[j - 1], p)}”. Its address #{x['id']} stays the same, so {n_(n, 'link')} on the page" + (f" and {n_(len(more), 'link')} from outside ({join(sorted({d['kind'] for d in more}))})" if more else "") + f" still work. Version {r['rev']}.", order=[a["id"] for a in q], links=n + len(more), rev=r["rev"])
@tool("words_keep", "Words of a client that nobody may change", AG, "write", {"words": T, "site": T}, need=["words"], hear=[r"(?:never change|always keep|lock) the (?:words?|phrase|sentence|line|slogan) [\"“'](?P<words>.+?)[\"”'](?: (?:for|on) (?P<site>.+))?$"])
def words_keep(ctx, words, site=""): s = globals()["site"](site); r = store.put("phrase", {"title": words}, key=words.lower(), scope=s["scope"], client=s["client"], by="owner"); return out(s, f"“{words}” stays word for word, whoever rewrites the page.", phrase=r["id"])
RISKY = re.compile(r"\b(?:best|number one|#1|leading|guarantee\w*|licensed|insured|award\w*|certified|years? of experience|top[- ]rated|5[- ]star|cheapest|fastest)\b", re.I)
@tool("words_direct", "Make the wording of a section more direct: shows the new words and what they claim, then waits for a yes", AG, "write", {"section": T, "site": T, "go": {"type": "boolean"}, "head": T, "sub": T}, hear=[r"make (?:the |this )?(?P<section>opening|headline|top|hero|intro|first screen|.+? section) (?:more direct|shorter|clearer|stronger|simpler|punchier)"])
def words_direct(ctx, section="opening", site="", go=False, head="", sub=""):
    s = globals()["site"](site); p = studio.page_of(s); x = part(p, "opening" if re.search("intro|first", section) else section.removesuffix(" section")); f = p["facts"]; key = "sub" if x.get("sub") else "text"; a, b = x.get("head") or "", x.get(key) or ""; keep = [k["title"] for k in store.find("phrase", client=s["client"], scope=s["scope"], limit=100)]; held = [k for k in keep if k.lower() in sections.fill(f"{a}\n{b}", f).lower()]
    if go:
        q = copy.deepcopy(p); y = next(i for i in q["sections"] if i["id"] == x["id"]); y["head"] = head or a
        if b or sub: y[key] = sub or b
        r = studio._save(s, q, f"Words changed in “{sections.fill(y['head'], f)}”", by="owner"); return out(s, f"It is in, version {r['rev']}. The words before are in version {p['rev']}.", rev=r["rev"])
    val = lambda k: calls.listed((f.get(k) or {}).get("value") or ""); by = ""
    r = brain.ask("Rewrite this website opening so it is more direct. Plain words, no claims that are not in the facts, no numbers that are not in the facts. Answer in two lines: HEAD: ... and SUB: ..." + (f" These words must stay exactly: {'; '.join(held)}." if held else ""), "edith", {"kind": "quick", "data": f"HEAD: {sections.fill(a, f)}\nSUB: {sections.fill(b, f)}\nFACTS: {json.dumps({k: v['value'] for k, v in f.items()}, ensure_ascii=False)}"}); m = re.search(r"HEAD:\s*(.+?)\s*\n+\s*SUB:\s*(.+)", r.get("say") or "") if r.get("route") not in ("none", "refused") else None
    facts = " ".join([sections.fill(f"{a} {b}", f), *(val(k) for k in f)]).lower(); why = ""
    if m:
        new = (m[1].strip(' "'), m[2].strip().split("\n")[0].strip(' "')); lost = [k for k in held if k.lower() not in " ".join(new).lower()]; claim = [c for c in [*RISKY.findall(" ".join(new)), *re.findall(r"\d[\d,.-]*\d|\d", " ".join(new))] if c.lower() not in facts]
        if lost or claim: why = f"I threw away the AI's version: it {'changed “' + lost[0] + '”, which must stay' if lost else 'claims “' + claim[0] + '”, which nobody approved'}. "; m = None
        else: by = " (wording by the AI, checked against the facts)"
    if not m:
        cut = re.split(r"(?<=[.!?])\s|, (?:drawn|made|done|so|which|because)\b", sections.fill(b, f))[0].strip(" .,"); new = (a if held and any(k.lower() in sections.fill(a, f).lower() for k in held) else (cut[0].upper() + cut[1:] + ("" if "areas" not in f or not isinstance(f["areas"]["value"], list) else f" in {f['areas']['value'][0]}") + ".") if cut and len(cut) < 70 else a, (f"{sections.fill(a, f).rstrip('.')}. " if not held else "") + (f"Call {val('phone')}." if val("phone") else "Write to us and we call back.") if not held or all(k.lower() in sections.fill(a, f).lower() for k in held) else b)
    uses = [k for k in f if val(k) and val(k).lower() in " ".join(new).lower() or isinstance(f[k]["value"], list) and any(str(v).lower() in " ".join(new).lower() for v in f[k]["value"])]
    return out(s, f"{why}Now: “{sections.fill(a, f)}” New: “{new[0]}” Under it: “{new[1]}”{by}. " + (f"It states: {join(calls.LABEL.get(k, k) for k in uses)}, all approved. " if uses else "It makes no new claim. ") + (f"“{held[0]}” stays word for word. " if held else "") + "Use it?", was=[a, b], new=list(new), claims=uses, held=held, ask=True, yes={"go": True, "section": x["id"], "site": s["id"], "head": new[0], "sub": new[1]})
@tool("towns_allowed", "The towns a client has approved as covered", AG, "write", {"towns": T, "site": T}, need=["towns"], hear=[r"(?:approved coverage|the approved (?:towns|area)) (?:is|are):? (?P<towns>.+)"])
def towns_allowed(ctx, towns, site=""): s = globals()["site"](site); L = [x.strip(" .") for x in re.split(r",| and |;", towns) if x.strip(" .")]; studio.facts_put(s["client"], {"coverage": L}, s["scope"], "you", by="owner"); return out(s, f"Approved coverage: {join(L)}.", towns=L)
@tool("town_add", "Add towns to a site: every page and draft that would change, first shown, then done after a yes", AG, "write", {"towns": T, "site": T, "go": {"type": "boolean"}}, need=["towns"], hear=[r"add (?P<towns>[A-Z][\w.' -]+?(?:(?:, | and )[A-Z][\w.' -]+?)*) to (?P<site>(?:the|this|our|their) (?:web ?)?site|the service area|the towns)$"])
def town_add(ctx, towns, site="", go=False):
    s = globals()["site"]("" if re.search(r"site|area|towns", site) else site); B = (calls.client_brief(s["client"], s["scope"]) or {}).get("facts", {}); have = (B.get("areas") or {}).get("value") or []; ok = (B.get("coverage") or {}).get("value"); W = [w.strip(" .") for w in re.split(r",| and |;", towns) if w.strip(" .")]
    old = [w for w in W if w.lower() in [h.lower() for h in have]]; no = [w for w in W if ok and w.lower() not in [o.lower() for o in ok]]; new = [w for w in W if w not in old + no]; note = (f"{join(no)} {'is' if len(no) == 1 else 'are'} outside the approved coverage ({join(ok)}), so I leave {'it' if len(no) == 1 else 'them'} out. " if no else "") + (f"{join(old)} {'is' if len(old) == 1 else 'are'} there already. " if old else "")
    if not new: return out(s, note + "Nothing changes.", rows=[], left=no)
    full = [*have, *new]
    if go: r = studio.change(s["client"], {"areas": full}, s["scope"]); return out(s, f"Done: {join(full)}. {n_(len(r['did']), 'record')} changed; what you approved before is untouched.", did=r["did"])
    H_ = studio.where(s["client"], {"areas": full}, s["scope"]); go_ = [h for h in H_ if h["kind"] != "approved" and not h["keep"]]; L = collections.Counter({"page": "page section"}.get(h["kind"], h["kind"]) for h in go_)
    return out(s, note + f"{join(new)} would change {join(n_(v, k) for k, v in L.items()) or 'nothing yet'}: " + "; ".join(h["title"] + (" (you have to look at it)" if not h["can"] else "") for h in go_[:6]) + (f". {n_(len(H_) - len(go_), 'approved version')} stays as it is" if len(H_) > len(go_) else "") + ("" if ok else ". No approved coverage is on file, so I take your word") + ". Change it everywhere?", rows=H_, left=no, ask=True, yes={"go": True, "towns": ", ".join(new), "site": s["id"]})
