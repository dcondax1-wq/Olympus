"""Were the reward seats empty yesterday too, or only at the moment we looked?  Hourly best bid on the side k-maker would stand on, since each pot started (one request).   python reward_gap.py"""
import json, os, sys, time, datetime as dt
sys.path.insert(0, "/home/user/kshare"); import kx
HERE = os.path.dirname(os.path.abspath(__file__)); L = os.path.expanduser("~/.cache/kmaker/live"); O = json.load(open(f"{L}/chosen.json"))["100|today"]; ts = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
P = {}; WHICH = sys.argv[1] if len(sys.argv) > 1 else "100|today"
for p in json.load(open(f"{L}/programs.json")): P.setdefault(p["market_ticker"], p)
now = int(time.time()); r = kx.get("markets/candlesticks", market_tickers=",".join(O), start_ts=now - 5 * 86400, end_ts=now, period_interval=60) or {}; out = {}
for m in r["markets"]:
    k = m["market_ticker"]; s = "yes" if O[k][2]["yes"] else "no"; q = O[k][2][s][0][0]; bid = lambda c: float(c["yes_bid"]["close_dollars"]) if s == "yes" else round(1 - float(c["yes_ask"]["close_dollars"]), 4)
    b = [bid(c) for c in m["candlesticks"]]; st = ts(P[k]["start_date"])
    out[k] = {"side": s, "our bid": q, "pot started (hours ago)": round((now - st) / 3600, 1), "hours with a quote": len(b), "hours when nobody bid on our side": sum(x <= 0 for x in b), "best bid, last 24 h": b[-24:], "volume": round(sum(float(c.get("volume_fp") or 0) for c in m["candlesticks"]))}
    print(k, out[k])
json.dump(out, open(f"{HERE}/reward_gap.json", "w"), indent=0)
