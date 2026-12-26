"""Data hub 'closemath': what the agency's real prices need, from calls to money a month.

  python tools/hubs/closemath_build.py [--offline]      (never touches the network)

In:  agency/pricebook.json (THE price book), agency/pricing.json (published market facts with their sources), nq/hubs/localmap.json (how many
     numbers there are to call). Out: tools/web_public/nq/hubs/closemath.json.
No close rate is stored here: nobody has measured the owner's. The page works backwards from the prices, or uses his own sliders."""
from __future__ import annotations

import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HUBS = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
GOAL = 5000                      # the agency's own goal a month (agency/money.py)
MONTHS = 12
# published cold-call numbers (agency/pricing.json 'Cold calls (B2B benchmarks)'): low, high, of 100
REACH, BOOK = (6, 10), (2.3, 2.7)


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def month_n(plan, per_month, n=MONTHS):
    """money that comes in during month n when the same number of new clients starts every month and nobody leaves"""
    if plan.get("then"):         # nothing upfront: 149 for 12 months, then the care plan
        return per_month * (min(n, plan["months"]) * plan["monthly"] + max(0, n - plan["months"]) * plan["then"])
    return per_month * (plan["setup"] + n * plan["monthly"])


def build():
    pb = rj(os.path.join(ROOT, "agency", "pricebook.json"))
    fact = next(m for m in rj(os.path.join(ROOT, "agency", "pricing.json"))["market"] if m["what"].startswith("Cold calls"))
    if "6-10%" not in fact["value"] or "2.3-2.7%" not in fact["value"]:
        raise SystemExit("closemath: the published cold-call numbers changed in agency/pricing.json; update REACH and BOOK")
    care = pb["care_plan"]["monthly"]
    plans = [{"id": p["id"], "name": p["name"], "setup": p["setup"], "monthly": p["monthly"], "term": p.get("min_months", pb["care_plan"]["term_months"])} for p in pb["packages"]]
    nu = pb["no_upfront"]
    plans.append({"id": "noupfront", "name": "Nothing upfront", "setup": 0, "monthly": nu["monthly"], "months": nu["months"], "then": care, "term": nu["months"]})
    for p in plans:
        p["year_value"] = p["setup"] + 12 * p["monthly"]
        p["new_per_month"] = round(GOAL / month_n(p, 1), 3)
        p["clients_year"] = math.ceil(12 * GOAL / month_n(p, 1) - 1e-9)
        p["repeat_only"] = math.ceil(GOAL / p["monthly"])
    lo, st = min(plans, key=lambda p: p["clients_year"]), next(p for p in plans if p["id"] == "starter")
    pool = rj(os.path.join(HUBS, "localmap.json"))
    return {
        "v": 1, "id": "closemath", "asof": pb["as_of"], "goal": GOAL, "months": MONTHS,
        "headline": "At your real prices, $%s a month by month %d takes %d %s clients in the year, or %d Starter sites." % (format(GOAL, ","), MONTHS, lo["clients_year"], lo["name"], st["clients_year"]),
        "plans": plans, "commission": pb["commission"]["sale"],
        "published": {"reach": REACH, "book": BOOK, "what": fact["value"], "source": fact["source"], "url": fact["url"]},
        "pool": pool["n"], "pool_asof": pool["asof"], "pool_auto": next(t["all"] for t in pool["trades"] if t["id"] == "auto"),
        "source": "the agency price book of " + pb["as_of"],
    }


def main():
    d = build()
    with open(os.path.join(HUBS, "closemath.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print("closemath: " + d["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
