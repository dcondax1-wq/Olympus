"""Calibration search over a small, fixed family of gates on the SIMULATED strategies only (never the real leaderboard).
Criterion (GATE_PREREG.md): worst false-pass over the six no-edge cells (random-entry and true PF 1.00, at 1 / 3 / 10 a week)
<= 0.78% per strategy (= at most 1 expected false survivor in a 128-strategy wave; stricter than the 5% asked), then the best
mean power over the realistic edges (true PF 1.20 and 1.30 at 1 and 3 a week)."""
import itertools, json, os
import numpy as np, pandas as pd
from gates import load
d = load()
P = ["P1", "P2", "P3", "P4"]
OPT = {
 "periods": {"strict (net>0, PF>=1.15 each)": np.logical_and.reduce([(d[f"{p}_net"] > 0) & (d[f"{p}_pf"] >= 1.15) for p in P]),
             "net>0 each": np.logical_and.reduce([d[f"{p}_net"] > 0 for p in P]),
             "net>0 each + PF 21-25>=1.15 + PF 2026>=1.10": np.logical_and.reduce([d[f"{p}_net"] > 0 for p in P]) & (d.P1_pf >= 1.15) & (d.Y26_pf >= 1.10),
             "net>0 21-25, 26H1, Jul-Oct + net>0 all 2026": np.logical_and.reduce([d[f"{p}_net"] > 0 for p in P[:3]]) & (d.Y26_net > 0),
             "net>0 21-25 + net>0 all 2026 + PF 21-25>=1.10": (d.P1_net > 0) & (d.Y26_net > 0) & (d.P1_pf >= 1.10),
             "PF 21-25>=1.15 + PF 2026>=1.10 (net 2026>0)": (d.P1_pf >= 1.15) & (d.Y26_pf >= 1.10) & (d.Y26_net > 0)},
 "placebo": {"none": np.ones(len(d), bool), "side<=0.05 and time<=0.05 (raw)": (d.p_side <= 0.05) & (d.p_time <= 0.05),
             "side<=0.10 and time<=0.10 (raw)": (d.p_side <= 0.10) & (d.p_time <= 0.10),
             "side<=0.05 or time<=0.05 (raw)": (d.p_side <= 0.05) | (d.p_time <= 0.05)},
 "dsr": {"none": np.ones(len(d), bool), "DSR n=1 >=0.95": d.dsr1 >= 0.95, "DSR n=11 >=0.95": d.dsr11 >= 0.95,
         "DSR n=128 >=0.95": d.dsr128 >= 0.95, "DSR n=1405 >=0.95": d.dsr1405 >= 0.95},
 "es": {"none": np.ones(len(d), bool), "ES net>0 all ES data": d.es_net_all > 0, "ES net>0 2021-25 part": d.es_net_2125 > 0},
 "neighbours": {"both net>0 2021-25": (d["nb1.2_2125"] > 0) & (d["nb1.8_2125"] > 0)},
 "month": {"none": np.ones(len(d), bool), "best month <=40%": (d.month_share <= 0.40).fillna(False).to_numpy()},
}
NULL = [("random", t) for t in (1, 3, 10)] + [("PF1.00", t) for t in (1, 3, 10)]
REAL = [(c, t) for c in ("PF1.20", "PF1.30") for t in (1, 3)]
key = list(zip(d.cell, d.tpw))
groups = {g: np.array([k == g for k in key]) for g in set(key)}
rows = []
for combo in itertools.product(*[list(v.items()) for v in OPT.values()]):
    ok = np.logical_and.reduce([np.asarray(v, bool) for _, v in combo])
    fp = max(ok[groups[g]].mean() for g in NULL)
    pw = np.mean([ok[groups[g]].mean() for g in REAL])
    rows.append({**{k: n for k, (n, _) in zip(OPT, combo)}, "false_pass_worst": round(100 * fp, 2), "power_real": round(100 * pw, 1)})
R = pd.DataFrame(rows)
R.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "search.csv"), index=False)
ok = R[R.false_pass_worst <= 0.78].sort_values("power_real", ascending=False)
pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 60)
print(len(R), "gates;", len(ok), "within the false-pass cap")
print(ok.head(12).to_string())
