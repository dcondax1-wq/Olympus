"""Data hub "Titans" (wave 12-26, lane d-mega): what the biggest Nasdaq-100 companies sell, keep and spend, from their own SEC filings.

For every company and quarter: sales, net income (what is left after everything), money spent on property and equipment (data centers, chips,
factories) and on research, each as the last four quarters added up, so seasons do not matter. Quarters come out of the filings' own periods:
a three-month figure as filed, else a year-to-date figure minus the one before it (cash-flow lines are only filed year to date).

  source    data.sec.gov company facts (XBRL), free, no key, one file a company, a pause between them.
  NQ        data/NQ_1d.csv (futures) for "what the index did in the same year".

    python -X utf8 tools/hubs/titans_build.py [--out X] [--offline]
Writes tools/web_public/nq/hubs/titans.json. A company whose fetch fails keeps its last good numbers. Nothing here imports the bot.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "titans.json")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json"
FROM = "2016-12-31"
COS = [("AAPL", "Apple", 320193), ("MSFT", "Microsoft", 789019), ("NVDA", "NVIDIA", 1045810), ("GOOGL", "Alphabet", 1652044),
       ("AMZN", "Amazon", 1018724), ("AVGO", "Broadcom", 1730168), ("META", "Meta", 1326801), ("SPCX", "SpaceX", 1181412),
       ("TSLA", "Tesla", 1318605), ("MU", "Micron", 723125), ("AMD", "AMD", 2488), ("WMT", "Walmart", 104169),
       ("CSCO", "Cisco", 858877), ("PLTR", "Palantir", 1321655)]
TAGS = {
    "s": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "p": ["NetIncomeLoss", "ProfitLoss"],
    "c": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "r": ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"],
}
D = dt.date.fromisoformat


def quarters(items: list) -> dict:
    """XBRL duration facts of one line -> {quarter end: value}. The newest filing wins for a period (restatements, splits of lines)."""
    per = {}
    for x in items:
        if not x.get("start") or x.get("form", "")[:4] not in ("10-Q", "10-K"):
            continue
        k = (x["start"], x["end"])
        if k not in per or x.get("filed", "") >= per[k][1]:
            per[k] = (x["val"], x.get("filed", ""))
    q, by = {}, {}
    for (s, e), (v, _) in per.items():
        n = (D(e) - D(s)).days
        if 80 <= n <= 100:
            q[e] = v
        by.setdefault(s, []).append((e, v))
    for s, xs in by.items():                       # same start: each longer period minus the one before = the quarter in between
        xs.sort()
        for (e0, v0), (e1, v1) in zip(xs, xs[1:]):
            if 80 <= (D(e1) - D(e0)).days <= 100:
                q.setdefault(e1, v1 - v0)
    for (s, e), (v, _) in per.items():             # a full year whose nine months are filed as three single quarters
        if 355 <= (D(e) - D(s)).days <= 375 and e not in q:
            inside = [x for x in q if s < x < e]
            if len(inside) == 3:
                q[e] = v - sum(q[x] for x in inside)
    return q


def ttm(q: dict) -> dict:
    """{quarter end: the last four quarters added up}, only where the four really follow each other."""
    ends = sorted(q)
    return {e: sum(q[x] for x in ends[i - 3:i + 1]) for i, e in enumerate(ends) if i >= 3 and 260 <= (D(e) - D(ends[i - 3])).days <= 290}


def company(facts: dict) -> dict:
    """{end: {s, p, c, r}} in billions. A line may change its tag over the years: the tags are read in order, the first one with the quarter wins."""
    g = facts["facts"]["us-gaap"]
    lines, one = {}, {}
    for k, tags in TAGS.items():
        q = {}
        for t in tags:
            for e, v in quarters(((g.get(t) or {}).get("units") or {}).get("USD") or []).items():
                q.setdefault(e, v)
        one[k], lines[k] = q, ttm(q)
    out = {}
    for e in sorted(set(lines["s"]) & set(lines["p"])):
        if e >= FROM:
            out[e] = {k: (round(lines[k][e] / 1e9, 2) if e in lines[k] else None) for k in TAGS}
            out[e]["q"] = round(one["s"][e] / 1e9, 2)
    return out


def align(cos: dict) -> list:
    """Calendar quarter ends from 2017 to the newest one that at least half of the companies have reported."""
    out, y, m = [], 2017, 3
    while len(out) < 200:
        d = (dt.date(y + m // 12, m % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
        if sum(near(q, d) is not None for q in cos.values()) * 2 < len(cos):
            return out
        out.append(d)
        y, m = (y + 1, 3) if m == 12 else (y, m + 3)
    return out


def near(q: dict, d: str):
    """The company's own quarter end closest to calendar quarter end d (fiscal years differ), within 46 days."""
    best = min(q, key=lambda e: abs((D(e) - D(d)).days), default=None)
    return best if best and abs((D(best) - D(d)).days) <= 46 else None


