"""Before a client's site goes out: the request form is tried with a test, the calendar link is opened, old addresses get a new home, every page gets its own words for Google, slow parts and moved pixels are found, the client's comments are worked in, and all of it is packed.
Nothing here publishes: the last step is always his."""
import base64, collections, copy, hashlib, html as H, json, os, pathlib, re, secrets, subprocess, tempfile, time, zipfile
from agency.os import calls, sections, studio
from . import connections as C, store, web
from .tools import Refused, tool
from .tools_sales import chrome
from .tools_sites import AG, AIMS, T, folder, head, join, n_, out, part, site as site_, slug

# ---- the form
@tool("form_build", "Put a request form on a site and send it a test request", AG, "write", {"site": T}, hear=[r"(?:build|make|add|create) (?:a |the )?(?:request|quote|contact|booking|visit|estimate) form(?: (?:for|on|to) (?P<site>.+))?"])
def form_build(ctx, site=""):
    s = site_(site); p = studio.page_of(s); x = next((q for q in p["sections"] if q["type"] == "form"), None); made = not x
    if made:
        kind = {"garden": "visit", "roof": "job", "workshop": "repair", "agency": "audit"}[p["style"]]; q = copy.deepcopy(p); x = {"id": "visit", "type": "form", "form": kind, "head": "Ask for a visit" if kind == "visit" else "Ask us", "text": "Tell us a little. We write back to find a day.", "cta": "Send the request"}; q["sections"].append(x)
        if q["sections"][0].get("to") == "tel": q["sections"][0] |= {"cta": "Ask for a visit" if kind == "visit" else "Ask us", "to": "#visit"}
        p = studio._save(s, q, "A request form", by="owner")
    id = "test-" + secrets.token_hex(6); w = {"name": "Test visitor", "email": "test@visitor.example", "message": f"This is a test from the studio ({id[-6:]})."}; a, b = studio.inquiry(s["id"], id, **w), studio.inquiry(s["id"], id, **w); F = [l for _, l, _, _ in sections.FIELDS[x["form"]]]; refused = ""
    try: studio.inquiry(s["id"], "test-" + secrets.token_hex(6), "")
    except Refused as e: refused = str(e)
    n = len([i for i in store.find("inquiry", client=s["client"], limit=500) if i["key"] == id]); return out(s, (f"The form is on the page, version {p['rev']}" if made else "The form was there already") + f": name, email or phone, {join(F)}. I sent a test: it arrived as {a['id'][-6:]}. " + (f"I sent the same one twice: it is still one request, with one task. " if b["again"] and n == 1 else "Sending it twice made two: that is a fault. ") + f"An empty form is stopped with “{refused}” The live address for the form is not set, so nothing reaches a client yet.", inquiry=a["id"], again=b["again"], rev=p["rev"])
@tool("form_after", "What a visitor sees and what happens here after the form is sent", AG, "write", {"site": T, "words": T}, hear=[r"what happens after (?:submission|submitting|the form is sent|somebody sends the form|(?:the|a) (?:request|form))", r"after the form say [\"“]?(?P<words>.+?)[\"”]?$"])
def form_after(ctx, site="", words=""):
    s = site_(site); p = copy.deepcopy(studio.page_of(s)); x = next((q for q in p["sections"] if q["type"] == "form"), None)
    if not x: raise Refused("This page has no form yet. Say: build a request form.", "bad_input")
    phone = (p["facts"].get("phone") or {}).get("value"); say = words or x.get("after") or ("If you hear nothing by the next working day, call {phone}." if phone else "If you hear nothing by the next working day, please write again.")
    if say != x.get("after"): x["after"] = say; p = studio._save(s, p, "What the visitor reads after sending", by="owner")
    i = studio.inquiry(s["id"], "test-" + secrets.token_hex(6), "Test visitor", email="test@visitor.example", message=f"Test {time.time():.0f}"); box = next((c for c in (C.pulse("gmail:agency"), C.pulse("gmail")) if c.get("read") and not c.get("trouble")), None); d = next((d for d in store.find("draft", client=s["client"], limit=200) if i["id"] in (d.get("evidence") or [])), None)
    return out(s, f"The visitor reads: “Your request is in. We will answer at their address. {sections.fill(say, p['facts'])}” Here it becomes request {i['id'][-6:]}, a task due tomorrow and a first answer as a draft. " + ("" if box else "Your mailbox is not connected, so that answer waits here; nothing is lost. ") + ("" if s.get("to") else "The form has no live address yet: until then a real visitor is told that nothing was sent, not a false thank-you. ") + "If the line breaks while sending, their words stay in the form and they can press again; it will not arrive twice.", inquiry=i["id"], task=i["task"], draft=d and d["id"], mailbox=bool(box))
