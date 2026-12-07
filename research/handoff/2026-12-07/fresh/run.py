"""ASC-031 (part): the 12-07 portfolio Monte Carlo re-run with bot trades through 2026-12-04 (the Oct-Nov drought included).
Paper research only. Shared engine: research/kit/mc.py (the one that reproduces the 12-07 table exactly).

    python research/handoff/2026-12-07/fresh/run.py --build <twins_all.json>   # once: writes ext_trades.csv + ext_sessions.csv
    python research/handoff/2026-12-07/fresh/run.py                            # -> fresh.json + the tables for REPORT.md

Inputs:
  * research/kit/golden/mc_trades_1207.csv.gz = the 12-07 book (LIT + ATLAS backtest trades per MNQ, to 2026-10-14) and its sessions.
  * ext_trades.csv = trades AFTER that book from the backtest twin of the live params (tools/livegap lit_twin / atlas_twin,
    research/handoff/2026-12-07/weird/twins_all.py, run 12-07 02:45 on NQ1! + PC NinjaTrader bars to 2026-12-04).
    LIT twin == the book on all 631 overlapping trades (same pts, same risk), so LIT is one continuous series.
    ATLAS twin starts 2026-10-26: the ATLAS trades of Oct 19-23 exist only as R (no stop size), so those 5 sessions are LEFT OUT
    for ATLAS and LIT+ATLAS (never filled with zeros or guesses). One twin/book difference: ATLAS 10-27 = +7.97R in the twin vs
    +2.81R in the book; the twin (live params) is used.
  Costs: LIT $ = pts x $2 - $1.90 (pts carry 1-tick fills); ATLAS $ = net R x stop x $2 (the twin's R is net of costs).
"""
from __future__ import annotations

import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "research"))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
from kit import mc  # noqa: E402

EXT_T, EXT_S, OUT = os.path.join(HERE, "ext_trades.csv"), os.path.join(HERE, "ext_sessions.csv"), os.path.join(HERE, "fresh.json")
BOOK_END = "2026-10-16"                       # last session of the 12-07 book
ATLAS_GAP = ("2026-10-19", "2026-10-25")      # ATLAS sessions with no sizable trade record (left out for ATLAS / both)
N, SEED = 2000, 1


def build(twins_path):
    from engine.lit import qty_for
    d = json.load(open(twins_path, encoding="utf-8"))
    rows = []
    for t in d["lit"]:
        if t["day"] > "2026-10-14":
            rows.append({"bot": "lit", "day": t["day"], "risk_pts": float(t["risk"]), "usd_1mnq": float(t["pts"]) * 2.0 - 1.90,
                         "qty_base": min(40, qty_for(float(t["risk"]))), "exit": t["exit"], "src": "lit_twin"})
    for t in d["atlas"]:
        rows.append({"bot": "atlas", "day": t["day"], "risk_pts": float(t["risk"]), "usd_1mnq": float(t["r"]) * float(t["risk"]) * 2.0,
                     "qty_base": min(20, qty_for(float(t["risk"]))), "exit": t["exit"], "src": "atlas_twin " + t.get("member", "")})
    pd.DataFrame(rows).to_csv(EXT_T, index=False)
    pd.DataFrame({"date": [s for s in d["sessions"] if s > BOOK_END]}).to_csv(EXT_S, index=False)
    print(f"ext: {len(rows)} trades, {sum(s > BOOK_END for s in d['sessions'])} sessions after {BOOK_END}")


def inputs():
    t, s = mc.load_golden_inputs()
    e = pd.read_csv(EXT_T)
    t2 = pd.concat([t, e[["bot", "day", "risk_pts", "usd_1mnq", "qty_base"]]], ignore_index=True)
    s2 = pd.concat([s, pd.to_datetime(pd.read_csv(EXT_S)["date"])], ignore_index=True)
    return t, s, t2, s2


def sessions(s, a, z, bots):
    x = s[(s >= a) & (s <= z)]
    if "atlas" in bots:
        x = x[~((x >= ATLAS_GAP[0]) & (x <= ATLAS_GAP[1]))]
    return list(x)


