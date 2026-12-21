"""Step 2: information coefficient of each signal (known at D-1 close) vs next-day NQ direction and excess range.
-> signals.json, signals.md. Paper research only."""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

from common import HERE, PERIODS, SIGNALS, daily

TARGETS = {"ret": "next-day direction", "xrng": "next-day excess range"}
N_SHIFT = 1000


def spear(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 10:
        return np.nan, int(m.sum())
    return float(pd.Series(x[m]).rank().corr(pd.Series(y[m]).rank())), int(m.sum())


def placebo_p(x, y, rng):
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    n = len(x)
    if n < 60:
        return np.nan
    rx = pd.Series(x).rank().to_numpy()
    ry = pd.Series(y).rank().to_numpy()
    act = abs(np.corrcoef(rx, ry)[0, 1])
    k = rng.integers(20, n - 20, N_SHIFT)
    null = np.array([abs(np.corrcoef(rx, np.roll(ry, s))[0, 1]) for s in k])
    return float((1 + (null >= act).sum()) / (N_SHIFT + 1))


def holm(ps):
    ps = np.asarray(ps, float)
    ok = np.isfinite(ps)
    out = np.full_like(ps, np.nan)
    idx = np.flatnonzero(ok)
    order = idx[np.argsort(ps[idx])]
    m = len(order)
    run = 0.0
    for i, j in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[j]))
        out[j] = run
    return out


def main():
    d = daily()
    rng = np.random.default_rng(1221)
    rows = []
    years = [2023, 2024, 2025, 2026]
    for tgt in TARGETS:
        for s in SIGNALS:
            x, y = d[s].to_numpy(float), d[tgt].to_numpy(float)
            ic, n = spear(x, y)
            r = {"signal": s, "target": tgt, "ic": round(ic, 4) if np.isfinite(ic) else None, "n": n,
                 "p": placebo_p(x, y, rng)}
            for name, a, z in PERIODS:
                m = ((d.index >= a) & (d.index <= z))
                pic, pn = spear(x[m], y[m])
                r[f"ic_{name}"] = round(pic, 4) if np.isfinite(pic) else None
                r[f"n_{name}"] = pn
            # walk-forward: sign from all earlier data, scored on the year
            oos, wf = [], {}
            for yv in years:
                tr = d.index.year < yv
                te = d.index.year == yv
                s_ic, s_n = spear(x[tr], y[tr])
                t_ic, t_n = spear(x[te], y[te])
                if s_n >= 120 and t_n >= 30 and np.isfinite(s_ic) and np.isfinite(t_ic):
                    v = np.sign(s_ic) * t_ic
                    wf[str(yv)] = round(float(v), 4)
                    oos.append((v, t_n))
            r["wf"] = wf
            r["wf_oos"] = round(float(sum(v * n for v, n in oos) / sum(n for _, n in oos)), 4) if oos else None
            rows.append(r)
    hp = holm([r["p"] for r in rows])
    for r, h in zip(rows, hp):
        r["holm"] = None if not np.isfinite(h) else round(float(h), 4)
        r["p"] = None if r["p"] is None or not np.isfinite(r["p"]) else round(r["p"], 4)
        signs = [np.sign(r[f"ic_{n}"]) for n, _, _ in PERIODS if r[f"n_{n}"] >= 30 and r[f"ic_{n}"] is not None]
        same = sum(1 for v in signs if r["ic"] is not None and v == np.sign(r["ic"]))
        r["same_sign"] = f"{same}/{len(signs)}"
        if r["holm"] is not None and r["holm"] < 0.05 and (r["wf_oos"] or 0) > 0 and same >= min(3, len(signs)) and len(signs) >= 2:
            r["rank"] = "PREDICTS"
        elif r["p"] is not None and r["p"] < 0.05:
            r["rank"] = "weak"
        elif r["p"] is None:
            r["rank"] = "too little data"
        else:
            r["rank"] = "nothing"
    json.dump(rows, open(os.path.join(HERE, "signals.json"), "w"), indent=1)
    pn = [n for n, _, _ in PERIODS]
    md = []
    for tgt, label in TARGETS.items():
        md.append(f"\n### {label} ({tgt})\n")
        md.append("| signal | n | IC | placebo p | Holm | IC P1 / P2 / P3 / fresh | walk-forward OOS IC (years) | verdict |")
        md.append("|---|---|---|---|---|---|---|---|")
        sub = sorted([r for r in rows if r["target"] == tgt], key=lambda r: (r["p"] if r["p"] is not None else 9))
        for r in sub:
            ics = " / ".join("-" if r[f"ic_{n}"] is None or r[f"n_{n}"] < 30 else f"{r[f'ic_{n}']:+.2f}" for n in pn)
            wf = ", ".join(f"{k[2:]}:{v:+.2f}" for k, v in r["wf"].items())
            md.append(f"| {r['signal']} | {r['n']} | {r['ic']:+.3f} | {r['p']} | {r['holm']} | {ics} | "
                      f"{'' if r['wf_oos'] is None else f'{r['wf_oos']:+.3f}'} ({wf}) | {r['rank']} |")
    open(os.path.join(HERE, "signals.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
