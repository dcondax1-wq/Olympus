"""s-ibext-fwd: red team of s-ibext (the first CG-1 pass) WITHOUT changing its rules. Research only: no orders, no engine/.

    python -X utf8 research/foundry/s-ibext-fwd/redteam.py           # ~3 min on 4 CPUs -> redteam.json
Selection bias (best of d-playbook's 300 cells) is in selection.py -> selection.json.

Uses s-ibext's own code (research/foundry/s-ibext/run.py: build / signals / with_qty / sim / mae_pts / day_lists), imported, never copied.
  1 re-run exactly + DSR n=1          3 look-ahead / timing / news calendar     4 execution: 1m bars (2026), 1m delay, +1/+2 ticks
  5 concentration + per year          6 block bootstrap of daily $ (next 63 sessions)
  7 MFFU payout odds (s-funded's sim = s-ibext's mffu_sim.py, byte-identical): $250 risk everywhere, 1 MNQ, 2 MNQ
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
IBX_DIR = os.path.join(ROOT, "research", "foundry", "s-ibext")
sys.path[:0] = [os.path.join(ROOT, "tools", "quant"), IBX_DIR]
import harness as H  # noqa: E402

spec = importlib.util.spec_from_file_location("ibx_run", os.path.join(IBX_DIR, "run.py"))
X = importlib.util.module_from_spec(spec)
spec.loader.exec_module(X)
M = X.M

PER = [("2021-25", "2021-10-18", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("Jul1-Oct16", "2026-07-01", "2026-10-16"),
       ("FRESH Oct17-Dec17", "2026-10-17", "2026-12-17"), ("2026 all", "2026-01-01", "2026-12-22")]
COMMITTED = {"2021-25": 13263, "2026H1": 2303, "Jul1-Oct16": 336, "FRESH Oct17-Dec17": 3879, "2026 all": 6308}
SEED = 7

# CPI + Employment Situation release dates Oct 2021 - Sep 2023 (BLS schedules; data/news/events.csv starts these in Oct 2023 only).
# Checked below against the NQ 08:30 ET bar: a true release day has a far wider 08:30 bar than an ordinary day.
NFP_FILL = """2021-10-08 2021-11-05 2021-12-03 2022-01-07 2022-02-04 2022-03-04 2022-04-01 2022-05-06 2022-06-03 2022-07-08
2022-08-05 2022-09-02 2022-10-07 2022-11-04 2022-12-02 2023-01-06 2023-02-03 2023-03-10 2023-04-07 2023-05-05 2023-06-02
2023-07-07 2023-08-04 2023-09-01""".split()
CPI_FILL = """2021-10-13 2021-11-10 2021-12-10 2022-01-12 2022-02-10 2022-03-10 2022-04-12 2022-05-11 2022-06-10 2022-07-13
2022-08-10 2022-09-13 2022-10-13 2022-11-10 2022-12-13 2023-01-12 2023-02-14 2023-03-14 2023-04-12 2023-05-10 2023-06-13
2023-07-12 2023-08-10 2023-09-13""".split()


def pf(x):
    g, l_ = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l_), 2) if l_ > 0 else None


def dd(x):
    if len(x) == 0:
        return 0.0
    eq = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max())


def by_period(tr, col="usd"):
    d = pd.to_datetime(tr["day"])
    out = {}
    for nm, a, z in PER:
        x = tr.loc[((d >= a) & (d <= z)).to_numpy(), col].to_numpy(float)
        out[nm] = {"trades": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x)}
    return out


def nets(tr, col="usd"):
    return {k: v["net"] for k, v in by_period(tr, col).items()}


# ------------------------------------------------------------------------------------------------ 1. re-run
def part1(b, d, sig):
    tr = X.sim(X.with_qty(sig, "250", 2.0), "NQ")
    t1 = X.sim(X.with_qty(sig, "1", 2.0), "NQ")
    tr["mae"] = X.mae_pts(tr, "NQ")
    p = by_period(tr)
    ok = all(abs(p[k]["net"] - v) <= 1 for k, v in COMMITTED.items())
    a = tr.drop(columns=["et"]).to_csv(index=False).encode()
    bfile = open(os.path.join(IBX_DIR, "trades_main.csv"), "rb").read().replace(b"\r\n", b"\n")
    ds = {k: H.deflated_sharpe(H.daily(t), 1) for k, t in (("usd250", tr), ("fixed_1mnq", t1))}
    return tr, t1, {"periods_usd250": p, "matches_committed": ok, "trades_csv_identical": a == bfile,
                    "trades_sha256": hashlib.sha256(a).hexdigest()[:16], "dsr_n1": {k: v["dsr"] for k, v in ds.items()},
                    "sharpe_annual": {k: v.get("sr_annual") for k, v in ds.items()}, "periods_1mnq": by_period(t1)}


# ------------------------------------------------------------------------------------------------ 3. look-ahead / timing / news
def part3(b, d, sig, tr):
    out = {}
    mod_sig = pd.to_datetime(sig["sig_t"], unit="s", utc=True).dt.tz_convert(H.ET)
    m = (mod_sig.dt.hour * 60 + mod_sig.dt.minute).to_numpy()
    out["signal_bar_start_min_max_ET"] = [int(m.min()), int(m.max())]       # >= 630 = the IB (09:30-10:30) is complete
    out["signals_before_IB_end"] = int((m < 630).sum())
    T = b["t"].to_numpy()
    nxt = T[np.searchsorted(T, sig["time"].to_numpy())]
    out["entry_bar_is_next_bar"] = int((nxt == sig["time"].to_numpy()).sum())
    out["entry_bar_later_than_next"] = int((nxt != sig["time"].to_numpy()).sum())
    # gap / ADR inputs: recompute from strictly earlier days and compare with build()'s values
    r = b[b.rth].groupby("day").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"))
    rng = (r.h - r.l)
    adr_chk, pdc_chk = [], []
    days = list(r.index)
    for i in range(25, len(days)):
        D = days[i]
        adr_chk.append(abs(rng.iloc[i - 20:i].mean() - d.loc[D, "adr20"]))
        pdc_chk.append(abs(r.c.iloc[i - 1] - d.loc[D, "pdc"]))
    out["adr20_uses_prior_20_days_only_max_err"] = round(float(np.nanmax(adr_chk)), 6)
    out["pdc_is_prior_day_close_max_err"] = round(float(np.nanmax(pdc_chk)), 6)
    out["gap_known_at"] = "09:30 bar open vs prior RTH close; ADR20 = prior 20 RTH ranges (shift 1): both known at 09:30"
    out["stop_known_at_signal"] = "IB mid (09:30-10:30): fixed at 10:30, before any signal (first signal bar starts 10:30)"
    out["target_from"] = "signal close +- 2 x (signal close - IB mid): known at the signal close; fill is the next bar open"
    # news calendar: what is in it per year, scheduled-only?
    ev = pd.read_csv(os.path.join(ROOT, "data", "news", "events.csv"))
    hi = ev[ev.impact == "high"].copy()
    hi["y"] = hi.date.str[:4]
    kinds = {"FOMC": "FOMC", "CPI": "CPI", "NFP": "Non-Farm"}
    out["calendar_high_by_year"] = {k: hi[hi.event.str.contains(v)].groupby("y").size().to_dict() for k, v in kinds.items()}
    out["calendar_other_high"] = sorted(set(hi.event[~hi.event.str.contains("FOMC|CPI|Non-Farm")].str[:40]))
    out["calendar_note"] = ("only scheduled releases (Fed / BLS calendars published months ahead) -> no look-ahead; BUT CPI and NFP "
                            "rows start 2023-10: Oct 2021 - Sep 2023 the rule skipped FOMC days only")
    # verify the filled dates with the NQ 08:30 bar
    b5 = b[(b["mod"] == 510)]
    rng830 = (b5.high - b5.low)
    rng830.index = b5["day"].values
    fill = sorted(set(NFP_FILL + CPI_FILL))
    base_days = rng830[(rng830.index >= pd.Timestamp("2021-10-18")) & (rng830.index <= pd.Timestamp("2023-09-30"))]
    med = float(base_days.median())
    rat = {x: round(float(rng830.get(pd.Timestamp(x), np.nan)) / med, 2) for x in fill
           if pd.Timestamp(x) in rng830.index}                                    # 2021-10-08 / 10-13 are before the data
    out["fill_dates_0830_bar_vs_median"] = {"median_pts": round(med, 2), "min_ratio": min(rat.values()),
                                            "median_ratio": float(np.median(list(rat.values()))),
                                            "dates_below_1.5x": [k for k, v in rat.items() if v < 1.5]}
    # the rule with the complete calendar (same rule, consistent news skip in every year)
    d2 = d.copy()
    add = set(pd.to_datetime(fill))
    d2["news"] = [bool(n) or (x in add) for x, n in zip(d2.index, d2["news"])]
    t_full = X.sim(X.with_qty(X.signals(b, d2, **X.MAIN), "250", 2.0), "NQ")
    t_none = X.sim(X.with_qty(X.signals(b, d, skip_news=False, **X.MAIN), "250", 2.0), "NQ")
    out["news_complete_calendar"] = by_period(t_full)
    out["news_skip_off"] = by_period(t_none)
    hit = t_none[pd.to_datetime(t_none["day"]).isin(add)]
    out["news_skip_effect_usd250"] = {k: round(out["news_skip_off"][k]["net"] - v["net"], 0) for k, v in by_period(
        X.sim(X.with_qty(sig, "250", 2.0), "NQ")).items()}                    # > 0 = the skip COST money in that period
    out["trades_on_the_missing_CPI_NFP_days"] = {"trades": int(len(hit)), "net": round(float(hit["usd"].sum()), 0)}
    return out


# ------------------------------------------------------------------------------------------------ 4. execution
def part4(sig):
    s = X.with_qty(sig, "250", 2.0)
    cols = ["time", "side", "stop", "target", "qty"]
    out = {"note": "NQ 1m covers 2025-12-28 onward only (H.span_1m: the 2021-25 1m history is not built), so 1m checks = 2026"}
    out["span_1m"] = H.span_1m("NQ")
    s26 = s[pd.to_datetime(s["time"], unit="s") >= pd.Timestamp("2025-12-29")]
    rows = {}
    for nm, fn, kw, sg in (
            ("5m, 1 tick (as published)", H.simulate, {}, s26),
            ("1m, 1 tick", H.simulate_1m, {}, s26),
            ("1m, fill 1 minute late", H.simulate_1m, {}, s26.assign(time=s26["time"] + 60)),
            ("1m, 2 ticks every fill", H.simulate_1m, {"slip_ticks": 2}, s26),
            ("1m, 3 ticks every fill", H.simulate_1m, {"slip_ticks": 3}, s26),
            ("1m, 1 min late + 3 ticks", H.simulate_1m, {"slip_ticks": 3}, s26.assign(time=s26["time"] + 60))):
        t = fn(sg[cols], "NQ", eod_mod=955, **kw)
        rows[nm] = {**by_period(t), "stops": int((t.reason == "STOP").sum()), "targets": int((t.reason == "TARGET").sum())}
        rows[nm] = {k: v for k, v in rows[nm].items() if k not in ("2021-25",)}
    out["2026_1m"] = rows
    full = {}
    for k in (1, 2, 3):
        t = H.simulate(s[cols], "NQ", slip_ticks=k, eod_mod=955)
        full[f"5m, {k} tick(s) every fill"] = by_period(t)
    out["all_years_5m_slippage"] = full
    # 5m bar ambiguity: trades whose stop AND target are both inside one 5m bar (the 5m sim books them as a stop)
    t5 = H.simulate(s[cols], "NQ", eod_mod=955)
    T, O, Hh, L, *_ = H.arrays("NQ")
    amb = 0
    for e, x, sd, sp, tp in zip(t5.entry_t, t5.exit_t, t5.side, t5.stop, t5.target):
        i, j = int(np.searchsorted(T, e)), int(np.searchsorted(T, x))
        for k in range(i, min(j + 1, len(T))):
            if Hh[k] >= max(sp, tp) and L[k] <= min(sp, tp):
                amb += 1
                break
    out["same_5m_bar_stop_and_target"] = amb
    return out


# ------------------------------------------------------------------------------------------------ 5. concentration
def part5(tr):
    d = pd.to_datetime(tr["day"])
    out = {"drop": {}}
    for nm, a, z in PER:
        m = ((d >= a) & (d <= z)).to_numpy()
        x = tr.loc[m, "usd"].to_numpy(float)
        dy = tr.loc[m].groupby("day")["usd"].sum().sort_values(ascending=False)
        out["drop"][nm] = {"as_published": round(float(x.sum()), 0),
                           "drop_top3_trades": round(float(np.sort(x)[:-3].sum()) if len(x) > 3 else 0.0, 0),
                           "drop_top5_trades": round(float(np.sort(x)[:-5].sum()) if len(x) > 5 else 0.0, 0),
                           "drop_top5_days": round(float(dy.iloc[5:].sum()), 0), "top3_share": round(float(np.sort(x)[-3:].sum() / x.sum()), 2) if x.sum() > 0 else None}
    yrs = []
    for y, g in tr.groupby(d.dt.year):
        x = g["usd"].to_numpy(float)
        yrs.append({"year": int(y), "trades": int(len(x)), "net": round(float(x.sum()), 0), "pf": pf(x), "max_dd": round(dd(x), 0),
                    "win_pct": round(100 * float((x > 0).mean()), 1)})
    out["by_year"] = yrs
    x = tr["usd"].to_numpy(float)
    lose = (x <= 0).astype(int)
    run = best = 0
    for v in lose:
        run = run + 1 if v else 0
        best = max(best, run)
    out["longest_losing_run_trades"] = int(best)
    eq = np.cumsum(x)
    pk = np.maximum.accumulate(eq)
    under = eq < pk
    days = d.to_numpy()
    longest, start = pd.Timedelta(0), None
    for i, u in enumerate(under):
        if u and start is None:
            start = days[i - 1] if i else days[i]
        if not u and start is not None:
            longest = max(longest, pd.Timestamp(days[i]) - pd.Timestamp(start))
            start = None
    if start is not None:
        longest = max(longest, pd.Timestamp(days[-1]) - pd.Timestamp(start))
    out["longest_time_below_equity_peak_days"] = int(longest.days)
    mo = tr.groupby(d.dt.to_period("M"))["usd"].sum()
    out["months"] = {"total": int(len(mo)), "losing": int((mo < 0).sum()), "worst": [str(mo.idxmin()), round(float(mo.min()), 0)],
                     "best": [str(mo.idxmax()), round(float(mo.max()), 0)]}
    out["max_dd_all"] = round(dd(x), 0)
    return out


# ------------------------------------------------------------------------------------------------ 6. bootstrap
def part6(tr):
    out = {}
    rng = np.random.default_rng(SEED)
    for nm, a in (("2021-10..2026-12", "2021-10-18"), ("2026 only", "2026-01-01")):
        dl = H.daily(tr, start=a, end="2026-12-22").to_numpy()
        n = len(dl)
        row = {}
        for blk in (5, 10, 20):
            sums = np.empty(20000)
            for k in range(len(sums)):
                i = rng.integers(n)
                tot = 0.0
                for _ in range(63):
                    tot += dl[i]
                    i = rng.integers(n) if rng.random() < 1.0 / blk else (i + 1) % n
                sums[k] = tot
            row[f"block{blk}"] = {"p_net_below_0": round(float((sums < 0).mean()), 3), "median": round(float(np.median(sums)), 0),
                                  "p5": round(float(np.percentile(sums, 5)), 0)}
        out[nm] = row
    return out


# ------------------------------------------------------------------------------------------------ 7. MFFU
ACC = {"Builder 50K eval": ("B50", M.B50_EVAL, M.B50_FUND), "Builder 25K eval": ("B25", M.B25_EVAL, M.B25_FUND),
       "Rapid 25K eval": ("R25", M.R25_EVAL, M.R25_FUND), "Funded 25K from $0": ("F25", None, M.B25_FUND)}


def mffu_job(args):
    acc, pool, sizing, tr, cal, paths = args
    _, ev, fu = ACC[acc]
    start = "2026-01-01" if pool == "2026 only" else None
    cap = (ev or fu).micros
    D = X.day_lists(tr, cal, "risk" if sizing == "$250 risk" else sizing.split()[0], 250.0, cap, start)
    rng = np.random.default_rng(SEED)
    outs = []
    for _ in range(paths):
        it = (D[i] for i in X.boot_idx(len(D), X.EVAL_DAYS + X.FUND_DAYS + 2, rng))
        outs.append(M.run_chain(it, ev, fu, X.EVAL_DAYS, X.FUND_DAYS))
    fp = [o["first_pay_day"] for o in outs if o["first_pay_day"] is not None]
    pdays = [o["pass_day"] for o in outs if o["passed"] and o["pass_day"]]
    own = np.array([o["owner_usd"] for o in outs])
    price = ev.price if ev else 0.0
    return (acc, pool, sizing), {"pass_eval": None if ev is None else round(float(np.mean([o["passed"] for o in outs])), 3),
                                 "days_to_pass": float(np.median(pdays)) if (pdays and ev) else None,
                                 "first_payout": round(len(fp) / paths, 3), "days_to_first_payout": float(np.median(fp)) if fp else None,
                                 "blown_before_payout": round(float(np.mean([o["blown_first"] for o in outs])), 3),
                                 "owner_usd_month": round(float(own.mean()) / 6.0, 0), "ev_per_account": round(float(own.mean()) - price, 0)}


def part7(tr, paths=4000):
    cal = [x.strftime("%Y-%m-%d") for x in pd.to_datetime(H.day_table("NQ").index)]
    cal = [x for x in cal if "2021-10-18" <= x <= "2026-12-22"]
    t = tr.copy()
    t["day"] = pd.to_datetime(t["day"])
    jobs = [(acc, pool, sz, t, cal, paths) for acc in ACC for pool in ("whole 2021-26", "2026 only") for sz in ("$250 risk", "1 MNQ", "2 MNQ")]
    with ProcessPoolExecutor(4) as ex:
        res = dict(ex.map(mffu_job, jobs))
    return [{"account": k[0], "pool": k[1], "sizing": k[2], **v} for k, v in res.items()]


def main():
    b, d = X.build("NQ")
    sig = X.signals(b, d, **X.MAIN)
    out = {"lane": "s-ibext-fwd red team", "strategy": "s-ibext (PREREG 043650cd)", "rules_changed": "none"}
    tr, t1, out["1_rerun"] = part1(b, d, sig)
    print("1", json.dumps(out["1_rerun"], default=str)[:600])
    out["3_lookahead"] = part3(b, d, sig, tr)
    print("3", json.dumps(out["3_lookahead"], default=str)[:2000])
    out["4_execution"] = part4(sig)
    print("4", json.dumps(out["4_execution"], default=str)[:2500])
    out["5_concentration"] = part5(tr)
    print("5", json.dumps(out["5_concentration"], default=str)[:2500])
    out["6_bootstrap"] = part6(tr)
    print("6", json.dumps(out["6_bootstrap"]))
    out["7_mffu"] = part7(tr)
    for r in out["7_mffu"]:
        print("7", r)
    json.dump(out, open(os.path.join(HERE, "redteam.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
