"""s-opendrive-fwd: red team of the d-native CG-1 pass OD-N template (= d-playbook OPEN_DRIVE_A, $250 risk, 2R) and, as a watch
item, ORB-C native (Crabel stretch ORB). Research only: no rule changed, nothing in engine/ or live files touched, no orders.

    python -X utf8 research/foundry/s-opendrive-fwd/redteam.py            # ~6 min on 4 CPUs -> redteam.json
    python -X utf8 research/foundry/s-opendrive-fwd/redteam.py --quick    # small bootstrap (smoke)

Imports d-native's engine.py / families.py (never a copy). Checks (method of s-ibext-fwd / s-combo-fwd):
 1 re-run parity vs d-native results.json          2 White Reality Check / Hansen SPA over every d-playbook cell + d-native version
 3 top-trade dependence per period                 4 cost stress (+1 / +2 ticks every fill)
 5 year by year                                    6 ES on its own
 7 neighbours (threshold x tolerance x target x entry bar = 81 rules) + 1 bar late
 8 regime map (d-playbook's day tags)              9 the addendum / engine question (d-playbook vs d-native on the same rule)
10 block bootstrap: odds the next 3 months lose
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
DN = os.path.join(ROOT, "research", "discretion", "d-native")
PB = os.path.join(ROOT, "research", "discretion", "d-playbook")
sys.path[:0] = [DN, os.path.join(ROOT, "tools", "quant")]
import engine as E  # noqa: E402
import families as F  # noqa: E402

H = E.H
TICK = E.TICK
WIN = [("2021-25", "2021-10-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"),
       ("Jul1-Oct16", "2026-07-01", "2026-10-16"), ("FRESH", "2026-10-17", "2026-12-17"), ("2026 all", "2026-01-01", "2026-12-22")]
CAL0, CAL1 = "2021-10-18", "2026-12-22"
SEED = 7


# ------------------------------------------------------------------------------------------------ helpers
def pf(x):
    x = np.asarray(x, float)
    g, l_ = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l_), 2) if l_ > 0 else None


def maxdd(x):
    eq = np.cumsum(np.r_[0.0, np.asarray(x, float)])
    return round(float((np.maximum.accumulate(eq) - eq).max()), 0)


def per(tr, col="usd"):
    out = {}
    d = pd.to_datetime(tr["day"])
    for nm, a, z in WIN:
        k = ((d >= pd.Timestamp(a)) & (d <= pd.Timestamp(z))).to_numpy()
        x = tr.loc[k, col].to_numpy(float)
        out[nm] = {"n": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x)}
    return out


def nets(tr, col="usd"):
    return {k: v["net"] for k, v in per(tr, col).items()}


def all_pos(tr, col="usd"):
    n = nets(tr, col)
    return all(n[k] > 0 for k in ("2021-25", "2026H1", "Jul1-Oct16", "2026 all"))


def od_signals(sym, thr=0.10, tol=0.05, nb=3):
    """d-native's od_signals with the tolerance and the decision bar opened up (nb=3 bars = 09:45 is the rule)."""
    c = F.ctx(sym)
    A = c["A"]
    O, Hh, L, C = A["O"], A["H"], A["L"], A["C"]
    out = []
    for D, ix, row in F.iter_days(c):
        adr = row.adr20
        o = O[ix[0]]
        mv = C[ix[nb - 1]] - o
        if abs(mv) < thr * adr:
            continue
        if mv > 0 and L[ix[:nb]].min() >= o - tol * adr:
            out.append((ix[nb - 1], 1, L[ix[:nb]].min()))
        if mv < 0 and Hh[ix[:nb]].max() <= o + tol * adr:
            out.append((ix[nb - 1], -1, Hh[ix[:nb]].max()))
    return out


def od_specs(sym, thr=0.10, tol=0.05, nb=3, k=2.0, late=0):
    C = F.ctx(sym)["A"]["C"]
    out = []
    for i, side, ext in od_signals(sym, thr, tol, nb):
        t = F.tmpl(C, i, side, ext, k)
        if not t:
            continue
        if late:
            j = i + late
            stop = C[i] - side * t["stop_d"]
            tgt = C[i] + side * k * t["stop_d"]
            sd = side * (C[j] - stop)
            td = side * (tgt - C[j])
            if sd < TICK or td <= 0:
                continue
            t = {**t, "i": int(j), "stop_d": float(sd), "tg": [("pts", float(td), None)]}
        out.append(t)
    return out


