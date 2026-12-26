"""s-search2 addendum D1: with or against each kind of level event, every plain rule averaged. python -X utf8 tools/wave26/search2_events.py. Paper research only."""
import json, os
import numpy as np
import search2_run as Q
G, R, E = Q.G, Q.R, Q.E; es = G.Market2("ES"); FE = es.firsts(); er = E.day_rows(es, E.UNSEEN[0][1], E.UNSEEN[-1][2]); ok = (G.counts(Q.F, Q.rows) >= 100).reshape(-1, 5, 12, 6); rng = np.random.default_rng(8); out = {}
spans = [("search", Q.mk, Q.F, Q.rows), ("check", Q.mk, Q.F, Q.un), ("es", es, FE, er)]; W = {n: R.sb_counts(len(r), 4000, 5, rng) / len(r) for n, _, _, r in spans}
for nm, evs in [(f"range {v}", [i * 5 + j for i in range(8)]) for j, v in enumerate(G.REV)] + [(f"price {v} a fair price", [40 + i * 3 + j for i in range(7)]) for j, v in enumerate(G.LEV)]:
    out[nm] = {}
    for n, M, F, r in spans:
        a, b = [], []
        for e in evs:
            c = e * G.NC; y = G.pnl_block(M.P, F[c:c + 1], r)[0]; o = ok[c]
            a.append(y[:, :, 0][o[:, :, 0]]); b.append(y[:, :, 3][o[:, :, 3]])
        a, b = np.concatenate(a).mean(0) * Q.K, np.concatenate(b).mean(0) * Q.K; q = lambda x: [round(float(v)) for v in np.quantile(W[n] @ x, [.05, .95])]
        out[nm][n] = dict(with_=round(float(a.mean())), with_range=q(a), against=round(float(b.mean())), against_range=q(b), difference=round(float((a - b).mean())), difference_range=q(a - b))
json.dump(out, open(os.path.join(Q.OUT, "events.json"), "w"), indent=1)
for k, v in out.items(): print(k, {n: (x["with_"], x["with_range"], x["against"], x["difference"], x["difference_range"]) for n, x in v.items()})
