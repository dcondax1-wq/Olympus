"""Data hub "Auctions" (wave 12-26, lane d-cot): how hard the world bid for US Treasury notes and bonds, and what NQ did around 1 PM ET.

  sales    every ordinary note and bond sold at 1 PM ET since 2021 (no bills, no inflation-linked, no floating rate): size, bids per dollar sold,
           the yield, who took it (funds and foreign buyers = "indirect", direct, dealers), and the gap from the middle bid to the worst accepted
           bid. Sources: fiscaldata.treasury.gov (the archive) and TreasuryDirect's own feed (the newest weeks, it wins where both have one).
  score    demand against the SAME maturity's last 8 sales: the average of three z-scores, more bids, fewer left with the dealers, a tighter gap.
           strong >= +0.5, soft <= -0.5. Written down before NQ was looked at. It is known at about 1:02 PM.
           (The "tail" on the news needs the price just before the sale, which no free source has: it is not claimed here.)
  nq       NQ futures 5-minute bars (data/NQ_5m.csv): % from the 1:05 PM close to 1:30, 2:00 and 4:00 PM, on strong and soft days, against every
           other trading day at the same clock time (the base rate). Fed decision days are out (2 PM is theirs); a day with two sales takes the
           average score. p = shuffling the strong / soft labels among sale days 4,000 times.
           "first" is 1:00 -> 1:05 PM, the news itself: nobody holding a chart gets that move, and it was added after the path below was seen.
  min      the same by the minute, 12:50 -> 1:20 PM, NQ 1-minute bars (2026 only): when the jolt lands.
  path     the average NQ path 12:30 -> 4:00 PM for strong, soft and no-sale days, from the 12:55 bar's close (1:00 PM).
  next     the sales already announced (TreasuryDirect).

    python -X utf8 tools/hubs/auctions_build.py             # ~6 small requests -> nq/hubs/auctions.json
    python -X utf8 tools/hubs/auctions_build.py --offline   # no network: keep the sales on file, redo NQ

Free public sources, generic User-Agent, no account file, no order. Checked by tests/test_w26_d-cot.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

try:
    from tools.hubs.bigmoney_build import roll_gap
except ImportError:  # run as a script from tools/hubs
    from bigmoney_build import roll_gap  # type: ignore

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HUBS = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
OUT = os.path.join(HUBS, "auctions.json")
ET = ZoneInfo("America/New_York")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
FD = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"
TD = "https://www.treasurydirect.gov/TA_WS/securities/"
TERMS = ["2-Year", "3-Year", "5-Year", "7-Year", "10-Year", "20-Year", "30-Year"]
BACK, STRONG, SOFT = 8, 0.5, -0.5
SPAN = [("first", "13:05"), ("m25", "13:30"), ("m55", "14:00"), ("close", "16:00")]


def fetch(url: str, timeout: int = 45) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}), timeout=timeout) as r:
        return r.read()


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def sale(d, term, size, btc, hi, med, ind, dire, deal, comp, close):
    """one finished sale, or None when it is not an ordinary 1 PM note or bond with every figure in"""
    v = [num(x) for x in (size, btc, hi, med, ind, dire, deal, comp)]
    if term not in TERMS or any(x is None for x in v) or v[7] <= 0 or str(close).strip().upper() not in ("01:00 PM", "1:00 PM"):
        return None
    return {"d": d[:10], "t": term, "size": round(v[0] / 1e9, 1), "btc": round(v[1], 2), "y": round(v[2], 3), "gap": round(100 * (v[2] - v[3]), 1),
            "ind": round(100 * v[4] / v[7], 1), "dir": round(100 * v[5] / v[7], 1), "deal": round(100 * v[6] / v[7], 1)}


def parse_fd(js: dict) -> list:
    out = []
    for r in js.get("data") or []:
        if r.get("inflation_index_security") == "Yes" or r.get("floating_rate") == "Yes":
            continue
        out.append(sale(r["auction_date"], r["original_security_term"], r["offering_amt"], r["bid_to_cover_ratio"], r["high_yield"], r["avg_med_yield"],
                        r["indirect_bidder_accepted"], r["direct_bidder_accepted"], r["primary_dealer_accepted"], r["comp_accepted"], r["closing_time_comp"]))
    return [x for x in out if x]


def parse_td(js: list) -> list:
    out = []
    for r in js:
        if r.get("inflationProtected") == "Yes" or r.get("floatingRate") == "Yes":
            continue
        a = [num(r.get(k)) for k in ("indirectBiddersCompetitiveParAwarded", "directBiddersCompetitiveParAwarded", "primaryDealersCompetitiveParAwarded")]
        comp = sum(a) if None not in a else None
        out.append(sale(r.get("competitiveAuctionCloseDate") or "", r.get("originalSecurityTerm"), r.get("offeringAmount"), r.get("bidToCoverRatio"),
                        r.get("highYield"), r.get("medianYield"), *a, comp, r.get("competitiveAuctionCloseTime")))
    return [x for x in out if x]


def parse_next(js: list, today: str) -> list:
    out = []
    for r in js:
        d = (r.get("competitiveAuctionCloseDate") or "")[:10]
        if r.get("securityType") in ("Note", "Bond") and r.get("inflationProtected") != "Yes" and r.get("floatingRate") != "Yes" and d >= today and num(r.get("offeringAmount")):
            t = r.get("originalSecurityTerm") or r.get("securityTerm")
            out.append({"d": d, "t": t if t in TERMS else r.get("securityTerm"), "size": round(num(r["offeringAmount"]) / 1e9, 1), "at": (r.get("competitiveAuctionCloseTime") or "").lstrip("0")})
    return sorted(out, key=lambda x: (x["d"], x["t"]))


def merge(*lists) -> list:
    by = {}
    for rows in lists:
        for r in rows:
            by[(r["d"], r["t"])] = {k: r[k] for k in ("d", "t", "size", "btc", "y", "gap", "ind", "dir", "deal")}
    return [by[k] for k in sorted(by, key=lambda k: (k[0], TERMS.index(k[1])))]


def score(rows: list) -> list:
    """adds s (demand score) and w (strong / soft / usual) from the same maturity's earlier sales only; None until 8 are on file"""
    hist = {}
    for r in rows:
        h = hist.setdefault(r["t"], [])
        if len(h) >= BACK:
            z = []
            for k, sign, floor in (("btc", 1, 0.05), ("deal", -1, 1.5), ("gap", -1, 0.5)):
                v = np.array([q[k] for q in h[-BACK:]])
                z.append(sign * float(np.clip((r[k] - v.mean()) / max(v.std(ddof=1), floor), -3, 3)))
            r["s"] = round(sum(z) / 3, 2)
            r["b8"] = round(float(np.mean([q["btc"] for q in h[-BACK:]])), 2)
            r["w"] = "strong" if r["s"] >= STRONG else "soft" if r["s"] <= SOFT else "usual"
        else:
            r["s"], r["b8"], r["w"] = None, None, None
        h.append(r)
    return rows