def od_tr(sym="NQ", **kw):
    return E.simulate(od_specs(sym, **kw), sym)


def orbc_tr(sym="NQ", nb=None):
    return E.simulate(F.orb_c(sym, nb)[0], sym)


def sha(tr):
    b = tr[["entry_t", "exit_t", "side", "qty"]].to_csv(index=False).encode() + \
        tr["usd"].round(2).to_csv(index=False).encode()
    return hashlib.sha256(b).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ 1 parity
def parity(tr, key):
    R = {x["id"]: x for x in json.load(open(os.path.join(DN, "results.json")))}[key]
    want = {p["name"]: round(p["net"]) for p in R["periods"]}
    st = H.stats(tr, "usd", sym="NQ")
    got = {nm: round(float(st.loc[nm, "net$"])) for nm in want}
    fil = pd.read_csv(os.path.join(DN, "trades", key.replace("-template", "_template").replace("-native", "_native") + ".csv.gz"))
    same = len(fil) == len(tr) and np.allclose(fil["usd"].to_numpy(), tr["usd"].to_numpy(), atol=0.01)
    return {"want": want, "got": got, "ok": all(abs(got[k] - want[k]) <= 1 for k in want), "trades_file_identical": bool(same),
            "trades": int(len(tr)), "sha": sha(tr)}


# ------------------------------------------------------------------------------------------------ 2 Reality Check / SPA
def calendar():
    b = H.load_bars("NQ", "5m")
    d = pd.Index(sorted(set(pd.to_datetime(b["day"]))))
    return d[(d >= pd.Timestamp(CAL0)) & (d <= pd.Timestamp(CAL1))]


def daily(day, x, cal):
    return pd.Series(np.asarray(x, float), index=pd.to_datetime(day)).groupby(level=0).sum().reindex(cal, fill_value=0.0).to_numpy()


def universe(cal, eligible_only=True, base_only=False):
    """every d-playbook cell (setup x context x bin, $250 risk) + every d-native version (template and native)."""
    t = pd.read_csv(os.path.join(PB, "trades.csv.gz"))
    t["day"] = pd.to_datetime(t["day"])
    cells = pd.read_csv(os.path.join(PB, "cells.csv"))
    if eligible_only:
        cells = cells[cells.eligible]
    if base_only:
        cells = cells[cells.context == "all"]
    names, M = [], []
    for r in cells.itertuples():
        g = t[(t.setup == r.setup) & (t[r.context].astype(str) == str(r.bin))]
        names.append(f"PB {r.setup} x {r.context}={r.bin}")
        M.append(daily(g["day"], g["usd250"], cal))
    for v in json.load(open(os.path.join(DN, "results.json"))):
        f = os.path.join(DN, "trades", f"{v['version']}_{v['mode']}.csv.gz")
        g = pd.read_csv(f)
        names.append(f"DN {v['id']}")
        M.append(daily(g["day"], g["usd"], cal))
    return names, np.array(M)


def stationary_idx(T, B, mean_block, rng):
    idx = np.empty((B, T), np.int64)
    idx[:, 0] = rng.integers(0, T, B)
    newb = rng.random((B, T)) < 1.0 / mean_block
    rnd = rng.integers(0, T, (B, T))
    for t in range(1, T):
        idx[:, t] = np.where(newb[:, t], rnd[:, t], (idx[:, t - 1] + 1) % T)
    return idx


