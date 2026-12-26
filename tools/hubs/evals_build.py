"""Data hub "Try machine" (wave 12-26, lane d-odds): the rules the evals page plays by, copied from research/lit/mffu_rules.json (MFFU's own help
pages, each value with the date it was read). No account, no balance, no result of anyone: the page simulates made-up tries in the browser
(renaissance/hubs/evals_sim.js) and says so.

    python -X utf8 tools/hubs/evals_build.py        # no network at all (--offline is accepted and does the same) -> nq/hubs/evals.json

Checked by tests/test_w26_d-odds.py.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RULES = os.path.join(ROOT, "research", "lit", "mffu_rules.json")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "evals.json")


def build() -> dict:
    R = json.load(open(RULES, encoding="utf-8"))
    b5, b2, r2 = R["builder_50k"], R["builder_25k"], R["rapid_eod_25k"]
    e, s, f2, re, rs = b5["eval"], b5["sim_funded"], b2["funded"]["value"], r2["eval"]["value"], r2["sim_funded"]["value"]
    v = lambda x: x["value"]  # noqa: E731
    dates = [x["checked"] for x in (e["profit_target"], e["max_loss"], b2["max_loss"], r2["eval"])]
    plans = [
        {"id": "b50", "name": "Builder 50K", "start": v(e["start_balance"]), "price": v(e["price"])["club_40pct"], "list": v(e["price"])["list"],
         "eval": {"target": v(e["profit_target"]), "dd": v(e["max_loss"])["amount"], "lock": 100, "dll": v(e["daily_loss_limit"])["amount"], "min": v(e["min_trading_days_eval"]), "cons": 0},
         "pay": {"target": v(s["buffer"]) + v(s["payout_min"]), "dd": v(s["max_loss"])["amount"], "lock": 100, "dll": v(s["daily_loss_limit"])["amount"], "min": 3, "cons": v(s["consistency"])},
         "first": v(s["payout_min"]), "split": v(s["split"]), "buffer": v(s["buffer"])},
        {"id": "b25", "name": "Builder 25K", "start": 25000, "price": v(b2["price"])["club_40pct"], "list": v(b2["price"])["list"],
         "eval": {"target": v(b2["profit_target"]), "dd": v(b2["max_loss"])["amount"], "lock": 100, "dll": v(b2["daily_loss_limit"])["amount"], "min": 1, "cons": 0},
         "pay": {"target": f2["buffer"] + f2["payout_min"], "dd": f2["max_loss"]["amount"], "lock": 100, "dll": f2["daily_loss_limit"], "min": 3, "cons": f2["consistency"]},
         "first": f2["payout_min"], "split": f2["split"], "buffer": f2["buffer"]},
        {"id": "r25", "name": "Rapid EOD 25K", "start": re["start"], "price": 97.2, "list": v(r2["price"])["shown_list"],
         "eval": {"target": re["target"], "dd": re["mll"], "lock": re["lock"], "dll": 0, "min": re["min_days"], "cons": re["consistency"]},
         "pay": {"target": rs["buffer"] + rs["payout_min"], "dd": rs["mll"], "lock": 100, "dll": 0, "min": 2, "cons": 0},
         "first": rs["payout_min"], "split": rs["split"], "buffer": rs["buffer"]},
    ]
    return {"plans": plans, "checked": min(dates), "prices": v(b5["eval"]["price"])["club_40pct"] and e["price"]["checked"],
            "src": "MFFU's help center and plan pages (help.myfundedfutures.com, myfundedfutures.com/plans)"}


def main() -> int:
    r = build()
    with open(OUT, "w", encoding="utf-8") as h:
        json.dump(r, h, separators=(",", ":"))
    for p in r["plans"]:
        print(p)
    print("checked", r["checked"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
