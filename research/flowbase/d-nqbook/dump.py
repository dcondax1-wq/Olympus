"""Parquet -> flat binary of one contract, in a temp folder (never in the repo). Row = 40 bytes, little endian:
ts_event u64, ts_recv u64, order_id u64, price in ticks i32, size u32, action u8, side u8, flags u8, pad u8, row group u32.
python -I dump.py <file.parquet> <out.bin> [symbol] [max row groups]"""
import sys
import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq

DT = np.dtype([("te", "<u8"), ("tr", "<u8"), ("oid", "<u8"), ("px", "<i4"), ("sz", "<u4"),
               ("a", "u1"), ("s", "u1"), ("fl", "u1"), ("pad", "u1"), ("rg", "<u4")])
src, out = sys.argv[1], sys.argv[2]
sym = sys.argv[3] if len(sys.argv) > 3 else "NQU6"
f = pq.ParquetFile(src)
ng = min(f.metadata.num_row_groups, int(sys.argv[4])) if len(sys.argv) > 4 else f.metadata.num_row_groups
n = 0
with open(out, "wb") as fh:
    for g in range(ng):
        t = f.read_row_group(g, columns=["ts_event", "ts_recv", "action", "side", "price", "size", "order_id", "flags", "symbol"])
        t = t.filter(pc.equal(t["symbol"], sym))
        r = np.zeros(t.num_rows, DT)
        r["te"] = t["ts_event"].to_numpy(); r["tr"] = t["ts_recv"].to_numpy(); r["oid"] = t["order_id"].to_numpy()
        p = t["price"].to_numpy()
        none = p == np.iinfo(np.int64).max
        assert (p[~none] % 250000000 == 0).all(), "price off the quarter-point grid"
        r["px"] = np.where(none, 0, p // 250000000)
        r["sz"] = t["size"].to_numpy(); r["fl"] = t["flags"].to_numpy(); r["rg"] = g
        for k, c in (("a", "action"), ("s", "side")):
            r[k] = np.array(t[c].to_pylist(), dtype="S1").view("u1")
        fh.write(r.tobytes()); n += len(r)
print(sym, n, "rows")
