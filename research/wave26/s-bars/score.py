"""s-bars: tables, PREREG pass marks 1-5, White reality check. Reads the caches run.py wrote, writes results.json. Research only."""
from __future__ import annotations

import json
import os
import pickle

import numpy as np
import pandas as pd

import rules as R
import run as Q
H = R.H
P = [p[0] for p in H.PERIODS]
END = pd.Timestamp(H.END)
DRAWS, BLOCK = 2000, 5


def periods(tr, col="usd"):
    out = {}
    for nm, a, z in H.PERIODS:
        x = tr.loc[(tr.day >= max(a, R.START)) & (tr.day <= z), col].to_numpy(float) if len(tr) else np.zeros(0)
        months = (pd.Timestamp(z) - pd.Timestamp(max(a, R.START))).days / 30.44
        g, l = x[x > 0].sum(), -x[x < 0].sum()
        out[nm] = {"n": len(x), "net": round(x.sum()), "month": round(x.sum() / months), "pf": round(g / l, 2) if l > 0 else None,
                   "win": round(100 * (x > 0).mean()) if len(x) else None, "dd": round(H._dd(x))}
    return out


def day(tr, days):
    s = tr.groupby("day").usd.sum() if len(tr) else pd.Series(dtype=float)
    return s.reindex(days, fill_value=0.0).to_numpy()


def boot_index(T, rng):
    """stationary bootstrap (Politis-Romano), mean block BLOCK days."""
    new = rng.random(T) < 1 / BLOCK
    new[0] = True
    at = np.flatnonzero(new)
    ln = np.diff(np.r_[at, T])
    st = rng.integers(0, T, len(at))
    return (np.repeat(st, ln) + np.arange(T) - np.repeat(at, ln)) % T


def reality(D):
    """D: days x cells of $ difference to the control. White's test (raw means) and the scale-free version (t values)."""
    T = len(D)
    mu, sd = D.mean(0), D.std(0) + 1e-12
    rng = np.random.default_rng(26)
    V = np.empty((DRAWS, D.shape[1]))
    for b in range(DRAWS):
        V[b] = D[boot_index(T, rng)].mean(0) - mu
    p_raw = float((1 + (V.max(1) >= mu.max()).sum()) / (DRAWS + 1))
    t, tv = mu / sd, V / sd
    p_t = float((1 + (tv.max(1) >= t.max()).sum()) / (DRAWS + 1))
    single = (1 + (V >= mu).sum(0)) / (DRAWS + 1)
    return {"p_white": round(p_raw, 4), "best_raw": int(mu.argmax()), "p_scaled": round(p_t, 4), "best_scaled": int(t.argmax())}, single


