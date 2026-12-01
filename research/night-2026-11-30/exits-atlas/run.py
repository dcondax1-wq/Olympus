"""ATLAS exits for ema_lon_vix and sr_nyreclaim (DESIGN.md next to this file). PAPER RESEARCH ONLY.
    python -X utf8 run.py   -> results.json next to this file
Reads second_model.json and the member simulators; writes nothing into the repo checkout.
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
import pandas as pd

REPO = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
sys.path.insert(0, REPO)
HERE = os.path.dirname(os.path.abspath(__file__))
logging.getLogger("engine.sizing").setLevel(logging.ERROR)
from engine import costs as CO  # noqa: E402
from tools import second_ema as SE  # noqa: E402
from tools import second_sr as SR  # noqa: E402

CFGS = json.load(open(os.path.join(REPO, "second_model.json"), encoding="utf-8"))["strategies"]
EMA_E, EMA_X = CFGS["ema_lon_vix"]["entry"], CFGS["ema_lon_vix"]["exit"]
SR_KEY = CFGS["sr_nyreclaim"]["key"]
MD_CFG = CFGS["macd_sweep"]
USD = 500.0
PV, TICK, COMM = 2.0, 0.25, CO.COMM_RT
ENTRY_X = (CO.ENTRY_SLIP_TICKS["ATLAS"] - 1) * TICK      # extra over the 1 tick the simulators book
EXIT_X = (CO.STOP_SLIP_TICKS_BY["ATLAS"] - 1) * TICK
STRESS = 2 * TICK                                          # +1 tick entry, +1 tick exit
SPANS = {"Jan-Jun 2026": ("2026-01-01", "2026-06-30"), "Jul-Nov 2026": ("2026-07-01", "2026-11-30"),
         "2021-25": ("2021-11-01", "2025-12-31")}
CHECK = ("Jul-Nov 2026", "2021-25")
VARS = {
    "E0 live": ("EMA", None), "E1 partial 1/2 at +2R + runner": ("EMA", "part"), "E2 time stop 60 min if never +1R": ("EMA", "time"),
    "E3 target prior-day H/L": ("EMA", "pd"), "E4 target opposite session pool": ("EMA", "sess"), "E5 target 0.3 x daily ATR": ("EMA", "atr"),
    "E6 giveback guard +4R -> +1.5R": ("EMA", "give"),
    "S0 live": ("SR", None), "S1 partial 1/2 at +2R + runner (VIX band, BE)": ("SR", "part"), "S2 time stop 60 min if never +1R": ("SR", "time"),
    "S3 target prior-day H/L": ("SR", "pd"), "S4 target opposite session pool": ("SR", "sess"), "S5 target 0.3 x daily ATR": ("SR", "atr"),
    "S6 = S1 + giveback guard": ("SR", "partgive"),
}
BASE = {"EMA": "E0 live", "SR": "S0 live"}
TIME_BARS, ATR_K, PART_R, GIVE_AT, GIVE_TO = 12, 0.3, 2.0, 4.0, 1.5


# ================================================================================================ session context
def sess_ctx(d):
    """Per session, all known before any entry that uses it: prior RTH high / low, Asia (18:00-02:00) and overnight
    (18:00-09:30) high / low of the current session, daily ATR (SE.day_ctx: 14 prior RTH ranges)."""
    ns = len(d["days"])
    sid, mod = d["sid"], d["mod"]
    def hl(mask):
        h = pd.Series(np.where(mask, d["h"], -np.inf)).groupby(sid).max().reindex(range(ns)).values
        l_ = pd.Series(np.where(mask, d["l"], np.inf)).groupby(sid).min().reindex(range(ns)).values
        return np.where(np.isfinite(h), h, np.nan), np.where(np.isfinite(l_), l_, np.nan)
    rh, rl = hl((mod >= 570) & (mod < 960))
    ah, al = hl((mod >= 1080) | (mod < 120))
    oh, ol = hl((mod >= 1080) | (mod < 570))
    return {"pdh": np.r_[np.nan, rh[:-1]], "pdl": np.r_[np.nan, rl[:-1]], "ah": ah, "al": al, "oh": oh, "ol": ol,
            "atr": d["atr_d"]}


def alt_level(rule, C, s, dr, mod_entry, e_ds):
    """The alternative target in direction space (None if not defined)."""
    if rule == "pd":
        v = C["pdh"][s] if dr > 0 else C["pdl"][s]
    elif rule == "sess":
        if mod_entry < 570:
            v = C["ah"][s] if dr > 0 else C["al"][s]
        else:
            v = C["oh"][s] if dr > 0 else C["ol"][s]
    elif rule == "atr":
        a = C["atr"][s]
        return e_ds + ATR_K * a if np.isfinite(a) else None
    else:
        return None
    return dr * v if np.isfinite(v) else None


# ================================================================================================ EMA
def ema_sim(row, d, C, rule):
    """tools/second_ema.simulate for the live config (vix target bank 8, BE 1.0 + 1.25, no tchk / ride / part,
    not live) + one rule. Returns per-micro facts (direction space, before commission)."""
    dr = int(row["dir"])
    O = d["o"] * dr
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
    if rule in ("pd", "sess", "atr"):
        alt = alt_level(rule, C, s, dr, int(d["mod"][ei]), e)
        if alt is not None and (alt - e) / risk >= 1.5:
            tgt = e + min((alt - e) / risk, 8.0) * risk
    be, beo = EMA_X.get("be"), EMA_X.get("beo", 0.0)
    sp, mfe, worst = stop, 0.0, 0.0
    part = False
    k, kind, ex = ei, None, None
    while k <= kf:
        op, hi, lo, cl = O[k], Hh[k], Ll[k], Cc[k]
        if lo <= sp:
            ex = min(op, sp) - TICK if k > ei else sp - TICK
            kind = "STOP" if sp == stop else ("LOCK" if sp > e + beo + 1e-9 else "BE")
            worst = min(worst, ex - e)
            break
        worst = min(worst, lo - e)
        if rule == "part" and not part and hi >= e + PART_R * risk:
            part = True
        if hi >= tgt:
            ex = max(op, tgt) if k > ei else tgt
            kind = "TARGET"
            break
        mfe = max(mfe, hi - e)
        if k == kf:
            ex = cl - TICK; kind = "FLAT"; break
        if rule == "time" and k - ei + 1 == TIME_BARS and mfe < risk:
            ex = O[k + 1] - TICK; kind = "TIME"; k += 1; worst = min(worst, ex - e); break
        if be is not None and sp < e and hi >= e + be * risk:
            sp = e + beo
        if rule == "give" and mfe >= GIVE_AT * risk and sp < e + GIVE_TO * risk:
            sp = e + GIVE_TO * risk
        k += 1
    if ex is None:
        return None
    return {"run_pts": ex - e, "part": part, "kind": kind, "xi": min(k, kf), "ex": ex, "tgt": tgt, "risk": risk, "e": e,
            "stop": stop, "worst": min(worst, ex - e), "mfe_r": mfe / risk}


def ema_rows():
    """The live trades' candidate rows (tools/second_ema.trades_of: first qualifying CISD a day)."""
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


