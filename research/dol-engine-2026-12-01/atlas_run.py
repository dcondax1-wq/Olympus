"""ATLAS part of the DOL engine test (DESIGN.md). PAPER RESEARCH ONLY.
    python -X utf8 research/dol-engine-2026-12-01/atlas_run.py   -> atlas_results.json
Research copies of the live member simulators (dol-targets-2026-12-01/atlas_run.py, identity-checked) with the hook grown to
{fix, locks[], cut_t} and weighted legs from hyb.plan. Money / 25K scorer / permutation helpers are reused from that file.
"""
from __future__ import annotations

import collections
import datetime as dt
import importlib.util
import json
import os
import pickle
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
_sp = importlib.util.spec_from_file_location("old_atlas", os.path.join(REPO, "research", "dol-targets-2026-12-01", "atlas_run.py"))
O = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(O)
sys.path.insert(0, HERE)
import hyb as HY  # noqa: E402

SE, SM, SR = O.SE, O.SM, O.SR
EMA_X, SR_KEY, MD_CFG = O.EMA_X, O.SR_KEY, O.MD_CFG
TICK, PV = O.TICK, O.PV
SPANS, CHECK, MEMBERS = O.SPANS, O.CHECK, O.MEMBERS
RULES = ("live",) + HY.VARIANTS
CH = collections.Counter()


def _locks(rule):
    return list(rule.get("locks") or [])


# ================================================================================================ EMA
def ema_sim(row, d, rule):
    """tools/second_ema.simulate for the live config + hooks (fix / locks / cut_t)."""
    dr = int(row["dir"])
    O_ = d["o"] * dr
    if dr > 0:
        Hh, Ll, Cc = d["h"], d["l"], d["c"]
    else:
        Hh, Ll, Cc = -d["l"], -d["h"], -d["c"]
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
    rule = rule or {}
    if rule.get("fix") is not None:
        tgt = e + rule["fix"] * risk
    locks, ct = _locks(rule), rule.get("cut_t")
    be, beo = EMA_X.get("be"), EMA_X.get("beo", 0.0)
    sp, mfe, worst = stop, 0.0, 0.0
    tt = d["t"]
    k, kind, ex = ei, None, None
    while k <= kf:
        op, hi, lo, cl = O_[k], Hh[k], Ll[k], Cc[k]
        if ct and k > ei and int(tt[k]) >= ct:
            ex = op - TICK; kind = "DOLX"; worst = min(worst, ex - e); break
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
        while locks and mfe >= locks[0][0] * risk - 1e-9:
            sp = max(sp, e + locks.pop(0)[1] * risk)
        k += 1
    if ex is None:
        return None
    return {"run_pts": ex - e, "kind": kind, "xi": min(k, kf), "ex": ex, "tgt": tgt, "risk": risk, "e": e,
            "stop": stop, "worst": min(worst, ex - e), "mfe_r": mfe / risk}


def combine(rs, ws, pk, kk, tname):
    """Weighted legs of one trade: P&L / market share weighted; exit = the latest leg."""
    if len(rs) == 1:
        r = dict(rs[0])
        r["mkt"] = 0.0 if str(r[kk]).upper() == tname.upper() else 1.0
        r["hit"] = str(r[kk]).upper() == tname.upper()
        return r
    r = dict(rs[-1])
    r[pk] = sum(w * x[pk] for w, x in zip(ws, rs))
    r["mkt"] = sum(w * (0.0 if str(x[kk]).upper() == tname.upper() else 1.0) for w, x in zip(ws, rs))
    r["worst"] = min(x["worst"] for x in rs)
    r["hit"] = str(rs[0][kk]).upper() == tname.upper()
    r[kk] = "+".join(str(x[kk]) for x in rs)
    return r


def count(rn, legs, r0, r, pk):
    if rn == "live":
        return
    CH[(rn, "n")] += 1
    CH[(rn, "changed")] += int(abs(r[pk] - r0[pk]) > 1e-9)
    if len(legs) > 1:
        CH[(rn, "legs")] += 1
        CH[(rn, "leg1_hit")] += int(bool(r["hit"]))


