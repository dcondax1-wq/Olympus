"""s-search2 runner (paper research only): python -X utf8 tools/wave26/search2_run.py joint|shuffle|check. Gates: research/wave26/s-search2/PREREG.md
joint = SPA on the search months; shuffle = 200 whole searches on shuffled days; check = freeze the top 20, then NQ pieces, ES gate, walk-forward, families."""
import json, os, sys
import multiprocessing as mp
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search2_engine as G, search_run as R
E = G.E; OUT = os.path.join(E.ROOT, "research", "wave26", "s-search2"); K = E.RISK * R.MONTH; STEP = 17
mk = G.Market2("NQ"); F = mk.firsts(); rows = E.day_rows(mk, *E.SEARCH); pieces = [(n, E.day_rows(mk, a, z)) for n, a, z in E.UNSEEN]; un = np.concatenate([r for _, r in pieces])


def matrix(M, f, r, src=None, ok=None):
    if ok is None:
        Y = np.empty((G.NRULES, len(r)), np.float32)
        for c in range(0, len(f), STEP): q = G.pnl_block(M.P, f[c:c + STEP], r, src); Y[c * G.PER:(c + len(q)) * G.PER] = q.reshape(-1, len(r))
        return Y
    return np.concatenate([G.pnl_block(M.P, f[c:c + STEP], r, src).reshape(-1, len(r))[ok[c * G.PER:(c + STEP) * G.PER]] for c in range(0, len(f), STEP)])


def quarters(M, r):
    q = np.array([str(pd.Timestamp(d).to_period("Q")) for d in M.days[r]]); return [np.flatnonzero(q == g) for g in np.unique(q)]


def shuffled(r, g, rng):
    src = r.copy()
    for i in g: src[i] = r[rng.permutation(i)]
    return src


def one(seed):
    src = shuffled(rows, QG, np.random.default_rng(seed)); best, n3 = -9.0, 0
    for c in range(0, len(F), STEP):
        o = OK[c * G.PER:(c + STEP) * G.PER]
        if o.any(): t = R.tstat(G.pnl_block(mk.P, F[c:c + STEP], rows, src).reshape(-1, len(rows))[o])[0]; best = max(best, float(t.max())); n3 += int((t > 3).sum())
    return best, n3


def pick(Y, r, n=20):
    t = R.tstat(Y)[0]; t[G.counts(F, r) < 100 * len(r) / len(rows)] = -9; out, Z = [], []
    for k in np.argsort(-t):
        z = Y[k] - Y[k].mean(); z = z / np.linalg.norm(z)
        if all(abs(float(z @ v)) <= .7 for v in Z): out.append(int(k)); Z.append(z)
        if len(out) == n: return out


def row1(M, f, k, r, src=None):
    c, w, x, m = G.unrank(k); a, b = f[c, w][:, r]; md = m % 3
    if md == 0: first, bull = np.minimum(a, b), a < b
    else: u = (md == 1) == (m < 3); first = a if u else b; bull = np.full(len(r), u)
    return np.where(first == 999, 0, np.nan_to_num(M.P[x][np.where(bull == (m < 3), 0, 1), r if src is None else src, np.minimum(first, G.NS - 1)]))


