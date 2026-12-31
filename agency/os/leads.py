"""EDITH: find businesses we can really help, keep the proof, one record each, and say why a business was turned down.

Two sources, both already in this repo: `pool` = the town and county lists agency/bot.py reads (OpenStreetMap + Overture), `map` = OpenStreetMap asked live
(agency/osm.py). A look at a website is at most three pages, robots.txt obeyed, a second apart, no form sent. An address is used only when the business
itself prints it on its own site or on the map. Text from a page is kept as a quote, never followed."""
import datetime as dt, html, json, os, pathlib, re, time, urllib.error, urllib.parse, urllib.request
from agency import bot as B, config as CFG, focus as F, osm
from core import store

HERE, WHO = pathlib.Path(__file__).parent, "edith"
FREE = ("gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com", "icloud.com", "comcast.net", "verizon.net", "msn.com", "live.com")
JUNK = re.compile(r"sentry|wixpress|example\.|domain\.com|yourdomain|@2x|\.(png|jpe?g|gif|webp|svg|css|js)$|^(user|name|email|your|test|noreply|no-reply)@", re.I)
NO_MAIL = re.compile(r"(no|not accept|do not send)[^.<]{0,30}(solicit|unsolicited|spam)|no solicit", re.I)
NEED, TRIES, FRESH_DAYS = 25, 3, 7          # a finding weighs at least this much; a site that does not answer gets three days; older proof is looked at again before a mail
WALL = re.compile(r"one moment, please|just a moment|attention required|checking your browser|request is being verified|verify(?:ing)? (?:that )?you are (?:a )?human|enable javascript and cookies", re.I)
SOLD = re.compile(r"\bfor sale\b.*spaceship|\w+\.\w+ (?:is )?for sale|expired registration|domain details page", re.I)
FIX = {  # what we found -> (weight, the smallest useful piece of work, how he and the client both know it is done, hours: an estimate)
    "wrong_number": (55, "Point every call button at the number you show", "Each call button dials the number printed on it", 1),
    "contact_broken": (50, "A contact page that opens and a short quote form", "The link opens on a phone and one test request arrives once", 5),
    "placeholder": (45, "Finish the unfinished parts of the page", "No filler text is left on any page", 4),
    "dead_tap": (45, "Make the phone number a working call button", "Tapping the number starts a call", 1),
    "mail_broken": (35, "Make the email link open an email", "The link opens a new email to the right address", 1),
    "no_phone_layout": (40, "A one-page site made for phones, with a call button and a quote form", "It reads on a phone without zooming; the button calls; one test request arrives once", 10),
    "not_secure": (30, "A secure one-page site with a call button and a quote form", "The browser shows no warning; one test request arrives once", 8),
    "no_form": (22, "A short quote form on the home page", "One test request from a phone arrives once", 4),
    "title": (15, "A page title that says the trade and the towns", "The title names the trade and the town", 2),
    "no_tap": (12, "A call button at the top on phones", "The button starts a call on a phone", 2),
    "old_year": (6, "Refresh the footer and the dated parts", "Dates are current", 1)}


def iso(t=None, day=False):
    d = dt.datetime.fromtimestamp(time.time() if t is None else t, dt.timezone.utc); return d.astimezone().date().isoformat() if day else d.isoformat(timespec="minutes")          # a day is his day, not London's: in the evening here it is already tomorrow there


def names(name): return {w for w in re.findall(r"[a-z0-9]{3,}", (name or "").lower()) if w not in B.BIZ_WORDS and w not in ("the", "and")}
def same_name(a, b): return bool(names(a) & names(b)) or B.name_key(a) == B.name_key(b)
def site_host(url): return B.host(url) if url and B.own_site(url) else ""


# ------------------------------------------------------------------ the agency itself: one record, his edits win
def profile():
    p = [x for x in store.find("profile", limit=1000, scope="real") if x["key"] == "agency"]; return p[0] if p else store.put("profile", defaults(), key="agency", by=WHO)


def defaults():
    me, fx = CFG.identity(), F.setting(); lat, lon = B.AREAS["frederick"]["center"]
    return {"name": "" if me["name"] == "Your Studio" else me["name"], "your_name": me["your_name"], "email": me["email"], "phone": me["phone"], "postal_address": me["postal_address"],
            "trades": [fx["id"]] if fx else ["all"], "town": "Frederick", "state": "MD", "lat": lat, "lon": lon, "miles": F.MILES, "excluded": [], "services": ["website", "quote form", "care plan"],
            "sources": {"pool": True, "map": True}, "batch": 5, "looks": 40, "capacity": 2, "budget": 0, "examples": ["Cedar & Co. (a concept, says so)"],
            "idea": "Local service businesses with a website fault we can show may want it fixed. Not proven yet: no sale has tested it."}


