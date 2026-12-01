"""BLITZ night lane (DESIGN.md here, pre-registered). PAPER RESEARCH ONLY; reads the repo checkout, writes only next to this file.
    NUMBA_CACHE_DIR=<lane>/_nb PYTHONDONTWRITEBYTECODE=1 python -X utf8 blitz_night.py
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import pickle
import sys
import time
import types

import numpy as np

LANE = os.path.dirname(os.path.abspath(__file__))
REPO = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "research", "blitzmore"))

from tools import scalp_mo_lib as SM  # noqa: E402
SM.CACHE = os.path.join(LANE, "_nocache")                        # never write a bars pickle into the checkout
SM.pickle = types.SimpleNamespace(dump=lambda *a, **k: None, load=pickle.load)

import blitzmore as BM  # noqa: E402  (chdir to the repo; imports blitzv2, moretrades, blitz25k_lib, scalp_na_lib)

L, N, MT, BZ = BM.L, BM.N, BM.MT, BM.BZ
# the LIT ledger (research/handoff) is not in this checkout; LIT columns are info-only features, never used by today's rule
N.lit_trades = lambda: {}
N.lit_armed = lambda: {}
TICK, PV, COMM, USD = BM.TICK, BM.PV, BM.COMM, BM.USD
SPANS = {"2026 H1": (1, "H1"), "2026 Jul-Nov": (1, "H2"), "2021-25": (5, "R")}
SEAM = "2026-10-16"


# ------------------------------------------------------------------------------------------------ features
def weekly_bias(B5):
    """date -> sign of the prior ISO week's RTH move (last RTH close - first 09:30 open), from NQ 5m."""
    d, mod, o, c = B5["day"], B5["mod"], B5["o"], B5["c"]
    wk_open, wk_close = {}, {}
    for i in np.where((mod >= 570) & (mod + 5 <= 960))[0]:
        ds = B5["dates"][d[i]]
        w = dt.date.fromisoformat(ds).isocalendar()[:2]
        if w not in wk_open and mod[i] == 570:
            wk_open[w] = o[i]
        wk_close[w] = c[i]
    weeks = sorted(set(wk_open) & set(wk_close))
    out = {}
    for ds in B5["dates"]:
        w = dt.date.fromisoformat(ds).isocalendar()[:2]
        prev = [x for x in weeks if x < w]
        out[ds] = 0 if not prev else int(np.sign(wk_close[prev[-1]] - wk_open[prev[-1]]))
    return out


def vol_scale(B):
    """per-bar volume, PC bars after the seam divided by the measured MNQ/NQ ratio (median RTH day volume 20 after / 20 before)."""
    v = B["v"].astype(float).copy()
    dates = B["dates"][B["day"]]
    after = dates > SEAM
    if not after.any():
        return v, 1.0
    rth = (B["mod"] >= 570) & (B["mod"] + B["tf"] <= 960)
    dv = collections.defaultdict(float)
    for i in np.where(rth)[0]:
        dv[dates[i]] += v[i]
    ds = sorted(dv)
    pre = [dv[x] for x in ds if x <= SEAM][-20:]
    post = [dv[x] for x in ds if x > SEAM][:20]
    ratio = float(np.median(post) / np.median(pre))
    v[after] /= ratio
    return v, ratio


def rel_vol(B, v):
    """(day, check bucket) -> volume of the 30 minutes into the check; rv for every bar index = cur / mean(prior 14 sessions)."""
    mod, day, tf = B["mod"], B["day"], B["tf"]
    nd = int(day.max()) + 1
    S = np.full((nd, 10), np.nan)
    m = (mod >= 630) & (mod < 930)
    b = (mod - 630) // 30
    acc = np.zeros((nd, 10)); has = np.zeros((nd, 10), bool)
    np.add.at(acc, (day[m], b[m]), v[m])
    has[day[m], b[m]] = True
    S[has] = acc[has]
    ref = np.full((nd, 10), np.nan)
    for dd in range(nd):
        w = S[max(0, dd - 14):dd]
        if len(w):
            with np.errstate(all="ignore"):
                ref[dd] = np.nanmean(w, axis=0) if np.any(~np.isnan(w)) else np.nan
    return S, ref


