"""m-futures self-checks. usage: python check.py <raw dir> <minute dir>"""
import os, sys
import numpy as np, pandas as pd, pyarrow.parquet as pq
from scipy import stats
from scan import cl, segs, zday, roll, IDX
raw, mi = sys.argv[1:3]
# 1. independent rebuild (plain pandas, no shared code) of RB and IF day-session minutes
for k, mult, tk in (("RB", 10, 1), ("IF", 300, .2)):
    t = pq.read_table(f"{raw}/{k}.parquet").to_pandas(); t = t[(t.time >= "2025-06-02") & (t.time < "2025-06-07") & (t.a1_p > t.b1_p) & (t.b1_p > 0)]
    t = t[(t.time.dt.hour >= 13) & (t.time.dt.hour < 15)]; day = t.time.dt.date
    dv = t.groupby(day).volume.diff().fillna(0); dm = t.groupby(day).money.diff().fillna(0); b, a = t.groupby(day).b1_p.shift(), t.groupby(day).a1_p.shift()
    sh = (((dm / dv.where(dv > 0) / mult) - b) / (a - b)).clip(0, 1); d = (dv * (2 * sh - 1)).fillna(0); m = t.time.dt.floor("min")
    y = pd.DataFrame(dict(vol=dv.groupby(m).sum(), d=d.groupby(m).sum(), imb=((t.b1_v - t.a1_v) / (t.b1_v + t.a1_v)).groupby(m).mean(), mid=((t.a1_p + t.b1_p) / 2).groupby(m).last()))
    z = np.load(f"{mi}/{k}.npz"); G = z["G"]; dt = pd.to_datetime(z["dates"])[G[:, 0]]; q = (G[:, 1] == 2) & (dt >= "2025-06-02") & (dt < "2025-06-07")
    st = 810 if k == "RB" else 780; idx = dt[q] + pd.to_timedelta(G[q, 2] + st, unit="min")
    x = pd.DataFrame(dict(vol=z["x_vol"][q], d=z["x_d"][q], imb=z["x_imb1"][q], mid=(z["x_la"][q] + z["x_lb"][q]) / 2), index=idx).join(y, rsuffix="2", how="inner")
    x = x[(x.index.hour * 60 + x.index.minute) < 899]              # last minute also takes the closing tick
    print("rebuild", k, "minutes", len(x), {c: round(float((x[c] - x[c + "2"]).abs().max()), 6) for c in ("vol", "d", "imb", "mid")})
# 2. random sides (no edge must be found) and a planted 0.3 bp edge (must be found), on the BOOK 5-min events of the 35 commodities
rng = np.random.default_rng(1); P = []; 
for f in sorted(os.listdir(mi)):
    k = f[:-4]
    if k in IDX: continue
    z = np.load(f"{mi}/{f}"); G = z["G"]; sg = segs(G); day = G[:, 0]; zb = zday(z["x_imb1"].copy(), day); i = np.arange(len(G) - 5)
    i = i[(sg[i] == sg[i + 5]) & z["has"][i + 1] & z["has"][i + 5] & (np.abs(np.nan_to_num(zb[i])) >= 2)]
    fm, lm = (z["x_fb"] + z["x_fa"]) / 2, (z["x_lb"] + z["x_la"]) / 2; r = (lm[i + 5] - fm[i + 1]) / fm[i + 1] * 1e4
    P.append(pd.DataFrame(dict(r=r, s=np.sign(zb[i]), day=np.array(z["dates"])[day[i]])))
P = pd.concat(P); di = P.day.rank(method="dense").astype(int).to_numpy() - 1; r = P.r.to_numpy()
print("independent BOOK 5m:", [round(float(v), 4) for v in cl(r * P.s.to_numpy(), di)[:2]], "(must equal scan.csv)")
sig = [cl(r * rng.choice([-1, 1], len(r)), di)[2] for _ in range(200)]; print("random sides: share with p<0.05 =", np.mean(np.array(sig) < .05), "(should be near 0.05)")
s = rng.choice([-1, 1], len(r)); print("planted 0.3 bp:", [round(float(v), 3) for v in cl(r * s + .3, di)[:2]])