def ema_trades(rows, C, rule):
    d = SE.load()
    out = []
    for row in rows:
        r = ema_sim(row, d, C, rule)
        if r is None:
            raise RuntimeError("variant dropped a live trade")
        dr = int(row["dir"])
        out.append(fact(r, dr, row["day"], int(d["t"][int(row["ei"])]), int(d["t"][r["xi"]]) + 300, "EMA"))
    return out


# ================================================================================================ S/R
def sr_walk(O, H, L, Cc, e, sp, risk, T, tl_vix, rule):
    """tools/second_sr._walk for the live combo (target T = 2R, no BE, 15-minute check, market entry, not live) + one rule.
    Returns (run_pts, offset, kind, worst, mfe_R, part, target)."""
    cur, moved, worst, mfe, cut, part = sp, False, 0.0, 0.0, False, False
    tcut = None
    if rule in ("part", "partgive"):
        T = e + min(max(tl_vix if tl_vix is not None else -np.inf, e + 3.0 * risk) - e, 8.0 * risk)
    nb = len(O)
    for k in range(nb):
        if cut:
            px = O[k] - TICK
            return (px - e, k, tcut, min(worst, px - e), mfe, part, T)
        if L[k] <= cur:
            px = min(O[k], cur) - TICK
            kd = "STOP" if not moved else ("LOCK" if cur > e + 1.25 + 1e-9 else "BE")
            return (px - e, k, kd, min(worst, px - e), mfe, part, T)
        worst = min(worst, L[k] - e)
        mfe = max(mfe, (H[k] - e) / risk)
        if rule in ("part", "partgive") and not part and H[k] >= e + PART_R * risk:
            part = True
        if H[k] >= T:
            px = max(O[k], T) if k > 0 else T
            return (px - e, k, "TARGET", worst, mfe, part, T)
        if part and not moved:
            cur, moved = e + 1.25, True
        if rule == "partgive" and part and mfe >= GIVE_AT and cur < e + GIVE_TO * risk:
            cur, moved = e + GIVE_TO * risk, True
        if k == 2 and not moved and mfe < 0.5 and Cc[k] < e - 0.3 * risk and k + 1 < nb:
            cut, tcut = True, "T15"
        if rule == "time" and not cut and k == TIME_BARS - 1 and mfe < 1.0 and k + 1 < nb:
            cut, tcut = True, "TIME"
        if k == nb - 1:
            px = Cc[k] - TICK
            return (px - e, k, "FLAT", min(worst, px - e), mfe, part, T)
    px = Cc[-1] - TICK
    return (px - e, nb - 1, "FLAT", min(worst, px - e), mfe, part, T)


