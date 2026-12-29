"""After the first reading (not in the plan): the twins of 2021-25, on 4 made-up versions, and where the real 2026 result ranks. python -X utf8 research/litwhy29/extra.py"""
import run as W, json, os
from run import *
if __name__ == "__main__":
    X.market(True); W.REAL = lit.bars_1m(X.M); M = X.M; full = sorted(W.REAL.full); d26 = set(M.days[k][0] for k in full if M.days[k][0] >= "2026-01-01"); idx = {d: k for k, (d, _, _) in enumerate(M.days)}
    N, F, DD = donors(); R = M.h - M.l; r = np.maximum(R, .25); Q = np.c_[(M.o - M.l) / r, (M.c - M.l) / r, .15 * np.log(np.maximum(r, 2))]; _, NN = cKDTree(F).query(Q, k=60, workers=4); bad = DD[NN] == M.day_of[:, None]; o = np.argsort(bad, axis=1, kind="stable")
    W.N, W.NEAR, W.NOK = N, np.take_along_axis(NN, o, 1)[:, :25], np.minimum(25, np.maximum(1, (~bad).sum(1))); H = []; TW = []
    for seed in range(4):
        X.B1 = cut(seed); T = X.run(None); H += [(t["day"], X.usd(t), t["exit"], float(t["mfe"])) for t in T]; step = [t for i, t in enumerate(T) if i % 4 == seed]
        with get_context("fork").Pool(4) as p: TW += sum(p.map(twin, [(t, range(idx[t["day"]] + 1, min(len(M.days), idx[t["day"]] + 21))) for t in step], chunksize=8), [])
    O = {}
    for n, a, z in (("2021-25", "2021-01-01", "2025-12-31"), ("2026", "2026-01-01", "2026-12-31")): O[n] = dict(lit=steps(span(H, a, z)), twins=steps(span(TW, a, z))); print(n, "made-up minutes: LIT", O[n]["lit"], "\n   twins", O[n]["twins"])
    for y in ("2022", "2023", "2024", "2025"): print("  ", y, steps(span(H, y, y + "~")))
    json.dump(O, open(os.path.join(HERE, "extra.json"), "w"), indent=1, default=float)
    with get_context("fork").Pool(4) as p: V = p.map(one, range(100, 400), chunksize=15)
    syn = np.array([sum(q[1] for q in v if q[0] in d26) for v in V]); print("300 fresh versions of 2026: average", round(syn.mean()), "| real 6,305 beats", int((syn < 6305).sum()), "of 300 | highest", round(syn.max()))
    from math import comb
    print("Jul-Dec 2026: 10 targets of 24 that reached +1R, twins 19.6%: luck", round(sum(comb(24, k) * .196 ** k * .804 ** (24 - k) for k in range(10, 25)), 3), "| Jan-Jun 15 of 47 at 17.0%:", round(sum(comb(47, k) * .17 ** k * .83 ** (47 - k) for k in range(15, 48)), 3))
