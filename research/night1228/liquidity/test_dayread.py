"""no-look-ahead rule for stage G (trend day state + the dip): python -X utf8 test_dayread.py
Both data feeds (bars and the noise band's own CSV load) get nonsense after the signal bar and everything is rebuilt; what was known up to that bar must not change."""
import copy, os
import numpy as np, liq as E, dayread as G
rd = G.S.pd.read_csv; CSV = os.path.join(G.S.ROOT, "data", "NQ_5m.csv"); FULL = rd(CSV); real = E.core.Bars; n = 0; seen = {"R": 0, "M": 0}
def days(B, a, z, t=None):
    d = FULL[(FULL.time >= a) & (FULL.time <= z)].reset_index(drop=True)
    if t is not None:                                            # nonsense after time t
        x = d.time > t; k = np.arange(int(x.sum())); v = float(d.close[~x].iloc[-1]) + 500 * (-1.) ** (k // 7)
        for c in ("open", "high", "low", "close"): d[c] = d[c].astype(float); d.loc[x, c] = v
    G.S.pd.read_csv = lambda p, *q, **k: d.copy() if p == CSV else rd(p, *q, **k)
    try: return G.S.Days()
    finally: G.S.pd.read_csv = rd
def mk(b, D):
    E.core.Bars = lambda *a, **q: b
    try: m = E.Mkt("NQ")
    finally: E.core.Bars = real
    st, back = G.states(m, B=D); return m, st, back
for a, z in (("2022-05-01", "2022-10-31"), ("2025-01-01", "2025-06-30"), ("2026-05-01", "2026-10-15")):
    B = real("NQ", 5, start=a, end=z); t0, t1 = int(B.t[0]), int(B.t[-1]); i0 = np.r_[0, B.end5[:-1]]; M, st, back = mk(B, days(B, t0, t1))
    for en in "RM":
        full = G.dips(M, st, en); js = np.array([q[0] for q in full]); seen[en] += len(js)
        for cut in np.random.default_rng(3).choice(js, min(10, len(js)), replace=False):
            nb = copy.copy(B)
            for c in "ohlc": v = getattr(B, c).copy(); v[cut + 1:] = v[cut] + 500 * (-1.) ** (np.arange(len(v) - cut - 1) // 7); setattr(nb, c, v)
            nb.h5 = np.maximum.reduceat(nb.h, i0); nb.l5 = np.minimum.reduceat(nb.l, i0); nb.c5 = nb.c[B.end5 - 1]
            # days cut short by nothing: same calendar, only prices change, so the full-session list stays the same
            m2, s2, b2 = mk(nb, days(B, t0, t1, int(B.t[cut]))); lo = M.ds[M.di[cut]]; g = lambda S: [q for q in S if lo <= q[0] <= cut]
            assert g(full) and g(full) == g(G.dips(m2, s2, en)), (en, cut, g(full), g(G.dips(m2, s2, en)))
            assert np.array_equal(st[lo:cut + 1], s2[lo:cut + 1], equal_nan=True) and np.array_equal(back[lo:cut + 1], b2[lo:cut + 1]); n += 1
            assert not np.array_equal(M.c[cut + 1:], m2.c[cut + 1:])       # the nonsense really is there
print(f"no look-ahead in stage G: {n} signal bars rebuilt identically (from {seen['R']} type R and {seen['M']} type M signals)")
