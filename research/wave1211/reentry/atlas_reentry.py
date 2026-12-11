"""WAVE 1211 reentry, ATLAS part (DESIGN.md E1/E2, M1/M2, S1/S2, A1). PAPER RESEARCH ONLY.
    python -X utf8 research/wave1211/reentry/atlas_reentry.py -> atlas_results.json
Base = the identity-checked live member copies in research/dol-targets-2026-12-01/atlas_run.py (rule "live").
Re-entry: after a member STOP, the member's NEXT own candidate that day, same direction, entry after the stop (one shot);
stop 1 tick beyond the extreme of the run from the original entry to the new signal (or the candidate's own stop if further);
the member's own target / management recomputed; $500 / risk in micros; live ATLAS costs and the measured +4.9 ticks line."""
from __future__ import annotations
import collections, datetime as dt, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01")); sys.path.insert(0, HERE)
import atlas_run as AR  # noqa: E402  (chdir REPO)
from lit_reentry import t_sf  # noqa: E402
SE, SM, SR = AR.SE, AR.SM, AR.SR
TICK, PV = 0.25, AR.PV
MEAS_X = 4.9 * TICK
WIN_S = 7200
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-11-01", "2025-12-31"),
         "12 months": ("2025-12-01", "2026-12-31")}
PLAN25 = {"start": 25000, "target": 1500, "mll": 1000, "lock_above": 100, "min_days_eval": 1, "eval_consistency": None}
t0 = time.time()


def say(*a):
    print(f"[{time.time() - t0:5.0f}s]", *a, flush=True)


def qty(t):
    q = int(AR.USD / (t["risk"] * PV))
    return max(1, min(40, q)) if t["src"] == "EMA" else max(0, min(40, q))


def finish(t):
    """$ lines: backtest cost (atlas_run.usd500), measured +4.9 ticks, intraday low for the eval."""
    if "usd500" not in t:
        u = AR.usd500(t)
        if u is None:
            return None
        t["q"] = qty(t); t["usd500"] = round(u, 2)
    q = t["q"]
    t["meas"] = round(t["usd500"] + q * PV * (AR.ENTRY_X - MEAS_X), 2)
    t["low"] = min(0.0, t["usd500"], PV * q * (float(t["worst"]) - AR.ENTRY_X) - q * AR.COMM)
    return t


# ================================================================================================ EMA
def ema_part():
    d = SE.load()
    E20 = SM.ema(np.asarray(d["c"], float), 20)
    df = SE.candidates()
    m = SE.entry_mask(df, AR.EMA_E)
    rows = AR.ema_rows()
    base = AR.ema_trades(rows, E20, "live")
    assert len(base) == len(rows)
    Ll = {1: d["l"], -1: -d["h"]}
    Cc = {1: d["c"], -1: -d["c"]}
    idx = np.flatnonzero(m)
    by_day = collections.defaultdict(list)
    for j in idx:
        by_day[df.at[j, "day"]].append(j)
    for t in base:
        t["_ok"] = True
    out = {"E1": [], "E2": []}
    info = collections.Counter()
    for row, t in zip(rows, base):
        r = AR.ema_sim(row, d, E20, None)
        if r["kind"] != "STOP":
            continue
        info["stops"] += 1
        dr, xi, ei0 = int(row["dir"]), int(r["xi"]), int(row["ei"])
        nxt = None
        for j in by_day[row["day"]]:
            rw = df.iloc[j]
            if int(rw["dir"]) == dr and int(rw["sig"]) >= xi:
                nxt = rw; break
        if nxt is None:
            info["no_next"] += 1; continue
        info["next"] += 1
        sig = int(nxt["sig"])
        lvl0 = float(row["stop"]) + TICK + float(row["sdepth"]) * float(d["atr"][int(row["sig"])])
        held = Cc[dr][sig] > lvl0
        exit_t = int(d["t"][xi]) + 300
        mins = (int(d["t"][int(nxt["ei"])]) - exit_t) / 60
        ext = float(Ll[dr][ei0:sig + 1].min())
        stop = min(float(nxt["stop"]), ext - TICK)
        risk = float(nxt["e"]) - stop
        if not (SE.MIN_STOP <= risk <= SE.MAX_STOP):
            info["stop_out_of_range"] += 1; continue
        rw2 = nxt.copy(); rw2["stop"] = stop; rw2["risk"] = risk
        r2 = AR.ema_one(rw2, d, E20, "live", [])
        if r2 is None:
            info["no_target"] += 1; continue
        f = AR.fact(r2, dr, nxt["day"], int(d["t"][int(nxt["ei"])]), int(d["t"][r2["xi"]]) + 300, "EMA")
        f.update({"mins_after_stop": round(mins), "level_held": bool(held), "prev_usd": None, "reentry": True})
        if finish(f) is None:
            continue
        out["E2"].append(f)
        if held and mins <= WIN_S / 60:
            out["E1"].append(f)
    for t in base:
        finish(t)
    return base, out, dict(info)


