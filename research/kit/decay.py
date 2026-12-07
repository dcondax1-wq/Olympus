"""research/kit/decay.py -- forward bands (ASC-035) + decay detection with known error rates (ASC-026). MONITOR ONLY: nothing here
switches, sizes or arms a bot (a drift switch was rejected 0/51; any live change needs the owner and the full proof protocol).

    python research/kit/decay.py          # -> research/lab/decay.json + research/lab/forward_bands.json (+ the verdict printed)

Question (owner, 2026-12-07): is LIT's Oct 17 - Dec 4 slump (10 trades, PF 0.02, -$1,382 at base size) inside what the backtest
expects, or a sign the edge is gone?

Data. Backtest = research/kit/golden/mc_trades_1207.csv.gz (the 12-07 book, LIT 631 / ATLAS 1,288 trades to 2026-10-14).
Forward = research/handoff/2026-12-07/fresh/ext_trades.csv: the BACKTEST TWIN of the live params on the bars after the book
(LIT Oct 15 - Dec 4: 10 trades; ATLAS Oct 26 - Dec 4: 21 trades; the ATLAS twin starts Oct 26). Not broker fills.
R = net R per micro (costs in); $ = base size ($800 risk a trade, max 40 / 20 micros: the "-$1,382" scale).

1. Forward bands: the forward line against fans of the cumulative result after N trades (N = 1..100), drawn by block bootstrap
   (5 consecutive trades, stats.block_indices) from two reference windows: 2026 Jan-Jun (where LIT was picked) and 2021-25.
   Plus a calendar view: the same number of sessions block-resampled (5-day blocks, as kit/mc.py) -> percentile of the forward $
   and of the forward trade count.
2. Decay tests on per-trade R, error rates measured by simulation (block bootstrap of the reference, not normal theory):
   repeated Wald SPRT (H0 mu = reference mean, H1 = half of it, and H1 = 0 "edge gone"; alpha 0.05, beta 0.20, restart at the
   lower boundary; alpha lowered on a 0.05..0.01 grid when the SIMULATED false alarms exceed 10% per 100 trades, because the
   repeated test alarms more often than its nominal alpha) and a one-sided CUSUM (k = midpoint, h = smallest grid value with
   <= 10% false alarms in 100 trades).
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
from kit import mc  # noqa: E402
from kit.stats import block_indices  # noqa: E402

EXT = os.path.join(ROOT, "research", "handoff", "2026-12-07", "fresh", "ext_trades.csv")
EXT_S = os.path.join(ROOT, "research", "handoff", "2026-12-07", "fresh", "ext_sessions.csv")
OUT = os.path.join(ROOT, "research", "lab", "decay.json")
OUT_BANDS = os.path.join(ROOT, "research", "lab", "forward_bands.json")
REFS = {"2026 Jan-Jun (pick)": ("2026-01-01", "2026-06-30"), "2021-25": ("2021-01-01", "2025-12-31"),
        "full backtest": ("2021-01-01", "2026-10-14")}
FWD = {"lit": ("2026-10-15", "2026-12-04"), "atlas": ("2026-10-26", "2026-12-04")}
QS = (5, 10, 25, 50, 75, 90, 95)
N_FAN, RUNS, BLOCK = 100, 5000, 5
ALPHA, BETA, FA_MAX, HORIZON, LONG = 0.05, 0.20, 0.10, 100, 400
ALPHA_GRID = (0.05, 0.04, 0.03, 0.02, 0.01)
H_GRID = tuple(round(x, 2) for x in np.arange(1.0, 40.01, 0.5))


# ------------------------------------------------------------------ inputs
def load():
    t, s = mc.load_golden_inputs()
    e = pd.read_csv(EXT)
    t2 = pd.concat([t, e[["bot", "day", "risk_pts", "usd_1mnq", "qty_base"]]], ignore_index=True)
    t2["day"] = pd.to_datetime(t2["day"])
    t2["r"] = t2["usd_1mnq"] / (t2["risk_pts"] * 2.0)
    t2["usd"] = t2["usd_1mnq"] * t2["qty_base"]
    s2 = pd.concat([s, pd.to_datetime(pd.read_csv(EXT_S)["date"])], ignore_index=True)
    return t2, s2


def window(t, s, bot, a, z):
    x = t[(t["bot"] == bot) & (t["day"] >= a) & (t["day"] <= z)].reset_index(drop=True)
    ss = list(s[(s >= a) & (s <= z)])
    return x, ss


# ------------------------------------------------------------------ 1. forward bands
def trade_fan(x, n=N_FAN, runs=RUNS, block=BLOCK, seed=5):
    """(runs x n) cumulative sums of block-resampled trade sequences of x."""
    rng = np.random.default_rng(seed)
    x = np.asarray(x, float)
    idx = np.array([block_indices(n, len(x), rng, block) for _ in range(runs)])
    return np.cumsum(x[idx], axis=1)


def quantiles(paths):
    q = np.percentile(paths, QS, axis=0)
    return {f"p{p}": [round(float(v), 2) for v in row] for p, row in zip(QS, q)}


def pct_at(paths, n, value):
    """Percent of simulated paths at trade n with a result <= value (n is 1-based)."""
    return round(100.0 * float((paths[:, n - 1] <= value + 1e-9).mean()), 1)


def session_view(ref_t, ref_s, w, obs_usd, obs_n, runs=RUNS, seed=9):
    """Block-resample w sessions (5-day blocks) of the reference: percentile of the base $ and of the trade count."""
    rng = np.random.default_rng(seed)
    pos = {d: i for i, d in enumerate(ref_s)}
    usd = np.zeros(len(ref_s))
    cnt = np.zeros(len(ref_s))
    for d, g in ref_t.groupby("day"):
        i = pos.get(d)
        if i is not None:
            usd[i] += g["usd"].sum()
            cnt[i] += len(g)
    idx = np.array([block_indices(w, len(ref_s), rng) for _ in range(runs)])
    su, sn = usd[idx].sum(1), cnt[idx].sum(1)
    return {"sessions": w, "usd_pct": round(100.0 * float((su <= obs_usd).mean()), 1),
            "trades_pct": round(100.0 * float((sn <= obs_n).mean()), 1),
            "usd_p10_p50_p90": [round(float(v)) for v in np.percentile(su, [10, 50, 90])],
            "trades_p10_p50_p90": [round(float(v), 1) for v in np.percentile(sn, [10, 50, 90])]}


# ------------------------------------------------------------------ 2. decay tests
def sprt_bounds(alpha=ALPHA, beta=BETA):
    return math.log((1 - beta) / alpha), math.log(beta / (1 - alpha))


def sprt_run(X, mu0, mu1, sd, alpha=ALPHA, beta=BETA):
    """Repeated SPRT over the rows of X (runs x n). Returns (first alarm trade, 1-based; 0 = none) per row and the last LLR."""
    X = np.atleast_2d(np.asarray(X, float))
    A, B = sprt_bounds(alpha, beta)
    llr = np.zeros(X.shape[0])
    first = np.zeros(X.shape[0], int)
    for j in range(X.shape[1]):
        llr = llr + ((X[:, j] - mu0) ** 2 - (X[:, j] - mu1) ** 2) / (2 * sd * sd)
        hit = (llr >= A) & (first == 0)
        first[hit] = j + 1
        llr = np.where(llr <= B, 0.0, llr)            # accept H0 -> restart the test
    return first, llr


def cusum_run(X, k, h):
    """Lower one-sided CUSUM S = max(0, S + k - x); alarm when S >= h. Returns (first alarm trade, 0 = none) and the last S."""
    X = np.atleast_2d(np.asarray(X, float))
    S = np.zeros(X.shape[0])
    first = np.zeros(X.shape[0], int)
    for j in range(X.shape[1]):
        S = np.maximum(0.0, S + k - X[:, j])
        hit = (S >= h) & (first == 0)
        first[hit] = j + 1
    return first, S


def sims(x, n, runs=2000, seed=21, shift=0.0):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, float)
    idx = np.array([block_indices(n, len(x), rng, BLOCK) for _ in range(runs)])
    return x[idx] - shift


def rates(first, horizon=HORIZON):
    hit = first[(first > 0)]
    within = float(((first > 0) & (first <= horizon)).mean())
    n80 = None
    srt = np.sort(np.where(first > 0, first, 10 ** 9))
    if len(srt) and srt[int(math.ceil(0.8 * len(srt))) - 1] < 10 ** 9:
        n80 = int(srt[int(math.ceil(0.8 * len(srt))) - 1])
    return {"flag_within_100": round(within, 3), "median_trades": int(np.median(hit)) if len(hit) else None, "n_for_80pct": n80}


def to_alarm(fwd, step_fn, cap=1000):
    """Trades AFTER the forward ones until the test alarms if every next trade equals the slump's mean (None = never by cap)."""
    xs = list(fwd)
    m = float(np.mean(fwd))
    for k in range(1, cap + 1):
        xs.append(m)
        if step_fn(np.array(xs)):
            return k
    return None


