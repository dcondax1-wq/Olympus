"""The agency's sales desk: who is worth writing to and why, an honest offer, a proposal from a brief, and what stalls. Hours are marked as my estimate; every price comes from agency/pricebook.json or his own record.
A business that said no stays untouched, another client's work is never shown without his OK, practice never reaches the real list."""
import datetime as dt, json, os, pathlib, re, shutil, subprocess, tempfile, time
from agency import bot as B
from agency.os import leads as L, mail as AM, studio
from . import connections as C, context as X, store, tools_accounts as A, tools_day as D, tools_income as I, tools_mail as M, when as clock
from .tools import Refused, call, tool

AG, T, DAY, WHO = "Agency", {"type": "string", "maxLength": 300}, 86400, "edith"
NUM = {w: i + 1 for i, w in enumerate("one two three four five six seven eight nine ten".split())}; num = lambda w: NUM.get(str(w).lower()) or int(re.sub(r"\D", "", str(w)) or 5)
SHUT, STAGES = ("won", "lost", "rejected", "stopped"), ("new", "ready", "contacted", "talking", "proposal", "won", "lost")
CAN = {"website": r"\bweb ?(?:site|page)s?\b|\bpages?\b|landing", "quote form": r"\bforms?\b|quote|request", "care plan": r"\bcare\b|maintain|updates?\b", "booking": r"\bbooking|appointments?", "online shop": r"\bshop\b|\bstore\b|checkout|e-?commerce", "mobile app": r"\b(?:mobile|iphone|android|phone) app\b|\bapp store\b", "paid ads": r"\bads?\b|advertis", "logo": r"\blogo|branding", "SEO": r"\bseo\b|\brank"}
HOURS = ((r"home ?page", "Home page", 6), (r"booking|appointments?", "Booking page", 6), (r"\bforms?\b|quote request", "Request form that reaches one inbox", 4), (r"galler|photos?|pictures?", "Photo gallery", 3), (r"\bblog|news\b", "News page", 4), (r"contact", "Contact page", 2), (r"about", "About page", 2), (r"services?|menu|prices?", "Services page", 3), (r"map|service area|towns?", "Service area with the towns", 2))
ROUND = "What counts as a change: other words, colours, pictures or order on the pages we agreed, sent to us as one list. What does not: a new page, a new function or a new language. Those get their own price first."
NEW = re.compile(r"\b(?:add|build|make|create|another|extra|new)\b.{0,30}\b(?:page|shop|store|booking|form|language|blog|app|calendar|login|function|feature)\b", re.I)
lead = lambda q="": X.one("lead", q or "this lead"); firm = lambda x: store.get(x.get("company", "")) or {}; mails = lambda x: {e for e in ((store.get(x.get("contact", "")) or {}).get("email"), (x.get("route") or {}).get("value") if (x.get("route") or {}).get("how") == "email" else "") if e}
cut = lambda n: f"{n['title']} ({n['why']})"; cost_line = lambda v: f"{v['title']} ${float(re.sub(r'[^0-9.]', '', str(v['price'])) or 0):,.0f}"
since = lambda t: (time.time() - t) / DAY
def ago_iso(s):
    try: return since(C.epoch(s))
    except (ValueError, TypeError): return 9e9
def of_lead(x, kind=None): return [r for r in store.linked(x["id"], kind=kind) if not r["gone"]]
def talks(x): return [t for t in store.find("thread", scope="real", limit=100000) if mails(x) & set(t["who"])]


# ------------------------------------------------------------------ finding and judging
@tool("jobs_paid", "Paid website requests that are open now, with the pay as written and the page it stands on", AG, "write", {"count": {"type": "integer", "minimum": 1, "maximum": 20}}, hear=[r"find (?:me )?(?:some |new |any )*paid (?:website|web|web design|online|design) (?:requests?|work|jobs?|projects?)"])
def jobs_paid(ctx, count=5):
    R = I.ranked(); tried = ""
    if not any(ago_iso(r["checked"]) < 1.5 for r in R): out = call("income_search", {}, ctx["agent"], ctx.get("mission")); tried = "" if out["ok"] else " I could not look for new ones just now, so these are from the last check."; R = I.ranked()
    good, no = [], []
    for r in R:
        text = f"{r['title']}\n{r.get('text', '')}"; why = next((w for w, rx, _ in I.NO[1:6] if rx.search(text)), "") or ("no price is written" if r["score"]["pay_is"] != "written" else ""); (no if why else good).append({"id": r["id"], "kind": "opportunity", "title": r["title"], "why": why, "pay": r["pay"], "client": r["payer"] or "not named", "terms": r["missing"], "deadline": r["deadline"], "link": r["link"], "site": r["site"], "checked": r["checked"]})
    return {"say": (f"{A._n(len(good), 'paid request')} open. " + " ".join(f"{g['title']}: {g['pay']}, {g['client']}, seen {g['checked'][:10]}." for g in good[:3]) if good else "I found no open request with a written price.") + (f" Left out: {'; '.join(map(cut, no[:3]))}." if no else "") + tried, "items": good[:count], "left_out": no}


@tool("prospects_find", "Businesses we can really help, ranked against the agency's own profile", AG, "read", {"count": T}, hear=[r"find (?P<count>\w+)? ?(?:businesses|companies|shops|prospects)(?: that| who)? we can help"])
def prospects_find(ctx, count="five"):
    n, p, ok, no = num(count), L.profile(), [], 0
    for x in L.board():
        f = firm(x); why = "" if x["type"] != "prospect" else "no proven fault" if not x.get("offer", {}).get("title") else f"{x['miles']} miles away" if (x.get("miles") or 0) > p["miles"] else "never contact" if L.suppressed(*(list(mails(x)) or [""])[:1], f.get("site", ""), f.get("phone", ""), x["name"]) else ""
        if x["stage"] in SHUT or x["stage"] not in ("new", "ready", "talking"): continue
        if why: no += 1; continue
        ok.append({"id": x["id"], "kind": "lead", "title": x["name"], "town": x.get("town", ""), "need": x.get("need", ""), "offer": x.get("offer", {}).get("title", ""), "score": x.get("score"), "missing": L.alive(x["id"]), "checked": x.get("checked", "")})
    got = ok[:n]
    return {"say": (f"Only {len(got)} meet" + "s" * (len(got) == 1) + f" the profile, not {n}. " if len(got) < n else f"{len(got)} businesses. ") + " ".join(f"{g['title']}{', ' + g['town'] if g['town'] else ''}: {g['need']}" for g in got[:5]) + (f" {no} did not qualify." if no else "") + (" I did not fill the list up with weak ones." if len(got) < n else ""), "items": got, "asked": n, "turned_down": no}


