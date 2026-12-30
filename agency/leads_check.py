"""LEAD CHECK: fresh, dated facts about each prospect, so the top 100 is ranked on what was seen and never on a guess.

    python -m agency.leads_check                    every phone-reachable lead in a trade worth a call -> scratch/leads_evidence.json
    python -m agency.leads_check --limit 40         a quick sample

For a lead with a website: its home page, once (robots.txt obeyed, a plain User-Agent, at most 600 KB, 10 s). For a lead without one: the
newest free Overture Maps release, the domain of its public business email, and the likely .com names (a guess counts only when the page
shows THEIR phone or name + town: agency/bot.verify_guess). "The address is dead" is said only when a public DNS answer (dns.google) says
the name does not exist, the home page itself answers 404 / 410, or it is a parked page. A timeout, a refusal, a proxy error or a robots
rule is "could not tell", never "down". Only technical facts are kept: no page text, no person's name, no email, no phone.
Contacts nobody: GET only, never a form, never a second page, no cookies kept."""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from . import bot as B
from . import leadsfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "scratch", "leads_evidence.json")
AREA = {"bbox": (38.9, -78.1, 39.9, -76.5)}
MIN_VALUE = 5                       # trade value (tools/lead_value.py, 1-10): below this a $1,500 site is a hard sell
# listing pages and builders: an address here is not "their website"
LISTINGS = ("hub.biz", "edan.io", "poi.place", "business.site", "negocio.site", "ueniweb.com", "local.yahoo", "manta.com", "yellowpages", "yelp.", "facebook.",
            "fb.com", "instagram.", "linktr.ee", "loc8nearme", "chamberofcommerce", "mapquest", "zocdoc", "healthgrades", "vitals.com", "webmd", "carfax.",
            "repairpal", "carwise", "nextdoor.", "tripadvisor", "bbb.org", "thumbtack", "angi.", "homeadvisor", "houzz.", "porch.", "genbook", "booksy",
            "vagaro", "styleseat", "schedulicity", "fresha", "google.", "goo.gl", "x.com", "twitter.", "tiktok.", "youtube.", "linkedin.")
FREE_BUILDER = {"wixsite.com": "Wix", "godaddysites.com": "GoDaddy", "weebly.com": "Weebly", "wordpress.com": "WordPress.com", "square.site": "Square",
                "blogspot.com": "Blogger", "webnode.com": "Webnode", "jimdosite.com": "Jimdo"}
MAIL_HOSTS = re.compile(r"^(gmail|yahoo|hotmail|outlook|aol|msn|comcast|verizon|icloud|me|live|ymail|att|sbcglobal|earthlink|proton|protonmail|mac|myactv|"
                        r"cox|juno|netzero|bellsouth|charter|optonline|rocketmail|mail|zoho|gmx|starpower|erols|adelphia|frontiernet)\.")


def is_listing(url: str) -> bool:
    h = B.host(url)
    return any(h == x or h.endswith("." + x) or (x.endswith(".") and (h.startswith(x) or "." + x in h)) or ("." not in x and x in h) for x in LISTINGS)


def free_builder(url: str) -> str:
    h = B.host(url)
    return next((n for d, n in FREE_BUILDER.items() if h.endswith("." + d)), "")


# ---- the trade, from the map's own type first; the name decides only when that type says nothing ("contractor", "home service")
VAGUE = re.compile(r"^(contractor|home service|building or construction service|professional service|technical service|service|business|company|builder|other|)$")
NOT_FOR_US = re.compile(r"software|computer|^it |internet|telecom|laborator|engineer|architect|inspection|inspector|recycl|sewing|tailor|alteration|phone repair|bike|billiard|"
                        r"pool hall|sports centre|employment|staffing|pawn|notary|school|childcare|day care|hospital(?!ity)|emergency|government|non.?profit|religio|church|"
                        r"hardware|supply|energy audit|fire protection|security system|nutrition|coaching|interior design|social|counsel|mental|hospice|pharmac", re.I)
