"""AGENCY BOT: the nightly run that finds local businesses, checks their websites, scores them, writes a short outreach draft for
the best few and keeps the pipeline (night-1217-agency; owner: "start building the marketing agency to the peak of it ... a full
running bot, and then get the data").

    python tools/agency_bot.py                      the nightly run (same as: python -m agency.bot run)
    python -m agency.bot run --no-network           offline: only the lead files already in the repo, no site checks
    python -m agency.bot sheet                      only your private sheet (drafts + phones) for the leads the Agency tab shows
    python -m agency.bot status                     the pipeline: counts by stage, $ value, the next steps to the first $
    python -m agency.bot mark <lead id> <stage>     record what YOU did: approved, sent, replied, call, won, lost, skipped, dnc
    python -m agency.bot import <file.json>         the Agency tab's Approve / Skip taps (its "Export my decisions" button)

What one run does (safe to schedule every night; a failed source or a dead network never stops it, it uses what it has):
  1. leads    free public sources only: the 16-town list (OpenStreetMap + Overture, tools/web_public/agency/leads/towns/), the county
              lists (research/web_leads/counties/, Overture) and, when the network and duckdb are there, the newest Overture Maps release
              (anonymous S3, downloaded once per monthly release into scratch/overture/). Nothing paid, no login, no API key, no scraping.
  2. dedupe   one row per business: same id, same phone, same own website, or the same name within 150 m
  3. skip     chains, anyone on a do-not-contact list (agency/suppress.txt, the caller portal's never-again list, call opt-outs, numbers
              on the National Do Not Call download when the PC has one) and anyone you marked dnc / lost / won / skipped
  4. sites    a polite check of the best leads' own websites (robots.txt obeyed, the home page once, 600 KB max, 10 s, cached 30 days):
              down? not built for phones? slow? not secure? an old copyright? no page title or description for Google? No website = best
  5. score    tools/lead_value.py's trade value (roofing / HVAC / plumbing first, restaurants last) + how much they need a site + can we
              reach them (phone, public email) -> a 0-150 score, the reasons in plain words, the package from agency/pricebook.json
  6. drafts   for the top few new leads each night (default 10, never more than 30 waiting): an email (when the business lists a public
              email) or a 30-second call opener + voicemail, plus the follow-ups, in the owner's plain voice (the outreach-composer
              skill's rules: one real fact about THEIR business, no flattery, under 120 words, an honest opt-out line)
  7. pipeline new -> drafted -> approved -> sent -> replied -> call -> won / lost (+ skipped, dnc). The bot only ever moves a lead to
              "drafted"; every other step is yours (mark / import). Each lead carries its next step; the run lists the steps to the first $.

It NEVER sends an email or a text, never places a call, never posts, never spends money: there is no mail, SMS or payment code in here.
Every draft waits for your OK and you send it yourself from your own email or phone.

Privacy (the repo and the Pages site are PUBLIC):
  private, git-ignored  data/agency_bot/ (or $AGENCY_BOT_HOME): state.json, leads.json, drafts.json, today.txt (the shops to call as plain text), today.html (your approval sheet with
                        the phones, emails and the full drafts). Never written under tools/web_public (the PC's site would serve it).
  public                tools/web_public/renaissance/agency_bot.json: counts, $ totals, offers, next steps and the top leads by BUSINESS
                        name, town, trade, public website and score only. No phone, email, street address, owner name or draft text:
                        public_problems() checks every string before the file is written, and the write is refused if anything slips.
Stdlib only (duckdb only for the optional fresh Overture pull).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import glob
import html as _html
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from agency import focus as F  # noqa: E402 - one trade near home (agency/focus.json)

VERSION = "1.1"
PRIVATE_DIR = os.environ.get("AGENCY_BOT_HOME") or os.path.join(ROOT, "data", "agency_bot")
PUBLIC_OUT = os.path.join(ROOT, "tools", "web_public", "renaissance", "agency_bot.json")
TOWNS_TOP = os.path.join(ROOT, "tools", "web_public", "agency")
COUNTIES_DIR = os.path.join(ROOT, "research", "web_leads", "counties")
OVERTURE_CACHE = os.path.join(ROOT, "scratch", "overture")
SITE_SCORES = os.path.join(ROOT, "tools", "agency_site_scores.json")
FACTORY_IDS = os.path.join(ROOT, "tools", "site_factory_ids.json")
PRICEBOOK = os.path.join(ROOT, "agency", "pricebook.json")
OFFERS = os.path.join(ROOT, "tools", "web_public", "agency", "offers", "offers.json")
SUPPRESS = os.path.join(ROOT, "agency", "suppress.txt")
CREDIT = "Business data (c) OpenStreetMap contributors (ODbL) and Overture Maps Foundation (CDLA-Permissive-2.0 / ODbL)"
NEVER = ("This bot never sends an email or a text, never calls anyone and never spends money. Every message waits for your OK, "
         "and you send it yourself.")

# the agency's target area (the owner's: within about 40 miles of Frederick, MD; lead 2026-11-20). The box holds the 16 towns of
# tools/web_leads.FREDERICK_AREA, from Hagerstown to Columbia and Rockville.
AREAS = {
    "frederick": {"label": "Frederick, MD area", "center": (39.4143, -77.4105), "bbox": (38.95, -77.95, 39.85, -76.75),
                  "about": "about 35 miles around Frederick: Frederick, Hagerstown, Germantown, Gaithersburg, Rockville, Columbia, "
                           "Ellicott City, Westminster, Mount Airy and the towns between"},
}
AREAS["wide"] = {  # owner 2026-12-26: "constantly have leads" -> about 60 miles, more towns, parts of PA, VA, WV and DC
    "label": "60 miles around Frederick, MD", "center": (39.4143, -77.4105), "bbox": (38.545, -78.535, 40.285, -76.285), "miles": 60,
    "about": "about 60 miles around Frederick: also Baltimore, Washington, Leesburg, Winchester, Martinsburg, Chambersburg, Gettysburg "
             "and Hanover"}
DEFAULT_AREA = "wide"

# ------------------------------------------------------------------------------------------------ pipeline words
STAGES = [  # (id, label, odds of becoming a client: the forecast's weights, ESTIMATES until real calls replace them)
    ("new", "New", 0.02), ("drafted", "Draft ready", 0.03), ("approved", "Approved", 0.05), ("sent", "Sent", 0.06),
    ("replied", "Replied", 0.25), ("call", "Call booked", 0.40), ("won", "Won", 1.0), ("lost", "Lost", 0.0),
    ("skipped", "Skipped", 0.0), ("dnc", "Do not contact", 0.0)]
STAGES.append(("rested", "Stepped back", 0.0))   # waited REST_AFTER_DAYS without your yes or no: makes room, may come back later
STAGE_IDS = [s[0] for s in STAGES]
STAGE_LABEL = {s[0]: s[1] for s in STAGES}
STAGE_ODDS = {s[0]: s[2] for s in STAGES}
OPEN_STAGES = ("new", "drafted", "approved", "sent", "replied", "call")
CLOSED_STAGES = ("won", "lost", "skipped", "dnc")
# what the OWNER may do from each stage (mark / import). "drafted" from approved = take the OK back; from lost / skipped = try again.
ALLOWED = {
    "new": {"drafted", "approved", "skipped", "dnc"},
    "drafted": {"approved", "skipped", "dnc", "sent"},
    "approved": {"sent", "drafted", "skipped", "dnc"},
    "sent": {"replied", "call", "lost", "dnc"},
    "replied": {"call", "won", "lost", "dnc"},
    "call": {"won", "lost", "dnc"},
    "won": set(),
    "lost": {"drafted", "dnc"},
    "skipped": {"drafted", "dnc"},
    "dnc": set(),
    "rested": {"approved", "skipped", "dnc", "sent", "drafted"},
}
# the ONLY moves the bot makes by itself. Everything else (approve, send, reply, call, won, lost) is the owner's.
BOT_MOVES = {(None, "new"), ("new", "drafted"), ("drafted", "drafted"), ("drafted", "rested"), ("rested", "drafted")} | {(s, "dnc") for s in ("new", "drafted", "approved", "sent", "replied", "call")}
FOLLOW_UP_DAYS = (4, 10)          # follow-up 1 on day 4 after "sent", the short close-out on day 10
REST_AFTER_DAYS = 7               # a draft nobody decided on steps back after a week, so the freshest leads are always on top
REST_BACK_DAYS = 60               # a stepped-back lead may be offered again after this long
QUEUE_MAX = 30                    # never more than this many drafts waiting for the owner: the bot stops adding, it never piles up

# ------------------------------------------------------------------------------------------------ small io
def rj(path, default=None):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def wj(path, obj, indent=None):
    """atomic: a half-written file never replaces a good one"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":"))
        fh.write("\n")
    os.replace(tmp, path)
    return path


def wt(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    os.replace(tmp, path)
    return path


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def money(v) -> str:
    try:
        return "${:,.0f}".format(float(v))
    except (TypeError, ValueError):
        return "$0"


# ------------------------------------------------------------------------------------------------ normalising a lead
def phone10(p) -> str:
    d = re.sub(r"\D", "", str(p or ""))
    d = d[1:] if len(d) == 11 and d.startswith("1") else d
    return d if len(d) == 10 and d[0] not in "01" else ""


def fmt_phone(d: str) -> str:
    return f"({d[:3]}) {d[3:6]}-{d[6:]}" if len(d) == 10 else ""


EMAIL_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._%+-]{0,63}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,24}$")
NOT_THEIRS = ("facebook.", "instagram.", "yelp.", "linktr.ee", "doordash.", "grubhub.", "ubereats.", "toasttab.", "google.", "tripadvisor.",
              "nextdoor.", "twitter.", "x.com", "tiktok.", "youtube.", "booksy.", "vagaro.", "styleseat.", "schedulicity.", "square.site",
              "wixsite.", "godaddysites.", "business.site", "mapquest.", "yellowpages.", "bbb.org", "chamberofcommerce.", "opentable.",
              "seamless.", "angi.", "homeadvisor.", "thumbtack.", "houzz.", "porch.", "mindbodyonline.", "fresha.", "glossgenius.")


def host(url: str) -> str:
    h = re.sub(r"^[a-z]+://", "", str(url or "").strip().lower()).split("/")[0].split(":")[0].split("?")[0]
    return h[4:] if h.startswith("www.") else h


def own_site(url: str) -> bool:
    """a real address of their own (not a Facebook / Yelp / booking page)"""
    h = host(url)
    return bool(h) and "." in h and not any(x in h for x in NOT_THEIRS)


def safe_url(url: str) -> str:
    u = str(url or "").strip()
    if not re.match(r"^https?://", u, re.I):
        u = ("https://" + u) if own_site(u) else ""
    return u if re.match(r"^https?://[A-Za-z0-9.-]+(?::\d+)?(?:/[^\s\"'<>]*)?$", u) else ""


def words(name: str) -> list:
    stop = {"the", "and", "of", "llc", "inc", "co", "company", "corp", "ltd", "md", "at", "by", "a", "an", "s"}
    return [w for w in re.findall(r"[a-z0-9]+", str(name or "").lower().replace("'", "")) if w not in stop]


def name_key(name: str) -> str:
    return "".join(words(name))


def meters(lat1, lon1, lat2, lon2) -> float:
    k = math.pi / 180
    x = (lon2 - lon1) * k * math.cos((lat1 + lat2) * k / 2)
    y = (lat2 - lat1) * k
    return 6371000 * math.hypot(x, y)


def in_box(lat, lon, bbox) -> bool:
    s, w, n, e = bbox
    try:
        return s <= float(lat) <= n and w <= float(lon) <= e
    except (TypeError, ValueError):
        return False


def _value():
    from tools import lead_value as V          # the one $ ranking of trades (lead 2026-11-22)
    return V


