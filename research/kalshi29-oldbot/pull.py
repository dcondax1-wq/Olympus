"""Public Kalshi 1-minute quotes for the old bot's markets. Raw quotes stay outside the repo (folder given on the command line).
python pull.py hourly|q15 OUTDIR"""
import datetime as D, json, os, random, sys, time, urllib.error, urllib.request
from zoneinfo import ZoneInfo
ET, U = ZoneInfo("America/New_York"), D.timezone.utc
B = "https://api.elections.kalshi.com/trade-api/v2"
A, Z = D.datetime(2026, 11, 11, 0, tzinfo=ET), D.datetime(2026, 12, 28, 24 - 1, 59, tzinfo=ET)
COINS = "BTC ETH SOL XRP DOGE BNB HYPE NEAR ZEC".split()
GAP, last, N = .8, [0.0], [0, 0]                      # N = asked, told to slow down


def get(p, candle=False):
    for i in range(80):
        N[0] += 1
        if candle:
            w = last[0] + GAP - time.time()
            if w > 0: time.sleep(w)
            last[0] = time.time()
        try: return json.load(urllib.request.urlopen(B + p, timeout=25))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504): N[1] += 1; time.sleep(min(6, float(e.headers.get("x-ratelimit-reset") or 1)) + random.random() * .3); continue
            return {"err": e.code}
        except Exception: time.sleep(1.5)
    return {"err": "retries"}


f = lambda x: None if x in (None, "") else float(x)
code = lambda t: t.strftime("%y%b%d%H").upper()


def quotes(sets):
    """{ticker: {minutes to the end: [bid, ask, volume]}} for [(close time, [tickers])], one request (at most 100 tickers and 10,000 candles)"""
    end = {t: c for c, ts in sets for t in ts}
    d = get("/markets/candlesticks?market_tickers=" + ",".join(end) + f"&start_ts={min(c for c, _ in sets) - 720}&end_ts={max(c for c, _ in sets)}&period_interval=1", True)
    if "markets" not in d: raise SystemExit(f"no quotes: {d}")
    out = {}
    for x in d["markets"]:
        t = x.get("market_ticker") or x.get("ticker"); c = end[t]
        out[t] = {str((k["end_period_ts"] - c) // 60): [f((k.get("yes_bid") or {}).get("close_dollars")), f((k.get("yes_ask") or {}).get("close_dollars")), f(k.get("volume_fp"))]
                  for k in x["candlesticks"] if -12 <= (k["end_period_ts"] - c) // 60 <= 0}
    return out


def closes(co):
    """{close time: the price Kalshi settled on} of a coin's 15-minute markets: the hourly markets settle on the same number at the same second"""
    lo, hi, out = int(A.timestamp()), int(Z.timestamp()) + 120, {}
    for base in ("/markets", "/historical/markets"):
        cur = ""
        while True:
            w = f"&min_close_ts={lo}&max_close_ts={hi}" if base == "/markets" else ""
            d = get(f"{base}?series_ticker=KX{co}15M&limit=1000{w}" + (f"&cursor={cur}" if cur else ""))
            ms = d.get("markets", [])
            for m in ms:
                c = int(D.datetime.fromisoformat(m["close_time"].replace("Z", "+00:00")).timestamp())
                if lo < c <= hi and m.get("expiration_value"): out[c] = f(str(m["expiration_value"]).replace(",", ""))
            cur = d.get("cursor")
            if not ms or not cur or min(m["close_time"] for m in ms) < A.astimezone(U).strftime("%Y-%m-%dT%H"): break
    return out


def hourly(out):
    done = {tuple(json.loads(l)[k] for k in ("s", "c")) for l in open(out)} if os.path.exists(out) else set()
    kept = os.path.join(os.path.dirname(out), "closes.json")                  # the lists are the dear part of Kalshi's speed limit: read once
    if not os.path.exists(kept): json.dump({s: closes(co) for s, co in (("KXBTCD", "BTC"), ("KXETHD", "ETH"))}, open(kept, "w"))
    V = {s: ({int(k): v for k, v in x.items()}, {"KXBTCD": 100, "KXETHD": 5}[s]) for s, x in json.load(open(kept)).items()}
    fh = open(out, "a")
    cs = [c for c in range(int(A.timestamp()) + 3600, int(Z.timestamp()) + 61, 3600) if any((s, c) not in done and c in V[s][0] for s in V)]
    i = 0
    while i < len(cs):
        two = [c for c in cs[i:i + 2] if c - cs[i] <= 3600]; i += len(two)    # one request spans neighbours only: Kalshi counts every minute between them
        sets, row = [], {}
        for c in two:
            e = D.datetime.fromtimestamp(c, ET)
            for s, (val, gap) in V.items():
                if c not in val or (s, c) in done: continue
                mid = (val[c] + val.get(c - 900, val[c])) / 2                 # 24 strikes around the prices 15 minutes before and at the end
                ts = [(f"{s}-{code(e)}-T{k:.2f}", k) for k in (round((int(mid // gap) + n) * gap - .01, 2) for n in range(-11, 13))]
                row[s, c] = ts; sets.append((c, [t for t, _ in ts]))
        q = quotes(sets)
        for (s, c), ts in row.items():
            v = V[s][0][c]
            fh.write(json.dumps({"s": s, "c": c, "v": v, "n": 1, "m": [{"t": t, "k": k, "r": "yes" if v > k else "no", "q": q.get(t, {})} for t, k in ts]}) + "\n")
        fh.flush()
        if i % 50 < 2: print(i, "of", len(cs), "hours; asked/slowed", N, flush=True)


def q15(out):
    done = {json.loads(l)["c"] for l in open(out)} if os.path.exists(out) else set()
    res = {}
    lo, hi = int(A.timestamp()), int(Z.timestamp()) + 120
    for co in COINS:
        for base in ("/markets", "/historical/markets"):
            cur = ""
            while True:
                w = f"&min_close_ts={lo}&max_close_ts={hi}" if base == "/markets" else ""
                d = get(f"{base}?series_ticker=KX{co}15M&limit=1000{w}" + (f"&cursor={cur}" if cur else ""))
                ms = d.get("markets", [])
                for m in ms:
                    c = int(D.datetime.fromisoformat(m["close_time"].replace("Z", "+00:00")).timestamp())
                    if lo < c <= hi and m.get("result") in ("yes", "no"): res.setdefault(c, {})[co] = {"ticker": m["ticker"], "r": m["result"]}
                cur = d.get("cursor")
                if not ms or not cur or min(m["close_time"] for m in ms) < A.astimezone(U).strftime("%Y-%m-%dT%H"): break
        print(co, sum(co in v for v in res.values()), flush=True)
    fh = open(out, "a")
    cs = [c for c in sorted(res) if D.datetime.fromtimestamp(c - 60, ET).day % 2 == 0 and c not in done]
    while cs:
        part = [c for c in cs[:8] if c - cs[0] <= 7 * 900]; cs = cs[len(part):]
        q = quotes([(c, [m["ticker"] for m in res[c].values()]) for c in part])
        for c in part: fh.write(json.dumps({"c": c, "m": [{"co": co, "t": m["ticker"], "r": m["r"], "q": q.get(m["ticker"], {})} for co, m in res[c].items()]}) + "\n")
        fh.flush()


if __name__ == "__main__":
    {"hourly": hourly, "q15": q15}[sys.argv[1]](os.path.join(sys.argv[2], sys.argv[1] + ".jsonl"))
