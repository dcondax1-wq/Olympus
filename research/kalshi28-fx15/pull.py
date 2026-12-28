"""python pull.py OUT  -> block 1 of PREREG.md (public GET only; raw prices stay out of the repo)"""
import sys, os, json, datetime as D
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kalshi27-combos")); import kget
kget.GAP = 0.45; T = lambda s: D.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp(); f = lambda x: float(x) if x not in (None, "") else None
SER = "KXEURUSD15M KXUSDJPY15M KXGBPUSD15M KXUSDCAD15M KXAUDUSD15M KXUSDMXN15M KX2YRRATE15M KX5YRRATE15M KX10YRRATE15M KX30YRRATE15M".split(); R = []
for s in SER:
    cur = None; n = 0
    while True:
        d = kget.get("/markets", series_ticker=s, status="settled", limit=1000, min_close_ts=int(T("2026-11-20T00:00:00Z")), max_close_ts=int(T("2026-12-28T05:00:00Z")), **({"cursor": cur} if cur else {})); m = d.get("markets", []); cur = d.get("cursor")
        for x in m:
            if x.get("result") in ("yes", "no"): R.append({"t": x["ticker"], "s": s, "close": T(x["close_time"]), "res": x["result"], "v": f(x.get("volume_fp"))}); n += 1
        if not cur or not m: break
    print(s, n, flush=True)
R.sort(key=lambda r: r["close"]); i = 0
with open(sys.argv[1], "w") as fh:
    while i < len(R):
        j = i
        while j < len(R) and j - i < 80 and (j - i + 1) * ((R[j]["close"] - R[i]["close"]) / 60 + 20) < 9000: j += 1
        ch = R[i:j]; i = j; d = kget.get("/markets/candlesticks", market_tickers=",".join(r["t"] for r in ch), start_ts=int(ch[0]["close"] - 960), end_ts=int(ch[-1]["close"]), period_interval=1); by = {m["market_ticker"]: m["candlesticks"] for m in d.get("markets", [])}
        for r in ch:
            r["c"] = [[c["end_period_ts"], f(c["yes_bid"].get("close_dollars")), f(c["yes_ask"].get("close_dollars")), f((c.get("price") or {}).get("low_dollars")), f((c.get("price") or {}).get("high_dollars")), f(c.get("volume_fp"))] for c in by.get(r["t"], []) if r["close"] - 960 <= c["end_period_ts"] <= r["close"]]; fh.write(json.dumps(r, separators=(",", ":")) + "\n")
print("DONE", len(R), kget.N)
