"""Build strategies.json (strategy hub data) from full.json (run.py). PAPER RESEARCH ONLY.
    python -X utf8 research/strategy-learn-2026-12-02/hub.py
No account ids, names or balances in here: strategy numbers only (public repo)."""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
F = json.load(open(os.path.join(HERE, "full.json"), encoding="utf-8"))
SP = ("2026 Jan-Jun", "2026 Jul-Nov", "2021-25")

PLAIN = {
    "LIT": "Zlarior's engine. Sweep of a liquidity pool, then a CISD reversal; stop 1 tick past the sweep, VIX-band target "
           "banked at 8R, stop to entry + 1.25 pts at +1R, 15-minute check. Makes its money before 09:30 ET (London 02-08 ET = "
           "100 of 127 trades in 2026). Wins only 1 in 4-5, so every month is a few big winners paying for many small losses.",
    "EMA": "ATLAS member 1. London trend pullback to the 5m EMA 50 that sweeps a swing, then a CISD back; stop to entry + "
           "1.25 pts at +1R. The 03:00 ET hour carries it (2026 and 2021-25 both); later London hours give it back.",
    "MACD": "ATLAS member 2. A LIT level swept by 0.5 ATR, a 5m CISD with MACD divergence; no breakeven, VIX-band target to "
            "8R, 15-minute check. Few trades (1 a week), big winners (8R ~ +$3,400 at $500 risk). Calm VIX 15-20 is its home.",
    "S/R": "ATLAS member 3. NY 09:30-12:00 sweep-and-reclaim of the day's levels, fixed 2R target, no breakeven. The only "
           "member with a high win rate (45-65% in 2026); 10:00 ET is its best hour, 11:00 its worst.",
    "ATLAS (EMA+MACD+S/R)": "The three ATLAS members added together at $500 risk each (the live account takes one position at a "
                            "time, so the live book is a bit smaller). Strong in 2026, loses in a 2021-25-like market.",
}


def hours(tab, min_n=5):
    """Best / worst entry hours by $ per trade in 2026 (n >= min_n), with the 2021-25 check beside it."""
    t26, t21 = tab["2026"], tab["2021-25"]
    rows = [{"hour": h, "n_2026": v["n"], "per_trade_2026": v["per_trade"], "pf_2026": v["pf"],
             "n_2021_25": t21.get(h, {}).get("n", 0), "per_trade_2021_25": t21.get(h, {}).get("per_trade"),
             "same_sign_both": (t21.get(h, {}).get("per_trade") is not None and (v["per_trade"] > 0) == (t21[h]["per_trade"] > 0))}
            for h, v in t26.items() if v["n"] >= min_n]
    rows.sort(key=lambda r: -r["per_trade_2026"])
    best = rows[:3]
    rest = [r for r in rows if r not in best]
    return {"best": best, "worst": rest[-3:][::-1]}


def regime(tabs):
    out = {}
    for k in ("session", "weekday", "vix", "regime", "vs_20d_trend", "gap", "stop_size", "side", "day_shape_hindsight"):
        t = tabs[k]
        out[k] = [{"bucket": b, **{f"{sp}_{m}": t[sp].get(b, {}).get(m) for sp in ("2026", "2021-25") for m in ("n", "win", "per_trade", "pf")}}
                  for b in sorted(set(t["2026"]) | set(t["2021-25"])) if b != "n/a"]
    return out


def be_block(o):
    if "be_grid" not in o:
        return None
    live = o["be_live"]
    g = o["be_grid"]
    rows = []
    for v, b in g.items():
        rows.append({"rule": "no breakeven" if v == "off" else f"stop to entry +1.25 pts at +{v}",
                     "is_live": v == live, **{f"{sp} $/mo": b["money"][sp]["per_month"] for sp in SP},
                     **{f"{sp} PF": b["money"][sp]["pf"] for sp in SP},
                     "winners_cut_2021_26": b["vs_no_be"]["winners_cut"], "usd_lost_on_winners": b["vs_no_be"]["usd_lost_on_winners"],
                     "losers_saved_2021_26": b["vs_no_be"]["losers_saved"], "usd_saved_on_losers": b["vs_no_be"]["usd_saved_on_losers"],
                     "net_vs_no_be": b["vs_no_be"]["net"]})
    return {"live_rule": live, "note": o["be_note"], "grid": rows}


def streak_block(s):
    def one(x):
        return {k: x[k] for k in ("trades", "max_losing_streak", "max_streak_usd", "losing_streaks_3plus",
                                  "dd_episodes_500plus", "median_recovery_sessions")} | {
            "longest_recovery": x["longest_recovery"], "deepest_dd": x["deepest_dd"]}
    return {sp: one(s[sp]) for sp in SP} | {"now_vs_2026_jul_nov_peak": s["2026 Jul-Nov"]["open_dd"]}


out = {"made": F["made"], "source": "research/strategy-learn-2026-12-02 (RESULT.md, run.py, full.json)", "data_to": F["data_to"],
       "costs": "engine/costs.py: commission $1.90 a round turn, LIT +1 tick entry / +1 tick non-target exit, ATLAS 12 / 10 ticks",
       "sizing": "LIT at the live LIT size; ATLAS members at $500 risk a trade",
       "spans": {"2026 Jan-Jun": "pick half", "2026 Jul-Nov": "check half", "2021-25": "older market (2021-11 .. 2025-12)"},
       "hindsight_note": "day_shape_hindsight uses the day's own close: it explains, it cannot be traded.",
       "strategies": {}}
for nm, o in F["strategies"].items():
    out["strategies"][nm] = {
        "plain": PLAIN[nm],
        "money": o["money"], "exits": o["exits"],
        "hours": hours(o["tables"]["hour"]),
        "regime": regime(o["tables"]),
        "streaks": streak_block(o["streaks"]),
        "runner_profile": o["runner_profile"],
        "target_winners_revisit": o["target_winners_revisit"],
        "after_reaching": o["after_reaching"],
        "be_stop": be_block(o),
        "since_golive_backtest_twin": {k: v for k, v in o["since_golive"].items() if k != "trades"},
    }
json.dump(out, open(os.path.join(HERE, "strategies.json"), "w", encoding="utf-8"), indent=1)
print("strategies.json", os.path.getsize(os.path.join(HERE, "strategies.json")), "bytes")
