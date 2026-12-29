"""python fetch_new.py OUTDIR -> OUTDIR/new_candles.jsonl: minute bid/ask of every 15-minute metal / energy / S&P market Nov 20 - Dec 28 (batch, 8 quarter hours a request). Resumable. Public GET."""
import sys, os, json, datetime as D, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "kalshi27-combos")); import kget
kget.GAP = 0.6; O = sys.argv[1]; P = f"{O}/new_candles.jsonl"
p = lambda s: int(D.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()); f = lambda x: float(x) if x not in (None, "") else None
S = "GOLD SILVER WTI BRENT NATGAS COPPER PLATINUM PALLADIUM INX".split(); W = collections.defaultdict(list)
for s in S:
    for l in open(f"{O}/mk_KX{s}15M.jsonl"):
        m = json.loads(l); o = p(m["o"]); c = p(m["c"])
        if o >= p("2026-11-20T00:00:00Z") and D.datetime.fromtimestamp(c, D.timezone.utc).weekday() < 6 and c - o == 900: W[o].append(m["t"])
done = {json.loads(l)["b"] for l in open(P)} if os.path.exists(P) else set(); K = sorted(W); B = []
i = 0
while i < len(K):                                        # quarter hours that lie within 8 x 15 minutes of the first
    g = [k for k in K[i:i + 8] if k < K[i] + 8 * 900]; B.append(g); i += len(g)
print(len(K), "quarter hours", len(B), "requests", flush=True)
with open(P, "a") as fh:
    for n, g in enumerate(B):
        if g[0] in done: continue
        T = [t for k in g for t in W[k]]
        j = kget.get("/markets/candlesticks", market_tickers=",".join(T), start_ts=g[0], end_ts=g[-1] + 900, period_interval=1)
        if "markets" not in j: print("err", g[0], len(T), str(j)[:200], flush=True); continue
        R = {}
        for x in j["markets"]:
            R[x["market_ticker"]] = [[k["end_period_ts"], *[f((k.get("yes_bid") or {}).get(a)) for a in ("low_dollars", "high_dollars", "close_dollars")], *[f((k.get("yes_ask") or {}).get(a)) for a in ("low_dollars", "high_dollars", "close_dollars")], f(k.get("volume_fp"))] for k in x["candlesticks"]]
        fh.write(json.dumps({"b": g[0], "m": R}, separators=(",", ":")) + "\n"); fh.flush()
        if n % 25 == 0: print(n, len(T), len(R), sum(map(len, R.values())), kget.N, flush=True)
print("DONE", kget.N)
