"""On real bars: what the random trades of each judge make BEFORE costs (an honest one makes about $0), and p after costs, for R1 to R10. python -X utf8 fair_real.py -> fair_real.json"""
import json, os
import numpy as np
import core as K, ten as X, fair as F
m = X.M("NQ"); W = tuple(np.ascontiguousarray(np.asarray(getattr(F.B, n), float)) for n in "OHLC"); Z = (0., 0., 0.); C = (1.95, .5, .25); A = K.mask(F.B, "2021-10-01", "2025-12-31"); out = {}
for id_, nm, fn, _ in X.IDEAS:
    T = X.trades(m, fn); k, j, d = (np.array([t[a] for t in T], np.int64) for a in "kjd"); q = np.array([t["risk"] for t in T]); r = out[id_] = dict(name=nm, trades=len(T), days_traded_pct=round(100 * len(T) / F.ND))
    o = A[k]; v = np.array([F.pts(*W[:3], a, b, s, x, *C) for a, b, s, x in zip(k, j, d, q)]); g = np.array([F.pts(*W[:3], a, b, s, x, *Z) for a, b, s, x in zip(k, j, d, q)]); u = np.array([F.pts(*W[:3], a, b, -s, x, *Z) for a, b, s, x in zip(k, j, d, q)]); r["rule_makes"] = round(2 * float(g.mean()), 2); r["M"] = dict(random_makes=round(float((g + u).mean()), 2), p=round(K.norm_sf(((g - u) / 2)[o].sum() / (((g - u) / 2)[o] ** 2).sum() ** .5), 3))
    for i, jn in enumerate(F.JUDGES[1:], 1): a = F.draws(*W[:3], k, j, d, q, i, 300, 7, *Z); b = F.draws(*W[:3], k[o], j[o], d[o], q[o], i, 400, 8, *C); r[jn] = dict(random_makes=round(2 * float(a.mean()) / len(k), 2), p=round(float((1 + (b >= v[o].sum()).sum()) / 401), 3))
    print(id_, nm, r["days_traded_pct"], "% of days, rule", r["rule_makes"], {x: (r[x]["random_makes"], r[x]["p"]) for x in F.JUDGES}, flush=True)
json.dump(out, open(os.path.join(K.HERE, "fair_real.json"), "w"), indent=1)
