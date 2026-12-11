"""LIT part of the filters-levels lane (DESIGN.md, committed before this ran). PAPER RESEARCH ONLY; writes next to this file.
    python -X utf8 research/wave1211/filters-levels/run_lit.py   -> lit_results.json, lit_features.csv.gz
Base + Mode A / Mode B + stats come from research/aegis/regime/run_regime.py (live LIT, identity-checked replay)."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "research", "aegis", "regime"))
import run_regime as RG  # noqa: E402  (chdir REPO, loads the live LIT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import evalsim as EV  # noqa: E402
import levels as L  # noqa: E402

LR, F, C = RG.LR, RG.F, RG.C
RG.INFO_SPANS.clear()  # own spans below; the harness info rows crash on an empty span
SKIPS = ("V01", "V02", "V03", "V04", "V05", "V06", "V07", "V09")
SPN = {"H1": ("2026-01-01", "2026-06-30"), "Jul-Oct": ("2026-07-01", "2026-10-31"), "Nov-Dec3": ("2026-11-01", "2026-12-31"),
       "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-01-01", "2025-12-31")}
_CX = {}


def cx_sig(t):
    """Level context at the signal (decision = close of the 5m CISD trigger bar, planned entry / stop)."""
    k = RG.key(t)
    if k not in _CX:
        s = RG.sig(t)
        d = s["d"]
        T = int(RG.Mt[s["i"]]) + 300
        e = s["ep"] * d
        _CX[k] = L.ctx(T, e, d, s["risk"], stop=e - d * s["risk"])
    return _CX[k]


def rule(v):
    return lambda t: {"reject": L.decide(cx_sig(t), v) == 0.0}


def target_units(v):
    """V10 / V11: the live replay with the target cut 2 ticks in front of a level (levels at the signal, actual fill)."""
    c = RG.E.ctx()
    out = []
    n_cut = 0
    for t in c["T"]:
        BX = c[60] if t["tf"] == 1 else c[300]
        B = BX.B
        d = t["dir"]
        fill = int(np.searchsorted(B.t, t["entry_t"]))
        entry, stop, tg = t["entry_px"] * d, t["stop_px"] * d, t["target_px"] * d
        risk = entry - stop
        s = RG.sig(t)
        cx = L.ctx(int(RG.Mt[s["i"]]) + 300, t["entry_px"], d, risk)
        new = L.target_cut(cx, v, risk, tg - entry)
        X = {}
        if new is not None:
            X = {"fix": new / risk}
            n_cut += 1
        kind, pts, worst, mfe, kx, tg2 = LR.manage(X, BX, fill, d, entry, stop, tg, int(B.day[fill]), risk, str(t["day"]))
        out.append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(B.t[kx]) + B.secs, "dir": d, "exit": kind,
                    "risk": round(risk, 2), "tgt": round(tg2 - entry, 2), "pts": round(pts, 4), "w1": round(worst, 4),
                    "legs": [(1.0, pts)], "mfe": round(mfe, 3), "tf": t["tf"], "m": 1.0, "floored": False,
                    "live_exit": t.get("exit"), "live_pts": 0.0, "entry_px": t["entry_px"], "stop_px": t["stop_px"],
                    "target_px": round(tg2 * d, 2), "mkt": None, "hit": kind == "TARGET", "tR": round((tg2 - entry) / risk, 3)})
    return out, n_cut


def span_stats(Ls):
    o = {}
    sess = list(F.SESS)
    for sp, (a, b) in SPN.items():
        x = [l for l in Ls if a <= l["day"] <= b]
        S = [s for s in sess if a <= s <= b]
        p = np.array([l["pnl"] for l in x]) if x else np.zeros(0)
        byd = {}
        for l in x:
            byd[l["day"]] = byd.get(l["day"], 0.0) + l["pnl"]
        eq = np.cumsum([byd.get(s, 0.0) for s in S]) if S else np.zeros(0)
        dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
        gl = -p[p < 0].sum()
        o[sp] = {"n": len(x), "tpw": round(len(x) / (len(S) / 5), 2) if S else None,
                 "win": round(100.0 * float((p > 0).mean()), 1) if len(p) else None,
                 "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
                 "per_month": round(float(p.sum()) / (len(S) / 21)) if S else None, "dd": round(dd)}
    return o


def evals(U):
    Uc = LR.costed(U)
    tr = [(u["day"], u["pts"] / u["risk"] * float(u.get("m", 1.0))) for u in Uc]
    sess = list(F.SESS)
    return {sp: {ac: EV.run(tr, sess, SPN[sp], ac) for ac in EV.ACCTS} for sp in ("H1", "Jul-Oct", "H2", "2021-25")}


def full(U):
    Ls, s = RG.stats_full(U)
    _, Lst, _ = LR.summary(U)
    return Ls, {"spans": span_stats(Ls), "stress": span_stats(Lst), "eval50k_harness": s["eval"], "eval": evals(U)}


def verdict(s, s0, p_holm):
    a, b = s["spans"], s0["spans"]
    g = {"picked_H1": a["H1"]["net"] > b["H1"]["net"] and (a["H1"]["pf"] or 0) >= (b["H1"]["pf"] or 0),
         "JulOct_up": a["Jul-Oct"]["net"] > b["Jul-Oct"]["net"], "H2_up": a["H2"]["net"] > b["H2"]["net"],
         "stress_H2_up": s["stress"]["H2"]["net"] > s0["stress"]["H2"]["net"],
         "2021_25_not_worse": a["2021-25"]["net"] >= b["2021-25"]["net"],
         "tpw_2_4": all(2.0 <= (a[sp]["tpw"] or 0) <= 4.0 for sp in ("H1", "H2")),
         "eval_not_worse": all(s["eval50k_harness"][sp]["p10"] >= s0["eval50k_harness"][sp]["p10"] - 2.0 for sp in ("H1", "H2")),
         "holm_p_lt_0.05": p_holm < 0.05}
    g["PASS"] = all(g.values())
    return g


def main():
    t0 = time.time()
    say = lambda m: print(f"[{time.time() - t0:5.0f}s] {m}", flush=True)  # noqa: E731
    T0, U0 = RG.T0, LR.units(None)
    bad = sum(1 for t, u in zip(T0, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    assert bad == 0, bad
    L0, S0 = full(U0)
    chk = [d for d in F.SESS if d >= "2026-07-01" or d <= "2025-12-31"]
    say(f"base {len(U0)} trades: " + json.dumps({k: (v['n'], v['pf'], v['net']) for k, v in S0['spans'].items()}))
    # features (shared column names)
    lb = {x["entry_t"]: x for x in L0}
    feats = []
    for t, u in zip(T0, U0):
        cx = cx_sig(t)
        row = {"id": f"LIT-{t['entry_t']}", "strat": "LIT", "member": "LIT",
               "entry_t": pd.Timestamp(int(t["entry_t"]), unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M"),
               "side": int(t["dir"]), "R": round(lb[u["entry_t"]]["pts"] / u["risk"], 3), "usd": lb[u["entry_t"]]["pnl"],
               "exit_kind": u["exit"]}
        row.update(cx["feat"] if cx else {})
        if cx:
            row.update({f"lvl_{v}": L.decide(cx, v) for v in SKIPS + ("V08",)})
        feats.append(row)
    pd.DataFrame(feats).to_csv(os.path.join(HERE, "lit_features.csv.gz"), index=False, compression="gzip")
    say("features")
    res = {"meta": {"run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "trades": len(U0), "identity_mismatches": bad,
                    "first": U0[0]["day"], "last": U0[-1]["day"]}, "base": S0, "var": {}}
    ps = {}
    for v in SKIPS:
        fn = rule(v)
        UB = [u for t, u in zip(T0, U0) if not fn(t)["reject"]]
        LB, SB = full(UB)
        TA, skip, log = RG.mode_a(fn)
        UA = RG.units_of(TA)
        LA, SA = full(UA)
        pA = RG.perm_p(LA, L0, chk)
        pB = RG.perm_p(LB, L0, chk)
        fired = {sp: sum(1 for t in T0 if fn(t)["reject"] and a <= t["day"] <= b) for sp, (a, b) in SPN.items()}
        res["var"][v] = {"A": SA, "B": SB, "p": pA[0], "pB": pB[0], "chk_diff_usd": pA[1], "skip_keys": len(skip),
                         "iters": len(log), "fired_base": fired, "changes_A": RG.removed_added(LA, L0)}
        ps[v] = pA[0]
        say(f"{v} A " + json.dumps({k: (x['n'], x['pf'], x['net']) for k, x in SA['spans'].items()}) + f" p {pA[0]} fired {fired}")
    # V08 x0.5
    UV = []
    for t, u in zip(T0, U0):
        x = dict(u)
        x["m"] = L.decide(cx_sig(t), "V08")
        UV.append(x)
    LV, SV = full(UV)
    pv = RG.perm_p(LV, L0, chk)
    res["var"]["V08"] = {"A": SV, "p": pv[0], "chk_diff_usd": pv[1],
                         "fired_base": {sp: sum(1 for u in UV if u["m"] < 1 and a <= u["day"] <= b) for sp, (a, b) in SPN.items()}}
    ps["V08"] = pv[0]
    say("V08 " + json.dumps({k: (x['n'], x['pf'], x['net']) for k, x in SV['spans'].items()}) + f" p {pv[0]}")
    for v in ("V10", "V11"):
        UT, ncut = target_units(v)
        LT, ST = full(UT)
        pt = RG.perm_p(LT, L0, chk)
        res["var"][v] = {"A": ST, "p": pt[0], "chk_diff_usd": pt[1], "cut_trades": ncut,
                         "hit_pct": {sp: round(100.0 * sum(u["hit"] for u in UT if a <= u["day"] <= b) /
                                               max(1, sum(1 for u in UT if a <= u["day"] <= b)), 1) for sp, (a, b) in SPN.items()}}
        ps[v] = pt[0]
        say(f"{v} " + json.dumps({k: (x['n'], x['pf'], x['net']) for k, x in ST['spans'].items()}) + f" p {pt[0]} cut {ncut}")
    res["base_hit_pct"] = {sp: round(100.0 * sum(u["exit"] == "TARGET" for u in U0 if a <= u["day"] <= b) /
                                     max(1, sum(1 for u in U0 if a <= u["day"] <= b)), 1) for sp, (a, b) in SPN.items()}
    res["raw_p"] = ps
    json.dump(res, open(os.path.join(HERE, "lit_raw.json"), "w"), indent=1,
              default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    say("-> lit_raw.json (Holm over 23 applied in verdict.py with the ATLAS p's)")


if __name__ == "__main__":
    main()