def main():
    N, E = (pickle.load(open(os.path.join(Q.CACHE, f"charts_{s}.pkl"), "rb")) for s in ("NQ", "ES"))
    chop = pickle.load(open(os.path.join(Q.CACHE, "chop.pkl"), "rb"))
    days = pd.Index(sorted(H.load_bars("NQ", "5m")["day"].unique()))
    days = days[(days >= pd.Timestamp(R.START)) & (days <= END)]
    cells, D, res = [], [], {}
    for s in Q.STRATS:
        for nm in [c for q, c in N["T"] if q == s]:
            tr, es = N["T"][(s, nm)], E["T"][(s, nm)]
            res[(s, nm)] = {"nq": periods(tr), "es": periods(es), "nq_micro": periods(tr, "usd1"), "net": round(day(tr, days).sum()),
                            "es_net": round(float(es.loc[es.day <= END, "usd"].sum())) if len(es) else 0}
            if nm != "C5":
                cells.append((s, nm)); D.append(day(tr, days) - day(N["T"][(s, "C5")], days))
    D = np.array(D).T
    rc, single = reality(D)
    for k in ("best_raw", "best_scaled"):
        rc[k] = " on ".join(cells[rc[k]])
    rand = {s: np.array([c[s][(c[s].index >= R.START) & (c[s].index <= END)].sum() for c in chop.values()]) for s in Q.STRATS}
    rand25 = {s: np.array([c[s][(c[s].index >= R.START) & (c[s].index <= "2025-12-31")].sum() for c in chop.values()]) for s in Q.STRATS}
    out = {"variants_scored": len(cells), "reality_check": rc, "bars_a_day": {**N["bars"]}, "bars_a_day_turtle": N["bars_slow"], "sizes": N["f"], "sizes_turtle": N["f_slow"],
           "random_charts": {s: {"n": len(chop), "mean": round(rand[s].mean()), "p5": round(np.percentile(rand[s], 5)), "p95": round(np.percentile(rand[s], 95)),
                                 "control_beats_pct": round(100 * float((res[(s, "C5")]["net"] > rand[s]).mean())),
                                 "2021_25_mean": round(rand25[s].mean()), "2021_25_positive_pct": round(100 * float((rand25[s] > 0).mean())),
                                 "2021_25_control_beats_pct": round(100 * float((res[(s, "C5")]["nq"][P[0]]["net"] > rand25[s]).mean()))} for s in Q.STRATS}, "table": []}
    better = []
    for (s, nm), r in res.items():
        c = res[(s, "C5")]
        row = {"strategy": s, "chart": nm, **r}
        if nm != "C5":
            i = cells.index((s, nm))
            row["p_alone"] = round(float(single[i]), 4)
            row["beats_random_pct"] = round(100 * float((r["net"] > rand[s]).mean()))
        if nm in Q.MAIN and not (s == "TURTLE" and nm == "C10"):
            m1 = all(r["nq"][p]["net"] > max(0, c["nq"][p]["net"]) and (r["nq"][p]["pf"] or 99) > (c["nq"][p]["pf"] or 99) for p in P[:3])
            nb = [res[(s, q)]["nq"][P[0]]["net"] > c["nq"][P[0]]["net"] for q in Q.NEIGH.get(nm, []) if (s, q) in res]
            row["pass"] = {"1 every period": m1, "2 neighbours": bool(nb) and all(nb), "3 random charts": row["beats_random_pct"] >= 95,
                           "4 reality check": rc["p_white"] < 0.05, "5 ES": r["es_net"] > c["es_net"]}
            row["better"] = all(v for k, v in row["pass"].items() if not (k[0] == "2" and nm in ("C10", "C15")))
            if row["better"]:
                better.append(f"{s} on {nm}")
        out["table"].append(row)
    out["better"] = better
    for f in ("one", "phase", "starts"):
        p = os.path.join(Q.CACHE, f + ".pkl")
        if os.path.exists(p):
            out[f] = globals()["add_" + f](pickle.load(open(p, "rb")))
    for sym, X in (("NQ", N), ("ES", E)):
        if any(f.startswith(f"shake_{sym}") for f in os.listdir(Q.CACHE)):
            sh, r = add_shake(sym, X)
            if sym == "NQ":
                out["shake"] = sh
            out["robust_filter_" + sym] = robust_filter(sym, X, r)
    out["accounts"] = add_accounts(N, days)
    out["unseen_weeks"] = add_unseen()
    out["steady_rules"] = add_steady(N, days)
    out["real_fills"] = add_real_fills(N)
    json.dump(out, open(os.path.join(Q.HERE, "results.json"), "w"), separators=(",", ":"), default=float)
    show(out)


def add_one(o):
    return {"bars_a_day": o["bars"], "share_clean_1m": round(o["share_1m"], 3),
            "table": {s: {nm: {"n": len(o["T"][(s, nm)]), "net": round(o["T"][(s, nm)].usd.sum())} for nm in o["bars"]} for s in Q.STRATS[:4]}}