def decay_tests(ref_x, fwd_x, bad_x=None):
    """SPRT (halved, gone) + CUSUM calibrated on the reference; error rates by simulation; current state on the forward trades."""
    mu0, sd = float(np.mean(ref_x)), float(np.std(ref_x, ddof=1))
    base = sims(ref_x, LONG)
    out = {"mu0_r": round(mu0, 3), "sd_r": round(sd, 3), "alpha_nominal": ALPHA, "alpha_grid_if_false_alarms_over_max": list(ALPHA_GRID), "beta": BETA, "tests": {}}
    for name, mu1 in (("sprt_halved", mu0 / 2), ("sprt_gone", 0.0)):
        for al in ALPHA_GRID:              # nominal alpha 0.05, lowered until the SIMULATED false alarms are <= 10% per 100 trades
            f0, _ = sprt_run(base[:, :HORIZON], mu0, mu1, sd, al)
            if (f0 > 0).mean() <= FA_MAX:
                break
        fh, _ = sprt_run(base - mu0 / 2, mu0, mu1, sd, al)
        fg, _ = sprt_run(base - mu0, mu0, mu1, sd, al)
        row = {"h1_mu_r": round(mu1, 3), "alpha": al, "false_alarm_100": round(float((f0 > 0).mean()), 3),
               "halved": rates(fh), "gone": rates(fg)}
        if bad_x is not None:
            fb, _ = sprt_run(sims(bad_x, LONG, seed=22), mu0, mu1, sd, al)
            row["regime_2021_25"] = rates(fb)
        cf, llr = sprt_run(np.asarray(fwd_x)[None, :], mu0, mu1, sd, al)
        A, B = sprt_bounds(al)
        row["now"] = {"alarm": bool(cf[0] > 0), "alarm_at_trade": int(cf[0]) or None, "llr": round(float(llr[0]), 3),
                      "alarm_at_llr": round(A, 3),
                      "more_trades_if_slump_continues": None if cf[0] > 0 else to_alarm(fwd_x, lambda v: sprt_run(v[None, :], mu0, mu1, sd, al)[0][0] > 0)}
        out["tests"][name] = row
    # CUSUM: k = midpoint between mu0 and mu0/2; h = smallest grid value with <= 10% false alarms in 100 reference-like trades
    k = 0.75 * mu0
    h_pick = None
    for h in H_GRID:
        f0, _ = cusum_run(base[:, :HORIZON], k, h)
        if (f0 > 0).mean() <= FA_MAX:
            h_pick = h
            break
    h_pick = h_pick or H_GRID[-1]
    f0, _ = cusum_run(base[:, :HORIZON], k, h_pick)
    fh, _ = cusum_run(base - mu0 / 2, k, h_pick)
    fg, _ = cusum_run(base - mu0, k, h_pick)
    row = {"k_r": round(k, 3), "h_r": h_pick, "false_alarm_100": round(float((f0 > 0).mean()), 3), "halved": rates(fh), "gone": rates(fg)}
    if bad_x is not None:
        fb, _ = cusum_run(sims(bad_x, LONG, seed=22), k, h_pick)
        row["regime_2021_25"] = rates(fb)
    cf, S = cusum_run(np.asarray(fwd_x)[None, :], k, h_pick)
    row["now"] = {"alarm": bool(cf[0] > 0), "alarm_at_trade": int(cf[0]) or None, "s": round(float(S[0]), 3), "alarm_at_s": h_pick,
                  "more_trades_if_slump_continues": None if cf[0] > 0 else to_alarm(fwd_x, lambda v: cusum_run(v[None, :], k, h_pick)[0][0] > 0)}
    out["tests"]["cusum"] = row
    return out


