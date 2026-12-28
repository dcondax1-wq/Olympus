"""python look.py DIR  -> what is inside the one group that passed (economics, 80-99c). Added after the result, description only"""
import sys, io, contextlib, collections, numpy as np
with contextlib.redirect_stdout(io.StringIO()): import run
from run import G, S, cut, rng
R = [r for r in G[("economics", "80-99c")]]; print("trades", len(R), "days", len({r[2] for r in R}))
def day(rows):
    u, i = np.unique([r[2] for r in rows], return_inverse=True); g, n = np.array([r[4] for r in rows]), np.array([r[5] for r in rows]); a, b = np.bincount(i, g * n), np.bincount(i, n); j = rng.integers(0, len(u), (4000, len(u))); v = a[j].sum(1) / np.maximum(b[j].sum(1), 1e-9); return "%+.2fc (%+.1f to %+.1f) p %.4f, %d days, %d events" % (100 * a.sum() / b.sum(), 100 * np.percentile(v, 5), 100 * np.percentile(v, 95), (v <= 0).mean(), len(u), len({r[1] for r in rows}))
print("whole days redrawn: first", day([r for r in R if r[2] < cut]), "| second", day([r for r in R if r[2] >= cut]), "| both", day(R)); C = collections.defaultdict(list); [C[r[6]].append(r) for r in R]
for s, x in sorted(C.items(), key=lambda t: -len(t[1]))[:14]: n = sum(r[5] for r in x); print(f"  {s:20} {(S.get(s) or ['','',''])[2][:44]:44} trades {len(x):4} events {len({r[1] for r in x}):3} {100*sum(r[4]*r[5] for r in x)/n:+6.2f}c, avg price {sum(r[3]*r[5] for r in x)/n:.2f}, half 1 {sum(r[2]<cut for r in x)}")
for lo, hi in ((.8, .9), (.9, .96), (.96, .995)): print(f"  price {lo}-{hi}", *[day([r for r in R if lo <= r[3] < hi and (r[2] < cut) == h]) for h in (True, False)], sep=" | ")
