"""PHONE PERFORMANCE BUDGET PER LANDING (ASC-156): LCP / TBT of the top 10 pages on the phone profile, against a committed baseline.

Built on tools/perf_sweep.py (the same read-only HTTPS server, Chromium, 390 x 844 iPhone viewport, CPU x4, Fast 3G, cold visit, service
worker blocked). Measures only what a landing can slow down: fcp_ms, lcp_ms, tbt (total blocking time), lt_max (longest task).

    python -X utf8 tools/perf_budget.py --baseline     measure the 10 pages and write research/ops/perf_budget.json (do this on a quiet machine)
    python -X utf8 tools/perf_budget.py --check        measure again; exit 1 when a page is over its budget
    python -X utf8 tools/perf_budget.py --site DIR --pages a,b --check     (tests: another site folder)

Budget per page = baseline x 1.25 (LCP) or x 1.5 (TBT, which is noisier) plus a floor of +400 ms / +150 ms, so noise does not fail a landing but a
real regression (a 2-second busy loop: TBT +1,950 ms) always does. Takes the shared browser lock (tests/browser_lock.py). Read-only on the site.
Run `export XDG_CONFIG_HOME=$(mktemp -d)` first if Chromium hangs on a crashed browser's lock.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
SITE = os.path.join(ROOT, "tools", "web_public")
FILE = os.path.join(ROOT, "research", "ops", "perf_budget.json")
TOP10 = ["gate", "nq", "jarvis", "business", "trading", "kalshi", "board", "hub", "cities", "warroom"]
KEYS = ("fcp_ms", "lcp_ms", "tbt", "lt_max")


def budget_of(base: dict) -> dict:
    """the limits for one page from its baseline numbers"""
    b = {}
    if base.get("lcp_ms") is not None:
        b["lcp_ms"] = round(max(base["lcp_ms"] * 1.25, base["lcp_ms"] + 400))
    if base.get("tbt") is not None:
        b["tbt"] = round(max(base["tbt"] * 1.5, base["tbt"] + 150))
    return b


def over(row: dict, base: dict) -> list:
    """what is over budget for one measured row ([] = fine); a missing number is reported, never passed"""
    lim, bad = budget_of(base), []
    for k, v in lim.items():
        if row.get(k) is None:
            bad.append(f"{k} not measured")
        elif row[k] > v:
            bad.append(f"{k} {row[k]} > budget {v} (baseline {base[k]})")
    return bad


def measure(site, pages, say=print) -> dict:
    import perf_sweep as PS
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import browser_lock as BL  # noqa: F811
    with BL.hold(BL.DEFAULT, 2400):
        rows = PS.sweep(site, [(p, p + "/") for p in pages], 4, "fast3g", False, say)
    return {app: {k: r.get(k) for k in KEYS} | ({"error": r["error"]} if "error" in r else {}) for app, r in rows}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--site", default=SITE)
    ap.add_argument("--pages", default=",".join(TOP10))
    ap.add_argument("--file", default=FILE)
    a = ap.parse_args(argv)
    pages = [p for p in a.pages.split(",") if p]
    got = measure(a.site, pages)
    if a.baseline:
        doc = {"v": 1, "measured": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "profile": "iPhone 390x844, CPU x4, Fast 3G, cold, no service worker",
               "note": "baseline of the cloud Chromium on the day it was made; budget = tools/perf_budget.py budget_of()", "pages": got}
        os.makedirs(os.path.dirname(a.file), exist_ok=True)
        with open(a.file, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print(f"baseline written: {len(got)} pages")
        return 0
    base = json.load(open(a.file, encoding="utf-8")).get("pages", {})
    bad = {}
    for app, row in got.items():
        b = base.get(app)
        bad[app] = over(row, b) if b else ["no baseline for this page"]
    bad = {k: v for k, v in bad.items() if v}
    for app, row in got.items():
        print(f"{app:10} lcp {row.get('lcp_ms')}  tbt {row.get('tbt')}  " + ("OVER: " + "; ".join(bad[app]) if app in bad else "ok"))
    print(f"perf budget: {len(got)} pages, {len(bad)} over")
    return 1 if (a.check and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
