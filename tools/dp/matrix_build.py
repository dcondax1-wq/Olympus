#!/usr/bin/env python3
"""Intelligence Matrix builder (dp-research 2026-12-14, docs/DATAPORT.md): the heatmaps of the Data Port, from the repo only.

    python tools/dp/matrix_build.py            # writes tools/web_public/renaissance/dp/data/matrix.json
    python tools/dp/matrix_build.py --check    # exit 1 when the file is not what this script writes now

Matrices (every cell carries n, units, dates and the records behind it; a cell with no records is MISSING, never 0):
  1. strategy x regime: LIT + the three ATLAS members x the prior session's VIX close band (< 15 / 15-20 / 20-25 / 25+, the bands of
     research/litvix/DESIGN.md), from the WAVE 1211 shared trade ledgers (research/wave1211/lit-autopsy/ledger_*.csv,
     atlas-ema / atlas-macd / atlas-ny ledger): R, $ (each study's own sizing, costs in), session, VIX = prior daily close.
  2. strategy x session: the same trades by the session the ledger tags (london / ny_am / ny_pm ...).
  3. research x period: every stored backtest (research/runs/*.json "years") by research family x market year: median PF, share of
     runs with net > 0, runs with trades that year.
  4. execution quality: ONLY the aggregates the site already publishes (tools/web_public/trading/leaks.json): $ by leak bucket.
  5. data coverage: every data file under data/ (first column only: dates, never prices) x year: distinct dates with rows.
Low sample = fewer than LOW trades / runs / days (marked, not hidden). Colour is an association in past records, not proof.
"""
from __future__ import annotations

