"""The SEO service (a-seo, wave 12-26): the engine's own checks, then one client from intake file to finished folder.

    python -X utf8 -m tests.test_w26_a_seo          under a minute, no network, nothing sent
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEO = os.path.join(ROOT, "tools", "web_public", "agency", "seo")
CLIENT = {"sample": True, "name": "Sample Creek Dental", "trade": "dentist", "phone": "(301) 555-0143", "town": "Frederick", "state": "MD", "hours": "Mo-Fr 08:00-17:00",
          "services": [["Cleanings", "Twice a year"], ["Crowns", ""]], "areas": ["Frederick", "Urbana"]}
fails, n = [], 0


def ck(name, ok, extra=""):
    global n
    n += 1
    if not ok:
        fails.append(name)
    print(("[PASS] " if ok else "[FAIL] ") + name + (f"  {extra}" if extra and not ok else ""))


def main():
    node = shutil.which("node")
    if not node:
        print("[SKIP] Node is not on this machine")
        return 0
    r = subprocess.run([node, os.path.join(ROOT, "tests", "test_w26_a_seo.mjs")], capture_output=True, text=True, encoding="utf-8", timeout=55)
    ck("engine checks", r.returncode == 0, r.stdout[-800:] + r.stderr[-300:])
    sys.path.insert(0, ROOT)
    from agency import seo
    with tempfile.TemporaryDirectory() as tmp:
        got = seo.make(CLIENT, tmp, os.path.join(SEO, "sample.html"))
        ck("one client gives the whole folder", {"report.html", "page-plan.md", "google-profile.md", "searches.csv", "schema.html", "sitemap.xml", "robots.txt", "home-corrected.html"} <= set(got["made"]), str(got))
        ck("the after score is measured and higher", got["after"] > got["before"], str(got))
        txt = {f: open(os.path.join(tmp, f), encoding="utf-8").read() for f in got["made"]}
        ck("no left-overs in any file", not re.search(r"undefined|NaN|\[object Object\]", "".join(txt.values())))
        json.loads(re.search(r"(?s)<script[^>]*>(.*)</script>", txt["schema.html"]).group(1))
        ck("their name is in the report", CLIENT["name"] in txt["report.html"])
        plan = seo.make(CLIENT, os.path.join(tmp, "p"))
        ck("works with no website at all", "page-plan.md" in plan["made"] and "report.html" not in plan["made"])
    page = open(os.path.join(SEO, "index.html"), encoding="utf-8").read()
    ck("the page is hidden from search and has the light / dark button", "noindex" in page and "theme.js" in page and "data-theme-slot" in page)
    code = "".join(open(os.path.join(SEO, f), encoding="utf-8").read() for f in os.listdir(SEO) if f.endswith((".js", ".css", ".html")))
    ck("the page asks no other site for anything", not re.search(r"fetch\(['\"]https?:|<script[^>]+src=['\"]https?:|<link[^>]+href=['\"]https?:", re.sub(r"canonical[^\n]*", "", code)))
    print(f"\n{n - len(fails)}/{n} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
