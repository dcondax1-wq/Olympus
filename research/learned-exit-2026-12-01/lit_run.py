"""LIT part of the learned-exit study (DESIGN.md next to this file). PAPER RESEARCH ONLY; reads the repo, writes only here.

    python -X utf8 research/learned-exit-2026-12-01/lit_run.py   -> lit_results.json, lit_rows.npz
Base = research/targets-owner-2026-12-01/lit_run.py (live LIT re-walked by a copy of tools/lit_edge.manage, 0 mismatches)
with its rule hooks replaced by ONE hook: the learned exit (learn.Policy) at every 5m close.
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
sys.path.insert(0, HERE)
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

import learn as LN  # noqa: E402

assert A.S26[-1] == _ALL[-1], (A.S26[-1], _ALL[-1])
SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-01-01", "2025-12-31")}
LIVE, BE_OFF, SLIP, PV = E.LIVE, E.BE_OFF, E.SLIP, E.PV
TICK = 0.25


def manage(POL, BX, fill, d, entry, stop, tg, s_day, risk, tkey):
    """tools/lit_edge.manage (live: POL None / mode off) + the learned exit hook (direction space)."""
    B = BX.B
    hi_d, lo_d, c_d, o_d = B.dirs(d)
    flat = LIVE["flat_mod"]
    on1 = B.secs == 60
    tc = LIVE.get("t_check") if on1 else None
    be_r = LIVE["be_r"]
    cur, be_done, mfe, worst = stop, False, 0.0, 0.0
    cut = None
    k = fill
    exit_px = kind = None
    t_fill = int(B.t[fill])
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
        if POL is not None:
            tce = int(B.t[k]) + B.secs
            if tce % 300 == 0 and k + 1 < B.n and B.day[k + 1] == s_day and B.mod[k + 1] < 1080:
                now = float(o_d[k + 1]) - SLIP - entry
                if POL.at(tkey, k, tce, d, (float(c_d[k]) - entry) / risk, mfe, (tce - t_fill) / 300.0,
                          tg - float(c_d[k]), be_done, now):
                    cut = "LEARN"; k += 1; continue
        k += 1
    if exit_px is None:
        return None
    return kind, exit_px - entry, worst, mfe, k, tg


def units(POL):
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
        kind, pts, worst, mfe, kx, tg2 = manage(POL, BX, fill, d, entry, stop, tg, int(B.day[fill]), risk, int(t["entry_t"]))
        out.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(B.t[kx]) + B.secs, "dir": d, "exit": kind,
                    "risk": round(risk, 2), "tgt": round(tg2 - entry, 2), "pts": round(pts, 4), "w1": round(worst, 4),
                    "legs": [(1.0, pts)], "mfe": round(mfe, 3), "tf": t["tf"], "m": 1.0, "floored": False,
                    "live_exit": t.get("exit"), "live_pts": round((t["pnl"] + E.COMM * t["qty"]) / (PV * t["qty"]), 4),
                    "entry_px": t["entry_px"], "stop_px": t["stop_px"], "target_px": round(tg2 * d, 2)})
    return out


def costed(U, stress=False, comm=True):
    """engine/costs.py overlay (as night exits-lit / targets study): +1 tick entry, +1 tick on every non-target exit
    (the learned exit included), +$0.50/micro commission on the LIT-size path. stress: +1 tick entry and exit."""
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


def perm_p(diff, n=10000, seed=7):
    diff = np.asarray(diff, float)
    diff = diff[np.abs(diff) > 0.5]
    if not len(diff):
        return 1.0
    rng = np.random.default_rng(seed)
    sg = rng.choice([-1.0, 1.0], size=(n, len(diff)))
    return float(((sg * diff).mean(axis=1) >= diff.mean()).sum() + 1) / (n + 1)


def span_of(day):
    return "H1" if "2026-01-01" <= day <= "2026-06-30" else "H2" if day >= "2026-07-01" else "2021-25"


def main(v2=False):
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    from engine import lit
    MF = LN.MarketFeats(lit.Market())
    # ---- live + identity (hook off) and record (hook records, never exits)
    U0 = units(None)
    T = E.ctx()["T"]
    bad = sum(1 for t, u in zip(T, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    POL = LN.Policy(MF)
    Ur = units(POL)
    bad_r = sum(1 for a, b in zip(U0, Ur) if a["exit"] != b["exit"] or abs(a["pts"] - b["pts"]) > 1e-9)
    say(f"identity: {len(U0)} trades, {bad} differ from stored live exits, record pass changes {bad_r}; "
        f"{len(POL.rows)} decision rows")
    # ---- labels (costed: learned exit pays the non-target tick; entry tick / commission cancel)
    trades = {}
    for u in U0:
        fin = u["pts"] - (0.0 if str(u["exit"]).startswith("TARGET") else TICK)
        trades[u["entry_t"]] = {"day": u["day"], "final_rc": fin / u["risk"], "risk": u["risk"], "now_cost": TICK}
    keys, X, y, w, mon, tk = LN.build_xy(POL.rows, trades)
    tday = {k: v["day"] for k, v in trades.items()}
    say(f"rows {len(keys)}, trades with rows {len(set(tk))}, hold-worse share {y.mean():.3f} (weighted {np.average(y, weights=w):.3f})")
    np.savez_compressed(os.path.join(HERE, "lit_rows.npz"), X=X, y=y, w=w, mon=mon, tk=np.array(tk), feats=np.array(LN.FEATS))
    # ---- walk-forward probabilities
    probs, last = {}, {}
    for mname in LN.MODELS:
        probs[mname], last[mname] = LN.walk_forward(keys, X, y, w, mon, tk, tday, mname)
        say(f"{mname}: {len(probs[mname])} rows predicted, last model month {last[mname].get('month')}")
    probs["PLACEBO"], _ = LN.walk_forward(keys, X, y, w, mon, tk, tday, "GBT", shuffle=True)
    opts = [(f"{m} {th:.2f}", m, th) for m in ("GBT", "LOGIT") for th in LN.THRESH]
    expl = {m: LN.explain(last[m]["model"], LN.FEATS) for m in last if last[m]}
    tag = ""
    if v2:
        import learn_v2 as V2
        s2 = V2.sources(keys, X, y, w, mon, tk, tday, POL.rows, trades, say, LN.FEATS)
        expl.update({k: v for k, v in s2.items() if k.endswith("_explain")})
        probs.update({k: v for k, v in s2.items() if not k.endswith("_explain")})
        opts = V2.options()
        tag = "_v2"
    # ---- baseline
    L0, _, base = summary(U0)
    chk = [d for d in _ALL if d >= "2026-07-01" or d <= "2025-12-31"]
    d0 = daily(L0, chk)
    res = {"meta": {"run": dt.datetime.now().isoformat(timespec="seconds"), "trades": len(U0), "first": U0[0]["day"],
                    "last": U0[-1]["day"], "sessions_last": _ALL[-1], "identity_mismatches": bad, "record_changes": bad_r,
                    "rows": len(keys), "hold_worse_share": round(float(y.mean()), 3), "eval_cfg": A.CFG,
                    "warmup_first_month": min((LN.month_of(tday[k[0]]) for k in probs["GBT"]), default=None)},
           "baseline": base, "options": {}, "explain": expl,
           "trades": {}}
    POL.mode = "apply"
    U_by = {}
    for nm, m, th in opts:
        POL.prob, POL.thr, POL.fired = probs[m], th, []
        U = units(POL)
        U_by[nm] = U
        L, _, s = summary(U)
        diff = daily(L, chk) - d0
        s["p"] = round(perm_p(diff), 4)
        bu = {u["entry_t"]: u for u in U0}
        ch = [u for u in U if u["exit"] != bu[u["entry_t"]]["exit"] or abs(u["pts"] - bu[u["entry_t"]]["pts"]) > 1e-6]
        s["changed"] = dict(collections.Counter(span_of(u["day"]) for u in ch))
        s["learn_exits"] = dict(collections.Counter(span_of(u["day"]) for u in U if u["exit"] == "LEARN"))
        s["dR_changed"] = {sp: round(float(sum((u["pts"] - bu[u["entry_t"]]["pts"]) / u["risk"] for u in ch if span_of(u["day"]) == sp)), 2)
                           for sp in SPANS}
        s["better_worse"] = {sp: [sum(1 for u in ch if span_of(u["day"]) == sp and u["pts"] > bu[u["entry_t"]]["pts"]),
                                  sum(1 for u in ch if span_of(u["day"]) == sp and u["pts"] < bu[u["entry_t"]]["pts"])] for sp in SPANS}
        res["options"][nm] = s
        say(f"{nm}: " + " | ".join(f"{sp} ${s['lit'][sp]['per_month']:,}/mo PF {s['lit'][sp]['pf']}" for sp in SPANS)
            + " | eval " + " ".join(f"{sp} ${s['eval'][sp]['net']:,} {s['eval'][sp]['p10']}/{s['eval'][sp]['f10']}" for sp in s["eval"])
            + f" | p {s['p']} | changed {s['changed']}")
    # ---- pick (Jan-Jun fixed-size net above live), placebo at the pick's threshold
    b1 = base["lit"]["H1"]["net"]
    cand = [(res["options"][nm]["lit"]["H1"]["net"], nm) for nm in res["options"] if res["options"][nm]["lit"]["H1"]["net"] > b1]
    pick = max(cand)[1] if cand else None
    res["pick"] = pick
    th = dict((nm, t_) for nm, _, t_ in opts).get(pick, 0.25 if v2 else 0.6)
    if v2 and pick and not pick.startswith("EV"):
        th = 0.25
    POL.prob, POL.thr, POL.fired = probs["PLACEBO"], th, []
    U = units(POL)
    L, _, s = summary(U)
    s["p"] = round(perm_p(daily(L, chk) - d0), 4)
    s["thr"] = th
    res["placebo"] = s
    say(f"pick {pick}; placebo (shuffled labels) @ {th}: " + " | ".join(f"{sp} ${s['lit'][sp]['per_month']:,}/mo" for sp in SPANS))
    # ---- per-trade list for the pick (Sep-Nov) and the live list
    lb = {l["entry_t"]: l for l in L0}
    res["trades"]["live"] = [{k: u[k] for k in ("day", "entry_t", "exit_t", "dir", "exit", "risk", "mfe")}
                             | {"R": round(u["pts"] / u["risk"], 3), "usd": lb[u["entry_t"]]["pnl"]}
                             for u in costed(U0) if u["day"] >= "2026-09-01"]
    if pick:
        Lp = {l["entry_t"]: l for l in E.lit_size(costed(U_by[pick]))}
        res["trades"]["pick"] = [{"day": u["day"], "entry_t": u["entry_t"], "exit": u["exit"], "R": round(u["pts"] / u["risk"], 3),
                                  "usd": Lp[u["entry_t"]]["pnl"]} for u in costed(U_by[pick]) if u["day"] >= "2026-09-01"]
    res["meta"]["secs"] = round(time.time() - t0)
    with open(os.path.join(HERE, f"lit_results{tag}.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    say("baseline " + " | ".join(f"{sp} ${base['lit'][sp]['per_month']:,}/mo PF {base['lit'][sp]['pf']}" for sp in SPANS)
        + " | eval " + " ".join(f"{sp} ${base['eval'][sp]['net']:,} {base['eval'][sp]['p10']}/{base['eval'][sp]['f10']}" for sp in base["eval"]))


if __name__ == "__main__":
    main(v2="--v2" in sys.argv)