DEAD = re.compile(r"no longer (?:available|active|valid|exists)|(?:link|page|event|invitation) (?:has |is )?(?:expired|been (?:removed|deleted|disabled))|expired|(?:doesn.t|does not) exist|page not found|link is (?:invalid|inactive)|not accepting (?:bookings|appointments)|unavailable", re.I)
@tool("booking_link", "Link a booking calendar on a site after opening it: is it alive, and is it theirs", AG, "write", {"url": T, "site": T, "sure": {"type": "boolean"}}, hear=[r"(?:link|connect|add) (?:the |their |our )?(?:appointment|booking|scheduling) (?:calendar|page|link)(?: (?P<url>(?:https?://)?\S+\.\S+))?$"])
def booking_link(ctx, url="", site="", sure=False):
    s = site_(site); p = studio.page_of(s); u = web.url_of(url) or (p["facts"].get("booking") or {}).get("value") or ""
    if not u: return out(s, "Which address does the calendar have? Paste the link.", ask=True, slot="url", want="text")
    r = web.read(u); text = f"{r['title']} {r['text'][:3000]}"
    if r["status"] >= 400 or len(text) < 600 and DEAD.search(text): return out(s, f"I did not link it: {web.host(u)} says " + (f"error {r['status']}" if r["status"] >= 400 else f"“{DEAD.search(text)[0]}”") + ". Get a fresh link from the calendar's own settings; a visitor who lands there is lost.", linked=False)
    who = [p["name"], *(c["name"] for c in store.find("contact", client=s["client"], limit=20) if c.get("name"))]; mine = next((w for w in who if w.lower() in text.lower()), "")
    if not mine and not sure: return out(s, f"The page is open and titled “{r['title'] or 'no title'}”, but it names neither {p['name']} nor anybody there. Is that their calendar?", linked=False, ask=True, yes={"sure": True, "url": u, "site": s["id"]})
    b = studio.facts_put(s["client"], {"booking": u}, s["scope"], "you", by="owner"); q = copy.deepcopy(p); q["facts"]["booking"] = b["facts"]["booking"]; q = studio._save(s, q, "Booking calendar linked", by="owner"); return out(s, f"Linked, version {q['rev']}: “Pick a time yourself” beside the form leads to {web.host(u)}. I opened it: it answers, and it is " + (f"in the name of {mine}." if mine else "theirs, as you said."), linked=True, account=mine, rev=q["rev"])
@tool("site_final", "The exact version that would go live, frozen, with what changed since the last approved one", AG, "read", {"site": T}, hear=[r"show (?:me )?the version (?:that|which) (?:will|would|is going to) go live(?: (?:for|of) (?P<site>.+))?", r"(?:show|open) (?:me )?the (?:exact|final) version of the (?:site|page|website)"])
def site_final(ctx, site=""):
    s = site_(site); p = studio.page_of(s); V = studio.versions(s["id"]); ok = (s["approved"] or {}).get("rev"); key = f"look:{s['id']}"; seen = store.meta(key) or {}; before = seen.get("rev") if not ok or seen.get("rev", 0) > ok else None; rev = before if before and before != p["rev"] else p["rev"]
    doc = studio.html(s["id"], rev if rev != p["rev"] else None, "preview"); f = folder(s, "previews") / f"version-{rev}.html"; f.write_text(doc, "utf-8"); sha = hashlib.sha256(doc.encode()).hexdigest(); L = [v for v in V if v["rev"] <= rev and (not ok or v["rev"] > ok)]; new = [v for v in V if v["rev"] > rev]; store.meta(key, {"rev": p["rev"] if new else rev, "sha": sha})
    return out(s, (f"This is version {rev}, frozen as a file only you can see (check {sha[:8]}). " if rev != ok else f"Version {rev}, approved by you, is what goes live. ") + (f"New since " + (f"your approved version {ok}" if ok else "the start") + f": {'; '.join(v['note'] for v in reversed(L)) or 'nothing'}. " if rev != ok else "") + (f"While you were looking, version {join(str(v['rev']) for v in reversed(new))} came in ({'; '.join(v['note'] for v in reversed(new))}). What you see is still version {rev}; a yes counts for this one only. Ask again to see the new one. " if new else "") + ("Faults: " + "; ".join(studio.check(s["id"], rev)["faults"][:3]) + ". " if studio.check(s["id"], rev)["faults"] else "The check finds no fault. ") + "It is not online.", rev=rev, sha=sha, path=str(f), changes=L, newer=[v["rev"] for v in new])


