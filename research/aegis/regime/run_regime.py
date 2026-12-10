"""AEGIS lane `regime`: LIT experiments R01 / R02 / R03 exactly as PREREG.md (committed before this ran).
PAPER RESEARCH ONLY: reads the repo, writes only research/aegis/regime/ (results.json). Nothing live changes.

    python -X utf8 research/aegis/regime/run_regime.py [--of <dir holding research/orderflow/real_days>]

Base = the live LIT (tools/lit_final.run(live_model.json "lit")) re-walked by the identity-checked replay
research/dol-targets-2026-12-01/lit_run.py (units(None), 0 mismatches), costs + sizing + eval path from there.
Mode A = the rejected setup goes into the engine's skip_keys (day stays free, a later passing setup may trade),
iterated to a fixed point. Mode B = the trade is removed, nothing replaces it.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import gzip
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import lit_run as LR  # noqa: E402  (chdir REPO, loads the live LIT market on every session in data/)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import lit  # noqa: E402

F, E, R, A = LR.F, LR.E, LR.R, LR.A
LIVE = LR.LIVE
SPANS = LR.SPANS                      # H1 2026-01..06, H2 2026-07..(data end 2026-12-03), 2021-25
SP_ORDER = ("H1", "H2", "2021-25")
TICK = 0.25

# ---- pre-registered constants (PREREG.md); never changed after a run
R01_LOOKBACK, R01_MIN_SESS, R01_Q, R01_F_MAX, R01_LAST_MOD = 60, 40, 0.75, 1.5, 950
R02_N, R02_ER = 24, 0.55
R03_LOOKBACK, R03_MIN_SESS, R03_Q, R03_FADE, R03_L = 20, 10, 0.75, 0.5, 3
PERM_N, PERM_SEED = 10000, 7

C = E.ctx()
M = C["M"]
T0 = C["T"]
Mt, Mo, Mh, Ml, Mc = (np.asarray(x) for x in (M.t, M.o, M.h, M.l, M.c))
Mmod = np.asarray(M.mod)
Mday = np.asarray(M.day_of)
Matr = np.asarray(M.atr)
DAYS = [str(d) for d, s, e in M.days]


def span_of(day):
    for sp in SP_ORDER:
        a, b = SPANS[sp]
        if a <= day <= b:
            return sp
    return None


# ================================================================================================ signal facts
def sig(t):
    """Signal-time facts of one engine trade: planned entry ep (limit), planned target distance tp (VIX band, banked at
    max_rr x the planned risk, as engine/lit._run_core computes it before simulate_x), decision bar i (5m CISD trigger)."""
    z = E.zc(t)
    P = LIVE
    d = int(z["dir"])
    ep = min(float(z["ref_d"]), float(z["trig_c"]))
    stop = float(z["ext_d"]) - P["stop_buf"]
    risk = ep - stop
    sh = float(z["entry_d"]) - ep
    TT = {c: [x + sh for x in v] for c, v in lit.targets_x(M, z, P).items()}
    best = None
    for c in P["classes"]:
        for dist in TT.get(c, []):
            if dist >= P["min_rr"] * risk:
                if best is None or dist < best:
                    best = dist
                break
    tp = None if best is None else (min(best, P["max_rr"] * risk) if P["max_rr"] else best)
    return {"z": z, "d": d, "ep": ep, "risk": risk, "tp": tp, "i": int(z["i"]), "k": int(z["k"])}


# ================================================================================================ R01 target feasibility
_EXC = {}


def _exc_tables():
    """Per session k: {bucket(min): (long excursions, short excursions)} for every 5m bar opening in that 30-min bucket,
    from the bar's open to the last bar of the session opening <= 15:50 (closing 15:55)."""
    if _EXC:
        return _EXC
    for k, (d, s, e) in enumerate(M.days):
        idx = np.arange(s, e)
        mm = Mmod[s:e]
        keep = (mm < 1080) & (mm <= R01_LAST_MOD)
        idx = idx[keep]
        if len(idx) < 2:
            _EXC[k] = {}
            continue
        hmax = np.maximum.accumulate(Mh[idx][::-1])[::-1]
        lmin = np.minimum.accumulate(Ml[idx][::-1])[::-1]
        el = np.maximum(hmax - Mo[idx], 0.0)
        es = np.maximum(Mo[idx] - lmin, 0.0)
        bk = (Mmod[idx] // 30) * 30
        tab = {}
        for b in np.unique(bk):
            m = bk == b
            tab[int(b)] = (el[m], es[m])
        _EXC[k] = tab
    return _EXC


def r01(t):
    """-> dict(reject bool|None (None = not evaluable), F, D, P75, tp, n_sess)."""
    s = sig(t)
    i, k, d = s["i"], s["k"], s["d"]
    out = {"tp": s["tp"], "D": None, "F": None, "p75": None, "n_sess": 0, "reject": None}
    if s["tp"] is None:
        return out
    out["D"] = round(s["tp"] / max(float(Matr[i]), 1e-9), 3)
    dec_mod = (int(Mmod[i]) + 5) % 1440                   # the trigger bar's CLOSE (the decision time)
    b = (dec_mod // 30) * 30
    X = _exc_tables()
    obs, ns = [], 0
    for kk in range(max(0, k - R01_LOOKBACK), k):
        v = X.get(kk, {}).get(b)
        if v is None or not len(v[0]):
            continue
        ns += 1
        obs.append(v[0] if d > 0 else v[1])
    out["n_sess"] = ns
    if ns < R01_MIN_SESS:
        return out
    p75 = float(np.quantile(np.concatenate(obs), R01_Q))
    out["p75"] = round(p75, 2)
    if p75 <= 0:
        out["F"] = float("inf")
        out["reject"] = True
        return out
    f = s["tp"] / p75
    out["F"] = round(f, 3)
    out["reject"] = bool(f > R01_F_MAX)
    return out


# ================================================================================================ R02 efficiency regime
def r02(t):
    s = sig(t)
    i, d = s["i"], s["d"]
    out = {"ER": None, "net": None, "reject": None}
    if i - R02_N < 0:
        return out
    cc = Mc[i - R02_N:i + 1]
    den = float(np.abs(np.diff(cc)).sum())
    net = float(cc[-1] - cc[0])
    er = abs(net) / den if den > 0 else 0.0
    out["ER"], out["net"] = round(er, 3), round(net, 2)
    out["span_min"] = int((Mt[i] - Mt[i - R02_N]) / 60)
    out["reject"] = bool(er > R02_ER and np.sign(net) != 0 and np.sign(net) != d)
    return out


# ================================================================================================ R03 sweep exhaustion
OF = {}


def load_of(root):
    """Order-flow 5m bars (buy / sell aggressive volume, quote rule) from research/orderflow/real_days/<day>/NQ_bars5m.csv.gz
    -> arrays aligned to the LIT 5m bars (NaN where not covered)."""
    files = sorted(glob.glob(os.path.join(root, "research", "orderflow", "real_days", "*", "NQ_bars5m.csv.gz")))
    if not files:
        return None
    df = pd.concat([pd.read_csv(io.BytesIO(gzip.open(f).read())) for f in files], ignore_index=True)
    df = df.drop_duplicates("t").sort_values("t")
    j = np.searchsorted(Mt, df["t"].to_numpy(np.int64))
    ok = (j < len(Mt)) & (Mt[np.minimum(j, len(Mt) - 1)] == df["t"].to_numpy(np.int64))
    buy = np.full(len(Mt), np.nan)
    sell = np.full(len(Mt), np.nan)
    jj = j[ok]
    buy[jj] = df["buy"].to_numpy(float)[ok]
    sell[jj] = df["sell"].to_numpy(float)[ok]
    oc = df["c"].to_numpy(float)[ok]
    dc = np.abs(oc - Mc[jj])
    cov = collections.Counter(Mday[jj].tolist())
    sess = sorted(k for k, n in cov.items() if n >= 200)
    OF.update({"buy": buy, "sell": sell, "sess": sess, "files": len(files), "rows": int(len(df)), "matched": int(ok.sum()),
               "close_eq_pct": round(100.0 * float((dc <= 1e-9).mean()), 1),
               "close_within_1pt_pct": round(100.0 * float((dc <= 1.0).mean()), 1),
               "first": DAYS[sess[0]] if sess else None, "last": DAYS[sess[-1]] if sess else None})
    return OF


def r03(t):
    out = {"reject": None, "why": None}
    if not OF:
        out["why"] = "no order-flow data"
        return out
    s = sig(t)
    z, d, i, k = s["z"], s["d"], s["i"], s["k"]
    ee, sb = int(z["ext_i"]), int(z["sweep_i"])
    if k not in set(OF["sess"]):
        out["why"] = "not an order-flow session"
        return out
    a = OF["sell"] if d > 0 else OF["buy"]
    L = max(1, min(R03_L, ee - sb + 1))
    S = list(range(ee - L + 1, ee + 1))
    Cw = [j for j in range(i - L + 1, i + 1) if j > ee]
    if not Cw:
        out["why"] = "no bar between the extreme and the trigger"
        return out
    va, vc = a[S], a[Cw]
    if np.isnan(va).any() or np.isnan(vc).any():
        out["why"] = "order flow missing in the windows"
        return out
    prior = [kk for kk in OF["sess"] if kk < k][-R03_LOOKBACK:]
    if len(prior) < R03_MIN_SESS:
        out["why"] = f"only {len(prior)} prior order-flow sessions"
        return out
    b = (int(Mmod[ee]) // 30) * 30
    sel = np.flatnonzero(np.isin(Mday, prior) & ((Mmod // 30) * 30 == b) & ~np.isnan(a))
    if len(sel) < 10:
        out["why"] = "too few matched bars"
        return out
    p75 = float(np.quantile(a[sel], R03_Q))
    ms, mc = float(va.mean()), float(vc.mean())
    sw = z.get("sw") or {}
    lvl = max(sw.values()) if sw else None
    c1 = ms > p75
    c2 = bool(lvl is not None and float(z["trig_c"]) > lvl)
    c3 = bool(ms > 0 and mc <= R03_FADE * ms)
    out.update({"L": L, "S_mean": round(ms, 1), "C_mean": round(mc, 1), "p75": round(p75, 1), "n_prior": len(prior),
                "c1_heavy": bool(c1), "c2_reclaimed": c2, "c3_fading": c3, "pattern": bool(c1 and c2 and c3),
                "reject": not bool(c1 and c2 and c3), "why": None})
    return out


RULES = {"R01": r01, "R02": r02, "R03": r03}


# ================================================================================================ trades under a rule
def units_of(T):
    saved = C["T"]
    C["T"] = T
    try:
        return LR.units(None)
    finally:
        C["T"] = saved


def key(t):
    return (str(t["day"]), int(t["i"]), int(t["dir"]))


def mode_a(fn, max_iter=25):
    skip, it, log = set(), 0, []
    while True:
        T = F.run({**LIVE, "skip_keys": [list(x) for x in sorted(skip)]})
        new = {key(t) for t in T if fn(t)["reject"] is True}
        log.append({"iter": it, "trades": len(T), "new_rejects": len(new)})
        if not new or it >= max_iter:
            return T, skip, log
        skip |= new
        it += 1


INFO_SPANS = {"Jul-Oct": ("2026-07-01", "2026-10-31"), "Nov-Dec3": ("2026-11-01", "2026-12-31")}   # info rows only, no gate
R.SPANS.update(INFO_SPANS)


def stats_full(U):
    """lit_run.summary + the LIT-size eval speed (rl.eval_speed) per split (+ info rows Jul-Oct / Nov-Dec 3)."""
    Ls, Lst, s = LR.summary(U)
    full = {sp: R.lit_stats(Ls, sp) for sp in SP_ORDER}
    for sp in SP_ORDER:
        s["lit"][sp].update({k: full[sp][k] for k in ("p10", "f10", "pass_med")})
    s["info"] = {sp: {k: v for k, v in R.lit_stats(Ls, sp).items() if k in ("n", "tpw", "win", "pf", "net", "per_month", "dd")}
                 for sp in INFO_SPANS}
    return Ls, s


def daily(L, days):
    b = collections.defaultdict(float)
    for x in L:
        b[x["day"]] += x["pnl"]
    return np.array([b.get(x, 0.0) for x in days])


def perm_p(L, L0, days):
    diff = daily(L, days) - daily(L0, days)
    diff = diff[np.abs(diff) > 0.5]
    if not len(diff):
        return 1.0, 0.0, 0
    rng = np.random.default_rng(PERM_SEED)
    sg = rng.choice([-1.0, 1.0], size=(PERM_N, len(diff)))
    p = float(((sg * diff).mean(axis=1) >= diff.mean()).sum() + 1) / (PERM_N + 1)
    return round(p, 4), round(float(diff.sum())), int(len(diff))


def removed_added(L, L0):
    a = {x["entry_t"]: x for x in L}
    b = {x["entry_t"]: x for x in L0}
    out = {}
    for sp in SP_ORDER:
        lo, hi = SPANS[sp]
        rem = [b[k] for k in b if k not in a and lo <= b[k]["day"] <= hi]
        add = [a[k] for k in a if k not in b and lo <= a[k]["day"] <= hi]
        out[sp] = {"removed": len(rem), "removed_usd": round(sum(x["pnl"] for x in rem)),
                   "removed_win": sum(1 for x in rem if x["pnl"] > 0), "removed_loss": sum(1 for x in rem if x["pnl"] <= 0),
                   "removed_R": round(sum(x["pts"] / x["risk"] for x in rem), 2),
                   "added": len(add), "added_usd": round(sum(x["pnl"] for x in add)),
                   "added_win": sum(1 for x in add if x["pnl"] > 0)}
    return out


def gates(s, s0):
    g = {}
    li, li0 = s["lit"], s0["lit"]
    g["1_net_up_H1_H2"] = all(li[sp]["net"] > li0[sp]["net"] for sp in ("H1", "H2")) and \
        all(s["stress"][sp]["net"] > s0["stress"][sp]["net"] for sp in ("H1", "H2"))
    g["2_pf_not_lower_H1_H2"] = all((li[sp]["pf"] or 0) >= (li0[sp]["pf"] or 0) for sp in ("H1", "H2"))
    g["3_2021_25_not_hurt"] = li["2021-25"]["net"] >= li0["2021-25"]["net"] and \
        li["2021-25"]["dd"] >= 1.10 * li0["2021-25"]["dd"]
    g["4_tpw_2_to_4"] = all(2.0 <= li[sp]["tpw"] <= 4.0 for sp in ("H1", "H2"))
    ev, ev0 = s["eval"], s0["eval"]
    g["5_eval_pass_fail"] = all(ev[sp]["p10"] >= ev0[sp]["p10"] - 2.0 and ev[sp]["f10"] <= ev0[sp]["f10"] + 2.0
                                for sp in ("H1", "H2"))
    return g


def holm(ps):
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m, run, out = len(items), 0.0, {}
    for r, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - r) * p))
        out[k] = round(run, 4)
    return out


# ================================================================================================ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--of", default=None, help="dir holding research/orderflow/real_days (branch of-days)")
    a = ap.parse_args()
    t0 = time.time()
    U0 = LR.units(None)
    bad = sum(1 for t, u in zip(T0, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    print(f"identity: {len(U0)} trades, {bad} differ", flush=True)
    assert bad == 0
    L0, S0 = stats_full(U0)
    chk = [d for d in F.SESS if d >= "2026-07-01" or d <= "2025-12-31"]
    if a.of:
        load_of(a.of)
        print("order flow:", {k: v for k, v in OF.items() if k not in ("buy", "sell", "sess")}, len(OF.get("sess", [])), flush=True)

    # per-trade facts on the base trades
    facts = []
    lb = {x["entry_t"]: x for x in L0}
    for t, u in zip(T0, U0):
        s = sig(t)
        row = {"day": t["day"], "span": span_of(t["day"]), "entry_t": int(t["entry_t"]), "dir": int(t["dir"]),
               "tf": int(t["tf"]), "exit": u["exit"], "R": round(lb[u["entry_t"]]["pts"] / u["risk"], 3),
               "usd": lb[u["entry_t"]]["pnl"], "tp_sig": round(s["tp"], 2) if s["tp"] is not None else None,
               "tgt_sig_eq_trade": bool(abs((s["ep"] + s["tp"]) * s["d"] - t["target_px"]) <= 0.01) if s["tp"] is not None else None,
               "risk_sig": round(s["risk"], 2)}
        for nm, fn in RULES.items():
            row[nm] = fn(t)
        facts.append(row)
    print("facts", round(time.time() - t0), "s", flush=True)

    res = {"meta": {"run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "trades": len(U0),
                    "first": U0[0]["day"], "last": U0[-1]["day"], "identity_mismatches": bad,
                    "data_end": DAYS[-1], "spans": SPANS, "eval_cfg": A.CFG, "eval_acct": A.A50,
                    "of": {k: v for k, v in OF.items() if k not in ("buy", "sell", "sess")},
                    "of_sessions": [DAYS[k] for k in OF.get("sess", [])]},
           "base": S0, "rules": {}, "facts": facts}

    ps = {}
    for nm in ("R01", "R02", "R03"):
        if nm == "R03" and not OF:
            continue
        fn = RULES[nm]
        rr = {}
        # Mode B: pure skip
        UB = [u for t, u in zip(T0, U0) if fn(t)["reject"] is not True]
        LB, SB = stats_full(UB)
        rr["B"] = {"stats": SB, "changes": removed_added(LB, L0), "gates": gates(SB, S0)}
        rr["B"]["perm_p"], rr["B"]["chk_diff_usd"], rr["B"]["chk_days_changed"] = perm_p(LB, L0, chk)
        # Mode A: engine reject (day stays free), fixed point
        TA, skip, log = mode_a(fn)
        UA = units_of(TA)
        badA = sum(1 for t, u in zip(TA, UA) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
        LA, SA = stats_full(UA)
        rr["A"] = {"stats": SA, "changes": removed_added(LA, L0), "gates": gates(SA, S0), "skip_keys": len(skip),
                   "iterations": log, "identity_mismatches": badA}
        rr["A"]["perm_p"], rr["A"]["chk_diff_usd"], rr["A"]["chk_days_changed"] = perm_p(LA, L0, chk)
        if nm == "R03":
            of_days = {DAYS[k] for k in OF["sess"]}
            la = {x["entry_t"]: x for x in LA}
            rr["A"]["of_trades"] = [{"day": t["day"], "entry_t": int(t["entry_t"]), "dir": int(t["dir"]),
                                     "usd": la[int(t["entry_t"])]["pnl"], "R": round(la[int(t["entry_t"])]["pts"] / u["risk"], 3),
                                     **{k: v for k, v in fn(t).items()}} for t, u in zip(TA, UA) if t["day"] in of_days]
        else:
            ps[nm] = rr["A"]["perm_p"]
        res["rules"][nm] = rr
        for md in ("A", "B"):
            x = rr[md]
            print(nm, md, json.dumps({sp: (x["stats"]["lit"][sp]["n"], x["stats"]["lit"][sp]["pf"], x["stats"]["lit"][sp]["net"])
                                      for sp in SP_ORDER}), "p", x["perm_p"], json.dumps(x["gates"]), flush=True)
    hp = holm(ps)
    for nm, p in hp.items():
        res["rules"][nm]["holm_p"] = p
    print("base", json.dumps({sp: (S0["lit"][sp]["n"], S0["lit"][sp]["pf"], S0["lit"][sp]["net"]) for sp in SP_ORDER}))
    print("holm", hp)
    res["meta"]["secs"] = round(time.time() - t0)
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    print("-> results.json", res["meta"]["secs"], "s")


if __name__ == "__main__":
    main()
