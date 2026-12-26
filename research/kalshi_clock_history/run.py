"""Gold/silver clock against a year of real 1-minute prices (RULE.md was written first; result: RESULT in the write-up
research/writeups/kalshi-clock-history-2026-12-26.md). Read-only, free, no key.

    python -X utf8 research/kalshi_clock_history/run.py <empty data folder>

Prices: Binance's public archive (gold and silver perpetuals), read from its own Amazon bucket.
"""
import glob
import io
import json
import os
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/futures/um/"
SKIP = {"2025-12-24", "2025-12-25", "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03",
        "2026-09-07", "2026-11-26", "2026-11-27", "2026-12-24", "2026-12-25", "2026-12-28"}
NY = "America/New_York"


def fetch(folder):
    jobs = [("monthly", f"{y}-{m:02d}") for y, m in [(2025, 12)] + [(2026, m) for m in range(1, 12)]]
    jobs += [("daily", f"2026-12-{d:02d}") for d in range(1, 26)]

    def one(job):
        (kind, stamp), sym = job
        name = f"{sym}-1m-{stamp}.zip"
        path = os.path.join(folder, name)
        if os.path.exists(path):
            return
        try:
            body = urllib.request.urlopen(f"{BASE}{kind}/klines/{sym}/1m/{name}", timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:                       # silver starts in January 2026
                return
            raise
        with open(path, "wb") as f:
            f.write(body)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(one, [(j, s) for j in jobs for s in ("XAUUSDT", "XAGUSDT")]))


def load(folder, sym):
    parts = []
    for path in sorted(glob.glob(os.path.join(folder, sym + "-1m-*.zip"))):
        z = zipfile.ZipFile(path)
        d = pd.read_csv(io.StringIO(z.read(z.namelist()[0]).decode()), header=None, usecols=[0, 1, 4], dtype=str)
        parts.append(d[d[0].str.isdigit()].astype(float))
    d = pd.concat(parts)
    d.index = pd.to_datetime(d[0].astype("int64"), unit="ms", utc=True).dt.tz_convert(NY)
    d = d[[1, 4]]
    d.columns = ["o", "c"]
    return d[~d.index.duplicated()].sort_index()


def window(d, h, m, n=15):
    out = {}
    for day in sorted(set(d.index.date)):
        s = pd.Timestamp(day.year, day.month, day.day, h, m, tz=NY)
        e = s + pd.Timedelta(minutes=n - 1)
        if day.weekday() < 5 and str(day) not in SKIP and s in d.index and e in d.index:
            out[str(day)] = d.c[e] / d.o[s] - 1
    return pd.Series(out)


def stats(parts, rng):
    x = pd.concat([(p * s).rename(i) for i, (p, s) in enumerate(parts)], axis=1)
    w = (x > 0).sum(axis=1).values.astype(float)    # a tie is not a win
    n = x.notna().sum(axis=1).values
    ix = rng.integers(0, len(w), (20000, len(w)))
    b = w[ix].sum(1) / n[ix].sum(1) * 100
    return dict(days=len(w), bets=int(n.sum()), won_pct=round(w.sum() / n.sum() * 100, 1), low=round(np.percentile(b, 2.5), 1),
                high=round(np.percentile(b, 97.5), 1), move_bp=round(float(np.nansum(x.values)) / n.sum() * 1e4, 2))


def grid(d, a, b):
    d = d[(d.index >= a) & (d.index < b)]
    d = d[(d.index.dayofweek < 5) & ~d.index.strftime("%Y-%m-%d").isin(SKIP)]
    g = d.groupby(d.index.floor("15min"))
    r = (g.c.last() / g.o.first() - 1)[g.size() == 15]
    f = pd.DataFrame({"r": r.values, "at": r.index.strftime("%H:%M")}).groupby("at").r
    return pd.DataFrame({"n": f.count(), "up": f.apply(lambda x: (x > 0).mean() * 100), "dn": f.apply(lambda x: (x < 0).mean() * 100),
                         "t": f.mean() / (f.std() / f.count() ** .5), "bp": f.mean() * 1e4})


def main(folder):
    fetch(folder)
    rng = np.random.default_rng(1)
    gold, silver = load(folder, "XAUUSDT"), load(folder, "XAGUSDT")
    pm_g, pm_s, am = window(gold, 16, 45), window(silver, 16, 45), window(gold, 5, 15)
    out = {}
    for name, a, b in (("before_aug3", "2025", "2026-08-02"), ("found_aug3_nov18", "2026-08-03", "2026-11-18"), ("after_nov18", "2026-11-19", "2027")):
        cut = lambda s: s[(s.index >= a) & (s.index <= b)]
        out[name] = {"1645_both_up": stats([(cut(pm_g), 1), (cut(pm_s), 1)], rng), "1645_gold_up": stats([(cut(pm_g), 1)], rng),
                     "1645_silver_up": stats([(cut(pm_s), 1)], rng), "0515_gold_down": stats([(cut(am), -1)], rng)}
    known = {("gold", "05:15"), ("gold", "16:45"), ("silver", "16:45")}
    won = bets = 0.0
    for name, d in (("gold", gold), ("silver", silver)):
        a, b = grid(d, "2025-12-11", "2026-08-03"), grid(d, "2026-08-03", "2026-12-26")
        j = a.join(b, rsuffix="_later").dropna()
        out[name + "_all_windows"] = {"windows": len(j), "same_window_rank_corr": round(j.bp.rank().corr(j.bp_later.rank()), 3),
                                      "rank_1645_up_before_aug3": int((a.up > a.up["16:45"]).sum() + 1),
                                      "rank_0515_down_before_aug3": int((a.dn > a.dn["05:15"]).sum() + 1)}
        for at, q in j[j.t.abs() >= 2].iterrows():
            if (name, at) not in known:
                won += (q.up_later if q.t > 0 else q.dn_later) / 100 * q.n_later
                bets += q.n_later
    out["other_windows_that_looked_good_before_aug3"] = {"later_won_pct": round(won / bets * 100, 1), "bets": int(bets)}
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
