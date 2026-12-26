"""step 2: hourly bid and ask around every decision time, 100 markets a request.  python candles.py [passes]"""
import gzip, json, sys, threading
from concurrent.futures import ThreadPoolExecutor
from common import *
import kx
LO = calendar.timegm((2026, 11, 5, 0, 0, 0)); H = 3600
M = [json.loads(l) for l in gzip.open(f"{OUT}/live.jsonl.gz", "rt")]
M = [m for m in M if m["ct"] >= LO and m["vol"] > 0 and "qualify" not in m["word"].lower()]
SAYONLY = "say" in sys.argv      # second pass: whole life of the "say" markets, the rest is kept
if SAYONLY: M = [m for m in M if m["k"].startswith("say")]
units = []
for m in M:
    if m["k"].startswith("say"):
        a, b = life(m); units.append((a, b, m["t"])); continue
    seg = []
    for t in sorted(dec_times(m).values()):
        a, b = t // H * H - H, t // H * H + 3 * H
        if seg and a - seg[-1][1] < 6 * H: seg[-1][1] = max(b, seg[-1][1])
        else: seg.append([a, b])
    units += [(a, b, m["t"]) for a, b in seg if a > LO - 40 * 86400]
units.sort(); req = []; i = 0
while i < len(units):
    lo, hi, j = units[i][0], units[i][1], i; seen = set()
    while j < len(units) and j - i < 100 and units[j][2] not in seen:
        h2 = max(hi, units[j][1])
        if (h2 - lo) / H * (j - i + 1) > 9000: break
        hi = h2; seen.add(units[j][2]); j += 1
    req.append((lo, hi, [u[2] for u in units[i:j]])); i = j
print("markets", len(M), "events", len({m["e"] for m in M}), "windows", len(units), "requests", len(req), flush=True)
if "dry" in sys.argv: sys.exit()
K, lock, n = {}, threading.Lock(), [0]
if SAYONLY:
    say = {m["t"] for m in M}; K = {k: v for k, v in json.load(gzip.open(f"{OUT}/candles.json.gz", "rt")).items() if k not in say}
def save(): json.dump(K, gzip.open(f"{OUT}/candles.tmp", "wt")); os.replace(f"{OUT}/candles.tmp", f"{OUT}/candles.json.gz")
def one(r):
    d = kx.get("markets/candlesticks", market_tickers=",".join(r[2]), start_ts=r[0], end_ts=r[1], period_interval=60, include_latest_before_start="true") or {}
    with lock:
        n[0] += 1
        for x in d.get("markets", []):
            z = K.setdefault(x["market_ticker"], {})
            for c in x["candlesticks"]:
                b, a = c.get("yes_bid") or {}, c.get("yes_ask") or {}
                z[c["end_period_ts"]] = [f(b.get("open_dollars")), f(b.get("close_dollars")), f(a.get("open_dollars")), f(a.get("close_dollars")), f(c.get("volume_fp")) or 0]
        if n[0] % 10 == 0: save(); print(time.strftime("%H:%M:%S"), n[0], "/", len(req), len(K), flush=True)
order = req[::4] + req[1::4] + req[2::4] + req[3::4]      # an early stop still leaves every week
with ThreadPoolExecutor(6) as p: list(p.map(one, order))
save(); print("done", len(K))
