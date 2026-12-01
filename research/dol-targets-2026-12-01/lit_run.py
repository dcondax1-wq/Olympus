"""LIT part of the DOL targets test (DESIGN.md next to this file). PAPER RESEARCH ONLY; reads the repo, writes only here.

    python -X utf8 research/dol-targets-2026-12-01/lit_run.py   -> lit_results.json
Base = targets-owner-2026-12-01/lit_run.py (live LIT re-walked by a copy of tools/lit_edge.manage, 0 mismatches) with the
target replaced by the pre-registered DOL rule (dol.py): {"fix": R} or, rule E, two halves (second: stop to entry at pool 1).
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import logging
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
os.chdir(REPO)
logging.disable(logging.WARNING)

import numpy as np  # noqa: E402

from tools import lit_final as F  # noqa: E402

_M, _C = F.market("cisd", [])
_S0 = F.SESS[0]
_ALL = [str(d[0]) for d in _M.days if str(d[0]) >= _S0]
F.SESS[:] = _ALL

from tools import lit_adv_manage as A  # noqa: E402
from tools import lit_rev_exit as R  # noqa: E402
from tools import lit_edge as E  # noqa: E402
from tools import second_md as SM  # noqa: E402

assert A.S26[-1] == _ALL[-1], (A.S26[-1], _ALL[-1])
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-01-01", "2025-12-31")}
LIVE, BE_OFF, SLIP, PV = E.LIVE, E.BE_OFF, E.SLIP, E.PV
TICK = 0.25

sys.path.insert(0, HERE)
import dol as DL  # noqa: E402
VARIANTS = dict(DL.RULES)
_PC = {}
INFO = {}

_E20 = {}


def e20():
    """5m EMA20 over the continuous NQ1! 5m closes (tools/second_md.ema), keyed by the 5m bar's CLOSE time."""
    if not _E20:
        M = E.ctx()["M"]
        c = np.asarray(M.c, float)
        _E20["tc"] = np.asarray(M.t, np.int64) + 300
        _E20["c"] = c
        _E20["e"] = SM.ema(c, 20)
    return _E20


def manage(X, BX, fill, d, entry, stop, tg, s_day, risk, day):
    """tools/lit_edge.manage (live: hooks off) + the pre-registered hooks fix / lock / x25 (direction space)."""
    X = X or {}
    B = BX.B
    hi_d, lo_d, c_d, o_d = B.dirs(d)
    flat = LIVE["flat_mod"]
    on1 = B.secs == 60
    tc = LIVE.get("t_check") if on1 else None
    be_r = LIVE["be_r"]
    fx, lk, xa = X.get("fix"), X.get("lock"), X.get("x25")
    if fx:
        tg = entry + fx * risk
    if xa:
        EE = e20()
    cur, be_done, mfe, worst = stop, False, 0.0, 0.0
    lock_done, armed = False, False
    cut = None
    k = fill
    exit_px = kind = None
    while k < B.n:
        if B.day[k] != s_day or B.mod[k] >= 1080:
            k -= 1; exit_px, kind = float(c_d[k]) - SLIP, "EOD"; break
        if cut is not None:
            exit_px, kind = float(o_d[k]) - SLIP, cut; break
        worst = min(worst, lo_d[k] - entry)
        if lo_d[k] <= cur:
            exit_px, kind = cur - SLIP, ("LOCK" if lock_done else "BE" if be_done else "STOP"); break
        mfe = max(mfe, (hi_d[k] - entry) / risk)
        if hi_d[k] >= tg:
            exit_px, kind = tg, "TARGET"; break
        if be_r is not None and not be_done and hi_d[k] >= entry + be_r * risk:
            if entry + BE_OFF > cur:
                cur = entry + BE_OFF
            be_done = True
        if lk and not lock_done and hi_d[k] >= entry + lk[0] * risk:
            cur = max(cur, entry + lk[1] * risk)
            lock_done = True
        if B.mod[k] >= flat:
            exit_px, kind = float(c_d[k]) - SLIP, "EOD"; break
        if tc and not be_done and round((B.t[k] - B.t[fill]) / 60.0) + 1 == int(tc.get("at", 15)) \
                and mfe < float(tc.get("mfe", 0.5)) and c_d[k] < entry - float(tc.get("x", 0.3)) * risk:
            if k + 1 < B.n and B.day[k + 1] == s_day:
                cut = "CUT_T15"
                k += 1
                continue
        nxt = k + 1 < B.n and B.day[k + 1] == s_day
        if xa and mfe >= xa:
            armed = True
        if xa and armed and nxt:
            tce = int(B.t[k]) + B.secs
            j = int(np.searchsorted(EE["tc"], tce))
            if j < len(EE["tc"]) and EE["tc"][j] == tce and d * (EE["c"][j] - EE["e"][j]) < 0:
                cut = "EMA20"; k += 1; continue
        k += 1
    if exit_px is None:
        return None
    return kind, exit_px - entry, worst, mfe, k, tg


