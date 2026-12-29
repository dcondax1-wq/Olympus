"""N2, last step: the one late-day cell above 55% in 2021-25 (15:00, NQ outside the noise area, go with it, settle 16:00) at Kalshi's real asks, Nov 20 - Dec 23. -> index_price.json"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import index as I; from lib import *
sys.path.insert(0, os.path.join(HERE, "..", "..", "kalshi27-combos")); import kget; kget.GAP = 0.6
B, rows = [], []
for d in sorted(I.NQ):
    s = I.noise.get((d, 900))
    if not s or d < "2026-11-20": continue
    e = D.date.fromisoformat(d); t = int(D.datetime(e.year, e.month, e.day, 15, 0, tzinfo=ET).timestamp()); tag = e.strftime("%y%b%d").upper()
    x = kget.get("/markets", event_ticker=f"KXNASDAQ100U-{tag}H1500", limit=5).get("markets", [])                # the 15:00 settle = the index at the bet
    if not x or not x[0].get("expiration_value"): rows.append([d, s, "no 15:00 settle"]); continue
    lvl = float(str(x[0]["expiration_value"]).replace(",", "")); m = [y for y in kget.get("/markets", event_ticker=f"KXNASDAQ100U-{tag}H1600", limit=1000).get("markets", []) if y.get("floor_strike") and y.get("strike_type", "").startswith("greater")]
    m = sorted(m, key=lambda y: abs(y["floor_strike"] - lvl))[:6]
    if not m: rows.append([d, s, "no 16:00 ladder"]); continue
    q = kget.get("/markets/candlesticks", market_tickers=",".join(y["ticker"] for y in m), start_ts=t, end_ts=t + 180, period_interval=1).get("markets", []); best = None
    for z in q:
        for k in z["candlesticks"]:
            if k["end_period_ts"] == t + 60:
                b, a = (k.get("yes_bid") or {}).get("close_dollars"), (k.get("yes_ask") or {}).get("close_dollars")
                if b is None or a is None or not 0 < float(a) - float(b) <= .1001: continue
                p = float(a) if s > 0 else round(1 - float(b), 4)
                if best is None or abs(p - .5) < abs(best[0] - .5): best = (p, z["market_ticker"])
    if best and .3 <= best[0] <= .7: r = next(y["result"] for y in m if y["ticker"] == best[1]); w = (r == "yes") == (s > 0); B.append((d, best[0], w)); rows.append([d, s, best[0], w])
    else: rows.append([d, s, "no tight quote near 50c"])
json.dump(dict(rows=rows, stat=stat(B)), open(HERE + "/index_price.json", "w"), indent=1); print(rows, stat(B))
