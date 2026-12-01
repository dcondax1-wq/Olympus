"""LIT part of the DOL engine test (DESIGN.md). PAPER RESEARCH ONLY; reads the repo, writes only here.
    python -X utf8 research/dol-engine-2026-12-01/lit_run.py   -> lit_results.json
Base = dol-targets-2026-12-01/lit_run.py (live LIT re-walked by a copy of tools/lit_edge.manage, 0 mismatches); the hook
grows from {fix, lock} to {fix, locks[], cut_t} and a trade can be split in weighted legs (hyb.plan).
"""
from __future__ import annotations

import collections
import datetime as dt
import importlib.util
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
_sp = importlib.util.spec_from_file_location("old_lit", os.path.join(REPO, "research", "dol-targets-2026-12-01", "lit_run.py"))
O = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(O)
sys.path.insert(0, HERE)
import hyb as HY  # noqa: E402

E, R, A = O.E, O.R, O.A
LIVE, BE_OFF, SLIP, PV = O.LIVE, O.BE_OFF, O.SLIP, O.PV
SPANS = O.SPANS
TICK = 0.25


def manage(X, BX, fill, d, entry, stop, tg, s_day, risk, day):
    """tools/lit_edge.manage (live: hooks off) + hooks fix / locks / cut_t (direction space)."""
    X = X or {}
    B = BX.B
    hi_d, lo_d, c_d, o_d = B.dirs(d)
    flat = LIVE["flat_mod"]
    on1 = B.secs == 60
    tc = LIVE.get("t_check") if on1 else None
    be_r = LIVE["be_r"]
    fx, locks, ct = X.get("fix"), list(X.get("locks") or []), X.get("cut_t")
    if fx:
        tg = entry + fx * risk
    cur, be_done, mfe, worst = stop, False, 0.0, 0.0
    lock_done = False
    cut = None
    k = fill
    exit_px = kind = None
    while k < B.n:
        if B.day[k] != s_day or B.mod[k] >= 1080:
            k -= 1; exit_px, kind = float(c_d[k]) - SLIP, "EOD"; break
        if cut is not None:
            exit_px, kind = float(o_d[k]) - SLIP, cut; break
        if ct and k > fill and int(B.t[k]) >= ct:
            exit_px, kind = float(o_d[k]) - SLIP, "DOLX"; break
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
        while locks and mfe >= locks[0][0] - 1e-9:
            trg, sr = locks.pop(0)
            if entry + sr * risk > cur:
                cur = entry + sr * risk
                lock_done = True
        if B.mod[k] >= flat:
            exit_px, kind = float(c_d[k]) - SLIP, "EOD"; break
        if tc and not be_done and round((B.t[k] - B.t[fill]) / 60.0) + 1 == int(tc.get("at", 15)) \
                and mfe < float(tc.get("mfe", 0.5)) and c_d[k] < entry - float(tc.get("x", 0.3)) * risk:
            if k + 1 < B.n and B.day[k + 1] == s_day:
                cut = "CUT_T15"
                k += 1
                continue
        k += 1
    if exit_px is None:
        return None
    return kind, exit_px - entry, worst, mfe, k, tg


CH = collections.Counter()