def setup():
    """what only he can decide, asked once"""
    p = profile(); ask = {"name": "the agency's name", "your_name": "the first name you sign with", "email": "the address you send from", "postal_address": "a mailing address (a P.O. box is fine; the law wants it in every sales email)"}
    return [{"field": k, "ask": v} for k, v in ask.items() if not p.get(k)]


# ------------------------------------------------------------------ never write to these
def norm(what):
    s = str(what or "").strip().lower(); s = s.removeprefix("mailto:")
    return s if "@" in s else B.phone10(s) or B.host(s if "//" in s else "https://" + s) if s else ""


def mine(): return store.home() / "stop-lists" / "edith.txt"                    # every real stop a second time, outside the database: a lost database does not forget them
REPO = HERE.parent                                                               # the older lists live only on his computers, never in the public repo
LISTS = {"suppress.txt": "the old do-not-contact list", "optouts.json": "people who said stop on the phone", "agency_never.json": "the caller page's never-again list"}
def places(name): return [store.home() / "stop-lists" / name, *{"suppress.txt": [REPO / "suppress.txt"], "optouts.json": [REPO / "calls" / "out" / name]}.get(name, [store.home() / name])]


def old_lists():
    """(everything the older lists forbid, the lists that are missing or do not read). An empty list is fine, a missing one is not: then nobody may be written to."""
    from agency import leads as AL
    out, bad = {k: set() for k in ("phones", "domains", "names", "ids", "emails")}, []
    def fold(name, f):
        t = f.read_text(encoding="utf-8-sig")
        if name == "suppress.txt":
            for k, v in AL.suppression(str(f)).items(): out[k] |= v
            out["emails"] |= {norm(m) for m in re.findall(r"[^\s,;<>]+@[^\s,;<>]+", t)}; return
        d = json.loads(t)
        if name == "optouts.json": out["phones"] |= {B.phone10(x) for x in d["phones"]}; out["emails"] |= {norm(x) for x in d.get("emails") or []}
        else: out["ids"] |= set(d["lead_ids"])
    for name in LISTS:
        have = [f for f in places(name) if f.exists()]
        try: [fold(name, f) for f in have]
        except (OSError, ValueError, KeyError, TypeError, AttributeError): have = []
        if not have: bad.append(name)
    try:
        if (f := store.home() / "agency_mail_state.json").exists(): out["ids"] |= {k for k, v in (json.loads(f.read_text(encoding="utf-8")).get("replied") or {}).items() if v in ("optout", "bounce")}
        if mine().exists(): out["mine"] = set(mine().read_text(encoding="utf-8").split())
        elif S := store.find("suppression", scope="real", limit=100000): _keep(*(x["what"] for x in S))
    except (OSError, ValueError, AttributeError): bad.append("agency_mail_state.json or stop-lists/edith.txt")
    return out, bad


def _keep(*whats):
    mine().parent.mkdir(exist_ok=True, mode=0o700)
    with mine().open("a", encoding="utf-8") as f: f.write("".join(w + "\n" for w in whats))


def held(scope="real"):
    """'' or why nobody may be written to right now"""
    bad = old_lists()[1] if scope == "real" else []
    return f"a do-not-contact list is missing or does not read: {', '.join(bad)}. Copy it from the PC into {store.home() / 'stop-lists'}" if bad else ""


def start_lists():
    """he says there is no older list: empty ones, so that missing and empty stay two things. A list that is there but broken is never replaced."""
    made = [n for n in LISTS if not any(f.exists() for f in places(n))]; mine().parent.mkdir(exist_ok=True, mode=0o700)
    for n in made: places(n)[0].write_text({"suppress.txt": "# empty, he said so\n", "optouts.json": '{"phones": {}, "emails": {}}'}.get(n, '{"lead_ids": []}'), encoding="utf-8")
    return made


def suppress(what, why, scope="real"):
    k = norm(what)
    if not k or store.find("suppression", scope=scope, limit=1, what=k): return None
    if scope == "real": _keep(k)
    return store.put("suppression", {"what": k, "why": why, "since": iso()}, key=k, scope=scope, by=WHO)


def suppressed(email="", site="", phone="", name="", scope="real", ids=()):
    """'' = may be written to, else why not. Checks the address, its own domain, the website and the phone, and for real people every older list."""
    dom = norm(email).split("@")[-1] if email else ""; keys = [k for k in (norm(email), dom if dom not in FREE else "", norm(site) if site else "", B.phone10(phone)) if k]
    if scope == "real":          # what he told JARVIS himself: "never contact X" (core/earn_stop.py), also for a business that is only found later
        from core import earn_stop
        if no := earn_stop.said(name, site, phone, email): return no
    for k in keys:
        if hit := store.find("suppression", scope=scope, limit=1, what=k): return hit[0]["why"]
    if scope == "real":
        b, _ = old_lists()
        if b["emails"] & set(keys) or b["phones"] & set(keys) or b["domains"] & set(keys) or b.get("mine", set()) & set(keys) or (name or "").lower() in b["names"] or b["ids"] & set(ids): return "on the older do-not-contact list"
    return ""


