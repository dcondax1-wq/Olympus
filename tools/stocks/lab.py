"""The proof run: every signal walk-forward, verdicts, the combined model, today's picks.

    python -m tools.stocks.lab              real data (cache) -> research/stocks/lab_result.json
    python -m tools.stocks.lab --fixture    synthetic market (tests / before prices exist; never published as proof)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys

import numpy as np
import pandas as pd

from tools.stocks import backtest as B
from tools.stocks.common import RESEARCH, write_json
from tools.stocks.signals import CITES, SIGNALS, Data, load_spider_calls

TOP = int(os.environ.get("STOCKS_UNIVERSE_TOP", "300"))
VARIANTS = {"quintile": 0.2, "decile": 0.1}          # declared up front; the quintile is the one judged (no picking the best)
EVENT_SIGNALS = {"insider", "spiders"}               # hold every flagged name instead of a top bucket
MIN_SPIDER_CALLS = 200


def load_real() -> Data:
    from tools.stocks import prices, sec_data, universe
    u = universe.load()
    mem = u.get("members", {})
    tick = sorted(mem)
    px = prices.load_panel(tick, "adj_close")
    raw = prices.load_panel(tick, "close")
    hi = prices.load_panel(tick, "adj_high")
    lo = prices.load_panel(tick, "adj_low")
    bench = prices.load_panel(universe.BENCH, "adj_close")
    if px.empty or bench.empty or "SPY" not in bench or "QQQ" not in bench:
        raise RuntimeError("pending_prices: no price cache yet (Tiingo key missing or backfill not run)")
    keep = [t for t in tick if t in px.columns]
    facts = {t: sec_data.load_facts(mem[t]["cik"]) for t in keep}
    subs = {t: sec_data.load_subs(mem[t]["cik"]) for t in keep}
    d = Data(px[keep], raw.reindex(columns=keep), hi.reindex(columns=keep), lo.reindex(columns=keep), bench,
             facts, subs, sec_data.load_insiders(), {t: mem[t]["cik"] for t in keep})
    d.sic = sec_data.load_sic()
    return d


def _dates_with_today(base: pd.DatetimeIndex, last: pd.Timestamp) -> pd.DatetimeIndex:
    return base if base[-1] >= last else base.append(pd.DatetimeIndex([last]))


def evaluate(data: Data, start="2010-01-01", log=print) -> dict:
    last = data.bench.index[-1]
    months = _dates_with_today(data.month_ends(start), last)
    weeks = _dates_with_today(data.week_ends(start), last)
    log(f"  universe on {len(months)} month ends")
    univ_m = data.universe(months, top=TOP)
    univ_w = univ_m.reindex(weeks, method="ffill").fillna(False)
    ew = {"monthly": None, "weekly": None}
    runs, sigs = {}, {}
    n_trials = 0
    spider_n = len(load_spider_calls())
    for sid, (name, freq) in SIGNALS.items():
        if sid == "spiders" and spider_n < MIN_SPIDER_CALLS:
            runs[sid] = {"skipped": f"{spider_n} spider calls so far (need {MIN_SPIDER_CALLS}+ to test)"}
            continue
        dates, univ = (weeks, univ_w) if freq == "weekly" else (months, univ_m)
        if ew[freq] is None:
            ew[freq] = B.ew_returns(data.px, univ, dates)
        log(f"  signal {sid}")
        sig = data.signal(sid, dates)
        sigs[sid] = sig
        per_year = 52 if freq == "weekly" else 12
        out = {}
        for vname, frac in (VARIANTS.items() if sid not in EVENT_SIGNALS else [("all_flagged", None)]):
            res = B.run(sig.iloc[:-1] if len(sig) > 1 else sig, data.px, univ, top_frac=frac or 0.2,
                        absolute=sid in EVENT_SIGNALS)
            n_trials += 1
            if res.empty:
                out[vname] = {"n_periods": 0}
                continue
            spy, qqq = B.bench_returns(data.bench["SPY"], res), B.bench_returns(data.bench["QQQ"], res)
            e = ew[freq].iloc[:len(res)].reset_index(drop=True)
            (ri, si, qi, ei), (ro, so, qo, eo) = B.split(res, spy, qqq, e)
            out[vname] = {"is": B.stats(ri, si, qi, ei, per_year), "oos": B.stats(ro, so, qo, eo, per_year),
                          "by_year": B.by_year(res, spy), "_oos_ex": (ro["ret"].where(ro["invested"], so) - so).tolist(),
                          "_res": res}
        runs[sid] = {"name": name, "freq": freq, "variants": out}
    # haircut + verdicts (trial count = every variant run above)
    for sid, r in runs.items():
        if "variants" not in r:
            continue
        prim = r["variants"].get("quintile") or r["variants"].get("all_flagged") or {}
        dsr = B.deflated_sharpe(pd.Series(prim.get("_oos_ex", [])), n_trials) if prim.get("oos") else 0.0
        r["dsr"] = dsr
        r["verdict"] = B.verdict(prim.get("is", {}), prim.get("oos", {}), dsr) if prim.get("oos") else "no edge"
    works = [s for s, r in runs.items() if r.get("verdict") == "works"]
    combo = None
    if works:
        # weights from the IN-SAMPLE edge over the average big stock only (t-stat vs equal weight, floored at 0.1)
        wts = {}
        for s in works:
            prim = runs[s]["variants"].get("quintile") or runs[s]["variants"].get("all_flagged")
            wts[s] = max(0.1, float(prim["is"].get("t_vs_ew", 0) or 0))
        tot = sum(wts.values())
        wts = {k: round(v / tot, 3) for k, v in wts.items()}
        msigs = {}
        for s in wts:
            sg = sigs[s]
            msigs[s] = sg if SIGNALS[s][1] == "monthly" else sg.reindex(months, method="ffill")
        score = B.combine_scores(msigs, wts, univ_m)
        res = B.run(score.iloc[:-1], data.px, univ_m, top_frac=0.1)
        n_trials += 1
        spy, qqq = B.bench_returns(data.bench["SPY"], res), B.bench_returns(data.bench["QQQ"], res)
        e = ew["monthly"].iloc[:len(res)].reset_index(drop=True) if ew["monthly"] is not None else B.ew_returns(data.px, univ_m, months)
        (ri, si, qi, ei), (ro, so, qo, eo) = B.split(res, spy, qqq, e)
        oos_ex = ro["ret"].where(ro["invested"], so) - so
        combo = {"weights": wts, "is": B.stats(ri, si, qi, ei, 12), "oos": B.stats(ro, so, qo, eo, 12),
                 "by_year": B.by_year(res, spy), "dsr": B.deflated_sharpe(oos_ex, n_trials),
                 "fwd": _forward_spread(res, data.px), "_score": score, "_res": res}
        combo["verdict"] = B.verdict(combo["is"], combo["oos"], combo["dsr"])
    return {"runs": runs, "combo": combo, "n_trials": n_trials, "univ": univ_m, "months": months, "sigs": sigs,
            "asof": last, "universe_n": int(univ_m.iloc[-1].sum())}


def _forward_spread(res: pd.DataFrame, px: pd.DataFrame) -> dict:
    """In-sample distribution of single picks' one-period returns: sets the target (75th pct) and sanity for the stop."""
    p = px
    rets = []
    for _, r in res[pd.to_datetime(res["end"]) <= B.IS_END].iterrows():
        for t in (r["names"] or "").split(","):
            if t and t in p.columns:
                a, b = p[t].asof(r["date"]), p[t].asof(r["end"])
                if a and b and a == a and b == b:
                    rets.append(b / a - 1)
    if len(rets) < 30:
        return {"n": len(rets)}
    q = np.percentile(rets, [25, 50, 75])
    return {"n": len(rets), "q25": round(float(q[0]), 4), "q50": round(float(q[1]), 4), "q75": round(float(q[2]), 4),
            "win": round(float(np.mean(np.array(rets) > 0)), 3)}


