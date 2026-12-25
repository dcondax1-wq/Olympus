"""d-nqbook-33: does NQ come back after 20 points in a minute? Own look on our 1-minute bars (2025-12-29 on), US session.  python -X utf8 check_spike.py
A 1-minute bar is a coarser trigger than the lane's rolling 60 s. After the fact; a check, not a new rule."""
import os, sys, numpy as np, pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
d = pd.read_csv(R+"/data/NQ_1m.csv").drop_duplicates("time").sort_values("time"); t = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York")
d["m"] = t.dt.hour*60+t.dt.minute; d["day"] = t.dt.strftime("%Y-%m-%d"); d = d[(d.m >= 570) & (d.m < 960)].reset_index(drop=True)
d["mv"] = d.close-d.open; rng = np.random.default_rng(2)
rng60 = d.groupby("day").apply(lambda g: (g.high.max()-g.low.min()), include_groups=False); print("days", len(rng60), "median day range", rng60.median(), "| on 2026-08-24:", rng60.get("2026-08-24"))
for thr in (20, 30, 40):
    for h in (1, 5, 10):
        f = d.groupby("day").close.shift(-h)-d.groupby("day").open.shift(-1); last = -99; keep = []; pd_ = None
        for i in np.flatnonzero(d.mv.abs().to_numpy() >= thr):
            if d.day[i] != pd_: last = -99; pd_ = d.day[i]
            if d.m[i]-last > 5 and np.isfinite(f[i]): keep.append(i); last = d.m[i]
        g = d.loc[keep]; v = -np.sign(g.mv)*f[keep]; k = v.groupby(g.day).agg(["sum", "size"]).to_numpy(); j = rng.integers(0, len(k), (3000, len(k))); b = k[j, 0].sum(1)/k[j, 1].sum(1)
        q = v[g.day < "2026-07-01"].mean(), v[g.day >= "2026-07-01"].mean()
        print(f"{thr}+ points, fade held {h:2d} min: n {len(v)} back {v.mean():+.2f} pts [{np.percentile(b,2.5):+.2f} {np.percentile(b,97.5):+.2f}]  net ${v.mean()*2-2.9:+.2f}  Jan-Jun {q[0]:+.2f} Jul on {q[1]:+.2f}")
