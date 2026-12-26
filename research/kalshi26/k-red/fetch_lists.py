"""Every settled 15-minute gold and silver market Kalshi ever listed (result, start price, settle price), through the shared clock and cache. About 45 requests a metal."""
import json, os, sys
sys.path.insert(0, "/home/user/kshare"); import kx
OUT = os.environ.get("KRED_OUT", "/tmp/kred"); os.makedirs(OUT, exist_ok=True)
for s in sys.argv[1:] or ["KXGOLD15M", "KXSILVER15M"]:
    rows, n = {}, 0
    for p in ("markets", "historical/markets"):
        cur = None
        while True:
            q = dict(series_ticker=s, limit=1000)
            if p == "markets": q["status"] = "settled"
            if cur: q["cursor"] = cur
            r = kx.get(p, **q) or {}; n += 1
            for m in r.get("markets", []):
                rows[m["ticker"]] = [m["ticker"], m["open_time"], m["close_time"], m.get("floor_strike"), m.get("expiration_value"), m["result"], m.get("volume_fp")]
            cur = r.get("cursor")
            if not cur or not r.get("markets"): break
    R = sorted(rows.values(), key=lambda x: x[2]); json.dump(R, open(f"{OUT}/{s}.json", "w")); print(s, len(R), n, R[0][1], R[-1][1])