# ------------------------------------------------------------------------------------------------ simulator (blitzmore.sim + keep mask + target pts)
def sim(B, v, keep_x=None, tgt_pts=None):
    v = {**BM.BASE, **v}
    G = L.base(B, "prng>=0.8", ("rth",))
    I, D = G["sig"].copy(), G["dir"].copy()
    atr, c0, tf = B["atr5"], B["c"], B["tf"]
    stp0 = c0[I] - D * v["stop_x"] * atr[I]
    keep = np.ones(len(I), bool)
    cm = B["mod"][I] + tf
    keep &= (cm >= v["cm_min"]) & (cm <= v["cm_max"])
    if keep_x is not None:
        keep &= keep_x(I, D)
    TP = tgt_pts(I) if tgt_pts is not None else None
    sel = np.where(keep)[0]
    o, h, l, c, mod, day, flat, t = B["o"], B["h"], B["l"], B["c"], B["mod"], B["day"], B["flat"], B["t"]
    hold = int(round(v["hold"] / tf))
    out, busy, cur, dn, dR = [], -1, -1, 0, 0.0
    for q in sel:
        s = int(I[q]); Dq = float(D[q])
        if day[s] != cur:
            cur, dn, dR = day[s], 0, 0.0
        if s < busy or dn >= v["maxday"] or dR <= -v["day_stop"]:
            continue
        fe = int(flat[s])
        if s + 1 > fe or mod[s] > 930:
            continue
        j = s + 1
        st = float(stp0[q])
        fill = float(o[j]) + Dq * TICK
        risk = Dq * (fill - st)
        if risk < TICK:
            busy = j
            continue
        tg = fill + Dq * float(TP[q]) if TP is not None else None
        stp, ext, mae, xp, xk, kind = st, fill, 0.0, None, j, None
        for i in range(j, fe + 1):
            first = i == j
            if not first and ((Dq > 0 and o[i] <= stp) or (Dq < 0 and o[i] >= stp)):
                xp, xk, kind = o[i] - Dq * TICK, i, "stop"; mae = max(mae, Dq * (fill - xp)); break
            if tg is not None and not first and ((Dq > 0 and o[i] >= tg + TICK) or (Dq < 0 and o[i] <= tg - TICK)):
                xp, xk, kind = o[i], i, "target"; break
            if (l[i] <= stp) if Dq > 0 else (h[i] >= stp):
                xp, xk, kind = stp - Dq * TICK, i, "stop"; mae = max(mae, Dq * (fill - xp)); break
            mae = max(mae, (fill - l[i]) if Dq > 0 else (h[i] - fill))
            if tg is not None and ((Dq > 0 and h[i] >= tg + TICK) or (Dq < 0 and l[i] <= tg - TICK)):
                xp, xk, kind = tg, i, "target"; break
            if i >= fe:
                xp, xk, kind = c[i] - Dq * TICK, i, "flat"; break
            if hold > 0 and i >= j + hold:
                xp, xk, kind = c[i] - Dq * TICK, i, "time"; break
            ext = max(ext, h[i]) if Dq > 0 else min(ext, l[i])
            if v["trail"] and Dq * (ext - fill) >= v["tstart"] * risk:
                nt = ext - Dq * v["trail"] * risk
                if Dq * (nt - stp) > 0:
                    stp = nt
        pts = Dq * (xp - fill)
        pm = pts * PV - COMM
        out.append({"day": str(B["dates"][day[j]]), "sig": s, "entry_t": int(t[j]), "exit_t": int(t[xk]) + 60 * tf, "dir": int(Dq),
                    "pts": pts, "risk_pts": risk, "exit_kind": kind, "pnl_pm": pm, "risk_pm": (risk + TICK) * PV + COMM,
                    "mae_pm": -mae * PV - COMM, "mod": int(mod[s]) + tf})
        busy = xk
        dn += 1
        dR += pm / ((risk + TICK) * PV + COMM)
    return out