import csv
import datetime as dt
import glob
import gzip
import json
import re
import os
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (str(ROOT), str(ROOT / "tools"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import common as C  # noqa: E402
import genome_build as G  # noqa: E402  (shared readers: runs, families)
import archive_build as A  # noqa: E402

NAME = "matrix"
W = ROOT / "research" / "wave1211"
LEDGERS = [  # (strategy label, member key, files, sizing basis as its DESIGN.md states it)
    ("LIT", "lit", ["lit-autopsy/ledger_2021_25.csv", "lit-autopsy/ledger_12m.csv"],
     "LIT size rule ($800 risk to a 20-pt stop), costs in: research/wave1211/lit-autopsy/DESIGN.md; 1m entries from 2025-12-29, 5m before"),
    ("ATLAS EMA", "EMA", ["atlas-ema/ledger.csv.gz"], "$500 risk a trade, backtest costs: research/wave1211/atlas-ema/DESIGN.md"),
    ("ATLAS MACD", "macd_sweep", ["atlas-macd/ledger.csv"], "$500 risk a trade (live member size): research/wave1211/atlas-macd/DESIGN.md"),
    ("ATLAS NY reclaim", "NY_RECLAIM", ["atlas-ny/ledger.csv.gz"], "$500 risk a trade (usd500): research/wave1211/atlas-ny/DESIGN.md"),
]
BANDS = [("lt15", "VIX < 15", None, 15.0), ("15_20", "15-20", 15.0, 20.0), ("20_25", "20-25", 20.0, 25.0), ("ge25", "25+", 25.0, None)]
SESS_ORDER = ["asia", "london", "ny_am", "ny_pm"]
SESS_NAME = {"asia": "Asia", "london": "London", "ny_am": "NY AM", "ny_pm": "NY PM"}
PERIODS = [("all", "All years"), ("2026", "2026"), ("2021-25", "2021-25")]
LOW = 20
SHOW = 8                        # research cells list their 8 strongest + 8 weakest runs (every run is in the Research Genome)
LEAKS = ROOT / "tools" / "web_public" / "trading" / "leaks.json"
DATA = ROOT / "data"
YEARS = ["2021", "2022", "2023", "2024", "2025", "2026"]
CAUTION = "Colour shows an association in past records, not proof that the column causes the result."


def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if v != v else v


def read_csv(rel):
    p = W / rel
    if not p.exists():
        return []
    op = gzip.open if str(p).endswith(".gz") else open
    with op(p, "rt", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def band_of(v):
    if v is None:
        return None
    for k, _lab, lo, hi in BANDS:
        if (lo is None or v >= lo) and (hi is None or v < hi):
            return k
    return None


def trades():
    out, srcs, basis = [], [], {}
    for label, member, files, why in LEDGERS:
        seen = set()
        for rel in files:
            rows = read_csv(rel)
            if rows:
                srcs.append("research/wave1211/" + rel)
            for r in rows:
                rid = r.get("id") or ""
                if rid in seen:
                    continue
                seen.add(rid)
                t = (r.get("entry_t") or "")[:16]
                usd, R = fnum(r.get("usd")), fnum(r.get("R"))
                if not t or usd is None or R is None:
                    continue
                vix = fnum(r.get("vix"))
                side = str(r.get("side") or "").strip().lower()
                out.append({"s": label, "t": t, "d": "L" if side in ("long", "1", "+1", "buy") else ("S" if side in ("short", "-1", "sell") else ""), "r": round(R, 3), "u": round(usd, 2),
                            "v": round(vix, 2) if vix is not None else None, "b": band_of(vix), "se": r.get("session") or "",
                            "x": (r.get("exit_kind") or "").lower()[:6]})
        basis[label] = why
    out.sort(key=lambda x: (x["s"], x["t"]))
    return out, srcs, basis


def agg(rows):
    if not rows:
        return None
    n = len(rows)
    wins = [x["u"] for x in rows if x["u"] > 0]
    loss = [x["u"] for x in rows if x["u"] < 0]
    gw, gl = sum(wins), -sum(loss)
    return {"n": n, "win": round(100.0 * len(wins) / n, 1), "pf": round(gw / gl, 2) if gl > 0 else None, "net": round(sum(x["u"] for x in rows)),
            "avg_r": round(sum(x["r"] for x in rows) / n, 3), "first": rows[0]["t"][:10], "last": rows[-1]["t"][:10], "low": n < LOW}


def in_period(t, per):
    y = t[:4]
    return per == "all" or (per == "2026" and y == "2026") or (per == "2021-25" and "2021" <= y <= "2025")


def trade_matrix(tr, key, cols):
    strategies = [x[0] for x in LEDGERS if any(t["s"] == x[0] for t in tr)]
    cells = {}
    for per, _ in PERIODS:
        grid = []
        for s in strategies:
            row = []
            for c in cols:
                rows = [t for t in tr if t["s"] == s and t[key] == c and in_period(t["t"], per)]
                row.append(agg(rows))
            grid.append(row)
        cells[per] = grid
    return strategies, cells


# ------------------------------------------------------------------------------------------------ research x market year
def research_matrix():
    runs = G.read_runs()
    rows = []
    fams = {}
    for r in runs:
        y = r.get("years") or {}
        rec = {"id": r["id"], "f": G.fam_name(A.family_of(r)), "st": r.get("status") or "info", "y": []}
        for yr in YEARS:
            v = y.get(yr) if isinstance(y.get(yr), dict) else None
            rec["y"].append([A._num(v.get("n"), 0), A._num(v.get("net"), 0), A._num(v.get("pf"), 2)] if v and v.get("n") else None)
        if not G.safe(rec):
            continue
        rows.append(rec)
        fams[rec["f"]] = fams.get(rec["f"], 0) + 1
    order = sorted(fams, key=lambda f: (-fams[f], f))
    cells = []
    for f in order:
        row = []
        for k, _yr in enumerate(YEARS):
            vals = [r["y"][k] for r in rows if r["f"] == f and r["y"][k]]
            if not vals:
                row.append(None)
                continue
            pfs = [v[2] for v in vals if v[2] is not None]
            recs = sorted(([r["id"]] + r["y"][k] for r in rows if r["f"] == f and r["y"][k]), key=lambda x: (-(x[2] or 0), x[0]))
            pick = recs if len(recs) <= 2 * SHOW else recs[:SHOW] + recs[-SHOW:]
            row.append({"n": len(vals), "med_pf": round(statistics.median(pfs), 2) if pfs else None,
                        "pos": round(100.0 * sum(1 for v in vals if (v[1] or 0) > 0) / len(vals), 1),
                        "trades": sum(v[0] or 0 for v in vals), "low": len(vals) < 5, "recs": pick, "shown": len(pick)})
        cells.append(row)
    built = sorted(str(r.get("built") or "")[:10] for r in runs if r.get("built"))
    return {"rows": order, "rows_n": [fams[f] for f in order], "cols": YEARS, "cells": cells,
            "built": [built[0], built[-1]] if built else None}


# ------------------------------------------------------------------------------------------------ execution (published aggregates only)
def execution_matrix():
    d = G.load_json(LEAKS, None)
    if not isinstance(d, dict):
        return None
    wk = d.get("week_buckets") or {}
    top = (d.get("since_live") or {}).get("top") or []
    buckets = sorted(set(wk) | {x.get("bucket") for x in top if x.get("bucket")})
    cells = []
    for b in buckets:
        tops = [x for x in top if x.get("bucket") == b]
        cells.append([{"usd": round(float(wk[b]), 2)} if b in wk else None,
                      {"usd": round(float(tops[0]["usd"]), 2), "day": tops[0].get("day")} if tops else None])
    sl = d.get("since_live") or {}
    return {"rows": buckets, "cols": ["week of " + str(d.get("week") or "?"), "largest since live"], "cells": cells,
            "totals": {"week_leaked": d.get("week_leaked"), "week_windfall": d.get("week_windfall"), "week_net": d.get("week_net"),
                       "live_leaked": sl.get("leaked"), "live_windfall": sl.get("windfall"), "live_net": sl.get("net")},
            "line": d.get("line") or "", "made": d.get("made") or "", "method": d.get("src") or "", "src": "tools/web_public/trading/leaks.json"}


# ------------------------------------------------------------------------------------------------ data coverage (dates only)
try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:  # noqa: BLE001
    ET = dt.timezone(dt.timedelta(hours=-5))


def day_of(v):
    v = v.strip()
    if v.isdigit() and 9 <= len(v) <= 11:
        return dt.datetime.fromtimestamp(int(v), ET).strftime("%Y-%m-%d")
    return v[:10] if len(v) >= 10 and v[4] == "-" else ""


def coverage_matrix():
    files = sorted(glob.glob(str(DATA / "*.csv"))) + sorted(glob.glob(str(DATA / "news" / "*.csv")))
    rows, cells, meta = [], [], []
    for p in files:
        name = os.path.relpath(p, ROOT).replace(os.sep, "/")
        days, nrows = {}, {}
        first = last = ""
        try:
            with open(p, encoding="utf-8", newline="") as fh:
                head = fh.readline()
                for line in fh:
                    d = day_of(line.split(",", 1)[0])
                    if not d:
                        continue
                    y = d[:4]
                    days.setdefault(y, set()).add(d)
                    nrows[y] = nrows.get(y, 0) + 1
                    first = first or d
                    last = d
        except (OSError, UnicodeDecodeError):
            continue
        if not nrows:
            continue
        base = os.path.basename(p)
        kind = base.rsplit("_", 1)[-1].replace(".csv", "") if "_" in base else "events"
        src = next((s for rx, s in A.DATA_SOURCES if __import__("re").search(rx, base)), "saved in data/")
        rows.append(name)
        meta.append({"file": name, "kind": kind, "first": first, "last": last, "rows": sum(nrows.values()), "source": src,
                     "cols": [c for c in head.strip().split(",")[:8] if c]})
        row = []
        earlier = [y for y in days if y < YEARS[0]]
        row.append({"days": sum(len(days[y]) for y in earlier), "rows": sum(nrows[y] for y in earlier),
                    "first": min(min(days[y]) for y in earlier), "last": max(max(days[y]) for y in earlier)} if earlier else None)
        for y in YEARS:
            row.append({"days": len(days[y]), "rows": nrows[y], "first": min(days[y]), "last": max(days[y])} if y in days else None)
        later = [y for y in days if y > YEARS[-1]]
        row.append({"days": sum(len(days[y]) for y in later), "rows": sum(nrows[y] for y in later),
                    "first": min(min(days[y]) for y in later), "last": max(max(days[y]) for y in later)} if later else None)
        cells.append(row)
    return {"rows": rows, "cols": ["earlier"] + YEARS + ["later"], "cells": cells, "files": meta}


# ------------------------------------------------------------------------------------------------ build
def build():
    tr, srcs, basis = trades()
    bands = [b[0] for b in BANDS]
    strat_v, cells_v = trade_matrix(tr, "b", bands)
    sess = [s for s in SESS_ORDER if any(t["se"] == s for t in tr)] + sorted({t["se"] for t in tr if t["se"] and t["se"] not in SESS_ORDER})
    strat_s, cells_s = trade_matrix(tr, "se", sess)
    no_vix = sum(1 for t in tr if t["b"] is None)
    res = research_matrix()
    ex = execution_matrix()
    cov = coverage_matrix()
    dates = [t["t"][:10] for t in tr] + ([res["built"][1]] if res.get("built") else []) + [f["last"] for f in cov["files"] if f["last"] <= "2026-12-31"]
    if ex and ex.get("made"):
        dates.append(str(ex["made"])[:10])
    nq0 = min((f["first"] for f in cov["files"] if re.match(r"data/NQ_(1d|15m|1h)\.csv$", f["file"])), default="")
    part = {nq0[:4]: f"{nq0[:4]}*"} if nq0[5:7] > "01" else {}
    part_how = (f" *{nq0[:4]} is a part year: the NQ files start {nq0}." if part else "")
    calc_trade = ("n = trades in the cell; win % = trades with $ > 0 / n; PF = sum of winning $ / |sum of losing $|; net $ = sum of $; "
                  "avg R = mean R. $ = each study's own sizing with costs (see basis); R is size-free, so compare strategies in R.")
    doc = {"v": 1, "asof": max(dates) if dates else "", "low": LOW, "caution": CAUTION,
           "src": srcs + ["research/runs/*.json", "tools/web_public/trading/leaks.json", "data/*.csv", "research/litvix/DESIGN.md"],
           "periods": [{"id": k, "label": v} for k, v in PERIODS],
           "trades": tr, "basis": basis, "no_vix": no_vix,
           "matrices": [
               {"id": "regime", "title": "Strategy × regime", "sub": "prior session's VIX close band", "rows": strat_v,
                "cols": [{"id": b[0], "label": b[1]} for b in BANDS], "key": "b", "cells": cells_v, "unit": "trades",
                "metrics": ["net", "pf", "avg_r", "win", "n"], "calc": calc_trade,
                "how": "VIX band = the prior session's VIX close (data/VIX_1d.csv) as the ledger records it; bands of research/litvix/DESIGN.md."},
               {"id": "session", "title": "Strategy × session", "sub": "the session each ledger tags the entry with", "rows": strat_s,
                "cols": [{"id": s, "label": SESS_NAME.get(s, s)} for s in sess], "key": "se", "cells": cells_s, "unit": "trades",
                "metrics": ["net", "pf", "avg_r", "win", "n"], "calc": calc_trade,
                "how": "Session = the ledger's own tag (ET clock). A blank cell = no trade recorded there, often by the member's own design."},
               {"id": "research", "title": "Research × market year", "sub": "every stored backtest by family and the year it traded",
                "rows": res["rows"], "rows_n": res["rows_n"], "cols": [{"id": y, "label": part.get(y, y)} for y in res["cols"]], "cells": res["cells"],
                "unit": "runs", "metrics": ["med_pf", "pos", "n"], "rcols": ["id", "trades", "net", "pf"], "built": res["built"],
                "calc": "n = runs of the family with trades that year; median PF = the median of those runs' PF that year; "
                        "net > 0 % = share of those runs that made money that year (research/runs/<id>.json years block, costs in). "
                        "The cell lists its 8 strongest and 8 weakest runs by net $; every run is in the Research Genome.",
                "how": "A run is one stored backtest; the same rules replayed on each market year. Fewer than 5 runs = low sample." + part_how},
               {"id": "execution", "title": "Execution quality", "sub": "live minus the backtest of the same trades (published aggregates only)",
                **(ex or {"rows": [], "cols": [], "cells": []}), "unit": "$", "metrics": ["usd"],
                "calc": "usd = live result minus the backtest of the same trade, summed per bucket (minus = leaked); tools/leak_ledger.py.",
                "how": "Only what the site already publishes (trading/leaks.json); per-trade fills stay private."},
               {"id": "coverage", "title": "Data coverage", "sub": "which file covers which dates (first column only, never prices)",
                **cov, "unit": "days", "metrics": ["days", "rows"],
                "calc": "days = distinct calendar dates (ET) with at least one row in that year; rows = rows that year; first / last = the "
                        "first and last dated row.",
                "how": "Read from each file's first column; no price, volume or bar is republished."},
           ]}
    return doc


if __name__ == "__main__":
    sys.exit(C.main(NAME, build))
