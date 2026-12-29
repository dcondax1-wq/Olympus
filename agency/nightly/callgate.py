"""The call list behind the proof gate (2026-12-27): a shop nobody has proven stays on the list, but without a draft link and never as a call for today.

    python -m agency.nightly.callgate            gates tools/web_public/agency/portal/calllist.json in place (agency.portal build does it too)

proven (proof.py) + a nightly draft -> its link is the new draft, "proven": 1. Everybody else with no website: no link, no code of an old draft,
"heat" at most warm, "unproven": 1 (the caller page keeps them out of Today and says "look them up first" instead of "we built you a site").
A shop that has a working website of its own (lane redesign) gets no draft anyway: it only loses "hot". While proven.json is empty the gate does nothing. Nothing here sends or calls."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

from agency import bot as B
from agency.nightly import proof as PR

DATA = os.path.join(B.ROOT, "tools", "web_public", "agency", "nightly", "data.json")


def drafts(today, proven=None, data=None) -> dict:
    """{lead id: address of the draft} of the proven shops that have one"""
    items = {i["id"]: i for i in (B.rj(data or DATA) or {}).get("items") or [] if i.get("choice") != "skip"}
    return {i: items[r["id"]]["url"] for r in PR.load(proven) if not PR.problems(r, today) and r["id"] in items for i in (r["id"], *(r.get("also") or []))}


def gate(doc: dict, today, proven=None, data=None) -> dict:
    if not PR.load(proven):                                               # no proof on file yet: leave the list as it is, never empty Today
        return doc
    ok = drafts(today, proven, data)
    key = lambda L: (B.phone10(L.get("phone")), B.name_key(L["name"]).split(" ")[0])  # noqa: E731 - the same shop twice on the map
    same = {key(L): ok[L["id"]] for L in doc["leads"] if L["id"] in ok and B.phone10(L.get("phone"))}
    n, out, called = 0, [], set()
    for L in doc["leads"]:
        url = ok.get(L["id"]) or same.get(key(L))
        L.pop("unproven", None)
        L.pop("proven", None)
        if url and re.fullmatch(r"f/[a-z2-9]{8}/", url):
            if key(L) in called:                                      # twice on the map: one row, one call, one "no"
                continue
            called.add(key(L))
            out.append(L)
            L.update(site=url, proven=1, heat="hot")
            n += 1
            continue
        out.append(L)
        for k in ("site", "code"):
            L.pop(k, None)
        if L.get("heat") == "hot":
            L["heat"] = "warm"
        L["unproven"] = 1
        if "built you" in str(L.get("opener")):
            L.pop("opener")
    doc["leads"] = sorted(out, key=lambda L: not L.get("proven"))     # the proven ones first; the rest keep their order
    doc.update(proven=n, count=len(out))
    if "lanes" in doc:
        doc["lanes"] = {k: sum(1 for L in out if L.get("lane") == k) for k in doc["lanes"]}
    return doc


def main(argv=None) -> int:
    doc = json.load(open(PR.CALLS, encoding="utf-8"))
    gate(doc, dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date())
    with open(PR.CALLS + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(PR.CALLS + ".tmp", PR.CALLS)
    if not PR.load():
        print("no proof on file yet (agency/nightly/proven.json): the list is unchanged")
        return 0
    print(f"{doc['proven']} proven rows with their draft, {len(doc['leads']) - doc['proven']} without a link and out of Today")
    return 0


if __name__ == "__main__":
    sys.exit(main())
