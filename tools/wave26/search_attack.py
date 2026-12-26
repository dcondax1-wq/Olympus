"""s-search addendum: attack the book of 20 (PREREG.md, addendum A1-A4). python -X utf8 tools/wave26/search_attack.py splits|fills|vote|voteplus|lookback|monthly"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_engine as E, search_run as R
what = sys.argv[1]; K = E.RISK * R.MONTH; top = json.load(open(os.path.join(R.OUT, "top20.json")))["top"]
mk = E.Market("NQ"); F = mk.firsts(); rows = E.day_rows(mk, *E.SEARCH); un = E.day_rows(mk, E.UNSEEN[0][1], E.UNSEEN[-1][2])
cnt = lambda r: np.repeat(E.counts(F, r)[:, :, None, :], 6, 2).reshape(-1)


def pick(Y, r):
    t = R.tstat(Y)[0]; t[cnt(r) < 100 * len(r) / len(rows)] = -9; out, Z = [], []
    for k in np.argsort(-t):
        z = Y[k] - Y[k].mean(); z = z / np.linalg.norm(z)
        if all(abs(float(z @ v)) <= .7 for v in Z): out.append(int(k)); Z.append(z)
        if len(out) == 20: return out


def pay(M, side, slot, src):
    return np.where(side == 0, 0, np.nan_to_num(M.P[5][np.where(side > 0, 0, 1), src, slot]))


def vote(M, G, r, N, top=top, late=0, src=None, parts=False):
    """first moment of the day when N of the rules have fired on the majority side; entry one bar later, stop 2 ATR, hold to 15:55"""
    side, slot = np.zeros(len(r), int), np.zeros(len(r), int)
    ent = []
    for k in top:
        c, w, x, m = E.unrank(k); bull, bear = G[c, w][:, r]; md = m % 3
        if md == 0: f, up = np.minimum(bull, bear), bull < bear
        else: b = (md == 1) == (m < 3); f = bull if b else bear; up = np.full(len(r), b)
        ent.append(np.where(f < 999, np.where(up == (m < 3), 1, -1) * f.astype(int), 0))
    ent = np.array(ent)
    for j in range(len(r)):
        v = ent[:, j]; v = v[v != 0]
        for s in np.unique(np.abs(v)):
            L, Sh = ((v > 0) & (v <= s)).sum(), ((v < 0) & (-v <= s)).sum()
            if max(L, Sh) >= N and L != Sh:
                side[j], slot[j] = (1 if L > Sh else -1), min(s + 1 + late, E.NS - 1)
                break
    if parts: return side, slot
    return pay(M, side, slot, r)


if what == "splits":
    full = np.concatenate([rows, un]); Y = R.matrix(mk, F, full); d = mk.days[full]
    e = pd.to_datetime(["2021-11-15", "2022-07-01", "2023-01-01", "2023-07-01", "2024-01-01", "2024-07-01", "2025-01-01", "2025-07-01", "2026-01-01", "2026-07-01", "2026-12-24"]).to_numpy().astype("datetime64[D]"); wf, cv = [], []
    for a, z in zip(e[:-1], e[1:]):
        te = np.flatnonzero((d >= a) & (d < z)); near = np.zeros(len(d), bool); near[max(0, te[0] - 5):te[-1] + 6] = True
        for lst, tr in ((wf, np.arange(0, max(0, te[0] - 5))), (cv, np.flatnonzero(~near))):
            if len(tr) < 100: continue
            p = pick(Y[:, tr], full[tr]); b = Y[p][:, te].mean(0) * E.RISK
            lst.append(dict(start=str(a), follow=sum(k % 6 < 3 for k in p), picked=round(float(Y[p][:, tr].mean() * K)), **R.per(b, (Y[p][:, te] != 0).sum())))
    s = lambda L: dict(periods=len(L), positive=sum(v["net"] > 0 for v in L), usd_month=round(sum(v["net"] for v in L) / sum(len(np.flatnonzero((d >= a) & (d < z))) for a, z in zip(e[:-1], e[1:]) if str(a) in {v["start"] for v in L}) * 21), rows=L)
    out = dict(walk_forward=s(wf), other_half_years=s(cv))
elif what == "fills":
    base = mk.P.copy(); y = lambda: np.array([R.rule_row(mk, F, k, un) for k in top]).mean(0) * E.RISK; b0 = y(); out = dict(base=R.per(b0, 0))
    for n in (2, 3):
        for x, (st, _) in enumerate(E.EXITS): mk.P[x] = base[x] - 2 * (n - 1) * E.TICK / mk.dist[int(st == "2 ATR")]
        out[f"slippage {n} ticks"] = R.per(y(), 0)
    mk.P = base; late = np.full_like(base, np.nan); late[..., :-1] = base[..., 1:]; mk.P = late; out["entry 5 minutes late"] = R.per(y(), 0); mk.P = base
    mo = pd.Series(b0).groupby(np.array([str(v)[:7] for v in mk.days[un]])).sum(); out["months"] = {k: round(v) for k, v in mo.items()}
    out["net_without_best_month"] = round(float(b0.sum() - mo.max())); out["net_without_best_5_days"] = round(float(b0.sum() - np.sort(b0)[-5:].sum())); out["positive_months"] = f"{(mo > 0).sum()} of {len(mo)}"
elif what == "voteplus":
    import search_checks_ev as V
    full = np.concatenate([rows, un]); Y = R.matrix(mk, F, full); d = mk.days[full]; L, day, dts = [], [], []
    e = pd.to_datetime(["2022-07-01", "2023-01-01", "2023-07-01", "2024-01-01", "2024-07-01", "2025-01-01", "2025-07-01", "2026-01-01", "2026-07-01", "2026-12-24"]).to_numpy().astype("datetime64[D]")
    for a, z in zip(e[:-1], e[1:]):
        te = np.flatnonzero((d >= a) & (d < z)); tr = np.arange(0, te[0] - 5); p = pick(Y[:, tr], full[tr]); y = vote(mk, F, full[te], 3, p) * E.RISK
        L.append(dict(start=str(a), **R.per(y, (y != 0).sum()))); day.append(y); dts.append(d[te])
    del Y
    w = np.concatenate(day); T = lambda y: round(float(R.tstat(y[None])[0][0]), 2); out = dict(walk_forward=dict(positive=sum(v["net"] > 0 for v in L), t=T(w), **R.per(w, (w != 0).sum()), rows=L))
    es = E.Market("ES"); FE = es.firsts(); er = E.day_rows(es, E.UNSEEN[0][1], E.UNSEEN[-1][2]); rng = np.random.default_rng(4)
    for nm, M, G, r in (("nq", mk, F, un), ("es", es, FE, er)):
        sd, sl = vote(M, G, r, 3, parts=True); act = pay(M, sd, sl, r).mean(); qq = np.array([str(pd.Timestamp(v).to_period("Q")) for v in M.days[r]]); g = [np.flatnonzero(qq == q) for q in np.unique(qq)]; h, nl = 0, []
        for _ in range(5000):
            src = r.copy()
            for i in g: src[i] = r[rng.permutation(i)]
            nl.append(pay(M, sd, sl, src).mean())
        nl = np.array(nl); out[f"luck_{nm}"] = dict(usd_month=round(float(act * K)), shuffled_mean=round(float(nl.mean() * K)), p=round(float((1 + (nl >= act).sum()) / 5001), 4))
    b0 = vote(mk, F, un, 3) * E.RISK; fr = dict(base=round(float(b0.mean() * 21)), k2=round(float(vote(mk, F, un, 2).mean() * K)), k5=round(float(vote(mk, F, un, 5).mean() * K)), late_5_minutes=round(float(vote(mk, F, un, 3, late=1).mean() * K)))
    base = mk.P.copy()
    for n in (2, 3): mk.P[5] = base[5] - 2 * (n - 1) * E.TICK / mk.dist[1]; fr[f"slippage_{n}"] = round(float(vote(mk, F, un, 3).mean() * K))
    mk.P = base; mo = pd.Series(b0).groupby(np.array([str(v)[:7] for v in mk.days[un]])).sum(); fr.update(without_best_month=round(float(b0.sum() - mo.max())), without_best_5_days=round(float(b0.sum() - np.sort(b0)[-5:].sum())), positive_months=f"{(mo > 0).sum()} of {len(mo)}"); out["frictions"] = fr
    z = w - np.where(w != 0, w[w != 0].mean(), 0)
    out["evals_walk_forward"] = {n: {"50K": V.ev(v, 3000, 2000, 1000), "25K": V.ev(v, 1500, 1000, 600)} for n, v in (("vote at $250", w), ("same trades with no edge", z))}
    c = E.H.current_daily(); j = c.join(pd.Series(w, index=pd.to_datetime(np.concatenate(dts))).rename("b"), how="inner"); out["corr"] = {k: round(float(j["b"].corr(j[k])), 2) for k in ("lit_usd", "atlas_usd")}; out["corr_days"] = len(j)
elif what == "lookback":
    full = np.concatenate([rows, un]); Y = R.matrix(mk, F, full); d = mk.days[full]; out = {}
    e = pd.to_datetime(["2023-07-01", "2024-01-01", "2024-07-01", "2025-01-01", "2025-07-01", "2026-01-01", "2026-07-01", "2026-12-24"]).to_numpy().astype("datetime64[D]")
    for back in (125, 250, 400, None):
        one, bk, L1, L20, pr = [], [], [], [], []
        for a, z in zip(e[:-1], e[1:]):
            te = np.flatnonzero((d >= a) & (d < z)); hi = te[0] - 5; tr = np.arange(max(0, hi - back) if back else 0, hi); p = pick(Y[:, tr], full[tr])
            u, v = Y[p[0], te] * E.RISK, Y[p][:, te].mean(0) * E.RISK; one.append(u); bk.append(v); L1.append(round(float(u.sum()))); L20.append(round(float(v.sum()))); pr.append((float(Y[p[0], tr].mean() * K), float(Y[p][:, tr].mean() * K)))
        for nm, q, L, i in (("best rule", one, L1, 0), ("book of 20", bk, L20, 1)):
            q = np.concatenate(q); out[f"{nm}, last {back or 'all'} days"] = dict(promised_usd_month=round(float(np.mean([v[i] for v in pr]))), positive=f"{sum(v > 0 for v in L)} of {len(L)}", halves=L, **R.per(q, (q != 0).sum()))
elif what == "monthly":
    import multiprocessing as mp
    full = np.concatenate([rows, un]); Y = R.matrix(mk, F, full); d = mk.days[full]; mon = np.array([str(v)[:7] for v in d]); months = [m for m in np.unique(mon) if m >= "2023-07"]

    def job(a):
        m, back = a; te = np.flatnonzero(mon == m); hi = te[0] - 5; tr = np.arange(max(0, hi - back) if back else 0, hi); p = pick(Y[:, tr[0]:hi], full[tr])
        return m, back or 0, float(Y[p[0], te].sum() * E.RISK), float(Y[p][:, te].mean(0).sum() * E.RISK), float(Y[p[0], tr[0]:hi].mean() * K), float(Y[p][:, tr[0]:hi].mean() * K)
    with mp.get_context("fork").Pool(4) as pool: o = pool.map(job, [(m, b) for m in months for b in (125, 250, 400, None)], chunksize=1)
    t = pd.DataFrame(o, columns=["m", "back", "one", "book", "p1", "p20"]); rng = np.random.default_rng(6); n = len(months); W = R.sb_counts(n, 10000, 3, rng) / n; out = dict(months=n)
    for c, pc in (("one", "p1"), ("book", "p20")):
        q = t.pivot(index="m", columns="back", values=c); x = (q[125] - q[400]).to_numpy(); r_ = np.quantile(W @ x, [.05, .95])
        out[c] = {("all" if b == 0 else str(b)): dict(promised=round(float(t[t.back == b][pc].mean())), delivered=round(float(q[b].mean())), range90=[round(float(v)) for v in np.quantile(W @ q[b].to_numpy(), [.05, .95])], positive=int((q[b] > 0).sum())) for b in (125, 250, 400, 0)}
        out[c]["125 minus 400"] = dict(mean=round(float(x.mean())), range90=[round(float(v)) for v in r_])
elif what == "vote":
    es = E.Market("ES"); FE = es.firsts(); er = E.day_rows(es, E.UNSEEN[0][1], E.UNSEEN[-1][2]); T = lambda y: round(float(R.tstat(y[None])[0][0]), 2)
    s = {N: vote(mk, F, rows, N) for N in (2, 3, 5)}; best = max(s, key=lambda N: T(s[N])); u, x = vote(mk, F, un, best) * E.RISK, vote(es, FE, er, best) * E.RISK; dd = mk.days[un]
    out = dict(search={N: dict(t=T(v), **R.per(v * E.RISK, (v != 0).sum())) for N, v in s.items()}, chosen=best, untouched=dict(t=T(u), **R.per(u, (u != 0).sum())), es=dict(t=T(x), **R.per(x, (x != 0).sum())),
               pieces=[dict(name=n, **R.per(u[q], (u[q] != 0).sum())) for n, a, z in E.UNSEEN for q in [(dd >= np.datetime64(a)) & (dd <= np.datetime64(z))]])
if what != "none": json.dump(out, open(os.path.join(R.OUT, f"attack_{what}.json"), "w"), indent=1, default=R._J); print(json.dumps(out, default=R._J))
