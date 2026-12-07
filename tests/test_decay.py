"""research/kit/decay.py tests (ASC-035 forward bands + ASC-026 decay detection): the SPRT / CUSUM / helper maths by hand, the
published research/lab/decay.json + forward_bands.json (forward = the backtest twin, counts match ext_trades.csv, fans p5..p95
for N = 1..100, simulated false alarms <= 10% per 100 trades, LIT not alarmed yet), and a reproduction of the LIT decay state.

    python -X utf8 -m tests.test_decay        # ~15 s, no market data needed
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
from kit import decay as D  # noqa: E402

FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def maths():
    print("-- maths")
    A, B = D.sprt_bounds(0.05, 0.20)
    check(abs(A - math.log(0.8 / 0.05)) < 1e-12 and abs(A - 2.7726) < 1e-4, "SPRT upper bound A = log(0.8/0.05) = 2.773")
    check(abs(B - math.log(0.2 / 0.95)) < 1e-12 and B < 0, "SPRT lower bound B = log(0.2/0.95) = -1.558")
    # mu0 1, mu1 0, sd 1: each trade adds ((x-1)^2 - x^2)/2 = 0.5 - x; two -1R trades -> 3.0 >= 2.773 -> alarm at trade 2
    f, llr = D.sprt_run([-1.0, -1.0], 1.0, 0.0, 1.0)
    check(int(f[0]) == 2 and abs(llr[0] - 3.0) < 1e-12, "SPRT: two -1R trades vs mu0 1 / mu1 0 alarm at trade 2 (llr 3.0)")
    f, llr = D.sprt_run([-1.0], 1.0, 0.0, 1.0)
    check(int(f[0]) == 0 and abs(llr[0] - 1.5) < 1e-12, "SPRT: one -1R trade = llr 1.5, no alarm")
    f, llr = D.sprt_run([3.0, -1.0, -1.0], 1.0, 0.0, 1.0)
    check(int(f[0]) == 3 and abs(llr[0] - 3.0) < 1e-12, "SPRT restarts at B: +3R (llr -2.5 <= B -> 0), then two -1R -> alarm at 3")
    f, _ = D.sprt_run([-1.0, -1.0], 1.0, 0.0, 1.0, alpha=0.01)
    check(int(f[0]) == 0, "SPRT: lower alpha (0.01, A = 4.38) needs more evidence: no alarm after llr 3.0")
    f, _ = D.sprt_run(np.array([[-1.0, -1.0], [2.0, 2.0]]), 1.0, 0.0, 1.0)
    check(list(f) == [2, 0], "SPRT vectorised over rows")
    f, S = D.cusum_run([-1.0, -1.0], 0.5, 2.0)
    check(int(f[0]) == 2 and abs(S[0] - 3.0) < 1e-12, "CUSUM S = max(0, S + k - x): k 0.5, two -1R -> 1.5, 3.0 >= h 2 -> alarm at 2")
    f, S = D.cusum_run([5.0, -1.0], 0.5, 2.0)
    check(int(f[0]) == 0 and abs(S[0] - 1.5) < 1e-12, "CUSUM floors at 0 after a winner (+5R), then 1.5 < h: no alarm")
    r = D.rates(np.array([0, 5, 50, 150, 10]))
    check(r == {"flag_within_100": 0.6, "median_trades": 30, "n_for_80pct": 150}, f"rates by hand {r}")
    check(D.rates(np.array([0, 0, 0, 5]))["n_for_80pct"] is None, "rates: 80% never reached -> None")
    check(D.to_alarm([-1.0], lambda v: v.sum() <= -3) == 2, "to_alarm: slump mean -1 repeated, sum <= -3 after 2 more trades")
    check(D.to_alarm([-1.0], lambda v: False, cap=5) is None, "to_alarm: never -> None")
    x = np.arange(10.0)
    sm = D.sims(x, 12, runs=7, seed=3, shift=0.5)
    check(sm.shape == (7, 12) and set(np.round(sm + 0.5).astype(int).ravel()) <= set(range(10)), "sims: (runs x n) draws of x minus the shift")
    p = D.trade_fan(np.ones(8), n=6, runs=11)
    check(p.shape == (11, 6) and np.allclose(p[:, -1], 6.0), "trade_fan: cumulative sums of resampled trades")
    check(D.pct_at(np.array([[1.0, 2.0], [1.0, 3.0], [1.0, 4.0], [1.0, 5.0]]), 2, 3.0) == 50.0, "pct_at: 2 of 4 paths <= 3 at trade 2")


def published():
    print("-- research/lab/decay.json + forward_bands.json")
    check(os.path.exists(D.OUT) and os.path.exists(D.OUT_BANDS), "both JSONs exist")
    d = json.load(open(D.OUT, encoding="utf-8"))
    b = json.load(open(D.OUT_BANDS, encoding="utf-8"))
    check(d["asof"] == "2026-12-07" and b["asof"] == d["asof"], "asof 2026-12-07")
    check(set(d["strategies"]) == {"LIT", "ATLAS"}, "LIT and ATLAS")
    e = pd.read_csv(D.EXT)
    for name, bot in (("LIT", "lit"), ("ATLAS", "atlas")):
        v = d["strategies"][name]
        fw = v["forward"]
        a, z = D.FWD[bot]
        eb = e[(e["bot"] == bot) & (e["day"] >= a) & (e["day"] <= z)]
        check(fw["trades"] == len(eb) == len(fw["cum_r"]) == len(fw["days"]), f"{name}: forward trades {fw['trades']} = ext_trades.csv rows {len(eb)}")
        check(round(float((eb["usd_1mnq"] * eb["qty_base"]).sum())) == fw["usd_base"] == fw["cum_usd"][-1], f"{name}: forward base $ {fw['usd_base']} = ext_trades")
        check("twin" in fw["source"] and "NOT broker fills" in fw["source"], f"{name}: forward labelled as the twin, not broker fills")
        check(set(v["fans"]) == set(D.REFS) and set(v["decay"]) == {"vs 2026 Jan-Jun (pick)", "vs full backtest"}, f"{name}: 3 fans, 2 decay refs")
        for ref, f in v["fans"].items():
            ok = all(len(f[k][f"p{q}"]) == D.N_FAN for k in ("cum_r", "cum_usd") for q in D.QS)
            mono = all(f["cum_usd"]["p5"][i] <= f["cum_usd"]["p50"][i] <= f["cum_usd"]["p95"][i] for i in range(D.N_FAN))
            check(ok and mono and 0 <= f["forward_pct_r"] <= 100 and 0 <= f["forward_pct_usd"] <= 100,
                  f"{name} {ref}: p5..p95 for N = 1..100, ordered; forward at pct {f['forward_pct_r']} (R) / {f['forward_pct_usd']} ($)")
            check(b["strategies"][name]["fans"][ref]["forward_pct_usd"] == f["forward_pct_usd"], f"{name} {ref}: forward_bands.json = decay.json")
        for ref, dd in v["decay"].items():
            for tn in ("sprt_gone", "cusum"):
                tv = dd["tests"][tn]
                check(tv["false_alarm_100"] <= D.FA_MAX + 1e-9, f"{name} {ref} {tn}: simulated false alarms {tv['false_alarm_100']} <= 10% per 100 trades")
            check(all(k in dd["tests"][tn] for tn in ("sprt_halved", "sprt_gone", "cusum") for k in ("halved", "gone", "now")),
                  f"{name} {ref}: miss rates (halved / gone) and current state for all 3 tests")
    L = d["strategies"]["LIT"]
    lf = L["forward"]
    check(lf["trades"] == 10 and lf["usd_base"] == -1382 and lf["pf"] == 0.02, "LIT forward = the owner's slump: 10 trades, -$1,382, PF 0.02")
    pick = L["decay"]["vs 2026 Jan-Jun (pick)"]["tests"]
    check(not any(pick[tn]["now"]["alarm"] for tn in pick), "LIT vs pick: no alarm yet (SPRT halved / gone, CUSUM)")
    check(pick["sprt_gone"]["now"]["more_trades_if_slump_continues"] == 14 and pick["cusum"]["now"]["more_trades_if_slump_continues"] == 20,
          "LIT: alarm after 14 (SPRT gone) / 20 (CUSUM) more trades at the slump's average")
    A = d["strategies"]["ATLAS"]
    check(A["forward"]["usd_base"] > 0 and not any(t["now"]["alarm"] for dd in A["decay"].values() for t in dd["tests"].values()),
          "ATLAS: forward positive, no alarm")
    vt = d["verdict"]
    check(all(s in vt for s in ("-$1,382", "not broker fills", "tiny sample", "Nothing here is a reason to change live")),
          "verdict has the $, the twin caveat, the sample-size caveat and no live change")


def reproduce():
    print("-- reproduce the LIT decay state (vs 2026 Jan-Jun pick)")
    d = json.load(open(D.OUT, encoding="utf-8"))["strategies"]["LIT"]
    t, s = D.load()
    fx, fs = D.window(t, s, "lit", *D.FWD["lit"])
    check(len(fx) == 10 and len(fs) == d["forward"]["sessions"], f"forward window: 10 trades in {len(fs)} sessions")
    b = t[t["bot"] == "lit"]
    pick = b[(b["day"] >= "2026-01-01") & (b["day"] <= "2026-06-30")]["r"].to_numpy()
    bad = b[(b["day"] >= "2021-01-01") & (b["day"] <= "2025-12-31")]["r"].to_numpy()
    got = D.decay_tests(pick, fx["r"].to_numpy(), bad)
    want = d["decay"]["vs 2026 Jan-Jun (pick)"]
    check(got == want, "decay_tests reproduces decay.json exactly (seeded)")


if __name__ == "__main__":
    maths()
    published()
    reproduce()
    print(f"\n{'FAIL' if FAILS else 'ALL OK'}: {len(FAILS)} failed")
    sys.exit(1 if FAILS else 0)
