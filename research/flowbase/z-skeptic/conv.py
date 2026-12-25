"""raw order file -> small binary, own format, in a folder outside the repo.  python -I conv.py in.parquet SYMBOL out.bin"""
import sys, numpy as np, pyarrow.parquet as pq, pyarrow.compute as pc
T = np.dtype([("ts", "<u8"), ("id", "<u8"), ("px", "<i4"), ("sz", "<i4"), ("a", "u1"), ("s", "u1"), ("f", "u1"), ("z", "u1", (5,))]); n = 0
with open(sys.argv[3], "wb") as o:
    for b in pq.ParquetFile(sys.argv[1]).iter_batches(1 << 20, columns=["ts_event", "action", "side", "price", "size", "order_id", "flags", "symbol"]):
        b = b.filter(pc.equal(b["symbol"], sys.argv[2])); x = np.zeros(len(b), T); p = b["price"].to_numpy()
        x["ts"], x["id"], x["sz"], x["f"] = b["ts_event"], b["order_id"], b["size"].to_numpy(), b["flags"]; x["px"] = np.where(p == 2**63-1, 0, p//250000000)
        for c in ("action", "side"): x["a" if c == "action" else "s"] = np.frombuffer("".join(v[0] if v else "N" for v in b[c].to_pylist()).encode(), "u1")
        x.tofile(o); n += len(x)
print(sys.argv[2], n)
