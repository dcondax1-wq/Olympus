"""D. Eval sizing: $ withdrawn per $ of eval fees (6-month slot: buy, pass, fund, payouts, re-buy on any death), from the
pre-registered evalsizer study (research/evalsizer/results.json, 2026-11-26, 1,000 paths x 126 sessions, real engine, every MFFU
rule). Only the LIT eval room cap changes; today = two_week room_f 0.4 kept to session 80 (owner-approved). Report only.
Fees re-priced at the owner's real prices (Builder 50K $91.80, Builder 25K $63 and $43, Rapid EOD 25K $97.20).

    python -X utf8 research/payodds/evalsize.py   -> research/payodds/evalsize.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "research", "evalsizer", "results.json")
SIZES = {"R25": 0.25, "R30": 0.30, "T0": 0.40, "R50": 0.50, "R60": 0.60}
PLANS = {"mffu_builder_50k": [("Builder 50K $91.80", 91.80)], "mffu_builder_25k": [("Builder 25K $63", 63.0), ("Builder 25K $43", 43.0)],
         "mffu_rapid_eod_25k": [("Rapid EOD 25K $97.20", 97.20)]}
BASE_PRICE = {"mffu_builder_50k": 91.80, "mffu_builder_25k": 63.0, "mffu_rapid_eod_25k": 97.20}


def main():
    d = json.load(open(SRC))["rows"]
    out = {}
    for plan, prices in PLANS.items():
        for label, price in prices:
            for v, rf in SIZES.items():
                for sp in ("H1", "H2", "REF"):
                    r = d[plan][v][sp]
                    s = r["slot"]
                    fees = s["fees_6m"] * price / BASE_PRICE[plan]
                    out.setdefault(label, {}).setdefault(f"room_f {rf}", {})[sp] = {
                        "pass": r["eval"]["pass"], "fail": r["eval"]["fail"], "owner_6m": s["owner_6m"], "fees_6m": round(fees, 1),
                        "net_6m": round(s["owner_6m"] - fees), "per_fee_dollar": round(s["owner_6m"] / fees, 1) if fees else None,
                        "evals_bought": s["evals_bought"]}
    json.dump(out, open(os.path.join(HERE, "evalsize.json"), "w"), indent=1)
    for label, rows in out.items():
        print(label)
        for rf, r in rows.items():
            print(f"  {rf:13s}", "  ".join(f"{sp}: pass {x['pass']:.0f}% fail {x['fail']:.0f}% ${x['owner_6m']:,} / fees ${x['fees_6m']:.0f} = {x['per_fee_dollar']}x"
                                          for sp, x in r.items()))


if __name__ == "__main__":
    main()
