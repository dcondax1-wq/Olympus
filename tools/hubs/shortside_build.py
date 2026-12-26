"""Data hub "Short side" (wave 12-26, lane d-short): how much of each day's trading in big tech and QQQ was sold short.

    python -X utf8 tools/hubs/shortside_build.py [--out PATH] [--offline] [--backfill]

Two free official FINRA files, no key:
  daily     cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt     shares sold short / all shares, trades reported to FINRA
  twice a month  cdn.finra.org/equity/otcmarket/biweekly/shrtYYYYMMDD.csv    short positions still open (settlement dates)
The JSON is its own memory: a nightly run reads the last file and fetches only the days it does not have (about 3 weeks back from the newest one it holds);
--backfill goes back to 2021-01-04. --offline or no answer: the last good file stays, exit 0.
"What NQ did next" uses data/NQ_1d.csv only (NQ futures); every bucket has its count and the plain base rate beside it.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "shortside.json")
NQ = os.path.join(ROOT, "data", "NQ_1d.csv")
UA = "Olympus-research/1.0"
DAILY = "https://cdn.finra.org/equity/regsho/daily/CNMSshvol{}.txt"
OPEN = "https://cdn.finra.org/equity/otcmarket/biweekly/shrt{}.csv"
START = dt.date(2021, 1, 4)
NAMES = [("QQQ", "Nasdaq-100 fund"), ("NVDA", "Nvidia"), ("AAPL", "Apple"), ("MSFT", "Microsoft"), ("AMZN", "Amazon"), ("GOOGL", "Alphabet"),
         ("AVGO", "Broadcom"), ("META", "Meta"), ("TSLA", "Tesla"), ("NFLX", "Netflix"), ("PLTR", "Palantir"), ("COST", "Costco"),
         ("AMD", "AMD"), ("CSCO", "Cisco"), ("MU", "Micron"), ("INTC", "Intel")]
TICKS = [t for t, _ in NAMES]
BIG = TICKS[1:]
FB_UNTIL = "20220609"      # Meta traded as FB until then; "META" was somebody else's small fund before it
SPLITS = {("NVDA", "2021-07"): 4, ("NVDA", "2024-06"): 10, ("AMZN", "2022-06"): 20, ("GOOGL", "2022-07"): 20, ("AVGO", "2024-07"): 10,
          ("TSLA", "2022-08"): 3, ("NFLX", "2025-11"): 10}
LOOK = 252          # one year of trading days: "usual" for a stock, and the rank of the whole group


def get(url: str, tries: int = 2):
    """bytes, or None when the file is not there (FINRA's CDN answers 403 / 404 for a day without a file). 429 = stop asking."""
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            if e.code == 429:
                raise
        except OSError:
            pass
        time.sleep(1 + k)
    raise OSError("no answer: " + url)


def ticker(sym: str, day: str) -> str | None:
    if day < FB_UNTIL and sym in ("FB", "META"):
        return "META" if sym == "FB" else None
    return sym if sym in TICKS else None


def split_of(t: str, day: str, flag: str, cur: int, prev: int) -> int:
    """how many new shares one old share became at this settlement date (1 = no split)"""
    k = SPLITS.get((t, day[:7]))
    if flag != "S" or not prev:
        return 1
    return k or min((1, 2, 3, 4, 5, 10, 15, 20, 25, 50), key=lambda x: abs(cur / prev / x - 1))


def parse_daily(text: str) -> dict:
    """{ticker: (short share in tenths of a percent, total shares)}"""
    out = {}
    for ln in text.splitlines():
        p = ln.split("|")
        t = ticker(p[1], p[0]) if len(p) >= 5 else None
        if t:
            try:
                s, tot = float(p[2]), float(p[4])
            except ValueError:
                continue
            if tot > 0 and 0 <= s <= tot:
                out[t] = (round(1000 * s / tot), tot)
    return out


def parse_open(text: str) -> dict:
    """{ticker: (open short shares, split factor at this date, average daily volume)}"""
    out = {}
    for p in csv.DictReader(text.splitlines(), delimiter="|"):
        day = p.get("settlementDate") or ""
        t = ticker(p.get("symbolCode") or "", day.replace("-", ""))
        if t:
            try:
                c = int(p["currentShortPositionQuantity"])
                out[t] = (c, split_of(t, day, p.get("stockSplitFlag") or "", c, int(p["previousShortPositionQuantity"] or 0)), int(p["averageDailyVolumeQuantity"] or 0))
            except (ValueError, KeyError):
                continue
    return out


def weekdays(a: dt.date, b: dt.date) -> list:
    return [a + dt.timedelta(days=i) for i in range((b - a).days + 1) if (a + dt.timedelta(days=i)).weekday() < 5]


def settle_dates(a: dt.date, b: dt.date) -> list:
    """FINRA settlement dates: the 15th and the last day of the month, or the business day before (two tries before a holiday)."""
    out = []
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
        for d in (dt.date(y, m, 15), nxt - dt.timedelta(days=1)):
            c = []
            while len(c) < 3:
                if d.weekday() < 5:
                    c.append(d)
                d -= dt.timedelta(days=1)
            if a <= c[0] <= b:
                out.append(c)
        y, m = nxt.year, nxt.month
    return out


def mean(x):
    x = list(x)
    return sum(x) / len(x) if x else None


def ranks(series: list, look: int = LOOK) -> list:
    """share of the previous `look` values that were lower (0-100), None before half a year of history. Never looks ahead."""
    out = []
    for i, v in enumerate(series):
        past = [x for x in series[max(0, i - look):i] if x is not None]
        out.append(None if v is None or len(past) < look // 2 else round(100 * sum(1 for x in past if x < v) / len(past)))
    return out


def nq_closes(path: str = NQ) -> dict:
    with open(path, encoding="utf-8") as fh:
        return {dt.datetime.fromtimestamp(int(r["time"]), dt.timezone.utc).date().isoformat(): float(r["close"]) for r in csv.DictReader(fh)}


def follow(days: list, rank: list, closes: dict, spans=(1, 5, 20)) -> dict:
    """NQ after a high-short day (rank 80+) and a low one (20-), beside every day. The file is out after 6 PM, so the count starts at that
    day's close. Overlapping windows: the luck check moves the whole signal along the calendar (keeps its runs) 2,000 times."""
    ds = sorted(closes)
    pos = {d: i for i, d in enumerate(ds)}
    rows = [(pos[d], r) for d, r in zip(days, rank) if r is not None and d in pos]
    out = {"spans": {}, "from": None, "to": None}
    if len(rows) < 200:
        return out
    out["from"], out["to"] = ds[rows[0][0]], ds[rows[-1][0]]
    rng = random.Random(1226)
    for n in spans:
        use = [(r, 100 * (closes[ds[i + n]] / closes[ds[i]] - 1)) for i, r in rows if i + n < len(ds)]
        mv = [m for _, m in use]
        rec = {"all": {"n": len(mv), "up": round(100 * mean(m > 0 for m in mv)), "avg": round(mean(mv), 2)}}
        for key, test in (("high", lambda r: r >= 80), ("low", lambda r: r <= 20)):
            flag = [test(r) for r, _ in use]
            pick = [m for f, m in zip(flag, mv) if f]
            if not pick:
                continue
            gap = abs(mean(pick) - mean(mv))
            hit = 0
            for _ in range(2000):
                k = rng.randrange(20, len(mv) - 20)
                sh = [m for f, m in zip(flag[k:] + flag[:k], mv) if f]
                hit += abs(mean(sh) - mean(mv)) >= gap
            rec[key] = {"n": len(pick), "up": round(100 * mean(m > 0 for m in pick)), "avg": round(mean(pick), 2), "luck": round((hit + 1) / 2001, 3)}
        out["spans"][str(n)] = rec
    return out


def by_year(days: list, rank: list, closes: dict, n: int = 5) -> list:
    """[year, light days, their average NQ move after n days, every day's average move]: does the lean show in each year or in one?"""
    ds = sorted(closes)
    pos = {d: i for i, d in enumerate(ds)}
    a, b = {}, {}
    for d, r in zip(days, rank):
        if r is None or d not in pos or pos[d] + n >= len(ds):
            continue
        m = 100 * (closes[ds[pos[d] + n]] / closes[d] - 1)
        a.setdefault(d[:4], []).append(m)
        if r <= 20:
            b.setdefault(d[:4], []).append(m)
    return [[int(y), len(b[y]), round(mean(b[y]), 2), round(mean(a[y]), 2)] for y in sorted(b) if len(b[y]) >= 20]


def build(store: dict, closes: dict, now: str) -> dict:
    """store = {"d": {iso: {tick: tenths}}, "v": {iso: {tick: shares}}, "o": {iso: {tick: [open, split, adv]}}} -> the hub's file"""
    days = sorted(store["d"])[-1500:]        # six years: keeps the file under 200 KB
    r = {t: [store["d"][d].get(t) for d in days] for t in TICKS}
    big = []
    for i in range(len(days)):
        x = [r[t][i] for t in BIG if r[t][i] is not None]
        big.append(round(mean(x)) if len(x) >= 10 else None)
    rank = ranks(big)
    usual, rk = {}, {}
    for t in TICKS:
        past = [x for x in r[t][-LOOK - 1:-1] if x is not None]
        usual[t] = round(mean(past)) if past else None
        rk[t] = round(100 * sum(1 for x in past if x < r[t][-1]) / len(past)) if past and r[t][-1] is not None else None
    vol = {}
    for t in TICKS:
        vs = [store["v"][d][t] for d in sorted(store["v"])[-21:] if t in store["v"][d]]
        vol[t] = [round(vs[-1] / 1e6, 1), round(mean(vs[:-1]) / 1e6, 1)] if len(vs) > 1 else None
    od = sorted(store["o"])
    op = {}
    for t in TICKS:
        rows = [(d, store["o"][d][t]) for d in od if t in store["o"][d]]
        if not rows:
            continue
        line, k = [], 1.0                                   # today's share count, walked back across the stock splits
        for _, (c, f, _) in reversed(rows):
            line.append(c * k)
            k *= f
        line.reverse()
        c, _, adv = rows[-1][1]
        yr = line[-25] if len(line) > 24 else line[0]
        op[t] = {"m": [round(x / 1e6, 1) for x in line], "d2c": round(c / adv, 1) if adv else None, "yr": round(100 * (c / yr - 1)) if yr else None}
    last = store["v"].get(days[-1], {})                 # all their shares in one pot, beside the plain average
    pot = [(store["d"][days[-1]][t], last[t]) for t in BIG if t in store["d"][days[-1]] and t in last]
    together = round(sum(x * v for x, v in pot) / sum(v for _, v in pot)) if len(pot) == len(BIG) else None
    fol = follow(days, rank, closes)
    folq = follow(days, ranks(r["QQQ"]), closes)        # the same question asked of the Nasdaq-100 fund alone
    return {"id": "shortside", "built": now, "asof": days[-1], "source": "FINRA daily short sale volume and FINRA short interest (cdn.finra.org)",
            "names": dict(NAMES), "order": TICKS, "days": [int(d.replace("-", "")) for d in days], "r": r, "big": big, "together": together, "rank": rank,
            "usual": usual, "rk": rk, "vol": vol, "open": {"days": [int(d.replace("-", "")) for d in od], "t": op}, "follow": fol, "followQ": folq, "lightQ": by_year(days, ranks(r["QQQ"]), closes),
            "mem": {"v": {d: [store["v"][d].get(t) for t in TICKS] for d in sorted(store["v"])[-22:]},
                    "o": {d: [store["o"][d].get(t) for t in TICKS] for d in od}}}


def load(path: str) -> dict:
    store = {"d": {}, "v": {}, "o": {}}
    try:
        with open(path, encoding="utf-8") as fh:
            j = json.load(fh)
        for i, d in enumerate(j["days"]):
            s = str(d)
            store["d"][f"{s[:4]}-{s[4:6]}-{s[6:]}"] = {t: j["r"][t][i] for t in TICKS if j["r"].get(t) and j["r"][t][i] is not None}
        for k in ("v", "o"):
            store[k] = {d: {t: x for t, x in zip(j["order"], row) if x is not None} for d, row in j["mem"][k].items()}
    except (OSError, ValueError, KeyError, IndexError):
        pass
    return store


def refresh(store: dict, today: dt.date, backfill: bool, fetch=get) -> int:
    last = dt.date.fromisoformat(max(store["d"])) if store["d"] else today       # a machine that was off for a month catches up
    since = START if backfill else min(today, last) - dt.timedelta(days=21)
    want = [d for d in weekdays(since, today) if d.isoformat() not in store["d"]]
    got = 0

    def day(d):
        b = fetch(DAILY.format(d.strftime("%Y%m%d")))
        return d, parse_daily(b.decode("utf-8", "replace")) if b else {}

    def pos(c):
        for d in c:
            b = fetch(OPEN.format(d.strftime("%Y%m%d")))
            if b:
                return d, parse_open(b.decode("utf-8", "replace"))
        return c[0], {}
    with cf.ThreadPoolExecutor(5 if backfill else 2) as ex:
        for d, p in ex.map(day, want):
            if len(p) >= 10:
                store["d"][d.isoformat()] = {t: x[0] for t, x in p.items()}
                store["v"][d.isoformat()] = {t: round(x[1]) for t, x in p.items()}
                got += 1
        todo = [c for c in settle_dates(START if backfill else since - dt.timedelta(days=41), today) if not any(x.isoformat() in store["o"] for x in c)]
        for d, p in ex.map(pos, todo):
            if len(p) >= 10:
                store["o"][d.isoformat()] = {t: list(x) for t, x in p.items()}
                got += 1
    return got


def write(path: str, doc: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--backfill", action="store_true")
    a = ap.parse_args(argv)
    store = load(a.out if os.path.exists(a.out) else OUT)
    got = 0
    if not a.offline:
        try:
            got = refresh(store, dt.datetime.now(dt.timezone.utc).date(), a.backfill)
        except OSError as e:
            print("shortside: FINRA did not answer, the last good file stays:", str(e)[:120])
    if len(store["d"]) < 30:
        print("shortside: not enough days, nothing written")
        return 1
    doc = build(store, nq_closes(), dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"))
    write(a.out, doc)
    print(f"shortside: {got} new files, {len(doc['days'])} days to {doc['asof']}, {os.path.getsize(a.out) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
