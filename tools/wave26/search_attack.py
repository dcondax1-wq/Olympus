"""s-search addendum: attack the book of 20 (PREREG.md, addendum A1-A4). python -X utf8 tools/wave26/search_attack.py splits|fills|vote"""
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
else:
    def vote(M, G, r, N):
        ent = []
        for k in top:
            c, w, x, m = E.unrank(k); bull, bear = G[c, w][:, r]; md = m % 3
            if md == 0: f, up = np.minimum(bull, bear), bull < bear
            else: b = (md == 1) == (m < 3); f = bull if b else bear; up = np.full(len(r), b)
            ent.append(np.where(f < 999, np.where(up == (m < 3), 1, -1) * f.astype(int), 0))
        ent = np.array(ent); y = np.zeros(len(r))
        for j in range(len(r)):
            v = ent[:, j]; v = v[v != 0]
            for s in np.unique(np.abs(v)):
                L, Sh = ((v > 0) & (v <= s)).sum(), ((v < 0) & (-v <= s)).sum()
                if max(L, Sh) >= N and L != Sh:
                    if s + 1 < E.NS: y[j] = np.nan_to_num(M.P[5, 0 if L > Sh else 1, r[j], s + 1])
                    break
        return y
    es = E.Market("ES"); FE = es.firsts(); er = E.day_rows(es, E.UNSEEN[0][1], E.UNSEEN[-1][2]); T = lambda y: round(float(R.tstat(y[None])[0][0]), 2)
    s = {N: vote(mk, F, rows, N) for N in (2, 3, 5)}; best = max(s, key=lambda N: T(s[N])); u, x = vote(mk, F, un, best) * E.RISK, vote(es, FE, er, best) * E.RISK; dd = mk.days[un]
    out = dict(search={N: dict(t=T(v), **R.per(v * E.RISK, (v != 0).sum())) for N, v in s.items()}, chosen=best, untouched=dict(t=T(u), **R.per(u, (u != 0).sum())), es=dict(t=T(x), **R.per(x, (x != 0).sum())),
               pieces=[dict(name=n, **R.per(u[q], (u[q] != 0).sum())) for n, a, z in E.UNSEEN for q in [(dd >= np.datetime64(a)) & (dd <= np.datetime64(z))]])
json.dump(out, open(os.path.join(R.OUT, f"attack_{what}.json"), "w"), indent=1, default=R._J); print(json.dumps(out, default=R._J))