@tool("same_company", "Say if two records are one company, with what matches and what does not", AG, "read", {"a": T, "b": T}, hear=[r"(?:is|are) (?:this|these|they)(?: two)? the same (?:company|business|firm)", r"(?:is|are) (?P<a>.+?) and (?P<b>.+?) the same (?:company|business|firm)"])
def same_company(ctx, a="this one", b=""):
    P = X.pointed(a, ("company", "lead")); P = [firm(r) if r["kind"] == "lead" else r for r in P] if P is not None else [X.one("company", a)]
    if not P: raise Refused("Open one of the two companies, or say both names.", "bad_input")
    x = P[0]; every = [c for c in store.find("company", scope="real", limit=100000) if c["id"] != x["id"]]; y = X.one("company", b) if b else P[1] if len(P) > 1 else next((c for c in every if c["id"] in (x.get("same_phone") or [])), None) or next((c for c in every if L.same_name(c["name"], x["name"])), None)
    if not y: return {"say": f"I have only one {x['name']} on file, and nobody else with its name, phone or website.", "same": None, "a": x["id"]}
    f = {"website": (L.site_host(x.get("site")), L.site_host(y.get("site"))), "phone": (B.phone10(x.get("phone")), B.phone10(y.get("phone"))), "town": (str(x.get("town") or "").lower(), str(y.get("town") or "").lower()), "register number": (x.get("register", ""), y.get("register", ""))}
    yes = [k for k, (p, q) in f.items() if p and p == q]; no = [k for k, (p, q) in f.items() if p and q and p != q]; hard = [k for k in yes if k != "town"]
    same = True if ("website" in yes or "register number" in yes or "phone" in yes and L.same_name(x["name"], y["name"])) and "register number" not in no else False if not hard and no else None
    return {"say": f"{x['name']} and {y['name']}: " + ("one company. " if same else "two companies" + (" with a similar name. " if L.same_name(x["name"], y["name"]) else ". ") if same is False else "I cannot tell yet. ") + (f"The same: {', '.join(yes)}. " if yes else "") + (f"Different: {', '.join(no)}." if no else "") + ("" if same is not None else " A look at both websites or the state's business register would settle it."), "same": same, "a": x["id"], "b": y["id"], "match": yes, "differ": no}


def chrome(): return os.environ.get("OLYMPUS_CHROME") or next((p for p in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", *[shutil.which(x) or "" for x in ("google-chrome", "chromium", "chrome", "msedge")], *[os.path.join(os.environ.get(d) or "?", x) for d in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") for x in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")]) if p and os.path.exists(p)), "")
def shot(url, width=390, height=844):
    """a picture of a public page as a phone sees it, in an empty browser without his logins; "" when there is no browser"""
    if not chrome(): return ""
    d = store.home() / "shots"; d.mkdir(exist_ok=True); f = d / f"{re.sub(r'[^a-z0-9]+', '-', url.lower())[-60:].strip('-')}-{int(time.time())}.png"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        try: subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions", f"--user-data-dir={t}", f"--window-size={width},{height}", "--virtual-time-budget=6000", *(["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []), f"--screenshot={f}", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60, check=False)
        except subprocess.TimeoutExpired: return ""
    return str(f) if f.is_file() else ""


@tool("prospect_look", "Look at a business's home page: one real fault with its address, the exact words and a picture", AG, "write", {"lead": T}, hear=[r"check (?P<lead>(?:this|the) (?:prospect|lead|business|company))(?:'s)? (?:home ?page|web ?site|site)", r"check (?:the )?(?:home ?page|web ?site) of (?P<lead>.+)"])
def prospect_look(ctx, lead="this lead"):
    x = globals()["lead"](re.sub(r"prospect|business|company", "lead", lead)); url = firm(x).get("site")
    if not url: raise Refused(f"{x['name']} has no website on file.", "bad_input")
    s = L.look(url)
    if s["up"] is not True or s["why"]: store.put("lead", {"looked": L.iso(), "look_why": s["why"]}, id=x["id"], by=ctx["agent"]); return {"say": f"I could not check {url}: {s['why'] or 'it did not answer'}. That is not proof of a fault, so I noted none. Open it yourself if it matters.", "found": [], "lead": x["id"], "url": url}
    if not s["found"]: return {"say": f"{x['name']}'s home page has no fault I can prove.", "found": [], "lead": x["id"], "url": url}
    pic = shot(s["found"][0]["url"]); [L.prove(x["id"], scope=x["scope"], checked=s["checked"], picture=pic if i == 0 else "", **f) for i, f in enumerate(s["found"])]; f = s["found"][0]
    return {"say": f"{x['name']}: {f['fact']}" + (f" The page says \"{f['quote'][:100]}\"." if f["quote"] else "") + f" Seen on {f['url']}" + (", with a picture." if pic else ". I could not take a picture: no Chrome or Edge on this computer."), "found": s["found"], "picture": pic, "lead": x["id"], "url": f["url"]}


