"""research/kit/bayes.py tests (ASC-024): the Student-t / NIG maths by hand, and the published research/lab/edge_post.json
(asof, both strategies, the calibration rule: stays positive on 2026-like trades in >= 95% of runs, median detection delay
reported and reproduced).

    python -X utf8 -m tests.test_bayes_edge        # ~10 s, no market data needed
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
from kit import bayes as BY  # noqa: E402

FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def maths():
    print("-- maths")
    check(abs(BY.t_cdf(1.0, 1) - 0.75) < 1e-9, "t(1 dof) = Cauchy: P(T <= 1) = 0.75")
    check(abs(BY.t_cdf(0.0, 7) - 0.5) < 1e-12 and abs(BY.t_cdf(-2.0, 5) + BY.t_cdf(2.0, 5) - 1) < 1e-12, "t CDF symmetric")
    check(abs(BY.t_cdf(2.0, 2) - (0.5 + 2 / (2 * math.sqrt(2 + 4)))) < 1e-9, "t(2 dof): P(T <= 2) = 1/2 + t / (2 sqrt(2 + t^2))")
    check(abs(BY.t_cdf(1.959964, 1e6) - 0.975) < 1e-4, "t(inf) -> normal 97.5% at 1.96")
    check(abs(BY.t_cdf(BY.t_ppf(0.9, 9), 9) - 0.9) < 1e-9, "t_ppf inverts t_cdf")
    pr = {"m0": 0.2, "k0": 10.0, "a0": 5.0, "b0": 5.0 * 4.0}
    x = np.array([1.0, -1.0, 3.0, -1.0])
    po = BY.posterior(pr, x)
    k, m = 14.0, (10 * 0.2 + 4 * 0.5) / 14
    a = 7.0
    b = 20.0 + 0.5 * ((x - 0.5) ** 2).sum() + 10 * 4 * (0.5 - 0.2) ** 2 / (2 * 14)
    check(abs(po["mean"] - m) < 1e-12 and abs(po["scale"] - math.sqrt(b / (a * k))) < 1e-12 and po["nu"] == 14,
          f"NIG update by hand: mean {m:.4f}, scale {math.sqrt(b / (a * k)):.4f}, 14 dof")
    check(abs(BY.p_pos_path(pr, x)[-1] - po["p_pos"]) < 1e-12, "running path ends at the batch posterior")
    p = BY.prior_from(np.r_[np.ones(50), -np.ones(50)] + 0.1, 30)
    check(p["k0"] == 30 and abs(p["m0"] - 0.1) < 1e-12 and abs(p["b0"] / p["a0"] - np.var(np.r_[np.ones(50), -np.ones(50)], ddof=1)) < 1e-12,
          "prior worth k0 trades: mean and variance of the backtest")


def published():
    print("-- research/lab/edge_post.json")
    o = json.load(open(BY.OUT, encoding="utf-8"))
    check(bool(o.get("asof")) and set(o["strategies"]) == {"LIT", "ATLAS"} and len(o.get("readout", "")) > 100, f"asof {o.get('asof')}, LIT + ATLAS, read-out")
    t, f = BY.load_inputs()
    for name, bot in (("LIT", "lit"), ("ATLAS", "atlas")):
        s = o["strategies"][name]
        check(s["forward"]["trades"] == int((f["bot"] == bot).sum()) and s["prior"]["trades"] == int((t["bot"] == bot).sum()),
              f"{name}: {s['prior']['trades']} backtest + {s['forward']['trades']} forward trades = the files (nothing invented)")
        pk = s["picked"]
        check(pk["stays_positive"] >= 0.95, f"{name}: on 2026-like trades P(edge>0) stays >= 50% in {pk['stays_positive']:.1%} of runs (>= 95%)")
        check(pk["bad_median_delay"] is not None and pk["bad_crossed_share"] > 0,
              f"{name}: 2021-25-like trades cross below 50% in {pk['bad_crossed_share']:.0%} of runs, median {pk['bad_median_delay']} trades")
        ok = [r for r in s["calibration"] if r["false_alarm"] <= BY.FALSE_ALARM_MAX]
        check(ok and ok[0]["k0"] == pk["k0"], f"{name}: k0 {pk['k0']} = the smallest k0 with <= 5% false alarms (rule fixed before the run)")
        b = t[t["bot"] == bot]
        rows, pick = BY.calibrate(b["r"].to_numpy(), b[b["day"] >= "2026-01-01"]["r"].to_numpy(),
                                  b[b["day"] < "2026-01-01"]["r"].to_numpy(), k0_grid=(pk["k0"],))
        check(pick == pk, f"{name}: the picked calibration row reproduces exactly (seeded)")
        po = BY.posterior(BY.prior_from(b["r"].to_numpy(), pk["k0"]), f[f["bot"] == bot]["r"].to_numpy(float))
        check(abs(po["p_pos"] - s["posterior"]["p_edge_pos"]) < 1e-3, f"{name}: posterior P(edge>0) {po['p_pos']:.3f} reproduces")
        bb = s["skew_check_bootstrap"]["p_pos"]
        check(abs(bb - s["posterior"]["p_edge_pos"]) < 0.1, f"{name}: skew check (Bayesian bootstrap {bb:.2f}) within 0.10 of the t posterior")


if __name__ == "__main__":
    maths()
    published()
    print(f"\n{'ALL OK' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    sys.exit(1 if FAILS else 0)
