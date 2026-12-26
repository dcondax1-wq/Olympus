"""step 1b + 2b: older markets ("say" kinds; `python hist.py 150 other` for politics, entertainment, science, companies) (closed before Nov 5 2026). Listings are cheap (1,000 markets a request, they also give each word's own record);
prices cost one request a market, so a random sample (seed 26): events drawn series by series in turn, 2 words an event, in random order so any stop leaves a fair sample."""
import collections, gzip, json, random, sys, threading
from concurrent.futures import ThreadPoolExecutor
from common import *
import kx
H = 3600; HI = calendar.timegm((2026, 11, 5, 0, 0, 0))
S = kx.get("series", include_volume="true")["series"]
SAY = "other" not in sys.argv; TAG = "" if SAY else "2"
TAKE = {"Mentions": 34} if SAY else {"Politics": 9, "Entertainment": 12, "Science and Technology": 5, "Companies": 3}
by = lambda c: [s["ticker"] for s in sorted((s for s in S if s["category"] == c), key=lambda s: -(f(s.get("volume_fp")) or 0))]
cat = {t: c for c, n in TAKE.items() for t in by(c)[:n]}; ser = list(cat)
def listing(tk):
    r, cur = [], None
    for _ in range({"KXTRUMPMENTION": 4, "KXNBAMENTION": 2, "KXNFLMENTION": 2, "KXTRUMPMENTIONB": 2}.get(tk, 1)):
        q = dict(series_ticker=tk, limit=1000)
        if cur: q["cursor"] = cur
        d = kx.get("historical/markets", **q) or {}
        r += [slim(m, cat[tk], tk) for m in d.get("markets", []) if m.get("result") in ("yes", "no")]; cur = d.get("cursor")
        if not cur: break
    print(time.strftime("%H:%M:%S"), tk, len(r), len({m["e"] for m in r}), flush=True); return r
with ThreadPoolExecutor(4) as p: L = [m for r in p.map(listing, ser) for m in r]
with gzip.open(f"{OUT}/hist{TAG}.jsonl.gz", "wt") as o:
    for m in L: o.write(json.dumps(m) + "\n")
print("listed", len(L), flush=True)
rng = random.Random(26); ev = collections.defaultdict(lambda: collections.defaultdict(list))
for m in L:
    if m["ct"] < HI and m["vol"] > 0 and "qualify" not in m["word"].lower() and dec_times(m): ev[m["s"]][m["e"]].append(m)
Q = []
for s in ev:
    es = sorted(ev[s]); rng.shuffle(es); ev[s] = [(e, rng.sample(sorted(ev[s][e], key=lambda m: m["t"]), min(2, len(ev[s][e])))) for e in es]
while any(ev.values()):
    for s in sorted(ev):
        if ev[s]: Q += ev[s].pop()[1]
print("drawn order", len(Q), flush=True)
K, lock, n = {}, threading.Lock(), [0]
def save(): json.dump(K, gzip.open(f"{OUT}/hc{TAG}.tmp", "wt")); os.replace(f"{OUT}/hc{TAG}.tmp", f"{OUT}/hist_candles{TAG}.json.gz")
def one(m):
    if os.path.exists(f"{OUT}/stop_hist"): return
    T = dec_times(m); lo, hi = min(T.values()) // H * H - 8 * H, max(T.values()) // H * H + 3 * H
    d = kx.get(f"historical/markets/{m['t']}/candlesticks", start_ts=max(lo, m["ot"] // H * H), end_ts=hi, period_interval=60) or {}
    z = {}
    for c in d.get("candlesticks", []):
        b, a = c.get("yes_bid") or {}, c.get("yes_ask") or {}
        z[c["end_period_ts"]] = [f(b.get("open")), f(b.get("close")), f(a.get("open")), f(a.get("close")), f(c.get("volume")) or 0]
    with lock:
        K[m["t"]] = z; n[0] += 1
        if n[0] % 20 == 0: save(); print(time.strftime("%H:%M:%S"), n[0], sum(bool(v) for v in K.values()), flush=True)
with ThreadPoolExecutor(6) as p: list(p.map(one, Q[:int(sys.argv[1]) if len(sys.argv) > 1 else 420]))
save(); print("done", n[0])
