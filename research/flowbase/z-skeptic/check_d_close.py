"""Own rebuild of d-close's NQ rules N1-N6 (1 MNQ, $2.90 a round trip).  python -X utf8 check_d_close.py"""
import os, numpy as np, pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); d = pd.read_csv(R+"/data/NQ_5m.csv").drop_duplicates("time")
t = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York"); d["day"] = t.dt.strftime("%Y-%m-%d"); d["hm"] = t.dt.hour*100+t.dt.minute
O, C = (d.pivot(index="day", columns="hm", values=k) for k in ("open", "close")); full = d[(d.hm >= 930) & (d.hm < 1600)].groupby("day").size(); k = O.index.isin(full[full == 78].index); O, C = O[k], C[k]
top = lambda m: (m.abs() > m.abs().rolling(60).quantile(2/3).shift(1)); a = (C[1550]-O[1550])/O[1550]; b = (O[1600]-O[1550])/O[1550]; p = np.sign(C[925]-O[925])
T = {"N1": (np.sign(a), O[1600]-O[1555]), "N2": (np.sign(a).where(top(a), 0), O[1600]-O[1555]), "N3": (-np.sign(b), O[1610]-O[1600]), "N4": (-np.sign(b).where(top(b), 0), O[1610]-O[1600]), "N5": (p, O[935]-O[930]), "N6": (p, O[945]-O[930])}
E = [("2021-25", "2021", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("Jul-Oct16", "2026-07-01", "2026-10-16"), ("fresh", "2026-10-17", "2027")]
for n, (s, m) in T.items():
    u = (s*m*2-2.9).where(s != 0).dropna(); print(n, " | ".join(f"{e} n {len(x)} ${x.sum():+.0f} ({x.mean():+.2f} a trade, t {x.mean()/x.std()*len(x)**.5:.1f})" for e, i, j in E if len(x := u[(u.index >= i) & (u.index <= j)])), f"| worst ${u.min():.0f}")