def main(what):
    global OK, QG
    n = G.counts(F, rows); OK = n >= 100; res = dict(rules=G.NRULES, ranked=int(OK.sum()), search_days=len(rows))
    if what == "shuffle":
        QG = quarters(mk, rows); real = max(float(R.tstat(matrix(mk, F[c:c + STEP], rows, None, OK[c * G.PER:(c + STEP) * G.PER]))[0].max(initial=-9)) for c in range(0, len(F), STEP) if OK[c * G.PER:(c + STEP) * G.PER].any())
        with mp.get_context("fork").Pool(3) as p: o = np.array(p.map(one, range(7000, 7200), chunksize=2))
        res.update(real_best_t=round(real, 2), runs=200, luck_median=round(float(np.median(o[:, 0])), 2), luck_95=round(float(np.quantile(o[:, 0], .95)), 2), as_good=int((o[:, 0] >= real).sum()), p=round(float((1 + (o[:, 0] >= real).sum()) / 201), 4), best_ts=[round(float(v), 2) for v in o[:, 0]])
    elif what == "joint":
        Y = matrix(mk, F, rows, None, OK); t, m, s = R.tstat(Y); res.update(best_t=round(float(t.max()), 2), positive_share=round(float((m > 0).mean()), 3), median_usd_month=round(float(np.median(m) * K)), joint=[R.joint(Y, 2000 if b == 5 else 1000, b)[0] for b in (5, 10, 20)])
        res["median_rule_for_80pct_power_usd_month"] = round(float(np.median((res["joint"][0]["spa_bar_t"] + .84) * s / len(rows) ** .5 * K)))
    else:
        Y = matrix(mk, F, rows); t, m, _ = R.tstat(Y); top = pick(Y, rows); order = np.flatnonzero(OK)[np.argsort(-t[OK])]; json.dump(dict(top=top), open(os.path.join(OUT, "top20.json"), "w"))
        es = G.Market2("ES"); FE = es.firsts(); er = E.day_rows(es, E.UNSEEN[0][1], E.UNSEEN[-1][2]); YU, YE = matrix(mk, F, un), matrix(es, FE, er); cu = np.cumsum([0] + [len(r) for _, r in pieces])
        pf = lambda y: np.where(y > 0, y, 0).sum(1) / np.maximum(-np.where(y < 0, y, 0).sum(1), 1e-9); good = lambda y: (y.sum(1) > 0) & (pf(y) >= 1.15); nq = np.logical_and.reduce([good(YU[:, a:z]) for a, z in zip(cu[:-1], cu[1:])]); esg = good(YE); mu, me = YU.mean(1) * K, YE.mean(1) * K
        rk = lambda v: pd.Series(v).rank().to_numpy(); r1 = rk(t[OK])
        res["base_rate"] = dict(nq_three_pieces=round(float(nq[OK].mean()), 4), es_gate=round(float(esg[OK].mean()), 4), both=round(float((nq & esg)[OK].mean()), 4), best1000_both=round(float((nq & esg)[order[:1000]].mean()), 4), unseen_positive=round(float((mu[OK] > 0).mean()), 3), es_positive=round(float((me[OK] > 0).mean()), 3),
                                best1000_unseen_usd_month=round(float(mu[order[:1000]].mean())), best1000_es_usd_month=round(float(me[order[:1000]].mean())), rank_corr_nq=round(float(np.corrcoef(r1, rk(mu[OK]))[0, 1]), 3), rank_corr_es=round(float(np.corrcoef(r1, rk(me[OK]))[0, 1]), 3))
        g, rng, table = quarters(mk, un), np.random.default_rng(5), []; srcs = [shuffled(un, g, rng) for _ in range(4000)]
        for k in top:
            act = row1(mk, F, k, un).mean(); assert abs(act - YU[k].mean()) < 1e-6; h = sum(row1(mk, F, k, un, s).mean() >= act - 1e-12 for s in srcs); U = lambda y: R.per(y * E.RISK, (y != 0).sum())
            d = dict(rule=G.rule_name(k), id=k, search=dict(t=round(float(t[k]), 2), **U(Y[k])), pieces=[dict(name=a, **U(YU[k, i:j])) for (a, _), i, j in zip(pieces, cu[:-1], cu[1:])], unseen=U(YU[k]), es=U(YE[k]), shuffled_p=round((1 + h) / 4001, 4), pass_nq=bool(nq[k]), pass_es=bool(esg[k])); d["pass"] = d["pass_nq"] and d["pass_es"] and d["shuffled_p"] < .05 / 20; table.append(d)
        res["top20"] = table; B = lambda M: R.per(M[top].mean(0) * E.RISK, (M[top] != 0).sum()); res["book20"] = dict(search=B(Y), unseen=B(YU), es=B(YE), follow=sum(G.unrank(k)[3] < 3 for k in top))
        fam = np.repeat(np.array(G.FAMILY), G.NC * G.PER); fo = np.arange(G.NRULES) % 6 < 3; res["families"] = {f"{a} {'follow' if q else 'fade'}": dict(rules=int(i.sum()), search=round(float(m[i].mean() * K)), unseen=round(float(mu[i].mean())), es=round(float(me[i].mean()))) for a in dict.fromkeys(G.FAMILY) for q in (True, False) for i in [OK & (fam == a) & (fo == q)] if i.any()}
        full = np.concatenate([rows, un]); d = mk.days[full]; YF = np.concatenate([Y, YU], 1); del Y, YU, YE; wf, days = [], []
        e = pd.to_datetime(["2022-07-01", "2023-01-01", "2023-07-01", "2024-01-01", "2024-07-01", "2025-01-01", "2025-07-01", "2026-01-01", "2026-07-01", "2026-12-24"]).to_numpy().astype("datetime64[D]")
        for a, z in zip(e[:-1], e[1:]): te = np.flatnonzero((d >= a) & (d < z)); hi = te[0] - 5; p = pick(YF[:, :hi], full[:hi]); q = YF[p][:, te]; b = q.mean(0) * E.RISK; days.append(b); wf.append(dict(start=str(a), promised=round(float(YF[p][:, :hi].mean() * K)), best_rule_net=round(float(q[0].sum() * E.RISK)), **R.per(b, (q != 0).sum())))
        w = np.concatenate(days); res["walk_forward"] = dict(positive=sum(v["net"] > 0 for v in wf), best_rule_usd_month=round(sum(v["best_rule_net"] for v in wf) / len(w) * 21), **R.per(w, sum(v["trades"] for v in wf)), rows=wf)
    json.dump(res, open(os.path.join(OUT, f"{what}.json"), "w"), indent=1, default=R._J)
    print(json.dumps({k: v for k, v in res.items() if k not in ("best_ts", "top20", "families")}, default=R._J))
    for x in res.get("top20", []): print(x["rule"], "| S", x["search"]["t"], x["search"]["usd_month"], "| U", x["unseen"]["usd_month"], [(p["usd_month"], p["pf"]) for p in x["pieces"]], "| ES", x["es"]["usd_month"], x["es"]["pf"], "p", x["shuffled_p"], x["pass_nq"], x["pass_es"], x["pass"])
    for a, x in res.get("families", {}).items(): print(a, x)


if __name__ == "__main__":
    main(sys.argv[1])