def ema_trades(rows, rn):
    d = SE.load()
    out = []
    for row in rows:
        r0 = ema_sim(row, d, None)
        dr = int(row["dir"])
        legs = [(1.0, {})]
        if rn != "live":
            tl = (r0["tgt"] - r0["e"]) / r0["risk"]
            legs = HY.plan(rn, int(d["t"][int(row["ei"])]), dr * r0["e"], dr, r0["risk"], tl, exit_t=int(d["t"][r0["xi"]]) + 300)
        rs = [ema_sim(row, d, hk) if hk else r0 for _, hk in legs]
        r = combine(rs, [w for w, _ in legs], "run_pts", "kind", "TARGET")
        r["xi"] = max(x["xi"] for x in rs)
        r["ex"] = r["e"] + r["run_pts"]
        r["tR"] = (r0["tgt"] - r0["e"]) / r0["risk"]
        count(rn, legs, r0, r, "run_pts")
        out.append(O.fact(r, dr, row["day"], int(d["t"][int(row["ei"])]), int(d["t"][r["xi"]]) + 300, "EMA"))
    return out


# ================================================================================================ S/R
def sr_walk(O_, H, L, Cc, tt, e, sp, risk, T, rule):
    """tools/second_sr._walk for the live combo (target 2R, no BE, 15-minute check) + hooks."""
    cur, moved, worst, mfe, cut = sp, False, 0.0, 0.0, False
    tcut = None
    rule = rule or {}
    if rule.get("fix") is not None:
        T = e + rule["fix"] * risk
    locks, ct = _locks(rule), rule.get("cut_t")
    nb = len(O_)
    for k in range(nb):
        if cut:
            px = O_[k] - TICK
            return (px - e, k, tcut, min(worst, px - e), mfe, T)
        if ct and k > 0 and int(tt[k]) >= ct:
            px = O_[k] - TICK
            return (px - e, k, "DOLX", min(worst, px - e), mfe, T)
        if L[k] <= cur:
            px = min(O_[k], cur) - TICK
            kk = "STOP" if not moved else "LOCK"
            return (px - e, k, kk, min(worst, px - e), mfe, T)
        worst = min(worst, L[k] - e)
        mfe = max(mfe, (H[k] - e) / risk)
        if H[k] >= T:
            px = max(O_[k], T) if k > 0 else T
            return (px - e, k, "TARGET", worst, mfe, T)
        while locks and mfe >= locks[0][0] - 1e-9:
            nc = max(cur, e + locks.pop(0)[1] * risk)
            moved = moved or nc > cur
            cur = nc
        if k == 2 and not moved and mfe < 0.5 and Cc[k] < e - 0.3 * risk and k + 1 < nb:
            cut, tcut = True, "T15"
        if k == nb - 1:
            px = Cc[k] - TICK
            return (px - e, k, "FLAT", min(worst, px - e), mfe, T)
    px = Cc[-1] - TICK
    return (px - e, nb - 1, "FLAT", min(worst, px - e), mfe, T)


