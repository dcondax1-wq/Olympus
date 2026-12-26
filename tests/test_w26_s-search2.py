"""s-search2: event rules cannot see the future, pay the same as the shared simulator, and count every rule. No network, < 60 s."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "wave26"))
import search2_engine as E2
H = E2.E.H
b = H.load_bars("NQ", "5m"); b = b[(b["day"] >= "2024-08-01") & (b["day"] <= "2024-12-20")]
m = E2.Market2("NQ", b); rng = np.random.default_rng(2)
assert E2.NRULES == 422280 and len(E2.EVENTS) == 69 and len(E2.CTX) == 17
quiet = [E2.EVENTS[i] for i in range(69) if not (m.S[i] == 1).any() or not (m.S[i] == -1).any()]; assert not quiet, quiet
for cut in rng.integers(8000, len(b) - 300, 6):
    z = b.copy(); f = 1 + rng.normal(0, .02, len(b) - cut)
    for c in ("open", "high", "low", "close"): z.iloc[cut:, z.columns.get_loc(c)] = z[c].to_numpy()[cut:] * f
    z["high"] = z[["open", "high", "low", "close"]].max(axis=1); z["low"] = z[["open", "high", "low", "close"]].min(axis=1); z.iloc[cut:, z.columns.get_loc("volume")] = 7.0
    q = E2.Market2("NQ", z); i = (m.di[:cut], m.slot[:cut])
    bad = [E2.EVENTS[e] for e in range(69) if (m.S[e][i] != q.S[e][i]).any()] + [E2.CTX[e] for e in range(17) if (m.X[e, 0][i] != q.X[e, 0][i]).any() or (m.X[e, 1][i] != q.X[e, 1][i]).any()]
    assert not bad, ("looks ahead", bad)
    j = (m.di[:cut], m.slot[:cut]); assert np.array_equal(m.dist[(slice(None), slice(None)) + j], q.dist[(slice(None), slice(None)) + j], equal_nan=True), "stop looks ahead"
T = np.full(m.gO.shape, -1, np.int64); T[m.di, m.slot] = m.bt; can = np.argwhere(m.can); n = 0
for x, (st, ex) in enumerate(E2.EXITS):
    for d, sd in enumerate((1, -1)):
        di, sl = can[rng.choice(len(can), 50, replace=False)].T; r = m.dist[x // 3, d][di, sl].astype(float); t = T[di, sl]; s = pd.DataFrame({"time": t, "side": sd, "stop_pts": r})
        if x % 3 < 2: s["target_pts"] = r * E2.TARGETS[x % 3][1]
        tr = H.simulate(s, "NQ", eod_mod=955).drop_duplicates("entry_t").set_index("entry_t")
        for k in range(50):
            if t[k] in tr.index: a, w = tr.loc[t[k], "usd"] / 2 / r[k], m.P[x, d, di[k], sl[k]]; assert abs(a - w) < 3e-3, (x, d, a, w); n += 1
assert n > 900, n
F = m.firsts(); rows = np.flatnonzero(m.can.any(1))[-40:]
for k in rng.integers(0, E2.NRULES, 200):
    c, w, x, md = E2.unrank(k); e, q = divmod(c, 17); y = E2.pnl_block(m.P, F[c:c + 1], rows)[0, w, x, md]
    for a in range(0, 40, 5):
        exp, dd = 0.0, rows[a]
        for s in range(E2.WINDOWS[w][1], E2.WINDOWS[w][2]):
            v = m.S[e, dd, s - 1]; side = v if md < 3 else -v
            if m.can[dd, s] and v != 0 and m.X[q, 0 if v == 1 else 1, dd, s - 1] and (md % 3 == 0 or (md % 3 == 1) == (side == 1)): exp = m.P[x, 0 if side == 1 else 1, dd, s]; break
        assert abs(y[a] - exp) < 1e-6, E2.rule_name(k)
print("ok", n, "trades matched the shared simulator")
