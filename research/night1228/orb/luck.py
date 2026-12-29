"""Addendum 4: three random-entry checks for every version -> luck.json"""
import sys, os, json
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np, pandas as pd, engine as G
M = G.market('NQ'); V = {n: t for n, t in G.versions(M).items() if not t.s.isna().all()}; ND = len(M.days); A25 = G.in_span(M, '2021', '2025-12-31')
V['FAMILY'] = pd.concat([G.t_rule(M, m, c).assign(w=1 / 12) for m in (10, 15, 20, 30, 45, 60) for c in (False, True)], ignore_index=True)


def one(n, N=10000):
    """Every outcome a world can need is worked out once (20 later days or each entry bar, both sides); the worlds only look them up."""
    t = V[n]; r = np.random.default_rng(17); k = t.k.to_numpy(); j0 = np.maximum(t.j.to_numpy(), 1); ds = np.abs(t.e - t.s).to_numpy(); w = t.w.to_numpy(); real = G.usd(t); T = np.arange(len(k)); in25 = A25[k]
    def table(kk, j):
        out = np.full((2, 2, len(k)), np.nan); ok = kk < ND
        for i, d in enumerate((-1, 1)):
            x = kk[ok]; y = j[ok]; e = M.O[x, y]; b = G.book(M, x, y, np.full(len(x), d), e, e - d * ds[ok], 'all'); b['w'] = w[ok]; out[i, 0, ok] = G.usd(b); out[i, 1, ok] = ((b.x - b.e) * b.d * 2).to_numpy() * w[ok]
        return out
    late = np.stack([table(k + q, j0) for q in range(0, 21)]); u, pos = np.unique(j0, return_inverse=True); bars = np.stack([table(k, np.full(len(k), q)) for q in u]); res = {}
    for mode in ('later', 'same_day', 'side'):
        S = np.empty(N); S25 = np.empty(N); g = np.empty(N)
        for i in range(N):
            c = (r.choice([-1, 1], ND)[k] + 1) // 2                      # one coin and one shift a day: the 12 of FAMILY and the 4 of a COMBO are one bet
            x = late[r.integers(1, 21, ND)[k], c, :, T] if mode == 'later' else bars[r.permutation(pos), c, :, T] if mode == 'same_day' else late[0, c, :, T]
            ok = ~np.isnan(x[:, 0]); S[i] = x[ok, 0].sum() / ok.mean(); S25[i] = x[ok & in25, 0].sum(); g[i] = x[ok, 1].sum() / w[ok].sum()
        res[mode] = dict(p_all=round((np.sum(S >= real.sum()) + 1) / (N + 1), 3), p_2125=round((np.sum(S25 >= real[in25].sum()) + 1) / (N + 1), 3), avg_trade_before_costs=round(float(g.mean()), 2))
    res['real_trade_before_costs'] = round(float((((t.x - t.e) * t.d * 2).to_numpy() * w).sum() / w.sum()), 2); return n, res


def scrambled(seed):
    """NQ days with every bar's move mirrored or not by a coin: same volatility, no trend left. A correct engine must average $0 on it."""
    r = np.random.default_rng(seed); B = M; f = r.choice([-1, 1], B.O.shape); g = r.choice([-1, 1], B.O.shape); gap = np.c_[np.zeros(ND), B.O[:, 1:] - B.C[:, :-1]] * g; body = (B.C - B.O) * f
    up = np.where(f == 1, B.H - B.O, B.O - B.L); dn = np.where(f == 1, B.L - B.O, B.O - B.H); O = B.O[:, :1] + np.cumsum(gap, 1) + np.c_[np.zeros(ND), np.cumsum(body, 1)[:, :-1]]
    import types; return types.SimpleNamespace(step=5, days=B.days, O=O, H=O + up, L=O + dn, C=O + body)


def coin(m, j, stop):
    """Average $ of a long and a short together at bar j on every day, before costs, with its standard error by day."""
    k = np.arange(ND); y = 0
    for d in (-1, 1): e = m.O[:, j]; b = G.book(m, k, np.full(ND, j), np.full(ND, d), e, e - d * stop, 'all'); y = y + ((b.x - b.e) * b.d).to_numpy()
    return y


def fairness():
    sc = [scrambled(s) for s in range(40)]; R = {}
    for j, nm in ((1, '09:35'), (6, '10:00'), (18, '11:00')):
        for stop in (30, 60, 100):
            y = coin(M, j, stop); z = np.mean([coin(m, j, stop) for m in sc], 0); R[f'{nm} stop {stop}'] = dict(real=round(float(y.mean()), 2), real_t=round(float(y.mean() / y.std() * ND ** .5), 1), scrambled=round(float(z.mean()), 2), scrambled_t=round(float(z.mean() / z.std() * ND ** .5), 1))
    return R


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: fair = ex.submit(fairness); R = dict(ex.map(one, V)); fair = fair.result()
    for n, o in fair.items(): print('coin trade before costs', n, o)
    json.dump(dict(checks=R, coin_trade_before_costs=fair), open(os.path.join(HERE, 'luck.json'), 'w'), indent=1, default=float); print('before costs per trade: real | later day | same day | own time      p over all (2021-25): later | same day | own time, coin side')
    for n, o in R.items(): print(f"{n:7}{o['real_trade_before_costs']:8} |" + ' |'.join(f"{o[m]['avg_trade_before_costs']:7}" for m in ('later', 'same_day', 'side')) + '      ' + ' | '.join(f"{o[m]['p_all']:.3f} ({o[m]['p_2125']:.3f})" for m in ('later', 'same_day', 'side')))