def units(rn):
    """rn = None (live) or a DOL rule name."""
    c = E.ctx()
    out = []
    INFO[rn] = []
    for t in c["T"]:
        BX = c[60] if t["tf"] == 1 else c[300]
        B = BX.B
        d = t["dir"]
        fill = int(np.searchsorted(B.t, t["entry_t"]))
        assert int(B.t[fill]) == t["entry_t"]
        entry, stop, tg = t["entry_px"] * d, t["stop_px"] * d, t["target_px"] * d
        risk = entry - stop
        args = (BX, fill, d, entry, stop, tg, int(B.day[fill]), risk, str(t["day"]))
        tl = (tg - entry) / risk
        mk, hit, tR = None, None, tl
        if rn is None:
            kind, pts, worst, mfe, kx, tg2 = manage({}, *args)
            hit = kind == "TARGET"
        else:
            key = (int(t["entry_t"]), d)
            if key not in _PC:
                _PC[key] = DL.pools(int(t["entry_t"]), float(t["entry_px"]), d, max_pts=9.0 * risk + 60)
            code, m = DL.RULES[rn]
            t1, t2, inf = DL.choose(_PC[key], risk, tl, code, m)
            INFO[rn].append(inf)
            tR = t1
            kind, pts, worst, mfe, kx, tg2 = manage({"fix": t1}, *args)
            hit = kind == "TARGET"
            if t2 is not None:
                k2, p2, w2, mf2, kx2, tgb = manage({"fix": t2, "lock": (t1, 0.0)}, *args)
                mk = 0.5 * (0.0 if kind == "TARGET" else 1.0) + 0.5 * (0.0 if k2 == "TARGET" else 1.0)
                pts = 0.5 * (pts + p2)
                worst = min(worst, w2)
                kind = k2 if (k2 == "TARGET" or kind != "TARGET") else "TARGET+" + k2
                kx = max(kx, kx2)
        out.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(B.t[kx]) + B.secs, "dir": d, "exit": kind,
                    "risk": round(risk, 2), "tgt": round(tg2 - entry, 2), "pts": round(pts, 4), "w1": round(worst, 4),
                    "legs": [(1.0, pts)], "mfe": round(mfe, 3), "tf": t["tf"], "m": 1.0, "floored": False,
                    "live_exit": t.get("exit"), "live_pts": round((t["pnl"] + E.COMM * t["qty"]) / (PV * t["qty"]), 4),
                    "entry_px": t["entry_px"], "stop_px": t["stop_px"], "target_px": round(tg2 * d, 2),
                    "mkt": mk, "hit": hit, "tR": round(tR, 3)})
    return out


def costed(U, stress=False, comm=True):
    """engine/costs.py overlay (as night exits-lit): +1 tick entry, +1 tick on every non-target exit, +$0.50/micro
    commission (LIT-size path; the eval path already books $1.90). stress: +1 more tick entry and +1 on every exit."""
    out = []
    for u in U:
        x = dict(u)
        ent = TICK + (TICK if stress else 0.0)
        mk = u.get("mkt")
        if mk is None:
            mk = 0.0 if str(u["exit"]) == "TARGET" else 1.0
        ext = mk * TICK + (TICK if stress else 0.0)
        cm = 0.25 if comm else 0.0
        x["pts"] = round(u["pts"] - ent - ext - cm, 4)
        x["w1"] = round(u["w1"] - ent, 4)
        x["legs"] = [(1.0, x["pts"])]
        out.append(x)
    return out


def hitrate(U, sp):
    a, b = SPANS[sp]
    uu = [u for u in U if a <= u["day"] <= b]
    return {"n": len(uu), "hit_pct": round(100.0 * sum(bool(u["hit"]) for u in uu) / len(uu), 1) if uu else None,
            "avg_tR": round(float(np.mean([u["tR"] for u in uu])), 2) if uu else None}


def evalp(U):
    o = E.eval_path(U)
    return {sp: {k: o[sp][k] for k in ("net", "per_month", "pf", "dd", "p10", "f10", "pass_med", "b2b", "tpw")} for sp in o}


def daily(L, days):
    b = collections.defaultdict(float)
    for l in L:
        b[l["day"]] += l["pnl"]
    return np.array([b.get(x, 0.0) for x in days])


