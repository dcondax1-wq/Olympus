"""The agency as ONE: a made-up client goes from the intake file to finished deliverables (agency captain, wave 12-26).

    python -X utf8 -m tests.test_w26_a_all            under a minute, no network, nothing sent
Checks every file `python -m agency.deliver` makes: the client's own name and phone, prices only from agency/pricebook.json,
no left-over placeholder, no invented review / result / guarantee, no word about bots, trading or Olympus, every local link opens.
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENT = os.path.join(ROOT, "tests", "fixtures", "w26_made_up_client.json")
TEXT = (".html", ".md", ".txt", ".csv", ".json", ".eml", ".svg")
LEFT_OVER = re.compile(r"\{\{[^}]*\}\}|\$\{[a-z_]+\}|\bundefined\b|\bNaN\b|\[object Object\]|AGENCY_NAME|PUBLIC_BASE|Lorem ipsum", re.I)
OURS = re.compile(r"\b(olympus|jarvis|trading|trader|nasdaq|kalshi|ninjatrader|atlas bot|zlarior)\b", re.I)
INVENTED = re.compile(r"\b(rated 5|5-star rated|4\.9 stars|#1 (?:in|rated)|guaranteed? (?:results|ranking|leads|calls|first page)|trusted by \d|\d+\+? happy (?:clients|customers)|"
                      r"award[- ]winning|voted best)\b", re.I)
fails, n = [], 0


def ck(name, ok, extra=""):
    global n
    n += 1
    if not ok:
        fails.append(name)
    print(("[PASS] " if ok else "[FAIL] ") + name + (f"  {extra}" if extra and not ok else ""))


def words(raw, ext):
    if ext != ".html":
        return raw
    raw = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", raw)
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def allowed_money():
    """Every number the price book holds, plus the deposit and the Maryland tax it implies."""
    book = json.load(open(os.path.join(ROOT, "agency", "pricebook.json"), encoding="utf-8"))
    out = set()

    def walk(v):
        if isinstance(v, dict):
            [walk(x) for x in v.values()]
        elif isinstance(v, list):
            [walk(x) for x in v]
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out.add(float(v))
    walk(book)
    for p in book["packages"]:
        out |= {p["setup"] * book["deposit_pct"] / 100, p["setup"] * book["md_sales_tax_pct"] / 100}
    # the client's own domain fee is a fact in docs/agency/AGREEMENT.md ("about $10-15"), not a price of ours
    return out | {10.0, 15.0}


def files(top):
    for d, _, fs in os.walk(top):
        for f in fs:
            yield os.path.join(d, f)


def main():
    c = json.load(open(CLIENT, encoding="utf-8"))
    digits = re.sub(r"\D", "", c["phone"])
    with tempfile.TemporaryDirectory() as tmp:
        t0 = time.time()
        r = subprocess.run([sys.executable, "-X", "utf8", "-m", "agency.deliver", CLIENT, "--out", tmp], cwd=ROOT, capture_output=True, text=True, timeout=110)
        ck("deliver runs on the made-up client", r.returncode == 0, (r.stderr or r.stdout)[-500:])
        ck("deliver takes under a minute", time.time() - t0 < 60, f"{time.time() - t0:.0f}s")
        got = list(files(tmp))
        ck("deliverables were made", len(got) >= 12, str(len(got)))
        pages, named, bad, ours, inv, dead = 0, 0, [], [], [], []
        for p in got:
            ext, rel = os.path.splitext(p)[1].lower(), os.path.relpath(p, tmp)
            ck_size = os.path.getsize(p)
            if not ck_size and os.path.basename(p) != ".nojekyll":
                bad.append(rel + " (empty)")
            if ext not in TEXT:
                continue
            raw = open(p, encoding="utf-8", errors="replace").read()
            txt = words(raw, ext)
            for rx, box in ((LEFT_OVER, bad), (OURS, ours), (INVENTED, inv)):
                m = rx.search(txt)
                if m:
                    box.append(f"{rel}: {txt[max(0, m.start() - 30):m.end() + 30]!r}")
            if ext == ".html":
                pages += 1
                named += c["name"].lower() in html.unescape(raw).lower()
                for a in re.findall(r"""(?:href|src)=["']([^"'#?]+)""", raw):
                    a = html.unescape(a)
                    if "'" in a or "+" in a or re.match(r"(?i)[a-z][a-z0-9+.-]*:|//|\$", a):
                        continue
                    base = next((os.path.join(tmp, *rel.split(os.sep)[:k]) for k in range(len(rel.split(os.sep)) - 1, -1, -1)
                                 if os.path.exists(os.path.join(tmp, *rel.split(os.sep)[:k], a.lstrip("/")))), tmp) if a.startswith("/") else os.path.dirname(p)
                    if not os.path.exists(os.path.join(base, urllib.parse.unquote(a.lstrip("/")))):
                        dead.append(f"{rel} -> {a}")
                for tel in re.findall(r"tel:([+\d().\- ]+)", raw):
                    if not re.sub(r"\D", "", tel).endswith(digits):
                        bad.append(f"{rel}: another phone {tel}")
        ck("there are finished pages", pages >= 3, str(pages))
        ck("every page carries the client's name", pages == named, f"{named} of {pages}")
        ck("nothing left over, empty or with another phone", not bad, "; ".join(bad[:6]))
        ck("no word about bots, trading or the owner's other work", not ours, "; ".join(ours[:6]))
        ck("no invented review, result or guarantee", not inv, "; ".join(inv[:6]))
        ck("every local link opens", not dead, "; ".join(dead[:8]))
        ok_money, odd = allowed_money(), []
        for p in got:
            if re.search(r"(?i)(proposal|agreement|invoice|package)", os.path.basename(p)) and p.lower().endswith((".html", ".md", ".txt")):
                txt = words(open(p, encoding="utf-8", errors="replace").read(), os.path.splitext(p)[1].lower())
                odd += [f"{os.path.relpath(p, tmp)}: ${m}" for m in re.findall(r"\$\s?([\d,]+(?:\.\d+)?)", txt) if float(m.replace(",", "") or 0) not in ok_money]
        ck("prices only from the price book", not odd, "; ".join(odd[:8]))
    print(f"\n{n - len(fails)}/{n} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
