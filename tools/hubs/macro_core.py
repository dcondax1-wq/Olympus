"""Shared by the Economy and Release-day hubs (wave 12-26, lane d-macro): official dates, official numbers, NQ prices.

  dates    CPI and jobs report: tools/hubs/release_dates.json up to 2023-09 (White House budget office's yearly schedules), then
           data/news/events.csv (bls.gov: the dates that really happened, the 2025 shutdown included). Fed days: nq/hubs/rates.json.
  numbers  BLS (prices, payrolls, unemployment): research/spiders/cache/bls.json, the one batched BLS request a day the crawler already
           makes. BEA: spending and GDP. Federal Reserve: factory output (G.17) and the target rate.
  prices   data/NQ_*.csv, roll gaps taken off, so a % is a % of the price that really traded.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HUBS = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
ET = ZoneInfo("America/New_York")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
BEA = "https://apps.bea.gov/national/Release/TXT/NipaData%s.txt"
G17 = "https://www.federalreserve.gov/releases/g17/Current/ipdisk/ip_sa.txt"
FED = "https://www.federalreserve.gov/monetarypolicy/openmarket.htm"
EVENTS_FROM = "2023-10"
# a release normally carries the month before it; after the autumn 2025 shutdown the November jobs report carried September
MONTH_OF = {("jobs", "2025-11-20"): "2025-09"}


def fetch(url: str, timeout: int = 120, head: bool = False):
    q = urllib.request.Request(url, headers={"User-Agent": UA}, method="HEAD" if head else "GET")
    with urllib.request.urlopen(q, timeout=timeout) as r:
        return r.headers.get("last-modified", "") if head else r.read()


def load(path: str, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def release_days() -> dict:
    """{'cpi': [...], 'jobs': [...], 'fed': [...]}, past and announced, sorted"""
    old = load(os.path.join(HERE, "release_dates.json"), {})
    out = {k: [d for d in old.get(k, []) if d < EVENTS_FROM] for k in ("cpi", "jobs")}
    with open(os.path.join(ROOT, "data", "news", "events.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            k = "cpi" if r["event"].startswith("CPI (") else "jobs" if r["event"].startswith("Non-Farm Payrolls (") else None
            if k and r["date"] >= EVENTS_FROM:
                out[k].append(r["date"])
    arch = os.path.join(ROOT, "data", "news", "ff_archive.csv")      # events.csv has no October 2026 CPI row; the recorded week calendar does
    if os.path.isfile(arch):
        with open(arch, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["event"] == "CPI y/y" and not any(d[:7] == r["date"][:7] for d in out["cpi"]):
                    out["cpi"].append(r["date"])
    out["fed"] = list(((load(os.path.join(HUBS, "rates.json"), {}) or {}).get("fomc") or {}).get("days") or [])
    return {k: sorted(set(v)) for k, v in out.items()}


def prev_month(m: str, n: int = 1) -> str:
    y, k = int(m[:4]), int(m[5:7]) - 1 - n
    return "%04d-%02d" % (y + k // 12, k % 12 + 1)


def data_month(kind: str, day: str) -> str:
    return MONTH_OF.get((kind, day)) or prev_month(day[:7])


def bls() -> dict:
    return (load(os.path.join(ROOT, "research", "spiders", "cache", "bls.json"), {}) or {}).get("rows") or {}


def yoy(s: dict) -> dict:
    return {m: round(100 * (v / s[prev_month(m, 12)] - 1), 2) for m, v in s.items() if s.get(prev_month(m, 12))}


def parse_bea(txt: str, code: str) -> dict:
    out = {}
    for m in re.finditer(r'^%s,(\d{4})([MQ])(\d+),"?([-\d.,]+)"?\s*$' % re.escape(code), txt, re.M):
        out["%s-%s%s" % (m[1], "Q" if m[2] == "Q" else "", m[3])] = float(m[4].replace(",", ""))
    return out


def parse_g17(txt: str, code: str = "B50001") -> dict:
    out = {}
    for line in txt.splitlines():
        if line.startswith('"%s"' % code):
            p = line.split()
            for i, v in enumerate(p[2:14]):
                out["%s-%02d" % (p[1], i + 1)] = float(v)
    return out


def parse_fed(page: str) -> list:
    """[[effective day, change in hundredths of a %, middle of the range]] oldest first, from the Fed's own table"""
    out = []
    for y, body in re.findall(r"<h4>(\d{4})</h4>(.*?)</table>", page, re.S):
        for r in re.findall(r"<tr.*?</tr>", body, re.S):
            c = [re.sub(r"<[^>]+>", "", x).strip().replace("*", "") for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
            if len(c) < 4 or not re.match(r"[A-Z][a-z]+ \d+$", c[0]):
                continue
            up, dn = (int(re.sub(r"\D", "", x) or 0) for x in c[1:3])
            lv = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", c[3])]
            if lv:
                out.append([dt.datetime.strptime(c[0] + " " + y, "%B %d %Y").date().isoformat(), up - dn, round(sum(lv) / len(lv), 3)])
    return sorted(out)


def roll_gap(sym: str = "NQ"):
    rolls = [(int(x["switch_t"]), float(x["gap"])) for x in (load(os.path.join(ROOT, "data", sym + "_rolls.json"), {}) or {}).get("rolls", [])]
    return lambda t: sum(g for s, g in rolls if t < s)


def read_bars(sym: str, lo: int, hi: int, size: str = "5m") -> dict:
    """{day: {minute of the day ET at the bar's START: close}} between lo and hi, weekdays"""
    out, off, day_off, step = {}, roll_gap(sym), {}, {}
    with open(os.path.join(ROOT, "data", "%s_%s.csv" % (sym, size)), encoding="utf-8") as f:
        next(f)
        for line in f:
            p = line.split(",", 5); t = int(p[0]); h = t // 3600
            if h not in step:                                            # one timezone look-up an hour is enough
                e = dt.datetime.fromtimestamp(h * 3600, ET); step[h] = (e.date().isoformat(), e.hour * 60, e.weekday() < 5); day_off[h] = off(h * 3600)
            d, m0, wk = step[h]; k = m0 + (t % 3600) // 60
            if wk and lo <= k <= hi:
                out.setdefault(d, {})[k] = float(p[4]) - day_off[h]
    return out


def daily(sym: str = "NQ") -> tuple:
    d, c, off = [], [], roll_gap(sym)
    with open(os.path.join(ROOT, "data", sym + "_1d.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d.append(dt.datetime.fromtimestamp(int(r["time"]), dt.timezone.utc).date().isoformat()); c.append(float(r["close"]))
    return d, c, [x - off(int(dt.datetime.fromisoformat(q + "T00:00:00+00:00").timestamp())) for q, x in zip(d, c)]


def luck(value: float, pool: np.ndarray, n: int, fn, seed: int, tries: int = 4000) -> float:
    """how often n days drawn blind from the pool land at least as far from the pool's own figure as the real ones (two-sided)"""
    rng = np.random.default_rng(seed); mid = fn(pool)
    sim = np.array([fn(pool[rng.integers(0, len(pool), n)]) for _ in range(tries)])
    return round(float((1 + np.sum(np.abs(sim - mid) >= abs(value - mid) - 1e-12)) / (tries + 1)), 4)


def save(path: str, obj: dict) -> int:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, path)
    return os.path.getsize(path)
