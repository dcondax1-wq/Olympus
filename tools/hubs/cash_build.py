"""Data hub "Money soon" (night-1228, lane newhubs): real ways to get cash in 7, 30 and 60 days, checked by hand, sorted best first.

    python -X utf8 tools/hubs/cash_build.py [--src research/night1228/cash/cash.json] [--out FILE] [--today 2026-12-29]

Input: the cash lane's file (every row has its sources and the day they were read). This script fetches nothing and invents nothing: it drops
offers whose last day is over, works out what is likely by day 30 and day 60 weighed by the chance, and takes town names out (this file is public:
a page address with a town or a map point in it becomes the firm's front page). No file, or a file without rows = the last good output stays.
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
SHORT = {"local-shifts": "Paid local shifts", "wells-500": "Wells Fargo offer", "sell-own": "Sell your things", "chase-175": "Chase, no paycheck", "secu-350": "Credit union offer", "capitalone-250": "Capital One offer",
         "chase-400": "Chase, with paychecks", "school-sub": "School substitute", "tech-help": "Tech help at home", "unclaimed": "Lost money search", "paid-research": "Paid interviews", "ai-rating": "AI rating work",
         "truist-500": "Truist offer", "medical-study": "Paid health study", "snow-list": "Snow shoveling", "cut-waste": "Cancel unused things", "class-action": "Court settlements", "sheet-report": "Report build job", "trading-tools": "Chart tool fixes", "webull-160": "Webull gift card", "coinbase-100": "Coinbase gift card"}
ONE_OF = [("chase-175", "chase-400"), ("webull-160", "coinbase-100")]                      # the bank pays only one of these: a total counts the better one, never both
PLACES = [(r"\bSpherion (Frederick|Hagerstown|Baltimore)\b", "the Spherion office"), (r"most Marylanders are", "most people in its state are"), (r"\bMaryland resident\b", "Living in its state"), (r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d+ [AP]M: ", ""),
          (r": Instawork app$", " in the Instawork app"), (r",? and you said no trades: skip it unless you decide otherwise", ": skip it if you want no trades"), (r"\s*(near|in|for|around) (Frederick( County)?|Hagerstown|Baltimore)\b", " near you"), (r",? ?Frederick County( Public)? [Ss]chools", ", local schools"), (r"\b(the )?(Spherion )?Frederick office\b", "the Spherion office"),
          (r"\b(Frederick( County)?|Hagerstown|Baltimore)\b", "local")]
NEED = ("id", "name", "kind", "usd30_likely", "usd60_likely", "days_to_cash", "chance_pct", "steps", "risk", "source")


def plain(s: str) -> str:
    for a, b in PLACES:
        s = re.sub(a, b, s)
    s = s.replace("KIT.md", "the text kit")
    s = re.sub(r"\s+", " ", s).strip()
    return s[:1].upper() + s[1:]


def link(u: str) -> str | None:
    if not re.fullmatch(r"https://[^\s\"'<>]+", u or ""):
        return None
    p = urlsplit(u)
    return "https://%s/" % p.netloc if re.search(r"frederick|hagerstown|baltimore|fcps|-?\d{2}\.\d{3,},-?\d{2}\.\d{3,}", p.path + p.query, re.I) else None if re.search(r"fcps|frederick", p.netloc) else u


def row(r: dict) -> dict:
    links, seen = [], set()
    for s in r["source"]:
        u = link(s.get("u"))
        if u and u not in seen:
            seen.add(u)
            links.append({"name": urlsplit(u).netloc.replace("www.", ""), "url": u})
    checked = min((s["checked"] for s in r["source"] if s.get("checked")), default=None)
    return {"id": r["id"], "name": plain(re.sub(r"\s*\(.*?\)", "", r["name"])), "short": SHORT.get(r["id"]) or " ".join(plain(r["name"]).split()[:3]), "kind": r["kind"], "d30": r["usd30_likely"], "d60": r["usd60_likely"],
            "hi30": r.get("usd30_high"), "days": r["days_to_cash"], "hours": r.get("hours"), "up": r.get("upfront_usd") or 0, "chance": r["chance_pct"], "steps": [plain(s) for s in r["steps"]], "needs": [plain(s) for s in r.get("needs", [])],
            "risk": plain(r["risk"]), "tax": plain(r.get("tax") or ""), "ends": r.get("deadline"), "links": links[:3], "checked": checked}


def by_day(r: dict, day: int) -> float:
    """dollars likely on the table by that day, if it works: nothing before the first money, then the file's day-30 and day-60 figures, a straight line between"""
    if day < r["days"]:
        return 0.0
    return float(r["d30"]) if day <= 30 else r["d30"] + (r["d60"] - r["d30"]) * (min(day, 60) - 30) / 30


def weighed(rows: list, day: int) -> int:
    v = {r["id"]: by_day(r, day) * r["chance"] / 100 for r in rows}
    for a, b in ONE_OF:
        if a in v and b in v:
            v[min((a, b), key=lambda k: v[k])] = 0
    return round(sum(v.values()))


def build(src: dict, today: str) -> dict:
    for r in src["rows"]:
        miss = [k for k in NEED if r.get(k) is None]
        if miss:
            raise ValueError("%s has no %s" % (r.get("id"), ", ".join(miss)))
    al = [row(r) for r in src["rows"]]
    live = [r for r in al if not r["ends"] or r["ends"] >= today]
    if not live:
        raise ValueError("no offer is still open")
    best = next((r for r in live if r["d30"]), live[0])          # the file is sorted best first; the top one that pays inside 30 days
    one = "Start with %s: about %s dollars in 30 days, first money after about %d days. It is %d in 100 likely to work." % (best["name"][0].lower() + best["name"][1:], format(best["d30"], ","), best["days"], best["chance"])
    return {"id": "cash", "asof": min(r["checked"] for r in live if r["checked"]), "made": src.get("made", "")[:10], "one": one, "best": best["id"], "w30": weighed(live, 30), "w60": weighed(live, 60), "one_of": ONE_OF,
            "rows": live, "closed": [r["name"] for r in al if r not in live], "source": "Each offer's own page, opened by hand; the amounts, days and chances are estimates, not promises"}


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
