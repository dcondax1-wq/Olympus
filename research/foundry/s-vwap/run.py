"""Foundry wave 2 lane s-vwap runner (paper research). Rules: PREREG.md (commit 74335410).

    python -X utf8 research/foundry/s-vwap/run.py            # 5m (verdict) + the 2026 1m-VWAP second check
    options: --only V1,A2  --placebo 200  --jobs 3
When the 2021-25 1-minute history lands (data/nt_hist, H.span_1m('NQ') != '2026-only'), the same command also runs the
1m check over 2021-25 (the 1m section covers whatever H.load_bars('NQ','1m') covers).
Writes results.json + run.log next to this file.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import strats as S  # noqa: E402

H = S.H
SIM = {"eod_mod": 955, "one_at_a_time": True}
# key: (target, trailing dd, micro cap, consistency share or None, min days, price)
EVAL = {"50k": (3000.0, 2000.0, 40, None, 1, 91.80), "25k": (1500.0, 1000.0, 20, None, 1, 63.0),
        "rapid25k": (1500.0, 1000.0, 20, 0.30, 4, 97.20)}
Y26 = ("2026-01-01", "2026-12-17")


def _f(v):
    return None if (v is None or (isinstance(v, float) and (np.isnan(v) or np.isinf(v)))) else round(float(v), 3)


def per_period(tr, sym):
    st = H.stats(tr, sym=sym)
    out = []
    for name, _, _ in H.PERIODS:
        if st.empty or name not in st.index:
            out.append({"name": name, "trades": 0, "per_week": 0, "pf": None, "net": 0, "usd_month": 0, "max_dd": 0, "win_pct": None})
            continue
        r = st.loc[name]
        out.append({"name": name, "trades": int(r["trades"]), "per_week": _f(r["tr_wk"]), "pf": _f(r["PF"]), "net": _f(r["net$"]),
                    "usd_month": _f(r["$/mo"]), "max_dd": _f(r["maxDD$"]), "win_pct": _f(r["win%"])})
    return out, st


def span_stats(tr, a, b):
    if not len(tr):
        return {"trades": 0, "pf": None, "net": 0.0}
    d = pd.to_datetime(tr["day"])
    x = tr[(d >= a) & (d <= b)]["usd"]
    gw, gl = x[x > 0].sum(), -x[x < 0].sum()
    return {"trades": int(len(x)), "pf": _f(gw / gl) if gl > 0 else None, "net": round(float(x.sum()), 1)}


def eval_odds(tr, sym, n=2000, horizon=120, seed=11):
    res = {}
    rng = np.random.default_rng(seed)
    for key, (target, dd, cap, cons, mind, price) in EVAL.items():
        t = tr.copy()
        if len(t):
            q = np.minimum(t["qty"].to_numpy(float), cap)
            t["usd"] = t["usd"] / t["qty"] * q
        d = H.daily(t, sym=sym).to_numpy()
        if len(d) == 0:
            res[key] = (0.0, None, price); continue
        passes, days = 0, []
        for _ in range(n):
            x = d[rng.integers(0, len(d), horizon)]
            bal, peak, best, active = 0.0, 0.0, 0.0, 0
            for k, v in enumerate(x):
                bal += v
                if v != 0:
                    active += 1
                best = max(best, v)
                peak = max(peak, bal)
                floor = min(peak - dd, 100.0)
                if bal <= floor:
                    break
                if bal >= target and active >= mind and (cons is None or best <= cons * bal):
                    passes += 1; days.append(k + 1); break
        res[key] = (round(passes / n, 3), float(np.median(days)) if days else None, price)
    return {"p50k": res["50k"][0], "days50k": res["50k"][1], "p25k": res["25k"][0], "days25k": res["25k"][1],
            "p_rapid25k": res["rapid25k"][0], "days_rapid25k": res["rapid25k"][1],
            "cost_per_pass": {k: (round(v[2] / v[0], 1) if v[0] else None) for k, v in res.items()}}


def month_share(tr):
    if not len(tr):
        return None
    tot = tr["usd"].sum()
    if tot <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tot), 3)


def check_1m(spec):
    """Second check: VWAP / AVWAP from 1m bars, 5m signal bars resampled from the same 1m, fills on 1m."""
    sid, _, _, fn, main, _, _ = spec
    try:
        ctx = S.context("NQ", "1m")
        sig = fn(ctx, **main)
        tr = H.simulate_1m(sig, "NQ", **SIM)
        p, _ = per_period(tr, "NQ")
        return {"span": H.span_1m("NQ").get("span"), "periods": p, "y2026": span_stats(tr, *Y26)}
    except Exception as e:                                       # never let the side check kill the verdict run
        return {"error": repr(e)}


def run_one(spec):
    sid, name, src, fn, main, neigh, retest = spec
    t0 = time.time()
    log = [f"== {sid} {name}"]
    cn, ce = S.context("NQ", "5m"), S.context("ES", "5m")
    sig = {"main": fn(cn, **main), "down": fn(cn, **neigh[0]), "up": fn(cn, **neigh[1]), "es": fn(ce, **main)}
    tr = {k: H.simulate(v, "ES" if k == "es" else "NQ", **SIM) for k, v in sig.items()}
    periods, st = per_period(tr["main"], "NQ")
    es_p, _ = per_period(tr["es"], "ES")
    nb = {}
    for k, prm in (("down", neigh[0]), ("up", neigh[1])):
        p, _ = per_period(tr[k], "NQ")
        nb[k] = {"params": prm, "periods": p}
    pd_ = H.placebo(sig["main"], "NQ", ARGS.placebo, "direction", sim_kw=SIM) if len(sig["main"]) else {"p": 1.0}
    pt_ = H.placebo(sig["main"], "NQ", ARGS.placebo, "time", sim_kw=SIM) if len(sig["main"]) else {"p": 1.0}
    dly = H.daily(tr["main"], sym="NQ")
    ds = H.deflated_sharpe(dly, S.N_VARIANTS)
    corr = H.corr_with_current(dly)
    ms = month_share(tr["main"])
    ev = eval_odds(tr["main"], "NQ")
    y26 = span_stats(tr["main"], *Y26)
    allp = st.loc["ALL"] if (not st.empty and "ALL" in st.index) else None
    wk = float(allp["tr_wk"]) if allp is not None else 0.0
    m1 = check_1m(spec)
    # ---- tiers (main set only)
    p0 = periods[0]
    all_pos = all(p["net"] and p["net"] > 0 for p in periods)
    nb_pos = all((nb[k]["periods"][0]["net"] or 0) > 0 for k in nb)
    why = []
    for p in periods:
        if not (p["net"] and p["net"] > 0 and p["pf"] is not None and p["pf"] >= H.SURVIVE_PF):
            why.append(f"{p['name']} PF {p['pf']} net {p['net']}")
    if pd_["p"] >= 0.05: why.append(f"placebo side p {pd_['p']}")
    if pt_["p"] >= 0.05: why.append(f"placebo time p {pt_['p']}")
    if not ((ds.get("dsr") or 0) >= 0.95): why.append(f"DSR {ds.get('dsr')}")
    if not ((es_p[0]["net"] or 0) > 0): why.append(f"ES 2025 net {es_p[0]['net']}")
    for k in nb:
        n0 = nb[k]["periods"][0]["net"]
        if not ((n0 or 0) > 0): why.append(f"neighbour {nb[k]['params']} 2021-25 net {n0}")
    if ms is None or ms > 0.40: why.append(f"top month share {ms}")
    watch = (all_pos and (p0["pf"] or 0) >= 1.10 and (y26["pf"] or 0) >= 1.10
             and min(pd_["p"], pt_["p"]) < 0.10 and nb_pos)
    verdict = "STRONG" if not why else ("WATCH" if watch else "FAIL")
    res = {"id": sid, "name": name, "source": src, "family": "s-vwap", "data": "NQ+ES 5m (verdict); NQ 1m 2026 VWAP check",
           "params": main, "neighbours": nb, "variants": 3, "retest_on_new_data": retest,
           "periods": periods, "y2026": y26,
           "all": {"trades": int(allp["trades"]) if allp is not None else 0, "per_week": round(wk, 2),
                   "pf": _f(allp["PF"]) if allp is not None else None, "net": _f(allp["net$"]) if allp is not None else 0},
           "es": {"window": "2025-04-14..2025-12-31", "periods": es_p}, "placebo_p_side": pd_["p"], "placebo_p_time": pt_["p"],
           "dsr": ds.get("dsr"), "dsr_detail": ds, "month_share_max": ms, "eval": ev, "corr_live": corr,
           "prop_note": "fits every MFFU account (intraday, flat 15:55 ET)", "check_1m": m1,
           "verdict": verdict, "why": "; ".join(why) if why else "passes every gauntlet line", "secs": round(time.time() - t0)}
    log.append(H.report(tr["main"], title=f"{sid} NQ main {main}", sym="NQ"))
    log.append(H.report(tr["es"], title=f"{sid} ES main", sym="ES"))
    log.append(f"neighbours {json.dumps({k: [(p['name'], p['pf'], p['net']) for p in v['periods']] for k, v in nb.items()})}")
    log.append(f"2026 combined {y26}\n1m check {json.dumps(m1)}\nplacebo side {pd_}\nplacebo time {pt_}\nDSR {ds}\ncorr {corr}\n"
               f"month share {ms}\neval {ev}\nVERDICT {verdict}: {res['why']}")
    return res, "\n".join(log)


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--placebo", type=int, default=200)
    ap.add_argument("--jobs", type=int, default=3)
    ARGS = ap.parse_args()
    specs = [s for s in S.STRATS if not ARGS.only or s[0] in ARGS.only.split(",")]
    with Pool(ARGS.jobs, initializer=_init, initargs=(ARGS,)) as pool:
        out = pool.map(run_one, specs, chunksize=1)
    res = [r for r, _ in out]
    path = os.path.join(HERE, "results.json")
    if ARGS.only and os.path.exists(path):
        old = {r["id"]: r for r in json.load(open(path))}
        old.update({r["id"]: r for r in res})
        res = [old[s[0]] for s in S.STRATS if s[0] in old]
    json.dump(res, open(path, "w"), indent=1, default=float)
    with open(os.path.join(HERE, "run.log"), "w") as f:
        f.write("\n\n".join(l for _, l in out))
    for r in res:
        p = r["periods"]
        print(f"{r['id']:3} {r['name'][:40]:40} wk {r['all']['per_week']:.2f} " +
              " | ".join(f"{x['pf'] if x['pf'] is not None else '-'}/{x['net']:+.0f}" for x in p) +
              f" | ES {r['es']['periods'][0]['net']:+.0f} | p {r['placebo_p_side']}/{r['placebo_p_time']} dsr {r['dsr']} -> {r['verdict']}")


def _init(a):
    global ARGS
    ARGS = a


ARGS = None
if __name__ == "__main__":
    main()
