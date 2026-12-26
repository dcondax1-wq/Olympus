#!/usr/bin/env python3
"""k-econ: settled US release markets that the earlier study (kalshi_edge_K3, to Nov 13 2026) did not have.
  new  = every settled event after that study: CPI, core, y/y, jobs, unemployment, claims, Fed, GDP, core PCE (batched, about one request an event)
  hist = GDP and core PCE back to the start (never studied here), one request a market
Hourly best bid and ask of the YES side at fixed hours before the close; every request goes through the machine's shared clock (kx).
    python research/kalshi26/k-econ/harvest.py new|hist        -> data/new.jsonl.gz, data/hist_<series>.jsonl.gz
"""
import calendar, gzip, json, os, sys, time
sys.path.insert(0, os.environ.get("KSHARE", "/home/user/kshare"))
import kx
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "data")
OFFS = [1, 2, 3, 6, 12, 24, 48, 72, 120, 168, 240, 336]
NEW = ["KXCPI", "KXCPICORE", "KXCPIYOY", "KXCPICOREYOY", "KXPAYROLLS", "KXU3", "KXJOBLESSCLAIMS", "KXFEDDECISION", "KXFED", "KXGDP", "KXPCECORE", "KXPCEHEAD", "KXADP", "KXUSPPI", "KXUSRETAIL", "KXISMPMI", "KXISMSERVICES", "KXJOLTSOPEN"]


def ts(s): return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))
def fl(x):
    try: return float(x)
    except (TypeError, ValueError): return None


def listing(series, path):
    out, cur = {}, None
    while True:
        q = dict(series_ticker=series, limit=1000)
        if cur: q["cursor"] = cur
        r = kx.get(path, **q) or {}
        for m in r.get("markets", []): out[m["ticker"]] = m
        cur = r.get("cursor")
        if not cur or not r.get("markets"): return [m for m in out.values() if m.get("result") in ("yes", "no")]


def quotes(cs, ct):
    c = {}
    for k in cs or []:
        a, b = [fl((k.get(s) or {}).get("close_dollars") or (k.get(s) or {}).get("close")) for s in ("yes_ask", "yes_bid")]
        if a is not None and b is not None:
            c[k["end_period_ts"]] = [round(b, 4), round(a, 4), round(fl(k.get("volume_fp") or k.get("volume")) or 0)]
    base, q = (ct // 3600) * 3600, {}
    for o in OFFS:                                  # the last hourly close at or before "o hours before the close" (at most 6 h old)
        for back in range(7):
            if base - (o + back) * 3600 in c: q[str(o)] = c[base - (o + back) * 3600]; break
    return q


def row(m, series, cs):
    ct = ts(m["close_time"])
    return {"t": m["ticker"], "e": m["event_ticker"], "s": series, "ct": ct, "res": m["result"], "ev": m.get("expiration_value"), "fs": fl(m.get("floor_strike")), "cs": fl(m.get("cap_strike")),
            "st": m.get("strike_type"), "vol": fl(m.get("volume_fp") or m.get("volume")), "sub": m.get("yes_sub_title"), "q": quotes(cs, ct)}


def save(name, rows):
    with gzip.open(os.path.join(DATA, name), "wt") as f:
        for r in sorted(rows, key=lambda r: (r["ct"], r["t"])): f.write(json.dumps(r, separators=(",", ":")) + "\n")
    print(name, len(rows), "markets", len({r["e"] for r in rows}), "events", flush=True)


def new():
    rows = []
    for s in NEW:
        by = {}
        for m in listing(s, "markets"): by.setdefault(m["event_ticker"], []).append(m)
        for e, ms in by.items():
            hi = max(ts(m["close_time"]) for m in ms)
            for i in range(0, len(ms), 25):
                ch = ms[i:i + 25]
                r = kx.get("markets/candlesticks", market_tickers=",".join(m["ticker"] for m in ch), start_ts=hi - 345 * 3600, end_ts=hi, period_interval=60) or {}
                got = {x.get("market_ticker") or x.get("ticker"): x.get("candlesticks") for x in r.get("markets", [])}
                rows += [row(m, s, got.get(m["ticker"])) for m in ch]
        save("new.jsonl.gz", rows)


def hist():
    for s in sys.argv[2:] or ["KXGDP", "KXPCECORE"]:
        rows = []
        for m in listing(s, "historical/markets"):
            ct = ts(m["close_time"])
            r = kx.get(f"historical/markets/{m['ticker']}/candlesticks", start_ts=ct - 345 * 3600, end_ts=ct, period_interval=60) or {}
            rows.append(row(m, s, r.get("candlesticks")))
        save(f"hist_{s}.jsonl.gz", rows)


if __name__ == "__main__":
    {"new": new, "hist": hist}[sys.argv[1]]()