# ================================================================================================ MACD
def md_part():
    from engine import lit
    M = lit.Market()
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **AR.MD_CFG["gen"])
    E20 = SM.ema(X.c, 20)
    FLT = AR.MD_CFG["flt"]
    filt = SM.md_filter(FLT)
    outs = [AR.md_one(X, z, "live", E20, []) for z in C]
    T = SM.greedy(X, C, outs, FLT["kz"], FLT["maxpd"], filt)
    base = AR.md_trades(X, C, "live", E20, [])
    def conv(z, r):
        q = SM.q_usd(float(AR.MD_CFG.get("usd", 500)), r["risk"])
        if q <= 0:
            return None
        rk = dict(r); rk["kind"] = str(r["kind"]).split("+")[-1]
        rec = SM.tr_rec(X, z, rk, q, "MACD-div")
        mkt = 0.0 if r["kind"] == "target" else 1.0
        usd = rec["pnl_usd"] - q * PV * (AR.ENTRY_X + mkt * AR.EXIT_X)
        return {"day": rec["day"], "entry_t": int(rec["entry_t"]), "exit_t": int(rec["exit_t"]), "dir": int(rec["dir"]), "src": "MD",
                "entry": rec["entry"], "stop": rec["stop"], "target": rec["target"], "exit": rec["exit"],
                "exit_kind": str(r["kind"]).upper(), "risk": float(r["risk"]), "run_pts": float(r["pts"]), "pts": float(r["pts"]),
                "mkt_share": mkt, "worst": float(r["worst"]), "mfe_r": round(float(r["mfe"]), 2), "q": q,
                "usd500": round(usd, 2), "hit": r["kind"] == "target"}
    chk = [conv(z, r) for z, r in T]
    chk = [c for c in chk if c]
    assert len(chk) == len(base) and all(abs(a["usd500"] - b["usd500"]) < 1e-6 for a, b in zip(chk, base)), "MD base identity"
    ok = [(i, z, r) for i, (z, r) in enumerate(zip(C, outs)) if r is not None and filt(z["f"]) and SM.in_kz(int(X.Xm[r["x0"]]), FLT["kz"])]
    out = {"M1": [], "M2": []}
    info = collections.Counter()
    for z, r in T:
        if SM.q_usd(500.0, r["risk"]) <= 0 or r["kind"] != "stop":
            continue
        info["stops"] += 1
        dr, dday = int(z["dir"]), int(X.Xday[r["x0"]])
        nxt = None
        for i, z2, r2 in ok:
            if r2["x0"] > r["x1"] and int(X.Xday[r2["x0"]]) == dday and int(z2["dir"]) == dr:
                nxt = (z2, r2); break
            if int(X.Xday[r2["x0"]]) > dday:
                continue
        if nxt is None:
            info["no_next"] += 1; continue
        info["next"] += 1
        z2, r2 = nxt
        held = (X.c[z2["j"]] - z["level"]) * dr > 0
        mins = (int(X.Xt[r2["x0"]]) - int(X.Xt[r["x1"]]) - 60) / 60
        seg = slice(r["x0"], r2["x0"])
        ext = X.Xl[seg].min() if dr > 0 else X.Xh[seg].max()
        stop = min(z2["stops"]["ext"] * dr, (ext - dr * TICK) * dr) * dr
        z3 = dict(z2); z3["stops"] = {"ext": float(stop)}
        r3 = AR.md_sim(X, z3, None, E20)
        if r3 is None:
            info["stop_out_of_range_or_no_target"] += 1; continue
        r3["hit"] = r3["kind"] == "target"
        f = conv(z3, r3)
        if f is None:
            continue
        f.update({"mins_after_stop": round(mins), "level_held": bool(held), "reentry": True})
        finish(f)
        out["M2"].append(f)
        if held and mins <= WIN_S / 60:
            out["M1"].append(f)
    for t in base:
        finish(t)
    return base, out, dict(info)


