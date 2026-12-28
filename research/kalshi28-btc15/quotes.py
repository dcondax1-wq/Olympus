"""python quotes.py OUT  -> check-block minute quotes of KXBTC15M, closes Nov 18 - Dec 27 2026 (public GET only)"""
import sys, os, json, gzip, datetime as D
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kalshi27-combos")); import kget
kget.GAP = 0.12; T = lambda s: D.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp(); f = lambda x: float(x) if x not in (None, "") else None
lo, hi, rows, cur = T("2026-11-18T00:00:00Z"), T("2026-12-28T05:00:00Z"), [], None
while True:
    q = dict(series_ticker="KXBTC15M", status="settled", limit=1000, min_close_ts=int(lo), max_close_ts=int(hi)); q.update({"cursor": cur} if cur else {}); d = kget.get("/markets", **q)
    rows += [{"t": m["ticker"], "close": T(m["close_time"]), "k": f(m.get("floor_strike")), "ev": f(m.get("expiration_value")), "res": m["result"]} for m in d.get("markets", []) if m.get("result") in ("yes", "no")]; cur = d.get("cursor")
    if not cur: break
rows.sort(key=lambda r: r["close"]); print("markets", len(rows), flush=True)
for i in range(0, len(rows), 9):
    ch = rows[i:i + 9]; d = kget.get("/markets/candlesticks", market_tickers=",".join(r["t"] for r in ch), start_ts=int(ch[0]["close"] - 1020), end_ts=int(ch[-1]["close"] + 60), period_interval=1); by = {m["market_ticker"]: m["candlesticks"] for m in d.get("markets", [])}
    for r in ch: r["c"] = [[c["end_period_ts"], f(c["yes_bid"].get("close_dollars")), f(c["yes_ask"].get("close_dollars")), f((c.get("price") or {}).get("close_dollars")), f(c.get("volume_fp"))] for c in by.get(r["t"], []) if r["close"] - 960 <= c["end_period_ts"] <= r["close"] + 60]
json.dump(rows, gzip.open(sys.argv[1], "wt")); print("DONE", len(rows), sum(len(r["c"]) > 10 for r in rows))
