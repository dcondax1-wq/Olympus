"""No public address before the owner's yes (2026-12-27): the machine only prepares files.

    python -m agency.nightly.hold <built site folder>       takes every draft without his yes out of a BUILT copy, right before it is published
    python -m agency.nightly.run decide "yes <code>"        his yes to one shop (only from his own words; "keep" is not a yes)

It looks at the page itself (generator "agency-nightly"), so a draft nobody listed is held too. It never touches the repo's own files."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys

from agency import bot as B

DATA = os.path.join(B.ROOT, "tools", "web_public", "agency", "nightly", "data.json")


def strip(site: str, data=None) -> list:
    """-> the codes taken out of the built copy"""
    a = os.path.realpath(os.path.join(site, "agency"))
    if a.startswith(os.path.realpath(os.path.join(B.ROOT, "tools", "web_public"))):
        raise ValueError("this is the repo itself: give me the built copy")
    if not os.path.isdir(os.path.join(a, "f")):
        return []
    yes = {i["code"] for i in (B.rj(data or DATA) or {}).get("items") or [] if i.get("yes")}
    gone = []
    for c in sorted(os.listdir(os.path.join(a, "f"))):
        p = os.path.join(a, "f", c, "index.html")
        if c in yes or not re.fullmatch(r"[a-z2-9]{8}", c) or not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            if 'content="agency-nightly' in f.read(4000):
                gone.append(c)
        if gone[-1:] == [c]:
            shutil.rmtree(os.path.dirname(p))
    n = os.path.join(a, "nightly")
    for f in os.listdir(n) if os.path.isdir(n) else []:
        if f.endswith(".webp") and f.split("-")[0] not in yes:
            os.remove(os.path.join(n, f))
    d = B.rj(os.path.join(n, "data.json"))
    if d:
        d["items"] = [i for i in d.get("items") or [] if i["code"] in yes]
        d["new"], d["headline"] = len(d["items"]), f"{len(d['items'])} websites online"
        B.wj(os.path.join(n, "data.json"), {k: v for k, v in d.items() if k not in ("used", "not_proven")}, indent=1)
    calls = os.path.join(a, "portal", "calllist.json")
    d = B.rj(calls)
    if d:
        for L in d.get("leads") or []:
            if L.get("site") and L["site"].strip("/").split("/")[-1] in gone:
                L.pop("site")
        with open(calls, "w", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    return gone


if __name__ == "__main__":
    out = strip(sys.argv[1])
    print(f"{len(out)} drafts held back (no yes yet): {' '.join(out)}")