def add_phase(r):
    n = sum(k[0] == "rand" for k in r)
    out = {}
    for s in Q.STRATS[:4]:
        half = lambda t: {"n": len(t), "net": round(t.usd.sum()), "H1": round(t.usd[t.day < "2026-07-01"].sum()), "H2": round(t.usd[t.day >= "2026-07-01"].sum())}
        x = np.array([r[("rand", k)][s].usd.sum() for k in range(n)])
        c = r[("shift", 0)][s]
        q = {f":0{k}": half(r[("shift", k)][s]) for k in range(5)}
        ov = []
        for k in range(1, 5):
            t = r[("shift", k)][s]
            hit = np.array([bool(((t.day == a.day) & (t.side == a.side) & ((t.entry_t - a.entry_t).abs() <= 900)).any()) for a in c.itertuples()])
            ov.append((hit.mean(), c.usd[hit].sum(), c.usd[~hit].sum(), c.r[hit].mean(), c.r[~hit].mean()))
        ov = np.array(ov)
        out[s] = {"starts": q, "shifted_mean": round(np.mean([q[f":0{k}"]["net"] for k in range(1, 5)])),
                  "random": {"n": n, "mean": round(x.mean()), "p5": round(np.percentile(x, 5)), "p95": round(np.percentile(x, 95)), "max": round(x.max())},
                  "clock_trades_also_taken_pct": round(100 * ov[:, 0].mean()), "shared_net": round(ov[:, 1].mean()), "only_clock_net": round(ov[:, 2].mean()),
                  "shared_avg_r": round(ov[:, 3].mean(), 2), "only_clock_avg_r": round(ov[:, 4].mean(), 2)}
    return out


SPANS = [("2021-25", R.START, "2025-12-31"), ("2026", "2026-01-01", H.END)]
F3 = [("2021-25", R.START, "2025-12-31"), ("2026 H1", "2026-01-01", "2026-06-30"), ("2026 Jul-Oct", "2026-07-01", "2026-10-16"), ("fresh Oct17-Dec17", "2026-10-17", H.END)]


def cut(t, a, z):
    return t[(t.day >= a) & (t.day <= z)]


def add_shake(sym, N):
    import glob
    r = {}
    for f in glob.glob(os.path.join(Q.CACHE, f"shake_{sym}_*.pkl")):
        r.update(pickle.load(open(f, "rb")))
    kinds = sorted({k[0] for k in r})
    out = {}
    for s in Q.STRATS[:-1]:
        out[s] = {}
        for nm, a, z in SPANS:
            base = cut(N["T"][(s, "C5")], a, z).usd.sum()
            q = {"real": round(base)}
            for kd in kinds:
                x = np.array([cut(v[s], a, z).usd.sum() if len(v[s]) else 0.0 for k, v in r.items() if k[0] == kd])
                q[f"{kd[0]} {kd[1]}"] = {"median": round(np.median(x)), "p5": round(np.percentile(x, 5)), "p95": round(np.percentile(x, 95)),
                                         "positive_pct": round(100 * (x > 0).mean()), "real_beats_pct": round(100 * (base > x).mean())}
            out[s][nm] = q
    return out, r


def agree(tr, shakes, s):
    """share of the shaken charts that take the same trade: same rule, day, side, entry within 15 minutes."""
    hit = np.zeros(len(tr))
    for v in shakes:
        t = v[s]
        by = {}
        for d, sd, e in zip(t.day, t.side, t.entry_t):
            by.setdefault((d, sd), []).append(e)
        hit += [any(abs(e - q) <= 900 for q in by.get((d, sd), ())) for d, sd, e in zip(tr.day, tr.side, tr.entry_t)]
    return hit / len(shakes)


def robust_filter(sym, N, r):
    ch = [v for k, v in r.items() if k[0] == ("merge", 0.10)]
    rng = np.random.default_rng(5)
    parts, out = [], {}
    for s in ("SR", "MD", "EMA"):
        t = N["T"][(s, "C5")]
        parts.append(t.assign(share=agree(t, ch, s)))
    rows = pd.concat(parts).sort_values(["entry_t", "m"])
    keep = pd.DataFrame(R.book(rows[rows.share >= 0.5].to_dict("records")))
    allb = pd.DataFrame(R.book(rows.to_dict("records")))
    for s, base, kept in [(p.m.iloc[0], p, p[p.share >= 0.5]) for p in parts] + [("BOOK", allb, keep)]:
        q = {}
        for nm, a, z in F3:
            b, k = cut(base, a, z), cut(kept, a, z)
            g = lambda x: round(x.usd[x.usd > 0].sum() / -x.usd[x.usd < 0].sum(), 2) if (x.usd < 0).any() else None
            q[nm] = {"n": len(b), "net": round(b.usd.sum()), "pf": g(b), "avg_r": round(b.r.mean(), 3), "kept": len(k), "kept_net": round(k.usd.sum()), "kept_pf": g(k),
                     "kept_avg_r": round(k.r.mean(), 3) if len(k) else None, "dd": round(H._dd(b.usd.to_numpy())), "kept_dd": round(H._dd(k.usd.to_numpy()))}
        x = base[base.day <= H.END].r.to_numpy()
        n = int((kept.day <= H.END).sum())
        act = kept.r[kept.day <= H.END].mean()
        null = np.array([rng.choice(x, n, replace=False).mean() for _ in range(5000)])
        q["p_random_drop"] = round(float((1 + (null >= act).sum()) / 5001), 4)
        out[s] = q
    # does agreement rank trades? thirds of the share, all three rules together
    rows = rows[rows.day <= H.END]
    b = pd.cut(rows.share, [-0.01, 0.25, 0.5, 0.75, 1.0], labels=["0-25%", "25-50%", "50-75%", "75-100%"])
    out["by_agreement"] = {str(k): {"n": len(g), "avg_r": round(g.r.mean(), 3), "avg_r_2021_25": round(g.r[g.day < "2026"].mean(), 3), "avg_r_2026": round(g.r[g.day >= "2026"].mean(), 3)}
                           for k, g in rows.groupby(b, observed=True)}
    out["trades_2021_25_share"] = round(float(rows.share.mean()), 3)
    return out


