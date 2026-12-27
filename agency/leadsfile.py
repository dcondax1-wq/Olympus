"""The leads list as the leads team writes it (tools/web_leads.py): agency/leads/leads.json holds "leads" directly, or, once the list is big,
"leads": [] plus "files": ["towns/<town>.json", ...] (one file per town). One loader for every PC reader (email autopilot, caller portal,
postcards), the same rule as the Leads page (leads.js) and the factory (site_factory.load_leads): first row per id wins."""
from __future__ import annotations

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public", "agency")
TOWN = re.compile(r"^towns/[a-z0-9-]+\.json$")
SECOND = os.path.join(ROOT, "tools", "hubs", "fixtures", "localmap_found.json")
HOST = re.compile(r"^[a-z0-9.-]+\.[a-z]{2,}$")


def _rj(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _host(url) -> str:
    h = re.sub(r"^https?://", "", str(url or "").strip().lower()).split("/")[0].split("?")[0].split(":")[0]
    h = h[4:] if h.startswith("www.") else h
    return h if HOST.match(h) else ""


def second_look(rows: list, found: dict | None = None) -> dict:
    """{id: {"url", "d", "how"}} for every listing the second look (tools/hubs/localmap_lookup.py, all 17,263 'no website' and 2,299 'site down' listings)
    proved wrong: the site at their own name shows their phone, or the address that was down in November answers again. A second listing with the
    same phone is the same owner. No address is known for the first kind (the lookup saves ids only): an entry without one still counts. python -m agency.leads_top puts them into checked.json, the one file every call list leaves out."""
    f = found if found is not None else _rj(SECOND)
    if not isinstance(f, dict):
        return {}
    dig = lambda L: re.sub(r"\D", "", str(L.get("phone") or ""))[-10:]  # noqa: E731
    fo, up, by = set(f.get("found") or []), set(f.get("back_up") or []), {}
    out = {i: {"url": "", "d": f.get("checked"), "how": "the site at their own name shows their phone"} for i in sorted(fo)}
    for L in rows:
        i = L.get("id")
        if i in up:
            out[i] = {"url": _host((L.get("web") or {}).get("url") or L.get("website")), "d": f.get("down_checked"), "how": "the address that was down answers again"}
        if i in fo | up and len(dig(L)) == 10:
            by.setdefault(dig(L), i)
    for i in up - set(out):
        out[i] = {"url": "", "d": f.get("down_checked"), "how": "the address that was down answers again"}
    for L in rows:
        i, first = L.get("id"), by.get(dig(L))
        if first and i not in out and (L.get("web") or {}).get("verdict") in ("none", "site_down"):
            out[i] = {**out[first], "how": "same phone as a listing whose site works"}
    return out


def every_row() -> list:
    """every listing as the maps gave it: the towns and the county search (research/web_leads/counties)"""
    rows = []
    for d in (os.path.join(WEB, "leads", "towns"), os.path.join(ROOT, "research", "web_leads", "counties")):
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if f.endswith(".json"):
                rows += [L for L in (_rj(os.path.join(d, f)) or {}).get("leads") or [] if isinstance(L, dict) and L.get("id")]
    return rows


def has_site(web: str = WEB) -> set:
    """the ids no list may call with 'you have no website' or 'your site is down' (leads/checked.json)"""
    c = _rj(os.path.join(web, "leads", "checked.json"))
    return set(c.get("sites") or {}) if isinstance(c, dict) and isinstance(c.get("sites"), dict) else set()


def load(web: str = WEB, checked: bool = True) -> list:
    """checked=True: a listing the maps show without a website that python -m agency.leads_check found one for (checked.json) says so, so no
    script, email or postcard tells a business it has no website when it does"""
    d = os.path.join(web, "leads")
    top = _rj(os.path.join(d, "leads.json"))
    top = top if isinstance(top, dict) else {}
    rows = list(top.get("leads") or [])
    for f in top.get("files") or []:
        if isinstance(f, str) and TOWN.match(f):
            part = _rj(os.path.join(d, f))
            rows += (part.get("leads") or []) if isinstance(part, dict) else []
    chk = _rj(os.path.join(d, "checked.json")) if checked else None
    sites = chk.get("sites") if isinstance(chk, dict) and isinstance(chk.get("sites"), dict) else {}
    out, seen = [], set()
    for L in rows:
        if isinstance(L, dict) and isinstance(L.get("id"), str) and L["id"] and L["id"] not in seen:
            seen.add(L["id"])
            f = sites.get(L["id"])
            if isinstance(f, dict) and HOST.match(str(f.get("url") or "")) and (L.get("web") or {}).get("verdict") != "has_site":
                L = {**L, "website": "https://" + f["url"], "web": {"verdict": "has_site", "src": "home page check", "checked": f.get("d"), "url": "https://" + f["url"], "status": 200},
                     "why": ["has a website (seen " + str(f.get("d")) + ")"] + [w for w in L.get("why") or [] if "no website" not in str(w)]}
            out.append(L)
    return out
