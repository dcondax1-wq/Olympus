"""Foundry lane REVERT runner (paper research). Rules: PREREG.md (commit b701e5b4).

    python -X utf8 research/foundry/revert/run.py                 # 5m fills (now)
    python -X utf8 research/foundry/revert/run.py --fills 1m      # signals from 5m, fills on 1m (data/nt_hist/<SYM>_1m.csv,
                                                                  #   else data/<SYM>_1m.csv) -> results_1m.json
    options: --only S1,S4  --placebo 200  --jobs 3
Writes results.json (or results_1m.json) and run_<fills>.log next to this file.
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
_ORIG_LOAD = H.load_bars
SIM = {"eod_mod": 955, "one_at_a_time": True}
FILLS = "5m"
EVAL = {"50k": (3000.0, 2000.0, 40), "25k": (1500.0, 1000.0, 20)}


# ----------------------------------------------------------------------------------------------- 1-minute fills
def _load_1m(sym):
    for p in (os.path.join(H.ROOT, "data", "nt_hist", f"{sym}_1m.csv"), os.path.join(H.DATA, f"{sym}_1m.csv")):
        if os.path.exists(p):
            return p
    return None


def use_1m_fills(sym):
    """Swap the harness's 5m arrays for 1m arrays (same price basis: each roll segment is shifted by the median 5m-vs-1m close
    difference). Signals must be built BEFORE this call. Returns the 1m coverage (first, last day) or None."""
    p = _load_1m(sym)
    if p is None:
        return None
    b5 = H.load_bars(sym, "5m")
    df = pd.read_csv(p)
    df = df.rename(columns={c: c.lower() for c in df.columns})
    t = df["time"].astype(np.int64).to_numpy()
    if t.max() > 1e11:
        t = t // 1000
    idx = pd.to_datetime(t, unit="s", utc=True).tz_convert(H.ET)
    m = df[["open", "high", "low", "close", "volume"]].set_index(idx)
    m["t"] = t
    m["mod"] = idx.hour * 60 + idx.minute
    m["day"] = (idx + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    r0, r1 = H.rth_of(sym)
    m["rth"] = (m["mod"] >= r0) & (m["mod"] < r1)
    m["session"] = np.where(m["rth"], "RTH", "ETH")
    m["seg"] = np.searchsorted(H._rolls(H.data_sym(sym)), t, side="right")
    m = m[~m.index.duplicated()].sort_index()
    # price basis: 1m close of minute 4 of each 5m bar vs the 5m close
    k = m["t"].to_numpy() - 240
    j = pd.Series(b5["close"].to_numpy(), index=b5["t"].to_numpy()).reindex(k).to_numpy()
    diff = pd.Series(j - m["close"].to_numpy()).groupby(m["seg"].to_numpy()).median()
    shift = m["seg"].map(diff).fillna(0.0).to_numpy()
    for c in ("open", "high", "low", "close"):
        m[c] = m[c] + shift
    orig = _ORIG_LOAD

    def lb(s, tf="5m"):
        if tf == "5m" and H.data_sym(s) == H.data_sym(sym):
            return m
        return orig(s, tf)
    H.load_bars = lb
    H._ARR.pop(H.data_sym(sym), None)
    return str(m["day"].min().date()), str(m["day"].max().date())


# ----------------------------------------------------------------------------------------------- metrics
def per_period(tr, sym):
    st = H.stats(tr, sym=sym)
    out = []
    for name, _, _ in H.PERIODS:
        if st.empty or name not in st.index:
            out.append({"name": name, "trades": 0, "per_week": 0, "pf": None, "net": 0, "usd_month": 0, "max_dd": 0, "win_pct": None})
            continue
        r = st.loc[name]
        f = lambda v: None if (v is None or (isinstance(v, float) and (np.isnan(v) or np.isinf(v)))) else float(v)
        out.append({"name": name, "trades": int(r["trades"]), "per_week": f(r["tr_wk"]), "pf": f(r["PF"]), "net": f(r["net$"]),
                    "usd_month": f(r["$/mo"]), "max_dd": f(r["maxDD$"]), "win_pct": f(r["win%"])})
    return out, st


def eval_odds(tr, sym, n=2000, horizon=120, seed=11):
    res = {}
    rng = np.random.default_rng(seed)
    for key, (target, dd, cap) in EVAL.items():
        t = tr.copy()
        if len(t):
            q = np.minimum(t["qty"].to_numpy(float), cap)
            t["usd"] = t["usd"] / t["qty"] * q
        d = H.daily(t, sym=sym).to_numpy()
        if len(d) == 0:
            res[key] = (0.0, None); continue
        passes, days = 0, []
        for _ in range(n):
            x = d[rng.integers(0, len(d), horizon)]
            bal, peak = 0.0, 0.0
            for k, v in enumerate(x):
                bal += v
                peak = max(peak, bal)
                floor = min(peak - dd, 100.0)
                if bal >= target:
                    passes += 1; days.append(k + 1); break
                if bal <= floor:
                    break
        res[key] = (round(passes / n, 3), float(np.median(days)) if days else None)
    return {"p50k": res["50k"][0], "days50k": res["50k"][1], "p25k": res["25k"][0], "days25k": res["25k"][1]}


def month_share(tr):
    if not len(tr):
        return None
    tot = tr["usd"].sum()
    if tot <= 0:
        return None
    m = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
    return round(float(m.max() / tot), 3)


def run_one(spec):
    sid, name, src, fn, main, neigh, retest = spec
    t0 = time.time()
    log = [f"== {sid} {name}"]
    cov = {}
    H.load_bars = _ORIG_LOAD                                 # a worker may have swapped in 1m bars for the previous strategy
    H._ARR.clear()
    # signals first (always from the 5m bars), then switch fills if asked
    sig = {"main": fn("NQ", **main), "down": fn("NQ", **neigh[0]), "up": fn("NQ", **neigh[1]), "es": fn("ES", **main)}
    if FILLS == "1m":
        for sym in ("NQ", "ES"):
            cov[sym] = use_1m_fills(sym)
            if cov[sym]:                                     # only signals inside the 1m coverage (no 1m bar = not tested)
                t0_1m = int(H.arrays(sym)[0][0])
                for k in ([x for x in sig if x != "es"] if sym == "NQ" else ["es"]):
                    sig[k] = sig[k][sig[k]["time"].astype("int64") >= t0_1m].reset_index(drop=True)
    tr = {k: H.simulate(v, "ES" if k == "es" else "NQ", **SIM) for k, v in sig.items()}
    periods, st = per_period(tr["main"], "NQ")
    es_p, es_st = per_period(tr["es"], "ES")
    nb = {}
    for k in ("down", "up"):
        p, _ = per_period(tr[k], "NQ")
        nb[k] = {"params": neigh[0] if k == "down" else neigh[1], "periods": p}
    pd_ = H.placebo(sig["main"], "NQ", ARGS.placebo, "direction", sim_kw=SIM) if len(sig["main"]) else {"p": 1.0}
    pt_ = H.placebo(sig["main"], "NQ", ARGS.placebo, "time", sim_kw=SIM) if len(sig["main"]) else {"p": 1.0}
    dly = H.daily(tr["main"], sym="NQ")
    ds = H.deflated_sharpe(dly, S.N_VARIANTS)
    corr = H.corr_with_current(dly)
    ms = month_share(tr["main"])
    ev = eval_odds(tr["main"], "NQ")
    allp = st.loc["ALL"] if not st.empty else None
    wk = float(allp["tr_wk"]) if allp is not None else 0.0
    # ---- gauntlet
    why = []
    for p in periods:
        if not (p["net"] and p["net"] > 0 and p["pf"] is not None and p["pf"] >= H.SURVIVE_PF):
            why.append(f"{p['name']} PF {p['pf']} net {p['net']}")
    if pd_["p"] >= 0.05: why.append(f"placebo side p {pd_['p']}")
    if pt_["p"] >= 0.05: why.append(f"placebo time p {pt_['p']}")
    if not (ds.get("dsr", 0) >= 0.95): why.append(f"DSR {ds.get('dsr')}")
    if not (es_p[0]["net"] and es_p[0]["net"] > 0): why.append(f"ES 2025 net {es_p[0]['net']}")
    for k in ("down", "up"):
        n0 = nb[k]["periods"][0]["net"]
        if not (n0 and n0 > 0): why.append(f"neighbour {nb[k]['params']} 2021-25 net {n0}")
    if ms is None or ms > 0.40: why.append(f"top month share {ms}")
    standalone = 2 <= wk <= 4
    verdict = "SURVIVOR" if not why else "FAIL"
    res = {"id": sid, "name": name, "source": src, "family": "revert", "data": f"NQ+ES 5m signals, {FILLS} fills",
           "params": main, "neighbours": nb, "variants": 3, "retest_on_new_data": retest,
           "periods": periods, "all": {"trades": int(allp["trades"]) if allp is not None else 0, "per_week": wk,
                                       "pf": float(allp["PF"]) if allp is not None else None,
                                       "net": float(allp["net$"]) if allp is not None else 0},
           "by_year": st.attrs.get("by_year", {}) if not st.empty else {},
           "es": {"periods": es_p}, "placebo_p_side": pd_["p"], "placebo_p_time": pt_["p"], "dsr": ds.get("dsr"),
           "dsr_detail": ds, "month_share_max": ms, "eval": ev, "corr_live": corr,
           "standalone_2_4_wk": standalone, "verdict": verdict, "why": "; ".join(why) if why else "passes every gauntlet line",
           "fills_coverage": cov, "secs": round(time.time() - t0)}
    log.append(H.report(tr["main"], title=f"{sid} NQ main {main}", sym="NQ"))
    log.append(H.report(tr["es"], title=f"{sid} ES main", sym="ES"))
    log.append(f"placebo side {pd_}\nplacebo time {pt_}\nDSR {ds}\ncorr {corr}\nmonth share {ms}\neval {ev}\nVERDICT {verdict}: {res['why']}")
    return res, "\n".join(log)


def main():
    global ARGS, FILLS
    ap = argparse.ArgumentParser()
    ap.add_argument("--fills", default="5m", choices=["5m", "1m"])
    ap.add_argument("--only", default="")
    ap.add_argument("--placebo", type=int, default=200)
    ap.add_argument("--jobs", type=int, default=3)
    ARGS = ap.parse_args()
    FILLS = ARGS.fills
    specs = [s for s in S.STRATS if not ARGS.only or s[0] in ARGS.only.split(",")]
    with Pool(ARGS.jobs, initializer=_init, initargs=(ARGS,)) as pool:
        out = pool.map(run_one, specs, chunksize=1)
    res = [r for r, _ in out]
    suffix = "" if FILLS == "5m" else "_1m"
    path = os.path.join(HERE, f"results{suffix}.json")
    if ARGS.only and os.path.exists(path):
        old = {r["id"]: r for r in json.load(open(path))}
        old.update({r["id"]: r for r in res})
        res = [old[s[0]] for s in S.STRATS if s[0] in old]
    json.dump(res, open(path, "w"), indent=1, default=float)
    with open(os.path.join(HERE, f"run_{FILLS}.log"), "w") as f:
        f.write("\n\n".join(l for _, l in out))
    for r in res:
        p = r["periods"]
        print(f"{r['id']:4} {r['name'][:34]:34} wk {r['all']['per_week']:.2f} " +
              " | ".join(f"{x['pf'] if x['pf'] is not None else '-'}/{x['net']:+.0f}" for x in p) +
              f" | ES {r['es']['periods'][0]['net']:+.0f} | p {r['placebo_p_side']}/{r['placebo_p_time']} dsr {r['dsr']} -> {r['verdict']}")


def _init(a):
    global ARGS, FILLS
    ARGS, FILLS = a, a.fills


ARGS = None
if __name__ == "__main__":
    main()