# ---- old addresses
def walk(rules, a):
    """where a rule chain ends -> (end, the way) ; end None = a circle"""
    way = [a]
    while way[-1] in rules:
        b = rules[way[-1]]
        if b in way: return None, [*way, b]
        way.append(b)
    return way[-1], way
clean = lambda u: "/" + re.sub(r"^https?://[^/]+", "", u.strip()).split("?")[0].split("#")[0].strip("/")
def plan_of(s): return next(iter(store.find("sitemap", client=s["client"], scope=s["scope"], limit=1)), None)
@tool("moves_plan", "Plan where every old address of a site leads after the redesign", AG, "write", {"old": {"type": "array", "items": T}, "rules": {"type": "object"}, "site": T}, hear=[r"plan (?:the )?(?:site |website )?(?:redesign |relaunch )?(?:redirects|url moves|address moves)", r"(?:which|what) (?:old )?(?:addresses|urls|links) (?:need|must) (?:a )?(?:redirects?|move)"])
def moves_plan(ctx, old=None, rules=None, site=""):
    s = site_(site); m = plan_of(s); P = (m or {}).get("pages") or [{"path": "/", "title": "Home", "goal": ""}]; firm = next(iter(store.find("company", scope=s["scope"], slug=s["client"], limit=1)), {}); base = next(iter(store.find("redirects", client=s["client"], scope=s["scope"], limit=1)), {}); O = [clean(u) for u in old or []]; src = "your list"
    if not O and firm.get("site"):
        u = firm["site"].rstrip("/"); r = web.get(u + "/sitemap.xml"); O = [clean(x) for x in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", r["body"].decode("utf-8", "replace"))] if r["status"] < 400 else []; src = "their sitemap"
        if not O: O = [clean(h) for h, _ in web.read(u)["links"] if web.host(h) == web.host(u)]; src = "the links on their home page"
    if not O and not rules and not base.get("rules"): raise Refused("I need the old addresses: paste them, or note the client's current website.", "bad_input")
    R = {clean(a): clean(b) for a, b in {**(base.get("rules") or {}), **((m or {}).get("moves") or {}), **(rules or {})}.items()}; new = [p["path"] for p in P]; stay, ask, circles = [], [], []
    for a in dict.fromkeys(O):
        if a in new: stay.append(a); continue
        if a in R: continue
        t = a.replace("-", " ").replace("_", " ").replace("/", " "); w = set(re.findall(r"[a-z]{3,}", t.lower())); aim = next((g[0] for g in AIMS if re.search(g[3], t, re.I)), ""); best = next((p["path"] for p in P if w & set(re.findall(r"[a-z]{4,}", p["title"].lower()))), None) or next((p["path"] for p in P if aim and any(g[0] == aim and re.search(g[3], p["title"], re.I) for g in AIMS)), None)
        if best: R[a] = best
        else: ask.append(a)
    for a in list(R):
        if a in new: circles.append([a, R.pop(a), "a page you keep"]); continue
        end, way = walk(R, a)
        if end is None: circles.append(way); R.pop(a)
        elif len(way) > 2: R[a] = end
    d = store.put("redirects", {"title": "Moved addresses", "rules": R, "open": ask, "status": "proposed"}, key=s["client"], scope=s["scope"], client=s["client"], by="edith"); f = folder(s, "handoff") / "_redirects"; f.write_text("".join(f"{a} {b} 301\n" for a, b in sorted(R.items())), "utf-8")
    return out(s, f"From {src}: " * bool(O) + f"{n_(len(R), 'old address', 'old addresses')} {'gets' if len(R) == 1 else 'get'} a new home: " + "; ".join(f"{a} to {b}" for a, b in list(R.items())[:8]) + ". " + (f"{join(stay)} stay as they are. " if stay else "") + "".join(f"I left out {' to '.join(c)}: that goes in a circle and no visitor would ever arrive. " if "a page you keep" not in c else f"I left out {c[0]} to {c[1]}: {c[0]} is a page you keep. " for c in circles) + (f"You decide: {join(ask)}. Say for example: send {ask[0]} to {new[-1]}. " if ask else "") + "Nothing is live.", moves=d["id"], rules=R, circles=circles, open=ask, stay=stay, path=str(f))
@tool("move_set", "Send one old address to a new one", AG, "write", {"a": T, "b": T, "site": T}, need=["a", "b"], hear=[r"(?:send|redirect) (?P<a>/\S*) to (?P<b>/\S*)$"])
def move_set(ctx, a, b, site=""):
    s = site_(site); d = next(iter(store.find("redirects", client=s["client"], scope=s["scope"], limit=1)), None) or store.put("redirects", {"title": "Moved addresses", "rules": {}, "open": [], "status": "proposed"}, key=s["client"], scope=s["scope"], client=s["client"], by="edith"); a, b = clean(a), clean(b); R = {**d["rules"], a: b}; end, way = walk(R, a)
    if end is None: raise Refused(f"That makes a circle: {' to '.join(way)}. Nobody would ever arrive, so I left it out.", "bad_input")
    store.put("redirects", {"rules": {k: walk(R, k)[0] for k in R}, "open": [o for o in d["open"] if o != a]}, id=d["id"], by="owner"); return out(s, f"{a} leads to {end}." + (f" Still open: {join(o for o in d['open'] if o != a)}." if [o for o in d["open"] if o != a] else ""), moves=d["id"])
@tool("search_look", "Titles, descriptions and sharing cards: one of its own for every page", AG, "write", {"site": T}, hear=[r"(?:build|make|write|show) (?:the )?(?:page )?titles? and (?:the )?(?:sharing|share|social|search) (?:previews?|cards?)", r"how (?:will|does) (?:the |this )?(?:site|page|website) look (?:in|on) (?:google|search)"])
def search_look(ctx, site=""):
    s = site_(site); p = copy.deepcopy(studio.page_of(s)); m = plan_of(s); P = copy.deepcopy((m or {}).get("pages") or [{"path": "/", "title": "Home", "goal": ""}]); base = ("https://" + s["to"].rstrip("/")) if s.get("to") else ""; f = p["facts"]; towns = (f.get("areas") or {}).get("value"); town = towns[0] if isinstance(towns, list) and towns else ""; firm = next(iter(store.find("company", scope=s["scope"], slug=s["client"], limit=1)), {}); trade = firm.get("trade") or p["style"]; name = p["name"]; seen, fixed = {}, []
    about = {"home": lambda: sections.fill(p["sections"][0].get("sub") or p["sections"][0]["head"], f), "services": lambda: join(i["name"] for x in p["sections"] if x["type"] in ("services", "house") for i in x["items"]) or trade, "areas": lambda: f"We work in {calls.listed(towns)}." if towns else "Where we work.", "ask": lambda: "Tell us what you need. We write back to find a day."}
    for x in P:
        a = next((g[0] for g in AIMS if re.search(g[3], x["title"], re.I)), "home" if x["path"] == "/" else ""); t = f"{trade[0].upper() + trade[1:]}{' in ' + town if town else ''} | {name}" if x["path"] == "/" else f"{x['title']} | {name}"; x["seo"] = t if len(t) <= 60 else t[:t.rfind(" ", 0, 58)].rstrip(" |") ; x["desc"] = (about.get(a) or (lambda: f"{x['title']} of {name}: {x.get('goal') or ''}"))()[:155]
        u = x.get("url") or base + x["path"] if base else x["path"]
        if u in seen: fixed.append((x["title"], seen[u], u)); u = base + ("/" + slug(x["title"]))
        seen[u] = x["title"]; x["url"] = u
    dup = [t for t, n in collections.Counter(x["seo"] for x in P).items() if n > 1]
    for x in P:
        if x["seo"] in dup: x["seo"] = f"{x['title']}: {x['seo']}"[:60]
    home = P[0]; p["meta"] = {"title": home["seo"], "desc": home["desc"], "url": home["url"] if base else "", "card": True}; q = studio._save(s, p, "Title, description and sharing card", by="owner")
    if m: store.put("sitemap", {"pages": P}, id=m["id"], by="edith")
    pic = studio.picture(s["client"], s["scope"])(p["sections"][0].get("image", "")); img = "<img alt='' src='" + pic["data"] + "'>" if pic else ""; card = lambda x: f"<article><p class=u>{H.escape(x['url'])}</p><h2>{H.escape(x['seo'])}</h2><p>{H.escape(x['desc'])}</p></article><figure>{img}<figcaption><b>{H.escape(x['seo'])}</b><span>{H.escape(s.get('to') or name)}</span></figcaption></figure>"
    g = folder(s, "previews") / "search.html"; g.write_text("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Search and sharing</title><style>body{font:16px/1.5 system-ui;margin:0 auto;padding:24px;max-width:680px;background:#fff;color:#202124}article{margin:28px 0 14px}h2{font:400 20px/1.3 system-ui;color:#1a0dab;margin:2px 0}.u{color:#4d5156;font-size:14px;margin:0}figure{margin:0;border:1px solid #dadce0;border-radius:12px;overflow:hidden}img{display:block;width:100%;aspect-ratio:1.91;object-fit:cover}figcaption{padding:12px 16px;display:grid}span{color:#4d5156}</style>" + "".join(card(x) for x in P), "utf-8")
    return out(s, f"{n_(len(P), 'page')}, each with its own title: " + "; ".join(f"“{x['seo']}”" for x in P) + ". " + "".join(f"{a} and {b} had the same address ({u}): Google would show only one, so {a} has its own now. " for a, b, u in fixed) + ("" if base else "No web address is set yet, so the full address is missing. Say: this site goes to example.com. ") + "The preview shows how Google and a shared link look.", pages=P, same=[list(x) for x in fixed], rev=q["rev"], path=str(g))


# ---- checks that open the page
def run_page(f, extra="", profile=None, size=(390, 844), shot=None, wait=15):
    """open one file in the computer's own browser, empty, without his logins -> its DOM afterwards (or None without a browser)"""
    exe = chrome() or next((p for p in ("/opt/pw-browsers/chromium",) if os.path.exists(p)), "")
    if not exe: return None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        a = [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions", "--force-device-scale-factor=1", "--allow-file-access-from-files", f"--user-data-dir={profile or t}", f"--window-size={size[0]},{size[1]}", *(["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []), *([f"--screenshot={shot}", "--virtual-time-budget=3000"] if shot else ["--dump-dom", "--virtual-time-budget=4000"]), f if str(f).startswith("http://127.0.0.1:") else pathlib.Path(f).as_uri()]
        for turn in range(3 if shot else 1):
            b = a if not turn else [*(x for x in a[:-1] if not x.startswith("--virtual-time")), *(["--virtual-time-budget=9000", "--run-all-compositor-stages-before-draw"] if turn == 1 else ["--timeout=2500"]), a[-1]]          # a Mac that paints late gave the same empty sheet three times: each new try waits another way
            try: r = subprocess.run(b, capture_output=True, timeout=wait * 3, check=False)
            except subprocess.TimeoutExpired: return None
            if not shot or pathlib.Path(shot).is_file() and pathlib.Path(shot).stat().st_size > size[0] * size[1] // 55: break                    # an empty sheet is about 3 KB: now and then the browser takes the picture before the page is painted
    return True if shot and pathlib.Path(shot).is_file() else r.stdout.decode("utf-8", "replace") or None