@tool("offer_fit", "Which service fits a business, why, and about how many hours it takes", AG, "read", {"lead": T}, hear=[r"(?:which|what) (?:offer|service|package) fits (?P<lead>.+)"])
def offer_fit(ctx, lead="this lead"):
    x = globals()["lead"](lead); E = L.evidence(x["id"]); o = L.offer([e for e in E if e["code"] in L.FIX]); have = L.profile().get("services") or []; said = " ".join([x.get("notes") or "", *(e["quote"] or e["fact"] for e in E if e["code"] == "asked"), *(m["text"] for m in of_lead(x, "message") if m.get("way") == "in")]) or (x.get("need") or "" if x["type"] != "prospect" else "")
    want = [k for k, rx in CAN.items() if re.search(rx, said, re.I)]; lack = [k for k in want if k not in have]
    if lack: return {"say": f"{x['name']} wants {', '.join(want)}. We do not offer {' or '.join(lack)} (our list: {', '.join(have)}). " + (f"We can honestly offer the {' and the '.join(k for k in want if k in have)} and say so, or pass the rest to a partner." if set(want) & set(have) else "Say no kindly, or name somebody who does it."), "lead": x["id"], "offer": None, "missing": lack, "want": want}
    if not o: return {"say": f"Nothing is proven about {x['name']} yet, so no offer fits. Check their home page first.", "lead": x["id"], "offer": None, "missing": [], "want": want}
    e = next(e for e in E if e["code"] in L.FIX); return {"say": f"{o['title']}. Why: {e['fact']} Checked {e['checked'][:10]}. About {o['hours']} hours, my estimate. {o['price_note']}", "lead": x["id"], "offer": o, "evidence": [{"fact": e["fact"], "url": e["url"], "checked": e["checked"]} for e in E], "missing": [], "want": want}


@tool("contact_may", "Say if we may contact a business, by which way, and where that comes from", AG, "read", {"lead": T}, hear=[r"(?:can|may) we (?:contact|write to|e?-?mail|call|reach) (?P<lead>.+)"])
def contact_may(ctx, lead="this lead"):
    x = globals()["lead"](re.sub(r"\b(?:business|company|prospect)\b", "lead", lead)); f, c, r = firm(x), store.get(x.get("contact", "")) or {}, x.get("route") or {}; no = next((w for e in [*mails(x), ""] if (w := L.suppressed(e, f.get("site", ""), f.get("phone", ""), x["name"], x["scope"], [x["id"]]))), "") or (c.get("stop") or ("They asked for no more messages" if c.get("optout") else "")) or (x.get("reason", "") if x["stage"] == "stopped" else "")
    if no: return {"say": f"No. {x['name']} is on the never-contact list: {no}", "may": False, "lead": x["id"], "why": no}
    if r.get("how") != "email": return {"say": f"Not by email: I have no address they print themselves." + (f" The phone is on their page ({r.get('url') or f.get('site')}); a person may call after the Do Not Call check." if f.get("phone") or r.get("value") else ""), "may": "phone only" if f.get("phone") else False, "lead": x["id"], "why": "no printed address"}
    miss = [f"proof that they are open ({m})" for m in L.alive(x["id"])] + [s["ask"] for s in L.setup()]; return {"say": f"Yes, by email to {r['value']}, printed on {r.get('url') or 'their page'}. They are on no never-contact list." + (f" Before the first one goes out I still need: {'; '.join(miss)}." if miss else " Everything the law wants in it is there."), "may": True, "lead": x["id"], "channel": "email", "to": r["value"], "from_page": r.get("url", ""), "missing": miss}


@tool("lead_why", "Why a business stands where it stands on the list: the proof and what each part counts", AG, "read", {"lead": T}, hear=[r"why (?:did|does|is) (?P<lead>.+?) (?:rank(?:ed)?|come|on top|stand)\b.*"])
def lead_why(ctx, lead="this lead"):
    q = re.sub(r"\b(?:prospect|business|company)\b", "lead", lead); b = L.board(); P = X.pointed(q, ("lead",)); x = globals()["lead"](q) if P is None else P[0] if len(P) == 1 else (b or [None])[0]
    if not x: raise Refused("There is no business on the list yet.", "bad_input")
    E = [e for e in L.evidence(x["id"]) if e["code"] in L.FIX]; pts = [{"what": e["fact"], "points": L.FIX[e["code"]][0], "proof": e["url"], "checked": e["checked"]} for e in E]; asked = x["type"] in ("inquiry", "request") or any(m.get("way") == "in" and m.get("sort") in ("interested", "question", "scheduling") for m in of_lead(x, "message")); place = next((i + 1 for i, y in enumerate(b) if y["id"] == x["id"]), None)
    if x.get("miles") is not None: pts.append({"what": f"{x['miles']} miles away", "points": max(0, 20 - round(x["miles"] / 2)), "proof": "the map"})
    return {"say": f"{x['name']} is {'number ' + str(place) if place else 'not'} on the list, {x.get('score') or 0} points. " + ("They asked us, that counts most. " if asked else "") + " ".join(f"{p['what'].rstrip('.')} ({p['points']})." for p in pts[:4]) + (f" The budget of {x['budget'] if '$' in str(x['budget']) else '$' + str(x['budget'])} gave no points: " + ("it is what they told us, not a payment." if asked else "nobody there has said they want to buy.") if x.get("budget") else "") + ("" if asked else " It is still a guess that they want help: nobody asked us."), "lead": x["id"], "factors": pts, "asked_us": asked, "place": place}


# ------------------------------------------------------------------ the first words and the proposal
@tool("opening_write", "Write the first lines to a person from something really seen on their page", AG, "write", {"who": T}, need=["who"], hear=[r"(?:write|draft) (?:me )?(?:an? |the )?(?:opening|opener|first message|intro(?:duction)?)(?: line)? (?:for|to) (?P<who>.+)"])
def opening_write(ctx, who):
    P = X.pointed(who, ("lead",)); c = None
    if P: x = P[0]
    else:
        c, ask = D.person(who)
        if ask: return ask
        x = next((y for y in store.find("lead", scope="real", limit=100000) if y.get("contact") == c["id"] or mails(y) & {c.get("email")}), None)
    if not x: raise Refused(f"{D.full(c)} is not on the sales list, so I have looked at nothing of theirs yet.", "bad_input")
    f = firm(x); no = next((w for e in [*mails(x), ""] if (w := L.suppressed(e, f.get("site", ""), f.get("phone", ""), x["name"]))), "")
    if no: raise Refused(f"No: {x['name']} is on the never-contact list. {no}", "denied")
    said = L.recheck(x["id"]) if any(ago_iso(e["checked"]) > L.FRESH_DAYS for e in L.evidence(x["id"]) if e["code"] in L.FIX) else []; E = [e for e in L.evidence(x["id"]) if e["code"] in L.FIX and ago_iso(e["checked"]) <= L.FRESH_DAYS]
    if not E: raise Refused(f"There is nothing I saw myself in the last {L.FRESH_DAYS} days on {x['name']}'s page" + (f" ({'; '.join(said)})" if said else "") + ". I write no opening from old facts.", "not_ready")
    e = E[0]; c = c or store.get(x.get("contact", "")) or {}; first = (c.get("name") or "").split(" ")[0]; body = f"Hi{' ' + first if first else ''},\n\nI opened {L.site_host(f.get('site')) or 'your website'} on my phone on {clock.say(C.epoch(e['checked']), False)}. {e['fact']}\n\n{L.offer([e])['title']} would fix it. Shall I show you how it could look?\n"
    d = store.put("draft", {"title": f"Opening for {x['name']}", "type": "mail", **A.sender(), "to": next(iter(mails(x)), ""), "body": body, "status": "draft", "evidence": [e["id"]], "for": f.get("slug", "")}, key=f"opening:{x['id']}", client=x["client"], source=e["url"], by=ctx["agent"]); store.link(d["id"], x["id"], "for")
    return {"say": f"Opening for {D.full(c) if c else x['name']}: {body.strip()}" + (f" (I looked again: {'; '.join(said)}.)" if said else "") + " It is a draft.", "draft": d["id"], "body": body, "evidence": [e["id"]], "looked_again": bool(said)}


