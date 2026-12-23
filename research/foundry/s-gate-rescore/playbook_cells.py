"""d-playbook's 8 good-in-both cells as FIXED strategies, scored in foundry results.json shape so CG-1 can read them.
No new strategy logic and no tuning: the trades are d-playbook's own stored trades (trades.csv.gz, night-1223-d-playbook),
the cell = setup + one context bin exactly as PLAYBOOK.md lists it. $ at $250 risk a trade (the lane's qty250 / usd250).
What this adds is only the gate's measurements the lane did not compute: periods split the foundry way, the two 200-shuffle
placebos (tools/quant/harness.placebo on the cell's own signals), daily Sharpe (harness.deflated_sharpe, n=1 detail),
best-month share, correlation with LIT / ATLAS, eval odds (events_study.eval_sim, same as the foundry lanes).
ES and neighbours: d-playbook never ran them (NQ only, no neighbours pre-registered) -> left MISSING (= CG-1 fail), unless
--es is given, which re-runs the lane's own signal code on ES bars (only for a cell that passes everything else).

    python -X utf8 research/foundry/s-gate-rescore/playbook_cells.py --trades <path to d-playbook trades.csv.gz> [--quick]
-> playbook_cells/results.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
sys.path.insert(0, ROOT)
import harness as H  # noqa: E402
from tools.quant import events_study as EVS  # noqa: E402

CELLS = [("OPEN_DRIVE_A", "onr", "mid"), ("IB_EXT", "gapdir", "with"), ("OPEN_DRIVE_A", "vixchg", "flat"),
         ("IB_EXT", "tod", "1200-1400"), ("EMA_PULLBACK", "onr", "high"), ("IB_EXT", "vixchg", "down"),
         ("OPEN_DRIVE_A", "pdtype", "trend"), ("EMA_PULLBACK", "vixchg", "up")]
PER = [("2021-10..2025-12", "2021-10-18", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"),
       ("2026Jul1-Oct16", "2026-07-01", "2026-10-16"), ("FRESH Oct17-Dec17", "2026-10-17", "2026-12-17")]
END = "2026-12-17"


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l), 2) if l > 0 else (float("inf") if g > 0 else None)


def maxdd(x):
    c = np.cumsum(x)
    return round(float((np.maximum.accumulate(np.r_[0, c])[1:] - c).max()), 0) if len(x) else 0.0


def periods(t):
    out = []
    for name, a, b in PER:
        x = t[(t.day >= a) & (t.day <= b)]["usd"].to_numpy(float)
        wk = (pd.Timestamp(b) - pd.Timestamp(a)).days / 7
        out.append({"name": name, "trades": int(len(x)), "per_week": round(len(x) / wk, 2), "pf": pf(x),
                    "net": round(float(x.sum()), 0), "usd_month": round(float(x.sum()) / (wk / 4.345), 0),
                    "max_dd": maxdd(x), "win_pct": round(100 * float((x > 0).mean()), 1) if len(x) else None})
    return out


def month_share(t):
    tot = t["usd"].sum()
    if len(t) == 0 or tot <= 0:
        return None
    m = t.groupby(pd.to_datetime(t["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tot), 3)


def evals(t):
    t = t.copy()
    out = {}
    for (name, _, _), (ename, _, _) in zip(H.PERIODS, EVS.PERIODS):
        e50 = EVS.eval_sim(t[["day", "entry_t", "r"]], ename, target=3000, max_loss=2000, soft=1000, room_f=1.0, cap=250)
        e25 = EVS.eval_sim(t[["day", "entry_t", "r"]], ename, target=1500, max_loss=1000, soft=600, room_f=1.0, cap=250)
        out[name] = {"p50k": e50.get("pass"), "days50k": e50.get("med_days"), "p25k": e25.get("pass"), "days25k": e25.get("med_days")}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", required=True)
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    tr = pd.read_csv(a.trades)
    tr = tr[tr["day"] <= END].copy()
    res = []
    for setup, ctx, val in CELLS:
        g = tr[(tr.setup == setup) & (tr[ctx].astype(str) == val)].sort_values("entry_t").reset_index(drop=True)
        sig = pd.DataFrame({"time": g["sig_t"] + 300, "side": g["side"], "stop": g["stop"], "target": g["target"],
                            "qty": g["qty250"]})
        re = H.simulate(sig, "NQ", eod_mod=955)          # reproduction check: the lane's trades from its own signals
        repro = bool(len(re) == len(g) and np.allclose(re["pts"].to_numpy(), g["pts"].to_numpy(), atol=1e-6))
        t = g.assign(usd=g["usd250"])
        t["day"] = t["day"].astype(str)
        if a.quick:
            pd_, pt_ = {"p": None}, {"p": None}
        else:
            pd_ = H.placebo(sig, "NQ", 200, "direction", sim_kw={"eod_mod": 955})
            pt_ = H.placebo(sig, "NQ", 200, "time", sim_kw={"eod_mod": 955})
        dly = H.daily(t.assign(day=pd.to_datetime(t["day"])), end=END)
        ds = H.deflated_sharpe(dly, 1)
        ev = evals(t)
        res.append({
            "id": f"PB-{setup}-{ctx}-{val}", "name": f"Playbook cell: {setup} when {ctx} = {val}", "source": "d-playbook",
            "family": "playbook", "data": "NQ 5m 2021-10-18..2026-12-17, d-playbook trades.csv.gz, $250 risk (qty250)",
            "params": {"setup": setup, "context": ctx, "bin": val}, "variants": 224,
            "periods": periods(t), "neighbours": [], "es": None,
            "placebo_p_side": pd_["p"], "placebo_p_time": pt_["p"], "dsr": ds.get("dsr"), "dsr_detail": ds,
            "month_share_max": month_share(t), "eval": ev.get("2026H1", {}), "eval_by_period": ev,
            "corr_live": H.corr_with_current(dly), "repro_ok": repro, "repro_n": [int(len(re)), int(len(g))],
            "note": "ES + neighbours never run by d-playbook (missing = CG-1 fail); 224 eligible cells were tested (variants)"})
        print(res[-1]["id"], repro, pd_["p"], pt_["p"], ds.get("dsr"), [p["net"] for p in res[-1]["periods"]], flush=True)
    os.makedirs(os.path.join(HERE, "playbook_cells"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "playbook_cells", "results.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