TIMER = "<script>addEventListener('load',function(){setTimeout(function(){var n=performance.getEntriesByType('navigation')[0],p=performance.getEntriesByName('first-contentful-paint')[0];document.documentElement.setAttribute('data-ms',Math.round(n.loadEventEnd-n.startTime)+','+Math.round(p?p.startTime:0))},50)})</script>"
def measure(doc, runs=3):
    """milliseconds to loaded: every cold run in a new empty browser, then one warm run in a used one -> {"cold": [..], "warm": n} or None"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        f = pathlib.Path(t) / "page.html"; f.write_text(doc.replace("</head>", TIMER + "</head>", 1), "utf-8"); ms = lambda d: int(m[1]) if d and (m := re.search(r'data-ms="(\d+)', d)) else None; cold = [ms(run_page(f)) for _ in range(runs)]; use = str(pathlib.Path(t) / "used"); run_page(f, profile=use); warm = ms(run_page(f, profile=use))
    return {"cold": sorted(c for c in cold if c is not None), "warm": warm} if any(c is not None for c in cold) else None
def weigh(doc):
    """what a page is made of, in KB, the heaviest first"""
    W = collections.Counter(); names = {}
    for m in re.finditer(r"data:(image|font)/([\w+]+);base64,([A-Za-z0-9+/=]+)", doc): k = f"{m[1]} {len([1 for x in names if x.startswith(m[1])]) + 1}"; names[k] = m[0][:60]; W[k] += len(m[3]) * 3 // 4
    W["script"] = sum(len(x) for x in re.findall(r"(?s)<script>(.*?)</script>", doc)); W["styles"] = sum(len(re.sub(r"data:[^)]+", "", x)) for x in re.findall(r"(?s)<style>(.*?)</style>", doc)); W["text"] = len(re.sub(r"(?s)<(script|style).*?</\1>|data:[^\"')]+", "", doc)); return [(k, round(v / 1024, 1)) for k, v in W.most_common() if v > 200]
@tool("site_speed", "What slows a page down: its heavy parts and measured loading times, cold and warm apart", AG, "read", {"site": T, "against": {"type": "integer"}}, hear=[r"(?:find|show|see|check) what (?:slows|is slowing)(?: down)? (?:this|the|our) (?:home ?page|page|site|website)(?: down)?", r"why is (?:this|the|our) (?:home ?page|page|site|website) (?:so )?slow", r"how fast is (?:this|the|our) (?:home ?page|page|site|website)"])
def site_speed(ctx, site="", against=None):
    s = site_(site); p = studio.page_of(s); doc = studio.html(s["id"], None, "final"); L = weigh(doc); kb = round(len(doc.encode()) / 1024); pics = [i for i in p["sections"] if i.get("image")]; nm = lambda k: k if not k.startswith("image") else f"picture “{pics[int(k.split()[1]) - 1]['image']}”" if int(k.split()[1]) <= len(pics) else k
    r = measure(doc); old = (s["approved"] or {}).get("rev") if against is None else against; was = measure(studio.html(s["id"], old, "final")) if old and old != p["rev"] else None; mid = lambda x: x["cold"][len(x["cold"]) // 2]
    tips = [f"{nm(k)} weighs {v:.0f} KB: save it smaller" for k, v in L if k.startswith("image") and v > 150][:2] + ([f"{sum(1 for k, _ in L if k.startswith('font'))} font files weigh {sum(v for k, v in L if k.startswith('font')):.0f} KB"] if sum(v for k, v in L if k.startswith("font")) > 120 else [])
    t = "I could not time it: there is no Chrome or Edge on this computer. " if not r else f"Loaded in {mid(r)} ms in a new empty browser (middle of {len(r['cold'])} runs, {r['cold'][0]} to {r['cold'][-1]}). " + (f"A second visit takes {r['warm']} ms; that is the browser's memory, so I do not count it. " if r["warm"] is not None else "") + (f"Version {old} took {mid(was)} ms the same way: " + (f"{abs(mid(was) - mid(r))} ms {'faster' if mid(r) < mid(was) else 'slower'} now. " if max(mid(was), mid(r)) > 1.15 * min(mid(was), mid(r)) + 5 else "no real difference. ") if was else "") + "This is this computer, not a phone on a weak line. "
    return out(s, f"{kb} KB in all. Heaviest: " + ", ".join(f"{nm(k)} {v:.0f} KB" for k, v in L[:4]) + ". " + t + ("Do first: " + "; ".join(tips) + "." if tips else "Nothing in it is heavy enough to matter."), parts=L, times=r, before=was, kb=kb)
SIZES = {"phone": (390, 844), "tablet": (820, 1180), "desktop": (1440, 900)}
HUSH = "<style>time,[data-live],.clock{visibility:hidden!important}*{animation:none!important;transition:none!important;caret-color:transparent!important}</style>"
def compare(a, b, size):
    """two versions of a page at one size -> {"changed": share of points, "top", "bottom"} : drawn and compared by the browser itself"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        t = pathlib.Path(t); full = (size[0], size[1] * 8)
        for n, d in (("a", a), ("b", b)):
            (t / f"{n}.html").write_text(re.sub(r"\d+(?:\.\d+)?svh", lambda m: f"{float(m[0][:-3]) * size[1] / 100:.0f}px", d).replace("</head>", HUSH + "</head>", 1).replace("loading=lazy", "").replace('decoding="async"', 'decoding="sync"'), "utf-8")      # every picture is there before the shot
            if not run_page(t / f"{n}.html", size=full, shot=t / f"{n}.png"): return None
        src = {n: "data:image/png;base64," + base64.b64encode((t / f"{n}.png").read_bytes()).decode() for n in "ab"}; (t / "c.html").write_text(f"<html><body><img id=a src='{src['a']}'><img id=b src='{src['b']}'><script>onload=function(){{var g=function(i){{var c=document.createElement('canvas');c.width=i.naturalWidth;c.height=i.naturalHeight;var x=c.getContext('2d');x.drawImage(i,0,0);return x.getImageData(0,0,c.width,c.height)}},p=g(a),q=g(b),n=0,t=1e9,m=0,w=p.width;for(var i=0;i<p.data.length;i+=4){{if(Math.abs(p.data[i]-q.data[i])+Math.abs(p.data[i+1]-q.data[i+1])+Math.abs(p.data[i+2]-q.data[i+2])>40){{n++;var y=(i/4/w)|0;if(y<t)t=y;if(y>m)m=y}}}}document.body.setAttribute('data-r',[n/(p.data.length/4),n?t:0,m].join())}}</script>", "utf-8"); m = re.search(r'data-r="([\d.e-]+),(\d+),(\d+)"', run_page(t / "c.html") or "")
    return {"changed": float(m[1]), "top": int(m[2]), "bottom": int(m[3])} if m else None
