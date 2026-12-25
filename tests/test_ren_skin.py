"""The Renaissance skin on the old AGORA-shell pages (day-skin-money 2026-12-15, owner: "I want all that Greek themed removed ...
the planner should have a planner theme, what we currently have ... I don't want the old stuff on it").
  a. tools/web_public/renaissance/skin/<area>.css are built from tools/skin/ren-skin.css (python tools/build_skin.py --check), small, no serif
  b. each skinned page: <html data-rs="<area>">, its area file is the LAST stylesheet in <head>, no OLYMPUS NIGHT layer
     (nq/nqtheme.css), no violet aurora (trading/panelfx.js, hub/navfx), no Greek seal glyph in the header
    python -X utf8 -m tests.test_ren_skin
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
PAGES = {
    "business/index.html": "money", "business/accounts.html": "money", "business/goals.html": "money", "business/lab.html": "money",
    "business/plan.html": "money", "business/schedule.html": "money", "business/security.html": "money", "business/taxes.html": "money",
    "business/week.html": "money", "business/work.html": "money", "ledger/index.html": "money", "business/mffu.html": "galaxy",
    "settings/index.html": "neutral", "kalshi/index.html": "neutral", "planner/index.html": "wc",
    "agency/index.html": "modern", "agency/call.html": "modern", "agency/expert/index.html": "modern",
}
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"), flush=True)


def read(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as fh:
        return fh.read()


def main():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_skin.py"), "--check"], capture_output=True, text=True)
    check("a. the area files are up to date with tools/skin/ren-skin.css (python tools/build_skin.py)", r.returncode == 0, r.stdout + r.stderr)
    areas = sorted(set(PAGES.values()))
    big, serif = [], []
    for a in areas:
        css = read(f"renaissance/skin/{a}.css")
        if len(css.encode()) > 14 * 1024:
            big.append((a, len(css.encode())))
        if re.search(r"Iowan|Palatino|Georgia|Cinzel|Trajan|(?<![\w-])serif\b", css):
            serif.append(a)
        if f'html:root[data-rs="{a}"]' not in css:
            serif.append(a + " (no own tokens)")
    check(f"a. {len(areas)} area files, each <= 14 KB (perf budgets), no serif font, each with its own tokens", not big and not serif, (big, serif))
    bad = []
    for page, area in PAGES.items():
        html = read(page)
        head = re.sub(r"<!--.*?-->", "", html.split("</head>")[0], flags=re.S)
        sheets = [x for x in re.findall(r'<link rel="stylesheet" href="([^"]+)"', head) if "renaissance/chrome.css" not in x]   # the shared tab bar's own sheet, in <head> since team 1225 (no jump on load)
        if f'data-rs="{area}"' not in html.split(">", 2)[1] + ">":
            bad.append((page, "data-rs"))
        if not sheets or not re.search(rf"(\.\./)+renaissance/skin/{area}\.css\?v=\d+$", sheets[-1]):
            bad.append((page, "skin last", sheets[-1:] if sheets else None))
        if len(re.findall(r'href="(?:\.\./)+renaissance/skin/\w+\.css', html)) != 1:
            bad.append((page, "one skin link"))
        if re.search(r"nq/nqtheme\.css|panelfx\.js|navfx\.(css|js)", re.sub(r"<!--.*?-->", "", html, flags=re.S)):
            bad.append((page, "old violet layer"))
    check(f"b. {len(PAGES)} pages wear their area: data-rs, the area file last in <head> (one link), no nqtheme / panelfx / navfx", not bad, bad)
    k = read("kalshi/index.html")
    check("b. Kalshi: no Greek column mark, no OLYMPUS NIGHT first-paint script", "M7 9h26M10 13h20" not in k and "OLYMPUS NIGHT from the first frame" not in k)
    print(f"\nren_skin: {sum(RES)}/{len(RES)} " + ("ALL PASS" if all(RES) else "FAILED"))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
