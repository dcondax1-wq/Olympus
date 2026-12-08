"""NEMESIS (Atomic Edge round 2): how robust are the two LIVE bots, LIT and ATLAS, to the things that go wrong in real trading?

For each bot: net $, PF, max drawdown $, $/month and trades/week under base; +1 / +2 ticks of slippage a side; the entry 1 / 2
bars late; 10% / 20% of fills randomly missed (200 seeded runs, 5 / 50 / 95 percentiles); commission x1.5; and every key
parameter at -20 / -10 / +10 / +20% (is the live setting on a plateau or a spike?). Each in 2021-25, 2026 Jan-Jun, 2026 Jul-Dec.
Plus the deflated Sharpe ratio (Bailey & Lopez de Prado 2014) and the probability of backtest overfitting by combinatorially
symmetric cross-validation (Bailey, Borwein, Lopez de Prado & Zhu 2017) over each bot's parameter neighbourhood.

RESEARCH ONLY: engine/ is imported read-only (LIT's own backtest, run_x), never edited; nothing live changes.
    python -X utf8 research/atomic/nemesis.py          -> research/atomic/nemesis_results.json
"""
from __future__ import annotations

import collections
import itertools
import json
import math
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research"))
from atomic import atomic as A  # noqa: E402

OUT = os.path.join(HERE, "nemesis_results.json")
LIT_BOOK_START = "2021-11-09"
PERIODS = ("2021-25", "2026H1", "2026H2")
TICK, PV = 0.25, 2.0
COMM_REAL = 1.90            # MFFU round turn per micro (the LIT backtest books 1.40; restated below)
COMM_LIT_BOOK = 1.40
N_MISS = 200
SEED = 20261207
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


def jf(x, nd=2):
    if x is None:
        return None
    x = float(x)
    return None if not math.isfinite(x) else round(x, nd)


# ------------------------------------------------------------------ metrics
def sessions_by_period(days, start=None):
    """Trading sessions (the bar file's days) per period, from `start` on: the denominators of $/month and trades/week."""
    out = collections.Counter()
    for d in days:
        if start and d < start:
            continue
        p = A.period_of(d)
        if p:
            out[p] += 1
    return out


def metrics(day, usd, n_sess):
    """day: per-trade trading day (str); usd: per-trade net $. Max drawdown on the cumulative per-trade equity (peak to trough)."""
    usd = np.asarray(usd, float)
    n = len(usd)
    if n == 0 or n_sess == 0:
        return {"n": n, "net_usd": 0.0, "pf": None, "max_dd_usd": 0.0, "per_month_usd": 0.0, "trades_wk": 0.0}
    order = np.argsort(np.asarray(day), kind="stable")
    eq = np.cumsum(usd[order])
    dd = float((eq - np.maximum.accumulate(np.maximum(eq, 0.0))).min())
    gp, gl = usd[usd > 0].sum(), -usd[usd < 0].sum()
    return {"n": int(n), "net_usd": jf(usd.sum(), 0), "pf": jf(gp / gl, 2) if gl > 0 else None, "max_dd_usd": jf(min(dd, 0.0), 0),
            "per_month_usd": jf(usd.sum() / (n_sess / 21.0), 0), "trades_wk": jf(n / (n_sess / 5.0), 2)}


def by_period(T, usd_key, n_sess):
    out = {}
    for p in PERIODS:
        R = [t for t in T if A.period_of(t["day"]) == p]
        out[p] = metrics([t["day"] for t in R], [t[usd_key] for t in R], n_sess[p])
    return out


def missed_fills(T, usd_key, n_sess, frac, n_runs=N_MISS, seed=SEED):
    """Drop `frac` of the trades at random (no replacement trade: conservative), n_runs seeded runs. Each metric's own 5/50/95 pct."""
    rng = np.random.default_rng(seed + int(frac * 1000))
    out = {}
    for p in PERIODS:
        R = [t for t in T if A.period_of(t["day"]) == p]
        day = np.array([t["day"] for t in R])
        u = np.array([t[usd_key] for t in R], float)
        runs = []
        for _ in range(n_runs):
            keep = rng.random(len(R)) >= frac
            runs.append(metrics(day[keep], u[keep], n_sess[p]))
        q = {}
        for k in ("net_usd", "pf", "max_dd_usd", "per_month_usd", "trades_wk", "n"):
            v = np.array([np.nan if r[k] is None else r[k] for r in runs], float)
            q[k] = [jf(np.nanpercentile(v, x), 2) if np.isfinite(v).any() else None for x in (5, 50, 95)]
        out[p] = q
    return out


