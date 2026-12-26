"""Would "fade the 3 to 10c buckets at 14:00" have worked before Kalshi? Futures only: every day since 2021, the same 25 / 100-point buckets (scaled to the index of that day), those the
model priced at 3 to 10c, how often the close really fell in them. No Kalshi price here.   python research/kalshi26/k-index/tail_history.py"""
import collections, json, math, os
import numpy as np
import model as M
out = {}
for sym, w0, ref in (("NQ", 100, 25000.), ("ES", 25, 7000.)):
    days, P, _ = M.grid(sym); w = w0 / ref
    for h in (1, 2, 3, 4):
        s, c = 192 - 12 * h, 192; X, _, mv = M.feats(sym, s, c); b, a, _ = M.fit(sym, s, c); sd = np.exp(.5 * (a + X[:, 1:] @ b)); r = collections.defaultdict(lambda: [0, 0, 0.0])
        for i, d in enumerate(days):
            if not np.isfinite(sd[i] + mv[i]): continue
            off = (i * 379 % 1000) / 1000 * w; e = np.arange(-40, 41) * w - off; F = M.cdf(sym, c - s, e / sd[i]); p = np.diff(F); k = int(np.searchsorted(e, mv[i], side="right")) - 1
            for j in np.flatnonzero((p >= .045) & (p <= .115)): y = d[:4]; r[y][0] += 1; r[y][1] += j == k; r[y][2] += p[j]          # a 3 to 10c bid is a 4.5 to 11.5c middle
        out[f"{sym} {h}h"] = {y: dict(buckets=v[0], hit=round(v[1] / v[0], 3), model=round(v[2] / v[0], 3)) for y, v in sorted(r.items())}; print(sym, h, "h", out[f"{sym} {h}h"])
json.dump(out, open(os.path.join(M.HERE, "tail_history.json"), "w"), indent=0)
