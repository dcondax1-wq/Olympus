"""THE ONE COMMAND (PREREG.md): takes the price files, checks them, runs both tests, ends with a short table and a verdict. Paper only.

    python -X utf8 research/markets1229/run.py <files, folders or zips>          (nothing named = data/markets_in/ and the export's data/nt_hist_gc, _cl)
    --out FILE.json   other place for the numbers      --quick   40 shuffles instead of 500 / 400 (a try, not a verdict)"""
import argparse
import json
import os
import sys
import tempfile
import time

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(os.path.dirname(HERE))
import day as D  # noqa: E402
import imp as I  # noqa: E402
import trend as T  # noqa: E402
from specs import ALL, BY, DAY  # noqa: E402

TEN = [m.key for m in ALL if m.key not in ("NQ", "ES")]


def own(k):
    f = pd.read_csv(os.path.join(ROOT, "data", f"{k}_1d.csv")); f.index = pd.to_datetime(f["time"], unit="s"); return f[["open", "high", "low", "close", "volume"]].astype(float)


def day_tests(minute, quick, pool=True):
    nq = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")); jobs = []
    for k in ("GC", "CL"):
        if k in minute:
            fl = D.floor_of(minute[k], DAY[k], nq); jobs += [(minute[k], DAY[k], fl if r == "noise" else 0., r, 40 if quick else 400) for r in ("noise", "orb")]
    if not jobs: return []
    if not pool: return D.verdicts([D.one(j) for j in jobs])
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(min(4, len(jobs))) as ex: return D.verdicts(list(ex.map(D.one, jobs)))


