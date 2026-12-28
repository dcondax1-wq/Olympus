"""Public trades + free 1-second coin prices for the sample in PREREG.md. python pull.py COIN OUTDIR (raw data is never committed)."""
import sys, os, io, time, zipfile, urllib.request, random, datetime as D, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kalshi27-combos"))
import kget
kget.GAP = 0.12
coin, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(); ET = D.timezone(D.timedelta(hours=-5))
rng = random.Random(f"28-{coin}"); start = D.date(2026, 11, 20)

def sec(day):
    u = f"https://data.binance.vision/data/spot/daily/klines/{coin}USDT/1s/{coin}USDT-1s-{day}.zip"
    for i in range(4):
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u, timeout=60).read())); break
        except Exception as e:
            if i == 3: raise
            time.sleep(2)
    a = np.loadtxt(z.open(z.namelist()[0]), delimiter=",", usecols=(0, 4)); t = a[:, 0]
    return (t / (1e6 if t[0] > 1e14 else 1e3)).astype(np.int64), a[:, 1]

for k in range(38):
    day = start + D.timedelta(days=k); q = sorted(rng.sample(range(8, 88), 2)); px = None      # closes 02:15 .. 22:00 UTC: one price file a day
    for i in q:
        close = D.datetime(day.year, day.month, day.day, tzinfo=D.timezone.utc) + D.timedelta(minutes=15 * (i + 1)); e = close.astimezone(ET)
        tk = f"KX{coin}15M-{e:%y}{MON[e.month-1]}{e:%d%H%M}-{e:%M}"; f = os.path.join(out, tk + ".npz")
        if os.path.exists(f): continue
        m = kget.get(f"/markets/{tk}").get("market")
        if not m or m.get("result") not in ("yes", "no"): print(tk, "no market or result", flush=True); continue
        T, c, t0 = [], None, time.time()
        while True:
            a = dict(ticker=tk, limit=1000)
            if c: a["cursor"] = c
            x = kget.get("/markets/trades", **a)
            if "trades" not in x: T = None; break
            T += [(D.datetime.fromisoformat(z["created_time"].replace("Z", "+00:00")).timestamp(), float(z["yes_price_dollars"]), float(z["count_fp"]), z["taker_side"] == "yes") for z in x["trades"] if not z.get("is_block_trade")]
            c = x.get("cursor")
            if not c: break
        if not T: print(tk, "no trades", flush=True); continue
        if px is None: px = sec(day)
        T = np.array(sorted(T)); end = close.timestamp(); w = (px[0] >= end - 900 - 2400) & (px[0] <= end + 5)
        np.savez_compressed(f, t=T[:, 0], p=T[:, 1].astype("f4"), n=T[:, 2].astype("f4"), y=T[:, 3].astype("i1"), st=px[0][w], sp=px[1][w], close=end, res=int(m["result"] == "yes"),
                            strike=float(m.get("floor_strike") or 0), final=float(m.get("expiration_value") or 0))
        print(tk, len(T), m["result"], round(time.time() - t0, 1), "s", kget.N, flush=True)
print("DONE", coin, flush=True)
