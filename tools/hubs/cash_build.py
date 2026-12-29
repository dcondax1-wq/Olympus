"""Data hub "Money soon" (night-1228, lane newhubs): real ways to get cash in 7, 30 and 60 days, checked by hand, sorted best first.

    python -X utf8 tools/hubs/cash_build.py [--src research/night1228/cash/cash.json] [--out FILE] [--today 2026-12-29]

Input: the cash lane's file (every row has its sources and the day they were read). This script fetches nothing and invents nothing: it drops
offers whose last day is over and never adds rows up (some are either / or, all cost hours), stops if a place name is in the text, and keeps map points out (this file is public:
a page address with a map point in it becomes the site's front page; the cash lane's file already has no local names). No file, or a file without rows = the last good output stays.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cross_core as cc  # noqa: E402

SRC = os.path.join(cc.ROOT, "research", "night1228", "cash", "cash.json")
OUT = os.path.join(cc.OUT, "cash.json")
SHORT = {"tax-support": "TurboTax help", "site-testing": "Test websites", "local-shifts": "Paid local shifts", "wells-500": "Wells Fargo offer", "sell-own": "Sell your things", "chase-175": "Chase, no paycheck", "credit-union-350": "Credit union offer", "capitalone-250": "Capital One offer",
         "chase-400": "Chase, with paychecks", "school-sub": "School substitute", "tech-help": "Tech help at home", "unclaimed": "Lost money search", "paid-research": "Paid interviews", "ai-rating": "AI rating work",
         "truist-500": "Truist offer", "medical-study": "Paid health study", "snow-list": "Snow shoveling", "cut-waste": "Cancel unused things", "class-action": "Court settlements", "sheet-report": "Report build job", "trading-tools": "Chart tool fixes", "webull-160": "Webull gift card", "coinbase-100": "Coinbase gift card"}
WORDS = [(r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d+ [AP]M: ", ""), (r": Instawork app$", " in the Instawork app"), (r",? and you said no trades: skip it unless you decide otherwise", ": skip it if you want no trades"),
         (r"^A local credit union: \$(\d+) for", r"Local credit union: $\1 for")]
NEED = ("id", "name", "kind", "usd30_likely", "usd60_likely", "days_to_cash", "chance_pct", "steps", "risk", "source")


def plain(s: str) -> str:
    for a, b in WORDS:
        s = re.sub(a, b, s)
    s = s.replace("KIT.md", "the text kit")
    s = re.sub(r"\s+", " ", s).strip()
    return s[:1].upper() + s[1:]


def link(u: str) -> str | None:
    if not re.fullmatch(r"https://[^\s\"'<>]+", u or ""):
        return None
    p = urlsplit(u)
    return "https://%s/" % p.netloc if re.search(r"-?\d{2}\.\d{3,},-?\d{2}\.\d{3,}", p.path + p.query) else u


def row(r: dict) -> dict:
    links, seen = [], set()
    for s in r["source"]:
        u = link(s.get("u"))
        if u and u not in seen:
            seen.add(u)
            links.append({"name": urlsplit(u).netloc.replace("www.", ""), "url": u})
    checked = min((s["checked"] for s in r["source"] if s.get("checked")), default=None)
    return {"id": r["id"], "name": plain(re.sub(r"\s*\(.*?\)", "", r["name"])), "short": SHORT.get(r["id"]) or " ".join(plain(r["name"]).split()[:3]), "kind": r["kind"], "d30": r["usd30_likely"], "d60": r["usd60_likely"],
            "hi30": r.get("usd30_high"), "days": r["days_to_cash"], "hours": r.get("hours"), "up": r.get("upfront_usd") or 0, "pay": bool(r.get("needs_paycheck")), "either": r.get("either_or") or [], "chance": r["chance_pct"], "steps": [plain(s) for s in r["steps"]], "needs": [plain(s) for s in r.get("needs", [])],
            "risk": plain(r["risk"]), "tax": plain(r.get("tax") or ""), "ends": r.get("deadline"), "links": links[:3], "also": [s["t"] for s in r["source"] if not s.get("u")][:2], "checked": checked}


# this site is public: nothing on the page may say where anybody lives, and no list on it may be added up into one amount
PLACE = re.compile(r"frederick|hagerstown|baltimore|maryland|\bsecu\b|spherion|comptroller|-?\d{2}\.\d{3,},\s*-?\d{2}\.\d{3,}", re.I)
LEFT_OUT = {"medical-study", "class-action"}


def build(src: dict, today: str) -> dict:
    for r in src["rows"]:
        miss = [k for k in NEED if r.get(k) is None]
        if miss:
            raise ValueError("%s has no %s" % (r.get("id"), ", ".join(miss)))
    al = [row(r) for r in src["rows"] if r["id"] not in LEFT_OUT]
    live = [r for r in al if not r["ends"] or r["ends"] >= today]
    if not live:
        raise ValueError("no offer is still open")
    best = next((r for r in live if r["d30"]), live[0])          # the file is sorted best first; the top one that pays inside 30 days
    one = "Start with %s: about %s dollars in 30 days for about %g hours of work, first money after about %d days. It is %d in 100 likely to work." % (best["name"][0].lower() + best["name"][1:], format(best["d30"], ","), best["hours"], best["days"], best["chance"])
    d = {"id": "cash", "asof": min(r["checked"] for r in live if r["checked"]), "made": src.get("made", "")[:10], "one": one, "best": best["id"], "rows": live,
         "source": "Each offer's own page, opened by hand; the amounts, days and chances are estimates, not promises"}
    hit = PLACE.search(json.dumps(d))
    if hit:
        raise ValueError("a place name is in the file (%s)" % hit[0])
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--today", default=dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat())
    a = ap.parse_args(argv)
    try:
        d = build(json.load(open(a.src, encoding="utf-8")), a.today)
    except (OSError, ValueError, KeyError) as e:
        print("cash: %s; last good file kept" % str(e)[:140])
        return 0 if os.path.isfile(a.out) else 1
    cc.write(a.out, d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
