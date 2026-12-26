"""s-search, checks AFTER the pre-registered run (labelled so): python -X utf8 tools/wave26/search_checks.py calib|gross|reverse|within|book|forward
calib   does the SPA test cry wolf? the same test on shuffled markets, where every rule is luck by construction
gross   the same search with costs switched off
reverse search 2025-04..2026-12 instead, check on 2021-11..2025-03
within  does the past predict once the stop + exit + window (= the cost class) is held fixed?
book    the 20 finalists as one book on the untouched months: luck test, against random books, in whole contracts, on an eval
forward the frozen 20 on days after 2026-12-23 (nothing to show until new bars land)"""
import json, os, sys
import multiprocessing as mp
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_engine as E, search_run as R
what = sys.argv[1]; OUT = os.path.join(R.OUT, f"check_{what}.json"); K = E.RISK * R.MONTH
mk = E.Market("NQ"); F = mk.firsts(); rows = E.day_rows(mk, *E.SEARCH); un = E.day_rows(mk, E.UNSEEN[0][1], E.UNSEEN[-1][2])
cnt = lambda r: np.repeat(E.counts(F, r)[:, :, None, :], 6, 2).reshape(-1)
q = lambda r: np.array([str(pd.Timestamp(d).to_period("Q")) for d in mk.days[r]])


def shuffle(r, seed):
    rng = np.random.default_rng(seed); src = r.copy(); qq = q(r)
    for g in np.unique(qq):
        i = np.flatnonzero(qq == g); src[i] = r[rng.permutation(i)]
    return src


def one(seed):
    ok = cnt(rows) >= 100; Y = R.matrix(mk, F, rows, shuffle(rows, seed))[ok]
    js = {b: R.joint(Y, 400, b, seed=seed)[0] for b in (5, 10, 20)}
    return dict(plain=round(float(R.tstat(Y)[0].max()), 2), rc_p=js[5]["rc_p"], **{f"spa_p_{b}": j["spa_p"] for b, j in js.items()}, **{f"best_t_{b}": j["best_t"] for b, j in js.items()})


if what == "calib":
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    with mp.get_context("fork").Pool(3) as p: o = p.map(one, range(5000, 5000 + n), chunksize=1)
    ps = {b: np.array([v[f"spa_p_{b}"] for v in o]) for b in (5, 10, 20)}
    out = dict(markets=n, false_alarm_at_5pct={b: round(float((v < .05).mean()), 3) for b, v in ps.items()}, spa_p_median={b: round(float(np.median(v)), 3) for b, v in ps.items()}, rc_false_alarm=round(float(np.mean([v["rc_p"] < .05 for v in o])), 3), runs=o)
elif what == "gross":
    for x, (st, _) in enumerate(E.EXITS): mk.P[x] += mk.cost / mk.dist[int(st == "2 ATR")]
    ok = cnt(rows) >= 100; Y = R.matrix(mk, F, rows)[ok]; YU = R.matrix(mk, F, un)[ok]; t, m, _ = R.tstat(Y); tu, mu, _ = R.tstat(YU); j, _ = R.joint(Y, 1000, 5)
    sh = [float(R.tstat(R.matrix(mk, F, rows, shuffle(rows, s))[ok])[0].max()) for s in range(20)]; o = np.argsort(-t)[:1000]
    out = dict(joint=j, best_plain_t=round(float(t.max()), 2), shuffled_best_t=[round(v, 2) for v in sh], positive_share=round(float((m > 0).mean()), 3), untouched_positive_share=round(float((mu > 0).mean()), 3),
               median_usd_month=round(float(np.median(m) * K)), top1000_search=round(float(m[o].mean() * K)), top1000_untouched=round(float(mu[o].mean() * K)), rank_corr=round(float(pd.Series(t).corr(pd.Series(tu), method="pearson")), 3))
