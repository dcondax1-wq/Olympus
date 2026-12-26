"""s-search runner: python -X utf8 tools/wave26/search_run.py [--draws 2000] [--shuffles 200]. Writes research/wave26/s-search/results.json (derived
numbers only). Steps and bars: PREREG.md in that folder. Paper research only."""
from __future__ import annotations
import argparse, itertools, json, os, sys, time
import multiprocessing as mp
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_engine as E

OUT = os.path.join(E.ROOT, "research", "wave26", "s-search")
RISK, MONTH = E.RISK, 21.0
t0 = time.time()
_J = lambda o: o.item() if hasattr(o, "item") else str(o)          # numpy scalars -> json
say = lambda *a: print(f"[{time.time() - t0:5.0f}s]", *a, flush=True)


def matrix(mk, F, rows, src=None, step=40):
    """(NRULES, days) net R, rule order = E.unrank"""
    n = len(rows); Y = np.empty((E.NRULES, n), np.float32)
    for c in range(0, len(F), step):
        q = E.pnl_block(mk.P, F[c:c + step], rows, src)
        Y[c * 216:c * 216 + len(q) * 216] = q.reshape(-1, n)
    return Y


def tstat(Y):
    m = Y.mean(1); s = Y.std(1, ddof=1)
    return np.where(s > 0, m / np.where(s > 0, s, 1) * np.sqrt(Y.shape[1]), 0.0), m, s


def sb_counts(T, B, block, rng):
    """stationary bootstrap (Politis-Romano): how often each day is drawn, B x T"""
    W = np.zeros((B, T), np.float32)
    new = rng.random((B, T)) < 1 / block; new[:, 0] = True
    start = rng.integers(0, T, (B, T))
    cur = np.zeros(B, np.int64)
    for t in range(T):
        cur = np.where(new[:, t], start[:, t], (cur + 1) % T)
        W[np.arange(B), cur] += 1
    return W


def joint(Y, B, block, seed=11, step=20000):
    """White RC, Hansen SPA (consistent), Romano-Wolf count. Y = ranked rules only."""
    N, T = Y.shape; W = sb_counts(T, B, block, np.random.default_rng(seed)) / T
    d = Y.mean(1).astype(np.float64); rT = np.sqrt(T)
    om = np.empty(N); rc = np.full(B, -np.inf); spa = np.full(B, -np.inf); rw = np.full(B, -np.inf); low = np.full(B, -np.inf)
    thr = np.sqrt(2 * np.log(np.log(T)))
    for a in range(0, N, step):
        y = Y[a:a + step]; m = (y @ W.T).astype(np.float64); dd = d[a:a + step, None]
        o = (rT * (m - dd)).std(1); om[a:a + step] = o; o = o[:, None]
        rc = np.maximum(rc, (rT * (m - dd)).max(0))
        z = rT * (m - dd) / o
        rw = np.maximum(rw, z.max(0))
        keep = dd >= -o / rT * thr
        spa = np.maximum(spa, (rT * (m - dd * keep) / o).max(0)); low = np.maximum(low, (rT * (m - np.maximum(dd, 0)) / o).max(0))
    t = rT * d / om
    crit = float(np.quantile(rw, .95)); k = int((t > crit).sum())
    p = lambda null, v: float((1 + (null >= v).sum()) / (B + 1))
    return dict(block=block, draws=B, rules=N, days=T, best_mean_usd_month=round(float(d.max() * RISK * MONTH)), rc_p=round(p(rc, rT * d.max()), 4),
                best_t=round(float(t.max()), 2), spa_p=round(p(np.maximum(spa, 0), max(t.max(), 0)), 4), spa_lower_p=round(p(np.maximum(low, 0), max(t.max(), 0)), 4),
                spa_bar_t=round(float(np.quantile(np.maximum(spa, 0), .95)), 2), rw_bar_t=round(crit, 2), rw_count=k), t


_G = {}


