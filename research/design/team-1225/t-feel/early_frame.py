#!/usr/bin/env python3
"""Twelve tool pages paint their OLD layout first (black in light mode, no bottom bar, an old "< NQ" button) and get the Olympus frame a moment
later. This puts the same head lines journal/, ledger/ and settings/ already have into those pages: theme.js + chrome.css in <head> and the
frame's marks on <html>. The pages belong to other lanes, so the captain runs it once, after the merges:

    python research/design/team-1225/t-feel/early_frame.py          show what would change
    python research/design/team-1225/t-feel/early_frame.py --apply  do it (safe to run twice), then bump_versions
"""
import os
import re
import sys

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "tools", "web_public")
PAGES = {"nq/live.html": "trading", "nq/index.html": "trading", "nq/accounts.html": "trading", "nq/replay.html": "trading", "nq/week.html": "trading",
         "nq/pchealth.html": "trading", "pc/index.html": "trading", "widget/index.html": "money", "business/plan.html": "money",
         "agency/index.html": "agency", "agency/call.html": "agency", "agency/expert/index.html": "agency"}


def read(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8", newline="") as f:
        return f.read()


def main():
    ref = read("journal/index.html")   # the version tags in use right now
    js, css = (re.search(r"renaissance/(%s\?v=\w+)" % n, ref).group(1) for n in (r"theme\.js", r"chrome\.css"))
    for rel, area in PAGES.items():
        s = old = read(rel)
        up = "../" * rel.count("/")
        tag = re.search(r"<html([^>]*)>", s)
        add = "".join(" " + a for a in ["data-theme-own", "data-oc", 'data-oc-area="%s"' % area] + (['data-oc-base="light"', 'data-theme-default="light"'] if area == "agency" else [])
                      if not re.search(r"\s%s(?=[\s=>]|$)" % re.escape(a.split("=")[0]), tag.group(1)))
        s = s.replace(tag.group(0), "<html%s%s>" % (tag.group(1), add), 1)
        head = s.split("</head>", 1)[0]
        if "renaissance/theme.js" not in head:
            vp = re.search(r'<meta name="viewport"[^>]*>', s).group(0)
            s = s.replace(vp, vp + '\n<script src="%srenaissance/%s"></script><!-- light / dark + the frame before the first paint (t-feel 12-25) -->' % (up, js), 1)
        if "renaissance/chrome.css" not in head:
            s = s.replace("</head>", '<link rel="stylesheet" href="%srenaissance/%s">\n</head>' % (up, css), 1)
        print(("already right  " if s == old else "changes        ") + rel)
        if s != old and "--apply" in sys.argv:
            with open(os.path.join(WEB, rel), "w", encoding="utf-8", newline="") as f:
                f.write(s)


if __name__ == "__main__":
    main()
