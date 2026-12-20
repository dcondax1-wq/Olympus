"""LIT ported to any market of tools/quant/instruments.json, scored the quant way (paper research only).

    python -X utf8 tools/quant/lit_port.py ES                    # the ES dry run (research/quant/markets/es_dryrun.json)
    python -X utf8 tools/quant/lit_port.py MGC --variants main,pit --n 300

Strategy = engine/lit.py exactly as live (live_model.json "lit") through engine/lit_markets.use (READ-ONLY use: it swaps lit.py's
market numbers inside one with-block and puts NQ's back; it refuses to run in a process with the live loop loaded), run by
tools/other_markets.run_market with the market's spec built from instruments.json (tick, $ per point, MFFU commission, 1 tick
slippage, points x k = the market's median 5m ATR / NQ's). Then:
  per 1 micro    harness period table (2021-25 / 2026 H1 / Jul 1-Oct 16 / FRESH Oct 17-Dec 17): trades/wk, win %, PF, net $,
                 $/month, max DD $
  LIT rule size  the same table on the engine's own $ (LIT's $800 risk rule, max 40 micros, weekly stop)
  eval           its own Builder 50K at the live eval sizing (tools/other_markets.together -> tools/uprisk.eval_mc): 2-week pass /
                 fail %, median sessions to pass, $ per pass at $91.80 (2026 H1 / H2 where NQ's ledger overlaps)
  placebo        harness re-simulation of the same entries / stops / targets (simple exits: stop, target, flat; LIT's breakeven
                 and 15-min check are NOT in the re-sim) vs 200 random-direction and 200 random-day draws
  DSR            deflated Sharpe of the per-micro daily $, n = the lane's variant count (PREREG: 43)
  correlation    daily $ vs LIT's and ATLAS's daily $ (research/handoff/2026-10-25 ledgers, to 2026-10-16)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from tools.quant import harness as H  # noqa: E402
from tools.quant import instruments as I  # noqa: E402

OUT = os.path.join(ROOT, "research", "quant", "markets")
N_VARIANTS = 43


def engine_trades(sym: str, variants=("main",), data_dir: str = H.DATA, log=print) -> dict:
    from tools import other_markets as OM               # imports engine.lit (read-only use)
    m = I.get(sym)
    spec = I.lit_spec(sym)
    b5, b1 = OM.load_bars(m.data, data_dir)
    kk = OM.k_ratio(b5)
    vol = os.path.join(data_dir, f"{m.data}_rv_1d.csv")
    runs = OM.run_market(spec, b5, b1, kk["k"], vol if os.path.exists(vol) else None, variants=list(variants), log=log)
    return {"spec": spec, "k": kk, "runs": runs, "sessions": OM.sessions_of(b5), "has_1m": b1 is not None,
            "params": {v: __import__("engine.lit_markets", fromlist=["params"]).params(spec, kk["k"], v) for v in variants}}


def to_frame(T, sym: str) -> pd.DataFrame:
    """Engine trades -> harness trade rows: usd = $ per 1 micro (commission in), usd_rule = $ at LIT's size, r, stop, target."""
    rows = []
    for t in T:
        q = t["qty"]
        if not q:
            continue
        d = int(t["dir"])
        rows.append({"entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "side": d, "entry": t["entry_px"],
                     "stop": t["entry_px"] - d * t["risk_pts"], "target": t["target_px"], "reason": t["exit"],
                     "usd": t["pnl"] / q, "usd_rule": t["pnl"], "qty": q, "risk_pts": t["risk_pts"],
                     "r": (t["pnl"] / q) / (t["risk_pts"] * I.get(sym).pv) if t["risk_pts"] else np.nan})
    tr = pd.DataFrame(rows)
    if len(tr):
        tr["et"] = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
        tr["day"] = (tr["et"] + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
        tr = tr.sort_values("entry_t").reset_index(drop=True)
    return tr


def signals_of(tr: pd.DataFrame) -> pd.DataFrame:
    """The LIT entries as harness signals (entry at the open of the bar the engine entered on)."""
    return pd.DataFrame({"time": tr["entry_t"].values, "side": tr["side"].values, "stop": tr["stop"].values,
                         "target": tr["target"].values})


def eval_rows(sym: str, T, sessions, n_mc: int, log=print) -> dict:
    from tools import lit_more as L
    from tools import other_markets as OM
    from tools import uprisk as U
    spec = I.lit_spec(sym)
    Uv = L.wk_mults(OM.units(T, spec))
    S, BYn = U.load()
    BYx = OM.by_index(S, Uv)
    sess_x = [d for d in sessions if d in set(S)]
    tg = OM.together(S, BYn, BYx, sess_x, n_mc, log=log)
    out = {}
    for sp, t in tg.items():
        if "x" not in t:
            out[sp] = t
            continue
        e = t["x"]["eval"]
        out[sp] = {"pass_2wk_pct": e["p10"], "fail_2wk_pct": e["f10"], "pass_ever_pct": e["p_ever"],
                   "median_sessions_to_pass": e["pass_med"], "usd_per_pass": e["usd_per_pass"],
                   "corr_daily_with_lit": t["corr_daily"],
                   "nq_alone_pass_2wk_pct": t["nq"]["eval"]["p10"], "nq_plus_x_pass_2wk_pct": t["nq_plus_x"]["eval"]["p10"],
                   "funded_per_month_nq": t["nq"]["funded"]["per_month"], "funded_per_month_nq_plus_x": t["nq_plus_x"]["funded"]["per_month"]}
    return out


def table(st: pd.DataFrame) -> list:
    return [{"period": p, **{k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items()}}
            for p, r in st.to_dict("index").items()]


def score(sym: str, variant: str = "main", n_placebo: int = 200, n_mc: int = 300, n_variants: int = N_VARIANTS,
          log=print, _eng=None) -> dict:
    t0 = time.time()
    eng = _eng or engine_trades(sym, (variant,), log=log)
    T = eng["runs"][variant]
    tr = to_frame(T, sym)
    st1 = H.stats(tr, "usd", sym=sym)
    stR = H.stats(tr, "usd_rule", sym=sym)
    sig = signals_of(tr)
    flat = H.flat_mod(sym)
    sim_kw = {"eod_mod": flat}
    re = H.simulate(sig, sym, **sim_kw)
    pdir = H.placebo(sig, sym, n_placebo, "direction", sim_kw=sim_kw)
    ptim = H.placebo(sig, sym, n_placebo, "time", sim_kw=sim_kw)
    first = str(H.load_bars(sym, "5m")["day"].min().date())
    dly = H.daily(tr, "usd", sym=sym, start=first)
    ds = H.deflated_sharpe(dly, n_variants)
    corr = H.corr_with_current(H.daily(tr, "usd_rule", sym=sym, start=first))
    ev = eval_rows(sym, T, eng["sessions"], n_mc, log=log)
    p = st1.loc[[n for n, _, _ in H.PERIODS]]
    tpw_ok = bool(((p["tr_wk"] >= 2) & (p["tr_wk"] <= 4)).all())
    surv = bool(st1.attrs["survivor_periods"]) and pdir["p"] < 0.05 and ptim["p"] < 0.05 and ds.get("dsr", 0) >= 0.95 and tpw_ok
    res = {"sym": sym, "variant": variant, "made": time.strftime("%Y-%m-%d %H:%M"), "k": eng["k"], "has_1m": eng["has_1m"],
           "params": eng["params"][variant], "spec": {"tick": I.get(sym).tick, "pv": I.get(sym).pv, "comm": I.get(sym).comm},
           "data_first_day": first, "trades": int(len(tr)),
           "per_micro": table(st1), "lit_rule_size": table(stR), "by_year_per_micro": st1.attrs["by_year"],
           "resim_per_micro": table(H.stats(re, "usd", sym=sym)) if len(re) else [],
           "placebo_direction": pdir, "placebo_time": ptim, "dsr": ds, "corr_daily_vs_bots": corr, "eval_builder50k": ev,
           "tpw_in_2_4_every_period": tpw_ok, "survivor": surv, "seconds": round(time.time() - t0, 1)}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sym")
    ap.add_argument("--variants", default="main")
    ap.add_argument("--n", type=int, default=300, help="eval Monte Carlo paths")
    ap.add_argument("--placebo", type=int, default=200)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    vs = a.variants.split(",")
    eng = engine_trades(a.sym, vs)
    allres = {v: score(a.sym, v, a.placebo, a.n, _eng=eng) for v in vs}
    out = a.out or os.path.join(OUT, ("es_dryrun.json" if I.key_of(a.sym) == "MES" else f"lit_{I.get(a.sym).data}.json"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(allres, fh, indent=1, default=str)
    for v, r in allres.items():
        print(f"\n== {a.sym} LIT {v}: {r['trades']} trades, k {r['k']['k']}, survivor {r['survivor']}")
        print(pd.DataFrame(r["per_micro"]).set_index("period").to_string())
        print("placebo dir p", r["placebo_direction"]["p"], "time p", r["placebo_time"]["p"], "DSR", r["dsr"].get("dsr"),
              "corr", r["corr_daily_vs_bots"])
        print("eval", json.dumps(r["eval_builder50k"]))
    print("wrote", out)


if __name__ == "__main__":
    main()
