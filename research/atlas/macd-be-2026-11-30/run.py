"""ATLAS MACD member: breakeven / profit lock (research/atlas/macd-be-2026-11-30/DESIGN.md). PAPER RESEARCH ONLY.
    python -X utf8 research/atlas/macd-be-2026-11-30/run.py  -> results.json next to this file
Reads second_model.json / tools/second_md.py; changes nothing (no live config, no engine code).
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
import logging  # noqa: E402
logging.getLogger("engine.sizing").setLevel(logging.ERROR)
from engine import costs as CO  # noqa: E402
from engine import lit  # noqa: E402
from tools import second_md as SM  # noqa: E402

CFG = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]["macd_sweep"]
GEN, SIM, FLT = CFG["gen"], CFG["sim"], CFG["flt"]
USD = float(CFG.get("usd", 500))
PV, TICK = 2.0, 0.25
ENTRY_X = (CO.ENTRY_SLIP_TICKS["ATLAS"] - 1) * TICK          # extra over the 1 tick the simulator books
EXIT_X = (CO.STOP_SLIP_TICKS_BY["ATLAS"] - 1) * TICK
SPANS = {"Jan-Jun 2026": ("2026-01-01", "2026-06-30"), "Jul-Nov 2026": ("2026-07-01", "2026-11-30"),
         "2021-25": ("2021-11-01", "2025-12-31")}
CHECK = ("Jul-Nov 2026", "2021-25")
VARS = {"V0 baseline (live)": None,
        "V1 BE+1.25 at +1R": ("be", 1.0, 1.25),
        "V2 BE+1.25 at +1.5R": ("be", 1.5, 1.25),
        "V3 BE+1.25 at +2R": ("be", 2.0, 1.25),
        "V4 BE+1.25 at +3R": ("be", 3.0, 1.25),
        "V5 lock +1R once +3R": ("lock", 3.0, 1.0),
        "V6 BE+1.25 on 5m close thru EMA20 after +2R": ("rev", 2.0, 1.25)}


def sim_v(X, z, rule, E20):
    """tools/second_md.sim_one for the live config (market entry, VIX target, 15-min check, live=False) + one stop-move
    rule. rule None == sim_one exactly (checked in main)."""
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
    cur, be_done, mfe, worst, armed = stop, False, 0.0, 0.0, False
    fill_t = Xt[x0]
    tc_done, cut = False, False
    k, N = x0, len(Xo)
    ex = kind = None
    while k < N:
        if Xd[k] != dday or Xm[k] >= 955:
            k -= 1; ex, kind = Xc[k] - dr * SM.SLIP, "flat"; break
        if cut:
            ex, kind = Xo[k] - dr * SM.SLIP, "cut"; break
        hi, lo = (Xh[k], Xl[k]) if dr > 0 else (-Xl[k], -Xh[k])
        op = Xo[k] * dr
        if lo <= cur * dr:
            ex = min(op, cur * dr) * dr - dr * SM.SLIP
            kind = "be" if be_done else "stop"
            worst = min(worst, (ex - e) * dr)
            break
        worst = min(worst, lo - e * dr)
        if hi >= tp * dr:
            ex = (max(op, tp * dr) if k > x0 else tp * dr) * dr
            kind = "target"; break
        mfe = max(mfe, (hi - e * dr) / risk)
        if rule is not None and not be_done:
            kd, trig, val = rule
            if kd == "be" and hi - e * dr >= trig * risk:
                cur, be_done = e + dr * val, True
            elif kd == "lock" and hi - e * dr >= trig * risk:
                cur, be_done = e + dr * val * risk, True
            elif kd == "rev":
                if hi - e * dr >= trig * risk:
                    armed = True
                j5 = int(Xk[k])
                if armed and Xe[k] == X.t[j5] + 300 and (X.c[j5] - E20[j5]) * dr < 0:
                    cur, be_done = e + dr * val, True
        if not tc_done and Xe[k] >= fill_t + 900:
            tc_done = True
            if not be_done and mfe < 0.5 and (Xc[k] - e) * dr < -0.3 * risk:
                cut = True
        k += 1
    if ex is None:
        return None
    pts = (ex - e) * dr
    return {"x0": int(x0), "x1": int(k), "e": float(e), "ex": float(ex), "risk": float(risk), "pts": float(pts),
            "worst": float(min(worst, pts)), "kind": kind, "tp": float(tp), "stop": float(stop), "mfe": float(mfe)}


def cost_usd(q, kind):
    return q * PV * (ENTRY_X + (0.0 if kind == "target" else EXIT_X))


def trades_of(X, C, rule, E20):
    outs = [sim_v(X, z, rule, E20) for z in C]
    T = SM.greedy(X, C, outs, FLT["kz"], FLT["maxpd"], SM.md_filter(FLT))
    out = []
    for z, r in T:
        q = SM.q_usd(USD, r["risk"])
        if q <= 0:
            continue
        rec = SM.tr_rec(X, z, r, q, "MACD-div")
        c = cost_usd(q, r["kind"])
        rec["usd"] = round(rec["pnl_usd"] - c, 2)
        rec["low_usd"] = round(rec["low"] - q * PV * ENTRY_X, 2)
        rec["mfe_r"] = round(r["mfe"], 2)
        out.append(rec)
    return out


def money(T, sess):
    out = {}
    for nm, (a, b) in SPANS.items():
        S = [d for d in sess if a <= d <= b]
        tt = [t for t in T if a <= t["day"] <= b]
        p = np.array([t["usd"] for t in tt]) if tt else np.zeros(0)
        byd = collections.defaultdict(float)
        for t in tt:
            byd[t["day"]] += t["usd"]
        dp = np.array([byd.get(d, 0.0) for d in S])
        eq = np.cumsum(dp)
        dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
        gl = -p[p < 0].sum()
        out[nm] = {"sessions": len(S), "trades": len(tt), "tpw": round(len(tt) / (len(S) / 5), 2),
                   "win": round(100.0 * float((p > 0).mean()), 1) if len(p) else None,
                   "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
                   "per_month": round(float(p.sum()) / (len(S) / 21)), "max_dd": round(dd),
                   "exits": dict(collections.Counter(t["exit_kind"] for t in tt))}
    return out


def eval50(T, sess, horizon=40):
    """Builder 50K eval at the $500 trades: target 3000, MLL 2000 EOD trail locked at +100, $1,000 day loss."""
    out = {}
    byd = collections.defaultdict(lambda: [0.0, 0.0])
    for t in sorted(T, key=lambda t: t["entry_t"]):
        d = byd[t["day"]]
        d[1] = min(d[1], d[0] + min(0.0, t["low_usd"]))
        d[0] += t["usd"]
    for nm, (a, b) in SPANS.items():
        S = [d for d in sess if a <= d <= b]
        p = np.array([byd[d][0] if d in byd else 0.0 for d in S])
        lo = np.array([byd[d][1] if d in byd else 0.0 for d in S])
        res, days_to = [], []
        for i in range(len(S)):
            bal = peak = 0.0
            floor, r = -2000.0, "OPEN"
            for k in range(i, min(len(S), i + horizon)):
                dp, dl = p[k], lo[k]
                if dl <= -1000:
                    dp, dl = -1000.0, -1000.0
                if bal + dl <= floor:
                    r = "FAIL"; break
                bal += dp; peak = max(peak, bal)
                floor = min(max(floor, peak - 2000.0), 100.0)
                if bal >= 3000:
                    r = "PASS"; days_to.append(k - i + 1); break
            if len(S) - i >= horizon or r != "OPEN":
                res.append(r)
        out[nm] = {"pass": round(100 * res.count("PASS") / len(res), 1) if res else None,
                   "fail": round(100 * res.count("FAIL") / len(res), 1) if res else None,
                   "sessions_to_pass_med": float(np.median(days_to)) if days_to else None}
    return out


def perm_p(diff, n=10000, seed=7):
    diff = np.asarray(diff, float)
    diff = diff[diff != 0]
    if not len(diff):
        return 1.0
    rng = np.random.default_rng(seed)
    obs = diff.mean()
    sg = rng.choice([-1.0, 1.0], size=(n, len(diff)))
    return float(((sg * diff).mean(axis=1) >= obs).sum() + 1) / (n + 1)


def holm(ps):
    ks = sorted(ps, key=lambda k: ps[k])
    m, run, out = len(ks), 0.0, {}
    for i, k in enumerate(ks):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = round(run, 4)
    return out


def atlas25(trades_by_var, sess):
    """tools/atlas.score with MACD alone (account_b need size on the Builder 25K, funded safe rule), no LIT interplay."""
    from tools import atlas as A
    from tools import second_mix as M
    from tools import second_robust as R
    M._UC["u"] = {"LIT": [], "Asia": [], "_asia_all": [], "EMA": [], "MD": [], "SR": [], "sessions": list(sess)}
    M.SPANS["2021-25"] = SPANS["2021-25"]
    M.SPANS["H2"] = SPANS["Jul-Nov 2026"]
    UV = {}
    for v, T in trades_by_var.items():
        U = R.units_of(T, "MD")
        kinds = {t["entry_t"]: t["exit_kind"] for t in T}
        for u in U:                                   # ATLAS costs (engine/costs.py) on the unit's points
            x = ENTRY_X + (0.0 if kinds[u["entry_t"]] == "target" else EXIT_X)
            u["pts"] = round(u["pts"] - x, 4)
            u["w1"] = round(min(u["w1"] - ENTRY_X, u["pts"]), 4)
        UV[v] = U
    orig = A.member_units
    out = {}
    try:
        for v, U in UV.items():
            A.member_units = lambda name, V, _U=U: list(_U)
            o = A.score({**A.BASE, "members": ["MD"], "armed": False}, spans=("H1", "H2", "2021-25"))
            out[v] = {{"H1": "Jan-Jun 2026", "H2": "Jul-Nov 2026"}.get(s, s):
                      {k: o[s].get(k) for k in ("p10", "f10", "s10", "p20", "f20", "pass_med", "p60", "f60", "fund_paid_3m",
                                                "fund_lost_3m", "n", "tpw", "net", "per_month", "pf", "dd", "med_qty")} for s in o}
    finally:
        A.member_units = orig
    return out


def nov30():
    e, s, lo, tgt = 27127.0, 27166.75, 26879.0, 26809.0
    risk = s - e
    out = {"facts": {"entry": e, "stop": s, "risk_pts": risk, "best_R": round((e - lo) / risk, 2), "target_R": round((e - tgt) / risk, 2)}}
    for v, rule in VARS.items():
        if rule is None:
            ex, why = s, "full stop 12:54 ET"
        elif rule[0] == "be":
            ex, why = e - rule[2], f"stop moved to {e - rule[2]:.2f} once +{rule[1]}R ({e - rule[1] * risk:.2f}); stopped at BE on the reversal"
        elif rule[0] == "lock":
            ex, why = e - rule[2] * risk, f"stop moved to {e - risk:.2f} (+1R) once +3R ({e - 3 * risk:.2f}); stopped there on the reversal"
        else:
            ex, why = e - rule[2], ("armed at +2R (27,047.50); the first 5m close above the 5m EMA 20 after that moved the stop to "
                                    "27,125.75 - at the latest during the 08:45-12:54 reversal (exact bar needs Nov 30 bars, not in data/ yet)")
        pts = e - ex
        out[v] = {"exit": round(ex, 2), "pts": round(pts, 2), "R": round(pts / risk, 2),
                  "usd_3mnq_model": round(pts * PV * 3, 2), "usd_3mnq_costs": round((pts - ENTRY_X - EXIT_X) * PV * 3 - 3 * CO.COMM_RT, 2),
                  "usd_1mnq_costs": round((pts - ENTRY_X - EXIT_X) * PV - CO.COMM_RT, 2), "how": why}
    return out


def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    M = lit.Market()
    X = SM.Ctx(M, lit.bars_1m(M))
    say(f"market {X.dates[0]}..{X.dates[-1]}, exec bars {len(X.Xt)}")
    C = SM.md_cands(X, **GEN)
    E20 = SM.ema(X.c, 20)
    say(f"{len(C)} candidates")
    # identity: the research copy with no rule == sim_one (live config)
    bad = 0
    for z in C:
        a, b = sim_v(X, z, None, E20), SM.sim_x(X, z, SIM)
        if (a is None) != (b is None) or (a and any(abs(a[k] - b[k]) > 1e-9 for k in ("x0", "x1", "e", "ex", "pts")) or
                                          (a and a["kind"] != b["kind"])):
            bad += 1
    say(f"identity vs sim_one: {bad} mismatches of {len(C)}")
    from tools import runlib as rl
    base_s = [d[0] for d in rl.load("baseline")["days"]]
    sess = base_s + [d for d in X.dates if d > base_s[-1] and dt.date.fromisoformat(d).weekday() < 5]
    TV = {v: trades_of(X, C, rule, E20) for v, rule in VARS.items()}
    st = json.load(open(os.path.join(ROOT, "research", "second", "md_best.json"), encoding="utf-8"))["trades"]
    b0 = {t["entry_t"] for t in TV["V0 baseline (live)"]}
    same = sum(1 for t in st if t["entry_t"] in b0)
    say(f"baseline {len(TV['V0 baseline (live)'])} trades; stored md_best {len(st)} trades, {same} same entries")
    res = {"made": "2026-11-30", "design": "research/atlas/macd-be-2026-11-30/DESIGN.md", "identity_mismatches": bad,
           "candidates": len(C), "sessions_last": sess[-1], "stored_md_best_same_entries": [same, len(st)],
           "costs": {"comm_rt": CO.COMM_RT, "entry_extra_pts": ENTRY_X, "stop_exit_extra_pts": EXIT_X},
           "money_500": {}, "eval_50k_500": {}, "p": {}, "nov30": nov30()}
    for v, T in TV.items():
        res["money_500"][v] = money(T, sess)
        res["eval_50k_500"][v] = eval50(T, sess)
    chk = [d for d in sess if any(SPANS[s][0] <= d <= SPANS[s][1] for s in CHECK)]
    def daily(T):
        b = collections.defaultdict(float)
        for t in T:
            b[t["day"]] += t["usd"]
        return np.array([b.get(d, 0.0) for d in chk])
    d0 = daily(TV["V0 baseline (live)"])
    for v in VARS:
        if VARS[v] is not None:
            res["p"][v] = round(perm_p(daily(TV[v]) - d0), 4)
    res["p_holm"] = holm(res["p"])
    say("atlas 25K scorer ...")
    try:
        res["atlas_25k"] = atlas25(TV, sess)
    except Exception as ex:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        res["atlas_25k"] = {"error": f"{ex.__class__.__name__}: {ex}"}
    # verdict
    B, B25 = res["money_500"]["V0 baseline (live)"], res["atlas_25k"].get("V0 baseline (live)") if isinstance(res["atlas_25k"], dict) else None
    for v in VARS:
        if VARS[v] is None:
            continue
        x, why = res["money_500"][v], []
        for s in ("Jan-Jun 2026", "Jul-Nov 2026"):
            if x[s]["net"] <= B[s]["net"]:
                why.append(f"{s} ${x[s]['net']:,} vs ${B[s]['net']:,}")
        if x["2021-25"]["net"] < B["2021-25"]["net"]:
            why.append(f"2021-25 ${x['2021-25']['net']:,} vs ${B['2021-25']['net']:,}")
        for s in SPANS:
            if abs(x[s]["trades"] - B[s]["trades"]) > 0.1 * B[s]["trades"]:
                why.append(f"{s} trades {x[s]['trades']} vs {B[s]['trades']}")
        if res["p_holm"][v] >= 0.05:
            why.append(f"Holm p {res['p_holm'][v]}")
        a25 = (res["atlas_25k"] or {}).get(v) if isinstance(res["atlas_25k"], dict) else None
        if a25 and B25:
            for s in a25:
                if a25[s]["f10"] > B25[s]["f10"] + 2:
                    why.append(f"25K 2-week fail {s} {a25[s]['f10']} vs {B25[s]['f10']}")
        res.setdefault("verdict", {})[v] = {"pass": not why, "why": why}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    for v in VARS:
        m = res["money_500"][v]
        say(f"{v:46s} " + " | ".join(f"{s}: {m[s]['trades']} tr {m[s]['tpw']}/wk PF {m[s]['pf']} ${m[s]['net']:,} "
                                       f"(${m[s]['per_month']:,}/mo) DD ${m[s]['max_dd']:,}" for s in SPANS))
        e = res["eval_50k_500"][v]
        say("      50K: " + " | ".join(f"{s} {e[s]['pass']}/{e[s]['fail']} med {e[s]['sessions_to_pass_med']}" for s in SPANS)
            + f" | p {res['p'].get(v)} holm {res['p_holm'].get(v)} | {res.get('verdict', {}).get(v)}")
        a = (res["atlas_25k"] or {}).get(v) if isinstance(res["atlas_25k"], dict) else None
        if a:
            say("      25K: " + " | ".join(f"{s} 2w {a[s]['p10']}/{a[s]['f10']} med {a[s]['pass_med']} f3m ${a[s]['fund_paid_3m']} "
                                          f"path ${a[s]['per_month']}/mo" for s in a))
    say("-> results.json")


if __name__ == "__main__":
    main()
