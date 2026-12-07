"""PROP-RULE COMPLIANCE LEDGER (ASC-013): per trade and per day, how close the REAL accounts came to each rule, with near-miss counts.

Rules come from docs/ACCOUNT_RULES.md (the RULES table below, one row per account kind; checked 2026-11-20 / 2026-12-02). Data: the REAL
trades (src live) in tools/web_public/trading/trades.json. An account whose rules are not in the table is listed as "not measured".

  mll        end-of-day trailing max loss: floor = min(best end-of-day profit - MLL, +100); room = profit - floor. Near miss: room <= 30% of MLL.
             Only CLOSED trades are known here: an intraday dip through the floor (open losses count at MFFU) is "not measured".
  dll        soft daily loss (a pause, never a fail): day's realized loss / DLL. Near miss >= 70%; "pause" at >= 100%.
  micros     the trade's contracts vs the plan's max micros. Over = violation; >= 90% = near miss.
  consistency  funded Builder: best day <= 50% of the cycle's profit (a payout is held, not a breach). Near miss >= 40%; over = "payout_hold".
             The cycle start is not in the data: it is measured from the account's first recorded trade, and says so.
  hedge      two real trades of opposite sides overlapping in time (any accounts of the owner) = violation.

Output research/lab/compliance/<day>.json (+ summary.json). Read-only; no account ids (only the account key and name from the published file).

    python tools/compliance_audit.py [--trades FILE] [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADES = os.path.join(ROOT, "tools", "web_public", "trading", "trades.json")
OUT = os.path.join(ROOT, "research", "lab", "compliance")
HIDDEN = ("blitz", "acct_c")
# account key -> rules (docs/ACCOUNT_RULES.md): mll, dll (soft), max micros, consistency best-day limit (None = none), "lock" = floor stops at +100
RULES = {
    "z50k": {"label": "Builder 50K eval", "mll": 2000.0, "dll": 1000.0, "micros": 40, "cons": None},
    "z25k2": {"label": "Builder 25K eval", "mll": 1000.0, "dll": 600.0, "micros": 20, "cons": None},
    "atlas25f": {"label": "Builder 25K sim funded", "mll": 1000.0, "dll": 600.0, "micros": 20, "cons": 0.5},
    "rapid25": {"label": "Rapid EOD 25K eval", "mll": 1000.0, "dll": None, "micros": 20, "cons": 0.3},
}
NEAR_DLL, NEAR_MLL, NEAR_MICROS, NEAR_CONS = 0.70, 0.30, 0.90, 0.80   # NEAR_CONS = share of the limit (40% of 50%)


def audit(trades):
    real = [t for t in trades if t.get("src") == "live" and str(t.get("acct", "")).lower() not in HIDDEN and str(t.get("bot", "")).lower() not in HIDDEN]
    real.sort(key=lambda t: t["t"])
    days = sorted({t["day"] for t in real})
    out, not_measured = {}, set()
    cum, hwm, cycle = {}, {}, {}
    for d in days:
        today = [t for t in real if t["day"] == d]
        rec = {"day": d, "accounts": {}, "flags": [], "near_misses": 0, "violations": 0}
        for key in sorted({t["ak"] for t in today}):
            R = RULES.get(key)
            if not R:
                not_measured.add(key)
                rec["accounts"][key] = {"status": "not measured: this account's rules are not in the table"}
                continue
            mine = [t for t in today if t["ak"] == key]
            pnl = round(sum(t["usd"] for t in mine), 2)
            cycle.setdefault(key, {})[d] = round(cycle.get(key, {}).get(d, 0) + pnl, 2)
            cum[key] = round(cum.get(key, 0) + pnl, 2)
            hwm[key] = max(hwm.get(key, 0.0), cum[key])
            floor = min(hwm[key] - R["mll"], 100.0)
            room = round(cum[key] - floor, 2)
            a = {"plan": R["label"], "pnl": pnl, "trades": [], "mll_room": room, "mll_room_pct": round(100 * room / R["mll"]), "flags": []}
            if room <= 0:
                a["flags"].append("violation: closed-trade profit is at or under the trailing floor")
            elif room <= NEAR_MLL * R["mll"]:
                a["flags"].append(f"near miss: only ${room:,.0f} above the trailing floor ({a['mll_room_pct']}% of the {R['mll']:,.0f} max loss)")
            if R["dll"]:
                used = max(0.0, -pnl) / R["dll"]
                a["dll_used_pct"] = round(100 * used)
                if used >= 1:
                    a["flags"].append("pause: the soft daily loss was reached (trading pauses for the day, not a fail)")
                elif used >= NEAR_DLL:
                    a["flags"].append(f"near miss: {a['dll_used_pct']}% of the daily loss used")
            else:
                a["dll_used_pct"] = None
            for t in mine:
                tf = []
                if t["q"] > R["micros"]:
                    tf.append("violation: over the max micros")
                elif t["q"] >= NEAR_MICROS * R["micros"]:
                    tf.append("near miss: at the max micros")
                a["trades"].append({"id": t["id"], "q": t["q"], "max_micros": R["micros"], "usd": t["usd"], "flags": tf})
                a["flags"] += tf
            if R["cons"]:
                days_pnl = cycle[key]
                total = sum(days_pnl.values())
                best = max(days_pnl.values())
                if total > 0 and len(days_pnl) >= 2:        # one traded day is always 100%: judged from the second day (MFFU needs 2 traded days a cycle)
                    pct = best / total
                    a["best_day_pct_of_profit"] = round(100 * pct)
                    a["cycle_note"] = "measured from the account's first recorded trade; the real payout cycle start is not measured"
                    if pct > R["cons"]:
                        a["flags"].append(f"payout hold: best day is {round(100 * pct)}% of the profit (limit {round(100 * R['cons'])}%): not a breach, trade more days")
                    elif pct >= NEAR_CONS * R["cons"]:
                        a["flags"].append(f"near miss: best day is {round(100 * pct)}% of the profit (limit {round(100 * R['cons'])}%)")
            rec["accounts"][key] = a
        # hedge: opposite sides overlapping in time among the real trades (any account)
        for i, x in enumerate(today):
            for y in today[i + 1:]:
                if x["side"] != y["side"] and x["t"] < y["xt"] and y["t"] < x["xt"]:
                    rec["flags"].append(f"violation: opposite-side overlap ({x['side']} {x['id']} vs {y['side']} {y['id']})")
        allf = rec["flags"] + [f for a in rec["accounts"].values() for f in a.get("flags", [])]
        rec["violations"] = sum(f.startswith("violation") for f in allf)
        rec["near_misses"] = sum(f.startswith("near miss") for f in allf)
        out[d] = rec
    summary = {"v": 1, "days": len(out), "violations": sum(r["violations"] for r in out.values()), "near_misses": sum(r["near_misses"] for r in out.values()),
               "payout_hold_days": sum(f.startswith("payout hold") for r in out.values() for a in r["accounts"].values() for f in a.get("flags", [])),
               "not_measured": sorted(not_measured), "limits": "intraday open-trade drawdown, payouts that lower the balance, and the real payout cycle start are not measured",
               "rules_from": "docs/ACCOUNT_RULES.md"}
    return out, summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    tr = json.load(open(a.trades, encoding="utf-8")).get("trades", [])
    days, summ = audit(tr)
    os.makedirs(a.out, exist_ok=True)
    for d, r in days.items():
        with open(os.path.join(a.out, d + ".json"), "w", encoding="utf-8") as fh:
            json.dump(r, fh, indent=1, sort_keys=True)
            fh.write("\n")
    with open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summ, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(json.dumps(summ))
    return 1 if summ["violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
