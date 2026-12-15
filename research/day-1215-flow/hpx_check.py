"""POST-HOC check of the pre-registered twin HPX (first-hour direction, scale-out, runner to 15:55) on NQ1! 5m 2021-10..2026-12:
eval speed, max DD, $/month per period, and the SAME events with the old fixed 2R (reference). Labelled post-hoc: HPX itself
was frozen in engine/of_flow.py before any run; nothing here changes a rule."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np, pandas as pd
from engine import of_flow as F, of_candidates as C
import importlib.util
sp = importlib.util.spec_from_file_location("r", os.path.join(ROOT, "research", "day-1215-flow", "run.py")); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
x = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
B = pd.DataFrame({"t": x.time.astype(np.int64), "o": x.open, "h": x.high, "l": x.low, "c": x.close, "vol": x.volume, "buy": 0.0, "sell": 0.0, "b20": 0.0})
et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
B["delta"] = 0.0
S = [s for s in F.sessions(B, {}, poc_from_bars=True) if float(np.median(s["vol"])) >= F.MIN_MED_VOL]
so, r2 = [], []
for s in S:
    for e in F.ev_hc(s):
        t = F.so_trade(s, e["e"], e["d"], e["stop"], 200.0, "HPX", None)
        if t: so.append(t)
        t2 = C.trade(s, e["e"], e["d"], e["stop"], 200.0, "HP2R")
        if t2: t2["stress"] = t2["usd"] - F.SLIP; r2.append(t2)
periods = [("2021-25", "2021-01-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("2026H2", "2026-07-01", "2026-12-31"), ("all", "2021-01-01", "2026-12-31")]
out = {}
for nm, tr in (("HPX_scaleout", so), ("HP_fixed2R", r2)):
    out[nm] = {}
    for p, lo, hi in periods:
        ds = [s["date"] for s in S if lo <= s["date"] <= hi]
        tt = [t for t in tr if lo <= t["date"] <= hi]
        row = R.table(tt, len(ds))
        row["risk_pts_median"] = round(float(np.median([t["risk_pts"] for t in tt])), 1) if tt else None
        for k, (st, tg, ml, mx) in {"b25": (25000, 1500, 1000, 20), "b50": (50000, 3000, 2000, 40)}.items():
            row[k] = R.HR.eval_speed(tt, ds, st, tg, ml, mx, False)
        out[nm][p] = row
json.dump(out, open(os.path.join(ROOT, "research", "day-1215-flow", "hpx_check.json"), "w"), indent=1)
for nm, v in out.items():
    for p, r in v.items():
        print(nm, p, r["n"], r["tpw"], r["win"], r["pf"], r["net"], r["per_month"], r["max_dd"], r["net_stress"], r["mean_R"], r["risk_pts_median"], "b25", r["b25"]["pass_pct"], r["b25"]["fail_pct"], r["b25"]["median_sessions_to_pass"], "b50", r["b50"]["pass_pct"], r["b50"]["fail_pct"], r["b50"]["median_sessions_to_pass"])