# ------------------------------------------------------------------ build
def strategy(t, s, bot):
    fx, fs = window(t, s, bot, *FWD[bot])
    fwd_r, fwd_usd = fx["r"].to_numpy(), fx["usd"].to_numpy()
    g, l_ = fwd_usd[fwd_usd > 0].sum(), -fwd_usd[fwd_usd < 0].sum()
    o = {"forward": {"source": "backtest twin of the live params (tools/livegap via weird/twins_all.py), NOT broker fills",
                     "from": FWD[bot][0], "to": FWD[bot][1], "sessions": len(fs), "trades": int(len(fx)),
                     "sum_r": round(float(fwd_r.sum()), 2), "mean_r": round(float(fwd_r.mean()), 3) if len(fx) else None,
                     "usd_base": round(float(fwd_usd.sum())), "pf": round(float(g / l_), 2) if l_ else None,
                     "cum_r": [round(float(v), 3) for v in np.cumsum(fwd_r)], "cum_usd": [round(float(v)) for v in np.cumsum(fwd_usd)],
                     "days": [str(d.date()) for d in fx["day"]],
                     "risk_usd_base": [round(float(v)) for v in (fx["risk_pts"] * 2.0 * fx["qty_base"])] if len(fx) else []},
         "fans": {}, "decay": {}}
    n = len(fx)
    for ref, (a, z) in REFS.items():
        rx, rs = window(t, s, bot, a, z)
        pr = trade_fan(rx["r"].to_numpy())
        pu = trade_fan(rx["usd"].to_numpy())
        f = {"trades": int(len(rx)), "mean_r": round(float(rx["r"].mean()), 3), "usd_per_trade": round(float(rx["usd"].mean()), 1),
             "trades_per_week": round(len(rx) / (len(rs) / 5), 2), "cum_r": quantiles(pr), "cum_usd": quantiles(pu)}
        if n:
            f["forward_pct_r"] = pct_at(pr, n, fwd_r.sum())
            f["forward_pct_usd"] = pct_at(pu, n, fwd_usd.sum())
            f["forward_below_p10_at"] = [int(i + 1) for i in range(n) if np.cumsum(fwd_usd)[i] < f["cum_usd"]["p10"][i]]
            f["session_view"] = session_view(rx, rs, len(fs), fwd_usd.sum(), n)
        o["fans"][ref] = f
    b = t[t["bot"] == bot]
    full = b[b["day"] <= pd.Timestamp("2026-10-14")]
    pick = b[(b["day"] >= "2026-01-01") & (b["day"] <= "2026-06-30")]
    bad = b[(b["day"] >= "2021-01-01") & (b["day"] <= "2025-12-31")]
    o["decay"]["vs 2026 Jan-Jun (pick)"] = decay_tests(pick["r"].to_numpy(), fwd_r, bad["r"].to_numpy())
    o["decay"]["vs full backtest"] = decay_tests(full["r"].to_numpy(), fwd_r)
    return o