def atr(data: Data, t: str, n=14) -> float:
    c, h, l = data.px[t].dropna(), data.hi[t].dropna(), data.lo[t].dropna()
    df = pd.concat([h, l, c.shift(1)], axis=1).dropna().iloc[-(n + 1):]
    if df.empty:
        return float("nan")
    tr = pd.concat([df.iloc[:, 0] - df.iloc[:, 1], (df.iloc[:, 0] - df.iloc[:, 2]).abs(), (df.iloc[:, 1] - df.iloc[:, 2]).abs()], axis=1).max(axis=1)
    return float(tr.tail(n).mean())


def _fmt_pct(x):
    return f"{x * 100:+.1f}%" if x == x else "n/a"


def _evidence(data: Data, ev: dict, t: str, d: pd.Timestamp) -> list:
    out = []
    sig = ev["sigs"]
    day = d.date().isoformat()
    if "mom_12_1" in sig:
        out.append({"source": "price (Tiingo daily adjusted)", "ref": "12-1 month return", "date": day,
                    "value": _fmt_pct(sig["mom_12_1"].at[d, t])})
    if "rev_1w" in sig:
        v = sig["rev_1w"].reindex([d], method="ffill").at[d, t]
        out.append({"source": "price (Tiingo daily adjusted)", "ref": "last week's return", "date": day, "value": _fmt_pct(-v)})
    if "lowvol" in sig:
        out.append({"source": "price (Tiingo daily adjusted)", "ref": "1-year daily volatility (annualized)", "date": day,
                    "value": f"{-sig['lowvol'].at[d, t] * math.sqrt(252) * 100:.0f}%"})
    f = data.facts.get(t) or {}
    cik = data.ciks.get(t)
    last_filed = max((r[3] for k in ("gp", "rev", "assets") for r in f.get(k, []) if r[3]), default=None)
    if "quality" in sig and sig["quality"].at[d, t] == sig["quality"].at[d, t]:
        out.append({"source": "SEC companyfacts (10-Q/10-K)", "ref": f"CIK{cik:010d}" if cik else "", "date": last_filed,
                    "value": f"gross profit / assets {sig['quality'].at[d, t]:.2f}"})
    if "value" in sig and sig["value"].at[d, t] == sig["value"].at[d, t]:
        out.append({"source": "SEC companyfacts + price", "ref": f"CIK{cik:010d}" if cik else "", "date": last_filed,
                    "value": f"value rank {sig['value'].at[d, t] * 100:.0f} / 100 (earnings + sales yield)"})
    if "pead" in sig:
        pe = data.pead_events()
        e = pe[(pe["ticker"] == t) & (pe["tradable"] <= d)].tail(1)
        if not e.empty:
            e = e.iloc[0]
            out.append({"source": "SEC 8-K item 2.02 / 10-Q", "ref": e["ref"], "date": e["known"].date().isoformat(),
                        "value": f"SUE {e['sue']:+.1f}, 3-day reaction vs SPY {_fmt_pct(e['car'])}"})
    if "insider" in sig and data.insiders is not None and not data.insiders.empty and cik:
        w = data.insiders[(data.insiders["cik"] == cik) & (data.insiders["filed"] <= d) & (data.insiders["filed"] > d - pd.Timedelta(days=90))]
        if not w.empty:
            out.append({"source": "SEC Form 4 (open-market buys)", "ref": str(w.sort_values("filed")["accn"].iloc[-1]),
                        "date": w["filed"].max().date().isoformat(),
                        "value": f"{w['owner'].nunique()} insiders bought ${w['value'].sum() / 1e6:.2f}M in 90 days"})
    return out


