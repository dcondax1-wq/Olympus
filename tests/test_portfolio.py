"""PORTFOLIO (owner 2026-12-21: "a portfolio card on the main screen ... everything the spyders learn should be pushed to give the best
investments"). tools/money/portfolio.py -> nq/hubs/portfolio.json, the Portfolio page and Home's Portfolio card + Chart button.

    python -X utf8 -m tests.test_portfolio        (static + offline fixture, a few seconds, no browser, no network)

a. builder selftest (offline fixture): schema, 4-8 ideas, honesty line, no $, no Yahoo, thin / disagreeing spiders never make an idea,
   weights <= 25%, the ledger kept across nights, no signals file = no invented picks.
b. the published file: v1 portfolio, honesty line, no $ / Yahoo / private words, not the sample book.
c. pages: portfolio.html (theme.js first, slot, honesty line, portfolio.js, no innerHTML), Home has the Chart button to nq/terminal.html
   and the Portfolio card (pfcard.js, honesty line) above the wallet; rooms.js has Portfolio (Money) and NQ chart -> nq/terminal.html;
   the nightly runs portfolio.py; no Yahoo in any of the new files.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REN = os.path.join(ROOT, "tools", "web_public", "renaissance")
RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"))


def rd(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def main():
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join("tools", "money", "portfolio.py"), "--selftest"], cwd=ROOT, capture_output=True, text=True, timeout=120)
    check("a. portfolio.py --selftest (offline fixture: schema, honesty, no $, no Yahoo, evidence gate, ledger kept)", r.returncode == 0 and "selftest: OK" in r.stdout, r.stdout[-600:] + r.stderr[-300:])
    p = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "portfolio.json")
    t = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    d = json.loads(t) if t else {}
    check("b. nq/hubs/portfolio.json: v1 portfolio with summary / ideas / curve / record, the honesty line",
          d.get("id") == "portfolio" and d.get("v") == 1 and all(k in d for k in ("summary", "ideas", "curve", "record", "watching")) and d.get("honesty") == "Paper portfolio \u00b7 research, not advice")
    check("b. published file: no $, no Yahoo, no hidden bot, not the sample book", "$" not in t and "yahoo" not in t.lower() and "blitz" not in t.lower() and d.get("book_source") != "sample")
    check("b. 0-8 ideas, each with evidence n / hit rate, wrong-if, risk, weight <= 25%",
          len(d.get("ideas", [])) <= 8 and all(i.get("evidence") and all("n" in e and "hit_rate" in e for e in i["evidence"]) and i.get("wrong_if") and i.get("risk") and i["weight_pct"] <= 25 for i in d.get("ideas", [])))
    h, js, home, pc, pcss = rd("tools/web_public/renaissance/portfolio.html"), rd("tools/web_public/renaissance/portfolio.js"), rd("tools/web_public/renaissance/home.html"), rd("tools/web_public/renaissance/pfcard.js"), rd("tools/web_public/renaissance/pfcard.css")
    check("c. portfolio.html: theme.js before the CSS, a theme slot, the honesty line, portfolio.js, Inter (no serif)",
          0 < h.find('src="theme.js') < h.find('<link rel="stylesheet" href="portfolio.css') and "data-theme-slot" in h and "Paper portfolio \u00b7 research, not advice" in h
          and 'src="portfolio.js' in h and "serif" not in rd("tools/web_public/renaissance/portfolio.css").replace("sans-serif", "").replace("no serif", ""))
    check("c. portfolio.js / pfcard.js: text as text (no innerHTML), only local data", "innerHTML" not in js + pc and not re.search(r"https?://", (js + pc).replace("http://www.w3.org/2000/svg", "")))
    check("c. Home: the Chart button -> ../nq/terminal.html beside Find anything; the Portfolio card -> portfolio.html with the honesty line, above the wallet",
          'class="w-chart"' in home and 'href="../nq/terminal.html"' in home and 'id="pfcard" href="portfolio.html"' in home
          and "Paper portfolio \u00b7 research, not advice" in home and home.find('id="pfcard"') < home.find('id="wstack"') and 'src="pfcard.js' in home and 'href="pfcard.css' in home)
    rooms = rd("tools/web_public/renaissance/rooms.js")
    check("c. rooms.js: Portfolio in Money, NQ chart -> ../nq/terminal.html (one chart entry)", '"href": "portfolio.html"' in rooms and '"t": "NQ chart", "d": "The one chart' in rooms and "index.html#chartCard" not in rooms)
    tr = rd("tools/web_public/renaissance/trading.html")
    check("c. trading.html: NQ chart -> the Quant Terminal, no second chart row", '<a href="../nq/terminal.html"><span><b>NQ chart</b>' in tr and "#chartCard" not in tr and tr.count("nq/terminal.html") == 1)
    check("c. the nightly runs portfolio.py (tools/hubs/nightly.py DATA_HUBS, research/runner/JOBS.md), docs/DATA_FLOW.md names it",
          "portfolio.py" in rd("tools/hubs/nightly.py") and "tools/money/portfolio.py" in rd("research/runner/JOBS.md") and "tools/money/portfolio.py" in rd("docs/DATA_FLOW.md"))
    src = rd("tools/money/portfolio.py")
    check("c. portfolio.py: stdlib urllib, the Olympus-research UA, 10 s timeout, never Yahoo",
          'UA = "Olympus-research/1.0"' in src and "TIMEOUT = 10" in src and not re.search(r"yahoo\.|finance\.yahoo|query\d\.", src.lower()) and "import requests" not in src)
    check("c. pfcard.css: no gold (hue 34-60 hex)", not re.search(r"#(?:F5C|D4A|C9A|E6B|FFD7|DAA5|B8860B)", pcss, re.I))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