@tool("site_compare", "Compare every page before and after a change on phone, tablet and desktop", AG, "read", {"site": T, "rev": {"type": "integer"}}, hear=[r"check (?:all |every |the )?pages? after the (?:layout |design |last )?change", r"(?:did|has) (?:the|anything on the) (?:layout|page|site) (?:move|break|change)d?"])
def site_compare(ctx, site="", rev=None):
    s = site_(site); p = studio.page_of(s); V = studio.versions(s["id"]); old = rev or (s["approved"] or {}).get("rev") or (V[1]["rev"] if len(V) > 1 else None)
    if not old or old == p["rev"]: return out(s, "There is only this one version, so there is nothing to compare.", sizes={})
    a, b = studio.html(s["id"], old, "final"), studio.html(s["id"], None, "final"); live = len(re.findall(r"<time\b|data-live|class=\"clock", b)); R = {k: compare(a, b, z) for k, z in SIZES.items()}
    if not any(R.values()): return out(s, "I could not take pictures: there is no Chrome or Edge on this computer.", sizes=R)
    say = lambda k, r: f"{k}: " + ("no picture" if not r else "the same" if r["changed"] < .0005 else f"{r['changed'] * 100:.1f}% of the picture changed, from {r['top']} to {r['bottom']} pixels down"); store.log("edith", f"Compared version {old} and {p['rev']} of {s['title']}", ref=s["id"])
    return out(s, f"Version {old} against {p['rev']}. " + ". ".join(say(k, r) for k, r in R.items()) + ". " + (f"{n_(live, 'clock')} on the page {'was' if live == 1 else 'were'} covered before I compared, so the time does not count as a change. " if live else "") + f"Changed on purpose: {'; '.join(v['note'] for v in V if old < v['rev'] <= p['rev'])}.", sizes=R, covered=live, old=old)


