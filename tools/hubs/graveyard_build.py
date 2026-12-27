"""Data hub `graveyard`: every idea on the tested and rejected list and why it died, as a field of lamps (wave 12-26, lane d-bots) -> nq/hubs/graveyard.json.

    python -X utf8 tools/hubs/graveyard_build.py [--out PATH] [--check]     # new entries that have no plain name yet are printed and named by rule

Reads docs/TESTED_AND_REJECTED.md (one top bullet = one idea; the same idea written down twice counts once), the plain names in graveyard_names.txt
(key, family, cause, name | why) and the foundry count. The cause is our one-word reading of the written verdict. Nothing with $, an account word or a
bot name goes out. Reads the repo only, no network."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

from tradesky_build import ROOT, out_path, write

LIST = os.path.join(ROOT, "docs", "TESTED_AND_REJECTED.md")
NAMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graveyard_names.txt")
BOARD = os.path.join(ROOT, "research", "foundry", "leaderboard.json")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "graveyard.json")
CAUSES = [["W", "No better than our rules", "It changed the rules we already have, and they did not get better, or got worse."],
          ["C", "Lost once costs were in", "It did not make enough to pay for its own fills."],
          ["O", "Worked, then stopped", "It looked good in one stretch and lost in the next one."],
          ["L", "No better than luck", "Random entries or a coin did about as well."],
          ["F", "Too few trades to know", "It fired too rarely to prove anything."],
          ["T", "Could not be used", "The test needed something we cannot trade or cannot know in time."],
          ["P", "Still on paper watch", "Not dead: it missed the bar and is only being watched."]]
FAMS = {"tr": "Trend", "mr": "Reversal and fades", "br": "Breakouts", "lv": "Price levels", "nw": "News days", "ca": "Calendar", "fl": "Order flow", "ml": "Models and AI",
        "ss": "Time of day", "sz": "Size and risk", "ex": "Stops and exits", "fi": "Filters and tweaks", "mk": "Other markets", "ic": "Smart money", "vo": "Fear gauges", "mx": "Big hunts"}
BAD = re.compile(r"\$|\bscalper|\bpayday|\b(LIT|ATLAS|Zlarior|Rapid|EMA|BLITZ|POSEIDON|AEGIS|MFFU)\b|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount", re.I)
GUESS = [("F", r"too rare|too few|does not fire|never fires|n(?:=| )\d\b|untestable"), ("P", r"paper (?:watch|lead|shadow)|WATCH"), ("L", r"chance|luck|coin|placebo p 0\.[2-9]|holm 1\.0|same as random"),
         ("W", r"live |today|LIT|ATLAS|worse"), ("O", r"loses (?:both|jul|jan|2026|fresh)|decayed|flip"), ("C", r"")]


def entries(text: str) -> list[str]:
    out = []
    for ln in text.split("\n"):
        if ln.startswith("- "):
            out.append(ln[2:])
        elif out and ln.startswith("  "):
            out[-1] += " " + ln.strip()
    return out


def key(e: str) -> str:
    """from the words of the entry without its bracketed file names and split dates, so one shared opening line does not make two ideas one"""
    return hashlib.md5(re.sub(r"\W+", "", re.sub(r"\([^()]*\)", "", e)[:260]).lower().encode()).hexdigest()[:10]


def names() -> dict:
    out = {}
    for ln in open(NAMES, encoding="utf-8"):
        m = re.match(r"(\w{10}) (?:=|(\w\w) (\w) ([^|\n]+?)(?: \| (.+))?)\s*$", ln)
        if m:
            out[m[1]] = None if not m[2] else (m[2], m[3], m[4].strip(), (m[5] or "").strip())
    return out


def guess(e: str) -> tuple:
    """a new entry before somebody writes its plain name: the first words, cleaned, and the first cause whose words are there"""
    t = re.sub(r"\(.*", "", re.sub(r"[`*]", "", re.sub(r"^\**(20\d\d-\d\d-\d\d )?", "", e))).split(":")[0].split(". ")[0].strip()
    t = re.sub(r"\b(FOUNDRY|NIGHT|FLOW BASE|WAVE \w+|W\d|s-\w+|[a-z]-\w+)\b", "", t)
    t = re.sub(r"\s+", " ", BAD.sub("", t)).strip(" ,-")
    t = (t[:52].rsplit(" ", 1)[0] if len(t) > 52 else t) or "New idea, not named yet"
    return "fi", next(c for c, rx in GUESS if re.search(rx, e, re.I)), t[0].upper() + t[1:], ""


WORDS = ("VWAP RSI MACD Bollinger Ichimoku Supertrend Turtle Donchian Keltner ADX Fibonacci gap ORB VIX VXN gamma DIX CPI NFP PPI FOMC ISM Fed PDH PDL Asia London lunch overnight Monday Friday weekend "
         "holiday month-end moon Halloween pairs SMT ICT FVG CISD Judas killzone inducement sweep breakeven trail partial re-entry scalp footprint delta CVD absorption imbalance POC value-area profile TPO momentum "
         "mean-reversion divergence pullback breakout reversal regime volatility HMM logistic boosting meta-label Kalshi crude gold ES minis Monte-Carlo walk-forward").split()


def words(e: str, title: str) -> str:
    low = title.lower()
    return " ".join(w for w in WORDS if re.search(r"(?<![\w/])" + re.escape(w).replace("\\-", "[- ]") + r"s?(?![\w/])", e, re.I if len(w) > 3 else 0) and w.lower() not in low) + (" Fed" if "FOMC" in e and "fed" not in low else "")


def versions(e: str) -> int:
    v = [int(x.replace(",", "")) for x in re.findall(r"\b(\d{1,3}(?:,\d{3})+|\d{1,4})\s+(?:pre-registered |pre-declared |registered |structural |single |state-dependent |frozen |lane |LIT |two-period |textbook |published |size |grammar )*(?:variants|versions|ideas|tests|cells|rules|cards|strategies|sizers|weightings)\b", e)]
    return max([x for x in v if not 2019 <= x <= 2030] or [1])


def won(e: str):
    """points won for each 1 lost: 2021-25, Jan-Jun 2026, Jul to Oct 16, after. Only the foundry rounds, which write them in that order"""
    if not re.search(r"FOUNDRY", e[:40]):
        return None
    m = re.search(r"PF (\d[\d.]*) / (\d[\d.]*) / (\d[\d.]*) / (\d[\d.]*)", e)
    x = [round(float(v), 2) for v in m.groups()] if m else None
    return x if x and max(x) < 20 else None


def build(show=False) -> dict:
    N, E, rows, seen = names(), entries(open(LIST, encoding="utf-8").read()), [], set()
    fk = list(FAMS)
    ck = [c[0] for c in CAUSES]
    new = 0
    for e in E:
        k = key(e)
        if k in seen or (k in N and N[k] is None):
            continue
        seen.add(k)
        got = N.get(k)
        if not got:
            got, new = guess(e), new + 1
            if show:
                print("no plain name yet:", k, *got[:3])
        fam, cause, title, why = got
        if BAD.search(title + " " + why):
            raise SystemExit("not for the public page: " + title)
        d = re.search(r"20\d\d-\d\d-\d\d", e)
        rows.append([title, fk.index(fam), ck.index(cause), d[0] if d and d[0] >= "2026-10-01" else None, versions(e), why, won(e), words(e, title)])
    for i, r in enumerate(rows):                                      # an old line without a date: the date of the nearest dated line above it
        r[3] = r[3] or next((q[3] for q in rows[i::-1] if q[3]), rows[0][3])
    n = [sum(r[2] == i for r in rows) for i in range(len(CAUSES))]
    b = json.load(open(BOARD, encoding="utf-8"))
    dead = len(rows) - n[-1]
    return {"id": "graveyard", "v": 1, "asof": max(r[3] for r in rows), "since": min(r[3] for r in rows), "n": len(rows), "unnamed": new,
            "one": f"{len(rows)} ideas tested, {dead} dead. {n[1] + n[2] + n[3]} of them lost to costs, stopped working or were luck. {n[0]} did not improve the rules we have. {n[-1]} are still on paper watch.",
            "headline": f"In the biggest round, {b['tested']} known strategies in {b['n_variants_total']:,} versions took the same exam on NQ. {b['survived'] or 'None'} passed.",
            "round": [b["tested"], b["n_variants_total"], b["survived"]], "src": "The desk's own tested and rejected list, on NQ futures bars since 2021 with costs in",
            "causes": [[c[1], c[2], n[i]] for i, c in enumerate(CAUSES)], "fams": list(FAMS.values()), "ideas": rows}


if __name__ == "__main__":
    doc = build(True)
    s = write(doc, out_path(OUT), "--check" in sys.argv)
    print("graveyard", len(s), "bytes", doc["asof"], doc["n"], doc["one"], doc["headline"], doc["causes"])