def sr_seg(d, x):
    s, k0, dr = x["s"], x["k0"], x["dir"]
    kf = d["flat"][s]
    if dr > 0:
        od, hd, ld, cd = d["o"], d["h"], d["l"], d["c"]
    else:
        od, hd, ld, cd = -d["o"], -d["l"], -d["h"], -d["c"]
    return od[k0:kf + 1], hd[k0:kf + 1], ld[k0:kf + 1], cd[k0:kf + 1]


def sr_trades(T_live, C, rule):
    d = SR.data()
    out = []
    for x, r0 in T_live:
        e, sp, risk, dr = x["e"], x["stop"], x["risk"], x["dir"]
        T = e + 2.0 * risk
        if rule in ("pd", "sess", "atr"):
            alt = alt_level(rule, C, x["s"], dr, x["mod"], e)
            if alt is not None and (alt - e) / risk >= 1.5:
                T = e + min(alt - e, 8.0 * risk)
        tv = x["tl"].get("vix")
        pts, off, kind, worst, mfe, part, Tf = sr_walk(*sr_seg(d, x), e, sp, risk, T, tv, rule)
        k_ex = x["k0"] + off
        r = {"run_pts": pts, "part": part, "kind": kind, "risk": risk, "e": e, "stop": sp, "tgt": Tf, "worst": worst,
             "mfe_r": mfe, "ex": e + pts}
        exit_t = int(d["t"][k_ex]) + (0 if kind in ("T15", "TIME") else 300)
        out.append(fact(r, dr, d["days"][x["s"]], int(d["t"][x["k0"]]), exit_t, "SR"))
    return out


# ================================================================================================ common trade facts / money
def fact(r, dr, day, entry_t, exit_t, src):
    """One trade, per micro: blended points (half at +2R when the partial filled), market-exit share for the costs."""
    risk = r["risk"]
    if r["part"]:
        pts, mkt_share = 0.5 * PART_R * risk + 0.5 * r["run_pts"], (0.0 if r["kind"] == "TARGET" else 0.5)
    else:
        pts, mkt_share = r["run_pts"], (0.0 if r["kind"] == "TARGET" else 1.0)
    return {"day": str(day), "entry_t": int(entry_t), "exit_t": int(exit_t), "dir": int(dr), "src": src,
            "entry": round(dr * r["e"], 2), "stop": round(dr * r["stop"], 2), "target": round(dr * r["tgt"], 2),
            "exit": round(dr * r["ex"], 2), "exit_kind": r["kind"], "risk": float(risk), "run_pts": float(r["run_pts"]),
            "part": bool(r["part"]), "pts": float(pts), "mkt_share": mkt_share, "worst": float(r["worst"]),
            "mfe_r": round(float(r["mfe_r"]), 2)}


def qty500(t):
    q = int(USD / (t["risk"] * PV))
    return max(1, min(40, q)) if t["src"] == "EMA" else max(0, min(40, q))


def usd500(t, stress=False):
    """$ at $500 risk, integer micros: floor(q/2) off at +2R when the partial filled (1 micro: no partial)."""
    q = qty500(t)
    if q <= 0:
        return None
    h = q // 2 if t["part"] else 0
    runner_mkt = 0.0 if t["exit_kind"] == "TARGET" else 1.0
    pts_total = h * PART_R * t["risk"] + (q - h) * t["run_pts"]
    if t["part"] and h == 0:
        pts_total = q * t["run_pts"]
    cost_pts = q * ENTRY_X + (q - h) * runner_mkt * EXIT_X + (q * STRESS if stress else 0.0)
    return PV * (pts_total - cost_pts) - q * COMM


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
                   "exits": dict(collections.Counter(t["exit_kind"] for t, _ in tt)),
                   "partials": sum(1 for t, _ in tt if t["part"])}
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


