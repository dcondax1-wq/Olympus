"""Draw-odds filters on LIT and ATLAS trades (2026-12-03, research only, never applied live).

Rules written BEFORE looking at results (3 variants x 2 bots = 6 tests, Holm over 6):
  F1 skip a trade when the nearest untaken pool AGAINST it is likelier to be taken by 16:00 ET than the nearest pool WITH it
     (odds = the study's distance x time-of-day table fit on 2026 Jan-Jun ONLY; levels as tools/liquidity_draws.py).
  F2 skip a long when an untaken prior-week high sits between the entry and the target (the one factor that held: weekly highs
     are taken less often than their distance says).
  F3 F2 both ways: also skip a short when an untaken prior-week low sits between entry and target.
Trades: research/anatomy/trades_lit.json / trades_atlas.json (live rules, costs in, built 2026-11-19, through 2026-10-14).
Entry price proxy = close of the last finished 5m bar before the entry (the trade lists carry no entry price).
Pick on 2026 Jan-Jun (net $/month and PF both better than no filter, permutation p over random skips of the same count);
check on Jul-Oct 2026 and 2021-25 (both must also be better). 2021-25 = reference per the owner's order for LIT.

  python -X utf8 research/liquidity-draws-2026-12-03/filters.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import liquidity_draws as LD  # noqa: E402

SPANS = {"H1": ("2026-01-01", "2026-06-30"), "JulOct": ("2026-07-01", "2026-10-14"), "2021-25": ("2021-10-18", "2025-12-31")}


def load_trades(bot):
    d = json.load(open(os.path.join(ROOT, "research", "anatomy", f"trades_{bot}.json"), encoding="utf-8"))
    return pd.DataFrame(d["rows"], columns=d["cols"])


def features(tr, days, idx, tab):
    out = []
    for _, r in tr.iterrows():
        et = pd.Timestamp(int(r.entry_t), unit="s", tz="UTC").tz_convert(LD.NY)
        td = (et + pd.Timedelta(hours=6)).strftime("%Y-%m-%d")
        e = ((et.hour * 60 + et.minute) - 1080) % 1440
        e5 = e // 5 * 5
        i = idx.get(td)
        f = {"F1": False, "F2": False, "F3": False, "ok": False}
        if i is not None:
            ctx = LD.day_context(days, i)
            r2 = LD.levels_at(days, i, ctx, e5) if ctx else None
            cp = LD.latest_checkpoint(e5)
            if r2 and cp:
                lvls, px, _ = r2
                d = int(r.dir)
                tgt_pts = r.s_tgt_pts if "s_tgt_pts" in r and pd.notna(r.get("s_tgt_pts")) else (r.s_rr * r.risk_pts)
                tgt = px + d * float(tgt_pts)
                un = [x for x in lvls if x["taken_i"] is None]
                withs = [x for x in un if (x["side"] == "above") == (d > 0)]
                agst = [x for x in un if (x["side"] == "above") != (d > 0)]

                def p(xs):
                    if not xs:
                        return 0.0
                    x = min(xs, key=lambda z: z["dist"])
                    return tab[cp][LD.dist_bin(x["dist_adr"])]["p"]
                f["F1"] = p(agst) > p(withs)
                f["F2"] = d > 0 and any(x["k"] == "pwh" and px < x["px"] < tgt for x in un)
                f["F3"] = f["F2"] or (d < 0 and any(x["k"] == "pwl" and tgt < x["px"] < px for x in un))
                f["ok"] = True
        out.append(f)
    return pd.DataFrame(out, index=tr.index)


def stats(t, weeks, months):
    u = t.usd.to_numpy(float)
    if len(u) == 0:
        return {"n": 0}
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.maximum(eq, 0))).min())
    gw, gl = u[u > 0].sum(), -u[u < 0].sum()
    return {"n": len(u), "per_wk": round(len(u) / weeks, 2), "pf": round(gw / gl, 2) if gl else None,
            "net": round(float(u.sum())), "per_mo": round(float(u.sum()) / months), "maxdd": round(dd)}


def perm_p(t, skip, n=2000, seed=7):
    rng = np.random.default_rng(seed)
    u = t.usd.to_numpy(float); k = int(skip.sum()); real = u[~skip.to_numpy()].sum()
    if k == 0:
        return 1.0
    hits = 0
    for _ in range(n):
        m = np.ones(len(u), bool); m[rng.choice(len(u), k, replace=False)] = False
        hits += u[m].sum() >= real
    return (hits + 1) / (n + 1)


def main():
    df = LD.load_bars()
    days = LD.split_days(df)
    idx = {td: i for i, (td, _) in enumerate(days)}
    res = json.load(open(os.path.join(HERE, "results.json"), encoding="utf-8"))
    tab = res["h1_table"]
    report = {}
    for bot in ("lit", "atlas"):
        tr = load_trades(bot)
        F = features(tr, days, idx, tab)
        tr = pd.concat([tr, F], axis=1)
        report[bot] = {}
        for span, (a, b) in SPANS.items():
            s = tr[(tr.day >= a) & (tr.day <= b)]
            weeks = (pd.Timestamp(b) - pd.Timestamp(a)).days / 7
            months = weeks / 4.345
            row = {"base": stats(s, weeks, months), "covered": round(float(s.ok.mean()), 3)}
            for fv in ("F1", "F2", "F3"):
                kept = s[~s[fv]]
                row[fv] = stats(kept, weeks, months)
                row[fv]["skipped"] = int(s[fv].sum())
                row[fv]["skipped_net"] = round(float(s[s[fv]].usd.sum()))
                row[fv]["perm_p"] = round(perm_p(s, s[fv]), 4)
            report[bot][span] = row
    ps = [report[b]["H1"][f]["perm_p"] for b in ("lit", "atlas") for f in ("F1", "F2", "F3")]
    order = np.argsort(ps); m = len(ps); adj = [0.0] * m; run = 0.0
    for rnk, j in enumerate(order):
        run = max(run, min(1.0, (m - rnk) * ps[j])); adj[j] = run
    k = 0
    for b in ("lit", "atlas"):
        for f in ("F1", "F2", "F3"):
            better = {sp: (report[b][sp][f].get("per_mo", -1e9) > report[b][sp]["base"]["per_mo"]
                           and (report[b][sp][f].get("pf") or 0) >= (report[b][sp]["base"]["pf"] or 0)) for sp in SPANS}
            report[b][f + "_verdict"] = {"holm_h1": round(adj[k], 4), "better": better,
                                         "pass": bool(adj[k] < 0.05 and all(better.values()))}
            k += 1
    with open(os.path.join(HERE, "filters.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    for b in report:
        for sp in SPANS:
            r = report[b][sp]
            print(b, sp, "base", r["base"], "cov", r["covered"])
            for f in ("F1", "F2", "F3"):
                print("    ", f, r[f])
        for f in ("F1", "F2", "F3"):
            print("  verdict", b, f, report[b][f + "_verdict"])


if __name__ == "__main__":
    main()