def daily_series(T, usd_key, all_days):
    """Per-session P&L on every session (zeros included): for the DSR and CSCV."""
    s = collections.defaultdict(float)
    for t in T:
        s[t["day"]] += t[usd_key]
    return np.array([s.get(d, 0.0) for d in all_days], float)


# ------------------------------------------------------------------ CSCV / PBO
def pbo_cscv(Mx, S=16, metric="sharpe"):
    """Probability of backtest overfitting by CSCV (Bailey, Borwein, Lopez de Prado & Zhu, J. Computational Finance 2017).
    Mx: T x N matrix (rows = sessions in time order, columns = variants). The T rows are cut into S equal blocks; for every
    one of the C(S, S/2) ways to call half the blocks in-sample, the in-sample best variant's out-of-sample relative rank
    w in (0, 1) gives lambda = logit(w); PBO = share of lambda <= 0 (the IS winner ranks at or below the OOS median).
    Also returns the median OOS rank of the IS winner and the share of splits where the IS winner loses money OOS."""
    Mx = np.asarray(Mx, float)
    T, N = Mx.shape
    if N < 2 or T < S * 5:
        return {"pbo": None, "why": "too few variants or rows"}
    m = T // S
    Mx = Mx[: m * S]
    blocks = [Mx[i * m:(i + 1) * m] for i in range(S)]
    sums = np.array([b.sum(0) for b in blocks])                  # S x N
    sq = np.array([(b ** 2).sum(0) for b in blocks])
    lam, oos_loss, w_all = [], 0, []
    for comb in itertools.combinations(range(S), S // 2):
        mask = np.zeros(S, bool)
        mask[list(comb)] = True
        def perf(sel):
            n_ = m * sel.sum()
            mu = sums[sel].sum(0) / n_
            if metric == "mean":
                return mu
            var = sq[sel].sum(0) / n_ - mu ** 2
            return mu / np.sqrt(np.maximum(var, 1e-12))
        pi, po = perf(mask), perf(~mask)
        best = int(np.argmax(pi))
        rank = (po < po[best]).sum() + 0.5 * ((po == po[best]).sum() - 1) + 1     # 1..N, ties split
        w = rank / (N + 1)
        w_all.append(w)
        lam.append(math.log(w / (1 - w)))
        oos_loss += sums[~mask, best].sum() < 0
    lam = np.array(lam)
    return {"pbo": jf((lam <= 0).mean(), 3), "n_splits": int(len(lam)), "S": S, "N": int(N), "T": int(m * S),
            "median_oos_rank_of_is_best": jf(np.median(w_all), 3), "share_is_best_loses_oos": jf(oos_loss / len(lam), 3)}


def dsr_block(daily, n_variants, sr_var=None):
    from kit import stats as KS
    a = KS.deflated_sharpe(daily, n_variants)
    b = KS.deflated_sharpe(daily, n_variants, sr_var) if sr_var is not None else None
    c = KS.deflated_sharpe(daily, 1000)
    return {"neighbourhood_default_var": a, "neighbourhood_empirical_var": b, "n1000": c}


# ------------------------------------------------------------------ LIT
LIT_PARAMS = [  # (name, getter path, kind)   kind: f = float, i = int (rounded, deduped)
    ("disp", ("disp",), "f"), ("depth", ("depth",), "f"), ("idm_dist", ("idm_a", 0), "f"), ("idm_age", ("idm_a", 1), "i"),
    ("wait", ("wait",), "i"), ("cisd1m", ("cisd1m",), "i"), ("min_stop", ("min_stop",), "f"), ("max_stop", ("max_stop",), "f"),
    ("vix_k", ("vix_k",), "f"), ("min_rr", ("min_rr",), "f"), ("max_rr", ("max_rr",), "f"), ("be_r", ("be_r",), "f"),
    ("be_off", ("be_off",), "f"), ("tcheck_x", ("t_check", "x"), "f"), ("tcheck_mfe", ("t_check", "mfe"), "f"),
    ("tcheck_at", ("t_check", "at"), "i"),
]
STEPS = (0.8, 0.9, 1.1, 1.2)


def _get(P, path):
    v = P
    for k in path:
        v = v[k]
    return v


def _set(P, path, val):
    P = json.loads(json.dumps(P))
    tgt = P
    for k in path[:-1]:
        tgt = tgt[k]
    tgt[path[-1]] = val
    return P


N_CLOUD = 200


def cloud_summary(cloud, live):
    out = {}
    for p in PERIODS:
        v = np.array([c[p] for c in cloud], float)
        lv = live[p]["net_usd"]
        out[p] = {"share_profitable": jf((v > 0).mean(), 3), "p5": jf(np.percentile(v, 5), 0), "p50": jf(np.median(v), 0),
                  "p95": jf(np.percentile(v, 95), 0), "live": lv, "live_pct": jf((v < lv).mean() * 100, 1)}
    return out


def lit_setup():
    from engine import lit
    lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))
    P = {**lit.DEFAULTS, **lm["lit"]}
    M = lit.Market(extra_boxes=P["extra_boxes"])
    C = lit.candidates(M, ref=P["ref"])
    B1 = lit.bars_1m(M) if P["tf"] == "1m" else None
    B5 = lit.bars_5m(M)
    days = [str(M.days[k][0]) for k in range(len(M.days))]
    return lit, M, C, B1, B5, P, days