STORE = re.compile(r"\b(store|dealer|supply|rental|market)\b", re.I)


def trade_of(L: dict) -> tuple:
    """(value 1-10, label); (0, "") = the map's type does not say it is a trade we sell to"""
    V = B._value()
    cat = str(L.get("category") or "").lower().replace("_", " ").strip()
    if "insurance" in cat:
        return 5, "professional"
    if NOT_FOR_US.search(cat) or re.search(r"day ?care|childcare|preschool", L["name"], re.I) or (VAGUE.match(cat) and NOT_FOR_US.search(L["name"])):
        return 0, ""
    if STORE.search(cat) and not re.search(r"tire|auto part", cat):
        return 2, "retail"
    v, label = V.trade({"category": cat})
    if label in ("other",) and VAGUE.match(cat):
        v, label = V.trade({"name": L["name"]})
    elif VAGUE.match(cat) and cat in ("contractor", "home service", "building or construction service", "builder"):
        v2, l2 = V.trade({"name": L["name"]})                    # 'contractor' + a name with 'Roofing' in it = roofing
        if l2 in ("roofing", "HVAC", "plumbing", "electrical", "solar", "landscaping", "home services"):
            v, label = v2, l2
        elif cat == "home service" and l2 != "remodeling / trades":
            return 0, ""
    return (v, label) if label in B.TRADE_WORDS else (0, "")


def dns_exists(name: str, get=None, timeout: float = 8) -> bool | None:
    """True / False from a public DNS answer; None = could not tell. Only NXDOMAIN counts as 'does not exist'."""
    u = "https://dns.google/resolve?type=A&name=" + urllib.parse.quote(name)
    try:
        raw = get(u) if get else urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": B.SITE_UA}), timeout=timeout).read(20000)
        st = json.loads(raw).get("Status")
        return False if st == 3 else True if st == 0 else None
    except Exception:  # noqa: BLE001
        return None


def cert_problem(err) -> str:
    r = getattr(err, "reason", err)
    if isinstance(r, ssl.SSLCertVerificationError):
        m = str(getattr(r, "verify_message", "") or r).lower()
        if "expired" in m:
            return "expired"
        if "hostname" in m or "doesn't match" in m or "not valid for" in m:
            return "wrong name"
    return ""


def page_facts(L: dict, final: str, st: int, body: bytes, secs: float, year: int) -> dict:
    """pure: technical facts of one home page. 'theirs' = the page shows their phone or their name (else we do not judge the site)."""
    text = body[:B.SITE_CAP].decode("utf-8", "replace")
    low = text.lower()
    years = [int(y) for y in re.findall(r"(?:©|&copy;|&#169;|copyright)\s*(?:\d{4}\s*[-–]\s*)?((?:19|20)\d\d)", low) if 1995 <= int(y) <= year]
    plain = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", low, flags=re.S)
    plain = re.sub(r"<[^>]+>", " ", plain)
    phones = B.page_phones(plain + " " + " ".join(re.findall(r'tel:([^"\'>]+)', low)))
    key = B.name_key(L["name"])
    nk = re.sub(r"[^a-z0-9]", "", plain) + re.sub(r"[^a-z0-9]", "", " ".join(re.findall(r"<title[^>]*>(.*?)</title>", low, re.S)))
    theirs = bool((L["phone10"] and L["phone10"] in phones) or (len(key) >= 5 and key in nk) or (len(key) >= 5 and key[:12] in re.sub(r"[^a-z0-9]", "", B.host(final))))
    words_n = len(re.findall(r"[a-z]{3,}", plain))
    f = {"up": True, "https": final.lower().startswith("https://"), "phone_layout": bool(re.search(r"<meta[^>]+name=[\"']?viewport", low)),
         "year": max(years) if years else None, "secs": round(secs, 1), "kb": round(len(body) / 1024), "capped": len(body) > B.SITE_CAP,
         "title": bool((t := re.search(r"<title[^>]*>(.*?)</title>", low, re.S)) and len(t.group(1).strip()) >= 4),
         "desc": bool(re.search(r"<meta[^>]+name=[\"']?description[\"']?", low)), "h1": bool(re.search(r"<h1[\s>]", low)),
         "tap_call": bool(re.search(r"href=[\"']tel:", low)), "ld": "application/ld+json" in low, "form": "<form" in low,
         "old_code": bool(re.search(r"jquery[-.]1\.\d|\.swf\b|<frameset|<marquee|<font[\s>]", low)), "theirs": theirs, "thin": words_n < 40, "words": words_n}
    if B.PARKED_RX.search(plain) or re.search(r"parkingcrew|sedoparking|bodis\.com|hugedomains|afternic|dan\.com/buy", low):
        f = {"up": False, "how": "parked"}
    return f


