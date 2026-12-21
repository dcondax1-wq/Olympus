"""One command for every new market the moment its TradingView files are in data/tv_exports/ (paper research only).

    python -X utf8 research/quant/beyond1221/run_markets.py            # import + test every market that has files
    python -X utf8 research/quant/beyond1221/run_markets.py --no-import

Per market (MGC gold, MCL crude, M6E euro, M2K Russell, MYM Dow, 10Y note):
  1. import: tools/quant/import_markets.py data/tv_exports (finds the rolls, back-adjusts, writes data/<DATA>_*.csv)
  2. LIT / ATLAS / native rules: tools/quant/markets_run.run (pre-registered in research/quant/markets/PREREG.md, n = 43)
  3. F7-style: VIX1D/VIX top third -> long at the 18:00 open, stop 0.5 x ATR14, out at the market's cash open (n = 9 family)
  4. Turn-of-month long (last day + first 3, cash open -> flat time, stop 0.5 x ATR14) (paper-lead check, n = 18)
Writes research/quant/beyond1221/markets_<DATA>.json and prints one line per rule. Nothing is tuned; no data = says so.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, ROOT]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import tests as T  # noqa: E402
from tools.quant import instruments as I  # noqa: E402
from tools.quant import markets_run as MR  # noqa: E402

H = T.H


def f7_style(sym):
    d = T.daily()
    q = d["vix1d_vix"].rolling(250, min_periods=60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)
    atr = T.atr14(sym)
    b = H.load_bars(sym, "5m")
    r0 = H.rth_of(sym)[0]
    first = b[b["mod"] >= 18 * 60].groupby("day")["t"].min()
    opens = b[b["mod"] == r0].groupby("day")["t"].min()
    rows = [{"time": int(first[day]), "side": 1, "stop_pts": 0.5 * atr[day], "exit_time": int(opens[day])}
            for day, v in q.items() if np.isfinite(v) and v >= 2 / 3 and np.isfinite(atr.get(day, np.nan))
            and day in first.index and day in opens.index]
    return pd.DataFrame(rows)


def tom(sym):
    b = H.load_bars(sym, "5m")
    r0 = H.rth_of(sym)[0]
    days = sorted(set(b[b["mod"] == r0]["day"]))
    by_m = {}
    for d in days:
        by_m.setdefault((d.year, d.month), []).append(d)
    ms = sorted(by_m)
    pick = []
    for i in range(len(ms) - 1):
        pick += [by_m[ms[i]][-1]] + by_m[ms[i + 1]][:3]
    atr = T.atr14(sym)
    hh = lambda m: f"{m // 60:02d}:{m % 60:02d}"
    return pd.DataFrame([{"time": T.et(d, hh(r0)), "side": 1, "stop_pts": 0.5 * atr[d], "exit_time": T.et(d, hh(H.flat_mod(sym)))}
                         for d in pick if np.isfinite(atr.get(d, np.nan))])


def short(r):
    s = {x["period"]: x for x in r.get("stats", [])}
    cells = " | ".join(f"{p[:10]} {v['trades']}tr PF {v['PF']} ${v['net$']:+,.0f}" for p, v in s.items() if p != "ALL")
    return f"{cells} | p {r['placebo_dir']['p']}/{r['placebo_time']['p']} DSR {r['dsr'].get('dsr')} -> " + \
        ("SURVIVOR" if r.get("survivor") else "rejected")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--no-import" not in argv:
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "quant", "import_markets.py"),
                        os.path.join(ROOT, "data", "tv_exports")], cwd=ROOT)
    todo = [s for s in MR.MARKETS if MR.has_data(s)]
    if not todo:
        print("No new-market data yet: put the TradingView files in data/tv_exports/ (research/quant/beyond1221/EXPORTS.md).")
        return 0
    for sym in todo:
        print(f"\n===== {sym}")
        out = {"sym": sym}
        try:
            out["prereg_markets"] = MR.run(sym)
        except Exception as e:  # noqa: BLE001
            out["prereg_markets"] = {"error": str(e)}
            print("markets_run failed:", e)
        if True:  # every market, Treasuries too (research only)
            for key, fn, n in (("f7_style", f7_style, 9), ("tom", tom, 18)):
                try:
                    r = T.score(f"{key}_{I.get(sym).data}", key, fn(sym), sym, n)
                    out[key] = r
                    print(f"{sym} {key:9s}", short(r) if r.get("stats") else "no trades")
                except Exception as e:  # noqa: BLE001
                    out[key] = {"error": str(e)}
                    print(f"{sym} {key} failed:", e)
        with open(os.path.join(HERE, f"markets_{I.get(sym).data}.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