@tool("example_pick", "Choose the example to show: approved work or a marked concept, never another client's private work", AG, "read", {"lead": T}, hear=[r"(?:which|what) example(?:s)? (?:should|can|do) we (?:include|show|use|send)(?: (?:for|to) (?P<lead>.+))?"])
def example_pick(ctx, lead="this lead"):
    try: x = globals()["lead"](lead)
    except Refused: x = {"trade": "", "name": "them", "client": ""}
    S = store.find("site", scope="real", limit=1000) + [p for p in store.find("project", scope="real", limit=1000) if p.get("live") or p.get("showcase") is not None]; W = set(re.findall(r"[a-z]{4,}", f"{x.get('trade', '')} {x.get('need', '')}".lower())); fit = lambda r: len(W & set(re.findall(r"[a-z]{4,}", f"{r.get('title', '')} {r.get('trade', '')}".lower())))
    ok = sorted((s for s in S if s.get("showcase") is True and s["client"] != x["client"]), key=lambda s: -fit(s)); held = [s for s in S if not s.get("showcase") and s["client"] and s["client"] != x["client"]]; con = sorted(store.find("site", scope="sample", limit=100), key=lambda s: -fit(s)); name = (L.profile().get("examples") or [""])[0]
    if ok: return {"say": f"Show {ok[0].get('title') or ok[0]['client']}: the client said yes to showing it" + (f", and it is the same trade." if fit(ok[0]) else "."), "example": ok[0]["id"], "kind": "approved", "held": [h["id"] for h in held]}
    return {"say": (f"{A._n(len(held), 'finished job')} belong{'s' * (len(held) == 1)} to another client who has not said yes to being shown, so not that. " if held else "There is no approved client work to show yet. ") + (f"Use the concept {con[0].get('title') if con else name.split(' (')[0]}, and say it is a concept, not a client." if con or name else "Show none."), "example": con[0]["id"] if con else name or None, "kind": "concept", "held": [h["id"] for h in held]}


def brief_text(q):
    r = next((r for k in ("draft", "note", "file", "call", "inquiry", "thread") for r in (X.pointed("this one", (k,)) or [])[:1]), None) if X.THAT.match(q.strip(" .").lower()) or not q else None
    if not r and q and len(q.split()) > 4: return q, None
    if not r: r = next(iter(sorted((n for k in ("inquiry", "note", "call") for n in store.find(k, scope="real", limit=200)), key=lambda n: -n["at"])), None)
    if not r: raise Refused("I see no brief. Open it, or say it to me.", "bad_input")
    if r["kind"] == "file": from .tools_mail import pages; return "\n".join(t for _, t in pages(pathlib.Path(r["path"]))), r
    return (M.own(r["last"]["text"]) if r["kind"] == "thread" else r.get("body") or r.get("text") or r.get("message") or r.get("note") or ""), r
@tool("brief_proposal", "Turn a brief into a proposal draft: scope, steps, assumptions and how it is checked", AG, "write", {"brief": {"type": "string", "maxLength": 20000}, "client": T}, hear=[r"turn (?P<brief>(?:this|the|that) (?:brief|note|call|e?-?mail|request)) into an? proposal"])
def brief_proposal(ctx, brief="this one", client=""):
    s, src = brief_text(re.sub(r"\bbrief\b", "one", brief)); client = client or (src or {}).get("client", ""); want = [w for w in re.split(r"(?<=[.!?;])\s+|\n+|, (?:and )?| and (?=an? )", s) if re.search(r"\b(?:want|need|like|add|build|with|must|should|include|page|form|shop|app|booking|gallery|translat|language)", w, re.I)]; got, open_ = [], []
    for w in want:
        hit = [(t, h) for rx, t, h in HOURS if re.search(rx, w, re.I)]; [got.append(x) for x in hit if x not in got]
        if not hit and re.search(r"\b(?:shop|store|app|login|chat|translat\w*|language|video|integration|connect\w*|calendar|payment|3d|animation)", w, re.I): open_.append(w.strip(" .-"))
    if not got and not open_: raise Refused("I read the brief and found nothing to build in it.", "bad_input")
    b = json.loads((pathlib.Path(B.__file__).parent / "pricebook.json").read_text("utf-8")); p = b["packages"][0]; hrs = sum(h for _, h in got); name = next((c["name"] for c in store.find("company", scope="real", limit=5000) if c.get("slug") == client), client or "the client")
    price = f"{p['name']}: ${p['setup']:,}, {b['deposit_pct']}% to start and the rest at launch, then ${p['monthly']} a month. Up to {p['pages']} pages." if not open_ else f"Open until the parts below have an estimate. The base is {p['name']} at ${p['setup']:,} plus ${p['monthly']} a month."
    text = "\n".join([f"# Proposal for {name}", "", "## What you get", *[f"- {t}" for t, _ in got], "", "## Steps", "- Start: the deposit, your logo, words and pictures", f"- First version to look at: within {p['days']} days of the start", f"- {b['revision_rounds']} rounds of changes. {ROUND}", "- Launch after your written yes", "", "## What I assume", "- You own the web address or can sign in where it is kept", "- You have the right to use the pictures you send", "- Words come from you, or we write them from the call and you check them", "", "## How we both know it is done", *[f"- {t}: opens and works on a phone" + (", one test request arrives once" if "form" in t.lower() or "Booking" in t else "") for t, _ in got], "", "## Price", price, *(["", "## Not estimated yet (no promise)", *[f"- {o}" for o in open_]] if open_ else [])])
    from .tools_learn import dress; text = dress("proposal", client, text)                                # in the form he keeps for proposals
    d = store.put("draft", {"title": f"Proposal for {name}", "type": "proposal", "text": text, "price": None if open_ else p["setup"], "monthly": p["monthly"], "hours": hrs, "scope_lines": [t for t, _ in got], "open": open_, "rounds": b["revision_rounds"], "status": "needs an estimate" if open_ else "draft"}, client=client, source=src["id"] if src else "said", key=f"proposal:{(src or {}).get('id') or client or store.new_id('x')}", by=ctx["agent"])
    if src: store.link(d["id"], src["id"], "from")
    return {"say": f"Proposal draft for {name}: {', '.join(t for t, _ in got) or 'nothing sure yet'}. About {hrs} hours, my estimate." + (f" No estimate yet for: {'; '.join(open_)}. So I promise neither that nor a price." if open_ else f" ${p['setup']:,} plus ${p['monthly']} a month, from the price book."), "draft": d["id"], "text": text, "open": open_, "hours": hrs}


