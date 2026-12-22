"""s-atlasx (Strategy Foundry wave 2): live ATLAS members (EMA ema_lon_vix, MACD macd_sweep) with ONLY the entry window moved
(Asia 18:00-02:00, NY AM 09:30-12:00). PREREG.md (committed first) has the rules. Research only, paper.

    python -X utf8 research/foundry/s-atlasx/run.py            # all cells -> results.json, results.md, trades_*.csv
    python -X utf8 research/foundry/s-atlasx/run.py --quick    # no placebo / eval (fast check)

Generators = tools/second_ema.py / tools/second_md.py (the research twins of engine/second.py), used READ ONLY in a child
process; only their window dicts are extended at runtime, and for MACD the one logged fix: "flat 15:55" is 15:55 of the
CME session (an 18:00+ entry is not flat on its own bar). Nothing else is changed.
"""
from __future__ import annotations

import argparse
import inspect
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools.quant import harness as H  # noqa: E402

SPAN = ("2021-10-01", H.END)
PV, COMM, RISK_USD = 2.0, 1.90, 250.0
N_VARIANTS = 9
# windows in ET minute-of-day; a list = union (wrapped Asia window)
CELLS = [
    ("X1", "EMA", "EMA ema_lon_vix in Asia 18:00-02:00", [(1080, 1440), (0, 120)],
     [("19:00-02:00", [(1140, 1440), (0, 120)]), ("18:00-01:00", [(1080, 1440), (0, 60)])]),
    ("X2", "MD", "MACD macd_sweep in Asia 18:00-02:00", [(1080, 1440), (0, 120)],
     [("19:00-02:00", [(1140, 1440), (0, 120)]), ("18:00-01:00", [(1080, 1440), (0, 60)])]),
    ("X3", "EMA", "EMA ema_lon_vix in NY AM 09:30-12:00", [(570, 720)],
     [("09:30-11:00", [(570, 660)]), ("09:30-13:00", [(570, 780)])]),
]


# ============================================================================================ child (generators)
def child_ema(wins, path):
    from tools import second_ema as SE
    cfg = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]["ema_lon_vix"]
    E, X = dict(cfg["entry"]), dict(cfg["exit"])
    best = {}
    for k, w in enumerate(wins):
        SE.WINS[f"x{k}"] = tuple(w)
        E["win"] = f"x{k}"
        for u in SE.trades_of(E, X, span=SPAN):
            if u["day"] not in best or u["entry_t"] < best[u["day"]]["entry_t"]:
                best[u["day"]] = u
    rows = []
    for u in sorted(best.values(), key=lambda u: u["entry_t"]):
        e, s, x, dr = abs(u["entry"]), abs(u["stop"]), abs(u["exit"]), int(u["dir"])
        rows.append({"day": u["day"], "entry_t": u["entry_t"], "exit_t": u["exit_t"], "dir": dr, "entry": e, "stop": s,
                     "target": None if u["target"] is None else abs(u["target"]), "exit": x, "exit_kind": u["exit_kind"],
                     "risk_pts": float(u["risk_pts"]), "pts": (x - e) * dr, "worst": float(u["worst_pts"])})
    json.dump(rows, open(path, "w"))


def child_md(wins, path):
    from engine import lit
    from engine.data import load
    from tools import second_md as SM
    src = inspect.getsource(SM.sim_one)
    old = "if Xd[k] != dday or Xm[k] >= 955:"
    assert src.count(old) == 1, "second_md.sim_one changed: re-check the flat fix"
    src = src.replace(old, "if Xd[k] != dday or (955 <= Xm[k] < 1080):")   # flat 15:55 of the session (the ONE fix)
    ns = SM.__dict__
    exec(compile(src, "s_atlasx_sim_one", "exec"), ns)
    cfg = json.load(open(os.path.join(ROOT, "second_model.json"), encoding="utf-8"))["strategies"]["macd_sweep"]
    gen, sim, flt = dict(cfg["gen"]), dict(cfg["sim"]), dict(cfg["flt"])
    SM.KZ["xw"] = tuple(tuple(w) for w in wins)
    M = lit.Market(bars=load("NQ", "5m"))
    Xc = SM.Ctx(M, "none")
    C = SM.md_cands(Xc, **gen)
    outs = [SM.sim_x(Xc, z, sim) for z in C]
    TM = SM.greedy(Xc, C, outs, "xw", flt["maxpd"], SM.md_filter(flt))
    rows = []
    for z, r in TM:
        t = SM.tr_rec(Xc, z, r, 1, "MD")
        if not (SPAN[0] <= str(t["day"]) <= SPAN[1]):
            continue
        e, s, x, dr = float(t["entry"]), float(t["stop"]), float(t["exit"]), int(t["dir"])
        rows.append({"day": str(t["day"]), "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "dir": dr, "entry": e,
                     "stop": s, "target": None if t.get("target") is None else float(t["target"]), "exit": x,
                     "exit_kind": str(t["exit_kind"]), "risk_pts": abs(e - s), "pts": (x - e) * dr,
                     "worst": float(min(0.0, t["_worst"]))})
    json.dump(rows, open(path, "w"))


