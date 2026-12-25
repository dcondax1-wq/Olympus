"""Rebuilt prints vs our own 5m bars. python check.py <outdir>"""
from common import *
t = load(sys.argv[1], "trades", T); f = load(sys.argv[1], "fills", F)
b = pd.read_csv("../../../data/NQ_5m.csv"); print(list(b.columns))
c = b.columns[0]; b["ts"] = b[c] if np.issubdtype(b[c].dtype, np.number) else pd.to_datetime(b[c], utc=True).astype("int64") // 10**9
if b.ts.max() > 1e11: b["ts"] //= 1000
bk = t["t"] // S // 300 * 300
hi = np.maximum(t["p0"], t["p1"]) / 4; lo = np.minimum(t["p0"], t["p1"]) / 4
x = pd.DataFrame(dict(ts=bk, hi=hi, lo=lo, v=t["vol"], o=t["p0"] / 4, c=t["p1"] / 4)).groupby("ts").agg(h=("hi", "max"), l=("lo", "min"), v=("v", "sum"), o=("o", "first"), c=("c", "last"))
b.columns = [k.lower() for k in b.columns]
m = x.join(b.set_index("ts")[["open", "high", "low", "close"] + (["volume"] if "volume" in b else [])], how="inner")
print("bars", len(m)); d = (m.close - m.c)
print("close diff median", d.median(), "abs dev", (d - d.median()).abs().median())
for a, k in (("h", "high"), ("l", "low"), ("o", "open"), ("c", "close")): print(k, "same after shift", round(((m[k] - m[a] - d.median()).abs() < 1e-6).mean(), 4))
if "volume" in m: print("volume ratio ours/bars", m.v.sum() / m.volume.sum(), "corr", np.corrcoef(m.v, m.volume)[0, 1])
