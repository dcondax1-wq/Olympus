"""s-search: the machine search cannot see the future, pays the same as the shared simulator, and counts every rule. No network, < 60 s."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "wave26"))
import search_engine as E
H = E.H

b = H.load_bars("NQ", "5m"); b = b[(b["day"] >= "2024-09-01") & (b["day"] <= "2024-12-20")]
m = E.Market("NQ", b)
assert E.NRULES == 287928 and len(set(E.CONDS)) == 1333
assert len(m.S) == len(E.SIGNED) == 31 and len(m.R) == len(E.REGIMES) == 12

# 1. no look-ahead: scramble every bar after a cut, states and stops up to the cut must not move
rng = np.random.default_rng(1)
for cut in rng.integers(8000, len(b) - 300, 4):
    z = b.copy(); f = 1 + rng.normal(0, .02, len(b) - cut)
    for c in ("open", "high", "low", "close"):
        z.iloc[cut:, z.columns.get_loc(c)] = z[c].to_numpy()[cut:] * f
    z["high"] = z[["open", "high", "low", "close"]].max(axis=1); z["low"] = z[["open", "high", "low", "close"]].min(axis=1)
    z.iloc[cut:, z.columns.get_loc("volume")] = 7.0
    q = E.Market("NQ", z); i = (m.di[:cut], m.slot[:cut])
    assert (m.S[(slice(None),) + i] == q.S[(slice(None),) + i]).all(), "state looks ahead"
    assert (m.R[(slice(None),) + i] == q.R[(slice(None),) + i]).all(), "regime looks ahead"
    assert np.array_equal(m.atr[i], q.atr[i], equal_nan=True) and np.array_equal(m.lo12[i], q.lo12[i], equal_nan=True)

# 2. same money as tools/quant/harness.simulate on random trades, every exit, both sides
T = np.full(m.gO.shape, -1, np.int64); T[m.di, m.slot] = m.bt
can = np.argwhere(m.can); can = can[(can[:, 1] < 258) & (can[:, 0] > 25)]
n = 0
for x, (st, ex) in enumerate(E.EXITS):
    for d, sd in enumerate((1, -1)):
        pick = can[rng.choice(len(can), 60, replace=False)]
        di, sl = pick.T; r = m.dist[int(st == "2 ATR"), d][di, sl].astype(float); t = T[di, sl]
        s = pd.DataFrame({"time": t, "side": sd, "stop_pts": r})
        if ex[0] in "12" and ex.endswith("R"): s["target_pts"] = r * int(ex[0])
        if ex == "1 hour": s["exit_time"] = t + 3600
        tr = H.simulate(s, "NQ", eod_mod=955).set_index("entry_t")
        for k in range(len(t)):
            if t[k] in tr.index and (ex != "1 hour" or sl[k] < 250):
                a, w = tr.loc[t[k], "usd"] / 2 / r[k], m.P[x, d, di[k], sl[k]]
                if ex == "1 hour" and tr.loc[t[k], "reason"] == "TIME":        # harness: next open; here: that bar's close
                    assert abs(a - w) * r[k] < 6, (x, d, a, w)
                else:
                    assert abs(a - w) < 2e-3, (x, d, a, w, tr.loc[t[k]])
                n += 1
assert n > 500, n

# 3. a rule's daily series = its first signal by hand
F = m.firsts(); rows = E.day_rows(m, "2024-10-15", "2024-12-20")
for k in rng.integers(0, E.NRULES, 200):
    c, w, x, md = E.unrank(k); i, j, kind = E.CONDS[c]; y = E.pnl_block(m.P, F[c:c + 1], rows)[0, w, x, md]
    for a, dd in enumerate(rows[::7]):
        exp = 0.0
        for s in range(E.WINDOWS[w][1], E.WINDOWS[w][2]):
            if not m.can[dd, s]: continue
            v = m.S[i, dd, s - 1]
            ok = v != 0 and (kind == 0 or (kind == 2 and m.R[j, dd, s - 1]) or (abs(kind) == 1 and m.S[j, dd, s - 1] == v * kind))
            side = v if md < 3 else -v
            if ok and (md % 3 == 0 or (md % 3 == 1) == (side == 1)):
                exp = m.P[x, 0 if side == 1 else 1, dd, s]; break
        assert abs(y[a * 7] - exp) < 1e-6, (E.rule_name(k), dd)
print("ok", n, "trades matched the shared simulator")
