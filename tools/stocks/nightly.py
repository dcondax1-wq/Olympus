"""The stock lab's ONE nightly command: prices in, SEC in, every signal re-tested, picks re-ranked, JSON + report re-written,
every pick logged and graded (the background track record).

    python -X utf8 tools/stocks/nightly.py              full night (~15 min on a free Tiingo key: STOCKS_TIINGO_BUDGET single downloads, default 12)
    python -m tools.stocks.prices --backfill            ONCE, in the background (~9 h on a free key): the 2010-today history
    python -X utf8 tools/stocks/nightly.py --no-fetch   re-rank from the caches only
    python -X utf8 tools/stocks/nightly.py --fixture    synthetic market: exercises everything, writes NOTHING public
Without prices (no key yet) it runs tools/stocks/factor_proof.py (Fama-French / AQR series) + tools/stocks/sec_picks.py
(SEC-only ranking, labelled not price-tested) and keeps status "pending_prices".

Writes: tools/web_public/nq/hubs/stock_factors.json (public: picks, levels, % results; no price series),
research/stocks/RESULT.md, research/stocks/lab_result.json, research/stocks/picks_log.jsonl.
Research only: never places an order, never talks to a broker. Never raises (a failed step keeps the last good file).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.stocks.common import OUT_JSON, RESEARCH, cpath, read_json, tiingo_ok, write_json  # noqa: E402

PICKS_LOG = os.path.join(RESEARCH, "picks_log.jsonl")
RESULT_MD = os.path.join(RESEARCH, "RESULT.md")


def log(m):
    print(m, file=sys.stderr, flush=True)


def _now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


# ---------------- picks log (background track record) ----------------
def read_log(path=PICKS_LOG) -> list:
    out = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    return out


def write_log(rows, path=PICKS_LOG):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    os.replace(tmp, path)


def grade_log(rows: list, px_of) -> list:
    """Close open picks: stop touched (low <= stop) = loss at the stop, target touched = win at the target (stop first if
    both on one day: the cautious read), horizon passed = closed at that close. px_of(t) -> DataFrame close/high/low."""
    import pandas as pd
    for r in rows:
        if r.get("status") != "open" or not r.get("entry") or r.get("stop") is None or r.get("target") is None:
            continue                                  # SEC-only pick without a price: graded once prices exist
        df = px_of(r["ticker"])
        if df is None or df.empty:
            continue
        after = df[df.index > pd.Timestamp(r["asof"])]
        end = pd.Timestamp(r["asof"]) + pd.Timedelta(days=int(r.get("horizon_days", 30)))
        for d, b in after.iterrows():
            if b["low"] <= r["stop"]:
                r.update(status="loss", exit=r["stop"], exit_date=d.date().isoformat())
                break
            if b["high"] >= r["target"]:
                r.update(status="win", exit=r["target"], exit_date=d.date().isoformat())
                break
            if d >= end:
                r.update(status="expired", exit=round(float(b["close"]), 2), exit_date=d.date().isoformat())
                break
        if r.get("status") != "open":
            r["result_pct"] = round(100 * (r["exit"] / r["entry"] - 1), 2)
        elif not after.empty:
            r["mark_pct"] = round(100 * (float(after["close"].iloc[-1]) / r["entry"] - 1), 2)
    return rows


def add_picks(rows: list, ranks: list, asof: str) -> list:
    open_t = {r["ticker"] for r in rows if r.get("status") == "open"}
    for p in ranks:
        if p["ticker"] in open_t:
            continue
        tested = p.get("price_tested", True)
        rows.append({"id": f"{asof}-{p['ticker']}", "logged": _now().isoformat(), "asof": asof, "ticker": p["ticker"],
                     "entry": p.get("last"), "buy_zone": p.get("buy_zone_px", p["buy_zone"]),
                     "stop": p.get("stop_px") if not tested else p["stop"], "target": p.get("target_px") if not tested else p["target"],
                     "levels_pct": p.get("levels_pct"), "entry_source": p.get("last_source"), "nq_at_pick": p.get("nq_at_pick"),
                     "horizon_days": p["horizon_days"], "conviction": p["conviction"], "weight_pct": p["weight_pct"],
                     "score": p["score"], "top_factors": p["top_factors"], "price_tested": tested, "status": "open"})
    return rows


def track(rows: list) -> dict:
    closed = [r for r in rows if r.get("status") in ("win", "loss", "expired")]
    res = [r["result_pct"] for r in closed if "result_pct" in r]
    return {"logged": len(rows), "open": sum(r.get("status") == "open" for r in rows), "closed": len(closed),
            "wins": sum(x > 0 for x in res), "avg_result_pct": round(sum(res) / len(res), 2) if res else None,
            "since": min((r["asof"] for r in rows), default=None)}


# ---------------- outputs ----------------
def pending_payload(universe_n: int, why: str) -> dict:
    from tools.stocks.signals import CITES, SIGNALS
    return {"v": 1, "id": "stock_factors", "asof": _now().isoformat(), "status": "pending_prices", "universe": universe_n,
            "factors": [{"id": s, "name": n, "oos_years": 0, "hit_rate": None, "annual_excess_pct": None, "sharpe": None,
                         "n": 0, "verdict": "no edge", "weight": 0, "tested": False, "paper": CITES[s]}
                        for s, (n, _) in SIGNALS.items()],
            "ranks": [], "why_pending": why,
            "note": "No picks until real prices have tested every signal. 'no edge' here means NOT YET PROVEN.",
            "track": track(read_log())}


def nq_last() -> dict | None:
    p = os.path.join(ROOT, "data", "NQ_1d.csv")
    try:
        with open(p, encoding="utf-8") as fh:
            last = fh.read().strip().splitlines()[-1].split(",")
        return {"close": float(last[4]), "date": dt.datetime.fromtimestamp(int(last[0]), dt.timezone.utc).date().isoformat()}
    except (OSError, ValueError, IndexError):
        return None


def proof_factors(proof: dict, weights: dict) -> list:
    """factor_proof -> the v1 'factors' list (+ extras). Judged on the long-only big-cap leg vs the market, out-of-sample."""
    from tools.stocks.signals import CITES
    out = []
    for sid, t in proof["tests"].items():
        lo, ls = t.get("long_only") or {}, t.get("long_short") or {}
        leg = lo or ls
        o = leg.get("oos", {})
        out.append({"id": sid, "name": t["name"], "oos_years": round(o.get("n_periods", 0) / 12, 1), "hit_rate": o.get("hit_rate"),
                    "annual_excess_pct": o.get("annual_excess_pct"), "sharpe": o.get("sharpe"), "n": o.get("n_periods", 0),
                    "verdict": t.get("verdict", "no edge"), "weight": weights.get(sid, 0), "tested": "error" not in t,
                    "proof": leg.get("source"), "judged_on": t.get("judged_on"), "dsr": t.get("dsr"),
                    "is_excess_pct": leg.get("is", {}).get("annual_excess_pct"),
                    "vs_nq_pct": (lo.get("vs_nq") or {}).get("annual_excess_pct"), "vs_nq_window": (lo.get("vs_nq") or {}).get("window"),
                    "long_short_oos_pct": ls.get("oos", {}).get("annual_excess_pct"), "decades": lo.get("decades"),
                    "max_dd_pct": o.get("max_dd_pct"), "cost_pct_per_year": t.get("cost_pct_per_year"), "paper": t.get("paper")})
    for sid in ("insider", "pead"):
        out.append({"id": sid, "name": {"insider": "Insider cluster buying (Form 4)", "pead": "Post-earnings drift"}[sid],
                    "oos_years": 0, "hit_rate": None, "annual_excess_pct": None, "sharpe": None, "n": 0, "verdict": "no edge",
                    "weight": 0, "tested": False, "paper": CITES[sid],
                    "note": "no public return series to test it on: needs stock prices; shown as evidence on each pick, not scored"})
    return out


def write_proof_report(payload: dict, proof: dict, info: dict, uni: dict, prices_note: str, path=RESULT_MD):
    L = ["# Stock lab: what the proof says", "",
         f"Updated {payload['asof'][:16].replace('T', ' ')} UTC by `python -X utf8 tools/stocks/nightly.py`. "
         f"Status: **{payload['status']}** (no stock price feed yet: {prices_note}).", "",
         "Research only, not advice; money put in can be lost. Proof below comes from the academic return series every factor "
         f"paper uses (Kenneth French's library, built from CRSP, through {proof['latest_month']}; AQR data sets). "
         "Judged on the BIG-company, long-only side (what you can actually buy) against the whole US market, after costs.", "",
         "## Signals: out-of-sample 2019 to now (fit years 2010-2018 shown too)", "",
         "| Signal | 2019-now excess / yr | 2010-18 excess / yr | vs NQ futures / yr | Hit rate | Sharpe | Max DD | Haircut (DSR) | Verdict |",
         "|---|---|---|---|---|---|---|---|---|"]
    f2 = lambda x: "-" if x is None else f"{x:+.1f}%"  # noqa: E731
    for f in payload["factors"]:
        hr = "-" if f.get("hit_rate") is None else f"{100 * f['hit_rate']:.0f}%"
        if not f.get("tested"):
            L.append(f"| {f['name']} | - | - | - | - | - | - | - | not tested here ({f.get('note', '')}) |")
            continue
        L.append(f"| {f['name']} | {f2(f['annual_excess_pct'])} | {f2(f.get('is_excess_pct'))} | {f2(f.get('vs_nq_pct'))} | "
                 f"{hr} | "
                 f"{f['sharpe'] if f['sharpe'] is not None else '-'} | {f.get('max_dd_pct', '-')}% | {f.get('dsr', 0):.2f} | **{f['verdict']}** |")
    L += ["", "By decade (big-cap long-only excess vs market, %/yr): " + "; ".join(
        f"{f['id']} " + " ".join(f"{k}:{v:+.1f}" for k, v in (f.get("decades") or {}).items() if v is not None)
        for f in payload["factors"] if f.get("decades")), "",
        "## What this means", ""]
    tested = [f for f in payload["factors"] if f.get("tested") and f.get("annual_excess_pct") is not None]
    names = lambda fs: ", ".join(f["name"] for f in fs) or "none"  # noqa: E731
    works = [f for f in tested if f["verdict"] == "works"]
    both = [f for f in tested if (f.get("is_excess_pct") or 0) > 0 and f["annual_excess_pct"] > 0]
    oos_only = [f for f in tested if f["annual_excess_pct"] > 0 and (f.get("is_excess_pct") or 0) <= 0]
    lost = [f for f in tested if f["annual_excess_pct"] <= 0]
    wts = (payload.get("model") or {}).get("weights") or {}
    if works:
        L.append(f"- **Works (full bar passed):** {names(works)}.")
    else:
        L.append(f"- **Nothing clears the full bar.** No factor beat the market after costs in both 2010-18 and 2019-now AND "
                 f"survived the haircut for {proof['n_trials']} tests. Honest default for most of the money: the index (QQQ / SPY).")
    L += [f"- **Positive in both halves (weak but steady):** {names(both)}.",
          f"- **Helped only since 2019 (lost in 2010-18):** {names(oos_only)}: shown as evidence, not scored.",
          f"- **Lost to the market since 2019 after costs:** {names(lost)}.",
          f"- Today's ranking uses only factors computable from SEC data that were positive in 2010-18 (no peeking at 2019+): "
          f"{', '.join(f'{k} {v:.0%}' for k, v in wts.items()) or 'none, so no ranking'}.",
          "- Insider cluster buying and earnings drift have strong papers but no public return series: they need stock prices "
          "to be tested here; they appear as evidence on each pick only.", ""]
    if payload["ranks"]:
        L += ["## Today's ranking (SEC data only, NOT price-tested yet)", "",
              f"Score: profitability (gross profit / assets) from SEC filings, among {info.get('big_caps')} big US companies with data "
              "(financials left out). Levels are % from YOUR entry: buy within 3% of today's price, stop -12%, target +20%, "
              "about 6 months. Suggested size 4% each (a small satellite next to the index), low conviction.", "",
              "| # | Stock | Profitability | Other evidence | Price used |", "|---|---|---|---|---|"]
        for i, p in enumerate(payload["ranks"], 1):
            ev = p["evidence"]
            other = "; ".join(e["value"] for e in ev[1:])
            L.append(f"| {i} | {p['ticker']} ({p.get('name', '')}) | {ev[0]['value']} | {other} | {p.get('last_source') or 'none yet'} |")
        L += [""]
    t = payload.get("track") or {}
    L += ["## Track record", "", f"Every pick is logged in `research/stocks/picks_log.jsonl` ({t.get('logged', 0)} so far, since "
          f"{t.get('since') or '-'}), with the NQ futures close at the time as a benchmark; graded on stop / target / horizon once prices exist.", "",
          "## Getting real stock prices (switches the full single-stock tests on)", "",
          "1. A free Tiingo key added to the environment's network secrets for api.tiingo.com (the code already sends it): "
          "then run `python -m tools.stocks.prices --backfill` once (~9 h on the free plan) and the nightly does the rest.",
          "2. TradingView daily exports of the stocks (like the NQ1!/ES1! files in data/).",
          "3. NinjaTrader's free end-of-day data from the PC (bot-side code, later).", "",
          "Built and waiting for prices (tested on a synthetic market, tests/test_stocks.py): point-in-time universe from SEC float "
          f"records ({len(uni.get('members', {}))} companies 2009-2025), walk-forward single-stock tests of 7 signals with costs, "
          "deflated-Sharpe haircut, combined model, picks with ATR stops, track-record grading.", "",
          "## Honest caveats", "",
          "- The academic series are portfolios of ALL big US stocks, value-weighted; our own stock picks hold 10 names, so "
          "results will be noisier. Costs are estimates (Novy-Marx & Velikov 2016); taxes not in.",
          "- 2019-now is ~8 years dominated by mega-cap tech: a factor can come back (value did in 2022) or not.",
          "- The ranking's stop / target / horizon are risk rules, not tested levels: nothing about them has been backtested yet.",
          "- Profitability per stock is gross profit / assets (Novy-Marx); the French series sorts on operating profit / book "
          "equity: close siblings, not the same number.", "", "## Papers", ""]
    L += [f"- **{f['name']}**: {f.get('paper')}" for f in payload["factors"]]
    L += ["- Costs: Novy-Marx & Velikov (2016), A Taxonomy of Anomalies and Their Trading Costs, RFS 29(1)",
          "- Haircut: Bailey & Lopez de Prado (2014), The Deflated Sharpe Ratio, J. Portfolio Management 40(5)"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def write_report(payload: dict, lab: dict | None, uni: dict, prices_note: str, path=RESULT_MD):
    L = ["# Stock lab: what the proof says", "",
         f"Updated {payload['asof'][:16].replace('T', ' ')} UTC by `python -X utf8 tools/stocks/nightly.py`. Status: **{payload['status']}**.",
         "", "Research only. These are tested ideas, not advice; money you put in can be lost. Picks appear only when the tested "
         "model beat SPY after costs in BOTH the fit years (2010-18) and the unseen years (2019-now) and survived a "
         "multiple-testing haircut.", ""]
    if payload["status"] != "ok":
        L += ["## Why there are no numbers yet", "", f"- {payload.get('why_pending', '')}", f"- Prices: {prices_note}", "",
              "Everything else is built and tested on a synthetic market (tests/test_stocks.py): universe, SEC data, all signals, "
              "the walk-forward test, the haircut, the picks and the track record. The first night with prices fills this page.", ""]
    else:
        L += ["## Signals, out-of-sample (2019 to now, after costs)", "",
              "| Signal | Excess vs SPY / yr | vs QQQ / yr | vs avg big stock / yr | Hit rate vs SPY | Sharpe | Max DD | Turnover / rebalance | Haircut (DSR) | In-sample excess | Verdict |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for f in payload["factors"]:
            if not f.get("tested"):
                L.append(f"| {f['name']} | - | - | - | - | - | - | - | - | - | not tested: {f.get('note') or 'no data'} |")
                continue
            L.append(f"| {f['name']} | {f['annual_excess_pct']:+.1f}% | {f.get('excess_qqq_pct', 0):+.1f}% | "
                     f"{(f.get('excess_avg_stock_pct') or 0):+.1f}% | {100 * (f['hit_rate'] or 0):.0f}% | {f['sharpe']:.2f} | "
                     f"{f.get('max_dd_pct', 0):.0f}% | {f.get('turnover_pct', 0):.0f}% | {f.get('dsr', 0):.2f} | "
                     f"{(f.get('is_excess_pct') or 0):+.1f}% | **{f['verdict']}** |")
        c = (lab or {}).get("combo")
        L += [""]
        if c:
            o = c["oos"]
            L += ["## The combined model", "", f"Weights (fit on 2010-18 only): " + ", ".join(f"{k} {v:.0%}" for k, v in c["weights"].items()),
                  "", f"Out-of-sample: {o['annual_excess_spy_pct']:+.1f}%/yr vs SPY, {o['annual_excess_qqq_pct']:+.1f}%/yr vs QQQ, "
                  f"hit rate {100 * o['hit_rate_vs_spy']:.0f}%, Sharpe {o['sharpe']:.2f}, max drawdown {o['max_dd_pct']:.0f}% "
                  f"(SPY {o['spy_max_dd_pct']:.0f}%), {o['n_periods']} months, haircut DSR {c['dsr']:.2f}: **{c['verdict']}**.",
                  "Caution: which signals go in was decided with the out-of-sample years visible, so this line is not a clean "
                  "unseen test; the picks log below is.", ""]
        else:
            L += ["## The combined model", "", "No signal passed, so there is no model and no picks. Honest answer: buy the index (QQQ/SPY).", ""]
        if payload["ranks"]:
            L += ["## Today's picks", "", "| # | Stock | Buy zone | Stop | Target | Days | Conviction | Weight | Why |", "|---|---|---|---|---|---|---|---|---|"]
            for i, p in enumerate(payload["ranks"], 1):
                L.append(f"| {i} | {p['ticker']} | {p['buy_zone'][0]}-{p['buy_zone'][1]} | {p['stop']} | {p['target']} | "
                         f"{p['horizon_days']} | {p['conviction']} | {p['weight_pct']:.0f}% | {p['why']} |")
            L += ["", "Evidence per pick (signal values, SEC filing refs, dates) is in `tools/web_public/nq/hubs/stock_factors.json`.", ""]
        if lab:
            L += ["## By year (main variant, total return vs SPY)", ""]
            for sid, r in lab["runs"].items():
                prim = (r.get("variants") or {}).get("quintile") or (r.get("variants") or {}).get("all_flagged")
                if prim and prim.get("by_year"):
                    L.append(f"- **{sid}**: " + ", ".join(f"{y} {v['ret_pct']:+.0f}/{v['spy_pct']:+.0f}" for y, v in prim["by_year"].items()))
            L += [""]
    t = payload.get("track") or {}
    L += ["## Track record (every pick logged, graded on stop / target / 30 days)", "",
          f"Logged {t.get('logged', 0)}, open {t.get('open', 0)}, closed {t.get('closed', 0)}, winners {t.get('wins', 0)}, "
          f"average closed result {t.get('avg_result_pct')}%. Since {t.get('since') or '-'}. File: `research/stocks/picks_log.jsonl`.", "",
          "## How it is tested", "",
          "- Universe: the biggest US companies chosen point-in-time from SEC's own float records 2009-2025 "
          f"({len(uni.get('members', {}))} with a ticker, top {uni.get('per_year_depth')} per year); each month the top "
          "300 by market value (price x SEC shares) with a year of prices.",
          "- Rebalance monthly (weekly for the 1-week reversal), buy the top 20% equal-weight (decile run too and counted as a "
          "trial, never cherry-picked), 15 bps per side costs (10 commission/slippage + 5 spread).",
          "- Fit 2010-2018, judge 2019-now, plus every calendar year. Deflated Sharpe haircut for every variant tried.",
          "", "## Honest caveats", "",
          f"- Survivorship: {len(uni.get('no_ticker', []))} former big companies have no ticker anywhere we can read and are missing; "
          "foreign 20-F filers (ASML, AZN ...) file no float and are missing; a delisted stock with no final price keeps its last "
          "price (no delisting loss modelled). Tiingo's free plan caps symbols, so the pool is the top ~220 per year, not 500.",
          "- Costs are estimates; taxes are not in. Large caps only: the papers' effects are bigger in small caps.",
          "- Out-of-sample is ~8 years (~95 months): one regime (mega-cap tech) dominates it. Small n: a 'works' can still fail.",
          "- SEC fundamentals are used from the filing date (no look-ahead), but XBRL data before ~2011 is thin.",
          "", "## Papers", ""]
    from tools.stocks.signals import CITES
    L += [f"- **{k}**: {v}" for k, v in CITES.items()]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--fixture", action="store_true")
    ap.add_argument("--budget", type=int, default=int(os.environ.get("STOCKS_TIINGO_BUDGET", "12")))
    ap.add_argument("--out", default=OUT_JSON)
    a = ap.parse_args(argv)
    t0 = time.time()
    steps = {}
    from tools.stocks import universe
    if a.fixture:
        from tools.stocks import fixture, lab
        data = fixture.make()
        ev = lab.evaluate(data, log=log)
        ranks = lab.picks(data, ev)
        print(json.dumps({"fixture": True, "picks": [p["ticker"] for p in ranks],
                          "verdicts": {s: r.get("verdict") for s, r in ev["runs"].items()}}))
        return 0
    # 1. universe (rebuilt monthly)
    try:
        uni = universe.load()
        st = os.path.getmtime(cpath("universe.json")) if uni else 0
        if not uni or time.time() - st > 30 * 86400:
            uni = universe.build() if not a.no_fetch or not uni else uni
        steps["universe"] = f"{len(uni.get('members', {}))} members"
    except Exception as e:  # noqa: BLE001
        uni = universe.load() or {"members": {}}
        steps["universe"] = f"error {e}"[:120]
    tick = universe.BENCH + sorted(uni.get("members", {}))
    # 2. prices
    prices_note = "not fetched (--no-fetch)"
    if not a.no_fetch:
        ok, why = tiingo_ok()
        if ok:
            from tools.stocks import prices
            try:
                f = prices.fill_latest(tick)          # 1 batch request: today's bar for everyone
                r = prices.update(tick, max_requests=a.budget, time_limit=3300, log=log)   # missing / split / stale ones
                prices_note = f"Tiingo ok: {r['fetched']} downloaded, {r['left']} still to backfill, {f.get('added', 0)} latest bars"
            except Exception as e:  # noqa: BLE001
                prices_note = f"Tiingo error: {e}"[:160]
        else:
            prices_note = f"Tiingo not answering with data yet ({why})"
    steps["prices"] = prices_note
    # 3. SEC (new companies, a rotating refresh of 60 companies' facts, insider buys of the running quarter)
    if not a.no_fetch:
        try:
            from tools.stocks import sec_data
            mem = uni.get("members", {})
            for t, m in mem.items():
                sec_data.fetch_company(int(m["cik"]))
            rot = sorted(mem.items(), key=lambda kv: os.path.getmtime(cpath("sec", "facts", f"{kv[1]['cik']}.json.gz"))
                         if os.path.exists(cpath("sec", "facts", f"{kv[1]['cik']}.json.gz")) else 0)[:60]
            for t, m in rot:
                sec_data.fetch_company(int(m["cik"]), force=True)
            n = sec_data.fetch_insiders({int(m["cik"]) for m in mem.values()})
            rec = sec_data.recent_form4(mem)
            steps["sec"] = f"ok ({n} insider buy rows; {rec['buys']} new Form 4 buys since {rec['since']})"
        except Exception as e:  # noqa: BLE001
            steps["sec"] = f"error {e}"[:120]
    # 4. test + rank
    from tools.stocks import prices as P
    cov = P.coverage(tick)
    payload, lab_res = None, None
    if cov["with_prices"] >= 0.8 * len(tick) and os.path.exists(P._path("SPY")) and os.path.exists(P._path("QQQ")):
        try:
            from tools.stocks import lab
            data = lab.load_real()
            ev = lab.evaluate(data, log=log)
            lab_res = lab.strip_private(ev)
            ranks = lab.picks(data, ev)
            lab_res["picks"] = ranks
            write_json(os.path.join(RESEARCH, "lab_result.json"), lab_res, indent=1)
            asof = ev["asof"].date().isoformat()
            rows = add_picks(read_log(), ranks, asof)

            def px_of(t):
                import pandas as pd
                if t not in data.px.columns:
                    return None
                return pd.DataFrame({"close": data.px[t], "high": data.hi[t], "low": data.lo[t]}).dropna()
            rows = grade_log(rows, px_of)
            write_log(rows)
            payload = {"v": 1, "id": "stock_factors", "asof": _now().isoformat(), "status": "ok", "universe": ev["universe_n"],
                       "factors": lab.public_summary(ev), "ranks": ranks, "prices_asof": asof, "track": track(rows),
                       "combo": ({k: v for k, v in lab_res["combo"].items() if k in ("weights", "verdict", "dsr")} |
                                 {"oos_excess_spy_pct": lab_res["combo"]["oos"]["annual_excess_spy_pct"],
                                  "oos_excess_qqq_pct": lab_res["combo"]["oos"]["annual_excess_qqq_pct"]}) if lab_res.get("combo") else None,
                       "n_trials": ev["n_trials"], "cost_bps_per_side": lab_res["cost_bps_per_side"],
                       "note": "Research, not advice. Picks only exist when the combined model passed out-of-sample after costs."}
            steps["lab"] = f"ok: {len(ranks)} picks"
        except Exception as e:  # noqa: BLE001
            steps["lab"] = f"error {e.__class__.__name__}: {e}"[:160]
            traceback.print_exc()
    proof = info = None
    if payload is None:
        why = steps.get("lab") or f"prices for {cov['with_prices']} of {len(tick)} tickers so far ({prices_note})"
        old = read_json(a.out)
        if old and old.get("status") == "ok" and "error" in (steps.get("lab") or ""):
            payload = old                                     # keep the last good picks on a crash
        else:
            try:                                              # no prices: academic factor proof + SEC-only ranking
                from tools.stocks import factor_proof, sec_picks
                proof = factor_proof.run(log=log)
                write_json(os.path.join(RESEARCH, "factor_proof.json"), proof, indent=1)
                ranks, info = sec_picks.picks(uni.get("members", {}), proof, nq_last=nq_last(), use_nasdaq=not a.no_fetch)
                today = dt.date.today().isoformat()
                rows = add_picks(read_log(), ranks, today)
                write_log(rows)
                payload = {"v": 1, "id": "stock_factors", "asof": _now().isoformat(), "status": "pending_prices",
                           "universe": len(uni.get("members", {})), "factors": proof_factors(proof, info.get("weights", {})),
                           "ranks": ranks, "why_pending": why, "track": track(rows),
                           "model": {"weights": info.get("weights"), "big_caps": info.get("big_caps"), "rule": "weights = in-sample (2010-18) edge of factors computable from SEC data"},
                           "proof_source": proof["source"], "proof_latest_month": proof["latest_month"], "n_trials": proof["n_trials"],
                           "note": "Factor proof: Fama-French / AQR portfolios. Picks: SEC data only, NOT price-tested yet. Levels are % from your entry. Research, not advice."}
                steps["proof"] = f"ok: {sum(f['verdict'] == 'works' for f in payload['factors'])} works, {len(ranks)} SEC-only picks"
            except Exception as e:  # noqa: BLE001
                steps["proof"] = f"error {e.__class__.__name__}: {e}"[:160]
                traceback.print_exc()
                payload = pending_payload(len(uni.get("members", {})), why)
    payload["steps"] = steps
    payload["seconds"] = round(time.time() - t0)
    write_json(a.out, payload, indent=1)
    try:
        if proof is not None and payload.get("status") == "pending_prices":
            write_proof_report(payload, proof, info or {}, uni, prices_note)
        else:
            write_report(payload, lab_res, uni, prices_note)
    except Exception as e:  # noqa: BLE001
        log(f"report: {e}")
    print(json.dumps({"status": payload["status"], "ranks": len(payload["ranks"]), "steps": steps}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
