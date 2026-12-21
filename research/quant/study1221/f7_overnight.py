"""Addendum B (post-hoc): F7 VIX1D/VIX overnight long. Paper lead only. -> f7.json, f7.md"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

from common import HERE, H, PERIODS, daily
from strategies import atr14, evals

N_VARIANTS = 8


def main():
    d = daily()
    atr = atr14()
    q = d["vix1d_vix"].rolling(250, min_periods=60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)
    b = H.load_bars("NQ", "5m")
    eth = b[b["mod"] >= 18 * 60]
    first = eth.groupby("day")["t"].min()                      # the 18:00 bar that opens trading day D
    opens = b[b["mod"] == 570].groupby("day")["t"].min()       # 09:30 bar of day D
    rows = []
    for day, v in q.items():
        a = atr.get(day, np.nan)
        if not (np.isfinite(v) and v >= 2 / 3 and np.isfinite(a)) or day not in first.index or day not in opens.index:
            continue
        rows.append({"time": int(first[day]), "side": 1, "stop_pts": 0.5 * a, "exit_time": int(opens[day])})
    sig = pd.DataFrame(rows)
    v = H.verdict(sig, "NQ", n_variants=N_VARIANTS, n_placebo=200, title="F7 VIX1D/VIX overnight long (post-hoc)")
    tr = v["trades"]
    tr.to_csv(os.path.join(HERE, "trades_F7.csv"), index=False)
    st = v["stats"]
    ev = evals(tr)
    res = {"name": "F7 VIX1D/VIX overnight long (post-hoc)", "stats": st.reset_index().to_dict("records"), "by_year": st.attrs["by_year"],
           "survivor_periods": st.attrs["survivor_periods"], "placebo_dir": v["placebo_dir"], "placebo_time": v["placebo_time"],
           "dsr": v["dsr"], "evals": ev, "status": "PAPER LEAD at most (post-hoc)"}
    json.dump(res, open(os.path.join(HERE, "f7.json"), "w"), indent=1, default=str)
    md = ["| period | trades | tr/wk | PF | net $ (1 MNQ) | $/mo | max DD $ | eval pass % / med days |", "|---|---|---|---|---|---|---|---|"]
    for s in res["stats"]:
        e = ev.get(s["period"], {})
        md.append(f"| {s['period']} | {s['trades']} | {s['tr_wk']} | {s['PF']} | {s['net$']:+,.0f} | {s['$/mo']:+,.0f} | {s['maxDD$']:,.0f} | "
                  + (f"{e.get('pass')}% / {e.get('med_days')}" if "pass" in e else "-") + " |")
    md.append(f"\nplacebo p direction {v['placebo_dir']['p']}, time {v['placebo_time']['p']}; DSR (N=8) {v['dsr'].get('dsr')}")
    open(os.path.join(HERE, "f7.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
