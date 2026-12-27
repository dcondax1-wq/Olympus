"""REDESIGN SCORE for the businesses that already have a site (day-a11y 2026-11-22; the caller portal's Redesign tab).

One GET of each home page (the url the Overture check found: agency/leads/redesign.json), at most 600 KB, 10 s, a plain generic User-Agent; never
a second page, never a form, no cookies kept. Only technical facts of the page are kept, never a name, an email, a phone or any text of the page:

  not secure (http)         the final address is not https                          +3
  not mobile-friendly       no <meta name="viewport">                               +3
  old copyright             the newest (c) year on the page is 3+ years old         +2
  slow                      the page took more than 2.5 s to arrive                 +2
  heavy                     more than 1.5 MB of html                                +1  (counted to the 600 KB cap: then "heavy")
  old code                  jQuery 1.x, Flash or frames                             +1
  down                      only with proof: every spelling (www or not, http or https) is not in public DNS or answers 404 / 410      (kept apart: lane site_down)
  could not tell            a timeout, 403 / 429 / 5xx, a page that turns tools away: "unclear", never "down" (12-26: 87 of 134 'down' were these)

    python -m agency.redesign_score            check every redesign lead -> tools/agency_site_scores.json (public facts only; re-run monthly)
    python -m agency.redesign_score --limit 20 a quick sample
Higher score = more dated / slower = a better redesign call. Stdlib only."""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REDESIGN = os.path.join(ROOT, "tools", "web_public", "agency", "leads", "redesign.json")
OUT = os.path.join(ROOT, "tools", "agency_site_scores.json")
UA = "Mozilla/5.0 (compatible; SiteCheck/1.0; one home-page check)"
CAP = 600_000


def fetch(url: str, timeout: float = 10.0):
    """(final url, status, bytes (capped), seconds). Raises on a network error."""
    t0 = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read(CAP + 1)
        return r.geturl(), r.status, body, time.time() - t0


def score(final_url: str, status: int, body: bytes, secs: float, now_year: int) -> dict:
    html = body.decode("utf-8", "replace").lower()
    why, s = [], 0
    if not str(final_url).lower().startswith("https://"):
        s += 3
        why.append("not secure (http)")
    if not re.search(r"<meta[^>]+name=[\"']?viewport", html):
        s += 3
        why.append("not mobile-friendly")
    years = [int(y) for y in re.findall(r"(?:©|&copy;|&#169;|copyright)\s*(?:\d{4}\s*[-–]\s*)?((?:19|20)\d\d)", html)]
    newest = max(years) if years else None
    if newest and newest <= now_year - 3:
        s += 2
        why.append(f"old copyright (© {newest})")
    if secs > 2.5:
        s += 2
        why.append(f"slow ({secs:.1f} s)")
    if len(body) > CAP:
        s += 1
        why.append("heavy page")
    if re.search(r"jquery[-.]1\.\d|\.swf\b|<frameset|<iframe[^>]+name=[\"']?main", html):
        s += 1
        why.append("old code")
    return {"score": s, "why": why, "secs": round(secs, 1), "https": str(final_url).lower().startswith("https://"), "status": status}


def _dns(host: str):
    from .leads_check import dns_exists
    return dns_exists(host)


def check_one(lead: dict, now_year: int, get=fetch, dns=_dns) -> dict:
    from .leads_check import is_wall, proven_dead
    url = str(lead.get("url") or "")
    if not re.match(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}", url):
        return {"score": 0, "why": ["no usable address"], "unclear": True}
    why = ""
    try:
        final, st, body, secs = get(url)
        if st != 200:
            why = f"answered {st}"
        elif is_wall(st, body):
            why = "showed a robot test or an empty page"
    except urllib.error.HTTPError as e:
        why = f"answered {e.code}"
        gone = e.code in (404, 410)
    except Exception as e:  # noqa: BLE001
        why, gone = type(e).__name__, True
    else:
        gone = False
    if not why:
        return score(final, st, body, secs, now_year)
    how = proven_dead(url, get, dns) if gone else ""
    if how:
        return {"score": 0, "why": ["down: " + ("the web address no longer exists" if how == "no such address" else "the home page answers " + how)], "down": True}
    return {"score": 0, "why": [f"could not tell ({why})"], "unclear": True}


def run(leads: list, get=fetch, workers: int = 16, today: dt.date | None = None, dns=_dns) -> dict:
    today = today or dt.date.today()
    out = {}
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(check_one, L, today.year, get, dns): L["id"] for L in leads if isinstance(L, dict) and L.get("id")}
        for f in cf.as_completed(futs):
            out[futs[f]] = dict(f.result(), checked=today.isoformat())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Redesign score: one home-page check per business that already has a site")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    leads = (json.load(open(REDESIGN, encoding="utf-8")).get("leads") or []) if os.path.exists(REDESIGN) else []
    if a.limit:
        leads = leads[: a.limit]
    res = run(leads)
    doc = {"v": 1, "kind": "redesign-scores", "checked": dt.date.today().isoformat(), "count": len(res),
           "note": "technical facts of each home page only (https, viewport, newest (c) year, speed, size, old code); no personal data, no page text",
           "scores": dict(sorted(res.items()))}
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    up = [v for v in res.values() if not v.get("down") and not v.get("unclear")]
    print(f"  [OK] {len(res)} sites checked, {len(up)} up, {sum(1 for v in res.values() if v.get('down'))} proven down, {sum(1 for v in res.values() if v.get('unclear'))} could not tell; score >= 5: {sum(1 for v in up if v['score'] >= 5)} -> {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
