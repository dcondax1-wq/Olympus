"""SPIDER PICKS (owner 2026-12-21: "a portfolio card on the main screen ... It shouldn't be paper ... I need accurate data of what the
spiders are thinking"). tools/money/portfolio.py -> nq/hubs/portfolio.json, the Spider Picks page and Home's card + Chart button.

    python -X utf8 -m tests.test_portfolio        (static + offline fixture, a few seconds, no browser, no network)

a. builder selftest (offline fixture): schema, picks with buy zone / stop / target / weight <= 10% / risk to stop / why, the risk line,
   no $, no Yahoo, thin / disagreeing spiders never make a pick, the ledger kept across nights, no inputs = no invented picks.
b. the published file: Spider Picks, the risk line, no $ / Yahoo / private words, not the sample book; no bulk price series in git.
c. pages: portfolio.html (theme.js first, slot, honesty line, portfolio.js, no innerHTML), Home has the Chart button to renaissance/livechart.html (owner 12-26)
   and the Portfolio card (pfcard.js, honesty line) on Home; rooms.js has Portfolio (Money) and Order flow chart -> nq/terminal.html;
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
    check("a. portfolio.py --selftest (offline fixture: schema, levels, risk line, no $, no Yahoo, evidence gate, ledger kept)", r.returncode == 0 and "selftest: OK" in r.stdout, r.stdout[-600:] + r.stderr[-300:])
    p = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "portfolio.json")
    t = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    d = json.loads(t) if t else {}
    check("b. nq/hubs/portfolio.json: Spider Picks with summary / picks / watching / track / curve, the risk line",
          d.get("id") == "portfolio" and d.get("title") == "Spider Picks" and all(k in d for k in ("summary", "picks", "curve", "track", "watching"))
          and d.get("risk_line") == "Picks can lose money \u00b7 every pick has a stop")
    check("b. published file: no $, no Yahoo, no hidden bot, not the sample book", "$" not in t and "yahoo" not in t.lower() and "blitz" not in t.lower() and d.get("book_source") != "sample")
    check("b. 0-8 picks, each with why (n / hit rate or a tested factor), buy zone, stop, target, weight <= 10%, risk to stop",
          len(d.get("picks", [])) <= 8 and all(p.get("evidence") and p.get("wrong_if") and p["stop_pct"] > 0 and p["target_pct"] > 0 and p["buy_within_pct"] > 0
                                               and p["weight_pct"] <= 10 and "risk_to_stop_pct" in p for p in d.get("picks", [])))
    check("b. no bulk price series in git (no prices fixture; synthetic closes in --fixture)", not os.path.exists(os.path.join(ROOT, "tools", "money", "fixtures", "prices.sample.json")))
    h, js, home, pc, pcss = rd("tools/web_public/renaissance/portfolio.html"), rd("tools/web_public/renaissance/portfolio.js"), rd("tools/web_public/renaissance/home.html"), rd("tools/web_public/renaissance/pfcard.js"), rd("tools/web_public/renaissance/pfcard.css")
    check("c. portfolio.html: theme.js before the CSS, a theme slot, Spider Picks + the risk line, portfolio.js, Inter (no serif)",
          0 < h.find('src="theme.js') < h.find('<link rel="stylesheet" href="portfolio.css') and "data-theme-slot" in h and "Spider Picks" in h
          and "Picks can lose money \u00b7 every pick has a stop" in h and "not advice" not in h
          and 'src="portfolio.js' in h and "serif" not in rd("tools/web_public/renaissance/portfolio.css").replace("sans-serif", "").replace("no serif", ""))
    check("c. portfolio.js / pfcard.js: text as text (no innerHTML), only local data", "innerHTML" not in js + pc and not re.search(r"https?://", (js + pc).replace("http://www.w3.org/2000/svg", "")))
    check("c. Home: the Chart box -> livechart.html; the Spider Picks card -> portfolio.html with the risk line",
          "chart: { name: 'Chart', href: 'livechart.html' }" in rd("tools/web_public/renaissance/home-a.js") and 'id="pfcard" href="portfolio.html"' in home
          and "Picks can lose money. Every pick has a stop." in home and ">Spider Picks<" in home and 'src="pfcard.js' in home)
    rooms = rd("tools/web_public/renaissance/rooms.js")
    check("c. rooms.js: Spider Picks in Money, Live chart -> livechart.html, Order flow chart -> ../nq/terminal.html", '"href": "portfolio.html"' in rooms and '"t": "Live chart"' in rooms and '"t": "Order flow chart"' in rooms and "index.html#chartCard" not in rooms)
    tr = rd("tools/web_public/renaissance/trading.html")
    check("c. trading.html: Live chart first, Order flow chart -> the Quant Terminal", '<a href="../nq/terminal.html"><span><b>Order flow chart</b>' in tr and '<a href="livechart.html"><span><b>Live chart</b>' in tr and "#chartCard" not in tr and tr.count("nq/terminal.html") == 1)
    check("c. the nightly runs portfolio.py (tools/hubs/nightly.py DATA_HUBS, research/runner/JOBS.md), docs/DATA_FLOW.md names it",
          "portfolio.py" in rd("tools/hubs/nightly.py") and "tools/money/portfolio.py" in rd("research/runner/JOBS.md") and "tools/money/portfolio.py" in rd("docs/DATA_FLOW.md"))
    src = rd("tools/money/portfolio.py")
    check("c. portfolio.py: stdlib urllib, the Olympus-research UA (no browser disguise), 10 s timeout, Tiingo via the proxy token, <= 25 requests 1 s apart, never Yahoo",
          'UA = "Olympus-research/1.0"' in src and "Mozilla" not in src and '"Authorization": "Token PROXY"' in src and "MAX_REQ, REQ_GAP = 25, 1.0" in src and "TIMEOUT = 10" in src and not re.search(r"yahoo\.|finance\.yahoo|query\d\.", src.lower()) and "import requests" not in src)
    check("c. pfcard.css: no gold (hue 34-60 hex)", not re.search(r"#(?:F5C|D4A|C9A|E6B|FFD7|DAA5|B8860B)", pcss, re.I))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
