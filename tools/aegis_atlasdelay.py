"""AEGIS litbase (part 2): ATLAS entry-delay sensitivity per member, 0 / 1 / 2 five-minute bars late (research only).

Plan: research/aegis/litbase/PREREG.md addendum (committed before the run). Each member is re-run by its OWN research code
through tools/atlas_members.trades(name, {"delay": k}) (EMA = tools/second_ema.py, MACD = tools/second_md.py, S/R =
tools/second_sr.py; market entry at the 5m open k bars after the signal's next open, same structural stop, the member's own
target / exit rules). No engine file, second_model.json or live file is touched.

R per trade is net of $1.90 a micro round trip at the research size ($500 risk: micros = int(500 / (risk x $2)), >= 1);
the research fills already carry 1 tick on market entries and stop exits. $ = R x $500 (one account) and R x fleet $ / R.

    python -X utf8 tools/aegis_atlasdelay.py         # -> research/aegis/litbase/atlas_delay.json
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import atlas_members as AM  # noqa: E402
from tools import second_ema as SE  # noqa: E402

# EMA's research trades_of stops at its study end (2026-10-16) by default; MACD and S/R run to the last bar. Run EMA to the
# last bar too (same rules, same code: only the default span is widened, in this process).
_EMA_TRADES_OF = SE.trades_of
SE.trades_of = lambda E, X, span=("2021-11-01", "2026-12-31"): _EMA_TRADES_OF(E, X, span=span)

OUT = os.path.join(ROOT, "research", "aegis", "litbase", "atlas_delay.json")
PV, COMM, USD = 2.0, 1.90, 500.0
SPANS = [("2021-25", "2021-01-01", "2025-12-31"), ("2026 H1", "2026-01-01", "2026-06-30"),
         ("2026 Jul 1-Dec 3", "2026-07-01", "2026-12-31"), ("2026 all", "2026-01-01", "2026-12-31")]
MEMBERS = [("EMA", "London EMA pullback"), ("MD", "MACD divergence at a sweep"), ("SR", "NY sweep-and-reclaim (S/R)")]


def sessions():
    """Trading days with 5m bars from the first research day on (for $/month: 21 sessions = 1 month)."""
    import pandas as pd
    t = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"), usecols=["time"])["time"].to_numpy()
    et = pd.to_datetime(t + 6 * 3600, unit="s", utc=True).tz_convert("America/New_York")   # +6 h: 18:00 ET -> next day
    days = sorted(set(et.strftime("%Y-%m-%d")))
    return [d for d in days if d >= "2021-11-08" and pd.Timestamp(d).dayofweek < 5]


def r_net(t):
    e, s, x = float(t["entry"]), float(t["stop"]), float(t["exit"])
    risk = abs(e - s)
    if risk <= 0:
        return None
    q = max(1, int(USD / (risk * PV)))
    pnl = (x - e) * int(t["dir"]) * PV * q - COMM * q
    return pnl / (risk * PV * q)


def score(T, a, z, nsess):
    R = np.array([r for t in T if a <= t["day"] <= z for r in [r_net(t)] if r is not None])
    mo = nsess / 21
    if not len(R):
        return {"n": 0}
    gl = -R[R < 0].sum()
    return {"n": int(len(R)), "per_month_n": round(len(R) / mo, 2), "avg_r": round(float(R.mean()), 3),
            "pf": round(float(R[R > 0].sum() / gl), 2) if gl else None, "sum_r": round(float(R.sum()), 2),
            "r_month": round(float(R.sum()) / mo, 3), "usd_month_500": round(float(R.sum()) * USD / mo),
            "win_pct": round(100 * float((R > 0).mean()), 1)}


def main():
    S = sessions()
    ns = {nm: sum(1 for d in S if a <= d <= z) for nm, a, z in SPANS}
    out = {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sessions": ns, "usd_per_trade": USD,
           "members": {}, "last_day": S[-1]}
    for key, label in MEMBERS:
        out["members"][key] = {"label": label, "delay": {}}
        for k in (0, 1, 2):
            t0 = time.time()
            T = AM.trades(key, json.dumps({"delay": k}))
            out["members"][key]["delay"][str(k)] = {nm: score(T, a, z, ns[nm]) for nm, a, z in SPANS}
            out["members"][key]["delay"][str(k)]["last_trade_day"] = max((t["day"] for t in T), default=None)
            print(key, k, round(time.time() - t0), "s", out["members"][key]["delay"][str(k)]["2026 all"], flush=True)
        for k in ("1", "2"):
            for nm, _a, _z in SPANS:
                b, x = out["members"][key]["delay"]["0"][nm], out["members"][key]["delay"][k][nm]
                if b.get("n") and x.get("n") is not None:
                    x["chg_r_month"] = round(x.get("r_month", 0.0) - b["r_month"], 3)
                    x["chg_usd_month_500"] = round(x.get("usd_month_500", 0) - b["usd_month_500"])
        json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1)
    print("wrote", OUT, flush=True)


if __name__ == "__main__":
    main()
