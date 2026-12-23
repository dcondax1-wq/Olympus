"""s-ibext-fwd part 2: SELECTION BIAS. s-ibext = the best of d-playbook's 300 setup x context cells (+ a news skip).
d-playbook's data ran to 2026-12-22, so no period was out of sample when the cell was picked. Research only, no orders.

    python -X utf8 research/foundry/s-ibext-fwd/selection.py            # ~10 min on 4 CPUs -> selection.json
    python -X utf8 research/foundry/s-ibext-fwd/selection.py --quick    # small draws (smoke)

Needs night-1223-d-playbook's folder research/discretion/d-playbook/ (trades.csv.gz, cells.csv, run.py): fetched from that branch,
NOT committed here (it lands with d-playbook). Nothing in it is changed.

A. CG-1 on every eligible playbook cell (224): the same six checks s-ibext passed, at $250 risk. Neighbours = target 1.5R / 2.5R
   (the only neighbour that exists for every setup); ES = the same setup x context on ES 5m (2025-04-14..), d-playbook's own code.
B. Random-entry worlds: every playbook signal gets a random side (or a random day, same time of day, +-20 days), all 300 cells
   are rebuilt exactly like d-playbook (gapdir / es bins follow the new side), and the cell d-playbook's way of picking would pick
   is kept. How good does the best of 300 look when nothing has an edge? How often does it pass CG-1?
C. White's Reality Check + Hansen SPA (stationary bootstrap of days, mean block 10) over the 300 cells' daily $ (+ s-ibext itself).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

PB_DIR = os.path.join(ROOT, "research", "discretion", "d-playbook")
IBX = os.path.join(ROOT, "research", "foundry", "s-ibext")
A0, A1, B0, B1 = "2021-10-18", "2025-12-31", "2026-01-01", "2026-12-22"
WIN = {"2021-25": (A0, A1), "2026H1": ("2026-01-01", "2026-06-30"), "Jul1-Oct16": ("2026-07-01", "2026-10-16"),
       "2026_all": (B0, B1)}
COMM, SEED = 1.90, 7


def load_pb():
    spec = importlib.util.spec_from_file_location("pb_run", os.path.join(PB_DIR, "run.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


P = load_pb()


# ------------------------------------------------------------------------------------------------ signals from trades
def to_signals(tr, pv):
    """one signal per playbook trade (exact: RETEST is a limit at the level, everything else a market at entry_t)."""
    s = pd.DataFrame({"time": tr["entry_t"].astype(np.int64), "side": tr["side"].astype(int), "stop": tr["stop"].astype(float),
                      "target": tr["target"].astype(float)})
    rt = (tr["setup"] == "RETEST").to_numpy()
    lvl = (tr["target"].to_numpy(float) + 2 * tr["stop"].to_numpy(float)) / 3.0
    s["limit"] = np.where(rt, lvl, np.nan)
    s["limit_until"] = np.where(rt, tr["sig_t"].to_numpy(np.int64) + 300 + 12 * 300, 0)
    s.loc[rt, "time"] = tr.loc[rt, "sig_t"].to_numpy(np.int64) + 300
    s["q250"] = tr["qty250"].to_numpy(float)
    return s


def sim_ids(sig, sym, pv, tgt_k=None):
    """simulate every signal independently (as d-playbook did); returns usd250 / usd1 / r aligned to sig rows (NaN = no fill)."""
    s = sig.copy()
    if tgt_k is not None:
        ref = (s["target"] + 2 * s["stop"]) / 3.0
        s["target"] = ref + (ref - s["stop"]) * tgt_k
    s["qty"] = np.arange(1, len(s) + 1, dtype=float)              # id rides in qty; $ recomputed from pts below
    cols = ["time", "side", "stop", "target", "qty"] + (["limit", "limit_until"] if s["limit"].notna().any() else [])
    lim = s[s["limit"].notna()]
    mk = s[s["limit"].isna()]
    out = []
    if len(mk):
        out.append(H.simulate(mk[["time", "side", "stop", "target", "qty"]], sym, eod_mod=955))
    if len(lim):
        out.append(H.simulate(lim[cols], sym, eod_mod=955))
    tr = pd.concat(out, ignore_index=True)
    k = tr["qty"].to_numpy(int) - 1
    n = len(s)
    pts = np.full(n, np.nan)
    rr = np.full(n, np.nan)
    pts[k] = tr["pts"].to_numpy(float)
    rr[k] = tr["r"].to_numpy(float)
    q = s["q250"].to_numpy(float)
    return {"usd250": (pts * pv - COMM) * q, "usd1": pts * pv - COMM, "r": rr}


# ------------------------------------------------------------------------------------------------ cell metrics
def windows(day, x):
    out = {}
    for k, (a, z) in WIN.items():
        m = (day >= pd.Timestamp(a)) & (day <= pd.Timestamp(z))
        out[k] = float(np.nansum(x[m]))
    return out


CAL = None


def calendar():
    global CAL
    if CAL is None:
        b = H.load_bars("NQ", "5m")
        d = pd.Index(sorted(set(b["day"])))
        CAL = d[(d >= pd.Timestamp(A0)) & (d <= pd.Timestamp(B1))]
    return CAL


def daily(day, x, end=H.END):
    s = pd.Series(x, index=day).groupby(level=0).sum()
    cal = calendar()
    cal = cal[cal <= pd.Timestamp(end)]
    return s.reindex(cal, fill_value=0.0)


def month_share(day, x):
    m = day <= pd.Timestamp(H.END)
    s = pd.Series(x[m], index=day[m]).groupby(day[m].to_period("M")).sum()
    tot = s.sum()
    return float(s.max() / tot) if tot > 0 else None


def cheap_cg1(day, x):
    """CG-1 items 1, 3, 6 (no simulator needed)."""
    w = windows(day, x)
    dsr = H.deflated_sharpe(daily(day, x), 1)["dsr"]
    ms = month_share(day, x)
    ok1 = all(v > 0 for v in w.values())
    ok3 = bool(np.isfinite(dsr) and dsr >= 0.95)
    ok6 = ms is not None and ms <= 0.40
    return {"win": {k: round(v, 0) for k, v in w.items()}, "dsr": None if not np.isfinite(dsr) else round(float(dsr), 4),
            "month_share": None if ms is None else round(ms, 3), "ok1": ok1, "ok3": ok3, "ok6": ok6}


def cell_masks(tr):
    """(setup, context, bin) -> boolean mask over trade rows, exactly d-playbook's 300 cells ('na' bins skipped)."""
    out = {}
    for setup in sorted(tr["setup"].unique()):
        ms = (tr["setup"] == setup).to_numpy()
        for ctx in P.CTX:
            col = tr[ctx].to_numpy()
            for val in sorted(set(col[ms])):
                if val == "na":
                    continue
                out[(setup, ctx, val)] = ms & (col == val)
    return out


