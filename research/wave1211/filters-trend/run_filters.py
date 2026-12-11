"""WAVE 1211 lane filters-trend (DESIGN.md, committed before this ran). PAPER RESEARCH ONLY; writes results.json + ledger here.

    python -X utf8 research/wave1211/filters-trend/run_filters.py

12 EMA / MACD / ADX skip rules x {LIT (Mode A, live way), ATLAS book (EMA+MACD+S/R, trade removed)} = 24 variants.
LIT = the identity-checked live replay (research/dol-targets-2026-12-01/lit_run.py); ATLAS = run_round2.atlas_trades
(identity-checked live copies), priced at the backtest cost AND the measured +4.9-tick entry cost (run_round4.priced).
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "research", "aegis", "regime"))
import run_round4 as R4  # noqa: E402  (imports run_round2 -> run_regime -> lit_run / atlas_run)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine.analytics import PLANS, simulate_eval  # noqa: E402

R2, RG, AR, LR = R4.R2, R4.RG, R4.AR, R4.LR
F = RG.F
NY = ZoneInfo("America/New_York")
TICK = 0.25

# ------------------------------------------------------------------ spans (DESIGN.md)
LIT_SPANS = {"H1": ("2026-01-01", "2026-06-30"), "Jul-Oct": ("2026-07-01", "2026-10-31"),
             "Oct17-Dec3": ("2026-10-17", "2026-12-31"), "2021-25": ("2021-01-01", "2025-12-31")}
AT_SPANS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-11-01", "2025-12-31")}
P50 = PLANS["builder_50k"]
P25 = {**P50, "name": "MFFU Builder 25K", "start": 25000, "target": 1500, "mll": 1000, "dll": 600, "max_minis": 2}


# ------------------------------------------------------------------ features (bars closed at or before entry)
def ema(x, n):
    a = 2.0 / (n + 1)
    out = np.empty_like(x)
    m = x[0]
    for i, v in enumerate(x):
        m = a * v + (1 - a) * m
        out[i] = m
    return out


def load_tf(name, sec):
    d = pd.read_csv(os.path.join(REPO, "data", f"NQ_{name}.csv"))
    d = d.sort_values("time").drop_duplicates("time")
    c = d["close"].to_numpy(float)
    f = {"close_t": d["time"].to_numpy(np.int64) + sec, "c": c}
    for n in (9, 21, 50, 200):
        f[f"ema{n}"] = ema(c, n)
    macd = ema(c, 12) - ema(c, 26)
    f["hist"] = macd - ema(macd, 9)
    if name == "5m":
        h, lo = d["high"].to_numpy(float), d["low"].to_numpy(float)
        pc = np.r_[c[0], c[:-1]]
        tr = np.maximum(h - lo, np.maximum(abs(h - pc), abs(lo - pc)))
        up, dn = h - np.r_[h[0], h[:-1]], np.r_[lo[0], lo[:-1]] - lo
        pdm = np.where((up > dn) & (up > 0), up, 0.0)
        mdm = np.where((dn > up) & (dn > 0), dn, 0.0)

        def wild(x, n=14):
            o = np.empty_like(x)
            s = x[:n].sum()
            o[:n] = s
            for i in range(n, len(x)):
                s = s - s / n + x[i]
                o[i] = s
            return o
        atr, pdi_s, mdi_s = wild(tr), wild(pdm), wild(mdm)
        pdi, mdi = 100 * pdi_s / np.maximum(atr, 1e-9), 100 * mdi_s / np.maximum(atr, 1e-9)
        dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9)
        adx = np.empty_like(dx)
        a = dx[0]
        for i, v in enumerate(dx):
            a = (a * 13 + v) / 14
            adx[i] = a
        f.update({"adx": adx, "pdi": pdi, "mdi": mdi, "atr14": atr / 14})
    return f


TF = {}


def feats(entry_t, side):
    out = {}
    for nm in ("5m", "15m", "1h"):
        f = TF[nm]
        i = int(np.searchsorted(f["close_t"], int(entry_t), side="right")) - 1
        if i < 3:
            return None
        px = TF["5m"]["c"][int(np.searchsorted(TF["5m"]["close_t"], int(entry_t), side="right")) - 1]
        for n in (9, 21, 50, 200):
            out[f"ema{n}_{nm}_side"] = 1 if px > f[f"ema{n}"][i] else -1
        st = 1 if f["ema9"][i] > f["ema21"][i] > f["ema50"][i] else -1 if f["ema9"][i] < f["ema21"][i] < f["ema50"][i] else 0
        out[f"ema_stack_{nm}"] = st
        out[f"macd_hist_{nm}"] = float(f["hist"][i])
        if nm == "5m":
            out["ema21_5m_slope"] = float(f["ema21"][i] - f["ema21"][i - 3])
            out["adx14_5m"] = float(f["adx"][i])
            out["pdi_5m"], out["mdi_5m"] = float(f["pdi"][i]), float(f["mdi"][i])
            out["atr14_5m_pts"] = float(f["atr14"][i])
        if nm == "1h":
            out["ema50_1h_slope"] = float(f["ema50"][i] - f["ema50"][i - 3])
    s = int(side)
    out["htf_trend_1h"] = out["ema_stack_1h"]
    out["with_trend"] = bool(out["htf_trend_1h"] == s)
    return out


def rules_of(x, s):
    if x is None:
        return {k: False for k in RULE_IDS}
    sg = lambda v: 1 if v > 0 else -1 if v < 0 else 0  # noqa: E731
    r = {"F01": x["ema50_1h_side"] != s, "F02": x["ema200_1h_side"] != s,
         "F03": sg(x["ema21_5m_slope"]) != s, "F04": x["ema_stack_1h"] == -s, "F05": x["ema_stack_5m"] == -s,
         "F06": sg(x["macd_hist_5m"]) != s, "F07": sg(x["macd_hist_15m"]) != s, "F08": sg(x["macd_hist_1h"]) != s,
         "F09": x["adx14_5m"] < 20,
         "F10": x["adx14_5m"] >= 25 and ((x["mdi_5m"] > x["pdi_5m"]) if s == 1 else (x["pdi_5m"] > x["mdi_5m"])),
         "F11": x["ema21_15m_side"] != s and x["ema21_1h_side"] != s}
    r["F12"] = sum(r[k] for k in ("F01", "F03", "F06", "F07", "F08")) >= 4
    return {k: bool(v) for k, v in r.items()}


RULE_IDS = [f"F{i:02d}" for i in range(1, 13)]
_FC = {}


def rule_fn(rid):
    def fn(t):
        k = (int(t["entry_t"]), int(t["dir"]))
        if k not in _FC:
            x = feats(*k)
            _FC[k] = (x, rules_of(x, k[1]))
        return _FC[k][1][rid]
    return fn


# ------------------------------------------------------------------ stats
def span_stats(T, sess, a, b, half_for_25k=True):
    """T: [{day, pnl, low?}] -> n, tpw, win, pf, net, per_month, dd, eval 50K (as sized) and 25K (half size)."""
    S = [x for x in sess if a <= x <= b]
    tt = [t for t in T if a <= t["day"] <= b]
    p = np.array([t["pnl"] for t in tt]) if tt else np.zeros(0)
    byd = collections.defaultdict(float)
    for t in tt:
        byd[t["day"]] += t["pnl"]
    eq = np.cumsum([byd.get(x, 0.0) for x in S]) if S else np.zeros(0)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(eq) else 0.0
    gl = -p[p < 0].sum()
    o = {"n": len(tt), "tpw": round(len(tt) / max(1e-9, len(S) / 5), 2),
         "win": round(100.0 * float((p > 0).mean()), 1) if len(p) else None,
         "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
         "per_month": round(float(p.sum()) / max(1e-9, len(S) / 21)), "dd": round(dd)}
    for nm, plan, k in (("e50", P50, 1.0), ("e25", P25, 0.5 if half_for_25k else 1.0)):
        days = R4.rl.days_of([{"day": t["day"], "pnl": k * t["pnl"], "low": k * t.get("low", min(0.0, t["pnl"]))} for t in tt], S)
        pn, lo = [d["pnl"] for d in days], [d["low"] for d in days]
        res = [simulate_eval(pn[i:i + 60], plan, lo[i:i + 60]) for i in range(len(days))]
        n = len(res) or 1
        passes = [r["days"] for r in res if r["result"] == "PASS"]
        o[nm] = {"p10": round(100 * sum(r["result"] == "PASS" and r["days"] <= 10 for r in res) / n, 1),
                 "f10": round(100 * sum(r["result"] == "FAIL" and r["days"] <= 10 for r in res) / n, 1),
                 "p30": round(100 * sum(r["result"] == "PASS" and r["days"] <= 30 for r in res) / n, 1),
                 "f30": round(100 * sum(r["result"] == "FAIL" and r["days"] <= 30 for r in res) / n, 1),
                 "pass_med": float(np.median(passes)) if passes else None}
    return o


def perm_p(diff, n=10000, seed=7):
    diff = np.asarray(diff, float)
    diff = diff[np.abs(diff) > 0.5]
    if not len(diff):
        return 1.0
    rng = np.random.default_rng(seed)
    sg = rng.choice([-1.0, 1.0], size=(n, len(diff)))
    return round(float(((sg * diff).mean(axis=1) >= diff.mean()).sum() + 1) / (n + 1), 4)


def daily(T, days):
    b = collections.defaultdict(float)
    for t in T:
        b[t["day"]] += t["pnl"]
    return np.array([b.get(x, 0.0) for x in days])


def better(s, s0, sp, key="net"):
    return s[sp][key] > s0[sp][key]


# ------------------------------------------------------------------ main
def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    for nm, sec in (("5m", 300), ("15m", 900), ("1h", 3600)):
        TF[nm] = load_tf(nm, sec)
    say("features loaded")
    res = {"meta": {"run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "design": "DESIGN.md",
                    "data_end": RG.DAYS[-1]}, "lit": {}, "atlas": {}}
    ledger = []

    # ================= LIT
    T0 = RG.T0
    U0 = LR.units(None)
    bad = sum(1 for t, u in zip(T0, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    assert bad == 0, bad
    L0, _ = RG.stats_full(U0)
    sessL = [str(x) for x in F.SESS]
    base = {sp: span_stats(L0, sessL, *ab) for sp, ab in LIT_SPANS.items()}
    res["lit"]["base"] = base
    res["meta"]["lit_identity_mismatches"] = bad
    say("LIT base " + json.dumps({sp: (v["n"], v["pf"], v["net"]) for sp, v in base.items()}))
    lb = {int(x["entry_t"]): x for x in L0}
    for t in T0:
        x = lb[int(t["entry_t"])]
        fn = rule_fn("F01")
        fn(t)
        f, r = _FC[(int(t["entry_t"]), int(t["dir"]))]
        ledger.append({"strat": "LIT", "member": "LIT", "day": t["day"], "entry_t": int(t["entry_t"]), "side": int(t["dir"]),
                       "R": round(x["pts"] / x["risk"], 3), "usd": round(x["pnl"], 2), **(f or {}), **{k: int(v) for k, v in r.items()}})
    chkL = [d for d in sessL if d >= "2026-07-01" or d <= "2025-12-31"]
    ps = {}
    for rid in RULE_IDS:
        fn = rule_fn(rid)
        TA, skip, log = RG.mode_a(lambda t: {"reject": fn(t)})
        UA = RG.units_of(TA)
        LA, _ = RG.stats_full(UA)
        s = {sp: span_stats(LA, sessL, *ab) for sp, ab in LIT_SPANS.items()}
        UB = [u for t, u in zip(T0, U0) if not fn(t)]
        LB, _ = RG.stats_full(UB)
        sB = {sp: span_stats(LB, sessL, *ab) for sp, ab in LIT_SPANS.items()}
        gone = [lb[int(t["entry_t"])] for t in T0 if fn(t)]
        rem = {sp: {"n": len(g), "win": sum(1 for z in g if z["pnl"] > 0), "usd": round(sum(z["pnl"] for z in g))}
               for sp, (a, b) in LIT_SPANS.items() for g in [[z for z in gone if a <= z["day"] <= b]]}
        g = {"pick_H1": better(s, base, "H1") and (s["H1"]["pf"] or 0) >= (base["H1"]["pf"] or 0),
             "chk_JulOct": better(s, base, "Jul-Oct"), "chk_Oct17Dec3": s["Oct17-Dec3"]["net"] >= base["Oct17-Dec3"]["net"],
             "chk_2021_25": s["2021-25"]["net"] >= base["2021-25"]["net"] - 1000,
             "tpw_2_4": all(2.0 <= s[sp]["tpw"] <= 4.0 for sp in ("H1", "Jul-Oct")),
             "eval50_H1": s["H1"]["e50"]["p10"] >= base["H1"]["e50"]["p10"] - 2.0}
        p = perm_p(daily(LA, chkL) - daily(L0, chkL))
        ps[f"LIT {rid}"] = p
        res["lit"][rid] = {"A": s, "B_info": sB, "removed_base_trades": rem, "gates": g, "perm_p": p, "skip_keys": len(skip)}
        say(f"LIT {rid}: " + " | ".join(f"{sp} {s[sp]['n']} PF {s[sp]['pf']} ${s[sp]['net']:,} (b ${base[sp]['net']:,})" for sp in LIT_SPANS)
            + f" p {p} removed {rem} gates {sum(g.values())}/6")

    # ================= ATLAS
    TV, sess, badA = R2.atlas_trades(say)
    res["meta"]["atlas_identity_mismatches"] = badA
    rows = R4.base_rows(TV)
    bykey = {}
    for k in R4.MEMBERS:
        for t in TV[k]:
            bykey[(k, int(t["entry_t"]))] = t
    COST = {"backtest": (AR.ENTRY_X / TICK, AR.EXIT_X / TICK), "measured": (4.9, 1.0)}
    priced = {c: R4.priced(rows, *v) for c, v in COST.items()}
    for c in priced:
        for z, r in zip(priced[c], [r for r in rows if r["q"] > 0]):
            z["entry_t"] = r["entry_t"]
            z["dir"] = int(bykey[(r["m"], r["entry_t"])]["dir"])
    chkA = [x for x in sess if x >= "2026-07-01" or "2021-11-01" <= x <= "2025-12-31"]

    def astats(T):
        o = {sp: span_stats(T, sess, *ab) for sp, ab in AT_SPANS.items()}
        o["members"] = {m: {sp: {k: v for k, v in span_stats([t for t in T if t["m"] == m], sess, *ab).items() if k in ("n", "pf", "net")}
                            for sp, ab in AT_SPANS.items()} for m in R4.MEMBERS}
        return o
    baseA = {c: astats(T) for c, T in priced.items()}
    res["atlas"]["base"] = baseA
    res["atlas"]["cost_ticks"] = COST
    say("ATLAS base " + json.dumps({c: {sp: (baseA[c][sp]["n"], baseA[c][sp]["pf"], baseA[c][sp]["net"]) for sp in AT_SPANS} for c in COST}))
    for z in priced["backtest"]:
        t = bykey[(z["m"], z["entry_t"])]
        fn = rule_fn("F01")
        fn(t)
        f, r = _FC[(int(t["entry_t"]), int(t["dir"]))]
        ledger.append({"strat": "ATLAS", "member": z["m"], "day": z["day"], "entry_t": int(t["entry_t"]), "side": int(t["dir"]),
                       "R": round(t["run_pts"] / t["risk"], 3), "usd": round(z["pnl"], 2), **(f or {}), **{k: int(v) for k, v in r.items()}})
    for rid in RULE_IDS:
        fn = rule_fn(rid)
        out = {}
        for c, T in priced.items():
            keep = [z for z in T if not fn(z)]
            gone = [z for z in T if fn(z)]
            s = astats(keep)
            out[c] = {"stats": s, "removed": {sp: {"n": len(g), "win": sum(1 for z in g if z["pnl"] > 0), "usd": round(sum(z["pnl"] for z in g))}
                                              for sp, (a, b) in AT_SPANS.items() for g in [[z for z in gone if a <= z["day"] <= b]]},
                      "perm_p": perm_p(daily(keep, chkA) - daily(T, chkA))}
        s, b0 = out["backtest"]["stats"], baseA["backtest"]
        sm, bm = out["measured"]["stats"], baseA["measured"]
        g = {"pick_H1": better(s, b0, "H1") and (s["H1"]["pf"] or 0) >= (b0["H1"]["pf"] or 0),
             "chk_H2": better(s, b0, "H2"), "chk_2021_25": better(s, b0, "2021-25"),
             "measured_same": better(sm, bm, "H1") and better(sm, bm, "H2") and better(sm, bm, "2021-25"),
             "tpw_2": all(s[sp]["tpw"] >= 2.0 for sp in ("H1", "H2")),
             "eval50_H1": s["H1"]["e50"]["p10"] >= b0["H1"]["e50"]["p10"] - 2.0}
        ps[f"ATLAS {rid}"] = out["backtest"]["perm_p"]
        out["gates"] = g
        res["atlas"][rid] = out
        say(f"ATLAS {rid}: " + " | ".join(f"{sp} {s[sp]['n']} PF {s[sp]['pf']} ${s[sp]['net']:,} (b ${b0[sp]['net']:,})" for sp in AT_SPANS)
            + f" meas " + " ".join(f"${sm[sp]['net']:,}" for sp in AT_SPANS) + f" p {out['backtest']['perm_p']} gates {sum(g.values())}/6")

    hp = RG.holm(ps)
    res["perm_p"], res["holm"] = ps, hp
    for k in ps:
        strat, rid = k.split()
        node = res["lit" if strat == "LIT" else "atlas"][rid]
        node["holm_p"] = hp[k]
        node["PASS"] = bool(all(node["gates"].values()) and hp[k] < 0.05)
    res["passes"] = [k for k in ps if res["lit" if k.startswith("LIT") else "atlas"][k.split()[1]]["PASS"]]
    say(f"holm {hp}\nPASSES {res['passes']}")
    res["meta"]["secs"] = round(time.time() - t0)
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    pd.DataFrame(ledger).to_csv(os.path.join(HERE, "ledger_features.csv"), index=False)
    say("-> results.json, ledger_features.csv")


if __name__ == "__main__":
    main()