def read_nq(sym: str = "NQ") -> dict:
    """{day: {"HH:MM" bar start ET: close}} for 12:25 -> 15:55 bars, at the price that really traded (roll gaps taken off)"""
    out, off, gap_day = {}, roll_gap(sym), {}
    with open(os.path.join(ROOT, "data", sym + "_5m.csv"), encoding="utf-8") as f:
        next(f)
        for line in f:
            p = line.split(",")
            t = int(p[0]); h = (t // 3600) % 24
            if not 16 <= h <= 21:                       # 12:25 to 16:00 ET is 16:25 to 21:00 UTC, summer or winter
                continue
            e = dt.datetime.fromtimestamp(t, ET); k = e.hour * 60 + e.minute
            if 745 <= k <= 955 and e.weekday() < 5:
                out.setdefault(e.date().isoformat(), {})["%02d:%02d" % (e.hour, e.minute)] = float(p[4]) - (gap_day[t // 86400] if t // 86400 in gap_day else gap_day.setdefault(t // 86400, off(t)))
    return out


def bar_ending(hhmm: str) -> str:
    h, m = map(int, hhmm.split(":")); k = h * 60 + m - 5
    return "%02d:%02d" % (k // 60, k % 60)


def moves(day: dict) -> dict | None:
    z, a = day.get("12:55"), day.get("13:00")           # a = the bar that ends 1:05 PM: the result has been out about 3 minutes
    v = {k: day.get(bar_ending(t)) for k, t in SPAN}
    return {k: 100 * (x / (z if k == "first" else a) - 1) for k, x in v.items()} if z and a and None not in v.values() else None


def stat(x: list) -> dict:
    a = np.array(x)
    return {"n": len(a), "up": round(100 * float(np.mean(a > 0))), "avg": round(float(a.mean()), 3), "size": round(float(np.median(np.abs(a))), 3)} if len(a) else {"n": 0}


def study(rows: list, nq: dict, fed: set, es: dict | None = None) -> dict:
    by = {}
    for r in rows:
        if r["s"] is not None:
            by.setdefault(r["d"], []).append(r["s"])
    any_sale = {r["d"] for r in rows}
    sale_days, none_days = {}, {}
    for d, bars in nq.items():
        m = moves(bars)
        if m is None or d in fed:
            continue
        if d in by:
            sale_days[d] = (float(np.mean(by[d])), m)
        elif d not in any_sale:
            none_days[d] = m
    s = np.array([v[0] for v in sale_days.values()])
    out, rng = {}, np.random.default_rng(1226)
    for k, _t in SPAN:
        y = np.array([v[1][k] for v in sale_days.values()])
        hi, lo = s >= STRONG, s <= SOFT
        gap = float(y[hi].mean() - y[lo].mean())
        perm = np.array([(lambda q: y[hi[q]].mean() - y[lo[q]].mean())(rng.permutation(len(y))) for _ in range(4000)])
        out[k] = {"strong": stat(y[hi]), "soft": stat(y[lo]), "none": stat([m[k] for m in none_days.values()]), "gap": round(gap, 3),
                  "p": round(float((1 + np.sum(np.abs(perm) >= abs(gap))) / 4001), 3)}
    grid = ["%02d:%02d" % (k // 60, k % 60) for k in range(750, 961, 5)]

    def path(days):
        P = [[100 * (nq[d][bar_ending(g)] / nq[d]["12:55"] - 1) for g in grid] for d in days if "12:55" in nq[d] and all(bar_ending(g) in nq[d] for g in grid)]
        return [round(float(x), 4) for x in np.mean(P, axis=0)] if P else []
    out["path"] = {"t": grid, "strong": path([d for d, v in sale_days.items() if v[0] >= STRONG]), "soft": path([d for d, v in sale_days.items() if v[0] <= SOFT]), "none": path(none_days)}
    ds = sorted(sale_days)
    out["from"], out["to"], out["days"] = ds[0], ds[-1], len(ds)
    y1 = lambda ds: stat([sale_days[d][1]["first"] for d in ds])  # noqa: E731
    out["holds"] = []                                   # the 1:00 -> 1:05 move again every two years, and on S&P 500 futures
    for lab, a, z in (("2021-22", "2021", "2023"), ("2023-24", "2023", "2025"), ("2025-26", "2025", "2027")):
        hi = [d for d, v in sale_days.items() if v[0] >= STRONG and a <= d < z]; lo = [d for d, v in sale_days.items() if v[0] <= SOFT and a <= d < z]
        out["holds"].append({"k": lab, "strong": y1(hi), "soft": y1(lo)})
    if es:
        q = {d: moves(b) for d, b in es.items() if d in sale_days}
        out["holds"].append({"k": "S&P 500", **{nm: stat([q[d]["first"] for d in q if q[d] and f(sale_days[d][0])]) for nm, f in (("strong", lambda s_: s_ >= STRONG), ("soft", lambda s_: s_ <= SOFT))}})
    for r in rows:                                      # each sale's own afternoon
        m = moves(nq[r["d"]]) if r["d"] in nq else None
        r["nq"] = [round(m[k], 2) for k, _t in SPAN] if m else None
        r["fed"] = r["d"] in fed
    return out


def headline(rows: list) -> str:
    r = [x for x in rows if x["w"]][-1]
    w = {"strong": "stronger than usual", "soft": "softer than usual", "usual": "about usual"}[r["w"]]
    return "The last sale, the %s %s on %s, drew bids for %.2f times what was sold: %s for that maturity." % (r["t"].lower(), "bond" if r["t"] in ("20-Year", "30-Year") else "note", dt.date.fromisoformat(r["d"]).strftime("%b %-d"), r["btc"], w)


def minutes(rows: list, fed: set) -> dict | None:
    """when the jolt lands: NQ 1-minute bars (data/NQ_1m.csv, 2026 only). The average size of each minute from 12:50 to 1:20 PM, on sale
    days and on days without one."""
    by, days, off = {}, {}, roll_gap("NQ")
    for r in rows:
        if r["s"] is not None:
            by.setdefault(r["d"], []).append(r["s"])
    any_sale = {r["d"] for r in rows}
    with open(os.path.join(ROOT, "data", "NQ_1m.csv"), encoding="utf-8") as f:
        next(f)
        for line in f:
            p = line.split(",", 5)
            t = int(p[0])
            if not 16 <= (t // 3600) % 24 <= 18:
                continue
            e = dt.datetime.fromtimestamp(t, ET); k = e.hour * 60 + e.minute
            if 769 <= k <= 800 and e.weekday() < 5:
                days.setdefault(e.date().isoformat(), {})[k] = float(p[4]) - off(t)
    keys = list(range(770, 800))                        # the bars that start 12:50 ... 1:19
    full = {d: b for d, b in days.items() if d not in fed and all(k in b for k in [769] + keys)}
    step = {d: [100 * (b[k] / b[k - 1] - 1) for k in keys] for d, b in full.items()}
    sale = [d for d in step if d in by]; none = [d for d in step if d not in any_sale]
    if len(sale) < 20 or len(none) < 20:
        return None
    avg = lambda ds: [round(float(x), 4) for x in np.mean([np.abs(step[d]) for d in ds], axis=0)]  # noqa: E731
    return {"t": ["%d:%02d" % ((k // 60 - 1) % 12 + 1, k % 60) for k in keys], "sale": avg(sale), "none": avg(none), "n": len(sale), "n0": len(none), "from": min(full), "to": max(full)}


def fed_days() -> set:
    try:
        j = json.load(open(os.path.join(HUBS, "rates.json"), encoding="utf-8"))
        return set(j["fomc"]["days"])
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def get_sales(today: str) -> tuple:
    F = ("auction_date,original_security_term,high_yield,avg_med_yield,bid_to_cover_ratio,offering_amt,inflation_index_security,floating_rate,closing_time_comp,"
         "indirect_bidder_accepted,direct_bidder_accepted,primary_dealer_accepted,comp_accepted")
    old, new = [], []
    for typ in ("Note", "Bond"):
        q = urllib.parse.urlencode({"filter": "auction_date:gte:2020-06-01,security_type:eq:" + typ, "sort": "auction_date", "page[size]": 1000, "fields": F}, safe=":,")
        old += parse_fd(json.loads(fetch(FD + "?" + q))); time.sleep(0.4)
        new += parse_td(json.loads(fetch(TD + "auctioned?format=json&days=400&type=" + typ))); time.sleep(0.4)
    nxt = parse_next(json.loads(fetch(TD + "upcoming?format=json")), today)
    return merge(old, new), nxt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true"); a = ap.parse_args(argv)
    old = json.load(open(OUT, encoding="utf-8")) if os.path.isfile(OUT) else {}
    now = dt.datetime.now(dt.timezone.utc)
    today = now.astimezone(ET).date().isoformat()
    unpack = lambda o: [dict(zip(o["cols"], r)) for r in o.get("sales", [])]  # noqa: E731
    if a.offline:
        rows, nxt = unpack(old) if old else [], old.get("next", [])
    else:
        try:
            rows, nxt = get_sales(today)
        except Exception as e:  # noqa: BLE001  (the last good file stays)
            print("Treasury failed, the last good sales stay:", e); rows, nxt = unpack(old) if old else [], old.get("next", [])
    if len(rows) < 100:
        print("not enough sales (%d)" % len(rows)); return 1
    score(rows)
    st = study(rows, read_nq(), fed_days(), read_nq("ES"))
    st["min"] = minutes(rows, fed_days())
    cols = ["d", "t", "size", "btc", "y", "gap", "ind", "dir", "deal", "s", "b8", "w", "nq", "fed"]
    out = {"id": "auctions", "built": now.strftime("%Y-%m-%dT%H:%M:%SZ") if not a.offline else old.get("built"), "asof": rows[-1]["d"], "terms": TERMS,
           "src": "US Treasury: fiscaldata.treasury.gov + treasurydirect.gov; NQ futures 5-minute bars", "rule": {"back": BACK, "strong": STRONG, "soft": SOFT},
           "headline": headline(rows), "next": [n for n in nxt if n["d"] >= today], "study": st, "cols": cols, "sales": [[r[c] for c in cols] for r in rows]}
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, OUT)
    print(out["headline"], "|", os.path.getsize(OUT), "bytes,", len(rows), "sales")
    return 0


if __name__ == "__main__":
    sys.exit(main())
