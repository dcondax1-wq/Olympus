"""research/atomic/experiments.py -- Atomic Edge round 1 (2026-12-07 night): experiments A0-F on NQ 5m futures bars.

    python -X utf8 research/atomic/experiments.py            # ~1 min on 4 cores; writes results.json, the tables in RESULTS.md,
                                                             # atomic_registry.json and tools/web_public/omega/data/atomic.json
Research only: engine/ is imported read-only (LIT's levels, candidates and its own backtest), never edited; nothing live changes.
Pre-registration: the PREREG dict below was fixed before the first run; what was added or corrected after it is listed in
RESULTS.md "Honesty log". Env ATOMIC_NBOOT (default 2000) sets the bootstrap draws.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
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

OUT_JSON = os.path.join(HERE, "results.json")
OUT_REG = os.path.join(HERE, "atomic_registry.json")
OUT_MD = os.path.join(HERE, "RESULTS.md")
OUT_PUB = os.path.join(ROOT, "tools", "web_public", "omega", "data", "atomic.json")
NEWS = os.path.join(ROOT, "data", "news", "events.csv")
NB = int(os.environ.get("ATOMIC_NBOOT", "2000"))
LIT_BOOK_START = "2021-11-09"   # the 12-07 LIT book (research/kit/golden/mc_trades_1207) starts here; earlier = warm-up days

# Pre-registered (before the first run): primary outcome, thresholds, delays, gates, abstention conditions.
PREREG = {
    "level_classes": ["asia", "london", "pre", "ny", "pd", "pw", "pm"],     # LIT session boxes + previous day / week / month
    "sweep_depth_atr": 0.5,          # LIT's depth: the extreme runs >= 0.5 x 5m ATR past the level
    "reclaim_window_bars": 24,       # a reclaim (close back across the level) within 2 hours of the touch
    "fixed_hold_bars": 6,            # A2: the decision 30 minutes after the touch, whatever happened
    "primary_outcome": "fwd12",      # 1-hour forward return in the reversal direction, in pre-touch 5m ATRs
    "mde_atr": 0.05,                 # smallest effect worth trading: ~ one round trip ($2.90 = 1.45 pt) at a 25-30 pt ATR
    "mde_r": 0.10,
    "disp_atr": 0.8,                 # LIT's displacement body
    "disp_wait_bars": 12,            # B: wait up to 1 hour after the reclaim for the displacement bar
    "rr": 2.0,                       # structural trade: stop 1 tick beyond the extreme, target 2R, flat 15:55
    "delays_bars": [0, 1, 2, 3, 6, 9, 12],
    "stale_buckets_min": [0, 15, 30, 60, 10 ** 6],
    "abstain_conditions": ["vix<15", "vix15-20", "vix20-25", "vix>=25", "atrp_lo", "atrp_hi", "mon", "tue", "wed", "thu",
                           "fri", "news", "pre0930", "0930-11", "after11"],
    "abstain_pick_rule": "discovery: in-group mean R below the rest with BH q <= 0.10 (within C's discovery tests) AND "
                         "in-group net $ < 0; then the check half is read untouched",
    "verdict": "VALIDATED: discovery BH q <= 0.05 + check same sign p <= 0.10 + 2021-25 same sign; REJECTED: check sign "
               "flips (p <= 0.10) or neither 2026 half p <= 0.05 with both CIs inside +-2 x MDE; else INCONCLUSIVE",
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def jf(x):
    if isinstance(x, (np.floating, float)):
        return None if np.isnan(x) else round(float(x), 4)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


# ------------------------------------------------------------------ build
def build():
    from engine import lit
    B = A.Bars.from_kit("NQ")
    lm = json.load(open(os.path.join(ROOT, "live_model.json"), encoding="utf-8"))
    P = {**lit.DEFAULTS, **lm["lit"]}
    M = lit.Market(extra_boxes=P["extra_boxes"])
    # the kit bars and LIT's bars must be the same bars (indices are shared), and the ET minute must agree (DST check)
    assert M.n == B.n and np.array_equal(M.t, B.t), "kit bars != engine bars"
    assert np.array_equal(np.asarray(M.mod, np.int64), B.mod), "ET minute mismatch (DST)"
    assert len(M.days) == len(B.ds) and all(str(M.days[k][0]) == B.dkey[k] for k in range(len(B.ds)))
    assert np.allclose(M.atr, B.atr), "ATR != engine ATR"
    levels = []
    for k in range(len(M.days)):
        if "pdh" not in M.ctx[k]:
            continue
        for side, px, ki, nm, cls in M.levels(k):
            if cls in PREREG["level_classes"]:
                levels.append((k, side, float(px), int(ki), nm, cls))
    return B, M, P, lit, levels


def by_period(rows, key="day"):
    out = collections.defaultdict(list)
    for z in rows:
        p = A.period_of(z[key])
        if p:
            out[p].append(z)
    return out


def arr(rows, k):
    return np.array([np.nan if z.get(k) is None else z[k] for z in rows], float)


def strat(z):
    return z["stratum"] + "|" + ("daily" if z["cls"] in ("pd", "pw", "pm") else "sess")


# ------------------------------------------------------------------ A: sweep contribution
def placebo_levels(B, levels, seed=5):
    """Each real level moved by +-U(0.25, 0.75) daily ATR (random side), same day, same known bar: a level nobody watches."""
    rng = np.random.default_rng(seed)
    out = []
    for (k, side, p, ki, nm, cls) in levels:
        da = B.datr[k]
        if np.isnan(da):
            continue
        out.append((k, side, float(round((p + rng.choice((-1, 1)) * rng.uniform(0.25, 0.75) * da) / A.TICK) * A.TICK), ki,
                    "placebo_" + nm, cls))
    return out


def exp_A0(B, levels, ev1, L):
    """A0: sweep-reclaims (depth >= 0.5) at real levels (treated) vs at placebo levels (control), matched strata."""
    evp = A.label_events(B, A.level_touch_events(B, placebo_levels(B, levels), W=PREREG["reclaim_window_bars"], decision="reclaim"))
    real = [dict(z, real=True) for z in ev1 if z["depth"] >= PREREG["sweep_depth_atr"]]
    plac = [dict(z, real=False) for z in evp if z["depth"] >= PREREG["sweep_depth_atr"]]
    log("A0 real / placebo sweeps", len(real), len(plac))
    res = {}
    for per, rows in by_period(real + plac).items():
        treat = np.array([z["real"] for z in rows])
        st = np.array([strat(z) for z in rows])
        days = np.array([z["day"] for z in rows])
        cell = {"n_real": int(treat.sum()), "n_placebo": int((~treat).sum())}
        for y in ("fwd12", "sym", "tr_r"):
            L.tried()
            r = A.att(arr(rows, y), treat, st, days, NB)
            L.add("A0", f"A0.{y}", per, r, {"sym": "P(+1ATR first)", "tr_r": "R"}.get(y, "ATR"))
            cell[y] = r
            cell[y + "_placebo_mean"] = A.mean_ci(arr(rows, y)[~treat], days[~treat], NB)
        res[per] = cell
    return res


def exp_A(B, levels, L):
    res = {"A1": {}, "A2": {}}
    ev1 = A.label_events(B, A.level_touch_events(B, levels, W=PREREG["reclaim_window_bars"], decision="reclaim"))
    ev2 = A.label_events(B, A.level_touch_events(B, levels, decision="fixed", hold=PREREG["fixed_hold_bars"]))
    log("A events", len(ev1), len(ev2))
    for tag, ev in (("A1", ev1), ("A2", ev2)):
        P = by_period(ev)
        for per in A.PERIOD_ORDER:
            rows = P[per]
            if not rows:
                continue
            treat = arr(rows, "depth") >= PREREG["sweep_depth_atr"]
            st = np.array([strat(z) for z in rows])
            days = np.array([z["day"] for z in rows])
            cell = {"n_events": len(rows), "n_sweep": int(treat.sum()), "n_days": int(len(set(days)))}
            for y in ("fwd12", "fwd6", "fwd24", "sym", "tr_r", "usd12"):
                v = arr(rows, y)
                L.tried()
                r = A.att(v, treat, st, days, NB)
                unit = {"sym": "P(+1ATR first)", "tr_r": "R", "usd12": "$/micro"}.get(y, "ATR")
                L.add(tag, f"{tag}.{y}", per, r, unit)
                cell[y] = r
                # absolute levels (are sweeps profitable by themselves?)
                cell[y + "_sweep_mean"] = A.mean_ci(v[treat], days[treat], NB)
                cell[y + "_touch_mean"] = A.mean_ci(v[~treat], days[~treat], NB)
            # dose-response: fwd12 by depth bin
            dep = arr(rows, "depth")
            f12 = arr(rows, "fwd12")
            bins = [0, 0.1, 0.25, 0.5, 1.0, 1e9]
            cell["dose"] = [{"bin": f"{a:g}-{b:g}" if b < 1e8 else f">={a:g}", "n": int(((dep >= a) & (dep < b)).sum()),
                             "fwd12": jf(np.nanmean(f12[(dep >= a) & (dep < b)])) if ((dep >= a) & (dep < b)).any() else None}
                            for a, b in zip(bins[:-1], bins[1:])]
            res[tag][per] = cell
    return res, ev1


# ------------------------------------------------------------------ B: displacement
def disp_bar(B, z, wait):
    """First bar q in (ext, m + wait] with a body >= 0.8 x ATR in the reversal direction; 'dead' when the extreme breaks
    after the reclaim before it. Returns (q or None, why)."""
    d, ee, m = z["dir"], z["ext_i"], z["known_i"]
    fb = B.flat_bar(m)
    last = min(m + wait, fb - 1)
    for q in range(ee + 1, last + 1):
        if q > m:
            lo_d = B.l[q] if d == 1 else -B.h[q]
            if lo_d < z["ext"] * d:
                return None, "dead"
        if d * (B.c[q] - B.o[q]) >= PREREG["disp_atr"] * B.atr[q]:
            return q, ("before" if q <= m else "after")
    return None, "none"


def exp_B(B, ev1, L):
    sw = [z for z in ev1 if z["depth"] >= PREREG["sweep_depth_atr"]]
    rows = []
    for z in sw:
        d, m = z["dir"], z["known_i"]
        e0 = m + 1
        stop = z["ext"] - d * A.TICK
        risk0 = (B.o[e0] - stop) * d
        if not (A.STOP_RANGE[0] <= risk0 <= A.STOP_RANGE[1]):
            continue
        tgt = B.o[e0] + d * PREREG["rr"] * risk0
        t0 = A.barrier(B, e0, d, stop, tgt)
        if t0 is None:
            continue
        q, why = disp_bar(B, z, PREREG["disp_wait_bars"])
        t1, e1 = None, None
        if why == "before":
            t1, e1 = t0, e0
        elif why == "after":
            e1 = q + 1
            if e1 <= B.flat_bar(m):
                t1 = A.barrier(B, e1, d, stop, tgt)
        rows.append({"day": z["day"], "why": why, "r0": t0["r"], "usd0": t0["usd"], "mfe0": t0["mfe_r"], "mae0": t0["mae_r"],
                     "r1": t1["r"] if t1 else 0.0, "usd1": t1["usd"] if t1 else 0.0, "traded1": t1 is not None,
                     "mfe1": t1["mfe_r"] if t1 else np.nan, "mae1": t1["mae_r"] if t1 else np.nan,
                     "gap_pts": float(d * (B.o[e1] - B.o[e0])) if (t1 is not None and e1 != e0) else (0.0 if t1 else np.nan),
                     "gap_atr": float(d * (B.o[e1] - B.o[e0]) / z["unit"]) if (t1 is not None and e1 != e0) else (0.0 if t1 else np.nan),
                     "delay_min": int((e1 - e0) * 5) if t1 is not None else None})
    log("B rows", len(rows))
    res = {}
    for per, R in by_period(rows).items():
        days = np.array([z["day"] for z in R])
        r0, r1, u0, u1 = arr(R, "r0"), arr(R, "r1"), arr(R, "usd0"), arr(R, "usd1")
        tr1 = np.array([z["traded1"] for z in R])
        aft = np.array([z["why"] == "after" for z in R]) & tr1
        cell = {"n_events": len(R), "n_days": int(len(set(days))),
                "why": dict(collections.Counter(z["why"] for z in R))}
        L.tried(3)
        cell["B1_r"] = A.mean_ci(r1 - r0, days, NB)
        L.add("B", "B1.paired_R(E1-E0)", per, cell["B1_r"], "R/event")
        cell["B2_usd"] = A.mean_ci(u1 - u0, days, NB)
        L.add("B", "B2.paired_usd(E1-E0)", per, cell["B2_usd"], "$/micro/event")
        cell["B3_timing_r"] = A.mean_ci((r1 - r0)[aft], days[aft], NB)
        L.add("B", "B3.timing_R(after-disp)", per, cell["B3_timing_r"], "R/trade")
        # where B1 comes from (descriptive, no test: the classes use what happened later): per-event contribution
        # of the late entries (r1 - r0) and of the skipped events (0 - r0) for no displacement / stop first
        n = len(R)
        dec = {}
        why = np.array([z["why"] for z in R])
        for cls, msk in (("before", why == "before"), ("after", (why == "after") & tr1), ("after_no_fill", (why == "after") & ~tr1),
                         ("none", why == "none"), ("dead", why == "dead")):
            dec[cls] = {"n": int(msk.sum()), "mean_e0_r": jf(r0[msk].mean()) if msk.any() else None,
                        "per_event_contrib_r": jf((r1 - r0)[msk].sum() / n) if msk.any() else 0.0}
        cell["decomp"] = dec
        cell["gap_pts_after"] = jf(np.nanmean(arr(R, "gap_pts")[aft])) if aft.any() else None
        cell["gap_atr_after"] = jf(np.nanmean(arr(R, "gap_atr")[aft])) if aft.any() else None
        cell["delay_min_after"] = jf(np.mean([z["delay_min"] for z, a in zip(R, aft) if a])) if aft.any() else None
        months = max(1.0, (pd.Timestamp(str(max(days))) - pd.Timestamp(str(min(days)))).days / 30.44)
        cell["E0"] = {"trades": int(len(R)), "mean_r": jf(r0.mean()), "usd_trade": jf(u0.mean()), "usd_month": jf(u0.sum() / months),
                      "win": jf((r0 > 0).mean()), "mfe_r": jf(np.nanmean(arr(R, "mfe0"))), "mae_r": jf(np.nanmean(arr(R, "mae0")))}
        cell["E1"] = {"trades": int(tr1.sum()), "mean_r": jf(r1[tr1].mean()) if tr1.any() else None,
                      "usd_trade": jf(u1[tr1].mean()) if tr1.any() else None, "usd_month": jf(u1.sum() / months),
                      "win": jf((r1[tr1] > 0).mean()) if tr1.any() else None,
                      "mfe_r": jf(np.nanmean(arr(R, "mfe1")[tr1])) if tr1.any() else None,
                      "mae_r": jf(np.nanmean(arr(R, "mae1")[tr1])) if tr1.any() else None}
        res[per] = cell
    return res


# ------------------------------------------------------------------ C: abstention on LIT's own trades
def news_days():
    if not os.path.exists(NEWS):
        return set()
    n = pd.read_csv(NEWS)
    tier1 = n["event"].str.contains("CPI|Non-Farm Payrolls|FOMC rate decision|PPI", regex=True) & (n["impact"] == "high")
    tier1 &= ~n["event"].str.contains("ADP", regex=False)
    return set(n.loc[tier1, "date"].astype(str))


def lit_trades(B, M, P, lit):
    C = lit.candidates(M, ref=P["ref"])
    B1 = lit.bars_1m(M) if P["tf"] == "1m" else None
    T = lit.run_x(M, C, P, None, B1=B1, B5=lit.bars_5m(M))
    T = [{k: (v.item() if hasattr(v, "item") else v) for k, v in t.items() if not k.startswith("_")} for t in T]
    T = [t for t in T if t["day"] >= LIT_BOOK_START]
    return T, C


def cond_flags(B, M, t, nd):
    k = int(B.day_of[t["i"]])
    vix = M.ctx[k].get("vix")
    p = B.datr_pct[k]
    et = pd.Timestamp(t["entry_t"], unit="s", tz="UTC").tz_convert(A.ET)
    mod = et.hour * 60 + et.minute
    dow = int(B.dow[k])
    f = {"vix<15": vix is not None and vix < 15, "vix15-20": vix is not None and 15 <= vix < 20,
         "vix20-25": vix is not None and 20 <= vix < 25, "vix>=25": vix is not None and vix >= 25,
         "atrp_lo": (not np.isnan(p)) and p < 1 / 3, "atrp_hi": (not np.isnan(p)) and p >= 2 / 3,
         "mon": dow == 0, "tue": dow == 1, "wed": dow == 2, "thu": dow == 3, "fri": dow == 4,
         "news": t["day"] in nd, "pre0930": mod < 570, "0930-11": 570 <= mod < 660, "after11": mod >= 660}
    # every condition is known before the entry: VIX = prior close, ATR pct = prior days, weekday / news = calendar,
    # time = the entry clock
    A.need(int(B.ds[k]) - 1, int(t["i"]), "C conditions")
    return f


def exp_C(B, M, P, lit, L):
    T, C = lit_trades(B, M, P, lit)
    nd = news_days()
    for t in T:
        t["r_adj"] = (t["pnl"] - 0.5 * t["qty"]) / max(t["risk_usd"], 1e-9)       # $1.40 -> $1.90 commission
        t["usd_micro"] = t["pnl"] / t["qty"] - 0.5
        t["usd_base"] = t["pnl"] - 0.5 * t["qty"]
        t["flags"] = cond_flags(B, M, t, nd)
    log("C trades", len(T))
    P_ = by_period(T)
    res = {"n": {p: len(v) for p, v in P_.items()}, "conds": {}}
    for c in PREREG["abstain_conditions"]:
        res["conds"][c] = {}
        for per in A.PERIOD_ORDER:
            R = P_[per]
            g = np.array([t["flags"][c] for t in R])
            y = arr(R, "r_adj")
            days = np.array([t["day"] for t in R])
            L.tried()
            r = A.diff_ci(y, g, days, NB)
            row = L.add("C", f"C.{c}", per, r, "R (in - out)")
            ub = arr(R, "usd_base")
            res["conds"][c][per] = {"n_in": int(g.sum()), "n_out": int((~g).sum()),
                                    "r_in": jf(y[g].mean()) if g.any() else None, "r_out": jf(y[~g].mean()) if (~g).any() else None,
                                    "usd_in_base": jf(ub[g].sum()), "skip_delta_usd_base": jf(-ub[g].sum()), "test": r}
    res["base"] = {per: {"n": len(P_[per]), "mean_r": jf(arr(P_[per], "r_adj").mean()),
                         "usd_base": jf(arr(P_[per], "usd_base").sum())} for per in A.PERIOD_ORDER}
    return res, T, C


def pick_C(res, tests):
    """The pre-registered pick: BH within C's discovery tests."""
    disc = [r for r in tests if r["exp"] == "C" and r["period"] == A.DISC]
    q = A.bh([np.nan if r.get("p") is None else r["p"] for r in disc])
    picks = []
    for r, qq in zip(disc, q):
        c = r["test"].split(".", 1)[1]
        cc = res["conds"][c][A.DISC]
        if r.get("effect") is not None and r["effect"] < 0 and not np.isnan(qq) and qq <= 0.10 and (cc["usd_in_base"] or 0) < 0:
            picks.append(c)
        cc["q_within_C"] = jf(qq)
    return picks