# ---- the client's comments, and the parcel
def try_edit(s, n):
    """a comment that is a plain instruction -> what was done, or "" """
    t = n["text"].strip(); p = studio.page_of(s); x = next((q for q in p["sections"] if q["id"] == n["section"]), None)
    if m := re.search(r"(?:change|replace|swap) [\"“']?(.+?)[\"”']? (?:to|with|by) [\"“']?(.+?)[\"”']?[.!]?$", t, re.I):
        for q in [x] * bool(x) + [q for q in p["sections"] if q is not x]:
            spots = [(k, q[k]) for k in ("head", "sub", "text", "line", "cta") if isinstance(q.get(k), str)] + [(f"items.{i}.{k}", v) for i, it in enumerate(q.get("items") or []) for k, v in it.items() if isinstance(v, str)]
            for k, v in spots:
                full = sections.fill(v, p["facts"])
                if m[1].lower() in full.lower(): r = studio.edit(s["id"], f"{q['id']}.{k}", re.sub(re.escape(m[1]), lambda _: m[2], full, flags=re.I)); return f"“{m[1]}” is now “{m[2]}”", r["rev"]
        old = studio.at_rev(p, n["rev_of"]) if n["rev_of"] != p["rev"] else p; o = next((q for q in old["sections"] if q["id"] == n["section"]), None)
        return ("gone", p["rev"]) if o and m[1].lower() in sections.words(o, old["facts"]).lower() else ("", 0)
    if x and (m := re.search(r"\b(higher|up|lower|down)\b", t, re.I)) and re.search(r"\b(?:move|put|should be|further)\b", t, re.I):
        from .tools_sites import section_move
        r = section_move({}, x["id"], m[1].lower(), s["id"]); return (f"moved {'up' if m[1].lower() in ('higher', 'up') else 'down'}", r["rev"]) if r.get("rev") else ("", 0)
    return "", 0