def pb_stats(per, r, usd1, usd250, mask):
    """d-playbook's per-cell numbers -> eligible, good_both, minR, p_good."""
    rec = {}
    for p in ("A", "B"):
        m = mask & (per == p) & np.isfinite(r)
        x, u = r[m], usd1[m]
        rec[f"n_{p}"] = int(m.sum())
        rec[f"avgR_{p}"] = float(x.mean()) if len(x) else np.nan
        rec[f"PF_{p}"] = P.pf(u) if len(x) else np.nan
        rec[f"p_{p}"] = P.p_mean(x, 1)
        rec[f"usd250_{p}"] = float(np.nansum(usd250[m]))
    rec["eligible"] = rec["n_A"] >= P.MIN_A and rec["n_B"] >= P.MIN_B
    rec["good_both"] = bool(rec["eligible"] and rec["avgR_A"] > 0 and rec["avgR_B"] > 0 and rec["PF_A"] >= 1.15 and rec["PF_B"] >= 1.15)
    rec["minR"] = min(rec["avgR_A"], rec["avgR_B"])
    rec["p_good"] = max(rec["p_A"], rec["p_B"])
    return rec


# ------------------------------------------------------------------------------------------------ A. CG-1 on every cell
def es_trades():
    """d-playbook's own build/signals/tag on ES 5m (H.load_bars('NQ') pointed at ES while its build() runs)."""
    orig = H.load_bars
    H.load_bars = lambda sym="NQ", tf="5m": orig("ES" if sym == "NQ" else sym, tf)
    try:
        b, d = P.build()
    finally:
        H.load_bars = orig
    sig = P.signals(b, d)
    sig = sig.reset_index(drop=True)
    s = sig.copy()
    s["qty"] = np.arange(1, len(s) + 1, dtype=float)
    lim = s[s["limit"].notna()] if "limit" in s else s.iloc[:0]
    mk = s[s["limit"].isna()] if "limit" in s else s
    parts = [H.simulate(mk[["time", "side", "stop", "target", "qty"]], "ES", eod_mod=955)]
    if len(lim):
        parts.append(H.simulate(lim[["time", "side", "stop", "target", "qty", "limit", "limit_until"]], "ES", eod_mod=955))
    tr = pd.concat(parts, ignore_index=True)
    k = tr["qty"].to_numpy(int) - 1
    tr["setup"] = sig["setup"].to_numpy()[k]
    tr["sig_t"] = sig["sig_t"].to_numpy()[k]
    tr["et"] = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    q = np.clip(np.floor(250.0 / (tr["risk_pts"] * 5.0)), 1, 40)
    tr["usd250"] = (tr["pts"] * 5.0 - COMM) * q
    tr = P.tag(tr, d, P.es_map())
    return tr


