"""PHONE PERFORMANCE BUDGET (day-ascA 2026-12-07, ASC-156): tools/perf_budget.py.
  a. the arithmetic (no browser): budget_of, over, a missing number is reported
  b. the committed baseline lists the top 10 pages with LCP + TBT
  c. Chromium: a clean fixture page passes its own baseline; the same page with a planted 2 s busy loop fails the budget
    python -X utf8 -m tests.test_perf_budget [--static]
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from tests import agora_kit as AK  # noqa: E402
import perf_budget as PB  # noqa: E402

check = AK.check
CLEAN = "<!doctype html><meta name=viewport content='width=device-width'><title>t</title><h1>Fixture page</h1><p>Some text that paints.</p>"
PLANTED = CLEAN + "<script>var t=Date.now();while(Date.now()-t<2000){}</script>"


def page(root, html):
    os.makedirs(os.path.join(root, "fx"), exist_ok=True)
    open(os.path.join(root, "fx", "index.html"), "w").write(html)


def main():
    check("a. budget: LCP x1.25 with a +400 ms floor, TBT x1.5 with a +150 ms floor", PB.budget_of({"lcp_ms": 1000, "tbt": 100}) == {"lcp_ms": 1400, "tbt": 250} and PB.budget_of({"lcp_ms": 4000, "tbt": 1000}) == {"lcp_ms": 5000, "tbt": 1500})
    check("a. over(): inside = [], a 2 s TBT jump = over, a missing number is reported not passed", PB.over({"lcp_ms": 1200, "tbt": 200}, {"lcp_ms": 1000, "tbt": 100}) == []
          and any("tbt" in b for b in PB.over({"lcp_ms": 1000, "tbt": 2100}, {"lcp_ms": 1000, "tbt": 100})) and any("not measured" in b for b in PB.over({"lcp_ms": None, "tbt": 0}, {"lcp_ms": 1000, "tbt": 0})))
    j = json.load(open(PB.FILE, encoding="utf-8")) if os.path.isfile(PB.FILE) else {}
    pg = j.get("pages", {})
    check("b. baseline file: the top 10 pages, each with lcp_ms and tbt (or an honest error)", set(PB.TOP10) <= set(pg) and all(("lcp_ms" in pg[p] and "tbt" in pg[p]) for p in PB.TOP10), sorted(pg))
    if "--static" not in sys.argv:
        t1, t2 = tempfile.mkdtemp(), tempfile.mkdtemp()
        try:
            page(t1, CLEAN)
            page(t2, PLANTED)
            bf = os.path.join(t1, "base.json")
            r0 = PB.main(["--site", t1, "--pages", "fx", "--baseline", "--file", bf])
            r1 = PB.main(["--site", t1, "--pages", "fx", "--check", "--file", bf])
            r2 = PB.main(["--site", t2, "--pages", "fx", "--check", "--file", bf])
            check("c. a clean page passes its own baseline; the same page with a planted 2 s busy loop fails the budget", r0 == 0 and r1 == 0 and r2 == 1, (r0, r1, r2))
        finally:
            shutil.rmtree(t1, ignore_errors=True)
            shutil.rmtree(t2, ignore_errors=True)
    AK.finish()


if __name__ == "__main__":
    main()