# ================================================================================================ NY reclaim (S/R)
def sr_part():
    d = SR.data()
    E20 = SM.ema(np.asarray(d["c"], float), 20)
    key = AR.SR_KEY
    T_live = SR.run_key(key)
    base = AR.sr_trades(T_live, E20, "live")
    oc = SR.oc_of(key, d)
    cb = (key["tg"], key["bk"], key["be"], key["tc"])
    a_w, z_w = SR.WINDOWS[key["win"]]
    LV = SR.levels(d, SR.LV_SETS[key["lv"]])
    out = {"S1": [], "S2": []}
    info = collections.Counter()
    for x, r in T_live:
        if r[2] != "STOP":
            continue
        info["stops"] += 1
        dr, s, kst = x["dir"], x["s"], x["k0"] + r[1]
        nxt = None
        for x2 in oc:
            if x2["s"] == s and x2["dir"] == dr and x2["sig"] >= kst and a_w <= x2["mod"] < z_w \
                    and x2["risk"] <= key.get("max_stop", 80.0) and x2["tab"].get(cb) is not None:
                nxt = x2; break
        if nxt is None:
            info["no_next"] += 1; continue
        info["next"] += 1
        p0 = [p for p, nm, fr in LV[s] if nm == x["nm"]]
        held = bool(p0) and (d["c"][nxt["sig"]] - p0[0]) * dr > 0
        mins = (int(d["t"][nxt["k0"]]) - int(d["t"][kst]) - 300) / 60
        Ld = d["l"] if dr > 0 else -d["h"]
        ext = float(Ld[x["k0"]:nxt["sig"] + 1].min())
        sp = min(nxt["stop"], ext - TICK)
        e = nxt["e"]; risk = e - sp
        if not (6.0 <= risk <= key.get("max_stop", 80.0)):
            info["stop_out_of_range"] += 1; continue
        x3 = dict(nxt); x3["stop"] = sp; x3["risk"] = risk
        seg = AR.sr_seg(d, x3, E20)
        pts, off, kind, worst, mfe, Tf = AR.sr_walk(*seg, e, sp, risk, e + 2.0 * risk, None)
        rr = {"run_pts": pts, "off": off, "kind": kind, "worst": worst, "mfe_r": mfe, "tgt": Tf, "hit": kind == "TARGET",
              "tR": 2.0, "risk": risk, "e": e, "stop": sp, "ex": e + pts}
        last = str(kind).split("+")[-1]
        exit_t = int(d["t"][x3["k0"] + off]) + (0 if last in ("T15", "EMA20") else 300)
        f = AR.fact(rr, dr, d["days"][s], int(d["t"][x3["k0"]]), exit_t, "SR")
        f.update({"mins_after_stop": round(mins), "level_held": held, "reentry": True})
        if finish(f) is None:
            continue
        out["S2"].append(f)
        if held and mins <= WIN_S / 60:
            out["S1"].append(f)
    for t in base:
        finish(t)
    return base, out, dict(info)


# ================================================================================================ stats
def sessions():
    d = SE.load()
    return [str(x) for x in d["days"] if str(x) >= "2021-11-01" and dt.date.fromisoformat(str(x)).weekday() < 5]


def eval_block(T, S, plan, a, b, key="usd500"):
    from engine.analytics import simulate_eval
    tr = [{"day": t["day"], "pnl": t[key], "low": min(t["low"], t[key])} for t in T]
    import tools.runlib as rl
    D = rl.days_of(tr, S)
    pn, lo = [x["pnl"] for x in D], [x["low"] for x in D]
    st = [i for i, x in enumerate(S) if a <= x <= b]
    res = [simulate_eval(pn[i:i + 30], plan, lo[i:i + 30]) for i in st]
    n = len(res) or 1
    o = {}
    for H in (10, 30):
        o[f"p{H}"] = round(100 * sum(r["result"] == "PASS" and r["days"] <= H for r in res) / n, 1)
        o[f"f{H}"] = round(100 * sum(r["result"] == "FAIL" and r["days"] <= H for r in res) / n, 1)
    ps = [r["days"] for r in res if r["result"] == "PASS"]
    o["pass_med"] = float(np.median(ps)) if ps else None
    return o


def money(T, S, key="usd500"):
    p = np.array([t[key] for t in T]) if T else np.zeros(0)
    byd = collections.defaultdict(float)
    for t in T:
        byd[t["day"]] += t[key]
    eq = np.cumsum([byd.get(x, 0.0) for x in S])
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
    gl = -p[p < 0].sum()
    return {"n": len(T), "tpw": round(len(T) / (len(S) / 5), 2), "win": round(100 * float((p > 0).mean()), 1) if len(p) else None,
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl else (None if not len(p) else 99.0), "net": round(float(p.sum())),
            "per_month": round(float(p.sum()) / (len(S) / 21)), "dd": round(dd)}