def lit_run(lit, M, C, B1, B5, P):
    T = lit.run_x(M, C, P, None, B1=B1, B5=B5)
    out = []
    for t in T:
        if t["day"] < LIT_BOOK_START:
            continue
        q = float(t["qty"])
        out.append({"day": t["day"], "i": int(t["i"]) if "i" in t else None, "entry_t": int(t["entry_t"]), "qty": q,
                    "pnl_book": float(t["pnl"]), "usd": float(t["pnl"]) - (COMM_REAL - COMM_LIT_BOOK) * q,
                    "r": float(t.get("r") or 0.0), "risk_usd": float(t.get("risk_usd") or 0.0), "exit": t.get("exit"),
                    "dir": int(t["dir"]), "risk_pts": float(t.get("risk_pts") or 0.0)})
    return out


def scenarios_from(T, n_sess, comm_book):
    """The cost / miss scenarios on one trade list (usd = net at the real $1.90 commission)."""
    for t in T:
        t["slip1"] = t["usd"] - 1.0 * t["qty"]           # +1 tick a side = 2 ticks a round turn = $1.00 a micro
        t["slip2"] = t["usd"] - 2.0 * t["qty"]
        t["comm15"] = t["usd"] - 0.5 * COMM_REAL * t["qty"]   # commission x1.5: $1.90 -> $2.85
        t["stack"] = t["usd"] - 1.0 * t["qty"] - 0.5 * COMM_REAL * t["qty"]
    sc = {"base": by_period(T, "usd", n_sess), "slip+1": by_period(T, "slip1", n_sess), "slip+2": by_period(T, "slip2", n_sess),
          "comm x1.5": by_period(T, "comm15", n_sess)}
    miss = {f"miss{int(f * 100)}": missed_fills(T, "usd", n_sess, f) for f in (0.10, 0.20)}
    miss["stack: slip+1, comm x1.5, miss10"] = missed_fills(T, "stack", n_sess, 0.10)
    return sc, miss


