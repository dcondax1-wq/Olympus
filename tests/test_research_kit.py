"""research/kit tests (ASC-034): hand-computed fills on synthetic bars, the stats (PF, DD, Holm, DSR, block bootstrap),
the 12-07 golden (66 ideas, 0 passed) and, when the bars are there, kit == the 12-07 harness on identical signals.

    python -X utf8 -m tests.test_research_kit          # ~5 s synthetic + golden; + ~30 s on real bars if found
Real bars: data/NQ_5m.csv, or env KIT_DATA=<folder>. Lane outputs for the full recompute: env KIT_QUANT=<scratch quant dir>.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
from kit import bars as B  # noqa: E402
from kit import sim as SIM  # noqa: E402
from kit import stats as ST  # noqa: E402

FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def near(a, b, tol=1e-9):
    return abs(float(a) - float(b)) <= tol


def mk(rows, start="2026-03-02 09:30", roll_at=None):
    """rows = [(o, h, l, c)] consecutive 5m bars from `start` (ET). roll_at = bar index where a new contract segment starts."""
    t0 = int(pd.Timestamp(start, tz=B.ET).timestamp())
    t = [t0 + 300 * k for k in range(len(rows))]
    o, h, l, c = (np.array([r[i] for r in rows], float) for i in range(4))
    return B.frame_from_ohlc(t, o, h, l, c, roll_ts=([t[roll_at]] if roll_at is not None else []))


def one(b, **sig):
    tr = SIM.simulate(pd.DataFrame([sig]), bars=b)
    return tr.iloc[0] if len(tr) else None


def synthetic():
    print("-- synthetic fills (1 tick = 0.25 pt slip each side, $1.90 RT, MNQ $2/pt)")
    # 1. stop before target when both sit inside one bar
    b = mk([(100, 101, 99, 100), (100, 110, 90, 100), (100, 100, 100, 100)])
    t0 = int(b.t.iloc[0])
    x = one(b, time=t0, side=1, stop=95.0, target=105.0)
    check(x.reason == "STOP" and near(x.entry, 100.25) and near(x.exit, 94.75), f"stop-first: STOP 100.25 -> 94.75 ({x.reason} {x.entry} -> {x.exit})")
    check(near(x.pts, -5.5) and near(x.usd, -12.90) and near(x.r, -1.1), f"stop-first $: -5.5 pts = -$12.90, -1.1R (got {x.usd:.2f})")
    # 2. gap through the stop: fills at the (worse) open
    b = mk([(100, 101, 99.5, 100), (93, 94, 92, 93), (93, 93, 93, 93)])
    x = one(b, time=int(b.t.iloc[0]), side=1, stop=95.0, target=105.0)
    check(x.reason == "STOP" and near(x.exit, 92.75) and near(x.usd, -16.90), f"gap-through stop: open 93 - 1 tick = 92.75, -$16.90 (got {x.exit}, {x.usd:.2f})")
    # 3. gap through the target: fills at the (better) open
    b = mk([(100, 101, 99.5, 100), (107, 108, 106.5, 107), (107, 107, 107, 107)])
    x = one(b, time=int(b.t.iloc[0]), side=1, stop=95.0, target=105.0)
    check(x.reason == "TARGET" and near(x.exit, 106.75) and near(x.usd, 11.10), f"gap-through target: open 107 - 1 tick, +$11.10 (got {x.exit}, {x.usd:.2f})")
    # 4. short, target inside the bar: 99.75 -> 95.25
    b = mk([(100, 100.5, 99.5, 100), (100, 101, 94.5, 95), (95, 95, 95, 95)])
    x = one(b, time=int(b.t.iloc[0]), side=-1, stop=105.0, target=95.0)
    check(x.reason == "TARGET" and near(x.entry, 99.75) and near(x.exit, 95.25) and near(x.usd, 7.10), f"short target: 99.75 -> 95.25 = +$7.10 (got {x.usd:.2f})")
    # 5. stop_pts / target_pts are distances from the un-slipped open; qty multiplies; MES $5/pt
    b = mk([(100, 100.5, 99.5, 100), (100, 102.5, 99.5, 102), (102, 102, 102, 102)])
    x = SIM.simulate(pd.DataFrame([{"time": int(b.t.iloc[0]), "side": 1, "stop_pts": 4.0, "target_pts": 2.0, "qty": 3}]), "MES", bars=b).iloc[0]
    check(x.reason == "TARGET" and near(x.stop, 96.0) and near(x.usd, 3 * (1.5 * 5 - 1.90)), f"distances + qty 3 MES: 3 x (1.5 pt x $5 - $1.90) = $16.80 (got {x.usd:.2f})")
    # 6. EOD: flat at the close of the last bar starting before 15:55 (eod_mod 955)
    b = mk([(100, 100.5, 99.5, 100), (101, 101, 101, 101), (102, 102, 102, 102), (103, 103, 103, 103), (104, 104, 104, 104)], start="2026-03-02 15:40")
    x = SIM.simulate(pd.DataFrame([{"time": int(b.t.iloc[0]), "side": 1, "stop": 90.0}]), bars=b, eod_mod=955).iloc[0]
    check(x.reason == "EOD" and near(x.exit, 101.75) and near(x.usd, 1.10), f"EOD 15:55: 15:50 close 102 - 1 tick, +$1.10 (got {x.reason} {x.exit})")
    # 7. roll seam: forced ROLL exit at the last bar of the old contract; no entry on the last bar before the seam
    b = mk([(100, 100.5, 99.5, 100), (101, 101.5, 100.5, 101), (102, 102.5, 101.5, 102), (500, 501, 499, 500), (500, 501, 499, 500)], roll_at=3)
    tr = SIM.simulate(pd.DataFrame([{"time": int(b.t.iloc[0]), "side": 1, "stop": 90.0, "exit_time": int(b.t.iloc[4])},
                                    {"time": int(b.t.iloc[2]), "side": 1, "stop": 90.0}]), bars=b)
    check(len(tr) == 1 and tr.iloc[0].reason == "ROLL" and near(tr.iloc[0].exit, 101.75), f"roll seam: 1 trade, ROLL at 102 - 1 tick (got {len(tr)} {tr.reason.tolist()})")
    # 8. limit entry: fill at min(limit, open) + slip; the target is not checked on the fill bar
    b = mk([(100, 101, 98.5, 100), (100, 100.6, 99.6, 100.5), (100.5, 100.5, 100.5, 100.5)])
    x = SIM.simulate(pd.DataFrame([{"time": int(b.t.iloc[0]), "side": 1, "limit": 99.0, "stop": 97.0, "target": 100.5}]), bars=b).iloc[0]
    check(near(x.entry, 99.25) and x.reason == "TARGET" and near(x.exit, 100.25) and int(x.exit_t) == int(b.t.iloc[1]),
          f"limit: 99 + 1 tick, target skipped on the fill bar, hit next bar (+$0.10) (got {x.entry} {x.reason} {x.usd:.2f})")
    # 9. stop on the wrong side of the fill: no trade; one_at_a_time skips an overlapping signal
    b = mk([(100, 100.5, 99.5, 100)] * 6)
    tr = SIM.simulate(pd.DataFrame([{"time": int(b.t.iloc[0]), "side": 1, "stop": 101.0}]), bars=b)
    check(len(tr) == 0, "stop above a long fill: rejected")
    tr = SIM.simulate(pd.DataFrame([{"time": int(b.t.iloc[0]), "side": 1, "stop": 90.0},
                                    {"time": int(b.t.iloc[1]), "side": 1, "stop": 90.0}]), bars=b, one_at_a_time=True)
    check(len(tr) == 1, "one_at_a_time: the overlapping 2nd signal is skipped")


def stats_checks():
    print("-- stats")
    check(near(ST.pf([10, -5, -5]), 1.0) and ST.pf([3, 0]) == float("inf"), "PF = gross win / gross loss")
    check(near(ST.max_dd([10, -5, -8, 4]), 13.0) and near(ST.max_dd([-3, 1]), 3.0), "max DD from 0: [10,-5,-8,4] -> 13, [-3,1] -> 3")
    h = ST.holm([0.01, 0.04, 0.03, 0.005])
    check(np.allclose(h["p_adj"], [0.03, 0.06, 0.06, 0.02]) and h["reject"] == [True, False, False, True],
          f"Holm: adjusted [0.03, 0.06, 0.06, 0.02], reject [T, F, F, T] (got {h})")
    rng = np.random.default_rng(3)
    x = rng.normal(20, 300, 500)
    d1 = ST.deflated_sharpe(x, 1)
    sr = x.mean() / x.std(ddof=1)
    z = (x - x.mean()) / x.std(ddof=1)
    sk, ku = (z ** 3).mean(), (z ** 4).mean()
    from statistics import NormalDist
    want = NormalDist().cdf(sr * np.sqrt(499) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2))
    check(near(d1["dsr"], round(want, 4)), f"DSR n=1 = PSR(0) by hand ({d1['dsr']} vs {want:.4f})")
    d20 = ST.deflated_sharpe(x, 20)
    check(d20["dsr"] < d1["dsr"] and d20["sr0_daily"] > 0, f"DSR falls with more variants ({d1['dsr']} -> {d20['dsr']})")
    # block bootstrap: same draws as the 12-07 combine MC paths(); interval brackets the mean; deterministic by seed
    r1, r2 = np.random.default_rng(1), np.random.default_rng(1)
    a = ST.block_indices(12, 100, r1)
    bidx = []
    while len(bidx) < 12:
        s = r2.integers(0, 100)
        bidx += [(s + i) % 100 for i in range(5)]
    check(a == bidx[:12] and a[1] == (a[0] + 1) % 100, "block_indices = combine MC paths() (5-day blocks, wrap)")
    bb = ST.block_bootstrap(x, n=400, seed=5)
    bb2 = ST.block_bootstrap(x, n=400, seed=5)
    check(bb["lo"] < x.mean() < bb["hi"] and bb == bb2, f"block bootstrap 80% CI [{bb['lo']:.1f}, {bb['hi']:.1f}] holds the mean {x.mean():.1f}")
    check(ST.is_survivor(True, 0.01, 0.02, 0.96) and not ST.is_survivor(True, 0.01, 0.02, float("nan"))
          and not ST.is_survivor(False, 0, 0, 1), "survivor rule: periods + both placebos + DSR >= 0.95")
    tr = pd.DataFrame({"day": pd.to_datetime(["2025-03-03", "2025-03-04", "2026-02-02", "2026-08-03"]),
                       "usd": [100.0, -50.0, 30.0, 20.0], "r": [1, -0.5, 0.3, 0.2]})
    st = ST.stats(tr)
    check(st.loc["2025", "trades"] == 2 and near(st.loc["2025", "PF"], 2.0) and near(st.loc["ALL", "net$"], 100)
          and st.attrs["survivor_periods"] is False, "period table: 2025 PF 2.0, ALL +$100, 2021-24 empty -> not a survivor")


def golden():
    print("-- 12-07 golden (66 textbook ideas, 0 passed)")
    g = json.load(open(os.path.join(ROOT, "research", "kit", "golden", "quant_round_1207.json"), encoding="utf-8"))
    sm = g["summary"]
    check(sm["total"] == 66 and sm["passed"] == 0, f"golden: {sm['passed']} of {sm['total']} passed")
    want = {"trend": 8, "meanrev": 14, "esnq": 12, "session": 5, "vol": 8, "calendar": 8, "structure": 6, "ml": 5}
    check({k: v[0] for k, v in sm["by_lane"].items()} == want, "golden: lane counts 8/14/12/5/8/8/6/5 = FINAL_REPORT section 1")
    check(g["recompute"]["compared"] == 17 and g["recompute"]["matched"] == 17, "golden: 17 variants recomputed from trades by the kit, 17 match")
    import kit.quant_round as QR
    q = QR.quant_dir()
    if q:
        rc = QR.recompute(q)
        check(len(rc) == 17 and not any(r["diffs"] for r in rc), f"live recompute from {q}: {sum(not r['diffs'] for r in rc)}/17 match")
        check(QR.summary(QR.published(q)) == sm, "live published verdicts == golden")
    else:
        print("skip live recompute (set KIT_QUANT to the 12-07 quant lane folder)")


def harness_parity():
    if not B.have_data("NQ", "5m"):
        print(f"skip real-bar parity: no NQ_5m.csv in {B.data_dir()} (set KIT_DATA)")
        return
    print(f"-- kit == 12-07 harness on identical signals (bars {B.data_dir()})")
    p = os.path.join(ROOT, "research", "handoff", "2026-12-07", "quant", "harness.py")
    sys.dont_write_bytecode = True          # no __pycache__ inside research/handoff
    spec = importlib.util.spec_from_file_location("harness_1207", p)
    H = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(H)
    H.DATA = B.data_dir()
    b = B.load_bars("NQ", "5m")
    first = b[b.rth & (b["mod"] == 570)]
    first = first[first.close != first.open]
    side = np.where(first.close > first.open, 1, -1)
    sig = pd.DataFrame({"time": first.t.to_numpy() + 300, "side": side,
                        "stop": np.where(side == 1, first.low - 0.25, first.high + 0.25)})
    o2 = b.set_index("t").open.reindex(sig.time).to_numpy()
    sig["target"] = o2 + sig.side * 10 * np.abs(o2 - sig.stop)
    a = SIM.simulate(sig, eod_mod=960)
    h = H.simulate(sig, eod_mod=960)
    cols = ["entry_t", "exit_t", "side", "entry", "exit", "reason", "pts", "usd", "r"]
    check(len(a) > 1000 and a[cols].equals(h[cols]), f"5-min ORB (literature): {len(a)} trades identical, net ${a.usd.sum():,.0f}")
    rng = np.random.default_rng(11)
    k = rng.choice(np.flatnonzero(b.rth.to_numpy()), 800, replace=False)
    t = b.t.to_numpy()[k]
    cl = b.close.to_numpy()[k]
    sd = rng.choice([-1, 1], 800)
    mix = pd.DataFrame({"time": t, "side": sd, "stop_pts": rng.uniform(5, 60, 800), "target_pts": rng.uniform(5, 120, 800),
                        "limit": np.where(rng.random(800) < 0.3, cl - sd * 3, np.nan), "exit_time": t + 300 * rng.integers(2, 40, 800),
                        "qty": rng.integers(1, 4, 800)})
    a, h = SIM.simulate(mix, eod_mod=955, one_at_a_time=True), H.simulate(mix, eod_mod=955, one_at_a_time=True)
    check(len(a) > 300 and a[cols + ["qty"]].equals(h[cols + ["qty"]]), f"800 random mixed signals (limit/time/qty/short): {len(a)} trades identical")
    sa, sh = ST.stats(a), H.stats(h)
    check(sa.equals(sh), "period table identical")
    pa = ST.placebo(sig, n=10, mode="time", sim_kw={"eod_mod": 960})
    ph = H.placebo(sig, n=10, mode="time", sim_kw={"eod_mod": 960})
    check(pa == ph, f"placebo (time, n=10, seed 7) identical: p {pa['p']}")
    da = ST.deflated_sharpe(ST.daily(a), 5)
    check(da == H.deflated_sharpe(H.daily(h), 5), f"DSR identical ({da['dsr']})")


if __name__ == "__main__":
    synthetic()
    stats_checks()
    golden()
    harness_parity()
    print(f"\n{'ALL OK' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    sys.exit(1 if FAILS else 0)
