"""Risk plans on the same LIT trades (PREREG_RISK.md). python -X utf8 risk.py FILE.parquet   Totals only."""
import json, os, sys
import numpy as np
from numba import njit
import taught as T


@njit(cache=False)
def walk(h, l, o, c, mod, sess, i0, side, ent, stop, tgt, plan, limit):
    """R made by each trade before costs, and the tick cost in ticks (weighted by part). plan 5 = entry stop at 1R, 6 = parts, 7 = all at 2R, 0 = all at target"""
    m = len(i0); G = np.zeros(m); K = np.zeros(m); n = len(h)
    for a in range(m):
        s = side[a]; e = ent[a]; st = stop[a]; r = (e - st) * s; lv = np.array([tgt[a], 0., 0.]); w = np.array([1., 0., 0.])
        if plan == 7: lv[0] = e + s * 2 * r
        if plan == 6: lv[0] = e + s * r; lv[1] = e + s * 2 * r; lv[2] = tgt[a]; w[0] = .5; w[1] = .3; w[2] = .2
        i = i0[a]; left = 1.; first = True; one = e + s * r
        while True:
            if i >= n or sess[i] != sess[i0[a]]: G[a] += left * (c[i - 1] - e) * s; K[a] += left; break
            if (s == 1 and l[i] <= st) or (s == -1 and h[i] >= st):
                x = st if (first and limit) else (min(st, o[i]) if s == 1 else max(st, o[i])); G[a] += left * (x - e) * s; K[a] += 2 * left; break
            if not (first and limit):
                for y in range(3):
                    if w[y] > 0 and ((s == 1 and h[i] >= lv[y] + .25) or (s == -1 and l[i] <= lv[y] - .25)): G[a] += w[y] * (lv[y] - e) * s; left -= w[y]; w[y] = 0
                if left < 1e-9: break
                if plan in (5, 6) and ((s == 1 and h[i] >= one + .25) or (s == -1 and l[i] <= one - .25)): st = e
            if mod[i] >= 954 and mod[i] < 1080: G[a] += left * (c[i] - e) * s; K[a] += left; break
            i += 1; first = False
    return G, K


if __name__ == "__main__":
    M = T.market(sys.argv[1]); old = json.load(open(os.path.join(T.HERE, "results.json"))); out = {}
    days = M["days"]; days = days[(days >= np.datetime64(T.SPANS[0][1])) & (days <= np.datetime64(T.SPANS[-1][2]))]
    key = lambda x: set(zip(x.i, x.side)); clear = key(T.trades(M, (0, 1, 0, 0))), key(T.trades(M, (1, 1, 0, 0)))
    for v in list(T.VERS)[:3]:
        cfg = T.VERS[v]; x = T.trades(M, cfg); x = x[x.day.isin(days)].reset_index(drop=True); s = M["scale"][x.i]; mk = cfg[0]
        tr = np.array([(i, d) in clear[mk] for i, d in zip(x.i, x.side)]); up = M["bias"][x.i - 1] == x.side; grade = tr.astype(int) + up.to_numpy().astype(int)
        for p in range(8):
            G, K = walk(M["h"], M["l"], M["o"], M["c"], M["mod"], M["sess"], x.i.to_numpy(np.int64), x.side.to_numpy(np.int64), x.ent.to_numpy(), x.stop.to_numpy(), x.tgt.to_numpy(), p if p >= 5 else 0, not mk)
            one = (G / s - ((4 if mk else 0) + K) * T.TK) * 2 - 1.90; risk = x.risk.to_numpy() * 2; q = lambda d: np.clip(np.floor(d / risk), 1, 40)
            if p == 1: usd = one
            elif p in (2, 3):
                bal = 25000.; usd = np.zeros(len(x))
                for a in range(len(x)): usd[a] = one[a] * min(40, max(1, np.floor(bal * (.01 if p == 2 else .005) / risk[a]))); bal += usd[a]
            elif p == 4: usd = one * q(np.array([125., 250., 500.])[grade])
            else: usd = one * q(250.)
            y = x.assign(usd=usd); d = y.groupby("day").usd.sum().reindex(days, fill_value=0.).to_numpy(); J = {}
            for n, a, z in T.SPANS: w = (days >= np.datetime64(a)) & (days <= np.datetime64(z)); J[n] = [round(float(d[w].mean() * 21)), round(float(d[w].sum()))]
            k = len(d) // 5; B = d[:k * 5].reshape(k, 5).mean(1); g = np.random.default_rng(1229); C = B - B.mean(); t = B.mean() / (B.std() / k ** .5); z = C[g.integers(0, k, (10000, k))]; J["luck"] = round(float((1 + (z.mean(1) / (z.std(1) / k ** .5) >= t).sum()) / 10001), 4)
            e = np.r_[0, np.cumsum(d)]; J["month"] = round(float(d.mean() * 21)); J["drop"] = round(float((np.maximum.accumulate(e) - e).max())); J["win"] = round(float((usd > 0).mean() * 100)); J["R_before_costs"] = round(float((G / (np.abs(x.ent - x.stop))).mean()), 3)
            if p == 0: J["repeats_first_reading"] = all(J[n][1] == old[v][n]["net"] for n, *_ in T.SPANS)
            ok = [J[n][1] > 0 for n, *_ in T.SPANS]; J["verdict"] = "PASS" if all(ok) and J["luck"] < .05 / 30 else "FAIL" if d.sum() <= 0 or sum(ok) <= 1 else "NOT PROVEN"; out[f"{v} | P{p}"] = J; print(v, f"P{p}", json.dumps(J), flush=True)
        for b in range(3): print(v, "confirmations", b, "trades", int((grade == b).sum()), "R before costs", round(float(x.R[grade == b].mean()), 3))
    json.dump(out, open(os.path.join(T.HERE, "risk.json"), "w"), indent=1)