def year_before(q: dict, e: str):
    return next((x for x in q if 350 <= (D(e) - D(x)).days <= 380), None)


def nq_year(end: str):
    rows = []
    with open(os.path.join(ROOT, "data", "NQ_1d.csv"), encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append((dt.datetime.fromtimestamp(int(r["time"]), dt.timezone.utc).date().isoformat(), float(r["close"])))
    ds = [d for d, _ in rows]

    def at(d):
        i = bisect.bisect_right(ds, d) - 1
        return rows[i][1] if i >= 0 else None
    a, b = at((D(end) - dt.timedelta(days=365)).isoformat()), at(end)
    return round((b / a - 1) * 100, 1) if a and b else None


def big(x: float) -> str:
    return f"${x / 1000:.2f} trillion" if x >= 1000 else f"${x:.0f} billion"


def build(raw: dict, src: dict) -> dict:
    qs = align(raw)
    rows = []
    for t, name, _ in COS:
        q = raw.get(t) or {}
        ends = sorted(q)
        if not ends:
            continue
        ser = []
        for i, d in enumerate(qs):
            e = ends[-1] if i == len(qs) - 1 and (D(ends[-1]) - D(d)).days in range(-46, 100) else near(q, d)      # last column: the newest one filed
            v = q[e] if e else None
            ser.append([v["s"], v["p"], v["c"], v["r"], e] if v else None)
        y0 = year_before(q, ends[-1])
        rows.append({"t": t, "name": name, "end": ends[-1], "q": ser, "y": [q[y0][k] for k in "spcr"] if y0 else None})
    tot = []
    for i in range(len(qs)):
        have = [r["q"][i] for r in rows if r["q"][i]]
        tot.append([round(sum(v[k] or 0 for v in have), 1) for k in range(4)] + [len(have)])
    n = len(qs) - 1
    same = [r for r in rows if r["q"][n] and r["y"]]          # like for like: each company against its own year before

    yoy = {k: round((sum(r["q"][n][j] or 0 for r in same) / sum(r["y"][j] or 0 for r in same) - 1) * 100, 1) for j, k in enumerate("spcr")}
    now = tot[n]
    spend = sorted(((r["name"], r["q"][n][2]) for r in rows if r["q"][n] and r["q"][n][2]), key=lambda x: -x[1])
    one = f"{len(rows)} giants sold {big(now[0])} in a year and kept {big(now[1])}. They put {big(now[2])} into data centers, chips and buildings, {'up' if yoy['c'] > 0 else 'down'} {abs(yoy['c']):.0f}% in a year."
    return {"id": "titans", "asof": max(r["end"] for r in rows), "built": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "headline": one,
            "source": "Each company's own 10-Q and 10-K filings (SEC company facts, data.sec.gov). Sums of the last four quarters, billions of US dollars.",
            "qs": qs, "cos": rows, "tot": tot, "yoy": yoy, "same": len(same), "nq_year": nq_year(qs[-1]),
            "spend": spend[:5], "missing": ([] if raw.get("SPCX") else [{"name": "SpaceX", "why": "public since June 2026: four quarters in a row are not in the SEC data yet"}]) + [{"name": "Anthropic", "why": "listed in November 2026, no quarterly report in the SEC data yet"}],
            "sources": src, "raw": raw}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="the Titans hub's data file")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    old = {}
    for p in (a.out, OUT):
        try:
            with open(p, encoding="utf-8") as fh:
                old = json.load(fh)
            break
        except (OSError, ValueError):
            continue
    if a.offline:
        ok = old.get("id") == "titans" and old.get("cos")
        print("titans: offline, " + ("kept the last good file" if ok else "no file yet"))
        if ok and not os.path.exists(a.out):
            with open(a.out, "w", encoding="utf-8") as fh:
                json.dump(old, fh, separators=(",", ":"))
        return 0 if ok else 1
    raw, src = {}, {}
    for t, _, c in COS:
        try:
            req = urllib.request.Request(URL.format(c=c), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw[t] = company(json.load(r))
            src[t] = "ok"
        except Exception as e:  # noqa: BLE001
            raw[t] = (old.get("raw") or {}).get(t) or {}
            src[t] = "kept old: " + str(e)[:60]
        time.sleep(0.5)
    if sum(v == "ok" for v in src.values()) < 8:
        print("titans: too few filings answered, kept the last good file", file=sys.stderr)
        return 1
    d = build(raw, src)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, a.out)
    print(f"titans: {d['asof']} {len(d['cos'])} companies, {len(d['qs'])} quarters, {os.path.getsize(a.out) // 1024} KB. {d['headline']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