def gen(member, wins, tag):
    cache = os.path.join(HERE, "cache")
    os.makedirs(cache, exist_ok=True)
    p = os.path.join(cache, f"{tag}.json")
    fn = "child_ema" if member == "EMA" else "child_md"
    code = (f"import sys; sys.path.insert(0, {HERE!r}); sys.path.insert(0, {ROOT!r}); import run as R; "
            f"R.{fn}({wins!r}, {p!r})")
    subprocess.run([sys.executable, "-X", "utf8", "-c", code], check=True, cwd=ROOT)
    return json.load(open(p))


# ============================================================================================ scoring
def frame(rows):
    tr = pd.DataFrame(rows)
    if tr.empty:
        return tr
    tr["qty"] = np.maximum(1, np.floor(RISK_USD / (tr["risk_pts"] * PV))).astype(int)
    tr["usd_micro"] = tr["pts"] * PV - COMM
    tr["usd"] = tr["qty"] * tr["usd_micro"]
    tr["side"] = tr["dir"]
    tr["day"] = pd.to_datetime(tr["day"])
    return tr.sort_values("entry_t").reset_index(drop=True)


def periods(tr):
    out = []
    if tr.empty:
        return [{"name": n, "trades": 0, "per_week": 0.0, "pf": None, "net": 0.0, "usd_month": 0.0, "max_dd": 0.0,
                 "win_pct": None} for n, _, _ in H.PERIODS]
    st = H.stats(tr, "usd", sym="NQ")
    for name, _, _ in H.PERIODS:
        r = st.loc[name]
        out.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]),
                    "pf": None if pd.isna(r["PF"]) else float(r["PF"]), "net": float(r["net$"]),
                    "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]),
                    "win_pct": None if pd.isna(r["win%"]) else float(r["win%"])})
    return out


def pf_of(x):
    g, l_ = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l_), 2) if l_ > 0 else None


def eval_odds(tr, target, mll, horizon=40, start="2021-10-18", end=H.END):
    """copy of research/foundry/orb/orb_run.eval_odds: MFFU EOD trailing floor (capped at +100), open loss = full stop."""
    days = pd.Index(sorted(set(H.load_bars("NQ", "5m")["day"])))
    days = days[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))]
    by = {d: g for d, g in tr.groupby("day")} if len(tr) else {}
    res = []
    for k0 in range(len(days)):
        if k0 + horizon > len(days):
            break
        eq, peak, outcome = 0.0, 0.0, None
        for k in range(k0, k0 + horizon):
            g = by.get(days[k])
            floor = min(peak - mll, 100.0)
            if g is not None:
                for _, t in g.iterrows():
                    if eq - t["qty"] * (t["risk_pts"] * PV + COMM) <= floor:
                        outcome = ("fail", k - k0 + 1); break
                    eq += t["usd"]
                    if eq <= floor:
                        outcome = ("fail", k - k0 + 1); break
                    if eq >= target:
                        outcome = ("pass", k - k0 + 1); break
            if outcome:
                break
            peak = max(peak, eq)
        res.append(outcome)
    n = len(res)
    ps = [x[1] for x in res if x and x[0] == "pass"]
    return {"p": round(100 * len(ps) / n, 1) if n else None, "days": float(np.median(ps)) if ps else None, "starts": n}


def month_share(tr):
    if len(tr) == 0 or tr["usd"].sum() <= 0:
        return 1.0
    mo = tr.groupby(tr["day"].dt.to_period("M"))["usd"].sum()
    return round(min(1.0, float(mo.max() / tr["usd"].sum())), 3)


def placebos(tr, n=200):
    sig = pd.DataFrame({"time": tr["entry_t"], "side": tr["dir"], "stop": tr["stop"], "target": tr["target"],
                        "exit_time": tr["exit_t"]})
    kw = {"eod_mod": H.flat_mod("NQ")}
    a = H.placebo(sig, "NQ", n, "direction", sim_kw=kw)
    b = H.placebo(sig, "NQ", n, "time", sim_kw=kw)
    return a, b


