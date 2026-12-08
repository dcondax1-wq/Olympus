"""research/atomic tests (Atomic Edge framework): no look-ahead in events / features / labels, chronological splits, the
kit's fill rules and costs, BH, matching and the day-block bootstrap. Synthetic bars only (no data files), a few seconds.

    python -X utf8 -m tests.test_atomic
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research"))
from atomic import atomic as A  # noqa: E402

FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def walk(n, seed, start=20000.0, t0=None):
    """n 5m bars of a seeded random walk from t0 (epoch s, bar starts), every bar of every day (no gaps)."""
    rng = np.random.default_rng(seed)
    c = start + np.cumsum(rng.normal(0, 6, n))
    o = np.r_[start, c[:-1]]
    h = np.maximum(o, c) + rng.uniform(0, 5, n)
    l = np.minimum(o, c) - rng.uniform(0, 5, n)
    t = t0 + 300 * np.arange(n)
    return t, o, h, l, c


def day_levels(B):
    """Prior-day high / low (known at the last bar of the prior day) and an 02:00-05:00 box (known at its last bar)."""
    L = []
    for k in range(1, len(B.ds)):
        ps, pe = B.ds[k - 1], B.de[k - 1]
        L.append((k, "high", float(B.h[ps:pe].max()), int(pe - 1), "pdh", "pd"))
        L.append((k, "low", float(B.l[ps:pe].min()), int(pe - 1), "pdl", "pd"))
        s, e = B.ds[k], B.de[k]
        m = B.mod[s:e]
        ii = np.flatnonzero((m >= 120) & (m < 300))
        if len(ii) >= 2:
            L.append((k, "high", float(B.h[s + ii].max()), int(s + ii[-1]), "lon25_h", "london"))
            L.append((k, "low", float(B.l[s + ii].min()), int(s + ii[-1]), "lon25_l", "london"))
    return L


KEYS = ("day", "dir", "level", "touch_i", "ext_i", "known_i", "entry_i", "ext", "depth", "unit", "stratum", "reclaimed",
        "mins_ext_to_decision", "leg2h")


def main():
    # ---- splits
    check(A.assert_chronological(), "default splits are chronological (2021-25 < 2026H1 < 2026H2)")
    try:
        A.assert_chronological({"a": ("2026-01-01", "2026-06-30"), "b": ("2026-06-15", "2026-10-31")}, ("a", "b"))
        check(False, "overlapping splits raise")
    except AssertionError:
        check(True, "overlapping splits raise")
    try:
        A.assert_chronological({"a": ("2026-07-01", "2026-10-31"), "b": ("2026-01-01", "2026-06-30")}, ("a", "b"))
        check(False, "shuffled splits raise")
    except AssertionError:
        check(True, "shuffled splits raise")
    check(A.period_of("2026-06-30") == A.DISC and A.period_of("2026-07-01") == A.CHECK and A.period_of("2025-12-31") == A.LONG,
          "period_of puts the boundary days in the right split")

    # ---- DST: 09:30 ET is 14:30 UTC in winter and 13:30 UTC in summer
    tw = int(pd.Timestamp("2026-03-06 14:30", tz="UTC").timestamp())
    ts = int(pd.Timestamp("2026-03-09 13:30", tz="UTC").timestamp())
    Bd = A.Bars.from_arrays([tw, ts], [1, 1], [1, 1], [1, 1], [1, 1])
    check(list(Bd.mod) == [570, 570] and A.tod_bucket(570) == "0930-11", "ET minute is DST-correct (both 09:30)")

    # ---- synthetic market: 90 days of 5m bars, Sunday 2026-01-04 18:00 ET on (holidays ignored: every bar present)
    t0 = int(pd.Timestamp("2026-01-04 18:00", tz=A.ET).timestamp())
    n = 288 * 90
    t, o, h, l, c = walk(n, 7, t0=t0)
    B = A.Bars.from_arrays(t, o, h, l, c)
    check(len(B.ds) >= 85 and B.mod[B.ds[1]] == 1080, "trading days start at 18:00 ET")
    check(int(B.mod[B.flat_i[5]]) == 950, "the flat bar is the 15:50 bar (exit at 15:55)")
    lv = day_levels(B)
    ev1 = A.label_events(B, A.level_touch_events(B, lv, decision="reclaim"))
    ev2 = A.label_events(B, A.level_touch_events(B, lv, decision="fixed", hold=6))
    check(len(ev1) > 50 and len(ev2) > 50, f"events found ({len(ev1)} reclaim, {len(ev2)} fixed)")
    check(all(z["entry_i"] == z["known_i"] + 1 for z in ev1 + ev2), "entry = the bar after the decision bar")
    check(all(z["touch_i"] <= z["ext_i"] <= z["known_i"] and z["known_lvl"] < z["touch_i"] for z in ev1 + ev2),
          "level known < touch <= extreme <= decision")
    check(all(B.mod[z["touch_i"]] >= 120 and B.mod[z["touch_i"]] < 930 for z in ev1), "touches inside 02:00-15:30 ET")
    check(all(z["reclaimed"] for z in ev1), "reclaim events close back across the level at the decision bar")
    check(all(abs(z["depth"] - (z["level"] - z["ext"]) * z["dir"] / B.atr[z["ext_i"]]) < 1e-9 for z in ev1),
          "depth = distance past the level in ATR at the extreme bar (LIT's measure)")

    # ---- no look-ahead: scramble every bar from bar X on; every event decided before X must be identical
    X = int(B.ds[45]) + 100
    t2, o2, h2, l2, c2 = (np.array(a, float) for a in (t, o, h, l, c))
    tz, oz, hz, lz, cz = walk(n - X, 99, start=float(o[X]), t0=int(t[X]))
    o2[X:], h2[X:], l2[X:], c2[X:] = oz, hz, lz, cz
    B2 = A.Bars.from_arrays(t, o2, h2, l2, c2)
    lv2 = day_levels(B2)
    for mode, ev in (("reclaim", ev1), ("fixed", ev2)):
        e2 = A.level_touch_events(B2, lv2, decision=mode, hold=6)
        before1 = [{k: z[k] for k in KEYS} for z in ev if z["known_i"] < X]
        before2 = [{k: z[k] for k in KEYS} for z in e2 if z["known_i"] < X]
        check(len(before1) > 20 and before1 == before2, f"{mode}: {len(before1)} events decided before the cut are unchanged "
                                                        "when every later bar is replaced")
    # features alone
    i = X - 3
    check(A.stratum(B, i, 1, i) == A.stratum(B2, i, 1, i), "stratum (vol / time / trend / open side) ignores future bars")
    X4 = int(B.ds[80])                          # replace day 80 on: day 80's daily ATR and its percentile must not move
    o4, h4, l4, c4 = o.copy(), h.copy(), l.copy(), c.copy()
    h4[X4:] += 300; l4[X4:] -= 300
    B4 = A.Bars.from_arrays(t, o4, h4, l4, c4)
    check(not np.isnan(B.datr_pct[80]) and B.datr[80] == B4.datr[80] and B.datr_pct[80] == B4.datr_pct[80]
          and B.datr[81] != B4.datr[81], "daily ATR + its percentile for a day use prior days only (and do move the next day)")
    try:
        A.need(10, 9, "probe")
        check(False, "need() raises on a feature that reads past the decision bar")
    except A.LookAhead:
        check(True, "need() raises on a feature that reads past the decision bar")

    # labels read only bars from the entry on: replacing bars before the entry (other than the decision inputs) is moot,
    # replacing bars after the horizon leaves fwd6 unchanged
    z = next(z for z in ev1 if z["entry_i"] + 30 < B.flat_bar(z["entry_i"]))
    Y = z["entry_i"] + 6
    o3, h3, l3, c3 = o.copy(), h.copy(), l.copy(), c.copy()
    o3[Y:] += 500; h3[Y:] += 500; l3[Y:] += 500; c3[Y:] += 500
    B3 = A.Bars.from_arrays(t, o3, h3, l3, c3)
    f1 = A.fwd(B, z["entry_i"], z["dir"], 6, z["unit"])
    f3 = A.fwd(B3, z["entry_i"], z["dir"], 6, z["unit"])
    check(f1 == f3, "fwd(6) reads bars entry..entry+5 only")

    # ---- fills and costs (kit rules): long at 100, stop 98, target 104
    tt = t0 + 300 * np.arange(6)
    Bf = A.Bars.from_arrays(tt, [100, 101, 102, 103, 104, 104], [101, 102, 103, 104.5, 105, 105], [99, 100, 101, 102, 103, 103],
                            [101, 102, 103, 104, 104, 104])
    r = A.barrier(Bf, 0, 1, 98.0, 104.0, z=5)
    check(r["reason"] == "TARGET" and abs(r["entry"] - 100.25) < 1e-9 and abs(r["exit"] - 103.75) < 1e-9,
          "target fill: entry open + 1 tick, exit target - 1 tick")
    check(abs(r["usd"] - (3.5 * 2 - 1.90)) < 1e-9 and abs(A.COST_RT - 2.90) < 1e-9, "costs: $1.90 + 1 tick a fill = $2.90 a round trip")
    Bs = A.Bars.from_arrays(tt, [100, 100, 95, 95, 95, 95], [101, 104.5, 96, 96, 96, 96], [99, 97.5, 94, 94, 94, 94],
                            [100, 99, 95, 95, 95, 95])
    r = A.barrier(Bs, 0, 1, 98.0, 104.0, z=5)
    check(r["reason"] == "STOP" and abs(r["exit"] - 97.75) < 1e-9, "stop and target in one bar: the stop first")
    Bg = A.Bars.from_arrays(tt, [100, 95, 95, 95, 95, 95], [101, 96, 96, 96, 96, 96], [99.5, 94, 94, 94, 94, 94],
                            [100, 95, 95, 95, 95, 95])
    r = A.barrier(Bg, 0, 1, 98.0, 104.0, z=5)
    check(r["reason"] == "STOP" and abs(r["exit"] - 94.75) < 1e-9, "a gap through the stop fills at the open")

    # ---- statistics
    q = A.bh([0.01, 0.04, 0.03, 0.2])
    check(np.allclose(q, [0.04, 0.16 / 3, 0.16 / 3, 0.2]), "Benjamini-Hochberg q-values")
    rng = np.random.default_rng(1)
    days = np.repeat(np.arange(200), 5).astype(str)
    st = np.where(np.arange(1000) % 2 == 0, "a", "b")
    tr = rng.random(1000) < np.where(st == "a", 0.8, 0.2)
    y = np.where(st == "a", 10.0, 0.0) + rng.normal(0, 0.1, 1000)
    raw = A.diff_ci(y, tr, days, 300)
    m = A.att(y, tr, st, days, 300)
    check(raw["effect"] > 4 and abs(m["effect"]) < 0.05, f"matching removes a confounded stratum (raw {raw['effect']:+.2f}, "
                                                          f"matched {m['effect']:+.3f})")
    y2 = y + np.where(tr, 1.0, 0.0)
    m2 = A.att(y2, tr, st, days, 300)
    check(abs(m2["effect"] - 1.0) < 0.05 and m2["lo"] < 1.0 < m2["hi"] and m2["p"] < 0.01, "a true +1 effect: found, CI covers it")
    W = A.day_weights(37, 50, 5, 3)
    check(W.shape == (50, 37) and np.all(W.sum(1) == 37), "day-block bootstrap draws n_days per resample")
    small = A.mean_ci([1.0, 2.0, 3.0], ["d1", "d2", "d3"], 100)
    check(small["p"] != small["p"] and small["small_n"], "fewer than 10 observations: no p (kept out of BH)")
    L = A.Ledger()
    L.tried(3)
    L.add("X", "x", A.DISC, {"effect": 1.0, "p": 0.01}, "u")
    L.add("X", "y", A.DISC, {"effect": 1.0, "p": None}, "u")
    rows = L.finish()
    check(L.configs == 3 and rows[0]["q_bh"] == 0.01 and rows[1]["q_bh"] is None, "ledger counts configs and BH-adjusts")
    v = A.verdict({A.DISC: {"effect": 0.3, "lo": 0.1, "hi": 0.5, "p": 0.001, "q_bh": 0.01},
                   A.CHECK: {"effect": 0.2, "lo": 0.01, "hi": 0.4, "p": 0.04, "q_bh": 0.2},
                   A.LONG: {"effect": 0.1, "lo": -0.1, "hi": 0.3, "p": 0.3}}, 0.05)
    check(v == "VALIDATED", "verdict: discovery q + check same sign + 2021-25 same sign = VALIDATED")
    v = A.verdict({A.DISC: {"effect": 0.01, "lo": -0.04, "hi": 0.05, "p": 0.6, "q_bh": 0.9},
                   A.CHECK: {"effect": -0.01, "lo": -0.05, "hi": 0.04, "p": 0.7, "q_bh": 0.9}}, 0.05)
    check(v == "REJECTED", "verdict: nothing in either half with tight CIs = REJECTED")
    v = A.verdict({A.DISC: {"effect": 0.5, "lo": -0.4, "hi": 1.4, "p": 0.3, "q_bh": 0.9},
                   A.CHECK: {"effect": -0.6, "lo": -1.5, "hi": 0.3, "p": 0.2, "q_bh": 0.9}}, 0.05)
    check(v == "INCONCLUSIVE", "verdict: wide CIs = INCONCLUSIVE")
    round2()
    print(f"\n{'FAILED ' + str(len(FAILS)) if FAILS else 'ALL OK'}")
    return 1 if FAILS else 0


def round2():
    """Round 2 (NEMESIS / MORPHEUS / ORACLE): metrics, missed fills, CSCV PBO, the ATLAS replay walk, the HMM forward filter
    (no look-ahead), regime labels past-only, transitions, logistic + Brier."""
    from atomic import morpheus as MO
    from atomic import nemesis as NE
    from atomic import oracle as OR
    m = NE.metrics(["d1", "d2", "d3", "d4"], [100.0, -50.0, -50.0, 200.0], 10)
    check(m["net_usd"] == 200 and m["pf"] == 3.0 and m["max_dd_usd"] == -100 and m["per_month_usd"] == 420 and m["trades_wk"] == 2.0,
          "metrics: net, PF, max drawdown, $/month (21 sessions), trades/week (5 sessions)")
    T = [{"day": f"2026-0{1 + i % 6}-{10 + i % 15}", "usd": float(u)} for i, u in enumerate(np.random.default_rng(1).normal(50, 300, 120))]
    ns = {"2021-25": 1, "2026H1": 120, "2026H2": 1}
    a = NE.missed_fills(T, "usd", ns, 0.2, n_runs=50)
    b = NE.missed_fills(T, "usd", ns, 0.2, n_runs=50)
    z = NE.missed_fills(T, "usd", ns, 0.0, n_runs=5)
    net = round(sum(t["usd"] for t in T))
    check(a == b and z["2026H1"]["net_usd"] == [net, net, net] and 86 <= a["2026H1"]["n"][1] <= 106,
          "missed fills: seeded (same seed = same answer), 0% = base, 20% drops about a fifth")
    rng = np.random.default_rng(3)
    noise = rng.normal(0, 1, (640, 20))
    pn = NE.pbo_cscv(noise, 8)["pbo"]
    good = noise.copy()
    good[:, 0] += 0.4
    pg = NE.pbo_cscv(good, 8)["pbo"]
    check(0.2 <= pn <= 0.8 and pg <= 0.05, f"CSCV PBO: pure noise ~0.5 ({pn}), one real edge ~0 ({pg})")
    # ATLAS replay walk on a 09:30-09:55 day: long at 100, stop 90, target 120
    t1 = int(pd.Timestamp("2026-01-05 09:30", tz=A.ET).timestamp()) + 300 * np.arange(6)
    Bw = A.Bars.from_arrays(t1, [100, 101, 102, 103, 104, 104], [101, 105, 121, 104, 105, 105], [99, 100, 101, 102, 103, 103],
                            [101, 102, 103, 104, 104, 104])
    r = NE.walk(Bw, 0, 100.0, 90.0, 120.0, 1, 10.0, {"be_r": None, "tc": None}, True)
    check(r[2] == "TARGET" and abs(r[0] - 20.0) < 1e-9, "replay walk: target at the limit price")
    Bs = A.Bars.from_arrays(t1, [100, 100, 95, 95, 95, 95], [101, 121, 96, 96, 96, 96], [99, 89, 94, 94, 94, 94], [100, 99, 95, 95, 95, 95])
    r = NE.walk(Bs, 0, 100.0, 90.0, 120.0, 1, 10.0, {"be_r": None, "tc": None}, True)
    check(r[2] == "STOP" and abs(r[0] - (-10.25)) < 1e-9, "replay walk: stop and target in one bar = the stop first, 1 tick slippage")
    Bb = A.Bars.from_arrays(t1, [100, 104, 109, 105, 100, 100], [101, 111, 110, 106, 101, 101], [99, 103, 104, 100, 99, 99],
                            [104, 109, 105, 101, 100, 100])
    r = NE.walk(Bb, 0, 100.0, 90.0, 120.0, 1, 10.0, {"be_r": 1.0, "beo": 1.25, "tc": None}, True)
    check(r[2] == "BE" and abs(r[0] - 1.0) < 1e-9, "replay walk: breakeven at 1R moves the stop to entry + 1.25 (exit - 1 tick)")
    rd = NE.walk(Bw, 5, 100.0, 90.0, 120.0, 1, 10.0, {"be_r": None, "tc": None}, True)
    check(rd[2] == "FLAT", "replay walk: still open at the flat bar = out at its close")
    # HMM: two persistent states are recovered; the forecast for day t uses days < t only
    st, s_ = [], 0
    for _ in range(400):
        s_ = s_ if rng.random() < 0.93 else 1 - s_
        st.append(s_)
    st = np.array(st)
    X = np.column_stack([rng.normal(np.where(st == 1, 3.0, 0.0), 1.0), rng.normal(0, 1, 400)])
    H = MO.hmm_fit(X[:300], 2, n_init=4)
    check(H["mu"][0, 0] < 1.0 < 2.0 < H["mu"][1, 0] and H["A"][0, 0] > 0.8 and H["A"][1, 1] > 0.8, "HMM finds the calm and the wild state")
    f1 = MO.hmm_forecast(X, H)
    X2 = X.copy()
    X2[250:] = rng.normal(0, 5, X2[250:].shape)
    f2 = MO.hmm_forecast(X2, H)
    check(np.allclose(f1[:251], f2[:251]) and not np.allclose(f1[251:], f2[251:]), "HMM forecast for day t ignores day t and later")
    acc = (f1[1:].argmax(1) == st[1:]).mean()
    check(acc > 0.8, f"HMM one-step forecast tracks the true state ({acc:.0%})")
    tr = MO.transitions(np.array([0, 0, 1, 1, 1, -1, 2, 2]), 3)
    check(tr["stay"] == 0.8 and tr["mean_run_days"] == 2.33 and tr["matrix"][0] == [0.5, 0.5, 0.0], "transition matrix and run length")
    # regime features are past-only: scrambling the future leaves earlier days unchanged
    t0 = int(pd.Timestamp("2026-01-04 18:00", tz=A.ET).timestamp())
    t, o, h, l, c = walk(288 * 120, 9, t0=t0)
    B1 = A.Bars.from_arrays(t, o, h, l, c)
    c2, h2, l2 = c.copy(), h.copy(), l.copy()
    cut = 288 * 100
    c2[cut:] += 300.0
    h2[cut:] += 300.0
    l2[cut:] += 300.0
    B2 = A.Bars.from_arrays(t, o, h2, l2, c2)
    D1, D2 = MO.daily_table(B1), MO.daily_table(B2)
    k = int(B1.day_of[cut]) - 1
    check(np.allclose(np.nan_to_num(D1["er_pct"][:k + 1], nan=-1), np.nan_to_num(D2["er_pct"][:k + 1], nan=-1))
          and np.allclose(np.nan_to_num(D1["vol_pct"][:k + 1], nan=-1), np.nan_to_num(D2["vol_pct"][:k + 1], nan=-1))
          and np.isfinite(D1["er_pct"][k]), "regime buckets (vol pct, trend pct) for a day use earlier days only")
    # logistic + scores
    x = rng.normal(0, 1, 3000)
    y = (rng.random(3000) < 1 / (1 + np.exp(-(2 * x - 1)))).astype(float)
    w = OR.logit_fit(x[:, None], y)
    check(1.7 < w[1] < 2.3 and -1.3 < w[0] < -0.7, f"logistic regression recovers the slope ({w[1]:.2f}) and intercept")
    pb = np.full(3000, y.mean())
    rel = OR.reliability(y, OR.logit_pred(w, x[:, None]))
    check(abs(OR.brier(y, pb) - y.mean() * (1 - y.mean())) < 1e-9 and OR.logloss(y, OR.logit_pred(w, x[:, None])) < OR.logloss(y, pb)
          and sum(b_["n"] for b_ in rel) == 3000 and all(abs(b_["pred"] - b_["obs"]) < 0.06 for b_ in rel),
          "Brier of the base rate = p(1-p); a real signal beats it; the reliability table is calibrated")


if __name__ == "__main__":
    sys.exit(main())