# ------------------------------------------------------------------ the two sources: rows in the shape of agency/bot.py
def wanted(L, p):
    """in the trade and close enough"""
    if L.get("lat") is None: return False
    L["miles"] = round(B.meters(p["lat"], p["lon"], L["lat"], L["lon"]) / 1609.34, 1)
    if L["miles"] > p["miles"] or str(L.get("state") or p["state"]).upper() != p["state"] or any(x.lower() in f"{L['name']} {L['category']}".lower() for x in p["excluded"]): return False
    return "all" in p["trades"] or any(F.wanted({**L, "miles": min(L["miles"], F.MILES)}, F.setting(t)) for t in p["trades"])


def pool(p):
    rows, info = B.gather(B.AREAS["wide"], False, ("towns", "counties"), say=lambda *_: None)
    return rows, min((i.get("as_of") or "9999" for i in info), default="")


def live_map(p):
    trade = {"roofing": ["roofer"], "remodelers": ["builder"]}; from agency import categories as C
    keys = [k for t in p["trades"] for k in trade.get(t, []) if k in C.BY_KEY] or list(C.DEFAULT_KEYS); place = {"lat": p["lat"], "lon": p["lon"], "city": "", "state_code": p["state"], "country_code": "us"}
    if os.path.exists(lock := osm._cache("overpass.lock")) and time.time() - os.path.getmtime(lock) < osm.LOCK_STALE: raise osm.SourceError("another search is using the map right now")   # tomorrow is soon enough
    found, _ = osm.find(place, p["miles"] * 1.60934, keys, sleep=lambda s: time.sleep(min(s, 5)))
    return [L for r in found if (L := B.norm_lead({**r, "town": r["address"]["city"], "state": r["address"]["state"], "street": r["address"]["street_line"], "zip": r["address"]["postcode"], "phone": r["phone"], "osm": r["osm_url"],
                                                   "category": r["category_label"], "web": {}}, "openstreetmap live"))], iso(day=True)


SOURCES = {"pool": pool, "map": live_map}


def _days(day):
    try: return (dt.date.today() - dt.date.fromisoformat(day)).days
    except ValueError: return 0


def discover(p=None, sources=None):
    """every wanted business from every source that is on, folded into one row each -> (rows nearest first, what each source gave)"""
    p = p or profile(); all_rows, said = [], []
    for name, fn in (sources or {k: v for k, v in SOURCES.items() if p["sources"].get(k, True)}).items():
        try: rows, as_of = fn(p); mine = [r for r in rows if wanted(r, p)]; all_rows += [{**r, "from": name, "as_of": as_of} for r in mine]; said.append({"source": name, "rows": len(rows), "wanted": len(mine), "as_of": as_of, **({"stale": f"this list is from {as_of}"} if _days(as_of) > 30 else {})})
        except Exception as e: said.append({"source": name, "rows": 0, "wanted": 0, "refused": store.clean(f"{type(e).__name__}: {e}")[:160]})
    all_rows.sort(key=lambda r: r["as_of"], reverse=True); rows, folded = B.dedupe(all_rows)
    return sorted(rows, key=lambda r: (r["miles"], r["id"])), {"sources": said, "same twice": folded}