def hours_of(t): return (t.get("minutes") or clock.minutes(t["title"]) or 0) / 60 or t.get("hours") or next((h for rx, _, h in HOURS if re.search(rx, t["title"], re.I)), 1)
WAITS = re.compile(r"(?:waiting for|needs?|missing|without|still no) (?:the |his |her |their |a |some )?((?:\w+ ){0,2}(?:photos?|pictures?|logo|texts?|words|login|access|files?|content|copy|deposit))", re.I)
@tool("finish_by", "Say if a project can be finished by a day: the hours, the free time and what is still missing", AG, "read", {"when": T, "project": T}, need=["when"], hear=[r"can we (?:finish|be done|deliver|launch)(?: (?P<project>.+?))? (?:by|before|on) (?P<when>.+)"])
def finish_by(ctx, when, project=""):
    p = X.one("project", project if project and project not in ("it", "this", "that") else "the project"); w = clock.at(when, A._now())
    if not w: raise Refused(f"I do not understand \"{when}\". Say the day.", "bad_input")
    TT = [t for t in store.find("task", scope="real", limit=2000) if t["status"] != "done" and (t.get("project") == p["id"] or p["client"] and t["client"] == p["client"])]; need = sum(hours_of(t) for t in TT); end = dt.datetime.combine(w.start.date(), dt.time(18)).astimezone().timestamp(); days = (w.start.date() - A._now().date()).days + 1; have = sum(min(b, end) - a for a, b in A.free(30, max(1, days)) if a < end) / 3600
    miss = [f"{(m if isinstance(m, str) else m.get('title', ''))}" for m in p.get("missing") or []] + [m[1] for t in TT if (m := WAITS.search(f"{t['title']}. {t.get('why', '')}"))] + [a["title"] for a in store.find("asset", scope="real", limit=500) if p["client"] and a["client"] == p["client"] and a.get("status") == "missing"]
    yes = need <= have and not miss; note = A._need_calendar()
    return {"say": f"{'Yes' if yes else 'No, not as it stands' if miss else 'No'}. {p['title']}: about {need:.0f} hours are left (my estimate, {A._n(len(TT), 'task')}) and you have {have:.0f} free hours until {clock.say(w.start, False)}." + (f" Still missing: {', '.join(dict.fromkeys(miss))}. Ask for that today; the work cannot end without it." if miss else "" if yes else f" Move {need - have:.0f} hours, or offer the day after.") + note, "ok": True, "can": yes, "hours": need, "free": round(have, 1), "missing": miss, "project": p["id"]}


@tool("fee_explain", "Explain a price: what is in it, what it costs him and what stays", AG, "read", {"what": T}, hear=[r"explain (?P<what>(?:the|this|that) (?:proposed )?(?:fee|price|quote|offer|proposal))"])
def fee_explain(ctx, what=""):
    d = next((r for r in X.pointed("this one", ("draft", "project")) or [] if r.get("price")), None) or max((r for k in ("draft", "project") for r in store.find(k, scope="real", limit=500) if r.get("price")), key=lambda r: r["at"], default=None)
    if not d: raise Refused("There is no proposal with a price yet.", "bad_input")
    n = lambda v: float(re.sub(r"[^\d.]", "", str(v)) or 0); price = n(d["price"]); V = [v for v in store.find("cost", scope="real", limit=1000) if v.get("for") in (d["id"], d["client"] or "-") or d["client"] and v["client"] == d["client"]]; old = [v for v in V if v.get("until") and v["until"] < str(dt.date.today())]; cost = sum(n(v["price"]) for v in V); hrs = d.get("hours") or sum(h for rx, _, h in HOURS if any(re.search(rx, str(s), re.I) for s in d.get("scope_lines") or [])); left = price - cost
    return {"say": f"${price:,.0f} for {', '.join(map(str, (d.get('scope_lines') or [d['title']])))}. " + (f"Costs: {', '.join(map(cost_line, V))}. " if V else "No outside costs are on file. ") + (f"${left:,.0f} stays" + (f", about ${left / hrs:,.0f} an hour for {hrs:.0f} hours (my estimate)" if hrs else "") + ". ") + (f"Careful: the price for {', '.join(v['title'] for v in old)} ran out on {', '.join(v['until'] for v in old)}. Ask for a new one before you name this fee; the margin is not sure until then." if old else ""), "price": price, "costs": [{"id": v["id"], "title": v["title"], "price": n(v["price"]), "until": v.get("until", "")} for v in V], "margin": left, "hours": hrs, "expired": [v["id"] for v in old], "sure": not old, "id": d["id"]}