WALL = re.compile(rb"sgcaptcha|captcha|cf-chl|challenge-platform|just a moment|checking your browser|verify you are human|enable javascript|http-equiv=[\"']?refresh", re.I)


def is_wall(st: int, body: bytes) -> bool:
    """a robot check, a redirect stub or an empty shell instead of the page a person sees: nothing on it may be judged"""
    b = body or b""
    if st == 202 or (len(b) < 6000 and WALL.search(b)):
        return True
    text = re.sub(rb"<[^>]+>", b" ", re.sub(rb"<(script|style)\b.*?</\1>", b" ", b, flags=re.S | re.I))
    return len(text.split()) < 15


def spellings(url: str) -> list:
    """the four ways a visitor can type it: with and without www, https and http"""
    h = (urllib.parse.urlsplit(url).hostname or "").lower()
    bare = h[4:] if h.startswith("www.") else h
    hosts = [h, bare if h != bare else "www." + bare]
    return [f"{sch}://{x}/" for x in hosts for sch in ("https", "http")]


def proven_dead(url: str, get, dns) -> str:
    """'' unless EVERY spelling is gone (12-26: www.x.com did not exist while x.com worked). One answer we cannot read = not proven"""
    names = {urllib.parse.urlsplit(u).hostname for u in spellings(url)}
    ex = {n: dns(n) for n in names}
    if all(v is False for v in ex.values()):
        return "no such address"
    codes = []
    for u in spellings(url):
        if ex[urllib.parse.urlsplit(u).hostname] is False:
            continue
        try:
            get(u)
            return ""
        except urllib.error.HTTPError as e:
            if e.code not in (404, 410):
                return ""
            codes.append(e.code)
        except Exception as e:  # noqa: BLE001
            if not cert_problem(e) and u.startswith("http:"):
                return ""                       # plain http did not answer us: could be blocking tools
    return f"error {codes[0]}" if codes else ""


def check_site(L: dict, url: str, today: dt.date, get=B._get_page, robots=B._robots_ok, dns=dns_exists) -> dict:
    """one polite look -> {"d", "url", "up": True|False|None, ...}; up False needs proof: no such name / 404 / parked"""
    out = {"d": today.isoformat(), "url": url}
    p = urllib.parse.urlsplit(url)
    home = urllib.parse.urlunsplit((p.scheme or "https", p.netloc, "/", "", ""))
    hostn = p.hostname or ""
    ex = dns(hostn)
    if ex is False:
        how = proven_dead(url, get, dns)
        if how:
            return {**out, "up": False, "how": how}
        other = next((x for x in spellings(url) if urllib.parse.urlsplit(x).hostname != hostn), "")
        if dns(urllib.parse.urlsplit(other).hostname) is not True:
            return {**out, "up": None, "how": "could not reach it from here"}
        home = other
    try:
        if not robots(home):
            return {**out, "up": None, "how": "robots.txt asks tools not to look"}
        final, st, body, secs = get(home)
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            how = proven_dead(url, get, dns)
            return {**out, "up": False, "how": how} if how else {**out, "up": None, "how": "one spelling of the address fails, another answers"}
        return {**out, "up": None, "how": f"answered {e.code} to our check"}
    except Exception as e:  # noqa: BLE001
        c = cert_problem(e)
        if c == "expired":
            return {**out, "up": True, "cert": "expired", "theirs": True}
        return {**out, "up": None, "how": "could not reach it from here"}
    if st not in B.UP_CODES:
        return {**out, "up": None, "how": f"answered {st}"}
    if is_wall(st, body) and not B.PARKED_RX.search(body[:B.SITE_CAP].decode("utf-8", "replace")):
        return {**out, "up": None, "how": "showed our check a robot test or an empty page"}
    if final.lower().startswith("http:"):          # 'no padlock' only if the https spelling does not work either
        try:
            f2, st2, body2, secs2 = get("https:" + final.split(":", 1)[1])
            if st2 in B.UP_CODES and f2.lower().startswith("https:") and not is_wall(st2, body2):
                final, st, body, secs = f2, st2, body2, secs2
        except Exception:  # noqa: BLE001
            pass
    f = page_facts(L, final, st, body, secs, today.year)
    fh = B.host(final)
    if fh and fh != B.host(url):
        out["moved_to"] = fh
    return {**out, **f}


