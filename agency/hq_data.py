"""What the Agency HQ page needs from the repo: tools/web_public/agency/hq_data.json.

    python -m agency.hq_data            write it (after the nightly bot run, so the preview links fit the newest shops)
    python -m agency.hq_data --check    exit 1 when the prices in it are not the price book's

Prices and the deposit come from agency/pricebook.json, the call and cancel rates (estimates) from agency/pricing.json, the preview sites
from tools/web_public/agency/sites/index.json. Public numbers only: no phone, no email, no commission. Nothing is sent.
"""
from __future__ import annotations

import json
import os
import sys

from . import pricebook as PB
from .money import load_pricing

WEB = os.path.join(PB.ROOT, "tools", "web_public")
OUT = os.path.join(WEB, "agency", "hq_data.json")


def _read(*rel):
    try:
        with open(os.path.join(WEB, *rel), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def prices(book: dict | None = None) -> dict:
    b = book or PB.load()
    return {"packages": [{k: p[k] for k in ("id", "name", "setup", "monthly", "min_months") if k in p} for p in b["packages"]],
            "deposit_pct": b["deposit_pct"], "as_of": b["as_of"]}


def build() -> dict:
    a = load_pricing()["assumptions"]
    index = _read("agency", "sites", "index.json").get("sites") or {}
    bot = _read("renaissance", "agency_bot.json")
    ids = [x.get("id") for x in (bot.get("queue") or []) + (bot.get("top") or [])]
    sites = {i: index[i] for i in dict.fromkeys(ids) if i in index and os.path.isdir(os.path.join(WEB, "agency", index[i]))}
    return {"v": 1, "kind": "agency-hq-data", "note": "Made by python -m agency.hq_data from agency/pricebook.json, agency/pricing.json and the preview-site index. Rates are estimates.",
            **prices(), "rates": {"churn": a["care_churn_per_month"], "dials_per_client": a["demo_views_per_sale"] * a["conversations_per_demo_view"] * a["dials_per_conversation"],
                                  "working_days": a["working_days_per_month"]},
            "site_count": len(index), "demo_count": int(_read("agency", "demos", "summary.json").get("n") or 0), "sites": sites}


def main(argv=None) -> int:
    if "--check" in (argv if argv is not None else sys.argv[1:]):
        now, want = _read("agency", "hq_data.json"), prices()
        bad = [k for k in want if now.get(k) != want[k]]
        print("hq_data.json: prices match the book" if not bad else f"hq_data.json is behind the price book ({', '.join(bad)}): run python -m agency.hq_data")
        return 1 if bad else 0
    doc = build()
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"hq_data.json: {len(doc['packages'])} packages, {doc['site_count']} preview sites, {len(doc['sites'])} of them for the shops on the list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
