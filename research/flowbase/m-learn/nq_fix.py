"""Same frozen test, six Friday 15:55 bars repaired from data/NQ_5m.csv (captain's note, after the look; sensitivity only). python nq_fix.py <scratch> -> nq_look_repaired.json"""
import sys, os, json, numpy as np, pandas as pd, transfer as T
S = sys.argv[1]; b = pd.read_pickle(S + "/nq.pkl"); q = pd.read_csv(os.path.join(T.HERE, "../../../data/NQ_5m.csv")).set_index("time")
for d in ("2026-07-24", "2026-08-21", "2026-09-18", "2026-10-02", "2026-10-23", "2026-11-20"):
    t = int(pd.Timestamp(d + " 15:55", tz="America/New_York").timestamp()); i = b.index[b.t == t][0]; x = b[(b.t >= t - 7200) & (b.t < t)]; off = float(np.median(q.close.reindex(x.t).to_numpy() - x.c.to_numpy()))
    old = tuple(b.loc[i, ["o", "h", "l", "c"]]); r = q.loc[t] - off; b.loc[i, ["h", "l", "c"]] = [max(r.high, b.loc[i, "o"]), min(r.low, b.loc[i, "o"]), r.close]; print(d, "offset", off, "was", old, "now", tuple(b.loc[i, ["o", "h", "l", "c"]]))
b.to_pickle(S + "/fix/nq.pkl"); T.run_nq(S + "/fix", out=T.HERE + "/nq_look_repaired.json")