def sr_trades(T_live, rn):
    d = SR.data()
    out = []
    E20 = np.zeros(len(d["c"]))
    for x, _ in T_live:
        e, sp, risk, dr = x["e"], x["stop"], x["risk"], x["dir"]
        seg = O.sr_seg(d, x, E20)[:4]
        kf = d["flat"][x["s"]]
        tt = d["t"][x["k0"]:kf + 1]

        def walk(rule):
            pts, off, kind, worst, mfe, Tf = sr_walk(*seg, tt, e, sp, risk, e + 2.0 * risk, rule)
            return {"run_pts": pts, "off": off, "kind": kind, "worst": worst, "mfe_r": mfe, "tgt": Tf}
        r0 = walk(None)
        legs = [(1.0, {})]
        if rn != "live":
            legs = HY.plan(rn, int(d["t"][x["k0"]]), dr * e, dr, risk, 2.0, exit_t=int(d["t"][x["k0"] + r0["off"]]) + 300)
        rs = [walk(hk) if hk else r0 for _, hk in legs]
        r = combine(rs, [w for w, _ in legs], "run_pts", "kind", "TARGET")
        r["off"] = max(z["off"] for z in rs)
        r["tR"] = 2.0
        count(rn, legs, r0, r, "run_pts")
        k_ex = x["k0"] + r["off"]
        r.update({"risk": risk, "e": e, "stop": sp, "ex": e + r["run_pts"]})
        last_kind = str(r["kind"]).split("+")[-1]
        exit_t = int(d["t"][k_ex]) + (0 if last_kind in ("T15", "DOLX") else 300)
        out.append(O.fact(r, dr, d["days"][x["s"]], int(d["t"][x["k0"]]), exit_t, "SR"))
    return out


# ================================================================================================ MACD
def md_sim(X, z, rule):
    """tools/second_md.sim_one for the live config (identity-checked) + hooks."""
    j, dr = z["j"], z["dir"]
    stop = z["stops"]["ext"]
    if j + 1 >= X.n or X.day[j + 1] != X.day[j]:
        return None
    Xo, Xh, Xl, Xc, Xt, Xe, Xm, Xd = X.Xo, X.Xh, X.Xl, X.Xc, X.Xt, X.Xe, X.Xm, X.Xday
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
    rule = rule or {}
    if rule.get("fix") is not None:
        tp = e + dr * rule["fix"] * risk
    locks, ct = _locks(rule), rule.get("cut_t")
    cur, lock_done, mfe, worst = stop, False, 0.0, 0.0
    fill_t = Xt[x0]
    tc_done, cut = False, None
    k, N = x0, len(Xo)
    ex = kind = None
    while k < N:
        if Xd[k] != dday or Xm[k] >= 955:
            k -= 1; ex, kind = Xc[k] - dr * SM.SLIP, "flat"; break
        if cut:
            ex, kind = Xo[k] - dr * SM.SLIP, cut; break
        if ct and k > x0 and int(Xt[k]) >= ct:
            ex, kind = Xo[k] - dr * SM.SLIP, "dolx"; break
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
        while locks and mfe >= locks[0][0] - 1e-9:
            nc = e + dr * locks.pop(0)[1] * risk
            if (nc - cur) * dr > 0:
                cur, lock_done = nc, True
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


def md_one(X, z, rn):
    r0 = md_sim(X, z, None)
    if r0 is None:
        return None
    dr = int(z["dir"])
    tl = abs(r0["tp"] - r0["e"]) / r0["risk"]
    legs = [(1.0, {})]
    if rn != "live":
        ex_t = int(X.Xt[r0["x1"]]) if r0["kind"] == "cut" else int(X.Xe[r0["x1"]])
        legs = HY.plan(rn, int(X.Xt[r0["x0"]]), r0["e"], dr, r0["risk"], tl, exit_t=ex_t)
    rs = [md_sim(X, z, hk) if hk else r0 for _, hk in legs]
    r = combine(rs, [w for w, _ in legs], "pts", "kind", "target")
    r["x1"] = max(x["x1"] for x in rs)
    r["ex"] = r["e"] + dr * r["pts"]
    r["tR"] = tl
    r["_legs"] = len(legs)
    r["_chg"] = abs(r["pts"] - r0["pts"]) > 1e-9
    return r