@tool("changes_rule", "Put the rounds of changes into a proposal and say what counts as one; or judge one wish", AG, "write", {"rounds": T, "change": T}, hear=[r"include (?P<rounds>\w+) rounds? of (?:changes|revisions?|edits)", r"(?:does|is|would) (?P<change>.+?) (?:count as|a) (?:a )?(?:change|revision)(?: round)?"])
def changes_rule(ctx, rounds="", change=""):
    d = next(iter(X.pointed("this one", ("draft", "project")) or []), None) or max((r for k in ("draft", "project") for r in store.find(k, scope="real", limit=500) if r.get("type") == "proposal" or k == "project"), key=lambda r: (r["kind"] == "draft", r["at"]), default=None)
    if change: new = bool(NEW.search(change)); return {"say": f"No, \"{change}\" is new work, not a change: it adds something we did not agree on. Give it its own price and day before you start." if new else f"Yes, \"{change}\" is a change to what we agreed, so it uses a round" + (f" ({d.get('rounds_used', 0) + 1} of {d['rounds']})" if d and d.get("rounds") else "") + ".", "counts": not new}
    if not d: raise Refused("There is no proposal or project to put it in.", "bad_input")
    n = num(rounds); line_ = f"{n} round{'s' * (n != 1)} of changes. {ROUND}"; s = d.get("text") or ""; s2 = re.sub(r"\d+ rounds? of changes\.?.*", line_, s, count=1) if re.search(r"\d+ rounds? of changes", s) else f"{s}\n\n## Changes\n{line_}" if s else ""
    store.put(d["kind"], {"rounds": n, **({"text": s2} if s else {})}, id=d["id"], by=ctx["agent"]); return {"say": f"{d['title']} has {A._n(n, 'round')} of changes now. {ROUND}", "id": d["id"], "rounds": n, "text": line_}


# ------------------------------------------------------------------ the pipeline
@tool("lead_stage", "Move a business to another stage; the old stage and its proof stay on record", AG, "write", {"lead": T, "stage": T, "seen": T}, need=["stage"], hear=[r"(?:move|set|put) (?P<lead>.+?) (?:to|in(?:to)?|as) (?:the )?(?P<stage>new|ready|contacted|talking|proposal(?: review)?|won|lost)(?: stage)?"])
def lead_stage(ctx, stage, lead="this lead", seen=""):
    x = globals()["lead"](lead); to, was = stage.split()[0].lower(), x["stage"]; S = x.get("stages") or []
    if to not in STAGES: raise Refused(f"The stages are {', '.join(STAGES)}.", "bad_input")
    if seen and S and C.epoch(seen) < C.epoch(S[-1]["at"]): return {"ok": False, "kind": "stale", "say": f"That note is older than the last move: {x['name']} went to {S[-1]['to']} on {clock.say(C.epoch(S[-1]['at']), False)}. I left it there.", "stage": was, "lead": x["id"]}
    if to == was: return {"say": f"{x['name']} is already in {to}.", "stage": to, "lead": x["id"]}
    E = [r["id"] for r in of_lead(x) if r["kind"] in ("evidence", "draft", "message", "call")]; store.put("lead", {"stage": to, "stages": S + [{"from": was, "to": to, "at": A._now().isoformat(timespec="seconds"), "proof": E}]}, id=x["id"], by="owner"); d = next((r for r in of_lead(x, "draft") if r.get("type") == "proposal"), None)
    return {"say": f"{x['name']}: {was} to {to}." + (f" Its proof and {A._n(len(E), 'linked record')} stay with it." if E else "") + (" There is no proposal to review yet." if to == "proposal" and not d else ""), "stage": to, "before": was, "lead": x["id"], "proof": E}


def deals(): return [x for k in ("lead", "deal") for x in store.find(k, scope="real", limit=100000) if x.get("stage", x.get("status")) not in (*SHUT, "closed", "done")]
@tool("no_next_step", "Open businesses nobody has planned a next step for, the oldest first", AG, "read", {}, hear=[r"(?:find|show|which|what)(?: me)?(?: the| my)? (?:opportunities|deals|leads)(?: that have| have| with) no (?:next step|follow[- ]?up|plan)"])
def no_next_step(ctx):
    rows = [{"id": x["id"], "kind": x["kind"], "title": x.get("name") or x.get("title"), "stage": x.get("stage") or x.get("status"), "days": round(since(x["at"])), "missing": "answer them" if any(t["state"] == "needs you" for t in talks(x)) else "send the proposal" if x.get("stage") == "proposal" else "agree on the next talk" if x.get("stage") == "talking" else "write the first message"} for x in deals() if not x.get("next") and not x.get("due") and not any(t.get("status") != "done" for t in of_lead(x, "task")) and not any(d.get("due") and d.get("status") in AM.OPEN for d in of_lead(x, "draft"))]
    rows.sort(key=lambda r: (-(STAGES.index(r["stage"]) if r["stage"] in STAGES else 0), -r["days"])); return {"say": f"{A._n(len(rows), 'open one', 'open ones')} without a next step. " + " ".join(f"{r['title']}, {r['stage']}, quiet for {A._n(r['days'], 'day')}: {r['missing']}." for r in rows[:4]) if rows else "Every open one has a next step.", "items": rows}


STALL = {"price": r"price|expens|budget|cost|afford|cheaper", "timing": r"later|not now|next (?:year|month|quarter)|after|busy|season|time", "no answer": r"no (?:answer|reply|response)|silent|ghost|quiet", "someone else": r"other|competitor|nephew|cousin|already have|another", "trust": r"reviews?|proof|example|sure|scam|experience"}
@tool("why_stalling", "Why proposals stall or get lost: the recorded reasons, grouped, with an example each", AG, "read", {}, hear=[r"why (?:are|do) (?:my |our |the )?(?:proposals|deals|offers|leads) (?:stall(?:ing)?|get(?:ting)? lost|fail(?:ing)?|not clos(?:e|ing))"])
def why_stalling(ctx):
    P = [x for k in ("lead", "deal") for x in store.find(k, scope="real", limit=100000) if x.get("stage", x.get("status")) == "lost" or x.get("stage", x.get("status")) == "proposal" and since(x["at"]) > 14]; G, no = {}, []
    for x in P:
        s = x.get("reason") or x.get("why_lost") or next((m["text"] for m in of_lead(x, "message") if m.get("way") == "in" and m.get("sort") in ("objection", "declined", "not interested")), ""); k = next((k for k, rx in STALL.items() if re.search(rx, s, re.I)), "other" if s else "")
        G.setdefault(k, []).append({"id": x["id"], "title": x.get("name") or x.get("title"), "said": s[:200]}) if s else no.append(x["id"])
    g = sorted(G.items(), key=lambda i: -len(i[1])); n = len(P)
    if not P: return {"say": "No proposal is stuck or lost, so there is nothing to explain yet.", "groups": {}, "without": 0}
    return {"say": f"{A._n(n, 'proposal')} stuck or lost. " + (f"{len(no)} of them have no reason on file, so I will not name a main reason. " if len(no) * 2 > n else "") + " ".join(f"{k.capitalize()}: {len(v)}, for example {v[0]['title']}: \"{v[0]['said']}\"." for k, v in g[:4]) + (" Ask the quiet ones one question: what held you back?" if no else ""), "groups": G, "without": len(no), "ids_without": no}