def second_look(L: dict, today: dt.date, get=B._get_page, robots=B._robots_ok, dns=dns_exists) -> dict:
    """a lead with no website on the maps: their email's own domain, then the likely .com names -> {"d", "url", "how", "tried"}"""
    out = {"d": today.isoformat(), "url": "", "how": "", "tried": 0}
    em = L.get("email") or ""
    dom = em.split("@")[-1].lower() if "@" in em else ""
    if dom and not MAIL_HOSTS.match(dom) and not re.search(r"\.(edu|gov)$", dom):
        out["tried"] += 1
        if dns(dom) is True:
            c = check_site(L, "https://" + dom + "/", today, get, robots, dns)
            if c.get("up") and not c.get("cert"):
                return {**out, "url": "https://" + dom + "/", "how": "the domain of their public email", "site": c}
    names = likely_names(L)
    out["tried"] += len(names)
    live, maybe = [d for d in names if dns(d) is not False], []
    g = _guess_only(L, live, today, get, robots, maybe) if live else None
    if g:
        return {**out, **g}
    return {**out, "maybe": maybe[0]} if maybe else out


def likely_names(L: dict) -> list:
    """the addresses a small business most often takes: the bot's three .com guesses, then with md / inc / llc, .net and the name without its last plain word"""
    base = B.guess_domains(L["name"])
    out = list(base)
    if base:
        stem = base[0][:-4]
        out += [stem + "md.com", stem + "llc.com", stem + "inc.com", stem + ".net"]
        toks = [t for t in re.findall(r"[a-z0-9]+", L["name"].lower().replace("&", " and ").replace("'", "")) if t not in B.LEGAL and t not in ("the", "and")]
        if len(toks) >= 3 and toks[-1] in B.BIZ_WORDS:
            short = "".join(toks[:-1])
            if len(short) >= 8:
                out += [short + ".com", short + "md.com"]
        # the short form owners like: every trailing plain word dropped (N J Myers & Son -> njmyers.com, Rolyn Contractor -> rolyn.com; 12-26)
        core = list(toks)
        while len(core) > 1 and (core[-1] in B.BIZ_WORDS or core[-1] in PLAIN):
            core.pop()
            w = "".join(core)
            if len(w) >= 5 and w not in PLACES:
                out += [w + ".com", w + "md.com"]
    return list(dict.fromkeys(d for d in out if len(d) >= 9))[:16]


PLACES = {"bethesda", "frederick", "hagerstown", "rockville", "gaithersburg", "germantown", "columbia", "westminster", "damascus", "clarksburg", "middletown", "walkersville", "maryland", "carroll", "montgomery", "potomac", "washington", "ellicott", "ellicottcity", "mountairy", "thurmont", "urbana"}
PLAIN = {"son", "sons", "associated", "contractor", "contractors", "contracting", "services", "service", "company", "co", "group", "experts", "llc", "inc", "home", "general", "roofing", "mechanical", "refrigeration"}
MARYLAND = re.compile(r"maryland|,\s*md\b|\bmd\s+2[01]\d{3}", re.I)


