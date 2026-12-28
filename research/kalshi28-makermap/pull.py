"""python pull.py OUTDIR  -> trades.csv (sampled public trades) and markets.json (results, series, times). Raw data is never committed."""
import sys, os, json, random, time, datetime as D
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kalshi27-combos")); import kget
kget.GAP = 0.12; out = sys.argv[1]; os.makedirs(out, exist_ok=True); T, M = out + "/trades.csv", out + "/markets.json"
a, b = D.datetime(2026, 11, 18, tzinfo=D.timezone.utc).timestamp(), D.datetime(2026, 12, 27, tzinfo=D.timezone.utc).timestamp(); rng = random.Random(28); W = [int(rng.uniform(a, b)) for _ in range(1500)]
done = len({l.split(",")[0] for l in open(T)}) if os.path.exists(T) else 0
with open(T, "a") as fh:
    for i, t in enumerate(W):
        if i < done: continue
        x = kget.get("/markets/trades", max_ts=t, limit=300).get("trades", [])
        fh.write("".join(f"{i},{z['ticker']},{z['created_time']},{z['yes_price_dollars']},{z['count_fp']},{int(z['taker_side']=='yes')}\n" for z in x if not z.get("is_block_trade") and not z["ticker"].startswith("KXMVE")) or f"{i},,,,,\n"); fh.flush()
        if i % 300 == 0: print(i, kget.N, flush=True)
tk = sorted({l.split(",")[1] for l in open(T)} - {""}); R = json.load(open(M)) if os.path.exists(M) else {}; left = [t for t in tk if t not in R]; print("markets", len(tk), "left", len(left), flush=True)
for i in range(0, len(left), 100):
    for m in kget.get("/markets", tickers=",".join(left[i:i + 100]), limit=1000).get("markets", []): R[m["ticker"]] = [m.get("result"), m.get("event_ticker"), m.get("open_time"), m.get("close_time"), m.get("status"), m.get("expected_expiration_time")]
    if i % 2000 == 0: json.dump(R, open(M, "w"))
json.dump(R, open(M, "w")); S = {}
for s in sorted({t.split("-")[0] for t in tk}):
    x = kget.get(f"/series/{s}").get("series") or {}; S[s] = [x.get("category"), x.get("fee_type"), x.get("title")]
json.dump(S, open(out + "/series.json", "w")); print("DONE", len(R), "markets", len(S), "series", kget.N, flush=True)