def reality_check(names, M, target, B=2000, block=10):
    Tn = M.shape[1]
    m = M.mean(1)
    s = M.std(1, ddof=1)
    s[s == 0] = np.inf
    t = np.sqrt(Tn) * m / s
    k = names.index(target)
    rng = np.random.default_rng(SEED)
    thr = -np.sqrt(2 * np.log(np.log(Tn)))
    mc = np.where(t <= thr, m, 0.0)
    cnt_t = cnt_spa = cnt_mean = 0
    cnt_t_best = 0
    nullmax = []
    left = B
    while left > 0:
        b = min(250, left)
        idx = stationary_idx(Tn, b, block, rng)
        for row in idx:
            mb = M[:, row].mean(1)
            st = np.sqrt(Tn) * (mb - m) / s
            mx = st.max()
            nullmax.append(mx)
            cnt_t += mx >= t[k]
            cnt_t_best += mx >= t.max()
            cnt_spa += (np.sqrt(Tn) * (mb - m + mc) / s).max() >= max(t.max(), 0)
            cnt_mean += np.sqrt(Tn) * (mb - m).max() >= np.sqrt(Tn) * m.max()
        left -= b
    nullmax = np.array(nullmax)
    order = np.argsort(-t)
    return {"candidates": len(names), "days": int(Tn), "target": target, "target_t": round(float(t[k]), 3),
            "target_rank_by_t": int(np.where(order == k)[0][0]) + 1,
            "best": names[int(order[0])], "best_t": round(float(t[order[0]]), 3),
            "top10": [[names[i], round(float(t[i]), 2), round(float(M[i].sum()), 0)] for i in order[:10]],
            "naive_p_target": round(float(0.5 * (1 - __import__("math").erf(t[k] / np.sqrt(2)))), 5),
            "rc_p_target_studentised": round((cnt_t + 1) / (B + 1), 4),
            "rc_p_best_studentised": round((cnt_t_best + 1) / (B + 1), 4),
            "spa_c_p": round((cnt_spa + 1) / (B + 1), 4), "rc_p_mean_dollars": round((cnt_mean + 1) / (B + 1), 4),
            "null_max_t_p50_p95": [round(float(np.percentile(nullmax, 50)), 2), round(float(np.percentile(nullmax, 95)), 2)],
            "bootstrap": f"stationary, mean block {block} days, {B} draws, seed {SEED}"}


# ------------------------------------------------------------------------------------------------ 3-6
def drop_top(tr):
    d = pd.to_datetime(tr["day"])
    out = {}
    for nm, a, z in WIN:
        x = np.sort(tr.loc[((d >= pd.Timestamp(a)) & (d <= pd.Timestamp(z))).to_numpy(), "usd"].to_numpy(float))[::-1]
        out[nm] = {"n": int(len(x)), "net": round(float(x.sum()), 0)}
        for k in (1, 3, 5):
            out[nm][f"drop{k}"] = round(float(x[k:].sum()), 0)
    return out


def cost_stress(tr, sym="NQ"):
    tv = {"NQ": 0.50, "ES": 1.25}[sym]     # $ per tick per micro
    out = {}
    for k in (0, 1, 2):
        t2 = tr.copy()
        t2["usd"] = t2["usd"] - k * 2 * tv * t2["qty"]
        o = per(t2)
        out[f"+{k} ticks"] = {nm: [v["net"], v["pf"]] for nm, v in o.items()}
        out[f"+{k} ticks"]["all_periods_positive"] = all_pos(t2)
    return out


def by_year(tr):
    d = pd.to_datetime(tr["day"])
    rows = []
    for y in range(2021, 2027):
        x = tr.loc[(d.dt.year == y).to_numpy(), "usd"].to_numpy(float)
        rows.append({"year": y, "n": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x), "max_dd": maxdd(x),
                     "win_pct": round(100 * float((x > 0).mean()), 1) if len(x) else None})
    return rows


def es_alone(tr_es):
    d = pd.to_datetime(tr_es["day"])
    out = {"n": int(len(tr_es)), "net": round(float(tr_es["usd"].sum()), 0), "pf": pf(tr_es["usd"]), "max_dd": maxdd(tr_es["usd"]),
           "first_day": str(d.min().date()) if len(d) else None}
    for nm, a, z in [("2025 Apr-Dec", "2025-04-01", "2025-12-31")] + WIN[1:]:
        x = tr_es.loc[((d >= pd.Timestamp(a)) & (d <= pd.Timestamp(z))).to_numpy(), "usd"].to_numpy(float)
        out[nm] = {"n": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x)}
    out["cost_+1_tick_net"] = round(float((tr_es["usd"] - 2 * 1.25 * tr_es["qty"]).sum()), 0)
    return out


# ------------------------------------------------------------------------------------------------ 7 neighbours
def nb_job(p):
    thr, tol, nb, k = p
    tr = od_tr("NQ", thr=thr, tol=tol, nb=nb, k=k)
    n = nets(tr)
    return {"thr": thr, "tol": tol, "bars": nb, "target_R": k, "trades": int(len(tr)), **n, "all_pos": all_pos(tr),
            "pf_21_25": per(tr)["2021-25"]["pf"]}