def norm_lead(raw: dict, source: str) -> dict | None:
    """any of the repo's lead shapes (web_leads, web_leads_overture, web_leads_counties, the fresh Overture pull) -> one shape"""
    if not isinstance(raw, dict):
        return None
    lid, name = str(raw.get("id") or "").strip(), str(raw.get("name") or "").strip()
    if not lid or not name or len(name) > 120:
        return None
    web = raw.get("web") if isinstance(raw.get("web"), dict) else {}
    url = safe_url(raw.get("website") or web.get("url") or "")
    verdict = str(web.get("verdict") or ("has_site" if url else "none"))
    if verdict not in ("none", "has_site", "site_down", "unknown"):
        verdict = "unknown" if url else "none"
    if verdict in ("has_site", "site_down", "unknown") and not own_site(url):
        url, verdict = "", "none"                   # a Facebook page is not a website (web_leads' rule)
    em = str(raw.get("email") or "").strip()
    try:
        lat, lon = float(raw.get("lat")), float(raw.get("lon"))
    except (TypeError, ValueError):
        lat = lon = None
    L = {"id": lid[:60], "name": name[:100], "niche": str(raw.get("niche") or ""), "category": str(raw.get("category") or "")[:60],
         "kind": str(raw.get("kind") or "")[:60], "town": str(raw.get("town") or raw.get("city") or "")[:40],
         "county": str(raw.get("county") or "")[:40], "state": str(raw.get("state") or "MD")[:2],
         "phone10": phone10(raw.get("phone")), "email": em if EMAIL_OK.match(em) else "",
         "street": str(raw.get("street") or "")[:80], "zip": str(raw.get("zip") or "")[:10], "lat": lat, "lon": lon,
         "hours": str(raw.get("hours") or "")[:120], "heat": str(raw.get("heat") or ""), "website": url, "verdict": verdict,
         "web": {k: web.get(k) for k in ("checked", "status", "reason", "checked3", "proof") if web.get(k) not in (None, "")},
         "osm": str(raw.get("osm") or "") if str(raw.get("osm") or "").startswith("https://www.openstreetmap.org/") else "",
         "sources": [source]}
    L["phone"] = fmt_phone(L["phone10"])
    return L


# ------------------------------------------------------------------------------------------------ 1. the sources
def src_towns(area: dict, web_dir: str | None = None) -> tuple:
    """the 16-town list the leads team keeps (agency/leadsfile.py: leads.json + towns/<town>.json)"""
    from agency import leadsfile
    web_dir = web_dir or TOWNS_TOP
    rows = [norm_lead(r, "osm+overture towns") for r in leadsfile.load(web_dir)]
    rows = [r for r in rows if r and (r["lat"] is None or in_box(r["lat"], r["lon"], area["bbox"]))]
    top = rj(os.path.join(web_dir, "leads", "leads.json"), {}) or {}
    return rows, {"id": "towns", "label": "OpenStreetMap + Overture, 16 towns (tools/web_leads.py)", "rows": len(rows),
                  "as_of": str(top.get("fetched") or "")[:10]}


def src_counties(area: dict, folder: str | None = None) -> tuple:
    folder = folder or COUNTIES_DIR
    rows, as_of = [], ""
    for p in sorted(glob.glob(os.path.join(folder, "*.json"))):
        d = rj(p, {}) or {}
        as_of = max(as_of, str(d.get("built") or "")[:10])
        for r in d.get("leads") or []:
            L = norm_lead(r, "overture counties")
            if L and L["lat"] is not None and in_box(L["lat"], L["lon"], area["bbox"]):
                rows.append(L)
    return rows, {"id": "counties", "label": "Overture Maps, county lists (tools/web_leads_counties.py)", "rows": len(rows), "as_of": as_of}


def _cache_name(area: dict, rel: str) -> str:
    """one file per release AND per area: the old 35-mile download must never pass for the 60-mile one"""
    return f"places_{rel}.parquet" if not area.get("miles") else f"places_{rel}_{area['miles']}mi.parquet"


def _ids_before(W, area, cache_dir, rel, network, say) -> set:
    """the ids and phone numbers of the release BEFORE this one: a business that is not in it is new on the map this month (the freshest lead there is).
    Empty set = could not tell, and then nothing is called new."""
    try:
        import duckdb
        have = sorted(x for x in glob.glob(os.path.join(cache_dir, "places_*.parquet"))
                      if x.endswith(_cache_name(area, "")[7:]) and os.path.basename(x) < _cache_name(area, rel))
        if not have and network:
            req = urllib.request.Request("https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?prefix=release/&delimiter=/")
            with urllib.request.urlopen(req, timeout=20) as r:
                rels = sorted(set(re.findall(r"release/(\d{4}-\d\d-\d\d\.\d+)/", r.read(200_000).decode())))
            older = [x for x in rels if x < rel]
            if older:
                have = [_overture_file(W, area, cache_dir, older[-1], say)]
        if not have:
            return set()
        out = set()
        for i, phones in duckdb.connect().execute("SELECT id, phones FROM read_parquet(?)", [have[-1]]).fetchall():
            out.add(str(i))                      # the map renumbers old entries every month: a known phone number is not new either
            out.update(phone10(x) for x in phones or [] if phone10(x))
        return out
    except Exception as e:  # noqa: BLE001
        say(f"  overture: last month's list not reachable ({type(e).__name__}): nothing is marked new")
        return set()


def _overture_file(W, area, cache_dir, rel, say) -> str:
    p = os.path.join(cache_dir, _cache_name(area, rel))
    if os.path.exists(p):
        return p
    say(f"  overture: downloading release {rel} for the area box (once per release)")
    old, plain = W.CACHE, os.path.join(cache_dir, "dl")
    try:
        W.CACHE = plain
        got = W.fetch(rel, bbox=area["bbox"])
    finally:
        W.CACHE = old
    os.replace(got, p)
    return p


def src_overture(area: dict, network: bool = True, cache_dir: str | None = None, say=print) -> tuple:
    """the newest Overture Maps release (monthly) for the area box: anonymous S3 via duckdb, downloaded ONCE per release (cached);
    without duckdb or a network it uses the newest cached download, or skips (the other sources still run)"""
    info = {"id": "overture", "label": "Overture Maps, newest monthly release (overturemaps.org)", "rows": 0, "as_of": ""}
    cache_dir = cache_dir or OVERTURE_CACHE
    try:
        from tools import web_leads_overture as W
    except Exception as e:  # noqa: BLE001 - a missing optional piece skips this source, never the run
        info["skipped"] = f"tools/web_leads_overture.py did not load ({type(e).__name__})"
        return [], info
    path, rel = "", ""
    cached = [x for x in sorted(glob.glob(os.path.join(cache_dir, "places_*.parquet"))) if (f"_{area.get('miles')}mi." in x) == bool(area.get("miles"))]
    try:
        import duckdb  # noqa: F401
        have_duck = True
    except ImportError:
        have_duck = False
    if not have_duck:
        info["skipped"] = "duckdb is not installed (pip install duckdb): the town and county lists were used"
        return [], info
    if network:
        try:
            rel = W.latest_release()
            p = _overture_file(W, area, cache_dir, rel, say)
            path = p
        except Exception as e:  # noqa: BLE001 - S3 busy / offline: the newest cached copy, else skip
            info["note"] = f"newest release not reachable ({type(e).__name__}); using the cached copy"
    if not path and cached:
        path = cached[-1]
        rel = re.sub(r"^places_|(?:_\d+mi)?\.parquet$", "", os.path.basename(path))
    if not path:
        info["skipped"] = "no network and no cached Overture download"
        return [], info
    try:
        places = W.load_places(path)
    except Exception as e:  # noqa: BLE001
        info["skipped"] = f"the Overture file did not read ({type(e).__name__})"
        return [], info
    before = _ids_before(W, area, cache_dir, rel, network, say)
    V = _value()
    rows, dropped = [], {"outside the area": 0, "not a business we sell to": 0, "chain": 0, "closed": 0, "no phone": 0}
    for p in places:
        if p.get("lat") is None or not in_box(p["lat"], p["lon"], area["bbox"]):
            dropped["outside the area"] += 1
            continue
        niche = W.NICHE.get(p.get("cat") or "")
        if not niche or not str(p.get("name") or "").strip() or (p.get("confidence") or 0) < 0.4:
            dropped["not a business we sell to"] += 1
            continue
        if p.get("operating_status") not in (None, "open"):
            dropped["closed"] += 1
            continue
        try:
            chain = W.chainish(p)
        except Exception:  # noqa: BLE001
            chain = bool(p.get("brand_wd"))
        if chain:
            dropped["chain"] += 1
            continue
        ph = next((phone10(x) for x in (p.get("phones") or []) if phone10(x)), "")
        if not ph:
            dropped["no phone"] += 1
            continue
        region = str(p.get("region") or "").replace("US-", "").upper()[:2] or "MD"
        if area.get("miles") and meters(area["center"][0], area["center"][1], p["lat"], p["lon"]) > area["miles"] * 1609.344:
            dropped["outside the area"] += 1
            continue
        site = next((u for u in (p.get("websites") or []) if own_site(u) and W.domain_is_theirs(u, p.get("name"))), "")
        kind = str(p.get("tax") or p.get("cat") or "").replace("_", " ")
        raw = {"id": "ovt-" + str(p["id"])[:24], "name": str(p["name"]).strip(), "niche": {"gym": "fitness", "trades": "contractor"}.get(niche, niche),
               "category": kind, "kind": "overture=" + str(p.get("cat")), "town": str(p.get("town") or "").title()[:40], "state": region,
               "phone": ph, "street": str(p.get("street") or "").strip(), "zip": (re.match(r"\d{5}", str(p.get("zip") or "")) or [""])[0],
               "lat": round(p["lat"], 6), "lon": round(p["lon"], 6), "website": site,
               "web": {"verdict": "unknown" if site else "none", "src": "overture " + rel}}
        if site and V.trade(raw)[0] < 6:
            continue                       # a working-looking site in a low-ticket trade is not worth a check or a call
        L = norm_lead(raw, "overture " + rel)
        if L:
            L["conf"] = round(float(p.get("confidence") or 0), 2)
            L["new_on_map"] = bool(before) and str(p["id"]) not in before and ph not in before
            rows.append(L)
    info.update({"rows": len(rows), "as_of": rel[:10], "release": rel, "dropped": dropped, "places": len(places)})
    return rows, info


# ------------------------------------------------------------------------------------------------ 2. dedupe
VERDICT_RANK = {"site_down": 3, "has_site": 2, "unknown": 1, "none": 0}


def _richness(L: dict) -> tuple:
    return (bool(L["web"].get("checked")), bool(L["phone10"]), bool(L["email"]), bool(L["street"]), bool(L["hours"]), len(L["sources"]))


def merge(a: dict, b: dict) -> dict:
    """one business seen twice: the richer row wins, the other fills its gaps; a website anywhere means they have one"""
    base, other = (a, b) if _richness(a) >= _richness(b) else (b, a)
    out = dict(base)
    for k in ("phone10", "phone", "email", "street", "zip", "hours", "category", "town", "county", "osm", "niche"):
        if not out.get(k) and other.get(k):
            out[k] = other[k]
    if out["lat"] is None and other["lat"] is not None:
        out["lat"], out["lon"] = other["lat"], other["lon"]
    # the website verdict: a checked verdict beats an unchecked one, then site_down > has_site > unknown > none
    ka = (bool(base["web"].get("checked")), VERDICT_RANK.get(base["verdict"], 0))
    kb = (bool(other["web"].get("checked")), VERDICT_RANK.get(other["verdict"], 0))
    if kb > ka or (not out["website"] and other["website"] and other["verdict"] != "none"):
        out["verdict"], out["website"], out["web"] = other["verdict"], other["website"], dict(other["web"])
    out["new_on_map"] = bool(base.get("new_on_map")) and bool(other.get("new_on_map"))      # an older list already had it: not new
    out["sources"] = sorted(set(base["sources"]) | set(other["sources"]))
    out["also"] = sorted(set(base.get("also") or []) | set(other.get("also") or []) | ({other["id"]} - {out["id"]}))
    return out


def dedupe(rows: list) -> tuple:
    """(unique rows, how many were folded in). Keys: id, phone, own website host, the same name within 150 m."""
    out, by_key, merged = [], {}, 0
    grid = {}

    def cell(lat, lon):
        return (int(lat * 200), int(lon * 200))            # ~550 m cells

    for L in rows:
        if not L:
            continue
        keys = ["id:" + L["id"]]
        if L["phone10"]:
            keys.append("ph:" + L["phone10"])
        if L["website"] and own_site(L["website"]):
            keys.append("web:" + host(L["website"]))
        hit = next((by_key[k] for k in keys if k in by_key), None)
        if hit is None and L["lat"] is not None:
            nk = name_key(L["name"])
            c = cell(L["lat"], L["lon"])
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for i in grid.get((c[0] + dx, c[1] + dy), []):
                        o = out[i]
                        if o is not None and o["lat"] is not None and len(nk) >= 4 and (nk == name_key(o["name"]) or (
                                len(nk) >= 8 and (nk in name_key(o["name"]) or name_key(o["name"]) in nk))) \
                                and meters(L["lat"], L["lon"], o["lat"], o["lon"]) <= 150:
                            hit = i
                            break
                    if hit is not None:
                        break
                if hit is not None:
                    break
        if hit is None:
            out.append(L)
            i = len(out) - 1
        else:
            merged += 1
            out[hit] = merge(out[hit], L)
            i, L = hit, out[hit]
        for k in keys + ["id:" + L["id"]] + (["ph:" + L["phone10"]] if L["phone10"] else []) + \
                (["web:" + host(L["website"])] if L["website"] and own_site(L["website"]) else []):
            by_key[k] = i
        if L["lat"] is not None:
            grid.setdefault(cell(L["lat"], L["lon"]), []).append(i)
    return [L for L in out if L is not None], merged