def usd(v):
    return f"{'+' if v >= 0 else '-'}${abs(v):,.0f}"


def verdict(res) -> str:
    L, A = res["strategies"]["LIT"], res["strategies"]["ATLAS"]
    lf, af = L["forward"], A["forward"]
    lp, lb = L["fans"]["2026 Jan-Jun (pick)"], L["fans"]["2021-25"]
    dp = L["decay"]["vs 2026 Jan-Jun (pick)"]["tests"]
    df = L["decay"]["vs full backtest"]["tests"]
    g, c = dp["sprt_gone"], dp["cusum"]
    sp, sb = lp["session_view"], lb["session_view"]
    ru = lf["risk_usd_base"]
    qm = [int(q) for q in res["_lit_qty"]]
    n1, n2 = g["now"]["more_trades_if_slump_continues"], c["now"]["more_trades_if_slump_continues"]
    pace_now = lf["trades"] / (lf["sessions"] / 5)
    pace_bt = L["fans"]["full backtest"]["trades_per_week"]
    wk = f"{n1 / pace_bt:.0f}-{n2 / pace_bt:.0f} weeks at LIT's usual {pace_bt:.1f} trades a week, {n1 / pace_now:.0f}-{n2 / pace_now:.0f} at the slump's {pace_now:.1f}"
    return (
        f"LIT's slump is {lf['trades']} trades from {lf['from']} to {lf['to']}: {lf['sum_r']:+.1f}R, {usd(lf['usd_base'])} at base size, PF {lf['pf']}. "
        f"Per trade (in R) it is unusual against every reference: only {lp['forward_pct_r']}% of 10-trade stretches resampled from the 2026 "
        f"Jan-Jun pick window and {lb['forward_pct_r']}% from 2021-25 are this bad or worse. In dollars it looks milder ({lp['forward_pct_usd']}% / "
        f"{lb['forward_pct_usd']}%) only because the wide stops of Oct-Nov cut the size to {min(qm)}-{max(qm)} micros, so 1R at base size was "
        f"${min(ru):,}-${max(ru):,} (average ${sum(ru) / len(ru):,.0f}) instead of about $800. The other unusual part is how FEW trades came: {lf['trades']} in {lf['sessions']} sessions, where Jan-Jun gives {sp['trades_p10_p50_p90'][1]:.0f} "
        f"({'none of ' + format(RUNS, ',') + ' resampled windows had so few' if sp['trades_pct'] == 0 else 'bottom ' + str(sp['trades_pct']) + '% of windows'}) "
        f"and even 2021-25 gives {sb['trades_p10_p50_p90'][1]:.0f} (bottom {sb['trades_pct']}%). "
        f"Against what the pick window promised (about {usd(lp['usd_per_trade'])} a trade, {usd(lp['usd_per_trade'] * 10)} for 10 trades) the "
        f"decay tests, run with measured false-alarm rates of {g['false_alarm_100']:.0%} (SPRT edge-gone) and {c['false_alarm_100']:.0%} (CUSUM) per 100 trades, "
        f"do {'ALARM' if g['now']['alarm'] or c['now']['alarm'] else 'NOT alarm yet'}: SPRT log-ratio {g['now']['llr']:.2f} of {g['now']['alarm_at_llr']:.2f}, CUSUM "
        f"{c['now']['s']:.1f} of {c['now']['alarm_at_s']:.1f}. If the next trades keep averaging {lf['mean_r']:+.2f}R, the SPRT trips after about "
        f"{g['now']['more_trades_if_slump_continues']} more trades and the CUSUM after about {c['now']['more_trades_if_slump_continues']} ({wk}). Against the whole 2021-26 backtest ({L['decay']['vs full backtest']['mu0_r']:+.2f}R a trade) the tests have almost no power: "
        f"an edge going to zero would be flagged within 100 trades in only {df['cusum']['gone']['flag_within_100']:.0%} of runs by the CUSUM "
        f"and {df['sprt_gone']['gone']['flag_within_100']:.1%} by the SPRT. "
        f"Verdict: the slump is real evidence that LIT is not trading like its hot 2026 first half, and it fits LIT drifting back toward its "
        f"2021-25 self (about breakeven after costs, {usd(lb['usd_per_trade'])} a trade); 10 trades cannot yet separate 'edge gone' from 'bad run', and the "
        f"tests would need roughly {g['now']['more_trades_if_slump_continues']}-{c['now']['more_trades_if_slump_continues']} more trades like these to call it. "
        f"ATLAS in the same weeks: {af['trades']} trades, {af['sum_r']:+.1f}R, {usd(af['usd_base'])} at base size, at percentile {A['fans']['2026 Jan-Jun (pick)']['forward_pct_usd']:.0f} "
        f"of its Jan-Jun fan, no decay signal. Caveats: the forward trades are the backtest twin of the live params, not broker fills "
        f"(live matched the twin when nobody touched the trades); 10 LIT trades is a tiny sample; percentiles come from resampling one 2026 half-year "
        f"(80 LIT trades). Nothing here is a reason to change live: that needs the owner and the full proof protocol.")