@tool("feedback_apply", "Work a client's comments into the page: the clear ones are done and ticked off, the others wait for you", AG, "write", {"site": T}, hear=[r"(?:apply|work in|do|handle) (?:the |this )?(?:client(?:'s)?|their|(?P<site>.+?)'s) (?:feedback|comments|changes|revisions)"])
def feedback_apply(ctx, site=""):
    s = site_(site); L = sorted((n for n in store.find("note", client=s["client"], scope=s["scope"], limit=500) if n.get("site") == s["id"] and n.get("status") == "open" and "rev_of" in n), key=lambda n: n["made"])
    if not L: return out(s, f"No open comment on {s['title']}.", done=[], left=[])
    done, left, say = [], [], []; now = studio.page_of(s)["rev"]
    for n in L:
        p = studio.page_of(s); old = n["rev_of"] < now; x = next((q for q in p["sections"] if q["id"] == n["section"]), None); where = f"“{head(x, p)}”" if x else f"a section that is gone ({n['section']})"; tag = f" (written about version {n['rev_of']}, the page is at {now})" if old else ""
        if n["extra"]: left.append(n["id"]); say.append(f"Not done, outside the agreed work: “{n['text'][:80]}” is {n['extra']}, about {n['hours']} hours"); continue
        did, rev = try_edit(s, n)
        if did == "gone": store.put("note", {"status": "resolved", "done_in": rev, "how": "changed before"}, id=n["id"], by="edith"); done.append(n["id"]); say.append(f"{where}{tag}: those words are no longer on the page, so I ticked it off")
        elif did: store.put("note", {"status": "resolved", "done_in": rev, "how": did}, id=n["id"], by="edith"); [store.put("task", {"status": "done"}, id=t["id"], by="edith") for t in store.find("task", client=s["client"], limit=200) if t["key"] == f"{n['id']}:next"]; done.append(n["id"]); say.append(f"{where}{tag}: {did}, version {rev}")
        else: left.append(n["id"]); say.append(f"You decide on {where}{tag}: “{n['text'][:100]}”")
    return out(s, f"{n_(len(done), 'comment')} done, {len(left)} left. " + ". ".join(say) + ". The client has not been told.", done=done, left=left, rev=studio.page_of(s)["rev"])