# ------------------------------------------------------------------------------------------------ 3. who we never contact
def blocklists(suppress_path: str = SUPPRESS, home: str | None = None) -> dict:
    """every do-not-contact list the repo knows (all private, git-ignored, on the PC): agency/suppress.txt + saved Agency-page
    exports, the caller portal's never-again list + email opt-outs, the call opt-outs and the registry-listed numbers"""
    out = {"ids": set(), "phones": set(), "names": set(), "domains": set(), "registry": None}
    try:
        from agency import leads as AL
        s = AL.suppression(suppress_path)
        for k in ("ids", "phones", "names", "domains"):
            out[k] |= set(s.get(k) or ())
    except Exception:  # noqa: BLE001 - the list is optional
        pass
    if home:
        os.environ.setdefault("OLYMPUS_HOME", home)
    try:
        from agency import portal as AP
        out["ids"] |= set(AP.never_ids())
    except Exception:  # noqa: BLE001
        pass
    calls = os.path.join(ROOT, "agency", "calls", "out")
    for fn, key in (("optouts.json", "phones"), ("dnc_checked.json", "numbers")):
        d = (rj(os.path.join(calls, fn), {}) or {}).get(key) or {}
        if isinstance(d, dict):
            d = [p for p, v in d.items() if isinstance(v, dict) and v.get("dnc") == "listed"]
        out["phones"] |= {phone10(p) for p in d if phone10(p)}
    try:
        from agency import dnc_scrub as D
        meta, numbers = D.load_registry()
        if numbers:
            out["registry"] = {"date": str(meta.get("downloaded") or ""), "numbers": numbers}
    except Exception:  # noqa: BLE001
        pass
    return out


CHAIN_WORDS = re.compile(r"^(domino'?s|mcdonald'?s|subway|starbucks|dunkin'?|pizza hut|papa john'?s|wendy'?s|burger king|taco bell|"
                         r"chick-fil-a|jiffy lube|valvoline|midas|meineke|firestone|goodyear|pep boys|great clips|supercuts|sport clips|"
                         r"planet fitness|anytime fitness|orangetheory|h&r block|jackson hewitt|state farm|allstate|geico|"
                         r"7-eleven|cvs|walgreens|rite aid|aspen dental|bright now|massage envy|european wax|the joint)\b", re.I)


def excluded(L: dict, blocks: dict, state: dict) -> str:
    """'' = keep, else the reason (never shown with the business: counts only)"""
    st = (state.get("leads") or {}).get(L["id"]) or {}
    if st.get("stage") in ("dnc",):
        return "do not contact"
    if CHAIN_WORDS.search(L["name"]):
        return "chain"
    if L["id"] in blocks["ids"] or any(a in blocks["ids"] for a in L.get("also") or []):
        return "do not contact"
    if L["phone10"] and L["phone10"] in blocks["phones"]:
        return "do not contact"
    if L["name"].lower() in blocks["names"] or (L["website"] and host(L["website"]) in blocks["domains"]):
        return "do not contact"
    reg = blocks.get("registry")
    if reg and L["phone10"] and L["phone10"] in reg["numbers"].get(L["phone10"][:3], ()):
        return "do not contact"
    if not L["phone10"] and not L["email"]:
        return "no way to reach them"
    return ""


# ------------------------------------------------------------------------------------------------ 4. the website check
SITE_UA = "Mozilla/5.0 (compatible; OLYMPUS-agency-sitecheck/1.0; one home-page check)"
ROBOT_NAME = "OLYMPUS-agency"
SITE_CAP = 600_000
SITE_TTL_DAYS = 30
FRESH_FOR_DRAFT_DAYS = 7         # a "your site didn't load" line needs a check from this week
UP_CODES = {200, 202, 203}
BLOCKS_ROBOTS = {401, 403, 406, 409, 429, 503}


def site_facts(final_url: str, status: int, body: bytes, secs: float, now_year: int) -> dict:
    """pure: the technical facts of one home page, in plain words (never any text of the page, a name, an email or a phone)"""
    from agency import redesign_score as RS
    base = RS.score(final_url, status, body[:SITE_CAP + 1], secs, now_year)
    low = body[:SITE_CAP].decode("utf-8", "replace").lower()
    issues = []
    for w in base["why"]:
        issues.append({"not secure (http)": "not secure (the browser shows 'Not secure')",
                       "not mobile-friendly": "not built for phones (no mobile layout)",
                       "heavy page": "a heavy page (slow on a phone)",
                       "old code": "old code (jQuery 1, Flash or frames)"}.get(w, w))
    seo = 0
    title = re.search(r"<title[^>]*>(.*?)</title>", low, re.S)
    if not title or len(re.sub(r"\s+", " ", title.group(1)).strip()) < 4:
        seo += 2
        issues.append("no page title for Google")
    if not re.search(r"<meta[^>]+name=[\"']?description[\"']?[^>]+content=[\"'][^\"']{20,}", low) and \
            not re.search(r"<meta[^>]+content=[\"'][^\"']{20,}[\"'][^>]+name=[\"']?description", low):
        seo += 1
        issues.append("no description for Google")
    if not re.search(r"<h1[\s>]", low):
        seo += 1
        issues.append("no main heading")
    if not re.search(r"href=[\"']tel:", low):
        seo += 1
        issues.append("no tap-to-call button")
    need = min(10, base["score"] + seo)
    return {"up": True, "status": status, "https": base["https"], "secs": base["secs"], "issues": issues, "need": need,
            "viewport": "not built for phones (no mobile layout)" not in issues}