def build(asof="2026-12-07"):
    t, s = load()
    res = {"asof": asof, "question": "Is LIT's Oct 17 - Dec 4 slump inside what the backtest expects, or a sign the edge is gone?",
           "what": "monitor only: forward bands (block bootstrap fans) + SPRT / CUSUM decay tests on net R per trade with simulated error rates",
           "units": "R = net R per micro (costs in); usd = base size ($800 risk a trade, max 40 LIT / 20 ATLAS micros)",
           "data": {"backtest": "research/kit/golden/mc_trades_1207.csv.gz (to 2026-10-14)",
                    "forward": "research/handoff/2026-12-07/fresh/ext_trades.csv (backtest twin after the book; not broker fills)"},
           "settings": {"fan_runs": RUNS, "block_trades": BLOCK, "alpha_nominal": ALPHA, "alpha_grid_if_false_alarms_over_max": list(ALPHA_GRID), "beta": BETA, "cusum_false_alarm_max_100": FA_MAX,
                        "sim_runs": 2000, "sim_trades": LONG},
           "strategies": {"LIT": strategy(t, s, "lit"), "ATLAS": strategy(t, s, "atlas")}}
    res["_lit_qty"] = list(window(t, s, "lit", *FWD["lit"])[0]["qty_base"])
    res["verdict"] = verdict(res)
    del res["_lit_qty"]
    return res