def placebo_cell(args):
    key, sig, n = args
    kw = {"eod_mod": 955}
    s = sig[["time", "side", "stop", "target", "qty", "limit", "limit_until"]].copy()
    ps = H.placebo(s, "NQ", n, "direction", sim_kw=kw)["p"]
    pt = H.placebo(s, "NQ", n, "time", sim_kw=kw)["p"]
    return key, ps, pt


def part_a(tr, sig, base, n_plac):
    day = pd.to_datetime(tr["day"]).to_numpy()
    day = pd.DatetimeIndex(day)
    per = tr["period"].to_numpy()
    masks = cell_masks(tr)
    nb = {k: sim_ids(sig, "NQ", 2.0, tgt_k=k)["usd250"] for k in (1.5, 2.5)}
    est = es_trades()
    es_masks = cell_masks(est)
    rows = []
    for key, m in masks.items():
        st = pb_stats(per, base["r"], base["usd1"], base["usd250"], m)
        if not st["eligible"]:
            continue
        c = cheap_cg1(day[m], base["usd250"][m])
        a21 = (day >= pd.Timestamp(A0)) & (day <= pd.Timestamp(A1))
        n15, n25 = float(np.nansum(nb[1.5][m & a21])), float(np.nansum(nb[2.5][m & a21]))
        em = es_masks.get(key)
        es_net = float(est["usd250"].to_numpy()[em].sum()) if em is not None else None
        rows.append({"setup": key[0], "context": key[1], "bin": key[2], "n_A": st["n_A"], "n_B": st["n_B"],
                     "minR": round(st["minR"], 3), "p_good": round(st["p_good"], 4), "good_both": st["good_both"], **c,
                     "nb_1.5R": round(n15, 0), "nb_2.5R": round(n25, 0), "ok5": n15 > 0 and n25 > 0,
                     "es_net": None if es_net is None else round(es_net, 0), "ok4": es_net is not None and es_net > 0})
    df = pd.DataFrame(rows)
    df["pre"] = df.ok1 & df.ok3 & df.ok4 & df.ok5 & df.ok6
    jobs = []
    for i, r in df[df.pre].iterrows():
        m = masks[(r.setup, r.context, r.bin)]
        s = sig[m].copy()
        s["qty"] = s["q250"]
        jobs.append(((r.setup, r.context, r.bin), s, n_plac))
    pl = {}
    with ProcessPoolExecutor(4) as ex:
        for key, ps, pt in ex.map(placebo_cell, jobs):
            pl[key] = (ps, pt)
    df["placebo_side"] = [pl.get((r.setup, r.context, r.bin), (None, None))[0] for r in df.itertuples()]
    df["placebo_time"] = [pl.get((r.setup, r.context, r.bin), (None, None))[1] for r in df.itertuples()]
    df["ok2"] = [bool(a is not None and a <= 0.05 and b <= 0.05) for a, b in zip(df.placebo_side, df.placebo_time)]
    df["cg1"] = df.pre & df.ok2
    return df


