"""s-ibext: IB extension in the gap's direction, no high-impact news days. Exactly as PREREG.md (commit 043650cd).
Paper research only. Setup copied from night-1223-d-playbook research/discretion/d-playbook/run.py (IB_EXT), nothing re-fit.

    python -X utf8 research/foundry/s-ibext/run.py            # full gauntlet + MFFU sim (~10 min on 4 CPUs)
    python -X utf8 research/foundry/s-ibext/run.py --paths 500 --placebo 50   # quick look
Writes results.json, trades_main.csv, RESULT numbers printed (RESULT.md is written by hand from them).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
sys.path.insert(0, HERE)
import harness as H  # noqa: E402
import mffu_sim as M  # noqa: E402

TICK, COMM = 0.25, 1.90
PREREG_COMMIT = "043650cd"
N_VARIANTS = 315          # d-playbook 300 cells + 5 signal sets x 3 sizings here
MAIN = {"gap": 0.10, "tgt": 2.0}
NEIGH = {"gap0.05": {"gap": 0.05, "tgt": 2.0}, "gap0.15": {"gap": 0.15, "tgt": 2.0},
         "tgt1.5": {"gap": 0.10, "tgt": 1.5}, "tgt2.5": {"gap": 0.10, "tgt": 2.5}}
EXTRA = ("post-fresh Dec18-22", "2026-12-18", "2026-12-22")
SEED, BLOCK, EVAL_DAYS, FUND_DAYS = 7, 5, 60, 126


# ------------------------------------------------------------------------------------------- data (d-playbook build(), trimmed)
def build(sym):
    b = H.load_bars(sym, "5m").copy()
    r = b[b.rth]
    on = b[(~b.rth) & ((b["mod"] >= 18 * 60) | (b["mod"] < 570))]
    d = r.groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
    d = d.join(on.groupby("day").agg(onh=("high", "max"), onl=("low", "min")))
    d["rng"] = d.h - d.l
    d["pdh"], d["pdc"] = d.h.shift(1), d.c.shift(1)
    d["adr20"] = d.rng.rolling(20).mean().shift(1)
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    news_days = set(pd.to_datetime(ev.loc[ev.impact == "high", "date"]).dt.normalize())
    d["news"] = [x in news_days for x in d.index]
    return b, d


def signals(b, d, gap=0.10, tgt=2.0, skip_news=True, gap_gate=True):
    gap_thr = gap
    """IB_EXT (d-playbook) + gap-direction gate + news skip. One row per signal; qty filled later."""
    out = []
    rth = b[b.rth]
    for day, g in rth.groupby("day"):
        if day not in d.index:
            continue
        D = d.loc[day]
        if not np.isfinite(D.adr20) or not np.isfinite(D.pdh) or not np.isfinite(D.onh):
            continue
        if skip_news and D.news:
            continue
        t = g["t"].to_numpy(); o = g["open"].to_numpy(); h = g["high"].to_numpy(); l = g["low"].to_numpy()
        c = g["close"].to_numpy(); mod = g["mod"].to_numpy()
        n = len(g)
        if n < 20 or mod[0] != 570:
            continue
        ib = mod < 630
        if ib.sum() < 12:
            continue
        ibh, ibl = h[ib].max(), l[ib].min()
        ibm = (ibh + ibl) / 2
        gp = (o[0] - D.pdc) / D.adr20
        if gap_gate:
            if abs(gp) < gap_thr:
                continue
            want = 1 if gp > 0 else -1
        else:
            want = 0
        done = {1: False, -1: False}
        for i in range(12, n):
            if mod[i] > 900:
                break
            for side in (1, -1):
                if done[side] or (want and side != want):
                    continue
                if (side == 1 and c[i] > ibh) or (side == -1 and c[i] < ibl):
                    risk = abs(c[i] - ibm)
                    done[side] = True
                    if risk < TICK:
                        continue
                    out.append({"time": int(t[i]) + 300, "side": side, "stop": ibm, "target": c[i] + side * tgt * risk,
                                "risk_sig": risk, "sig_t": int(t[i]), "gap": gp})
    return pd.DataFrame(out)


def with_qty(sig, mode, pv):
    s = sig.copy()
    if mode == "250":
        s["qty"] = np.clip(np.floor(250.0 / (s["risk_sig"] * pv)), 1, 40)
    else:
        s["qty"] = float(mode)
    return s


def sim(sig, sym):
    cols = ["time", "side", "stop", "target", "qty"]
    tr = H.simulate(sig[cols], sym, eod_mod=955)
    return tr


def mae_pts(tr, sym):
    T, O, Hh, L, C, *_ = H.arrays(sym)
    out = []
    for e, x, s, ent in zip(tr.entry_t, tr.exit_t, tr.side, tr.entry):
        i = int(np.searchsorted(T, e)); j = int(np.searchsorted(T, x - 300))
        j = max(i, min(j, len(T) - 1))
        if s == 1:
            out.append(min(0.0, float(L[i:j + 1].min()) - ent))
        else:
            out.append(min(0.0, ent - float(Hh[i:j + 1].max())))
    return np.array(out)


# ------------------------------------------------------------------------------------------- stats
def period_rows(tr, sym, col="usd"):
    st = H.stats(tr, col, periods=H.PERIODS + [EXTRA], sym=sym)
    rows = []
    for name in [p[0] for p in H.PERIODS] + [EXTRA[0], "ALL"]:
        r = st.loc[name]
        rows.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]),
                     "pf": None if pd.isna(r["PF"]) else float(r["PF"]), "net": float(r["net$"]), "usd_month": float(r["$/mo"]),
                     "max_dd": float(r["maxDD$"]), "win_pct": None if pd.isna(r["win%"]) else float(r["win%"]),
                     "avg_r": None if pd.isna(r["avgR"]) else float(r["avgR"])})
    return rows, st


def combined(tr, a, z, col="usd"):
    d = pd.to_datetime(tr["day"].astype(str))
    x = tr.loc[((d >= a) & (d <= z)).to_numpy(), col].to_numpy(float)
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return {"trades": int(len(x)), "net": round(float(x.sum()), 0), "pf": round(float(g / l), 2) if l else None}


def month_share(tr, col="usd"):
    d = pd.to_datetime(tr["day"].astype(str))
    k = (d <= pd.Timestamp(H.END)).to_numpy()
    m = tr.loc[k, col].groupby(d[k].dt.to_period("M").values).sum()
    tot = m.sum()
    return round(float(m.max() / tot), 3) if tot > 0 else None, str(m.idxmax())


# ------------------------------------------------------------------------------------------- MFFU sim (s-prop bootstrap)
def boot_idx(n, length, rng):
    i = rng.integers(n)
    for _ in range(length):
        yield i
        i = rng.integers(n) if rng.random() < 1.0 / BLOCK else (i + 1) % n


def day_lists(tr, cal, sizing, risk, cap, start=None):
    by = {}
    for x in tr.sort_values("entry_t").itertuples():
        if sizing == "risk":
            q = max(1, min(cap, math.floor(risk / (x.risk_pts * 2.0))))
        else:
            q = int(sizing)
        by.setdefault(x.day.strftime("%Y-%m-%d"), []).append(((x.pts * 2.0 - COMM) * q, x.mae * 2.0 * q))
    last = max(by)
    return [by.get(d, []) for d in cal if d <= last and (start is None or d >= start)]


def sim_cell(args):
    key, tr, cal, start, sizing, paths = args
    res = {}
    for acc, (ev, fu, risk) in list(M.CHAINS.items()) + [("F25", (None, M.B25_FUND, 250.0))]:
        cap = (ev or fu).micros
        D = day_lists(tr, cal, sizing, risk, cap, start)
        rng = np.random.default_rng(SEED)
        outs = []
        for _ in range(paths):
            it = (D[i] for i in boot_idx(len(D), EVAL_DAYS + FUND_DAYS + 2, rng))
            outs.append(M.run_chain(it, ev, fu, EVAL_DAYS, FUND_DAYS))
        fp = [o["first_pay_day"] for o in outs if o["first_pay_day"] is not None]
        pdays = [o["pass_day"] for o in outs if o["passed"] and o["pass_day"]]
        own = np.array([o["owner_usd"] for o in outs])
        price = ev.price if ev else 0.0
        res[acc] = {"p_pass": round(float(np.mean([o["passed"] for o in outs])), 3),
                    "pass_days_med": float(np.median(pdays)) if pdays else None,
                    "p_first_payout": round(len(fp) / paths, 3),
                    "days_to_first_payout_med": float(np.median(fp)) if fp else None,
                    "p_blown_first": round(float(np.mean([o["blown_first"] for o in outs])), 3),
                    "owner_usd_month": round(float(own.mean()) / 6.0, 0),
                    "payouts_mean": round(float(np.mean([o["payouts"] for o in outs])), 2),
                    "ev_per_eval": round(float(own.mean()) - price, 0)}
    return key, res


# ------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=4000)
    ap.add_argument("--placebo", type=int, default=300)
    a = ap.parse_args()

    b, d = build("NQ")
    # reproduction check vs d-playbook cell IB_EXT gapdir=with (no news skip): 411 / 108 trades
    rep = sim(with_qty(signals(b, d, skip_news=False), "1", 2.0), "NQ")
    dd = pd.to_datetime(rep["day"].astype(str))
    repro = {"A_2021_25": int(((dd >= "2021-10-18") & (dd <= "2025-12-31")).sum()),
             "B_2026": int(((dd >= "2026-01-01") & (dd <= "2026-12-22")).sum()),
             "A_usd_1mnq": round(float(rep.loc[((dd >= "2021-10-18") & (dd <= "2025-12-31")).to_numpy(), "usd"].sum()), 0),
             "B_usd_1mnq": round(float(rep.loc[(dd >= "2026-01-01").to_numpy(), "usd"].sum()), 0),
             "playbook": "411 / 108, $+10,121 / $+6,830"}
    print("repro", repro)

    sig = signals(b, d, **MAIN)
    out = {"id": "s-ibext-main", "name": "IB extension in the gap's direction, no high-impact news days",
           "source": "d-playbook IB_EXT (Dalton / Steidlmayer IB range extension) + gapdir=with + news skip",
           "family": "auction / IB", "data": "NQ 5m 2021-10-18..2026-12-22, ES 5m 2025-04-14..", "params": MAIN,
           "prereg_commit": PREREG_COMMIT, "variants": N_VARIANTS, "repro_playbook": repro}
    trs = {}
    sizes = {}
    for mode in ("250", "1", "2"):
        tr = sim(with_qty(sig, mode, 2.0), "NQ")
        rows, st = period_rows(tr, "NQ")
        sizes[mode] = {"periods": rows, "2021-25": combined(tr, "2021-10-18", "2025-12-31"),
                       "2026": combined(tr, "2026-01-01", "2026-12-22"), "by_year": st.attrs["by_year"]}
        trs[mode] = tr
        print(f"\n== NQ main, sizing {mode}\n", st.to_string())
    out["periods"] = sizes["250"]["periods"]
    out["sizing"] = {"usd250_risk": sizes["250"], "fixed_1mnq": sizes["1"], "fixed_2mnq": sizes["2"]}
    tr = trs["250"]
    tr["mae"] = mae_pts(tr, "NQ")
    tr.drop(columns=["et"]).to_csv(os.path.join(HERE, "trades_main.csv"), index=False)
    out["avg_micros_250"] = round(float(tr["qty"].mean()), 2)
    out["median_stop_pts"] = round(float(tr["risk_pts"].median()), 1)

    # placebo (verdict sizing $250; 1 MNQ shown)
    s250, s1 = with_qty(sig, "250", 2.0), with_qty(sig, "1", 2.0)
    cols = ["time", "side", "stop", "target", "qty"]
    kw = {"eod_mod": 955}
    pls = {}
    for nm, s in (("250", s250), ("1", s1)):
        for mode in ("direction", "time"):
            pls[f"{nm}_{mode}"] = H.placebo(s[cols], "NQ", a.placebo, mode, sim_kw=kw)
            print("placebo", nm, mode, pls[f"{nm}_{mode}"])
    out["placebo"] = pls
    out["placebo_p_side"], out["placebo_p_time"] = pls["250_direction"]["p"], pls["250_time"]["p"]

    # DSR
    ds = {k: H.deflated_sharpe(H.daily(trs[k]), N_VARIANTS) for k in ("250", "1")}
    out["dsr_detail"] = ds
    out["dsr"] = ds["250"]["dsr"]
    print("DSR", ds)

    # month share
    out["month_share_max"], out["month_share_month"] = month_share(tr)

    # neighbours at $250
    nb = {}
    for k, p in NEIGH.items():
        t2 = sim(with_qty(signals(b, d, **p), "250", 2.0), "NQ")
        rows, _ = period_rows(t2, "NQ")
        nb[k] = {"params": p, "periods": rows, "2021-25": combined(t2, "2021-10-18", "2025-12-31"),
                 "2026": combined(t2, "2026-01-01", "2026-12-22")}
        print("neighbour", k, nb[k]["2021-25"], nb[k]["2026"])
    out["neighbours"] = nb

    # ES
    be, de = build("ES")
    se = signals(be, de, **MAIN)
    es = {}
    for mode in ("250", "1"):
        te = sim(with_qty(se, mode, 5.0), "ES")
        rows, st = period_rows(te, "ES")
        es[mode] = {"periods": rows, "2025_AprDec": combined(te, "2025-04-14", "2025-12-31"),
                    "2026": combined(te, "2026-01-01", "2026-12-22")}
        print(f"\n== ES main sizing {mode}\n", st.to_string())
    out["es"] = {"net": es["250"]["2025_AprDec"]["net"], "pf": es["250"]["2025_AprDec"]["pf"],
                 "trades": es["250"]["2025_AprDec"]["trades"], "note": "ES 5m starts 2025-04-14: '2021-25' = Apr-Dec 2025",
                 "usd250_risk": es["250"], "fixed_1mes": es["1"]}

    # correlation with live LIT / ATLAS days
    out["corr_live"] = H.corr_with_current(H.daily(tr))

    # MFFU sim
    cal = [x.strftime("%Y-%m-%d") for x in pd.to_datetime(H.day_table("NQ").index)]
    cal = [x for x in cal if x >= "2021-10-18"]
    jobs = []
    for pool, start in (("MAIN", None), ("RECENT", "2026-01-01")):
        for sz in ("risk", "1", "2"):
            jobs.append(((pool, sz), tr, cal, start, sz, a.paths))
    with ProcessPoolExecutor(4) as ex:
        sims = dict(ex.map(sim_cell, jobs))
    out["mffu"] = {f"{p}|{s}": v for (p, s), v in sims.items()}
    m = sims[("MAIN", "risk")]
    out["eval"] = {"p50k": m["B50"]["p_pass"], "days50k": m["B50"]["pass_days_med"],
                   "p25k": m["B25"]["p_pass"], "days25k": m["B25"]["pass_days_med"],
                   "pR25k": m["R25"]["p_pass"], "daysR25k": m["R25"]["pass_days_med"]}
    for k, v in sims.items():
        print("mffu", k, {acc: (v[acc]["p_pass"], v[acc]["pass_days_med"], v[acc]["p_first_payout"],
                                 v[acc]["days_to_first_payout_med"], v[acc]["p_blown_first"], v[acc]["owner_usd_month"],
                                 v[acc]["ev_per_eval"]) for acc in v})

    # verdict
    P = out["periods"][:4]
    all_pos = all(p["net"] > 0 for p in P)
    all_pf = all((p["pf"] or 0) >= 1.15 for p in P)
    nb_pos = all(v["2021-25"]["net"] > 0 for v in nb.values())
    strong = (all_pos and all_pf and out["placebo_p_side"] < 0.05 and out["placebo_p_time"] < 0.05 and out["dsr"] >= 0.95
              and out["es"]["net"] > 0 and nb_pos and (out["month_share_max"] or 1) <= 0.40)
    c21, c26 = sizes["250"]["2021-25"], sizes["250"]["2026"]
    watch = (all_pos and (c21["pf"] or 0) >= 1.10 and (c26["pf"] or 0) >= 1.10
             and min(out["placebo_p_side"], out["placebo_p_time"]) < 0.10 and nb_pos)
    out["verdict"] = "STRONG" if strong else ("WATCH" if watch else "FAIL")
    why = []
    for p in P:
        if p["net"] <= 0 or (p["pf"] or 0) < 1.15:
            why.append(f"{p['name']} PF {p['pf']} net ${p['net']:,.0f}")
    if out["placebo_p_side"] >= 0.05 or out["placebo_p_time"] >= 0.05:
        why.append(f"placebo p side {out['placebo_p_side']} / time {out['placebo_p_time']}")
    if out["dsr"] < 0.95:
        why.append(f"DSR {out['dsr']} (n={N_VARIANTS})")
    if out["es"]["net"] <= 0:
        why.append(f"ES Apr-Dec 2025 ${out['es']['net']:,.0f}")
    if not nb_pos:
        why.append("neighbour 2021-25 net <= 0: " + ", ".join(k for k, v in nb.items() if v["2021-25"]["net"] <= 0))
    if (out["month_share_max"] or 1) > 0.40:
        why.append(f"month share {out['month_share_max']}")
    out["why"] = "; ".join(why) if why else "passes every STRONG rule"
    out["prop_note"] = "fits every MFFU account (intraday, flat 15:55 ET)"
    json.dump([out], open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    print("\nVERDICT", out["verdict"], "|", out["why"])


if __name__ == "__main__":
    main()