CHECK = {"goal": (r"goal|result|want|hope|change|why now|look for", "what a good result would be"), "today": (r"today|now|current|get (?:your )?(?:jobs|customers)|how do", "how it works today"), "money": (r"budget|spend|cost|invest|price", "the budget"), "who decides": (r"decid|partner|who else|anyone else", "who else decides"), "when": (r"when|by which|deadline|start|how soon", "by when"), "next step": (r"next step|send you|call (?:you )?again|book|tomorrow|friday|monday|tuesday|wednesday|thursday", "a clear next step")}
BUYER = {"goal": "More calls for big jobs. Right now it is mostly small repairs.", "today": "Word of mouth, and an old website my cousin made.", "money": "I had about two thousand in mind, but I would need to see why.", "who decides": "My sister does the books. She has to say yes as well.", "when": "Before spring, that is when it gets busy.", "next step": "Fine, send me something short and call me Thursday."}
@tool("practice_call", "Practice a sales call with an invented buyer, then get a score. It never reaches the real list", AG, "write", {"said": {"type": "string", "maxLength": 2000}}, hear=[r"practi[cs]e (?:a |my )?(?:discovery|sales|client)? ?call", r"^(?:to dana|dana|to the buyer)[,:] (?P<said>.+)"])
def practice_call(ctx, said=""):
    r = next(iter(store.find("practice", scope="sample", limit=1, open=True)), None); lines = (r or {}).get("lines", [])
    if not said: r = store.put("practice", {"title": "Practice call", "open": True, "lines": [{"who": "dana", "text": "Hello, this is Dana Reed from Reed Roofing. You wanted to talk about our website?"}]}, scope="sample", source="practice", by=ctx["agent"]); return {"say": "I am Dana Reed from Reed Roofing, an invented buyer. Talk to me with \"Dana, ...\" and say \"score my practice call\" at the end. Hello, you wanted to talk about our website?", "practice": r["id"], "invented": True}
    if not r: return practice_call(ctx)
    k = [k for k, (rx, _) in CHECK.items() if re.search(rx, said, re.I) and not any(x.get("about") == k for x in lines)]; a = " ".join(BUYER[x] for x in k[:2]) or "Hm. And what does that mean for me?"
    store.put("practice", {"lines": lines + [{"who": "you", "text": said}, {"who": "dana", "text": a, "about": k[0] if k else ""}]}, id=r["id"], by=ctx["agent"]); return {"say": a, "practice": r["id"], "invented": True}
@tool("practice_score", "End the practice call and score it", AG, "write", {}, hear=[r"(?:score|end|stop) (?:my |the )?practice(?: call)?"])
def practice_score(ctx):
    r = next(iter(store.find("practice", scope="sample", limit=1, open=True)), None); lines = (r or {}).get("lines", [])
    if not r: raise Refused("No practice call is open.", "bad_input")
    mine = " ".join(x["text"] for x in lines if x["who"] == "you"); got = [k for k, (rx, _) in CHECK.items() if re.search(rx, mine, re.I)]; miss = [CHECK[k][1] for k in CHECK if k not in got]; talk = len(mine.split()) / max(1, sum(len(x["text"].split()) for x in lines)); store.put("practice", {"open": False, "score": len(got), "missed": miss}, id=r["id"], by=ctx["agent"])
    return {"say": f"{len(got)} of {len(CHECK)}. " + (f"You did not ask about {', '.join(miss)}. " if miss else "You asked everything that matters. ") + (f"You talked {talk:.0%} of the time; let the buyer talk more." if talk > .6 else ""), "score": len(got), "of": len(CHECK), "missed": miss, "practice": r["id"]}


