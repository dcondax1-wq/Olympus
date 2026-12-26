"""s-days (research/wave26/s-days): the facts never see the future, the fast score = a plain loop, the picker only uses the past, the report = the files.
    python3 -X utf8 tests/test_w26_s-days.py"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANE = os.path.join(ROOT, "research", "wave26", "s-days")
sys.path.insert(0, LANE)
import cells as C  # noqa: E402
import more as M  # noqa: E402
import run as R  # noqa: E402

X, CK = C.cells()


def fake(seed=1, n=900):
    rng = np.random.default_rng(seed)
    d = X.index[np.sort(rng.integers(0, len(X), n))].strftime("%Y-%m-%d")
    a = rng.normal(10, 250, n)
    return pd.DataFrame({"day": d, "A": a, "B": a - 40, "late": rng.random(n) < .35})


def test_no_peek():
    M.FULL = C.facts()
    M.FULLDAYS = M.FULL[0].index
    r = M.no_peek(6, seed=99)
    assert r["facts_checked"] > 200 and r["n_different"] == 0, r


def test_fast_score_is_the_plain_loop():
    t = fake()
    G = R.Grid(t, X, CK)
    g, _ = G.score()
    on = {c: dict(zip(X.index.strftime("%Y-%m-%d"), X[c])) for c in ("fri", "on_range_high", "gamma_neg", "open_above")}
    for c, m in on.items():
        for j, (a, z) in enumerate(R.PER.values()):
            s = sum(r.A for r in t.itertuples() if a <= r.day <= z and m[r.day] and (CK[c] != "O" or r.late))
            assert abs(-s - g[G.names.index(c), j]) < 1e-6, c


def test_picker_uses_only_the_past():
    t = fake(2)
    t2 = t.copy()
    fut = t2.day >= "2025-01-01"
    t2.loc[fut, "A"] = -5 * t2.loc[fut, "A"]
    p1, p2 = (R.Grid(x, X, CK).selector(-1.0)[3] for x in (t, t2))
    assert all(p1[m] == p2[m] for m in p1 if m <= "2025-01") and any(p1.values())
    assert any(p1[m] != p2[m] for m in p1 if m > "2025-01")


def test_report_matches_files():
    r = json.load(open(os.path.join(LANE, "results.json")))
    m = json.load(open(os.path.join(LANE, "more.json")))
    s = open(os.path.join(LANE, "REPORT.md"), encoding="utf-8").read()
    assert r["cells"] == 62 and r["pass_all_periods"] == [] and r["better_costs_A"] == []
    assert f"{r['before_0930']} of {r['trades']:,}" in s and f"${r['net_before_0930']:,}" in s
    assert f"${-r['selector']['-1.0']['gain']:,}" in s and f"{m['A1_pairs']['pairs_tested']} pairs" in s
    for c in ("on_range_low", "on_range_high", "gap_abs_high", "gap_abs_low", "open_above", "prev_trend_up", "prev_trend_down", "prev_inside", "gamma_neg", "gex_low",
              "vix_high", "vix_vix3m_high", "vxn_vix_high", "fri", "opex_week"):
        want = " / ".join(f"{v:+,}" for v in r["rows"][c]["gainA"])
        assert want in s, (c, want)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