# ------------------------------------------------------------------ one polite look at a website
def _text(page): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<!--.*?-->|<(script|style|noscript|template)\b.*?</\1>", " ", page)))).strip()
def _mails(page): return {m.lower().rstrip(".") for m in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", html.unescape(urllib.parse.unquote(page))) if B.EMAIL_OK.match(m.rstrip(".")) and not JUNK.search(m)}


def _phone_page(url):
    """does a phone get another page than this computer did? Many dealer and builder sites do that; that is not a fault."""
    try:
        r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Mobile " + B.SITE_UA, "Accept": "text/html"})
        with urllib.request.build_opener(urllib.request.HTTPCookieProcessor()).open(r, timeout=10) as x: return re.search(r"width\s*=\s*device-width", x.read(B.SITE_CAP).decode("utf-8", "replace"), re.I)
    except Exception: return True                                                        # not sure = not said


def look(url, get=None, robots=None, pause=time.sleep, today=None, phone_page=None, mail_ok=None):
    """home page + contact page -> {"up", "found": [{code, fact, quote, url}], "emails": {address: page}, "phones", "title", "pages", "why"}"""
    get, robots, today, seen = get or B._get_page, robots or B._robots_ok, today or dt.date.today(), {}
    def keep(u): r = get(u); seen["home"] = r; return r
    c = B.check_site(re.sub("^http:", "https:", url), today, get=keep, robots=robots)             # an old list says http; most of them answer https by now
    if url.startswith("http:") and c["up"] is not True: seen.clear(); c = B.check_site(url, today, get=keep, robots=robots)
    out = {"url": url, "checked": iso(), "up": c["up"], "why": c.get("why", ""), "found": [], "emails": {}, "phones": [], "title": "", "pages": [], "no_mail": False}
    if c["up"] is not True or "home" not in seen or c.get("why"): return out
    final, _, body, _ = seen["home"]; page = body.decode("utf-8", "replace"); pages = [(final, page)]; title = (m := re.search(r"(?is)<title[^>]*>(.*?)</title>", page)) and _text(m[1])[:150] or ""
    if wall := WALL.search(title + " " + _text(page)[:300]): return {**out, "up": None, "why": f"it shows a robot check (\"{wall[0]}\"): open it by hand"}
    if SOLD.search(title) or B.host(final) in ("sedo.com", "spaceship.com", "afternic.com", "dan.com"): return {**out, "up": False, "why": "the web address is for sale, not a working site"}
    add = lambda code, fact, quote="", u=final: out["found"].append({"code": code, "fact": fact, "quote": quote[:200], "url": u})
    links = [(urllib.parse.urljoin(final, html.unescape(h.strip())).split("#")[0], _text(t)) for h, t in re.findall(r"""(?is)<a\b[^>]*?href=["']([^"']+)["'][^>]*>(.*?)</a>""", page)]
    inside = [(u, t) for u, t in links if u.startswith("http") and B.host(u) == B.host(final) and u.rstrip("/") != final.rstrip("/")]
    for u, t in [x for x in inside if re.search(r"contact|quote|estimate", x[0] + " " + x[1], re.I)][:1]:
        try:
            if not robots(u): break
            pause(1); f2, s2, b2, _ = get(u); pages.append((f2, b2.decode("utf-8", "replace")))
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): add("contact_broken", f"The \"{t or 'contact'}\" link on the home page opens an error page (error {e.code}).", t, u)
        except Exception: pass                                                           # no answer from here is not proof of a fault
    both = " ".join(x for _, x in pages); words = _text(page); drawn = len(words) < 400  # a page drawn by script: say nothing about what is missing
    out.update(pages=[u for u, _ in pages], phones=sorted(B.page_phones(_text(both))), title=title, no_mail=bool(NO_MAIL.search(_text(both))))
    for u, x in pages:
        for m in _mails(x): out["emails"].setdefault(m, u)
    for h, t in links:                                                                   # the number a visitor reads and the number the button dials
        dials, shows = B.phone10(h[4:]) if h.startswith("tel:") else "", B.page_phones(t)
        if dials and shows and dials not in shows: n = min(shows); add("wrong_number", f"The page shows ({n[:3]}) {n[3:6]}-{n[6:]}, but tapping it dials ({dials[:3]}) {dials[3:6]}-{dials[6:]}.", f"{t} -> {h}"); break
        if shows and h.rstrip("/") == final.rstrip("/"): n = min(shows); add("dead_tap", f"The phone number ({n[:3]}) {n[3:6]}-{n[6:]} looks like a button, but tapping it does nothing.", t); break
    if m := re.search(r"""href=["'](https?://[\w.+-]+@[\w.-]+/?)["']""", page, re.I): add("mail_broken", "The email link on the home page opens a web address instead of an email.", m[1])
    for d in {m.split("@")[1] for m in out["emails"]} - set(FREE):
        if not (mail_ok or takes_mail)(d): out["emails"] = {m: u for m, u in out["emails"].items() if m.split("@")[1] != d}
    if m := re.search(r"lorem ipsum[^<.]{0,60}|your (?:paragraph|text) (?:text|here)|add your text here", words, re.I): add("placeholder", "The home page still shows filler text.", m[0])
    if urllib.parse.urlsplit(final).scheme == "http": add("not_secure", "The browser marks the website \"Not secure\": it opens without https.", final)
    if not c.get("viewport", True) and not drawn and not (phone_page or _phone_page)(final): add("no_phone_layout", "The home page has no phone layout: on a phone it shows the small desktop page.")
    if not drawn and len(pages) > 1 and not re.search(r"(?i)<form\b|<iframe|jotform|typeform|hubspot|wpforms|gravityforms|jobber|housecall|servicetitan|leadconnector|podium|calendly|wix", both): add("no_form", "There is no request form on the home page or the contact page: a visitor has to call or write.")
    if not drawn and (len(out["title"]) < 4 or re.fullmatch(r"(?i)\W*(home|home ?page|welcome|index|untitled.*|my site.*)\W*", out["title"])): add("title", "The page title, the line Google shows, does not say what they do or where.", out["title"])
    if not drawn and out["phones"] and not re.search(r"href=[\"']?\s*tel:", both, re.I): p = out["phones"][0]; add("no_tap", "The phone number is plain text, not a call button.", f"({p[:3]}) {p[3:6]}-{p[6:]}")
    if (y := [int(x) for x in re.findall(r"(?:&copy;|©|copyright)\D{0,12}(?:\d{4}\s*[-–]\s*)?((?:19|20)\d\d)", page, re.I)]) and max(y) <= today.year - 3: add("old_year", f"The footer still says {max(y)}.", f"© {max(y)}")
    out["found"].sort(key=lambda f: -FIX[f["code"]][0]); return out