def bands_only(res):
    return {"asof": res["asof"], "what": "cumulative result after N trades (N = 1..100): p5..p95 fans from block-resampled reference "
            "windows, with the forward line (backtest twin)", "units": res["units"],
            "strategies": {k: {"forward": {kk: v["forward"][kk] for kk in ("from", "to", "trades", "cum_r", "cum_usd", "source")},
                               "fans": {ref: {kk: f[kk] for kk in ("trades", "cum_r", "cum_usd") if kk in f} |
                                        {kk: f.get(kk) for kk in ("forward_pct_r", "forward_pct_usd", "forward_below_p10_at")}
                                        for ref, f in v["fans"].items()}}
                           for k, v in res["strategies"].items()}}


if __name__ == "__main__":
    r = build(sys.argv[1] if len(sys.argv) > 1 else "2026-12-07")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(r, open(OUT, "w", encoding="utf-8"), indent=1)
    json.dump(bands_only(r), open(OUT_BANDS, "w", encoding="utf-8"), indent=1)
    print(r["verdict"])
    for n, v in r["strategies"].items():
        print("\n", n, json.dumps(v["forward"] | {"cum_r": None, "cum_usd": None, "days": None}))
        for ref, f in v["fans"].items():
            print("  fan", ref, {k: f.get(k) for k in ("trades", "mean_r", "usd_per_trade", "trades_per_week", "forward_pct_r", "forward_pct_usd", "forward_below_p10_at", "session_view")})
        for ref, d in v["decay"].items():
            print("  decay", ref, "mu0", d["mu0_r"], "sd", d["sd_r"])
            for tn, tv in d["tests"].items():
                print("    ", tn, json.dumps(tv))
    print("wrote", OUT, OUT_BANDS)
