"""The one old rule that made money in every period and was marked down by the same-day same-side test (HQ continuation, lead 2, 2026-10): its stored trades at real fills on 1 MNQ,
and the honest mirror test on 5-minute bars (goal 1.5R, stop to entry + 1.25 after +1R, out 15:55). python -X utf8 hqlead.py -> hqlead.json"""
import json, os, math
import numpy as np
import core as K, ten as X
d = json.load(open(os.path.join(K.ROOT, "research/runs/hq_cont_peeked_2.json"))); c = {n: i for i, n in enumerate(d["trade_cols"])}; B = K.days("NQ"); ix = {x: k for k, x in enumerate(B.days)}


def go(k, j, s, q):                                                    # in at the open of column j; stop first when a bar holds both
    e = B.O[k, j]; st, tg, be = e - s * q, e + s * 1.5 * q, False
    for x in range(j, 77):
        lo, hi = (B.L[k, x], B.H[k, x]) if s == 1 else (-B.H[k, x], -B.L[k, x])
        if lo <= s * st: px = min(s * B.O[k, x], s * st) if x > j else s * st; return px - s * e - .5 - 1 - .95
        if hi > s * tg: return 1.5 * q - 1 - .95
        if not be and hi >= s * e + q: st, be = e + s * 1.25, True
    return s * (B.O[k, 77] - e) - .25 - 1 - .95


T, a, b, stored = [], [], [], []
for t in d["trades"]:
    k = ix.get(t[c["day"]])
    if k is None: continue
    j = np.flatnonzero(B.t[k] == t[c["entry_t"]]) if "entry_t" in c else []
    if not len(j): continue
    s, q = int(t[c["dir"]]), float(t[c["risk_pts"]]); T.append(dict(k=k)); stored.append(t[c["pnl"]] / t[c["qty"]] - 1.5 - .5 * (t[c["exit"]] == "STOP")); a.append(2 * go(k, int(j[0]), s, q)); b.append(2 * go(k, int(j[0]), -s, q))
a, b, stored = map(np.array, (a, b, stored)); o = K.mask(B, "2021-10-01", "2025-12-31")[[t["k"] for t in T]]; g = (a - b) / 2; out = {"stored_trades": len(d["trades"]), "matched": len(T)}
for nm, v in (("stored trades, real fills", stored), ("5-minute replay, real fills", a)):
    q = K.table(B, T, v); out[nm] = dict(n=q["all"]["n"], wk=q["all"]["wk"], net21=q["2021-25"]["net"], pf21=q["2021-25"]["pf"], mo21=q["2021-25"]["mo"], net26=q["2026"]["net"], pf26=q["2026"]["pf"], dd=q["all"]["dd"], t=q["2021-25"]["t"], without_10_best=round(float(np.sort(v)[:-10].sum()))); print(nm, out[nm])
out["mirror_p"] = round(K.norm_sf(g[o].sum() / math.sqrt((g[o] ** 2).sum())), 4); print("mirror p 2021-25", out["mirror_p"], len(T), "of", len(d["trades"])); json.dump(out, open(os.path.join(K.HERE, "hqlead.json"), "w"), indent=1, default=float)