def run(paths, out=None, quick=False, use_own=True, pool=True, log=print):
    with tempfile.TemporaryDirectory() as work: X = I.load(paths, work)
    log("\n1. THE FILES")
    for ok, n, t in X["notes"]: log(f"  {'ok ' if ok else 'BAD'} {n}: {t}")
    good = {k: f for k, f in X["daily"].items() if X["adjusted"][k] in ("adjusted", "assumed adjusted")}; res = dict(made=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), quick=quick, files=[f"{n}: {t}" for _, n, t in X["notes"]])
    unclear = [k for k in X["daily"] if X["adjusted"][k] == "unclear"]; raw = [k for k in X["daily"] if X["adjusted"][k] == "raw"]
    if use_own:
        for k in ("NQ", "ES"):
            if k not in X["daily"]: good[k] = own(k); log(f"  ok  {BY[k].name}: our own file is used, {good[k].index[0].date()} to {good[k].index[-1].date()}")
    miss = [k for k in TEN if k not in X["daily"]]
    if X["daily"] or not X["minute"]:
        if miss: log("  MISSING day charts: " + ", ".join(f"{BY[k].tv} ({BY[k].name})" for k in miss))
        for k in raw: log(f"  LEFT OUT {BY[k].name}: B-ADJ was off, the rolls make false jumps. Export {BY[k].tv} again with B-ADJ on")
        for k in unclear: log(f"  LEFT OUT {BY[k].name}: cannot see whether B-ADJ was on. Export {BY[k].tv} once with it on and once with it off, drop both")
    for k in ("GC", "CL"):
        if k not in X["minute"]: log(f"  MISSING minute bars: {DAY[k]['sym']} ##-## ({BY[k].name}) from NinjaTrader")
    res["missing"] = dict(daily=miss, raw=raw, unclear=unclear, minute=[k for k in ("GC", "CL") if k not in X["minute"]])
    lines = []
    if X["daily"]:
        data = good if set(good) - {"NQ", "ES"} else {k: X["daily"][k] for k in X["daily"]}; look = data is not good
        P = T.Panel(data); A = T.judge(P, n_twins=40 if quick else 500); res["A1"] = A
        log("\n2. SLOW TREND, HELD FOR WEEKS (own money, on paper)" + ("  ** LOOK ONLY: B-ADJ was off, these numbers are wrong **" if look else ""))
        if look: A["verdict"] = "NOT ENOUGH DATA"; A["why"] = ["the files have false jumps at every roll (B-ADJ was off)"]
        if P.start is not None:
            A2 = res["A2"] = T.judge(P, "A2"); M = res["money"] = T.money(P)
            log(f"  {A['n_markets']} markets, tested {A['first']} to {A['last']} ({A['years']} years), after costs, in % of the money at a 10% yearly swing:")
            log(f"  {'':16}{'a year':>8}{'sure? (t)':>11}{'worst drop':>12}")
            log(f"  {'trend 1/3/12 m':16}{A['stats']['year']:>7}%{A['stats']['t']:>11}{A['worst_drop_pct']:>11}%"); log(f"  {'  last 10 years':16}{A['last_10_years']['year']:>7}%{A['last_10_years']['t']:>11}"); log(f"  {'  costs x 3':16}{A['stats_3x_costs']['year']:>7}%{A['stats_3x_costs']['t']:>11}")
            log(f"  {'20/55 breakout':16}{A2['stats']['year']:>7}%{A2['stats']['t']:>11}{A2['worst_drop_pct']:>11}%   (second opinion only)")
            log("  by decade: " + ", ".join(f"{d} {v['year']:+}% ({v['markets']:.0f} mkts)" for d, v in A["decades"].items())); log("  by market, % a year: " + ", ".join(f"{BY[k].name} {v:+}" for k, v in A["by_market"].items()))
            log(f"\n  In dollars, whole micro contracts, last {M['years']} years (what really fits):"); log(f"  {'account':>9}{'markets held':>14}{'middle month':>14}{'worst month':>13}{'worst drop':>12}{'losing months':>15}   today")
            for r in M["rows"]:
                if r["swing"] == T.TARGET and r["money"] <= 100000: log(f"  ${r['money']:>8,}{r['markets_held']:>14}{r['middle_month']:>+14,}{r['worst_month']:>+13,}{r['worst_drop']:>+12,}{r['losing_months']:>14}%   " + (", ".join(f"{n:+d} {BY[k].micro}" for k, n in r["today"].items()) or "nothing fits"))
            log(f"  Smallest honest size: " + (f"${M['honest']:,}" if M["honest"] else "none up to $500,000 with these files") + " (a smaller account holds a few leftovers, not this strategy)")
        lines.append(f"SLOW TREND: {A['verdict']}" + (". " + "; ".join(A["why"]) if A["why"] else ". Every line of the test is met: worth trading on PAPER"))
    if X["minute"]:
        R = res["B"] = day_tests(X["minute"], quick, pool)
        if R:
            log("\n3. GOLD AND OIL BY DAY (1 micro, flat the same day, middle fills: 4 ticks worse in, 2 out)"); log(f"  {'':24}{'trades':>7}" + "".join(f"{n:>14}" for n, *_ in D.SP) + f"{'all, best fills':>17}{'all, worst':>12}{'luck p':>8}")
            for r in R:
                t = r["fills"].get("4/2", {}); c = lambda f, n: f"{r['fills'][f][n]['net']:+,}" if n in r["fills"].get(f, {}) else "-"
                log(f"  {r['market'] + ' ' + {'noise': 'noise area', 'orb': 'opening range'}[r['rule']]:24}{t.get('all', {}).get('trades', 0):>7}" + "".join(f"{c('4/2', n):>14}" for n, *_ in D.SP) + f"{c('1/1', 'all'):>17}{c('8/4', 'all'):>12}{r['twins']['p']:>8}")
                lines.append(f"{r['sym']} {({'noise': 'noise area', 'orb': 'opening range'})[r['rule']]}: {r['verdict']}" + (". " + "; ".join(r["why"]) if r["why"] else ""))
        else: lines.append("GOLD AND OIL BY DAY: no gold or crude minute file")
    log("\nVERDICT" + ("  (--quick: a try, not a verdict)" if quick else ""))
    for x in lines or ["NOTHING TO TEST: no usable price file"]: log("  " + x)
    log("  Paper only. Past prices, no promise. Nothing was switched on.")
    res["verdict"] = lines
    if X["private"] and out:                 # Databento's terms: nothing derived from their data may be passed on, and this repo is public
        out = os.path.join(HERE, "_work", "private", os.path.basename(out)); log("  Databento data was used: the numbers stay on this machine (their terms), do not commit or publish them")
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); json.dump(res, open(out, "w", encoding="utf-8"), indent=1, default=float); log(f"  numbers: {os.path.relpath(out, ROOT)}")
    return res


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("paths", nargs="*"); a.add_argument("--out", default=os.path.join(HERE, "results", "latest.json")); a.add_argument("--quick", action="store_true"); a = a.parse_args()
    paths = a.paths or [os.path.join(ROOT, "data", "markets_in")] + [d for d in (os.path.join(ROOT, "data", "nt_hist_" + r) for r in ("gc", "cl")) if os.path.isdir(d)]
    r = run(paths, a.out, a.quick); sys.exit(0 if r["verdict"] else 2)
