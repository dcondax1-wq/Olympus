"""The permanent system inventory (docs/SYSTEM_INVENTORY.md + research/inventory/inventory.json, built by tools/inventory_build.py).
Fails when a NEW dashboard route, trading bot, Windows scheduled task or GitHub workflow is added without an inventory entry
(rebuild: `python tools/inventory_build.py`; a new bot also needs its line in research/inventory/curated.json).
    python -X utf8 -m tests.test_inventory
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def main():
    from tools import inventory_build as ib
    inv = json.load(open(ib.OUT_JSON, encoding="utf-8"))
    items = inv.get("items") or []
    ids = [i["id"] for i in items]

    # a. shape: every item has one of the 7 classes and at least one piece of evidence; ids are unique
    check("a. every item has a known class + evidence", all(i.get("class") in ib.CLASSES and i.get("evidence") for i in items),
          [i["id"] for i in items if i.get("class") not in ib.CLASSES or not i.get("evidence")][:5])
    check("a. item ids are unique", len(ids) == len(set(ids)), sorted({x for x in ids if ids.count(x) > 1})[:5])
    kinds = {i["kind"] for i in items}
    check("a. all 15 sections are present", kinds == {k for k, _ in ib.SECTIONS}, sorted({k for k, _ in ib.SECTIONS} ^ kinds))

    # b. THE GUARD: what the code has now must be in the inventory (new route / bot / Windows task / workflow)
    miss = ib.missing(inv)
    check("b. every route, bot, Windows task and GitHub workflow in the code has an inventory entry (run python tools/inventory_build.py)",
          not miss, miss)
    # b2. the guard really bites: drop one item of each guarded kind and it must be reported
    for kind in ib.GUARDED:
        one = next((i for i in items if i["kind"] == kind and not i["id"].startswith("claude:")), None)
        if one is None:
            continue
        thin = dict(inv, items=[i for i in items if i["id"] != one["id"]])
        check(f"b2. removing {one['id']} is caught as missing ({kind})", one["id"] in ib.missing(thin).get(kind, []))

    # c. a new trading bot needs a human description (curated.json), not just a generated row
    cur = json.load(open(ib.CURATED, encoding="utf-8"))
    bots = ib.bot_modules()
    check("c. every order-sending engine module has its line in research/inventory/curated.json 'bots'",
          all(ib.scrub(b) in {ib.scrub(k) for k in cur.get("bots", {})} for b in bots),
          [b for b in bots if ib.scrub(b) not in {ib.scrub(k) for k in cur.get("bots", {})}])

    # d. the markdown is the json's twin (both written by the same run)
    md = open(ib.OUT_MD, encoding="utf-8").read()
    check("d. docs/SYSTEM_INVENTORY.md was built from the same run (its 'Generated' line names the json's build time)",
          inv.get("built", "") in md, inv.get("built"))
    check("d. the markdown has every section heading", all(t in md for k, t in ib.SECTIONS if k != "account") and "## Accounts" in md)

    # e. privacy (public repo): no hidden bot name, no account ids, no e-mail, in any inventory file
    files = [ib.OUT_JSON, ib.OUT_MD, ib.FACTS, ib.CLOUD, ib.CURATED]
    text = "".join(open(p, encoding="utf-8").read() for p in files if os.path.exists(p))
    hn = ib.HIDDEN
    check("e. the hidden paper bot is never named (written 'hidden-bot')", hn and not any(re.search(re.escape(h), text, re.I) for h in hn),
          [h for h in hn if re.search(re.escape(h), text, re.I)])
    check("e. no e-mail address", not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)[:3])
    from tools import feed_archive as fa
    facts = json.load(open(ib.FACTS, encoding="utf-8")) if os.path.exists(ib.FACTS) else {}
    lk = fa.leaks(facts.get("pc") or {})
    check("e. the saved PC facts carry no account-id-looking value (tools/feed_archive leak check)", not lk, lk[:5])
    check("e. no session / trigger ids from the cloud", not re.search(r"\b(session|cse|trig)_0[0-9A-Za-z]{10,}", text),
          re.findall(r"\b(?:session|cse|trig)_0[0-9A-Za-z]{10,}", text)[:3])

    # f. the facts the owner asked for are answered
    acc = {i["name"]: i for i in items if i["kind"] == "account"}
    check("f. every bought account (nq/roi_ledger.json) has an account row", all(
        a.get("lane") in acc for a in json.load(open(os.path.join(ROOT, "tools", "web_public", "nq", "roi_ledger.json"))).get("accounts", [])))
    check("f. the PC code version is a row (never assumed equal to the repo)", "version:pc_bot_code" in ids)
    check("f. the Rapid investigation paragraph is in the markdown", "The missing Rapid account" in md)

    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