def tiers(r):
    per = r["periods"]
    why = []
    for p in per:
        if p["trades"] == 0 or not (p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF):
            why.append(f"{p['name']} n{p['trades']} PF {p['pf']} ${p['net']:.0f}")
    ps, pt = r.get("placebo_p_side"), r.get("placebo_p_time")
    if ps is None or ps >= 0.05 or pt >= 0.05:
        why.append(f"placebo p side {ps} / time {pt}")
    if (r.get("dsr") or 0) < 0.95:
        why.append(f"DSR {r.get('dsr')}")
    why.append("ES: ATLAS-on-ES already rejected 3x (no ES data before 2025-04-14)")
    nb_ok = all(nb["net_2021_25"] > 0 for nb in r["neighbours"])
    if not nb_ok:
        why.append("neighbour 2021-25 net <= 0: " + ", ".join(f"{nb['param']} ${nb['net_2021_25']:.0f}" for nb in r["neighbours"]))
    if r["month_share_max"] > 0.40:
        why.append(f"best month {r['month_share_max']:.0%} of profit")
    watch = (all(p["trades"] > 0 and p["net"] > 0 for p in per) and (r["pf_2021_25"] or 0) >= 1.10
             and (r["pf_2026"] or 0) >= 1.10 and ps is not None and min(ps, pt) < 0.10 and nb_ok)
    # STRONG needs the ES line, which cannot pass (prior rejection): at most WATCH
    return ("WATCH" if watch else "FAIL"), "; ".join(why)


def run(quick=False, n_placebo=200):
    results, cur = [], H.current_daily() if not quick else None
    for cid, member, name, wins, nbs in CELLS:
        rows = gen(member, wins, cid)
        tr = frame(rows)
        tr.to_csv(os.path.join(HERE, f"trades_{cid}.csv"), index=False)
        per = periods(tr)
        u21 = tr[tr["day"] <= "2025-12-31"]["usd"] if len(tr) else pd.Series(dtype=float)
        u26 = tr[tr["day"] >= "2026-01-01"]["usd"] if len(tr) else pd.Series(dtype=float)
        nbr = []
        for k, (lab, w) in enumerate(nbs):
            tn = frame(gen(member, w, f"{cid}_n{k}"))
            pn = periods(tn)
            nbr.append({"param": f"window {lab}", "net_2021_25": pn[0]["net"], "periods": pn})
        rec = {"id": cid, "name": name, "source": "live ATLAS member (second_model.json, engine/second.py), window moved only",
               "family": "s-atlasx", "data": "NQ1! TradingView 5m 2021-10..2026-12-17, VIX daily",
               "params": {"member": member, "window_et": wins, "rules": "second_model.json unchanged", "size": "$250 risk"},
               "neighbours": nbr, "variants": N_VARIANTS, "periods": per,
               "pf_2021_25": pf_of(u21), "pf_2026": pf_of(u26),
               "es": {"net_2021_25": None, "note": "not run: ATLAS on ES rejected 11-13, 11-30, 12-21; ES 5m starts 2025-04-14"},
               "month_share_max": month_share(tr) if len(tr) else 1.0, "trades_total": int(len(tr)),
               "holds": ("evening entry, flat by 15:55 ET the next morning (same CME session, no 17:00 break, no weekend)"
                         if wins[0][0] >= 1080 else "intraday, flat 15:55 ET")}
        if len(tr) and not quick:
            a, b = placebos(tr, n_placebo)
            rec["placebo_p_side"], rec["placebo_p_time"] = a["p"], b["p"]
            dly = H.daily(tr, sym="NQ")
            ds = H.deflated_sharpe(dly, N_VARIANTS)
            rec["dsr"] = ds.get("dsr")
            e50, e25 = eval_odds(tr, 3000, 2000), eval_odds(tr, 1500, 1000)
            e50b, e25b = eval_odds(tr, 3000, 2000, start="2026-01-01"), eval_odds(tr, 1500, 1000, start="2026-01-01")
            rec["eval"] = {"p50k": e50["p"], "days50k": e50["days"], "p25k": e25["p"], "days25k": e25["days"],
                           "p50k_2026": e50b["p"], "p25k_2026": e25b["p"], "horizon_sessions": 40,
                           "cost_50k": 91.80, "cost_25k": [63.0, 43.0], "cost_rapid25k": 97.20}
            rec["corr_live"] = H.corr_with_current(dly)
        rec["verdict"], rec["why"] = tiers(rec)
        results.append(rec)
        print(cid, rec["verdict"], " | ".join(f"{p['name'][:9]} n{p['trades']} PF{p['pf']} ${p['net']:.0f}" for p in per),
              "| nb", [round(nb["net_2021_25"]) for nb in nbr], flush=True)
    json.dump(results, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    run(quick=a.quick)