def base_stats(t, s, bot, a, z):
    """Base-size book ($800 risk, max 40 / 20 micros) on every session of the window: trades/wk, PF, net $, $/month, max DD (daily)."""
    ss = sessions(s, a, z, [bot])
    x = t[(t["bot"] == bot)].copy()
    x["day"] = pd.to_datetime(x["day"])
    x = x[x["day"].isin(ss)]
    usd = x["usd_1mnq"] * x["qty_base"]
    dly = usd.groupby(x["day"]).sum().reindex(ss, fill_value=0.0)
    eq = dly.cumsum()
    g, l_ = usd[usd > 0].sum(), -usd[usd < 0].sum()
    return {"sessions": len(ss), "trades": int(len(x)), "tr_wk": round(len(x) / (len(ss) / 5), 2), "PF": round(g / l_, 2) if l_ else None,
            "net_usd": round(float(usd.sum())), "usd_mo": round(float(usd.sum()) / (len(ss) / 21)),
            "max_dd_usd": round(float((eq.cummax().clip(lower=0) - eq).max()))}


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--build":
        build(sys.argv[2])
        return 0
    t, s, t2, s2 = inputs()
    win = {"old 2026Jul-Oct16": ("2026-07-01", "2026-10-16", t, s), "new 2026Jul-Dec4": ("2026-07-01", "2026-12-04", t2, s2),
           "new Oct17-Dec4 only": ("2026-10-17", "2026-12-04", t2, s2), "new 2026 Jan-Dec4": ("2026-01-01", "2026-12-04", t2, s2)}
    res = {"asof": "2026-12-07", "n_paths": N, "seed": SEED, "data_to": "2026-12-04", "portfolios": {}, "base": {}}
    for name, (bots, acc) in mc.COMBINE_PORTFOLIOS.items():
        res["portfolios"][name] = {}
        for w, (a, z, tt, ss) in win.items():
            sess = sessions(ss, a, z, bots)
            days = mc.day_lists(tt, bots, sess)
            r = mc.run_periods({w: days}, mc.RULES[acc], n=N, seed=SEED)[w]
            r["sessions"] = len(sess)
            res["portfolios"][name][w] = r
    for bot in ("lit", "atlas"):
        res["base"][bot] = {w: base_stats(tt, ss, bot, a, z) for w, (a, z, tt, ss) in win.items()}
    P = res["portfolios"]
    res["readout"] = (f"LIT on the Builder 50K: eval pass {P['LIT on Builder 50K']['old 2026Jul-Oct16']['pass_pct']}% with data to Oct 16 -> "
                      f"{P['LIT on Builder 50K']['new 2026Jul-Dec4']['pass_pct']}% with data to Dec 4 (Jul-Dec-like market); ATLAS 25K "
                      f"{P['ATLAS on Builder 25K']['old 2026Jul-Oct16']['pass_pct']}% -> {P['ATLAS on Builder 25K']['new 2026Jul-Dec4']['pass_pct']}%; "
                      f"LIT+ATLAS one 50K {P['LIT+ATLAS one Builder 50K']['old 2026Jul-Oct16']['pass_pct']}% -> "
                      f"{P['LIT+ATLAS one Builder 50K']['new 2026Jul-Dec4']['pass_pct']}%. LIT Oct 17-Dec 4 at base size: "
                      f"{res['base']['lit']['new Oct17-Dec4 only']['trades']} trades, PF {res['base']['lit']['new Oct17-Dec4 only']['PF']}, "
                      f"${res['base']['lit']['new Oct17-Dec4 only']['net_usd']:,}; ATLAS {res['base']['atlas']['new Oct17-Dec4 only']['trades']} trades, "
                      f"${res['base']['atlas']['new Oct17-Dec4 only']['net_usd']:,}.")
    res["limits"] = ["only the 12-07 portfolio MC is re-run; payodds A/B, fleet_plan and the factory books still end 2026-10-16 (need ASC-087)",
                     "ATLAS Oct 19-23 (5 trades, R only, no stop size) left out for ATLAS and LIT+ATLAS, not filled in",
                     "ATLAS Oct 27: twin +7.97R vs book +2.81R; the twin (live params) is used",
                     "new trades = backtest twin of the live params, not broker fills",
                     "PF in 'base' is per trade (the 12-07 FINAL_REPORT s2 table used daily sums)",
                     "Oct17-Dec4 alone = 30-35 sessions: a stress picture, not a forecast"]
    json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1)
    for name, v in res["portfolios"].items():
        print(name)
        print(pd.DataFrame(v).T.to_string())
    for bot, v in res["base"].items():
        print(bot)
        print(pd.DataFrame(v).T.to_string())
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