def summary(U_raw):
    Ls = E.lit_size(costed(U_raw))
    Ss = {sp: R.lit_stats(Ls, sp) for sp in SPANS}
    Ev = evalp(costed(U_raw, comm=False))
    Lst = E.lit_size(costed(U_raw, stress=True))
    St = {sp: R.lit_stats(Lst, sp) for sp in SPANS}
    return Ls, Lst, {"lit": {sp: {k: Ss[sp][k] for k in ("n", "tpw", "win", "pf", "net", "per_month", "dd", "tot_r")} for sp in Ss},
                     "eval": Ev, "stress": {sp: {k: St[sp][k] for k in ("pf", "net", "per_month")} for sp in St}}


def main():
    t0 = time.time()
    U0 = units(None)
    T = E.ctx()["T"]
    bad = sum(1 for t, u in zip(T, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    print(f"identity: {len(U0)} trades, {bad} differ from the stored live exits", flush=True)
    L0, L0s, base = summary(U0)
    chk = [d for d in _ALL if d >= "2026-07-01" or d <= "2025-12-31"]
    res = {"meta": {"run": dt.datetime.now().isoformat(timespec="seconds"), "trades": len(U0), "first": U0[0]["day"],
                    "last": U0[-1]["day"], "sessions_last": _ALL[-1], "identity_mismatches": bad, "eval_cfg": A.CFG},
           "baseline": base, "variants": {}, "trades": {}}
    res["baseline"]["hit"] = {sp: hitrate(U0, sp) for sp in SPANS}
    lb = {l["entry_t"]: l for l in L0}
    res["trades"]["live"] = [{k: u[k] for k in ("day", "entry_t", "exit_t", "dir", "exit", "risk", "tgt", "mfe", "entry_px",
                                                "stop_px", "target_px")} | {"R": round(u["pts"] / u["risk"], 3),
                                                                             "qty": lb[u["entry_t"]]["qty"],
                                                                             "usd": lb[u["entry_t"]]["pnl"]}
                             for u in costed(U0)]
    d0 = daily(L0, chk)
    for nm, X in VARIANTS.items():
        U = units(nm)
        L, _, s = summary(U)
        s["p"] = R_p = None
        diff = daily(L, chk) - d0
        diff = diff[np.abs(diff) > 0.5]
        if len(diff):
            rng = np.random.default_rng(7)
            sg = rng.choice([-1.0, 1.0], size=(10000, len(diff)))
            R_p = float(((sg * diff).mean(axis=1) >= diff.mean()).sum() + 1) / 10001
        s["p"] = round(R_p, 4) if R_p is not None else 1.0
        bu = {u["entry_t"]: u for u in U0}
        s["changed"] = dict(collections.Counter(
            ("H1" if "2026-01-01" <= u["day"] <= "2026-06-30" else "H2" if u["day"] >= "2026-07-01" else "2021-25")
            for u in U if u["exit"] != bu[u["entry_t"]]["exit"] or abs(u["pts"] - bu[u["entry_t"]]["pts"]) > 1e-6))
        inf = INFO[nm]
        s["pools"] = {"fallback_pct": round(100.0 * sum(i["fb"] for i in inf) / len(inf), 1),
                      "first_pool": dict(collections.Counter(str(i["kind"]) for i in inf).most_common())}
        s["hit"] = {sp: hitrate(U, sp) for sp in SPANS}
        s["exits"] = {sp: dict(collections.Counter(u["exit"] for u in U if SPANS[sp][0] <= u["day"] <= SPANS[sp][1])) for sp in SPANS}
        res["variants"][nm] = s
        lv = {l["entry_t"]: l for l in L}
        res["trades"][nm] = [{"entry_t": u["entry_t"], "exit": u["exit"], "R": round(u["pts"] / u["risk"], 3), "tR": u["tR"],
                              "usd": lv[u["entry_t"]]["pnl"]} for u in costed(U) if u["day"] >= "2026-09-01"]
        print(nm, json.dumps({sp: (s["lit"][sp]["per_month"], s["lit"][sp]["pf"]) for sp in SPANS}),
              json.dumps({sp: (s["eval"][sp]["net"], s["eval"][sp]["p10"], s["eval"][sp]["f10"]) for sp in s["eval"]}),
              "p", s["p"], s["changed"], flush=True)
    res["meta"]["secs"] = round(time.time() - t0)
    with open(os.path.join(HERE, "lit_results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    print("baseline", json.dumps({sp: (base["lit"][sp]["per_month"], base["lit"][sp]["pf"]) for sp in SPANS}),
          json.dumps({sp: (base["eval"][sp]["net"], base["eval"][sp]["p10"], base["eval"][sp]["f10"]) for sp in base["eval"]}))


if __name__ == "__main__":
    main()
