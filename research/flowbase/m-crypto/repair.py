"""Binance's monthly aggTrades files miss whole days. Find session days whose minutes / volume disagree with the 1m klines, rebuild them from the DAILY files, splice them in.
python -X utf8 repair.py  -> repair.json"""
import glob, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import lab
MC = lab.MC; sc = lab.scale()


def audit(c):
    K = np.load(f"{MC}/kl_{c}.npy"); m = np.concatenate([np.fromfile(p, lab.M1)[["t", "rv"]] for p in sorted(glob.glob(f"{MC}/bin/{c}-*.m1"))]); out = {}
    for x in sc[sc.coin == c].itertuples():
        a, b = np.searchsorted(m["t"], [x.t0, x.t0 + 23400]); i, j = np.searchsorted(K[:, 0], [x.t0, x.t0 + 23400]); v = m["rv"][a:b].sum() / max(K[i:j, 5].sum(), 1e-9)
        if b - a < j - i - 3 or abs(v - 1) > .01: out[(x.sess, x.day)] = (str(pd.Timestamp(x.t0, unit="s").date()), int(b - a), round(float(v), 3))
    return out


def fix(a):
    c, d = a; f = f"{MC}/raw/d{c}-{d}.zip"; o = f"{MC}/raw/d{c}-{d}"; mo = d[:7]
    u = f"https://data.binance.vision/data/futures/um/daily/aggTrades/{c}/{c}-aggTrades-{d}.zip"
    if subprocess.run(["curl", "-sf", "--retry", "5", "-o", f, u]).returncode or subprocess.run([f"{MC}/ingest", f, f"{MC}/tab/{c}-{mo}.txt", o], capture_output=True).returncode:
        return c, d, None
    r = np.fromfile(o + ".m1", lab.M1), np.fromfile(o + ".fp", lab.FP); [os.remove(x) for x in (f, o + ".m1", o + ".fp")]; return c, d, r


def main():
    bad = {c: audit(c) for c in lab.COINS}; js = sorted({(c, v[0]) for c in bad for v in bad[c].values()}); done = []
    with ThreadPoolExecutor(3) as ex: got = list(ex.map(fix, js))
    for c, d, r in got:
        if r is None: continue
        p = f"{MC}/bin/{c}-{d[:7]}"; t0 = int(pd.Timestamp(d).timestamp())
        for x, e, dt in zip(r, (".m1", ".fp"), (lab.M1, lab.FP)):
            old = np.fromfile(p + e, dt); k = (old["t"] < t0) | (old["t"] >= t0 + 86400)
            if e == ".m1" and x["rv"].sum() < old["rv"][~k].sum() * .999 and len(x) <= (~k).sum(): break          # the daily file is no better: keep the month's
            n = np.concatenate([old[k], x]); n[np.argsort(n["t"], kind="stable")].tofile(p + ".tmp"); os.replace(p + ".tmp", p + e)
        else: done.append((c, d))
    after = {c: audit(c) for c in lab.COINS}; f = lambda q: [[s, d, *v] for (s, d), v in q.items()]
    json.dump({"bad_before": {c: f(bad[c]) for c in bad}, "days_rebuilt": done, "bad_after": {c: f(after[c]) for c in after}}, open(f"{lab.HERE}/repair.json", "w"))
    print("bad sessions before", {c: len(bad[c]) for c in bad}, "days rebuilt", len(done), "after", {c: len(after[c]) for c in after}); [print(c, *z) for c in after for z in f(after[c])]


if __name__ == "__main__": main()
