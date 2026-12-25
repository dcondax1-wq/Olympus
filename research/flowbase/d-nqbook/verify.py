"""Second, independent replay (plain Python dictionary) against the C++ book at five clock times. python verify.py <nq.bin> <outdir>"""
from common import *
R = np.dtype([("te","<u8"),("tr","<u8"),("oid","<u8"),("px","<i4"),("sz","<u4"),("a","u1"),("s","u1"),("fl","u1"),("pad","u1"),("rg","<u4")])
d = np.fromfile(sys.argv[1], R); g = load(sys.argv[2], "grid", G); by = {int(x["t"]): x for x in g}
marks = [RTH0 - 6 * 3600 * S, RTH0 + 5 * S, RTH0 + 1800 * S, RTH0 + 9000 * S, RTH1 - 60 * S]; o = {}; k = 0; bad = 0
sub = d[: int(np.searchsorted(np.maximum.accumulate(d["te"].astype("i8")), marks[-1], "right")) + 5000]
for te, a, s, p, z, q_, fl in zip(sub["te"].tolist(), sub["a"].tolist(), sub["s"].tolist(), sub["px"].tolist(), sub["sz"].tolist(), sub["oid"].tolist(), sub["fl"].tolist()):
    while k < len(marks) and te > marks[k] and not fl & 32:
        b = max(v[1] for v in o.values() if v[0] == 66); c = min(v[1] for v in o.values() if v[0] == 65); x = by[marks[k]]
        mine = (b, c, sum(v[2] for v in o.values() if v[0] == 66 and v[1] == b), sum(v[2] for v in o.values() if v[0] == 65 and v[1] == c), sum(v[2] for v in o.values() if v[0] == 66 and v[1] > b - 40), sum(v[2] for v in o.values() if v[0] == 65 and v[1] < c + 40))
        same = mine == tuple(int(x[c_]) for c_ in ("bid", "ask", "bs", "as_", "d40b", "d40a")); bad += not same; print("mark", k, "same" if same else ("DIFFERENT", mine)); k += 1
    if k == len(marks): break
    if a == 82: o.clear()
    elif a in (65, 77): o[q_] = [s, p, z]
    elif a == 67:
        v = o.get(q_)
        if v: v[2] -= z; (v[2] <= 0) and o.pop(q_)
print("independent replay:", "OK" if not bad and k == len(marks) else "FAILED")
