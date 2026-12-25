"""Statistics from book.cpp for d-fills and d-nqbook.  python check_books.py <folder> nq|mnq"""
import sys, numpy as np
p = sys.argv[1]+"/"+sys.argv[2]; g = np.fromfile(p+".grid", "f4").reshape(-1, 8); s = np.fromfile(p+".stops", "f4").reshape(-1, 9)
h = 18+np.arange(len(g))/3600; B = [("Asia", 18, 26), ("London", 26, 32), ("08-09:30", 32, 33.5), ("09:30-10", 33.5, 34), ("10-12", 34, 36), ("12-16", 36, 40), ("16-17", 40, 41), ("US day", 33.5, 40)]
print("market order, ticks from the middle, 1 / 5 / 10 contracts; median and mean spread in ticks")
for n, a, b in B:
    m = (h >= a) & (h < b) & np.isfinite(g[:, 0]); c = np.nanmean((g[m, 2:5]+g[m, 5:8])/2, 0); sp = g[m, 1]-g[m, 0]
    print(f"  {n:9s}", np.round(c, 2), " spread", np.median(sp), round(float(sp.mean()), 2), " 2-3 ticks", round(float(((sp == 2) | (sp == 3)).mean()), 2))
rng = np.random.default_rng(5)
def line(n, x):
    if not len(x): return
    k = x[:, 6]; bl = (x[:, 4]//1800).astype(int); u, i = np.unique(bl, return_inverse=True); S = np.bincount(i, k); C = np.bincount(i); j = rng.integers(0, len(u), (2000, len(u))); q = S[j].sum(1)/C[j].sum(1)
    _, f = np.unique(np.round(x[:, 4]*1e6), return_index=True); top = np.sort(k)[::-1]
    print(f"  {n:26s} n {len(k)} triggers {len(f)} median {np.median(k):.1f} mean {k.mean():.2f} [{np.percentile(q,2.5):.1f} {np.percentile(q,97.5):.1f}] per trigger {k[f].mean():.2f} p99 {np.percentile(k,99):.0f} max {k.max():.0f} | 5, 10 contracts {x[:,7].mean():.2f} {x[:,8].mean():.2f} | top 1% of orders = {top[:max(1,len(k)//100)].sum()/k.sum():.0%} of the bill")
print("stop orders, ticks past the stop, 1 contract")
for d, nm in ((0, "at once"), (5, "5 ms"), (250, "250 ms")):
    x = s[np.abs(s[:, 5]-d) < .5]; print(nm); line("all", x); line("fixed distance", x[x[:, 0] > 1]); line("past 30-min high/low", x[x[:, 0] == 1])
    hh = 18+x[:, 4]/3600
    for n, a, b in (B[1], B[3]): line(n, x[(hh >= a) & (hh < b)])