# ------------------------------------------------------------------------------------------------ B. random-entry worlds
_W = {}


def _init_world(tr, sig):
    T, O, *_ = H.arrays("NQ")
    times = sig["time"].to_numpy(np.int64)
    ii = np.clip(np.searchsorted(T, times), 0, len(T) - 1)
    ref = O[ii]
    _W.update(tr=tr, sig=sig, ref=ref, times=times, ii=ii, T=T,
              stop_pts=np.abs(ref - sig["stop"].to_numpy(float)), tgt_pts=np.abs(sig["target"].to_numpy(float) - ref),
              per=tr["period"].to_numpy(), day=pd.DatetimeIndex(pd.to_datetime(tr["day"])),
              rth=H.load_bars("NQ", "5m")["rth"].to_numpy(), masks0=None)


def _world(seed, mode, k_tgt=2.0):
    W = _W
    rng = np.random.default_rng(seed)
    n = len(W["sig"])
    side0 = W["sig"]["side"].to_numpy(int)
    times = W["times"].copy()
    if mode == "side":
        side = rng.choice([-1, 1], n)
    else:
        side = side0.copy()
        T, ii, rth = W["T"], W["ii"], W["rth"]
        j = ii.copy()
        todo = np.ones(n, bool)
        for _ in range(12):
            k = rng.integers(1, 21, todo.sum()) * rng.choice([-1, 1], todo.sum())
            cand = np.clip(np.searchsorted(T, times[todo] + k * 86400), 0, len(T) - 2)
            ok = (np.abs(T[cand] - (times[todo] + k * 86400)) <= 600) & (rth[cand] == rth[ii[todo]])
            idx = np.flatnonzero(todo)
            j[idx[ok]] = cand[ok]
            todo[idx[ok]] = False
            if not todo.any():
                break
        times = T[j]
    s = pd.DataFrame({"time": times, "side": side, "stop_pts": W["stop_pts"],
                      "target_pts": W["tgt_pts"] * (k_tgt / 2.0), "qty": np.arange(1, n + 1, dtype=float)})
    t = H.simulate(s, "NQ", eod_mod=955)
    k = t["qty"].to_numpy(int) - 1
    pts = np.full(n, np.nan)
    rr = np.full(n, np.nan)
    dd = np.full(n, np.datetime64("NaT", "ns"))
    pts[k], rr[k] = t["pts"].to_numpy(float), t["r"].to_numpy(float)
    dd[k] = pd.to_datetime(t["day"]).to_numpy()
    q = W["sig"]["q250"].to_numpy(float)
    return side, {"usd250": (pts * 2.0 - COMM) * q, "usd1": pts * 2.0 - COMM, "r": rr, "day": pd.DatetimeIndex(dd)}


def relabel(tr, side):
    """gapdir / es bins follow the trade's (new) side, as d-playbook's tag() defines them."""
    t = tr[["setup"] + P.CTX].copy()
    flip = side != tr["side"].to_numpy(int)
    for c in ("gapdir", "es"):
        v = t[c].to_numpy(object).copy()
        w, a = (v == "with") & flip, (v == "against") & flip
        v[w], v[a] = "against", "with"
        t[c] = v
    return t


