"""The Skeptic: tries to break every finding that got through the search and the check years. Never opens the sealed holdout."""
from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

from . import CONFIRM, SEARCH
from . import backtest as BT
from . import dna as D
from . import table as T
from kit import stats as S

DEV = (SEARCH[0], CONFIRM[1])
_N = NormalDist()


def strategy(d, n_placebo=120) -> dict:
    tests, m = [], BT.test(d, DEV)
    tr = BT.trades(d, *DEV)
    r = tr["nr"].to_numpy()

    def add(id, label, ok, detail, must=True):
        tests.append({"id": id, "label": label, "pass": bool(ok), "must": must, "detail": detail})
    x2 = BT.test(d, DEV, slip=2, comm=3.8)
    add("costs", "Double costs", x2["netR"] > 0, f"{x2['netR']:+.1f}R ({_usd(x2['net'])}) with 2 ticks a fill and $3.80 a trade; {m['netR']:+.1f}R at normal costs")
    lt = BT.test(d, DEV, delay=1)
    add("late", "Entered one bar late", lt["n"] and lt["netR"] > 0, f"{lt.get('netR', 0):+.1f}R when every entry is 5 minutes late")
    ys = [y for y in m["years"] if y["n"] >= 8]
    good = sum(y["netR"] > 0 for y in ys)
    add("years", "Year by year", ys and good / len(ys) >= 0.8, f"{good} of {len(ys)} years made money: " + ", ".join(f"{y['y']} {y['netR']:+.1f}R" for y in m["years"]))
    top = np.sort(r)[::-1][:5].sum()
    add("few", "Without its 5 best trades", r.sum() - top > 0, f"{r.sum() - top:+.1f}R left of {r.sum():+.1f}R")
    nb = [BT.test(c, DEV) for c in D.neighbours(d)]
    nb = [q for q in nb if q["n"] >= 30]
    pos = sum(q["netR"] > 0 for q in nb)
    add("near", "Settings next door", not nb or pos / len(nb) >= 0.7, f"{pos} of {len(nb)} neighbouring settings also make money" if nb else "no numbers to move")
    drop = []
    for what, c in D.drops(d):
        q = BT.test(c, DEV)
        drop.append({"part": what, "t": q.get("t", 0), "netR": q.get("netR", 0), "n": q["n"], "earns": bool(q["n"] == 0 or q.get("t", 0) < m["t"] - 0.25)})
    dead = [q["part"] for q in drop if not q["earns"]]
    add("parts", "Every part earns its place", not dead, ("no better than the simpler version " + "; ".join(dead)) if dead else
        (f"all {len(drop)} removable parts help" if drop else "nothing to remove"), must=False)
    sig = BT.signals(d, *DEV)
    pd_ = S.placebo(sig, "NQ", n_placebo, "direction", metric="net")
    pt_ = S.placebo(sig, "NQ", n_placebo, "time", metric="net")
    add("coin", "Against a coin flip for the direction", pd_["p"] < 0.05, f"p {pd_['p']:.3f}: random directions at the same moments average {_usd(pd_['null_mean'])}, this rule {_usd(pd_['actual'])}")
    add("day", "Against the same trade on random days", pt_["p"] < 0.05, f"p {pt_['p']:.3f}: random nearby days average {_usd(pt_['null_mean'])}")
    vix = T.load().cols["vix"]
    v = vix[np.searchsorted(T.load().iso, tr["day"].dt.strftime("%Y-%m-%d").to_numpy())]
    c = np.nanmedian(vix[T.between(T.load(), *DEV)])
    lo, hi = r[v <= c], r[v > c]
    reg = {"calm": {"n": len(lo), "netR": round(float(lo.sum()), 1)}, "nervous": {"n": len(hi), "netR": round(float(hi.sum()), 1)}, "vix": round(float(c), 1)}
    add("regime", "Calm and nervous markets", lo.sum() > 0 and hi.sum() > 0, f"VIX at or below {c:.1f}: {lo.sum():+.1f}R in {len(lo)}; above: {hi.sum():+.1f}R in {len(hi)}", must=False)
    return {"m": m, "tests": tests, "drop": drop, "regime": reg, "alive": all(q["pass"] for q in tests if q["must"])}


def score_text(d):
    return f"{'under 1' if d < 0.01 else 'over 99' if d > 0.99 else format(d * 100, '.0f')} out of 100 (95 needed)"


def _usd(v):
    return f"{'-' if v < 0 else '+'}${abs(v):,.0f}"


def deflated(m, tries: int, sr_var: float) -> float:
    """Bailey and Lopez de Prado's deflated Sharpe (kit formula) from the stored daily moments, with the true number of tries."""
    n = max(m["days"], 2)
    V, N, g = max(sr_var, 1.0 / n), max(tries, 2), 0.5772156649
    sr0 = math.sqrt(V) * ((1 - g) * _N.inv_cdf(1 - 1 / N) + g * _N.inv_cdf(1 - 1 / (N * math.e)))
    den = math.sqrt(max(1e-12, 1 - m["skew"] * m["sr"] + (m["kurt"] - 1) / 4 * m["sr"] ** 2))
    return round(_N.cdf((m["sr"] - sr0) * math.sqrt(n - 1) / den), 4)


def assessment(sk, dsr, tries, confirm, hold=None, used=False) -> dict:
    """the written verdict the brief asks for, from the numbers above only."""
    m, T_ = sk["m"], {q["id"]: q for q in sk["tests"]}
    bad = [q for q in sk["tests"] if not q["pass"]]
    best = [q for q in sk["tests"] if q["pass"]]
    s = {"for": f"{m['n']} trades 2021-10 to 2026-06, {m['netR']:+.1f}R after costs ({_usd(m['net'])} on 1 MNQ), and the check years 2025 to mid 2026 "
                f"{'also made' if confirm['netR'] > 0 else 'did not make'} money ({confirm['netR']:+.1f}R)." + (f" Passed: {', '.join(q['label'].lower() for q in best)}." if best else ""),
         "against": f"It is the pick of {tries:,} tries. The luck test that counts them all (deflated Sharpe) gives it {score_text(dsr)}." + (" Failed: " + "; ".join(f"{q['label'].lower()} ({q['detail']})" for q in bad) + "." if bad else ""),
         "weakest": T_["near"]["detail"] + "." if not T_["near"]["pass"] else "The fills: 1 tick a side is assumed on every order, fast bars can be worse." if T_["costs"]["pass"] else "It has no room for worse fills.",
         "uncertainty": f"The average trade is {m['avgR']:+.3f}R with a drawdown of {m['ddR']:.1f}R; a sample of {m['n']} cannot pin that down.",
         "failure": f"Most at risk when VIX is {'above' if sk['regime']['nervous']['netR'] < sk['regime']['calm']['netR'] else 'at or below'} {sk['regime']['vix']} ({min(sk['regime']['nervous']['netR'], sk['regime']['calm']['netR']):+.1f}R there).",
         "next": "Paper trades from today on, untouched, are the only fresh evidence left." if hold else "The sealed months stay sealed for it: it did not earn a look." if not sk["alive"] else "Its family line has used its one look at the sealed months; only paper trades from today on can add evidence." if used else "One look at the sealed months."}
    if hold:
        s["holdout"] = f"Sealed months from 2026-07: {hold['n']} trades, {hold.get('netR', 0):+.1f}R ({_usd(hold.get('net', 0))})."
    return s
