"""Liquidity draws study (2026-12-03, research only, paper). Which pools get taken by 16:00 ET, and when.

Data: data/NQ_5m.csv (TradingView NQ1! / NinjaTrader futures bars, back-adjusted, 2021-10 .. 2026-12), VIX_1d.csv. Levels and
"taken" exactly as tools/liquidity_draws.py (shared code). Case = (day, checkpoint, level untaken at the checkpoint);
label = taken (traded through by a tick; settle = touch) before 16:00 ET.

Rules written BEFORE looking at results:
  * Base model = P(taken) by checkpoint x distance-in-ADR bin, fit on 2026 Jan-Jun ONLY (Laplace +1/+2). Checked on
    2026 Jul-Oct and 2021-25 (and Nov 2026 forward) by Brier vs the per-checkpoint base rate and calibration.
  * Factors beyond distance: level kind (13), which side was taken first (same / opposite / none), VIX band (4), distance
    in points vs ADR (is it points or ADR?). For each factor level: observed hits vs expected from the base model, z-test.
    A factor counts only if Holm p < 0.05 in 2021-25 AND the same sign with p < 0.05 in Jul-Oct 2026 AND the same sign in
    Jan-Jun 2026. Otherwise "no edge beyond distance".
  * The live table (model.json) is refit on all days 2021-10 .. 2026-10 (bigger N) once the Jan-Jun table passes the checks;
    Nov 2026 stays unseen as a forward check.

  python -X utf8 research/liquidity-draws-2026-12-03/study.py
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
sys.path.insert(0, os.path.join(ROOT, "tools"))
import liquidity_draws as LD  # noqa: E402

CACHE = os.path.join(HERE, "_cases.pkl")


def build_cases():
    df = LD.load_bars()
    vix = LD.load_vix()
    days = LD.split_days(df)
    rows, daily = [], []
    for i in range(len(days)):
        td, D = days[i]
        if pd.Timestamp(td).weekday() >= 5 or len(D["e"]) < 200 or D["e"][-1] < 1315:
            continue
        ctx = LD.day_context(days, i)
        if ctx is None:
            continue
        vb = LD.vix_band(LD.prior_vix(vix, td))
        for cp, ce in LD.CHECKPOINTS.items():
            r = LD.levels_at(days, i, ctx, ce)
            if r is None:
                continue
            lvls, px, cpi = r
            fs = LD.first_side(D, lvls, cpi)
            for x in lvls:
                if x["taken_i"] is not None:
                    if cp == "09:30":
                        daily.append({"td": td, "k": x["k"], "pre": 1, "hit": 1})
                    continue
                o = LD.outcome(D, x, cpi)
                fam = "high" if x["side"] == "above" else "low"
                rows.append({"td": td, "cp": cp, "k": x["k"], "side": x["side"], "dist": x["dist"],
                             "dist_adr": x["dist_adr"], "adr": ctx["adr"], "vix": vb,
                             "first": "none" if fs is None else ("same" if fs == fam else "opp"),
                             "hit": int(o is not None),
                             "hit_min": (int(D["e"][o]) - ce) if o is not None else None})
                if cp == "09:30":
                    daily.append({"td": td, "k": x["k"], "pre": 0, "hit": int(o is not None)})
    cases = pd.DataFrame(rows)
    dd = pd.DataFrame(daily)
    pd.to_pickle((cases, dd), CACHE)
    return cases, dd


def period(td):
    if td < "2026-01-01":
        return "2021-25"
    if td <= "2026-06-30":
        return "H1"
    if td <= "2026-10-31":
        return "JulOct"
    return "Nov+"


def fit_table(c):
    tab = {}
    for cp in LD.CHECKPOINTS:
        cells = []
        s = c[c.cp == cp]
        b = s.dist_adr.map(LD.dist_bin)
        for j in range(len(LD.DIST_BINS) - 1):
            m = b == j
            n = int(m.sum()); k = int(s.hit[m].sum())
            cells.append({"lo": LD.DIST_BINS[j], "hi": LD.DIST_BINS[j + 1], "n": n, "p": (k + 1) / (n + 2)})
        tab[cp] = cells
    return tab


def predict(tab, c):
    return np.array([tab[cp][LD.dist_bin(d)]["p"] for cp, d in zip(c.cp, c.dist_adr)])


def auc(y, p):
    y = np.asarray(y); p = np.asarray(p)
    r = pd.Series(p).rank().to_numpy()
    n1 = y.sum(); n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else float("nan")


def ztest(y, p):
    o, e, v = y.sum(), p.sum(), (p * (1 - p)).sum()
    z = (o - e) / math.sqrt(v) if v > 0 else 0.0
    pv = math.erfc(abs(z) / math.sqrt(2))
    return int(len(y)), float(o), float(e), z, pv


def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[i])); adj[i] = run
    return adj


def main():
    if os.path.exists(CACHE) and "--rebuild" not in sys.argv:
        cases, dd = pd.read_pickle(CACHE)
    else:
        cases, dd = build_cases()
    cases["per"] = cases.td.map(period)
    out = {"n_cases": len(cases), "days": int(cases.td.nunique())}
    print("cases", len(cases), "days", cases.td.nunique(), cases.groupby("per").td.nunique().to_dict())

    H1 = cases[cases.per == "H1"]
    tab = fit_table(H1)
    base = H1.groupby("cp").hit.mean().to_dict()
    res = {}
    for per in ("H1", "JulOct", "2021-25", "Nov+"):
        s = cases[cases.per == per]
        p = predict(tab, s); b = s.cp.map(base).to_numpy(); y = s.hit.to_numpy()
        res[per] = {"n": len(s), "days": int(s.td.nunique()), "rate": float(y.mean()),
                    "brier": float(np.mean((p - y) ** 2)), "brier_base": float(np.mean((b - y) ** 2)),
                    "auc": auc(y, p)}
        # calibration
        cal = []
        for lo, hi in ((0, .1), (.1, .2), (.2, .3), (.3, .4), (.4, .5), (.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)):
            m = (p >= lo) & (p < hi)
            if m.sum():
                cal.append([lo, hi, int(m.sum()), float(p[m].mean()), float(y[m].mean())])
        res[per]["cal"] = cal
    out["base_model"] = res
    for k, v in res.items():
        print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items() if a != "cal"})
        for row in v["cal"]:
            print("   cal", row[0], row[1], row[2], round(row[3], 3), round(row[4], 3))

    # factor tests
    tests = []
    for fac, vals in (("k", sorted(cases.k.unique())), ("first", ["same", "opp", "none"]),
                      ("vix", ["<15", "15-20", "20-25", "25+"])):
        for val in vals:
            row = {"factor": fac, "level": val}
            for per in ("H1", "JulOct", "2021-25", "Nov+"):
                s = cases[(cases.per == per) & (cases[fac] == val)]
                if len(s) == 0:
                    row[per] = None; continue
                row[per] = ztest(s.hit.to_numpy(), predict(tab, s))
            tests.append(row)
    # points vs ADR: within a fixed ADR bin, does the point distance matter? split by ADR above / below median
    med = float(cases.adr.median())
    cases["adr_regime"] = np.where(cases.adr >= med, "adr_high", "adr_low")
    out["adr_median"] = med
    for val, m in (("adr_low", cases.adr < med), ("adr_high", cases.adr >= med)):
        row = {"factor": "adr_regime", "level": val}
        for per in ("H1", "JulOct", "2021-25", "Nov+"):
            s = cases[(cases.per == per) & m]
            row[per] = ztest(s.hit.to_numpy(), predict(tab, s)) if len(s) else None
        tests.append(row)
    p2125 = np.array([t["2021-25"][4] if t["2021-25"] else 1.0 for t in tests])
    adj = holm(p2125)
    for t, a in zip(tests, adj):
        t["holm_2021_25"] = float(a)
        z25 = t["2021-25"][3] if t["2021-25"] else 0
        jo = t["JulOct"]; h1 = t["H1"]
        t["passes"] = bool(a < 0.05 and jo and jo[4] < 0.05 and np.sign(jo[3]) == np.sign(z25)
                           and h1 and np.sign(h1[3]) == np.sign(z25))
    out["factor_tests"] = tests
    print("\nfactor tests: level  O/E (N)  H1 | JulOct | 2021-25 (holm) | Nov+   pass")
    for t in tests:
        def f(x):
            return "-" if not x else f"{x[1]/max(x[2],1e-9):.2f} ({x[0]})"
        print(f"  {t['factor']:<10} {t['level']:<7} {f(t['H1']):<14} {f(t['JulOct']):<14} {f(t['2021-25']):<16}"
              f" holm {t['holm_2021_25']:.3g}  {f(t['Nov+']):<14} {'PASS' if t['passes'] else ''}")

    # descriptives: at 09:30, for each kind, share already taken pre-RTH and P(taken by 16:00 | untaken at 09:30)
    dd["per"] = dd.td.map(period)
    desc = []
    for k in sorted(dd.k.unique()):
        row = {"k": k}
        for per in ("H1", "JulOct", "2021-25"):
            s = dd[(dd.k == k) & (dd.per == per)]
            u = s[s.pre == 0]
            row[per] = {"n_days": int(len(s)), "pre_taken": float(s.pre.mean()) if len(s) else None,
                        "n_untaken": int(len(u)), "p_rth": float(u.hit.mean()) if len(u) else None,
                        "med_dist_adr": float(cases[(cases.k == k) & (cases.per == per) & (cases.cp == "09:30")].dist_adr.median())
                        if len(u) else None}
        desc.append(row)
    out["desc_0930"] = desc
    print("\nat 09:30: kind  pre-taken / P(by 16:00 | untaken) [n] median dist ADR  -- H1 | JulOct | 2021-25")
    for r in desc:
        print("  ", r["k"], *[f"{r[p]['pre_taken']:.0%}/{(r[p]['p_rth'] or 0):.0%} [{r[p]['n_untaken']}] d{(r[p]['med_dist_adr'] or 0):.2f}"
                             for p in ("H1", "JulOct", "2021-25") if r[p]["n_days"]])

    # time-of-day: share of 09:30-untaken hits by hour of the hit
    s = cases[(cases.cp == "09:30") & (cases.hit == 1)]
    hrs = (s.hit_min // 60).value_counts(normalize=True).sort_index()
    out["hit_hour_after_0930"] = {str(int(k)): float(v) for k, v in hrs.items()}
    print("\nhits after 09:30 by hours since 09:30:", {int(k): round(v, 3) for k, v in hrs.items()})

    # day-level: both sides (PDH and PDL) taken; which first
    # (computed in a light pass from cases at 05:00 is not enough; use 09:30 desc instead)

    # live table: refit on all days through Oct 2026
    allfit = cases[cases.per != "Nov+"].copy()
    live = fit_table(allfit)
    nov = cases[cases.per == "Nov+"]
    pn = predict(live, nov); yn = nov.hit.to_numpy(); bn = nov.cp.map(allfit.groupby("cp").hit.mean()).to_numpy()
    out["live_nov_check"] = {"n": len(nov), "brier": float(np.mean((pn - yn) ** 2)), "brier_base": float(np.mean((bn - yn) ** 2)),
                             "auc": auc(yn, pn)}
    print("\nlive table on Nov 2026 forward:", out["live_nov_check"])
    passing = [f"{t['factor']}={t['level']}" for t in tests if t["passes"]]
    note = ("Odds = distance (in average daily ranges) x time of day, from NQ futures 2021-10..2026-10. "
            "Level type, side taken first and VIX add no reliable edge beyond distance." if not passing else
            "Odds = distance x time of day; factors that held out of sample: " + ", ".join(passing) + ".")
    adjust = {}
    for t in tests:
        if not t["passes"]:
            continue
        s = allfit[allfit[t["factor"]] == t["level"]]
        y = s.hit.to_numpy(); z0 = np.log((p0 := predict(live, s)) / (1 - p0)); b = 0.0
        for _ in range(30):                                   # Newton on a single logit shift
            q = 1 / (1 + np.exp(-(z0 + b))); g = (y - q).sum(); h = (q * (1 - q)).sum()
            b += g / h
        adjust[f"{t['factor']}={t['level']}"] = round(float(b), 4)
    print("adjust", adjust)
    model = {"v": 1, "adjust": adjust, "adr_median": round(med, 2), "built": pd.Timestamp.now("UTC").strftime("%Y-%m-%d"), "fit": "2021-10..2026-10 (all checkpoints)",
             "dist_bins": LD.DIST_BINS, "table": live, "note": note, "factors_passing": passing}
    with open(os.path.join(HERE, "model.json"), "w", encoding="utf-8") as f:
        json.dump(model, f, indent=1)
    out["h1_table"] = tab
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, default=float)


if __name__ == "__main__":
    main()