def world_job(args):
    seed, mode, n_plac = args
    W = _W
    side, res = _world(seed, mode)
    t = relabel(W["tr"], side)
    masks = cell_masks(t)
    per = np.where(res["day"] <= pd.Timestamp(A1), "A", "B")
    recs = []
    for key, m in masks.items():
        st = pb_stats(per, res["r"], res["usd1"], res["usd250"], m)
        if st["eligible"]:
            recs.append((key, st))
    good = [x for x in recs if x[1]["good_both"]]
    n_good = len(good)
    pg = np.array([x[1]["p_good"] for x in recs])
    n_bh = int(P.bh(pg, P.Q_BH).sum()) if len(pg) else 0
    pick_pool = good if good else recs
    best = max(pick_pool, key=lambda x: x[1]["minR"])                      # d-playbook's best10 ranking (good_both by minR)
    best_p = min(recs, key=lambda x: x[1]["p_good"])                        # lowest p (how s-ibext's cell also stood out)
    out = {"seed": seed, "mode": mode, "n_good": n_good, "n_bh": n_bh, "best_minR": best[1]["minR"], "min_p": best_p[1]["p_good"],
           "best_key": list(best[0])}
    # CG-1 on the picked cell (items 1, 3, 6 here; 5 = target neighbours in the same world; 2 = placebo on the picked cell)
    for tag_, (key, st) in (("pick", best), ("pick_p", best_p)):
        m = masks[key] & np.isfinite(res["usd250"])
        c = cheap_cg1(res["day"][m], res["usd250"][m])
        out[tag_] = {"key": list(key), "minR": round(st["minR"], 3), "p_good": round(st["p_good"], 4),
                     "usd250_A": round(st["usd250_A"], 0), "usd250_B": round(st["usd250_B"], 0), **c}
        ok = c["ok1"] and c["ok3"] and c["ok6"]
        out[tag_]["cheap_ok"] = ok
        out[tag_]["cg1_noES"] = False
        if ok and n_plac:
            nbok = True
            for kt in (1.5, 2.5):
                _, r2 = _world(seed, mode, k_tgt=kt)
                a21 = (r2["day"] >= pd.Timestamp(A0)) & (r2["day"] <= pd.Timestamp(A1))
                nbok &= float(np.nansum(r2["usd250"][masks[key] & a21])) > 0
            out[tag_]["ok5"] = nbok
            if nbok:
                idx = np.flatnonzero(masks[key])
                tt = W["times"][idx] if mode == "side" else _moved_times(seed)[idx]
                s = pd.DataFrame({"time": tt, "side": side[idx], "stop_pts": W["stop_pts"][idx],
                                  "target_pts": W["tgt_pts"][idx], "qty": W["sig"]["q250"].to_numpy(float)[idx]})
                ps = H.placebo(s, "NQ", n_plac, "direction", sim_kw={"eod_mod": 955})["p"]
                pt = H.placebo(s, "NQ", n_plac, "time", sim_kw={"eod_mod": 955})["p"]
                out[tag_]["placebo"] = [ps, pt]
                out[tag_]["cg1_noES"] = bool(ps <= 0.05 and pt <= 0.05)
    return out


def _moved_times(seed):
    W = _W
    rng = np.random.default_rng(seed)
    n = len(W["sig"])
    T, ii, rth, times = W["T"], W["ii"], W["rth"], W["times"]
    j = ii.copy()
    todo = np.ones(n, bool)
    for _ in range(12):
        k = rng.integers(1, 21, todo.sum()) * rng.choice([-1, 1], todo.sum())
        cand = np.clip(np.searchsorted(T, times[todo] + k * 86400), 0, len(T) - 2)
        ok = (np.abs(T[cand] - (times[todo] + k * 86400)) <= 600) & (rth[cand] == rth[ii[todo]])
        idx = np.flatnonzero(todo)
        j[idx[ok]] = cand[ok]
        todo[idx[ok]] = False
        if not todo.any():
            break
    return T[j]


def part_b(tr, sig, n_worlds, n_plac):
    jobs = [(SEED * 1000 + i, mode, n_plac) for mode in ("side", "time") for i in range(n_worlds)]
    with ProcessPoolExecutor(4, initializer=_init_world, initargs=(tr, sig)) as ex:
        res = list(ex.map(world_job, jobs, chunksize=4))
    return res


# ------------------------------------------------------------------------------------------------ C. Reality Check / SPA
def stationary_idx(T, B, mean_block, rng):
    p = 1.0 / mean_block
    idx = np.empty((B, T), np.int64)
    idx[:, 0] = rng.integers(0, T, B)
    jump = rng.random((B, T)) < p
    newi = rng.integers(0, T, (B, T))
    for t in range(1, T):
        idx[:, t] = np.where(jump[:, t], newi[:, t], (idx[:, t - 1] + 1) % T)
    return idx