elif what == "reverse":
    ok = cnt(un) >= 50; A = R.matrix(mk, F, un)[ok]; B = R.matrix(mk, F, rows)[ok]; t, m, _ = R.tstat(A); tb, mb, _ = R.tstat(B); j, _ = R.joint(A, 1000, 5); top, Z = [], []
    sh = [float(R.tstat(R.matrix(mk, F, un, shuffle(un, s))[ok])[0].max()) for s in range(20)]
    for k in np.argsort(-t):
        z = A[k] - A[k].mean(); z /= np.linalg.norm(z)
        if all(abs(float(z @ v)) <= .7 for v in Z): top.append(k); Z.append(z)
        if len(top) == 20: break
    out = dict(ranked=int(ok.sum()), joint=j, best_plain_t=round(float(t.max()), 2), shuffled_best_t=[round(v, 2) for v in sh], top20_search=round(float(m[top].mean() * K)), top20_check=round(float(mb[top].mean() * K)), top20_check_positive=int((mb[top] > 0).sum()),
               best_check_t=round(float(tb[top].max()), 2))
elif what == "forward":
    top = json.load(open(os.path.join(R.OUT, "top20.json")))["top"]; r = E.day_rows(mk, "2026-12-24", "2099-01-01")
    y = np.array([R.rule_row(mk, F, k, r) for k in top]) * E.RISK if len(r) else np.zeros((20, 0))
    out = dict(new_days=len(r), book=R.per(y.mean(0), (y != 0).sum()) if len(r) else None, rules=[dict(id=k, net=round(float(v.sum())), trades=int((v != 0).sum())) for k, v in zip(top, y)])