def stats(T, Sall, ev=True):
    from engine.analytics import PLANS
    o = {}
    for sp, (a, b) in SPANS.items():
        S = [x for x in Sall if a <= x <= b]
        TT = [t for t in T if a <= t["day"] <= b]
        o[sp] = money(TT, S) | {"meas49": money(TT, S, "meas")}
        if ev and sp != "12 months":
            o[sp]["e25"] = eval_block(T, Sall, PLAN25, a, b)
            o[sp]["e50"] = eval_block(T, Sall, PLANS["builder_50k"], a, b)
    return o


def tp(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return 1.0
    return t_sf(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))), len(x) - 1)


def overlap_opp(t, others):
    return [o for o in others if o["dir"] != t["dir"] and o["entry_t"] < t["exit_t"] and t["entry_t"] < o["exit_t"]]


def main():
    Sall = sessions()
    bE, oE, iE = ema_part(); say("EMA base", len(bE), {k: len(v) for k, v in oE.items()}, iE)
    bS, oS, iS = sr_part(); say("SR base", len(bS), {k: len(v) for k, v in oS.items()}, iS)
    bM, oM, iM = md_part(); say("MD base", len(bM), {k: len(v) for k, v in oM.items()}, iM)
    base = {"EMA": bE, "MD": bM, "SR": bS}
    allbase = bE + bM + bS
    lit = []
    lp = os.path.join(HERE, "lit_times.json")
    if os.path.exists(lp):
        lit = [x for x in json.load(open(lp)) if x["v"] == "base"]
    V = {**oE, **oM, **oS}
    V["A1"] = oE["E1"] + oM["M1"] + oS["S1"]
    mem_of = {"E1": "EMA", "E2": "EMA", "M1": "MD", "M2": "MD", "S1": "SR", "S2": "SR", "A1": None}
    res = {"made": "2026-12-11", "info": {"EMA": iE, "MD": iM, "SR": iS}, "base": {}, "variants": {}}
    for m, B in base.items():
        res["base"][m] = stats(B, Sall)
    res["base"]["ATLAS"] = stats(allbase, Sall)
    say("base stats done")
    for v, X in V.items():
        # no-hedge: drop a re-entry overlapping an opposite trade of ANOTHER ATLAS member (base or its re-entries)
        others_pool = allbase + [t for k in ("E1", "M1", "S1") if v == "A1" for t in V[k]]
        kept, dropped = [], []
        for t in X:
            opp = [o for o in overlap_opp(t, others_pool) if o["src"] != t["src"]]
            (dropped if opp else kept).append(t)
        lit_opp = sum(1 for t in kept if overlap_opp(t, lit))
        m = mem_of[v]
        B = base[m] if m else allbase
        comb = sorted(B + kept, key=lambda t: t["entry_t"])
        oos = [t["usd500"] for t in kept if t["day"] >= "2026-07-01" or t["day"] <= "2025-12-31"]
        out = {"n_raw": len(X), "hedge_dropped": len(dropped), "hedge_dropped_usd": round(sum(t["usd500"] for t in dropped)),
               "overlap_opposite_LIT_info": lit_opp, "ledger": stats(kept, Sall, ev=False), "combined": stats(comb, Sall),
               "p_oos": tp(oos), "exits_2026": dict(collections.Counter(t["exit_kind"] for t in kept if t["day"] >= "2026")),
               "trades_12m": [{k: t[k] for k in ("day", "src", "dir", "exit_kind", "risk", "usd500", "meas", "mins_after_stop", "level_held")}
                              for t in kept if t["day"] >= "2025-12-01"]}
        res["variants"][v] = out
        lg = out["ledger"]
        say(v, "n", len(kept), "drop", len(dropped), {sp: (lg[sp]["n"], lg[sp]["pf"], lg[sp]["net"], lg[sp]["meas49"]["net"]) for sp in SPANS},
            "p", round(out["p_oos"], 3))
    if os.path.exists(lp):
        lre = [x for x in json.load(open(lp)) if x["v"] in ("L1", "L2")]
        res["lit_reentry_overlap_opposite_ATLAS_info"] = {v: sum(1 for t in lre if t["v"] == v and overlap_opp(t, allbase))
                                                         for v in ("L1", "L2")}
    json.dump(res, open(os.path.join(HERE, "atlas_results.json"), "w"), indent=1, default=float)
    say("saved")


if __name__ == "__main__":
    main()
