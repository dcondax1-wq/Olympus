"""LIT exits lane (night 2026-12-01). Pre-registered in DESIGN.md. Research only; reads the repo, writes only here.

    python -X utf8 run.py check     # hooks off == every stored live exit (and points)
    python -X utf8 run.py           # all variants -> results.json
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import logging
import math
import os
import sys
import time

REPO = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)
os.chdir(REPO)
logging.disable(logging.WARNING)

import numpy as np  # noqa: E402

from tools import lit_final as F  # noqa: E402

# ---- extend the session list to the last bar (same start), in place, before anything copies it
_M, _C = F.market("cisd", [])
_S0 = F.SESS[0]
_ALL = [str(d[0]) for d in _M.days if str(d[0]) >= _S0]
F.SESS[:] = _ALL

from tools import lit_adv_manage as A  # noqa: E402  (S26 from the extended list)
from tools import lit_rev_exit as R  # noqa: E402
from tools import lit_edge as E  # noqa: E402

assert A.S26[-1] == _ALL[-1], (A.S26[-1], _ALL[-1])
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-01-01", "2025-12-31")}
LIVE, BE_OFF, SLIP, PV = E.LIVE, E.BE_OFF, E.SLIP, E.PV
TICK = 0.25

VARIANTS = {
    "V1a_adr1.00": {"adr": {"k": 1.00, "r": 1.0}},
    "V1b_adr1.25": {"adr": {"k": 1.25, "r": 1.0}},
    "V2_vwap2sd_2R": {"vwap": {"sd": 2.0, "r": 2.0}},
    "V3_noon_0.5R": {"noon": {"at": 720, "r": 0.5}},
    "V4_late14_3R": {"late": {"at": 840, "rr": 3.0}},
}


# ================================================================================================ day context (5m, closed bars)
_DX = {}


def day_ctx(day):
    """For the CME day `day`: closed-5m-bar close times, running range, VWAP and sigma, and ADR14 (prior 14 full days)."""
    if day in _DX:
        return _DX[day]
    c = E.ctx()
    M = c["M"]
    z = c["dix"][day]
    _, s, e = M.days[z]
    h, l, cl, v = (np.asarray(M.h[s:e], float), np.asarray(M.l[s:e], float), np.asarray(M.c[s:e], float),
                   np.asarray(M.v[s:e], float))
    tclose = np.asarray(M.t[s:e], np.int64) + 300
    rng = np.maximum.accumulate(h) - np.minimum.accumulate(l)
    tp = (h + l + cl) / 3.0
    vv = np.where(v > 0, v, 1e-9)
    cv = np.cumsum(vv)
    vw = np.cumsum(tp * vv) / cv
    var = np.maximum(np.cumsum(vv * tp * tp) / cv - vw * vw, 0.0)
    adr = float(np.mean(c["rng"][z - 14:z])) if z >= 14 else float("nan")
    _DX[day] = (tclose, rng, vw, np.sqrt(var), adr)
    return _DX[day]


def closed_ix(tclose, t_close_exec):
    return int(np.searchsorted(tclose, t_close_exec, side="right")) - 1


# ================================================================================================ executor
def manage(X, BX, fill, d, entry, stop, tg, s_day, risk, day):
    """tools/lit_edge.manage (live: hooks off) + the pre-registered hooks adr / vwap / noon / late."""
    X = X or {}
    B = BX.B
    hi_d, lo_d, c_d, o_d = B.dirs(d)
    flat = LIVE["flat_mod"]
    on1 = B.secs == 60
    tc = LIVE.get("t_check") if on1 else None
    be_r = LIVE["be_r"]
    la, ad, vw, nn = X.get("late"), X.get("adr"), X.get("vwap"), X.get("noon")
    if ad or vw:
        tclose, drng, dvw, dsd, adr = day_ctx(day)
    cur, be_done, mfe, worst = stop, False, 0.0, 0.0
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
            exit_px, kind = cur - SLIP, ("BE" if be_done else "STOP"); break
        mfe = max(mfe, (hi_d[k] - entry) / risk)
        if hi_d[k] >= tg:
            exit_px, kind = tg, "TARGET"; break
        if be_r is not None and not be_done and hi_d[k] >= entry + be_r * risk:
            if entry + BE_OFF > cur:
                cur = entry + BE_OFF
            be_done = True
        if B.mod[k] >= flat:
            exit_px, kind = float(c_d[k]) - SLIP, "EOD"; break
        if tc and not be_done and round((B.t[k] - B.t[fill]) / 60.0) + 1 == int(tc.get("at", 15)) \
                and mfe < float(tc.get("mfe", 0.5)) and c_d[k] < entry - float(tc.get("x", 0.3)) * risk:
            if k + 1 < B.n and B.day[k + 1] == s_day:
                cut = "CUT_T15"
                k += 1
                continue
        nxt = k + 1 < B.n and B.day[k + 1] == s_day
        close_min = int(B.mod[k]) + B.secs // 60
        tce = int(B.t[k]) + B.secs
        if la and close_min >= la["at"]:
            tg2 = min(tg, entry + la["rr"] * risk)
            if tg2 < tg:
                tg = tg2
            if c_d[k] >= tg and nxt:
                cut = "LATE"; k += 1; continue
        if nn and nxt and close_min == nn["at"] and c_d[k] >= entry + nn["r"] * risk:
            cut = "NOON"; k += 1; continue
        if ad and nxt and c_d[k] >= entry + ad["r"] * risk and np.isfinite(adr):
            j = closed_ix(tclose, tce)
            if j >= 0 and drng[j] >= ad["k"] * adr:
                cut = "ADR"; k += 1; continue
        if vw and nxt and c_d[k] >= entry + vw["r"] * risk:
            j = closed_ix(tclose, tce)
            if j >= 0 and dsd[j] > 0 and d * (c_d[k] * d - dvw[j]) >= vw["sd"] * dsd[j]:
                cut = "VWAP"; k += 1; continue
        k += 1
    if exit_px is None:
        return None
    return kind, exit_px - entry, worst, mfe, k


def units(X):
    c = E.ctx()
    out = []
    for t in c["T"]:
        BX = c[60] if t["tf"] == 1 else c[300]
        B = BX.B
        d = t["dir"]
        fill = int(np.searchsorted(B.t, t["entry_t"]))
        assert int(B.t[fill]) == t["entry_t"]
        entry, stop, tg = t["entry_px"] * d, t["stop_px"] * d, t["target_px"] * d
        risk = entry - stop
        kind, pts, worst, mfe, kx = manage(X, BX, fill, d, entry, stop, tg, int(B.day[fill]), risk, str(t["day"]))
        out.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(B.t[kx]) + B.secs, "dir": d, "exit": kind,
                    "risk": round(risk, 2), "tgt": round(tg - entry, 2), "pts": round(pts, 4), "w1": round(worst, 4),
                    "legs": [(1.0, pts)], "mfe": round(mfe, 3), "tf": t["tf"], "m": 1.0, "floored": False,
                    "live_exit": t.get("exit"), "live_pts": round((t["pnl"] + E.COMM * t["qty"]) / (PV * t["qty"]), 4)})
    return out


def costed(U, stress=False, comm=True):
    """engine/costs.py overlay: +1 tick entry, +1 tick on every non-target exit, +$0.50/micro commission (LIT-size path only;
    the eval path already books $1.90). stress: +1 more tick entry and +1 on every exit."""
    out = []
    for u in U:
        x = dict(u)
        ent = TICK + (TICK if stress else 0.0)
        ext = (0.0 if str(u["exit"]).startswith("TARGET") else TICK) + (TICK if stress else 0.0)
        cm = 0.25 if comm else 0.0
        x["pts"] = round(u["pts"] - ent - ext - cm, 4)
        x["w1"] = round(u["w1"] - ent, 4)
        x["legs"] = [(1.0, x["pts"])]
        out.append(x)
    return out


def lit_stats(L):
    return {sp: R.lit_stats(L, sp) for sp in SPANS}


def evalp(U):
    o = E.eval_path(U)
    return {sp: {k: o[sp][k] for k in ("net", "per_month", "pf", "dd", "p10", "f10", "pass_med", "b2b", "tpw")} for sp in o}


def perm_p(L, L0, n=10000, seed=7):
    """One-sided paired sign-flip p on per-trade $ differences, out-of-sample trades (Jul-Nov 2026 + 2021-25)."""
    b = {l["entry_t"]: l["pnl"] for l in L0}
    d = np.array([l["pnl"] - b[l["entry_t"]] for l in L if (l["day"] >= "2026-07-01" or l["day"] <= "2025-12-31")
                  and l["entry_t"] in b])
    d = d[np.abs(d) > 0.5]
    if len(d) == 0:
        return 1.0, 0
    obs = d.sum()
    rng = np.random.default_rng(seed)
    s = rng.choice([-1.0, 1.0], size=(n, len(d)))
    return float(((s * np.abs(d)).sum(1) >= obs - 1e-9).mean()), int(len(d))


def holm(ps):
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m = len(items)
    out, run = {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = round(run, 4)
    return out


def changed(U, U0):
    b = {u["entry_t"]: u for u in U0}
    o = collections.Counter()
    for u in U:
        x = b[u["entry_t"]]
        if x["exit"] != u["exit"] or abs(x["pts"] - u["pts"]) > 1e-6:
            sp = "H1" if "2026-01-01" <= u["day"] <= "2026-06-30" else "H2" if u["day"] >= "2026-07-01" else "2021-25"
            o[sp] += 1
    return dict(o)


def summary(U_raw):
    Ul = costed(U_raw)
    Ue = costed(U_raw, comm=False)
    Ls = E.lit_size(Ul)
    Ss = lit_stats(Ls)
    Ev = evalp(Ue)
    Lst = E.lit_size(costed(U_raw, stress=True))
    St = lit_stats(Lst)
    return Ls, {"lit": {sp: {k: Ss[sp][k] for k in ("n", "tpw", "win", "pf", "net", "per_month", "dd")} for sp in Ss},
                "eval": Ev, "stress": {sp: {k: St[sp][k] for k in ("pf", "net", "per_month")} for sp in St}}


def check():
    U0 = units({})
    T = E.ctx()["T"]
    bad = [(t["day"], t["exit"], u["exit"], u["live_pts"], u["pts"]) for t, u in zip(T, U0)
           if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01]
    print(f"check: {len(U0)} trades ({T[0]['day']} .. {T[-1]['day']}), {len(bad)} differ from the stored live exits")
    for b in bad[:10]:
        print("  ", b)
    return len(bad)


def main():
    t0 = time.time()
    nbad = check()
    c = E.ctx()
    U0 = units({})
    L0, base = summary(U0)
    res = {"meta": {"run": dt.datetime.now().isoformat(timespec="seconds"), "trades": len(U0),
                    "first": U0[0]["day"], "last": U0[-1]["day"], "sessions_last": _ALL[-1], "check_mismatches": nbad,
                    "eval_cfg": A.CFG},
           "baseline": base, "variants": {}}
    # Friday no-op count: Friday trades still open after 14:00 ET
    fri = 0
    for u in U0:
        if dt.date.fromisoformat(u["day"]).weekday() == 4:
            ex = dt.datetime.utcfromtimestamp(u["exit_t"]) - dt.timedelta(hours=5)
            if ex.hour * 60 + ex.minute > 840:
                fri += 1
    res["meta"]["friday_open_after_14"] = fri
    ps = {}
    for nm, X in VARIANTS.items():
        U = units(X)
        L, s = summary(U)
        p, nd = perm_p(L, L0)
        ps[nm] = p
        s["changed"] = changed(U, U0)
        s["perm_p_oos"] = round(p, 4)
        s["n_diff_oos"] = nd
        s["d_lit"] = {sp: s["lit"][sp]["net"] - base["lit"][sp]["net"] for sp in SPANS}
        s["d_eval"] = {sp: round(s["eval"][sp]["net"] - base["eval"][sp]["net"]) for sp in ("H1", "H2")}
        s["d_f10"] = {sp: round(s["eval"][sp]["f10"] - base["eval"][sp]["f10"], 1) for sp in ("H1", "H2")}
        s["d_p10"] = {sp: round(s["eval"][sp]["p10"] - base["eval"][sp]["p10"], 1) for sp in ("H1", "H2")}
        s["d_stress"] = {sp: s["stress"][sp]["net"] - base["stress"][sp]["net"] for sp in SPANS}
        res["variants"][nm] = s
        print(nm, json.dumps({k: s[k] for k in ("d_lit", "d_eval", "d_f10", "d_p10", "d_stress", "changed", "perm_p_oos")}),
              flush=True)
    H = holm(ps)
    for nm, s in res["variants"].items():
        s["holm_p"] = H[nm]
        g = (all(s["d_lit"][h] > 0 and s["d_eval"][h] > 0 and s["d_f10"][h] <= 0 and s["d_stress"][h] > 0 for h in ("H1", "H2"))
             and s["d_lit"]["2021-25"] >= 0 and all(2.0 <= s["lit"][h]["tpw"] <= 4.0 for h in ("H1", "H2")))
        s["gates"] = bool(g)
        s["verdict"] = "PASS" if g and H[nm] < 0.05 else "WATCH" if g else "NO"
    res["meta"]["secs"] = round(time.time() - t0)
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    print("baseline", json.dumps(base))
    for nm, s in res["variants"].items():
        print(nm, s["verdict"], "holm", s["holm_p"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]:
        raise SystemExit(1 if check() else 0)
    main()