def md_trades(X, C, rn):
    FLT = MD_CFG["flt"]
    outs = [md_one(X, z, rn) for z in C]
    T = SM.greedy(X, C, outs, FLT["kz"], FLT["maxpd"], SM.md_filter(FLT))
    out = []
    for z, r in T:
        q = SM.q_usd(float(MD_CFG.get("usd", 500)), r["risk"])
        if q <= 0:
            continue
        if rn != "live":
            CH[(rn, "n")] += 1
            CH[(rn, "changed")] += int(r["_chg"])
            if r["_legs"] > 1:
                CH[(rn, "legs")] += 1
                CH[(rn, "leg1_hit")] += int(bool(r["hit"]))
        rk = dict(r)
        lk = str(r["kind"]).split("+")[-1]
        rk["kind"] = "cut" if lk == "dolx" else lk
        rec = SM.tr_rec(X, z, rk, q, "MACD-div")
        dr = int(rec["dir"])
        mkt = r["mkt"]
        usd = rec["pnl_usd"] - q * PV * (O.ENTRY_X + mkt * O.EXIT_X)
        out.append({"day": rec["day"], "entry_t": int(rec["entry_t"]), "exit_t": int(rec["exit_t"]), "dir": dr, "src": "MD",
                    "entry": rec["entry"], "stop": rec["stop"], "target": rec["target"], "exit": rec["exit"],
                    "exit_kind": str(r["kind"]).upper(), "risk": float(r["risk"]), "run_pts": float(r["pts"]),
                    "pts": float(r["pts"]), "mkt_share": mkt, "worst": float(r["worst"]), "mfe_r": round(float(r["mfe"]), 2),
                    "q": q, "usd500": round(usd, 2), "usd500_stress": round(usd - q * PV * O.STRESS, 2),
                    "hit": bool(r["hit"]), "tR": round(float(r["tR"]), 3)})
    return out


