"""Draw 500 crypto days (300 exam + 200 formula training, all different dates) and reduce them. python crypto.py <secret_dir> [n]"""
import hashlib, os, sys, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from common import crypto_day

def rng(tag):
    return np.random.default_rng(int(hashlib.sha256((os.environ["AREAD_SEED"] + tag).encode()).hexdigest()[:16], 16))

def draw():
    r = rng("crypto"); days = pd.date_range("2020-01-10", "2026-12-10").strftime("%Y-%m-%d")
    pick = r.choice(len(days), 500, replace=False); sym = r.choice(["BTCUSDT", "ETHUSDT"], 500)
    return [(s, days[i], "exam" if n < 300 else "train") for n, (s, i) in enumerate(zip(sym, pick))]

def one(a):
    try:
        return a, crypto_day(a[0], a[1], a[3]), None
    except Exception as e:
        return a, None, repr(e)

if __name__ == "__main__":
    out = os.path.join(sys.argv[1], "crypto"); os.makedirs(out, exist_ok=True)
    L = draw()[: int(sys.argv[2]) if len(sys.argv) > 2 else None]
    bad = 0
    with ProcessPoolExecutor(4) as ex:
        for n, (a, f, e) in enumerate(ex.map(one, [(*x[:2], x[2], out) for x in L])):
            if e: bad += 1; print("FAIL", a[2], e, flush=True)
            if n % 50 == 49: print(n + 1, flush=True)
    print("done, failed", bad)
