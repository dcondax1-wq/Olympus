"""s-cap: two questions answered with the captain's own fills (audit.py), before reading the lanes' answers. $250 a trade, whole micros.
    python -X utf8 research/wave26/s-cap/own_checks.py"""
import json
import os
import sys

import numpy as np
import pandas as pd

import audit as A


def book(sym):
    """The three members, entries only from the stored run; one position at a time by the stored exits; at most 2 a day."""
    d = json.load(open(os.path.join(A.ROOT, "research", "foundry", "s-live-cg1", "runs", f"atlas_{sym}_1.0.json")))
    rows = sorted((dict(r, m=m) for m, v in d.items() for r in v), key=lambda r: r["entry_t"])
    out, busy, n = [], 0, {}
    for r in rows:
        if r["entry_t"] >= busy and n.get(r["day"], 0) < 2:
            out.append(r)
            busy, n[r["day"]] = r["exit_t"], n.get(r["day"], 0) + 1
    return pd.DataFrame(out)


def main():
    out = {}
    for sym in ("NQ", "ES"):
        B, L = A.bars(sym), book(sym)
        i = np.searchsorted(B["t"], L["entry_t"])
        gap = (L["entry"] - 0.25 * L["dir"]) - B["o"][i]
        q = np.clip(np.floor(250 / (L["risk_pts"] * A.PV[sym])), 1, None)
        L = L.assign(day=pd.to_datetime(L["day"]), t=L["entry_t"], usd=(L["pts"] * A.PV[sym] - 1.9) * q)
        sig = [{"t": int(r.entry_t), "side": int(r.dir), "stop_d": float(r.risk_pts) - 0.25, "target_d": abs(r.target - r.entry) if pd.notna(r.target) else None} for r in L.itertuples()]
        out[sym] = {"trades": len(L), "entry_minus_bar_open": [round(float(gap.min()), 2), round(float(gap.max()), 2)],
                    "stored_exits_250": A.periods(L), "month_250": A.boot_month(L), "by_year": {int(k): round(float(v)) for k, v in L.groupby(L["day"].dt.year)["usd"].sum().items()},
                    "plain_exits_1_micro": A.periods(A.resim(B, sig, sym)), "extra_slip_3_ticks_a_side_1_micro": A.periods(A.resim(B, sig, sym, slip_ticks=3)),
                    "random_entries": A.random_entry_p(B, sig, sym, n=300)}
    json.dump(out, open(os.path.join(A.HERE, "own_checks.json"), "w"), indent=1)
    print(json.dumps(out))


main()