def picks(data: Data, ev: dict, n=10) -> list:
    combo = ev.get("combo")
    if not combo or combo.get("verdict") != "works":
        return []
    score = combo["_score"]
    d = score.index[-1]
    s = score.loc[d].dropna().sort_values(ascending=False)
    if s.empty:
        return []
    fwd = combo.get("fwd") or {}
    up = fwd.get("q75", 0.06)
    ranks = []
    top_sigs = {k: ev["sigs"][k].reindex([d], method="ffill").loc[d].where(ev["univ"].loc[d].astype(bool)).rank(pct=True)
                for k in combo["weights"]}
    for i, (t, sc) in enumerate(s.head(n).items()):
        last = float(data.px[t].dropna().iloc[-1])
        a = atr(data, t)
        if not (a == a and a > 0):
            a = last * 0.02
        stop = last - 2 * a
        target = last * (1 + max(up, 2 * a / last))
        tops = [k for k, r in top_sigs.items() if r.get(t, 0) >= 0.8]
        pct = float(s.rank(pct=True)[t])
        conv = "high" if (i < 3 and len(tops) >= min(2, len(combo["weights"]))) else "medium" if i < 6 else "low"
        wt = {"high": 10.0, "medium": 7.0, "low": 5.0}[conv]
        why = ", ".join(SIGNALS[k][0] for k in tops) or "best blend of the tested signals"
        ranks.append({
            "ticker": t, "score": round(float(sc), 4), "top_factors": tops,
            "why": f"Top {100 - pct * 100 + 0.5:.0f}% of {int(ev['univ'].loc[d].sum())} big US stocks on the tested model: {why}.",
            "buy_zone": [round(last - 0.5 * a, 2), round(last + 0.25 * a, 2)],
            "stop": round(stop, 2), "target": round(target, 2), "horizon_days": 30,
            "conviction": conv, "weight_pct": wt, "last": round(last, 2), "atr14": round(a, 2),
            "evidence": _evidence(data, ev, t, d)})
    return ranks


