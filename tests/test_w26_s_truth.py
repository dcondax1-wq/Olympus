"""s-truth (wave 12-26): the coin-flip tape keeps the volatility and loses the direction, the cost levels add up, and the report's numbers are the
result files' numbers.   python -X utf8 -m tests.test_w26_s_truth"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANE = os.path.join(ROOT, "research", "wave26", "s-truth")
sys.path.insert(0, LANE)
import numpy as np  # noqa: E402

import lib as L  # noqa: E402


def j(n):
    return json.load(open(os.path.join(LANE, n + ".json"), encoding="utf-8"))


def test_flip():
    df = L.tape().tail(40000).reset_index(drop=True)
    f, _ = L.flip(df, np.random.default_rng(1))
    rng = lambda d: (d.high - d.low).to_numpy()
    assert np.allclose(rng(df), rng(f))                                             # every bar as tall as it was
    assert np.allclose(np.abs(np.diff(df.close)), np.abs(np.diff(f.close)))         # every move as big as it was
    assert (f.high >= f[["open", "close"]].max(axis=1) - 1e-9).all() and (f.low <= f[["open", "close"]].min(axis=1) + 1e-9).all()
    up = np.sign(np.diff(df.close)) == np.sign(np.diff(f.close))
    assert 0.45 < up.mean() < 0.55
    assert np.allclose((f.close * 4) % 1, 0)                                        # still on the tick grid


def test_costs():
    u = {"pts": 20.0, "ex": "TARGET", "risk": 25.0}
    assert L.micros(25.0) == 5 and L.micros(400.0) == 1 and L.micros(1.0) == 20
    assert abs(L.one(u) - 38.10) < 1e-9 and abs(L.one(u, "CM") - 34.60) < 1e-9      # 7 more ticks in = $3.50, a target pays none on the way out
    assert abs(L.one({**u, "ex": "STOP"}, "CH") - (38.10 - 5.5 - 4.5)) < 1e-9


def test_results():
    p = j("parity")
    assert all(p[m]["stored"] == p[m]["here"] == p[m]["same"] and p[m]["pts_off"] == 0 for m in L.MEM)
    assert abs(p["book"]["net_C1"] - p["book"]["published_net_C1"]) <= 2
    assert j("side")["max_resim_gap_R"] < 1e-9
    n = j("null")
    assert n["rules_unchanged"]["markets"] >= 200
    assert j("cut")["missed"] == []
    rep = open(os.path.join(LANE, "REPORT.md"), encoding="utf-8").read()
    h = j("ranges")["true"]["honest"]["CM"]
    lo, hi = h["long_run_5_95"]
    for x in (h["mean_mo"], lo, hi):
        assert re.search(re.escape(f"{'-' if x < 0 else ''}${abs(x):,}"), rep), x


if __name__ == "__main__":
    for f in (test_flip, test_costs, test_results):
        f()
        print("ok", f.__name__)