def lit_main():
    lit, M, C, B1, B5, P, days = lit_setup()
    n_sess = sessions_by_period(days, LIT_BOOK_START)
    all_days = [d for d in days if d >= LIT_BOOK_START and A.period_of(d)]
    log("LIT candidates", len(C), "sessions", dict(n_sess))
    T = lit_run(lit, M, C, B1, B5, P)
    log("LIT base trades", len(T))
    sc, miss = scenarios_from(T, n_sess, COMM_LIT_BOOK)
    for nd in (1, 2):
        Td = lit_run(lit, M, C, B1, B5, {**P, "entry_delay": nd})
        sc[f"delay{nd}"] = by_period(Td, "usd", n_sess)
        log("LIT delay", nd, len(Td))
    # parameter neighbourhood
    neigh, variants = [], [("live", P)]
    for name, path, kind in LIT_PARAMS:
        v0 = _get(P, path)
        seen = {v0}
        for s in STEPS:
            v = v0 * s
            if kind == "i":
                v = int(round(v))
            else:
                v = round(v, 4)
            if v in seen:
                continue
            seen.add(v)
            variants.append((f"{name}={v:g} ({(v / v0 - 1) * 100:+.0f}%)", _set(P, path, v)))
    series, labels = [], []
    for lab, Pv in variants:
        Tv = T if lab == "live" else lit_run(lit, M, C, B1, B5, Pv)
        st = by_period(Tv, "usd", n_sess)
        neigh.append({"variant": lab, **{p: st[p] for p in PERIODS}})
        series.append(daily_series(Tv, "usd", all_days))
        labels.append(lab)
        log("LIT variant", lab, [st[p]["net_usd"] for p in PERIODS])
    # a cloud of random joint perturbations: every parameter at once, each x U(0.8, 1.2) (seeded)
    rng = np.random.default_rng(SEED)
    cloud, cser = [], [series[0]]
    for j in range(N_CLOUD):
        Pv = P
        for name, path, kind in LIT_PARAMS:
            v = _get(P, path) * rng.uniform(0.8, 1.2)
            Pv = _set(Pv, path, int(round(v)) if kind == "i" else round(v, 4))
        Tv = lit_run(lit, M, C, B1, B5, Pv)
        st = by_period(Tv, "usd", n_sess)
        cloud.append({p: st[p]["net_usd"] for p in PERIODS})
        cser.append(daily_series(Tv, "usd", all_days))
    log("LIT cloud done", len(cloud))
    Mx = np.array(series).T
    Mc = np.array(cser).T
    per_idx = {p: np.array([A.period_of(d) == p for d in all_days]) for p in PERIODS}
    is26 = per_idx["2026H1"] | per_idx["2026H2"]
    sr_by = Mx.mean(0) / np.maximum(Mx.std(0, ddof=1), 1e-9)
    res = {"n_sessions": dict(n_sess), "scenarios": sc, "missed": miss, "neighbourhood": neigh,
           "pbo_all": pbo_cscv(Mx, 16), "pbo_2026": pbo_cscv(Mx[is26], 8),
           "dsr_all": dsr_block(Mx[:, 0], len(variants), float(np.var(sr_by, ddof=1))),
           "dsr_2026": dsr_block(Mx[is26, 0], len(variants), float(np.var(Mx[is26].mean(0) / np.maximum(Mx[is26].std(0, ddof=1), 1e-9), ddof=1))),
           "cloud": cloud_summary(cloud, neigh[0]), "pbo_cloud_all": pbo_cscv(Mc, 16), "pbo_cloud_2026": pbo_cscv(Mc[is26], 8),
           "n_variants": len(variants), "n_cloud": N_CLOUD, "live_params": {nm: _get(P, pa) for nm, pa, _ in LIT_PARAMS},
           "delay_bar": "1 bar = 1 minute on 2026 sessions with full 1m bars, 5 minutes otherwise (all of 2021-25)",
           "trades": [{k: t[k] for k in ("day", "entry_t", "dir", "qty", "usd", "r", "exit", "risk_pts")} for t in T]}
    return res


# ------------------------------------------------------------------ ATLAS
ATLAS_RUN_REF = "omega:research/runs/atlas_fresh_fixed.json"     # the edge-health book (tools/edge_health.py ATLAS_RUN)
MEMBER_FILES = {"EMA": "ema_best", "MD": "md_best", "SR": "sr_best"}
ATLAS_USD = 250.0
ATLAS_COMM = 1.90
# management of each member's stored backtest (research/second/*_best.json params): EMA breakeven at 1R to entry + 1.25,
# MD / SR the 15-minute check (3rd 5m bar: no breakeven yet, best < 0.5R, close below entry - 0.3R -> out at the next open)
MGMT = {"EMA": {"be_r": 1.0, "beo": 1.25, "tc": None}, "MD": {"be_r": None, "beo": 0.0, "tc": (0.3, 0.5)},
        "SR": {"be_r": None, "beo": 0.0, "tc": (0.3, 0.5)}}


