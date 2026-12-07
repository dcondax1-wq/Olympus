"""GAIA DATA CATALOG (ASC-083): one manifest of every dataset: source, coverage, gaps, checksum, freshness. Missing = reported, never a crash.

For each bar CSV (first column = epoch seconds or a YYYY-MM-DD date): rows, first / last bar, calendar days covered, the gaps (a gap =
more than 4 days between bars for intraday files, more than 6 for daily files: weekends and holidays are not gaps), sha256 (files up to
64 MB), the age of the last bar in weekday hours (tools/cronos/fresh.py business_hours) against a max, and a status:
fresh | stale | missing | unreadable. Folders (cot, depth, news ...) are summarised (files, bytes, newest). The EXPECTED table names the
datasets the research needs (NQ 5m/1m, ES, VIX/VXN/GEX/COT, ticks, books): an expected one that is not on disk is listed as "missing".

    python tools/data_catalog.py [--data DIR] [--write] [--check] [--now EPOCH]
    --write   docs/data_catalog.json (small, committed);  --check   exit 1 when an expected dataset is missing or unreadable
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "docs", "data_catalog.json")
MAX_HASH = 64 * 1024 * 1024
STALE_H = 8 * 24.0     # weekday hours: the PC pushes new bars about weekly

# id -> (relative path, what it is, where it comes from)
EXPECTED = {
    "nq_5m": ("NQ_5m.csv", "NQ futures 5-minute bars", "TradingView NQ1! exports + the PC's NinjaTrader bars"),
    "nq_1m": ("NQ_1m.csv", "NQ futures 1-minute bars", "TradingView NQ1! exports + the PC's NinjaTrader bars"),
    "nq_15m": ("NQ_15m.csv", "NQ 15-minute bars", "built from NQ_5m"),
    "nq_1h": ("NQ_1h.csv", "NQ hourly bars", "built from NQ_5m"),
    "nq_1d": ("NQ_1d.csv", "NQ daily bars", "built from NQ_5m"),
    "es_5m": ("ES_5m.csv", "ES futures 5-minute bars", "TradingView ES1! exports"),
    "es_15m": ("ES_15m.csv", "ES 15-minute bars", "built from ES_5m"),
    "es_1h": ("ES_1h.csv", "ES hourly bars", "built from ES_5m"),
    "es_1d": ("ES_1d.csv", "ES daily bars", "built from ES_5m"),
    "vix_1d": ("VIX_1d.csv", "VIX daily", "public daily series"),
    "vxn_1d": ("VXN_1d.csv", "VXN daily", "public daily series"),
    "gex_1d": ("GEX_1d.csv", "SqueezeMetrics DIX / GEX daily", "SqueezeMetrics public file"),
    "cboe_vol_1d": ("CBOE_vol_1d.csv", "CBOE vol indices (vix9d, vix3m, vvix, skew)", "CBOE public files"),
    "cot_nq": ("cot/nq_tff.json", "CFTC COT (traders in financial futures) for NQ", "CFTC public report"),
    "news_events": ("news/events.csv", "economic calendar events", "official calendar + Forex Factory archive"),
    "ticks": ("ticks", "NQ tick data (order-flow research)", "PC tick recorder (engine/tickrec.py); lives on the PC"),
    "books": ("depth", "order-book depth snapshots", "PC depth recorder (engine/depthrec.py); lives on the PC"),
}


def _ts(s):
    s = s.strip()
    if not s:
        return None
    try:
        v = float(s)
        return v / 1000 if v > 1e11 else v
    except ValueError:
        pass
    try:
        return dt.datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp()
    except ValueError:
        return None


def sha(path):
    if os.path.getsize(path) > MAX_HASH:
        return None
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def day(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%d")


def bars_info(path, now, daily):
    ts, header = [], None
    with open(path, encoding="utf-8", errors="replace") as fh:
        header = fh.readline().strip()
        for line in fh:
            t = _ts(line.split(",", 1)[0])
            if t is not None:
                ts.append(t)
    if not ts:
        return {"status": "unreadable", "note": "no timestamps in the first column"}
    ts.sort()
    limit = (6 if daily else 4) * 86400
    gaps = [] if path.replace(os.sep, "/").endswith("news/events.csv") else sorted(({"from": day(a), "to": day(b), "days": round((b - a) / 86400, 1)} for a, b in zip(ts, ts[1:]) if b - a > limit), key=lambda g: -g["days"])
    from tools.cronos.fresh import business_hours
    age = business_hours(ts[-1], now)
    return {"columns": header, "rows": len(ts), "first": day(ts[0]), "last": day(ts[-1]), "days_covered": round((ts[-1] - ts[0]) / 86400),
            "gaps_n": len(gaps), "gaps": gaps[:10], "age_h": round(age, 1), "max_h": STALE_H, "status": "fresh" if age <= STALE_H else "stale"}


def dir_info(path, now):
    n, size, newest = 0, 0, 0.0
    for dp, _, fn in os.walk(path):
        for f in fn:
            p = os.path.join(dp, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            n += 1
            size += st.st_size
            newest = max(newest, st.st_mtime)
    if n == 0:
        return {"status": "missing", "note": "folder is there but empty"}
    from tools.cronos.fresh import business_hours
    age = business_hours(newest, now)
    return {"files": n, "bytes": size, "newest": day(newest), "age_h": round(age, 1), "max_h": STALE_H, "status": "fresh" if age <= STALE_H else "stale"}


def one(rel, base, now):
    p = os.path.join(base, *rel.split("/"))
    if not os.path.exists(p):
        return {"path": "data/" + rel, "status": "missing"}
    row = {"path": "data/" + rel}
    try:
        if os.path.isdir(p):
            row.update(dir_info(p, now))
        elif rel.endswith(".csv"):
            row.update(bars_info(p, now, "_1d" in rel or rel.startswith("news/") or rel.startswith("GEX") or rel.startswith("CBOE")))
            row["sha256"] = sha(p)
            row["bytes"] = os.path.getsize(p)
        else:
            from tools.cronos.fresh import business_hours
            st = os.stat(p)
            age = business_hours(st.st_mtime, now)
            row.update(bytes=st.st_size, sha256=sha(p), newest=day(st.st_mtime), age_h=round(age, 1), max_h=STALE_H, status="fresh" if age <= STALE_H else "stale")
    except Exception as e:  # noqa: BLE001  never crash the catalog on one bad file
        row.update(status="unreadable", note=f"{type(e).__name__}: {str(e)[:80]}")
    return row


def catalog(data_dir, now=None):
    now = float(now if now is not None else dt.datetime.now(dt.timezone.utc).timestamp())
    sets = {}
    for k, (rel, what, src) in EXPECTED.items():
        r = one(rel, data_dir, now)
        r.update(what=what, source=src, expected=True)
        sets[k] = r
    seen = {v["path"] for v in sets.values()}
    if os.path.isdir(data_dir):
        for f in sorted(os.listdir(data_dir)):
            rel = f
            if "data/" + rel in seen or not f.endswith((".csv", ".json")) or f in ("push.json", "push_pc_key.json"):
                continue
            r = one(rel, data_dir, now)
            r.update(what="other dataset file", source="see data/SEAMS.md", expected=False)
            sets["other:" + f] = r
    bad = [k for k, v in sets.items() if v["expected"] and v["status"] in ("missing", "unreadable")]
    return {"v": 1, "built": dt.datetime.fromtimestamp(now, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "datasets": sets,
            "expected_missing": bad, "stale": [k for k, v in sets.items() if v["status"] == "stale"]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "data"))
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--now", type=float, default=None)
    a = ap.parse_args(argv)
    c = catalog(a.data, a.now)
    if a.write:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(c, fh, indent=1, sort_keys=True)
            fh.write("\n")
    for k, v in c["datasets"].items():
        if v["expected"]:
            print(f"{v['status']:10} {k:12} {v.get('first', '')} -> {v.get('last', v.get('newest', ''))}  rows {v.get('rows', v.get('files', '-'))}  gaps {v.get('gaps_n', '-')}")
    print("missing:", c["expected_missing"], "| stale:", len(c["stale"]))
    return 1 if a.check and c["expected_missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
