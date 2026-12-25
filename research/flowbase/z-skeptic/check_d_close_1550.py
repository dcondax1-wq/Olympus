"""Does NQ jump at 15:50 (closing imbalance published) and does it carry on a minute later? NQ 1-minute bars.  python -X utf8 check_d_close_1550.py"""
import os, numpy as np, pandas as pd
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")); d = pd.read_csv(R+"/data/NQ_1m.csv").drop_duplicates("time")
t = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York"); d["day"] = t.dt.strftime("%Y-%m-%d"); d["hm"] = t.dt.hour*100+t.dt.minute; d = d[d.hm.between(1500, 1600)]
O, C, V = (d.pivot(index="day", columns="hm", values=k) for k in ("open", "close", "volume")); k = O[[1549, 1550, 1551, 1555, 1559, 1600]].notna().all(axis=1); O, C, V = O[k], C[k], V[k]
bp = lambda a, b: (b/a-1)*1e4; m = {h: bp(O[h], C[h]) for h in (1530, 1535, 1540, 1545, 1548, 1549, 1550, 1551, 1555)}
print(len(O), "days", O.index[0], O.index[-1]); [print(h, f"size of the minute's move {x.abs().mean():.2f} bp, median {x.abs().median():.2f}, volume x {(V[h]/V[1549]).median():.1f}") for h, x in m.items()]
s = np.sign(m[1550])
for n, e in (("15:55", 1555), ("16:00", 1600)): g = (s*bp(O[1551], O[e])).dropna(); u = (s*(O[e]-O[1551])*2-2.9)[s != 0]; print(f"go with the 15:50 minute, 15:51 to {n}: {g.mean():+.2f} bp t {g.mean()/g.std()*len(g)**.5:.1f}, sd {g.std():.1f}; ${u.mean():+.2f} a micro after costs, n {len(u)}")
