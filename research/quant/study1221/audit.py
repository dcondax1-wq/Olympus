"""Step 1: data audit -> audit.json + audit.md (series, span, rows, gaps, quirks). Paper research only."""
from __future__ import annotations

import glob
import json
import os

import numpy as np
import pandas as pd

from common import DATA, ROOT, HERE, H

QUIRKS = {
    "NQ": "additively back-adjusted (NQ_rolls.json): % of price needs true_levels; after 2026-10-16 rows are MNQ from the PC (MNQ wicks, 5.5x volume)",
    "ES": "starts 2025-04-14 only; 2026-10-19..22 missing; after 2026-10-16 PC rows",
    "GEX_1d": "SqueezeMetrics GEX + DIX, published after the close (use D-1); last 10 days can be revised",
    "VIX_1d": "CBOE, close used at D-1",
    "VXN_1d": "CBOE Nasdaq-100 vol, close used at D-1",
    "CBOE_vol_1d": "VIX9D, VIX3M, VVIX, SKEW full; VIX1D only from 2023 (NaN before)",
}


def bars(sym, tf):
    p = os.path.join(DATA, f"{sym}_{tf}.csv")
    df = pd.read_csv(p, usecols=["time"])
    t = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    step = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "1d": 86400}[tf]
    dt = df["time"].diff().dropna()
    dup = int(df["time"].duplicated().sum())
    days = pd.Series(t.dt.date.unique())
    bdays = pd.bdate_range(days.min(), days.max())
    miss = len(set(bdays.date) - set(days)) if tf != "1d" else len(set(bdays.date) - set(pd.to_datetime(df["time"], unit="s").dt.date))
    # gaps longer than 1 day inside the week (exclude weekend + daily maintenance)
    big = int((dt > 3 * 86400).sum()) if tf != "1d" else int((dt > 4 * 86400).sum())
    return {"series": f"{sym}_{tf}", "first": str(t.min().date()), "last": str(t.max().date()), "rows": int(len(df)),
            "missing_weekdays": miss, "gaps_gt_3d": big, "dup_stamps": dup, "bad_step": int((dt % step != 0).sum()),
            "quirks": QUIRKS.get(sym, "")}


def ctx(name):
    df = pd.read_csv(os.path.join(DATA, f"{name}_1d.csv"))
    c = df.columns[0]
    dd = pd.to_datetime(df[c])
    bd = pd.bdate_range(dd.min(), dd.max())
    miss = len(set(bd.date) - set(dd.dt.date))
    nan = {k: int(v) for k, v in df.isna().sum().items() if v}
    return {"series": name, "first": str(dd.min().date()), "last": str(dd.max().date()), "rows": int(len(df)),
            "missing_weekdays": miss, "gaps_gt_3d": int((dd.diff().dt.days > 4).sum()), "dup_stamps": int(dd.duplicated().sum()),
            "bad_step": 0, "quirks": QUIRKS.get(name, "") + (f"; NaN {nan}" if nan else "")}


def main():
    rows = []
    for sym, tfs in (("NQ", ["1m", "5m", "15m", "1h", "1d"]), ("ES", ["5m", "15m", "1h", "1d"])):
        for tf in tfs:
            r = bars(sym, tf)
            if sym == "NQ" and tf == "1m":
                r["quirks"] = "1-minute only from 2025-12-29 (2021-25 has no 1m: LIT 2021-25 runs on 5m)"
            rows.append(r)
    for n in ("GEX", "VIX", "VXN", "CBOE_vol"):
        rows.append(ctx(n))
    c = json.load(open(os.path.join(DATA, "cot", "nq_tff.json")))["rows"]
    rows.append({"series": "COT TFF (NQ)", "first": c[0]["date"], "last": c[-1]["date"], "rows": len(c), "missing_weekdays": None,
                 "gaps_gt_3d": None, "dup_stamps": 0, "bad_step": 0,
                 "quirks": "weekly as-of Tuesday, released Friday: usable from Monday; starts 2023-10 (no 2021-23)"})
    rates = json.load(open(os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "rates.json")))
    rows.append({"series": "US Treasury par curve", "first": rates["curve"][0][0], "last": rates["curve"][-1][0],
                 "rows": len(rates["curve"]), "missing_weekdays": None, "gaps_gt_3d": None, "dup_stamps": 0, "bad_step": 0,
                 "quirks": "only the last ~12 months are stored (hub rates.json); not a full history"})
    ev = pd.read_csv(os.path.join(DATA, "news", "events.csv"))
    rows.append({"series": "events.csv (CPI/NFP/PPI/FOMC)", "first": ev["date"].min(), "last": ev["date"].max(), "rows": len(ev),
                 "missing_weekdays": None, "gaps_gt_3d": None, "dup_stamps": int(ev.duplicated().sum()), "bad_step": 0,
                 "quirks": "CPI/NFP only from 2023-09 here; the complete bar-verified calendar is research/quant/events/calendar_verified.csv"})
    ec = json.load(open(os.path.join(DATA, "econ_calendar.json")))
    rows.append({"series": "econ_calendar.json", "first": ec.get("from"), "last": ec.get("to"), "rows": None, "missing_weekdays": None,
                 "gaps_gt_3d": None, "dup_stamps": 0, "bad_step": 0, "quirks": "a 2-week forward calendar, not history"})
    sc = json.load(open(os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "scores.json")))["days"]
    rows.append({"series": "hub grade history (scores.json)", "first": sc[0]["day"], "last": sc[-1]["day"], "rows": len(sc),
                 "missing_weekdays": None, "gaps_gt_3d": None, "dup_stamps": 0, "bad_step": 0,
                 "quirks": "6 graded days: far below any test floor (n >= 60)"})
    pcd = glob.glob(os.path.join(DATA, "pc_days", "*"))
    rows.append({"series": "data/pc_days (PC order flow)", "first": None, "last": None, "rows": len(pcd), "missing_weekdays": None,
                 "gaps_gt_3d": None, "dup_stamps": 0, "bad_step": 0,
                 "quirks": "NOT in the cloud repo (private PC data; built nightly on the PC by engine/of1m.py)"})
    # daily NQ sanity: biggest abs returns, zero-range days
    d = H.load_bars("NQ", "1d")
    zr = int(((d["high"] - d["low"]) <= 0).sum())
    rows[4]["quirks"] += f"; zero-range days {zr}; built from 1h after 2026-10-16"
    json.dump(rows, open(os.path.join(HERE, "audit.json"), "w"), indent=1)
    cols = ["series", "first", "last", "rows", "missing_weekdays", "gaps_gt_3d", "dup_stamps", "quirks"]
    md = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for r in rows:
        md += "| " + " | ".join("" if r.get(c) is None else str(r.get(c)) for c in cols) + " |\n"
    open(os.path.join(HERE, "audit.md"), "w").write(md)
    print(md)


if __name__ == "__main__":
    main()
