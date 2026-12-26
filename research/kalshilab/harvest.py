"""Fresh settled Kalshi markets (closed Nov 11 - Dec 25 2026) that no earlier team in this repo has read. Raw rows go outside the repo.
python harvest.py weather | broad"""
import calendar, collections, gzip, json, os, random, sys, time
from kget import get, STATS
OUT = os.environ.get("KLAB_OUT", "/tmp/klab_out"); os.makedirs(OUT, exist_ok=True)
T0 = calendar.timegm((2026, 11, 11, 6, 0, 0)); T1 = calendar.timegm((2026, 12, 25, 16, 0, 0))
ts = lambda s: calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")) if s else None
f = lambda x: None if x in (None, "") else float(x)


def slim(m, cat, ser):
    return dict(t=m["ticker"], e=m["event_ticker"], s=ser, cat=cat, res=m["result"], ot=ts(m["open_time"]), ct=ts(m["close_time"]),
                xt=ts(m.get("expected_expiration_time")), fs=m.get("floor_strike"), cs=m.get("cap_strike"), st=m.get("strike_type"),
                ev=m.get("expiration_value"), vol=f(m.get("volume_fp")) or 0, ttl=m.get("title", "")[:110])


def listing(ser, cat, lo=T0, hi=T1, pages=3):
    out, cur = [], ""
    for _ in range(pages):
        p = dict(series_ticker=ser, status="settled", limit=1000, min_close_ts=lo, max_close_ts=hi)
        if cur: p["cursor"] = cur
        d = get("/markets", **p)
        if not d: break
        out += [slim(m, cat, ser) for m in d["markets"] if m.get("result") in ("yes", "no")]
        cur = d.get("cursor")
        if not cur: break
    return out


def candles(ms, lo_of, hi_of, out):
    ms = sorted(ms, key=lambda m: hi_of(m)); i = 0
    while i < len(ms):
        lo, hi, j = lo_of(ms[i]), hi_of(ms[i]), i
        while j < len(ms) and j - i < 100:
            l2, h2 = min(lo, lo_of(ms[j])), max(hi, hi_of(ms[j]))
            if (h2 - l2) / 3600 * (j - i + 1) > 9500: break
            lo, hi, j = l2, h2, j + 1
        j = max(j, i + 1)
        d = get("/markets/candlesticks", market_tickers=",".join(m["t"] for m in ms[i:j]), start_ts=lo, end_ts=hi, period_interval=60)
        by = {x["market_ticker"]: x["candlesticks"] for x in (d or {}).get("markets", [])}
        for m in ms[i:j]:
            m["k"] = [[c["end_period_ts"], f(c["yes_bid"]["close_dollars"]), f(c["yes_ask"]["close_dollars"]), f(c.get("volume_fp")) or 0,
                       f(c["price"].get("low_dollars")), f(c["price"].get("high_dollars"))] for c in by.get(m["t"], [])]
            out.write(json.dumps(m) + "\n")
        i = j


def main(what):
    S = get("/series", include_volume="true")["series"]
    if what == "weather":
        with gzip.open(f"{OUT}/weather.jsonl.gz", "wt") as o:
            W = [s for s in S if s["ticker"].startswith(("KXHIGH", "KXLOW")) and (f(s.get("volume_fp")) or 0) > 200000 and s["category"] == "Climate and Weather"]
            print("weather series", len(W), flush=True)
            ms = []
            for s in W: ms += listing(s["ticker"], "Weather")
            print("markets", len(ms), dict(collections.Counter(m["s"] for m in ms)), flush=True)
            candles(ms, lambda m: m["ct"] - 38 * 3600, lambda m: m["ct"], o)
    else:
        by = collections.defaultdict(list)
        for s in S:
            if s["ticker"].startswith(("KXHIGH", "KXLOW", "KXMVE")) or "15M" in s["ticker"] and s["category"] != "Sports": continue
            by[s["category"]].append((f(s.get("volume_fp")) or 0, s["ticker"], s.get("fee_type"), s.get("fee_multiplier")))
        rng = random.Random(7); fees = {}
        with gzip.open(f"{OUT}/broad.jsonl.gz", "wt") as o:
            for cat, L in sorted(by.items(), key=lambda x: -sum(v for v, *_ in x[1]))[:12]:
                L = sorted(L, reverse=True)[:14 if cat == "Sports" else 8]; ms = []; cap = 500 if cat == "Sports" else 220
                for v, tk, ft, fm in L:
                    fees[tk] = [ft, fm]
                    got = []
                    wk = 7 * 86400
                    a = listing(tk, cat, pages=1)
                    if len(a) >= 900:    # busy series: a slice of every week instead of only the newest days
                        a = []
                        for w in range(6):
                            h = T0 + w * wk + rng.randrange(0, 5 * 86400)
                            a += listing(tk, cat, lo=h, hi=h + 86400, pages=1)[:250]
                    ms += rng.sample(a, min(len(a), cap))
                ms = [m for m in ms if m["xt"] and m["ot"] < m["xt"] - 6 * 3600 and m["vol"] > 0]
                print(time.strftime("%H:%M:%S"), cat, len(ms), STATS, flush=True)
                candles(ms, lambda m: m["xt"] - 34 * 3600, lambda m: min(m["ct"], m["xt"] - 5 * 3600) if m["ct"] > m["xt"] - 34 * 3600 else m["xt"] - 33 * 3600, o)
                o.flush()
        json.dump(fees, open(f"{OUT}/fees.json", "w"))


main(sys.argv[1]); print("done", STATS)
