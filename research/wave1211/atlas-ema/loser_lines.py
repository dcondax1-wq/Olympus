"""One line per ATLAS EMA loser of the last 12 months (Dec 1 2025 - Dec 9 2026) -> LOSERS_12MO.md; + the post-hoc hour split.
    python -X utf8 research/wave1211/atlas-ema/loser_lines.py
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
WHY = {"news": "tier-1 news within 30 min", "into_level": "entered into a level under 1R away",
       "vs_daily": "against the daily trend (close < / > 20-day mean)", "chase": "entered > 1 ATR past the 5m EMA50 (late)",
       "noise_stop": "stop under 1.5 x 5m ATR (inside normal noise)", "chop": "5m ADX under 20 (chop)", "low_vol": "VIX under 15",
       "gave_back": "reached +1R first", "clean": "no warning sign at entry"}


def outcome(x):
    m, b = x["mfe_R"], int(x["bars_held"])
    if x["exit_kind"] == "be":
        return f"reached +{m:.1f}R, came back to breakeven: lost only costs"
    if x["exit_kind"] == "time":
        return f"flat at 15:55 (MFE +{m:.1f}R)"
    if m >= 1.0:
        return f"+1R and the stop in the same 5m bar ({b} bars): BE not yet moved"
    if m < 0.3:
        return f"never worked: stop in {b} bars (best +{m:.2f}R)"
    return f"went +{m:.1f}R, turned before 1R, full stop after {b} bars"


def main():
    L = pd.read_csv(os.path.join(HERE, "ledger.csv.gz"), dtype={"day": str})
    T = L[L["day"] >= "2025-12-01"]
    lo = T[T["usd_bt"] < 0].sort_values("entry_t")
    out = ["# Every ATLAS EMA loser, Dec 1 2025 - Dec 9 2026 (one line each)", "",
           f"{len(lo)} losers of {len(T)} trades; $ at $500 risk, backtest cost (COST_BT) / measured cost (COST_MEAS). "
           "'Signs' = every warning flag true at entry (DESIGN.md section 3). Read with the base rates in RESULT.md: "
           "in these 12 months every flag is about as common among the winners, so a flag is a description, not a proven cause.", "",
           "| # | entry (ET) | side | $ bt / meas | what happened | signs at entry |", "|---|---|---|---|---|---|"]
    for k, (_, x) in enumerate(lo.iterrows(), 1):
        signs = "; ".join(WHY[c] for c in str(x["causes_all"]).split("+"))
        out.append(f"| {k} | {x['entry_t']} | {'L' if x['side'] > 0 else 'S'} | {x['usd_bt']:+,.0f} / {x['usd_meas']:+,.0f} | "
                   f"{outcome(x)} | {signs} |")
    open(os.path.join(HERE, "LOSERS_12MO.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    # post-hoc (NOT pre-registered): the 03:00-03:59 entry hour vs 04:00-09:30
    sp = {"12mo": ("2025-12-01", "2026-12-31"), "H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"),
          "2021-25": ("2021-11-01", "2025-12-31")}
    for y in range(2022, 2026):
        sp[str(y)] = (f"{y}-01-01", f"{y}-12-31")
    H = {}
    for k, (a, b) in sp.items():
        S = L[(L["day"] >= a) & (L["day"] <= b)]
        H[k] = {g: {"n": int(len(G)), "bt": round(float(G["usd_bt"].sum())), "meas": round(float(G["usd_meas"].sum())),
                    "target_pct": round(100 * float((G["exit_kind"] == "target").mean()), 1) if len(G) else None}
                for g, G in (("03h", S[S["hour"] == 3]), ("04-09h", S[S["hour"] != 3]))}
    json.dump(H, open(os.path.join(HERE, "posthoc_hour.json"), "w"), indent=1)
    print(json.dumps(H))


if __name__ == "__main__":
    main()