def _shuf(seed):
    mk, F, rows, ok, q = _G["mk"], _G["F"], _G["rows"], _G["ok"], _G["q"]
    rng = np.random.default_rng(seed); src = rows.copy()
    for g in np.unique(q):
        i = np.flatnonzero(q == g); src[i] = rows[rng.permutation(i)]
    best, bm, n2, n3 = -9.0, -9.0, 0, 0
    for c in range(0, len(F), 40):
        y = E.pnl_block(mk.P, F[c:c + 40], rows, src).reshape(-1, len(rows))[ok[c * 216:(c + 40) * 216]]
        t, m, _ = tstat(y); best = max(best, float(t.max(initial=-9))); bm = max(bm, float(m.max(initial=-9))); n2 += int((t > 2).sum()); n3 += int((t > 3).sum())
    return best, bm, n2, n3


def cscv(Y, S=16, drop=5):
    N, T = Y.shape; cut = np.linspace(0, T, S + 1).astype(int); s1, s2, n = [], [], []
    for a, z in zip(cut[:-1], cut[1:]):
        y = Y[:, a + drop:z].astype(np.float64); s1.append(y.sum(1)); s2.append((y * y).sum(1)); n.append(z - a - drop)
    s1, s2, n = np.array(s1, np.float32), np.array(s2, np.float32), np.array(n, np.float32)
    combos = np.array(list(itertools.combinations(range(S), S // 2))); M = np.zeros((len(combos), S), np.float32); np.put_along_axis(M, combos, 1, 1)
    f = lambda m: (lambda A, B_, n_: (A / n_) / np.sqrt(np.maximum(B_ / n_ - (A / n_) ** 2, 1e-9)) * np.sqrt(n_))(m @ s1, m @ s2, (m @ n)[:, None])
    rank, ist, oost = [], [], []
    for a in range(0, len(M), 64):
        m = M[a:a + 64]; I, O = f(m), f(1 - m); b = I.argmax(1); r = np.arange(len(b))
        rank += list((O < O[r, b][:, None]).mean(1)); ist += list(I[r, b]); oost += list(O[r, b])
    rank, ist, oost = map(np.array, (rank, ist, oost))
    return dict(splits=len(M), pbo=round(float((rank < .5).mean()), 3), in_sample_t=round(float(np.median(ist)), 2), out_sample_t=round(float(np.median(oost)), 2),
                out_sample_positive=round(float((oost > 0).mean()), 3))


def per(y_usd, ntr):
    """money table of a daily $ series"""
    x = y_usd[y_usd != 0]; g, l = x[x > 0].sum(), -x[x < 0].sum(); eq = np.cumsum(y_usd)
    dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()) if len(eq) else 0.0
    return dict(trades=int(ntr), pf=round(float(g / l), 2) if l > 0 else None, net=round(float(y_usd.sum())), usd_month=round(float(y_usd.mean() * MONTH)), max_dd=round(dd),
                win=round(100 * float((x > 0).mean())) if len(x) else None)


def rule_row(mk, F, k, rows):
    c, w, x, m = E.unrank(k); return E.pnl_block(mk.P, F[c:c + 1], rows)[0, w, x, m]


def whole_micros(mk, F, k, rows, y):
    """the same rule in whole micros: floor($250 / stop $), at least 1"""
    c, w, x, m = E.unrank(k); f = F[c, w][:, rows]; bull, bear = f; md = m % 3
    first = np.minimum(bull, bear); isbull = bull < bear
    if md: want = (md == 1) == (m < 3); first = bull if want else bear; isbull = np.full(len(rows), want)
    side = np.where(isbull == (m < 3), 0, 1); s = np.minimum(first, E.NS - 1)
    r = mk.dist[int(E.EXITS[x][0] == "2 ATR")][side, rows, s] * E.SPEC[mk.sym]["pv"]
    q = np.where(first < 999, np.maximum(1, np.floor(RISK / np.where(np.isnan(r), 1e9, r))), 0)
    return np.nan_to_num(y * r * q), q


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--draws", type=int, default=2000); ap.add_argument("--shuffles", type=int, default=200)
    a = ap.parse_args(); os.makedirs(OUT, exist_ok=True); res = {"rules": E.NRULES, "risk_usd": RISK}
    mk = E.Market("NQ"); F = mk.firsts(); rows = E.day_rows(mk, *E.SEARCH); say("NQ grid", mk.gO.shape, "search days", len(rows))
    n = np.repeat(E.counts(F, rows)[:, :, None, :], 6, 2).reshape(-1); ok = n >= 100
    Y = matrix(mk, F, rows); t, m, s = tstat(Y); res["ranked"] = int(ok.sum()); res["search_days"] = len(rows); say("ranked", ok.sum())
    usd = m * RISK * MONTH
    res["search"] = dict(positive_share=round(float((m[ok] > 0).mean()), 3), t_over_2=int((t[ok] > 2).sum()), t_over_3=int((t[ok] > 3).sum()), median_usd_month=round(float(np.median(usd[ok]))),
                         best_t=round(float(t[ok].max()), 2), gross_positive_share=None)
    yo = Y[ok]
    res["joint"] = []
    for b in (5, 10, 20):
        j, tb = joint(yo, a.draws, b); res["joint"].append(j); say(j)
    # shuffled market
    _G.update(mk=mk, F=F, rows=rows, ok=ok, q=np.array([str(pd.Timestamp(d).to_period("Q")) for d in mk.days[rows]]))
    with mp.get_context("fork").Pool(4) as pool:
        sh = np.array(pool.map(_shuf, range(1000, 1000 + a.shuffles), chunksize=1))
    bt = float(t[ok].max())
    res["shuffled"] = dict(runs=len(sh), best_t_median=round(float(np.median(sh[:, 0])), 2), best_t_95=round(float(np.quantile(sh[:, 0], .95)), 2), p=round(float((1 + (sh[:, 0] >= bt).sum()) / (len(sh) + 1)), 4),
                           t_over_2_median=int(np.median(sh[:, 2])), t_over_3_median=int(np.median(sh[:, 3])), p_t_over_3=round(float((1 + (sh[:, 3] >= res["search"]["t_over_3"]).sum()) / (len(sh) + 1)), 4),
                           best_ts=[round(float(v), 2) for v in sh[:, 0]])
    say("shuffled", {k: v for k, v in res["shuffled"].items() if k != "best_ts"})
    res["cscv"] = cscv(yo); say("cscv", res["cscv"])
    idx = np.flatnonzero(ok)
    np.savez_compressed(os.path.join(os.environ.get("SCRATCH", OUT), "_search.npz"), t=t, m=m, s=s, n=n)
    # top 20
    order = idx[np.argsort(-t[idx])]; top, Z = [], []
    for k in order:
        z = Y[k] - Y[k].mean(); z = z / np.linalg.norm(z)
        if all(abs(float(z @ q)) <= .7 for q in Z): top.append(int(k)); Z.append(z)
        if len(top) == 20: break
    plain = [int(k) for k in order[:20]]
    json.dump({"top": top, "plain": plain}, open(os.path.join(OUT, "top20.json"), "w")); say("top 20 frozen, untouched months not opened yet")
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1, default=_J)
    # ---- untouched
    es = E.Market("ES"); FE = es.firsts(); pieces = [(nm, E.day_rows(mk, p, q)) for nm, p, q in E.UNSEEN]; er = E.day_rows(es, E.UNSEEN[0][1], E.UNSEEN[-1][2])
    allr = np.concatenate([r for _, r in pieces]); res["unseen_days"] = len(allr); res["es_days"] = len(er)
    YU, YE = matrix(mk, F, allr), matrix(es, FE, er); cu = np.cumsum([0] + [len(r) for _, r in pieces]); say("untouched built", YU.shape, YE.shape)
    pf = lambda y: np.where(y > 0, y, 0).sum(1) / np.maximum(-np.where(y < 0, y, 0).sum(1), 1e-9)
    gate = np.ones(E.NRULES, bool)
    for a_, z_ in zip(cu[:-1], cu[1:]):
        q = YU[:, a_:z_]; gate &= (q.sum(1) > 0) & (pf(q) >= 1.15)
    esok = YE.sum(1) > 0; tu, mu, _ = tstat(YU); te, me, _ = tstat(YE)
    res["base_rate"] = dict(ranked=int(ok.sum()), all_three_pieces=round(float(gate[ok].mean()), 4), all_three_and_es=round(float((gate & esok)[ok].mean()), 4), untouched_positive=round(float((mu[ok] > 0).mean()), 3),
                            es_positive=round(float((me[ok] > 0).mean()), 3), top1000_all_three_and_es=round(float((gate & esok)[order[:1000]].mean()), 4), top1000_untouched_usd_month=round(float(mu[order[:1000]].mean() * RISK * MONTH)))
    rk = lambda v: pd.Series(v).rank().to_numpy(); r1, r2, r3 = rk(t[ok]), rk(tu[ok]), rk(te[ok])
    dec = np.minimum((r1 - 1) * 10 // len(r1), 9).astype(int)
    res["past_predicts"] = dict(rank_corr_nq=round(float(np.corrcoef(r1, r2)[0, 1]), 3), rank_corr_es=round(float(np.corrcoef(r1, r3)[0, 1]), 3),
                                deciles=[dict(search=round(float(usd[ok][dec == g].mean())), untouched=round(float(mu[ok][dec == g].mean() * RISK * MONTH)), es=round(float(me[ok][dec == g].mean() * RISK * MONTH))) for g in range(10)])
    say(res["base_rate"], res["past_predicts"])
    qu = np.array([str(pd.Timestamp(d).to_period("Q")) for d in mk.days[allr]]); rng = np.random.default_rng(5); table = []
    for k in top:
        c, w, x, md = E.unrank(k); act = YU[k].mean(); hits = 0; D = 4000
        for _ in range(D):
            src = allr.copy()
            for g in np.unique(qu):
                i = np.flatnonzero(qu == g); src[i] = allr[rng.permutation(i)]
            hits += rule_row_src(mk, F, k, allr, src) >= act - 1e-12
        row = dict(rule=E.rule_name(k), id=k, search=dict(t=round(float(t[k]), 2), **per(Y[k] * RISK, n[k])), pieces=[], shuffled_p=round((1 + hits) / (D + 1), 4))
        for (nm, r), a_, z_ in zip(pieces, cu[:-1], cu[1:]):
            row["pieces"].append(dict(name=nm, **per(YU[k, a_:z_] * RISK, (YU[k, a_:z_] != 0).sum())))
        row["untouched"] = dict(t=round(float(tu[k]), 2), **per(YU[k] * RISK, (YU[k] != 0).sum())); row["es"] = dict(t=round(float(te[k]), 2), **per(YE[k] * RISK, (YE[k] != 0).sum()))
        wm, _q = whole_micros(mk, F, k, allr, YU[k]); row["whole_micros"] = per(wm, (YU[k] != 0).sum())
        row["pass_pieces"], row["pass_es"], row["pass_placebo"] = bool(gate[k]), bool(esok[k]), row["shuffled_p"] < .05 / 20; row["pass"] = row["pass_pieces"] and row["pass_es"] and row["pass_placebo"]
        table.append(row)
    res["top20"] = table
    res["plain20"] = dict(untouched_usd_month=round(float(mu[plain].mean() * RISK * MONTH)), es_usd_month=round(float(me[plain].mean() * RISK * MONTH)), positive=int((mu[plain] > 0).sum()))
    bk = lambda M: M[top].mean(0) * RISK
    res["book20"] = dict(search=per(bk(Y), n[top].sum()), untouched=per(bk(YU), (YU[top] != 0).sum()), pieces=[dict(name=nm, **per(bk(YU)[a_:z_], (YU[top][:, a_:z_] != 0).sum())) for (nm, _), a_, z_ in zip(pieces, cu[:-1], cu[1:])], es=per(bk(YE), (YE[top] != 0).sum()),
                         note="$250 split over the 20 rules")
    # ---- walk-forward: best of all past, traded the next half year
    full = np.concatenate([rows, allr]); YF = np.concatenate([Y, YU], 1); dF = mk.days[full]; wf = []
    fl = F; edges = pd.to_datetime(["2022-07-01", "2023-01-01", "2023-07-01", "2024-01-01", "2024-07-01", "2025-01-01", "2025-07-01", "2026-01-01", "2026-07-01", "2026-12-24"]).to_numpy().astype("datetime64[D]")
    for a_, z_ in zip(edges[:-1], edges[1:]):
        tr = np.flatnonzero(dF < a_)[:-5]; te_ = np.flatnonzero((dF >= a_) & (dF < z_)); tt, _, _ = tstat(YF[:, tr]); nn = np.repeat(E.counts(F, full[tr])[:, :, None, :], 6, 2).reshape(-1)
        tt[nn < 100 * len(tr) / len(rows)] = -9; b = int(tt.argmax()); wf.append(dict(start=str(a_), rule=E.rule_name(b), past_t=round(float(tt[b]), 2), **per(YF[b, te_] * RISK, (YF[b, te_] != 0).sum())))
    res["walk_forward"] = wf; say("walk-forward", [(w["start"], w["past_t"], w["net"]) for w in wf])
    # ---- power: what the joint test could have seen
    bar = max(res["joint"][0]["spa_bar_t"], res["shuffled"]["best_t_95"]); sd = s[ok]; T = len(rows)
    need = lambda tq, days: [round(float(v)) for v in np.quantile((bar + tq) * sd / np.sqrt(days) * RISK * MONTH, [.25, .5, .75])]
    res["power"] = dict(bar_t=bar, usd_month_for_80pct=dict(zip(("q25", "median", "q75"), need(.84, T))), usd_month_for_50pct=dict(zip(("q25", "median", "q75"), need(0, T))), usd_month_80pct_10_years=dict(zip(("q25", "median", "q75"), need(.84, 2520))))
    pr = np.random.default_rng(9); hit = {}
    for target in (250, 500, 1000, 1500, 2000, 3000):
        h = 0
        for k in pr.choice(idx, 400):
            y = Y[k][pr.integers(0, T, T)] - Y[k].mean(); on = Y[k] != 0; y = y + target / RISK / MONTH; h += y.mean() / y.std(ddof=1) * np.sqrt(T) > bar
        hit[str(target)] = round(h / 400, 3)
    res["power"]["planted_found_share"] = hit; say(res["power"])
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1, default=_J); say("done; passes:", sum(r["pass"] for r in table))
    if os.environ.get("SCRATCH"): np.savez(os.path.join(os.environ["SCRATCH"], "_all.npz"), tu=tu, mu=mu, te=te, me=me, gate=gate, esok=esok, bookU=bk(YU), bookS=bk(Y), topU=YU[top], topS=Y[top], topE=YE[top])


def rule_row_src(mk, F, k, rows, src):
    """mean daily R of one rule with shuffled outcomes (fast path)"""
    c, w, x, m = E.unrank(k); f = F[c, w][:, rows]; bull, bear = f; md = m % 3
    if md == 0: first, isb = np.minimum(bull, bear), bull < bear
    else: isb0 = (md == 1) == (m < 3); first = bull if isb0 else bear; isb = np.full(len(rows), isb0)
    side = np.where(isb == (m < 3), 0, 1)
    return float(np.where(first == 999, 0, np.nan_to_num(mk.P[x][side, src, np.minimum(first, E.NS - 1)])).mean())


if __name__ == "__main__":
    main()
