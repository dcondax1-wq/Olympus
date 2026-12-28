"""python ohlc.py OUT  -> KXBTC15M minute quotes with high and low of the trades, as far back as Kalshi's batch call reaches (public GET only)"""
import sys, os, json, gzip, datetime as D
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kalshi27-combos")); import kget
kget.GAP = 0.12; f = lambda x: float(x) if x not in (None, "") else None; H = os.path.dirname(os.path.abspath(__file__))
old = json.load(gzip.open(os.path.join(H, "..", "kalshi_edge_K4", "data", "crypto_BTC.json.gz"))); new = json.load(gzip.open(sys.argv[2])); rows = sorted({r["t"]: {k: r[k] for k in ("t", "close", "res")} for r in old + new}.values(), key=lambda r: -r["close"]); out, empty = [], 0
for i in range(0, len(rows), 9):
    ch = rows[i:i + 9]; d = kget.get("/markets/candlesticks", market_tickers=",".join(r["t"] for r in ch), start_ts=int(ch[-1]["close"] - 1020), end_ts=int(ch[0]["close"] + 60), period_interval=1); by = {m["market_ticker"]: m["candlesticks"] for m in d.get("markets", [])}
    for r in ch: r["c"] = [[c["end_period_ts"], f(c["yes_bid"].get("close_dollars")), f(c["yes_ask"].get("close_dollars")), f((c.get("price") or {}).get("low_dollars")), f((c.get("price") or {}).get("high_dollars"))] for c in by.get(r["t"], []) if r["close"] - 960 <= c["end_period_ts"] <= r["close"]]
    empty = empty + 1 if not any(r["c"] for r in ch) else 0; out += [r for r in ch if r["c"]]
    if i % 900 == 0: print(i, len(out), flush=True)
    if empty >= 8: break
json.dump(out, gzip.open(sys.argv[1], "wt")); print("DONE", len(out), D.datetime.utcfromtimestamp(out[-1]["close"]))
