"""s-book lane: the walk-forward pick never sees the future, one account never hedges, nothing is held past 15:55, luck rebuild is symmetric.
Run: python -X utf8 -m tests.test_w26_s_book   (needs numba, the lane's research engine; skips cleanly without it)"""
import json, os, sys, types
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "research", "wave26", "s-book"); sys.path.insert(0, D)


def main():
    r, a = (json.load(open(os.path.join(D, f))) for f in ("results.json", "attack.json"))
    p = {x["period"]: x for x in r["books"]["MAIN"]["account"]}
    assert p["2023-25"]["net"] < 0 and a["books"]["CLEAN K8"]["account"][0]["net"] < 0          # the verdict in REPORT.md rests on these
    assert a["nulls"]["SIDE"]["clean_main_p"] > .05 and a["nulls"]["DAY_AFTER"]["clean_main_p"] > .05
    try:
        import numba  # noqa: F401
    except ImportError:
        print("ok (numbers only; numba is not here)"); return
    import numpy as np, pandas as pd
    import core as C
    rng = np.random.default_rng(1); nd, R = 400, 12; x = rng.normal(5, 100, (nd, R)) * (rng.random((nd, R)) < .6)
    M = np.stack([np.maximum(x, 0), np.maximum(-x, 0), (x != 0) * 1.0]); mo = np.array([200, 250, 300, 400])
    P, _ = C.pick(M, mo, 5, 10**6, 40, 1.05, .30, False); M2 = M.copy(); M2[:, 250:] = rng.random((3, 150, R)) * 999
    P2, _ = C.pick(M2, mo, 5, 10**6, 40, 1.05, .30, False)
    assert (P[:2] == P2[:2]).all() and (P[2] != P2[2]).any(), "the pick must use only days before its month"
    for q, e in zip(P, mo):
        k = q[q >= 0]; c = np.corrcoef(x[:e, k].T) - np.eye(len(k)); assert c.max() < .30
    # a made-up market of 60 days, 18:00 to 17:00
    n, bars = 60, 276; cm = np.tile(np.arange(bars) * 5, n); c = 20000 + np.cumsum(rng.normal(0, 6, n * bars)); o = np.r_[20000, c[:-1]]
    m = types.SimpleNamespace(pv=2.0, O=o, C=c, H=np.maximum(o, c) + 3, L=np.minimum(o, c) - 3, cm=cm, T=np.arange(n * bars) * 300, days=pd.bdate_range("2026-01-01", periods=n),
                              di=np.repeat(np.arange(n), bars), d0=np.arange(n) * bars, d1=(np.arange(n) + 1) * bars, atr=np.full(n, 200.0))
    k = 900; ib = np.sort(rng.integers(0, n * bars - 300, k)); s = rng.choice([-1, 1], k); ex = ib + rng.integers(1, 250, k)
    T = pd.DataFrame({"rule": rng.choice(list("ABC"), k), "entry_t": m.T[ib], "exit_t": m.T[ex], "side": s, "entry": o[ib] + s * .25, "exit": o[ex] - s * .25,
                      "risk_pts": rng.uniform(5, 200, k), "target": np.nan, "reason": "TIME"})
    F = C.dayflat(T, m); assert (F.ent < C.CUT).all() and (m.cm[np.minimum(F.jx, len(cm) - 1)] <= C.CUT).all() and (F.jx <= m.d1[F.di]).all()
    B, dly, low = C.account(F, m, np.ones((n, 3)), list("ABC"), np.ones((n, 3)))
    assert len(B) > 50 and (B.q >= 1).all() and (B.q * B.risk * 2 <= 250.01).all() and (low <= np.minimum(dly, 0) + 1e-6).all() and abs(dly.sum() - B.usd.sum()) < 1e-6
    for t in range(0, n * bars, 7):
        w = B[(B.ib <= t) & (B.jx > t)]; assert len(w) <= 2 and w.side.nunique() <= 1 and w.q.sum() <= 20, "two sides or too much at once"
    F["risk"], F["tgt_pts"] = 1e6, 1e9; u, v = C.reb(F, m), C.reb(F, m, side=-F.side.to_numpy(np.int64)); g = np.isfinite(u)
    assert np.allclose((u + v)[g] / F.q[g], -2 * 1.0 - 2 * 1.9), "a trade and its mirror must cost exactly two sets of costs"
    print("ok")


if __name__ == "__main__":
    main()