def atlas_book():
    import subprocess
    raw = subprocess.run(["git", "-C", ROOT, "show", ATLAS_RUN_REF], capture_output=True, check=True).stdout
    d = json.loads(raw)
    cols = d["trade_cols"]
    T = []
    for r in d["trades"]:
        z = dict(zip(cols, r))
        T.append({"day": z["day"], "entry_t": int(z["entry_t"]), "exit_t": int(z["exit_t"]), "dir": int(z["dir"]),
                  "qty": float(z["qty"]), "usd": float(z["pnl"]), "r": float(z["r"]), "risk_pts": float(z["risk_pts"]),
                  "exit": z["exit"], "member": z["trigger"]})
    return T, d.get("built")


def member_rows():
    out = {}
    fr = json.load(open(os.path.join(ROOT, "research", "second", "atlas_more_fresh.json"), encoding="utf-8"))["trades"]
    for m, f in MEMBER_FILES.items():
        st = json.load(open(os.path.join(ROOT, "research", "second", f + ".json"), encoding="utf-8"))["trades"]
        for t in st + [t for t in fr.get(m, []) if t["day"] > "2026-10-16"]:
            out[(m, int(t["entry_t"]))] = t
    return out


def walk(B, k0, e, sp, T, d, risk, mg, fill_open=False):
    """One ATLAS trade on the 5m bars in direction space (the member sims' rules: stop before target, 1 tick on stop / flat /
    cut exits, target at the limit, flat at 15:55). Returns (exit_pts, exit_bar, kind)."""
    kf = B.flat_bar(k0)
    if kf < k0:
        return None
    if d > 0:
        O, H, L, C = B.o, B.h, B.l, B.c
    else:
        O, H, L, C = -B.o, -B.l, -B.h, -B.c
    cur, moved, mfe, cut = sp, False, 0.0, False
    be_r, beo, tc = mg.get("be_r"), mg.get("beo", 0.0), mg.get("tc")
    for j, k in enumerate(range(k0, kf + 1)):
        if cut:
            return (O[k] - TICK - e, k, "CUT")
        if L[k] <= cur:
            px = (min(O[k], cur) if (j > 0 or fill_open) else cur) - TICK
            return (px - e, k, "BE" if moved else "STOP")
        mfe = max(mfe, (H[k] - e) / risk)
        if H[k] >= T:
            return ((max(O[k], T) if j > 0 else T) - e, k, "TARGET")
        if be_r is not None and not moved and H[k] >= e + be_r * risk:
            cur, moved = e + beo, True
        if tc and j == 2 and not moved and mfe < tc[1] and C[k] < e - tc[0] * risk and k < kf:
            cut = True
    return (C[kf] - TICK - e, kf, "FLAT")


