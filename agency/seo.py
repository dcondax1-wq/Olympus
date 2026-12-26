"""THE SEO SERVICE from one intake file: page plan, searches, Google profile words, schema, and a before / after report.

    python -X utf8 -m agency.seo client.json                               the plan files only (no website needed)
    python -X utf8 -m agency.seo client.json --html saved-home.html        + the site check, a corrected copy and the report
    python -X utf8 -m agency.seo client.json --url https://their-site.com  the same, reads their home page once (robots.txt respected)
    python -X utf8 -m agency.seo client.json --html old.html --after new.html      a true before / after of two saved pages
    python -X utf8 -m agency.seo client.json --html saved-folder           every saved page of the site together (index.html = home)
    options: --out DIR (default agency/out/seo/<name>)  --agency "Name on the report"

The engine is the page's own (tools/web_public/agency/seo/seocore.js), run by Node, so the phone and this folder give the same score.
No Node on this machine: open the SEO page in the Agency tab instead, it makes the same report. Nothing is sent to anyone.
`make(client, out, ...)` is the function agency.deliver can call.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from . import HERE, OUT_DIR

RUN = os.path.join(HERE, "seo_run.mjs")


def make(client: dict, out: str, html: str | None = None, after: str | None = None, agency: str = "", numbers: dict | None = None, when: str = "", more: list | None = None) -> dict:
    """Writes the SEO files into `out`. Returns {"made": [names], "before": score, "after": score, "worst": [...]}."""
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Node is not on this machine: use the SEO page in the Agency tab, it makes the same report")
    os.makedirs(out, exist_ok=True)
    today = dt.date.today().isoformat() + "T12:00:00"
    job = {"biz": client, "out": os.path.abspath(out), "before": html and os.path.abspath(html), "after": after and os.path.abspath(after),
           "more": [os.path.abspath(m) for m in more or []], "agency": agency, "numbers": numbers, "when": when or today, "now": today}
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "job.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(job, fh)
        r = subprocess.run([node, RUN, p], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise RuntimeError("the SEO engine stopped: " + (r.stderr or r.stdout).strip()[-400:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def save_page(url: str, path: str) -> str:
    """One polite look at one page (agency.audit's rules: robots.txt first, one request). Returns the final address."""
    from .audit import fetch_page, robots_ok
    if not re.match(r"https?://", url):
        url = "https://" + url
    if not robots_ok(url):
        raise RuntimeError("their robots.txt asks tools to stay away: save the page from your own browser and use --html")
    got = fetch_page(url)
    text = got.get("text") or ""
    if got.get("error") or not text or int(got.get("status") or 0) >= 400:
        raise RuntimeError(f"could not read the page ({got.get('error') or got.get('status') or 'empty'}): save it from your browser and use --html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return got.get("final_url") or url


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("client", help="the intake file (json)")
    ap.add_argument("--html")
    ap.add_argument("--url")
    ap.add_argument("--after")
    ap.add_argument("--out")
    ap.add_argument("--agency", default="")
    a = ap.parse_args(argv)
    try:
        with open(a.client, encoding="utf-8-sig") as fh:
            client = json.load(fh)
        slug = re.sub(r"[^a-z0-9]+", "-", str(client.get("name") or "client").lower()).strip("-") or "client"
        out = a.out or os.path.join(OUT_DIR, "seo", slug)
        os.makedirs(out, exist_ok=True)
        page = a.html
        if a.url:
            page = os.path.join(out, "home-before.html")
            save_page(a.url, page)
        more = []
        if page and os.path.isdir(page):
            found = sorted(os.path.join(page, f) for f in os.listdir(page) if f.lower().endswith((".html", ".htm")))
            if not found:
                raise RuntimeError("no saved pages in that folder")
            page = next((f for f in found if re.match(r"(index|home|default)\b", os.path.basename(f), re.I)), found[0])
            more = [f for f in found if f != page][:40]
        got = make(client, out, page, a.after, a.agency, more=more)
    except (OSError, ValueError, RuntimeError) as e:
        print(f"Not done: {e}")
        return 1
    print(f"{client.get('name', 'Client')}: {len(got['made'])} files in {out}")
    if "before" in got:
        print(f"Score {got['before']} -> {got['after']} of 100. Biggest problems first:")
        for w in got["worst"]:
            print("  - " + w)
        for w in got.get("site") or []:
            print("  - all pages: " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