# ================================================================================================ main
def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    from engine import lit
    d = SE.load()
    rows = O.ema_rows()
    bad_e = 0
    for row in rows:
        a, b = ema_sim(row, d, None), SE.simulate(row, EMA_X, d)
        if abs(a["run_pts"] - (b[0] * float(row["risk"]) + SE.CPTS)) > 1e-6 or a["kind"] != b[2] or a["xi"] != b[1]:
            bad_e += 1
    say(f"EMA {len(rows)} trades, identity mismatches {bad_e}")
    dS = SR.data()
    T_live = SR.run_key(SR_KEY)
    bad_s = 0
    E20 = np.zeros(len(dS["c"]))
    for x, r in T_live:
        kf = dS["flat"][x["s"]]
        a = sr_walk(*O.sr_seg(dS, x, E20)[:4], dS["t"][x["k0"]:kf + 1], x["e"], x["stop"], x["risk"], x["e"] + 2.0 * x["risk"], None)
        if abs(a[0] - r[0]) > 1e-6 or a[1] != r[1] or a[2] != r[2]:
            bad_s += 1
    say(f"S/R {len(T_live)} trades, identity mismatches {bad_s}")
    M = lit.Market()
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **MD_CFG["gen"])
    bad_m = 0
    for z in C:
        a, b = md_sim(X, z, None), SM.sim_x(X, z, MD_CFG["sim"])
        if (a is None) != (b is None) or (a and (any(abs(a[k] - b[k]) > 1e-9 for k in ("x0", "x1", "e", "ex", "pts"))
                                                 or a["kind"] != b["kind"])):
            bad_m += 1
    say(f"MACD {len(C)} candidates, identity mismatches {bad_m}")
    TV = {}
    for rn in RULES:
        TV[("EMA", rn)] = ema_trades(rows, rn)
        TV[("MD", rn)] = md_trades(X, C, rn)
        TV[("SR", rn)] = sr_trades(T_live, rn)
        say(f"{rn} done")
    lv_e = [SE.simulate(row, EMA_X, d) for row in rows]
    bad_w = sum(1 for t, b in zip(TV[("EMA", "live")], lv_e) if abs(t["run_pts"] - (b[0] * t["risk"] + SE.CPTS)) > 1e-6)
    bad_w += sum(1 for t, (x, r) in zip(TV[("SR", "live")], T_live) if abs(t["run_pts"] - r[0]) > 1e-6)
    live_md = SM.greedy(X, C, [SM.sim_x(X, z, MD_CFG["sim"]) for z in C], MD_CFG["flt"]["kz"], MD_CFG["flt"]["maxpd"],
                        SM.md_filter(MD_CFG["flt"]))
    live_md = [(z, r) for z, r in live_md if SM.q_usd(float(MD_CFG.get("usd", 500)), r["risk"]) > 0]
    bad_w += abs(len(live_md) - len(TV[("MD", "live")])) + sum(
        1 for t, (z, r) in zip(TV[("MD", "live")], live_md) if abs(t["pts"] - r["pts"]) > 1e-9 or t["entry_t"] != int(X.Xt[r["x0"]]))
    say(f"wrapper identity mismatches (live lists): {bad_w}")
    from tools import runlib as rl
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = base_s + [x for x in d["days"] if x > base_s[-1] and dt.date.fromisoformat(str(x)).weekday() < 5]
    sess = [str(x) for x in sess]
    chk = [x for x in sess if any(SPANS[s][0] <= x <= SPANS[s][1] for s in CHECK)]
    res = {"made": "2026-12-01", "identity_mismatches": {"EMA": bad_e, "SR": bad_s, "MD": bad_m, "wrappers": bad_w},
           "sessions_last": sess[-1], "money_500": {}, "money_500_stress": {}, "p": {}, "changed": {}}
    for (m, rn), T in TV.items():
        key = f"{m} {rn}"
        res["money_500"][key] = O.money(T, sess)
        res["money_500_stress"][key] = O.money(T, sess, stress=True)
        if rn != "live":
            res["p"][key] = round(O.perm_p(O.daily500(T, chk) - O.daily500(TV[(m, "live")], chk)), 4)
    for rn in RULES:
        res["money_500"][f"ALL {rn}"] = O.money(sum((TV[(m, rn)] for m in MEMBERS), []), sess)
        res["money_500_stress"][f"ALL {rn}"] = O.money(sum((TV[(m, rn)] for m in MEMBERS), []), sess, stress=True)
        if rn == "live":
            continue
        allv = sum((O.daily500(TV[(m, rn)], chk) for m in MEMBERS), np.zeros(len(chk)))
        all0 = sum((O.daily500(TV[(m, "live")], chk) for m in MEMBERS), np.zeros(len(chk)))
        res["p"][f"ALL {rn}"] = round(O.perm_p(allv - all0), 4)
        n = CH[(rn, "n")]
        res["changed"][rn] = {"changed_pct": round(100.0 * CH[(rn, "changed")] / max(1, n), 1), "partial_trades": CH[(rn, "legs")],
                              "partial_hit_pct": round(100.0 * CH[(rn, "leg1_hit")] / CH[(rn, "legs")], 1) if CH[(rn, "legs")] else None}
    for k, v in res["money_500"].items():
        say(f"{k:13s} " + " | ".join(f"{s}: {v[s]['trades']} tr PF {v[s]['pf']} ${v[s]['per_month']:,}/mo DD ${v[s]['max_dd']:,}"
                                     for s in SPANS) + f" | p {res['p'].get(k)}")
    json.dump(res, open(os.path.join(HERE, "atlas_results.json"), "w"), indent=1, default=float)
    lp = os.path.join(REPO, "research", "night-2026-11-30", "exits-atlas", "cache", "lit_units.pkl")
    LU = pickle.load(open(lp, "rb"))["LIT"]
    UV = {k: O.units(T, k[0]) for k, T in TV.items()}
    books = {"ATLAS live": {m: UV[(m, "live")] for m in MEMBERS}}
    for rn in RULES[1:]:
        for m in MEMBERS:
            books[f"{m} {rn}"] = {mm: UV[(mm, rn if mm == m else "live")] for mm in MEMBERS}
        books[f"ALL {rn}"] = {mm: UV[(mm, rn)] for mm in MEMBERS}
    say(f"ATLAS 25K scorer, {len(books)} books ...")
    res["atlas_25k"] = O.atlas25(books, sess, LU)
    json.dump(res, open(os.path.join(HERE, "atlas_results.json"), "w"), indent=1, default=float)
    say("-> atlas_results.json")


if __name__ == "__main__":
    main()
