#!/usr/bin/env python3
"""LEDGER rules: research/lit/mffu_rules.json -> tools/web_public/ledger/rules.json (the facts the Ledger app auto-fills from).

  python tools/ledger_rules.py                      # rewrite rules.json
  python tools/ledger_rules.py --rules X.json --out Y.json

Offline and read only: it reshapes a file the repo already holds. What lands in rules.json is what the page may say as fact: the owner's real eval prices
(CLAUDE.md: Builder 50K $91.80, Builder 25K $63 usually and $43 for the ATLAS 25K of 2026-10-26, one-time, $0 activation), when he paid them, and MFFU's payout
rules with their confirmation status. Anything the rulebook marks unconfirmed (the reset price) stays null: the app never invents a fee.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES = os.path.join(ROOT, "research", "lit", "mffu_rules.json")
OUT = os.path.join(ROOT, "tools", "web_public", "ledger", "rules.json")
# the accounts the site knows (home.json goals.accounts ids): which plan each is, what the owner really paid and when (CLAUDE.md, mffu_rules.json notes)
ACCOUNTS = (
    ("lit50k", "builder_50k", "MFFU Builder 50K eval (Zlarior)", "owner_paid", "2026-10-18"),
    ("atlas25k", "builder_25k", "MFFU Builder 25K eval (ATLAS)", "owner_paid_2026_10_26", "2026-10-26"),
)


def val(d, *path, default=None):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return default
        d = d[p]
    return d


def hours(text):
    """the hours in "... and 48 h after the first sim-funded trade" (the rulebook's own words) -> 48 | None"""
    m = re.search(r"\b(\d+) h(?:ours?)? after the first", str(text or ""))
    return int(m.group(1)) if m else None


def mffu(r):
    """The rules that belong to no single plan (hedging, copying, overnight, going live) and the Rapid EOD 25K numbers accounts.json has no words for: JARVIS answers from these.
    yes / no is read from the rulebook's own first word; a rule that is gone or worded another way becomes null, and then the page says nothing about it."""
    e, f, lv, m = r["builder_50k"]["eval"], r["builder_50k"]["sim_funded"], r["builder_50k"].get("live", {}), val(r, "multi_account", "value", default={})
    q, qe, qf = r.get("rapid_eod_25k", {}), val(r, "rapid_eod_25k", "eval", "value", default={}), val(r, "rapid_eod_25k", "sim_funded", "value", default={})
    starts = lambda t, yes, no: True if re.match(yes, str(t or ""), re.I) else False if re.match(no, str(t or ""), re.I) else None      # noqa: E731
    return {
        "hedging": starts(val(e, "hedging", "value"), r"allowed", r"prohibited|not allowed"), "hedging_across_accounts": False if re.search(r"banned", str(val(m, "hedge_across_own_accounts")), re.I) else None,
        "copy_own": starts(val(e, "copy_trading", "value"), r"allowed", r"prohibited|not allowed"), "overnight": starts(val(e, "overnight_weekend", "value"), r"allowed", r"not allowed|prohibited"),
        "news": {"evals": starts(val(e, "news_trading", "value", "evaluation"), r"allowed", r"not allowed|prohibited") and starts(qe.get("news"), r"T1 allowed", r"T1 not allowed"),
                 "builder_funded": starts(val(e, "news_trading", "value", "sim_funded"), r"allowed", r"not allowed|prohibited"), "rapid_funded": starts(qf.get("news"), r"T1 allowed", r"T1 not allowed"), "rapid_minutes": next(iter(map(int, re.findall(r"-(\d+)/\+\d+ min", str(qf.get("news"))))), None)},
        "others_when_live": "dormant" if re.search(r"dormant", str(val(f, "sim_live_together", "value")), re.I) else None, "live_cooldown_days": val(lv, "breach_cooldown_days", "value"),
        "builder": {"wait_hours": hours(val(f, "first_payout", "value")), "eval_min_days": val(e, "min_trading_days_eval", "value")},
        "rapid_25k": {"price_list": val(q, "price", "value", "shown_list"), "price_owner": val(q, "price", "value", "owner_paid"), "activation": qe.get("activation_fee"), "lock": qe.get("lock"), "eval_min_days": qe.get("min_days"),
                      "wait_hours": hours(qf.get("first_payout_wait")), "five_payout_rule": False if str(val(q, "live_rules_2026_11_22", "value", "five_payout_rule", default="")).startswith("Builder only") else None,
                      "best_day": qe.get("consistency"), "best_day_breach": False if "of the profit" in str(qe.get("consistency_note")) and "not a breach" in str(val(r, "rapid_eod_50k", "eval", "value", "consistency_note")) else None,      # the note stands with the 50K of the same plan
                      "live_day": next((int(x.replace(",", "")) for x in re.findall(r"automatic at \$([\d,]+) net in one day", str(val(q, "live", "value", "path")))), None)},
        "floor_moves": "close" if all(re.match(r"EOD trailing", str(val(x, "value", "type", default=val(x, "type")))) for x in (val(e, "max_loss", default={}), val(f, "max_loss", default={}))) else None,
        "checked": val(q, "eval", "checked"),
    }


def build(r):
    b50, b25, lim = r["builder_50k"], r["builder_25k"], r.get("limits", {})
    p50 = val(b50, "eval", "price", "value", default={})
    p25n = val(b25, "price", default={})
    p25 = p25n.get("value", {})
    f50, f25 = b50["sim_funded"], val(b25, "funded", "value", default={})
    live = b50.get("live", {})
    plans = {
        "builder_50k": {"name": "Builder 50K", "price_list": p50.get("list"), "price_owner": p50.get("owner_paid"), "type": p50.get("type"), "activation": val(b50, "eval", "activation_fee", "value"),
                        "reset": val(b50, "eval", "reset_fee", "value"), "target": val(b50, "eval", "profit_target", "value"), "status": val(b50, "eval", "price", "status"),
                        "payout": {"buffer": f50["buffer"]["value"], "min": f50["payout_min"]["value"], "max": f50["payout_max"]["value"], "split": f50["split"]["value"], "cycle_days": f50["payout_days_per_cycle"]["value"],
                                   "max_payouts": f50["max_sim_payouts"]["value"], "consistency": f50["consistency"]["value"], "first": f50["first_payout"]["value"], "live_min": val(live, "payouts", "value", "min"),
                                   "live_cycle": val(live, "payouts", "value", "cycle"), "status": f50["payout_min"]["status"]}},
        "builder_25k": {"name": "Builder 25K", "price_list": p25.get("list"), "price_owner": p25.get("owner_paid"), "price_owner_atlas": p25n.get("owner_paid_2026_10_26"), "type": p25.get("type"), "activation": 0.0, "reset": None,
                        "target": val(b25, "profit_target", "value"), "status": p25n.get("status"),
                        "payout": {"buffer": f25.get("buffer"), "min": f25.get("payout_min"), "max": f25.get("payout_max"), "split": f25.get("split"), "cycle_days": f25.get("payout_every_days"),
                                   "max_payouts": f25.get("max_sim_payouts"), "consistency": f25.get("consistency"), "first": "the 25K plan: 2 days to the first payout, then every 2 days (owner screenshots 2026-10-26)",
                                   "live_min": None, "live_cycle": None, "status": val(b25, "funded", "status")}},
    }
    q, qf = r.get("rapid_eod_25k", {}), val(r, "rapid_eod_25k", "sim_funded", "value", default={})
    if qf:                                                              # his two Rapid EOD 25K: no cap on a request, no limit on how many (max / max_payouts stay null)
        plans["rapid_eod_25k"] = {"name": "Rapid EOD 25K", "price_list": val(q, "price", "value", "shown_list"), "price_owner": val(q, "price", "value", "owner_paid"), "type": val(q, "price", "value", "type"),
                                  "activation": val(q, "eval", "value", "activation_fee"), "reset": None, "target": val(q, "eval", "value", "target"), "status": val(q, "price", "status"),
                                  "payout": {"buffer": qf.get("buffer"), "min": qf.get("payout_min"), "max": qf.get("payout_max"), "split": qf.get("split"), "cycle_days": 1 if qf.get("frequency") == "daily" else None,
                                             "max_payouts": None, "consistency": qf.get("consistency"), "first": qf.get("first_payout_wait"), "live_min": None, "live_cycle": None, "status": val(q, "sim_funded", "status")}}
    accounts = {}
    for aid, plan, name, key, paid in ACCOUNTS:
        price = plans[plan]["price_owner_atlas"] if key == "owner_paid_2026_10_26" else plans[plan]["price_owner"]
        accounts[aid] = {"plan": plan, "name": name, "price": price, "paid": paid}
    return {
        "v": 1, "about": "Reshaped from research/lit/mffu_rules.json by tools/ledger_rules.py. The owner's real prices, one-time, $0 activation; the reset price is not published (null).",
        "source": {"file": "research/lit/mffu_rules.json", "built": r.get("built"), "claude_md": "Prop-firm prices: Builder 25K $63, the ATLAS 25K of 2026-10-26 $43, Builder 50K $91.80, one-time, $0 activation"},
        "plans": plans, "accounts": accounts, "limits": lim, "mffu": mffu(r),
        "caveats": ["The MFFU pages could not be opened when the rulebook was built: every rule is the search engine's reading of MFFU's own pages (checked 2026-10-18); re-check before a payout.",
                    "A reset price for one-time plans is not published: enter resets yourself.", "Payout timing (how many days MFFU takes to pay) is not in the rulebook: the app shows how long a request has waited, never a promise."],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Ledger rules from the MFFU rulebook (offline).")
    ap.add_argument("--rules", default=RULES)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    with open(a.rules, encoding="utf-8") as fh:
        doc = build(json.load(fh))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    print(f"ledger_rules: {len(doc['plans'])} plans, {len(doc['accounts'])} accounts -> {os.path.relpath(a.out, ROOT)} ({os.path.getsize(a.out)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
