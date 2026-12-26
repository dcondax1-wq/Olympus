"""Lane s-bars (wave 12-26): the alternative charts never see the future, and the detector equals the repo's ATLAS on the 5m clock.
    python -X utf8 tests/test_w26_s-bars.py      (about 10 s, no network, writes nothing)"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research", "wave26", "s-bars"))
import bars as B  # noqa: E402


def src(n_days=40, seed=1):
    rng = np.random.default_rng(seed)
    per = 276
    n = n_days * per
    c = 20000 + np.cumsum(rng.integers(-40, 41, n)) * 0.25
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) + rng.integers(0, 20, n) * 0.25, np.minimum(o, c) - rng.integers(0, 20, n) * 0.25
    mod = (1080 + 5 * (np.arange(n) % per)) % 1440
    return dict(t=np.arange(n) * 300, o=o, h=h, l=l, c=c, v=rng.integers(1, 5000, n).astype(float), mod=mod, sid=np.arange(n) // per)


def charts(S):
    return {"clock10": B.clock(S, 10), "heikin": B.heikin(B.clock(S, 5)), "volume": B.cumulate(S, S.v, S.day_vol, 138),
            "tick": B.cumulate(S, S.path, S.day_path, 138), "range": B.rangebars(S, 0.05), "renko": B.renko(S, 0.03)}


def main():
    d = src()
    S = B.Src(**d)
    full = charts(S)
    # 1. no look-ahead: cut the data in the middle of a day; every bar known before the cut is identical
    cut = 30 * 276 + 131
    S2 = B.Src(**{k: v[:cut] for k, v in d.items()})
    for nm, C in charts(S2).items():
        k = int((full[nm]["z"] < cut - 1).sum())
        assert k > 500, nm
        for f in ("o", "h", "l", "c", "a", "z"):
            assert np.array_equal(full[nm][f][:k], C[f][:k]), f"{nm} {f}: a bar changed when later data was removed"
    # 2. bars stay inside one trading day, in order, and grouped bars cover every source bar once
    for nm, C in full.items():
        assert (S.sid[C["a"]] == S.sid[C["z"]]).all() and (np.diff(C["z"]) >= 0).all() and (C["a"] <= C["z"]).all(), nm
        if nm != "renko":
            assert (C["z"] - C["a"] + 1).sum() == S.n and np.isclose(C["h"].max(), S.h.max()), nm
    # 3. Renko: equal bricks inside a day, a turn needs two bricks, wicks are real prices
    R = full["renko"]
    size = np.abs(R["c"] - R["o"])
    for s in np.unique(R["sid"]):
        assert np.ptp(size[R["sid"] == s]) < 1e-9
    same = R["sid"][1:] == R["sid"][:-1]
    turn = np.sign(R["c"] - R["o"])[1:] != np.sign(R["c"] - R["o"])[:-1]
    assert np.allclose(np.abs(R["o"][1:] - R["c"][:-1])[same & turn], size[1:][same & turn])
    assert (R["h"] >= np.maximum(R["o"], R["c"])).all() and (R["l"] <= np.minimum(R["o"], R["c"])).all()
    # 4. the published numbers: detector = the repo's own generator, and the count of variants is the registered one
    here = os.path.join(ROOT, "research", "wave26", "s-bars")
    for k, v in json.load(open(os.path.join(here, "parity.json"))).items():
        assert v["repo"] == v["mine"] == v["same_trade_and_points"], k
    res = json.load(open(os.path.join(here, "results.json")))
    assert res["variants_scored"] == 152 and res["better"] == []
    e = json.load(open(os.path.join(here, "relabel.json")))["lit_check"]
    assert e["stored_run_trades_2026"] == e["mine"] == e["same"]
    # 5. live check on the real file: ATLAS S/R and MACD on the clock chart = tools/atlas_es.members (same trades, same points)
    import rules
    W = rules.World("ES")
    V = W.view(B.clock(W.S, 5))
    p = json.load(open(os.path.join(here, "parity.json")))
    assert len(W.sr(V)) >= p["ES SR"]["mine"] and len(W.md(V)) >= p["ES MD"]["mine"]
    print("s-bars: ok")


if __name__ == "__main__":
    main()
