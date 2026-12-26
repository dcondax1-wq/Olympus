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
    for f in ("one", "phase"):
        p = os.path.join(Q.CACHE, f + ".pkl")
        if os.path.exists(p):
            out[f] = globals()["add_" + f](pickle.load(open(p, "rb")))
    json.dump(out, open(os.path.join(Q.HERE, "results.json"), "w"), indent=1, default=float)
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


def show(o):
    print("reality check", o["reality_check"], "| variants", o["variants_scored"], "| BETTER:", o["better"] or "none")
    for s in Q.STRATS:
        print(f"\n{s}   random charts {o['random_charts'][s]}")
        for r in (x for x in o["table"] if x["strategy"] == s):
            print(f"  {r['chart']:7}" + " | ".join(f"{r['nq'][p]['n']:4} {r['nq'][p]['net']:7} {r['nq'][p]['pf'] or 0:5}" for p in P) + f" | all {r['net']:7} | ES {r['es_net']:6} | alone p {r.get('p_alone', '')} rand {r.get('beats_random_pct', '')} | "
                  + ("".join("Y" if v else "-" for v in r["pass"].values()) if "pass" in r else ""))
    for s, v in o.get("phase", {}).items():
        print(s, v)
