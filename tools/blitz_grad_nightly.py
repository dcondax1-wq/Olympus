"""The cloud's nightly BLITZ graduation job (wave-blitz 2026-12-02): the PC's newest SIGNED status post (tools/board.fetch_lite: the
public ntfy topic, the pinned key) -> engine.blitz_grad.card_from_feed -> ONE Decide card "BLITZ graduated: put it on <account> at
<size>?" in tools/web_public/business/decisions.json, once (an id already there, any status, is never added again).

It only ASKS. It never arms, routes, sizes or switches anything; the owner's yes and then the typed live phrase are always the step
after. Reads the graduation from the status post's "bzl" ext block, else from ck.bzg (engine/pc_checklist.bzg: ck is never cut from a
trimmed post, bzl is).

    python -X utf8 tools/blitz_grad_nightly.py            # the scheduled run: prints one line, exit 0 (2 = no PC status readable)
    python -X utf8 tools/blitz_grad_nightly.py --dry      # print the card it would add, change nothing
    python -X utf8 tools/blitz_grad_nightly.py --feed f   # a saved status post instead of the live topic (tests)

The lead schedules it after the evening status posts (e.g. with tools/learn_night.py) and commits decisions.json when it says "added".
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def run(feed=None, dry: bool = False, decisions: str | None = None, fetch=None) -> dict:
    """{"ok", "added", "line", "card"}. feed = a status post dict (tests), else fetch() / board.fetch_lite()."""
    from engine import blitz_grad as G
    if feed is None:
        if fetch is None:
            from tools import board
            fetch = board.fetch_lite
        try:
            feed = fetch()
        except Exception as e:  # noqa: BLE001
            feed = None
            why = f"{e.__class__.__name__}"
        else:
            why = "nothing in the last 12 h"
        if not isinstance(feed, dict):
            return {"ok": False, "added": False, "line": f"BLITZ graduation: no PC status post readable ({why}): nothing changed."}
    if isinstance(feed, dict) and not feed.get("bzl") and not feed.get("ck") and isinstance(feed.get("ext"), dict):
        feed = feed["ext"]
    c = G.card_from_feed(feed)
    if c is None:
        b = feed.get("bzl") if isinstance(feed.get("bzl"), dict) else {}
        pl = next((p for p in ((feed.get("ck") or {}).get("pl") or []) if isinstance(p, list) and p and p[0] in ("LAB", "BLITZ")), None)   # e4-publabel: LAB = the public label
        words = (f"{b.get('f') or 0} of {b.get('need') or G.GATE['n']} forward trades" if b else
                 (str(pl[2])[:120] if pl and len(pl) > 2 else "no BLITZ practice numbers in the post"))
        return {"ok": True, "added": False, "line": f"BLITZ has not graduated ({words}): no Decide card."}
    if dry:
        return {"ok": True, "added": False, "card": c, "line": "DRY: would add " + c["question"]}
    r = G.add_card(c, decisions or G.DECISIONS)
    if not r.get("ok"):
        return {"ok": False, "added": False, "card": c, "line": f"BLITZ graduated but the card was NOT added: {r.get('why')}"}
    return {"ok": True, "added": bool(r.get("added")), "card": c,
            "line": ("ADDED to the Decide card: " if r.get("added") else "Already on the Decide card: ") + c["question"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="blitz_grad_nightly", description="BLITZ graduation -> one Decide card (asks only)")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--feed", help="a saved PC status post (JSON) instead of the live ntfy topic")
    ap.add_argument("--decisions", help="the Decide card file (default tools/web_public/business/decisions.json)")
    a = ap.parse_args(argv)
    feed = None
    if a.feed:
        try:
            with open(a.feed, encoding="utf-8") as fh:
                feed = json.load(fh)
        except Exception as e:  # noqa: BLE001
            print(f"BLITZ graduation: --feed unreadable ({e.__class__.__name__}): nothing changed.")
            return 2
    r = run(feed, a.dry, a.decisions)
    print(r["line"])
    if a.dry and r.get("card"):
        print(json.dumps(r["card"], indent=1))
    return 0 if r["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
