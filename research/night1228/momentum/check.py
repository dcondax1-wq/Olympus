"""Engine checks before any result is read: bars, no look-ahead, stops, flat times, and the old s-trend C8s numbers at its own fills."""
from engine import *
m = Mkt("NQ"); print(m.days[0].date(), m.days[-1].date(), m.nd, "days")
B = m.bars(60); h = H.load_bars("NQ", "1h"); i = h.index.get_indexer(m.idx[B["i0"]]); ok = i >= 0
print("1h bars built", len(B["C"]), "in file", len(h), "matched", ok.sum(), "same close", round(np.mean(np.abs(h["close"].to_numpy()[i[ok]] - B["C"][ok]) < .26), 4), "same high", round(np.mean(np.abs(h["high"].to_numpy()[i[ok]] - B["H"][ok]) < .26), 4))
for r, f in RULES.items():
    t = f(m); i, j = t["i"].to_numpy(np.int64), t["j"].to_numpy(np.int64); d = m.day
    assert (d[i] == d[j]).all(), r; assert (j <= m.out[d[i]]).all(), r; assert (i[1:] >= j[:-1]).all(), (r, "overlap"); assert (m.seg[i] != m.seg[j]).sum() <= 1, (r, "roll")  # the 2026-12-11 switch happened at midnight, inside a session
    k = t["kind"].to_numpy(); inside = lambda p, q: ((p <= m.Hi[q] + 1e-9) & (p >= m.L[q] - 1e-9)).mean()
    print(f"{r:6s} {len(t):5d} pieces, entry price inside its bar {inside(t['in'].to_numpy(), i):.3f}, exit inside {inside(t['out'].to_numpy(), j):.3f}, exits {dict(zip(*np.unique(k, return_counts=True)))}, longs {np.mean(t['side'] == 1):.2f}, median stop {np.median(t['dist']):.0f}")
# look-ahead: cut the data at a random bar; every trade closed before the cut must be identical
import copy
rng = np.random.default_rng(1)
for r in ("T20", "T55", "DT", "MA", "CTA", "VOTE", "TS", "D200", "D20", "GAO2"):
    full = RULES[r](m)
    for d in rng.integers(700, m.nd - 5, 3):
        c = copy.copy(m); e = m.d1[d] + 1
        for a in ("O", "Hi", "L", "C", "T", "mod", "seg", "since", "day", "trade"): setattr(c, a, getattr(m, a)[:e])
        c.n, c.nd = e, d + 1; c.days, c.d0, c.d1, c.out, c.idx = m.days[:d + 1], m.d0[:d + 1], m.d1[:d + 1], m.out[:d + 1], m.idx[:e]
        x = RULES[r](c); y = full[full["j"] < e].reset_index(drop=True); assert len(x) == len(y) and np.allclose(x.to_numpy(float), y.to_numpy(float)), (r, d, len(x), len(y))
print("cutting the future off changes nothing: ok")
