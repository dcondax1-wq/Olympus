"""python research/wave26/s-btc/fetch.py -> _cache/<coin>_1h.csv (Coinbase Exchange public candles, no key; git-ignored). A few minutes the first time."""
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(HERE, "_cache"); os.makedirs(C, exist_ok=True)
iso = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
END = 1798243200                                                       # 2026-12-26 00:00 UTC


def get(u):
    for i in range(8):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research/1.0"}), timeout=40))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504): raise
        except OSError:
            pass
        time.sleep(1.5 * 2 ** i)
    raise SystemExit("gave up: " + u)


def page(a):
    coin, t = a
    r = get(f"https://api.exchange.coinbase.com/products/{coin}-USD/candles?granularity=3600&start={iso(t)}&end={iso(t + 299 * 3600)}"); time.sleep(.5)
    return r


if __name__ == "__main__":
    for coin, t0 in (("BTC", 1437350400), ("ETH", 1463529600)):            # 2015-07-20, 2016-05-18
        p = os.path.join(C, coin + "_1h.csv")
        if os.path.exists(p): continue
        with ThreadPoolExecutor(3) as ex:
            rows = {int(x[0]): x for b in ex.map(page, [(coin, t) for t in range(t0, END, 300 * 3600)]) for x in b if x[0] < END}
        with open(p, "w") as f:
            f.write("time,open,high,low,close,volume\n")
            for t in sorted(rows): _, lo, hi, o, c, v = rows[t]; f.write(f"{t},{o},{hi},{lo},{c},{v}\n")
        print(coin, len(rows), "hours", iso(min(rows)), iso(max(rows)), "missing hours", (max(rows) - min(rows)) // 3600 + 1 - len(rows))