def neighbours():
    grid = [(a, b, c, d) for a in (0.075, 0.10, 0.125) for b in (0.03, 0.05, 0.075) for c in (2, 3, 4) for d in (1.5, 2.0, 2.5)]
    with ProcessPoolExecutor(4) as ex:
        rows = list(ex.map(nb_job, grid))
    df = pd.DataFrame(rows)
    return {"grid": rows, "n": len(rows), "all_periods_positive": int(df.all_pos.sum()),
            "pos_2021_25": int((df["2021-25"] > 0).sum()), "pos_2026H1": int((df["2026H1"] > 0).sum()),
            "pos_JulOct": int((df["Jul1-Oct16"] > 0).sum()), "pos_2026_all": int((df["2026 all"] > 0).sum()),
            "pos_FRESH": int((df["FRESH"] > 0).sum()),
            "median_2021_25": round(float(df["2021-25"].median()), 0), "median_2026_all": round(float(df["2026 all"].median()), 0),
            "by_bars": {int(b): {"all_pos": int(g.all_pos.sum()), "of": int(len(g)), "med_21_25": round(float(g["2021-25"].median()), 0),
                                 "med_2026": round(float(g["2026 all"].median()), 0)} for b, g in df.groupby("bars")},
            "by_target": {float(b): {"all_pos": int(g.all_pos.sum()), "of": int(len(g))} for b, g in df.groupby("target_R")}}


# ------------------------------------------------------------------------------------------------ 8 regime map
def regime(tr):
    t = pd.read_csv(os.path.join(PB, "trades.csv.gz"))
    t = t[t.setup == "OPEN_DRIVE_A"].copy()
    t["day"] = pd.to_datetime(t["day"])
    x = tr.copy()
    x["day"] = pd.to_datetime(x["day"])
    m = x.merge(t[["day", "daytype", "onr", "gap", "gapdir", "vix", "vixchg", "gex", "news", "pdtype", "es"]], on="day", how="left")
    m["side_"] = np.where(m.side == 1, "long", "short")
    m["dow"] = m.day.dt.day_name().str[:3]
    m["per"] = np.where(m.day <= pd.Timestamp("2025-12-31"), "21-25", "2026")
    out = {}
    for c in ["side_", "dow", "gapdir", "gap", "vix", "vixchg", "onr", "daytype", "pdtype", "news", "es"]:
        rows = []
        for v, g in m.groupby(m[c].astype(str)):
            a = g[g.per == "21-25"]["usd"]
            b = g[g.per == "2026"]["usd"]
            rows.append({"bin": v, "n_21_25": int(len(a)), "net_21_25": round(float(a.sum()), 0), "pf_21_25": pf(a),
                         "n_2026": int(len(b)), "net_2026": round(float(b.sum()), 0), "pf_2026": pf(b)})
        out[c.rstrip("_")] = rows
    return out


# ------------------------------------------------------------------------------------------------ 9 addendum / engine
def engine_gap(tr):
    t = pd.read_csv(os.path.join(PB, "trades.csv.gz"))
    a = t[t.setup == "OPEN_DRIVE_A"].copy()
    a["day"] = pd.to_datetime(a["day"])
    x = tr.copy()
    x["day"] = pd.to_datetime(x["day"])
    m = a.drop(columns=["usd"]).merge(x[["day", "usd"]], on="day", how="outer", indicator=True)
    out = {"playbook_trades": int(len(a)), "dnative_trades": int(len(x)), "only_playbook": int((m._merge == "left_only").sum()),
           "only_dnative": int((m._merge == "right_only").sum())}
    for nm, lo, hi in WIN:
        k = (m.day >= pd.Timestamp(lo)) & (m.day <= pd.Timestamp(hi))
        out[nm] = {"playbook": round(float(m.loc[k, "usd250"].sum()), 0), "dnative": round(float(m.loc[k, "usd"].sum()), 0)}
    lo = m[m._merge == "left_only"]
    out["skipped_days"] = [[str(r.day.date()), round(float(r.usd250), 0)] for r in lo.itertuples()]
    out["skipped_net"] = round(float(lo.usd250.sum()), 0)
    out["playbook_first_rule_OPEN_DRIVE"] = int((t.setup == "OPEN_DRIVE").sum())
    return out


# ------------------------------------------------------------------------------------------------ 10 bootstrap
def next_quarter(tr, cal, start=None):
    x = daily(tr["day"], tr["usd"], cal)
    if start:
        x = x[cal >= pd.Timestamp(start)]
    rng = np.random.default_rng(SEED)
    out = {}
    for blk in (5, 10, 20):
        idx = stationary_idx(len(x), 4000, blk, rng)[:, :63]
        s = x[idx].sum(1)
        out[f"block{blk}"] = round(float((s < 0).mean()), 3)
        if blk == 10:
            out["median"] = round(float(np.median(s)), 0)
            out["p5"] = round(float(np.percentile(s, 5)), 0)
            out["odds_below_-2000"] = round(float((s < -2000).mean()), 3)
    return out