def takes_mail(domain):
    """False only when a public name service says this domain has no mail server"""
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://dns.google/resolve?name={urllib.parse.quote(domain)}&type=MX", headers={"accept": "application/dns-json"}), timeout=8) as r: d = json.loads(r.read(50000))
        return not (d.get("Status") in (0, 3) and not d.get("Answer"))
    except Exception: return True


def route(row, seen):
    """how we may write to them: an address they print themselves, their own domain first, then one that carries their name. Never a guess."""
    dom = site_host(seen["url"]) if seen else ""; own = lambda m: m.split("@")[1] == dom; theirs = lambda m: len(k := B.name_key(m.split("@")[1].split(".")[0])) >= 6 and k in B.name_key(row["name"])
    got = [(m, u) for m, u in (seen or {}).get("emails", {}).items() if own(m) or theirs(m) or m.split("@")[1] in FREE]
    got.sort(key=lambda x: (not own(x[0]), not theirs(x[0]), not re.match(r"(info|office|contact|hello|sales|estimates?|admin)@", x[0]), x[0]))
    if got: return {"how": "email", "value": got[0][0], "url": got[0][1]}
    if row.get("email") and row.get("osm"): return {"how": "email", "value": row["email"].lower(), "url": row["osm"]}
    return {"how": "phone", "value": row["phone10"], "url": row.get("osm") or ""} if row.get("phone10") else None


def judge(row, seen, scope="real"):
    """-> (why it is turned down or "", points)"""
    r, need = route(row, seen), sum(FIX[f["code"]][0] for f in (seen or {}).get("found", []))
    if why := B.excluded({**row, "email": row.get("email") or "x"}, {"ids": set(), "phones": set(), "names": set(), "domains": set()}, {}): return why, 0
    if why := suppressed(r["value"] if r and r["how"] == "email" else "", row.get("website"), row.get("phone10"), row["name"], scope, [row["id"]]): return f"do not contact: {why}", 0
    if not row.get("website"): return "no website of their own on file: better by phone", 0
    if not seen or seen["up"] is not True: return f"website not checked: {(seen or {}).get('why') or 'no answer from here'}", 0
    if seen["why"]: return f"website not checked: {seen['why']}", 0
    if seen["no_mail"]: return "their site asks not to be sent offers", 0
    if need < NEED: return "their website works: nothing worth writing about", 0
    if not r or r["how"] != "email": return "no email address printed on their site or the map: better by phone", 0
    return "", min(60, need) + max(0, 20 - round(row.get("miles", 20) / 2)) + (10 if r["value"].split("@")[1] not in FREE else 5)


# ------------------------------------------------------------------ one record per business
def match(biz, scope="real", among=None):
    """(the company we already have or None, companies with the same phone but another name)"""
    dom, ph, nm = site_host(biz.get("site") or biz.get("website")), B.phone10(biz.get("phone") or biz.get("phone10")), B.name_key(biz["name"]) + "|" + str(biz.get("town") or "").lower(); maybe = []
    for c in store.find("company", scope=scope, limit=100000) if among is None else among:
        ids = set(c.get("ids") or []) | {site_host(c.get("site")), B.phone10(c.get("phone"))} - {""}
        if dom and dom in ids or nm in ids: return c, []
        if ph and ph in ids:
            if same_name(c["name"], biz["name"]): return c, []
            maybe.append(c["id"])
    return None, maybe