def part_c(tr, base, ibext_daily, B, block=10):
    day = pd.DatetimeIndex(pd.to_datetime(tr["day"]))
    masks = cell_masks(tr)
    cal = calendar()
    keys = list(masks)
    X = np.zeros((len(cal), len(keys) + 1))
    for j, k in enumerate(keys):
        m = masks[k] & np.isfinite(base["usd250"])
        s = pd.Series(base["usd250"][m], index=day[m]).groupby(level=0).sum()
        X[:, j] = s.reindex(cal, fill_value=0.0).to_numpy()
    X[:, -1] = ibext_daily.reindex(cal, fill_value=0.0).to_numpy()
    keys = keys + [("s-ibext", "final", "news skip")]
    Tn = len(cal)
    mu = X.mean(0)
    sd = X.std(0, ddof=1)
    rng = np.random.default_rng(SEED)
    out = {}
    for nm, cols in (("300 cells", slice(0, len(keys) - 1)), ("300 cells + s-ibext", slice(0, len(keys)))):
        Xs, m_, s_ = X[:, cols], mu[cols], sd[cols]
        s_ = np.where(s_ > 0, s_, np.inf)
        V = np.sqrt(Tn) * m_.max()
        Vs = np.sqrt(Tn) * (m_ / s_).max()                    # studentised (SPA-style)
        thr = -np.sqrt(2 * np.log(np.log(Tn)) / Tn) * s_        # Hansen SPA_c recentering
        mc = np.where(m_ <= thr, m_, 0.0)                     # keep clearly-bad cells bad (Hansen 2005)
        cnt_rc = cnt_spa = cnt_st = 0
        best_null = []
        done = 0
        while done < B:
            bb = min(250, B - done)
            idx = stationary_idx(Tn, bb, block, rng)
            for r in range(bb):
                mb = Xs[idx[r]].mean(0)
                rc = np.sqrt(Tn) * (mb - m_).max()
                spa = np.sqrt(Tn) * ((mb - m_ + mc) / s_).max()
                st = np.sqrt(Tn) * ((mb - m_) / s_).max()
                cnt_rc += rc >= V
                cnt_spa += spa >= Vs
                cnt_st += st >= Vs
                best_null.append(st)
            done += bb
        bn = np.array(best_null)
        j_best = int(np.argmax(m_ / s_))
        own = lambda j: float(((bn >= np.sqrt(Tn) * m_[j] / s_[j]).sum() + 1) / (B + 1))
        out[nm] = {"days": Tn, "B": B, "mean_block": block, "best_cell": list(keys[j_best]),
                   "best_daily_usd": round(float(m_[j_best]), 2), "best_t": round(float(np.sqrt(Tn) * m_[j_best] / s_[j_best]), 2),
                   "p_rc_mean": round((cnt_rc + 1) / (B + 1), 4), "p_spa_c": round((cnt_spa + 1) / (B + 1), 4),
                   "p_rc_studentised": round((cnt_st + 1) / (B + 1), 4),
                   "null_max_t_p50_p95": [round(float(np.percentile(bn, 50)), 2), round(float(np.percentile(bn, 95)), 2)]}
        for nm2, kk in (("IB_EXT gapdir with", ("IB_EXT", "gapdir", "with")), ("s-ibext final", keys[-1])):
            if kk in keys[cols]:
                j = keys.index(kk)
                out[nm][f"{nm2}: t / naive p / best-of-set p"] = [
                    round(float(np.sqrt(Tn) * m_[j] / s_[j]), 2),
                    round(float(0.5 * math.erfc((np.sqrt(Tn) * m_[j] / s_[j]) / math.sqrt(2))), 4), round(own(j), 4)]
    return out


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    nw, npl, nb, npc = (20, 30, 300, 50) if a.quick else (400, 100, 2000, 200)
    tr = pd.read_csv(os.path.join(PB_DIR, "trades.csv.gz"))
    tr["day"] = pd.to_datetime(tr["day"])
    sig = to_signals(tr, 2.0)
    base = sim_ids(sig, "NQ", 2.0)
    rep = float(np.nanmax(np.abs(base["usd250"] - tr["usd250"].to_numpy(float))))
    print("reproduction max |usd250 diff| =", rep)
    out = {"lane": "s-ibext-fwd selection", "playbook_branch": "night-1223-d-playbook", "playbook_trades": int(len(tr)),
           "reproduction_max_abs_usd250_diff": round(rep, 4)}

    df = part_a(tr, sig, base, npc)
    df.to_csv(os.path.join(HERE, "cells_cg1.csv"), index=False)
    cnt = {k: int(df[k].sum()) for k in ("ok1", "ok2", "ok3", "ok4", "ok5", "ok6", "pre", "cg1", "good_both")}
    out["A_cg1_all_cells"] = {"eligible": int(len(df)), "pass_each": cnt,
                              "passing": df[df.cg1][["setup", "context", "bin", "minR", "p_good", "win", "dsr", "month_share",
                                                     "nb_1.5R", "nb_2.5R", "es_net", "placebo_side", "placebo_time"]].to_dict("records"),
                              "placebo_runs_per_cell": npc}
    print("A", cnt)

    ib = pd.read_csv(os.path.join(IBX, "trades_main.csv"))
    ib["day"] = pd.to_datetime(ib["day"])
    ibd = ib.groupby("day")["usd"].sum()
    out["C_reality_check"] = part_c(tr, base, ibd, nb)
    print("C", json.dumps(out["C_reality_check"], indent=1))

    res = part_b(tr, sig, nw, npl)
    summ = {}
    act = df[(df.setup == "IB_EXT") & (df.context == "gapdir") & (df.bin == "with")].iloc[0]
    act_good = int(df.good_both.sum())
    for mode in ("side", "time"):
        R = [r for r in res if r["mode"] == mode]
        bm = np.array([r["best_minR"] for r in R])
        mp = np.array([r["min_p"] for r in R])
        summ[mode] = {
            "worlds": len(R),
            "good_both_cells_mean_max": [round(float(np.mean([r["n_good"] for r in R])), 1), int(max(r["n_good"] for r in R))],
            "worlds_with_any_good_both": round(float(np.mean([r["n_good"] > 0 for r in R])), 3),
            "worlds_with_bh_confirmed": round(float(np.mean([r["n_bh"] > 0 for r in R])), 3),
            "best_minR_p50_p95": [round(float(np.percentile(bm, 50)), 3), round(float(np.percentile(bm, 95)), 3)],
            "p_best_minR_ge_actual_IBEXT": round(float(((bm >= act.minR).sum() + 1) / (len(R) + 1)), 4),
            "min_p_good_p50_p5": [round(float(np.percentile(mp, 50)), 4), round(float(np.percentile(mp, 5)), 4)],
            "p_min_p_le_actual_IBEXT": round(float(((mp <= act.p_good).sum() + 1) / (len(R) + 1)), 4),
            "pick_by_minR": {"cheap_cg1_(1,3,6)": round(float(np.mean([r["pick"]["cheap_ok"] for r in R])), 3),
                             "cg1_without_ES": round(float(np.mean([r["pick"]["cg1_noES"] for r in R])), 4),
                             "median_usd250_A_B": [float(np.median([r["pick"]["usd250_A"] for r in R])),
                                                   float(np.median([r["pick"]["usd250_B"] for r in R]))]},
            "pick_by_min_p": {"cheap_cg1_(1,3,6)": round(float(np.mean([r["pick_p"]["cheap_ok"] for r in R])), 3),
                              "cg1_without_ES": round(float(np.mean([r["pick_p"]["cg1_noES"] for r in R])), 4),
                              "median_usd250_A_B": [float(np.median([r["pick_p"]["usd250_A"] for r in R])),
                                                    float(np.median([r["pick_p"]["usd250_B"] for r in R]))]},
        }
    out["B_random_worlds"] = {"actual": {"good_both_cells": act_good, "IBEXT_minR": float(act.minR), "IBEXT_p_good": float(act.p_good)},
                              "summary": summ, "placebo_runs_on_pick": npl,
                              "worlds": [{k: v for k, v in r.items() if k in ("seed", "mode", "n_good", "n_bh", "best_minR", "min_p", "best_key")}
                                         for r in res]}
    print("B", json.dumps(summ, indent=1))
    json.dump(out, open(os.path.join(HERE, "selection.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