def summary(tr):
    d = pd.to_datetime(tr["day"])
    x = tr["usd"].to_numpy(float)
    weeks = (d.max() - d.min()).days / 7
    p = per(tr)
    return {"trades": int(len(x)), "per_week": round(len(x) / weeks, 2), "net": round(float(x.sum()), 0), "pf": pf(x),
            "max_dd": maxdd(x), "win_pct": round(100 * float((x > 0).mean()), 1),
            "usd_month": {nm: round(v["net"] / max(1e-9, (pd.Timestamp(min(z, CAL1)) - pd.Timestamp(max(a, CAL0))).days / 30.44), 0)
                          for (nm, a, z), v in zip(WIN, p.values())},
            "periods": p, "avg_micros": round(float(tr["qty"].mean()), 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    B = 300 if a.quick else 2000
    out = {"lane": "s-opendrive-fwd", "target": "OD-N template (d-playbook OPEN_DRIVE_A, $250 risk, 2R, flat 15:55)",
           "watch": "ORB-C native (Crabel stretch ORB)"}
    od = od_tr("NQ")
    od_ref = E.simulate(F.od_n("NQ")[1], "NQ")
    out["0_own_copy_matches_dnative"] = bool(len(od) == len(od_ref) and np.allclose(od.usd, od_ref.usd))
    oc = orbc_tr("NQ")
    out["1_parity"] = {"OD-N-template": parity(od, "OD-N-template"), "ORB-C-native": parity(oc, "ORB-C-native")}
    print("parity", out["1_parity"]["OD-N-template"]["ok"], out["1_parity"]["ORB-C-native"]["ok"], flush=True)
    out["summary"] = {"OD": summary(od), "ORBC": summary(oc)}
    cal = calendar()
    names, M = universe(cal, True)
    out["2_reality_check"] = {"eligible_cells_plus_dnative": reality_check(names, M, "DN OD-N-template", B),
                              "orbc_same_set": reality_check(names, M, "DN ORB-C-native", B)}
    names2, M2 = universe(cal, False)
    out["2_reality_check"]["all_300_cells_plus_dnative"] = reality_check(names2, M2, "DN OD-N-template", B)
    names3, M3 = universe(cal, False, True)
    out["2_reality_check"]["base_rules_only_10_playbook_plus_36_dnative"] = reality_check(names3, M3, "DN OD-N-template", B)
    out["2_reality_check"]["base_rules_only_orbc"] = reality_check(names3, M3, "DN ORB-C-native", B)
    k = [i for i, nm in enumerate(names3) if nm.startswith("DN ")]
    out["2_reality_check"]["dnative_36_only"] = reality_check([names3[i] for i in k], M3[k], "DN OD-N-template", B)
    print("rc", out["2_reality_check"]["eligible_cells_plus_dnative"]["rc_p_target_studentised"], flush=True)
    out["3_drop_top"] = {"OD": drop_top(od), "ORBC": drop_top(oc)}
    out["4_cost"] = {"OD": cost_stress(od), "ORBC": cost_stress(oc)}
    out["5_years"] = {"OD": by_year(od), "ORBC": by_year(oc)}
    out["6_es"] = {"OD": es_alone(od_tr("ES")), "ORBC": es_alone(orbc_tr("ES"))}
    out["7_neighbours"] = neighbours()
    out["7_late"] = {"OD 1 bar late (same stop/target prices)": nets(od_tr("NQ", late=1)),
                     "ORBC neighbours (stretch x0.75 / x1.25)": [nets(orbc_tr("NQ", "down")), nets(orbc_tr("NQ", "up"))]}
    print("nb", out["7_neighbours"]["all_periods_positive"], flush=True)
    out["8_regime"] = regime(od)
    out["9_engine"] = engine_gap(od)
    out["10_next_quarter"] = {"OD all": next_quarter(od, cal), "OD 2026": next_quarter(od, cal, "2026-01-01"),
                              "ORBC all": next_quarter(oc, cal), "ORBC 2026": next_quarter(oc, cal, "2026-01-01")}
    od.to_csv(os.path.join(HERE, "trades_od.csv.gz"), index=False)
    json.dump(out, open(os.path.join(HERE, "redteam.json"), "w"), indent=1, default=str)
    print(json.dumps({k: out[k] for k in ("1_parity", "summary")}, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