@tool("site_pack", "Pack a finished site for the client: the page, pictures with rights, moved addresses and how to put it online", AG, "write", {"site": T}, hear=[r"(?:export|pack|hand over|package) (?:the |this )?(?:completed |finished |whole )?(?:site|website)(?: (?:for|of) (?P<site>.+))?"])
def site_pack(ctx, site=""):
    s = site_(site); r = studio.export(s["id"]); p = studio.at_rev(studio.page_of(s), r["rev"]); doc = studio.html(s["id"], r["rev"], "final"); get = studio.picture(s["client"], s["scope"]); lost = [a["key"] for a in store.find("asset", client=s["client"], scope=s["scope"], limit=500) if any(x.get(k) == a["key"] for x in p["sections"] for k in ("image", "image2")) and not get(a["key"])] + [x[k] for x in p["sections"] for k in ("image", "image2") if x.get(k) and not get(x[k]) and not any(a["key"] == x[k] for a in store.find("asset", client=s["client"], limit=500))]
    far = list(dict.fromkeys(re.findall(r"""(?:src|href)=["'](https?://[^"']+)""", re.sub(r'<link rel="canonical"[^>]*>', "", doc)))); dead = []
    for u in far:
        try: dead += [f"{u} ({web.get(u)['status']})"] if web.get(u)["status"] >= 400 else []
        except Refused as e: dead.append(f"{u} ({e})")
    m = next(iter(store.find("redirects", client=s["client"], scope=s["scope"], limit=1)), None)
    with zipfile.ZipFile(r["file"], "a", zipfile.ZIP_DEFLATED) as z:
        if m and m["rules"]: z.writestr("_redirects", "".join(f"{a} {b} 301\n" for a, b in sorted(m["rules"].items())))
        if lost or dead: z.writestr("NOT IN THE PARCEL.txt", "\n".join([*(f"Picture missing: {x}" for x in lost), *(f"This address did not answer: {x}" for x in dead)]))
        names = z.namelist()
    ok = (s["approved"] or {}).get("rev") == r["rev"]
    return out(s, f"Packed: version {r['rev']}{', the one you approved' if ok else ', which is not approved yet'}. In it: {join(names)}. " + (f"Not in it: {join([*lost, *dead])}. The page shows “Picture to come” there; ask the client for the file. " if lost else f"These addresses do not answer: {join(dead)}. " if dead else "Every picture and link is there. ") + (f"Still to confirm: {'; '.join(r['missing'][:3])}. " if r["missing"] else "") + "The notes inside say how to put it online. It was not sent.", path=r["file"], lost=lost, dead=dead, files=names, rev=r["rev"])
