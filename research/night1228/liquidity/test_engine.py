"""hand-worked checks of the fills, the pools and the no-look-ahead rule: python -X utf8 research/night1228/liquidity/test_engine.py"""
import numpy as np, liq as E
class Fake: pass
def fake(bars, eod=None):
    m = Fake(); a = np.array(bars, float); m.o, m.h, m.l, m.c = a.T; m.n = len(a); m.di = np.zeros(m.n, int); m.de = np.array([m.n])
    m.ds = np.array([0]); m.eod = np.array([m.n if eod is None else eod]); m.pv = 2.; return m
# long at 100 -> fill 101 (4 ticks), stop 95 -> risk 6, 2R target 113 needs 113.25
m = fake([[100, 102, 99, 101], [101, 113, 100, 112], [112, 113.25, 111, 113]])
w = E.walk(m, 0, 1, 95., ("R", 2.)); assert (w["fill"], w["tp"], w["why"], w["x"]) == (101, 113, "TARGET", 2) and abs(w["usd"] - (24 - 1.9)) < 1e-9, w
# stop and target in one bar = stop, 2 ticks worse
m = fake([[100, 120, 94, 101]]); w = E.walk(m, 0, 1, 95., ("R", 2.)); assert w["why"] == "STOP" and w["px"] == 94.5 and abs(w["usd"] - (-13 - 1.9)) < 1e-9
# gap through the stop fills at the open, 2 ticks worse; short side
m = fake([[100, 101, 99, 100], [108, 109, 107, 108]]); w = E.walk(m, 0, -1, 105., ("R", 2.)); assert w["fill"] == 99 and w["px"] == 108.5 and w["why"] == "STOP"
# time exit at the eod bar's open, 1 tick worse; low = worst open loss
m = fake([[100, 101, 98, 100], [103, 104, 102, 103], [106, 140, 60, 106]], eod=2); w = E.walk(m, 0, 1, 90., None); assert w["why"] == "TIME" and w["px"] == 105.75 and w["low"] == -3 * 2 - 1.9
# open already past the stop = no trade
assert E.walk(fake([[94, 95, 93, 94]]), 0, 1, 95., None) is None
print("fills ok")
M = E.Mkt("NQ")
import pandas as pd
k = 700; g = pd.DataFrame(dict(h=M.h, l=M.l, e=M.e, d=M.di)); D = g[g.d == k]; P = g[g.d == k - 1]
L = M.L[(M.L.b0 >= M.ds[k]) & (M.L.b0 < M.de[k]) & (M.L.ty != "EQ")].set_index(["ty", "d"]).px
assert L["PD", 1] == P.h.max() and L["AS", -1] == D[D.e < 360].l.min() and L["LO", 1] == D[(D.e >= 480) & (D.e < 660)].h.max() and L["ON", -1] == D[D.e < 930].l.min()
# no look-ahead: poison every bar after a signal bar, rebuild pools / swings / touches from the poisoned bars, the signals up to there must not change
import copy
n = 0
for a, z in (("2023-01-01", "2023-05-31"), ("2026-05-01", "2026-10-15")):
    B = E.core.Bars("NQ", 5, start=a, end=z); real = E.core.Bars
    def mk(b):
        E.core.Bars = lambda *a, **q: b
        try: return E.Mkt("NQ")
        finally: E.core.Bars = real
    M = mk(B); i0 = np.r_[0, B.end5[:-1]]
    sets = {"M": E.signals, "R": lambda m: E.signals(m, entry="R"), "go": E.follow, "po3": lambda m: E.po3(m, "UN", (360, 870), 1080)}
    full = {q: f(M) for q, f in sets.items()}
    for q, f in sets.items():
        js = np.array([x[0] for x in full[q]])
        for cut in np.random.default_rng(1).choice(js, min(12, len(js)), replace=False):
            nb = copy.copy(B)
            for c in "ohlc": v = getattr(B, c).copy(); v[cut + 1:] = v[cut] + 500 * (-1) ** (np.arange(len(v) - cut - 1) // 7); setattr(nb, c, v)
            nb.h5 = np.maximum.reduceat(nb.h, i0); nb.l5 = np.minimum.reduceat(nb.l, i0); nb.c5 = nb.c[B.end5 - 1]
            lo = M.ds[M.di[cut]]; g = lambda S: [x[:3] for x in S if lo <= x[0] <= cut]
            assert g(full[q]) == g(f(mk(nb))), (q, cut); n += 1
            m2 = mk(nb)                                                     # and the opposite pool a trade would aim at
            j, s = [(x[0], x[1]) for x in full[q] if x[0] == cut][0]; assert M.opp(s, j, M.c[j], 10.) == m2.opp(s, j, M.c[j], 10.), ("opp", q, cut)
print(f"no look-ahead: {n} signal bars rebuilt identically with the future replaced by nonsense")
# the batch walker used for random twins gives the same dollars as the single one
W = E.run(M, E.signals(M), "2R", 2) + E.run(M, E.signals(M, entry="R"), "EOD", 2); g = np.random.default_rng(2)
i = np.array([w["i"] for w in W]) + g.integers(-20, 20, len(W)); s = g.choice([1, -1], len(W)); r = np.array([w["risk"] for w in W]); mu = g.choice([1.5, 2., 1e6], len(W))
a = E.walk_many(M, i, s, r, mu, np.full(len(W), np.nan)); b = [E.walk(M, x, int(d), M.o[x] + d - d * q, None if u > 9 else ("R", u)) for x, d, q, u in zip(i, s, r, mu)]
b = np.array([np.nan if w is None else w["usd"] for w in b]); assert np.allclose(a, b, equal_nan=True), (a - b)[~np.isclose(a, b, equal_nan=True)][:5]
print("batch walker =", len(W), "single walks")
