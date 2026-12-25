"""Who moves first, ES or MNQ? A second, different measure (not the lane's).  python check_lead.py <folder with es.mid mnq.mid>
Take 100 ms windows where both moved clearly the same way (ES 1.5+ ticks, MNQ 5+ ticks). First = whose mid passes half of its own window move first.
Control: a fake ES made from MNQ rounded to ES's coarse tick, which can only be late."""
import sys, numpy as np
W = np.dtype([("t", "<i8"), ("b", "<i4"), ("a", "<i4")]); d = sys.argv[1]; T0 = 1794234600*10**9; T1 = T0+int(6.5*3600e9)
def ser(f):
    x = np.fromfile(d+"/"+f, W); x = x[(x["t"] >= T0-10**9) & (x["t"] < T1+10**9)]; k = np.r_[x["t"][1:] != x["t"][:-1], True]; x = x[k]; return x["t"], (x["b"]+x["a"])/2.
E, M = ser("es.mid"), ser("mnq.mid"); r = M[1]/3.7; o = np.empty(len(r)); c = np.round(r[0])
for i, v in enumerate(r.tolist()):
    if abs(v-c) >= .75: c = round(v*2)/2
    o[i] = c
F = (M[0], o)
def who(X, Y, tx, ty, w=10**8):
    g = np.arange(T0, T1, w); a = lambda S, t: S[1][np.searchsorted(S[0], t, side="right")-1]; dx, dy = a(X, g+w)-a(X, g), a(Y, g+w)-a(Y, g)
    hit = np.flatnonzero((np.abs(dx) >= tx) & (np.abs(dy) >= ty) & (np.sign(dx) == np.sign(dy))); L = []
    for j in hit:
        def half(S, dl):
            i0 = np.searchsorted(S[0], g[j], side="right"); i1 = np.searchsorted(S[0], g[j]+w, side="right"); s = np.sign(dl); p = s*(S[1][i0:i1]-S[1][i0-1]); return S[0][i0:i1][np.argmax(p >= abs(dl)/2)]
        L.append(half(Y, dy[j])-half(X, dx[j]))
    L = np.array(L)/1000.; b = (hit*w//(300*10**9)).astype(int); rng = np.random.default_rng(1)
    first = np.where(L > 0, 1., np.where(L < 0, 0., .5)); u, i = np.unique(b, return_inverse=True); S = np.bincount(i, first); C = np.bincount(i); q = rng.integers(0, len(u), (2000, len(u))); z = S[q].sum(1)/C[q].sum(1)
    big = np.abs(L) >= 1000
    print(f"  windows {len(L)}  first market first {first.mean():.1%} [{np.percentile(z,2.5):.1%} {np.percentile(z,97.5):.1%}] | same stamp {np.mean(L==0):.0%} | median gap {np.median(L):+.0f} us, middle half {np.percentile(L,25):+.0f} to {np.percentile(L,75):+.0f} us | within 1 ms {np.mean(np.abs(L)<=1000):.0%} | when 1 ms+ apart: {np.mean(L[big]>0):.0%} of {big.sum()}")
print("ES against MNQ"); who(E, M, 1.5, 5); who(E, M, 3, 10)
print("control: fake ES made from MNQ (truth: never first)"); who(F, M, 1.5, 5)