# ================================================================================================ MACD (live, unchanged)
def md_trades():
    from engine import lit
    from tools import second_md as SM
    GEN, SIM, FLT = MD_CFG["gen"], MD_CFG["sim"], MD_CFG["flt"]
    M = lit.Market()
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **GEN)
    outs = [SM.sim_x(X, z, SIM) for z in C]
    T = SM.greedy(X, C, outs, FLT["kz"], FLT["maxpd"], SM.md_filter(FLT))
    out = []
    for z, r in T:
        q = SM.q_usd(float(MD_CFG.get("usd", 500)), r["risk"])
        if q <= 0:
            continue
        rec = SM.tr_rec(X, z, r, q, "MACD-div")
        dr = int(rec["dir"])
        out.append({"day": rec["day"], "entry_t": int(rec["entry_t"]), "exit_t": int(rec["exit_t"]), "dir": dr, "src": "MD",
                    "entry": rec["entry"], "stop": rec["stop"], "target": rec.get("target"), "exit": rec["exit"],
                    "exit_kind": str(rec["exit_kind"]).upper(), "risk": float(r["risk"]), "run_pts": float(r["pts"]),
                    "part": False, "pts": float(r["pts"]), "mkt_share": 0.0 if r["kind"] == "target" else 1.0})
    return out


# ================================================================================================ ATLAS 25K (combined)
FIRST_PAY = []


def run_funded_fp(days, by, rule):
    """tools/second_account_b.run_funded + the session of the first payout (FIRST_PAY)."""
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
    M.SPANS["H2"] = SPANS["Jul-Nov 2026"]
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
                o[{"H1": "Jan-Jun 2026", "H2": "Jul-Nov 2026"}.get(s, s)] = {
                    k: r.get(k) for k in ("p10", "f10", "s10", "dead10", "p20", "f20", "pass_med", "p60", "f60", "fund_paid_3m",
                                          "fund_lost_3m", "fund_paid_share_3m", "first_pay_med_sessions", "n", "tpw", "net",
                                          "per_month", "pf", "dd", "med_qty", "by_src")}
            out[v] = o
    finally:
        A.member_units, AB.run_funded = orig_mu, orig_rf
    return out


