"""research/kit/bayes.py -- Bayesian edge tracker per strategy (ASC-024). MONITOR ONLY: it never switches, sizes or arms anything
(a drift SWITCH was rejected 0/51; docs/TESTED_AND_REJECTED.md).

Model: per-trade result in R (net of costs, per micro) ~ Normal(mu, sigma^2) with a Normal-Inverse-Gamma prior built from the
backtest of the live model (2021-10..2026-10-14), weighted by an explicit prior strength k0 (= how many trades the whole backtest
counts as). Posterior of mu = Student-t; P(edge > 0) = P(mu > 0). Skew check: a Bayesian bootstrap of the same pooled data
(backtest trades re-weighted to k0 in total + forward trades at weight 1) must tell the same story.

    python research/kit/bayes.py                 # -> research/lab/edge_post.json (+ the read-out printed)

Data, honestly: the prior = research/kit/golden/mc_trades_1207.csv.gz (LIT 631 / ATLAS 1,288 backtest trades). The forward trades
= research/handoff/2026-12-07/of/lit_atlas_sep_nov.json after 2026-10-14: the backtest TWIN replayed on the bars after the
prior window (not broker fills; research/handoff/2026-12-07/weird/REPORT.md found live = twin when nobody touched the trades).
No per-trade live ledger is in this checkout; Nov 21 - Dec 4 trades are not in a per-trade file here.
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
PRIOR_FILE = os.path.join(HERE, "golden", "mc_trades_1207.csv.gz")
FORWARD_FILE = os.path.join(ROOT, "research", "handoff", "2026-12-07", "of", "lit_atlas_sep_nov.json")
OUT = os.path.join(ROOT, "research", "lab", "edge_post.json")
PRIOR_END = "2026-10-14"
RISK_USD = 800.0                  # the 12-07 base size ($800 risk a trade) for $ read-outs
K0_GRID = (10, 20, 30, 50, 100)   # rule fixed before the run: the smallest k0 with <= 5% false alarms on 2026-like trades
FALSE_ALARM_MAX = 0.05
SIM_RUNS, SIM_TRADES, BURN_IN = 1000, 60, 5


# ------------------------------------------------------------------ Student-t CDF (numpy-only; no scipy here)
def _betacf(a, b, x, it=200, eps=3e-14):
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, it + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e-300
        de = d * c
        h *= de
        if abs(de - 1.0) < eps:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def t_cdf(t, nu):
    x = nu / (nu + t * t)
    p = 0.5 * betainc(nu / 2.0, 0.5, x)
    return 1.0 - p if t > 0 else p


def t_ppf(q, nu):
    lo, hi = -50.0, 50.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if t_cdf(mid, nu) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ------------------------------------------------------------------ Normal-Inverse-Gamma
def prior_from(x, k0):
    """NIG prior worth k0 trades: mean and spread of the backtest R."""
    x = np.asarray(x, float)
    a0 = k0 / 2.0
    return {"m0": float(x.mean()), "k0": float(k0), "a0": a0, "b0": a0 * float(x.var(ddof=1))}


def posterior(pr, x):
    """NIG posterior after the forward trades x. mu ~ t_{2a}(m, b / (a k))."""
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        m, k, a, b = pr["m0"], pr["k0"], pr["a0"], pr["b0"]
    else:
        xb = float(x.mean())
        k = pr["k0"] + n
        m = (pr["k0"] * pr["m0"] + n * xb) / k
        a = pr["a0"] + n / 2.0
        b = pr["b0"] + 0.5 * float(((x - xb) ** 2).sum()) + pr["k0"] * n * (xb - pr["m0"]) ** 2 / (2 * k)
    scale = math.sqrt(b / (a * k))
    return {"n": n, "mean": m, "scale": scale, "nu": 2 * a, "p_pos": t_cdf(m / scale, 2 * a)}


def interval(post, ci=0.8):
    q = t_ppf(0.5 + ci / 2, post["nu"])
    return post["mean"] - q * post["scale"], post["mean"] + q * post["scale"]


def p_pos_path(pr, x):
    """P(edge > 0) after each forward trade (vectorised running NIG update)."""
    x = np.asarray(x, float)
    n = np.arange(1, len(x) + 1)
    cs, cs2 = np.cumsum(x), np.cumsum(x * x)
    xb = cs / n
    ss = cs2 - n * xb * xb
    k = pr["k0"] + n
    m = (pr["k0"] * pr["m0"] + n * xb) / k
    a = pr["a0"] + n / 2.0
    b = pr["b0"] + 0.5 * ss + pr["k0"] * n * (xb - pr["m0"]) ** 2 / (2 * k)
    sc = np.sqrt(b / (a * k))
    return np.array([t_cdf(mi / si, 2 * ai) for mi, si, ai in zip(m, sc, a)])


def bayes_bootstrap(prior_x, fwd_x, k0, n=4000, seed=3):
    """Skew check: Dirichlet-weighted mean of backtest (total weight k0) + forward (weight 1 each)."""
    rng = np.random.default_rng(seed)
    px, fx = np.asarray(prior_x, float), np.asarray(fwd_x, float)
    alpha = np.r_[np.full(len(px), k0 / len(px)), np.ones(len(fx))]
    allx = np.r_[px, fx]
    w = rng.gamma(alpha, size=(n, len(alpha)))
    mu = (w * allx).sum(1) / w.sum(1)
    lo, hi = np.percentile(mu, [10, 90])
    return {"mean": float(mu.mean()), "lo80": float(lo), "hi80": float(hi), "p_pos": float((mu > 0).mean())}


# ------------------------------------------------------------------ calibration by simulation
def simulate(pr, pool, runs=SIM_RUNS, trades=SIM_TRADES, seed=11):
    """Forward sequences drawn (with replacement) from `pool`; returns P(edge > 0) paths (runs x trades)."""
    rng = np.random.default_rng(seed)
    pool = np.asarray(pool, float)
    return np.array([p_pos_path(pr, rng.choice(pool, trades)) for _ in range(runs)])


def calibrate(prior_x, good_pool, bad_pool, k0_grid=K0_GRID):
    """For each k0: false-alarm rate (2026-like sequence ever below 0.5 after the burn-in) and detection on 2021-25-like
    sequences (share that crosses below 0.5 within SIM_TRADES, median trades to the first cross)."""
    rows = []
    for k0 in k0_grid:
        pr = prior_from(prior_x, k0)
        g = simulate(pr, good_pool)
        bpaths = simulate(pr, bad_pool, seed=12)
        fa = float((g[:, BURN_IN - 1:] < 0.5).any(1).mean())
        crossed = (bpaths < 0.5)
        first = np.where(crossed.any(1), crossed.argmax(1) + 1, -1)
        hit = first[first > 0]
        rows.append({"k0": k0, "false_alarm": round(fa, 3), "stays_positive": round(1 - fa, 3),
                     "bad_crossed_share": round(float(len(hit) / len(first)), 3),
                     "bad_median_delay": int(np.median(hit)) if len(hit) else None,
                     "good_end_p_pos_median": round(float(np.median(g[:, -1])), 3),
                     "bad_end_p_pos_median": round(float(np.median(bpaths[:, -1])), 3)})
    ok = [r for r in rows if r["false_alarm"] <= FALSE_ALARM_MAX]
    pick = ok[0] if ok else rows[-1]
    return rows, pick


# ------------------------------------------------------------------ inputs + report
def load_inputs(prior_file=PRIOR_FILE, forward_file=FORWARD_FILE):
    t = pd.read_csv(prior_file)
    t["r"] = t["usd_1mnq"] / (t["risk_pts"] * 2.0)          # net R per micro (costs in)
    t["day"] = pd.to_datetime(t["day"])
    f = pd.DataFrame(json.load(open(forward_file, encoding="utf-8"))["trades"]) if os.path.exists(forward_file) else pd.DataFrame(columns=["s", "day", "r"])
    f["bot"] = f["s"].str.lower()
    f["day"] = pd.to_datetime(f["day"])
    f = f[f["day"] > pd.Timestamp(PRIOR_END)]
    return t, f


def tracker(asof: str, prior_file=PRIOR_FILE, forward_file=FORWARD_FILE) -> dict:
    t, f = load_inputs(prior_file, forward_file)
    out = {"asof": asof, "what": "Bayesian edge tracker (monitor only): posterior of the mean net R per trade; $ at $800 risk a trade",
           "method": "Normal-Inverse-Gamma prior from the 2021-10..2026-10-14 backtest worth k0 trades; Student-t posterior; "
                     "Bayesian-bootstrap skew check; k0 = smallest of 10/20/30/50/100 with <= 5% false alarms on 2026-like "
                     f"sequences ({SIM_RUNS} runs x {SIM_TRADES} trades, burn-in {BURN_IN})",
           "forward_source": "research/handoff/2026-12-07/of/lit_atlas_sep_nov.json after 2026-10-14 = backtest twin on the bars "
                             "after the prior window (not broker fills); no per-trade live ledger in this checkout",
           "strategies": {}}
    for bot, name in (("lit", "LIT"), ("atlas", "ATLAS")):
        b = t[t["bot"] == bot]
        px = b["r"].to_numpy()
        good = b[b["day"] >= "2026-01-01"]["r"].to_numpy()
        bad = b[b["day"] < "2026-01-01"]["r"].to_numpy()
        rows, pick = calibrate(px, good, bad)
        k0 = pick["k0"]
        pr = prior_from(px, k0)
        fx = f[f["bot"] == bot]["r"].to_numpy(float)
        po = posterior(pr, fx)
        lo, hi = interval(po)
        p0 = posterior(pr, [])
        bb = bayes_bootstrap(px, fx, k0)
        months = (b["day"].max() - b["day"].min()).days / 30.44
        per_mo = len(b) / months
        z = lambda v: round(float(v), 3)  # noqa: E731
        out["strategies"][name] = {
            "prior": {"trades": len(b), "from": str(b["day"].min().date()), "to": str(b["day"].max().date()), "mean_r": z(px.mean()),
                      "sd_r": z(px.std(ddof=1)), "skew": z(pd.Series(px).skew()), "k0": k0, "p_pos_prior_only": z(p0["p_pos"]),
                      "mean_r_2026": z(good.mean()), "mean_r_2021_25": z(bad.mean())},
            "forward": {"trades": int(len(fx)), "from": str(f[f["bot"] == bot]["day"].min().date()) if len(fx) else None,
                        "to": str(f[f["bot"] == bot]["day"].max().date()) if len(fx) else None,
                        "sum_r": z(fx.sum()) if len(fx) else 0.0, "mean_r": z(fx.mean()) if len(fx) else None},
            "posterior": {"mean_r": z(po["mean"]), "lo80_r": z(lo), "hi80_r": z(hi), "p_edge_pos": z(po["p_pos"]),
                          "usd_per_trade": round(po["mean"] * RISK_USD), "usd_per_trade_lo80": round(lo * RISK_USD),
                          "usd_per_trade_hi80": round(hi * RISK_USD), "trades_per_month_backtest": round(per_mo, 2),
                          "usd_per_month_at_800_risk": round(po["mean"] * RISK_USD * per_mo)},
            "skew_check_bootstrap": {k: z(v) for k, v in bb.items()},
            "calibration": rows, "picked": pick}
    out["readout"] = readout(out)
    return out


def usd(v) -> str:
    return f"{'+' if v >= 0 else '-'}${abs(v):,.0f}"


def readout(o) -> str:
    L, A = o["strategies"]["LIT"], o["strategies"]["ATLAS"]
    def one(n, s):
        p, f = s["posterior"], s["forward"]
        return (f"{n}: {f['trades']} forward trades ({f['sum_r']:+.1f}R) on top of a backtest prior worth {s['prior']['k0']} trades "
                f"-> P(edge > 0) {p['p_edge_pos']:.0%} (prior alone {s['prior']['p_pos_prior_only']:.0%}), mean {p['mean_r']:+.2f}R a trade "
                f"= {usd(p['usd_per_trade'])} at $800 risk (80%: {usd(p['usd_per_trade_lo80'])} to {usd(p['usd_per_trade_hi80'])})")
    return (one("LIT", L) + ". " + one("ATLAS", A) + ". "
            f"How fast it notices: if trades turn 2021-25-like, the LIT read drops below 50% in {L['picked']['bad_crossed_share']:.0%} of "
            f"{SIM_TRADES}-trade runs (median {L['picked']['bad_median_delay']} trades), ATLAS in {A['picked']['bad_crossed_share']:.0%} "
            f"(median {A['picked']['bad_median_delay']}); on 2026-like trades it wrongly drops below 50% in "
            f"{L['picked']['false_alarm']:.0%} / {A['picked']['false_alarm']:.0%} of runs. Monitor only: the 2021-25 backtest itself "
            f"averages {L['prior']['mean_r_2021_25']:+.2f}R (LIT) and {A['prior']['mean_r_2021_25']:+.2f}R (ATLAS) a trade, so "
            "'edge gone' looks like a slow slide to ~50%, not a sharp break. Forward trades are the backtest twin, not broker fills.")


if __name__ == "__main__":
    asof = sys.argv[1] if len(sys.argv) > 1 else pd.Timestamp.now(tz="America/New_York").strftime("%Y-%m-%d")
    o = tracker(asof)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(o, fh, indent=1)
    print(o["readout"])
    for n, s in o["strategies"].items():
        print(n, json.dumps({k: s[k] for k in ("prior", "forward", "posterior", "skew_check_bootstrap", "picked")}))
        for r in s["calibration"]:
            print("   ", r)
    print("wrote", OUT)