def add_steady(N, days):
    """after the fact (no pick): the untuned rules on the 5m clock at 1 tick and at ATLAS's assumed fills (12 ticks in, 10 out on EVERY exit), 25K odds."""
    out = {}
    for s in ("IBX", "ACDA", "ACDC", "AMD"):
        t = N["T"][(s, "C5")]
        hard = t.assign(usd=t.usd - (11 + 9) * 0.25 * 2.0 * t.qty)
        out[s] = {"1 tick": periods(t), "12 in 10 out": periods(hard),
                  "25K eval": {k: account(t, 1500, a, z, days) for k, a, z in SPANS}, "25K eval, hard fills": {k: account(hard, 1500, a, z, days) for k, a, z in SPANS},
                  "net_every_chart": {c: round(cut(N["T"][(s, c)], R.START, H.END).usd.sum()) for q, c in N["T"] if q == s}}
    return out


def add_real_fills(N):
    """addendum E3 for the main charts: the repo's cost file for ATLAS (12 ticks in, 10 out) instead of 1 and 1. The saved trades do not say how they closed, so two bounds:
    'kind' = no exit slip on any winner (all taken as limit targets), 'harsh' = 10 ticks on every exit. Plus the extra ticks a trade (in + out) that eat the whole profit."""
    out = {}
    for s, cs in [("BOOK", ["C5"] + Q.MAIN)] + [(q, ["C5"]) for q in ("IBX", "ACDA", "ACDC", "AMD")]:
        for c in cs:
            t = N["T"][(s, c)]
            f = lambda x, won: round((x.usd - (11 + np.where(won, 0, 9)) * 0.5 * x.qty).sum())
            out[f"{s} {c}"] = {nm: {"n": len(x), "net": round(x.usd.sum()), "kind": f(x, x.pts > 0), "harsh": f(x, False),
                                    "breakeven_extra_ticks": round(x.usd.sum() / (0.5 * x.qty.sum()), 1)} for nm, x in ((nm, cut(t, a, z)) for nm, a, z in SPANS)}
    return out


def add_unseen():
    """addendum D: the :00 clock against shifted and random clocks, before and after the last day ATLAS was chosen on."""
    r = pickle.load(open(os.path.join(Q.CACHE, "phase.pkl"), "rb"))
    out = {}
    for s in Q.STRATS[:4]:
        out[s] = {}
        for nm, a, z in (("seen Jan 1-Oct 16", "2026-01-01", "2026-10-16"), ("unseen Oct 17-Dec 17", "2026-10-17", H.END)):
            m = (pd.Timestamp(z) - pd.Timestamp(a)).days / 30.44
            v = {k: cut(t[s], a, z).usd.sum() / m for k, t in r.items()}
            x = np.array([q for k, q in v.items() if k[0] == "rand"])
            sh = [v[("shift", k)] for k in range(1, 5)]
            out[s][nm] = {"clock_month": round(v[("shift", 0)]), "shifted_month_mean": round(np.mean(sh)), "shifted_each": [round(q) for q in sh], "random_month_mean": round(x.mean()),
                          "clock_beats_random_pct": round(100 * float((v[("shift", 0)] > x).mean())), "clock_trades": len(cut(r[("shift", 0)][s], a, z))}
    return out