def usd(T, risk_of=None, extra_ticks=0):
    out = []
    for t in T:
        r = risk_of(t) if risk_of else USD
        q = max(1, min(20, int(r / t["risk_pm"])))
        pm = t["pnl_pm"] - extra_ticks * 2 * TICK * PV
        out.append({**t, "pnl": q * pm, "low": min(0.0, q * t["mae_pm"]), "q": q})
    return out


def stats(T, S):
    Ts = [t for t in T if S[0] <= t["day"] <= S[-1]]
    nS = len(S)
    if not Ts:
        return {"n": 0, "tpw": 0.0, "pf": 0.0, "net": 0, "per_month": 0, "dd": 0, "win": 0.0}
    p = np.array([t["pnl"] for t in Ts])
    eq = np.cumsum(p)
    gl = -p[p < 0].sum()
    return {"n": len(Ts), "tpw": round(len(Ts) / (nS / 5), 2), "win": round(100 * float((p > 0).mean()), 1),
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl else 99.0, "net": round(float(p.sum())),
            "per_month": round(float(p.sum()) / (nS / 21)), "dd": round(float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()))}


def daily(T):
    d = collections.defaultdict(float)
    for t in T:
        d[t["day"]] += t["pnl"]
    return d


def per_month(T, S):
    return sum(t["pnl"] for t in T if S[0] <= t["day"] <= S[-1]) / (len(S) / 21)


