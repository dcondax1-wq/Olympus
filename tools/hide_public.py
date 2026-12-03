#!/usr/bin/env python3
"""HIDE THE HIDDEN BOTS in the committed public site files (fix-blitzpublic 2026-12-03; QA audit: BLITZ was public).

tools/web_public is published as it is (and the repo is public), so a JSON file a builder wrote with BLITZ in it (research notes,
"Zlarior + ATLAS + BLITZ", lane ids acctc / acctrb*) shows BLITZ to anyone. This rewrites every JSON / webmanifest data file under
tools/web_public without the bots the owner's switch hides (dashboard_view.json "hidden_bots", engine/hidden_bots.scrub_public; the
same pass tools/site_privacy.scrub runs on every built site). Code (.js .html .css) is never touched: pages hide what is left by
the switch (window.OLY_HIDDEN). agency/ (business leads) is skipped. Nothing is hidden when the switch is empty.

    python tools/hide_public.py            rewrite in place, print what changed
    python tools/hide_public.py --check    list the files that still name a hidden bot; exit 1 when there is one
Test: python -X utf8 -m tests.test_no_blitz_public
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SITE = os.path.join(ROOT, "tools", "web_public")
EXT = (".json", ".webmanifest")


def files(site: str = SITE):
    from tools import site_privacy as SP
    for p, rel in SP.iter_files(site):
        if rel.endswith(EXT) and not rel.startswith(SP.HIDDEN_SKIP):
            yield p, rel


def clean_file(p: str, rel: str, hide) -> bool:
    """rewrite one file without the hidden bots, keeping its layout (pretty or compact). -> True when it changed"""
    from tools import site_privacy as SP
    with open(p, encoding="utf-8") as fh:
        text = fh.read()
    try:
        doc = json.loads(text)
    except ValueError:
        return False
    new = SP.hide_bots_doc(rel, doc, hide)
    if new == doc:
        return False
    out = json.dumps(new, **_layout(text, doc))
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(out + ("\n" if text.endswith("\n") else ""))
    return True


def _layout(text: str, doc) -> dict:
    """the json.dumps arguments that wrote this file (so a rewrite changes only the lines it must)"""
    body = text.rstrip("\n")
    for ind in (None, 0, 1, 2, 4, " "):
        for seps in (None, (",", ":"), (", ", ":")):
            for asc in (False, True):
                kw = {"indent": ind, "separators": seps, "ensure_ascii": asc}
                if json.dumps(doc, **kw) == body:
                    return kw
    return {"indent": 1 if "\n" in body else None, "ensure_ascii": False, "separators": None if "\n" in body else (",", ":")}


def leaks(site: str = SITE, hide=None) -> list:
    """the data files that still name a hidden bot outside "hidden_bots" -> [rel]"""
    from engine import hidden_bots as HB
    hide = HB.hidden() if hide is None else tuple(hide)
    if not hide:
        return []
    out = []
    for p, rel in files(site):
        try:
            doc = json.loads(open(p, encoding="utf-8").read())
        except (OSError, ValueError):
            continue
        if _names(doc, hide):
            out.append(rel)
    return out


def _names(o, hide) -> bool:
    from engine import hidden_bots as HB
    if isinstance(o, dict):
        return any(k != "hidden_bots" and (HB.mentions(str(k), hide) or _names(v, hide)) for k, v in o.items())
    if isinstance(o, list):
        return any(_names(v, hide) for v in o)
    return isinstance(o, str) and HB.mentions(o, hide)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--site", default=SITE)
    a = ap.parse_args(argv)
    from engine import hidden_bots as HB
    hide = HB.hidden()
    if a.check:
        bad = leaks(a.site, hide)
        for r in bad:
            print("[LEAK]", r)
        print(f"[{'FIX' if bad else 'OK'}] {len(bad)} public data file(s) name a hidden bot ({', '.join(hide) or 'none hidden'})")
        return 1 if bad else 0
    n = 0
    for p, rel in files(a.site):
        if clean_file(p, rel, hide):
            n += 1
            print("  hidden:", rel)
    print(f"[OK] {n} public data file(s) rewritten without {', '.join(hide) or 'nothing (switch empty)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