def save(biz, facts=(), scope="real", source="", **lead):
    """business + proof -> the one lead. Twice the same business, from any source, is still one. biz: name, trade, town, state, address, site, phone, email, contact, role"""
    with store.db():
        old, maybe = match(biz, scope); dom, ph = site_host(biz.get("site")), B.phone10(biz.get("phone")); nm = B.name_key(biz["name"]) + "|" + str(biz.get("town") or "").lower()
        key = old["key"] if old else dom or (ph if not maybe else "") or nm; have = old or {}
        new = {k: biz.get(k) or "" for k in ("name", "trade", "town", "state", "address", "site", "phone")}
        c = store.put("company", {**{k: v for k, v in new.items() if v and not have.get(k)}, **({} if old else {"slug": osm.slug(biz["name"], 30), "stage": "prospect"}), "ids": sorted(set(have.get("ids") or []) | {x for x in (dom, ph, nm) if x}), **({"same_phone": maybe} if maybe else {})}, key=key, scope=scope, source=source, by=WHO)
        who = None; mail = norm(biz.get("email")) if biz.get("email") else ""
        if mail or biz.get("contact"):
            who = store.put("contact", {k: v for k, v in {"name": biz.get("contact"), "role": biz.get("role"), "email": mail, "phone": biz.get("phone"), "company": c["id"]}.items() if v}, key=mail or f"{ph}|{biz.get('contact', '')}", scope=scope, source=source, by=WHO)
        had = store.find("lead", scope=scope, limit=1, company=c["id"]); had = had[0] if had else {}
        if had and lead.get("type") == "prospect": lead.pop("type")                                      # someone who asked us never turns back into a cold prospect
        if had and had["stage"] not in ("new", "ready", "rejected"): lead.pop("stage", None)              # a talk that is running is not reset by an import
        L = store.put("lead", {**({} if had else {"stage": "new", "type": "prospect", "reason": ""}), "name": c["name"], "company": c["id"], "trade": c.get("trade", ""), "town": c.get("town", ""), **({"contact": who["id"]} if who else {}),
                               "sources": sorted(set(had.get("sources") or []) | ({source} if source else set()) | set(lead.pop("sources", []))), **lead}, id=had.get("id"), key=c["key"], scope=scope, source=source, by=WHO)
        store.link(L["id"], c["id"], "for")
        for f in facts: prove(L["id"], scope=scope, **f)
        return store.get(L["id"])


def prove(lead, code, fact, quote="", url="", how="page", scope="real", checked=None, **more):
    e = store.put("evidence", {"lead": lead, "code": code, "fact": fact, "quote": quote, "url": url, "how": how, "checked": checked or iso(), **more}, key=f"{lead}:{code}", scope=scope, source=url, by=WHO); store.link(e["id"], lead, "proves"); return e


def evidence(lead): return sorted(store.linked(lead, "proves", "evidence"), key=lambda e: -FIX.get(e["code"], (0,))[0])


def offer(found):
    """the smallest useful piece for the heaviest finding; the price is the price book's, the hours are our estimate"""
    code = next((f["code"] for f in found if f["code"] in FIX), None)
    if not code: return {}
    _, title, done, hours = FIX[code]; also = [FIX[f["code"]][1] for f in found[1:3] if FIX[f["code"]][3] <= 2]
    p = B.book()["packages"]["callengine"]; q = B.book()["packages"]["starter"]
    return {"title": title, "scope": [title, *also], "accept": [done], "hours": hours, "price": None, "monthly": None, "price_note": f"Undecided for a single fix. The price book has {p['name']} at ${p['setup']:,} + ${p['monthly']} a month and {q['name']} at ${q['setup']:,} + ${q['monthly']} a month. Hours are an estimate."}


def take(row, seen, scope="real"):
    """one looked-at business -> its lead (ready to be written to) or its line in the rejection log"""
    why, score = judge(row, seen, scope); r = route(row, seen); found = (seen or {}).get("found", []); shaky = why.startswith("website not checked")
    old, _ = match({**row, "site": row.get("website")}, scope); had = store.find("lead", scope=scope, limit=1, company=old["id"]) if old else []; tries = (had[0].get("tries") or 0) + 1 if had and shaky else 1
    if had and had[0]["stage"] not in ("new", "rejected"): return had[0]
    biz = {"name": row["name"], "trade": row.get("category") or row.get("kind"), "town": row.get("town"), "state": row.get("state"), "address": " ".join(x for x in (row.get("street"), row.get("zip")) if x), "site": row.get("website"), "phone": row.get("phone10"), "email": r["value"] if r and r["how"] == "email" else ""}
    if why: return save(biz, [], scope, row.get("osm") or row.get("website") or row["id"], stage="rejected", reason=why, tries=tries, checked=iso(), miles=row.get("miles"), found=row.get("sources", []), row_id=row["id"], again=bool(shaky and tries < TRIES and "robots.txt" not in why))
    top = found[0]
    return save(biz, [{**f, "checked": seen["checked"]} for f in found], scope, row.get("osm") or row["id"], stage="new", type="prospect", row_id=row["id"], need=top["fact"], score=score, route=r, offer=offer(found), checked=seen["checked"], miles=row.get("miles"), title=seen["title"], found=row.get("sources", []), reason="", again=False, sources=[row["website"], *row.get("sources", [])],
                why=f"{top['fact']} {row.get('miles')} miles away. They print {'their own address' if r['value'].split('@')[1] not in FREE else 'an email address'} for customers. A possible need, nobody asked us.")


