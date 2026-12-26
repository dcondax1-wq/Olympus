#!/usr/bin/env python3
"""Coinbase public data, no key. minute candles -> data/spot1m_<SYM>.json.gz ; trades(sym, t0, t1) = every trade in a window (binary search on trade ids)."""
import sys, os, json, gzip, time, bisect, urllib.request, urllib.error, datetime as dt
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
API = "https://api.exchange.coinbase.com/products/%s-USD/"


def cb(url):
    for k in range(8):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=20))
            time.sleep(.13); return r
        except (OSError, ValueError):
            time.sleep(1 + k)
    raise RuntimeError(url)


def iso(t): return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def ts(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def minutes(sym, start, end):
    f = os.path.join(OUT, "spot1m_%s.json.gz" % sym)
    rows = {r[0]: r[1:] for r in json.load(gzip.open(f))} if os.path.exists(f) else {}
    t = start
    while t < end:
        if not all(t + 60 * k in rows for k in (0, 150, 298)):
            for c in cb(API % sym + "candles?granularity=60&start=%s&end=%s" % (iso(t), iso(min(t + 299 * 60, end)))):
                rows[c[0]] = c[1:5]                      # low, high, open, close
        t += 299 * 60
    with gzip.open(f + ".tmp", "wt") as fh: json.dump(sorted([k] + v for k, v in rows.items()), fh)
    os.replace(f + ".tmp", f); print(sym, len(rows), flush=True)


_anchor = {}


def page(sym, after):
    r = [(x["trade_id"], ts(x["time"]), float(x["price"]), float(x["size"])) for x in cb(API % sym + "trades?limit=1000&after=%d" % after)]
    a = _anchor.setdefault(sym, [])
    for x in (r[0], r[-1]): bisect.insort(a, (x[1], x[0]))
    return r


def trades(sym, t0, t1):
    """all (id, time, price, size) with t0 <= time < t1, oldest first"""
    if sym not in _anchor:
        r = cb(API % sym + "trades?limit=1"); page(sym, r[0]["trade_id"]); page(sym, r[0]["trade_id"] - 40_000_000)
    for _ in range(25):                                  # find a page whose newest trade is at or after t1
        a = _anchor[sym]; i = bisect.bisect_left(a, (t1, 0))
        if i == 0: page(sym, a[0][1] - 10_000_000); continue
        (ta, ia), (tb, ib) = a[i - 1], a[min(i, len(a) - 1)]
        if ib - ia <= 1200 or tb - t1 < 20: start = ib + 1; break
        page(sym, max(ia + 500, min(ib, int(ia + (ib - ia) * (t1 - ta) / (tb - ta)) + 500)))
    else:
        start = ib + 1
    out = []
    while True:
        r = page(sym, start); out += r; start = r[-1][0]
        if r[-1][1] < t0: break
    return sorted(x for x in out if t0 <= x[1] < t1)


if __name__ == "__main__":
    for s in sys.argv[3:]: minutes(s, int(sys.argv[1]), int(sys.argv[2]))
