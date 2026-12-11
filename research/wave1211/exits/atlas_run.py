"""ATLAS part of the owner targets sweep (DESIGN.md next to this file). PAPER RESEARCH ONLY.
    python -X utf8 research/targets-owner-2026-12-01/atlas_run.py   -> atlas_results.json
Research copies of the live member simulators (as night-2026-11-30/exits-atlas for EMA / S/R and
atlas/macd-be-2026-11-30 for MACD; identity checked) + the pre-registered rules:
  ("fix", X)        one target at exactly entry + X R (replaces the live target)
  ("lock", 3, 1.5)  once +3R reached, stop to +1.5R
  ("x25", 2.5)      once +2.5R reached, exit at the next open after the first 5m close back through the 5m EMA20
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import logging
import os
import pickle
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO)
os.chdir(REPO)
logging.getLogger("engine.sizing").setLevel(logging.ERROR)
from engine import costs as CO  # noqa: E402
from tools import second_ema as SE  # noqa: E402
from tools import second_md as SM  # noqa: E402
from tools import second_sr as SR  # noqa: E402

CFGS = json.load(open(os.path.join(REPO, "second_model.json"), encoding="utf-8"))["strategies"]
EMA_E, EMA_X = CFGS["ema_lon_vix"]["entry"], CFGS["ema_lon_vix"]["exit"]
SR_KEY = CFGS["sr_nyreclaim"]["key"]
MD_CFG = CFGS["macd_sweep"]
USD = 500.0
PV, TICK, COMM = 2.0, 0.25, CO.COMM_RT
ENTRY_X = (CO.ENTRY_SLIP_TICKS["ATLAS"] - 1) * TICK
EXIT_X = (CO.STOP_SLIP_TICKS_BY["ATLAS"] - 1) * TICK
STRESS = 2 * TICK
SPANS = {"Jan-Jun 2026": ("2026-01-01", "2026-06-30"), "Jul-Dec 2026": ("2026-07-01", "2026-12-03"),
         "2021-25": ("2021-11-01", "2025-12-31"), "FWD Oct17-Dec3": ("2026-10-17", "2026-12-03")}
CHECK = ("Jul-Dec 2026", "2021-25")
ENTRY_X_MEAS = (4.9 - 1) * TICK   # measured +4.9 ticks/entry (AEGIS_SUMMARY item 4) instead of the 12-tick model
RULES = {"live": None, "TL50_25": ("tl", 0.50, 0.25), "TL75_25": ("tl", 0.75, 0.25),
         "TL75_50": ("tl", 0.75, 0.50), "TL90_50": ("tl", 0.90, 0.50)}
MEMBERS = ("EMA", "MD", "SR")


# ================================================================================================ EMA
def ema_sim(row, d, E20, rule):
    """tools/second_ema.simulate for the live config (VIX target bank 8, BE 1.0 -> +1.25) + one rule."""
    dr = int(row["dir"])
    O = d["o"] * dr
    if dr > 0:
        Hh, Ll, Cc = d["h"], d["l"], d["c"]
    else:
        Hh, Ll, Cc = -d["l"], -d["h"], -d["c"]
    Ed = E20 * dr
    ei, e, stop, risk = int(row["ei"]), float(row["e"]), float(row["stop"]), float(row["risk"])
    s = d["sid"][ei]
    kf = d["flat_idx"][s]
    if kf < ei:
        return None
    vm = d["vmove"][s]
    if not np.isfinite(vm):
        return None
    lvl = dr * d["open18"][s] + EMA_X.get("vk", 1.0) * vm
    rr = (lvl - e) / risk
    if rr < EMA_X.get("min_rr", 1.5):
        return None
    tgt = e + min(rr, EMA_X.get("bank", 8.0)) * risk
    kd = rule[0] if rule else None
    if kd == "fix":
        tgt = e + rule[1] * risk
    be, beo = EMA_X.get("be"), EMA_X.get("beo", 0.0)
    sp, mfe, worst, lock_done, armed = stop, 0.0, 0.0, False, False
    k, kind, ex = ei, None, None
    while k <= kf:
        op, hi, lo, cl = O[k], Hh[k], Ll[k], Cc[k]
        if lo <= sp:
            ex = min(op, sp) - TICK if k > ei else sp - TICK
            kind = "STOP" if sp == stop else ("LOCK" if sp > e + beo + 1e-9 else "BE")
            worst = min(worst, ex - e)
            break
        worst = min(worst, lo - e)
        if hi >= tgt:
            ex = max(op, tgt) if k > ei else tgt
            kind = "TARGET"
            break
        mfe = max(mfe, hi - e)
        if k == kf:
            ex = cl - TICK; kind = "FLAT"; break
        if be is not None and sp < e and hi >= e + be * risk:
            sp = e + beo
        if kd == "lock" and not lock_done and mfe >= rule[1] * risk:
            sp, lock_done = max(sp, e + rule[2] * risk), True
        if kd == "tl" and not lock_done and mfe >= rule[1] * (tgt - e):
            sp, lock_done = max(sp, e + rule[2] * (tgt - e)), True
        if kd == "x25":
            if mfe >= rule[1] * risk:
                armed = True
            if armed and cl < Ed[k]:
                ex = O[k + 1] - TICK; kind = "EMA20"; k += 1; worst = min(worst, ex - e); break
        k += 1
    if ex is None:
        return None
    return {"run_pts": ex - e, "kind": kind, "xi": min(k, kf), "ex": ex, "tgt": tgt, "risk": risk, "e": e,
            "stop": stop, "worst": min(worst, ex - e), "mfe_r": mfe / risk}


def ema_rows():
    d = SE.load()
    df = SE.candidates()
    m = SE.entry_mask(df, EMA_E)
    rows, seen = [], set()
    for j in np.flatnonzero(m):
        row = df.iloc[j]
        if row["day"] in seen:
            continue
        if SE.simulate(row, EMA_X, d) is None:
            continue
        seen.add(row["day"])
        rows.append(row)
    return rows


def ema_trades(rows, E20, rule):
    d = SE.load()
    out = []
    for row in rows:
        r = ema_sim(row, d, E20, rule)
        if r is None:
            raise RuntimeError("variant dropped a live trade")
        dr = int(row["dir"])
        out.append(fact(r, dr, row["day"], int(d["t"][int(row["ei"])]), int(d["t"][r["xi"]]) + 300, "EMA"))
    return out


# ================================================================================================ S/R
def sr_walk(O, H, L, Cc, Ed, e, sp, risk, T, rule):
    """tools/second_sr._walk for the live combo (target 2R, no BE, 15-minute check, market entry) + one rule.
    Returns (run_pts, offset, kind, worst, mfe_R, target)."""
    cur, moved, worst, mfe, cut = sp, False, 0.0, 0.0, False
    tcut = None
    kd = rule[0] if rule else None
    if kd == "fix":
        T = e + rule[1] * risk
    armed = False
    nb = len(O)
    for k in range(nb):
        if cut:
            px = O[k] - TICK
            return (px - e, k, tcut, min(worst, px - e), mfe, T)
        if L[k] <= cur:
            px = min(O[k], cur) - TICK
            kk = "STOP" if not moved else "LOCK"
            return (px - e, k, kk, min(worst, px - e), mfe, T)
        worst = min(worst, L[k] - e)
        mfe = max(mfe, (H[k] - e) / risk)
        if H[k] >= T:
            px = max(O[k], T) if k > 0 else T
            return (px - e, k, "TARGET", worst, mfe, T)
        if kd == "lock" and not moved and mfe >= rule[1]:
            cur, moved = e + rule[2] * risk, True
        if kd == "tl" and not moved and mfe * risk >= rule[1] * (T - e):
            cur, moved = e + rule[2] * (T - e), True
        if k == 2 and not moved and mfe < 0.5 and Cc[k] < e - 0.3 * risk and k + 1 < nb:
            cut, tcut = True, "T15"
        if kd == "x25" and not cut:
            if mfe >= rule[1]:
                armed = True
            if armed and Cc[k] < Ed[k] and k + 1 < nb:
                cut, tcut = True, "EMA20"
        if k == nb - 1:
            px = Cc[k] - TICK
            return (px - e, k, "FLAT", min(worst, px - e), mfe, T)
    px = Cc[-1] - TICK
    return (px - e, nb - 1, "FLAT", min(worst, px - e), mfe, T)


def sr_seg(d, x, E20):
    s, k0, dr = x["s"], x["k0"], x["dir"]
    kf = d["flat"][s]
    if dr > 0:
        od, hd, ld, cd = d["o"], d["h"], d["l"], d["c"]
    else:
        od, hd, ld, cd = -d["o"], -d["l"], -d["h"], -d["c"]
    return od[k0:kf + 1], hd[k0:kf + 1], ld[k0:kf + 1], cd[k0:kf + 1], (E20 * dr)[k0:kf + 1]


def sr_trades(T_live, E20, rule):
    d = SR.data()
    out = []
    for x, r0 in T_live:
        e, sp, risk, dr = x["e"], x["stop"], x["risk"], x["dir"]
        pts, off, kind, worst, mfe, Tf = sr_walk(*sr_seg(d, x, E20), e, sp, risk, e + 2.0 * risk, rule)
        k_ex = x["k0"] + off
        r = {"run_pts": pts, "kind": kind, "risk": risk, "e": e, "stop": sp, "tgt": Tf, "worst": worst, "mfe_r": mfe,
             "ex": e + pts}
        exit_t = int(d["t"][k_ex]) + (0 if kind in ("T15", "EMA20") else 300)
        out.append(fact(r, dr, d["days"][x["s"]], int(d["t"][x["k0"]]), exit_t, "SR"))
    return out


# ================================================================================================ MACD
def md_sim(X, z, rule, E20):
    """tools/second_md.sim_one for the live config (as atlas/macd-be-2026-11-30 sim_v, identity-checked) + one rule."""
    j, dr = z["j"], z["dir"]
    stop = z["stops"]["ext"]
    if j + 1 >= X.n or X.day[j + 1] != X.day[j]:
        return None
    Xo, Xh, Xl, Xc, Xt, Xe, Xm, Xd, Xk = X.Xo, X.Xh, X.Xl, X.Xc, X.Xt, X.Xe, X.Xm, X.Xday, X.Xk
    x0 = int(X.x_of5[j + 1])
    dday = X.day[j]
    e = Xo[x0] + dr * SM.SLIP
    risk = (e - stop) * dr
    if risk < SM.MIN_STOP or risk > SM.MAX_STOP:
        return None
    cx = X.M.ctx[int(dday)]
    vm = cx.get("vix_move")
    if not vm:
        return None
    dist = (cx["open18"] + dr * vm - e) * dr
    if dist < 1.5 * risk:
        return None
    tp = e + dr * min(dist, 8.0 * risk)
    kd = rule[0] if rule else None
    if kd == "fix":
        tp = e + dr * rule[1] * risk
    cur, lock_done, mfe, worst, armed = stop, False, 0.0, 0.0, False
    fill_t = Xt[x0]
    tc_done, cut = False, None
    k, N = x0, len(Xo)
    ex = kind = None
    while k < N:
        if Xd[k] != dday or Xm[k] >= 955:
            k -= 1; ex, kind = Xc[k] - dr * SM.SLIP, "flat"; break
        if cut:
            ex, kind = Xo[k] - dr * SM.SLIP, cut; break
        hi, lo = (Xh[k], Xl[k]) if dr > 0 else (-Xl[k], -Xh[k])
        op = Xo[k] * dr
        if lo <= cur * dr:
            ex = min(op, cur * dr) * dr - dr * SM.SLIP
            kind = "lock" if lock_done else "stop"
            worst = min(worst, (ex - e) * dr)
            break
        worst = min(worst, lo - e * dr)
        if hi >= tp * dr:
            ex = (max(op, tp * dr) if k > x0 else tp * dr) * dr
            kind = "target"; break
        mfe = max(mfe, (hi - e * dr) / risk)
        if kd == "lock" and not lock_done and mfe >= rule[1]:
            cur, lock_done = e + dr * rule[2] * risk, True
        if kd == "tl" and not lock_done and mfe * risk >= rule[1] * (tp - e) * dr:
            cur, lock_done = e + dr * rule[2] * (tp - e) * dr, True
        if kd == "x25":
            if mfe >= rule[1]:
                armed = True
            j5 = int(Xk[k])
            if armed and Xe[k] == X.t[j5] + 300 and (X.c[j5] - E20[j5]) * dr < 0 and k + 1 < N and Xd[k + 1] == dday:
                cut = "ema20"
        if not tc_done and Xe[k] >= fill_t + 900:
            tc_done = True
            if not lock_done and mfe < 0.5 and (Xc[k] - e) * dr < -0.3 * risk and cut is None:
                cut = "cut"
        k += 1
    if ex is None:
        return None
    pts = (ex - e) * dr
    return {"x0": int(x0), "x1": int(k), "e": float(e), "ex": float(ex), "risk": float(risk), "pts": float(pts),
            "worst": float(min(worst, pts)), "kind": kind, "tp": float(tp), "stop": float(stop), "mfe": float(mfe)}


def md_trades(X, C, rule, E20):
    GEN, SIM, FLT = MD_CFG["gen"], MD_CFG["sim"], MD_CFG["flt"]
    outs = [md_sim(X, z, rule, E20) for z in C]
    T = SM.greedy(X, C, outs, FLT["kz"], FLT["maxpd"], SM.md_filter(FLT))
    out = []
    for z, r in T:
        q = SM.q_usd(float(MD_CFG.get("usd", 500)), r["risk"])
        if q <= 0:
            continue
        rec = SM.tr_rec(X, z, r, q, "MACD-div")
        dr = int(rec["dir"])
        mkt = 0.0 if r["kind"] == "target" else 1.0
        usd = rec["pnl_usd"] - q * PV * (ENTRY_X + mkt * EXIT_X)
        ex_t = int(X.Xt[r["x1"]]) if r["kind"] == "ema20" else int(rec["exit_t"])
        out.append({"day": rec["day"], "entry_t": int(rec["entry_t"]), "exit_t": ex_t, "dir": dr, "src": "MD",
                    "entry": rec["entry"], "stop": rec["stop"], "target": rec["target"], "exit": rec["exit"],
                    "exit_kind": str(rec["exit_kind"]).upper(), "risk": float(r["risk"]), "run_pts": float(r["pts"]),
                    "pts": float(r["pts"]), "mkt_share": mkt, "worst": float(r["worst"]), "mfe_r": round(float(r["mfe"]), 2),
                    "q": q, "usd500": round(usd, 2), "usd500_stress": round(usd - q * PV * STRESS, 2)})
    return out


# ================================================================================================ common
def fact(r, dr, day, entry_t, exit_t, src):
    return {"day": str(day), "entry_t": int(entry_t), "exit_t": int(exit_t), "dir": int(dr), "src": src,
            "entry": round(dr * r["e"], 2), "stop": round(dr * r["stop"], 2), "target": round(dr * r["tgt"], 2),
            "exit": round(dr * r["ex"], 2), "exit_kind": r["kind"], "risk": float(r["risk"]), "run_pts": float(r["run_pts"]),
            "pts": float(r["run_pts"]), "mkt_share": 0.0 if r["kind"] == "TARGET" else 1.0, "worst": float(r["worst"]),
            "mfe_r": round(float(r["mfe_r"]), 2)}


def usd500(t, stress=False):
    if stress == "meas":
        u = usd500(t)
        return None if u is None else u + t.get("q", max(1, min(40, int(USD / (t["risk"] * PV))))) * PV * (ENTRY_X - ENTRY_X_MEAS)
    if "usd500" in t:
        return t["usd500_stress"] if stress else t["usd500"]
    q = int(USD / (t["risk"] * PV))
    q = max(1, min(40, q)) if t["src"] == "EMA" else max(0, min(40, q))
    if q <= 0:
        return None
    cost = q * ENTRY_X + q * t["mkt_share"] * EXIT_X + (q * STRESS if stress else 0.0)
    return PV * (q * t["run_pts"] - cost) - q * COMM


def money(T, sess, stress=False):
    out = {}
    for nm, (a, b) in SPANS.items():
        S = [x for x in sess if a <= x <= b]
        tt = [(t, usd500(t, stress)) for t in T if a <= t["day"] <= b]
        tt = [(t, u) for t, u in tt if u is not None]
        p = np.array([u for _, u in tt]) if tt else np.zeros(0)
        byd = collections.defaultdict(float)
        for t, u in tt:
            byd[t["day"]] += u
        dp = np.array([byd.get(x, 0.0) for x in S])
        eq = np.cumsum(dp)
        dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
        gl = -p[p < 0].sum()
        out[nm] = {"sessions": len(S), "trades": len(tt), "tpw": round(len(tt) / (len(S) / 5), 2),
                   "win": round(100.0 * float((p > 0).mean()), 1) if len(p) else None,
                   "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
                   "per_month": round(float(p.sum()) / (len(S) / 21)), "max_dd": round(dd),
                   "exits": dict(collections.Counter(t["exit_kind"] for t, _ in tt))}
    return out


def daily500(T, days):
    b = collections.defaultdict(float)
    for t in T:
        u = usd500(t)
        if u is not None:
            b[t["day"]] += u
    return np.array([b.get(x, 0.0) for x in days])


def perm_p(diff, n=10000, seed=7):
    diff = np.asarray(diff, float)
    diff = diff[np.abs(diff) > 0.5]
    if not len(diff):
        return 1.0
    rng = np.random.default_rng(seed)
    obs = diff.mean()
    sg = rng.choice([-1.0, 1.0], size=(n, len(diff)))
    return float(((sg * diff).mean(axis=1) >= obs).sum() + 1) / (n + 1)


# ================================================================================================ ATLAS 25K combined
FIRST_PAY = []


def run_funded_fp(days, by, rule):
    """tools/second_account_b.run_funded + the session of the first payout (as night exits-atlas)."""
    from tools import second_account_b as AB
    M = AB.M
    FD = M.FD
    bal = peak = 0.0
    floor = -FD["mll"]
    paid, n_pay, last_bal, cyc, first = 0.0, 0, 0.0, [], None
    res = None
    for k, day in enumerate(days):
        cum, recs, failed = M.play_day(by.get(day, ()), day, bal, floor, 99, rule, False, dll=FD["dll"], reserve=False)
        if failed or bal + cum <= floor:
            res = {"paid": paid, "n": n_pay, "blown": k + 1}
            break
        bal += cum
        peak = max(peak, bal)
        floor = min(max(floor, peak - FD["mll"]), FD["lock"])
        if recs:
            cyc.append(cum)
        if k + 1 < FD["first_wait"] or len(cyc) < FD["cycle_days"]:
            continue
        prof = bal - last_bal
        if prof <= 0 or max(cyc) > FD["cons"] * prof:
            continue
        amt = min(bal - FD["buffer"], FD["pay_max"])
        if amt < FD["pay_min"]:
            continue
        paid += amt * FD["split"]; n_pay += 1; bal -= amt; last_bal, cyc = bal, []
        if first is None:
            first = k + 1
        if n_pay >= FD["max_payouts"]:
            break
    if res is None:
        res = {"paid": paid, "n": n_pay, "blown": None}
    FIRST_PAY.append((len(days), first, res["blown"]))
    return res


def units(T, name):
    from tools import second_robust as R
    U = R.units_of(T, name)
    by = {t["entry_t"]: t for t in T}
    for u in U:
        t = by[u["entry_t"]]
        u["pts"] = round(t["pts"] - ENTRY_X - t["mkt_share"] * EXIT_X, 4)
        u["w1"] = round(min(u["w1"] - ENTRY_X, u["pts"]), 4)
        u["src"] = name
    return U


def atlas25(books, sess, lit_units):
    from tools import atlas as A
    from tools import second_account_b as AB
    from tools import second_mix as M
    M._UC["u"] = {"LIT": lit_units, "Asia": [], "_asia_all": [], "EMA": [], "MD": [], "SR": [], "sessions": list(sess)}
    M.SPANS["2021-25"] = SPANS["2021-25"]
    M.SPANS["H2"] = SPANS["Jul-Dec 2026"]
    M.SPANS["H1"] = SPANS["Jan-Jun 2026"]
    orig_mu, orig_rf = A.member_units, AB.run_funded
    AB.run_funded = run_funded_fp
    out = {}
    try:
        for v, UB in books.items():
            A.member_units = lambda name, V, _U=UB: list(_U[name])
            o = {}
            for s in ("H1", "H2", "2021-25"):
                FIRST_PAY.clear()
                r = A.score({**A.BASE, "members": ["EMA", "MD", "SR"], "armed": False}, spans=(s,))[s]
                f3 = [(fp, bl) for n, fp, bl in FIRST_PAY if n == 63]
                r["fund_paid_share_3m"] = round(100.0 * sum(1 for fp, _ in f3 if fp) / len(f3), 1) if f3 else None
                fps = [fp for fp, _ in f3 if fp]
                r["first_pay_med_sessions"] = float(np.median(fps)) if fps else None
                o[{"H1": "Jan-Jun 2026", "H2": "Jul-Dec 2026"}.get(s, s)] = {
                    k: r.get(k) for k in ("p10", "f10", "s10", "dead10", "p20", "f20", "pass_med", "p60", "f60", "fund_paid_3m",
                                          "fund_lost_3m", "fund_paid_share_3m", "first_pay_med_sessions", "n", "tpw", "net",
                                          "per_month", "pf", "dd", "med_qty")}
            out[v] = o
            print(f"  25K {v}: " + " | ".join(f"{s} 2w {o[s]['p10']}/{o[s]['dead10']} 1st pay {o[s]['first_pay_med_sessions']} "
                                             f"paid {o[s]['fund_paid_share_3m']}% ${o[s]['per_month']}/mo" for s in o), flush=True)
    finally:
        A.member_units, AB.run_funded = orig_mu, orig_rf
    return out


# ================================================================================================ main
def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    from engine import lit
    # ---- EMA
    d = SE.load()
    E20e = SM.ema(np.asarray(d["c"], float), 20)
    rows = ema_rows()
    bad_e = 0
    for row in rows:
        a, b = ema_sim(row, d, E20e, None), SE.simulate(row, EMA_X, d)
        if abs(a["run_pts"] - (b[0] * float(row["risk"]) + SE.CPTS)) > 1e-6 or a["kind"] != b[2] or a["xi"] != b[1]:
            bad_e += 1
    say(f"EMA {len(rows)} trades, identity mismatches {bad_e}")
    # ---- S/R
    dS = SR.data()
    E20s = SM.ema(np.asarray(dS["c"], float), 20)
    T_live = SR.run_key(SR_KEY)
    bad_s = 0
    for x, r in T_live:
        a = sr_walk(*sr_seg(dS, x, E20s), x["e"], x["stop"], x["risk"], x["e"] + 2.0 * x["risk"], None)
        if abs(a[0] - r[0]) > 1e-6 or a[1] != r[1] or a[2] != r[2]:
            bad_s += 1
    say(f"S/R {len(T_live)} trades, identity mismatches {bad_s}")
    # ---- MACD
    M = lit.Market()
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **MD_CFG["gen"])
    E20m = SM.ema(X.c, 20)
    bad_m = 0
    for z in C:
        a, b = md_sim(X, z, None, E20m), SM.sim_x(X, z, MD_CFG["sim"])
        if (a is None) != (b is None) or (a and (any(abs(a[k] - b[k]) > 1e-9 for k in ("x0", "x1", "e", "ex", "pts"))
                                                 or a["kind"] != b["kind"])):
            bad_m += 1
    say(f"MACD {len(C)} candidates, identity mismatches {bad_m}")
    TV = {}
    for rn, rule in RULES.items():
        TV[("EMA", rn)] = ema_trades(rows, E20e, rule)
        TV[("MD", rn)] = md_trades(X, C, rule, E20m)
        TV[("SR", rn)] = sr_trades(T_live, E20s, rule if rule != ("fix", 2.0) else None)
    from tools import runlib as rl
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = base_s + [x for x in d["days"] if x > base_s[-1] and dt.date.fromisoformat(str(x)).weekday() < 5]
    sess = [str(x) for x in sess]
    chk = [x for x in sess if any(SPANS[s][0] <= x <= SPANS[s][1] for s in CHECK)]
    res = {"made": "2026-12-11", "identity_mismatches": {"EMA": bad_e, "SR": bad_s, "MD": bad_m}, "sessions_last": sess[-1],
           "costs": {"comm_rt": COMM, "entry_extra_pts": ENTRY_X, "stop_exit_extra_pts": EXIT_X, "stress_pts": STRESS},
           "money_500": {}, "money_500_stress": {}, "p": {}, "trades": {}}
    for (m, rn), T in TV.items():
        key = f"{m} {rn}"
        res["money_500"][key] = money(T, sess)
        res["money_500_stress"][key] = money(T, sess, stress=True)
        res.setdefault("money_500_meas", {})[key] = money(T, sess, stress="meas")
        res["trades"][key] = [{k: t[k] for k in ("day", "entry_t", "exit_t", "dir", "entry", "stop", "target", "exit",
                                                 "exit_kind", "risk", "mfe_r")} | {"R": round(t["run_pts"] / t["risk"], 3),
                                                                                    "mae_R": round(t["worst"] / t["risk"], 3),
                                                                                    "usd500": usd500(t)}
                              for t in T if t["day"] >= ("2021-01-01" if rn == "live" else "2026-09-01")]
        if rn != "live" and not (m == "SR" and rn == "T2"):
            res["p"][key] = round(perm_p(daily500(T, chk) - daily500(TV[(m, "live")], chk)), 4)
    for rn in RULES:
        if rn == "live":
            continue
        allv = sum((daily500(TV[(m, rn)], chk) for m in MEMBERS), np.zeros(len(chk)))
        all0 = sum((daily500(TV[(m, "live")], chk) for m in MEMBERS), np.zeros(len(chk)))
        res["p"][f"ALL {rn}"] = round(perm_p(allv - all0), 4)
        res["money_500"][f"ALL {rn}"] = money(sum((TV[(m, rn)] for m in MEMBERS), []), sess)
        res["money_500_stress"][f"ALL {rn}"] = money(sum((TV[(m, rn)] for m in MEMBERS), []), sess, stress=True)
        res["money_500_meas"][f"ALL {rn}"] = money(sum((TV[(m, rn)] for m in MEMBERS), []), sess, stress="meas")
    res["money_500"]["ALL live"] = money(sum((TV[(m, "live")] for m in MEMBERS), []), sess)
    res["money_500_stress"]["ALL live"] = money(sum((TV[(m, "live")] for m in MEMBERS), []), sess, stress=True)
    res["money_500_meas"]["ALL live"] = money(sum((TV[(m, "live")] for m in MEMBERS), []), sess, stress="meas")
    for k, v in res["money_500"].items():
        say(f"{k:10s} " + " | ".join(f"{s}: {v[s]['trades']} tr PF {v[s]['pf']} ${v[s]['per_month']:,}/mo DD ${v[s]['max_dd']:,}"
                                     for s in SPANS) + f" | p {res['p'].get(k)}")
    json.dump(res, open(os.path.join(HERE, "atlas_results.json"), "w"), indent=1, default=float)
    # ---- combined 25K
    lp = os.path.join(REPO, "research", "night-2026-11-30", "exits-atlas", "cache", "lit_units.pkl")
    LU = pickle.load(open(lp, "rb"))["LIT"]
    res["atlas_lit_units"] = len(LU)
    UV = {k: units(T, k[0]) for k, T in TV.items()}
    books = {"ATLAS live": {m: UV[(m, "live")] for m in MEMBERS}}
    for rn in RULES:
        if rn == "live":
            continue
        for m in MEMBERS:
            if m == "SR" and rn == "T2":
                continue
            books[f"{m} {rn}"] = {mm: UV[(mm, rn if mm == m else "live")] for mm in MEMBERS}
        books[f"ALL {rn}"] = {mm: UV[(mm, rn)] for mm in MEMBERS}
    say(f"ATLAS 25K scorer, {len(books)} books ...")
    res["atlas_25k"] = atlas25(books, sess, LU)
    json.dump(res, open(os.path.join(HERE, "atlas_results.json"), "w"), indent=1, default=float)
    say("-> atlas_results.json")


if __name__ == "__main__":
    main()