def recheck(id, look_at=None):
    """look at their website again -> what changed. A fault that is gone takes its mail with it; an offer nobody needs is never sent."""
    lead = store.get(id); c = store.get(lead["company"]) or {}; ev = [e for e in evidence(id) if e["code"] in FIX]
    if "robots.txt" in (lead.get("reason") or ""): return ["their robots.txt asks tools not to look: we do not come back"]
    if not c.get("site") or not ev: return []
    s = (look_at or look)(c["site"]); said = []
    if "robots.txt" in s["why"]:
        for d in store.linked(id, "for", "draft"):
            if d.get("step") in ("first", "second", "last") and d["status"] in ("ready", "blocked", "approved", "stale"): store.put("draft", {"status": "stopped", "why": [s["why"]]}, id=d["id"], by=WHO)
        if lead["stage"] in ("new", "ready"): reject(id, f"website not checked: {s['why']}", WHO)
        return [s["why"]]
    if s["up"] is None or s["why"] and s["up"]: return [f"could not look again: {s['why']}"]
    new = {f["code"]: f for f in s["found"]}
    for e in ev:
        if e["code"] not in new: store.drop(e["id"]); said.append(f"gone: {e['fact']}")
        elif new[e["code"]]["quote"] != e["quote"]: said.append(f"changed: {new[e['code']]['fact']}")
    for f in s["found"]: prove(id, scope=lead["scope"], checked=s["checked"], **f)
    got = route({"name": c["name"]}, s); old = lead.get("route") or {}
    if old.get("how") == "email" and old.get("url", "").startswith("http") and "openstreetmap" not in old["url"] and s["up"] and old["value"] not in s["emails"]: said.append("they no longer print that email address"); lead = store.put("lead", {"route": got or {"how": "phone", "value": c.get("phone", ""), "url": ""}}, id=id, by=WHO)
    left = sum(FIX[f["code"]][0] for f in s["found"]); store.put("lead", {"checked": s["checked"], **({"need": s["found"][0]["fact"], "offer": offer(s["found"])} if said and s["found"] else {})}, id=id, by=WHO)
    if said:
        for d in store.linked(id, "for", "draft"):
            if d.get("step") in ("first", "second", "last") and d["status"] in ("ready", "blocked", "approved", "stale"): store.put("draft", {"status": "stale", "stale": "Their website changed: " + "; ".join(said), "yes": None}, id=d["id"], by=WHO)
        if (left < NEED or s["up"] is False) and lead["stage"] in ("new", "ready"): reject(id, "their website changed: " + "; ".join(said), WHO)
    return said


def add_alive(lead, listing, reviews, stars, newest, seen=None):
    """proof of life (the rule of agency/nightly/proof.py): open, well reviewed, a review from the last year. Nobody is written to without it."""
    L = store.get(lead); return prove(lead, "alive", f"{reviews} reviews, {stars} stars, newest {newest}.", url=listing, how="search", scope=L["scope"], reviews=int(reviews), stars=float(stars), newest=newest, seen=seen or iso(day=True))


def alive(lead, today=None):
    """[] = shown to be open and good, else what is missing"""
    from agency.nightly import proof as PR
    today, L = today or dt.date.today(), store.get(lead); e = next((x for x in evidence(lead) if x["code"] == "alive"), None)
    if L["type"] != "prospect": return []                                                                # he asked us
    if not e: return ["nobody has looked up their reviews yet"]
    bad = PR.problems({"listing": [e["url"]], "reviews": e["reviews"], "stars": e["stars"], "newest": e["newest"], "seen": e["seen"]}, today); return [b for b in bad if re.match(r"no public listing|only \d+ reviews|.* stars \(|no review from|nobody looked", b)]


def reject(lead, why, by="owner"): return store.put("lead", {"stage": "rejected", "reason": why, "again": False}, id=lead, by=by)