def public_summary(ev: dict, status="ok", universe_note="") -> dict:
    """-> the stock_factors.json payload (v1 keys kept exactly, extras added)."""
    factors = []
    combo = ev.get("combo") or {}
    for sid, r in ev["runs"].items():
        if "variants" not in r:
            factors.append({"id": sid, "name": SIGNALS[sid][0], "oos_years": 0, "hit_rate": None, "annual_excess_pct": None,
                            "sharpe": None, "n": 0, "verdict": "no edge", "weight": 0, "tested": False, "note": r.get("skipped"),
                            "paper": CITES[sid]})
            continue
        prim = r["variants"].get("quintile") or r["variants"].get("all_flagged")
        o = prim.get("oos", {})
        per_year = 52 if r["freq"] == "weekly" else 12
        factors.append({
            "id": sid, "name": r["name"], "oos_years": round(o.get("n_periods", 0) / per_year, 1),
            "hit_rate": o.get("hit_rate_vs_spy"), "annual_excess_pct": o.get("annual_excess_spy_pct"),
            "sharpe": o.get("sharpe"), "n": o.get("n_periods", 0), "verdict": r["verdict"],
            "weight": (combo.get("weights") or {}).get(sid, 0), "tested": True,
            "excess_qqq_pct": o.get("annual_excess_qqq_pct"), "excess_avg_stock_pct": o.get("annual_excess_ew_pct"),
            "max_dd_pct": o.get("max_dd_pct"), "turnover_pct": o.get("turnover_pct"), "dsr": r.get("dsr"),
            "is_excess_pct": prim.get("is", {}).get("annual_excess_spy_pct"), "freq": r["freq"], "paper": CITES[sid]})
    return factors


def strip_private(ev: dict) -> dict:
    """lab_result.json (research copy): every number, no DataFrames."""
    runs = {}
    for sid, r in ev["runs"].items():
        rr = {k: v for k, v in r.items() if k != "variants"}
        if "variants" in r:
            rr["variants"] = {vn: {k: v for k, v in vv.items() if not k.startswith("_")} for vn, vv in r["variants"].items()}
        runs[sid] = rr
    combo = {k: v for k, v in (ev.get("combo") or {}).items() if not k.startswith("_")} or None
    return {"asof": ev["asof"].date().isoformat(), "universe_n": ev["universe_n"], "n_trials": ev["n_trials"],
            "cost_bps_per_side": round(B.COST_SIDE * 1e4, 1), "in_sample": "2010-2018", "out_of_sample": "2019-",
            "runs": runs, "combo": combo}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", action="store_true")
    a = ap.parse_args()
    if a.fixture:
        from tools.stocks import fixture
        data = fixture.make()
    else:
        data = load_real()
    ev = evaluate(data, log=lambda m: print(m, file=sys.stderr, flush=True))
    res = strip_private(ev)
    res["picks"] = picks(data, ev)
    if not a.fixture:
        write_json(os.path.join(RESEARCH, "lab_result.json"), res, indent=1)
    print(json.dumps({s: (r.get("verdict"), (r.get("variants", {}).get("quintile") or r.get("variants", {}).get("all_flagged") or {}).get("oos", {}).get("annual_excess_spy_pct")) for s, r in res["runs"].items()}))
    print("combo", None if not res["combo"] else (res["combo"]["verdict"], res["combo"]["oos"]))
    print([p["ticker"] for p in res["picks"]])