def units(rn):
    c = E.ctx()
    out = []
    for t in c["T"]:
        BX = c[60] if t["tf"] == 1 else c[300]
        B = BX.B
        d = t["dir"]
        fill = int(np.searchsorted(B.t, t["entry_t"]))
        entry, stop, tg = t["entry_px"] * d, t["stop_px"] * d, t["target_px"] * d
        risk = entry - stop
        args = (BX, fill, d, entry, stop, tg, int(B.day[fill]), risk, str(t["day"]))
        k0, p0, w0, mfe0, kx0, tg0 = manage({}, *args)
        legs = [(1.0, {})]
        if rn is not None:
            tl = (tg - entry) / risk
            legs = HY.plan(rn, int(t["entry_t"]), float(t["entry_px"]), d, risk, tl, exit_t=int(B.t[kx0]) + B.secs)
        pts, mk, worst, kx, kinds, hit1 = 0.0, 0.0, 0.0, fill, [], None
        for w, hk in legs:
            kind, p, wst, mfe, kxx, tgx = manage(hk, *args) if hk else (k0, p0, w0, mfe0, kx0, tg0)
            pts += w * p
            mk += w * (0.0 if kind == "TARGET" else 1.0)
            worst = min(worst, wst)
            kx = max(kx, kxx)
            kinds.append(kind)
            if hit1 is None:
                hit1 = kind == "TARGET"
        kind = kinds[-1] if len(kinds) == 1 else "+".join(kinds)
        if rn is not None:
            CH[(rn, "changed")] += int(abs(pts - p0) > 1e-9)
            CH[(rn, "n")] += 1
            CH[(rn, "legs")] += int(len(legs) > 1)
            if len(legs) > 1:
                CH[(rn, "leg1_hit")] += int(bool(hit1))
        out.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(B.t[kx]) + B.secs, "dir": d, "exit": kind,
                    "risk": round(risk, 2), "tgt": round(tg - entry, 2), "pts": round(pts, 4), "w1": round(worst, 4),
                    "legs": [(1.0, pts)], "mfe": round(mfe0, 3), "tf": t["tf"], "m": 1.0, "floored": False,
                    "live_exit": t.get("exit"), "live_pts": round((t["pnl"] + E.COMM * t["qty"]) / (PV * t["qty"]), 4),
                    "entry_px": t["entry_px"], "stop_px": t["stop_px"], "target_px": t["target_px"],
                    "mkt": mk, "hit": bool(hit1), "tR": round((tg - entry) / risk, 3)})
    return out


def main():
    t0 = time.time()
    U0 = units(None)
    T = E.ctx()["T"]
    bad = sum(1 for t, u in zip(T, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    print(f"identity: {len(U0)} trades, {bad} differ from the stored live exits", flush=True)
    L0, _, base = O.summary(U0)
    chk = [d for d in O._ALL if d >= "2026-07-01" or d <= "2025-12-31"]
    res = {"meta": {"run": dt.datetime.now().isoformat(timespec="seconds"), "trades": len(U0), "first": U0[0]["day"],
                    "last": U0[-1]["day"], "sessions_last": O._ALL[-1], "identity_mismatches": bad}, "baseline": base,
           "variants": {}}
    d0 = O.daily(L0, chk)
    for nm in HY.VARIANTS:
        U = units(nm)
        L, _, s = O.summary(U)
        diff = O.daily(L, chk) - d0
        diff = diff[np.abs(diff) > 0.5]
        p = 1.0
        if len(diff):
            rng = np.random.default_rng(7)
            sg = rng.choice([-1.0, 1.0], size=(10000, len(diff)))
            p = float(((sg * diff).mean(axis=1) >= diff.mean()).sum() + 1) / 10001
        s["p"] = round(p, 4)
        s["changed_pct"] = round(100.0 * CH[(nm, "changed")] / max(1, CH[(nm, "n")]), 1)
        s["partial_trades"] = CH[(nm, "legs")]
        s["partial_hit_pct"] = round(100.0 * CH[(nm, "leg1_hit")] / CH[(nm, "legs")], 1) if CH[(nm, "legs")] else None
        res["variants"][nm] = s
        print(nm, json.dumps({sp: (s["lit"][sp]["per_month"], s["lit"][sp]["pf"]) for sp in SPANS}),
              json.dumps({sp: (s["eval"][sp]["net"], s["eval"][sp]["p10"], s["eval"][sp]["f10"]) for sp in s["eval"]}),
              "p", s["p"], "changed", s["changed_pct"], f"{time.time() - t0:.0f}s", flush=True)
    res["meta"]["secs"] = round(time.time() - t0)
    json.dump(res, open(os.path.join(HERE, "lit_results.json"), "w", encoding="utf-8"), indent=1, default=str)
    print("baseline", json.dumps({sp: (base["lit"][sp]["per_month"], base["lit"][sp]["pf"]) for sp in SPANS}),
          json.dumps({sp: (base["eval"][sp]["net"], base["eval"][sp]["p10"], base["eval"][sp]["f10"]) for sp in base["eval"]}))


if __name__ == "__main__":
    main()