# ------------------------------------------------------------------ D: opportunity expiration
def delayed(B, d, e0, ext, stop, k, unit, rr):
    """Entry k bars after e0: dead (0 R) if the stop traded in e0..e-1; else fwd12 and the structural trade from e. A signal
    whose immediate (k = 0) risk is outside LIT's 8-80 point stop range is not a signal (None at every k)."""
    e = e0 + k
    r0 = (B.o[e0] - stop) * d
    if e > B.flat_bar(e0) or not (A.STOP_RANGE[0] <= r0 <= A.STOP_RANGE[1]):
        return None
    if k > 0:
        lo_d = (B.l[e0:e] if d == 1 else -B.h[e0:e])
        if (lo_d <= stop * d).any():
            return "dead"
    f = A.fwd(B, e, d, 12, unit)
    risk = (B.o[e] - stop) * d
    t = A.barrier(B, e, d, stop, B.o[e] + d * rr * risk) if risk > 0 else None
    if f is None or t is None:
        return None
    return {"fwd12": f["ret_u"], "r": t["r"], "usd": t["usd"]}


def decay_table(B, sig, L, tag):
    """sig: dicts day, dir, e0 (signal entry bar), ext (price), unit, stale_min."""
    out = {}
    for per, R in by_period(sig).items():
        days = np.array([z["day"] for z in R])
        cell = {"n": len(R), "n_days": int(len(set(days))), "delay": []}
        base_r = None
        res_k = {}
        for k in PREREG["delays_bars"]:
            fw, rr, alive = [], [], []
            for z in R:
                x = delayed(B, z["dir"], z["e0"], z["ext"], z["ext"] - z["dir"] * A.TICK, k, z["unit"], PREREG["rr"])
                if x is None:
                    fw.append(np.nan); rr.append(np.nan); alive.append(np.nan)
                elif x == "dead":
                    fw.append(np.nan); rr.append(0.0); alive.append(0.0)
                else:
                    fw.append(x["fwd12"]); rr.append(x["r"]); alive.append(1.0)
            fw, rr, alive = np.array(fw), np.array(rr), np.array(alive)
            res_k[k] = (fw, rr)
            L.tried()
            cell["delay"].append({"k_bars": k, "minutes": 5 * k, "alive": jf(np.nanmean(alive)), "fwd12": jf(np.nanmean(fw)),
                                  "r_per_signal": jf(np.nanmean(rr))})
        r0 = res_k[0][1]
        cell["n"] = int((~np.isnan(r0)).sum())       # signals with a valid immediate trade (stop 8-80 pts)
        for k in (3, 6, 12):
            rk = res_k[k][1]
            ok = ~np.isnan(r0) & ~np.isnan(rk)
            t = A.mean_ci((rk - r0)[ok], days[ok], NB)
            L.add("D", f"{tag}.delay{5 * k}m_minus_0", per, t, "R/signal")
            cell[f"delay{5 * k}_vs_0"] = t
        fw0 = res_k[0][0]
        st = np.array([z["stale_min"] for z in R], float)
        edges = PREREG["stale_buckets_min"]
        cell["stale"] = []
        for a, b in zip(edges[:-1], edges[1:]):
            inb = ((st > a) if a else (st >= 0)) & (st <= b) & ~np.isnan(r0)
            cell["stale"].append({"bucket": f"{a}-{b}" if b < 10 ** 5 else f">{a}", "n": int(inb.sum()),
                                  "fwd12": jf(np.nanmean(fw0[inb])) if inb.any() else None,
                                  "r": jf(np.nanmean(r0[inb])) if inb.any() else None})
        fresh, stale = st <= 15, st > 30
        m = fresh | stale
        t = A.diff_ci(fw0[m], stale[m], days[m], NB)
        L.tried()
        L.add("D", f"{tag}.stale_vs_fresh_fwd12", per, t, "ATR (stale - fresh)")
        cell["stale_vs_fresh"] = t
        out[per] = cell
    return out