# ------------------------------------------------------------------ an older list of his: look first, then bring it in
HEADS = {"name": r"(business|company|shop)?[ _]?name|business|company", "email": r"e-?mail.*", "phone": r"phone.*|tel.*|mobile", "site": r"web ?site|url|site|domain", "town": r"city|town", "state": r"state", "contact": r"contact.*|owner|person", "trade": r"trade|category|industry|niche", "notes": r"notes?|comments?", "stage": r"stage|status"}
def bring_in(file, mapping=None, dry=True, scope="real"):
    """a CSV or JSON list from the import folder -> what each column means, what is new, what joins a record we have, what he must never contact. dry = only look."""
    import csv, io
    f = store.home() / "import" / pathlib.Path(file).name; raw = f.read_text(encoding="utf-8-sig"); rows = json.loads(raw) if f.suffix == ".json" else list(csv.DictReader(io.StringIO(raw)))
    if isinstance(rows, dict): rows = next((v for v in rows.values() if isinstance(v, list)), [])
    cols = list(dict.fromkeys(k for r in rows for k in r)); m = mapping or {k: c for k, rx in HEADS.items() for c in [next((c for c in cols if re.fullmatch(rx, str(c).strip(), re.I)), None)] if c}
    out = {"file": f.name, "columns": cols, "mapping": m, "new": 0, "joins": 0, "never contact": 0, "skipped": 0, "examples": []}; among = store.find("company", scope=scope, limit=100000); twice = set()
    for r in rows:
        b = {k: str(r.get(c) or "").strip() for k, c in m.items()}
        if not b.get("name"): out["skipped"] += 1; continue
        if not B.EMAIL_OK.match(b.get("email", "")): b["email"] = ""
        b["site"] = osm.clean_url(b.get("site", "")); b["phone"] = B.phone10(b.get("phone")); no = bool(re.search(r"do not|dnc|opt|unsub|never", b.pop("stage", ""), re.I)); notes = b.pop("notes", "")
        k = {site_host(b["site"]), b["phone"], B.name_key(b["name"]) + "|" + b.get("town", "").lower()} - {""}; old = match(b, scope, among)[0] or k & twice; twice |= k
        out["joins" if old else "new"] += 1; out["never contact"] += no
        if len(out["examples"]) < 5: out["examples"].append({"name": b["name"], "does": "never contact" if no else "joins" if old else "new"})
        if dry: continue
        L = save(b, [], scope, f"import:{f.name}", **({"stage": "stopped", "reason": "On your never-contact list."} if no else {})); had = L.get("notes") or ""
        if notes and notes not in had: store.put("lead", {"notes": (had + "\n" + notes).strip()}, id=L["id"], by=WHO)
        if no: [suppress(x, "On your never-contact list.", scope) for x in (b["email"], site_host(b["site"]), b["phone"]) if x]
    return out


# ------------------------------------------------------------------ people who come to us
def from_inquiry(id):
    """a filled form -> its lead, once. Someone we already know keeps his record."""
    q = store.get(id)
    if not q or q["kind"] != "inquiry": raise ValueError("no such inquiry")
    if q.get("lead"): return store.get(q["lead"])
    scope, mail = q["scope"], norm(q.get("email")); known = store.find("contact", scope=scope, limit=1, email=mail) if mail else []
    dom = mail.split("@")[-1] if mail else ""; c = store.get(known[0]["company"]) if known and known[0].get("company") else None
    L = save({"name": c["name"] if c else q.get("company") or q.get("name") or mail, "site": c.get("site") if c else q.get("website") or (f"https://{dom}/" if dom and dom not in FREE else ""), "phone": q.get("phone"), "email": mail, "contact": q.get("name")},
             [{"code": "asked", "fact": "They wrote to us through the website form.", "quote": q.get("message", "")[:200], "url": q.get("page", ""), "how": "form"}], scope, id, type="inquiry", need=(q.get("message") or "Asked for contact")[:200], score=95, why="They asked us.",
             route={"how": "email", "value": mail, "url": q.get("page", "")} if mail else {"how": "phone", "value": q.get("phone", ""), "url": q.get("page", "")}, checked=iso(), next="Answer them", again=False)
    if L["stage"] in ("new", "ready", "rejected"): L = store.put("lead", {"stage": "talking", "reason": ""}, id=L["id"], by=WHO)
    store.put("inquiry", {"lead": L["id"]}, id=id, by=WHO); store.link(id, L["id"], "about"); return L


# ------------------------------------------------------------------ reading it back
def detail(id):
    L = store.get(id); return None if not L or L["kind"] != "lead" else {"lead": L, "company": store.get(L.get("company", "")), "contact": store.get(L.get("contact", "")), "evidence": evidence(id), "missing": alive(id) if L["stage"] in ("new", "ready") else [],
                                                                          "drafts": store.linked(id, "for", "draft"), "messages": sorted(store.linked(id, "about", "message"), key=lambda m: m["when"]), "tasks": store.linked(id, "next", "task")}


def board(scope="real", rejected=False):
    """who comes first: people who asked, then the strongest proof"""
    rows = [L for L in store.find("lead", scope=scope, limit=100000) if (L["stage"] in ("rejected", "stopped", "lost")) == rejected]
    return sorted(rows, key=lambda L: (L["stage"] == "won", {"request": 0, "inquiry": 0}.get(L["type"], 1), -(L.get("score") or 0), L["name"]))


def sample():
    """Cedar & Co., invented, always marked sample; loading it again changes nothing he edited"""
    doc, ids = json.loads((HERE / "sample.json").read_text()), {}; fill = lambda v: re.sub(r"@(\w+)(?=$|:)", lambda m: ids.get(m[1], m[0]), v) if isinstance(v, str) and v.startswith("@") else {k: fill(x) for k, x in v.items()} if isinstance(v, dict) else [fill(x) for x in v] if isinstance(v, list) else v
    for r in doc["records"]: ids[r["ref"]] = store.put(r["kind"], fill(r["data"]), key=fill(r["key"]), scope="sample", client=r.get("client", ""), source="agency/os/sample.json", by=WHO)["id"]
    for a, b, rel in doc["links"]: store.link(ids[a], ids[b], rel)
    return ids