def _guess_only(L, names, today, get, robots, maybe=None):
    maybe = maybe if maybe is not None else []
    lead_key = B.name_key(L["name"])
    stem0 = (B.guess_domains(L["name"]) or [""])[0].split(".")[0]      # their full name as one word

    def full(dom):                                  # the address carries enough of their name to be theirs
        w = dom.split(".")[0]
        return len(w) >= 8 or w == lead_key or (len(w) >= 5 and lead_key.startswith(w))
    for dom in names:
        for scheme in ("https", "http"):
            u = f"{scheme}://{dom}/"
            try:
                if not robots(u):
                    break
                final, st, body, secs = get(u)
            except urllib.error.HTTPError as e:
                if e.code not in (404, 410) and full(dom):
                    maybe.append(dom)              # something is there and turns tools away
                break
            except Exception as e:  # noqa: BLE001
                if scheme == "http" and full(dom) and not isinstance(getattr(e, "reason", e), socket.gaierror):
                    maybe.append(dom)              # the address exists but did not answer this time: not proof of nothing
                continue
            if st not in B.UP_CODES:
                break
            if is_wall(st, body):
                if full(dom):
                    maybe.append(dom)              # a robot check or an empty shell: something may be there
                break
            text = body[:B.SITE_CAP].decode("utf-8", "replace")
            low = text.lower()
            f = page_facts(L, final, st, body, secs, today.year)
            if not f.get("up"):
                break
            phones = B.page_phones(re.sub(r"<[^>]+>", " ", text) + " " + " ".join(re.findall(r'tel:([^"\'>]+)', text)))
            title = re.search(r"<title[^>]*>(.*?)</title>", low, re.S)
            key = B.name_key(L["name"])
            named = bool(title) and len(key) >= 6 and key in B.name_key(title.group(1))
            if L["phone10"] and L["phone10"] in phones:
                how = "their phone number is on the page"
            elif named and L["town"] and L["town"].lower() in low:
                how = "their name and town are on the page"
            else:
                if named or (len(stem0) >= 8 and dom.split(".")[0].startswith(stem0)) or MARYLAND.search(text[:200000]):
                    maybe.append(dom)              # a site with their name, but no phone or town of theirs on the first page: he looks himself
                break
            if is_listing(final):
                break
            return {"url": final.split("#")[0].split("?")[0], "how": how, "site": {"d": today.isoformat(), "url": u, **f}}
    return None


def newest_map(say=print) -> tuple:
    """the newest monthly Overture Maps release (free, anonymous): {id: row}, [rows], release"""
    from tools import web_leads_overture as W
    try:
        rel = W.latest_release()
        p = os.path.join(W.CACHE, f"places_{rel}.parquet")
        if not os.path.exists(p):
            say(f"  map: downloading release {rel} for the area (once per release)")
            p = W.fetch(rel, bbox=(39.04, -77.77, 39.68, -76.76))
        rows = W.load_places(p)
        return {"ovt-" + str(r["id"])[:24]: r for r in rows}, rows, rel
    except Exception as e:  # noqa: BLE001
        say(f"  map: the newest release is not available here ({type(e).__name__}: {str(e)[:120]}); the stored lists are used")
        return {}, [], ""


def map_facts(L: dict, by_id: dict, rows_by_phone: dict, rel: str) -> dict:
    if not rel:
        return {}
    ids = [L["id"]] + list(L.get("also") or [])
    r = next((by_id[i] for i in ids if i in by_id), None) or (rows_by_phone.get(L["phone10"]) if L["phone10"] else None)
    if not r:
        return {"release": rel, "found": False}
    site = next((B.safe_url(u) for u in (r.get("websites") or []) if B.safe_url(u) and not is_listing(u)), "")
    return {"release": rel, "found": True, "status": str(r.get("operating_status") or ""), "conf": round(float(r.get("confidence") or 0), 2), "site": site,
            "same_phone": bool(L["phone10"] and L["phone10"] in {B.phone10(x) for x in (r.get("phones") or [])})}


