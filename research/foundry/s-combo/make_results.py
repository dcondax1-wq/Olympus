"""results_full.json + results_neighbour.json -> results.json (foundry schema) + the tables for RESULT.md."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.path.join(HERE, "results_full.json")))
N = json.load(open(os.path.join(HERE, "results_neighbour.json")))
SRC = "Grinold & Kahn 'Active Portfolio Management' (fundamental law); Carver 'Systematic Trading' ch. 4-5 (equal-risk handcrafting)"
PROP_A = "needs overnight + weekend holds (WVB): no MFFU account allows it; the intraday part (A-) fits every MFFU account"
PROP_I = "fits every MFFU account by time (O5, S4-5m, ACDC flat by 16:00 ET)"


def ev(key):
    m = F["mffu"][key]["MAIN"]
    return {"p50k": round(100 * m["B50"]["p_pass"], 1), "days50k": m["B50"]["pass_days_med"],
            "p25k": round(100 * m["B25"]["p_pass"], 1), "days25k": m["B25"]["pass_days_med"]}


es_i = sum(F["es"]["members"][k]["net"] for k in ("O5", "S4-5m", "ACDC"))
rows = [
    {"id": "COMBO-A", "name": "s-combo book A: O5 + WVB + S4-5m + ACDC, equal $250 risk", "source": SRC, "family": "portfolio",
     "data": "NQ 5m/1d member trades 2021-10..2026-12-17", "params": {"corr_cap": 0.30, "pf_floor": 1.05, "max_members": 8},
     "neighbours": {"cap0.20 (A-)": F["A-"]["periods"][0]["net"], "cap0.40 (A+)": F["A+"]["periods"][0]["net"]},
     "variants": F["variants"], "periods": F["A"]["periods"], "es": {"net_2021_25": F["es"]["book_net_2125"], "trades": F["es"]["trades"],
     "note": "ES data from 2025-04 only; WVB ES -$5,128"}, "placebo_p_side": F["placebo_direction"]["p"],
     "placebo_p_time": F["placebo_time"]["p"], "dsr": F["dsr"]["dsr"], "month_share_max": F["month_share_max"], "eval": ev("A"),
     "corr_live": F["corr_live"], "prop_note": PROP_A, "verdict": "WATCH",
     "why": "every period net > 0 and placebo 0.005/0.005, DSR 0.99, but 2026 H1 PF 1.05 < 1.15 (not STRONG)"},
    {"id": "COMBO-A-", "name": "neighbour A- (cap 0.20) = O5 + S4-5m + ACDC (= the MFFU-fit intraday part of A)", "source": SRC,
     "family": "portfolio", "data": "NQ 5m member trades", "params": {"corr_cap": 0.20}, "neighbours": None, "variants": F["variants"],
     "periods": N["periods"], "es": {"net_2021_25": es_i, "note": "ES from 2025-04"}, "placebo_p_side": N["placebo_direction"]["p"],
     "placebo_p_time": N["placebo_time"]["p"], "dsr": N["dsr"]["dsr"], "month_share_max": N["month_share_max"], "eval": ev("A-"),
     "corr_live": N["corr_live"], "prop_note": PROP_I, "verdict": "SENSITIVITY",
     "why": "clears every STRONG number on its own, but it is a neighbour chosen after the run: sensitivity only (PREREG verdict = A)"},
    {"id": "COMBO-A+", "name": "neighbour A+ (cap 0.40) = O5 + ACDA + DUAL + S4-5m + ACDC", "source": SRC, "family": "portfolio",
     "data": "NQ 5m member trades", "params": {"corr_cap": 0.40}, "neighbours": None, "variants": F["variants"],
     "periods": F["A+"]["periods"], "verdict": "SENSITIVITY", "why": "Jul-Oct -$1,060 (ACDA again, as in s-book)"},
    {"id": "COMBO-B", "name": "book A + live ATLAS ($250 a trade)", "source": SRC, "family": "portfolio", "variants": F["variants"],
     "periods": F["B"]["periods"], "eval": ev("B"), "verdict": "REPORT", "why": "2026 payout odds lower than ATLAS alone"},
    {"id": "COMBO-B-", "name": "A- + live ATLAS ($250 a trade)", "source": SRC, "family": "portfolio", "variants": F["variants"],
     "periods": F["B-"]["periods"], "eval": ev("B-"), "verdict": "REPORT", "why": "2026 payout odds lower than ATLAS alone"},
]
json.dump(rows, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)

# tables
def per(P):
    return "\n".join(f"| {p['name']} | {p['trades']} | {p['per_week']} | {p['pf']} | {p['net']:+,.0f} | {p['usd_month']:+,.0f} | {p['max_dd']:,.0f} | {p['win_pct']} |" for p in P)
print("A\n" + per(F["A"]["periods"]) + "\nA-\n" + per(N["periods"]))
NAMES = {"B50": "Builder 50K eval->funded", "B25": "Builder 25K eval->funded", "R25": "Rapid 25K eval->funded", "F25": "Builder 25K funded (from $0)"}
for key in ("A", "A-", "B-", "B", "ATLAS"):
    for acc in ("B50", "B25", "R25", "F25"):
        m, r = F["mffu"][key]["MAIN"][acc], F["mffu"][key]["RECENT"][acc]
        f = lambda v: "-" if v is None else f"{v:.0f}"
        print(f"| {key} | {NAMES[acc]} | {m['p_first_payout']:.0%} / {r['p_first_payout']:.0%} | {f(m['days_to_first_payout_med'])} / {f(r['days_to_first_payout_med'])} | "
              f"{m['p_blown_first']:.0%} / {r['p_blown_first']:.0%} | ${m['owner_usd_month']:.0f} / ${r['owner_usd_month']:.0f} | ${m['ev_per_eval']:.0f} / ${r['ev_per_eval']:.0f} |")
