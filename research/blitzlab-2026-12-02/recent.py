"""BLITZ lab 2026-12-02: today's rule (engine/blitz.backtest) on the last ~90 sessions of data/NQ_1m.csv, the day filter for
Dec 1 / Dec 2 (known before the open), and the BLITZ trades since the stored refresh. Research only."""
import json, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from engine import blitz as BZ

df = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
df.columns = [c.strip().lower() for c in df.columns]
df = df[df["time"] >= df["time"].iloc[-1] - 140 * 86400][["time", "open", "high", "low", "close"]]
tr = BZ.backtest(df)
B = BZ.frame(df)
pr = BZ.prior_range(B)
# RTH ranges per day for the next-day filter
m = B["mod"]; rows = []
for di, d in enumerate(B["dates"]):
    idx = np.where((B["day"] == di) & (m >= BZ.RTH0) & (m < BZ.RTH1))[0]
    if len(idx) >= 5:
        rows.append((d, float(B["h"][idx].max() - B["l"][idx].min())))
rng = pd.DataFrame(rows, columns=["day", "rng"])
last = rng.iloc[-1]; mean14 = rng["rng"].iloc[-14:].mean()
out = {"data_to": str(B["dates"][-1]), "next_day_ratio": round(float(last["rng"] / mean14), 3), "last_rng": last["rng"], "mean14": round(mean14, 1),
       "filter_days": [[str(B["dates"][i]), None if np.isnan(pr[i]) else round(float(pr[i]), 3)] for i in range(len(pr))][-12:],
       "trades_since_nov": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in t.items() if k in ("day", "dir", "r", "exit_kind", "risk_pts")}
                            for t in tr if t["day"] >= "2026-11-16"]}
print(json.dumps(out, indent=1, default=float))