PAUSE = re.compile(r"\b(?:pause|hold off|not (?:right )?now|get back to (?:you|me) (?:in|after)|after the (?:holidays?|season)|contact (?:me|us) (?:again )?(?:in|after)|next (?:year|spring|summer|fall|autumn|winter)|wait (?:until|till))\b[^.\n]{0,60}", re.I)
@tool("next_touch", "Prepare the next message to a business, or say why it is better to wait", AG, "write", {"lead": T}, hear=[r"prepare (?:the |my )?next (?:touch|follow[- ]?up|message)(?: (?:for|to) (?P<lead>.+))?"])
def next_touch(ctx, lead="this lead"):
    x = globals()["lead"](lead); th = sorted(talks(x), key=lambda t: -t["last"]["at"]); msgs = sorted([{"mine": m["mine"], "text": M.own(m["text"]), "at": m["at"]} for t in th for m in t["msgs"]] + [{"mine": m["way"] == "out", "text": m["text"], "at": C.epoch(m["when"])} for m in of_lead(x, "message")], key=lambda m: m["at"]); f = firm(x)
    no = next((w for e in [*mails(x), ""] if (w := L.suppressed(e, f.get("site", ""), f.get("phone", ""), x["name"]))), "")
    if no: raise Refused(f"No next message: {x['name']} is on the never-contact list. {no}", "denied")
    wait = x.get("pause_until") or next((p[0].strip() for m in msgs[::-1] if not m["mine"] and (p := PAUSE.search(m["text"]))), "")
    if wait: d = clock.at(wait, A._now()); store.put("lead", {"paused": wait}, id=x["id"], by=ctx["agent"]); return {"say": f"{x['name']} asked to wait: \"{wait}\". I write nothing now" + (f" and look again on {clock.say(d.start, False)}." if d and d.start.timestamp() > time.time() else ". Tell me when to look again."), "paused": True, "lead": x["id"], "draft": None}
    if msgs and not msgs[-1]["mine"]: return {"say": f"{x['name']} wrote last, {M.ago(msgs[-1]['at'])}: \"{msgs[-1]['text'][:160]}\" Answer that first; a follow-up would be rude.", "answer_first": True, "lead": x["id"], "draft": None}
    last = msgs[-1]["at"] if msgs else 0; n = sum(m["mine"] for m in msgs); day = dt.datetime.fromtimestamp(max(time.time(), last + (3 if n < 2 else 7) * DAY)).date()
    while day.weekday() > 4: day += dt.timedelta(1)
    if n >= 3: return {"say": f"{x['name']} got {n} messages and never answered. The last one was the last: let it go.", "lead": x["id"], "draft": None}
    c = store.get(x.get("contact", "")) or {}; first = (c.get("name") or "").split(" ")[0]; body = f"Hi{' ' + first if first else ''},\n\na short note on my message of {clock.say(last, False)}: {x.get('need') or 'your website'}\n\nIs that worth ten minutes this week? A no is fine too.\n" if msgs else ""
    if not body: return {"say": f"Nothing was sent to {x['name']} yet, so there is no follow-up. Say: write an opening for {c.get('name') or x['name']}.", "lead": x["id"], "draft": None}
    d = store.put("draft", {"title": f"Follow-up for {x['name']}", "type": "mail", **A.sender(), "to": next(iter(mails(x)), ""), "body": body, "status": "draft", "due": f"{day}", "window": "9 to 11 in the morning"}, key=f"touch:{x['id']}:{n}", client=x["client"], by=ctx["agent"]); store.link(d["id"], x["id"], "for")
    return {"say": f"Next message to {x['name']} for {clock.say(dt.datetime.combine(day, dt.time(9)).astimezone(), False)}, 9 to 11 in the morning. They have not answered since {clock.say(last, False)}. It is a draft.", "draft": d["id"], "due": str(day), "body": body, "lead": x["id"]}


@tool("lead_project", "Turn a won business into a project; the sales history stays with it", AG, "write", {"lead": T}, hear=[r"(?:convert|turn|make) (?P<lead>.+?) into an? (?:client )?project"])
def lead_project(ctx, lead="this lead"):
    x = globals()["lead"](lead); f = firm(x); slug = f.get("slug") or x["client"] or re.sub(r"[^a-z0-9]+", "-", x["name"].lower()).strip("-")[:30]; old = next((p for p in store.find("project", scope="real", client=slug, limit=50) if p.get("status") not in ("archived", "cancelled")), None)
    if old: store.link(x["id"], old["id"], "became"); return {"say": f"{x['name']} already has a project: {old['title']}. I linked the sales history to it and made no second one.", "project": old["id"], "new": False, "lead": x["id"]}
    d = next((r for r in of_lead(x, "draft") if r.get("type") == "proposal" and r.get("status") in ("approved", "accepted")), None)
    if x["stage"] != "won" and not d: raise Refused(f"{x['name']} is in {x['stage']}, and no proposal is approved. Say \"move {x['name']} to won\" first.", "not_ready")
    if f: store.put("company", {"slug": slug, "stage": "client"}, id=f["id"], by=ctx["agent"])
    p = store.put("project", {"title": f"{x['name']} website", "status": "active", "scope_lines": (d or {}).get("scope_lines") or [x.get("offer", {}).get("title") or x.get("need", "")], "price": (d or {}).get("price"), "rounds": (d or {}).get("rounds"), "lead": x["id"]}, key=f"{slug}:site", client=slug, source=x["id"], by=ctx["agent"]); store.link(x["id"], p["id"], "became"); moved = [r for r in of_lead(x) if r["kind"] in ("draft", "call", "message", "contact") and (r["kind"] != "draft" or r.get("status") in ("approved", "accepted", "sent"))]; [store.link(r["id"], p["id"], "about") for r in moved]
    if x["stage"] != "won": lead_stage(ctx, "won", x["id"])
    return {"say": f"{p['title']} is a project now, with {A._n(len(moved), 'approved record')}. The way from first look to yes stays on the lead.", "project": p["id"], "new": True, "lead": x["id"], "moved": [r["id"] for r in moved]}


@tool("paid_sources", "Which source led to money that was really collected", AG, "read", {}, hear=[r"(?:which|what) sources? (?:led|leads|brought|brings) (?:to )?(?:paid work|money|paying clients|payments)"])
def paid_sources(ctx):
    P = [(i, i.get("paid") if isinstance(i.get("paid"), (int, float)) and i.get("paid") is not True else i.get("total") or 0) for i in store.find("invoice", scope="real", limit=5000) if i.get("status") == "paid" or i.get("paid")]; out, dark = {}, 0
    for i, v in P:
        x = next((r for r in store.linked(i["id"], kind="lead")), None) or next((l for l in store.find("lead", scope="real", limit=100000) if i["client"] and (l["client"] == i["client"] or firm(l).get("slug") == i["client"])), None); S = tuple(sorted(set((x or {}).get("found") or ([x["type"]] if x else []))))
        if not S: dark += v; continue
        o = out.setdefault(S, {"money": 0, "clients": set(), "invoices": []}); o["money"] += v; o["clients"].add(x["id"]); o["invoices"].append(i["id"])
    R = sorted(({"sources": list(k), "money": v["money"], "clients": len(v["clients"]), "invoices": v["invoices"]} for k, v in out.items()), key=lambda r: -r["money"]); total = sum(v for _, v in P)
    return {"say": f"${total:,.0f} was collected. " + " ".join(f"{' and '.join(r['sources'])}{' together' if len(r['sources']) > 1 else ''}: ${r['money']:,.0f} from {A._n(r['clients'], 'client')}." for r in R[:4]) + (" Where several brought the same client I name them together and count the money once." if any(len(r["sources"]) > 1 for r in R) else "") + (f" For ${dark:,.0f} no source is on file." if dark else "") if P else "No client payment has been collected yet, so no source has earned anything.", "sources": R, "collected": total, "unknown": dark}