# ------------------------------------------------------------------------------------------------ main
def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    B1, B5 = N.bars(1), N.bars(5)
    BB = {1: B1, 5: B5}
    S = {sp: N.sessions(BB[tf], k) for sp, (tf, k) in SPANS.items()}
    say(f"bars loaded; sessions {[(k, len(v), v[0], v[-1]) for k, v in S.items()]}")
    res = {"made": "2026-12-01", "design": "DESIGN.md (this folder)", "data": {
        "NQ_1m": f"{B1['dates'][0]} .. {B1['dates'][-1]}", "NQ_5m": f"{B5['dates'][0]} .. {B5['dates'][-1]}"}, "variants": {}}

    # parity: today's rule, this port vs blitzmore.sim vs the library
    ref = L.trades()
    base = {tf: sim(BB[tf], {}) for tf in (1, 5)}
    res["parity"] = {tf: {"lib": len(ref[tf]), "mine": len(base[tf]),
                          "same_entries": len({x["entry_t"] for x in ref[tf]} & {x["entry_t"] for x in base[tf]}),
                          "net_pm_lib": round(sum(x["pnl_pm"] for x in ref[tf]), 1), "net_pm_mine": round(sum(x["pnl_pm"] for x in base[tf]), 1)}
                     for tf in (1, 5)}
    say(f"parity {res['parity']}")

    # ---- features
    WB = weekly_bias(B5)
    wb = {tf: np.array([WB.get(ds, 0) for ds in BB[tf]["dates"]]) for tf in (1, 5)}
    G1 = L.base(B1, "prng>=0.8", ("rth",))
    h1 = [d for d in S["2026 H1"]]
    i1 = G1["sig"]
    m_h1 = (B1["dates"][B1["day"][i1]] >= h1[0]) & (B1["dates"][B1["day"][i1]] <= h1[-1])
    a1m, a5 = B1["atr"][i1[m_h1]], B1["atr5"][i1[m_h1]]
    k_tgt = float(1.5 * np.median(1.5 * a5 / a1m))
    r_1m_5m = float(np.median(a1m / a5))
    res["b3_calibration"] = {"k_atr1m": round(k_tgt, 3), "atr1m_over_atr5_median": round(r_1m_5m, 4), "n_h1_signals": int(m_h1.sum())}
    say(f"B3 calibration on Jan-Jun: k = {k_tgt:.2f} x ATR1m, ATR1m/ATR5 = {r_1m_5m:.3f}")
    RV = {}
    for tf in (1, 5):
        vv, ratio = vol_scale(BB[tf])
        Sv, ref_v = rel_vol(BB[tf], vv)
        RV[tf] = (Sv, ref_v, ratio)
    res["volume_seam_ratio_1m"] = round(RV[1][2], 3)
    say(f"volume seam ratio (1m, after/before {SEAM}) = {RV[1][2]:.2f}")

    def rv_of(tf, I):
        B = BB[tf]
        Sv, ref_v, _ = RV[tf]
        T = B["mod"][I] + B["tf"]
        b = (T - 660) // 30
        dd = B["day"][I]
        ok = (b >= 0) & (b < 10)
        out = np.full(len(I), np.nan)
        out[ok] = Sv[dd[ok], b[ok]] / ref_v[dd[ok], b[ok]]
        return out

    def keep_weekly(tf):
        return lambda I, D: (wb[tf][BB[tf]["day"][I]] == 0) | (wb[tf][BB[tf]["day"][I]] == D.astype(int))

    def keep_rv(tf):
        return lambda I, D: ~(rv_of(tf, I) < 1.0)          # nan (no history) = keep

    def tgt_atr(tf):
        if tf == 1:
            return lambda I: k_tgt * B1["atr"][I]
        return lambda I: k_tgt * r_1m_5m * B5["atr"][I]

    def risk_weekly(tf):
        B = BB[tf]
        def f(t):
            w = wb[tf][B["day"][t["sig"]]]
            return USD if w == 0 else (225.0 if w == t["dir"] else 75.0)
        return f

    def keep_skip15(tf):
        B = BB[tf]
        return lambda I, D: ~(((B["mod"][I] + B["tf"]) < 585) | ((B["mod"][I] + B["tf"]) >= 945))

    VAR = collections.OrderedDict([
        ("V0 today", {}),
        ("B1 weekly bias filter", {"keep": keep_weekly}),
        ("B2 weekly bias size 1.5x / 0.5x", {"risk": risk_weekly}),
        ("B3 target k x ATR14(1m)", {"tgt": tgt_atr}),
        ("B4 relative volume >= 1", {"keep": keep_rv}),
        ("S0 no entry first / last 15 min (no-op check)", {"keep": keep_skip15}),
    ])

    RAW, TV = {}, {}

    def run(nm, spec):
        raw = {tf: (base[tf] if not spec.get("keep") and not spec.get("tgt") else
                    sim(BB[tf], {}, spec["keep"](tf) if spec.get("keep") else None, spec["tgt"](tf) if spec.get("tgt") else None)) for tf in (1, 5)}
        RAW[nm] = raw
        TV[nm] = {tf: usd(raw[tf], spec["risk"](tf) if spec.get("risk") else None) for tf in (1, 5)}
        TV[nm + "|tick"] = {tf: usd(raw[tf], spec["risk"](tf) if spec.get("risk") else None, extra_ticks=1) for tf in (1, 5)}

    for nm, spec in VAR.items():
        run(nm, spec)
        say(f"ran {nm}: {len(RAW[nm][1])} / {len(RAW[nm][5])} trades")

    T0 = TV["V0 today"]

    def score(nm):
        o = {"spans": {}, "tick1": {}, "years": {}}
        for sp, (tf, k) in SPANS.items():
            Ss = S[sp]
            st = stats(TV[nm][tf], Ss)
            ev = MT.span_stats(TV[nm][tf], Ss, Ss[0], Ss[-1])
            st["b25k"], st["rapid25k"], st["k50"] = ev["evals"]["25K"], ev["evals"]["Rapid25K"], ev["evals"]["50K"]
            o["spans"][sp] = st
            sx = stats(TV[nm + "|tick"][tf], Ss)
            o["tick1"][sp] = {"pf": sx["pf"], "per_month": sx["per_month"]}
        for y in BZ.YEARS:
            Sy = [d for d in S["2021-25"] if d.startswith(y)]
            o["years"][y] = round(per_month(TV[nm][5], Sy))
        o["walk_forward"] = BZ.walk(TV[nm][5], B5, T0[5]) if nm != "V0 today" else "-"
        return o

    def diff_all(nm):
        parts = []
        for sp, (tf, _) in SPANS.items():
            da, db = daily(TV[nm][tf]), daily(T0[tf])
            parts.append(np.array([da.get(s, 0.0) - db.get(s, 0.0) for s in S[sp]]))
        return np.concatenate(parts)

    rng = np.random.default_rng(11)

    def placebo(nm, kind):
        """percentile of the variant's $/month among 500 random versions (same share skipped / same labels shuffled), per span."""
        out = {}
        for sp, (tf, _) in SPANS.items():
            Ss = S[sp]
            b = [t for t in T0[tf] if Ss[0] <= t["day"] <= Ss[-1]]
            vpm = per_month(TV[nm][tf], Ss)
            sims = []
            if kind == "skip":
                kept = {t["entry_t"] for t in TV[nm][tf] if Ss[0] <= t["day"] <= Ss[-1]}
                share = len([t for t in b if t["entry_t"] in kept]) / max(1, len(b))
                for _ in range(500):
                    m = rng.random(len(b)) < share
                    sims.append(sum(t["pnl"] for t, k in zip(b, m) if k) / (len(Ss) / 21))
            else:   # shuffle size labels among the same trades
                v = [t for t in TV[nm][tf] if Ss[0] <= t["day"] <= Ss[-1]]
                risks = np.array([t["q"] * t["risk_pm"] for t in v])
                base_q = np.array([max(1, min(20, int(USD / t["risk_pm"]))) for t in v])
                mult = np.array([t["q"] for t in v]) / base_q
                pm = np.array([t["pnl_pm"] for t in v])
                for _ in range(500):
                    mm = rng.permutation(mult)
                    q = np.maximum(1, np.minimum(20, np.floor(mm * base_q)))
                    sims.append(float((q * pm).sum()) / (len(Ss) / 21))
                _ = risks
            sims = np.array(sims)
            out[sp] = {"variant_pm": round(vpm), "placebo_median_pm": round(float(np.median(sims))),
                       "pctile": round(100 * float((sims < vpm).mean()), 1)}
        return out

    b = None
    for nm in VAR:
        o = score(nm)
        if nm != "V0 today":
            o["p_raw"] = BM.perm_p(diff_all(nm))
            kind = "skip" if nm.startswith(("B1", "B4")) else ("size" if nm.startswith("B2") else None)
            o["placebo"] = placebo(nm, kind) if kind else None
        res["variants"][nm] = o
        if nm == "V0 today":
            b = o["spans"]
        s = o["spans"]
        say(f"{nm:42s} " + " | ".join(f"{k}: {s[k]['tpw']}/wk PF {s[k]['pf']} ${s[k]['per_month']:,}/mo DD {s[k]['dd']}" for k in SPANS)
            + f" | p {o.get('p_raw')}")

    def rules(o):
        s, x = o["spans"], o["tick1"]
        pick = s["2026 H1"]["pf"] > b["2026 H1"]["pf"] and s["2026 H1"]["per_month"] >= b["2026 H1"]["per_month"]
        chk = (s["2026 Jul-Nov"]["pf"] > b["2026 Jul-Nov"]["pf"] and s["2026 Jul-Nov"]["per_month"] >= b["2026 Jul-Nov"]["per_month"]
               and s["2021-25"]["per_month"] >= b["2021-25"]["per_month"] and s["2021-25"]["per_month"] > 0)
        trades = all(s[k]["tpw"] >= 0.75 * b[k]["tpw"] for k in SPANS)
        tick = all((x[k]["pf"] or 0) > 1.0 for k in SPANS)
        ev = all(s[k][a]["pass"] >= b[k][a]["pass"] and s[k][a]["fail"] <= b[k][a]["fail"]
                 for k in ("2026 H1", "2026 Jul-Nov") for a in ("b25k", "k50"))
        return {"pick": bool(pick), "check": bool(chk), "trades": bool(trades), "tick": bool(tick), "evals": bool(ev)}

    surv = []
    for nm in ("B1 weekly bias filter", "B2 weekly bias size 1.5x / 0.5x", "B3 target k x ATR14(1m)", "B4 relative volume >= 1"):
        r = rules(res["variants"][nm])
        res["variants"][nm]["rules"] = r
        if r["pick"] and r["check"]:
            surv.append(nm)
    say(f"PICK + CHECK survivors: {surv}")
    spec5 = {}
    for nm in surv:
        spec5.update(VAR[nm])
    if len([n for n in surv if VAR[n].get("keep")]) > 1:   # two filters -> both
        ks = [VAR[n]["keep"] for n in surv if VAR[n].get("keep")]
        spec5["keep"] = lambda tf: (lambda I, D: np.logical_and.reduce([k(tf)(I, D) for k in ks]))
    nm5 = "B5 combination of survivors" + ("" if surv else " (none = today)")
    VAR[nm5] = spec5
    run(nm5, spec5)
    o = score(nm5)
    o["p_raw"] = BM.perm_p(diff_all(nm5)) if surv else 1.0
    o["placebo"] = None
    o["rules"] = rules(o) if surv else {"pick": False, "check": False, "trades": True, "tick": True, "evals": True}
    res["variants"][nm5] = o
    s = o["spans"]
    say(f"{nm5}: " + " | ".join(f"{k}: PF {s[k]['pf']} ${s[k]['per_month']:,}/mo" for k in SPANS))

    tests = [n for n in res["variants"] if n.startswith("B")]
    adj = BM.holm([res["variants"][n]["p_raw"] for n in tests])
    for n, a in zip(tests, adj):
        r = res["variants"][n]
        r["p_holm"] = round(a, 4)
        R = r["rules"]
        core = R["pick"] and R["check"] and R["trades"] and R["tick"]
        r["verdict"] = "PASS" if core and a <= 0.05 and R["evals"] else ("WATCH" if core else "NO")
    s0 = res["variants"]["S0 no entry first / last 15 min (no-op check)"]
    s0["identical_to_today"] = all(len(RAW["S0 no entry first / last 15 min (no-op check)"][tf]) == len(base[tf]) for tf in (1, 5))
    res["holm_family"] = len(tests)

    # ---- paper / forward status from the repo's fresh replay summary (the PC's real paper ledger is not in the cloud)
    try:
        d = json.load(open(os.path.join(REPO, "tools/web_public/nq/strats/blitz.json")))
        tr = [x for x in d["trades"] if x[1] > SEAM]
        u = np.array([x[10] for x in tr], float)
        res["replay_since_seam"] = {"from": "2026-10-19", "to": d["data_to"]["backtest"], "n": len(tr), "net": round(float(u.sum())),
                                    "pf": round(float(u[u > 0].sum() / -u[u < 0].sum()), 2) if (u < 0).any() else None,
                                    "win": round(100 * float((u > 0).mean()), 1),
                                    "note": d["data_to"].get("paper_note")}
    except Exception as e:  # noqa: BLE001
        res["replay_since_seam"] = {"error": str(e)}

    json.dump(res, open(os.path.join(LANE, "results.json"), "w"), indent=1, default=float)
    say("done -> results.json")


if __name__ == "__main__":
    main()
