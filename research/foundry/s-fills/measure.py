"""s-fills task 1: every real fill vs the backtest's entry price (research only; reads the public ledger + 1m bars).

    python -X utf8 research/foundry/s-fills/measure.py      -> fills_measured.csv, measure.json (next to this file)

Backtest entry (both bots): the OPEN of the entry minute + 1 tick against us (ATLAS: the 5m open after the signal bar;
LIT: the open of the 1m bar after the CISD). Live: a MARKET order sent a few seconds after that open (engine/account_b.entry
-> engine/ninjatrader place_line "MARKET"; LIT: engine/live -> the same adapter). slip = fill vs that backtest price, in ticks,
positive = worse for us. Bars: data/NQ_1m.csv (TradingView NQ1!), moved to the live contract (minus 276.75 before the Dec 11
roll, as research/discretion/d-review/review.py; checked there against the PC's own bars).
Ledger: tools/web_public/trading/trades.json (src live; no account ids, lane nicknames only).
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ROLL_T, ROLL_GAP, TICK = 1796965200, 276.75, 0.25

# Send times after the open, seconds, from the PC's own fills.jsonl (research/aegis/autopsy/DEC9_AUTOPSY.md rows 24): the only
# day whose order log reached the cloud. Lanes are routed one after another in one poll.
SEND_S = {("2026-12-09", "03:05", "z50k"): 3.2, ("2026-12-09", "03:05", "atlas25f"): 5.0, ("2026-12-09", "03:05", "rapid25"): 6.1,
          ("2026-12-09", "03:05", "rapid2"): 6.9, ("2026-12-09", "03:05", "z25k2"): 14.8,
          ("2026-12-09", "09:30", "z50k"): 3.7, ("2026-12-09", "09:30", "atlas25f"): 5.1, ("2026-12-09", "09:30", "z25k2"): 15.0}


def bucket(hm: str) -> str:
    h, m = map(int, hm.split(":"))
    x = h * 60 + m
    if x < 5 * 60:
        return "London 02-05"
    if x < 9 * 60 + 30:
        return "pre-NY 05-09:30"
    if x == 9 * 60 + 30:
        return "NY open bar 09:30"
    return "NY 09:35-11"


def main():
    bars = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv")).set_index("time")
    led = json.load(open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json")))["trades"]
    rows = []
    for r in led:
        if r.get("src") != "live":
            continue
        t = int(r["t"])
        off = ROLL_GAP if t < ROLL_T else 0.0
        if t not in bars.index or (t - 60) not in bars.index:
            continue
        b, p = bars.loc[t], bars.loc[t - 60]
        o, hi, lo, cl = (float(b[k]) - off for k in ("open", "high", "low", "close"))
        d = 1 if r["side"] == "LONG" else -1
        fill = float(r["e"])
        bt = o + d * TICK
        slip = d * (fill - bt) / TICK                          # vs the backtest price, ticks, + = worse
        # how far the entry minute ran our (adverse-for-entry) way after the open, and where the fill sits in it
        run_adv = (hi - o) if d == 1 else (o - lo)            # buyer chasing up / seller chasing down
        run_fav = (o - lo) if d == 1 else (hi - o)
        qty = int(r["q"])
        rows.append({
            "day": r["day"], "hm": r["hm"], "bucket": bucket(r["hm"]), "bot": r["bot"], "member": r.get("m") or "LIT",
            "lane": r.get("ak"), "side": r["side"], "qty": qty, "fill": fill, "open_1m": o, "backtest_px": bt,
            "slip_ticks": round(slip, 2), "slip_usd": round(slip * TICK * 2.0 * qty, 2),
            "signal_close": float(p["close"]) - off, "fill_vs_signal_close_ticks": round(d * (fill - (float(p["close"]) - off)) / TICK, 2),
            "entry_min_adverse_pts": run_adv, "entry_min_fav_pts": run_fav, "entry_min_range": hi - lo,
            "prev_min_range": float(p["high"]) - float(p["low"]), "entry_min_close_vs_open_pts": d * (cl - o),
            "send_s_after_open": SEND_S.get((r["day"], r["hm"], r.get("ak"))),
            "exit": r["k"], "risk_pts": abs(fill - float(r["s"])), "slip_R": round(slip * TICK / max(abs(bt - float(r["s"])), 1e-9), 4),
        })
    df = pd.DataFrame(rows).sort_values(["day", "hm", "lane"])
    df.to_csv(os.path.join(HERE, "fills_measured.csv"), index=False)

    def stat(g):
        s = g["slip_ticks"]
        return {"fills": int(len(g)), "micros": int(g["qty"].sum()), "mean": round(float(s.mean()), 1),
                "median": round(float(s.median()), 1), "worst": round(float(s.max()), 1), "best": round(float(s.min()), 1),
                "share_worse_than_bt": round(float((s > 0).mean()), 2), "usd": round(float(g["slip_usd"].sum()), 2),
                "usd_per_micro": round(float(g["slip_usd"].sum() / g["qty"].sum()), 2)}

    out = {"by_bot": {k: stat(g) for k, g in df.groupby("bot")}}
    at = df[df.bot == "ATLAS"]
    out["atlas_by_member"] = {k: stat(g) for k, g in at.groupby("member")}
    out["by_lane"] = {f"{b}|{k}": stat(g) for (b, k), g in df.groupby(["bot", "lane"])}
    out["by_bucket"] = {f"{b}|{k}": stat(g) for (b, k), g in df.groupby(["bot", "bucket"])}
    out["atlas_excl_0930"] = stat(at[at.bucket != "NY open bar 09:30"])
    out["atlas_excl_0930_and_1204"] = stat(at[(at.bucket != "NY open bar 09:30") & (at.day != "2026-12-04")])
    # per signal: the first-routed lane (lowest slip is not known; use the 'first' by the PC's routing: z50k, then atlas25f ...)
    sig = at.groupby(["day", "hm"]).agg(n=("slip_ticks", "size"), mean=("slip_ticks", "mean"), lo=("slip_ticks", "min"),
                                        hi=("slip_ticks", "max"), adv=("entry_min_adverse_pts", "first"),
                                        fav=("entry_min_fav_pts", "first"), close=("entry_min_close_vs_open_pts", "first"))
    out["atlas_per_signal"] = json.loads(sig.reset_index().round(2).to_json(orient="records"))
    out["atlas_signal_mean"] = {"signals": int(len(sig)), "mean_of_signal_means": round(float(sig["mean"].mean()), 1),
                                "median_of_signal_means": round(float(sig["mean"].median()), 1),
                                "spread_inside_one_signal_ticks_median": round(float(((sig.hi - sig.lo) / 1).median()), 1)}
    # does the fill track the minute's move? correlation of slip with the minute's adverse run
    out["corr_slip_vs_adverse_run"] = round(float(at["slip_ticks"].corr(at["entry_min_adverse_pts"] - at["entry_min_fav_pts"])), 2)
    s9 = df[df.send_s_after_open.notna()]
    out["dec9_send_vs_slip"] = json.loads(s9[["hm", "lane", "send_s_after_open", "slip_ticks"]].to_json(orient="records"))
    json.dump(out, open(os.path.join(HERE, "measure.json"), "w"), indent=1)
    print(df[["day", "hm", "bot", "member", "lane", "side", "qty", "fill", "open_1m", "slip_ticks", "slip_usd",
              "entry_min_adverse_pts", "entry_min_fav_pts", "send_s_after_open"]].to_string(index=False))
    print(json.dumps({k: out[k] for k in ("by_bot", "atlas_by_member", "by_bucket", "atlas_excl_0930", "atlas_excl_0930_and_1204",
                                          "atlas_signal_mean", "corr_slip_vs_adverse_run")}, indent=1))


if __name__ == "__main__":
    main()