def exp_D(B, ev1, C, P, L):
    sig1 = [{"day": z["day"], "dir": z["dir"], "e0": z["entry_i"], "ext": z["ext"], "unit": z["unit"],
             "stale_min": z["mins_ext_to_decision"]} for z in ev1 if z["depth"] >= PREREG["sweep_depth_atr"]]
    sig2 = []
    from engine import lit
    for z in C:
        if not lit.setup_ok(z, P):
            continue
        d = z["dir"]
        e0 = int(z["entry_i"])
        u = float(B.atr[int(z["sweep_i"]) - 1])
        sig2.append({"day": z["day"], "dir": d, "e0": e0, "ext": float(z["ext_d"]) * d, "unit": u,
                     "stale_min": int((B.t[e0] - B.t[int(z["sweep_i"])]) // 60)})
    log("D signals", len(sig1), len(sig2))
    return {"D1_generic_sweeps": decay_table(B, sig1, L, "D1"), "D2_lit_setups": decay_table(B, sig2, L, "D2")}


def rank_corr_ci(x, y, days, n_boot=NB, block=5, seed=11):
    """Spearman rank correlation with a day-block bootstrap CI and two-sided p."""
    x, y, days = np.asarray(x, float), np.asarray(y, float), np.asarray(days)
    ok = ~np.isnan(x) & ~np.isnan(y)
    x, y, days = x[ok], y[ok], days[ok]
    if len(x) < A.MIN_N:
        return {"effect": None, "lo": None, "hi": None, "p": None, "n": int(len(x)), "small_n": True}
    rk = lambda v: pd.Series(v).rank().to_numpy()  # noqa: E731
    est = float(np.corrcoef(rk(x), rk(y))[0, 1])
    du, di = np.unique(days, return_inverse=True)
    W = A.day_weights(len(du), n_boot, block, seed)
    boot = []
    for w in W:
        rep = np.repeat(np.arange(len(x)), w[di].astype(int))
        if len(rep) < 3 or np.ptp(x[rep]) == 0 or np.ptp(y[rep]) == 0:
            continue
        boot.append(np.corrcoef(rk(x[rep]), rk(y[rep]))[0, 1])
    boot = np.array(boot)
    return {"effect": est, "lo": float(np.percentile(boot, 2.5)), "hi": float(np.percentile(boot, 97.5)),
            "p": A._two_sided_p(boot, est), "n": int(len(x)), "n_days": int(len(du))}


def exp_D3(B, T, L):
    """LIT's own trades: R vs minutes from the sweep bar to the fill (does a staler LIT signal earn less?)."""
    out = {}
    for per, R in by_period(T).items():
        mins = np.array([(t["entry_t"] - int(B.t[t["sweep_i"]])) / 60.0 for t in R])
        y = arr(R, "r_adj")
        days = np.array([t["day"] for t in R])
        L.tried()
        r = rank_corr_ci(mins, y, days)
        L.add("D", "D3.lit_trades_rank_corr(R, minutes since sweep)", per, r, "Spearman rho")
        b = [(0, 30), (30, 60), (60, 120), (120, 10 ** 6)]
        out[per] = {"rho": r, "median_min": jf(np.median(mins)),
                    "buckets": [{"bucket": f"{a}-{z}" if z < 10 ** 5 else f">{a}", "n": int(((mins > a) & (mins <= z)).sum()),
                                 "mean_r": jf(y[(mins > a) & (mins <= z)].mean()) if ((mins > a) & (mins <= z)).any() else None}
                                for a, z in b]}
    return out


# ------------------------------------------------------------------ F: LIT's entry stack vs its payoff shape (placebo)
def abs_move_excess(B, T, L, out):
    """Mechanism check for F.time: the absolute 1-hour move after each LIT fill (in the day's ATR, known at 18:00) minus the
    mean absolute 1-hour move from the same clock time on the other trading days within +-20 calendar days."""
    rows = []
    for t in T:
        e = int(np.searchsorted(B.t, int(t["entry_t"]), side="left"))
        if e >= B.n:
            continue
        k = int(B.day_of[e])
        da = B.datr[k]
        f0 = A.fwd(B, e, 1, 12, da)
        if f0 is None or np.isnan(da):
            continue
        g0 = A.fwd(B, e, 1, None, da)            # to the 15:55 flat: the range (MFE + MAE) the trade could see
        others, others_rg = [], []
        for k2 in range(max(0, k - 16), min(len(B.ds), k + 17)):
            if k2 == k or abs(int(B.dayn[B.ds[k2]]) - int(B.dayn[B.ds[k]])) > 20:
                continue
            j = int(np.searchsorted(B.t, int(B.t[e]) + (int(B.dayn[B.ds[k2]]) - int(B.dayn[B.ds[k]])) * 86400, side="left"))
            if j >= B.n or B.day_of[j] != k2 or B.mod[j] != B.mod[e] or np.isnan(B.datr[k2]):
                continue
            f2 = A.fwd(B, j, 1, 12, B.datr[k2])
            g2 = A.fwd(B, j, 1, None, B.datr[k2])
            if f2 is not None and g2 is not None:
                others.append(abs(f2["ret_u"]))
                others_rg.append(g2["mfe_u"] + g2["mae_u"])
        if len(others) >= 5:
            rows.append({"day": t["day"], "x": abs(f0["ret_u"]) - float(np.mean(others)), "lit": abs(f0["ret_u"]),
                         "other": float(np.mean(others)), "rg": g0["mfe_u"] + g0["mae_u"], "rg_other": float(np.mean(others_rg)),
                         "xr": g0["mfe_u"] + g0["mae_u"] - float(np.mean(others_rg))})
    for per, R in by_period(rows).items():
        days = np.array([z["day"] for z in R])
        L.tried(2)
        r = A.mean_ci(arr(R, "x"), days, NB)
        L.add("F", "F.abs_move_excess", per, r, "daily ATR (|1h move| after LIT fill - same clock other days)")
        r2 = A.mean_ci(arr(R, "xr"), days, NB)
        L.add("F", "F.range_to_close_excess", per, r2, "daily ATR (range fill..15:55 - same clock other days; added after F)")
        out.setdefault(per, {})["abs_move"] = {"test": r, "lit_mean": jf(arr(R, "lit").mean()), "other_mean": jf(arr(R, "other").mean())}
        out[per]["range_close"] = {"test": r2, "lit_mean": jf(arr(R, "rg").mean()), "other_mean": jf(arr(R, "rg_other").mean())}


def exp_F(T, L, n=500):
    """LIT's own trades replayed on 5m bars by the kit simulator (entry at the first 5m open at/after the 1m fill time, LIT's
    stop and VIX-band target prices, flat 15:55), then the kit's placebos: same times + random side ('direction'), and
    same side / stop / target distances on a random other day at the same clock time within +-20 days ('time').
    p = share of placebo books with total R >= LIT's (one-sided)."""
    from kit import sim as KS, stats as KST
    out = {}
    for per, R in by_period(T).items():
        sig = pd.DataFrame({"time": [int(t["entry_t"]) for t in R], "side": [int(t["dir"]) for t in R],
                            "stop": [float(t["stop_px"]) for t in R], "target": [float(t["target_px"]) for t in R]})
        rep = KS.simulate(sig, "NQ", eod_mod=A.FLAT_MOD)
        cell = {"n_trades": len(R), "lit_mean_r": jf(arr(R, "r_adj").mean()), "replica_n": int(len(rep)),
                "replica_mean_r": jf(rep["r"].mean()) if len(rep) else None}
        # descriptive: every trade flipped (same moment, same stop / target distances from the entry open, other side)
        Tk, Ok = KS.B.arrays("NQ")[0], KS.B.arrays("NQ")[1]
        ref = Ok[np.clip(np.searchsorted(Tk, sig["time"].to_numpy(np.int64)), 0, len(Tk) - 1)]
        fl = pd.DataFrame({"time": sig["time"], "side": -sig["side"], "stop_pts": np.abs(ref - sig["stop"]),
                           "target_pts": np.abs(sig["target"] - ref)})
        rf = KS.simulate(fl, "NQ", eod_mod=A.FLAT_MOD)
        cell["flipped_mean_r"] = jf(rf["r"].mean()) if len(rf) else None
        cell["replica_target_share"] = jf((rep["reason"] == "TARGET").mean()) if len(rep) else None
        cell["flipped_target_share"] = jf((rf["reason"] == "TARGET").mean()) if len(rf) else None
        for mode in ("direction", "time"):
            L.tried()
            pl = KST.placebo(sig, "NQ", n=n, mode=mode, seed=7, col="r", sim_kw={"eod_mod": A.FLAT_MOD}, metric="net")
            nt = max(1, len(rep))
            res = {"effect": (pl["actual"] - pl["null_mean"]) / nt, "lo": None, "hi": None, "p": pl["p"], "n": nt,
                   "actual_sum_r": pl["actual"], "null_mean_sum_r": pl["null_mean"], "null_p95_sum_r": pl["null_p95"]}
            L.add("F", f"F.{mode}_placebo", per, res, "R/trade vs placebo (one-sided p)")
            cell[mode] = res
        out[per] = cell
        log("F", per, cell["replica_mean_r"], cell["direction"]["p"], cell["time"]["p"])
    return out


# ------------------------------------------------------------------ E: LIT gate redundancy (leave one gate out)
def exp_E(B, M, C, P, lit, L):
    G = ["window", "depth", "disp", "idm", "monday", "stop8_80", "rr1.5"]
    rows = []
    for z in C:
        d, k = z["dir"], z["k"]
        x = M.ctx[k]
        ep = min(float(z["ref_d"]), z["trig_c"])
        stop_d = z["ext_d"] - P["stop_buf"]
        risk_p = ep - stop_d
        vm = x.get("vix_move")
        tgt_d = (x["open18"] * d + P["vix_k"] * vm) if vm else None
        dm, age, cnt = P["idm_a"]
        f = {"window": any(a <= z["mod"] < b for a, b in P["window"]), "depth": z["depth_atr"] >= P["depth"],
             "disp": z["disp"] >= P["disp"], "idm": sum(1 for dd, aa in z["idm_a"] if dd <= dm and aa <= age) >= cnt,
             "monday": not lit.monday_block(M, z), "stop8_80": P["min_stop"] <= risk_p <= P["max_stop"],
             "rr1.5": bool(tgt_d is not None and risk_p > 0 and (tgt_d - ep) >= P["min_rr"] * risk_p)}
        e = int(z["entry_i"])
        if e > B.flat_bar(e) or tgt_d is None:
            continue
        stop = stop_d * d
        ref = B.o[e]
        risk = (ref - stop) * d
        if risk <= 0:
            continue
        tg = tgt_d * d
        if (tg - ref) * d > P["max_rr"] * risk:
            tg = ref + d * P["max_rr"] * risk
        t = A.barrier(B, e, d, stop, tg) if (tg - ref) * d > 0 else None
        fw = A.fwd(B, e, d, 12, float(B.atr[int(z["sweep_i"]) - 1]))
        rows.append({"day": z["day"], "f": f, "r": t["r"] if t else np.nan, "fwd12": fw["ret_u"] if fw else np.nan})
    log("E rows", len(rows))
    F = np.array([[r["f"][g] for g in G] for r in rows], float)
    corr = np.corrcoef(F.T)
    mi = np.zeros((len(G), len(G)))
    for a in range(len(G)):
        for b in range(len(G)):
            mi[a, b] = _nmi(F[:, a], F[:, b])
    res = {"gates": G, "n_candidates": len(rows), "pass_rate": {g: jf(F[:, j].mean()) for j, g in enumerate(G)},
           "phi": [[jf(v) for v in row] for row in corr], "nmi": [[jf(v) for v in row] for row in mi], "loo": {}}
    for per, R in by_period(rows).items():
        Fp = np.array([[r["f"][g] for g in G] for r in R], bool)
        y = arr(R, "r")
        y2 = arr(R, "fwd12")
        days = np.array([r["day"] for r in R])
        res["loo"][per] = {}
        for j, g in enumerate(G):
            others = np.delete(Fp, j, axis=1).all(1)
            gp = Fp[others, j]
            L.tried(2)
            t = A.diff_ci(y[others], gp, days[others], NB)
            L.add("E", f"E.loo_{g}_R", per, t, "R (pass - fail | all other gates pass)")
            t2 = A.diff_ci(y2[others], gp, days[others], NB)
            res["loo"][per][g] = {"n_pass": int(gp.sum()), "n_fail": int((~gp).sum()), "R": t, "fwd12": t2}
    return res


def _nmi(a, b):
    a, b = a.astype(int), b.astype(int)
    n = len(a)
    pj = np.zeros((2, 2))
    np.add.at(pj, (a, b), 1)
    pj /= n
    pa, pb = pj.sum(1), pj.sum(0)
    mi = sum(pj[i, j] * np.log(pj[i, j] / (pa[i] * pb[j])) for i in range(2) for j in range(2) if pj[i, j] > 0)
    ha = -sum(p * np.log(p) for p in pa if p > 0)
    hb = -sum(p * np.log(p) for p in pb if p > 0)
    den = min(ha, hb)
    return float(mi / den) if den > 0 else 0.0


# ------------------------------------------------------------------ main
def main():
    t0 = time.time()
    A.assert_chronological()
    L = A.Ledger()
    B, M, P, lit, levels = build()
    last_day = B.dkey[-1]
    log("bars", B.n, B.dkey[0], last_day, "levels", len(levels))
    resA, ev1 = exp_A(B, levels, L)
    resA["A0"] = exp_A0(B, levels, ev1, L)
    log("A done", round(time.time() - t0))
    resB = exp_B(B, ev1, L)
    log("B done", round(time.time() - t0))
    resC, T, C = exp_C(B, M, P, lit, L)
    log("C done", round(time.time() - t0))
    resD = exp_D(B, ev1, C, P, L)
    resD["D3_lit_trades"] = exp_D3(B, T, L)
    log("D done", round(time.time() - t0))
    resE = exp_E(B, M, C, P, lit, L)
    log("E done", round(time.time() - t0))
    resF = exp_F(T, L)
    abs_move_excess(B, T, L, resF)
    log("F done", round(time.time() - t0))
    tests = L.finish()
    picks = pick_C(resC, tests)
    out = {"v": 1, "built": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "data_last_day": last_day,
           "periods": {k: [v[0], min(v[1], last_day)] for k, v in A.PERIODS.items()}, "prereg": PREREG,
           "costs": {"comm_usd_rt_micro": A.COMM, "slip_pts_per_fill": A.SLIP, "usd_per_pt_micro": A.PV, "all_in_rt": A.COST_RT},
           "configs_tried": L.configs, "n_tests": len(tests), "A": resA, "B": resB, "C": resC, "C_picks": picks,
           "D": resD, "E": resE, "F": resF, "tests": tests, "runtime_s": round(time.time() - t0)}
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, default=jf, separators=(",", ":"))
    log("wrote", OUT_JSON, "configs", L.configs, "tests", len(tests))
    from atomic import report
    report.write_all(out)
    log("all done", round(time.time() - t0))


if __name__ == "__main__":
    main()
