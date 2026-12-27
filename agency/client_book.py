"""The prices and terms the client pages show (tools/web_public/agency/portal/book.json), copied from THE ONE PRICE BOOK (agency/pricebook.json).
The working days per package come from the offers page (offers.json) when the price book has none.

    python -m agency.client_book            write book.json
    python -m agency.client_book --check    exit 1 when it no longer matches the price book
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public", "agency")
OUT = os.path.join(WEB, "portal", "book.json")


def _j(p: str) -> dict:
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def build() -> dict:
    b = _j(os.path.join(ROOT, "agency", "pricebook.json"))
    offers = {p["id"]: p for p in _j(os.path.join(WEB, "offers", "offers.json")).get("packages") or []}
    pk = []
    for p in b["packages"]:
        o = offers.get(p["id"]) or {}
        row = {"id": p["id"], "name": p["name"], "setup": p["setup"], "monthly": p["monthly"], "days": p.get("days") or o.get("days") or 7}
        if o.get("from"):
            row["from"] = True
        for k in ("pages", "min_months"):
            if p.get(k):
                row[k] = p[k]
        pk.append(row)
    return {"v": 1, "as_of": b["as_of"], "packages": pk, "deposit_pct": b["deposit_pct"],
            "no_upfront": {"monthly": b["no_upfront"]["monthly"], "months": b["no_upfront"]["months"]},
            "care_plan": b["care_plan"], "invoice": b["invoice"], "revision_rounds": b["revision_rounds"]}


def main(argv: list) -> int:
    new = json.dumps(build(), indent=1) + "\n"
    old = open(OUT, encoding="utf-8").read() if os.path.isfile(OUT) else ""
    if "--check" in argv:
        print("client prices: " + ("match the price book" if new == old else "OUT OF DATE, run python -m agency.client_book"))
        return 0 if new == old else 1
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print("wrote " + os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
