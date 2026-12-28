"""python hist.py LIST OUT  -> every KXBTC15M window of Kalshi's archive before Sep 18 2026, minute bid / ask / low / high, random order, resumable (public GET only)"""
import sys, os, json, random, datetime as D
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kalshi27-combos")); import kget
kget.GAP = 0.8; f = lambda x: float(x) if x not in (None, "") else None; R = [r for r in json.load(open(sys.argv[1])) if r[1] < 1789689600]; random.Random(28).shuffle(R); O = sys.argv[2]
import numpy as np
z = np.load(os.path.join(os.path.dirname(O), "push2.npz")); big = set(z["close"][np.abs(z["push"]) >= .078].astype(int).tolist()); A, B = [r for r in R if int(r[1]) in big], [r for r in R if int(r[1]) not in big]; R = []   # amendment: windows Rule 1 can bet on first, every 5th request one of the others
while A or B: R += A[:4] + B[:1] if A else B; A, B = A[4:], (B[1:] if A else [])
print("can bet", len(big & {int(r[1]) for r in R}), "of", len(R), flush=True); json.dump(sorted(big), open(os.path.join(os.path.dirname(O), "big.json"), "w")); done = {json.loads(l)["t"] for l in open(O)} if os.path.exists(O) else set()
with open(O, "a") as fh:
    for i, (t, c, res, k) in enumerate(R):
        if t in done: continue
        d = kget.get(f"/historical/markets/{t}/candlesticks", start_ts=c - 960, end_ts=c, period_interval=1)
        if "candlesticks" not in d: continue
        q = [[x["end_period_ts"], f((x.get("yes_bid") or {}).get("close")), f((x.get("yes_ask") or {}).get("close")), f((x.get("price") or {}).get("low")), f((x.get("price") or {}).get("high")), f(x.get("volume"))] for x in d["candlesticks"]]
        fh.write(json.dumps({"t": t, "close": c, "res": res, "c": q}, separators=(",", ":")) + "\n")
        if i % 200 == 0: fh.flush()
print("DONE", len(R), kget.N)
