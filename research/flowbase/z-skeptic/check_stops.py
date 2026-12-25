"""Is the 'triggered stop' reading of d-nqbook robust? Own code, from conv.py output.  python check_stops.py nq.bin start_ns
A trade order whose id was never added to the book before it traded; age = how many newer ids were already seen in the book."""
import sys, numpy as np
T = np.dtype([("ts", "<u8"), ("id", "<u8"), ("px", "<i4"), ("sz", "<i4"), ("a", "u1"), ("s", "u1"), ("f", "u1"), ("z", "u1", (5,))])
d = np.fromfile(sys.argv[1], T); T0 = int(sys.argv[2]); O = T0+int(15.5*3600e9); E = O+int(6.5*3600e9)
add = (d["a"] == ord("A")) | (d["a"] == ord("M")); new = (d["a"] == ord("A")) & ((d["f"] & 32) == 0)
mx = np.maximum.accumulate(np.where(new, d["id"], 0)); ii = np.flatnonzero(add); u, f = np.unique(d["id"][ii], return_index=True); first = ii[f]
t = np.flatnonzero((d["a"] == ord("T")) & (d["px"] > 0) & (d["ts"] >= T0)); x = d[t]
k = np.searchsorted(u, x["id"]).clip(0, len(u)-1); seen = (u[k] == x["id"]) & (first[k] < t); age = mx[t].astype(np.int64)-x["id"].astype(np.int64)
sec = ((x["ts"]-T0)//1000000000).astype(int); n = sec.max()+1; hi = np.full(n, -1); lo = np.full(n, 1 << 30); np.maximum.at(hi, sec, x["px"]); np.minimum.at(lo, sec, x["px"])
def prior(w):
    from numpy.lib.stride_tricks import sliding_window_view as v
    H = np.concatenate([np.full(w, -1), hi]); L = np.concatenate([np.full(w, 1 << 30), lo]); return v(H, w)[:n].max(1), v(L, w)[:n].min(1)
us = (x["ts"] >= O) & (x["ts"] < E) & (x["id"] > 0); side = np.where(x["s"] == ord("B"), 1, -1); vol = x["sz"].astype(float)
h1, l1 = prior(60); h15, l15 = prior(900); beyond = lambda h, l: np.where(side > 0, x["px"] > h[sec], x["px"] < l[sec])
b1, b15 = beyond(h1, l1), beyond(h15, l15)
_, o = np.unique(np.where(us, x["id"], 0), return_index=True); one = np.zeros(len(x), bool); one[o] = True; one &= us
print("US day trade orders", one.sum(), "volume", vol[us].sum(), "| was in the book before it traded: share of orders", round(seen[one].mean(), 4))
print("age of never-seen orders, ids: percentiles 50 90 95 99", np.percentile(age[one & ~seen], [50, 90, 95, 99]).round())
print("id cutoff | orders | share of volume | at a new 1-min extreme: these / all others | share of volume beyond 15-min extreme")
for c in (30, 100, 300, 1000, 3000, 10000, 100000, 1000000):
    s = ~seen & (age > c); q = us & b15
    print(f"{c:8d} {int((one&s).sum()):7d} {vol[us&s].sum()/vol[us].sum():7.1%} {b1[one&s].mean():7.1%} / {b1[one&~s].mean():.1%} {vol[q&s].sum()/vol[q].sum():7.1%}")
for a, b in ((0, 1), (1, 10), (10, 30), (30, 100), (100, 300), (300, 1000), (1000, 3000), (3000, 10000), (10000, 100000), (1e5, 1e12)):
    s = one & ~seen & (age >= a) & (age < b)
    if s.any(): print(f"  age {a:>7.0f} to {b:<8.0f} orders {s.sum():7d} at new 1-min extreme {b1[s].mean():.1%} with last second's direction n/a, 1 contract {np.mean(x['sz'][s]==1):.0%}")
s = one & seen; print("  orders that were in the book and then crossed:", int(s.sum()), f"at new 1-min extreme {b1[s].mean():.1%}")
