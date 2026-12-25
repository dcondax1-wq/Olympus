"""Aggressor side of the rebuilt day vs our own tick-made 5m bars (branch night-1215-ofdata). python flowcheck.py <2026-08.ofp> <outdir>"""
import io
sys_path = __import__("sys").path; sys_path.insert(0, "../../..")
from common import *
from engine.ofpack import unpack
r = unpack(open(sys.argv[1], "rb").read()); fs = r[1] if isinstance(r, tuple) else r
if not isinstance(fs, dict): fs = dict(fs)
import gzip
nm = [k for k in fs if "2026-08-24" in k and "bars5m" in k]; print(nm); b = fs[nm[0]]; b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
b = pd.read_csv(io.BytesIO(b)); print(list(b.columns)); print(len(b))
t = load(sys.argv[2], "trades", T); g5 = pd.DataFrame(dict(ts=t["t"] // S // 300 * 300, buy=np.where(t["side"] > 0, t["vol"], 0), sell=np.where(t["side"] < 0, t["vol"], 0))).groupby("ts").sum()
tc = next((c for c in b.columns if c in ("t", "ts", "time", "epoch")), b.columns[0]); v = b[tc]
b["ts"] = v if np.issubdtype(v.dtype, np.number) else pd.to_datetime(v, utc=True).astype("int64") // 10**9
m = g5.join(b.set_index("ts"), how="inner", rsuffix="_ours"); print("bars matched", len(m)); a = [c for c in m if c.startswith("buy") and c != "buy"][0]; z = [c for c in m if c.startswith("sell") and c != "sell"][0]
print("buy corr", np.corrcoef(m.buy, m[a])[0, 1], "ratio", m.buy.sum() / m[a].sum(), "| sell corr", np.corrcoef(m.sell, m[z])[0, 1], "ratio", m.sell.sum() / m[z].sum(), "| delta corr", np.corrcoef(m.buy - m.sell, m[a] - m[z])[0, 1])