def candidates(min_value: int = MIN_VALUE) -> list:
    rows, _ = B.src_towns(AREA)
    raw_site = {str(r.get("id")): str(r.get("website") or (r.get("web") or {}).get("url") or "") for r in leadsfile.load(checked=False)}
    rows, merged = B.dedupe(rows)
    out = []
    for L in rows:
        v, label = trade_of(L)
        L["value"], L["trade"] = v, label
        L["raw_site"] = raw_site.get(L["id"], "")
        if v >= min_value and L["phone10"]:
            out.append(L)
    return sorted(out, key=lambda L: (-L["value"], L["id"]))


def caller_leads() -> list:
    """the caller portal's first 600 (first100 + next500): the ones a person would be told 'you have no website' / 'your site is down' first"""
    out, seen = [], set()
    for f in ("first100.json", "next500.json"):
        for r in (B.rj(os.path.join(leadsfile.WEB, "portal", f), {}) or {}).get("leads") or []:
            L = B.norm_lead({**r, "category": r.get("kind")}, "caller list")
            if L and L["id"] not in seen:
                seen.add(L["id"])
                m = re.search(r"\b((?:[a-z0-9-]+\.)+[a-z]{2,})\b", str(r.get("proof") or "").lower()) if r.get("lane") == "site_down" else None
                L["raw_site"], L["lane"] = ("https://" + m.group(1) if m else ""), str(r.get("lane") or "")
                out.append(L)
    return out


def run(leads: list, today: dt.date, workers: int = 24, say=print) -> dict:
    by_id, rows, rel = newest_map(say)
    by_ph = {}
    for r in rows:
        for x in r.get("phones") or []:
            p = B.phone10(x)
            if p:
                by_ph.setdefault(p, r)
    res, t0 = {}, time.time()

    def one(L):
        e = {"map": map_facts(L, by_id, by_ph, rel)}
        url = B.safe_url(L["raw_site"]) if L["raw_site"] else ""
        if url and is_listing(url):
            url = ""
        url = url or (e["map"].get("site") or "")
        if url:
            e["site"] = check_site(L, url, today)
            e["site"]["src"] = "town list" if L["raw_site"] else f"Overture {rel}"
        else:
            e["look"] = second_look(L, today)
        return L["id"], e
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, L) for L in leads]
        for i, f in enumerate(cf.as_completed(futs), 1):
            try:
                lid, e = f.result()
                res[lid] = e
            except Exception as e:  # noqa: BLE001 - one broken page never stops the run
                say(f"  one lead failed: {type(e).__name__}: {str(e)[:100]}")
            if i % 200 == 0:
                say(f"  {i}/{len(leads)} checked ({time.time() - t0:.0f} s)")
    return {"v": 1, "kind": "lead-evidence", "checked": today.isoformat(), "release": rel, "leads": res}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="fresh, dated facts for every lead worth a call (contacts nobody)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--min-value", type=int, default=MIN_VALUE)
    ap.add_argument("--out", default="")
    ap.add_argument("--callers", action="store_true", help="the caller portal's first 600 instead of the town list")
    a = ap.parse_args(argv)
    L = caller_leads() if a.callers else candidates(a.min_value)
    a.out = a.out or (OUT.replace(".json", "_callers.json") if a.callers else OUT)
    L = L[:a.limit] if a.limit else L
    print(f"  {len(L)} leads to check")
    doc = run(L, dt.date.today(), a.workers)
    B.wj(a.out, doc)
    s = [e.get("site") for e in doc["leads"].values() if e.get("site")]
    k = [e.get("look") for e in doc["leads"].values() if e.get("look")]
    print(f"  [OK] {len(doc['leads'])} leads: {len(s)} home pages looked at ({sum(1 for x in s if x.get('up') is True)} up, {sum(1 for x in s if x.get('up') is False)} "
          f"proven dead, {sum(1 for x in s if x.get('up') is None)} could not tell); {len(k)} without a site, {sum(1 for x in k if x.get('url'))} have one after all -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