def _robots_ok(url: str, timeout: float = 8) -> bool:
    parts = urllib.parse.urlsplit(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        req = urllib.request.Request(f"{parts.scheme}://{parts.netloc}/robots.txt", headers={"User-Agent": SITE_UA})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status >= 400:
                return True
            rp.parse(r.read(200_000).decode("utf-8", "replace").splitlines())
    except Exception:  # noqa: BLE001 - no robots.txt = allowed
        return True
    return rp.can_fetch(ROBOT_NAME, url) and rp.can_fetch("*", url)


def _get_page(url: str, timeout: float = 10.0):
    t0 = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": SITE_UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as r:      # GET only, no cookies kept, no form, no second page
        body = r.read(SITE_CAP + 1)
        return r.geturl(), r.status, body, time.time() - t0


def dns_gone(name: str, ask=None) -> bool | None:
    """does the address really not exist? Two public DNS services must both say so (True). None = could not tell. One machine's own
    lookup is not proof: on 2026-12-26 the cloud's lookup failed for live sites and the bot called them down."""
    def _ask(base):
        req = urllib.request.Request(f"{base}?name={urllib.parse.quote(name)}&type=A", headers={"accept": "application/dns-json"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read(50_000))
    said = []
    for base in ("https://dns.google/resolve", "https://cloudflare-dns.com/dns-query"):
        try:
            d = (ask or _ask)(base) if ask is None else ask(base, name)
        except Exception:  # noqa: BLE001
            return None
        st, has = d.get("Status"), any(a.get("type") in (1, 5, 28) for a in d.get("Answer") or [])
        if st == 0 and has:
            return False
        said.append(st in (0, 3) and not has)
    return True if all(said) else None


def _not_there(url: str, out: dict) -> dict:
    gone = dns_gone(host_full(url))
    if gone is True:
        return {**out, "up": False, "status": "dns", "why": "the address no longer points to a website"}
    return {**out, "up": None, "status": "dns", "why": "could not reach it from here"}


def host_full(url: str) -> str:
    return (urllib.parse.urlsplit(url).hostname or "").lower()


def check_site(url: str, today: dt.date, get=_get_page, robots=_robots_ok) -> dict:
    """one polite look at a home page -> {"up": bool|None, ...}; up None = could not tell (never claimed as down)"""
    u = safe_url(url)
    out = {"checked": today.isoformat(), "url": u}
    if not u:
        return {**out, "up": None, "why": "no usable address"}
    home = urllib.parse.urlunsplit(urllib.parse.urlsplit(u)._replace(path="/", query="", fragment=""))
    try:
        if not robots(home):
            return {**out, "up": None, "why": "robots.txt asks tools not to look"}
        final, st, body, secs = get(home)
    except urllib.error.HTTPError as e:
        if e.code in BLOCKS_ROBOTS:
            return {**out, "up": True, "status": e.code, "issues": [], "need": 0, "why": "the site turns away tools (it is up)"}
        return {**out, "up": False, "status": e.code, "why": f"the home page answered error {e.code}"}
    except urllib.error.URLError as e:
        r = str(getattr(e, "reason", e))
        if "Name or service not known" in r or "getaddrinfo" in r or "nodename nor servname" in r or "No address associated" in r:
            return _not_there(home, out)
        return {**out, "up": None, "status": type(getattr(e, "reason", e)).__name__, "why": "could not reach it from here"}
    except Exception as e:  # noqa: BLE001 - timeout / reset: not proof the site is down
        return {**out, "up": None, "status": type(e).__name__, "why": "could not reach it from here"}
    if st not in UP_CODES:
        return {**out, "up": None, "status": st, "why": f"answered {st}"}
    facts = site_facts(final, st, body, secs, today.year)
    if PARKED_RX.search(body[:SITE_CAP].decode("utf-8", "replace")):
        return {**out, "up": False, "status": st, "why": "a parked or 'coming soon' page, not a working site"}
    return {**out, **facts}


PARKED_RX = re.compile(r"domain (?:name )?(?:is|may be) for sale|buy this domain|this domain is parked|domain parking|"
                       r"website (?:is )?coming soon|site (?:is )?under construction|account (?:has been )?suspended", re.I)


def seed_cache() -> dict:
    """tools/agency_site_scores.json (agency/redesign_score.py, public technical facts) by lead id -> the bot's cache shape"""
    d = (rj(SITE_SCORES, {}) or {}).get("scores") or {}
    out = {}
    for lid, s in d.items():
        if not isinstance(s, dict):
            continue
        if s.get("down") or s.get("unclear"):
            out["id:" + lid] = {"checked": s.get("checked", ""), "up": None, "why": "; ".join(s.get("why") or [])}   # an old 'down' is re-checked, never trusted
        else:
            out["id:" + lid] = {"checked": s.get("checked", ""), "up": True, "need": min(10, int(s.get("score") or 0)),
                                "issues": [str(w) for w in s.get("why") or []], "https": s.get("https"), "secs": s.get("secs")}
    return out


def apply_check(L: dict, c: dict):
    """fold one check into the lead (verdict + issues)"""
    if not c:
        return
    L["check"] = c
    if c.get("up") is True:
        L["verdict"] = "has_site"
    elif c.get("up") is False:
        L["verdict"] = "site_down"
    elif L["verdict"] == "site_down" and not _fresh(L["web"].get("checked3") or L["web"].get("checked"), c.get("checked"), FRESH_FOR_DRAFT_DAYS):
        L["verdict"] = "unknown"        # an old 'down' we could not confirm: never claim it in a draft


def _fresh(day: str | None, today: str | None, days: int) -> bool:
    try:
        return (dt.date.fromisoformat(str(today)[:10]) - dt.date.fromisoformat(str(day)[:10])).days <= days
    except ValueError:
        return False


# ------------------------------------------------------------------------------------------------ 4b. "no website" double-check
GUESS_TTL_DAYS = 30
LEGAL = {"llc", "inc", "co", "corp", "company", "ltd", "pllc", "pc", "pa", "dds", "md", "llp"}
PHONE_IN_PAGE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?([2-9]\d{2})\)?[\s.-]?([2-9]\d{2})[\s.-]?(\d{4})(?!\d)")


def guess_domains(name: str) -> list:
    """the .com addresses a small business most often uses: the whole name (without, then with 'and'), then the first two words.
    Initials stay ('A & K Heating' -> akheating...)."""
    toks = re.findall(r"[a-z0-9]+", str(name or "").lower().replace("&", " and ").replace("'", "").replace("\u2019", ""))
    toks = [t for t in toks if t not in LEGAL]
    if toks[:1] == ["the"]:
        toks = toks[1:]
    no_and = [t for t in toks if t != "and"]
    short, core = [], [t for t in no_and if t not in ("at", "of", "by", "on", "in", "for")]
    for t in core[:-1]:                           # the shortest front part that is a real name: 'A & K Heating' -> akheating
        short.append(t)
        if len(short) >= 2 and len("".join(short)) >= 6:
            break
    out = []
    for parts in (no_and, toks, short if 2 <= len(short) < len(core) else []):
        j = "".join(parts)
        if 5 <= len(j) <= 40 and not j.isdigit():
            out.append(j + ".com")
    return list(dict.fromkeys(out))[:3]


def page_phones(text: str) -> set:
    return {a + b + c for a, b, c in PHONE_IN_PAGE.findall(text or "")}


def verify_guess(L: dict, today: dt.date, get=_get_page, robots=_robots_ok) -> dict:
    """try the likely domains; a guess counts as THEIR site only when its home page shows their phone number, or their full name and
    their town (never a same-name business in another state). -> {"checked", "url", "how"} (url '' = none found)"""
    out = {"checked": today.isoformat(), "url": "", "how": ""}
    for dom in guess_domains(L["name"]):
        for scheme in ("https", "http"):
            u = f"{scheme}://{dom}/"
            try:
                if not robots(u):
                    break
                final, st, body, secs = get(u)
            except urllib.error.HTTPError:
                break
            except urllib.error.URLError as e:
                r = str(getattr(e, "reason", e))
                if "Name or service not known" in r or "getaddrinfo" in r or "nodename nor servname" in r or "No address associated" in r:
                    break                          # the name does not exist: no http retry
                continue
            except Exception:  # noqa: BLE001
                continue
            if st not in UP_CODES:
                break
            text = body[:SITE_CAP].decode("utf-8", "replace")
            if PARKED_RX.search(text):
                break
            low = text.lower()
            title = re.search(r"<title[^>]*>(.*?)</title>", low, re.S)
            named = bool(title) and len(name_key(L["name"])) >= 6 and name_key(L["name"]) in name_key(title.group(1))
            if L["phone10"] and L["phone10"] in page_phones(re.sub(r"<[^>]+>", " ", text) + " " + " ".join(re.findall(r'tel:([^"\'>]+)', text))):
                how = "their phone number is on the page"
            elif named and L["town"] and L["town"].lower() in low:
                how = "their name and town are on the page"
            else:
                break
            facts = site_facts(final, st, body, secs, today.year)
            return {**out, "url": final.split("#")[0], "how": how, "facts": facts}
    return out


# ------------------------------------------------------------------------------------------------ 5. score
TRADE_WORDS = {  # value label -> (plural, one business, what their customers look for first: short, third person)
    "roofing": ("roofers", "roofer", "photos of past jobs and a quick way to get a quote"),
    "HVAC": ("heating and cooling companies", "HVAC company", "a phone number and the area they cover"),
    "plumbing": ("plumbers", "plumber", "a phone number and the area they cover"),
    "electrical": ("electricians", "electrician", "the jobs they take and a quick way to get a quote"),
    "solar": ("solar installers", "solar company", "what a system costs and a way to book a visit"),
    "remodeling / trades": ("contractors", "contractor", "photos of past work and a quick way to get a quote"),
    "landscaping": ("landscapers", "landscaper", "photos of their work and the area they cover"),
    "home services": ("local service companies", "service company", "what they do and how to book"),
    "auto": ("auto shops", "shop", "what they fix, their hours and a phone number"),
    "dental": ("dental offices", "dentist", "whether they take new patients and which insurance"),
    "health (medical-adjacent)": ("practices", "practice", "how to book a first visit and the hours"),
    "professional": ("offices", "office", "what they help with and how to set up a first call"),
    "fitness": ("gyms and studios", "studio", "class times and how to try a first class"),
    "beauty": ("salons and barbers", "salon", "prices, photos of the work and how to book"),
    "health": ("practices", "practice", "how to book and the hours"),
    "retail": ("shops", "shop", "the hours and what they carry"),
    "restaurant / food": ("restaurants", "restaurant", "the menu, today's hours and a number to order"),
}


def a_an(word: str) -> str:
    w = str(word or "").strip()
    return ("an " if re.match(r"(?:[aeio]|u(?!ni|s[eu])|hvac\b|hour|honest)", w, re.I) else "a ") + w


def trade_of(L: dict) -> tuple:
    v, label = _value().trade({"category": L.get("category"), "kind": L.get("kind"), "name": L.get("name"), "niche": L.get("niche")})
    if label not in TRADE_WORDS:
        label = {"contractor": "remodeling / trades", "trades": "remodeling / trades", "food": "restaurant / food", "gym": "fitness",
                 "pro": "professional", "services": "home services"}.get(label, "home services")
    return v, label


def need_of(L: dict) -> tuple:
    """(points, site word, plain issues): how much they need what we sell. No website at all = the best lead."""
    v, c = L["verdict"], L.get("check") or {}
    if v == "none":
        return 30, "none", ["no website"]
    if v == "site_down":
        return 25, "down", [c.get("why") or (L["web"].get("reason") or "the website did not load").replace("_", " ")]
    if v == "has_site" and c.get("up") is True:
        n = int(c.get("need") or 0)
        iss = list(c.get("issues") or [])
        if n >= 5:
            return 12 + n, "weak", iss
        return (6 if n >= 3 else 0), ("dated" if n >= 3 else "ok"), iss
    return 4, "unknown", []


def score(L: dict) -> tuple:
    """(score, plain reasons; about 20-165): trade $ value + how much they need a site + can we reach them + how close"""
    v, label = trade_of(L)
    pts, site, issues = need_of(L)
    s = v * 10 + pts
    why = []
    if site == "none":
        why.append("No website: people who search for " + a_an(TRADE_WORDS[label][1]) + " on their phone find a competitor first")
    elif site == "down":
        why.append("Their website did not load (" + issues[0] + "): they paid for a site once and lost it")
    elif site in ("weak", "dated"):
        why.append("Their website needs work: " + ", ".join(issues[:3]))
    elif site == "unknown":
        why.append("Has a website we could not check yet")
    else:
        why.append("Has a working website: a Google profile and reviews offer, not a new site")
    if v >= 8:
        why.append(f"High-ticket trade ({label}): one job pays for the site")
    elif v >= 6:
        why.append(f"Good trade for us ({label})")
    if L["phone10"]:
        s += 10
        why.append("A phone number to call")
    if L["email"]:
        s += 6
        why.append("A public business email")
    if re.match(r"\d+\w?\s+\S+", L["street"] or ""):
        s += 4
        why.append("A real storefront")
    if L["hours"]:
        s += 3
        why.append("Opening hours listed (open and active)")
    if L.get("new_on_map"):
        s += 6
        why.insert(1, "Newly listed on the map this month")
    if (L.get("conf") or 1) < 0.6:
        s -= 12                            # the map itself is not sure this business still exists
        why.append("The map is not fully sure they are still open: one quick look first")
    mi = L.get("miles")
    if mi is not None:
        s += 6 if mi <= 10 else 4 if mi <= 20 else 2 if mi <= 30 else 0
        if mi <= 20:
            why.append(f"Close by: about {round(mi)} miles from the center of the area")
    if len(L.get("sources") or []) >= 2:
        s += 2
        why.append("Listed on more than one map (a real, active business)")
    return min(200, s), why


def rank_key(L: dict) -> tuple:
    """best first: score, then closer, then a stable shuffle (a name starting with 'A' gets no head start)"""
    import zlib
    return (-L["score"], L.get("miles") if L.get("miles") is not None else 999, zlib.crc32(L["id"].encode()))


def book() -> dict:
    b = rj(PRICEBOOK, {}) or {}
    pk = {p["id"]: p for p in b.get("packages") or [] if isinstance(p, dict) and p.get("id")}
    return {"packages": pk, "deposit_pct": b.get("deposit_pct", 50), "no_upfront": b.get("no_upfront") or {"monthly": 149, "months": 12}}


def package_for(L: dict, bk: dict) -> dict:
    """no site / down / weak -> Starter site; a working site -> Call engine (Google profile + reviews); the focus trade (agency/focus.json) always
    gets the Call engine, the one offer of its kit. Prices: agency/pricebook.json"""
    site = L.get("site") or need_of(L)[1]
    pid = "callengine" if L.get("focus") or site in ("ok", "dated", "unknown") and L["verdict"] == "has_site" else "starter"
    p = bk["packages"].get(pid) or {"name": "Starter site", "setup": 1500, "monthly": 79}
    return {"id": pid, "name": p.get("name"), "setup": int(p.get("setup") or 0), "monthly": int(p.get("monthly") or 0),
            "first_year": int(p.get("setup") or 0) + 12 * int(p.get("monthly") or 0)}


# ------------------------------------------------------------------------------------------------ 6. drafts in the owner's voice
SLOP = [  # the outreach-composer skill's slop test: phrases that read as a machine or a mail merge (any hit = rewrite)
    "hope this finds you", "hope this email finds", "hope you're doing well", "hope you are doing well", "just checking in",
    "just following up", "touch base", "circle back", "reach out", "leverage", "synergy", "game-changer", "game changer", "elevate",
    "unlock", "seamless", "cutting-edge", "cutting edge", "state-of-the-art", "next level", "online presence", "digital age",
    "digital landscape", "i came across", "i stumbled", "amazing", "awesome", "incredible", "love what you", "impressed",
    "great business", "dear sir", "to whom it may concern", "as an ai", "revolutioniz", "skyrocket", "dominate", "guarantee",
    "limited time", "act now", "100%", "best in class", "world-class", "solutions", "empower", "transform your", "in today's",
    "kindly", "please do not hesitate", "don't hesitate", "valued", "esteemed", "!", "\u2014"]


def slop_problems(text: str) -> list:
    t = str(text or "").lower()
    return [p for p in SLOP if p in t]


def sender(cfg: dict) -> dict:
    a = (cfg or {}).get("agency") or {}
    ph = set((cfg or {}).get("_placeholders") or [])

    def val(k, fallback):
        v = str(a.get(k) or "").strip()
        return fallback if (not v or f"agency.{k}" in ph or v.upper().startswith("YOUR ") or "example.com" in v or "555-01" in v) else v
    first = val("your_name", "").split()[0] if val("your_name", "") else "[your first name]"
    ready = all(val(k, "") for k in ("name", "your_name", "email", "postal_address"))
    return {"first": first, "agency": val("name", "[your agency name]"), "phone": val("phone", "[your phone]"),
            "email": val("email", "[your email]"), "postal": val("postal_address", "[your postal address]"), "ready": ready}


def _site_line(L: dict) -> str:
    """the one real fact about THEIR business (the hook), honest and checkable"""
    site, c = L.get("site"), L.get("check") or {}
    dom = host(L["website"])
    if site == "none":
        return f"I looked up {L['name']} and couldn't find a website, only the map listing."
    if site == "down":
        when = c.get("checked") or L["web"].get("checked3") or L["web"].get("checked") or ""
        why = c.get("why") or "it didn't load"
        return f"I tried {dom} on {_day_words(when)} and it didn't load for me ({why})."
    iss = [i for i in (c.get("issues") or []) if not i.startswith("no tap-to-call")][:2] or list(c.get("issues") or [])[:1]
    if site in ("weak", "dated") and iss:
        return f"I opened {dom} on my phone. A couple of things stood out: " + " and ".join(iss) + "."
    return f"I had a look at {dom} and the Google listing for {L['name']}."


def _day_words(ymd: str) -> str:
    try:
        d = dt.date.fromisoformat(str(ymd)[:10])
        return d.strftime("%B ") + str(d.day)
    except ValueError:
        return "this week"


def draft_for(L: dict, cfg: dict, bk: dict, today: dt.date) -> dict:
    """the outreach for one lead: channel, subject, message 1, follow-ups, a call opener + voicemail. Pure (tests run it)."""
    me = sender(cfg)
    v, label = trade_of(L)
    plural, one, wants = TRADE_WORDS[label]
    pk = L.get("package") or package_for(L, bk)
    town = L["town"] or "your area"
    hook = _site_line(L)
    nu = bk.get("no_upfront") or {"monthly": 149, "months": 12}
    channel = "email" if L["email"] else "call"
    if pk["id"] == "starter":
        ask = f"I build simple, fast websites for {plural} around {town}. Want me to put together a free sample homepage for {L['name']} so you can see it first? It's free to look at."
        price = (f"If it helps, here's what it costs: {money(pk['setup'])} to build it (up to 5 pages, your own domain, tap-to-call, works on phones) "
                 f"and {money(pk['monthly'])} a month for hosting and small changes. Or {money(nu.get('monthly', 149))} a month with nothing upfront.")
        subject = {"none": f"website for {L['name']}", "down": f"{host(L['website']) or 'your website'} isn't loading",
                   "weak": f"your website on a phone", "dated": f"your website on a phone"}.get(L.get("site"), f"website for {L['name']}")
    else:
        ask = (f"What I help {plural} with is the Google map listing: photos, posts, and asking every customer for a review, so more people "
               f"call you instead of the next {one} down the list. Would a short, free check of your listing be useful?")
        price = (f"It's {money(pk['setup'])} to set up and {money(pk['monthly'])} a month after that (3 months minimum), and I send you a "
                 f"one-page report every month: calls, reviews and map views.")
        subject = f"{L['name']} on Google Maps"
    m1 = (f"Hi,\n\n{hook} When someone nearby needs {a_an(one)}, they search on their phone and call the first one that shows {wants}."
          f"\n\n{ask}\n\nThanks,\n{me['first']}\n{me['agency']} \u00b7 {me['phone']}")
    f1 = (f"Hi,\n\nOne more note about {L['name']}. {price}\n\nIf you'd like the free {'sample' if pk['id'] == 'starter' else 'check'} first, just reply \"yes\" and I'll send it over this week."
          f"\n\nThanks,\n{me['first']}")
    f2 = (f"Hi,\n\nI'll leave it here so I don't fill your inbox. If you ever want that free sample homepage for {L['name']}, reply any time "
          f"and I'll put it together.\n\nThanks,\n{me['first']}")
    if pk["id"] != "starter":
        f2 = (f"Hi,\n\nI'll leave it here so I don't fill your inbox. If you ever want that free check of your Google listing, reply any time."
              f"\n\nThanks,\n{me['first']}")
    footer = (f"\n\n--\n{me['agency']}, {me['postal']}\nThis is a sales email. Reply \"no\" and I won't email you again.")
    local = ", I'm local here" if (L.get("miles") is not None and L["miles"] <= 25) else ""
    opener = (f"Hi, is this the owner of {L['name']}? This is {me['first']} with {me['agency']}{local}. Quick one: "
              + hook + f" I build fast websites for {plural}, and I can make you a free sample homepage to look at. "
              f"Can I email it to you?") if pk["id"] == "starter" else (
              f"Hi, is this the owner of {L['name']}? This is {me['first']} with {me['agency']}{local}. I help {plural} get more calls "
              f"from Google Maps: photos, posts and reviews. Could I email you a short, free check of your listing?")
    voicemail = (f"Hi, this is {me['first']} with {me['agency']}. I'd like to send you a free sample homepage for {L['name']}, no cost. "
                 f"Call me back at {me['phone']}. Thanks." if pk["id"] == "starter" else
                 f"Hi, this is {me['first']} with {me['agency']}. I'd like to send you a free check of your Google listing for {L['name']}. "
                 f"Call me back at {me['phone']}. Thanks.")
    msgs = [{"n": 1, "day": 0, "angle": "the fact about their site + a free sample", "subject": subject, "body": m1 + footer},
            {"n": 2, "day": FOLLOW_UP_DAYS[0], "angle": "what it costs, plainly", "subject": "re: " + subject, "body": f1 + footer},
            {"n": 3, "day": FOLLOW_UP_DAYS[1], "angle": "a clean close-out", "subject": "re: " + subject, "body": f2 + footer}]
    words_m1 = len(re.findall(r"\S+", m1))
    problems = sorted({p for m in msgs for p in slop_problems(m["body"])} | set(slop_problems(opener + " " + voicemail)))
    return {"id": L["id"], "made": today.isoformat(), "channel": channel, "to_email": L["email"], "phone": L["phone"],
            "messages": msgs, "call": {"opener": opener, "voicemail": voicemail}, "words_m1": words_m1,
            "ready_to_send": me["ready"] and not problems and words_m1 <= 120,
            "not_ready_why": ([] if me["ready"] else ["your name, agency name, email and postal address are not in agency/config.json yet (CAN-SPAM)"])
            + (["slop: " + ", ".join(problems)] if problems else []) + (["message 1 is over 120 words"] if words_m1 > 120 else []),
            "before_you_send": ["Search the business name on Google (10 seconds): if they already have a site, tap Skip."]
            + (["Dial by hand during business hours; check the number against the Do Not Call list first (python -m agency.dnc_scrub)."]
               if channel == "call" else ["Send it from your own email account, one at a time."])}


# ------------------------------------------------------------------------------------------------ 7. the pipeline
def new_state() -> dict:
    return {"v": 1, "kind": "olympus-agency", "private": True, "about": "AGENCY BOT pipeline (agency/bot.py). PRIVATE: never publish.",
            "leads": {}, "runs": []}


def move(state: dict, lid: str, to: str, actor: str = "owner", note: str = "", t: str | None = None) -> tuple:
    """(ok, why). The bot may only add a lead (new) and draft it; every other move is the owner's and must be allowed."""
    if to not in STAGE_IDS:
        return False, f"unknown stage '{to}' (use one of: {', '.join(STAGE_IDS)})"
    leads = state.setdefault("leads", {})
    e = leads.get(lid)
    frm = e.get("stage") if e else None
    if actor == "bot":
        if (frm, to) not in BOT_MOVES:
            return False, f"the bot may not move a lead from {frm} to {to}"
    elif frm is None:
        if to not in ("approved", "skipped", "dnc", "sent", "replied", "call", "won", "lost"):
            return False, "that lead is not in the pipeline yet"
    elif to != frm and to not in ALLOWED.get(frm, set()):
        return False, f"{STAGE_LABEL.get(frm, frm)} -> {STAGE_LABEL[to]} is not a step (from {STAGE_LABEL.get(frm, frm)}: " \
                      f"{', '.join(sorted(ALLOWED.get(frm, set()))) or 'nothing, it is final'})"
    t = t or now_iso()
    if e is None:
        e = leads[lid] = {"stage": to, "since": t, "first_seen": t, "history": []}
    if to != frm or actor == "bot":
        e["history"] = (e.get("history") or [])[-40:] + [[t, frm, to, actor] + ([note[:200]] if note else [])]
    if to != frm:
        e["stage"], e["since"] = to, t
        if to == "sent":
            e["sent"] = t
    return True, ""


def seed_from_public(state: dict, path: str) -> int:
    """a fresh machine (a cloud run has no private folder) picks the pipeline up from the last PUBLIC file instead of starting over:
    the waiting drafts and the top leads' stages, by business only. Your later steps (sent, replied, won) live where you mark them."""
    doc = rj(path, {}) or {}
    if doc.get("kind") != "agency-bot" or state.get("leads"):
        return 0
    n, back = 0, {str(r[0]) for r in doc.get("rested") or [] if isinstance(r, list) and r}      # these rows know the day and why
    for it in list(doc.get("queue") or []) + [t for t in doc.get("top") or [] if t.get("stage") not in (None, "pool")]:
        lid, stg = str(it.get("id") or ""), str(it.get("stage") or "")
        if not lid or stg not in STAGE_IDS or lid in back or lid in state.setdefault("leads", {}):
            continue
        t = (str(it.get("made") or doc.get("day") or "")[:10] or dt.date.today().isoformat()) + "T00:00:00Z"
        state["leads"][lid] = {"stage": stg, "since": t, "first_seen": t, "history": [[t, None, stg, "seed", "from the last public file"]],
                               "biz": {k: it.get(k) for k in ("name", "town", "trade", "site", "score", "website")}}
        n += 1
    for row in doc.get("rested") or []:             # ids only: a stepped-back lead is not offered as new tomorrow
        if isinstance(row, list) and len(row) in (2, 3) and str(row[0]) not in state.setdefault("leads", {}):
            t = str(row[1])[:10] + "T00:00:00Z"
            state["leads"][str(row[0])] = {"stage": "rested", "since": t, "first_seen": t, "history": [[t, None, "rested", "seed"] + ([F.NOTE + "from the last public file"] if len(row) == 3 else [])]}
            n += 1
    if n:
        state["seeded_from"] = str(doc.get("made") or "")
    return n


def days_since(t: str, today: dt.date) -> int:
    try:
        return (today - dt.date.fromisoformat(str(t)[:10])).days
    except ValueError:
        return 0


def next_step(e: dict, L: dict | None, today: dt.date) -> str:
    st = e.get("stage")
    pk = (L or {}).get("package") or {}
    if st == "new":
        return "The bot drafts it tonight."
    if st == "drafted":
        return "Read the draft. Tap Approve or Skip."
    if st == "approved":
        return "Send message 1 from your own email (or make the call), then mark it Sent."
    if st == "sent":
        d = days_since(e.get("sent") or e.get("since"), today)
        if d >= FOLLOW_UP_DAYS[1]:
            return "No reply in 10 days: send the short close-out (message 3), then mark Lost if nothing comes back."
        if d >= FOLLOW_UP_DAYS[0]:
            return "No reply yet: send follow-up 1 (message 2, the price) today."
        return f"Wait for a reply. Follow-up 1 is due on day {FOLLOW_UP_DAYS[0]}."
    if st == "replied":
        return "Book a 10-minute call. Mark it Call booked."
    if st == "call":
        if pk:
            dep = round(pk.get("setup", 1500) * 0.5)
            return f"On the call: offer the {pk.get('name', 'Starter site')} ({money(pk.get('setup'))} + {money(pk.get('monthly'))}/mo). A yes = a {money(dep)} deposit."
        return "On the call: offer the package. A yes = the 50% deposit."
    if st == "rested":
        return "Stepped back after a week without a yes or no. It may come back in two months."
    if st == "won":
        return "Send the agreement and the deposit invoice: python -m agency.billing kit <client> --open."
    return ""


def first_dollar(counts: dict, me: dict, bk: dict, queue_n: int, top_call: int, fx: dict | None = None) -> list:
    """the steps from tonight to the first deposit, in order; the first unfinished one is 'now'"""
    st = bk["packages"].get("callengine" if fx else "starter") or {"name": "Starter site", "setup": 1500, "monthly": 79}
    dep = round(st.get("setup", 1500) * bk.get("deposit_pct", 50) / 100)
    sent = sum(counts.get(k, 0) for k in ("sent", "replied", "call", "won", "lost"))
    steps = [
        {"id": "settings", "who": "you", "done": bool(me["ready"]),
         "text": "Put your name, agency name, email and postal address in agency/config.json (every email needs them by law)."},
        {"id": "approve", "who": "you", "done": counts.get("approved", 0) + sent > 0,
         "text": f"Approve or skip the {queue_n} drafts waiting (about 1 minute each)." if queue_n else "Approve the drafts the bot writes tonight."},
        {"id": "send", "who": "you", "done": sent > 0,
         "text": f"Send the approved emails yourself and call the top {top_call} no-website businesses (10 calls is about 30 minutes)."},
        {"id": "reply", "who": "you", "done": counts.get("replied", 0) + counts.get("call", 0) + counts.get("won", 0) > 0,
         "text": "Answer every reply the same day. Offer a 10-minute call."},
        {"id": "call", "who": "you", "done": counts.get("call", 0) + counts.get("won", 0) > 0,
         "text": f"On the call, show the free sample and offer the Starter site: {money(st.get('setup'))} + {money(st.get('monthly'))}/mo."},
        {"id": "deposit", "who": "you", "done": counts.get("won", 0) > 0,
         "text": f"First yes: collect the {money(dep)} deposit (50%). That is the first $."},
    ]
    if fx:                                                  # one trade, by phone: look, call, show it in person
        by = {s["id"]: s for s in steps}
        by["approve"]["text"] = f"Approve or skip the {queue_n} drafts waiting (about 1 minute each)." if queue_n else f"Look up the nearest {fx['many']} on your private sheet (about 1 minute each)."
        by["settings"]["text"] = "Tell Claude your first name, the agency's name, its email and a mailing address (every sales email needs them by law)."
        by["send"]["text"] = f"Call the ones that pass: 15 {fx['many']} a day, 10 to 12 or 2 to 4, nearest first."
        by["reply"]["text"] = "Get a day and a time to show the sample in person. Ten minutes."
        by["call"]["text"] = f"In person: show the sample, then the one price: {money(st.get('setup'))} + {money(st.get('monthly'))}/mo."
    for s in steps:
        if not s["done"]:
            s["now"] = True
            break
    return steps


FIX_SHARE = 0.3                   # of each night's new drafts, up to this share goes to a confirmed broken / weak site (the other pitch)


def pick_daily(pool: list, state: dict, room: int, include_ok: bool = False) -> list:
    """tonight's new leads, best first: mostly 'no website' (the best lead), plus up to 30% 'site down / weak site' so both pitches get
    tested; never a lead already in the pipeline, never one whose site we could not check"""
    fresh = [L for L in pool if L["id"] not in state.get("leads", {}) and L["site"] != "unknown"
             and (include_ok or L["site"] not in ("ok", "dated"))]
    fix = [L for L in fresh if L["site"] in ("down", "weak")]
    k_fix = min(len(fix), int(round(room * FIX_SHARE)))
    picked = fix[:k_fix]
    ids = {L["id"] for L in picked}
    picked += [L for L in fresh if L["id"] not in ids][:room - len(picked)]
    picked.sort(key=rank_key)
    return picked[:room]


# a listing whose name is only a person's name ("Peters Diana", "Nicklas R Rogers") is an owner's name, not a trade name: the public
# file shows "an HVAC company in Frederick" instead (the private sheet keeps the name). A false alarm only hides a name; never shows one.
BIZ_WORDS = set("""llc inc co corp company ltd pllc pc pa llp dds dmd md services service svc group associates assoc sons son brothers bros
partners enterprises enterprise solutions systems system industries international contracting contractor contractors construction
builders builder building roofing roofers roof plumbing plumber heating cooling air hvac refrigeration electric electrical electrician
mechanical home homes improvement improvements remodeling remodel renovations exteriors exterior interiors painting painters paving
concrete masonry landscaping landscape lawn tree trees garden gardens fence fencing decks gutters gutter windows doors floors flooring
carpet cleaning cleaners maids pest termite plumbing drain septic well wells pools pool spa salon salons barber barbers beauty nails
nail hair studio studios fitness gym yoga dance auto automotive motors motor tire tires collision body repair repairs garage towing
detailing dental dentistry orthodontics clinic clinics center centre care health medical chiropractic therapy wellness vet veterinary
animal pet pets law legal attorney attorneys office offices insurance tax accounting cpa realty properties property management store
shop shoppe market boutique cafe coffee grill kitchen restaurant pizza pizzeria deli bakery bar pub catering foods food farm farms
transport trucking moving movers storage supply supplies equipment glass doors locksmith security alarm solar energy power
design designs creations works workshop crafts printing signs graphics media photography photo video events rentals rental""".split())


def person_like(name: str) -> bool:
    toks = re.findall(r"[A-Za-z]+\.?|\S+", str(name or "").strip())
    words_ = [t.rstrip(".") for t in toks]
    if not 2 <= len(words_) <= 4 or not all(re.fullmatch(r"[A-Za-z]+", w) for w in words_):
        return False
    if any(w.lower() in BIZ_WORDS for w in words_):
        return False
    return all(w[0].isupper() for w in words_)


def public_name(L: dict) -> str:
    if not person_like(L.get("name")):
        return L.get("name", "")
    one = TRADE_WORDS.get(L.get("trade") or "", ("", "local business", ""))[1]
    return (a_an(one)[0].upper() + a_an(one)[1:]) + (f" in {L['town']}" if L.get("town") else "") + " (name on your private sheet)"


# ------------------------------------------------------------------------------------------------ outputs
PUBLIC_TOP_KEYS = ("id", "name", "town", "trade", "site", "website", "score", "why", "package", "setup", "monthly", "stage", "channel", "next")


def public_problems(doc) -> list:
    """every string that looks like a phone, an email or a street address (the public file must have none)"""
    from tools import site_privacy as SP
    bad = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{path}.{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")
        elif isinstance(x, str):
            if SP.PHONE_RX.search(x):
                bad.append((path, "phone"))
            if SP.EMAIL_RX.search(x):
                bad.append((path, "email"))
            if SP.STREET_RX.search(x) or SP.STATE_ZIP_RX.search(x):
                bad.append((path, "street address"))
    walk(doc, "$")
    return bad


def _public_item(L: dict, stage: str, today: dt.date, e: dict | None) -> dict:
    pk = L["package"]
    it = {"id": L["id"], "name": public_name(L), "town": L["town"], "trade": L["trade"], "site": L["site"],
          "website": L["website"] if L["site"] in ("down", "weak", "dated", "ok", "unknown") and L["website"] else "",
          "score": L["score"], "why": [w for w in L["why"] if "email" not in w.lower()][:4], "package": pk["name"], "setup": pk["setup"],
          "monthly": pk["monthly"], "stage": stage, "channel": "email" if L["email"] else ("call" if L["phone10"] else "none"),
          "next": next_step(e or {"stage": stage}, L, today)}
    return {k: it[k] for k in PUBLIC_TOP_KEYS}


def money_card() -> dict:
    """counts and $ only, from the PC's private payment records (agency/pipeline.py); zeros when this machine has none"""
    try:
        from agency import pipeline as AP
        c = AP.build_card()
        out = {"collected": int(c.get("cleared") or 0), "mrr": int(c.get("mrr") or 0), "clients": int(c.get("live") or 0),
               "this_month": int(c.get("month_in") or 0)}
        return {**out, "source": "the PC's payment records (agency/pipeline.py)" if any(out.values()) else "no payments recorded yet"}
    except Exception:  # noqa: BLE001
        return {"collected": 0, "mrr": 0, "clients": 0, "this_month": 0, "source": "no payments recorded yet"}


def offers_public(bk: dict) -> list:
    words_ = {p.get("id"): p for p in ((rj(OFFERS, {}) or {}).get("packages") or []) if isinstance(p, dict)}
    best = {"starter": "No website, a broken one, or one that fails on phones", "callengine": "Already has a working site: more calls from Google Maps",
            "signature3d": "Venues, studios and showrooms that want to stand out"}
    out = []
    for pid, p in bk["packages"].items():
        w = words_.get(pid) or {}
        out.append({"id": pid, "name": p.get("name"), "setup": int(p.get("setup") or 0), "monthly": int(p.get("monthly") or 0),
                    "min_months": int(p.get("min_months") or 0), "from": bool(w.get("from")), "pitch": str(w.get("pitch") or "")[:220],
                    "best_for": best.get(pid, "")})
    nu = bk.get("no_upfront") or {}
    return out + ([{"id": "no_upfront", "name": "Nothing upfront", "setup": 0, "monthly": int(nu.get("monthly") or 149),
                    "min_months": int(nu.get("months") or 12), "from": False,
                    "pitch": "The Starter site with no setup fee: a monthly price for 12 months, then the care plan.",
                    "best_for": "Owners who like the site but not the upfront price"}] if nu else [])


def today_html(day: str, area: dict, drafts: list, leads_by_id: dict, state: dict, me: dict, steps: list, look: str = "") -> str:
    """the owner's PRIVATE approval sheet (data/agency_bot/today.html): every draft as a copy block, tel: links; never published"""
    esc = lambda s: _html.escape(str(s or ""), quote=True)  # noqa: E731
    cards = []
    for d in drafts:
        L = leads_by_id.get(d["id"]) or {}
        e = (state.get("leads") or {}).get(d["id"]) or {}
        call_first = d.get("channel") == "call" and L.get("phone10")
        msgs = "".join(f"<details{' open' if (m['n'] == 1 and not call_first) else ''}><summary>Message {m['n']} (day {m['day']}): {esc(m['angle'])}</summary>"
                       f"<p class=s>Subject: <b>{esc(m['subject'])}</b></p><pre>{esc(m['body'])}</pre>"
                       f"<button type=button data-copy>Copy</button></details>" for m in d["messages"])
        tel = f"<a class=btn href=\"tel:+1{esc(L.get('phone10'))}\">Call {esc(L.get('phone'))}</a>" if L.get("phone10") else ""
        q = urllib.parse.quote_plus(f"{L.get('name', '')} {L.get('town', '')} MD")
        tel += (f"<a class=btn2 href=\"https://www.google.com/search?q={q}\" rel=\"noopener noreferrer\" target=_blank>Search Google</a>"
                f"<a class=btn2 href=\"https://www.google.com/maps/search/?api=1&amp;query={q}\" rel=\"noopener noreferrer\" target=_blank>Maps</a>")
        mail = f"<span class=to>To: {esc(d['to_email'])}</span>" if d.get("to_email") else ""
        cards.append(f"<article><h2>{esc(L.get('name'))}</h2><p class=m>{esc(L.get('trade'))} \u00b7 {esc(L.get('town'))} \u00b7 score "
                     f"{esc(L.get('score'))} \u00b7 {esc(STAGE_LABEL.get(e.get('stage'), ''))} \u00b7 {esc((L.get('package') or {}).get('name'))}</p>"
                     f"<ul>{''.join('<li>' + esc(w) + '</li>' for w in (L.get('why') or [])[:4])}</ul>"
                     f"<p class=n><b>Next:</b> {esc(next_step(e, L, dt.date.fromisoformat(day)))}</p>{tel}{mail}"
                     f"<p class=warn>{'Ready to send.' if d['ready_to_send'] else 'NOT READY: ' + esc('; '.join(d['not_ready_why']))}</p>"
                     f"<p class=s>Before you send: {esc(' '.join(d['before_you_send']))}</p>"
                     + (f"<details{' open' if call_first else ''}><summary>Call opener (30 seconds) and voicemail</summary><pre>{esc(d['call']['opener'])}</pre>"
                        f"<button type=button data-copy>Copy</button><pre>{esc(d['call']['voicemail'])}</pre><button type=button data-copy>Copy</button></details>"
                        if L.get("phone10") else "") + msgs
                     + f"<p class=s>Mark it: <code>python -m agency.bot mark {esc(d['id'])} approved</code> (or sent, skipped, dnc)</p></article>")
    st = "".join(f"<li class='{'done' if s['done'] else ('now' if s.get('now') else '')}'>{esc(s['text'])}</li>" for s in steps)
    return f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta name=robots content="noindex,nofollow"><title>Agency drafts {esc(day)} (private)</title><style>
:root{{color-scheme:light}}body{{margin:0;background:#f6f7fb;color:#15171a;font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
main{{max-width:760px;margin:0 auto;padding:16px}}h1{{font-size:24px;margin:8px 0}}h2{{font-size:19px;margin:0 0 4px}}
article{{background:#fff;border:1px solid #dfe2ea;border-radius:14px;padding:16px;margin:14px 0}}.m,.s{{color:#4a5060;font-size:14px}}
pre{{white-space:pre-wrap;background:#f3f4f8;border-radius:10px;padding:12px;font:15px/1.5 system-ui,sans-serif}}
button,.btn{{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:10px;border:1px solid #c9cedb;background:#fff;
color:#15171a;font:600 15px system-ui,sans-serif;text-decoration:none;margin:4px 8px 4px 0;cursor:pointer}}
.btn{{background:#1d5fd1;color:#fff;border-color:#1d5fd1}}.btn2{{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;
border-radius:10px;border:1px solid #c9cedb;background:#fff;color:#1d4fb0;font:600 15px system-ui,sans-serif;text-decoration:none;margin:4px 8px 4px 0}}.warn{{color:#8a3b00;font-size:14px}}summary{{min-height:44px;display:flex;align-items:center;gap:8px;padding:6px 0;line-height:1.35;cursor:pointer;font-weight:600;list-style:none}}summary::-webkit-details-marker{{display:none}}summary::before{{content:'\u25b8';color:#1d5fd1}}details[open]>summary::before{{content:'\u25be'}}
ol li.done{{color:#4a5060;text-decoration:line-through}}ol li.now{{font-weight:700}}.to{{font-size:14px;color:#4a5060}}code{{font-size:13px}}
</style></head><body><main><h1>{esc("Today's calls" if look else "Today's drafts: " + area['label'])}</h1>
<p class=s>PRIVATE: phones, emails and drafts. Do not upload or share this file. {esc(NEVER)}</p>
{''.join(cards) + look if look else ''}<h2>Next steps to the first $</h2><ol>{st}</ol>{'' if look else ''.join(cards) or '<p>No drafts waiting.</p>'}
<p class=s>{esc(CREDIT)}</p></main><script>
document.addEventListener('click',function(e){{var b=e.target.closest('[data-copy]');if(!b)return;var p=b.previousElementSibling;
if(p&&navigator.clipboard){{navigator.clipboard.writeText(p.textContent).then(function(){{b.textContent='Copied';}});}}}});
</script></body></html>
"""


# ------------------------------------------------------------------------------------------------ the run
def gather(area: dict, network: bool, sources: tuple, say=print) -> tuple:
    rows, infos = [], []
    for sid in sources:
        fn = {"towns": src_towns, "counties": src_counties, "overture": None}.get(sid)
        try:
            if sid == "overture":
                r, info = src_overture(area, network=network, say=say)
            elif fn:
                r, info = fn(area)
            else:
                continue
        except Exception as e:  # noqa: BLE001 - one broken source never stops the night
            r, info = [], {"id": sid, "label": sid, "rows": 0, "skipped": f"failed: {type(e).__name__}: {str(e)[:120]}"}
        say(f"  source {sid:9} {info.get('rows', 0):>6} leads" + (f"  ({info['skipped']})" if info.get("skipped") else ""))
        rows += r
        infos.append(info)
    return rows, infos


def run(args) -> int:
    say = print if not args.quiet else (lambda *a, **k: None)
    t0 = time.time()
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    area = AREAS[args.area]
    priv = args.private_dir
    try:
        fx = F.setting(getattr(args, "focus", None))           # agency/focus.json: one trade near home, or None = every trade
    except ValueError as e:
        print(f"[NO] {e}")
        return 2
    os.makedirs(priv, exist_ok=True)
    state = rj(os.path.join(priv, "state.json")) or new_state()
    if state.get("kind") != "olympus-agency":
        state = new_state()
    seed_path = getattr(args, "seed_from", None) or args.public_out or PUBLIC_OUT
    seeded = seed_from_public(state, seed_path) if not state.get("leads") else 0
    from agency import config as CFG
    cfg = CFG.load(args.config) if args.config else CFG.load()
    me = sender(cfg)
    bk = book()
    say(f"AGENCY BOT {today.isoformat()}: {area['label']} ({'network on' if args.network else 'offline'})")
    if seeded:
        say(f"  no private pipeline on this machine: picked up {seeded} leads from the last public file (nothing starts over)")

    # 1-2. leads, one row per business
    rows, infos = gather(area, args.network, tuple(args.sources.split(",")), say)
    found = len(rows)
    leads, merged = dedupe(rows)
    clat, clon = area["center"]
    for L in leads:
        L["miles"] = round(meters(clat, clon, L["lat"], L["lon"]) / 1609.344, 1) if L["lat"] is not None else None
        L["focus"] = F.wanted(L, fx)
    rank = lambda L: F.order(L, rank_key)  # noqa: E731 - the focus first and nearest first, then the old order
    say(f"  {found} rows -> {len(leads)} businesses ({merged} duplicates folded)")

    # 3. never contact
    blocks = blocklists(args.suppress)
    excl, pool, why_out = {}, [], {}
    for L in leads:
        why = excluded(L, blocks, state)
        if why:
            excl[why] = excl.get(why, 0) + 1
            why_out[L["id"]] = why
            for a in L.get("also") or []:
                why_out.setdefault(a, why)
        else:
            pool.append(L)
    pulled = 0
    for lid, e in state["leads"].items():        # a do-not-contact always wins, even over your OK
        if e.get("stage") in OPEN_STAGES and why_out.get(lid) == "do not contact":
            pulled += move(state, lid, "dnc", "bot", "now on a do-not-contact list")[0]

    # 4. website checks: the cache, then a polite look at the best unchecked sites (max --check per night)
    cache_path = os.path.join(priv, "site_cache.json")
    cache = rj(cache_path, {}) or {}
    seeds = seed_cache()
    for L in pool:
        c = cache.get("url:" + host(L["website"])) if L["website"] else None
        if not c:
            c = next((seeds.get("id:" + i) for i in [L["id"]] + (L.get("also") or []) if seeds.get("id:" + i)), None)
        if c and _fresh(c.get("checked"), today.isoformat(), SITE_TTL_DAYS):
            apply_check(L, c)
    for L in pool:
        L["score"], L["why"] = score(L)
    pool.sort(key=rank)
    todo = []
    if args.network and args.check > 0:
        for L in pool:                       # best first: the check budget goes to the leads most likely to be drafted
            if len(todo) >= args.check:
                break
            if not L["website"] or L["verdict"] == "none":
                continue
            c = L.get("check") or {}
            ttl = FRESH_FOR_DRAFT_DAYS if (L["verdict"] == "site_down" or c.get("up") is None) else SITE_TTL_DAYS
            if not c or not _fresh(c.get("checked"), today.isoformat(), ttl):
                todo.append(L)
    checked = {"tried": len(todo), "up": 0, "down": 0, "unclear": 0}
    if todo:
        say(f"  checking {len(todo)} websites (robots.txt obeyed, one home-page GET each)")
        with cf.ThreadPoolExecutor(max_workers=6) as ex:
            for L, c in zip(todo, ex.map(lambda L: check_site(L["website"], today), todo)):
                cache["url:" + host(L["website"])] = c
                apply_check(L, c)
                checked["up" if c.get("up") is True else "down" if c.get("up") is False else "unclear"] += 1
    def take_guess(L, g):
        if g.get("url"):
            L["website"], L["verdict"], L["found_by"] = g["url"], "has_site", g.get("how", "")
            apply_check(L, {**(g.get("facts") or {}), "up": True, "checked": g["checked"], "url": g["url"]})
    for L in pool:
        g = cache.get("guess:" + L["id"])
        if L["verdict"] == "none" and g and _fresh(g.get("checked"), today.isoformat(), GUESS_TTL_DAYS):
            take_guess(L, g)
    guessed = {"tried": 0, "found": 0}
    if args.network and args.guess > 0:
        for L in pool:
            L["score"], L["why"] = score(L)
        pool.sort(key=rank)
        gtodo = [L for L in pool if L["verdict"] == "none" and not _fresh((cache.get("guess:" + L["id"]) or {}).get("checked"),
                                                                         today.isoformat(), GUESS_TTL_DAYS)][:args.guess]
        if gtodo:
            say(f"  double-checking {len(gtodo)} 'no website' leads (their likely .com address, phone must match)")
            with cf.ThreadPoolExecutor(max_workers=6) as ex:
                for L, g in zip(gtodo, ex.map(lambda L: verify_guess(L, today), gtodo)):
                    cache["guess:" + L["id"]] = {k: g[k] for k in ("checked", "url", "how", "facts") if k in g}
                    guessed["tried"] += 1
                    if g.get("url"):
                        guessed["found"] += 1
                        take_guess(L, g)
    checked["guessed"] = guessed
    for L in pool:
        confirmed = (L.get("check") or {}).get("up") is False
        if L["verdict"] == "site_down" and not confirmed and not _fresh(
                L["web"].get("checked3") or L["web"].get("checked"), today.isoformat(), FRESH_FOR_DRAFT_DAYS):
            L["verdict"] = "unknown"          # never claim 'down' from an old, unconfirmed check
    # 5. score + package
    for L in pool:
        L["score"], L["why"] = score(L)
        L["site"] = need_of(L)[1]
        L["trade"] = trade_of(L)[1]
        L["package"] = package_for(L, bk)
    pool.sort(key=rank)
    by_id = {L["id"]: L for L in pool}

    # 6-7. the pipeline: keep every lead already in it; add + draft the best new ones (never more than QUEUE_MAX waiting)
    drafts_path = os.path.join(priv, "drafts.json")
    drafts = {d["id"]: d for d in ((rj(drafts_path, {}) or {}).get("drafts") or []) if isinstance(d, dict) and d.get("id")}
    tnow = (args.today + "T07:00:00Z") if args.today else now_iso()     # a test / replay day stays that day everywhere
    rested = back = 0
    recs = F.records(priv) if fx else {}
    may = lambda L: not fx or bool(L and L.get("focus") and not F.why_not(L, recs, fx, today))  # noqa: E731 - with a focus: that trade, and only with proof of life
    for e_id, e in list(state["leads"].items()):     # nothing piles up: a draft you did not decide on makes room after a week
        since = next((h[0] for h in reversed(e.get("history") or []) if h[1] != h[2] and h[2] == "drafted"), e.get("since"))
        if e.get("stage") == "drafted" and days_since(since, today) >= REST_AFTER_DAYS:
            rested += move(state, e_id, "rested", "bot", "no decision for a week", tnow)[0]
        elif e.get("stage") == "rested" and days_since(e.get("since"), today) >= REST_BACK_DAYS and e_id in by_id and back < 3 and may(by_id[e_id]):
            back += move(state, e_id, "drafted", "bot", "offered again", tnow)[0]
        if fx and e.get("stage") == "drafted" and not may(by_id.get(e_id)):       # out of his way, never lost: it comes back when the reason is gone
            rested += move(state, e_id, "rested", "bot", F.NOTE + ("no proof of life yet" if (by_id.get(e_id) or {}).get("focus") else "another trade or too far"), tnow)[0]
    waiting = sum(1 for e in state["leads"].values() if e.get("stage") in ("drafted", "approved"))
    room = max(0, min(args.daily, QUEUE_MAX - waiting))
    away = set(F.parked(state))
    for L in [L for L in pool if L["id"] in away and may(L)][:room]:
        back += move(state, L["id"], "drafted", "bot", "back in the focus" if fx else "the focus is off", tnow)[0]
        room, away = room - 1, away - {L["id"]}
    added = 0
    for L in ([L for L in pool if L["id"] not in state["leads"] and may(L)][:room] if fx else pick_daily(pool, state, room, args.include_ok_sites)):
        ok, _ = move(state, L["id"], "new", "bot", "found by the nightly run", tnow)
        added += ok
    redrafted = 0
    for lid, e in state["leads"].items():
        L = by_id.get(lid)
        if not L or e.get("stage") not in ("new", "drafted"):
            continue
        d = draft_for(L, cfg, bk, today)
        if L.get("focus"):
            d = F.words(d, L, fx, me)
        old = drafts.get(lid)
        if old and old.get("messages") == d["messages"] and e.get("stage") == "drafted":
            continue
        drafts[lid] = d
        move(state, lid, "drafted", "bot", "draft written" if e.get("stage") == "new" else "draft refreshed", tnow)
        redrafted += 1
    # remember each pipeline lead's business-level facts (so a lead that leaves the source files still shows in the pipeline)
    for lid, e in state["leads"].items():
        L = by_id.get(lid)
        if L:
            e["biz"] = {"name": L["name"], "town": L["town"], "trade": L["trade"], "site": L["site"], "score": L["score"],
                        "package": L["package"], "website": L["website"]}
    counts = {s: 0 for s in STAGE_IDS}
    for e in state["leads"].values():
        counts[e.get("stage", "new")] = counts.get(e.get("stage", "new"), 0) + 1

    # $: what the open pipeline is worth (if every one signed) and the forecast (stage odds, estimates)
    gross = {"setup": 0, "monthly": 0, "first_year": 0}
    forecast = 0.0
    by_stage_usd = {s: 0 for s in STAGE_IDS}
    for lid, e in state["leads"].items():
        pk = (by_id.get(lid) or {}).get("package") or (e.get("biz") or {}).get("package") or {}
        fy = int(pk.get("first_year") or 0)
        by_stage_usd[e.get("stage", "new")] = by_stage_usd.get(e.get("stage", "new"), 0) + fy
        if e.get("stage") in OPEN_STAGES:
            gross["setup"] += int(pk.get("setup") or 0)
            gross["monthly"] += int(pk.get("monthly") or 0)
            gross["first_year"] += fy
            forecast += fy * STAGE_ODDS[e["stage"]]

    queue = [lid for lid, e in state["leads"].items() if e.get("stage") in ("drafted", "approved")]
    if fx:
        queue.sort(key=lambda i: rank(by_id[i]) if i in by_id else (2,))
    else:
        queue.sort(key=lambda i: -((by_id.get(i) or {}).get("score") or (state["leads"][i].get("biz") or {}).get("score") or 0))
    top_call = sum(1 for L in pool[:40] if L["site"] == "none" and L["phone10"])
    steps = first_dollar(counts, me, bk, len(queue), min(10, top_call) or 10, fx)
    site_counts = {k: sum(1 for L in pool if L["site"] == k) for k in ("none", "down", "weak", "dated", "ok", "unknown")}

    # ---- private outputs (git-ignored)
    state["runs"] = (state.get("runs") or [])[-29:] + [{"t": tnow, "day": today.isoformat(), "found": found, "unique": len(leads),
                                                        "pool": len(pool), "added": added, "drafted": redrafted, "checked": checked}]
    wj(os.path.join(priv, "state.json"), state, indent=1)
    wj(cache_path, cache)
    wj(drafts_path, {"v": 1, "kind": "olympus-agency", "private": True, "made": tnow,
                     "drafts": [drafts[i] for i in sorted(drafts, key=lambda i: -((by_id.get(i) or {}).get("score") or 0))]}, indent=1)
    private_top = [{**{k: L[k] for k in ("id", "name", "town", "county", "trade", "site", "website", "score", "why", "phone", "email",
                                         "street", "zip", "hours", "osm", "sources", "verdict")}, "package": L["package"],
                    **{k: L.get(k) for k in ("lat", "lon", "state", "miles", "conf", "new_on_map", "category", "focus")}, "check": L.get("check") or {}} for L in pool[:args.keep + sum(1 for L in pool if L["focus"])]]
    wj(os.path.join(priv, "leads.json"), {"v": 1, "kind": "olympus-agency", "private": True, "made": tnow, "area": area["label"],
                                          "count": len(pool), "leads": private_top}, indent=1)
    queue_drafts = [drafts[i] for i in queue if i in drafts]
    ahead, twin = F.look_first(pool, state, recs, today) if fx else [], os.path.join(priv, "today.txt")
    wt(os.path.join(priv, "today.html"), today_html(today.isoformat(), area, queue_drafts, by_id, state, me, steps, F.sheet(ahead, fx, me, blocks.get("registry")) if fx else ""))
    if ahead:
        wt(twin, F.sheet_text(ahead))                          # the shops to call as plain text: he copies it in the chat and pastes it on the Agency page
    elif os.path.exists(twin):
        os.remove(twin)                                        # yesterday's names must not look like today's

    # ---- the public file: counts, $, offers, steps, and business-level facts only
    hide = lambda it, L: {**it, "name": F.public_name(L, fx), "website": ""} if fx and L.get("focus") else it  # noqa: E731 - a shop we are about to call is not named
    top = []
    for L in ([L for L in pool if L["focus"] and L["site"] in F.LANES] if fx else pool)[:args.top]:
        e = state["leads"].get(L["id"])
        top.append(hide(_public_item(L, (e or {}).get("stage") or "pool", today, e), L))
    qpub = []
    for lid in queue[:40]:
        e = state["leads"][lid]
        L = by_id.get(lid)
        b = e.get("biz") or {}
        d = drafts.get(lid) or {}
        qpub.append(hide({"id": lid, "name": public_name(L or b), "town": (L or b).get("town", ""), "trade": (L or b).get("trade", ""),
                     "site": (L or b).get("site", ""), "score": (L or b).get("score", 0), "stage": e.get("stage"),
                     "channel": d.get("channel", "call"), "made": str(e.get("first_seen") or d.get("made") or e.get("since", ""))[:10],
                     "ready": bool(d.get("ready_to_send")), "package": ((L or b).get("package") or {}).get("name", ""),
                     "website": (L or b).get("website", "") if (L or b).get("site") in ("down", "weak", "dated", "ok", "unknown") else "",
                     "why": [w for w in (L or {}).get("why", []) if "email" not in w.lower()][:3],
                     "next": next_step(e, L, today)}, L or {}))
    stages = [{"id": s, "label": STAGE_LABEL[s], "n": counts.get(s, 0), "usd": by_stage_usd.get(s, 0), "odds": STAGE_ODDS[s]} for s in STAGE_IDS]
    trades = {}
    for L in pool:
        trades[L["trade"]] = trades.get(L["trade"], 0) + 1
    doc = {"v": 1, "kind": "agency-bot", "made": tnow, "day": today.isoformat(), "version": VERSION,
           "area": {"id": args.area, "label": area["label"], "about": area["about"]}, "focus": F.public_card(fx, pool, state, recs, today),
           "sources": [{k: i[k] for k in ("id", "label", "rows", "as_of", "skipped", "note") if i.get(k) not in (None, "")} for i in infos],
           "pool": {"found": found, "businesses": len(leads), "duplicates": merged, "excluded": excl, "eligible": len(pool),
                    "site": site_counts, "trades": dict(sorted(trades.items(), key=lambda kv: -kv[1])[:12]),
                    "checked_tonight": checked},
           "pipeline": {"stages": stages, "open": sum(counts[s] for s in OPEN_STAGES), "waiting": len(queue),
                        "if_all_sign": gross, "forecast_first_year": int(round(forecast)),
                        "forecast_note": "Weighted by each stage's odds of becoming a client. These odds are estimates until your own calls replace them: a forecast, not money."},
           "money": money_card(), "goal_month": 5000,
           "top": top, "queue": qpub,
           "rested": [[i, str(e.get("since"))[:10]] + (["focus"] if i in away else []) for i, e in state["leads"].items() if e.get("stage") == "rested"][-1500:],
           "offers": offers_public(bk), "first_dollar": steps,
           "sender_ready": bool(me["ready"]), "never": NEVER, "private_sheet": "data/agency_bot/today.html (on the machine that ran the bot)",
           "credit": CREDIT}
    bad = public_problems(doc)
    if bad:
        # drop any item that tripped the check (a business name that looks like a street address), then re-check: refuse if anything is left
        for lst in ("top", "queue"):
            doc[lst] = [it for i, it in enumerate(doc[lst]) if not any(p.startswith(f"$.{lst}[{i}]") for p, _ in bad)]
        bad = public_problems(doc)
    if bad:
        say(f"[STOP] the public file would carry private-looking text ({bad[:3]}): NOT written")
        return 3
    if args.public_out:
        wj(args.public_out, doc, indent=1)
    secs = time.time() - t0
    say(f"  eligible {len(pool)} \u00b7 excluded {sum(excl.values())} \u00b7 sites: none {site_counts['none']}, down {site_counts['down']}, "
        f"weak {site_counts['weak']}, dated {site_counts['dated']}, ok {site_counts['ok']}, unknown {site_counts['unknown']}")
    say(f"  pipeline: " + ", ".join(f"{STAGE_LABEL[s]} {counts[s]}" for s in STAGE_IDS if counts[s]) +
        f" \u00b7 worth {money(gross['first_year'])} in the first year if all signed \u00b7 forecast {money(forecast)}")
    if fx:
        c = doc["focus"]
        say(f"  focus {c['label']}: {c['shops']} in Maryland within {F.MILES} miles \u00b7 no website {c['none']}, down {c['down']}, weak {c['weak']}, not checked yet {c['not_checked']} \u00b7 "
            f"with proof of life {c['proven']} \u00b7 to look up on the private sheet {c['to_look_at']}")
    say(f"  new on the map this month: {sum(1 for L in pool if L.get('new_on_map'))} \u00b7 stepped back tonight: {rested} \u00b7 offered again: {back}")
    say(f"  tonight: {added} new in the pipeline, {redrafted} drafts written, {checked['tried']} sites checked, "
        f"{guessed['tried']} 'no website' leads double-checked ({guessed['found']} had one after all) ({secs:.0f} s)")
    say(f"  private: {os.path.join(priv, 'today.html')} \u00b7 public: {args.public_out or '(not written)'}")
    say("  " + NEVER)
    return 0


# ------------------------------------------------------------------------------------------------ owner commands
def _find(state: dict, key: str) -> list:
    leads = state.get("leads", {})
    if key in leads:
        return [key]
    k = key.strip().lower()
    return [lid for lid, e in leads.items() if k and k in str((e.get("biz") or {}).get("name", "")).lower()]


def _owner_state(args) -> tuple:
    """(path, state) for mark / import: this machine's pipeline, or, when it has none yet (the nightly run is in the cloud), the
    pipeline picked up from the public file so your Approve / Sent marks land on the same leads"""
    path = os.path.join(args.private_dir, "state.json")
    state = rj(path) or new_state()
    if not state.get("leads"):
        seed_from_public(state, getattr(args, "public_out", None) or PUBLIC_OUT)
    return path, state


def mark(args) -> int:
    path, state = _owner_state(args)
    ids = _find(state, args.lead)
    if len(ids) != 1:
        print(f"[NO] {'no lead matches' if not ids else str(len(ids)) + ' leads match'} '{args.lead}'. Use the id from today.html.")
        return 2
    ok, why = move(state, ids[0], args.stage, "owner", args.note or "")
    if not ok:
        print(f"[NO] {why}")
        return 2
    if args.stage == "dnc":
        _suppress(state["leads"][ids[0]], args.suppress)
    wj(path, state, indent=1)
    print(f"[OK] {(state['leads'][ids[0]].get('biz') or {}).get('name', ids[0])}: {STAGE_LABEL[args.stage]}")
    return 0


def _suppress(e: dict, path: str):
    """a 'do not contact' is for good: its name also goes on agency/suppress.txt (git-ignored), so every older tool skips it too"""
    name = str((e.get("biz") or {}).get("name") or "").strip()
    if not name:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{name}    # do not contact (agency bot, {dt.date.today().isoformat()})\n")
    except OSError:
        pass


def import_decisions(args) -> int:
    """the Agency tab's local Approve / Skip taps (Export my decisions -> a .json file)"""
    d = rj(args.file, {}) or {}
    dec = d.get("decisions") if d.get("kind") == "agency-bot-decisions" else None
    if not isinstance(dec, dict):
        print("[NO] not an Agency-tab decisions file (kind agency-bot-decisions)")
        return 2
    path, state = _owner_state(args)
    done = skipped = 0
    for lid, v in dec.items():
        to = {"approve": "approved", "approved": "approved", "skip": "skipped", "skipped": "skipped", "sent": "sent", "dnc": "dnc"}.get(
            str((v or {}).get("s") if isinstance(v, dict) else v))
        if not to or lid not in state.get("leads", {}):
            skipped += 1
            continue
        ok, _ = move(state, lid, to, "owner", "from the Agency tab", (v or {}).get("t") if isinstance(v, dict) else None)
        done += ok
        skipped += not ok
        if ok and to == "dnc":
            _suppress(state["leads"][lid], args.suppress)
    wj(path, state, indent=1)
    print(f"[OK] {done} decisions applied, {skipped} skipped (unknown lead or not a step from its stage)")
    return 0


def status(args) -> int:
    state = rj(os.path.join(args.private_dir, "state.json")) or new_state()
    today = dt.date.today()
    counts = {s: 0 for s in STAGE_IDS}
    for e in state["leads"].values():
        counts[e.get("stage", "new")] += 1
    print("Pipeline: " + ", ".join(f"{STAGE_LABEL[s]} {counts[s]}" for s in STAGE_IDS))
    for lid, e in sorted(state["leads"].items(), key=lambda kv: -((kv[1].get("biz") or {}).get("score") or 0))[:15]:
        if e.get("stage") in OPEN_STAGES:
            b = e.get("biz") or {}
            print(f"  {STAGE_LABEL[e['stage']]:12} {b.get('name', lid)[:34]:34} {next_step(e, None, today)}")
    last = (state.get("runs") or [{}])[-1]
    print(f"Last run: {last.get('t', 'never')}  ({last.get('pool', 0)} eligible leads, {last.get('added', 0)} added)")
    return 0


def parser():
    ap = argparse.ArgumentParser(prog="python -m agency.bot", description="AGENCY BOT: leads -> site check -> score -> drafts -> pipeline. Never sends.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--private-dir", default=PRIVATE_DIR, help="the private, git-ignored folder (default data/agency_bot/)")
    common.add_argument("--suppress", default=SUPPRESS, help="the do-not-contact list (default agency/suppress.txt)")
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("run", help="the nightly run", parents=[common])
    r.add_argument("--area", default=DEFAULT_AREA, choices=sorted(AREAS))
    r.add_argument("--sources", default="towns,counties,overture", help="comma list of: towns, counties, overture")
    r.add_argument("--no-network", dest="network", action="store_false", help="no downloads, no site checks")
    r.add_argument("--check", type=int, default=60, help="most websites to check tonight (default 60)")
    r.add_argument("--guess", type=int, default=40, help="'no website' leads to double-check tonight (default 40)")
    r.add_argument("--daily", type=int, default=10, help="new leads to draft tonight (default 10; never more than 30 waiting)")
    r.add_argument("--top", type=int, default=12, help="top leads in the public file (default 12)")
    r.add_argument("--keep", type=int, default=300, help="leads kept in the private leads.json (default 300)")
    r.add_argument("--include-ok-sites", action="store_true", help="also draft businesses whose site is fine (the Call engine offer)")
    r.add_argument("--public-out", default=PUBLIC_OUT, help="the public file ('' = do not write it)")
    r.add_argument("--focus", default=None, help="one trade near home: roofing, remodelers or all (default: agency/focus.json)")
    r.add_argument("--config", default=None, help="the sender settings (default agency/config.json, else the example)")
    r.add_argument("--today", default=None, help=argparse.SUPPRESS)
    r.add_argument("--quiet", action="store_true")
    m = sub.add_parser("mark", help="record what you did with one lead", parents=[common])
    m.add_argument("lead", help="the lead id (from today.html) or a unique part of the business name")
    m.add_argument("stage", choices=[s for s in STAGE_IDS if s not in ("new",)])
    m.add_argument("--note", default="")
    sh = sub.add_parser("sheet", help="only the private approval sheet (data/agency_bot/today.html) for the leads the Agency tab shows: "
                                      "adds nothing, checks nothing, writes no public file (the PC's morning command)", parents=[common])
    sh.add_argument("--area", default=DEFAULT_AREA, choices=sorted(AREAS))
    sh.add_argument("--sources", default="towns,counties,overture")
    sh.add_argument("--no-network", dest="network", action="store_false")
    sh.add_argument("--focus", default=None)
    sh.add_argument("--config", default=None)
    sh.add_argument("--today", default=None, help=argparse.SUPPRESS)
    sh.add_argument("--quiet", action="store_true")
    i = sub.add_parser("import", help="apply the Agency tab's exported Approve / Skip decisions", parents=[common])
    i.add_argument("file")
    sub.add_parser("status", help="the pipeline in a few lines", parents=[common])
    return ap


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or (argv[0].startswith("-") and argv[0] not in ("-h", "--help")):
        argv = ["run"] + argv                     # no command = the nightly run
    args = parser().parse_args(argv)
    if args.cmd == "sheet":
        for k, v in (("check", 0), ("guess", 0), ("daily", 0), ("top", 12), ("keep", 300), ("include_ok_sites", False), ("public_out", ""),
                     ("seed_from", PUBLIC_OUT)):
            setattr(args, k, v)
        return run(args)
    return {"run": run, "mark": mark, "import": import_decisions, "status": status}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
