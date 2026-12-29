"""PROOF OF LIFE: no draft and no call for a shop nobody can show to be open, good and in that trade (owner's lead, 2026-12-27).

    python -X utf8 -m agency.nightly.proof                      every shop in proven.json: passes, or why not
    python -X utf8 -m agency.nightly.proof find frederick,hagerstown [plumbing,auto-repair]
                                                               reads public review lists, joins them to the private leads by phone or name, and
                                                               writes who is worth a closer look to data/agency_bot/to_prove.json (private)

"No website found" and "new on the map" say nothing about a shop being open. A shop passes only with a record in agency/nightly/proven.json that a
person or Claude filled in from the public listing: what was seen, where and when. `find` never writes that file: a robot's match is not proof.
It reads only pages that open without an account, one a second, and stops at the first refusal.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import subprocess
import sys
import time

from agency import bot as B

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proven.json")
CALLS = os.path.join(B.ROOT, "tools", "web_public", "agency", "portal", "calllist.json")
MIN_REVIEWS, MIN_STARS, MAX_AGE, FRESH_LOOK = 10, 4.3, 365, 60
FRAUD = re.compile(r"\bscam|\bfraud|took (?:my|our|the) (?:money|deposit)|never (?:came back|showed up again|finished)|\bstole|ripped (?:me|us) off|vanished|disappeared with", re.I)
TRADE_WORDS = {  # what the listing itself must say (its category or its customers), not the map
    "roofing": r"roof|shingle", "hvac": r"heat(?!er)|furnace|cooling|air condition|hvac|boiler|heat pump", "plumbing": r"plumb|water heater|faucet|drain|toilet|pipe|leak",
    "electrical": r"electric|outlet|breaker|panel|wiring", "remodel": r"remodel|kitchen|bathroom|basement|addition", "painting": r"paint", "landscaping": r"lawn|landscap|mow|garden|patio",
    "auto": r"auto repair|\bcar\b|vehicle|mechanic|brake|oil change", "decks": r"deck|porch", "detailing": r"detail|polish|ceramic|car wash", "dental": r"dent|teeth", "salon": r"hair|salon", "barber": r"barber|haircut", "restaurant": r"restaurant|food|menu"}
SITE_OK = ("none", "facebook_only", "down")     # what "no website of their own" may mean; "down" = theirs does not open


def _age(day, today):
    try:
        return (today - dt.date.fromisoformat(str(day)[:10])).days
    except ValueError:
        return 10 ** 6


def problems(r: dict | None, today: dt.date, sites=SITE_OK) -> list:
    """[] = this shop may get a draft and a call. Everything that is missing counts against it."""
    if not r:
        return ["no proof of life on file"]
    out = []
    if not any(re.match(r"https://", str(x)) for x in r.get("listing") or []):
        out.append("no public listing")
    if int(r.get("reviews") or 0) < MIN_REVIEWS:
        out.append(f"only {int(r.get('reviews') or 0)} reviews (needs {MIN_REVIEWS})")
    if float(r.get("stars") or 0) < MIN_STARS:
        out.append(f"{r.get('stars') or 'no'} stars (needs {MIN_STARS})")
    if not 0 <= _age(r.get("newest"), today) <= MAX_AGE:
        out.append("no review from the last 12 months")
    if not 0 <= _age(r.get("seen"), today) <= FRESH_LOOK:
        out.append(f"nobody looked in the last {FRESH_LOOK} days")
    rx = TRADE_WORDS.get(r.get("trade_key") or "")
    if not rx or not re.search(rx, " ".join(r.get("trade_seen") or []), re.I):
        out.append("the listing does not say this trade")
    if r.get("own_site") not in sites:
        out.append("has a website, or nobody checked")
    if not r.get("site_checked"):
        out.append("no note on how the website was looked for")
    if r.get("chain") is not False or B.CHAIN_WORDS.search(str(r.get("name") or "")):
        out.append("a chain, or nobody checked")
    if r.get("complaints") != []:
        out.append("a money complaint, or nobody checked")
    if len(r.get("services") or []) < 3:
        out.append("no services noted from the listing")
    if FRAUD.search(" ".join(r.get("praise") or [])):
        out.append("the notes mention a money complaint")
    return out


def load(path=None) -> list:
    return [r for r in (B.rj(path or FILE) or {}).get("shops") or [] if r.get("id")]


def leads(pool: list, today: dt.date, path=None, calls=None) -> list:
    """the proven shops as leads: from the private list if they are in it, else from the public call list (same businesses, with the phone)"""
    by = {x["id"]: x for x in pool}
    more = {x["id"]: x for x in (B.rj(calls or CALLS) or {}).get("leads") or []}
    out = []
    for r in load(path):
        if problems(r, today):
            continue
        L = next((d[i] for d in (by, more) for i in (r["id"], *(r.get("also") or [])) if i in d), None)        # the same shop can be on the map twice
        if not L or not B.phone10(L.get("phone")):
            continue
        site = "down" if r["own_site"] == "down" else "none"
        out.append({"why": [], "state": "MD", "website": "", "email": "", **{k: v for k, v in L.items() if k not in ("site", "hours", "trade", "why")}, "id": r["id"], "phone10": B.phone10(L["phone"]), "clean": r["name"], "town": r.get("town") or L["town"],
                    "key": r["trade_key"], "site": site, "hours": r.get("hours") or "", "rank": int(r.get("rank") or 0), "proof": r})
    return sorted(out, key=lambda x: -x["rank"])


# ------------------------------------------------------------------------------------------------ find
def _get(path):
    time.sleep(1)
    r = subprocess.run(["curl", "-sSL", "-m", "25", "-w", "\n%{http_code}", "https://reviews.birdeye.com/" + path], capture_output=True, text=True, errors="replace")
    body, _, code = r.stdout.rpartition("\n")
    if code in ("401", "403", "429"):
        raise SystemExit(f"[STOP] the review list refused ({code}). Not worked around: try another day or look by hand.")
    return body if code == "200" else ""


def parse_list(h: str) -> list:
    out = []
    for m in re.finditer(r'"@type":"LocalBusiness","name":"((?:[^"\\]|\\.)*)","url":"([^"]+)".*?"address":\{(.*?)\}', h):
        r, s = re.search(r'"ratingValue":([\d.]+),"reviewCount":(\d+)', m[0]), re.search(r'"streetAddress":"([^"]*)"', m[3])
        out.append({"name": html.unescape(json.loads('"' + m[1] + '"')), "url": m[2], "street": s[1] if s else "", "stars": float(r[1]) if r else 0.0, "reviews": int(r[2]) if r else 0})
    return out


def match(shops: list, pool: list) -> list:
    """review-list shops with enough good reviews that are also in the leads (same name in the same town or on the same house number)"""
    by = {}
    for L in pool:
        by.setdefault(B.name_key(L["name"]), []).append(L)
    out = []
    for s in shops:
        if s["reviews"] < MIN_REVIEWS or s["stars"] < MIN_STARS or B.CHAIN_WORDS.search(s["name"]):
            continue
        num = (re.match(r"\d+", s["street"]) or [""])[0]
        for L in by.get(B.name_key(s["name"])) or []:
            if L.get("site") in ("none", "down", "no_site", "site_down", None) and (str(L.get("town", "")).lower() == s["town"].lower() or num and str(L.get("street") or "").startswith(num + " ")):
                out.append({**s, "id": L["id"], "lead_town": L.get("town"), "todo": "open the listing: newest review, trade, complaints; search for a website"})
                break
    return sorted({x["id"]: x for x in out}.values(), key=lambda x: (-x["stars"], -x["reviews"]))


def find(towns, cats, priv=B.PRIVATE_DIR) -> list:
    shops = []
    for t in towns:
        for c in cats:
            for p in range(1, 7):
                got = [{**x, "town": t.replace("-", " ")} for x in parse_list(_get(f"d/{c}/{t}-md" + (f"/?page={p}" if p > 1 else "")))]
                new = [x for x in got if x["url"] not in {y["url"] for y in shops}]
                shops += new
                if len(new) < 8:
                    break
    pool = (B.rj(os.path.join(priv, "leads.json")) or {}).get("leads") or []
    pool += [{**x, "site": x.get("lane")} for x in (B.rj(CALLS) or {}).get("leads") or []]
    out = match(shops, pool)
    B.wj(os.path.join(priv, "to_prove.json"), {"private": True, "made": B.now_iso(), "read": len(shops), "shops": out}, indent=1)
    print(f"{len(shops)} listings read, {len(out)} worth a closer look -> data/agency_bot/to_prove.json")
    return out


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    ok = re.compile(r"[a-z-]+(?:,[a-z-]+)*")
    if a[:1] == ["find"] and len(a) > 1 and all(ok.fullmatch(x) for x in a[1:]):
        find(a[1].split(","), a[2].split(",") if len(a) > 2 else ["plumbing", "roofing", "electricians", "heating-air-conditioning-hvac", "auto-repair"])
        return 0
    if a:
        print(__doc__)
        return 2
    for r in load():
        bad = problems(r, dt.date.today())
        print(("PASS  " if not bad else "NO    ") + f"{r['name']}, {r.get('town')}: {r.get('stars')} from {r.get('reviews')}" + (" | " + "; ".join(bad) if bad else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