elif what == "book":
    top = json.load(open(os.path.join(R.OUT, "top20.json")))["top"]; ok = np.flatnonzero(cnt(rows) >= 100); rng = np.random.default_rng(3)
    es = E.Market("ES"); FE = es.firsts(); er = E.day_rows(es, E.UNSEEN[0][1], E.UNSEEN[-1][2])
    YU, YS = R.matrix(mk, F, un), np.array([R.rule_row(mk, F, k, rows) for k in top]); YE = np.array([R.rule_row(es, FE, k, er) for k in top]); mu = YU.mean(1) * K; bk = YU[top].mean(0) * E.RISK

    def null(M, G, r, n=2000):
        qq = np.array([str(pd.Timestamp(d).to_period("Q")) for d in M.days[r]]); o = []
        for _ in range(n):
            src = r.copy()
            for g in np.unique(qq):
                i = np.flatnonzero(qq == g); src[i] = r[rng.permutation(i)]
            o.append(np.mean([R.rule_row_src(M, G, k, r, src) for k in top]) * K)
        return np.array(o)
    a, b = null(mk, F, un), null(es, FE, er); W = R.sb_counts(len(un), 5000, 5, rng) / len(un); ci = np.quantile(W @ bk * R.MONTH, [.05, .5, .95])
    fol = ok[ok % 6 < 3]; pick = lambda pool: np.array([mu[rng.choice(pool, 20, replace=False)].mean() for _ in range(5000)]); ra, rf = pick(ok), pick(fol); x = ok % 36 // 6; two = ok[(ok % 6 < 3) & (x >= 3)]; r2 = pick(two); real, esr = mu[top].mean(), YE.mean() * K
    # one MNQ contract per rule (the smallest real trade)
    def one_lot(M, G, k, r):
        c, w, xx, m = E.unrank(k); y = R.rule_row(M, G, k, r); usd, qn = R.whole_micros(M, G, k, r, y); return np.where(qn > 0, usd / np.maximum(qn, 1), 0)
    lot = lambda r: np.array([one_lot(mk, F, k, r) for k in top]); LU, LS = lot(un), lot(rows)

    def ev(day, start, target, dd, soft, n=4000, cap=120):
        T = len(day); p = d_ = 0; L = []; f = 0
        for _ in range(n):
            eq = pk = 0.0; i = rng.integers(T)
            for s in range(cap):
                i = rng.integers(T) if rng.random() < .2 else (i + 1) % T
                eq += max(day[i], -soft); 
                if eq <= min(pk - dd, 100): f += 1; break
                pk = max(pk, eq)
                if eq >= target: p += 1; L.append(s + 1); break
        return dict(pass_pct=round(100 * p / n, 1), fail_pct=round(100 * f / n, 1), median_sessions=int(np.median(L)) if L else None)
    evs = {}
    for nm, day in (("20 rules, 1 MNQ each", LU.sum(0)), ("rule 17 at $250", R.whole_micros(mk, F, top[16], un, YU[top[16]])[0])):
        z = day - day.mean()
        evs[nm] = {"50K": ev(day, 0, 3000, 2000, 1000), "25K": ev(day, 0, 1500, 1000, 600), "50K if it were luck": ev(z, 0, 3000, 2000, 1000), "25K if it were luck": ev(z, 0, 1500, 1000, 600)}
    c = np.corrcoef(YU[top]); cur = E.H.current_daily(); d = pd.Series(bk, index=pd.to_datetime(mk.days[un])); j = cur.join(d.rename("b"), how="inner")
    out = dict(book_usd_month=round(float(real)), range90=[round(float(v)) for v in ci], shuffled_p_nq=round(float((1 + (a >= real).sum()) / 2001), 4), shuffled_mean_nq=round(float(a.mean())), es_usd_month=round(float(esr)), shuffled_p_es=round(float((1 + (b >= esr).sum()) / 2001), 4),
               beats_random_books=round(float((ra < real).mean()), 4), beats_random_follow_books=round(float((rf < real).mean()), 4), beats_random_follow_2atr_books=round(float((r2 < real).mean()), 4), random_follow_2atr_mean=round(float(r2.mean())), follow_mean=round(float(mu[fol].mean())), fade_mean=round(float(mu[ok[ok % 6 >= 3]].mean())),
               mean_corr=round(float(c[np.triu_indices(20, 1)].mean()), 2), one_lot=dict(untouched=R.per(LU.sum(0), (LU != 0).sum()), search=R.per(LS.sum(0), (LS != 0).sum())), evals=evs, corr_lit=round(float(j["b"].corr(j["lit_usd"])), 2), corr_atlas=round(float(j["b"].corr(j["atlas_usd"])), 2))
else:
    ok = cnt(rows) >= 100; Y = R.matrix(mk, F, rows); t, m, _ = R.tstat(Y); tu, mu, _ = R.tstat(R.matrix(mk, F, un)); ks = np.arange(E.NRULES); w, x, md = ks % 216 // 36, ks % 36 // 6, ks % 6; cell = (w * 6 + x) * 6 + md
    rs, up, base = [], [], []
    for c in np.unique(cell):
        i = np.flatnonzero(ok & (cell == c))
        if len(i) < 100: continue
        rs.append(float(pd.Series(t[i]).rank().corr(pd.Series(tu[i]).rank()))); b = i[np.argsort(-t[i])[:max(1, len(i) // 100)]]; up.append(mu[b].mean() * K); base.append(mu[i].mean() * K)
    out = dict(cells=len(rs), mean_rank_corr=round(float(np.mean(rs)), 3), share_positive=round(float(np.mean(np.array(rs) > 0)), 3), top1pct_untouched_usd_month=round(float(np.mean(up))), cell_average_untouched_usd_month=round(float(np.mean(base))),
               by_window={E.WINDOWS[a][0]: round(float(np.mean(mu[ok & (w == a)]) * K)) for a in range(6)}, by_exit={" / ".join(E.EXITS[a]): round(float(np.mean(mu[ok & (x == a)]) * K)) for a in range(6)})
json.dump(out, open(OUT, "w"), indent=1, default=R._J); print({k: v for k, v in out.items() if k != "runs"})