def atlas_replay(B, T, MR, delay=0, tgt_f=1.0, mg_over=None, max_stop=None):
    """Re-walk every book trade from its stored entry / stop / target on the kit 5m bars. delay = bars late (market at that
    bar's open + 1 tick; no trade if the stop or the target traded in between). Fixed $250 a trade at $1.90 a micro."""
    out = []
    for t in T:
        z = MR.get((t["member"], t["entry_t"]))
        if z is None:
            continue
        d = int(z["dir"])
        k = int(np.searchsorted(B.t, t["entry_t"], side="right") - 1)
        if k < 0 or B.dkey[B.day_of[k]] != t["day"]:
            continue
        e0, sp, T0_ = d * float(z["entry"]), d * float(z["stop"]), d * float(z["target"])
        if d > 0:
            H, L, O = B.h, B.l, B.o
        else:
            H, L, O = -B.l, -B.h, -B.o
        if delay:
            f = k + delay
            if f > B.flat_bar(k) or L[k:f].min() <= sp or H[k:f].max() >= T0_:
                continue
            e = O[f] + TICK
            k0, fill_open = f, True
        else:
            e, k0, fill_open = e0, k, t["entry_t"] == int(B.t[k])
        risk = e - sp
        if risk <= 0 or (max_stop is not None and (e0 - sp) > max_stop):
            continue
        Tg = e0 + tgt_f * (T0_ - e0)
        mg = {**MGMT[t["member"]], **(mg_over or {}).get(t["member"], {})}
        r = walk(B, k0, e, sp, Tg, d, risk, mg, fill_open)
        if r is None:
            continue
        q = int(ATLAS_USD // ((risk + TICK) * PV + ATLAS_COMM))
        if q <= 0:
            continue
        out.append({"day": t["day"], "entry_t": t["entry_t"], "member": t["member"], "qty": float(q),
                    "usd": q * (r[0] * PV - ATLAS_COMM), "exit": r[2], "book_usd": t["usd"], "book_exit": t["exit"]})
    return out


ATLAS_PARAMS = [  # (label, member(s), how)  replay-level parameters only (exits / stop cap); entries need the member generators
    ("target distance", None, "tgt"), ("EMA breakeven trigger (R)", "EMA", ("be_r", 1.0)), ("EMA breakeven offset (pts)", "EMA", ("beo", 1.25)),
    ("15-min check: below entry (R)", ("MD", "SR"), ("tc0", 0.3)), ("15-min check: best so far (R)", ("MD", "SR"), ("tc1", 0.5)),
    ("stop cap 80 pts (tighter only)", None, "cap"),
]


def atlas_variant(B, T, MR, label, mem, how, f):
    if how == "tgt":
        return atlas_replay(B, T, MR, tgt_f=f)
    if how == "cap":
        return atlas_replay(B, T, MR, max_stop=80.0 * f) if f < 1 else None
    key, v0 = how
    mems = (mem,) if isinstance(mem, str) else mem
    ov = {}
    for m in mems:
        base = MGMT[m]
        if key in ("be_r", "beo"):
            ov[m] = {key: v0 * f}
        else:
            tc = list(base["tc"])
            tc[0 if key == "tc0" else 1] = v0 * f
            ov[m] = {"tc": tuple(tc)}
    return atlas_replay(B, T, MR, mg_over=ov)


def atlas_main():
    T, built = atlas_book()
    B = A.Bars.from_kit("NQ")
    first, last = T[0]["day"], max(t["day"] for t in T)
    days = [d for d in B.dkey if first <= d <= last]
    n_sess = sessions_by_period(days)
    all_days = [d for d in days if A.period_of(d)]
    log("ATLAS book", len(T), first, last, dict(n_sess))
    sc, miss = scenarios_from(T, n_sess, ATLAS_COMM)
    MR = member_rows()
    R0 = atlas_replay(B, T, MR)
    agree = {p: {"n_book": sum(1 for t in T if A.period_of(t["day"]) == p),
                 "n_replica": sum(1 for t in R0 if A.period_of(t["day"]) == p),
                 "same_exit_kind": jf(np.mean([str(t["exit"]).upper()[:3] == str(t["book_exit"]).upper()[:3]
                                               for t in R0 if A.period_of(t["day"]) == p]), 3),
                 "corr_usd": jf(np.corrcoef([t["usd"] for t in R0 if A.period_of(t["day"]) == p],
                                            [t["book_usd"] for t in R0 if A.period_of(t["day"]) == p])[0, 1], 3)} for p in PERIODS}
    sc["replica base"] = by_period(R0, "usd", n_sess)
    for nd in (1, 2):
        sc[f"delay{nd} (replica)"] = by_period(atlas_replay(B, T, MR, delay=nd), "usd", n_sess)
        log("ATLAS delay", nd)
    neigh = [{"variant": "replica base", **{p: sc["replica base"][p] for p in PERIODS}}]
    series = [daily_series(R0, "usd", all_days)]
    for label, mem, how in ATLAS_PARAMS:
        for f in STEPS:
            Tv = atlas_variant(B, T, MR, label, mem, how, f)
            if Tv is None:
                continue
            st = by_period(Tv, "usd", n_sess)
            neigh.append({"variant": f"{label} x{f:g}", **{p: st[p] for p in PERIODS}})
            series.append(daily_series(Tv, "usd", all_days))
    log("ATLAS neighbourhood", len(neigh))
    rng = np.random.default_rng(SEED + 1)
    cloud, cser = [], [series[0]]
    for j in range(N_CLOUD):
        tf_ = rng.uniform(0.8, 1.2)
        ov = {"EMA": {"be_r": 1.0 * rng.uniform(0.8, 1.2), "beo": 1.25 * rng.uniform(0.8, 1.2)}}
        a, b = 0.3 * rng.uniform(0.8, 1.2), 0.5 * rng.uniform(0.8, 1.2)
        ov["MD"] = {"tc": (a, b)}; ov["SR"] = {"tc": (a, b)}
        Tv = atlas_replay(B, T, MR, tgt_f=tf_, mg_over=ov)
        st = by_period(Tv, "usd", n_sess)
        cloud.append({p: st[p]["net_usd"] for p in PERIODS})
        cser.append(daily_series(Tv, "usd", all_days))
    log("ATLAS cloud", len(cloud))
    Mx, Mc = np.array(series).T, np.array(cser).T
    is26 = np.array([A.period_of(d) in ("2026H1", "2026H2") for d in all_days])
    srv = lambda X: float(np.var(X.mean(0) / np.maximum(X.std(0, ddof=1), 1e-9), ddof=1))
    book_daily = daily_series(T, "usd", all_days)
    return {"n_sessions": dict(n_sess), "book": "stored run atlas_fresh_fixed (tools/edge_health.py's ATLAS book), built " + str(built),
            "scenarios": sc, "missed": miss, "replica_agreement": agree, "neighbourhood": neigh,
            "cloud": cloud_summary(cloud, neigh[0]), "n_cloud": N_CLOUD,
            "pbo_all": pbo_cscv(Mx, 16), "pbo_2026": pbo_cscv(Mx[is26], 8),
            "pbo_cloud_all": pbo_cscv(Mc, 16), "pbo_cloud_2026": pbo_cscv(Mc[is26], 8),
            "dsr_all": dsr_block(book_daily, Mx.shape[1], srv(Mx)), "dsr_2026": dsr_block(book_daily[is26], Mx.shape[1], srv(Mx[is26])),
            "n_variants": int(Mx.shape[1]), "delay_bar": "1 bar = 5 minutes (kit 5m bars; the replica re-walks the stored entry / stop / target)",
            "trades": [{k: t[k] for k in ("day", "entry_t", "dir", "qty", "usd", "r", "exit", "risk_pts", "member")} for t in T]}


# ------------------------------------------------------------------ ATLAS member SR: entry-side neighbourhood (its own generator)
SR_LIVE = {"lv": "all_or", "depth": 0.0, "W": 4, "conf": "close", "disp": 0.3, "idm": True, "entry": "mkt"}
SR_SIM = {"min_rr": 1.5, "tg": 2.0, "win": "ny12", "maxpd": 1, "max_stop": 80.0}


def sr_trades(SR, d, g, sim, cache):
    key = json.dumps(g, sort_keys=True) + str(sim["min_rr"])
    if key not in cache:
        c = SR.gen_reclaim(d, **g)
        oc = SR.outcomes(d, c, min_rr=sim["min_rr"])
        oc.sort(key=lambda x: x["k0"])
        cache[key] = oc
    T = SR.select(d, cache[key], (sim["tg"], None, None, True), sim["win"], sim["maxpd"], sim["max_stop"])
    out = []
    for x, r in T:
        q = int(ATLAS_USD // ((x["risk"] + TICK) * PV + ATLAS_COMM))
        if q <= 0:
            continue
        out.append({"day": d["days"][x["s"]], "usd": q * (r[0] * PV - ATLAS_COMM), "qty": float(q)})
    return out


def sr_main():
    from tools import second_sr as SR
    SR.TGTS = tuple(sorted(set(SR.TGTS) | {1.6, 1.8, 2.2, 2.4}, key=str))
    d = SR.data()
    days = [x for x in d["days"] if x >= "2021-11-02"]
    n_sess = sessions_by_period(days)
    cache, rows = {}, []
    var = [("live", SR_LIVE, SR_SIM)]
    for k, vals in (("disp", (0.24, 0.27, 0.33, 0.36)), ("W", (3, 5))):
        for v in vals:
            var.append((f"{k}={v:g}", {**SR_LIVE, k: v}, SR_SIM))
    # min_rr is not varied: with SR's fixed 2R target it changes nothing (checked: all four variants = live)
    for k, vals in (("tg", (1.6, 1.8, 2.2, 2.4)), ("max_stop", (64.0, 72.0, 88.0, 96.0))):
        for v in vals:
            var.append((f"{k}={v:g}", SR_LIVE, {**SR_SIM, k: v}))
    for lab, g, sim in var:
        T = sr_trades(SR, d, g, sim, cache)
        st = by_period(T, "usd", n_sess)
        rows.append({"variant": lab, **{p: st[p] for p in PERIODS}})
        log("SR", lab, [st[p]["net_usd"] for p in PERIODS])
    return {"member": "SR (NY reclaim)", "data_last_day": d["days"][-1], "n_sessions": dict(n_sess), "neighbourhood": rows,
            "note": "depth 0.0 cannot be scaled by +-10/20%; min_rr does nothing with the fixed 2R target; the 15-minute check thresholds are covered by the ATLAS replay"}


# ------------------------------------------------------------------ ATLAS member MD: entry-side neighbourhood (its own generator)
MD_GEN_LIVE = {"tf": 5, "osc": "line", "lv": "all", "W": 24, "LB": 48}
MD_SIM_LIVE = {"ent": "mkt", "tgt": "vix", "be": None, "tc": True}


def md_trades(MD, X, gen, depth, cache):
    key = json.dumps(gen, sort_keys=True)
    if key not in cache:
        cands = MD.md_cands(X, **gen)
        cache[key] = (cands, [MD.sim_x(X, z, MD_SIM_LIVE) for z in cands])
    cands, outs = cache[key]
    T = MD.greedy(X, cands, outs, "lon_ny", 1, MD.md_filter({"depth": depth, "reg": "none"}))
    out = []
    for z, r in T:
        q = int(ATLAS_USD // ((r["risk"] + TICK) * PV + ATLAS_COMM))
        if q <= 0:
            continue
        out.append({"day": X.dates[X.Xday[r["x0"]]], "entry_t": int(X.Xt[r["x0"]]), "usd": q * (r["pts"] * PV - ATLAS_COMM), "qty": float(q)})
    return out


def md_main():
    from tools import second_md as MD
    X = MD.ctx_full()
    days = [x for x in X.dates if x >= "2021-10-19"]
    n_sess = sessions_by_period(days)
    cache, rows = {}, []
    var = [("live", MD_GEN_LIVE, 0.5)]
    for k, vals in (("W", (19, 22, 26, 29)), ("LB", (38, 43, 53, 58))):
        for v in vals:
            var.append((f"{k}={v:g}", {**MD_GEN_LIVE, k: v}, 0.5))
    for v in (0.4, 0.45, 0.55, 0.6):
        var.append((f"depth={v:g}", MD_GEN_LIVE, v))
    stored = {t["entry_t"] for t in json.load(open(os.path.join(ROOT, "research", "second", "md_best.json"), encoding="utf-8"))["trades"]}
    for lab, g, dep in var:
        T = md_trades(MD, X, g, dep, cache)
        st = by_period(T, "usd", n_sess)
        row = {"variant": lab, **{p: st[p] for p in PERIODS}}
        if lab == "live":
            mine = {t["entry_t"] for t in T if t["day"] <= "2026-10-16"}
            row["repro"] = {"mine_to_oct16": len(mine), "stored": len(stored), "matched": len(mine & stored)}
        rows.append(row)
        log("MD", lab, [st[p]["net_usd"] for p in PERIODS])
    return {"member": "MD (MACD divergence at a sweep)", "data_last_day": days[-1], "n_sessions": dict(n_sess), "neighbourhood": rows,
            "note": "the 2026 trade path of the stored MD rows used 1m bars; this re-run is the generator's own 5m path"}


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    new = {}
    if which in ("lit", "all"):
        new["LIT"] = lit_main()
    if which in ("atlas", "all"):
        new["ATLAS"] = atlas_main()
    if which in ("sr", "all"):
        new["ATLAS_SR"] = sr_main()
    if which in ("md", "all"):
        new["ATLAS_MD"] = md_main()
    out = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}     # re-read: parts may run side by side
    out.update(new)
    out["built"] = pd.Timestamp.now("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    json.dump(out, open(OUT, "w", encoding="utf-8"), separators=(",", ":"))
    log("wrote", OUT)