# ================================================================================================ main
def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    d = SE.load()
    assert d.get("open_sid") is None
    C = sess_ctx(d)
    say(f"bars {d['days'][0]}..{d['days'][-1]}")
    # ---- EMA
    rows = ema_rows()
    bad = 0
    for row in rows:
        a, b = ema_sim(row, d, C, None), SE.simulate(row, EMA_X, d)
        pts_b = b[0] * float(row["risk"]) + SE.CPTS
        kb = b[2]
        if abs(a["run_pts"] - pts_b) > 1e-6 or (a["kind"] != kb) or a["xi"] != b[1]:
            bad += 1
    say(f"EMA {len(rows)} live trades; identity vs second_ema.simulate: {bad} mismatches")
    eng = SE.trades_of(EMA_E, EMA_X, span=("2021-11-01", "2026-12-31"))
    same_e = len(eng) == len(rows) and all(u["ei"] == int(r["ei"]) for u, r in zip(eng, rows))
    # ---- S/R
    dS = SR.data()
    T_live = SR.run_key(SR_KEY)
    bad_s = 0
    for x, r in T_live:
        a = sr_walk(*sr_seg(dS, x), x["e"], x["stop"], x["risk"], x["e"] + 2.0 * x["risk"], x["tl"].get("vix"), None)
        if abs(a[0] - r[0]) > 1e-6 or a[1] != r[1] or a[2] != r[2]:
            bad_s += 1
    say(f"S/R {len(T_live)} live trades; identity vs second_sr._walk: {bad_s} mismatches")
    TV = {}
    for v, (mem, rule) in VARS.items():
        TV[v] = ema_trades(rows, C, rule) if mem == "EMA" else sr_trades(T_live, C, rule)
    from tools import runlib as rl
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = base_s + [x for x in d["days"] if x > base_s[-1] and dt.date.fromisoformat(str(x)).weekday() < 5]
    sess = [str(x) for x in sess]
    res = {"made": "2026-12-01", "design": "DESIGN.md", "identity_mismatches": {"EMA": bad, "SR": bad_s},
           "ema_same_entries_as_trades_of": same_e, "sessions_last": sess[-1],
           "costs": {"comm_rt": COMM, "entry_extra_pts": ENTRY_X, "stop_exit_extra_pts": EXIT_X, "stress_pts": STRESS},
           "money_500": {}, "money_500_stress": {}, "p": {}}
    for v, T in TV.items():
        res["money_500"][v] = money(T, sess)
        res["money_500_stress"][v] = money(T, sess, stress=True)
    chk = [x for x in sess if any(SPANS[s][0] <= x <= SPANS[s][1] for s in CHECK)]
    for v, (mem, rule) in VARS.items():
        if rule is None:
            continue
        res["p"][v] = round(perm_p(daily500(TV[v], chk) - daily500(TV[BASE[mem]], chk)), 4)
    res["p_holm"] = holm(res["p"])
    for v in VARS:
        m = res["money_500"][v]
        say(f"{v:46s} " + " | ".join(f"{s}: {m[s]['trades']} tr {m[s]['tpw']}/wk PF {m[s]['pf']} ${m[s]['net']:,} "
                                       f"(${m[s]['per_month']:,}/mo) DD ${m[s]['max_dd']:,} part {m[s]['partials']}" for s in SPANS)
            + f" | p {res['p'].get(v)} holm {res['p_holm'].get(v)}")
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    # ---- combined ATLAS 25K
    say("MACD live trades ...")
    TMD = md_trades()
    say(f"MACD {len(TMD)} trades")
    lp = os.path.join(HERE, "cache", "lit_units.pkl")
    LU = pickle.load(open(lp, "rb"))["LIT"] if os.path.exists(lp) else []
    res["atlas_lit_units"] = len(LU)
    say(f"LIT units for the no-hedge rule: {len(LU)}")
    UMD = units(TMD, "MD")
    UE = {v: units(TV[v], "EMA") for v in VARS if VARS[v][0] == "EMA"}
    US = {v: units(TV[v], "SR") for v in VARS if VARS[v][0] == "SR"}
    books = {"ATLAS live": {"EMA": UE["E0 live"], "MD": UMD, "SR": US["S0 live"]}}
    for v in VARS:
        if VARS[v][1] is None:
            continue
        books[v] = {"EMA": UE[v] if VARS[v][0] == "EMA" else UE["E0 live"], "MD": UMD,
                    "SR": US[v] if VARS[v][0] == "SR" else US["S0 live"]}
    say("ATLAS 25K scorer ...")
    try:
        res["atlas_25k"] = atlas25(books, sess, LU)
    except Exception as ex:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        res["atlas_25k"] = {"error": f"{ex.__class__.__name__}: {ex}"}
    # ---- verdicts
    A25 = res["atlas_25k"] if "error" not in res["atlas_25k"] else {}
    B25 = A25.get("ATLAS live")
    for v, (mem, rule) in VARS.items():
        if rule is None:
            continue
        b, x, why = res["money_500"][BASE[mem]], res["money_500"][v], []
        bs, xs = res["money_500_stress"][BASE[mem]], res["money_500_stress"][v]
        for s in ("Jan-Jun 2026", "Jul-Nov 2026"):
            if x[s]["net"] <= b[s]["net"]:
                why.append(f"{s} ${x[s]['net']:,} vs ${b[s]['net']:,}")
            if xs[s]["net"] <= bs[s]["net"]:
                why.append(f"stress {s} ${xs[s]['net']:,} vs ${bs[s]['net']:,}")
        if x["2021-25"]["net"] < b["2021-25"]["net"]:
            why.append(f"2021-25 ${x['2021-25']['net']:,} vs ${b['2021-25']['net']:,}")
        if xs["2021-25"]["net"] < bs["2021-25"]["net"]:
            why.append(f"stress 2021-25 ${xs['2021-25']['net']:,} vs ${bs['2021-25']['net']:,}")
        if res["p_holm"][v] >= 0.05:
            why.append(f"Holm p {res['p_holm'][v]}")
        a = A25.get(v)
        if a and B25:
            for s in a:
                if a[s]["dead10"] > B25[s]["dead10"] + 2:
                    why.append(f"25K 2-week fail+stuck {s} {a[s]['dead10']} vs {B25[s]['dead10']}")
                if s != "2021-25" and a[s]["p10"] < B25[s]["p10"] - 2:
                    why.append(f"25K 2-week pass {s} {a[s]['p10']} vs {B25[s]['p10']}")
        res.setdefault("verdict", {})[v] = {"pass": not why, "why": why}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    for v in books:
        a = A25.get(v)
        if a:
            say(f"25K {v:46s} " + " | ".join(f"{s} 2w {a[s]['p10']}/{a[s]['dead10']} med {a[s]['pass_med']} p60 {a[s]['p60']} "
                                            f"f3m ${a[s]['fund_paid_3m']} paid {a[s]['fund_paid_share_3m']}% 1st {a[s]['first_pay_med_sessions']} "
                                            f"path ${a[s]['per_month']}/mo" for s in a))
    for v, x in res.get("verdict", {}).items():
        say(f"{v}: {'PASS' if x['pass'] else 'no'} {x['why'][:4]}")
    say("-> results.json")


if __name__ == "__main__":
    main()
