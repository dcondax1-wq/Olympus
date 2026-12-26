"""Data hub "Stress" (wave 12-26, lane d-tide): how strained the money system is, in five parts, and how rough NQ was at each level.

  fsi      the OFR Financial Stress Index (US Treasury's Office of Financial Research), every business day since 2000: 33 market series in five
           parts that add up to it: credit, equity valuation, funding, safe assets, volatility. 0 = its long-run normal, below = calm.
           It comes out two business days late.
  gz       the real corporate credit spread, monthly since 2000: the Federal Reserve Board's own GZ spread and its "excess bond premium"
           (federalreserve.gov, FEDS Notes). The daily high-yield spread traders quote is a licensed ICE index: not used here.
  fund     overnight funding: SOFR less the fed funds rate, basis points, daily since 2021 (New York Fed). Month ends are marked.
  study    written down before looking: stress low (lowest fifth of every day since 2000 known by then), high (highest fifth) and jumping (5-day
           rise in the top tenth), against NQ 5 and 21 trading days later = 6 looks. NQ is entered two closes after the stress day.
           n, spells and the base rate beside every odds; luck = every circular shift of the flag against NQ, 21+ days.
  rough    how far NQ travels in a day (high to low, %) over the NEXT 5 days, by how high stress was: this is the part that holds.
  px       NQ futures, data/NQ_1d.csv (starts Oct 2021), over the price that really traded.

    python -X utf8 tools/hubs/stress_build.py             # 4 small requests -> nq/hubs/stress.json
    python -X utf8 tools/hubs/stress_build.py --offline   # no network: rewrite from the figures on file, NQ study kept

Free public sources, generic User-Agent, no account file, no order. Checked by tests/test_w26_d-tide.py.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import io
import json
import os
import sys
import time

import numpy as np

try:
    from tools.hubs.tide_build import HUBS, ROOT, apart, corr, fetch, move, part, read_px
except ImportError:  # run as a script from tools/hubs
    from tide_build import HUBS, ROOT, apart, corr, fetch, move, part, read_px  # type: ignore

OUT = os.path.join(HUBS, "stress.json")
FSI = "https://www.financialresearch.gov/financial-stress-index/data/fsi.csv"
EBP = "https://www.federalreserve.gov/econres/notes/feds-notes/ebp_csv.csv"
NYF = "https://markets.newyorkfed.org/api/rates/%s/search.json?startDate=2021-01-01&endDate=%s&type=rate"
PARTS = [("Credit", "credit"), ("Funding", "funding"), ("Volatility", "vol"), ("Equity valuation", "equity"), ("Safe assets", "safe")]
LAG, FWD = 2, (5, 21)


def parse_fsi(raw: bytes) -> tuple:
    """(days, [[index, five parts]...])"""
    d, v = [], []
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        try:
            x = [float(r["OFR FSI"])] + [float(r[c]) for c, _k in PARTS]
        except (KeyError, TypeError, ValueError):
            continue
        d.append(r["Date"]); v.append(x)
    return d, np.array(v)


def parse_ebp(raw: bytes) -> list:
    out = []
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        try:
            if r["date"] >= "2000-01":
                out.append([r["date"][:7], round(float(r["gz_spread"]), 2), round(float(r["ebp"]), 2)])
        except (KeyError, TypeError, ValueError):
            continue
    return out


def parse_rate(js: dict) -> dict:
    return {r["effectiveDate"]: float(r["percentRate"]) for r in js["refRates"] if r.get("percentRate") is not None}


def funding(sofr: dict, effr: dict) -> dict:
    ds = sorted(set(sofr) & set(effr))
    bp = [round(100 * (sofr[d] - effr[d])) for d in ds]
    last = [i for i in range(len(ds) - 1) if ds[i][:7] != ds[i + 1][:7]]           # the last business day of each month
    end = [bp[i] - bp[i - 5] for i in last if i >= 5 and ds[i] >= "2024-12"]
    return {"d0": ds[0], "d": ds, "bp": bp, "end": {"n": len(end), "up": sum(v > 0 for v in end), "med": float(np.median(end)), "from": "2024-12"} if end else None}


def past_rank(x: np.ndarray, start: int = 500) -> np.ndarray:
    """percent of all earlier days that were lower; only the past, nan for the first two years"""
    out, seen = np.full(len(x), np.nan), []
    for i, v in enumerate(x):
        if i >= start:
            out[i] = 100 * bisect.bisect_left(seen, v) / len(seen)
        bisect.insort(seen, v)
    return out


def spells(m: np.ndarray, gap: int = 10) -> int:
    ix = np.where(m)[0]
    return int(1 + np.sum(np.diff(ix) > gap)) if len(ix) else 0


def shift_p(flag: np.ndarray, y: np.ndarray, gap: int = 21) -> float:
    ok = ~np.isnan(y); f, y = flag[ok].astype(float), y[ok]
    if not 0 < f.sum() < len(f):
        return 1.0
    diff = lambda q: abs(y[q > 0].mean() - y[q <= 0].mean())  # noqa: E731
    real, sh = diff(f), [diff(np.roll(f, k)) for k in range(gap, len(f) - gap, 3)]
    return round(float((1 + sum(v >= real - 1e-12 for v in sh)) / (len(sh) + 1)), 3)


def study(days: list, v: np.ndarray, px: tuple, hl: dict) -> dict:
    x = v[:, 0]; rank = past_rank(x)
    ch = np.full(len(x), np.nan); ch[5:] = x[5:] - x[:-5]
    chr_ = np.concatenate([np.full(5, np.nan), past_rank(ch[5:])])
    ent = [bisect.bisect_right(px[0], d) - 1 + LAG if px[0][0] <= d else None for d in days]
    fwd = {}
    for h in FWD:
        y = np.full(len(days), np.nan)
        for i, a in enumerate(ent):
            if a is not None and a + h < len(px[0]):
                y[i] = move(px, a, a + h)
        fwd[h] = y
    flags = {"low": rank <= 20, "high": rank >= 80, "jump": chr_ >= 90}
    looks = []
    for k, f in flags.items():
        for h in FWD:
            y = fwd[h]; ok = ~np.isnan(y)
            q = part(np.where(ok & f, y, np.nan)); q["spells"] = spells(f & ok)
            looks.append({"k": k, "fwd": h, "on": q, "all": part(y), "p": shift_p(f, y)})
    # how rough: the average day's range of NQ over the next 5 days, by stress now
    rng = np.full(len(days), np.nan); own = np.full(len(days), np.nan); r = [hl[d] for d in px[0]]
    for i, a in enumerate(ent):
        if a is not None and a + 5 < len(r):
            rng[i] = float(np.mean(r[a + 1:a + 6]))
            if a >= 4:
                own[i] = float(np.mean(r[a - 4:a + 1]))                     # NQ's own last five days: the plain rival
    ok = ~np.isnan(rng) & ~np.isnan(rank); rough = []
    for lab, lo, hi in (("Calm", 0, 40), ("Normal", 40, 60), ("Strained", 60, 101)):      # lower / higher than most days since 2000
        m = ok & (rank >= lo) & (rank < hi)
        if m.sum() >= 30:
            rough.append({"k": lab, "n": int(m.sum()), "spells": spells(m), "range": round(float(np.mean(rng[m])), 2)})
    half = [round(corr(rank[q], rng[q]), 2) for q in (ok & (np.array(days) < "2024-06-01"), ok & (np.array(days) >= "2024-06-01"))]
    nov = past_rank(x - v[:, 1 + [k for _c, k in PARTS].index("vol")])                      # the same without the volatility part (that one holds the VIX itself)
    s, y = rank[ok], rng[ok]; real = abs(corr(s, y)); sh = [abs(corr(np.roll(s, k), y)) for k in range(21, len(s) - 21, 3)]
    o = ok & ~np.isnan(own); own_link = round(corr(own[o], rng[o]), 2)
    rest = lambda z: z - np.polyval(np.polyfit(own[o], z, 1), own[o])  # noqa: E731
    extra = round(corr(rest(rank[o]), rest(rng[o])), 2)               # what stress adds once NQ's own last five days are known
    return {"looks": looks, "last": [px[0][-1], round(px[2][-1])], "rough": rough, "link": round(corr(s, y), 2), "novol": round(corr(nov[ok], y), 2), "own": own_link, "extra": extra, "halves": half, "slide_p": round((1 + sum(q >= real for q in sh)) / (len(sh) + 1), 3), "all": round(float(np.mean(y)), 2),
            "apart": apart(rank - 50, rng, 63, 1000)["link_p"], "quarters": apart(rank - 50, rng, 63, 2)["n"], "n": int(ok.sum()), "from": next(d for d, k in zip(days, ok) if k), "to": [d for d, k in zip(days, ok) if k][-1]}


def weekly(days: list, v: np.ndarray) -> list:
    """the last day of each week: [day, index and the five parts x 100]"""
    out = []
    for i, d in enumerate(days):
        if i + 1 == len(days) or dt.date.fromisoformat(days[i + 1]).isocalendar()[:2] != dt.date.fromisoformat(d).isocalendar()[:2]:
            out.append([d] + [int(round(100 * q)) for q in v[i]])
    return out


def ranges() -> dict:
    """{day: high to low, % of the price that really traded}"""
    px, out = read_px(), {}
    with open(os.path.join(ROOT, "data", "NQ_1d.csv"), encoding="utf-8") as f:
        for r, raw, d in zip(csv.DictReader(f), px[2], px[0]):
            out[d] = 100 * (float(r["high"]) - float(r["low"])) / raw
    return out


def headline(now: dict) -> str:
    r = now["rank"]
    if r <= 50:
        return "Money stress is lower than on %s of days since 2000." % ("99.9%" if r <= 0.1 else "%d%%" % int(100 - r))
    return "Money stress is higher than on %d%% of days since 2000." % int(r)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true"); a = ap.parse_args(argv)
    old = json.load(open(OUT, encoding="utf-8")) if os.path.isfile(OUT) else {}
    if a.offline:
        print("nothing fetched; the file on disk stays (%s)" % old.get("asof")); return 0 if old else 1
    stamp = dt.datetime.now(dt.timezone.utc)
    try:
        days, v = parse_fsi(fetch(FSI)); time.sleep(0.4)
        if len(days) < 6000:
            raise ValueError("only %d stress days came back" % len(days))
    except Exception as e:  # noqa: BLE001  (the last good file stays)
        print("the stress index failed, the last good file stays:", e); return 0 if old else 1
    try:
        gz = parse_ebp(fetch(EBP)); time.sleep(0.4)
    except Exception as e:  # noqa: BLE001
        print("credit spread failed, the last good one stays:", e); gz = old.get("gz", [])
    try:
        t = stamp.date().isoformat()
        fu = funding(parse_rate(json.loads(fetch(NYF % ("secured/sofr", t)))), parse_rate(json.loads(fetch(NYF % ("unsecured/effr", t)))))
        i0 = max(0, len(fu["d"]) - 260); fu = {"d": fu["d"][i0:], "bp": fu["bp"][i0:], "end": fu["end"]}
    except Exception as e:  # noqa: BLE001
        print("funding rates failed, the last good ones stay:", e); fu = old.get("fund")
    lo, hi = v.min(axis=0), v.max(axis=0); x = v[-1]
    now = {"v": [round(float(q), 2) for q in x], "rank": round(100 * float(np.mean(v[:, 0] < x[0])), 1), "ranks": [round(100 * float(np.mean(v[:, i] < x[i]))) for i in range(1, 6)],
           "wk": [round(float(q), 2) for q in x - v[-6]], "last_calmer": next((days[i] for i in range(len(days) - 2, -1, -1) if v[i, 0] < x[0]), None)}
    peaks = []                                              # the worst day of each strained year stretch, for the slider
    for lab, a0, b0 in (("2008", "2007-07", "2010"), ("2011", "2010", "2013"), ("2020", "2020", "2021"), ("2022", "2022", "2023"), ("2023", "2023", "2024"), ("2025", "2025", "2026")):
        ix = [i for i, d in enumerate(days) if a0 <= d < b0]
        k = max(ix, key=lambda i: v[i, 0]); peaks.append([lab, days[k], round(float(v[k, 0]), 1)])
    out = {"id": "stress", "built": stamp.strftime("%Y-%m-%dT%H:%M:%SZ"), "asof": days[-1], "headline": headline(now),
           "src": "OFR Financial Stress Index (US Treasury); credit spread: Federal Reserve Board; SOFR and fed funds: New York Fed; NQ futures daily bars",
           "parts": [k for _c, k in PARTS], "min": [round(float(q), 3) for q in lo], "max": [round(float(q), 3) for q in hi], "now": now, "peaks": peaks,
           "study": study(days, v, read_px(), ranges()), "gz": gz, "fund": fu, "weeks": weekly(days, v)}
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, OUT)
    print(out["headline"], "|", os.path.getsize(OUT), "bytes,", len(days), "days")
    return 0


if __name__ == "__main__":
    sys.exit(main())
