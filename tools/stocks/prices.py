"""Daily adjusted prices from Tiingo (free API), cached untracked: data/stocks_cache/prices/<TICKER>.csv.gz
(columns date, adj_close, adj_high, adj_low, adj_volume, close).

Free plan limits (Tiingo docs): ~50 requests/hour, 1,000/day, 500 unique symbols/month. So:
- update() spends at most `max_requests`, paced at STOCKS_TIINGO_PER_HOUR (default 50; set higher for a paid key),
  missing tickers first, then the stalest. A backfill of ~430 tickers therefore takes ~9 hours on a free key: run
  `python -m tools.stocks.prices --backfill` in the background once; nightly runs then keep it fresh.
- fill_latest() adds today's bar for every ticker in ONE batch request (Tiingo IEX endpoint) so the nightly re-rank does not
  wait on 430 single requests. A split (|day move| > 35% with no matching move in the IEX prev close) marks the ticker for a
  full re-download.
A 401/403 means no key yet: everything reports status "pending_prices" instead of guessing.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import io
import os
import sys
import time

from tools.stocks.common import HttpError, cpath, read_json, tiingo_get, write_json

START = "2010-01-01"
COLS = ["date", "adj_close", "adj_high", "adj_low", "adj_volume", "close"]


def _path(t):
    return cpath("prices", f"{t.upper()}.csv.gz")


def read_rows(t) -> list:
    p = _path(t)
    if not os.path.exists(p):
        return []
    with gzip.open(p, "rt", newline="") as fh:
        r = list(csv.reader(fh))
    return r[1:]


def write_rows(t, rows):
    p = _path(t)
    tmp = p + ".tmp"
    with gzip.open(tmp, "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(COLS)
        w.writerows(rows)
    os.replace(tmp, p)


def _row(d):
    return [d["date"][:10], d.get("adjClose"), d.get("adjHigh"), d.get("adjLow"), d.get("adjVolume"), d.get("close")]


def fetch(t, start=START) -> list:
    data = tiingo_get(f"/tiingo/daily/{t.lower()}/prices?startDate={start}&resampleFreq=daily")
    return [_row(d) for d in data if d.get("adjClose") is not None]


def _merge(old, new):
    m = {r[0]: r for r in old}
    for r in new:
        m[r[0]] = r
    return [m[k] for k in sorted(m)]


def state():
    return read_json(cpath("prices_state.json"), {"refetch": [], "errors": {}, "last_ok": None, "last_error": None})


def update(tickers, max_requests=1000, per_hour=None, time_limit=None, log=print) -> dict:
    per_hour = per_hour or float(os.environ.get("STOCKS_TIINGO_PER_HOUR", "50"))
    gap = 3600.0 / per_hour
    st = state()
    refetch = set(st.get("refetch", []))
    today = dt.date.today().isoformat()
    plan = []
    for t in tickers:
        rows = read_rows(t)
        last = rows[-1][0] if rows else ""
        if t in refetch or not rows:
            plan.append((0, "", t, START))
        elif last < today:
            back = (dt.date.fromisoformat(last) - dt.timedelta(days=7)).isoformat()
            plan.append((1, last, t, back))
    plan.sort()
    t0, done, fails, auth = time.monotonic(), 0, 0, None
    for i, (_, _, t, start) in enumerate(plan[:max_requests]):
        if time_limit and time.monotonic() - t0 > time_limit:
            break
        s = time.monotonic()
        try:
            new = fetch(t, start)
            old = [] if start == START else read_rows(t)
            write_rows(t, _merge(old, new) if new or old else [])
            refetch.discard(t)
            st["errors"].pop(t, None)
            done += 1
            st["last_ok"] = dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"
        except HttpError as e:
            if e.code in (401, 403):
                auth = str(e)
                st["last_error"] = auth
                break
            st["errors"][t] = str(e)[:120]
            fails += 1
        except Exception as e:  # noqa: BLE001
            st["errors"][t] = f"{e.__class__.__name__}: {e}"[:120]
            fails += 1
        if i % 25 == 0:
            log(f"  prices {i}/{len(plan)} {t} ok={done} fail={fails}")
        st["refetch"] = sorted(refetch)
        write_json(cpath("prices_state.json"), st)
        wait = gap - (time.monotonic() - s)
        if wait > 0 and i + 1 < min(len(plan), max_requests):
            time.sleep(wait)
    st["refetch"] = sorted(refetch)
    write_json(cpath("prices_state.json"), st)
    return {"planned": len(plan), "fetched": done, "failed": fails, "auth_error": auth,
            "left": max(0, len(plan) - done - fails)}


def fill_latest(tickers) -> dict:
    """One batch request: today's IEX bar for every ticker whose file stops before today. Unadjusted, so a big gap
    (likely a split) queues the ticker for a full re-download instead of being appended."""
    st = state()
    refetch, added = set(st.get("refetch", [])), 0
    for k in range(0, len(tickers), 100):
        chunk = tickers[k:k + 100]
        try:
            data = tiingo_get("/iex/?tickers=" + ",".join(t.lower() for t in chunk))
        except HttpError as e:
            return {"added": added, "error": str(e)}
        for d in data:
            t = (d.get("ticker") or "").upper()
            rows = read_rows(t)
            if not rows or not d.get("timestamp"):
                continue
            day = d["timestamp"][:10]
            last = d.get("tngoLast") or d.get("last")
            if day <= rows[-1][0] or not last:
                continue
            prev = float(rows[-1][1])
            raw_prev = float(rows[-1][5] or prev)
            if raw_prev and abs(last / raw_prev - 1) > 0.35:
                refetch.add(t)
                continue
            f = prev / raw_prev if raw_prev else 1.0          # carry the dividend adjustment factor of the last bar
            rows.append([day, last * f, (d.get("high") or last) * f, (d.get("low") or last) * f, d.get("volume") or 0, last])
            write_rows(t, rows)
            added += 1
    st["refetch"] = sorted(refetch)
    write_json(cpath("prices_state.json"), st)
    return {"added": added}


def load_panel(tickers, field="adj_close", root=None):
    """-> pandas DataFrame dates x tickers (float)."""
    import pandas as pd
    cols = {}
    for t in tickers:
        rows = read_rows(t)
        if rows:
            idx = COLS.index(field)
            s = pd.Series([float(r[idx]) if r[idx] not in ("", "None") else float("nan") for r in rows],
                          index=pd.to_datetime([r[0] for r in rows]))
            cols[t] = s[~s.index.duplicated()]
    return pd.DataFrame(cols).sort_index()


def coverage(tickers) -> dict:
    have = [t for t in tickers if os.path.exists(_path(t))]
    return {"tickers": len(tickers), "with_prices": len(have)}


if __name__ == "__main__":
    from tools.stocks import universe
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill", action="store_true", help="fetch everything missing, paced to the free plan (hours)")
    ap.add_argument("--max", type=int, default=1000)
    a = ap.parse_args()
    u = universe.load() or universe.build()
    tick = universe.BENCH + sorted(u["members"])
    print(update(tick, max_requests=a.max, log=lambda m: print(m, file=sys.stderr, flush=True)))