def add_starts(r):
    a, b = r["one"], r["five"]
    out = {"2026, 5-minute candles by start minute": {s: {f":0{k}": {"n": len(a[k][s]), "net": round(a[k][s].usd.sum())} for k in range(5)} for s in a[0]}}
    out["slower candles by start minute"] = {s: {f"{m} min from :{k:02d}": {nm: round(cut(b[(m, k)][s], x, z).usd.sum()) for nm, x, z in SPANS} for m, k in sorted(b)} for s in Q.STRATS[:-1]}
    return out


def low_water(tr):
    """worst open $ of each trade (5m bars), so an account test sees dips, not only closed results."""
    T, _, Hh, L, *_ = H.arrays("NQ")
    i, j = np.searchsorted(T, tr.entry_t), np.searchsorted(T, tr.exit_t)
    out = []
    for a, b, sd, q, st, rk, u in zip(i, j, tr.side, tr.qty, tr.stop, tr.risk_pts, tr.usd):
        e = st + sd * rk
        w = (L[a:max(b, a + 1)].min() - e) if sd > 0 else (e - Hh[a:max(b, a + 1)].max())
        out.append(min(q * (max(w, -rk - 0.25) * 2.0 - R.COMM), u, 0.0))
    return np.array(out)


def account(tr, goal, a, z, days, horizon=60, mll=1000.0):
    """chance to be up `goal` $ before the end-of-day trailing floor (stops at +$100), started on every session of the span."""
    dd = days[(days >= pd.Timestamp(a)) & (days <= pd.Timestamp(z))]
    t = cut(tr, a, z)
    low = low_water(t)
    by = {}
    for d, u, w in zip(t.day, t.usd, low):
        by.setdefault(d, []).append((u, w))
    seq = [by.get(d, ()) for d in dd]
    n = win = lose = 0
    took = []
    for k in range(max(0, len(seq) - horizon + 1)):
        eq = peak = 0.0
        n += 1
        done = False
        for q in range(horizon):
            floor = min(peak - mll, 100.0)
            for u, w in seq[k + q]:
                if eq + w <= floor:
                    lose += 1; done = True; break
                eq += u
                if eq >= goal:
                    win += 1; took.append(q + 1); done = True; break
            if done:
                break
            peak = max(peak, eq)
    return {"starts": n, "yes_pct": round(100 * win / n, 1) if n else None, "blown_pct": round(100 * lose / n, 1) if n else None, "median_days": float(np.median(took)) if took else None}


def add_accounts(N, days):
    ph = pickle.load(open(os.path.join(Q.CACHE, "phase.pkl"), "rb"))
    out = {}
    T = {f"chart {c}": N["T"][("BOOK", c)] for c in ["C5"] + Q.MAIN}
    for nm, t in T.items():
        out[nm] = {sp: {"eval 25K": account(t, 1500, a, z, days), "first payout 25K": account(t, 1350, a, z, days)} for sp, a, z in SPANS}
    for k in range(5):
        t = ph[("shift", k)]["BOOK"]
        out[f"1m start :0{k}"] = {"2026": {"eval 25K": account(t, 1500, "2026-01-01", H.END, days), "first payout 25K": account(t, 1350, "2026-01-01", H.END, days)}}
    return out


def show(o):
    print("reality check", o["reality_check"], "| variants", o["variants_scored"], "| BETTER:", o["better"] or "none")
    for s in Q.STRATS:
        print(f"\n{s}   random charts {o['random_charts'][s]}")
        for r in (x for x in o["table"] if x["strategy"] == s):
            print(f"  {r['chart']:7}" + " | ".join(f"{r['nq'][p]['n']:4} {r['nq'][p]['net']:7} {r['nq'][p]['pf'] or 0:5}" for p in P) + f" | all {r['net']:7} | ES {r['es_net']:6} | alone p {r.get('p_alone', '')} rand {r.get('beats_random_pct', '')} | "
                  + ("".join("Y" if v else "-" for v in r["pass"].values()) if "pass" in r else ""))
    for s, v in o.get("phase", {}).items():
        print(s, v)
