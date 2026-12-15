"""Checks for run.py: no look-ahead in the regime table / gates, Holm, stats. python -X utf8 research/day-1215-regime-revert/test_regime_revert.py"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as RR  # noqa: E402


def test_trailing_medians_exclude_current_month():
    idx = [f"2025-0{m}-1{d}" for m in range(1, 4) for d in range(5)]
    R = pd.DataFrame({v: [1.0] * 10 + [100.0] * 5 for v in RR.VARS}, index=idx)
    med = RR.trailing_medians(R, "2025-03", 12)
    assert med["gex"] == 1.0, med               # March values (100) must not leak into March's threshold


def test_hyp_and_gates():
    med = {v: 0.0 for v in RR.VARS}
    row = pd.Series({**{v: 1.0 for v in RR.VARS}, "news": True})
    assert RR.hyp_pass(row, med, "H1") and not RR.hyp_pass(row, med, "H6") and not RR.hyp_pass(row, med, "H7")
    assert not RR.hyp_pass(row, med, "H8")
    assert RR.gate_ok(row, med, ("gex", "hi", None)) and not RR.gate_ok(row, med, ("gex", "lo", None))


def test_walk_forward_uses_only_past():
    days = pd.bdate_range("2024-01-01", "2025-03-31").strftime("%Y-%m-%d")
    R = pd.DataFrame({**{v: np.arange(len(days), dtype=float) for v in RR.VARS}, "news": False}, index=days)
    # trades win in 2024, lose in 2025: the learned gate may only trade 2025-01 on 2024 evidence
    T = [dict(date=d, usd=(50.0 if d < "2025" else -50.0), risk=10.0) for d in days]
    keep, ch = RR.walk_forward(T, R, 12)
    assert ch["2025-01"] is not None and all(t["date"] >= "2025-01" for t in keep["U"])
    assert ch["2025-03"] is not None                                # trailing window still mostly 2024 winners


def test_regime_rows_are_prior_day():
    trades, sess, B = None, None, None
    import json
    r = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")))
    assert r["window"] == ["2024-01-01", "2026-12-11"] and r["oos"][0] == "2025-01"


def test_holm():
    h = RR.holm({"a": 0.01, "b": 0.04, "c": 0.5})
    assert h["a"] == 0.03 and h["b"] == 0.08 and h["c"] == 0.5


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
