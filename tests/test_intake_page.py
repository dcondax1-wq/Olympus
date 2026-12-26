"""CLIENT INTAKE PAGE + CLIENT SIDE (tools/web_public/agency/intake/, portal/client.html, portal/desk.html; 2026-12-26): no browser.
  a. nothing is posted: no form action, no POST, only the site's own public files are fetched
  b. self-contained: no outside script, style or font; noindex + no-referrer; a phone viewport
  c. the file it makes is what tools/client_deliver.py takes: the made-up client goes through a real bundle build
  d. honesty: the 'true and mine' box is required; the words client_deliver refuses are caught while typing (same list)
  e. the prices the pages show are the price book's
  f. the node suite (tests/test_w26_a-portal.mjs) passes
    python -X utf8 -m tests.test_intake_page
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
sys.path.insert(0, ROOT)
WEB = os.path.join(ROOT, "tools", "web_public", "agency")
RES = []


def rd(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as f:
        return f.read()


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"), flush=True)


def main() -> int:
    from agency import client_book
    from tools import client_deliver as CD
    from tools import site_factory as F
    html, js, core, kit = rd("intake/index.html"), rd("intake/intake.js"), rd("intake/intakecore.js"), rd("portal/kit.js")
    urls = re.findall(r"(?:getJSON|fetch)\('([^']+)'", js + kit)
    check("a. nothing is posted: no form action, no POST, only the site's own public files are read",
          not re.search(r"<form[^>]*action=", html) and "POST" not in js + kit and set(urls) == {"../portal/book.json", "../portal/portal.json", "../showcase/brand.json"}, urls)
    for page in ("intake/index.html", "portal/client.html", "portal/desk.html"):
        s = rd(page)
        check(f"b. {page}: no outside file, noindex, no-referrer, phone viewport", not re.search(r'(?:src|href)="(?:https?:)?//', s) and 'content="noindex, nofollow"' in s
              and 'name="referrer" content="no-referrer"' in s and "width=device-width" in s)
    with open(os.path.join(ROOT, "tests", "fixtures", "w26_made_up_client.json"), encoding="utf-8") as f:
        fix = json.load(f)
    tmp = tempfile.mkdtemp(prefix="intake_")
    try:
        lead = next(x for x in F.load_leads() if x.get("id") and x.get("name"))
        r = CD.deliver(lead["id"], fix, tmp)
        with open(os.path.join(r["dir"], "site", "index.html"), encoding="utf-8") as f:
            page = f.read()
        check("c. client_deliver.py builds a site from the intake file, with the client's name, phone and services",
              fix["name"] in page and "555-0142" in page and all(s[0] in page for s in fix["services"]), r)
    except Exception as e:  # noqa: BLE001
        check("c. client_deliver.py builds a site from the intake file", False, repr(e))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    words = re.findall(r"'([^']+)'", re.search(r"NEEDS_PROOF = \[(.*?)\]", core, re.S).group(1))
    check("d. the words that need proof are client_deliver's own list", words == list(F.BANNED), set(words) ^ set(F.BANNED))
    check("d. the 'true and mine' box is asked before anything leaves the phone", "if (!f.confirmed)" in js and js.count("ready()") >= 3)
    check("d. no email or phone number is typed into the page", not re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.(com|net|org)|\(\d{3}\) \d{3}-\d{4}", html + js))
    check("e. book.json matches the price book (python -m agency.client_book)", client_book.main(["--check"]) == 0)
    node = shutil.which("node")
    if node:
        p = subprocess.run([node, os.path.join(ROOT, "tests", "test_w26_a-portal.mjs")], capture_output=True, text=True, encoding="utf-8", timeout=60)
        check("f. the node suite passes", p.returncode == 0, p.stdout[-300:] + p.stderr[-300:])
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
