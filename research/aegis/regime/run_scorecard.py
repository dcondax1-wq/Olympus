"""AEGIS lane `regime`, round 3: robustness scorecard (PREREG3.md, committed before this ran). DESCRIPTIVE, PAPER ONLY.

    python -X utf8 research/aegis/regime/run_scorecard.py --athena <market_state.parquet>

Writes research/aegis/regime/scorecard.json. LIT = round 1's identity-checked replay at LIT size; ATLAS members = round 2's
identity-checked copies at $500 a trade. The Athena session table is read from a path given on the command line (extracted
read-only from branch night-athena with `git show`); without it the VIX band comes from data/VIX_1d.csv.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import gzip
import itertools
import json
import math
import os
import subprocess
import sys
import time
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_round2 as R2  # noqa: E402  (round 2: ATLAS trades, LIT machinery via run_regime)

import numpy as np  # noqa: E402

RG, AR, LR = R2.RG, R2.AR, R2.LR
REPO = R2.REPO
N01 = NormalDist()
EULER = 0.5772156649
YEARS = ("2021", "2022", "2023", "2024", "2025", "2026")
MEMBERS = ("LIT", "EMA", "MD", "SR", "ATLAS")
H1 = ("2026-01-01", "2026-06-30")
H2 = ("2026-07-01", "2026-12-31")
Y26 = ("2026-01-01", "2026-12-31")
OLD = ("2021-01-01", "2025-12-31")
WD = ("Mon", "Tue", "Wed", "Thu", "Fri")


# ================================================================================================ basic stats
def pf(p):
    p = np.asarray(p, float)
    gl = -p[p < 0].sum()
    return round(float(p[p > 0].sum() / gl), 2) if gl > 0 else None


def cell(p):
    p = np.asarray(p, float)
    return {"n": int(len(p)), "pf": pf(p), "net": round(float(p.sum())), "win": round(100.0 * float((p > 0).mean()), 1) if len(p) else None}


def in_span(day, sp):
    return sp[0] <= day <= sp[1]


def daily(tr, days):
    b = collections.defaultdict(float)
    for d, _, u in tr:
        b[d] += u
    return np.array([b.get(x, 0.0) for x in days])


def streak(tr):
    """Most consecutive trades with $ < 0 (trade order), its $ and dates."""
    best, cur, s, a = (0, 0.0, None, None), 0, 0.0, None
    for d, _, u in tr:
        if u < 0:
            if cur == 0:
                a, s = d, 0.0
            cur += 1
            s += u
            if cur > best[0]:
                best = (cur, s, a, d)
        else:
            cur = 0
    return {"n": best[0], "usd": round(best[1]), "from": best[2], "to": best[3]}


def dd_info(x, days):
    eq = np.cumsum(x)
    pk = np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]
    dd = eq - pk
    under, longest, start, ls = 0, 0, None, (None, None)
    for i, v in enumerate(dd):
        if v < -0.5:
            if under == 0:
                start = days[i]
            under += 1
            if under > longest:
                longest, ls = under, (start, days[i])
        else:
            under = 0
    return {"max_dd": round(float(dd.min())) if len(dd) else 0, "longest_under_sessions": longest, "under_from": ls[0], "under_to": ls[1]}


# ================================================================================================ deflated Sharpe
def moments(x):
    x = np.asarray(x, float)
    m, s = x.mean(), x.std(ddof=1)
    z = (x - m) / x.std(ddof=0)
    return float(m), float(s), float((z ** 3).mean()), float((z ** 4).mean())


def sr0(N, T):
    if N <= 1:
        return 0.0
    v = math.sqrt(1.0 / T)
    return v * ((1 - EULER) * N01.inv_cdf(1 - 1.0 / N) + EULER * N01.inv_cdf(1 - 1.0 / (N * math.e)))


def dsr(x, N):
    m, s, g3, g4 = moments(x)
    T = len(x)
    sr = m / s if s > 0 else 0.0
    den = 1 - g3 * sr + (g4 - 1) / 4.0 * sr * sr
    return N01.cdf((sr - sr0(N, T)) * math.sqrt(T - 1) / math.sqrt(max(den, 1e-12)))


def dsr_block(x, Ns):
    m, s, g3, g4 = moments(x)
    T = len(x)
    out = {"T": T, "sr_day": round(m / s, 4) if s > 0 else None, "sr_year": round(m / s * math.sqrt(252), 2) if s > 0 else None,
           "skew": round(g3, 2), "kurt": round(g4, 2), "dsr": {}}
    for N in Ns:
        out["dsr"][str(N)] = round(dsr(x, N), 3)
    # N* = largest N with DSR >= 0.95 (doubling then bisection on a log scale)
    if dsr(x, 1) < 0.95:
        out["n_star"] = 0
    else:
        lo, hi = 1, 2
        while dsr(x, hi) >= 0.95 and hi < 10 ** 12:
            lo, hi = hi, hi * 2
        while hi - lo > max(1, lo // 100):
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if dsr(x, mid) >= 0.95 else (lo, mid)
        out["n_star"] = int(lo) if hi < 10 ** 12 else ">1e12"
    return out


# ================================================================================================ bootstrap
def boot_months(x, rng, n=10000, L=5, D=21):
    x = np.asarray(x, float)
    k = math.ceil(D / L)
    st = rng.integers(0, len(x) - L + 1, size=(n, k))
    idx = (st[:, :, None] + np.arange(L)).reshape(n, -1)[:, :D]
    return x[idx].sum(1)


def q3(v):
    return {"p10": round(float(np.percentile(v, 10))), "p50": round(float(np.percentile(v, 50))),
            "p90": round(float(np.percentile(v, 90))), "p_neg": round(100.0 * float((v < 0).mean()), 1)}


# ================================================================================================ variant matrices
def git_gz(path):
    raw = subprocess.run(["git", "-C", REPO, "show", f"HEAD:{path}"], capture_output=True, check=True).stdout
    return json.loads(gzip.decompress(raw))


def pct_rank(v, x):
    return float((v < x).mean() + 0.5 * (v == x).mean())


def cscv(n, R, blocks, live_idx=None):
    """n, R: (V, 4) trades and total R per block. 6 two-in / two-out splits."""
    ok = (n >= 10).all(1)
    nE, RE = n[ok], R[ok]
    out = {"variants": int(len(n)), "eligible": int(ok.sum()), "splits": []}
    below, top_pct = 0, []
    for IS in itertools.combinations(range(4), 2):
        OOS = [j for j in range(4) if j not in IS]
        ris, roos = RE[:, list(IS)].sum(1), RE[:, OOS].sum(1)
        b = int(np.argmax(ris))
        p = pct_rank(roos, roos[b])
        below += p < 0.5
        k = max(1, int(round(0.01 * len(ris))))
        top = np.argsort(-ris)[:k]
        tp = float(np.mean([pct_rank(roos, roos[i]) for i in top]))
        top_pct.append(tp)
        out["splits"].append({"in": [blocks[j] for j in IS], "out": [blocks[j] for j in OOS], "best_oos_pct": round(100 * p, 1),
                              "best_oos_R": round(float(roos[b]), 1), "top1pct_mean_oos_pct": round(100 * tp, 1)})
    out["pbo"] = round(below / 6.0, 2)
    out["top1pct_mean_oos_pct"] = round(100 * float(np.mean(top_pct)), 1)
    # as actually done: picked on H1 (block 0); where does the H1 best / top 1% land in each later block?
    h1 = RE[:, 0]
    b = int(np.argmax(h1))
    k = max(1, int(round(0.01 * len(h1))))
    top = np.argsort(-h1)[:k]
    out["h1_pick"] = {blocks[j]: {"best_pct": round(100 * pct_rank(RE[:, j], RE[b, j]), 1),
                                  "top1pct_pct": round(100 * float(np.mean([pct_rank(RE[:, j], RE[i, j]) for i in top])), 1),
                                  "share_pos_all": round(100 * float((RE[:, j] > 0).mean()), 1),
                                  "share_pos_top1pct": round(100 * float((RE[top, j] > 0).mean()), 1)} for j in range(1, 4)}
    out["rank_corr_h1_vs"] = {}
    rk = lambda v: np.argsort(np.argsort(v)).astype(float)  # noqa: E731
    for j in range(1, 4):
        out["rank_corr_h1_vs"][blocks[j]] = round(float(np.corrcoef(rk(RE[:, 0]), rk(RE[:, j]))[0, 1]), 3)
    if live_idx is not None:
        out["live"] = {"in_grid": True, "eligible": bool(ok[live_idx]),
                       "pct": {blocks[j]: round(100 * pct_rank(R[ok][:, j] if ok.any() else R[:, j], R[live_idx, j]), 1) for j in range(4)},
                       "R": {blocks[j]: round(float(R[live_idx, j]), 1) for j in range(4)},
                       "n": {blocks[j]: int(n[live_idx, j]) for j in range(4)}}
    else:
        out["live"] = {"in_grid": False}
    return out


def md_matrix(say):
    d = git_gz("research/second/md_variants.json.gz")
    rows = [r for r in d["rows"] if r["fam"] == "md"]
    bl = ("H1", "H2", "2025", "2124")
    n = np.array([[r["st"][b][0] if r["st"].get(b) else 0 for b in bl] for r in rows], float)
    R = np.array([[r["st"][b][1] if r["st"].get(b) else 0.0 for b in bl] for r in rows], float)
    cfg = AR.MD_CFG
    live = None
    for i, r in enumerate(rows):
        if all(all(r[g][k] == cfg[g].get(k, "<missing>") for k in r[g]) for g in ("gen", "sim", "flt")):
            live = i
            break
    say(f"MD matrix {len(rows)} variants, live in grid: {live is not None}")
    del d
    return cscv(n, R, ("H1", "H2 (Jul-Oct 16)", "2025", "2021-24"), live)


def sr_matrix(say):
    """Main S/R grid (184,320 cells; the live key is not in it: W=4 / disp 0.3 / ny12 came from the refine grid) and the
    refine grid (17,280 cells around the H1 picks; the live key is there)."""
    d = git_gz("research/second/sr_grid.json.gz")
    pos = {c: i for i, c in enumerate(d["row_cols"])}
    rcol = d["stat_cols"].index("R")
    bl = ("H1", "H2", "2025", "2021-24")
    n = np.array([[r[pos[b]][0] if r[pos[b]] else 0 for b in bl] for r in d["rows"]], float)
    R = np.array([[r[pos[b]][rcol] if r[pos[b]] else 0.0 for b in bl] for r in d["rows"]], float)
    del d
    names = ("H1", "H2 (Jul-Oct 16)", "2025", "2021-24")
    main = cscv(n, R, names, None)
    f = git_gz("research/second/sr_refine.json.gz")
    K = AR.SR_KEY
    rows = f["rows"]
    n2 = np.array([[r[1][b]["n"] if r[1].get(b) else 0 for b in bl] for r in rows], float)
    R2_ = np.array([[r[1][b]["R"] if r[1].get(b) else 0.0 for b in bl] for r in rows], float)
    live = next((i for i, r in enumerate(rows) if all(r[0].get(k, "<m>") == v for k, v in K.items())), None)
    say(f"SR main {len(n)} variants; refine {len(rows)}, live in refine: {live is not None}")
    ref = cscv(n2, R2_, names, live)
    return {**main, "refine": ref}


# ================================================================================================ sessions table
def session_table(path):
    import pandas as pd
    if path and os.path.exists(path):
        d = pd.read_parquet(path, columns=["trading_date", "session", "dow", "vix_prev", "vix_band", "fomc", "cpi", "nfp"])
        d = d[d["session"] == "ny"].copy()
        out = {}
        for r in d.itertuples(index=False):
            news = any(bool(v) for v in (r.fomc, r.cpi, r.nfp) if v is not None)
            out[str(r.trading_date)] = {"band": r.vix_band if isinstance(r.vix_band, str) else "n/a", "news": news,
                                        "news_known": r.cpi is not None}
        return out, "athena market_state.parquet (night-athena, ny row per date)"
    v = pd.read_csv(os.path.join(REPO, "data", "VIX_1d.csv"))
    tc = [c for c in v.columns if c.lower() in ("time", "date")][0]
    cc = [c for c in v.columns if c.lower() == "close"][0]
    v["d"] = pd.to_datetime(v[tc], unit="s" if np.issubdtype(v[tc].dtype, np.number) else None).dt.strftime("%Y-%m-%d")
    prev = dict(zip(v["d"].shift(-1).fillna(""), v[cc]))
    out = {}
    for d, c in prev.items():
        b = "VIX <15" if c < 15 else "VIX 15-20" if c < 20 else "VIX 20-25" if c < 25 else "VIX 25+"
        out[d] = {"band": b, "news": False, "news_known": False}
    return out, "data/VIX_1d.csv (prior close)"


def concentration(tr, ST, span):
    sel = [(d, e, u) for d, e, u in tr if in_span(d, span)]
    by = {"year": collections.defaultdict(list), "vix": collections.defaultdict(list), "weekday": collections.defaultdict(list),
          "news": collections.defaultdict(list), "month": collections.defaultdict(list)}
    for d, e, u in sel:
        s = ST.get(d, {"band": "n/a", "news": False, "news_known": False})
        by["year"][d[:4]].append(u)
        by["vix"][s["band"]].append(u)
        by["weekday"][WD[dt.date.fromisoformat(d).weekday()]].append(u)
        by["news"]["news day" if s["news"] else ("no news" if s["news_known"] else "unknown")].append(u)
        by["month"][d[:7]].append(u)
    tot = sum(u for _, _, u in sel)
    out = {"total": round(tot), "n": len(sel)}
    for k in ("year", "vix", "weekday", "news"):
        keys = sorted(by[k], key=lambda z: (WD.index(z) if z in WD else z))
        out[k] = {z: {**cell(by[k][z]), "share": round(100.0 * sum(by[k][z]) / tot, 1) if tot else None} for z in keys}
    mo = sorted((sum(v) for v in by["month"].values()))
    k10 = max(1, int(round(0.1 * len(mo))))
    out["months"] = {"n": len(mo), "losing": sum(1 for x in mo if x < 0), "worst10pct_usd": round(sum(mo[:k10])),
                     "worst10pct_share_of_loss": round(100.0 * sum(mo[:k10]) / tot, 1) if tot < 0 else None,
                     "worst_month": round(mo[0]) if mo else None, "best_month": round(mo[-1]) if mo else None}
    return out


# ================================================================================================ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--athena", default="")
    a = ap.parse_args()
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    res = {"meta": {"run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "prereg": "PREREG3.md",
                    "data_end": RG.DAYS[-1], "sizing": "LIT: backtest LIT size after costs; ATLAS: $500 a trade after costs"}}

    # ---------------- trades (day, entry_t, $)
    U0 = LR.units(None)
    Ls, S0 = RG.stats_full(U0)
    TR = {"LIT": sorted(((x["day"], int(x["entry_t"]), float(x["pnl"])) for x in Ls), key=lambda z: (z[0], z[1]))}
    say(f"LIT {len(TR['LIT'])} trades, H1 net {S0['lit']['H1']['net']}")
    TV, sess, bad = R2.atlas_trades(say)
    res["meta"]["atlas_identity_mismatches"] = bad
    for k in ("EMA", "MD", "SR"):
        TR[k] = sorted(((t["day"], int(t["entry_t"]), float(AR.usd500(t))) for t in TV[k] if AR.usd500(t) is not None),
                       key=lambda z: (z[0], z[1]))
    TR["ATLAS"] = sorted(TR["EMA"] + TR["MD"] + TR["SR"], key=lambda z: (z[0], z[1]))
    SESS = {"LIT": [str(x) for x in LR.F.SESS], "ATLAS": sess}
    sess_of = lambda m: SESS["LIT"] if m == "LIT" else SESS["ATLAS"]  # noqa: E731
    res["meta"]["first_trade"] = {m: TR[m][0][0] for m in MEMBERS}
    res["meta"]["sessions"] = {k: [v[0], v[-1], len(v)] for k, v in SESS.items()}

    # ---------------- (1) per year, 2026 months, streaks, drawdown
    res["per_year"], res["months_2026"], res["streak"], res["dd"] = {}, {}, {}, {}
    for m in MEMBERS:
        tr = TR[m]
        res["per_year"][m] = {y: cell([u for d, _, u in tr if d[:4] == y]) for y in YEARS}
        res["per_year"][m]["2026 H1"] = cell([u for d, _, u in tr if in_span(d, H1)])
        res["per_year"][m]["2026 H2"] = cell([u for d, _, u in tr if in_span(d, H2)])
        res["per_year"][m]["2021-25"] = cell([u for d, _, u in tr if in_span(d, OLD)])
        mo, cum = {}, 0.0
        for k in range(1, 13):
            p = [u for d, _, u in tr if d[:7] == f"2026-{k:02d}"]
            cum += sum(p)
            mo[f"2026-{k:02d}"] = {"n": len(p), "net": round(sum(p)), "equity": round(cum)}
        res["months_2026"][m] = mo
        res["streak"][m] = {"2026": streak([z for z in tr if in_span(z[0], Y26)]), "2021-25": streak([z for z in tr if in_span(z[0], OLD)])}
        S = sess_of(m)
        res["dd"][m] = {}
        for nm, sp in (("2026", Y26), ("2021-25", OLD)):
            days = [x for x in S if in_span(x, sp)]
            res["dd"][m][nm] = dd_info(daily([z for z in tr if in_span(z[0], sp)], days), days)
    say("per-year / months / streaks done")

    # ---------------- (3) deflated Sharpe on the selection period + PSR out of sample
    NS = {"LIT": (1255, 6409), "EMA": (180928, 373704), "MD": (73728, 221184), "SR": (184320, 201600)}
    res["dsr"] = {}
    for m in ("LIT", "EMA", "MD", "SR"):
        S = sess_of(m)
        o = {}
        for nm, sp in (("H1 (picked on)", H1), ("Jul-Dec 3 2026", H2), ("2021-25", OLD)):
            days = [x for x in S if in_span(x, sp)]
            x = daily([z for z in TR[m] if in_span(z[0], sp)], days)
            Ns = (1, 10, 100, 1000) + NS[m] if nm.startswith("H1") else (1,)
            o[nm] = dsr_block(x, Ns)
        res["dsr"][m] = o
    res["dsr_counts"] = {m: list(v) for m, v in NS.items()}
    say("DSR done")

    # ---------------- (3b) CSCV on stored variant matrices
    res["cscv"] = {"MD": md_matrix(say), "SR": sr_matrix(say)}
    say("CSCV done")

    # ---------------- (4) where ATLAS's 2021-25 losses sit
    ST, src = session_table(a.athena)
    res["meta"]["session_table"] = src
    res["concentration"] = {}
    for m in ("ATLAS", "EMA", "MD", "SR", "LIT"):
        res["concentration"][m] = {"2021-25": concentration(TR[m], ST, OLD), "2026": concentration(TR[m], ST, Y26)}
    say("concentration done")

    # ---------------- (4b) ATLAS cost split: backtest gross vs commission vs the measured ATLAS slippage (engine/costs.py)
    def split(t):
        u = float(AR.usd500(t))
        q = int(t.get("q") or R2.q500(t))
        mkt = float(t.get("mkt_share", 1.0))
        slip = AR.PV * q * (AR.ENTRY_X + mkt * AR.EXIT_X)
        comm = q * AR.COMM
        gross = u + slip + comm
        lit_like = gross - comm - AR.PV * q * mkt * 0.25          # LIT's cost rule: 1 tick entry (in the fill), 2 ticks stop
        return gross, comm, slip, u, lit_like, float(t["risk"]), q
    res["costs"] = {"note": f"ATLAS entry slippage {AR.ENTRY_X / 0.25 + 1:.0f} ticks, market/stop exit {AR.EXIT_X / 0.25 + 1:.0f} ticks "
                            f"(engine/costs.py), commission ${AR.COMM:.2f} a micro round trip; gross = backtest fills (1 tick)"}
    bands = {}
    for k in ("EMA", "MD", "SR", "ATLAS"):
        src_ = [t for kk in (("EMA", "MD", "SR") if k == "ATLAS" else (k,)) for t in TV[kk] if AR.usd500(t) is not None]
        res["costs"][k] = {}
        for nm, sp in (("2026", Y26), ("2021-25", OLD), ("2021-24", ("2021-01-01", "2024-12-31")), ("2025", ("2025-01-01", "2025-12-31"))):
            z = np.array([split(t) for t in src_ if in_span(t["day"], sp)])
            res["costs"][k][nm] = {"n": int(len(z)), "gross": round(float(z[:, 0].sum())), "comm": round(float(z[:, 1].sum())),
                                   "slip": round(float(z[:, 2].sum())), "net": round(float(z[:, 3].sum())),
                                   "net_lit_costs": round(float(z[:, 4].sum())), "med_stop": round(float(np.median(z[:, 5])), 1),
                                   "med_micros": int(np.median(z[:, 6])), "cost_per_trade": round(float((z[:, 1] + z[:, 2]).mean()))}
        if k == "ATLAS":
            for t in src_:
                if in_span(t["day"], OLD):
                    b = ST.get(t["day"], {"band": "n/a"})["band"]
                    bands.setdefault(b, []).append(split(t))
    res["costs"]["ATLAS_2021_25_by_vix"] = {b: {"n": len(v), "gross": round(sum(x[0] for x in v)), "costs": round(sum(x[1] + x[2] for x in v)),
                                                "net": round(sum(x[3] for x in v)), "med_stop": round(float(np.median([x[5] for x in v])), 1)}
                                            for b, v in sorted(bands.items())}
    say("cost split done: " + json.dumps({k: res["costs"][k]["2021-25"] for k in ("EMA", "MD", "SR", "ATLAS")}))

    # ---------------- (5) MD on 5m only in 2026 (resolution check, descriptive)
    SM = AR.SM
    X5 = SM.Ctx(RG.M, "none")
    C5 = SM.md_cands(X5, **AR.MD_CFG["gen"])
    T5 = AR.md_trades(X5, C5, "live", SM.ema(X5.c, 20), [])
    md5 = sorted(((t["day"], int(t["entry_t"]), float(AR.usd500(t))) for t in T5 if AR.usd500(t) is not None), key=lambda z: (z[0], z[1]))
    X1 = SM.Ctx(RG.M, __import__("engine.lit", fromlist=["lit"]).bars_1m(RG.M))
    C1 = SM.md_cands(X1, **AR.MD_CFG["gen"])
    nd = 0
    for z1, z5 in zip(C1, C5):
        a1, a5 = SM.sim_x(X1, z1, AR.MD_CFG["sim"]), SM.sim_x(X5, z5, AR.MD_CFG["sim"])
        nd += (a1 is None) != (a5 is None) or bool(a1 and (abs(a1["pts"] - a5["pts"]) > 1e-9 or a1["kind"] != a5["kind"]))
    res["resolution_sim_diffs"] = {"setups": len(C1), "setups_5m": len(C5), "differ": int(nd)}
    res["resolution"] = {"MD_5m_only": {nm: cell([u for d, _, u in md5 if in_span(d, sp)]) for nm, sp in
                                        (("2026 H1", H1), ("2026 H2", H2), ("2021-25", OLD))},
                         "MD_base": {nm: cell([u for d, _, u in TR["MD"] if in_span(d, sp)]) for nm, sp in
                                     (("2026 H1", H1), ("2026 H2", H2), ("2021-25", OLD))}}
    say(f"MD 5m-only: {res['resolution']['MD_5m_only']}")

    # ---------------- (6) next month P10/P50/P90
    rng = np.random.default_rng(7)
    res["next_month"] = {}
    for m in MEMBERS:
        S = sess_of(m)
        d26 = [x for x in S if in_span(x, Y26)]
        dold = [x for x in S if in_span(x, OLD)]
        x26 = daily([z for z in TR[m] if in_span(z[0], Y26)], d26)
        xold = daily([z for z in TR[m] if in_span(z[0], OLD)], dold)
        b26 = boot_months(x26, rng)
        bold = boot_months(xold, rng)
        pick = rng.random(len(b26)) < 0.5
        blend = np.where(pick, b26, bold)
        res["next_month"][m] = {"2026": q3(b26), "2021-25": q3(bold), "blend": q3(blend),
                                "days": {"2026": len(d26), "2021-25": len(dold)}}
    say("next month done")

    with open(os.path.join(HERE, "scorecard.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    say("wrote scorecard.json")


if __name__ == "__main__":
    main()
